import json
from collections import Counter
f=r'C:\Users\ahammo\Repos\tamheed\tamheed_md\census\use_cases.json'
b=open(f,'rb').read(); d=json.loads(b)
print('bytes ok', b'\r' not in b and b.endswith(b'}\n') and (json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode()==b)
print([e['id'] for e in d['entries'] if e.get('page')=='guide/builders.md'],[e['id'] for e in d['entries'] if e.get('page')=='guide/format.md'])
