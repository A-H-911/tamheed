"""The census tool of plan 264 (T0): what a census file must cover, and a runner for its examples.

    python tests/tamheed_md/census_tool.py scope             rebuild census_scope.json from the engine
    python tests/tamheed_md/census_tool.py count T2a         print each site of a scope and the totals
    python tests/tamheed_md/census_tool.py count T2a <file>  also check the census file against the scope
    python tests/tamheed_md/census_tool.py run <file>        run each example of a census file on the engine

A SITE is one place of the engine that a census entry describes. Its key is stable while the
engine's files do not change, and plan 264 changes none of them.

    server/tamheed_server.py:2531:16   a place in the code: file, line, column
    tool:entity_upsert                 one tool                param:entity_upsert.entities   one parameter
    trigger:trg_adrs_immutable         one named trigger       trigger:index    the 80 index triggers, as one rule
    filled:audit_verdicts.id           one column that the engine fills
    event:forced-override              one event type that only the engine writes
    hook:resume_hook.main              one function of the session hook
    readiness:package:acs-met          one rule site           gate:G-TRACE     one gate

The kinds of a place in the code, each found by the syntax tree:

    refusal     a call of `_err`; a dict with "ok": False; a `raise`; a call of a nested function
                that returns such a dict; a `return` of text in a function that returns a reason
                (its name ends in `_error`, or its return type is `str | None`); an `append` of
                text in a function whose return type is `list[str]`; a `return` of a tuple
                that holds text. NOT found: a reason returned through a variable, and a
                value that Python fills with no SQL. A census names those inside the entry
                of the site that reports them, and the factual review looks for them.
    sql_write   a text that starts with INSERT, UPDATE, DELETE or REPLACE
    file_write  a call that creates, changes or removes a file or a folder
    file_read   a call that reads a file or lists a folder

A census file passes `count` when each site of its scope is the `engine_source` of exactly one
entry or one exclusion, and no entry names a site outside the scope.

An entry can also describe a rule that this tool cannot see: a list that a report adds, a
condition in a CHECK line of the schema, a warning. Its `engine_source` is `unseen:` and then
the place, for example `unseen:server/tamheed_server.py:4547`. `count` accepts it, one time for
one place, and prints how many a file has. The factual review of plan 264 found such rules.

`run` builds the fixture of each example in a temporary folder, freezes the clock, calls the
steps and compares. The result of a step is normalized first: the frozen time reads `<time>`,
and an id that the engine gave to a journal row or a verdict reads `PE-<n>` or `AV-<n>`.
"""
from __future__ import annotations

import ast
import inspect
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
ENGINE = REPO / "plugins" / "tamheed"
SCOPE_FILE = HERE / "census_scope.json"
SERVER = "server/tamheed_server.py"
ROOTS_A = ("entity_upsert",)
ROOTS_B = ("progress_update", "audit_record", "work_bind", "_write_package_header", "_write_entity_type")
WRITE_KINDS = ("refusal", "sql_write")
FIRST_READINESS = 17          # plan 264, T0: the first 17 package sites go to T2c

_SQL = ("INSERT ", "UPDATE ", "DELETE ", "REPLACE ")
_WRITE_METHODS = {"write_text", "write_bytes", "unlink", "mkdir", "rmdir", "touch", "rename",
                  "symlink_to", "hardlink_to"}
_READ_METHODS = {"read_text", "read_bytes", "glob", "rglob", "iterdir"}
_WRITE_CALLS = {"os.replace", "os.rename", "os.remove", "os.unlink", "os.makedirs", "os.mkdir",
                "os.rmdir", "os.open", "os.write", "shutil.copy", "shutil.copy2", "shutil.copyfile",
                "shutil.copytree", "shutil.move", "shutil.rmtree", "_replace"}
_READ_CALLS = {"os.listdir", "os.scandir", "os.readlink", "json.load"}


class Site(NamedTuple):
    key: str
    kind: str
    function: str


# --------------------------------------------------------------------------- the syntax tree

def _call_name(node: ast.Call) -> str:
    func = node.func
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
        return f"{func.value.id}.{func.attr}"
    return f".{func.attr}" if isinstance(func, ast.Attribute) else ""


def _refusal_dict(node: ast.AST) -> bool:
    return isinstance(node, ast.Dict) and any(
        isinstance(k, ast.Constant) and k.value == "ok" and isinstance(v, ast.Constant) and v.value is False
        for k, v in zip(node.keys, node.values))


