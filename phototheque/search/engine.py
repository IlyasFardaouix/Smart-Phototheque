from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

import numpy as np

from phototheque.pipeline.ai import AIEngines


def search_by_keyword(conn: sqlite3.Connection, query: str, limit: int = 50) -> list[dict[str, Any]]:
    if not query.strip():
        return []
    like_value = f"%{query.strip()}%"
    rows = conn.execute(
        """
        SELECT *
        FROM images
        WHERE file_name LIKE ?
           OR tags_json LIKE ?
           OR ocr_text LIKE ?
           OR exif_json LIKE ?
        ORDER BY indexed_at DESC
        LIMIT ?
        """,
        (like_value, like_value, like_value, like_value, limit),
    ).fetchall()
    return [_row_to_dict(row) for row in rows]


def search_by_visual_similarity(
    conn: sqlite3.Connection,
    query_image_path: Path,
    ai: AIEngines,
    top_k: int = 20,
) -> list[dict[str, Any]]:
    query_embedding = ai.image_embedding(query_image_path)
    if not query_embedding:
        return []

    q = np.array(query_embedding, dtype=np.float32)
    rows = conn.execute("SELECT * FROM images WHERE embedding_json IS NOT NULL AND embedding_json != '[]'").fetchall()

    scored: list[tuple[float, dict[str, Any]]] = []
    for row in rows:
        item = _row_to_dict(row)
        emb = np.array(item.get("embedding", []), dtype=np.float32)
        if emb.size == 0 or emb.shape != q.shape:
            continue
        score = float(np.dot(q, emb) / ((np.linalg.norm(q) * np.linalg.norm(emb)) + 1e-10))
        item["similarity"] = score
        scored.append((score, item))

    scored.sort(key=lambda t: t[0], reverse=True)
    return [item for _, item in scored[:top_k]]


def get_latest_images(conn: sqlite3.Connection, limit: int = 40) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT * FROM images ORDER BY indexed_at DESC LIMIT ?", (limit,)).fetchall()
    return [_row_to_dict(row) for row in rows]


def count_images(conn: sqlite3.Connection) -> int:
    row = conn.execute("SELECT COUNT(*) AS c FROM images").fetchone()
    return int(row["c"]) if row else 0


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    data = dict(row)
    data["tags"] = _parse_json(data.get("tags_json"), [])
    data["exif"] = _parse_json(data.get("exif_json"), {})
    data["embedding"] = _parse_json(data.get("embedding_json"), [])
    return data


def _parse_json(value: Any, default: Any) -> Any:
    if value is None:
        return default
    try:
        return json.loads(value)
    except Exception:
        return default
