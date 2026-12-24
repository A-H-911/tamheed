import sys;sys.path[:0]=[r'C:\Users\ahammo\Repos\tamheed\plugins\tamheed\server',r'C:\Users\ahammo\Repos\tamheed\plugins\tamheed\db'];sys.dont_write_bytecode=True
import tamheed_server as s, inspect
print(s.ENTITY_TABLES['register-entry'],s.ENTITY_TABLES['register'],s._PROGRESS_KEYS,s._VERDICT_KEYS)
print(inspect.getsource(s._next_id)); print(s._INJECT_RE.pattern)
c=s.store.connect();cols={t:[r[1] for r in c.execute(f'pragma table_info({t})')] for t in set(s.ENTITY_TABLES.values())}
print('no last_ref',[t for t in cols if 'last_referenced' not in cols[t]]);print('no status',[t for t in cols if not {'lifecycle_status','status'}&set(cols[t])]);print('status',[t for t in cols if 'status' in cols[t]])