def _is_text(node: ast.AST | None) -> bool:
    if isinstance(node, ast.JoinedStr) or (isinstance(node, ast.Constant) and isinstance(node.value, str)):
        return True
    return isinstance(node, ast.BinOp) and (_is_text(node.left) or _is_text(node.right))


def _sql_start(node: ast.AST) -> bool:
    if isinstance(node, ast.JoinedStr) and node.values:
        node = node.values[0]
    return (isinstance(node, ast.Constant) and isinstance(node.value, str)
            and node.value.lstrip().startswith(_SQL))


def _open_kind(node: ast.Call) -> str:
    mode = node.args[1] if len(node.args) > 1 else next(
        (kw.value for kw in node.keywords if kw.arg == "mode"), None)
    text = mode.value if isinstance(mode, ast.Constant) and isinstance(mode.value, str) else "r"
    return "file_write" if set(text) & set("wax+") else "file_read"


def _call_kind(node: ast.Call, refusers: set[str]) -> str | None:
    name = _call_name(node)
    if name == "_err" or name in refusers:
        return "refusal"
    if name == "open":
        return _open_kind(node)
    method = name.rsplit(".", 1)[-1] if name.startswith(".") or "." in name else ""
    if name in _WRITE_CALLS or method in _WRITE_METHODS:
        return "file_write"
    if name in _READ_CALLS or method in _READ_METHODS:
        return "file_read"
    return None


