from pathlib import Path
p=Path(__file__).with_name("build.py"); s=p.read_text(encoding="utf-8")
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a); s=s.replace(a,b)
r("`handoff_emit` refuses to write the note when an Approved prompt, a lesson for the note or an Approved skill reads as an attack on an agent.","`handoff_emit` refuses to write the note when an Approved prompt, a lesson for the note or an Approved skill reads as an instruction.")
r("The engine refuses to load a row that breaks a rule of the schema, such as an id used twice or a value outside its set.","The engine refuses to load a row that breaks the schema, such as an id used twice or a value outside its set.")
r("The folder of the project that gets the note. It must exist.","The folder of the project where the note goes. It must exist.")
r("They give the lock, the latest handoff with its corrections, open feedback, open slices, the last three journal entries, the last standup report and the next step.","They give the lock, the latest handoff and the ids of its corrections. Open feedback, open slices, the last three journal entries, the last standup report and the next step follow.")
p.write_text(s,encoding="utf-8",newline="\n")
