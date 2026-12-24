import re
import sys
sys.path.insert(0, "C:/Users/ahammo/Repos/tamheed")
import tamheed_md
tamheed_md.use_engine()
import store
c = store.connect()
for t in ("progress_entries audit_verdicts lessons skills feedback registers register_entries trace_edges "
          "omissions phases slices prompts risks requirements waivers acceptance_criteria wbs_items").split():
    s = c.execute("select sql from sqlite_master where type='table' and name=?", (t,)).fetchone()[0]
    print(re.sub(r"--[^\n]*", "", re.sub(r" +", " ", s)).encode("ascii", "replace").decode())
for (n, s) in c.execute("select name, sql from sqlite_master where type='trigger' and name not like '%\\_ai' escape '\\' and name not like '%\\_ad' escape '\\'"):
    print(n)
print(c.execute("select sql from sqlite_master where name like '%risks%ai'").fetchall())
