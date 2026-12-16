from io import BytesIO
from pathlib import Path

from app.modules.uploads.image_processor import make_jpegs
from app.modules.uploads.schemas import PresignInput
from PIL import Image, PngImagePlugin
from pydantic import ValidationError

out = Path("/tmp/boundary-photos")
out.mkdir(exist_ok=True)
image = Image.new("RGB", (128, 96), "orange")
for ext in ("jpg", "png", "webp", "bmp"):
    image.save(out / f"sample.{ext}")
for delta in (-1, 0, 1):
    size = 10 * 1024 * 1024 + delta
    path = out / f"{size}.png"
    info = PngImagePlugin.PngInfo()
    info.add(b"paDd", bytes(size - (out / "sample.png").stat().st_size - 12))
    image.save(path, pnginfo=info)
    with Image.open(path) as sample:
        sample.verify()
    if path.stat().st_size != size:
        raise ValueError(path)
    print(path, size)

for path in [*out.glob("sample.*"), *out.glob("1048576*.png"), out / "10485759.png"]:
    mime = Image.MIME[Image.open(path).format]
    try:
        PresignInput(content_type=mime, size=path.stat().st_size)
    except ValidationError:
        if path.name not in ("sample.bmp", "10485761.png"):
            raise
        print("rejected", path.name)
        continue
    if path.name in ("sample.bmp", "10485761.png"):
        raise AssertionError(path)
    for jpeg in make_jpegs(path.read_bytes()):
        with Image.open(BytesIO(jpeg)) as result:
            if result.format != "JPEG":
                raise AssertionError(path)
    print("JPEG OK", path.name)
