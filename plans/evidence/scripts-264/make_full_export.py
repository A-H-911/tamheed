"""Plan 264: write the whole export (data, reference, index, guide) of one fixture into a folder.

usage: python make_full_export.py <repo-root> <out-dir> [<fixture name>]
"""
import shutil
import sys
import tempfile
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
name = sys.argv[3] if len(sys.argv) > 3 else "full"
sys.path.insert(0, str(repo))
sys.path.insert(0, str(repo / "tests" / "tamheed_md"))
import fixtures  # noqa: E402
from tamheed_md import export, product, validate  # noqa: E402

if out.exists():
    shutil.rmtree(out)  # the folder of an earlier run of this script, in the scratchpad
with tempfile.TemporaryDirectory() as tmp:
    package = fixtures.ALL[name](Path(tmp) / "store")
    export.export_data(package, out, product.pages_for)
    report = validate.validate(out, package, product.pages_for)
files = [p for p in out.rglob("*") if p.is_file()]
print(f"{name}: {len(files)} files, {sum(p.stat().st_size for p in files)} bytes, validate code {report.code}")
