#!/usr/bin/env python3
"""The one-command deterministic gate (plan 013/B10; re-based for v4 by plan 031) —
stdlib only.

CI job 1 runs exactly `python check.py`, so local and CI cannot drift. Gates run
in order and stop at the first failure with the failing command echoed:

  suites    — every unit/contract suite under tests/
  lint      — every tracked *.json parses; the entity_types registry, the
              entity-type->table map, and the DDL agree; the registry's Always
              class stays in sync with the artifact catalog; version/CHANGELOG/
              README/migration/pin invariants hold
  canonical — load+dump of the committed v4 demo package is byte-identical
              (the guard against W-V2-5 git churn)
  evals     — the deterministic eval runner passes on the shipped sample fixture

The v1 validator + goldens gate was retired with v1 ingestion (plan 031): old
Keystone markdown packages migrate under tamheed 3.2.1 first, then v3→v4.

`python check.py <gate> [<gate> ...]` runs a subset. New suites register in
SUITES here, nowhere else.
"""
from __future__ import annotations

import fnmatch
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent

SUITES = [
    "tests/test_db_roundtrip.py",
    "tests/test_store_migrations.py",
    "tests/test_mcp_contract.py",
    "tests/test_migrate_v3to4.py",
    "tests/test_adopt_sample.py",
    "tests/test_export_html.py",
    "tests/test_slate.py",
    "tests/test_slate_rounds.py",
    "tests/test_standup.py",
    "tests/test_resume_hook.py",
    "tests/test_eval_runner.py",
    "tests/test_scratch_diff.py",
    "tests/test_check_lints.py",
    "tests/test_user_guide.py",
    "tests/test_ste_lint.py",
    "tests/test_tamheed_md.py",
]

# Lint 14 (plan 181, R26): the plain-English roster. A rostered file has zero hard findings at
# every commit. (glob, mode, lang, rules skipped for that file). The rewrite waves (plans
# 184-188) move their globs from _STE_PENDING to here; the last wave leaves _STE_PENDING empty.
_STE_SURFACES = (
    ("plugins/tamheed/references/vocabulary.md", "strict", "en", ("vocabulary",)),
    # wave 1 (plan 184): the engine's runtime strings
    ("plugins/tamheed/server/*.py", "strict", "en", ()),
    ("plugins/tamheed/db/*.py", "strict", "en", ()),
    ("plugins/tamheed/scripts/*.py", "strict", "en", ()),
    ("check.py", "strict", "en", ()),
    ("evals/*.py", "strict", "en", ()),
    ("docs/guide/build.py", "strict", "en", ()),
    ("docs/guide/extract.py", "strict", "en", ()),
    ("docs/guide/render.py", "strict", "en", ()),
    ("docs/guide/diagrams.py", "strict", "en", ()),
    # wave 2 (plan 185): the 27 skills
    ("plugins/tamheed/skills/*/SKILL.md", "strict", "en", ()),
    # wave 3 (plan 186): references, templates, the stock README (agent-facing, strict);
    # the server README, CANONICAL and the assets README (human-facing, flavored)
    ("plugins/tamheed/references/*.md", "strict", "en", ()),
    ("plugins/tamheed/templates/*.md", "strict", "en", ()),
    ("plugins/tamheed/prompts/README.md", "strict", "en", ()),
    ("plugins/tamheed/server/README.md", "flavored", "en", ()),
    ("plugins/tamheed/db/CANONICAL.md", "flavored", "en", ()),
    ("plugins/tamheed/assets/README.md", "flavored", "en", ()),
    # wave 4a (plan 187): the human docs, the root files, the lab and evals READMEs (flavored)
    ("README.md", "flavored", "en", ()),
    ("SECURITY.md", "flavored", "en", ()),
    ("CLAUDE.md", "flavored", "en", ()),
    ("CONTRIBUTING.md", "flavored", "en", ()),
    ("docs/*.md", "flavored", "en", ()),
    ("lab/README.md", "flavored", "en", ()),
    ("evals/README.md", "flavored", "en", ()),
    # wave 4b (plan 188): the guide's prose, read by import (every entry, EN and AR), flavored
    ("docs/guide/content.py", "flavored", "en+ar", ()),
    # the current field brief (plan 190): by explicit path, under the exempt plans/ prefix
    ("plans/briefs/acmp-6.5.0.md", "strict", "en", ()),
    ("plans/briefs/jisr-6.5.0.md", "strict", "en", ()),
    ("plans/briefs/acmp-6.6.0.md", "strict", "en", ()),
    ("plans/briefs/jisr-6.6.0.md", "strict", "en", ()),
    ("plans/briefs/acmp-6.7.0.md", "strict", "en", ()),
    ("plans/briefs/jisr-6.7.0.md", "strict", "en", ()),
    ("plans/briefs/acmp-6.8.0.md", "strict", "en", ()),
    ("plans/briefs/jisr-6.8.0.md", "strict", "en", ()),
    ("plans/briefs/acmp-6.9.0.md", "strict", "en", ()),
    ("plans/briefs/jisr-6.9.0.md", "strict", "en", ()),
    # plan 264: the Markdown export tool. Its Python and its instruction pages are read by a
    # builder's agent (strict). Its README is for a person (flavored, placed first).
    ("tamheed_md/README.md", "flavored", "en", ()),
    ("tamheed_md/*.py", "strict", "en", ()),
    ("tamheed_md/*.md", "strict", "en", ()),
)
_STE_PENDING: tuple[str, ...] = ()  # every wave has landed (R26: the last wave leaves it empty)
# Never linted: the linter's own messages name rejected words; a verbatim license; the lab's
# deliberately flawed brief, its dated beats and its seeded code; eval fixtures; dated records;
# the stock history (it quotes old releases); generated samples; the tests; dot-directories.
_STE_EXEMPT_PATHS = frozenset({
    "plugins/tamheed/server/ste_lint.py", "plugins/tamheed/THIRD-PARTY-NOTICES.md",
    "lab/brief.md", "lab/scenario.md", "evals/evals.json", "CHANGELOG.md",
    "plugins/tamheed/prompts/stock-history.json",
})
_STE_EXEMPT_PREFIXES = ("lab/seed/", "plans/", "docs/adr/", "docs/history/",
                        "evals/sample-results/", "generated-samples/", "tests/")


