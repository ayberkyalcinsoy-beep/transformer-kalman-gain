"""Writing npz files byte for byte the same way every time.

Arrays go in name order, without compression and with a fixed date in the zip headers, so the
same arrays always give a file with the same SHA-256 sum. This module needs only NumPy: the
real-data environment (requirements-real.txt) uses it too, to export the raw ADS-B points.
"""

import io
import os
import zipfile
from collections.abc import Mapping
from pathlib import Path

import numpy as np

_ZIP_DATE = (1980, 1, 1, 0, 0, 0)


def npz_bytes(arrays: Mapping[str, np.ndarray]) -> bytes:
    """Deterministic npz file content for the given arrays."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
        for name in sorted(arrays):
            info = zipfile.ZipInfo(f"{name}.npy", date_time=_ZIP_DATE)
            info.compress_type = zipfile.ZIP_STORED
            info.create_system = 3
            info.external_attr = 0o644 << 16
            with archive.open(info, "w", force_zip64=True) as stream:
                # np.asarray keeps 0-d arrays 0-d (np.ascontiguousarray would make them 1-d).
                np.lib.format.write_array(
                    stream, np.asarray(arrays[name], order="C"), allow_pickle=False
                )
    return buffer.getvalue()


def write_bytes_atomically(path: str | Path, content: bytes) -> None:
    """Write a file so that it is never left half written."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(content)
    os.replace(temporary, path)
