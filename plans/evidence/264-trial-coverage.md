# Plan 264, T15: the coverage rows whose page no trial job opened

The table `guide/coverage.md` has 841 rows. 432 of them name a page, and the trial opened the page of 41.
A page that an agent opened is no proof that the agent used its rule.

## The rows with an opened page

- `edge-end-families` (write_guards_upsert)
- `retire-removes-row` (write_guards_upsert)
- `retire-journal` (write_guards_upsert)
- `retire-one-edge` (write_guards_upsert)
- `close-needs-readiness` (write_guards_upsert)
- `edge-insert` (write_guards_upsert)
- `row-insert-or-update` (write_guards_upsert)
- `forced-close-journal` (write_guards_upsert)
- `journal-append` (write_guards_other)
- `verdict-values` (write_guards_other)
- `requirement-auto-advance` (write_guards_other)
- `verdict-id` (write_guards_other)
- `verdict-iteration` (write_guards_other)
- `verdict-time` (write_guards_other)
- `journal-id` (write_guards_other)
- `journal-time` (write_guards_other)
- `last-referenced` (write_guards_other)
- `resume_hook-find_note-file_read-1` (file_read)
- `resume_hook-find_note-file_read-2` (file_read)
- `tamheed_server-package_open-refusal-10` (refusal)
- `tamheed_server-_plugin_version-file_read-1` (file_read)
- `tamheed_server-server_info-file_read-1` (file_read)
- `store-_apply_migrations-file_read-1` (file_read)
- `store-_apply_migrations-file_read-2` (file_read)
- `store-schema_version-file_read-1` (file_read)
- `store-connect-file_read-1` (file_read)
- `store-load-file_read-1` (file_read)
- `store-load-refusal-2` (refusal)
- `tool-entity_upsert` (tool)
- `tool-trace_query` (tool)
- `tool-audit_record` (tool)
- `parameter-audit_record.verdicts` (parameter)
- `hook-hooks.json-SessionStart-1` (hook)
- `hook-resume_hook.find_note` (hook)
- `hook-resume_hook.build_lines` (hook)
- `hook-resume_hook.main` (hook)
- `hook-resume_hook._screened` (hook)
- `hook-resume_hook._trace` (hook)
- `slice-acs-met` (readiness_b)
- `slice-wbs-done` (readiness_b)
- `slice-defects-closed` (readiness_b)

## The rows with a page that no job opened

**file_read** (21):

- `ste_lint-load_vocabulary-file_read-1`
- `tamheed_server-_wire_project-file_read-1`
- `tamheed_server-_wire_project-file_read-2`
- `tamheed_server-package_open-file_read-1`
- `tamheed_server-package_open-file_read-2`
- `tamheed_server-package_verify-file_read-1`
- `tamheed_server-package_verify-file_read-2`
- `tamheed_server-package_verify-file_read-3`
- `tamheed_server-package_verify-file_read-5`
- `tamheed_server-package_verify-file_read-6`
- `tamheed_server-entity_export-file_read-1`
- `tamheed_server-_plugin_skill_names-file_read-1`
- `tamheed_server-_plugin_skill_names-file_read-2`
- `tamheed_server-_managed_emit-file_read-1`
- `tamheed_server-_agent_control_files-file_read-1`
- `tamheed_server-_agent_control_files-file_read-2`
- `tamheed_server-handoff_emit-file_read-4`
- `tamheed_server-handoff_emit-file_read-5`
- `tamheed_server-handoff_emit-file_read-6`
- `store-PackageStore-file_read-1`
- `store-PackageStore-file_read-2`

**file_write** (71):

