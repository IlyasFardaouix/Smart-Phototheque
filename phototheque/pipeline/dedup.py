from __future__ import annotations

import hashlib
from pathlib import Path


def file_sha256(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file_obj:
        while True:
            chunk = file_obj.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def find_duplicates(paths: list[Path]) -> dict[str, list[Path]]:
    """Groups paths by SHA-256. Returns only groups with more than one file."""
    hash_map: dict[str, list[Path]] = {}
    for path in paths:
        sha = file_sha256(path)
        hash_map.setdefault(sha, []).append(path)
    return {sha: files for sha, files in hash_map.items() if len(files) > 1}


def remove_duplicates(paths: list[Path]) -> dict[str, int]:
    """Removes duplicate files from disk, keeps the first occurrence per hash."""
    stats = {"duplicates_found": 0, "files_removed": 0}
    duplicates = find_duplicates(paths)
    for files in duplicates.values():
        kept = files[0]
        for duplicate in files[1:]:
            stats["duplicates_found"] += 1
            try:
                duplicate.unlink()
                stats["files_removed"] += 1
                print(f"  [DOUBLON SUPPRIME] {duplicate.name}  (copie de {kept.name})")
            except Exception as exc:
                print(f"  [ERREUR SUPPRESSION] {duplicate}: {exc}")
    return stats
