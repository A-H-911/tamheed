"""Plan 264, the M1 bar: export, then validate, on each fixture and on the field copy.
Also one seeded fault on the field export, to see that the check is not blind at that size.
Prints counts, codes and times only.

usage: python -I m1_check.py <repo-root> <field-package-copy> <out-dir for the field export>
"""
import shutil
import sys
import tempfile
import time
from pathlib import Path

repo, field, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
sys.path.insert(0, str(repo))
sys.path.insert(0, str(repo / "tests" / "tamheed_md"))
import fixtures  # noqa: E402
from tamheed_md import export, validate  # noqa: E402

bad = 0
for name, build in fixtures.ALL.items():
    with tempfile.TemporaryDirectory() as tmp:
        package = build(Path(tmp) / "store")
        target = Path(tmp) / "out"
        export.export_data(package, target)
        report = validate.validate(target, package)
        files = sum(1 for p in target.rglob("*") if p.is_file())
    bad += report.code != 0
    print(f"{name}: {files} files, validate code {report.code}, findings {len(report.findings)}")

if out.exists():
    shutil.rmtree(out)  # the folder of an earlier run of this script, in the scratchpad
clock = time.perf_counter()
export.export_data(field, out)
t_export = time.perf_counter() - clock
clock = time.perf_counter()
report = validate.validate(out, field)
t_validate = time.perf_counter() - clock
files = [p for p in out.rglob("*") if p.is_file()]
print(f"field copy: {len(files)} files, {sum(p.stat().st_size for p in files) / 1e6:.1f} MB,"
      f" export {t_export:.1f} s, validate {t_validate:.1f} s, code {report.code},"
      f" findings {len(report.findings)}")
bad += report.code != 0

# One seeded fault: the title cell of the first requirement loses its last character.
victim = sorted((out / "data" / "requirements").glob("*.md"))[0]
original = victim.read_bytes()
lines = original.decode("utf-8").split("\n")
at = next(i for i, line in enumerate(lines) if line.startswith("| lifecycle_status | "))
lines[at] = "| lifecycle_status | Draftx |"
victim.write_bytes("\n".join(lines).encode("utf-8"))
seeded = validate.validate(out, field)
victim.write_bytes(original)
again = validate.validate(out, field)
print(f"seeded fault: code {seeded.code}, findings {len(seeded.findings)},"
      f" names the file: {any(victim.name in f for f in seeded.findings)},"
      f" a value in a finding: {any('Draftx' in f for f in seeded.findings)}")
print(f"after the repair: code {again.code}")
bad += seeded.code != 1 or again.code != 0
print("faults of this check:", bad)
