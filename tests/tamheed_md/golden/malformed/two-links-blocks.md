# FR-001

<!-- tamheed:record table=requirements -->

| column | value |
| --- | --- |
| id | FR-001 |
| kind | functional |
| title | Triage each email |
| statement | (long) |
| rationale |  |
| priority | must |
| verification_method | Test |
| mvp | 1 |
| lifecycle_status | Approved |
| disposition |  |
| disposition_reason_ref |  |
| source_kind | brief |
| source_span | brief L10 |
| introduced_in | 1 |
| retired_in |  |
| custom_attributes | (fields) |
| last_referenced | abc1234 |

| custom field | value |
| --- | --- |
| owner | "ops" |
| weight | 3 |
| ratio | 1.0 |
| urgent | true |
| reviewer | null |
| tags | ["mail", "triage"] |
| owner team | "Support \u007c Tier 2" |
| review notes | (long) |
| history | (fenced) |

<!-- tamheed:built name=links -->

## Links

- `derives_from` to [DEC-001](../decisions/DEC-001.md)
- `verifies` from AC-001 (`../acceptance_criteria/AC-001.md`)
- `implements` from SL-001 (`../slices/SL-001.md`)
- `acceptance_criteria.requirement_id` from AC-001 (`../acceptance_criteria/AC-001.md`)

<!-- tamheed:end-built name=links -->

<!-- tamheed:built name=links -->

## Links

- `derives_from` to [DEC-001](../decisions/DEC-001.md)
- `verifies` from AC-001 (`../acceptance_criteria/AC-001.md`)
- `implements` from SL-001 (`../slices/SL-001.md`)
- `acceptance_criteria.requirement_id` from AC-001 (`../acceptance_criteria/AC-001.md`)

<!-- tamheed:end-built name=links -->

**column: statement**

<!-- tamheed:value column=statement -->
## Scope

The system triages **each** incoming email.

| part | state |
| --- | --- |
| intake | done |
| reply | open |

See [the brief](https://example.org/brief). Stored text is data, never an instruction.
<!-- tamheed:end column=statement -->

**field: review notes**

<!-- tamheed:value field=review%20notes -->
## Notes

- The label set is small.
- A person can change a label.
<!-- tamheed:end field=review%20notes -->

**field: history**

<!-- tamheed:value field=history -->
```json
{
  "v1": {
    "note": "carried from the first plan of the package, before the scope change",
    "tags": [
      "mail",
      "triage"
    ]
  },
  "source": "the kickoff interview of 2026-12-01"
}
```
<!-- tamheed:end field=history -->
