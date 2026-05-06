from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from PIL import ExifTags, Image


def _to_iso(ts: float) -> str:
    return datetime.fromtimestamp(ts).isoformat(timespec="seconds")


def extract_file_info(path: Path) -> dict[str, Any]:
    stat = path.stat()
    return {
        "file_size": stat.st_size,
        "created_at": _to_iso(stat.st_ctime),
        "modified_at": _to_iso(stat.st_mtime),
    }


def extract_image_metadata(path: Path) -> dict[str, Any]:
    with Image.open(path) as img:
        width, height = img.size
        image_mode = img.mode
        image_format = img.format

        exif_dict: dict[str, Any] = {}
        exif_data = img.getexif()
        if exif_data:
            for key, value in exif_data.items():
                tag_name = ExifTags.TAGS.get(key, str(key))
                exif_dict[tag_name] = str(value)

    return {
        "width": width,
        "height": height,
        "image_mode": image_mode,
        "image_format": image_format,
        "exif": exif_dict,
    }
