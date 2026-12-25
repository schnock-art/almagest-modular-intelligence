"""Explicit model provisioning. Runtime never downloads."""

from pathlib import Path
from hashlib import sha256

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "target/m4-data"
MODEL = DATA / "eng.traineddata"
HASH = "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2"
URL = "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/4.1.0/eng.traineddata"


def verify():
    if not MODEL.exists() or sha256(MODEL.read_bytes()).hexdigest() != HASH:
        raise RuntimeError(
            "Missing or altered OCR weights. Run python perception/model.py"
        )


if __name__ == "__main__":
    if not MODEL.exists():
        import urllib.request

        with urllib.request.urlopen(URL, timeout=60) as response:
            blob = response.read(4113089)
        if sha256(blob).hexdigest() != HASH:
            raise RuntimeError("Unexpected OCR download")
        DATA.mkdir(exist_ok=True, parents=True)
        MODEL.write_bytes(blob)
    verify()
    print(HASH, MODEL)
