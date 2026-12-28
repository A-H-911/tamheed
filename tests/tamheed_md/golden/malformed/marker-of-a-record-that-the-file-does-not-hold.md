# Registry

<!-- tamheed:record table=entity_types -->

| column | value |
| --- | --- |
| type_id | acceptance-criterion |
| label | Acceptance criterion |
| id_prefix | AC- |
| generation_class | Always |
| custom_attributes |  |

<!-- tamheed:record table=entity_types -->

| column | value |
| --- | --- |
| type_id | decision |
| label | Decision |
| id_prefix | DEC- |
| generation_class | Always |
| custom_attributes |  |

<!-- tamheed:record table=entity_types -->

| column | value |
| --- | --- |
| type_id | lesson |
| label | Lesson learned (LL-) |
| id_prefix | LL- |
| generation_class | Continuous |
| custom_attributes |  |

<!-- tamheed:record table=entity_types -->

| column | value |
| --- | --- |
| type_id | phase |
| label | Phase |
| id_prefix | PH- |
| generation_class | Always |
| custom_attributes |  |

<!-- tamheed:record table=entity_types -->

| column | value |
| --- | --- |
| type_id | progress-entry |
| label | Progress entry |
| id_prefix | PE- |
| generation_class | Continuous |
| custom_attributes |  |

<!-- tamheed:record table=entity_types -->

| column | value |
| --- | --- |
| type_id | register |
| label | Project register (REG-) |
| id_prefix | REG- |
| generation_class | On-request |
| custom_attributes |  |

<!-- tamheed:record table=entity_types -->

| column | value |
| --- | --- |
| type_id | register-entry |
| label | Register entry (ENT-) |
| id_prefix | ENT- |
| generation_class | On-request |
| custom_attributes |  |

<!-- tamheed:record table=entity_types -->

| column | value |
| --- | --- |
| type_id | requirement |
| label | Requirement (FR-/NFR-) |
| id_prefix | FR- |
| generation_class | Always |
| custom_attributes |  |

<!-- tamheed:record table=entity_types -->

| column | value |
| --- | --- |
| type_id | risk |
| label | Risk |
| id_prefix | RISK- |
| generation_class | Always |
| custom_attributes | (fields) |

| custom field | value |
| --- | --- |
| fields | [(fenced)](registry.md#field%20fields%20of%20risk) |

<!-- tamheed:record table=entity_types -->

| column | value |
| --- | --- |
| type_id | slice |
| label | Slice |
| id_prefix | SL- |
| generation_class | Conditional |
| custom_attributes |  |

## Long texts

### field fields of risk

<!-- tamheed:value field=fields record=nothing -->
```json
[
  {
    "name": "owner_team",
    "required": true
  },
  {
    "name": "exposure"
  },
  {
    "name": "id"
  },
  {
    "name": "owner_team"
  },
  {
    "name": "a|b"
  }
]
```
<!-- tamheed:end field=fields record=risk -->
