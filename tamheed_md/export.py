"""Write a store as a folder of Markdown files (FORMAT.md, sections 1, 2, 9 and 10).

`export_data` exports an existing package. `init` exports a new and empty one. Each refusal is
one exception, `Refused`, with a reason of one line. Only an `OSError` of the system also
reaches the caller. After each of the two, no part of the export stays on the disk.
"""
from __future__ import annotations

import json
import os
import re
import secrets
import shutil
import tempfile
from pathlib import Path
from typing import Callable

from tamheed_md import Files, Snapshot, facts, is_link, mdrender, source, use_engine

use_engine()
import tamheed_server as srv  # noqa: E402

PagesFor = Callable[[Snapshot], Files]

_NO_VERSION = "unknown"  # what the engine gives when its plugin manifest is absent
# A page has a plain name in each part of its path, so no page leaves the folder. A part does
# not end with a dot: Windows removes that dot, and `data.` is then `data`.
_PART = r"[A-Za-z0-9_-](?:[A-Za-z0-9._-]*[A-Za-z0-9_-])?"
_PAGE = re.compile(f"{_PART}(?:/{_PART})*")
_OWN_FOLDERS = frozenset({"data", "reference"})


class Refused(Exception):
    """The export cannot be made. The text is the reason, in one line."""

    def __init__(self, reason: str) -> None:
        super().__init__(" ".join(reason.split()))


def export_data(package_dir: str | os.PathLike, out_dir: str | os.PathLike,
                pages_for: PagesFor | None = None) -> None:
    """Export the package to a folder that does not exist yet, or that is empty.

    A refusal raises `Refused`, and a fault of the system raises `OSError`.
    """
    out = _target(out_dir)
    package = Path(package_dir).resolve()
    if _holds(package, out) or _holds(out, package):
        raise Refused("the target and the package folder must not hold each other")
    _check_free(out)
    _write(out, expected_files(read_store(package), facts.rules(), pages_for))


def init(out_dir: str | os.PathLike, name: str, title: str, profile: str,
         pages_for: PagesFor | None = None) -> Snapshot:
    """Export a new and empty package, and give its snapshot. The refusals are those of `export_data`."""
    out = _target(out_dir)
    _check_free(out)
    with tempfile.TemporaryDirectory() as root:
        _create(Path(root), name, title, profile)
        snapshot = read_store(Path(root) / name)
    _write(out, expected_files(snapshot, facts.rules(), pages_for))
    return snapshot


def read_store(package_dir: str | os.PathLike) -> Snapshot:
    """Read a store. Each refusal of `source.read` becomes `Refused`."""
    try:
        return source.read(package_dir)
    except source.WrongShape as error:
        raise Refused(str(error)) from error
    except source.Moved as error:
        raise Refused(f"the file {error} of the store changed during the read") from error


def expected_files(snapshot: Snapshot, rules: dict, pages_for: PagesFor | None) -> Files:
    """Give each file of the export of a snapshot. The manifest is the last one."""
    if rules["versions"]["engine"] in (None, "", _NO_VERSION):
        raise Refused("the engine gives no plugin version")
    try:
        files = mdrender.render(snapshot, rules)
    except ValueError as error:
        raise Refused(str(error)) from error
    files["reference/schema.sql"] = facts.schema_sql().encode("utf-8")
    files["reference/rules.json"] = _json(rules)
    files[".gitattributes"] = b"* text eol=lf\n"
    pages = pages_for(snapshot) if pages_for else {}
    for name in pages:
        if not _PAGE.fullmatch(name) or name.split("/")[0].lower() in _OWN_FOLDERS:
            raise Refused(f"a page cannot have the path {name!a}")
    return {**files, **pages, "reference/manifest.json": _json(_manifest(snapshot, rules))}


def _json(value: dict) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _manifest(snapshot: Snapshot, rules: dict) -> dict:
    return {"versions": rules["versions"],
            "package": snapshot.tables["packages"][0]["name"],
            "counts": {table: len(rows) for table, rows in snapshot.tables.items()},
            "left_out": [item._asdict() for item in snapshot.left_out]}


# --------------------------------------------------------------------------- the target

def _target(out_dir: str | os.PathLike) -> Path:
    if is_link(out_dir):
        raise Refused("the target is a symbolic link or a junction. Name the folder that it leads to")
    out = Path(out_dir).resolve()
    if not out.parent.is_dir():
        raise Refused("the folder that must hold the target does not exist")
    return out


def _check_free(out: Path) -> None:
    if out.exists() and not (out.is_dir() and not any(out.iterdir())):
        raise Refused("the target exists and is not an empty folder")


def _holds(folder: Path, path: Path) -> bool:
    """Tell if a path is a folder or sits in it. The system compares, so letter case is its own matter."""
    return folder.exists() and any(place.exists() and place.samefile(folder) for place in (path, *path.parents))


def _write(out: Path, files: Files) -> None:
    """Write the files into a temporary folder beside the target. Rename it when each file is there."""
    # A plain `mkdir` gives the access rights of the parent. A folder of `tempfile` is for one user only.
    beside = out.parent / f".tamheed-{secrets.token_hex(8)}"
    had_target = out.exists()
    beside.mkdir()
    try:
        for folder in {(beside / name).parent for name in files}:
            folder.mkdir(parents=True, exist_ok=True)
        for name, content in files.items():
            (beside / name).write_bytes(content)
        if had_target:
            out.rmdir()  # not each system renames a folder to the name of an empty one
        beside.rename(out)
    finally:
        if beside.exists():
            shutil.rmtree(beside)
        if had_target and not out.exists():
            out.mkdir()


# --------------------------------------------------------------------------- the empty package

def _create(root: Path, name: str, title: str, profile: str) -> None:
    """Make an empty package with the engine, and close it."""
    if srv._CURRENT is not None:
        raise Refused("this process has an open package. Close it first")
    saved, srv.PACKAGE_ROOT = srv.PACKAGE_ROOT, root
    try:
        answer = srv.package_create(name, title, profile)
        if answer["ok"]:
            answer = srv.package_close()
    finally:
        if srv._CURRENT is not None:
            srv.package_close()
        srv.PACKAGE_ROOT = saved
    # A close that did not write each table answers with a warning.
    reason = answer.get("error") or answer.get("warning")
    if reason:
        raise Refused(reason)
