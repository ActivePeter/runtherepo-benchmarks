import hashlib, pathlib
for name,expected in {'report.pdf': '0298f529c8cae8c8ce6299bf63e522023eb25f7a1f494ce3ec818a2919da5cf5'}.items():
    if hashlib.sha256((pathlib.Path("golden")/name).read_bytes()).hexdigest()!=expected:
        raise ValueError("golden input changed")
