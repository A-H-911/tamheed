from pathlib import Path
p=Path(__file__).with_name('build.py');t=p.read_text('utf-8')
def s(a,b):
    global t
    assert t.count(a)==1,(t.count(a),a); t=t.replace(a,b)
s('In a title, a code span"\n               " stays on one line: `` "','",\n               "In a title, a code span stays on one line: `` "')
s('PATTERN = srv._prose_id_pattern(store.connect()).pattern','''_P = srv._prose_id_pattern(store.connect()).pattern
_ALT = _P[_P.index(")(") + 2:_P.index(")(\\\\d+)")]       # the engine sorts a set by length: fix one order
PATTERN = _P.replace(_ALT, "|".join(sorted(_ALT.split("|"))))''')
s('" ``. In a title','" ``. In a title') if False else None
p.write_bytes(t.encode())
