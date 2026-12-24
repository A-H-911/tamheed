import sys
sys.path.insert(0, 'C:/Users/ahammo/Repos/tamheed')
import tamheed_md as m
m.use_engine()
import tamheed_server as s, store
c = store.connect()
sys.stdout.reconfigure(encoding='utf-8')
print(s.ENTITY_TABLES)
print(s.BASELINE_ENTITY_TYPES)
print(s.RELATION_RULES)
for t in 'waivers defects execution_plans wbs_items slices phases acceptance_criteria audit_verdicts lessons skills feedback registers register_entries prompts open_questions entity_types trace_edges document_sections execution_gates'.split():
    print(c.execute('select sql from sqlite_master where name=?', (t,)).fetchone()[0])
print(c.execute("select sql from sqlite_master where name='v_latest_verdicts'").fetchone()[0])
from collections import Counter
nolc = [t for t in sorted(set(s.ENTITY_TABLES.values())) if 'lifecycle_status' not in s._columns(t)] if s._CURRENT else None
print([t for t in sorted(set(s.ENTITY_TABLES.values())) if 'lifecycle_status' not in {r[1] for r in c.execute(f'pragma table_info({t})')}])
v = s.ste_lint.load_vocabulary(s._PLAIN_VOCAB_PATH)
print({k: len(x) for k, x in v.items()})
