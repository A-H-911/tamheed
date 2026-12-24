from pathlib import Path
p=Path(__file__).with_name("build.py"); s=p.read_text(encoding="utf-8")
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a); s=s.replace(a,b)
r("It keeps the old files in a backup folder when it transforms them.","For a store older than version 4, it keeps the old files in a backup folder.")
r("It updates the stock `README.md`. It writes `.mcp.json`","It writes the stock `README.md` of the package when that file is missing. It writes `.mcp.json`")
r("It can also remove an old warning.","It also adds or removes a warning about old references.")
r("ten others at most, and the Approved prompts. Text outside the markers stays.","ten others at most, the Approved skills and the Approved prompts. Text outside the markers stays.")
r("It stamps `last_referenced` on each row and","It stamps `last_referenced` on each row that has this column, and")
r("A column that you leave out keeps its value on an existing row.","A column that you leave out keeps its value on an existing row. `create` refuses an id that exists, and `expect_unchanged` refuses a change of a column that it names.")
r("Change only the cells that you mean to change.","Change only the cells that you mean to change. For a new row, check first that no file has its id.")
p.write_text(s,encoding="utf-8",newline="\n")