- `record-populate-file_write-1`
- `record-populate-file_write-2`
- `record-populate-file_write-3`
- `tamheed_server-_wire_project-file_write-1`
- `tamheed_server-_wire_project-file_write-2`
- `tamheed_server-_wire_project-file_write-3`
- `tamheed_server-_filter_jsonl-file_write-1`
- `tamheed_server-_filter_jsonl-file_write-2`
- `tamheed_server-_convert_legacy_prompts-file_write-1`
- `tamheed_server-_convert_legacy_prompts-file_write-2`
- `tamheed_server-_convert_legacy_prompts-file_write-3`
- `tamheed_server-_replace_held-file_write-1`
- `tamheed_server-package_open-file_write-1`
- `tamheed_server-entity_export-file_write-1`
- `tamheed_server-entity_export-file_write-2`
- `tamheed_server-_managed_emit-file_write-1`
- `tamheed_server-_managed_emit-file_write-2`
- `tamheed_server-_emit_prompt_library-file_write-1`
- `tamheed_server-_emit_prompt_library-file_write-2`
- `tamheed_server-handoff_emit-file_write-1`
- `tamheed_server-handoff_emit-file_write-2`
- `tamheed_server-_restore_from_backup-file_write-1`
- `tamheed_server-_restore_from_backup-file_write-2`
- `tamheed_server-_restore_from_backup-file_write-3`
- `tamheed_server-_restore_from_backup-file_write-4`
- `tamheed_server-_restore_from_backup-file_write-5`
- `tamheed_server-_restore_from_backup-file_write-6`
- `tamheed_server-_restore_from_backup-file_write-7`
- `tamheed_server-_restore_from_backup-file_write-8`
- `tamheed_server-_restore_from_backup-file_write-9`
- `tamheed_server-_apply_prompt_file_plan-file_write-1`
- `tamheed_server-_apply_prompt_file_plan-file_write-2`
- `tamheed_server-_apply_prompt_file_plan-file_write-3`
- `tamheed_server-_apply_prompt_file_plan-file_write-4`
- `tamheed_server-package_migrate-file_write-1`
- `tamheed_server-package_migrate-file_write-2`
- `tamheed_server-package_migrate-file_write-3`
- `tamheed_server-package_migrate-file_write-4`
- `tamheed_server-package_migrate-file_write-5`
- `tamheed_server-package_migrate-file_write-6`
- `tamheed_server-package_migrate-file_write-7`
- `tamheed_server-package_migrate-file_write-8`
- `tamheed_server-package_migrate-file_write-9`
- `tamheed_server-package_migrate-file_write-10`
- `tamheed_server-package_migrate-file_write-11`
- `tamheed_server-package_migrate-file_write-12`
- `tamheed_server-package_migrate-file_write-13`
- `tamheed_server-package_migrate-file_write-14`
- `tamheed_server-package_unlock-file_write-1`
- `tamheed_server-export_html-file_write-1`
- `tamheed_server-export_html-file_write-2`
- `tamheed_server-export_html-file_write-3`
- `tamheed_server-_standup_page-file_write-1`
- `tamheed_server-_standup_page-file_write-2`
- `tamheed_server-_standup_record-file_write-1`
- `tamheed_server-_standup_record-file_write-2`
- `tamheed_server-_standup_record-file_write-3`
- `tamheed_server-_standup_record-file_write-4`
- `tamheed_server-_standup_discard-file_write-1`
- `tamheed_server-_standup_withdraw-file_write-1`
- `tamheed_server-_standup_withdraw-file_write-2`
- `store-_write_fresh-file_write-1`
- `store-_write_fresh-file_write-2`
- `store-_write_atomic-file_write-1`
- `store-_write_atomic-file_write-2`
- `store-_flush-file_write-1`
- `store-dump-file_write-1`
- `store-PackageStore-file_write-1`
- `store-PackageStore-file_write-2`
- `store-PackageStore-file_write-3`
- `store-PackageStore-file_write-4`

**hook** (3):

- `hook-resume_hook.build_lines-open-feedback`
- `hook-resume_hook.build_lines-open-slices`
- `hook-package_open-resume-half`

**parameter** (58):

- `parameter-server_info.detail`
- `parameter-package_create.name`
- `parameter-package_create.title`
- `parameter-package_create.profile`
- `parameter-package_create.mode`
- `parameter-package_open.name`
- `parameter-package_unlock.name`
- `parameter-package_unlock.confirm`
- `parameter-entity_upsert.entities`
- `parameter-entity_query.type`
- `parameter-entity_query.id`
- `parameter-entity_query.status`
- `parameter-entity_query.columns`
- `parameter-entity_query.limit`
- `parameter-entity_query.after_id`
- `parameter-entity_query.ids`
- `parameter-entity_query.search`
- `parameter-entity_query.context`
- `parameter-entity_query.plugin_skill`
- `parameter-entity_query.register_id`
- `parameter-trace_query.entity_id`
- `parameter-trace_query.direction`
- `parameter-trace_query.relation`
- `parameter-trace_query.type`
- `parameter-trace_query.limit`
- `parameter-readiness_check.scope`
- `parameter-readiness_check.id`
- `parameter-progress_update.entries`
- `parameter-work_bind.ref`
- `parameter-work_bind.entity_ids`
- `parameter-work_bind.note`
- `parameter-handoff_emit.target_dir`
- `parameter-handoff_emit.force`
- `parameter-handoff_emit.refresh_stock`
- `parameter-package_migrate.name`
- `parameter-package_migrate.confirm`
- `parameter-package_adopt.source_dir`
- `parameter-package_adopt.name`
- `parameter-package_adopt.confirm`
- `parameter-export_html.output`
- `parameter-slate_export.slate`
- `parameter-slate_export.name`
- `parameter-slate_export.replace`
- `parameter-slate_read.name`
- `parameter-slate_read.round`
- `parameter-standup_report.action`
- `parameter-standup_report.narrative`
- `parameter-standup_report.start`
- `parameter-standup_report.utc_offset`
- `parameter-standup_report.supersede`
- `parameter-standup_report.confirm`
- `parameter-standup_report.report`
- `parameter-package_verify.name`
- `parameter-package_verify.record`
- `parameter-package_verify.expect`
- `parameter-entity_export.path`
- `parameter-entity_export.tool`
- `parameter-entity_export.args`

