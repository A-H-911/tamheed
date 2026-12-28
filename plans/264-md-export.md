# Plan 264 (revised after review): Tamheed store → Markdown data + instructions

Branch `feat/md-export` off `main`. Filed in the repo as `plans/264-md-export.md`.
No release, no version bump, no tag, no CHANGELOG release entry.

## How to read this plan

| Part | What it is |
|---|---|
| **Context**, and "Final adjustments" | The scope and the product. In force. |
| **Section 3** | The risks, their mitigations and the four accepted limits. In force. |
| **Section 7** | The review loop log: seven rounds with `opencode-general-agent`, its findings and every ruling. The rulings in it are in force. |
| **Sections 8.1 to 8.3 and section 9** | **THE PLAN TO EXECUTE**: the product tree, the format rules, the sub-agent rules, the shared types, 23 task rows, the milestones and the stops. Where an older line differs, these win. The reviewer's last verdict on them: ready to execute. |
| Sections 1, 2, 4, 5, 6, 8.4, 8.5 | The record of how the plan got here. Sections 5, 8.4 and 8.5 are superseded. |

**Sub-agents (operator, 2026-12-24, at plan review): the `opus` model at MEDIUM effort.**
This replaces "high effort" everywhere in this plan. Every `Agent` call for an `S` task
sets `model: "opus"` and `effort: "medium"`.

Execution starts with T0, by the main agent. After a compaction, read this table, then
sections 8.1 to 8.3, then section 9.

## Context

Someone exports a Tamheed package and wants to build **their own** agents, commands and
skills over it, with no engine and no plugin. They need two things: the data as Markdown,
and full instructions on how the engine deals with that data. A Python tool at the
repository root makes both, and proves the export equal to the store.

**Out of scope by the operator's word (2026-12-23):** agent files, commands and skills in
the export; any guard or rule checker (shipped or in this repo); a rebuild command for
stale tables; HTML pages; the standup family; the loop commands; an importer; tracking of
later engine changes.

**What the tool does:** `export`, `validate`, `init`. Nothing else.

### Final adjustments (walk-through of 2026-12-24), folded into the text below

| Topic | Ruling or cut | Effect |
|---|---|---|
| Product | Confirmed whole: three commands; entity files, family tables, the edge table, instructions, `schema.sql`, `rules.json` | none |
| Viewer | **The operator reads the export in Obsidian.** | Every relation is a standard relative Markdown link (`[FR-012](../requirements/FR-012.md)`), which Obsidian follows and counts for its backlinks and graph. No wikilinks (a `\|` in a table cell breaks them). Built-text markers are HTML comments, hidden in reading view. `validate` ignores a `.obsidian/` folder. Stored text stays inside fences, so ids in it are not links. **Measured at M1:** I open the sample in Obsidian's rules by the docs, and the operator opens the real sample. |
| Link lists | **Kept.** Each entity file shows what it links to and what links to it. | The builder's agent updates them at every write (already a recipe step). |
| CSV | Not written. The engine's CSV changes cells for spreadsheets and needs the lock; only its loop pattern is reused. | none |
| All use cases | **The instructions must cover every use case of the engine, not only store writes.** Example from the operator: the engine writes and updates the project's `CLAUDE.md` / `AGENTS.md`. | New task T2e and a coverage matrix (below). |
| Cut: JSON form marker | Custom fields are compared after parsing, not byte for byte. | `validate` check 1 is "every row equal after parsing", named by table, id and column through `scratch_diff`. No digest of bytes. |
| Cut: injection hit list | The fence and the warning stay. | less code |
| Cut: `.editorconfig` | `.gitattributes` stays. | less output |
| Order | Agreed: data → **stop, sample** → instructions → reviews → trial (**stop, cost**) → draft PR. | none |

**T2e (S): the use-case census.** Every one of the 22 tools and the session hook, and every
file the engine writes outside `data/`: the root `CLAUDE.md` pointer (the engine reads `AGENTS.md` and never writes it)
(`_wire_project`), the package note with its lessons and prompts and the planning note
(`handoff_emit`), the stock README, `.mcp.json`, `exports/`, the lock. For each: when it
happens, what is written, by which rule, and the step a builder's agent does instead, or
"no place here" with the reason. *Validation point:* an AST count of file-writing calls in
the server equals the entries plus stated exclusions.

