"""The data manifest: one record per generated file (seed, size, SHA-256, git commit, ...)."""

import hashlib
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any


def sha256_of_bytes(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def sha256_of_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def read_manifest(path: str | Path) -> dict[str, Any]:
    """The manifest as a dictionary; an empty one if the file does not exist yet."""
    path = Path(path)
    if not path.exists():
        return {"sets": {}}
    with open(path, encoding="utf-8") as stream:
        return json.load(stream)


def record_in_manifest(path: str | Path, key: str, entry: Mapping[str, Any]) -> None:
    """Add or replace the record of one file and save the manifest."""
    manifest = read_manifest(path)
    manifest.setdefault("sets", {})[key] = dict(entry)
    manifest["sets"] = dict(sorted(manifest["sets"].items()))
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as stream:
        json.dump(manifest, stream, indent=2, sort_keys=False)
        stream.write("\n")
