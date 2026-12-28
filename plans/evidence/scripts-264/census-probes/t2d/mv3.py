from pathlib import Path
p=Path(__file__).with_name('build.py');t=p.read_text('utf-8')
def s(a,b,n=1):
    global t
    assert t.count(a)==n,(t.count(a),a); t=t.replace(a,b)
s('.pattern + " ``. ",\n','.pattern + " ``.",\n')
s('special=[*(CRIT if critical else WARN), *more]','special=[*([NOWAIVE, CRIT[2]] if name == "G-INJECT" else CRIT if critical else WARN), *more]')
s('"The gate is critical when a handoff is written. At other times it says nothing about readiness."','"The weight: this gate is critical when a handoff is written. A handoff with a finding is not written."')
s('" No phase and no slice sees those defects."','" No phase and no slice sees those defects. The count is absent when no defect of the package has a `found_in`."')
s('and no open one is in this {kind}.",\n                 waiver("defects-closed"','and no open critical or high one is"\n                 f" in this {kind}.",\n                 waiver("defects-closed"')
s('assert "  " not in p, p[:80]','assert "  " not in p and p == p.strip(), p[:80]')
p.write_bytes(t.encode())
