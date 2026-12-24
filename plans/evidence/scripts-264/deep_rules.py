"""Plan 264: where does a deeply nested reference/rules.json raise? Prints names only."""
import sys
import tempfile
import traceback
from pathlib import Path

repo = Path(sys.argv[1])
sys.path.insert(0, str(repo))
sys.path.insert(0, str(repo / "tests" / "tamheed_md"))
import fixtures  # noqa: E402
from tamheed_md import export, mdparse, validate  # noqa: E402

with tempfile.TemporaryDirectory() as tmp:
    package = fixtures.sparse(Path(tmp) / "store")
    out = Path(tmp) / "out"
    export.export_data(package, out)
    snapshot = export.read_store(package)
    rules = out / "reference" / "rules.json"
    good = rules.read_bytes()
    for depth in (2000, 3000, 50000):
        for label, text in (("whole file", "[" * depth + "]" * depth),
                            ("one key", '{"x": ' + "[" * depth + "]" * depth + "," + good.decode("utf-8").lstrip()[1:])):
            rules.write_bytes(text.encode("utf-8"))
            for name, call in (("validate", lambda: validate.validate_snapshot(out, snapshot).code),
                               ("parse", lambda: len(mdparse.parse(out))),
                               ("built", lambda: len(mdparse.built(out)))):
                try:
                    result = f"gives {call()}"
                except Exception as error:
                    frames = [f.name for f in traceback.extract_tb(error.__traceback__) if "tamheed_md" in f.filename]
                    result = f"raises {type(error).__name__} via {frames[-2:]}"
                print(depth, label, name, result)
    rules.write_bytes(good)
