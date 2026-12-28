import tempfile
from pathlib import Path


def as_images(path):
    """Image files for one upload: each page of a PDF, a converted HEIC phone photo, or the image itself."""
    path = Path(path)
    kind = path.suffix.lower()
    if kind == ".pdf":
        import pypdfium2

        folder, found = Path(tempfile.mkdtemp()), []
        with pypdfium2.PdfDocument(path) as document:
            for i in range(len(document)):
                target = folder / (f"{path.stem}.png" if len(document) == 1 else f"{path.stem} page {i + 1}.png")
                document[i].render(scale=2.5).to_pil().convert("RGB").save(target)
                found.append(str(target))
        return found
    if kind in (".heic", ".heif"):
        from PIL import Image, ImageOps
        from pillow_heif import register_heif_opener

        register_heif_opener()
        target = Path(tempfile.mkdtemp()) / f"{path.stem}.jpg"
        ImageOps.exif_transpose(Image.open(path)).convert("RGB").save(target, quality=95)
        return [str(target)]
    return [str(path)]
