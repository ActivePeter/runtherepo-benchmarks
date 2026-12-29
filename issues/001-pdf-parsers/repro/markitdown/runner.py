import os
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from pathlib import Path

mode, src, out = sys.argv[1:]
pdf = Path(src, "report.pdf")
if mode == "baseline":
    import pymupdf

    with pymupdf.open(pdf) as doc:
        text = "\n".join(page.get_text() for page in doc)
elif mode == "pypdf":
    from pypdf import PdfReader

    text = "\n".join(page.extract_text() for page in PdfReader(pdf).pages)
elif mode == "markitdown":
    from markitdown import MarkItDown

    text = MarkItDown().convert(str(pdf)).text_content
elif mode == "mineru":
    env = dict(os.environ, MINERU_MODEL_BASE_DIR="/workspace/models", MINERU_MODEL_SOURCE="local",
               OMP_NUM_THREADS="4", OPENBLAS_NUM_THREADS="4")
    with TemporaryDirectory() as dest:
        subprocess.run(["mineru-kit", "parse", str(pdf), "-o", dest, "--tier", "flash"], env=env, check=True)
        markdown = Path(dest, "report.md").read_text()
        text = re.sub(r"!\[[^\]]*\]\(data:image/[^)]+\)", "", markdown)
else:
    import pdfplumber

    with pdfplumber.open(pdf) as doc:
        text = "\n".join(page.extract_text() for page in doc.pages)
Path(out).write_text(text)
