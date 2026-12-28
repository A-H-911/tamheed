from pathlib import Path
p = Path(__file__).parent / "build.py"
s = p.read_text(encoding="utf-8")
PAIRS = [
    ("""ex("full", [up({"type": "requirement", "id": "FR-001", "substitute": {"custom_attributes": ['"owner"', "owner"]}})],
        False, [has("requirements", {"id": "FR-001"}, custom_attributes='{"owner":"ops","weight":3}')],""",
     """ex("hostile", [up({"type": "requirement", "id": "FR-030", "substitute": {"custom_attributes": ["[1, 2]", "5"]}})],
        False, [has("requirements", {"id": "FR-030"}, custom_attributes="[1, 2]")],"""),
    ("\" The family of the first link must be in its `from` list. The family of the second link must be in its `to`\"\n     \" list.",
     "\" Under `families`, find the `type` of the folder of each link. The type of the first link must be in the `from`\"\n"
     "     \" list of the relation. The type of the second link must be in its `to` list."),
    ('probe("null-clears"', """probe("sub-breaks-json", ex("full", [up({"type": "requirement", "id": "FR-001", "substitute": {
      "custom_attributes": ['"owner"', "owner"]}})], False, [], error=["as invalid JSON"]))
probe("package-attrs-sent", ex("empty", [up({"type": "package", "custom_attributes": {"a": 1}})], False,
      [has("packages", {}, custom_attributes=None)]))
probe("update-not-null", ex("full", [up({"type": "risk", "id": "RISK-001", "impact": "low"})], False, [],
      error=["requires FULL rows"]))
probe("confirmed-at-frozen", ex("full", [up(APPROVED), up({**APPROVED, "confirmed_at": "2026-12-24"})], False, [],
      error=["immutable"]))
probe("waived-close", ex("trial", [up({"type": "waiver", "id": "WVR-001", "rule": "acs-met", "applies_to": "AC-003",
      "justification": "j", "approver": "a"}), up(SL2)], True, [has("slices", {"id": "SL-002"}, lifecycle_status="Implemented"),
      n("progress_entries", 0, event_type="forced-override")]))
probe("null-clears\""""),
]
for old, new in PAIRS:
    assert s.count(old) == 1, (s.count(old), old[:70])
    s = s.replace(old, new)
p.write_text(s, encoding="utf-8", newline="\n")
