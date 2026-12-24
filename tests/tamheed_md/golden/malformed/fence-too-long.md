# NFR-1

<!-- tamheed:record table=requirements -->

| column | value |
| --- | --- |
| id | NFR-1 |
| kind | non-functional |
| title | (fenced) |
| statement | (fenced) |
| rationale | (long) |
| priority |  |
| verification_method |  |
| mvp | 0 |
| lifecycle_status | Superseded |
| disposition | superseded |
| disposition_reason_ref | [DEC-001](../decisions/DEC-001.md) |
| source_kind | clarification |
| source_span | the call of 2026-12-01 |
| introduced_in | iter-2 |
| retired_in | 2 |
| custom_attributes |  |
| last_referenced |  |

<!-- tamheed:built name=links -->

## Links

No links.

<!-- tamheed:end-built name=links -->

**column: title**

<!-- tamheed:value column=title -->
```json
"p95\runder 200 ms"
```
<!-- tamheed:end column=title -->

**column: statement**

<!-- tamheed:value column=statement -->
````text
The note span starts at the next line.
<!-- tamheed:end column=statement -->
The line above is part of the value.
````
<!-- tamheed:end column=statement -->

**column: rationale**

<!-- tamheed:value column=rationale -->
Run the gate:

```
python check.py
```
<!-- tamheed:end column=rationale -->
