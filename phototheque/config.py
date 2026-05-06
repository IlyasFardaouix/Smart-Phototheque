from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os


@dataclass(frozen=True)
class Settings:
    project_root: Path
    images_dir: Path
    database_path: Path
    clip_enabled: bool
    ocr_enabled: bool
    embedding_enabled: bool
    clip_model_name: str


def _env_flag(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def load_settings() -> Settings:
    root = Path(__file__).resolve().parent.parent
    images_dir = Path(os.getenv("PHOTOTHEQUE_IMAGES_DIR", root / "data" / "images"))
    database_path = Path(os.getenv("PHOTOTHEQUE_DB_PATH", root / "data" / "db" / "phototheque.db"))

    return Settings(
        project_root=root,
        images_dir=images_dir,
        database_path=database_path,
        clip_enabled=_env_flag("PHOTOTHEQUE_CLIP_ENABLED", True),
        ocr_enabled=_env_flag("PHOTOTHEQUE_OCR_ENABLED", True),
        embedding_enabled=_env_flag("PHOTOTHEQUE_EMBEDDING_ENABLED", True),
        clip_model_name=os.getenv("PHOTOTHEQUE_CLIP_MODEL", "openai/clip-vit-base-patch32"),
    )
