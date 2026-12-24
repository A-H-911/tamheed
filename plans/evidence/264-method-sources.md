# Plan 264, T11: where the method's own sources disagree

Found by the agent that wrote `tamheed_md/guide_static/method.md` (2026-12-24). It read
`plugins/tamheed/skills/tamheed/SKILL.md` and `plugins/tamheed/references/*.md`, and it
followed `workflow.md` where two files differ. No file under `plugins/tamheed/` changed.
These are for the operator, outside plan 264. I did not check each one against the engine.

The files are under `plugins/tamheed/references/` unless a row says otherwise.

| # | Topic | One source | Another source | What the page says |
|---|---|---|---|---|
| 1 | Profile | `workflow.md` stage 2 writes `packages.profile` after stage 1, and lets the operator adjust it. | `governance.md` "The package header": `profile` is frozen. The server has the matching refusal. | It keeps the write of stage 2 and says to settle the profile there. |
| 2 | Judgment gates | `workflow.md` stage 19: "Writes: none". | The same stage: "Judgment gates you perform and record". `quality-gates.md` "Running gates" requires a `note` entry. | Writes none, with the note on the journal line. |
| 3 | Go or no-go | `workflow.md` stage 22 writes none. | `governance.md` "The package header" has the field `go_no_go`, on the operator's word. | Both. |
| 4 | Order of a scope change | `workflow.md` stage 21 puts the `scope-change` row first. | `modes.md` "3. Agile scope change" puts a decision before it, and the schema requires `decision_ref`. | Decision, scope change, then plan records. |
| 5 | Approval of a scope change | `modes.md`, same section: the changes are applied in step 4, the approval is named in step 6. | `artifact-catalog.md` "The four operating rules": applied after the approval. | It follows the catalog. |
| 6 | Metric and threshold | `workflow.md` stage 13 puts them on `experiment` and `poc` rows. | `artifact-catalog.md` "Risk & research" and the schema put them on `hypothesis`. | The hypothesis holds them. |
| 7 | Direction of `mitigates` | `workflow.md` stage 15: "risk `mitigates`/`relates_to`". | The engine's relation rules accept a risk only as the target. | It names the relation without a direction. |
| 8 | Document sections | `workflow.md` stages 1, 10, 11 and 17 leave `document_sections` out of Writes. | `artifact-catalog.md` "Prose & artifacts" stores document text there. | It adds the family at those stages. |
| 9 | Dependencies | `workflow.md` writes them at stage 6. | `SKILL.md` "Intake & normalization (stages 1–4)" writes them earlier. | It follows `workflow.md`. |
| 10 | Early solutions | `intake.md` "Normalization steps" lifts them into candidate decisions at normalization. | `workflow.md` does it at stage 6, as open questions or `Deferred` decisions. | It follows `workflow.md`. |
| 11 | The Always set | `artifact-rules.md` "Always": the kickoff prompt is not an entity family, and document sections are not listed. | `artifact-catalog.md` "Entity families" has both as Always. | It follows the catalog and the engine's rules. |
| 12 | Executive summary | `artifact-rules.md` "Always" requires one. | No stage of `workflow.md` names it. | It does not mention it. |
| 13 | `G-TRACE` | `traceability.md` "The chain" adds a criterion for each user-visible requirement. | `quality-gates.md` "Gate definitions" does not. | It does not restate the gate. |
| 14 | Migrate | `adopt.md`, introduction: `migrate` converts v1 Keystone packages. | `modes.md` "Invocation modes": v2 and v3 stores only. | "The conversion of an older store". |

`workflow.md` names no write for five families: `invariants`, `glossary_terms`,
`registers`, `register_entries` and `feedback`. The page lists them in a section of their own.
