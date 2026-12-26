from io import BytesIO
from pathlib import Path
from uuid import uuid4
from PIL import Image
from fastapi import HTTPException

ROOT = Path(__file__).resolve().parents[1] / "uploads"
LIMIT = 5 * 1024 * 1024


def validate(upload):
    raw = upload.file.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise HTTPException(413, "Document exceeds 5 MiB.")
    mime = upload.content_type
    if mime == "application/pdf" and raw.startswith(b"%PDF-") and raw.rstrip().endswith(b"%%EOF"):
        return raw
    try:
        with Image.open(BytesIO(raw), formats=["PNG", "JPEG"]) as image:
            if Image.MIME[image.format] != mime or image.width * image.height > 16000000:
                raise ValueError()
            image.verify()
        with Image.open(BytesIO(raw)) as image:
            image.load()
        return raw
    except (Image.DecompressionBombError, OSError, SyntaxError, ValueError):
        raise HTTPException(422, "Choose a valid PDF, JPEG or PNG up to 5 MiB.")


def store(raw):
    path = ROOT / uuid4().hex
    with path.open("xb") as stream:
        try:
            stream.write(raw)
        except OSError:
            stream.close()
            path.unlink(missing_ok=True)
            raise
    return path
