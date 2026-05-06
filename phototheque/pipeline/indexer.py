from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
import sqlite3

from phototheque.models import ImageRecord
from phototheque.pipeline.ai import AIEngines
from phototheque.pipeline.dedup import file_sha256, remove_duplicates
from phototheque.pipeline.metadata import extract_file_info, extract_image_metadata


SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".webp"}


def _iter_images(root: Path) -> list[Path]:
    return [
        p for p in root.rglob("*")
        if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
    ]


def _exists_hash(conn: sqlite3.Connection, sha256: str) -> bool:
    row = conn.execute("SELECT 1 FROM images WHERE sha256 = ?", (sha256,)).fetchone()
    return row is not None


def _insert_record(conn: sqlite3.Connection, record: ImageRecord) -> None:
    conn.execute(
        """
        INSERT INTO images (
            file_path, file_name, file_ext, sha256,
            width, height, image_mode, image_format,
            file_size, created_at, modified_at,
            exif_json, tags_json, ocr_text, embedding_json, indexed_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            str(record.file_path),
            record.file_name,
            record.file_ext,
            record.sha256,
            record.width,
            record.height,
            record.image_mode,
            record.image_format,
            record.file_size,
            record.created_at,
            record.modified_at,
            json.dumps(record.exif, ensure_ascii=False),
            json.dumps(record.tags, ensure_ascii=False),
            record.ocr_text,
            json.dumps(record.embedding),
            datetime.now().isoformat(timespec="seconds"),
        ),
    )


def index_folder(images_dir: Path, conn: sqlite3.Connection, ai: AIEngines) -> dict[str, int]:
    stats = {
        "scanned": 0,
        "duplicates_removed": 0,
        "already_indexed": 0,
        "indexed": 0,
        "errors": 0,
    }

    # ── Etape 1 : scan ──────────────────────────────────────────────────────
    all_images = _iter_images(images_dir)
    stats["scanned"] = len(all_images)
    print(f"\n{'='*60}")
    print(f"[1/4] SCAN : {stats['scanned']} image(s) trouvee(s) dans {images_dir}")

    # ── Etape 2 : suppression des doublons sur disque ────────────────────────
    print(f"[2/4] DEDUPLICATION (SHA-256)...")
    dedup_stats = remove_duplicates(all_images)
    stats["duplicates_removed"] = dedup_stats["files_removed"]
    if dedup_stats["duplicates_found"] == 0:
        print("      Aucun doublon detecte.")
    else:
        print(f"      {dedup_stats['duplicates_found']} doublon(s) detecte(s), "
              f"{dedup_stats['files_removed']} fichier(s) supprime(s) du disque.")

    # ── Etape 3 : images restantes apres dedup ───────────────────────────────
    remaining = _iter_images(images_dir)
    print(f"[3/4] IMAGES A INDEXER : {len(remaining)} image(s) apres deduplication")

    # ── Etape 4 : indexation (CLIP, OCR, embeddings) ─────────────────────────
    print(f"[4/4] INDEXATION (CLIP + OCR + Embeddings)...")
    total = len(remaining)
    for i, image_path in enumerate(remaining, 1):
        try:
            sha = file_sha256(image_path)
            if _exists_hash(conn, sha):
                stats["already_indexed"] += 1
                print(f"  [{i:>4}/{total}] (deja indexe)  {image_path.name}")
                continue

            print(f"  [{i:>4}/{total}] {image_path.name}")

            file_info = extract_file_info(image_path)
            image_meta = extract_image_metadata(image_path)

            print(f"         -> tags CLIP...", end="", flush=True)
            tags = ai.generate_tags_clip(image_path)
            print(f" {tags}")

            print(f"         -> OCR...", end="", flush=True)
            ocr_text = ai.extract_ocr_text(image_path)
            print(f" {'(texte extrait)' if ocr_text else '(rien)'}")

            print(f"         -> embedding...", end="", flush=True)
            embedding = ai.image_embedding(image_path)
            print(f" {'OK (' + str(len(embedding)) + ' dims)' if embedding else '(desactive)'}")

            record = ImageRecord(
                file_path=image_path,
                file_name=image_path.name,
                file_ext=image_path.suffix.lower(),
                sha256=sha,
                width=image_meta.get("width"),
                height=image_meta.get("height"),
                image_mode=image_meta.get("image_mode"),
                image_format=image_meta.get("image_format"),
                file_size=file_info.get("file_size"),
                created_at=file_info.get("created_at"),
                modified_at=file_info.get("modified_at"),
                exif=image_meta.get("exif", {}),
                tags=tags,
                ocr_text=ocr_text,
                embedding=embedding,
            )
            _insert_record(conn, record)
            stats["indexed"] += 1

        except Exception as exc:
            stats["errors"] += 1
            print(f"  [{i:>4}/{total}] ERREUR {image_path.name}: {exc}")

    conn.commit()

    print(f"\n{'='*60}")
    print(f"RESUME FINAL:")
    print(f"  Images scannees    : {stats['scanned']}")
    print(f"  Doublons supprimes : {stats['duplicates_removed']}")
    print(f"  Deja indexees      : {stats['already_indexed']}")
    print(f"  Nouvellement index.: {stats['indexed']}")
    print(f"  Erreurs            : {stats['errors']}")
    print(f"{'='*60}\n")

    return stats