**readiness_a** (27):

- `rule-decisions-approved`
- `rule-adrs-approved`
- `rule-acs-met`
- `rule-defects-closed`
- `rule-defects-minor`
- `rule-risks-discharged`
- `rule-deferred-work-reviewed`
- `rule-deferred-work-carried`
- `rule-open-questions-resolved`
- `rule-execution-plans-approved`
- `rule-requirements-wired`
- `rule-decisions-look-architectural`
- `rule-scope-changes-merged`
- `rule-open-questions-overdue`
- `rule-risk-liveness`
- `rule-assumptions-current`
- `rule-hypotheses-measurable`
- `rule-human-required`
- `gate-g-ids`
- `gate-g-dec-status`
- `gate-g-req-src`
- `gate-g-trace`
- `gate-g-set`
- `gate-g-progress`
- `gate-g-complete`
- `gate-audit-evidence`
- `gate-g-rel`

**readiness_b** (36):

- `package-acs-slice-bound`
- `package-clarifications-open`
- `package-prose-ids-resolve`
- `package-prompt-ids-resolve`
- `package-prose-plain-english`
- `package-lessons-confirmed`
- `package-lessons-superseded-binding`
- `package-waivers-open-ended`
- `package-feedback-unanswered`
- `package-register-entries-conform`
- `package-declared-attributes`
- `package-blocks-lifted`
- `package-lessons-note-budget`
- `package-handoff-current`
- `package-handoff-repeated`
- `package-lessons-stranded`
- `phase-acs-met`
- `phase-slices-closed`
- `phase-wbs-done`
- `phase-defects-closed`
- `phase-defects-minor`
- `phase-human-required`
- `slice-defects-minor`
- `slice-execution-plan-approved`
- `slice-human-required`
- `g-conflict`
- `g-exec`
- `g-handoff`
- `g-inject`
- `g-oq`
- `g-asm-visible`
- `g-bloat`
- `g-claim`
- `g-cmd-thin`
- `g-coupling`
- `g-risk`

**refusal** (32):

- `adopt-run_adoption-refusal-2`
- `tamheed_server-package_create-refusal-2`
- `tamheed_server-package_create-refusal-4`
- `tamheed_server-package_open-refusal-8`
- `tamheed_server-entity_export-refusal-1`
- `tamheed_server-entity_export-refusal-3`
- `tamheed_server-entity_export-refusal-4`
- `tamheed_server-entity_export-refusal-7`
- `tamheed_server-entity_query-refusal-1`
- `tamheed_server-entity_query-refusal-2`
- `tamheed_server-entity_query-refusal-3`
- `tamheed_server-entity_query-refusal-4`
- `tamheed_server-entity_query-refusal-7`
- `tamheed_server-entity_query-refusal-8`
- `tamheed_server-entity_query-refusal-9`
- `tamheed_server-trace_query-refusal-3`
- `tamheed_server-trace_query-refusal-4`
- `tamheed_server-readiness_check-refusal-1`
- `tamheed_server-readiness_check-refusal-2`
- `tamheed_server-readiness_check-refusal-3`
- `tamheed_server-handoff_emit-refusal-1`
- `tamheed_server-handoff_emit-refusal-3`
- `tamheed_server-handoff_emit-refusal-4`
- `tamheed_server-handoff_emit-refusal-5`
- `tamheed_server-handoff_emit-refusal-6`
- `tamheed_server-handoff_emit-refusal-7`
- `store-load-refusal-1`
- `store-load-refusal-3`
- `store-load-refusal-4`
- `store-_flush-refusal-1`
- `store-PackageStore-refusal-1`
- `store-PackageStore-refusal-3`

**report** (1):

- `tamheed_server-handoff_emit-copied-content`

**sql_write** (19):

