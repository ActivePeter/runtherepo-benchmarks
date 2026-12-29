"""Run an exported workload in disposable offline containers, then verify before reporting."""
import base64, hashlib, json, os, re, runpy, shlex, statistics, subprocess, tempfile, urllib.request, uuid
from pathlib import Path

PYTHON = """
import os,shutil,subprocess,json,time,sys,threading,http.server,pathlib
cfg=json.load(open('/data/'+sys.argv[1]+'.json'))
if sys.argv[1]=='candidate':
    shutil.copytree('/source','/workspace',dirs_exist_ok=True,ignore=shutil.ignore_patterns('.git'),symlinks=True)
for cmd in cfg['install_cmds']:
    if cmd[:2]==['pip','install'] and (target:=cfg['replay'].get('install_target')):
        cmd+=['--target',target]
    subprocess.run(cmd,check=True)
os.environ['PATH']='/workspace/deps/bin:'+os.environ['PATH']
if cfg['agent']:
    class Reply(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers['Content-Length']))
            self.send_response(200)
            self.send_header('Content-Type','application/json')
            self.end_headers()
            self.wfile.write(json.dumps(cfg['response']).encode())
    server=http.server.HTTPServer(('127.0.0.1',18080),Reply)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    os.environ.update(OPENAI_BASE_URL='http://127.0.0.1:18080/v1',OPENAI_API_KEY='local')
rows=[]
out=pathlib.Path('/tmp/result')
for i in range(6):
    out.unlink(missing_ok=True)
    args=[{'{input_dir}':'/data/golden','{output_file}':str(out)}.get(a,a) for a in cfg['bench_cmd']]
    start=time.monotonic()
    subprocess.run(args,check=True)
    elapsed=1000*(time.monotonic()-start)
    if out.stat().st_size>65536: raise ValueError('output size')
    rows.append((elapsed,out.read_text()))
open('/measured','w').write(json.dumps(rows))
"""

NODE = """
const fs=require('fs'), {spawn}=require('child_process'), {once}=require('events')
async function run([name,...args]){
    const [code]=await once(spawn(name,args,{stdio:'inherit'}),'exit')
    if(code!==0) throw Error('command failed')
}
async function main(){
    const cfg=JSON.parse(fs.readFileSync('/data/'+process.argv[1]+'.json'))
    fs.cpSync('/source','/workspace',{recursive:true})
    if(fs.existsSync('/data/offline-lock.json'))
        fs.copyFileSync('/data/offline-lock.json','/workspace/package-lock.json')
    process.env.npm_config_offline='true'
    for(const cmd of cfg.install_cmds) await run(cmd)
    if(cfg.agent){
        require('http').createServer((req,res)=>{
            res.setHeader('content-type','application/json')
            res.end(JSON.stringify(cfg.response))
        }).listen(18080,'127.0.0.1')
        process.env.OPENAI_BASE_URL='http://127.0.0.1:18080/v1'
        process.env.OPENAI_API_KEY='local'
    }
    const rows=[]
    for(let i=0;i<6;i++){
        fs.rmSync('/tmp/result',{force:true})
        const start=performance.now()
        await run(cfg.bench_cmd.map(a=>({'{input_dir}':'/data/golden','{output_file}':'/tmp/result'})[a]??a))
        const elapsed=performance.now()-start
        if(fs.statSync('/tmp/result').size>65536) throw Error('output size')
        rows.push([elapsed,fs.readFileSync('/tmp/result','utf8')])
    }
    fs.writeFileSync('/measured',JSON.stringify(rows))
}
main().then(()=>process.exit(0),()=>process.exit(1))
"""

def correct(check, text, cwd=None):
    if "min_pass_rate" in check:
        report = runpy.run_path(str(cwd / "quality.py"))["score"](text)
        print("Quality checks", report)
        return report["pass_rate"] >= check["min_pass_rate"]
    if check["format"] == "words":
        return text.split() == check["expected"]
    value = json.loads(text)
    if check["format"] == "tool":
        return value["name"] == "lookup" and json.loads(value["arguments"]) == check["expected"]
    return json.dumps(value, sort_keys=True) == json.dumps(check["expected"], sort_keys=True)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("registry redirect")

opener = urllib.request.build_opener(NoRedirect)

