"""Name each writable family with no custom_attributes column, and each merge-relevant oddity."""
import sys
sys.path.insert(0, "C:/Users/ahammo/Repos/tamheed")
import tamheed_md
tamheed_md.use_engine()
import store
import tamheed_server as srv
c = store.connect()
print([t for t in srv.ENTITY_TABLES.values()
       if "custom_attributes" not in [r[1] for r in c.execute(f"PRAGMA table_info({t})")]])
