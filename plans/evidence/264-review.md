# Plan 264, T12: the factual review

The guide of an export teaches a builder's agent, who has no engine, the rules of the
engine. A structural check cannot say if a page is true. So five reviewers who wrote none
of it read each hand-written claim against the code (2026-12-24 and 25). Each one owns one
file beside this one. This file is the summary and the sign-off.

## The five reviews

| Part | File | What it reviewed | How |
|---|---|---|---|
| A | `264-review-a.md` | `guide_static/format.md`, `guide_static/builders.md` | It followed the pages as a builder would, and ran the reader and the engine. |
| B | `264-review-b.md` | The workflows page: 23 skills | Each kept rule against the cited heading and step of its skill. |
| C | `264-review-c.md` | `guide_static/method.md` | Each write, relation, status and event type against the schema and by runs. |
| D | `264-review-d.md` | The two write-guard census files | All 138 entries and 19 exclusions against the code. 113 examples replayed. All 88 triggers tied to an entry. |
| E | `264-review-e.md` | The readiness and use-case census files | 62 of 62 rule and gate entries. 50 by a differential run: each rule coded again from the words of its entry, and compared with the engine on 4,060 random stores. |

## The findings

| Part | Wrong | Unsupported | Missing | New faults, found at the sign-off |
|---|---|---|---|---|
| A | 12 | 0 | 9 | 2 |
| B | 9 | 0 | 22 | 2 |
| C | 8 | 3 | 9 | 5, and 1 at its last look |
| D | 10 | 0 | 4 | 0 |
| E | 7 | 1 | 7 | 1 (a summary that misleads) |

**What held.** No readiness rule and no gate is absent from the census. The words of the
rule entries match the engine on the random stores, before the fixes and after them. Each
of the 208 citations of a skill exists, and none is invented. Each trigger has its entry.
No finding changes the result of a blocking rule or of a gate.

**What was wrong.** Rules stated narrower than the engine's. Recipes that write a file that
the reader or the engine refuses. Rules dropped in silence. An index sentence that reads
false when it stands alone.

## The fixes

Each owner answered each item: fixed, or not changed with the code line. No reviewer
finding was shown wrong.

| File | Fixed by | Proof |
|---|---|---|
| `guide_static/format.md` | a new owner | Its rules coded as a program with no use of the tool: over 60,000 random texts and 60,000 random field values, it and the codec give the same form and bytes. 14 more faults from its own read of the whole page. |
| `guide_static/builders.md` | its author | Each changed step backed by a run. 126 census ids are links to the page of their rule. A new recipe, "Retire an entity", and a section from the engine's table of recording obligations. |
| `guide_static/method.md` | its author | The recipe of a scope change run on the engine, step by step. One record of each of the 14 families that a scope change removes, retired by a run. |
| `guide_static/workflows-a.md`, `workflows-b.md` | their authors | Each item of its half. The rules that the reviewer ranked as harmful to lose are back. |
| The five census files | two new owners | 779 entries, each id one time. 16 entries for a rule that the counting tool cannot see. 66 written summaries. 175 examples replay with no failure. |
| `tests/tamheed_md/census_tool.py` | the main agent | It refused an entry with no counted site, which are the rules that a review finds. It now accepts `unseen:` and a place, and prints the count. |
| `tamheed_md/guide.py` | its author | One page for each rule (the operator's ruling 11). The index row of a rule is its written `summary`. |

## Three things that the review settled across pages

1. **What ends a record.** A closed status is enough for a decision, an ADR, a defect, a
   work item and a slice. A criterion and a requirement also need the number in
   `retired_in`: the engine reads that cell, and not the status. A risk needs a settled
   `risk_state` or a link in `discharged_by`. Each case was run. The census entry
   `one-id-one-entity`, the method page and the builder's page now say the same.
2. **A new criterion fails at once.** After a scope change, G-PROGRESS fails on the new
   criterion until its first verdict, and `acs-met` until a `Met`.
3. **The execution gates of a report.** A report lists the gates of its scope for a person.
   The list never changes `ready` and never stops a close.

## Sign-off

Each reviewer read its own items against the fixed files, and the new and changed text for
a fault that a fix brought.

| Part | Its first items | The new faults | The reviewer's line |
|---|---|---|---|
| A | 21 of 21 closed | 2 of 2 closed | Signed off: all items closed |
| B | 34 of 34 closed | 2 of 2 closed | Signed off: all items closed |
| C | 21 of 21 closed | 5 of 5 closed, and the one sentence on a retired risk | Signed off: all items closed |
| D | 15 of 15 closed | none | Signed off: all items closed |
| E | 15 of 15 closed | 1 of 1 closed (the summary of `gate-g-trace`) | Signed off: all items closed |

The last lines of the five files:

- **A:** "Signed off: all items closed".
- **B:** "Signed off: all items closed". At its first sign-off two sentences were open: a
  search for a commit named no form of its sha, and the close-out of a release read each
  execution gate. The two authors fixed both, and the reviewer read them again.
- **C:** "Signed off: all items closed", after the entry `one-id-one-entity`, the method
  page and the builder's page said the same about a retired risk.
- **D:** "Signed off: all items closed".
- **E:** "Signed off: all items closed", after the summary of `gate-g-trace` was corrected.
  Its differential run on the fixed files: 0 differences on 4,040 random stores, and 0 for
  40 summaries coded alone as rules on 3,000 stores.

## What no review covered

- Two faults at one time in one folder.
- A file system that knows letter case.
- A store of field size, for the guide pages. The data of a field copy was compared byte
  for byte with a second writer, and the guide was not read on it.
- The truth of the text that a person reads in Obsidian, beyond its links.
- The trial of plan 264 (T15) is the test of the whole: an agent that holds only a folder.