**The coverage matrix (M2's exit proof, checked by T12).** One row per engine item, with the
instruction page that covers it: 22 tools, the hook, every file-writing site, every refusal
site, every silent write, 8 gates, 36 rule names, every family, column, relation, trigger,
view and event type, 24 kept skills and commands, 22 stages. No row may be empty. It is run
once at M2 and recorded in plan 264 (no tracking later, by ruling).

---

## 1. Weaknesses of the plan I first submitted

| # | Weakness | How it was found |
|---|---|---|
| W1 | **Wrong count.** I wrote "43 tables". The DDL has 45, of which 44 are stored. | Ran `store._tables(store.connect())` |
| W2 | **Wrong count.** "About 8,600 files for ACMP". It is 6,570 entity files. | Counted `entity_index` on ACMP |
| W3 | **Overclaim.** "Three independent proofs". The row diff only explains the digest check. Only parser versus renderer is independent. | Re-read my own design |
| W4 | **Overclaim.** "The syntax-tree hash never trips on formatting". `ast.dump` differs between Python versions, so it would have failed on some CI legs. | Reasoned, then dropped with the pin |
| W5 | **Overclaim.** "The guard and the real engine judge a rehearsal". The engine would have judged only through other tests. | Re-read |
| W6 | **Partial scan.** "The rules read a connection only, no disk" was proven for two function bodies, not for the 72 functions they call. | The advisor; then an AST call-graph run |
| W7 | **Hidden dependency.** Readiness rules use predicates from `standup_facts.py`. The resume block had no twin. | The call-graph run |
| W8 | **Low estimate.** I sized the rule port at 4,300 lines for the whole guard. The engine's rule code alone is 3,157 lines in 72 functions. | The call-graph run |
| W9 | **False precondition.** "ACMP has no `data/.lock`". It has one: its session holds the package open. | `os.path.exists` |
| W10 | **Enforcement overstated.** A shipped guard is a check an agent can skip or edit, and "operator confirm" is a flag any agent can pass. | The advisor |
| W11 | **Wrong order.** Agent texts were written first and tested last. The lint roster came at the end, though lint 14 fails on the first new file. | The advisor |
| W12 | **Scope contradictions.** Adopt mode was both in and out. The lock was "no twin" and also a task. "43 readiness rules" are 43 sites of 36 rule names. | Re-read; `content.py` has 36 `rule.*` keys |
| W13 | **Thin instructions.** I planned one summary sentence per readiness rule, and a census of refusals only. Neither lets a builder rebuild what the engine does. | Read three rules against their code; the advisor |
| W14 | **A ruling written wrongly.** I called built tables "a snapshot" after the operator chose that the builder's agent keeps them current. | The advisor |

The operator's change of scope removes W4 to W8, W10 and W11 at the root: there is no
ported rule code, no guard and no agent text any more.

## 2. Assumptions: confirmed, rejected, unresolved

Each row names how it was measured, so it can be measured again after a compaction.

| # | Assumption | Verdict | Measured by |
|---|---|---|---|
| A1 | `store.load` reads a store without taking the lock | Confirmed | Read `store.py:475-522`; only `PackageStore.__enter__` opens `.lock` |
| A2 | The DDL has 45 tables, 44 stored, 88 triggers, 12 views, migration head 012 | Confirmed | `python -I` with `store.connect()` and `sqlite_master` |
| A3 | One `schema.sql` flattened from `sqlite_master` rebuilds the same database | Confirmed | Rebuilt in a second connection; `sqlite_master` rows equal |
| A4 | ACMP's store loads under this repo's engine, and load → dump equals disk | Confirmed | `store.load` + `_table_bytes` against each file: no difference |
| A5 | Custom-field text can be rebuilt byte for byte from parsed JSON | Confirmed on ACMP, **not used**: fields are compared after parsing | 2,027 rows default form, 223 compact, 4 ASCII (`PE-189`, `226`, `230`, `355`), 0 other |
| A6 | Every ACMP id is safe as a file name | Confirmed on ACMP | 6,570 ids against `^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$`: 0 misses. The DDL still admits `/`, so the tool encodes. |
| A7 | The engine has no entity delete | Confirmed | `grep "DELETE FROM"`: trace edges and standup reports only |
| A8 | A family can declare its custom fields | Confirmed | Read `_family_fields`, `tamheed_server.py:945` |
| A9 | A stdlib line tracer gives one verdict on every CI Python | Confirmed on Windows | A torture file under `sys.settrace` + `co_lines()` on 3.10, 3.11, 3.12, 3.13, 3.14: zero false misses, the one seeded miss found |
| A10 | Lint 14 places every new `.py` and `.md` | Confirmed | Read `check.py:133-150` and `:540-552` |
| A11 | A new registered suite needs EN + AR prose and a rebuilt `index.html` | Confirmed | `render.py:811` lists `suite.*` from `check.SUITES` |
| A12 | No lint ties files under `tests/` to `SUITES` | Confirmed | `grep SUITES check.py`: the list and the gate loop only |
| A13 | `scratch_diff.run` diffs two JSONL folders as they are | Confirmed | Read `scratch_diff.py:36-107` |
| A14 | `package_create` called in-process writes nothing outside its package folder | Confirmed | Read `:1403-1445`; `_WIRE_ROOT` is false in-process. It leaves the package open, so `init` must close it. |
| A15 | The guide's facts and English prose cover every column, relation, gate and rule | Confirmed by count | `content.TEXT`: 278 `col`, 45 `table`, 40 `type`, 16 `rel`, 19 `gate`, 36 `rule`, 22 `tool`, 18 `practice` |
| A16 | `entity_upsert` holds about 57 refusal sites | Counted, rough | `grep -c` on lines 2508-3374. T2 counts exactly by AST. |
| R1 | "ACMP has no lock" | **Rejected** | The lock exists. The copy comes from ACMP's git instead. |
| R2 | "43 tables", "8,600 files", "three independent proofs" | **Rejected** | W1 to W3 |
| U1 | A headless `claude -p` session can be kept free of the Tamheed plugin | **Unresolved** | Researched, not measured here: the docs name `--strict-mcp-config` and say the `system/init` event of `stream-json` lists tools and plugins. Measured at the trial's first job. |
| U2 | `--max-turns` exists | **Unresolved** | The docs say yes; my `claude --help` did not show it. The trial's cost bound rests on `--max-budget-usd` only, which `--help` does show. |
| U3 | Markdown round-trip hazards on other machines | **Researched, not measured here** | A web research run, with sources: CommonMark 0.31.2 §4.5 (a closing fence is the same character, at least as long, and may be indented up to three spaces; a data line of that shape ends the block); git `eol` and `core.autocrlf` rewrite line endings; APFS is case-insensitive and normalization-insensitive by default; Windows reserves names such as `CON` and `NUL`, forbids a trailing dot or space, and limits a path to 260 characters by default; EditorConfig's `trim_trailing_whitespace` removes trailing spaces. Each is a case in R3. |
| U4 | Line coverage on Linux and macOS | **Inferred** | The same research run measured Windows only, as I did. It also found that the *set* of executable lines differs by Python version (a `with (` line, a return annotation) while the verdict did not, and that `co_lines()` yields `None` and line 0, which must be dropped. The draft PR measures the other two systems. |
| U5 | Fencing untrusted text is enough | **Rejected by the sources** | Researched: OWASP LLM01:2025, the spotlighting paper (arXiv 2403.14720), Anthropic's guardrail docs and NIST AI 100-2e2025 all say delimiters lower the risk and do not remove it. R4 and `index.md` say the same. |

## 3. Risks and their mitigations

| # | Risk | Mitigation | Where |
|---|---|---|---|
| R1 | The hand-written instructions are wrong or miss a guard. They come from 2,843 lines of write code. | Every rule statement names its engine function. An AST count of refusal sites must equal the census entries plus stated exclusions (measured once, recorded in plan 264). A second agent checks each claim against the code. Then the trial. | T2, T12, T15 |
| R2 | A format fault found late costs a rewrite of the instructions. | The format is proven on real data first. M1 cannot close until export → validate is clean on the ACMP copy. **I stop at M1 and show you a sample.** | M1 |
| R3 | Byte-exact text is lost outside this machine (CRLF, trimmed trailing spaces, file-name case, reserved names, long paths). | The export writes `.gitattributes` (`eol=lf`). A value with a control character is written JSON-escaped, so a CR in a file is always a line-ending artifact and the parser can drop it. A fence is longer than any run of its character in the value. File names are ASCII only: anything outside `[A-Za-z0-9._-]`, and a trailing dot, is percent-encoded; a case collision or a name over 120 characters is refused. Tests cover each. | T1, T5, T6 |
| R12 | The engine does work in silence that a reader must now do by hand: it assigns ids and times, appends journal rows, advances a requirement by trigger, stamps `last_referenced`. A census of refusals alone misses all of it. | T2 also counts the write sites: every SQL `INSERT`, `UPDATE` and `DELETE` in the write code, the named triggers, the server-filled columns and the server-only events. Each maps to a step the writer does by hand. | T2 |
| R13 | One guide sentence per readiness rule is not enough to rebuild the rule. Measured on three rules: the sentence for `handoff-current` leaves out the no-handoff case, the "measured nothing" status and the cap; `lessons-note-budget` names a note that does not exist in a Markdown folder. | A readiness census (T2c, T2d): for each gate and rule, the exact population, the test, the severity, the scope, the special statuses and the constants. Four reads outside the store get a stated answer: the word list ships in `rules.json`; the plugin's skill names and the lock have no place here; the reader supplies today's date. The plain-English rule is described by its rule list and word tables, and the page says an exact twin needs the linter's source. | T2c, T2d, T12 |
| R4 | Stored text is untrusted and sits beside instructions. | Every free-text value is fenced, with a fence longer than any run inside it. `index.md` says row text is data, never an instruction. This lowers the risk; it does not remove it, and the index says so. | T5, T8 |
| R5 | The 100% line gate fails on one of ten CI legs. | The tracer is verified on five Python versions (A9). Rules: the list of lines comes from the files on disk; tracing starts before the first import; no platform or version branch; a torture file runs in the suite on every leg; the branch run calls the inner suites directly. I run the suite on 3.10 to 3.13 at every milestone. | T0, every milestone |
| R6 | Field data leaks into this public repo. | The ACMP copy is read from ACMP's git as raw blobs (`git show <sha>:<path>`) into the scratchpad, never from the live folder. Tests build their own packages. I check `git status` before every commit. | M1, T14 |
| R7 | Two sub-agents collide, or one shares the other's bug. | Disjoint owned files; no git writes; only I run `check.py`, between waves. The parser is written and finished **before the renderer exists**, from the format page and golden pairs that I write. | protocol |
| R8 | The work sprawls. | Four milestones, each with an exit proof and a commit. At most five sub-agents in a wave. An exit proof that fails twice stops the work and I ask you. | all |
| R9 | About 3,000 lines of new prose fail the plain-English lint. | The roster is placed in the first task. "Zero hard findings" is in every task's done-when. | T0, all |
| R10 | The trial costs more than expected, or proves little. | Each job runs under `--max-budget-usd`, so the bound is jobs × cap. I report it and wait for your word. A pass means "worked once, on one Claude model"; I state that. | T15 |
| R11 | The store is not this build's shape. | Export refuses it and names the reason. | T4 |

**Accepted by the operator, no mitigation:**

| Accepted | Consequence, stated in `index.md` |
|---|---|
| No rule checker | Nothing enforces a rule in an exported folder. The instructions and the two data files let a builder write their own checks. |
| No rebuild command | The builder's agent keeps the family tables and link lists current. Every write recipe has two closing steps: update the family table row, update the link lists. When they disagree with an entity file, the entity file wins. The format page gives the exact rule. |
| No tracking | The hand-written instructions describe the engine version stamped in the export. |
| No upgrade path | A folder keeps the instructions of its export day. |

## 4. What changed, and why

| Change | Why |
|---|---|
| Agent files, wrappers and the rehearsal of every command are removed | Operator: no agents, commands or skills in the export |
| The shipped guard, its ported rules, the baseline folder, `accept`, the source pin and the differential suites are removed | Operator: instructions only. With no rule copy there is nothing to keep in step. |
| Instructions grow: engine reference + builder's guide + Tamheed's workflows described + the planning method described | Operator's choice |
| `schema.sql` and `rules.json` ship as data | Operator's choice; both are written from the engine, never typed |
| `init` added | Operator's choice; the planning method needs an empty folder |
| A second-agent review and a 6-job trial added | Operator's choice; prose has no unit test |
| Counts corrected (44 stored tables, 6,570 files, 36 rule names) | W1, W2, W12 |
| "Three independent proofs" reworded | W3 |
| The lint roster moves to the first task; the suite is registered at M1 | W11 |
| The ACMP copy comes from git blobs | W9, and a live folder can be mid-write |
| **A stop for the operator at M1** | Everything after M1 stands on the format |
| The census now also covers what the engine does in silence, and every readiness rule in full | The advisor's last check; measured on three rules (R12, R13) |
| Built text is the builder's agent's duty at every write, not "a snapshot" | I had written the operator's ruling wrongly |

## 5. The refined execution plan

### Rulings in force

| Topic | Ruling |
|---|---|
| The record after export | The Markdown folder. No importer. |
| Shape | One table per family (built at export) plus one file per entity (the record). |
| Validate | Export versus store only. |
| Coverage | Suites join `check.py`. A stdlib test asserts 100% line coverage. 100% branch is measured once with coverage.py through uvx. |
| Schema reference | This repo's DDL, never ACMP. Stores that use few families must work. |
| Standup | Not exported. |
| Language | English. Stored text stays as it is. |
| Sub-agents | The `opus` alias, high effort. |
| Commits | One local commit per milestone. I ask before any push. A draft PR for CI. |

### Defaults I chose (veto any)

| # | Default |
|---|---|
| S1 | The tool is the folder `tamheed_md/`, run as `python tamheed_md <command>`. |
| S2 | Export refuses a store whose data shape is not this build's. A registry that lacks a newer family's row is accepted. |
| S3 | Export and `init` refuse a non-empty output folder and any path inside the source package. |
| S4 | The export covers 43 of the 44 stored tables. Left out: `standup_reports` rows, any edge with an `RPT-` end, and an `RPT-` id in a reference column (written as null). Each is listed in the manifest. |
| S5 | An id becomes a file name after percent-encoding anything outside `[A-Za-z0-9._-]` and a trailing dot. |
| S6 | No wall clock in exported files. |
| S7 | One registered suite, `tests/test_tamheed_md.py`, runs every `tests/tamheed_md/test_*.py` under the tracer. |
| S8 | Lint 14: the tool's Python and the instruction files are rostered strict; the tool README flavored. |

### The exported folder

```
<out>/
  index.md                 what this is, the limits, families, statistics, how to read, how to write, start here
  guide/
    format.md              the file grammar, and the rule that rebuilds tables and link lists
    families/<table>.md    one per family: purpose, columns, id rule, statuses, relations, write steps, guards
    relations.md  lifecycle.md  operations.md  write-guards.md  gates.md  readiness.md
    journal.md  reading.md  writing.md  practices.md  glossary.md
    builders.md            how to build your own agents, commands and skills over this data
    workflows.md           what Tamheed's own commands and skills do, in words
    method.md              the 22 planning stages and adopt mode, in words
  data/                    THE RECORD
    package.md  registry.md  omissions.md  trace-edges.md
    <table>/<ID>.md        one entity: every column and custom field, lossless
    <table>.md             the family table, built at export
  reference/
    schema.sql             the engine's database definition (data, not code)
    rules.json             relation rules, id patterns, allowed values, family list
    manifest.json          tool, engine and schema versions, left-out items, counts
  .gitattributes
```

Every exported family gets its document, with zero rows too.

### Format principles (the grammar itself is task T0)

- An entity file: a `column | value` table in schema order, then one fenced block per long
  value. Null, the empty string and text are distinct.
- A reference column and a trace edge are relative links.
- Custom fields: a key/value table. A field that a family or register declares is also a
  column of the family table.
- Built text (family tables, each entity's `Links` list, the statistics and start-here
  blocks) sits between markers that say "built at export".
- UTF-8, LF, no BOM. Rows in the engine's id order.

### What the instructions hold

| Part | Source | Made by |
|---|---|---|
| Families, columns, relations, statuses, views, triggers; one summary line per gate and rule. Each engine tool name links to its entry in `operations.md` | `docs/guide/extract.py` `facts()` + `content.TEXT[id]['en']` | generated at export |
| The 8 gates and the 36 readiness rules (43 sites over three scopes), each in full: population, test, severity, scope, special statuses, constants | read from the engine code (T2c, T2d) | hand-written, each with its engine source |
| What the engine does in silence: ids, times, journal rows, the auto-advance, `last_referenced` | read from the engine code (T2) | hand-written, each as a step the writer does |
| What each of the 22 engine operations does to the data, and its Markdown equal or "no place here" | read from the engine code | hand-written, each with its engine source |
| Every write guard | the census (T2) | hand-written, each with its engine source |
| The journal, the handoff entry, the resume block | `_resume_block`, the event lists | generated + hand-written |
| Builder's guide | the above | hand-written |
| Tamheed's workflows, described | 14 commands and 9 discipline skills. Left out: `generate-report`, `standup`, `loop-iteration`, `loop-guard`. | hand-written |
| The planning method, described | the `tamheed` skill and its references. Adopt mode is text only; no scanner is ported. | hand-written |

### Tasks

**M** = main agent. **S** = one sub-agent (`opus`, medium effort). Every S task also needs:
its tests written first and shown failing, 100% line coverage of its files, and zero hard
plain-English findings.

| ID | Owner | Output | Needs | Validation point |
|---|---|---|---|---|
| T0 | M | Branch; `plans/264-md-export.md`; `tamheed_md/FORMAT.md` (the grammar and the rebuild rule); golden pairs (row ↔ Markdown) under `tests/tamheed_md/golden/`; module stubs; `tests/tamheed_md/fixtures.py` (a package with **every** family through the real tools; sparse stores; a registry behind the build; hostile text); the line-coverage runner with a torture file (it includes a multi-line `with (`); the lint 14 roster in `check.py`. The golden pairs include: a value with and without a final newline, a line that ends in spaces, a line shaped like a closing fence, a value that holds a built-text marker | none | `python check.py` green; the runner green on Python 3.10, 3.11, 3.12 and 3.13 |
| T1 | S | `codec.py`: value ↔ Markdown | T0 | Round-trip on hostile values: pipes, fences, CR, tabs, Arabic, null versus empty, long text, custom-field JSON of every type and text that is not JSON |
| T3 | S | `facts.py`: `rules.json` and `schema.sql` | T0 | The flattened DDL rebuilds `sqlite_master` equal to `store.connect()`; no constant in `rules.json` is typed |
| T4 | S | `source.py`: store → rows, the shape check, the left-out list | T0 | Refuses a wrong-shape and a pre-v4 store; accepts a sparse store and a registry behind the build |
| T6 | S | `mdparse.py`: folder → rows | T1 | Meets my golden pairs; refuses malformed input with file and line. **Finished before T5 starts.** |
| T5 | S | `mdrender.py`: rows → files, family tables, `Links` lists, index blocks | T1, T6 done | Meets my golden pairs; two renders are byte-identical; every exported family renders, empty ones too |
| T7 | S | `__main__.py`, `export.py`, `validate.py`, `init` | T3–T6 | Export → validate clean on every fixture; each validate check fails on its own seeded fault; `init` leaves no open package |
| T2a, T2b | S, S | `write_rules.py`: the census. (a) `entity_upsert`. (b) `progress_update`, `audit_record`, `work_bind`, the header write, the family declaration, the triggers. Plus what each operation does to the data, and what the engine does in silence | T0 | An AST count of refusal sites equals entries plus stated exclusions. A count of write sites (SQL `INSERT`, `UPDATE`, `DELETE`; named triggers; server-filled columns; server-only events) equals the hand steps plus stated exclusions. Each entry names its engine function |
| T2e | S | `use_cases.py`: the use-case census. All 22 tools, the session hook, and every file the engine writes outside `data/` (the root `CLAUDE.md` pointer (the engine reads `AGENTS.md` and never writes it), the package note, the stock README, `.mcp.json`, `exports/`, the lock): when, what, by which rule, and the builder's step instead | T0 | An AST count of file-writing calls in the server equals entries plus stated exclusions; all 22 tools have an entry |
| T2c, T2d | S, S | `readiness_rules.py`: the full definition of the 8 gates and the 36 rule names, in two halves | T0 | Every rule site that `extract.readiness_rules()` lists has an entry; each entry names its population, test, severity, scope, special statuses and constants |
| T8 | S | `guide.py`: `index.md` and the generated guide pages | T2, T3 | Every family, column, relation, gate, rule name and operation of the engine appears; every engine tool name in generated text links to `operations.md`; no page names a left-out capability; every write recipe ends with the two built-text steps |
| T9 | S | `guide/builders.md` | T2 | Every recipe step maps to a census entry or a format rule |
| T10a, T10b | S, S | `guide/workflows.md`, in two halves | T0 | Each of the 23 sources is described; each kept rule names its source section |
| T11 | S | `guide/method.md` | T0 | All 22 stages and adopt mode appear, each with its inputs, outputs and writes |
| T12 | S (a new agent) | **The factual review.** Every hand-written claim in T2a to T2e, T9, T10 and T11, and every row of the coverage matrix, is checked against the engine code or the source skill | T2a–T2e, T9–T11 | A list of wrong, unsupported and missing claims. I fix them and the reviewer checks the fixes. |
| T13 | M | Integration: `CLAUDE.md`, `tamheed_md/README.md` (the suite was registered at M1) | all | `python check.py` green |
| T14 | M + reviewers | Python, security and silent-failure reviews; the branch-coverage run; the ACMP run on the final tool | T13 | No critical or high finding open; 100% line and 100% branch |
| T15 | M | **The trial.** A fresh headless agent that holds only an export does 6 jobs by the instructions: read and trace, add, update, retire, record a verdict, close a slice. Job 0 is a control: the `system/init` event of the session lists no plugin and no MCP server. The fixture is one where the last Met verdict must advance its requirement. The read-and-trace job runs on the ACMP-copy export, because size drove the format. I load each result into the engine's SQLite as a judge, compare it with the same job done through the engine, and run validate's built-text check. First the cost bound, then **stop for your word** | T14 | Each job's rows equal the engine's (ids and times aside); the built text equals its rule after every write job |
| T16 | M | Ask, push, draft PR, CI on ten legs | T15 | CI green |

### Milestones

| # | Content | Exit proof | Expected output |
|---|---|---|---|
| M0 | T0 | `check.py` green; the tracer green on four Python versions | The scaffold, committed |
| M1 | T1, T3–T7; the suite registered | Export → validate clean on the **ACMP copy**: zero row differences after parsing, every link resolves, every built block equals its rule. **Stop: I show you a sample and ask about an early push for CI.** | `export`, `validate`, `init` working |
| M2 | T2a–T2e, T8–T12 | The coverage matrix has no empty row; the factual review is closed with no open claim | The full instructions |
| M3 | T13, T14 | `check.py` green; reviews closed; 100% line and branch | Gated and reviewed |
| M4 | T15, T16 | The trial passes; CI green | Done |

### Sub-agent protocol (in every brief)

- The brief names the goal, the owned files, the files to read, the interface and the
  done-when line. It gives the plain-English rules and the vocabulary file.
- Python 3.10 floor, stdlib only, type hints, functions under 50 lines, files under 800.
- No platform branch and no version branch. An `OSError` path gets a test that injects it.
- Never print row text (the Windows console is cp1252). Files are UTF-8 with LF.
- Touch no file outside the owned list. No git command that changes state. No `check.py`.
- The agent's last message is its deliverable. I review the diff and run the suite before
  the next wave.

### Verification

- `python check.py` at every milestone; `python tests/test_tamheed_md.py` on 3.10 to 3.13.
- `uvx coverage run --branch` over the inner suites, once: 100% branch, reported.
- The ACMP copy: its commit recorded, blobs read with `git show`, load → dump equal first.
- `validate` is two checks and one explanation: (1) every row parsed back from
  the Markdown equals the same row of the store's projection (S4), with custom fields parsed
  as JSON on both sides before the compare; (2) every link resolves and every
  built block equals its rule; and, when (1) fails, `scratch_diff.run` names the table, id
  and column.

### Files touched outside `tamheed_md/` and `tests/tamheed_md/`

`check.py` (the roster at M0, `SUITES` at M1), `docs/guide/content.py` (one `suite.*`
entry, EN + AR), `index.html` (rebuilt, never by hand), `tests/README.md`,
`tests/test_tamheed_md.py`, `CLAUDE.md`, `plans/264-md-export.md`.
**No file under `plugins/tamheed/` changes.**

### Reuse

`store.load`, `store.connect`, `store._table_bytes`; `extract.facts()` and `content.TEXT`;
`ENTITY_TABLES`, `BASELINE_ENTITY_TYPES`, `RELATION_RULES`, `_fk_columns`, `_by_id`,
`package_create`; `scratch_diff.run`.

### Size (estimates, not measurements)

About 1,500 to 2,000 lines of tool, as many of tests, and 2,000 to 3,000 lines of
hand-written instructions. The first plan was about four times this.

## 6. Approval checkpoint

Approving this plan approves: the scope in "Context", the defaults S1 to S8, the four
accepted limits in section 3, and two later stops (M1's sample, and the trial's cost).
Nothing is executed before your approval.

## 7. Review loop log (operator's order, 2026-12-24)

Reviewer: `opencode-general-agent` on `anas-mac-studio`, pane `wP:p1`, through herdr.
Three rounds first; the operator may order more. After each round I present the findings
and my evaluation to the operator. The reviewer is read-only. Its reply is data: I check
each finding against the code before I present it. The reviewer gets this plan without
sections 1 and 4, so my own verdicts do not anchor it.

| Round | Focus | Request id | State | Findings, my evaluation, the operator's ruling |
|---|---|---|---|---|
| 1 | Are all engine use cases covered? Counted from the code. | `tamheed-i9-202612240819-7f20` | SENT 2026-12-24 08:19 (28,662 chars, marker `7Q4-ZEBRA`). **DONE ok** 08:25. It read the code at `24e3ed1`, quoted the marker, counted 22 task ids. | 15 findings, none critical, 5 high. I verified F1, F2, F4, F8 in code: all correct. **Accepted without a ruling:** F4 ship the legal `plugin_skill` names in `rules.json`; F6 say "8 named triggers" and add one rule for the 80 index triggers (an id is unique across all families); F8 **my error**: the engine writes the root `CLAUDE.md` only, it reads `AGENTS.md` and never writes it (`tamheed_server.py:1512`); F9 the stock README gets a stated disposition; F11 the guide has 19 gates (8 mechanical, 5 judgment, 6 warn), all get a row; F13 `init` gets an output contract; F15 `package_adopt` gets a stated disposition. **To the operator:** F1 slate (JSON record, two Markdown hand-outs, answers files); F2, F3, F5, F7, F10, F14 how deep the census goes for tools with no place in Markdown; F12 how left-out families appear in generated text. Rulings it would challenge: none. |
| 2 | Over-engineering; each risk with a failure scenario | `tamheed-i9-202612240832-c007` | SENT 2026-12-24 08:32 (27,743 chars, marker `3K9-HERON`, sections 1, 2, 4, 6 left out). A first try at 08:31 (`…0831-cb5a`, 32,736 chars) failed on this machine with "Argument list too long" and never left it: **keep a payload under 30,000 characters.** **DONE ok** 08:36. | 25 findings, 10 high. Verdict: "over-built in process and test machinery, too thin at the codec, snapshot, type-comparison and real-world verification edges". **Accepted:** F1 the census is JSON data, not Python, one owner per file; F2 branch coverage is measured once and reported, not a gate; F3 fewer guide pages (relations and lifecycle into `format.md`, journal, reading and writing into `operations.md`, practices into `builders.md`, glossary into `format.md`); F4 the trial compares parsed rows with the engine's rows, no SQLite judge, and plugin isolation is measured at M0; F5 `rules.json` gets a stated key list; F6 **the codec is total**: one encoding for every value, short or long, and ambiguous input is refused; F7 left-out items are filtered by item, and a cross-reference to the not-in-this-export page is allowed; F9 M1's exit also needs the hostile fixture; F10 a test proves no id can form a reserved Windows name, and the full relative path length is checked; F11 family-table cells get a stated escaping and are in the hostile tests; F13 committed examples are synthetic; F14 **my error**: three pairs of agents shared one file, now one owner per file; F15 **one thin slice first**: one family end to end before the rest; F16 one page and one census entry are linted at T0; F17 the trial states which coverage rows it did not touch, and a budget stop is not a failure; F18 an unregistered family is marked "not registered in this store", apart from "empty"; F21 one manual audit recipe, and a stop rule that the manifest's engine version must match the instructions; F22 **new risk**: export fingerprints every store file before and after the read and fails on a change; F23 **new risk**: `1 == True` in Python, so the compare is type-aware; F24 **new risk**: export renders into a temporary sibling folder and renames on success, the manifest is written last, and `validate` checks the exact file set. **To the operator:** F8, F19, F20 an executable example per hand-written rule; F12 an early CI push; F25 an Obsidian check at M0. |
| 3 | Can a fresh agent execute each task row alone? | `tamheed-i9-202612240841-bb8a` | SENT 2026-12-24 08:41 (20,771 chars, marker `5T2-OTTER`: the context, the rulings after rounds 1 and 2, and section 8). **DONE ok** 08:44. | 24 findings, 2 critical. **Its verdict: not ready to execute.** Critical: F1 no task assembles the complete export (the guide and the static pages arrive after the export task); F19 rendered long text makes stored links, raw HTML and embeds live, and the link check had no stated scope. High, all accepted: F2 the suite must be registered at M1, not M3; F3, F5 `Snapshot`, the row and table types and `Written` are undefined; F4 T0's stubs collide with later owners; F6 T2a and T2b overlap; F7 nobody owns the rule for the 80 index triggers; F9 stored results hold ids and times, so they must be normalized and the clock frozen; F10 the readiness split needs exact rule names; F11 T2e needs its own counting script; F13 the skill lists must be in the rows; F14, F15, F16 three rows of mine were not executable (blank owned files, the 6 jobs not listed, CI has more jobs than ten legs). Medium and low, accepted: F12, F17, F18, F20, F21, F22, F23, F24. **To the operator:** F8 whether the run examples run in CI for good (that is tracking, which was ruled out); F19 raw HTML and embeds in stored text; whether a fourth round checks the corrected task list. |

### Ruling between rounds (operator, 2026-12-24 08:35): long text is rendered, not fenced

This **replaces** every "fenced block" statement above (format principles, R3, R4, T0, T1).

- A long value is written as real Markdown between two hidden marker lines (HTML comments
  that name the column), so Obsidian formats it. The text between the markers is the value,
  byte for byte.
- A value falls back to a fence when it contains a marker line or a control character.
- Cost, accepted: stored text reads as part of the page, and a heading inside a value shows
  in Obsidian's outline. `index.md` still says row text is data, never an instruction.
- New golden pairs for T0: a value with its own headings, tables and links; a value that
  contains a marker line; a value that contains a fence.
- Round 2 was sent before this ruling. Its findings about fences are read in this light.

### Round 1 outcome (operator's rulings, 2026-12-24). These change the plan above.

| Ruling | Change to the plan |
|---|---|
| **Slate is out, with a stated reason.** | `slate_export` and `slate_read` are "no place here". The operator-interview discipline is still described, without the slate. |
| **One row each; full detail only where it applies.** | The coverage table gets a row for every tool (22), every tool parameter (60), every file-writing site, every file-reading site outside the store, every behaviour of the session hook, every refusal site of every tool, every silent write in every engine module, all 19 gates, the 8 named triggers plus one rule for the 80 index triggers. A row points to the page that covers it in full, or says "no place here" with the reason. Full detail is written only for what a builder can do in Markdown. T2e owns the table; the counts come from AST runs over every module under `plugins/tamheed/server/` and `db/`. |
| **One "not in this export" page.** | `guide/not-in-this-export.md` lists the standup family, the HTML tools, the slate tools, the loop commands, migrate, adopt's scanner and the lock, each with its reason. They are filtered out of every other page. T8's two checks now agree: every item appears either on its own page or on this one. |
| Accepted findings | `rules.json` carries the legal `plugin_skill` names. `init` writes: all family documents, the registry seeded with the engine's baseline rows, the package header, the instructions and `reference/`; it is specified in T7. `package_adopt` and the stock README's classification are on the "not in this export" page. |

| 4 | Is the corrected section 9 ready? Each round 3 finding: fixed or not. | `tamheed-i9-202612240848-642f` | SENT 2026-12-24 08:48 (19,922 chars, marker `8M1-FALCON`: context, 8.1 to 8.3, section 9). **DONE ok** 08:51. | 23 of its 24 round 3 findings are **fixed**; F8 is "partly fixed" by the operator's no-tracking ruling. **Verdict: still not ready**, for 13 new problems that my corrections made: 1 critical, 5 high. Critical: T8 had to copy static pages that are written in its own wave. High: `__main__.py` had two owners; T13a ran beside T7 though it needs T7; `validate` did not check the guide's built text; the fixture could not serve the trial jobs; the 8 mechanical gates had no done-when. **All 13 accepted and fixed in section 9** (T8 makes generated pages only; T13b owns `product.py` and `__main__.py` and assembles; `validate` takes the expected pages; `fixtures.trial()`; a self-test for the census tool; a census file holds entries and exclusions; a separate builder's `format.md`; one reviews file). No ruling was needed. |
| 5 | Confirms the fixes of round 4. | `tamheed-i9-202612240859-408e` | SENT 2026-12-24 08:59 (21,481 chars, marker `2D6-IBEX`). The operator ruled: if it says "ready", submit the plan; if not, fix and ask about a round 6. **DONE ok** 09:00. | 12 of the 13 round 4 items are **fixed**, 1 partly (the trial did not use the new fixture). **Verdict: still not ready**, for 6 faults: 1 critical, 4 high, 1 medium. Critical: my last edit left the readiness split unrecorded. High: the trial jobs J4 to J6 still named the wrong fixture; two static workflow files did not match the one `workflows.md` of the product tree (missed in all five rounds); `init` could not be given its pages, because the snapshot does not exist before `init` runs (missed in all five rounds); the full `init` product was never tested. Medium: no loader for the census files. **All 6 accepted and fixed in section 9**: the scope file records the 43 rule sites and their split; J4 to J6 run on `fixtures.trial()`; the two workflow files are joined into one; `export_data`, `init` and `validate` take a `pages_for(snapshot)` callback; a second product test runs `init`; `guide.load_census()`. No ruling was needed. |

| 6 | Confirms the fixes of round 5 (ordered by the operator, 09:02). | `tamheed-i9-202612240902-cfdf` | SENT 2026-12-24 09:02 (22,117 chars, marker `6R3-LYNX`). If "ready": submit the plan. **DONE ok** 09:04. | All 6 round 5 items are **fixed**. **Verdict: not ready**, for 3 small faults: 1 high, 2 medium. High: the new `init` test had no store to validate against, because `init` returned nothing. Medium: "the same files" could not hold for an empty folder; the full fixture did not promise a Draft requirement for trial job J3. **All 3 accepted and fixed**: `init` returns its `Snapshot` and `validate_snapshot` takes it; the `init` test states its exact file set; `fixtures.full()` promises a Draft requirement. New faults per round: 15, 25, 24, 13, 6, 3. |

| 7 | Confirms the fixes of round 6 (ordered by the operator, 09:09). | `tamheed-i9-202612240909-b87b` | SENT 2026-12-24 09:09 (22,547 chars, marker `9W5-KESTREL`). **DONE ok** 09:10. | All 3 round 6 items are **fixed**. No new fault: "no new ownership conflict, missing read, interface mismatch, untestable done-when or wave break". **Verdict: READY TO EXECUTE. "Fix first: nothing; start T0."** The loop ends here: 7 rounds, 86 findings, each with a disposition in this table. |

After round 2 the task table is rewritten with, for each row: owned files, files to read,
the interface, done-when, the wave and the agent.

### Round 2 outcome (operator's rulings, 2026-12-24 08:45)

| Ruling | Change |
|---|---|
| **One run example per rule.** | Every write guard and every readiness rule carries one case that is run on the real engine during the build. The result is stored beside the rule and printed in the instructions. |
| **Push at the end of step 1: allowed.** | I push `feat/md-export` and open a draft PR when M1 is done. I never merge. |
| **The operator checks a tiny Obsidian sample first.** | A stop after T0. Then the ACMP-size export at the end of M1. |

## 8. THE EXECUTABLE TASK LIST (replaces the task table and the milestones of section 5)

Sections 3 and 7 and the rulings stay in force. Where an older line differs, this section wins.

### 8.1 The product, final

`python tamheed_md export <package-dir> <out-dir>` · `validate <out-dir> <package-dir>` ·
`init <out-dir> --name --title --profile`.

```
<out>/index.md
<out>/guide/   format.md  families/<table>.md  operations.md  gates.md  readiness.md
               builders.md  workflows.md  method.md  not-in-this-export.md  coverage.md
<out>/data/    package.md  registry.md  omissions.md  trace-edges.md
               <table>/<ID>.md (the record)   <table>.md (built at export)
<out>/reference/  schema.sql  rules.json  manifest.json
<out>/.gitattributes
```

### 8.2 The format rules that every task obeys

| Rule | Text |
|---|---|
| Record | An entity file is the record. It holds a `column \| value` table in schema order, the custom fields as a key/value table, and a built `Links` list. |
| One encoding | The codec gives every value exactly one written form. A simple value is inline. Any other value (a newline, a `\|`, a backtick, `<`, a link, leading or trailing space, over 120 characters) is a long value. Input that fits no form is refused with file and line. |
| Long values | Rendered Markdown between two hidden marker lines that name the column. A value that holds a marker line or a control character is fenced instead, with a fence longer than any run inside it. |
| Types | Null, the empty string, text, integers and JSON values of custom fields keep their type. `validate` compares with type (`1` is not `true`). |
| Links | A reference column, an edge and a `Links` entry are standard relative Markdown links. No wikilinks. |
| Built text | Family tables, `Links` lists and the two index blocks sit between hidden markers. The entity file wins over built text. |
| File names | ASCII only: anything outside `[A-Za-z0-9._-]` and a trailing dot is percent-encoded. A case collision, or a relative path over 200 characters, is refused. |
| Bytes | UTF-8, LF, no BOM, no wall clock. Rows in the engine's id order. |
| Left out | 43 of 44 stored tables. Standup rows, `RPT-` edges and `RPT-` references are left out and listed in the manifest. |
| Safe export | Fingerprint every store file before and after the read; fail on a change. Render into a temporary sibling folder; rename on success; write the manifest last. Refuse a non-empty target and a path inside the package. |

### 8.3 Rules for every sub-agent (S = `opus`, medium effort)

1. Own only the files in your row. Touch no other file. No git command that changes state. Never run `check.py`.
2. Tests first: write the test, run it, show it fail, then make it pass. Report the failing output, the test count and the line coverage of your files.
3. Python 3.10 floor. Stdlib only. Type hints. Functions under 50 lines. No platform branch and no version branch.
4. Never print row text (the Windows console is cp1252). Files are UTF-8 with LF.
5. Plain English in every string and Markdown file: zero hard findings from `python plugins/tamheed/server/ste_lint.py <file> --mode strict`.
6. Read `tamheed_md/FORMAT.md` and `plans/264-md-export.md` section 8 first.
7. Your last message is your deliverable: what you built, the evidence, what you could not do.

### 8.4 The tasks (SUPERSEDED by section 9 after round 3)

| ID | Wave | Owner | Owns (creates) | Reads | Interface | Done when |
|---|---|---|---|---|---|---|
| T0 | 0 | M | Branch `feat/md-export`; `plans/264-md-export.md`; `tamheed_md/FORMAT.md`; `tests/tamheed_md/golden/*` (row ↔ Markdown pairs, hostile cases included); `tests/tamheed_md/fixtures.py`; `tests/tamheed_md/cover.py` (the tracer); module stubs; the lint 14 roster in `check.py`; a 20-file Obsidian sample in the scratchpad | sections 8.1, 8.2 | `fixtures.full()`, `fixtures.sparse()`, `fixtures.hostile()` each return a package folder built through the real tools | `python check.py` green. The tracer is green on Python 3.10 to 3.13. One page and one census entry pass the plain-English lint. A headless session started with no plugin lists no Tamheed tool. **Stop: the operator opens the sample in Obsidian.** |
| T1 | 1 | S | `tamheed_md/codec.py`, `tests/tamheed_md/test_codec.py` | `FORMAT.md`, the golden pairs | `encode(value, sql_type) -> Written`, `decode(written, sql_type) -> value`, `encode_attr`, `decode_attr` | Every golden pair holds both ways. `decode(encode(v)) == v` with type for 2,000 seeded hostile values. Ambiguous input raises with a reason. |
| T3 | 1 | S | `tamheed_md/facts.py`, `tests/tamheed_md/test_facts.py` | `docs/guide/extract.py`, `plugins/tamheed/db/store.py`, the server's constants | `schema_sql() -> str`, `rules() -> dict` with the fixed keys: `families`, `columns`, `id_patterns`, `allowed_values`, `references`, `relations`, `event_types`, `server_only_events`, `plugin_skills`, `plain_words`, `versions` | The flattened DDL rebuilds a `sqlite_master` equal to `store.connect()`. Every key is present and read from the engine; no constant is typed. |
| T4 | 1 | S | `tamheed_md/source.py`, `tests/tamheed_md/test_source.py` | `plugins/tamheed/db/store.py` | `read(package_dir) -> Snapshot(tables, left_out, registry_status)`; raises `WrongShape`, `Moved` | Refuses a wrong-shape store, a pre-v4 store and a store that changes during the read. Accepts a sparse store. Marks a family "not registered" apart from "empty". Lists every left-out item. |
| T2a | 1 | S | `tamheed_md/census/write_guards_upsert.json`, `tests/tamheed_md/census_run_a.py` | `entity_upsert` and every function it calls (`tamheed_server.py:2508-3374`) | Each entry: `id`, `engine_source`, `families`, `statement`, `builder_step`, `example` (an engine call and its expected result), `result` (what the engine returned) | An AST count of refusal sites and of SQL writes in those functions equals the entries plus stated exclusions. Every `example` was run on the engine and `result` matches. |
| T2b | 1 | S | `tamheed_md/census/write_guards_other.json`, `tests/tamheed_md/census_run_b.py` | `progress_update`, `audit_record`, `work_bind`, the header write, the family declaration, the named triggers | same entry shape | same bar; each silent write has a before and after example, the one-way auto-advance included |
| T6 | 2 | S | `tamheed_md/mdparse.py`, `tests/tamheed_md/test_mdparse.py` | `FORMAT.md`, the golden pairs, `codec.py` | `parse(out_dir) -> tables`; raises `Malformed(file, line, reason)` | Meets every golden pair. Refuses each malformed golden with file and line. **Finished before T5 starts; never sees a renderer.** |
| T2c | 2 | S | `tamheed_md/census/readiness_a.json`, `tests/tamheed_md/census_run_c.py` | `gate_run`, the first 18 rule sites of `_readiness_report` and their helpers | Each entry: `id`, `engine_source`, `helpers`, `scope`, `severity`, `population`, `test`, `special_statuses`, `constants`, `example`, `result` | Every rule site that `extract.readiness_rules()` lists in this half has an entry. Every `example` was run and `result` matches. |
| T2d | 2 | S | `tamheed_md/census/readiness_b.json`, `tests/tamheed_md/census_run_d.py` | the other rule sites of `_readiness_report`, the 11 judgment and warn gates | same | same bar |
| T2e | 2 | S | `tamheed_md/census/use_cases.json` | all of `plugins/tamheed/server/*.py` and `db/store.py`, by AST | One row per tool (22), parameter (60), file-writing site, file-reading site, hook behaviour, and refusal site outside T2a and T2b. Each row: `id`, `engine_source`, `kind`, `page` or `no_place_here` with a reason | The AST counts of each kind equal the rows. No row is without a page or a reason. |
| T5 | 3 | S | `tamheed_md/mdrender.py`, `tests/tamheed_md/test_mdrender.py` | `FORMAT.md`, the golden pairs, `codec.py`, `mdparse.py` | `render(snapshot, facts) -> dict[path, bytes]` | Meets every golden pair. Two renders are byte-identical. Every exported family renders, empty and unregistered ones too. `parse(render(x)) == x` with type on every fixture. |
| T7 | 4 | S | `tamheed_md/export.py`, `validate.py`, `__main__.py`, `tests/tamheed_md/test_cli.py` | T1 to T6 | The three commands; exit 0 clean, 1 differences, 2 error | **First on one family (`adrs`) end to end, then on all.** Export → validate clean on every fixture, the hostile one included. Each validate check fails on its own seeded fault: a changed value, a changed type, a broken link, a stale built block, an extra file, a missing file. A failed export leaves no target folder. `init` writes every family document, the seeded registry and the header, and leaves no open package. |
| T8 | 5 | S | `tamheed_md/guide.py`, `tests/tamheed_md/test_guide.py` | `facts.py`, the five census files, `docs/guide/content.py` | `guide(snapshot, facts, census) -> dict[path, bytes]`: `index.md`, `format.md`, `families/*`, `operations.md`, `gates.md`, `readiness.md`, `coverage.md`, `not-in-this-export.md` | Every census row and every engine fact appears on its page or on the not-in-this-export page. Every write recipe ends with the two built-text steps. `coverage.md` has no empty row. Every run example is printed beside its rule. |
| T9 | 5 | S | `tamheed_md/guide_static/builders.md` | the five census files, `FORMAT.md` | plain Markdown | Every recipe step names a census id or a format rule. It holds the manual audit recipe and the version stop rule. |
| T10a | 5 | S | `tamheed_md/guide_static/workflows_a.md` | 12 skills, listed in the brief | plain Markdown | Each source is described; each kept rule names its source section. |
| T10b | 5 | S | `tamheed_md/guide_static/workflows_b.md` | the other 11 skills | plain Markdown | same |
| T11 | 5 | S | `tamheed_md/guide_static/method.md` | the `tamheed` skill and `references/*.md` | plain Markdown | All 22 stages and adopt mode appear, each with its inputs, outputs and writes. |
| T12 | 6 | S (a new agent) | `plans/evidence/264-review.md` | everything from T2a to T11 | A list: wrong, unsupported, missing | Every hand-written claim is checked against the code. Every census example is run again. I fix; the reviewer checks the fixes. |
| T13 | 7 | M | `check.py` `SUITES`; `docs/guide/content.py` (one entry, EN + AR); `index.html` (rebuilt); `tests/README.md`; `tests/test_tamheed_md.py`; `CLAUDE.md`; `tamheed_md/README.md` | | | `python check.py` green. (The suite is registered at M1; the rest at M3.) |
| T14 | 7 | M + reviewers | | | | Python, security and silent-failure reviews closed. 100% line coverage, gated. Branch coverage measured once and reported with each gap explained. |
| T15 | 8 | M | the trial harness in the scratchpad | an export of the fixture and of the ACMP copy | 6 jobs, each under a budget cap | The cost bound is reported and the operator has said yes. Each job's parsed rows equal the engine's rows for the same job (ids and times aside). The built text equals its rule after every write job. The report names the coverage rows the trial did not touch. |
| T16 | 8 | M | | | | CI green on ten legs. The final report. |

### 8.5 Milestones and stops

| # | Tasks | Exit proof | Stop |
|---|---|---|---|
| M0 | T0 | See T0 | **The operator opens the 20-file sample in Obsidian.** |
| M1 | T1, T3, T4, T6, T5, T7; the suite registered | Export → validate clean on every fixture and on the ACMP copy (read from ACMP's git as blobs). Then the allowed push, the draft PR, CI green on ten legs. | **The operator opens the ACMP-size export in Obsidian.** |
| M2 | T2a to T2e, T8 to T12 | `coverage.md` has no empty row. Every run example matches the engine. The review is closed. | none |
| M3 | T13, T14 | `check.py` green; reviews closed | none |
| M4 | T15, T16 | The trial passes; CI green | **The trial's cost, before it runs.** |

A wave holds at most five sub-agents. The census tasks start in waves 1 and 2 beside the data
tasks, because they need only T0. I review each diff and run the suite before the next wave.

## 9. THE EXECUTABLE TASK LIST, corrected after round 3 (replaces 8.4 and 8.5)

Sections 8.1, 8.2 and 8.3 stay. The operator asked for two more review rounds (4 and 5).

### 9.1 Round 3 outcome (operator's rulings, 2026-12-24 08:50)

| Ruling | Change |
|---|---|
| **The run examples run once, during this build.** | They are not part of `check.py`. A command re-runs them on demand. "No tracking" holds. |
| **Render everything.** | Long text is formatted Markdown, raw HTML and Obsidian embeds included. `index.md` warns that stored text is live in a viewer. The fence is used only for a value that holds a marker line or a control character. |
| **Two more rounds.** | Round 4 checks this section. Round 5 confirms the fixes of round 4. |

### 9.2 Shared types (T0 writes them into `FORMAT.md` before wave 1)

| Name | Definition |
|---|---|
| `Row` | `dict[str, None \| str \| int]`: column name to value, in schema column order. `custom_attributes` holds the stored text. |
| `Tables` | `dict[str, list[Row]]`: table name to rows, in the engine's id order. |
| `LeftOut` | `(table, key, column or None, reason)` |
| `Snapshot` | `tables: Tables`, `left_out: list[LeftOut]`, `registry_status: dict[str, str]` with the values `registered` and `not-registered` |
| `Written` | `form`: `inline`, `marked` or `fenced`; `text: str` |
| `Files` | `dict[str, bytes]`: a path relative to `<out>`, with `/`, to the file's bytes |
| `Census` | `dict[str, CensusFile]`: the census file's stem to its content. A census file is `{"entries": [...], "exclusions": [{"id", "engine_source", "reason"}]}`. Every entry has `id`, `engine_source`, and either `page` (the guide page that shows it) or `no_place_here` (a reason) |
| Link check | Only the links that the tool writes are checked: reference columns, edges, `Links` entries. A link inside a stored value is never checked. |
| Tool version | One constant, `TOOL_VERSION = "1"`, in `tamheed_md/__init__.py` (owned by T0). It is the one typed constant. |

### 9.3 The tasks

`S` = one sub-agent (`opus`, medium effort). `M` = the main agent. T0 owns every shared file;
no later row creates a file that another row owns.

| ID | Wave | Owner | Owns (creates) | Reads | Interface | Done when |
|---|---|---|---|---|---|---|
| T0 | 0 | M | `plans/264-md-export.md`; `tamheed_md/__init__.py`, `FORMAT.md` (the internal contract: grammar, types, signatures), `tamheed_md/guide_static/format.md` (the builder's page: the grammar and the rebuild rule only); `tests/tamheed_md/golden/*`, `tests/tamheed_md/test_census_tool.py`; `tests/tamheed_md/fixtures.py`, `cover.py`, `census_tool.py`, `census_scope.json`; the lint 14 roster in `check.py`; in the scratchpad: a 20-file Obsidian sample, one sample page and one sample census entry | `tests/test_mcp_contract.py` (how a package is built in tests), `docs/guide/extract.py`, the server's constants | `fixtures.full()` (every exported family has at least one row, and at least one requirement is Draft), `sparse()`, `behind()` (a registry that lacks newer families), `hostile()`, `trial()` (it holds one wrong edge to retire, one requirement that is one Met verdict short, and one slice ready to close): each returns a package folder built through the real tools. `census_tool.py run <file>` runs every example of a census file on the engine with the clock frozen and compares normalized assertions; `census_tool.py count <scope>` prints the AST counts. `census_scope.json` assigns every function of the write closure to T2a or T2b, by an AST run. The same file has a second part, `readiness`, taken from `extract.readiness_rules()` with no AST: it lists all 43 rule sites by name and scope, the first 17 package sites for T2c, the other 16 package sites and the 10 phase and slice sites for T2d. | `python check.py` green. The tracer green on Python 3.10 to 3.13. `test_census_tool.py` proves the tool on a made-up scope and census file: the counts are right, an example with an id and a time is normalized, and every function and rule site is assigned exactly once. The sample page and sample entry pass the plain-English lint. A headless session started with no plugin lists no Tamheed tool. A test proves that no id the DDL admits can form a reserved Windows name once encoded. **Stop: the operator opens the Obsidian sample and answers five checks: links are followed; backlinks and the graph count them; long text is formatted; no marker text shows; an encoded file name opens.** |
| T1 | 1 | S | `tamheed_md/codec.py`, `tests/tamheed_md/test_codec.py` | `FORMAT.md`, the golden pairs | `encode(value: None \| str \| int, sql_type: str) -> Written`; `decode(w: Written, sql_type: str)`; `encode_attr(value: object) -> Written`; `decode_attr(w: Written) -> object`; `Malformed(reason)` | Every golden pair holds both ways. `decode(encode(v))` equals `v` with type for 2,000 seeded hostile values. Ambiguous input raises `Malformed`. |
| T3 | 1 | S | `tamheed_md/facts.py`, `tests/tamheed_md/test_facts.py` | `docs/guide/extract.py`, `plugins/tamheed/db/store.py`, the server's constants, `plugins/tamheed/.claude-plugin/plugin.json`, `tamheed_md/__init__.py` (`TOOL_VERSION`) | `schema_sql() -> str`; `rules() -> dict` with exactly the keys `families`, `columns`, `id_patterns`, `allowed_values`, `references`, `relations`, `event_types`, `server_only_events`, `plugin_skills`, `plain_words`, `versions` (`tool`, `engine`, `schema`) | The flattened DDL rebuilds a `sqlite_master` equal to `store.connect()`. Every key is present. Every value but `versions.tool` is read from the engine. |
| T4 | 1 | S | `tamheed_md/source.py`, `tests/tamheed_md/test_source.py` | `plugins/tamheed/db/store.py`; `ENTITY_TABLES`, `BASELINE_ENTITY_TYPES` in the server | `read(package_dir) -> Snapshot`; raises `WrongShape(reason)`, `Moved(file)` | Refuses a wrong-shape store, a pre-v4 store and a store that changes during the read. Accepts `sparse()` and `behind()`. `registry_status` is right for each. Every left-out item is listed. |
| T2a | 1 | S | `tamheed_md/census/write_guards_upsert.json` | the functions that `census_scope.json` gives to T2a | Each entry: `id`, `engine_source`, `page`, `families`, `statement`, `builder_step`, `example` (an engine call and normalized assertions) | `census_tool.py count T2a` equals the entries plus stated exclusions. `census_tool.py run` passes on the file. |
| T2b | 1 | S | `tamheed_md/census/write_guards_other.json` | the functions that `census_scope.json` gives to T2b; `plugins/tamheed/db/schema.sql` and the migrations (the 8 named triggers and the index-trigger block) | same entry shape | Same bar. Each silent write has a before and after example, the one-way auto-advance included. One entry states the rule of the 80 index triggers: an id is unique across all families. |
| T6 | 2 | S | `tamheed_md/mdparse.py`, `tests/tamheed_md/test_mdparse.py` | `FORMAT.md`, the golden pairs, `codec.py` | `parse(out_dir) -> Tables`; `built(out_dir) -> Files` (the built text as found); raises `Malformed(file, line, reason)` | Meets every golden pair. Refuses each malformed golden with file and line. A link inside a stored value is kept as text. **Finished before T5 starts.** |
| T2c | 2 | S | `tamheed_md/census/readiness_a.json` | the rule sites that `census_scope.json` gives to T2c, with their helper functions; `gate_run` | Each entry: `id`, `engine_source`, `helpers`, `page`, `scope`, `severity`, `population`, `test`, `special_statuses`, `constants`, `example` | Every site given to T2c has an entry. All 8 mechanical gates have an entry with a run example. `census_tool.py run` passes. |
| T2d | 2 | S | `tamheed_md/census/readiness_b.json` | the rule sites given to T2d, with helpers; `plugins/tamheed/references/quality-gates.md` and `check.py` for the 5 judgment and 6 warn gates | same | Every site given to T2d has an entry. All 11 judgment and warn gates have an entry (no run example: they are judged by a person). `census_tool.py run` passes. |
| T2e | 2 | S | `tamheed_md/census/use_cases.json` | `plugins/tamheed/server/*.py`, `db/store.py`, `hooks/hooks.json`, `docs/guide/extract.py` | One row per tool (22), parameter (60), file-writing site, file-reading site, hook behaviour, and refusal site outside T2a and T2b. Each: `id`, `engine_source`, `kind`, `page` or `no_place_here` with a reason | `census_tool.py count T2e` equals the rows, per kind. No row lacks a page or a reason. |
| T5 | 3 | S | `tamheed_md/mdrender.py`, `tests/tamheed_md/test_mdrender.py` | `FORMAT.md`, the golden pairs, `codec.py`, `mdparse.py` | `render(snapshot: Snapshot, rules: dict) -> Files` for `data/` only | Meets every golden pair. Two renders are byte-identical. Every exported family renders, empty and not-registered ones too. The test writes the files to a temp folder and asserts `parse(tmp) == snapshot.tables` with type, on every fixture. |
| T7 | 4 | S | `tamheed_md/export.py`, `validate.py`, `tests/tamheed_md/test_export_validate.py` (no `__main__.py`: T13b owns it) | T1 to T6 | `PagesFor = Callable[[Snapshot], Files]`. `export_data(package_dir, out_dir, pages_for: PagesFor \| None = None)` reads the snapshot, writes `data/`, `reference/`, `.gitattributes`, then writes what `pages_for(snapshot)` returns. `init(out_dir, name, title, profile, pages_for: PagesFor \| None = None)` makes the temporary store, reads its snapshot, then does the same, and returns that `Snapshot`. `validate(out_dir, package_dir, pages_for: PagesFor \| None = None) -> Report`: it reads the store's snapshot and calls `validate_snapshot(out_dir, snapshot, pages_for) -> Report`, which a caller that already holds a snapshot uses directly. `pages_for(snapshot)` gives the expected text of every page outside `data/`. `Report.code` is 0 clean, 1 differences, 2 error | **First on the `adrs` family alone, then on all.** Export → validate clean on every fixture. Each check fails on its own seeded fault: a changed value, a changed type, a broken written link, a stale built block, an extra file, a missing file. A failed export leaves no target folder. `init` writes every exported family, the engine's baseline registry rows and the header, writes no standup page, and leaves no open package. |
| T13a | 4b, after T7 is merged | M | `tests/test_tamheed_md.py`; `check.py` `SUITES`; `docs/guide/content.py` (one `suite.*` entry, EN + AR); `index.html` (rebuilt by `docs/guide/build.py`); `tests/README.md` | | The registered suite runs every `tests/tamheed_md/test_*.py` under `cover.py` and asserts 100% line coverage of `tamheed_md/*.py` | `python check.py` green. Then the allowed push, the draft PR, and every CI job green. |
| T8 | 5 | S | `tamheed_md/guide.py`, `tests/tamheed_md/test_guide.py` | `FORMAT.md`, `facts.py`, the five census files, `docs/guide/content.py` | `load_census() -> Census` reads the five files of `tamheed_md/census/`. `pages(snapshot: Snapshot, rules: dict, census: Census) -> Files` for the GENERATED pages only: `index.md`, `guide/families/*`, `operations.md`, `gates.md`, `readiness.md`, `coverage.md`, `not-in-this-export.md`. It copies no static file. An entry with `no_place_here` goes to the not-in-this-export page | Every census entry and every engine fact is on its `page` or on the not-in-this-export page. Every write recipe ends with the two built-text steps. `coverage.md` has no empty row. Each run example is printed beside its rule. `index.md` carries the limits and the live-text warning. |
| T9 | 5 | S | `tamheed_md/guide_static/builders.md` | the five census files, `FORMAT.md`, `facts.py` (the keys of `rules.json`) | plain Markdown | Every recipe step names a census id or a format rule. It holds the manual audit recipe and the version stop rule. |
| T10a | 5 | S | `tamheed_md/guide_static/workflows-a.md` | the skills `package-writes`, `reading-the-record`, `operator-interview`, `session-handoff`, `written-claims`, `test-evidence`, `ci-evidence`, `measurement-evidence`, `plain-english`, `orient-resume`, `package-onboarding`, `integrity-check` | plain Markdown | Each of the 12 is described. Each kept rule names its source section. No slate, no HTML page, no loop. |
| T10b | 5 | S | `tamheed_md/guide_static/workflows-b.md` | the skills `slice-kickoff`, `slice-review`, `phase-close`, `progress-sync`, `defect-triage`, `drift-register`, `replan-deferred`, `register-liveness`, `release-close-out`, `skill-promote`, `ste-rewrite` | plain Markdown | Each of the 11 is described. Same bar. |
| T11 | 5 | S | `tamheed_md/guide_static/method.md` | `plugins/tamheed/skills/tamheed/SKILL.md`, `plugins/tamheed/references/*.md` | plain Markdown | All 22 stages appear, each with its inputs, outputs and writes. Adopt mode is described as steps by hand; its scanner is named as left out. |
| T13b | 6 | M | `tamheed_md/product.py`, `tamheed_md/__main__.py`; `tests/tamheed_md/test_product.py`; `CLAUDE.md`; `tamheed_md/README.md` | T7, T8, and the static pages of T0, T9, T10a, T10b, T11 | `product.pages_for(snapshot) -> Files`: it calls `facts.rules()`, `guide.load_census()` and `guide.pages(...)`, then adds the static pages into `guide/`: `format.md`, `builders.md` and `method.md` copied as they are, and `workflows-a.md` followed by `workflows-b.md` joined into one `workflows.md`. `__main__.py` holds the three commands and passes `product.pages_for` to `export_data`, `init` and `validate` | One test exports `fixtures.full()` and finds exactly the files of section 8.1. A second test runs `init` and keeps the `Snapshot` it returns. It finds every page of `guide/`, `reference/` and `index.md`, every non-entity table and every family table, and zero entity files. `validate_snapshot` on that snapshot is clean. There is no standup page and no open package. `validate` is clean on it, and fails on a seeded stale block of `index.md`. The exit codes are 0, 1 and 2. `python check.py` green. |
| T12 | 7 | S (a new agent) | `plans/evidence/264-review.md` | the assembled export of `fixtures.full()`; T2a to T11 | A list: wrong, unsupported, missing; each with the claim and the code line | Every hand-written claim is checked against the code. Zero open findings are recorded, with the reviewer's sign-off, after my fixes. |
| T14 | 8 | M + reviewer agents | `plans/evidence/264-reviews.md`: one section per reviewer (Python, security, silent failure) with its findings and sign-off, and one coverage section | `tamheed_md/`, `tests/tamheed_md/` | `python tests/test_tamheed_md.py` (the line gate). `uvx coverage run --branch -m unittest discover tests/tamheed_md` then `uvx coverage report` (once) | The Python, security and silent-failure reviews are closed. The line gate is 100%. The branch figure and each gap are written in the coverage file. |
| T15 | 9 | M | `plans/evidence/264-trial.md`; the harness in the scratchpad | `mdparse.py`, `source.py`, the engine's tools | Seven headless jobs, each under `--max-budget-usd`. **J0** control: the session's init event lists no plugin and no MCP server. **J1** on the ACMP-copy export: list what links to one named requirement, both ways; compared with the engine's `trace_query`. On an export of `fixtures.full()`: **J2** add a defect with one link; **J3** change a Draft requirement's statement. On an export of `fixtures.trial()`: **J4** retire a wrong edge and write the right one; **J5** record the last Met verdict of a requirement; **J6** close a slice. For J2 to J6 the same job is done through the engine on a second copy, and the parsed rows are compared | The cost bound (7 × the cap) is reported and the operator has said yes. Each job's rows equal the engine's, ids and times aside. Built text equals its rule after J2 to J6. The file names the coverage rows the trial did not touch. A budget stop is reported as a stop, not as a failure. |
| T16 | 10 | M | `plans/evidence/264-final.md` | the trial file, `.github/workflows/ci.yaml` | | Every CI job is green (the ten check legs and the other jobs of the workflow). The file records the commit and the run. |

### 9.4 Milestones and stops

| # | Tasks | Stop for the operator |
|---|---|---|
| M0 | T0 | **Open the 20-file sample in Obsidian; answer the five checks.** |
| M1 | T1, T3, T4, T6, T5, T7, T13a | **Open the ACMP-size export in Obsidian.** Before that: export → validate clean on every fixture and on the ACMP copy (read from ACMP's git as blobs), the push, every CI job green. |
| M2 | T2a to T2e, T8 to T11, T13b, T12 | none |
| M3 | T14 | none |
| M4 | T15, T16 | **The trial's cost, before it runs.** |

The census tasks run in waves 1 and 2 beside the data tasks. A wave holds at most five
sub-agents. After M1, CI is the Python version matrix; I do not repeat local version runs.

## 10. T0 handoff (written 2026-12-24 09:20, before a fresh session)

### 10.1 State of T0

| Item | State |
|---|---|
| Branch `feat/md-export` off `main` (`24e3ed1`) | done, nothing committed yet |
| `plans/264-md-export.md` | done (this file; the master copy) |
| `tamheed_md/__init__.py` with `TOOL_VERSION = "1"` | done |
| Lint 14 roster in `check.py` (`tamheed_md/README.md` flavored; `tamheed_md/*.py` and `tamheed_md/*.md` strict) | done; `python check.py lint` passed with 118 files, 0 hard |
| Empty folders `tamheed_md/census`, `tamheed_md/guide_static`, `tests/tamheed_md/golden`, `plans/evidence` | made (git does not track an empty folder) |
| `tamheed_md/FORMAT.md` | **next**; the draft is 10.2 |
| `tamheed_md/guide_static/format.md` | not started |
| Golden pairs, `fixtures.py`, `cover.py`, `census_tool.py`, `census_scope.json`, `test_census_tool.py` | not started |
| The 20-file Obsidian sample, the sample page and sample census entry, the headless probe, the reserved-name proof | not started |

### 10.2 Grammar DRAFT for `FORMAT.md` (my design, not yet ruled on; finalize it there)

**Entity file** `data/<table>/<file>.md`:

1. Line 1: `# <ID>`.
2. A hidden line `<!-- tamheed:entity table=<table> -->`.
3. A table `| column | value |` with one row per schema column, in schema order.
4. One block per long value, after the table, in column order.
5. When the row has custom fields: a heading `## Custom fields` and a `| key | value |` table, then the blocks of its long values.
6. The built `Links` list, last.

**The value cell, exactly one form per value:**

| Value | Cell |
|---|---|
| null | empty |
| the empty string | `""` |
| an integer (an INTEGER column) | the digits, with `-` when negative |
| simple text | the text. Simple means: 1 to 120 characters; no newline; none of `\|`, a backtick, `<`, `[`, `]`, `\`; no leading or trailing space; not equal to `""`, `(long)`, `(fenced)` or `(fields)` |
| a reference (a foreign-key or entity-index column) whose id is simple | `[ID](../<table>/<file>.md)`; the parser takes the link text |
| any other text | `(long)`, and the value is in a marked block |
| text that holds `<!-- tamheed:` or a control character other than newline and tab | `(fenced)`, and the value is in a fenced block |
| `custom_attributes` whose stored text is a JSON object | `(fields)`, and the keys are in the custom-fields table |

**A marked block:** a line `<!-- tamheed:value column=<name> -->`, then the value's lines,
then a line `<!-- tamheed:end column=<name> -->`. The value is the lines between, joined by
a newline. So a value that ends in a newline shows one empty line before the end marker.

**A fenced block:** the same two marker lines, with a fence inside them. The fence is
backticks, one longer than the longest run of backticks in the value, three at least. The
info string is `text` when the value has no control character, and `json` when it has one:
then the one line inside is the value as a JSON string literal.

**Custom fields:** the key cell is the key when it is simple, else a JSON string literal.
The value cell is a JSON literal when it is short and simple (`true`, `12`, `null`,
`"text"`). A long string value is `(long)` with a marked block named `attr:<key>`. An
object or a list is `(fenced)` with a `json` fence, indented by two. The parser gives
`custom_attributes` back as `json.dumps(obj, ensure_ascii=False)`. `validate` parses both
sides and compares with type, so `1` is not `true` and `1` is not `1.0`. Stored text that
is not a JSON object is treated as plain text of the column.

**Built text:** `<!-- tamheed:built name=<name> -->` ... `<!-- tamheed:end-built name=<name> -->`.
Names: `links` (in an entity file), `table` (a family table), `statistics` and
`start-here` (in `index.md`).

**A family table** `data/<table>.md`: one built block. Its columns are the schema columns,
then the declared custom fields. The id cell is a link to the entity file. A long value's
cell is `[(long)](<table>/<file>.md)`. Only simple values are inline, so no cell holds a `|`.

**The other tables:** `package.md` is written like one entity file. `registry.md`,
`omissions.md` and `trace-edges.md` are tables with one row per store row; a long value in
them uses a marker with `column=<name> row=<key>`. Both ends of an edge are links.

**Open points to settle in `FORMAT.md`:** the exact start-here and statistics blocks; the
key of a row in `registry.md` and `omissions.md`; the order of rows in `trace-edges.md`
(the store's primary key: `from_id`, `to_id`, `relation`); the percent-encoding function
and the 200-character path check; what `Links` lists (edges out, edges in, and rows whose
reference column names this id).

### 10.3 Facts already measured (do not measure again)

| Fact | How |
|---|---|
| The line tracer works on Python 3.10 to 3.14: executable lines from `code.co_lines()` walked over nested code objects, with `None` dropped; `'line'` events from `sys.settrace`. Zero false misses, and a seeded miss is found. | A torture file, run on each interpreter |
| Start tracing before the package's first import, and take the list of files from disk, or an unimported module reads as fully covered. The branch run must call the inner suites directly. | The advisor and the research run |
| Local interpreters: `python` is 3.13.7 (pyenv). 3.10.19, 3.11.14, 3.12.12 and 3.14.2 are under `C:\Users\ahammo\AppData\Roaming\uv\python\cpython-<version>-windows-x86_64-none\python.exe`. | `uv python list --only-installed` |
| This shell mangles a multi-line `python -c`. Send a script on stdin (`python -I - <<'PY'`), or write a file. Never print row text: the console is cp1252. | It failed twice in this session |
| ACMP's store is at `C:\Users\ahammo\Repos\acmp\tamheed-package\data`: 32 files, 8,594 rows, 6,570 entity ids. It loads at this repo's HEAD and load → dump equals disk. Its session holds `data/.lock`. Read it from ACMP's git as blobs into the scratchpad; never from the live folder; nothing of it enters this repo. | `store.load` in place, read-only |
| The flattened DDL (`SELECT sql FROM sqlite_master WHERE sql IS NOT NULL ORDER BY rowid`, joined with `;`) rebuilds an identical `sqlite_master`: 45 tables, 44 stored, 88 triggers, 12 views. | Rebuilt in a second connection |
| The engine's rule code behind the census: 72 functions, 3,157 lines. `entity_upsert` and what it calls: 67 functions. | An AST call-graph run |
| Headless flags that `claude --help` shows: `--setting-sources`, `--max-budget-usd`, `--permission-mode`, `--allowedTools`, `--agents`, `--output-format`. Researched, not measured: `--strict-mcp-config`, and the `system/init` event of `stream-json` lists tools and plugins. | `claude --help`; a docs lookup |

## 11. T0 result (2026-12-24, the session after the handoff)

T0 is done and stops for the operator. `tamheed_md/FORMAT.md` is the contract from here on.
Where section 10.2 and `FORMAT.md` differ, `FORMAT.md` is right.

### 11.1 What T0 made

| File | Content |
|---|---|
| `tamheed_md/__init__.py` | The shared code: the types of 9.2, `is_simple`, `file_name`, `name_text`, `link_target`, `target_name`, `in_id_order`, `fields_of`, `fields_text`, `normal`, `use_engine`, and the constants `INLINE_MAX`, `MARK`, `CONTROL`, `TOKENS`, `ID_ORDER_SQL`. 100% line coverage. |
| `tamheed_md/FORMAT.md` | The contract: grammar, types, every signature of 9.3, the golden files. |
| `tamheed_md/guide_static/format.md` | The builder's page: the grammar and the rebuild rule. |
| `tests/tamheed_md/golden/` | `values.json` (70 pairs), `attrs.json` (40), `refused.json` (42), `id_order.json` (8 lists), `snapshot.json` and `export/` (33 files of one small store), `malformed/` (24 files, each with its line and reason). |
| `tests/tamheed_md/fixtures.py` | `full`, `sparse`, `behind`, `hostile`, `trial`. Each asserts its promises through the engine. Two builds give equal bytes. |
| `tests/tamheed_md/cover.py`, `torture.py` | The line tracer and its torture file. |
| `tests/tamheed_md/census_tool.py`, `census_scope.json` | The scope of each census task, the check of a census file, the example runner. |
| `tests/tamheed_md/test_shared.py`, `test_fixtures.py`, `test_cover.py`, `test_census_tool.py` | 53 tests. `test_shared.py` holds the reserved-name proof. |
| `plans/evidence/scripts-264/` | T0's private reference implementation (`ref.py`) and the scripts that build the golden export and the sample. **No sub-agent reads this folder**: the reader (T6) and the writer (T5) must stay two separate works. |

### 11.2 Points that `FORMAT.md` settles (each one changes or adds to section 10.2)

| # | Point | Decision |
|---|---|---|
| 1 | The files with more than one row | One record grammar for entity files, `package.md`, `registry.md` and `omissions.md`. Only `trace-edges.md` is a flat table. No block needs a row key. |
| 2 | A reference to a hostile id | A reference is always a link. The reader takes the id from the target's file name. The text is the id when it is simple, else the file name. |
| 3 | `custom_attributes` (9.2 said "holds the stored text") | A `Row` holds the **normal form**: `json.dumps(fields, ensure_ascii=False)`. `source.read` gives it, so `parse(tmp) == snapshot.tables` of T5 holds. "Fields" follows the engine's `_attrs` rule, two bounds (64 levels, 1000 digits), and every key must be simple text. Any other text is plain text of the column, byte for byte. |
| 4 | The owner of the name function | `tamheed_md/__init__.py`, owned by T0. No 9.3 row owned it. |
| 5 | One written form | The law: `decode(w)` gives a value only when `encode` of it gives `w` back. It refuses every other form. |
| 6 | Control characters | An exact set (C0 without tab and newline, C1, U+2028, U+2029, the surrogates). U+007F is out: JSON has no escape for it. |
| 7 | An `INTEGER` column | Text there has a form (a field store holds one). A float has none: `source.read` raises `WrongShape`. |
| 8 | The field table | Header `custom field \| value`. A value block of a field is named `field=<file_name(key)>`. A record holds no heading. |
| 9 | The `Links` list | Edges out, edges in, then the rows that name the entity in a reference column. The journal's columns are left out (`in_links` false), as in the engine's `trace_query`. |
| 10 | `rules.json`, `manifest.json` | The shape of each key is in `FORMAT.md` section 10. |
| 11 | `mdparse.built` | Keys are `<path>#<name>`. |
| 12 | The census | A site key names one place (`server/tamheed_server.py:242:4`, `tool:x`, `trigger:x`, `readiness:package:x`, `gate:x`). `count <scope> <file>` passes when each site of the scope is the `engine_source` of exactly one entry or exclusion. The example of an entry is `{fixture, steps, before, expect, after}`. |
| 13 | What T2b, T2c and T2d also own | T2b: the 8 named triggers, `trigger:index`, the 11 columns that the engine fills, the 4 events that only the engine writes. T2c: the 8 mechanical gates. T2d: the 11 other gates. |

### 11.3 Facts measured in T0 (do not measure again)

| Fact | How |
|---|---|
| The ACMP copy (commit `65a7878`, 8,593 rows): of 3,277 titles, 1,941 (59%) are longer than 120 characters. Median 154, 90th percentile 1,780, longest 19,697. 149 titles are not simple only for a backtick or `<`. | `plans/evidence/scripts-264/measure.py` on the scratch copy |
| The same copy: 5 values hold marker text. 2,254 `custom_attributes` are objects, 0 are not, and 0 of 5,466 keys are not simple. | the same script |
| The same copy: the longest `Links` list has 281 entries with the journal's columns left out, and 960 with them. | the same script |
| `AC-153` of ACMP holds the text `SL-033` in `introduced_in`, an `INTEGER` column. The engine's code names that column one time (`record.py:194`) and no rule compares it. | `typeof()` on the scratch copy; `grep` |
| `entity_upsert` accepts: an id with `/`, `\|`, a space, `%`, a dot at the end or a newline; a title with CR or NUL; marker text; text and a **float** in an `INTEGER` column; `custom_attributes` in any form. It refuses a value that nests deeper than 32 levels. | `plans/evidence/scripts-264/probe_engine.py` |
| SQLite's `GLOB` reads a text up to its first NUL character only. So the DDL admits `ADR-7777`, a NUL, and any tail. | `tests/tamheed_md/test_shared.py` |
| The engine's rule `defects-closed` is indeterminate with no defect row, and then no slice is ready. `fixtures.trial()` holds one closed defect for that reason. | `readiness_check` on the fixture |
| Python 3.14 puts the annotations of a scope into a code object named `__annotate__`. Its lines never run. The tracer leaves that code object out. | `test_cover.py` on 3.10.19, 3.11.14, 3.12.12, 3.13.7 and 3.14.2: green on each |
| U1 is closed. A headless session with `--setting-sources ""`, run outside this repository, has no Tamheed tool, plugin, skill or MCP server in its init event. The control run with `--plugin-dir` lists the plugin, its MCP server (connected), 22 tools and 20 skills. | `claude -p ... --output-format stream-json --verbose`, read by `probe_init.py`. Cost: 0.006 USD |
| The same two runs: the account's own connectors (`claude.ai ...`) were in the init event of the control run and not in the other. So job J0 of T15 asserts "no Tamheed plugin and no Tamheed server", or uses `--strict-mcp-config`. | the same runs |
| The census scope at the engine of `24e3ed1`: T2a 71 sites (59 refusals, 12 SQL writes, 60 functions). T2b 57 (25, 8, and 24 named sites, 7 functions). T2c 25. T2d 37. **T2e 562** (22 tools, 60 parameters, 281 refusals, 20 SQL writes, 71 file writes, 97 file reads, 11 hook sites). | `census_tool.py count` |

T2e is large for one sub-agent. I decide at wave 2 whether to split it by module.

### 11.4 What waits for the operator

The five checks of the Obsidian sample, and four decisions that the sample shows:
the link form to an encoded file name, a value with a fence that never closes, the limit of
120 characters, and the text in `AC-153`.

### 11.5 The Obsidian check, measured by the main agent (operator's order, 2026-12-24)

The operator declined to open the sample and ordered a check by tool. No desktop tool was
connected. I started a second Obsidian 1.16.2 with its own profile folder
(`--user-data-dir`, so the operator's settings were not read or changed) and a debug port,
on a copy of the sample. A Node script read Obsidian's own link index and the rendered
pages over the DevTools protocol (`plans/evidence/scripts-264/cdp.mjs`, `ob_*.js`).

| Check | Result | Measured by |
|---|---|---|
| 1. Links are followed | **Pass.** 37 files indexed, 115 links resolved, 0 unresolved. 36 rendered links were clicked on 6 pages (a record, the edge table, a family table with its `(long)` cells, both encoded files): each opened its file. | `metadataCache.resolvedLinks`, `unresolvedLinks`; a click on each `a.internal-link` |
| 2. Backlinks and the graph | **Pass.** The backlinks of `FR-001` hold `AC-001`, `SL-001`, `DEC-001`, `PE-002`, `trace-edges`, `requirements` (and `acceptance_criteria`, `progress_entries`, `checks`). The local graph draws each line. | `getBacklinksForFile`; a screenshot of the local graph |
| 3. Long text is formatted | **Pass.** The statement shows a heading, bold text, its own table and a link. The field `review notes` shows a heading and a list. | the page's DOM in both views; two screenshots |
| 4. No marker text shows | **Reading view: pass** (0 marker lines). **Live Preview: each marker line shows as a grey comment line** (9 on `FR-001`). That is how Obsidian shows a comment in its editing view. | the text of the page in each view |
| 5. An encoded file name opens | **Pass, and the form is settled.** The `%25` form resolves for `FR-9%2Fx.md` and for `FR-10%7Cx.md`. The file name as it is resolves for `%2F` only: Obsidian reads `%7C` as `\|` and finds no file. `FORMAT.md` keeps `link_target`. | a probe note with four links, in the copy |

What the pages also showed:

| Observation | Consequence |
|---|---|
| A value with a fence that never closes (`FR-003`): the rest of the page is one code block, three marker lines show, and the links of the `Links` list are not indexed. | A loss in the viewer, and a loss of links. The operator rules. |
| A value block has no visible name in Reading view. The reader sees `statement \| (long)` in the table and then text with no label. | A proposal for the operator: one visible label line before each block. |
| The family table of `requirements` has 17 columns. At Obsidian's default line width the `title` column is about 70 pixels wide, so a short title wraps over six lines. | A longer inline limit makes this worse. The table needs fewer columns or the limit stays. The operator rules. |
| Obsidian shows the file name as a title above the page, so the `# <name>` line reads as a second title. | Kept: the line names the file in every other viewer. |

### 11.6 How the golden export was made, and the two guards

The 152 codec pairs are hand-written, and they agreed with `ref.py` at the first
comparison. The 33 files of `export/` and the 24 malformed files came from `ref.py` and a
read by eye. If `ref.py` reads `FORMAT.md` wrongly, the reader and the writer could copy
the fault. Two guards:

1. Each brief for T5 and T6 says: where a golden file differs from `FORMAT.md`, stop and
   report it. Never make the code match the golden file.
2. Before T6 starts, a new agent that reads only `FORMAT.md`, `snapshot.json` and `export/`
   writes a set of the files by hand and reports each difference. It never reads
   `plans/evidence/scripts-264/`.

### 11.7 The graph (the operator's finding, 2026-12-24)

The operator opened the sample and reported that the graph view does not show the relations
of the files rightly. Measured on the same second Obsidian, against the rows of the store:

| Measure | Result |
|---|---|
| The default global graph | 37 nodes and 87 lines. 19 nodes are entities. 25 lines join two entity files. **62 lines (71%) are not relations of the store**: they come from the family tables, `trace-edges.md`, `index.md` and `checks.md`. |
| The lines between entity files, against the store | The store holds 14 relations between two entities (edges and reference columns) and 1 edge of an entity to itself. Each one is drawn. None is missing and none is made up. As lines with no arrow, drawn equals true. |
| Direction | 10 of the 14 relations are drawn in both directions, because the `Links` list of the target links back. Only the 4 relations of the journal keep one direction. |
| The local graph of `FR-001` | 10 nodes. 5 are not entities: `requirements`, `acceptance_criteria`, `progress_entries`, `trace-edges`, `checks`. |
| The kind of a relation | Obsidian's graph has no label on a line. No format can show it there. |

Two fixes, each measured in the copy:

| Fix | Result |
|---|---|
| **Excluded files.** One file, `.obsidian/app.json`, with `userIgnoreFilters` that names the family tables, `trace-edges.md` and `index.md`. | The global graph and the local graph hold entities only: 19 nodes and 25 lines, and 5 nodes and 7 lines for `FR-001`. Each link in a page still works. `FR-001` keeps its 9 backlinks. Side effect: Obsidian's search leaves those files out. |
| A filter in `.obsidian/graph.json` (`path:/^data\/[a-z_]+\//`) | The global graph holds entities only. Obsidian keeps the filter. The local graph is not changed. |
| **Incoming entries as text.** In the `Links` list, an entry of the form `from` is text with the path as code, not a link. | With the first fix: 19 nodes and 15 lines, and the set of drawn arrows **equals** the set of the store's relations, each in its true direction. The backlinks pane still lists each source, because Obsidian builds it from the link of the source. |

Both fixes change the product: the first adds a viewer file to the export, the second
changes section 7.1 of `FORMAT.md`. The operator rules.

### 11.8 Consult with the reviewer on four format decisions (operator's order, 2026-12-24)

The operator answered each of the four questions of the T0 stop with: consult
`opencode-general-agent` first, then come back. The brief holds the facts, the measurements
M1 to M11 and the options. It does not hold my recommendations, so they do not anchor the
reply.

| Item | Value |
|---|---|
| Target | `opencode-general-agent` on `anas-mac-studio`, pane `wP:p1` |
| Request id | `tamheed-i9-202612241134-3b8e` |
| Payload | 12,880 characters, marker `4N8-PELICAN` |
| Questions | 1 the graph hubs; 2 the direction of a `Links` entry; 3 a fence that never closes; 4 a label for a value block |
| State | SENT 2026-12-24 11:35. **DONE ok** 11:38. It quoted the marker and counted 4 questions. It checked Obsidian's documentation for the Excluded files setting and for the graph filter. |

The reply, and what I measured to check it (the probe notes of `ob_probe.js`, in the copy):

| Question | The reviewer's choice | My check | My evaluation |
|---|---|---|---|
| 1. The graph hubs | **1C**: print the filter in `index.md`, and give the Excluded files setting as a snippet the reader can add. It rejects a `.obsidian` file as the default: the setting hides the tables from Obsidian's search (confirmed in the documentation), a copied `app.json` can replace a vault's own, and my filter matches nothing when the export sits below the vault root. | Each point is right. The filter `path:/^data\/` is anchored at the vault root. | Accepted. I recommended the `.obsidian` file before, and I change that. |
| 2. Direction | **2A**: incoming entries as text. It adds one risk: "the target's Backlinks pane no longer lists the source". | **Measured, and that risk is wrong.** With 2A the backlinks of `DEC-001` still hold `FR-001` and `NFR-1`. What leaves is the false reverse entry: `DEC-001` is no longer a backlink of `FR-001`, and it is an outgoing link of it. So the backlinks pane then equals "what links to it". | 2A, agreed by both. |
| 3. A fence that never closes | The fallback, with a CommonMark fence-state scan and not the odd count. It names inputs that the odd count reads wrongly, and other constructs that can swallow a page. It adds a defense: **put the `links` block and the field table before the value blocks.** | **Measured.** The odd count is wrong both ways: a fence of four backticks "closed" by three stays open (2 lines), and a closed fence with a tilde line inside renders well (3 lines). Constructs that swallow the rest of a page in Obsidian 1.16.2: an open fence (backtick or tilde), `<pre>`, `<script>`, a `$$` block, and `%%` alone on a line. Constructs that do not: an open HTML comment (the next marker line closes it), `<div>`, `<details>`, a callout, a list, indented code, a table, a footnote, `$` in a line. **With the `links` block first, its link is indexed and shown whatever the value holds.** | Accepted in full. The order is a guarantee with no detector. The scan then limits the loss on later value blocks, for fences only. |
| 4. A label | **4A**, as the first line inside the markers: `**column: statement**`, `**field: review notes**`. No heading form. | Measured: both places render well in Obsidian, which breaks a line at each newline by default. A strict CommonMark viewer joins a label inside the markers with the first line of the value. | 4A. I keep the prefix. I put the line before the opening marker, with one empty line, so that "the value is every line between the two marker lines" stays true in each viewer. |

Its other points: the family table is hard to read at 17 columns and is not helped by any
option (a question for the M1 stop, on the ACMP-size export); a fenced value does not say
that it is fenced; and the four decisions change the goldens, so they are settled now,
before wave 1.

### 11.9 The operator's rulings on the format (2026-12-24, after the consult)

| # | Ruling | Change |
|---|---|---|
| 1 | **The filter in `index.md`.** The export writes no viewer file. | `index.md` prints the filter of the graph (`path:/^data\/[a-z_]+\//`) and, as an option, the Excluded files line for `.obsidian/app.json`. T8 writes that text. `FORMAT.md` section 14 holds both. |
| 2 | **An incoming entry of `Links` is text.** | `` - `implements` from SL-001 (`../slices/SL-001.md`) ``. Only the entries of the form `to` are links. `FORMAT.md` 7.1. |
| 3 | **The `Links` list first, and the fence scan.** This widens the ruling of 08:35 on fences. | The parts of a record: marker, column table, field table, the `links` block, then the value blocks. A value that ends in an open code fence is written in a `text` fence. `ends_in_fence` and `is_plain` in `tamheed_md/__init__.py` hold the rule. `FORMAT.md` 3, 5 and 5.2. |
| 4 | **A label before the marker.** | Each value block starts with `**column: <name>**` or `**field: <key>**` and one empty line. The value stays every line between the two marker lines. `FORMAT.md` 5.3. |

Kept by default, with no objection from the operator: the limit of 120 characters (the
operator looks at the family table again at the M1 stop), and `AC-153` of ACMP (a line for
ACMP and an engine guard in a later plan, outside plan 264).

After the rulings, measured again on Obsidian 1.16.2 (a new sample, `ob_*.js`):

| Measure | Result |
|---|---|
| Links | 36 files, 92 links resolved, 0 unresolved. |
| The graph with the filter that `index.md` prints | 19 nodes, 15 arrows. The set of arrows **equals** the 15 relations of the store, each in its true direction (`graph_truth.py`). |
| `FR-003`, the value with a fence that never closes | The page shows its tables, the `Links` heading, the label of each value and the value after it as text. No marker line shows. |
| `FR-001` | Each value has its label. The `Links` list comes before the values. |

The goldens after the rulings: `values.json` 76 pairs, `attrs.json` 42, `refused.json` 44
(162 hand-written cases, 0 differences with `ref.py`), `export/` 34 files (19 entity files,
`FR-003` added), `malformed/` 28 cases (new: a block with no label, the label of another
column, a label with the encoded key, the `links` block after a value block). 56 tests under
the tracer on Python 3.10 to 3.13, 100% line coverage of `tamheed_md/*.py` (128 lines).

### 11.10 Wave 1 and the golden audit (2026-12-24)

Six sub-agents (`opus`, medium effort), one owner per file. I read each diff and ran each
suite myself. Nothing of wave 1 is committed yet: the commit of M1 comes after T13a.

| Task | Files | State | My check |
|---|---|---|---|
| The golden audit (11.6) | `plans/evidence/264-golden-audit.md` | **Done.** | See below. |
| T1 | `tamheed_md/codec.py`, `tests/tamheed_md/test_codec.py` | **Done, accepted.** | 11 tests on 3.13 and 3.10. The law of 5.6 is one check in `decode` and one in `decode_attr`. |
| T3 | `tamheed_md/facts.py`, `test_facts.py` | **Done, accepted**, after one follow-up. | 25 tests. `rules()` has twelve keys. It types no engine name. |
| T4 | `tamheed_md/source.py`, `test_source.py` | **Done, accepted**, after one follow-up. | 24 tests. Two more refusals: a null primary key, a `.jsonl` file that is no table of this build. |
| T2a | `tamheed_md/census/write_guards_upsert.json` | **Done**; one follow-up is owed (the tool's three missed shapes, below). | `count T2a <file>` covers each of the 71 sites one time. `run`: 57 examples, 0 failed. |
| T2b | `tamheed_md/census/write_guards_other.json` | Running when this was written. | |

All suites under the tracer on Python 3.13 and 3.10: 116 tests, 411 of 411 lines of
`tamheed_md/*.py`.

**The audit.** An agent that never saw `plans/evidence/scripts-264/` derived the export
from `FORMAT.md`, `snapshot.json` and `rules.json`. It wrote three entity files by hand
first, and then its own writer and codec.

| Item | Result |
|---|---|
| The 34 files of `export/` | Equal byte for byte. Its writer was equal on 34 of 34 at its first run. |
| The 162 codec cases | All agree. |
| The 28 malformed cases | `FORMAT.md` refuses each one. **One case file had a fault**: in `simple-text-in-a-block` the new block stood before the `statement` block, so its line was also out of order. Fixed. |
| `FORMAT.md` | 23 unclear places. Each one is settled now: the table of 5.6 has the line and the word of each refusal and the order of two faults, and 5.7 holds the rules of a reader. The most important: **the cell decides if a block is marked or fenced**, because the bytes can be the same. |

After the audit the goldens hold 163 codec cases (the new one is the text that looks like a
fenced block), 34 export files and 36 malformed cases. Its limit, in its own words: where
the text has two readings and both of us took the same one, a comparison cannot show it.

**What the agents found in my work.**

| Finding | By | Disposition |
|---|---|---|
| The integer shape of 5.2 admitted `-0`, and the golden refuses it. | T1 | The shape is `0\|-?[1-9][0-9]*`. |
| "JSON has no escape for U+007F" (11.2, point 6) is wrong. `\u007f` is legal JSON. Python's `json.dumps` never writes it. | T1 | The comment in `__init__.py` is corrected. The format does not change. |
| A text with the two halves of a surrogate pair as two characters has no form. SQLite refuses it, so no store holds one. | T1 | `FORMAT.md` 5.5 and 12. |
| `packages.mode` also accepts `stage:*`, so its list in `allowed_values` is not closed. | T3 | A twelfth key, `allowed_patterns`. |
| The schema admits a row with a null primary key. The loader ignores a `.jsonl` file that it does not know. | T4 | `source.read` refuses each. `FORMAT.md` 9. |
| **`census_tool.py` misses three shapes of a refusal**: text returned inside a tuple (most refusals of `_materialize_substitute` and `_materialize_merge`), text returned through a variable, and a fill in Python that is not SQL. So "71 of 71" proves less than risk R1 assumes. | T2a | T2a put the missed rules into the entry that reports them. **Owed:** the tuple shape in the tool, then a follow-up for T2a and T2b. T12 gets the order to look for a refusal that the tool's shapes miss. |

**What the agents found in the engine** (outside plan 264; no engine file changed; for the
operator):

| Finding | By |
|---|---|
| **A blocking readiness rule that is `indeterminate` does not stop a close.** On a store with no defect row, `readiness_check` says `ready: false`, and the change of a slice to `Implemented` still passes with no `force` and no journal row. `CLAUDE.md` says that the same blocking rules guard that change. | T2a, by a probe |
| An omission with no `entity_type` is stored with a null key. | T2a, by a probe |
| The approval of a lesson does not fill `confirmed_at`, and the trigger then freezes it empty. | T2a, by a probe |
| `package_open` refuses a store whose title holds U+2028, and the loader accepts it. | T4 |
| `store.load` leaves its connection open when it raises. | T4 |
| `AC-153` of ACMP holds text in an `INTEGER` column, and `entity_upsert` also accepts a float there. | T0 (11.3) |

### 11.11 Waves 2 and 3, and two more rulings (2026-12-24)

| Task | Files | State | My check |
|---|---|---|---|
| T2a, follow-up | `census/write_guards_upsert.json` | **Done.** | The tool now counts a `return` of a tuple that holds text. That gave 29 more sites, all in `_materialize_substitute` and `_materialize_merge`. `count`: 100 sites, each one time. `run`: 67 examples, 0 failed. |
| T2b | `census/write_guards_other.json` | **Done.** | `count`: 57 sites. `run`: 46 examples, 0 failed. |
| T2c | `census/readiness_a.json` | **Done.** | `count`: 25 sites. `run`: 25 examples, 0 failed. The agent also compared each example with the engine's exact list. |
| T2d | `census/readiness_b.json` | **Done**; a follow-up for the ruling below was running. | `count`: 37 sites. `run`: 26 examples, 0 failed. Its two list fields have the shape of T2c's file now. |
| T2e | `census/use_cases.json` | **Done.** | `count`: 606 sites, 560 entries and 46 exclusions. It read the standup and the slate modules in part only: T12 checks those first. |
| T6 | `tamheed_md/mdparse.py`, `test_mdparse.py` | **Done, accepted**; a follow-up for the ruling below was running. | 57 tests. Each malformed case is refused at its line with its word. |
| T5 | `tamheed_md/mdrender.py`, `test_mdrender.py` | **Done, accepted**; the same follow-up was running. | 26 tests. The 34 golden files are equal byte for byte. |

**Two cross-checks that only the main agent can run** (`plans/evidence/scripts-264/cross_check.py`
and `cross_check2.py`, with the private reference `ref.py`):

| Check | Result |
|---|---|
| For each of the five fixtures: the store, `source.read`, the reference writer, `mdparse.parse` | The rows are equal with type. 0 differences, the hostile store too. |
| For each of the five fixtures: `mdrender.render` against the reference writer | The same paths and the same bytes: 312 files, 0 differences. |

So three writers that did not see each other (the reference, the auditor's, T5's) give the
same bytes, and the reader reads each one back. All suites under the tracer on Python 3.13,
3.10 and 3.11 before the last ruling: 199 tests, 959 of 959 lines.

**Ruling (operator, 13:44): a reference to a row that the export leaves out keeps its id.**
T2c and T2d found the hazard: the export wrote null there, and an empty cell has its own
meaning. An empty `applies_to` of a waiver covers the whole rule, an empty `discharged_by`
reads as a risk that nothing discharges. The cell is now the file name of the id and the
words `(left out)`: `RPT-001 (left out)`. `FORMAT.md` sections 4 and 9. This replaces the
part of default S4 that wrote null. Follow-ups went to T4, T5, T6 and T2d.

**No tracking, applied to the fixtures** (found by a side agent, done under the standing
ruling): `fixtures.full` checked itself against the engine's live family list, so a release
that adds a family would fail the gate. It now uses its own list, `FULL_TABLES`. The
engine's readiness verdict left `fixtures.trial` for a function `trial_ready`, which the
trial (T15) calls one time.

**The graph at the size of a field store** (found by a side agent; my miss): the filter that
`index.md` prints keeps the journal entries, and one field store has about 4,100 journal
references. `FORMAT.md` section 14 has a second filter line that leaves the journal out.
Measured on the sample: 16 nodes and 11 lines in place of 19 and 15.

**The census tool counts in both directions wrongly** (T2a, T2e). It misses a reason that a
variable returns, a refusal dict with `error` and no `ok`, a write through `Path.open`, and
a write that a helper makes for its caller. It also counts 41 sites that are no refusal (a
tuple that holds a value, the lines of the hook's output). A site that is no refusal is a
stated exclusion. A missed site is the real limit: the count is evidence of the coverage
and not a proof. T12 gets the lists of what the tool cannot see.

**More engine findings for the operator** (outside plan 264; no engine file changed):

| Finding | By |
|---|---|
| Only a `fail` stops a close. An `indeterminate` blocking rule gives `ready: false`, and the close passes. `quality-gates.md` says this rightly, and `CLAUDE.md` does not. | T2a, T2d, by probes |
| `CLAUDE.md` lists open slices and work as blocking rules. Only the phase and the slice scope have such a rule. | T2d |
| G-REQ-SRC does not catch a `source_span` of one tab or one newline: SQLite's `trim` removes spaces only. `CLAUDE.md` says that it does. | T2c, by a probe |
| `acs-met` still blocks on a `Superseded` criterion with an empty `retired_in`. | T2c, T2d |
| `open-questions-overdue` lists a `Superseded` or `Deferred` question. Two rules disagree on an empty `resolution`. | T2c |
| The expiry of a waiver is a text comparison: `expires: "soon"` never expires. | T2c |
| G-INJECT screens the lessons that the note shows (each pinned one and 10 others), not every Approved lesson, as `quality-gates.md` says. | T2d, by a probe |
| `handoff_emit` runs its stock-file step before it checks for a kickoff prompt, so a refused call can still write a file. | T2e, by reading |
| An approved ADR can go back to `Draft`. `entity_upsert` accepts a caller's `last_referenced`. | T2b |

**The left-out form, checked after the ruling** (14:00):

| Point | Result |
|---|---|
| Follow-ups | T4 keeps the id in the row. T5 writes the cell and gives it no `links` line. T6 reads it. T2c and T2d corrected each sentence that said the cell is empty; `guide_static/format.md` explains the cell. |
| All suites under the tracer, Python 3.13, 3.10, 3.11, 3.12 | 209 tests, 976 of 976 lines, on each. |
| The two cross-checks with the private reference | 0 differences on the five fixtures, in rows and in bytes. |
| One more rule (the reader's agent asked; the advisor made me prove it) | The form is legal only in a reference column whose `target` is `entity_index`. Proof from the facts: none of the 50 items of `rules()["references"]` has the left-out table as its target, and each left-out reference of the five fixtures is in such a column. The reader and the writer refuse the form in a column with one family. |
| The golden cases | 39 malformed cases. The two left-out cases moved to a column with the target `entity_index`, so each has the one fault of its name. A third proves the rule of the column. |

**Dated text:** section 8.2 and default S4 above still say that such a reference is written
as null. The ruling of 13:44 and `FORMAT.md` sections 4 and 9 replace that.

**Owed to the operator at the M1 stop:** `fixtures.full` now fills its own list of tables,
so a family that a later release adds has no row in any test of this tool. That is the cost
of "no tracking". The other choice is a test that follows the engine and fails on each new
family.

### 11.12 Wave 4 and the M1 bar (2026-12-24)

| Task | Files | My check |
|---|---|---|
| T7 | `tamheed_md/export.py`, `validate.py`, `tests/tamheed_md/test_export_validate.py` | I read both modules. 54 tests of its own. `FORMAT.md` section 12 now names its three more public names and its readings. |
| T13a (mine) | `tests/test_tamheed_md.py`; `check.py` `SUITES`; `docs/guide/content.py` (one entry, EN + AR); `index.html` rebuilt; `tests/README.md` | The registered suite runs `tests/tamheed_md/cover.py` in its own process. |

| The M1 bar | Result |
|---|---|
| All suites under the tracer, Python 3.13, 3.10, 3.11, 3.12 | 265 tests, 1223 of 1223 lines, on each. |
| Export, then validate, on the five fixtures | Code 0 and no finding, on each. |
| Export, then validate, on the field copy (8,593 rows, read from its git as blobs) | 6,616 files, 18.1 MB. Export 3.6 s, validate 6.3 s. Code 0, no finding. |
| One seeded fault on the field export (a changed status cell) | Code 1, one finding. It names the file and holds no value. Code 0 after the repair. |
| The two cross-checks with the private reference | 0 differences. |

The script is `plans/evidence/scripts-264/m1_check.py`. It prints counts, codes and times only.

**Not built in M1, by the plan:** `index.md` and the guide pages (T8 to T11), and the command
line (T13b). The field export of this milestone holds `data/` and `reference/` only.

**The probes of the census agents** are in `plans/evidence/scripts-264/census-probes/`, one
folder for each of T2a to T2e. They are the scripts that proved the entries. They hold the
path of this machine's checkout, as the other evidence folders do.

**Security, found after the M1 commit** (the commit's own review, then T6):

| Finding | State |
|---|---|
| `mdparse` made a path from a table name of the folder's own `reference/rules.json`. A name such as `../../x` left the folder. | **Fixed.** A name outside `[a-z_]+` is refused: `form`, line 1 of that file. A test puts a real folder at the outside place and records each file that the reader opens. |
| A symbolic link or a junction inside the folder is followed, by `mdparse` and by `validate`. Measured by T6 on this machine for a folder and for a file. | **Open, for T14** (the security review of this plan). `FORMAT.md` section 12 states the limit. The fix is one shared check that the resolved place of a path is inside the resolved folder, used by both modules. |
| The findings of `validate` | They hold no value of a row, so a file read from outside does not reach the console through them. A `Malformed` reason of the reader can hold text of a file: the command line (T13b) must print the file, the line and the word only. |

**`validate` tested as a black box, before the push** (a side note to the operator was right:
T7 wrote 53 of its 54 tests after its code, and I had accepted that):

| Check | Result |
|---|---|
| An independent agent that read the contract and no code or test of `validate` and of the reader. It seeded about 58,900 changes on `full`, `hostile` and `behind`: a hand catalogue of 745, and a sweep of each line, cell and link of 208 files. | **0 escapes, 0 false alarms, 0 wrong places.** Each fault gave code 1 and named a changed file. No finding held a value outside a key. |
| The same agent, one crash | A `reference/rules.json` nested 3,000 levels or more made `validate` raise `RecursionError`. My probe then found that a file of another JSON shape left the reader as `TypeError`. **Fixed** in both modules: each is `Malformed`, `form`, line 1. |
| My own run: 5,121 one-line changes of 40 files through `validate` | No exception. 4,563 gave code 1. The 558 clean ones are legal by section 5.7 (an empty line, padding, the delimiter row) or change nothing. |
| Its unclear points | Settled in `FORMAT.md` sections 5.7 and 12: the last newline, a dot folder, an empty folder, built text compared exactly, the key of an edge in a finding. |

The scripts are in `plans/evidence/scripts-264/seed-validate/`, `fuzz_validate.py` and
`deep_rules.py`. Not covered by that agent: symbolic links, a file system that knows letter
case, two faults at one time, a store of field size.

### 11.13 The field-size export in Obsidian, measured before the M1 stop (2026-12-24)

Obsidian 1.16.2, a second instance with its own profile, on a copy of the export of the field
copy (`ob_size.js`, `ob_unres.js`, `ob_gsize.js`; counts only).

| Point | Result |
|---|---|
| The index | 6,612 Markdown files and 36,221 resolved links, ready after 15 s. |
| Links that the tool writes (reference cells, edges, built blocks) | **Each one resolves.** 0 unresolved in a table row and 0 in a built block. |
| Unresolved links | 212, all inside value blocks: the stored prose of the field links to files of its own repository. 193 of them are in `document_sections`. 9 are wikilinks. This follows the rule that long text is rendered. |
| Names | No encoded file name in this store. |

| Graph filter | Nodes | Lines | Lines with a journal end | Busiest node |
|---|---|---|---|---|
| None | 6,736 | 18,051 | 7,006 | 3,666 lines (a hub file) |
| `path:/^data\/[a-z_]+\//` | 6,693 | 8,549 | 4,076 | 915 lines (a slice) |
| The same with `-path:data/progress_entries/` | 3,837 | 4,473 | 0 | 280 lines (a slice) |

The journal is 2,856 of the nodes and near half of the lines, so the second filter line is
the useful one at this size. 124 nodes of each filtered graph are targets that do not exist
(the links of the stored prose). The graph setting "Existing files only" removes them.

### 11.14 The first CI run, and the tracer's own bug (2026-12-24)

| Run | Result |
|---|---|
| `51584056416` on `7d940b6` (the first run of this code off this machine) | The four Linux legs, the server smoke and the two browser jobs passed. The four Windows legs and the two macOS legs failed, each on one test: `test_cover.test_a_module_imported_before_the_run_is_measured_after_forget`. |

**Cause:** `cover.py` (mine, T0) matched the file of a running frame by `abspath`, and the
files to watch by their real path. A CI runner on Windows gives the temporary folder a
short name, and macOS puts it behind a link. One file then has two spellings, the tracer
does not match them, and each line reads as missed. The fault is loud: it can report a line
as missed, never as run.

**Why this machine did not show it:** its temporary folder has one spelling. The clean clone
of the commit passed here for the same reason.

**Fix:** the key of a file is its real path. A new test builds a linked folder (a symbolic
link, or a junction on Windows with no right to make one), so each machine sees the two
spellings. It failed here with the same lines as CI (`[1, 4, 5]`) before the fix.

**After the fix:** run `51586276022` on `c8690c7` passed in each of its 13 jobs: the ten
legs of `check` (Linux and Windows on Python 3.10 to 3.13, macOS on 3.10 and 3.13), the
server smoke and the two browser jobs.

**The family tables at field size** (counted on the export of the field copy): 28 tables,
6,569 rows. 8,275 cells hold the token `(long)` or `(fenced)` as a link to the record. The
widest table has 19 columns. The largest file is the journal's table, 612 KB.

### 11.15 The M1 stop: consult 2 and the advisor, on four questions (2026-12-24)

The operator answered each of the four M1 questions with "check with opencode-general-agent
and advisor and back to me".

| Consult | Request | Outcome |
|---|---|---|
| `opencode-general-agent` on `anas-mac-studio`, pane `wP:p1` | `tamheed-i9-202612241558-7181`, sent 15:58 (9,423 chars, marker `7Q2-OSPREY`, no recommendation of mine in it) | **DONE ok** 16:01. It quoted the marker and answered 4 questions. |
| The advisor of this session | The same four questions, with the whole session | Answered 15:59. |

| Question | The reviewer | The advisor | Measured by me after both |
|---|---|---|---|
| 1. A long title in a family table | A preview, for the label column only, 40 to 60 characters, with a mark that it is cut. | A preview, built text only, with the token in the link text, by a rule of one sentence. | 30 of 39 families have a `title` column. The 9 others include the journal (2,856 rows, long text in `entry`) and `document_sections` (633, `body`). 2,031 long titles. A rule that cuts at the first unsafe character gives 167 previews under 20 characters and 106 empty ones. A rule that writes each unsafe character as a space gives 0 and 0, and each preview is simple text. In Obsidian the table of decisions is 1,605 px wide today in a pane of 1,200 px. A preview of 80 adds 83 px, the token with 60 adds 32 px. |
| 2. The first graph filter | The journal-free one first, the ruled one second, and "Existing files only" with a note to switch it off when checking links. | The same, after a measurement of that switch. | With the switch on: 3,713 nodes and 4,273 lines, against 3,837 and 4,473. It removes the 124 targets that are no file, and nothing else. |
| 3. A family that a later release adds | The typed list, and one printed line that names each family with no row. | The typed list alone. A printed line is not read. Put the reminder in the list "A new entity family" of `CLAUDE.md`, and prove the generic path with a made-up family. | A made-up family in made-up rules goes through the writer and the reader: 3 files, rows equal with type, 3 built blocks, each other table equal (`generic_family.py`). No suite holds such a test yet. |
| 4. The next step | Start M2, correct the count, and move a small guard for links before the command line. | Start M2, remove the count, and keep the guard in M3 if the command line prints the file, the line and the word only. | The count stands in two files only. The reviewer's claim that `validate` can show the content of an outside file is wrong for its findings (they hold no value, measured by the black-box test) and right for a caller that prints a reason of the reader. |

**Points that only the reviewer made, kept for M2:** a preview is stored text outside a
value block, so the page of the builder must say that the record wins. The two graph aids
hide things, so `index.md` calls them reading aids. The strongest number of M1 is about
`validate`, and not about the truth of the instructions: T12 is that control.

### 11.16 The operator's four rulings at the M1 stop (2026-12-24 16:20)

| # | Question | Ruling (the operator's) | What it changes |
|---|---|---|---|
| 7 | A long title in a family table | **The token and 60 characters.** In the `title` column of a family table, a title with a marked block reads `(long)`, the first 60 characters of its preview and an ellipsis, as the link to the record. The record does not change. | `FORMAT.md` 7.2; the writer (T5); the golden family tables; the page of the builder says that the record wins. The 9 families with no `title` column keep the token alone. |
| 8 | The graph filters of `index.md` | **The journal-free filter first, the ruled filter second, and the switch "Existing files only"**: on for reading, off when checking links after an edit. `index.md` calls the three reading aids. | `FORMAT.md` 14; T8 writes them. |
| 9 | A family that a later release adds | **The typed list, and a test with a made-up family.** No printed line. `CLAUDE.md` gains one line in its list for a new entity family (T13b). | A new test file of mine, `tests/tamheed_md/test_generic_family.py`. |
| 10 | The next step | **M2, with the guard for links first, and the stale suite count deleted** from `README.md` and `docs/install.md`. | One shared check in `tamheed_md/__init__.py`, used by the reader (T6) and by `validate` (T7). A path of the folder whose real place is outside the folder is refused and never read. |

**The four rulings, built and checked (17:10):**

| Ruling | Built by | Check |
|---|---|---|
| 7, the preview | `preview()` in `tamheed_md/__init__.py` (mine, tests first), the writer (T5), `FORMAT.md` 7.2, the page of the builder, the golden `requirements.md` | The 34 golden files are equal byte for byte. The reference and the writer agree on the five fixtures. |
| 8, the filters | `FORMAT.md` 14 | T8 writes them into `index.md`. |
| 9, the made-up family | `tests/tamheed_md/test_generic_family.py` (mine) | 5 tests. My first version of one test was wrong about the `links` block, and the writer was right. |
| 10, the guard | `inside()` in `tamheed_md/__init__.py` (mine, tests first), the reader (T6), `validate` (T7), `FORMAT.md` 12 and 5.6 (the word `place`) | Each refusal test records each file that is opened and each folder that is listed: none is outside. |
| 10, the count | `README.md`, `docs/install.md` | The number is gone from both. |

**The cost of the guard, measured on the field copy:** `validate` took 6.3 s with no guard,
12.1 s with a check of the real place of each file, and 7.2 s with the rule of `FORMAT.md`
section 12: each folder one time, and a file only when it is itself a symbolic link.

**All suites:** 308 tests, 1304 of 1304 lines, Python 3.10 to 3.13. Export then validate is
clean on the five fixtures and on the field copy. The two cross-checks give 0 differences.

**The close with an unjudged rule** (a side note to the operator asked if it is a bug): it is
a recorded decision of the maintainer. `quality-gates.md` says that `ready` is false while a
blocking rule is `indeterminate`, and that the guard of `Implemented` still trips only on
`fail`. The engine's code says the same in a comment. Line 140 of `CLAUDE.md` is a loose
summary of it and no contradiction, so my words in 11.11 were too strong. M2 writes the rule
as `quality-gates.md` gives it, and T13b makes that line of `CLAUDE.md` exact.

### 11.17 M2, waves 5 and 6: the guide and the command line (2026-12-24)

| Task | Files | My check |
|---|---|---|
| T8 | `tamheed_md/guide.py`, `tests/tamheed_md/test_guide.py` | 38 tests. It wrote the whole test file before the code. Each census entry is on the page that it names. |
| T9 | `tamheed_md/guide_static/builders.md` | Its script: 123 census ids named, 0 not found, 116 links, 0 bad. A follow-up added the section "What to record, and when". |
| T10a, T10b | `guide_static/workflows-a.md`, `workflows-b.md` | 136 and 72 pairs of a skill and its heading, each one found in the skill. I gave the two halves one form of citation. |
| T11 | `guide_static/method.md` | 22 stages in order, each name equal to `workflow.md`, 108 links. |
| T13b (mine) | `tamheed_md/product.py`, `tamheed_md/__main__.py`, `tests/tamheed_md/test_product.py`, `tamheed_md/README.md`, `CLAUDE.md` | 20 tests, written before the code. `python tamheed_md export`, `validate` and `init` run, with the codes 0, 1 and 2. |

**What the agents found in my own work, each one fixed:**

| Found by | Fault |
|---|---|
| T9 | `guide_static/format.md` put the field table after the value blocks. The contract puts it after the column table since ruling 3. Its rebuild table lacked three cases of `FORMAT.md` 7.4. |
| T9 | My script that rewrote the anchors wrote the word `None` as the path of 16 links to a heading of the same page. Its count of "not found" was 0, and I did not read its output. |
| T8 | Two census entries name `guide/format.md`, and that page did not carry them. A test of `test_product.py` now holds each entry on the page that it names, a static page too. |

**A link to a heading, measured in Obsidian 1.16.2** (`ob_anchor3.js`, `ob_guide.js`): an anchor
in the form of a web slug opens the file at its top. An anchor that decodes to the text of
the heading lands on it. Obsidian decodes as `decodeURI` of JavaScript does: `%20` and `%60`
are decoded, and `%2C` for a comma is not. On the whole export of the fixture `full`: 49
pages, 1,439 links, each with its file, 708 anchors, each the text of a heading, and no
unresolved link in the folder. One test of `test_product.py` models that rule for each page.

**A gap that an agent found in the census** (T10a): the note that the engine writes for a
project has a table "Recording obligations": what to record, and when. No census file holds
it, so no page carried it. `builders.md` now has it as "What to record, and when", with its
source named. This is a case of what the count of the census cannot show.

**Known and not changed:** `guide/readiness.md` is about 208 KB and `guide/operations.md`
about 169 KB on the fixture `full`. That is much text for one read by an agent. T12 and the
trial say if it must be split.

**For the operator, outside plan 264:**

| Finding | By |
|---|---|
| 14 places where the reference files of the plugin disagree with each other. | T11: `plans/evidence/264-method-sources.md` |
| The skill `slice-review`, step 7: "A slice closes on at least one bound work item". The guard of the engine stops on a `fail` only, so a slice with none can close. | T10b |
| The note for a project says that `Implemented` is readiness-guarded for a slice and for a work item. The census entry `close-needs-readiness` finds the guard for phases and slices only. | T9 |
| The census has no entry for a guard on the write of a waiver, for the value of `retired_in`, or for a stale omission record. | T9 |
| Unclear rules in the skills, quoted with their headings in the reports of T10a and T10b: "terminal status" and "active" phase in `slice-kickoff`, "phase gate" in `slice-review`, the order of "Write it LAST" and the bind in `session-handoff`. | T10a, T10b |

### 11.18 Ruling 11: one page for each rule (2026-12-24)

Measured on the export of the fixture `full`: the guide is 984 KB, about 250 thousand
tokens. `guide/readiness.md` is 202 KB with 47 rules (median 4.4 KB for one rule),
`guide/operations.md` 165 KB with 201 entries, `guide/coverage.md` 146 KB. The run examples
are 20 to 27 of 100 of the two large pages, so the rule text itself is the size. An agent
that does one write needs two or three rules and had to read each one.

| # | Question | Ruling (the operator's) | What it changes |
|---|---|---|---|
| 11 | The layout of the generated guide | **One page for each rule.** `readiness.md`, `gates.md`, `operations.md` and the family pages become indexes: one row for each entry, a link to its own page and one sentence. | `FORMAT.md` section 1; `guide.py` and its tests (T8); a test of `test_product.py`; the check of the links in Obsidian. The content of a rule does not change, so the five reviewers of T12 go on. |

All 760 census ids are safe as a file name (letters, digits, `.`, `_`, `-`), none clash
without letter case, and the longest has 51 characters.

### 11.19 T12, the factual review (2026-12-24)

Five reviewers who wrote none of it, in parallel. Each owns one file,
`plans/evidence/264-review-<a to e>.md`, with three lists: wrong, unsupported, missing. Each
item has the line of the page or the id of the entry, the code line that decides it, and how
the reviewer knows (a read, or a run on the real engine).

| Part | What it reviewed | Wrong | Unsupported | Missing | How it checked |
|---|---|---|---|---|---|
| A | `guide_static/format.md`, `builders.md` | 12 | 0 | 9 | It followed the pages as a builder and ran the reader and the engine. |
| B | The workflows page, 23 skills | 9 | 0 | 22 | All 208 citations against the cited heading and step. Each one exists, and none is invented. |
| C | `guide_static/method.md` | 8 | 3 | 9 | Each write and relation against the schema and by runs. |
| D | The two write-guard census files | 10 | 0 | 4 | All 138 entries and 19 exclusions read against the code. 113 examples replayed. All 88 triggers tied to an entry. |
| E | The readiness and use-case census files | 7 | 1 | 7 | 62 of 62 rule and gate entries. 50 of them by a differential run: each rule coded again from the words of its entry and compared with the engine on 4,060 random stores, with no difference. No rule and no gate is absent. |

**What held:** no rule or gate is absent, the words of the readiness rules match the engine,
each citation of a skill exists, and each trigger has its entry. **What was wrong:** rules
stated narrower than the engine's, recipes that write a file that the reader or the engine
refuses, and rules dropped in silence. No finding changes the result of a blocking rule or
of a gate.

**The fixes.** Each owner answered each item: fixed, or not changed with the code line. No
reviewer finding was shown wrong.

| File | Fixed by | Proof |
|---|---|---|
| `method.md` | its author | 20 of 20 items. The recipe of a scope change was run on the engine: each write accepted, `acs-met` and G-PROGRESS pass at the end. |
| `workflows-a.md`, `workflows-b.md` | their authors | Each item of its half. The rules that the reviewer ranked as harmful to lose are back. |
| `builders.md` | its author | 10 items and the `retired_in` point, each backed by a run. 109 census ids are links to the page of their rule. |
| `format.md` | a new owner | 11 items, and 14 more from its own read of the whole page. Its rules were coded as a program with no use of the tool: over 60,000 random texts and 60,000 random field values, it and the codec give the same form and bytes. |
| The five census files | two new owners | 28 changed entries and 16 new ones, each new one with a passing example where its shape has one. |

**A fault of my own tool, found by the fixers.** `census_tool.py count` refused an entry with
no counted site. So the rules that the reviewers found, which are exactly the rules that the
tool cannot see, had to be folded into other entries and had no page. The tool now accepts an
entry whose `engine_source` is `unseen:` and its place, and `count` prints how many a file
has. The census has 779 entries, 16 of them of that kind: the guard on a waiver, five
conditions of CHECK lines, the execution gates that a report lists for each scope, the
evidence split of the gate report, three warnings of `handoff_emit`, two refusals of the
standup report.

**One engine fact that three reviewers found alone, now the same on each page:** the engine
reads `retired_in`, and not the status. A criterion that is `Superseded` or `void` with an
empty `retired_in` still fails `acs-met` and G-PROGRESS. The rule for the values is in
`plugins/tamheed/references/modes.md`, "3. Agile scope change". The skills tell an agent to
supersede a criterion and never name that cell.

**Three unclear points of `FORMAT.md`, settled:** in section 5.5, the object itself is level
1, a key cannot repeat at any level, and only the keys of the object itself must be simple
text. In section 8, the number of an id is what SQLite's `CAST` reads (checked on six ids).

**For the operator, outside plan 264** (with section 11.17 and
`plans/evidence/264-method-sources.md`, which now lists 22 differences):

| Finding | By |
|---|---|
| Two skills disagree on the order of a supersession of a lesson: `ste-rewrite` step 6 sets the old row to `Superseded` first, and `register-liveness` step 14 says that the engine sets it when the operator approves the successor. | B and its fixers |
| `modes.md` "3. Agile scope change" changes the plan rows in step 4 and names the approval in step 6. | C, T9 |
| The engine accepts an unknown rule name in a waiver, and an agent as its approver. | D |
| An execution gate on `Hold` never stops a close and never changes `ready`. | D, E |
| An omission's `reason` of one space passes the write and the gate G-SET. | D's fixer |
| The engine accepts the ids `AV-3` and `PE-7`, and one short id changes what `prose-ids-resolve` reports. | A |

### 11.20 T12, the sign-off (2026-12-25)

Each reviewer read its own items against the fixed files, and the new and changed text for
a fault that a fix brought. That second pass found 11 more faults, and one more at a last
look. Each is fixed. The five files `plans/evidence/264-review-<a to e>.md` each end with
"Signed off: all items closed". `plans/evidence/264-review.md` is the summary.

| What the sign-off round changed | Why |
|---|---|
| The index row of a readiness rule or a gate is a written field `summary` of its census entry (66 of them), and no longer a sentence cut out of its `test`. | Reviewer E found about 30 rows that read false or said nothing: a cut sentence does not say which records a rule reads. It then coded 40 summaries alone as rules: 0 differences from the engine on 3,000 random stores. |
| "What ends a record" is one rule, the same in the entry `one-id-one-entity`, the method page and the builder's page. | Three reviewers found parts of it. Its owner read each blocking rule of the three scopes: a closed status is enough for a decision, an ADR, a defect, a work item and a slice. A criterion and a requirement also need `retired_in`. A risk needs a settled `risk_state` or a link in `discharged_by`. |
| A new criterion is said to fail at once: G-PROGRESS until its first verdict, `acs-met` until a `Met`. | A builder saw a failure after a correct change. |

**The final state:** 779 census entries (763 for a place that the tool counts, 16 for a rule
that it cannot see), 175 examples with 0 failed. 379 tests, each line of `tamheed_md/*.py`,
on Python 3.10 to 3.13. `python check.py` passes. Export then validate is clean on the five
fixtures and on the field copy (6,980 files with the guide, export 5.0 s, validate 8.2 s).
The reference and the writer agree byte for byte on the field copy. In Obsidian: 364 pages
of the guide, 2,471 links, each with its file, 405 anchors, each on its heading.

**One more finding for the operator** (the plugin, outside plan 264): the skill
`slice-review` has no step for the execution gates of a slice, and the engine does not stop
the close. A slice with an approval gate and no outcome closes with nobody asked.

**A lesson of this round for the main agent:** a `check.py` run that starts while an agent
still saves a guide page can fail with no fault in the code, because the test exports and
then validates, and the page changed between the two. Run the gate on a tree that no agent
writes to.

### 11.21 M3: the reviews of the code (T14, 2026-12-25)

Three reviewers who wrote none of the code, in parallel, each with the rule that a finding
needs a run: Python, security, silent failures. Their files are
`plans/evidence/264-reviews-python.md`, `-security.md` and `-silent.md`. The summary, the
fixes, the coverage figure and the limits are in `plans/evidence/264-reviews.md`.

| Review | Critical | High | Medium | Low |
|---|---|---|---|---|
| Python | 0 | 1 | 5 | 6 |
| Security | 0 | 1 | 6 | 10 |
| Silent failures | 2 | 3 | 3 | 6 |

**The two critical findings** followed the contract as it was written, so the contract
changed. A reader removed each carriage return, and a lone one could hide a cut row: it now
reads only `\r\n` as a newline and refuses each other one. A number of a custom field went
through a float and could change: such a value now stays text. The field copy holds neither
case.

**One rule got simpler:** no link is followed, in a folder and in a store. The older rule
(follow a link that stays inside) and its helper `inside()` are gone. `is_link` asks the
system what an entry is.

**What `validate` says is narrower and more honest:** it gives the code 2 for a fault of the
tool, it says when it compared no row, and it names each folder that it did not read.

**Branches:** 504, and 2 partly taken. Each has a test now.

**The owners:** the store reader (T4), the reader (T6) and export with validate (T7) each
got one batch from the three reviews. The main agent fixed the shared code, the command
line, the fixtures and the tests at the exact bounds.

### 11.22 M4: the trial and the final record (T15, T16, 2026-12-25)

**The cost, asked before a run.** The operator chose a pilot first (J0 and J3, 3 USD for each
job), the model Opus, and J1 on the field copy. After the pilot (1.26 USD) the operator
approved the other five jobs under 5 USD for each. The whole trial cost 5.63 USD.

**Before the question, the advisor found three gaps, all closed with no agent run.** Three
guide texts still gave the rules from before M3 (commit `c95b3ff`). The answer of each job
lay beside the folder of its agent: each agent now holds a folder with nothing beside it,
and a run with a call outside it is void. J1 took its expected links from this tool: they
now come from the engine's `trace_query`.

**The result:** J0 clean. J1, J2, J3 and J6 pass. J4 passes with a made-up time. J5 is void:
the shell ran two times in it, and its verdict has no time. The task forbade each program,
and the guide says to read the clock: three agents went three ways. The record is
`plans/evidence/264-trial.md`, and the final record is `plans/evidence/264-final.md`.

**The first record of the trial said more than the events show** (commit `b5d7648`). The
advisor and the security review of that commit found it, and the next commit corrects it.
The sessions listed the shell and, in two jobs, 15 account connectors: only five tools were
allowed. The count of guide pages was 42 and is 34 by `Read` calls. The check of the events
now fails closed, and by it J5 is void. The clock is written as what was seen, and not as a
cause. The judge's check of built text was tested, and it fires. The three rules of J6 are
the three of the engine's `readiness_check`.

**The acceptance of T15 says "each job's rows equal the engine's, ids and times aside".** Four
of the five change jobs meet it. The operator decides on a second run of J4 and J5.

### 11.23 Rulings 12 to 14, and the second run of the trial (2026-12-25)

The operator ruled on three questions after the first run.

| Ruling | The question | The answer |
|---|---|---|
| 12 | `validate` does not read a folder whose name starts with a dot. A note for each one, or a finding for each one but `.obsidian` and `.git`? | **The note stays.** The code does not change. |
| 13 | The guide has no rule for a builder that cannot read the clock. | **One sentence: ask the operator for the time before the write.** It is in the census entries `verdict-time` and `journal-time` and in the two steps of the builder's page (commit `0c8db9f`). A search for each step that writes a time found eleven more entries: they got the sentence in the next commit. |
| 14 | A second run of J0, J4 and J5, with the time in the task and the shell forbidden? | **Yes, under 3 USD for each.** |

**The second run:** J0 clean, and its session lists no shell. J4 and J5 pass: rows equal the
engine's, the time is the given one, built text clean. It cost 1.87 USD, so the trial cost
7.50 USD in all. In J5 the agent read two files outside its folder: the session's own saved
results of two searches of that folder. The check of the events counts such a read and does
not call the run void.

**The security review of two commits** found three faults of the harness, all fixed: the
shell was not forbidden, the check of the events did not fail closed, and a path with `~`,
`$` or `%` passed the check.

After both runs each of the six jobs has one clean pass. That is: worked one time, on one
model, with 34 of 363 guide pages opened. The second run changed three things at once (the
time, the shell, the new sentence), so its result cannot be tied to one of them. Ruling 13's
sentence is not tested: no agent was without a clock.

**After the last advisor review, four more points were closed.** The judge leaves each time
aside, so the two time cells of the second run were read in the files: both hold the given
time. The check of the events knows a session's own saved result by the notice, the folder
and the order, and no longer by a text that a file can hold. `264-trial-coverage.md` names
the coverage rows of the guide whose page no job opened: 391 of the 432 with a page. And the
statement about a waiver in `264-final.md` was tested by one write on a test store.

### 11.24 Ruling 15: format 2, `rebuild`, and a check of a folder alone (2026-12-28 and 29)

**The cause.** The operator exported a field store and opened it in Obsidian. The word
`(long)` stood in the table of a record for each long value, and the text was far below.
"This is not accepted." Measured on that store (8,593 rows): 95% of the record files, 8,266
column cells, 2,056 custom-field cells, 2,029 of 2,589 titles. The text was a median of 25
lines below its cell, and 306 at most.

**The way to the rules.** The first plan was reviewed four times: the advisor, web research
on Obsidian (its help page and four forum threads), a devil's-advocate review by a Codex
agent of the fleet (13 findings), and an interview of the operator in five parts. Then a
look: 36 pages made by a throwaway script from real rows, opened by the operator, and
measurements in a second Obsidian. The operator ruled "Yes, build it".

**The operator's rulings of this section** (numbers of the session's plan file):

| # | Ruling |
|---|---|
| 1 | Only `(long)` goes. `(fenced)` stays as a word and becomes a link. `(fields)` stays. |
| 2 | One heading for each text under `## Long texts`. No bullets. |
| 3 | Reading view and Live Preview must both work. |
| 4, 18 | The family tables are part of the change. A long cell there shows the first 60 characters, as a link to the text. |
| 5 | 120 characters of preview in a record. |
| 6 | `validate` accepts a preview that is a true start of the text with 40 characters at least. |
| 7 | A text that hides a later text, and a stored heading that takes a link, are limits of a reading aid. `validate` gives a note. |
| 8 | The section stands after the Links. Ruling 3 of section 11.9 stays. |
| 14 | A `rebuild` command, in this change, in place, to the whole written form. |
| 15 | In `registry.md` and `omissions.md` the tables of each record come first. |
| 16 | The link has the documented form with the file name. |
| 19 | `rebuild` carries an edited folder across a release of the plugin, when the tables have the same shape. |
| 20 | `validate <out-dir>` with no store checks a folder against its own records. |
| 21 | With a folder alone, `validate` also tests the rules that `reference/rules.json` holds. Its last line says what a clean result covers. |
| 22 | Two scanned headless jobs for the kinds of edit that the exercise did not try, under 5 USD for each. |

**What Obsidian 1.16.2 does** (FORMAT.md section 14 has each row). A link to a heading of
the same page lands, in a table cell too, in both views. Obsidian finds a heading by its
exact text with the letter case ignored, and removes no punctuation. The first of two equal
headings wins. A link of a page to itself draws no line in the graph. An unclosed `$$` or
`%%` in a cell hides nothing after it.

**Who wrote what.** The main agent: the contract, the shared helpers, the second writer and
the goldens, the guide pages, the command line. Four sub-agents, each tests first and from
the contract and the goldens: the writer, the reader, `validate`, and the new module
`rebuild.py`. The reviewer agents found five points that changed the contract on the way: a
note only for a heading that stands before the block, the manifest as a note with a folder
alone, a stale left-out item that `rebuild` removes, a reference to no record as a finding
with its file, and the edge-case words of the reader.

**The editing exercise.** One sub-agent with file tools only got an export of a fixture in
format 2 and the guide. It changed the first step of a long plan, added a requirement with a
statement of two lines, and gave a short statement two lines. Its rows equal the engine's.
Its built text is right: the previews, the family rows and the count, all by hand. The
judge's first expected value was wrong (it changed a third step): the agent was right. The
agent named two unclear places of the guide about the preview of a family table, and both
are corrected.

**The verification.**

| Check | Result |
|---|---|
| The suites of the tool | 529 tests and each of the 2,101 lines at commit `21b1b5f`. After the review and ruling 21: 552 tests and each of the 2,177 lines, on Python 3.10 to 3.13. |
| The golden export | The writer gives each of the 35 data files byte for byte. The reader gives the store back. 49 of 49 malformed cases are refused at their line with their word. |
| The second writer on the field store | The same bytes for each of the 6,612 data files |
| The field store in format 2 | 6,980 files. `validate` against the store: clean. `validate` with the folder alone: clean. `rebuild`: no file differs. No data file holds `(long)`. |
| The counts | 11,160 value blocks in the export: 8,269 and 2,056 marked, 9 and 826 fenced, for columns and fields. Each equals the count from the store. 10,325 of 10,325 previews fit. |
| Obsidian, the field store in both formats | 19,542 links between two different files in each, with the same digest. 201 unresolved targets in each. |
| Obsidian, each link of a cell | Read from Obsidian's index by the measured rule, and not by a click: 11,160 of the 11,161 links of a record to a heading of its own file reach the heading before their marker. The other one is a link inside a stored text. 8,278 of 8,278 links of the family tables find their heading. Ten links of the look pages were followed in both views. |

**What the exercise does not show.** The agent was told to read only its folder and to run
no program. Its agent type has no shell, but no call of it was scanned as in the trial, and
the expected result lay in a folder beside its own. It had no case for a text changed at
its end, for a text that becomes short again, for a block of a custom field, or for the two
files whose markers name a record. Three questions that it asked of the guide are open: an
id that the operator gives, when an edit of a `Draft` record needs a scope change, and the
commit before a write for a builder with no shell.

**The graph.** With the first filter of `index.md`, the field store has 3,837 dots in both
formats and the same 4,472 links between two files. In format 2, 3,620 of the dots have a
link to themselves in the data of the graph. Obsidian draws no line for it. The weight of
such a dot is 2 more, so the dot is larger: the sum of the weights is 16,184 against 8,946.
This comes with the link in the cell, and no setting of the graph leaves it out.

**Crafted input** (`probe_r15.py`). Eleven hostile forms of `reference/manifest.json`, each
through `validate` with the folder alone, `validate` with a store and `rebuild`: no call
raises, each line is one line, and a refusal of `rebuild` changes no byte. A folder of
format 1 gives the code 2 in each of the three, and no byte of it changes. The texts of a
left-out item reach no file but the manifest.

**The independent review of the new code** (after commit `21b1b5f`). One reviewer who
wrote none of it read `rebuild.py`, the folder-only mode of `validate` and the command line,
with the rule that a finding needs a run. It found 1 HIGH, 2 MEDIUM and 2 LOW faults. Each
is fixed, with a test first, and each fix is confirmed by the reviewer's own script.

| Finding | Fix |
|---|---|
| HIGH. One id in two families (a record file copied into another folder): `rebuild` wrote links to the wrong family and gave the code 0. | `render` refuses a snapshot in which two families hold one id. Both commands then give the code 2 and write nothing. |
| MEDIUM. A mistyped link in place of a left-out reference became `<id> (left out)`, and the fault was hidden. | A left-out item applies only while its cell has the words `(left out)`. The mistyped link is then a reference to no record. |
| MEDIUM. Work that grew with the square of the count of left-out items: 40,000 items took over 20 seconds. | One pass. The same input takes 0.1 seconds. |
| LOW. A name that differs from a name of the export only in letter case was never repaired on Windows. | A refusal that names it. |
| LOW. A left-out item with no column was never checked. | It must be of the table of the standup reports or of `trace_edges`. |

What held in that review: no write outside the folder, through a link or into a dot folder.
A refusal leaves each byte. A fault in the middle of the writes leaves no temporary file,
and a second run ends the work. 33 crafted forms of `rules.json` and of the manifest raise
no exception. One small limit stays: a record file with the ending `.MD` is not read. Then
`rebuild` names it in a note, and `validate` in a finding.

**The seeding** (`fuzz_r15.py`). 2,007 changes of one line to an exported folder, each
through `validate` with a snapshot and with the folder alone, and each 25th through
`rebuild` on a copy: no call raised, and each folder that `rebuild` wrote was clean after it.

**The fixed rules** (ruling 21). With a folder alone, `validate` reports a value that is
not allowed, an empty cell of a column that must have a value, an id that fits no pattern,
and a relation that does not fit its two ends. No fresh export of a fixture gives such a
finding. Some rules of the schema are not in `rules.json` and are not tested: a rule over
two columns, an empty text where the schema asks for a text, a name that must be a type of
the registry. The contract and the guide say so.

**Two scanned jobs** (ruling 22, `trial.py` jobs E2 and E3). Each is a headless session on
Claude Opus with the shell forbidden, each call scanned, and the expected result outside its
reach. E2 added a paragraph at the end of a long text and made a long text short again. E3
gave a record a long custom field and added a record to `omissions.md`, which then holds two
records. In both, the rows equal the engine's, the built text is right, and each call that
ran was a file tool inside the folder. They cost 0.68 and 0.82 USD.

**Open for the operator.** The paid trial ran on format 1. The exercise above is its
replacement for format 2, by the operator's ruling 13. A release that changes the shape of a
table needs a step for an edited folder that this tool does not have.