def _gives_reason(func: ast.AST) -> bool:
    if not isinstance(func, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    returns = ast.unparse(func.returns) if func.returns else ""
    return func.name.endswith(("_error", "_errors")) or returns == "str | None"


def sites_of(scope_node: ast.AST, rel: str, function: str) -> list[Site]:
    """Give each site inside one function, or inside the code of a module outside its functions."""
    nested = [n for n in ast.walk(scope_node) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
              and n is not scope_node]
    refuser_nodes = [n for n in nested if any(_refusal_dict(d) for d in ast.walk(n))]
    refusers = {n.name for n in refuser_nodes}
    skip = {id(n) for r in refuser_nodes for n in ast.walk(r)}
    skip |= {id(part) for n in ast.walk(scope_node) if isinstance(n, ast.JoinedStr) for part in n.values}
    reason = _gives_reason(scope_node)
    returns = getattr(scope_node, "returns", None)
    reasons_list = returns is not None and ast.unparse(returns) == "list[str]"
    found = []
    for node in ast.walk(scope_node):
        kind = None
        if isinstance(node, ast.Call):
            kind = _call_kind(node, refusers)
            if (kind is None and reasons_list and _call_name(node).endswith(".append")
                    and node.args and _is_text(node.args[0])):
                kind = "refusal"
        elif _refusal_dict(node) and id(node) not in skip:
            kind = "refusal"
        elif isinstance(node, ast.Raise):
            kind = "refusal"
        elif isinstance(node, ast.Return) and reason and _is_text(node.value):
            kind = "refusal"
        elif (isinstance(node, ast.Return) and isinstance(node.value, ast.Tuple)
              and any(_is_text(part) for part in node.value.elts)):
            kind = "refusal"  # a function that gives (value, reason): the text is the reason
        elif isinstance(node, (ast.Constant, ast.JoinedStr)) and id(node) not in skip and _sql_start(node):
            kind = "sql_write"
        if kind:
            found.append(Site(f"{rel}:{node.lineno}:{node.col_offset}", kind, function))
    return sorted(found, key=_by_place)


def functions_of(tree: ast.Module) -> dict[str, ast.AST]:
    return {n.name: n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}


def call_graph(functions: dict[str, ast.AST]) -> dict[str, set[str]]:
    """Map each function to the functions of the same module that its code names."""
    return {name: {n.id for n in ast.walk(node) if isinstance(n, ast.Name) and n.id in functions} - {name}
            for name, node in functions.items()}


def closure(roots: tuple[str, ...], graph: dict[str, set[str]], cut: tuple[str, ...] = ()) -> set[str]:
    seen: set[str] = set()
    stack = [r for r in roots if r in graph]
    while stack:
        name = stack.pop()
        if name in seen:
            continue
        seen.add(name)
        stack.extend(n for n in graph[name] if n not in cut)
    return seen


def write_split(functions: dict[str, ast.AST]) -> tuple[list[str], list[str]]:
    """Give the functions of T2a and of T2b. A function that the two share goes to T2a."""
    graph = call_graph(functions)
    first = closure(ROOTS_A, graph, cut=ROOTS_B)
    second = closure(ROOTS_B, graph) - first
    return sorted(first), sorted(second)


def _by_place(site: Site) -> tuple:
    file, line, column = site.key.rsplit(":", 2)
    return file, int(line), int(column)


def module_sites(path: Path, rel: str) -> list[Site]:
    """Give each site of one module. A site outside each function and class has `<module>`."""
    found: list[Site] = []
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        inside = isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
        found += sites_of(node, rel, node.name if inside else "<module>")
    return found


# --------------------------------------------------------------------------- the scope file

def _engine():
    sys.path.insert(0, str(REPO))
    import tamheed_md  # noqa: PLC0415
    tamheed_md.use_engine()
    import store  # noqa: PLC0415
    import tamheed_server as srv  # noqa: PLC0415
    return store, srv


def _guide_facts():
    sys.path.insert(0, str(REPO / "docs" / "guide"))
    import extract  # noqa: PLC0415
    return extract


def build_scope() -> dict:
    """Read the engine and give the content of census_scope.json."""
    store, srv = _engine()
    extract = _guide_facts()
    functions = functions_of(ast.parse((ENGINE / SERVER).read_text(encoding="utf-8")))
    t2a, t2b = write_split(functions)
    conn = store.connect()
    named = [name for (name,) in conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'trigger' ORDER BY name")
        if not re.search(r"_(ai|ad)$", name)]
    conn.close()
    rules = extract.readiness_rules()
    package = [{"scope": "package", **r} for r in rules["package"]]
    other = [{"scope": s, **r} for s in ("phase", "slice") for r in rules[s]]
    gates = extract.gates()
    filled = sorted(f"{t}.{c}" for t, c in extract.SERVER_FILLED) + sorted(f"*.{c}" for c in extract.TAIL_SERVER)
    return {
        "about": "What each census task of plan 264 covers. census_tool.py scope writes this file.",
        "engine_version": extract.version(),
        "write": {"T2a": t2a, "T2b": t2b},
        "named": {"T2b": [f"trigger:{n}" for n in named] + ["trigger:index"]
                         + [f"filled:{c}" for c in filled]
                         + [f"event:{e}" for e in sorted(srv._SERVER_ONLY_EVENTS)],
                  "T2c": [f"gate:{g}" for g in gates["mechanical"]],
                  "T2d": [f"gate:{g}" for g in gates["judgment"] + gates["warn"]]},
        "readiness": {"T2c": package[:FIRST_READINESS], "T2d": package[FIRST_READINESS:] + other},
    }


def load_scope(path: Path = SCOPE_FILE) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def readiness_keys(sites: list[dict]) -> list[str]:
    keys: list[str] = []
    for site in sites:
        key = f"readiness:{site['scope']}:{site['rule']}"
        keys.append(key if key not in keys else f"{key}#{sum(k.split('#')[0] == key for k in keys) + 1}")
    return keys


def scope_sites(scope: dict, task: str, engine: Path = ENGINE) -> list[Site]:
    """Give each site that one census task covers."""
    named = [Site(key, key.split(":")[0], "") for key in scope.get("named", {}).get(task, [])]
    if task in ("T2a", "T2b"):
        functions = functions_of(ast.parse((engine / SERVER).read_text(encoding="utf-8")))
        code = [s for name in scope["write"][task] for s in sites_of(functions[name], SERVER, name)
                if s.kind in WRITE_KINDS]
        return sorted(code, key=_by_place) + named
    if task in ("T2c", "T2d"):
        return [Site(key, "readiness", "") for key in readiness_keys(scope["readiness"][task])] + named
    if task != "T2e":
        raise SystemExit(f"no such scope: {task}")
    owned = set(scope["write"]["T2a"]) | set(scope["write"]["T2b"])
    found: list[Site] = []
    for path in sorted((engine / "server").glob("*.py")) + [engine / "db" / "store.py"]:
        rel = path.relative_to(engine).as_posix()
        found += [s for s in module_sites(path, rel)
                  if not (rel == SERVER and s.function in owned and s.kind in WRITE_KINDS)]
    return found + _tool_sites() + _hook_sites(engine)


def _tool_sites() -> list[Site]:
    _, srv = _engine()
    found = []
    for name, (func, _desc) in srv.TOOLS.items():
        found.append(Site(f"tool:{name}", "tool", name))
        found += [Site(f"param:{name}.{p}", "parameter", name) for p in inspect.signature(func).parameters]
    return found


def _hook_sites(engine: Path) -> list[Site]:
    hooks = json.loads((engine / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
    found = [Site(f"hook:hooks.json:{event}:{n}", "hook", event)
             for event, groups in sorted(hooks.items())
             for n, _ in enumerate([h for g in groups for h in g["hooks"]], 1)]
    tree = ast.parse((engine / "server" / "resume_hook.py").read_text(encoding="utf-8"))
    return found + [Site(f"hook:resume_hook.{name}", "hook", name) for name in functions_of(tree)]


def totals(sites: list[Site]) -> dict[str, int]:
    out: dict[str, int] = {}
    for site in sites:
        out[site.kind] = out.get(site.kind, 0) + 1
    return dict(sorted(out.items()))


UNSEEN = "unseen:"


def _is_unseen(key: object) -> bool:
    """Tell if an entry names a rule that this tool cannot see: `unseen:` and then its place."""
    return isinstance(key, str) and key.startswith(UNSEEN) and len(key) > len(UNSEEN)


def unseen(census: dict) -> int:
    """Count the entries of a census file for a rule that this tool cannot see."""
    return sum(1 for item in census.get("entries", []) if _is_unseen(item.get("engine_source")))


def check_census(census: dict, sites: list[Site]) -> list[str]:
    """Give one line for each fault of a census file against the sites of its scope."""
    named = [item.get("engine_source") for item in census.get("entries", []) + census.get("exclusions", [])]
    wanted = {s.key for s in sites}
    more = {key for key in named if _is_unseen(key)}
    faults = [f"missing: {key}" for key in sorted(wanted - set(named), key=str)]
    faults += [f"not a site of this scope: {key}" for key in sorted({str(k) for k in named} - wanted - more)]
    faults += [f"named {named.count(key)} times: {key}" for key in sorted(wanted | more) if named.count(key) > 1]
    faults += [f"an exclusion cannot name a rule that the tool cannot see: {item.get('id')!r}"
               for item in census.get("exclusions", []) if _is_unseen(item.get("engine_source"))]
    for item in census.get("entries", []):
        if not item.get("id") or bool(item.get("page")) == bool(item.get("no_place_here")):
            faults.append(f"an entry needs an id and one of page, no_place_here: {item.get('id')!r}")
    faults += [f"an exclusion needs an id and a reason: {item.get('id')!r}"
               for item in census.get("exclusions", []) if not item.get("id") or not item.get("reason")]
    return faults


# --------------------------------------------------------------------------- the example runner

CLOCK = "2026-12-24T06:00:00Z"
_ENGINE_ID = re.compile(r"\b(PE|AV)-\d+\b")


def normalize(value: object) -> object:
    """Replace the frozen time and the ids that the engine gave, in every text of a result."""
    if isinstance(value, str):
        return _ENGINE_ID.sub(r"\1-<n>", value.replace(CLOCK, "<time>"))
    if isinstance(value, list):
        return [normalize(item) for item in value]
    if isinstance(value, dict):
        return {key: normalize(item) for key, item in value.items()}
    return value


def contains(have: object, want: object) -> bool:
    """Tell if `want` is inside `have`: each key of a wanted dict, each item of a wanted list."""
    if isinstance(want, dict):
        return isinstance(have, dict) and all(k in have and contains(have[k], v) for k, v in want.items())
    if isinstance(want, list):
        return isinstance(have, list) and all(any(contains(h, w) for h in have) for w in want)
    return type(have) is type(want) and have == want


def _errors_of(result: dict) -> str:
    texts = [str(result.get("error") or "")]
    texts += [str(item.get("error") or "") for item in result.get("items") or [] if isinstance(item, dict)]
    return "\n".join(texts)


def check_result(result: dict, expect: dict) -> list[str]:
    result = normalize(result)  # type: ignore[assignment]
    faults = []
    if "ok" in expect and result.get("ok") is not expect["ok"]:
        faults.append(f"ok is {result.get('ok')!r}, not {expect['ok']!r}")
    faults += [f"the error does not hold {text!r}" for text in expect.get("error_has", [])
               if text not in _errors_of(result)]
    if "result" in expect and not contains(result, expect["result"]):
        faults.append("the result does not hold the expected part")
    return faults


def check_rows(conn, checks: list[dict]) -> list[str]:  # noqa: ANN001
    """Check `{"table", "where", "count"}` and `{"table", "where", "has"}` against the open store."""
    faults = []
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type IN ('table', 'view')")}
    for check in checks:
        table, where = check["table"], check.get("where", {})
        columns = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")} if table in tables else set()
        if not columns or not set(where) | set(check.get("has", {})) <= columns:
            faults.append(f"no such table or column in {check}")
            continue
        clause = " AND ".join(f"{col} IS ?" for col in where) or "1 = 1"
        rows = conn.execute(f"SELECT * FROM {table} WHERE {clause}", list(where.values())).fetchall()
        names = [d[0] for d in conn.execute(f"SELECT * FROM {table} LIMIT 0").description]
        if "count" in check and len(rows) != check["count"]:
            faults.append(f"{table} {where}: {len(rows)} rows, not {check['count']}")
        if "has" in check:
            row = normalize(dict(zip(names, rows[0]))) if len(rows) == 1 else None
            if row is None or not contains(row, check["has"]):
                faults.append(f"{table} {where}: no single row with {check['has']}")
    return faults


def run_example(example: dict, built: dict[str, Path]) -> list[str]:
    """Run one example on a fresh copy of its fixture. Give its faults."""
    _, srv = _engine()
    import fixtures  # noqa: PLC0415  (beside this file)
    name = example.get("fixture", "empty")
    with tempfile.TemporaryDirectory() as tmp:
        if name not in built:
            folder = Path(tempfile.mkdtemp(prefix="census-fixture-"))
            if name == "empty":
                with fixtures._package(folder, "empty", "An empty package"):
                    pass
            else:
                fixtures.ALL[name](folder)
            built[name] = folder / name
        shutil.copytree(built[name], Path(tmp) / name)
        saved = (srv.PACKAGE_ROOT, srv._now)
        srv.PACKAGE_ROOT, srv._now = Path(tmp), (lambda: CLOCK)
        try:
            fixtures._must(srv.package_open(name))
            steps = example["steps"]
            for step in steps[:-1]:
                fixtures._must(srv.TOOLS[step["tool"]][0](**step.get("args", {})))
            faults = [f"before: {f}" for f in check_rows(srv._CURRENT.conn, example.get("before", []))]
            result = srv.TOOLS[steps[-1]["tool"]][0](**steps[-1].get("args", {}))
            faults += check_result(result, example.get("expect", {}))
            if srv._CURRENT is not None:
                faults += [f"after: {f}" for f in check_rows(srv._CURRENT.conn, example.get("after", []))]
            return faults
        finally:
            if srv._CURRENT is not None:
                srv.package_close()
            srv.PACKAGE_ROOT, srv._now = saved


def run_file(path: Path, out=sys.stdout) -> int:  # noqa: ANN001
    census = json.loads(path.read_text(encoding="utf-8"))
    built: dict[str, Path] = {}
    failed = ran = 0
    try:
        for entry in census.get("entries", []):
            if "example" not in entry:
                continue
            ran += 1
            faults = run_example(entry["example"], built)
            failed += bool(faults)
            out.write(f"{'FAIL' if faults else 'pass'} {entry['id']}" + "".join(f"\n     {f}" for f in faults) + "\n")
    finally:
        for folder in built.values():
            shutil.rmtree(folder.parent, ignore_errors=True)
    out.write(f"{ran} examples, {failed} failed, {len(census.get('entries', [])) - ran} entries with no example\n")
    return 1 if failed else 0


# --------------------------------------------------------------------------- the command line

def main(argv: list[str]) -> int:
    out = sys.stdout
    if argv[:1] == ["scope"]:
        text = json.dumps(build_scope(), ensure_ascii=False, indent=2) + "\n"
        SCOPE_FILE.write_bytes(text.encode("utf-8"))
        out.write(f"wrote {SCOPE_FILE.relative_to(REPO).as_posix()}\n")
        return 0
    if argv[:1] == ["count"] and len(argv) in (2, 3):
        sites = scope_sites(load_scope(), argv[1])
        for site in sites:
            out.write(f"{site.key}\t{site.kind}\t{site.function}\n")
        out.write(f"{argv[1]}: {len(sites)} sites {json.dumps(totals(sites))}\n")
        if len(argv) == 2:
            return 0
        census = json.loads(Path(argv[2]).read_text(encoding="utf-8"))
        faults = check_census(census, sites)
        out.write(f"entries for a rule that this tool cannot see: {unseen(census)}\n")
        out.write("".join(f"FAULT {fault}\n" for fault in faults) or "the census file covers each site one time\n")
        return 1 if faults else 0
    if argv[:1] == ["run"] and len(argv) == 2:
        return run_file(Path(argv[1]))
    out.write(__doc__ or "")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
