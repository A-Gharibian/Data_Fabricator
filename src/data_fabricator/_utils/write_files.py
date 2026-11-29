# SPDX-License-Identifier: MIT
"""The CSV the command writes: a local file path, written whole and then swapped in."""

import os
import re
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Final

import pandas as pd

__all__ = ["local_path", "write_csv"]

# pandas' own test for an fsspec URL, refused for a clear message. pandas is given
# an absolute path, which it never reads as a URL.
_URL: Final = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*://")


def local_path(output: str) -> Path:
    """`output` as a local file path. Refused: a URL, a link, a file the process
    cannot write, and on Windows a ':' after the drive, which names a data stream or
    another drive."""
    if _URL.match(output):
        raise ValueError(f"refusing --output {output!r}: only a local file path is "
                         "written, not a URL such as s3://.")
    path = Path(output).expanduser()
    if sys.platform == "win32" and ":" in str(path)[len(path.anchor):]:
        raise ValueError(f"refusing --output {output!r}: a ':' after the drive names "
                         "a data stream or another drive, not a file.")
    if path.is_symlink():
        raise ValueError(f"refusing --output {output!r}: it is a link. Name the file "
                         "itself.")
    if path.exists() and not os.access(path, os.W_OK):
        raise PermissionError(f"refusing --output {output!r}: the file is not writable.")
    return path


def write_csv(frame: pd.DataFrame, path: Path) -> None:
    """Writes `frame` whole to a new file beside `path`, then swaps it in: a link or a
    second name at `path` is replaced, never written through."""
    path = path.absolute()
    # An exclusive staging directory allows pandas to use its default write mode,
    # which infers compression for tar archives. The dot avoids Windows device names.
    with TemporaryDirectory(dir=path.parent, prefix=".data-fabricator-") as directory:
        tmp = Path(directory) / f".{path.name}"
        frame.to_csv(tmp, index=False)
        os.replace(tmp, path)
