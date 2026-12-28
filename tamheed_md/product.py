"""Give each page of an export that is not under `data/` or `reference/` (FORMAT.md, section 1).

The generated pages come from `guide.pages`. The static pages are the files of
`guide_static/`. The two halves of the workflows page become one page.
"""
from __future__ import annotations

from pathlib import Path

from tamheed_md import Files, Snapshot, facts, guide

_STATIC = Path(__file__).resolve().parent / "guide_static"
_COPIED = ("format.md", "builders.md", "method.md")
_HALVES = ("workflows-a.md", "workflows-b.md")


def pages_for(snapshot: Snapshot) -> Files:
    """Give `index.md` and each page of `guide/` for a snapshot."""
    pages = guide.pages(snapshot, facts.rules(), guide.load_census())
    for name in _COPIED:
        pages[f"guide/{name}"] = _static(name).encode("utf-8")
    halves = [_static(name).rstrip("\n") for name in _HALVES]
    pages["guide/workflows.md"] = ("\n\n".join(halves) + "\n").encode("utf-8")
    return pages


def _static(name: str) -> str:
    """Read a static page. A checkout can give it with carriage returns."""
    return (_STATIC / name).read_text(encoding="utf-8").replace("\r\n", "\n")
