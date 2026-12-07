"""Normalize filesystem aliases while rejecting redirected output paths."""
from pathlib import Path
import stat


def unredirected(path):
    path = Path(path).absolute()
    if ".." in path.parts:
        raise ValueError("output path must not traverse parents")
    for part in (path, *path.parents):
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("redirected output path")
    return path.resolve()