- `record-populate-sql_write-1`
- `record-populate-sql_write-2`
- `record-populate-sql_write-3`
- `record-populate-sql_write-4`
- `record-populate-sql_write-5`
- `record-populate-sql_write-6`
- `tamheed_server-package_create-sql_write-1`
- `tamheed_server-package_create-sql_write-2`
- `tamheed_server-package_verify-sql_write-1`
- `tamheed_server-package_unlock-sql_write-1`
- `tamheed_server-_standup_store_draft-sql_write-1`
- `tamheed_server-_standup_store_draft-sql_write-2`
- `tamheed_server-_standup_attach-sql_write-1`
- `tamheed_server-_standup_record-sql_write-1`
- `tamheed_server-_standup_record-sql_write-2`
- `tamheed_server-_standup_record-sql_write-3`
- `tamheed_server-_standup_discard-sql_write-1`
- `tamheed_server-_standup_withdraw-sql_write-1`
- `tamheed_server-_standup_withdraw-sql_write-2`

**tool** (19):

- `tool-server_info`
- `tool-package_create`
- `tool-package_open`
- `tool-package_unlock`
- `tool-package_close`
- `tool-entity_query`
- `tool-gate_run`
- `tool-readiness_check`
- `tool-progress_update`
- `tool-work_bind`
- `tool-handoff_emit`
- `tool-package_migrate`
- `tool-package_adopt`
- `tool-export_html`
- `tool-slate_export`
- `tool-slate_read`
- `tool-standup_report`
- `tool-package_verify`
- `tool-entity_export`

**warning** (2):

- `tamheed_server-handoff_emit-prompt-size`
- `tamheed_server-handoff_emit-feedback-waits`

**write_guards_other** (34):

- `journal-item-keys`
- `journal-item-required`
- `header-columns`
- `header-update`
- `header-verdict-journal`
- `header-values`
- `declaration-columns`
- `declaration-known-family`
- `declaration-refused-families`
- `declaration-depth`
- `declaration-shape`
- `declaration-operator-word`
- `declaration-update`
- `declaration-journal`
- `journal-all-or-nothing`
- `journal-values`
- `verdict-append`
- `bind-needs-an-entity`
- `bind-known-entities`
- `bind-stamp`
- `bind-journal`
- `criterion-immutable`
- `adr-immutable`
- `lesson-immutable`
- `one-id-one-entity`
- `feedback-confirmed-at`
- `package-created-at`
- `package-name`
- `package-package-version`
- `package-profile`
- `event-forced-override`
- `event-integrity-verified`
- `event-lesson-confirmed`
- `event-lesson-promoted`

**write_guards_upsert** (68):

- `edge-same-family`
- `journal-engine-events`
- `journal-system-actor`
- `files-moved-under-writer`
- `write-stopped-halfway`
- `journal-text-stays`
- `edge-is-its-key`
- `id-never-changes`
- `change-needs-stored-row`
- `old-text-is-there`
- `no-change-inside-an-id`
- `change-not-two-times`
- `fields-stay-a-structure`
- `fields-stay-json`
- `no-fields-on-an-edge`
- `merge-needs-an-object`
- `new-edge-is-new`
- `new-omission-names-family`
- `json-key-one-time`
- `json-finite-numbers`
- `register-declares-fields`
- `declared-field-has-name`
- `declared-field-keys`
- `declared-field-one-time`
- `declared-field-not-a-column`
- `declared-flags-are-boolean`
- `declared-values-list`
- `declared-values-or-refs`
- `entry-field-is-declared`
- `entry-required-field`
- `declared-field-value`
- `declared-field-reference`
- `entry-register-is-an-id`
- `entry-fields-are-an-object`
- `package-fields-frozen`
- `package-one-record`
- `family-exists`
- `id-by-the-writer`
- `exact-text-change`
- `field-change-keeps-the-rest`
- `columns-of-the-family`
- `new-id-is-free`
- `json-depth`
- `entry-judged-whole`
- `family-declared-fields`
- `not-born-done`
- `lesson-exit-needs-operator`
- `lesson-approval`
- `prompt-skill-name`
- `feedback-needs-operator`
- `unchanged-cells-proved`
- `journal-insert`
- `edge-relation-known`
- `lesson-successor-retires-old`
- `lesson-successor-journal`
- `lesson-confirm-journal`
- `lesson-exit-journal`
- `feedback-journal`
- `skill-journal`
- `store-constraints`
- `omission-reason-text`
- `requirement-source-text`
- `requirement-kind-and-prefix`
- `disposition-needs-reference`
- `source-span-needs-kind`
- `waiver-needs-three-texts`
- `local-tool-needs-path`
- `change-all-or-nothing`
