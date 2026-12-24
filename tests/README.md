# Tamheed tests

The deterministic test suites for the Tamheed store, MCP server, migration path, and tooling.
Everything here is **stdlib-only** (`unittest`, no pytest, no third-party packages, no
`coverage.py`); each suite is runnable directly:

```
python tests/test_<name>.py
```

## The suites

| Suite | What it pins |
|---|---|
| `test_db_roundtrip.py` | The store's integrity core: JSONL → SQLite → JSONL byte identity, FOREIGN KEY enforcement, CHECK enforcement, ADR supersession immutability (trigger-enforced), the requirement auto-advance trigger, and the single-writer lockfile. |
| `test_store_migrations.py` | Schema-migration chain mechanics: `PRAGMA user_version` tracks the applied head (stamped from Python, never inside the SQL files), re-application is a no-op, migrations apply before the JSONL load, and orphan JSONL for a dropped table loads without error. |
| `test_mcp_contract.py` | The ~150-test tool-surface contract, driven in-process (no live transport, no SDK needed): create → batch upsert (per-item verdicts naming violated constraints) → query → trace → `gate_run` → the execution loop (`progress_update` / `audit_record` / `work_bind`) → handoff emission + injection screen → lockfile conflict → `export_html` → the missing-SDK error path → `--selftest`. Includes the V4Engine behavior and the teaching-surface needles (prompts/templates may only teach tool and gate names that exist). |
| `test_migrate_v3to4.py` | The v3 → v4 transform contract: the `package_open` refusal on pre-v4 stores, the preview report (every documented transform), the confirmed conversion (backup kept, legacy-prompt conversion, store-validated write-back), per-transform row outcomes, double-migration refusal, the migrated package opening clean with G-REL passing, and **byte-determinism** under one clock (same input and the same clock → byte-identical output). Since v6.5.1 the migration's journal row carries the time of the run, and a second test proves that this one value is the only difference between two runs. |
| `test_adopt_sample.py` | Adopt mode's four mechanical rules on a synthesized brownfield tree: code-shaped provenance everywhere, zero `Approved` rows, a non-empty gap report, and passing gates on the adopted package. |
| `test_export_html.py` | The HTML review surface: all sections render for a real package, hostile content (`<script>`, `onerror=`, `javascript:` links) never appears unescaped, and two exports of the same DB state are byte-identical. |
| `test_slate.py` | The interview page (plans 227, 227b): a slate's checks and their words, the page's one script named by hash (read from the script as it stands in the page), hostile text never unescaped, the same bytes twice, the slate file as the record with its digests computed from content, a bind that is no change to a quoted row, and a reader that judges an answers file and writes nothing. |
| `test_slate_rounds.py` | The interview page's rounds (plan 227c): the slate's keys for participants, blocks and decided topics, what the export derives from the store, a digest for each question, files per round, a round that is complete, two files that disagree, answers of an earlier export, what the reader refuses, and the two hand-outs. |
| `test_standup.py` | The standup engine (plan 233): the state map and its fingerprints, diff and apply, the replay from a checkpoint with each link checked, a checkpoint every 30th report, moves told apart from edits, the window (a `PE-1x` id, a rewound journal, a date snapped in the row's offset), the handoff headings, the facts and their caps, the rule colour, and the record check. |
| `slate_browser_check.js` | Not a suite. CI runs it in the job `slate-browser` (plan 257) on the two pages that `tests/slate_browser_page.py` builds. It checks what the page's script does in a browser: the views, the session lock, the keys, the files of a round, the marks on old answers (plan 227c, R114), the recommendations at open, and the line breaks of an intro (plan 257). The runner then checks at 390 px that no card holds content wider than itself. Run it with `node tests/run_slate_browser_check.mjs <page.html>`, which needs Node 22 and Chrome. The page needs a ready round with a question of the room. A page without one is refused, untouched. A check that a missing part of the page gates prints SKIP (plan 244). On a page it accepts, it clears every answer that the page holds. |
| `test_eval_runner.py` | The deterministic eval runner + `pkg_check.py` assertion primitives, driven as subprocesses (their real contract is exit codes + printed output): PASS on the shipped sample, FAIL on a broken copy, visible SKIP on unrecorded cases, non-zero when nothing was checked. |
| `test_scratch_diff.py` | The runbook-§8 scratch-diff tool: correct per-table keying (the historical mis-keyings are regression cases), union-of-columns comparison **including JSON blobs**, report-never-clobber duplicates, and the 0/1/2 exit-code contract (exit 1 is the normal mid-life outcome). |
| `test_user_guide.py` | The bilingual user guide (`index.html`) is a fresh build of `docs/guide/build.py` byte for byte; every rendered id has English and Arabic prose and nothing in `content.py` is unused; the version matches `plugin.json`; the readiness rules extracted from the server source equal a live `readiness_check` at all three scopes; every gate, tool and skill token on the page exists; hygiene (no inline handlers, LF only, one external font host, sorted enumeration in the build). |
| `test_ste_lint.py` | The plain-English linter (plan 180): paragraphs joined before sentences are split, the frontmatter `description` read, Python runtime literals read through `ast` with docstrings and code shapes skipped, the vocabulary file parsed into its three tables, a rejected word caught in every inflection and never inside a code span or a name, hedges never flagged, Arabic under the semicolon and length rules only, the allow marker needing a reason, the CLI exit codes. |
| `test_check_lints.py` | `check.py`'s own lint battery under test (plan 056): each release-contract lint (version ↔ CHANGELOG, newest-first headings, the five stamps, stock-history currency, teaching needles, …) is driven against a mutated copy of the repo and must fail loudly — the gate is verified, not trusted. |
| `test_tamheed_md.py` | The Markdown export tool `tamheed_md/` (plan 264). It runs `tests/tamheed_md/cover.py` in its own process: every `test_*.py` of that folder passes, and together they run every line of `tamheed_md/*.py`. The suites of that folder build their stores through the real tools (`fixtures.py`) and pin no count and no text of the engine. |

## How check.py routes them

`check.py` at the repo root is THE deterministic gate — its `SUITES` list is the single
registry of these files, and CI job 1 runs exactly:

```
python check.py            # all suites + the lint battery + canonical form + eval fixtures
python check.py suites     # just the suites
```

A new suite registers itself in `check.py`'s `SUITES` list — nowhere else; CI picks it up
from there. The other subset gates are `lint`, `canonical`, and `evals`.

## The no-fixtures doctrine

There is no `tests/fixtures/` directory. Every suite **builds its own packages** in a
temp directory through the real tools (`package_create`, `entity_upsert`, …) — the setup
path is itself under test, and nothing on disk can rot out from under the assertions.

The committed goldens live elsewhere, as real artifacts rather than test fixtures:

- `generated-samples/support-triage-agent-v2/` — the demonstration package, migrated in
  place through every store generation (v1 → v4);
- `evals/sample-results/` — the eval runner's recorded sample, exercised by
  `python check.py` (gate `evals`).

## Coverage

Coverage is not tracked as a committed number (numbers rot). When you need it, measure with
the standard-library `trace` module:

```
python -m trace --count --summary --coverdir=.cov tests/test_db_roundtrip.py
```

`trace` measures line, not branch, coverage; for branch metrics run `coverage.py --branch`
separately (it is deliberately not a project dependency).