def _ste_lint_guide_prose(path: Path, mode: str, vocab, ste_lint) -> tuple[list[dict], int]:
    """docs/guide/content.py holds the guide's prose as TEXT[id][lang]. Each entry is Markdown
    prose, linted under its own language (AR: the semicolon and length rules), and a finding is
    labelled `content.py:<id>.<lang>`. Imported from the copy under test, never the live tree."""
    import importlib.util  # noqa: PLC0415
    spec = importlib.util.spec_from_file_location("tamheed_guide_content", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    findings: list[dict] = []
    words = 0
    for cid, entry in module.TEXT.items():
        for lang in ("en", "ar"):
            label = f"docs/guide/{path.name}:{cid}.{lang}"
            blocks = ste_lint.extract_markdown_prose(entry.get(lang) or "", filename=label)
            words += ste_lint.word_count(blocks)
            findings += ste_lint.lint_blocks(blocks, mode=mode, lang=lang, vocab=vocab, filename=label)
    return findings, words


def _ste_scope(repo: Path) -> list[str]:
    """Every prose file the plain-English lint must place: rglob, never git ls-files."""
    out = []
    for pattern in ("*.md", "*.py"):
        for p in repo.rglob(pattern):
            parts = p.relative_to(repo).parts
            if any(part.startswith(".") or part == "__pycache__" for part in parts):
                continue
            rel = "/".join(parts)
            if rel in _STE_EXEMPT_PATHS or rel.startswith(_STE_EXEMPT_PREFIXES):
                continue
            out.append(rel)
    # a surface rostered by its exact path is in scope even under an exempt prefix (the brief)
    for pattern, *_ in _STE_SURFACES:
        if (repo / pattern).is_file() and pattern not in out:
            out.append(pattern)
    return sorted(out)

V4_DEMO_DATA = REPO / "generated-samples" / "support-triage-agent-v2" / "data"


def fail(reason: str, cmd: list[str] | None = None) -> None:
    print(f"\nCHECK FAILED: {reason}")
    if cmd:
        print(f"reproduce: {' '.join(cmd)}")
    sys.exit(1)


def run(args: list[str], expected: int = 0) -> None:
    cmd = [sys.executable, *args]
    print(f"$ python {' '.join(args)}", flush=True)
    code = subprocess.run(cmd, cwd=REPO).returncode
    if code != expected:
        fail(f"exit {code}, expected {expected}", cmd)


# ------------------------------------------------------------------ gates

def gate_suites() -> None:
    for suite in SUITES:
        run([suite])


def gate_lint() -> None:
    # 1) every tracked *.json parses
    try:
        out = subprocess.run(["git", "ls-files", "-z", "--", "*.json"], cwd=REPO,
                             capture_output=True, text=True, check=True).stdout
        tracked = [p for p in out.split("\0") if p]
    except (OSError, subprocess.CalledProcessError):
        tracked = [str(p.relative_to(REPO)) for p in REPO.rglob("*.json")
                   if ".git" not in p.parts]
    for rel in tracked:
        try:
            json.loads((REPO / rel).read_text(encoding="utf-8"))
        except ValueError as exc:
            fail(f"unparseable JSON: {rel}: {exc}")
    print(f"lint: {len(tracked)} tracked JSON file(s) parse")

    # 2) v2 sync: entity_types registry rows <-> entity-type->table map <-> DDL
    sys.path.insert(0, str(REPO / "plugins" / "tamheed" / "server"))
    sys.path.insert(0, str(REPO / "plugins" / "tamheed" / "db"))
    import store  # noqa: PLC0415
    import tamheed_server as srv  # noqa: PLC0415
    registry = {row[0] for row in srv.BASELINE_ENTITY_TYPES}
    mapped = set(srv.ENTITY_TABLES) - {"trace-edge", "omission"}  # write-only surfaces
    if registry != mapped:
        fail("entity_types registry <-> ENTITY_TABLES drift: "
             f"registry-only={sorted(registry - mapped)}, map-only={sorted(mapped - registry)}")
    conn = store.connect()
    ddl_tables = {name for (name,) in conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table'")}
    conn.close()
    missing = set(srv.ENTITY_TABLES.values()) - ddl_tables
    if missing:
        fail(f"ENTITY_TABLES names tables absent from the DDL: {sorted(missing)}")
    db_dir = REPO / "plugins" / "tamheed" / "db"
    if (db_dir / "schema.sql").read_bytes() != (db_dir / "migrations" / "001_init.sql").read_bytes():
        fail("schema.sql is no longer byte-identical to migrations/001_init.sql — "
             "new DDL goes in an append-only migrations/NNN >= 002, never in either twin")
    print(f"lint: v2 registry ({len(registry)} types) <-> table map <-> DDL in sync,"
          " schema.sql == 001_init.sql")

    # 3) Always-class sync (plan 031, replacing the retired v1 mirror lint): every
    #    Always type in the live registry (BASELINE_ENTITY_TYPES — what G-SET
    #    enforces) must be named in the artifact catalog — the enforcing surface and
    #    the teaching surface move together.
    refs = REPO / "plugins" / "tamheed" / "references"
    catalog = (refs / "artifact-catalog.md").read_text(encoding="utf-8")
    always = [tid for tid, _, _, gclass in srv.BASELINE_ENTITY_TYPES
              if gclass == "Always"]
    stale = [tid for tid in always if tid not in catalog]
    if stale:
        fail(f"Always entity types missing from artifact-catalog.md: {stale}")
    print(f"lint: registry Always class ({len(always)} types) <-> artifact catalog in sync")

    # 4) version sync (plan 017/C16): the version string that travels with the installed
    #    bundle IS the version as far as every user and field report is concerned — it must
    #    match the newest CHANGELOG release heading (the v2.0.0 release shipped with
    #    plugin.json still saying 1.0.0; this makes that skew structurally impossible).
    plugin_ver = json.loads(
        (REPO / "plugins" / "tamheed" / ".claude-plugin" / "plugin.json")
        .read_text(encoding="utf-8"))["version"]
    heading = re.search(r"^## \[(\d+\.\d+\.\d+)\]",
                        (REPO / "CHANGELOG.md").read_text(encoding="utf-8"), re.M)
    newest = heading.group(1) if heading else None
    if plugin_ver != newest:
        fail(f"version skew: plugin.json={plugin_ver} vs newest CHANGELOG release={newest}"
             " — bump both together (plan 017 W8)")
    print(f"lint: plugin.json {plugin_ver} == newest CHANGELOG release")

    changelog = (REPO / "CHANGELOG.md").read_text(encoding="utf-8")

    # 5) CHANGELOG ordering (plan 027): lint 4 trusts the FIRST heading to be the
    #    newest — that trust was never checked. Releases must be strictly descending.
    versions = [tuple(int(p) for p in m.groups()) for m in
                re.finditer(r"^## \[(\d+)\.(\d+)\.(\d+)\]", changelog, re.M)]
    for newer, older in zip(versions, versions[1:]):
        if newer <= older:
            fail("CHANGELOG releases not newest-first: "
                 f"{'.'.join(map(str, newer))} appears above {'.'.join(map(str, older))}")
    print(f"lint: CHANGELOG {len(versions)} releases strictly newest-first")

    # 6) the MCP SDK pin (plan 027, guards C33): SDK 2.0.0 removed mcp.server.fastmcp
    #    and the unbounded dep broke every fresh resolve — the bound must never widen
    #    silently (the deliberate mcpserver port is the only sanctioned path).
    server_head = "\n".join(
        (REPO / "plugins" / "tamheed" / "server" / "tamheed_server.py")
        .read_text(encoding="utf-8").splitlines()[:15])
    if not re.search(r'dependencies = \["mcp>=[0-9.]+,<2"\]', server_head):
        fail("PEP 723 mcp pin missing or widened in tamheed_server.py — this build"
             " requires mcp<2 (C33). Port serve() to mcp.server.mcpserver before"
             " you touch the bound")
    print("lint: PEP 723 mcp pin bounded (<2)")

    # 7) migrations are announced (plan 027): every shipped schema migration must be
    #    named somewhere in the CHANGELOG — a migration without a release note is how
    #    an operator meets a schema change unwarned.
    unannounced = sorted(
        p.name for p in
        (REPO / "plugins" / "tamheed" / "db" / "migrations").glob("[0-9]*.sql")
        if p.name != "001_init.sql" and p.name not in changelog)
    if unannounced:
        fail(f"schema migration(s) never mentioned in CHANGELOG.md: {unannounced}")
    print("lint: every migration (002+) is named in the CHANGELOG")

    # 8) README freshness (plan 030, maintainer contract): the documentation READMEs
    #    are updated with EVERY release — each must carry the current version string,
    #    so a release that skips one fails the gate (the version-sync-lint precedent).
    surfaces = ("README.md", "plugins/tamheed/server/README.md",
                "plugins/tamheed/prompts/README.md", "plugins/tamheed/skills/tamheed/SKILL.md",
                "plugins/tamheed/references/artifact-catalog.md",
                "index.html")  # the generated user guide: rebuild with docs/guide/build.py
    for rel in surfaces:
        if plugin_ver not in (REPO / rel).read_text(encoding="utf-8"):
            fail(f"{rel} does not mention the current version {plugin_ver} — the"
                 " READMEs are updated with every release (plan 030)")
    print(f"lint: all {len(surfaces)} version-stamped surfaces carry v{plugin_ver}")

    # 9) the teaching surface (plan 032): prompts/templates may only teach vocabulary
    #    the engine has, and the stock history must be CURRENT — a release that
    #    changes a stock prompt without appending its body cannot ship.
    prompts_dir = REPO / "plugins" / "tamheed" / "prompts"
    history = json.loads((prompts_dir / "stock-history.json").read_text(encoding="utf-8"))
    stale_hist = [p.name for p in sorted(prompts_dir.glob("*.md"))
                  if p.read_text(encoding="utf-8")
                  not in history.get(p.name, {}).values()]
    if stale_hist:
        fail(f"stock-history.json is missing the CURRENT body of: {stale_hist}."
             " Append each changed stock prompt's body under the release version"
             " (plan 032: the history makes divergence classifiable)")
    print(f"lint: stock history current ({len(history)} files,"
          f" {sum(len(v) for v in history.values())} bodies)")

    # Plan 033: the teaching surface is the WHOLE bundle prose — every references
    # file and every template, not just prompts + 4 templates (the unlinted zone is
    # where the v4 audit found all the rot).
    teaching = {f"prompts/{p.name}": (REPO / "plugins" / "tamheed" / "prompts" / p.name)
                .read_text(encoding="utf-8")
                for p in sorted(prompts_dir.glob("*.md"))}
    for p in sorted((REPO / "plugins" / "tamheed" / "templates").glob("*.md")):
        teaching[f"templates/{p.name}"] = p.read_text(encoding="utf-8")
    for p in sorted(refs.glob("*.md")):
        teaching[f"references/{p.name}"] = p.read_text(encoding="utf-8")
    # Plan 114 (v5): the front door lives at skills/tamheed/SKILL.md (a plugin with a
    # skills/ directory loads no root SKILL.md); every other skill is a teaching file too.
    skills_dir = REPO / "plugins" / "tamheed" / "skills"
    for p in sorted(skills_dir.glob("*/SKILL.md")):
        teaching[f"skills/{p.parent.name}/SKILL.md"] = p.read_text(encoding="utf-8")
    FRONT_DOOR = "skills/tamheed/SKILL.md"
    relations = set(srv.RELATION_RULES) | {"relates_to"}
    # The gate rosters form a CLOSED TRIANGLE with references/quality-gates.md
    # (plan 033): mechanical (engine GATE_NAMES) + judgment + warn tiers; every
    # roster name must appear in the doc, and every G-* token in the doc must be in
    # a roster tier — a gate added to either side alone fails the release.
    judgment_gates = {"G-INJECT", "G-CONFLICT", "G-EXEC", "G-HANDOFF", "G-OQ"}
    warn_gates = {"G-ASM-VISIBLE", "G-CLAIM", "G-RISK", "G-COUPLING", "G-BLOAT",
                  "G-CMD-THIN"}
    qg = (refs / "quality-gates.md").read_text(encoding="utf-8")
    if missing_qg := sorted(g for g in (judgment_gates | warn_gates) if g not in qg):
        fail(f"gate(s) {missing_qg} in the lint roster but not defined in"
             " references/quality-gates.md — the rosters and the gate doc move together")
    allowed_gates = set(srv.GATE_NAMES) | judgment_gates | warn_gates
    if undoc := sorted(t for t in set(re.findall(r"\bG-[A-Z][A-Z-]+\b", qg))
                       if t.rstrip("-") not in allowed_gates):
        fail(f"quality-gates.md defines gate(s) {undoc} that are in NO roster tier —"
             " add to GATE_NAMES / judgment / warn deliberately, never by prose alone")
    # (name, scope) — 'all' = every teaching file; 'prompts+templates' spares the
    # references, which legitimately DISCUSS retirements; any line explicitly framed
    # as retired/deleted/renamed history is exempt everywhere.
    blacklist = [("binds_to", "all"), ("milestones-reached", "all"),
                 ('"status":', "all"), ("PRM-", "prompts+templates"),
                 ("PASS/FAIL", "prompts"),
                 ("tamheed:note v3", "all"),  # marker bumped to v4 (plan 035)
                 ("tamheed:note v4", "all"),  # and to v5 (plan 116)
                 ("tamheed:note v5", "all"),  # and to v6 (plan 184)
                 ("tamheed:note v6", "all")]  # and to v7 (plan 193)
    _hist = re.compile(r"retired|deleted|renamed|blacklist|historical", re.I)
    problems = []
    for rel, text in teaching.items():
        for tok in set(re.findall(r"\bG-[A-Z][A-Z-]+\b", text)):
            if tok.rstrip("-") not in allowed_gates:
                problems.append(f"{rel}: unknown gate {tok!r}")
        for line in text.splitlines():
            if "event_type" in line:
                for tok in re.findall(r"[\"'`]([a-z][a-z-]+)[\"'`]", line):
                    if tok in {"event-type", "event_type"}:
                        continue
                    if "-" in tok and tok not in srv.PE_EVENT_TYPES:
                        problems.append(f"{rel}: unknown event_type {tok!r}")
        for tok in set(re.findall(r"`(scope_[a-z_]+)`?", text)):
            if tok not in relations:
                problems.append(f"{rel}: unknown relation {tok!r}")
        for name, scope in blacklist:
            # a scenario or discipline skill is prompt-shaped teaching (plan 114)
            promptish = rel.startswith("prompts/") or (rel.startswith("skills/") and rel != FRONT_DOOR)
            if scope == "prompts" and not promptish:
                continue
            if scope == "prompts+templates" and rel.startswith("references/"):
                continue
            if scope == "prompts+templates" and rel == FRONT_DOOR:
                continue
            for line in text.splitlines():
                if name in line and not _hist.search(line):
                    problems.append(f"{rel}: retired/wrong vocabulary {name!r}"
                                    f" ({line.strip()[:60]!r})")
                    break
    if problems:
        fail("teaching-surface vocabulary drift (plans 032-033):\n  "
             + "\n  ".join(problems))
    print(f"lint: teaching surface ({len(teaching)} files) speaks only engine vocabulary")

    # 10) dead references (plan 033): every relative markdown link and backticked
    #     path token in the NON-TEMPLATE bundle prose must resolve. templates/ and
    #     prompts/ are excluded — their paths describe the GENERATED package
    #     (intentional output content, per CLAUDE.md) — and so is
    #     references/generated-structure.md, which describes that same tree.
    link_files = {f"references/{p.name}": p for p in sorted(refs.glob("*.md"))
                  if p.name != "generated-structure.md"}
    for p in sorted(skills_dir.glob("*/SKILL.md")):
        link_files[f"skills/{p.parent.name}/SKILL.md"] = p
    link_files["server/README.md"] = REPO / "plugins" / "tamheed" / "server" / "README.md"
    link_files["db/CANONICAL.md"] = REPO / "plugins" / "tamheed" / "db" / "CANONICAL.md"
    path_token = re.compile(
        r"\]\(([^)#\s]+?)\)|`([A-Za-z0-9_./-]+/[A-Za-z0-9_.-]+\.(?:md|json|sql|py))`")
    dead = []
    for rel, path in link_files.items():
        base = path.parent
        for m in path_token.finditer(path.read_text(encoding="utf-8")):
            target = (m.group(1) or m.group(2) or "").split("#")[0]
            if (not target or target.startswith(("http", "mailto:"))
                    or "<" in target or "{" in target or "*" in target
                    or target.startswith("data/")):
                continue
            bundle = REPO / "plugins" / "tamheed"  # bundle-relative refs are legal in-bundle
            if not ((base / target).exists() or (REPO / target).exists()
                    or (bundle / target).exists()):
                dead.append(f"{rel}: {target}")
    if dead:
        fail("dead path references in bundle prose (plan 033):\n  " + "\n  ".join(dead))
    print(f"lint: no dead path references across {len(link_files)} bundle prose files")

    # 11) the necessary template copies stay synced (plan 033): generated packages
    #     cannot link back into the bundle, so these templates CARRY governance
    #     content — and must carry it correctly.
    gov = (refs / "governance.md").read_text(encoding="utf-8")
    gov_rows = {(m.group(1).strip(), m.group(2).strip()) for m in re.finditer(
        r"^\| ([^|]+) \| (`[^`]+`[^|]*) \| [a-z_ /()+-]+ \|$", gov, re.M)}
    naming = (REPO / "plugins" / "tamheed" / "templates" /
              "naming-conventions.template.md").read_text(encoding="utf-8")
    missing_rows = sorted(fmt for _e, fmt in gov_rows
                          if fmt.split("`")[1] not in naming)
    if missing_rows:
        fail(f"naming-conventions.template.md is missing governance identifier"
             f" format(s): {missing_rows} — the template is a necessary copy and"
             " moves with references/governance.md")
    gov_tpl = (REPO / "plugins" / "tamheed" / "templates" /
               "governance.template.md").read_text(encoding="utf-8")
    for needle in ("Implemented", "Review", "scope_adds", "relates_to",
                   "learned_from", "amends", "carries", "retire", "expect_unchanged"):
        if needle not in gov_tpl:
            fail(f"governance.template.md lacks {needle!r} — the template is a"
                 " necessary copy and moves with references/governance.md")
    print("lint: template governance copies in sync")

    # 12) the skills lint (plan 114, v5): every plugin skill is invoked by its folder name,
    #     so the frontmatter must agree with it; a body past 500 lines is what the harness
    #     docs warn against; `{package}` is the retired prompt placeholder (a skill reads the
    #     package from the note or $ARGUMENTS); a `${CLAUDE_PLUGIN_ROOT}/...` token is a path
    #     lint 10 cannot see (it skips `{`); and the teaching surface is stack-neutral (front
    #     door principle 9) and never carries a field package's identifiers - an id in a
    #     teaching body reads as a pointer into a store the reader does not have.
    skill_problems = []
    id_re = re.compile(r"\b(?:FR|NFR|CON|INV|ASM|DEP|OQ|DEC|ADR|RISK|HYP|EXP|POC|TEST|KPI|STK"
                       r"|PH|MS|SL|WBS|AC|AV|PE|DEF|DW|GATE|EP|CONV|SC|WVR|DOC|SEC|DIA|GT|LL"
                       r"|SKL|FB|REG|ENT|RPT)-\d+(?:\.\d+)?\b|(?<![\w`])#\d+\b")
    stack_re = re.compile(r"\b(?:Kestrel|TestServer|MediatR|InMemory|EF Core|Dependabot|Playwright"
                          r"|Keycloak|Webex|MinIO|Vitest|Jest|axe|Docker|Kubernetes|Terraform"
                          r"|ACMP|acmp)\b")
    root_tok = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/([A-Za-z0-9_./-]+)")
    for p in sorted(skills_dir.glob("*/SKILL.md")):
        rel, text = f"skills/{p.parent.name}/SKILL.md", p.read_text(encoding="utf-8")
        parts = text.split("---\n")
        front = parts[1] if text.startswith("---\n") and len(parts) >= 3 else ""
        name = re.search(r"^name:\s*(\S+)\s*$", front, re.M)
        if not name or name.group(1) != p.parent.name:
            skill_problems.append(f"{rel}: frontmatter name {name.group(1) if name else None!r}"
                                  f" != folder {p.parent.name!r}")
        if not re.search(r"^description:\s*\S", front, re.M):
            skill_problems.append(f"{rel}: no description in the frontmatter")
        # Plan 120 (v5.1, findings_32 E13): the menu contract. A scenario is operator-invoked
        # (`disable-model-invocation: true` - description out of context, in the `/` menu); a
        # discipline skill is model-invoked (`user-invocable: false` - out of the menu, description
        # in context). Every skill sets exactly one, except the two that take both routes.
        dmi = bool(re.search(r"^disable-model-invocation:\s*true\s*$", front, re.M))
        uinv = bool(re.search(r"^user-invocable:\s*false\s*$", front, re.M))
        both_routes = p.parent.name in {"tamheed", "session-handoff"}
        if both_routes and (dmi or uinv):
            skill_problems.append(f"{rel}: takes both routes - neither flag belongs here")
        elif not both_routes and dmi == uinv:
            skill_problems.append(
                f"{rel}: set exactly one of `disable-model-invocation: true` (a scenario) or"
                f" `user-invocable: false` (a discipline skill) - found {'both' if dmi else 'neither'}")
        if (n := text.count("\n")) > 500:
            skill_problems.append(f"{rel}: {n} lines (keep SKILL.md under 500)")
        if "{package}" in text:
            skill_problems.append(f"{rel}: carries the retired {{package}} placeholder")
        for m in root_tok.finditer(text):
            if not (REPO / "plugins" / "tamheed" / m.group(1)).exists():
                skill_problems.append(f"{rel}: ${{CLAUDE_PLUGIN_ROOT}}/{m.group(1)} does not exist")
        for line in text.splitlines():
            # tamheed's own design record (docs/design-decisions.md) is the one id a
            # teaching body may cite; every other id shape is a pointer into a store
            # the reader does not have.
            if (m := stack_re.search(line)) or (
                    (m := id_re.search(line)) and m.group(0) not in {"ADR-0001"}):
                skill_problems.append(f"{rel}: not stack-neutral / field identifier {m.group(0)!r}"
                                      f" ({line.strip()[:60]!r})")
                break
    if skill_problems:
        fail("skills lint (plan 114):\n  " + "\n  ".join(skill_problems))
    print(f"lint: {len(list(skills_dir.glob('*/SKILL.md')))} plugin skill(s) well-formed,"
          " stack-neutral, placeholder paths resolve, menu contract holds")

    # 13) the binding vocabulary (plan 147, v5.5, R34): two words. A lesson BINDS by its
    #     status, from the write that approves it; the note's roster is what is RENDERED.
    #     The bundle shipped both meanings of "binds" for three releases - governance said
    #     status, one skill said the roster - and the field followed the skill. These are
    #     the shapes that gate BINDING on the emit or the roster. A sentence that gates it
    #     on the operator's word is correct and passes. Scope: the bundle's prose and
    #     engine, and docs/*.md. Out of scope: the stock history (it quotes old releases),
    #     dated records (plans/, CHANGELOG.md), and a blockquote line - a dated correction
    #     quotes the text it corrects.
    #     Plan 152 (v5.6, findings_37): the NEGATED shape too - the field's memory said
    #     approving a lesson "does NOT bind it" until the emit, and the shapes above passed
    #     it. A negation of BIND followed, inside its own clause (the window stops at a full
    #     stop, a semicolon and a colon), by the emit, the note or the roster.
    blurred = re.compile(
        r"binds? nothing until the emit|BINDS only once|needs to bind every session"
        r"|[Ww]hat binds (?:a|every) session is the[^.]{0,40}roster|roster of what binds"
        r"|(?:(?:does|do|did|will|would|can)\s+(?:not|NOT)|(?:doesn|don|didn|won)['’]t|never)"
        r"\s+bind\b[^.;:]{0,80}?\b(?:emit|handoff_emit|note|roster|rendered|pinn)")
    bundle_root = REPO / "plugins" / "tamheed"
    vocab_files = sorted(
        p for p in list(bundle_root.rglob("*.md")) + list(bundle_root.rglob("*.py"))
        + list((REPO / "docs").glob("*.md"))
        if "__pycache__" not in p.parts)
    vocab_problems = []
    for p in vocab_files:
        prose = " ".join(" ".join(
            line for line in p.read_text(encoding="utf-8").splitlines()
            if not line.lstrip().startswith(">")).split())
        for m in blurred.finditer(prose):
            vocab_problems.append(f"{p.relative_to(REPO).as_posix()}: {m.group(0)!r}")
    if vocab_problems:
        fail("binding vocabulary (plan 147): the status BINDS, the note's roster is what is"
             " RENDERED - say which one a sentence means:\n  " + "\n  ".join(vocab_problems))
    print(f"lint: binding vocabulary ({len(vocab_files)} files) keeps the two words apart")

    # 14) plain English (plan 181, ASD-STE100): every rostered prose surface passes the structural rules at baseline 0
    #     - no semicolon, no sentence over 25 words, no phrasal verb, no nominalization, no
    #     marketing adjective, no dangling conjunction, no word references/vocabulary.md rejects
    #     (hard under strict, advisory under flavored). The roster grows one rewrite wave at a
    #     time (R26): a prose file is rostered, pending or exempt, and a file in none of the three
    #     fails the lint. Scope is rglob minus the exempt set, never git ls-files (the lint test
    #     runs the gate on a copy without .git). Passive voice and compound tenses are advisory.
    #     Hedges (may, might, could) are never flagged: confidence is content.
    sys.path.insert(0, str(REPO / "plugins" / "tamheed" / "server"))
    import ste_lint  # noqa: PLC0415
    ste_vocab = ste_lint.load_vocabulary(REPO / "plugins" / "tamheed" / "references" / "vocabulary.md")
    ste_scope = _ste_scope(REPO)
    rostered: dict[str, tuple] = {}
    for pattern, mode, lang, skipped in _STE_SURFACES:
        for rel in ste_scope:
            if fnmatch.fnmatchcase(rel, pattern):
                rostered.setdefault(rel, (mode, lang, skipped))
    pending = [rel for rel in ste_scope if rel not in rostered
               and any(fnmatch.fnmatchcase(rel, g) for g in _STE_PENDING)]
    unplaced = [rel for rel in ste_scope if rel not in rostered and rel not in pending]
    if unplaced:
        fail("plain English (plan 181): every prose file is rostered, pending or exempt -"
             " these are in none of the three:\n  " + "\n  ".join(unplaced))
    ste_problems: list[str] = []
    ste_words = 0
    ste_advisory: Counter = Counter()
    ste_markers = 0
    for rel, (mode, lang, skipped) in rostered.items():
        if rel == "docs/guide/content.py":  # prose by import: every entry, EN and AR (plan 188)
            findings, words = _ste_lint_guide_prose(REPO / rel, mode, ste_vocab, ste_lint)
        else:
            findings, words = ste_lint.lint_path(REPO / rel, mode=mode, lang=lang, vocab=ste_vocab,
                                                 skip_rules=skipped)
        ste_words += words
        ste_markers += len(re.findall(r"(?:<!--|#)\s*ste:allow\b", (REPO / rel).read_text(encoding="utf-8")))
        for f in findings:
            if f["level"] == ste_lint.HARD:
                where = f["file"] if rel == "docs/guide/content.py" else f"{rel}:{f['line']}"
                ste_problems.append(f"{where} {f['rule']}: {f['message']} [{f['match']}]")
            else:
                ste_advisory[f["rule"]] += 1
    if ste_problems:
        fail("plain English (plan 181): hard findings on rostered surfaces (baseline 0):\n  "
             + "\n  ".join(ste_problems))
    advisory_line = " ".join(f"{k}={v}" for k, v in sorted(ste_advisory.items())) or "none"
    print(f"lint: plain English ({len(rostered)} files, {ste_words} words) 0 hard,"
          f" advisory {advisory_line}, allow markers={ste_markers},"
          f" pending {len(pending)} surfaces")

    # 15) the slate caps (plan 257, R150): references/slate.md names every cap of the slate code with its value
    #     - so an agent reads a cap before the export refuses a spec (the field met the 8000 cap
    #     only as a refusal). A caps line is `| `<code name>` | <number> | ... |`. A cap of the
    #     code that the table lacks, a value that differs, and a line for a cap the code does not
    #     have all fail.
    import slate as slate_code  # noqa: PLC0415
    import slate_answers  # noqa: PLC0415
    import slate_rows  # noqa: PLC0415
    code_caps = (dict(slate_code.CAPS)
                 | {n: v for n, v in vars(slate_code).items() if n.startswith("MAX_")}
                 | {"MAX_NAMED": slate_rows.MAX_NAMED, "MAX_DROPPED": slate_answers.MAX_DROPPED})
    slate_doc = (REPO / "plugins" / "tamheed" / "references" / "slate.md").read_text(encoding="utf-8")
    doc_caps = {name: int(value) for name, value
                in re.findall(r"^\| `([A-Za-z_]+)` \| (\d+) \|", slate_doc, re.M)}
    cap_problems = ([f"{n}: the table lacks it (the code says {v})"
                     for n, v in sorted(code_caps.items()) if n not in doc_caps]
                    + [f"{n}: the table says {doc_caps[n]}, the code says {v}"
                       for n, v in sorted(code_caps.items()) if n in doc_caps and doc_caps[n] != v]
                    + [f"{n}: the code has no such cap" for n in sorted(set(doc_caps) - set(code_caps))])
    if cap_problems:
        fail("slate caps (plan 257): references/slate.md's caps table and the code differ:\n  "
             + "\n  ".join(cap_problems))
    print(f"lint: slate caps ({len(code_caps)} caps) match references/slate.md")


def gate_canonical() -> None:
    sys.path.insert(0, str(REPO / "plugins" / "tamheed" / "db"))
    import store  # noqa: PLC0415
    conn = store.load(V4_DEMO_DATA)
    with tempfile.TemporaryDirectory() as tmp:
        store.dump(conn, tmp)
        dumped = {p.name: p.read_bytes() for p in Path(tmp).glob("*.jsonl")}
    conn.close()
    committed = {p.name: p.read_bytes() for p in V4_DEMO_DATA.glob("*.jsonl")}
    if set(dumped) != set(committed):
        fail("canonical round-trip changed the demo's file set: "
             f"only-dumped={sorted(set(dumped) - set(committed))}, "
             f"only-committed={sorted(set(committed) - set(dumped))}")
    dirty = sorted(name for name in committed if dumped[name] != committed[name])
    if dirty:
        fail(f"demo package is not in canonical form (load+dump differs): {dirty}")
    print(f"canonical: {len(committed)} demo JSONL file(s) byte-identical after round-trip")


def gate_evals() -> None:
    run(["evals/run_evals.py", "--results-dir", "evals/sample-results"])


GATES = [
    ("suites", gate_suites),
    ("lint", gate_lint),
    ("canonical", gate_canonical),
    ("evals", gate_evals),
]


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):  # UTF-8 output on legacy Windows code pages
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    wanted = list(argv if argv is not None else sys.argv[1:])
    names = [name for name, _ in GATES]
    if unknown := set(wanted) - set(names):
        print(f"unknown gate(s) {sorted(unknown)} — choose from: {', '.join(names)}")
        return 2
    for name, gate in GATES:
        if wanted and name not in wanted:
            continue
        print(f"\n=== gate: {name} ===")
        gate()
    print("\nALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
