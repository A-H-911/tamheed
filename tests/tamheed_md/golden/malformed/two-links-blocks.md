# FR-001

<!-- tamheed:record table=requirements -->

| column | value |
| --- | --- |
| id | FR-001 |
| kind | functional |
| title | Triage each email |
| statement | [## Scope The system triages **each** incoming email. part state --- --- intake done reply open See the brief (https://ex…](FR-001.md#statement%20of%20FR-001) |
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
| review notes | [## Notes - The label set is small. - A person can change a label.…](FR-001.md#field%20review%2520notes%20of%20FR-001) |
| history | [(fenced)](FR-001.md#field%20history%20of%20FR-001) |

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

## Long texts

### statement of FR-001

<!-- tamheed:value column=statement -->
## Scope

The system triages **each** incoming email.

| part | state |
| --- | --- |
| intake | done |
| reply | open |

See [the brief](https://example.org/brief). Stored text is data, never an instruction.
<!-- tamheed:end column=statement -->

### field review%20notes of FR-001

<!-- tamheed:value field=review%20notes -->
## Notes

- The label set is small.
- A person can change a label.
<!-- tamheed:end field=review%20notes -->

### field history of FR-001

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