def prepare_node(cwd):
    cfg = json.loads((cwd / "candidate.json").read_text())
    if cfg["base_image"] != "node:20" or not cfg["install_cmds"]:
        return
    lock = json.loads((cwd / "source/package-lock.json").read_text())
    if lock["lockfileVersion"] < 2:
        raise ValueError("npm lockfile v2 or newer required")
    for i, item in enumerate(lock["packages"].values()):
        url = item.get("resolved", "")
        if not url or item.get("link"):
            continue
        if not re.fullmatch(r"https:[/][/]registry[.]npmjs[.]org/[a-zA-Z0-9_./@+-]+[.]tgz", url):
            raise ValueError("unsupported registry")
        with opener.open(url, timeout=30) as response:
            data = response.read(64 << 20)
        if "sha512-" + base64.b64encode(hashlib.sha512(data).digest()).decode() != item["integrity"]:
            raise ValueError("npm integrity")
        (cwd / f"{i}.tgz").write_bytes(data)
        item["resolved"] = f"file:/data/{i}.tgz"
    (cwd / "offline-lock.json").write_text(json.dumps(lock))

def docker_command():
    if os.getenv("DOCKER_CMD"):
        return shlex.split(os.environ["DOCKER_CMD"])
    try:
        subprocess.run(["docker", "info"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
        return ["docker"]
    except (OSError, subprocess.SubprocessError):
        pass
    return ["sudo", "-n", "docker"]

def measure(cwd, side):
    cfg = json.loads((cwd / (side + ".json")).read_text())
    runtime = ["node", "-e", NODE] if cfg["base_image"] == "node:20" else ["python", "-c", PYTHON]
    docker, name = docker_command(), "replay-" + uuid.uuid4().hex
    with tempfile.NamedTemporaryFile() as output:
        target = Path(output.name)
        target.chmod(0o666)
        try:
            pull = ["--pull=never"] if os.getenv("REPRO_PULL_NEVER") == "1" else []
            # Only positional arguments cross this fixed pipe. Bound stderr before host capture.
            proc = subprocess.run(["bash", "-p", "-o", "pipefail", "-c", '"$@" 2>&1 >/dev/null | tail -c 8192 >&2', "replay",
                *docker, "run", "--name", name, *pull, "--network=none", "--cpus=4", "--memory=8g",
                "--memory-swap=8g", "--cap-drop=ALL", "--security-opt=no-new-privileges:true", "--pids-limit=256",
                "--read-only", "--tmpfs", "/tmp:rw,nosuid,nodev,noexec,size=1g", "--tmpfs", "/workspace:rw,nosuid,nodev,noexec,size=1g",
                *(["--tmpfs", "/workspace/deps:rw,nosuid,nodev,exec,size=1g"] if cfg["replay"].get("exec_deps") is True else []),
                "-w", "/workspace", "-v", f"{cwd}/source:/source:ro", "-v", f"{cwd}/runner.py:/runner.py:ro",
                "-v", f"{cwd}:/data:ro", "-v", f"{target}:/measured:rw",
                "-e", "PYTHONPATH=/workspace/deps:/workspace/src:/workspace", "-e", "PIP_NO_INDEX=1",
                "-e", "PIP_FIND_LINKS=/data/wheels", "-e", "HOME=/tmp", cfg["base_image"], *runtime, side,
            ], capture_output=True, timeout=1200)
            if proc.returncode:
                raise RuntimeError(proc.stderr[-8192:].decode(errors="replace"))
        finally:
            subprocess.run([*docker, "rm", "-f", name], check=True, timeout=15)
        if target.stat().st_size > 2 << 20:
            raise ValueError("oversized report")
        rows = json.loads(target.read_text())
        if len(rows) != 6 or not all(correct(cfg["check"], text, cwd) for _, text in rows):
            raise ValueError("quality check failed")
        return statistics.median(ms for ms, _ in rows[1:])

if __name__ == "__main__":
    prepare_node(Path.cwd())
    for item in json.loads(Path("candidate.json").read_text())["replay"].get("extra_archives", []):
        archive = Path("wheels") / item["filename"]
        if archive.parent != Path("wheels") or not item["url"].startswith("https://files.pythonhosted.org/packages/"):
            raise ValueError("invalid archive")
        with (archive.open("rb") if archive.exists() else opener.open(item["url"], timeout=60)) as source:
            data = source.read(64 << 20)
        if hashlib.sha256(data).hexdigest() != item["sha256"]:
            raise ValueError("archive digest")
        if not archive.exists():
            archive.parent.mkdir(parents=True, exist_ok=True)
            archive.write_bytes(data)
    times = {side: measure(Path.cwd(), side) for side in ("candidate", "baseline")}
    print("Validated process medians in ms", times)
