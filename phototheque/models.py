from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class ImageRecord:
    file_path: Path
    file_name: str
    file_ext: str
    sha256: str
    width: int | None = None
    height: int | None = None
    image_mode: str | None = None
    image_format: str | None = None
    file_size: int | None = None
    created_at: str | None = None
    modified_at: str | None = None
    exif: dict[str, Any] = field(default_factory=dict)
    tags: list[str] = field(default_factory=list)
    ocr_text: str = ""
    embedding: list[float] = field(default_factory=list)
