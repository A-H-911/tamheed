"""Seed one change at a time into a clean export and record what validate says."""
import collections
import json
import os
import pathlib
import re
import shutil
import sys
import traceback

sys.dont_write_bytecode = True
sys.path.insert(0, r"C:\Users\ahammo\Repos\tamheed")
sys.path.insert(0, r"C:\Users\ahammo\Repos\tamheed\tests\tamheed_md")
import fixtures  # noqa
from tamheed_md import export, validate  # noqa

HERE = pathlib.Path(__file__).resolve().parent
S = "ZQSECRET"
CASES = []          # (kind F/L/U/C, label, store, function(out) -> path or list of paths)


def add(kind, label, store, fn):
    CASES.append((kind, label, store, fn))


def rd(out, p):
    return (out / p).read_bytes().decode("utf-8")


def wr(out, p, text):
    (out / p).parent.mkdir(parents=True, exist_ok=True)
    (out / p).write_bytes(text if isinstance(text, bytes) else text.encode("utf-8", "surrogatepass"))


def sub(kind, label, store, path, old, new, count=1):
    def fn(out):
        t = rd(out, path)
        assert old in t, "old text absent: " + label
        n = t.replace(old, new, count)
        assert n != t
        wr(out, path, n)
        return path
    add(kind, label, store, fn)


def edit(kind, label, store, path, f):
    def fn(out):
        t = rd(out, path)
        n = f(t)
        assert n != t, "no change: " + label
        wr(out, path, n)
        return path
    add(kind, label, store, fn)


def cell(kind, label, store, path, col, new):
    """Replace the whole cell of a column row."""
    def f(t):
        n, k = re.subn(r"(?m)^\| %s \|.*\|$" % re.escape(col), lambda m: "| %s | %s |" % (col, new), t, count=1)
        assert k == 1, "no row " + label
        return n
    edit(kind, label, store, path, f)


R = "data/requirements/"
F1, F2 = R + "FR-001.md", R + "FR-002.md"
H9, H10 = R + "FR-9%2Fx.md", R + "FR-10%7Cx.md"
END = "\n<!-- tamheed:end-built name=links -->\n"


def block(col, body, kind="column"):
    return "\n**%s: %s**\n\n<!-- tamheed:value %s=%s -->\n%s\n<!-- tamheed:end %s=%s -->\n" % (
        kind, col, kind, col, body, kind, col)


# ------------------------------------------------------------------ values in a cell
cell("F", "cell: title changed", "full", F2, "title", S)
cell("F", "cell: title one letter case", "full", F2, "title", "draft a reply")
cell("F", "cell: title gets a no-break space", "full", F2, "title", "Draft\u00a0a reply")
cell("F", "cell: title gets NBSP padding", "full", F2, "title", "\u00a0Draft a reply")
cell("F", "cell: title gets a zero-width space", "full", F2, "title", "Draft a reply\u200b")
cell("F", "cell: title gets U+FEFF", "full", F2, "title", "\ufeffDraft a reply")
cell("F", "cell: title homoglyph", "full", F2, "title", "Dr\u0430ft a reply")
cell("F", "cell: title gets U+007F", "full", F2, "title", "Draft a reply\x7f")
cell("F", "cell: title two inner spaces", "full", F2, "title", "Draft  a reply")
cell("F", "cell: tab as padding", "full", F2, "title", "\tDraft a reply")
cell("F", "cell: control character U+0001", "full", F2, "title", "Draft a\x01 reply")
cell("F", "cell: control character U+0085", "full", F2, "title", "Draft a\x85 reply")
cell("F", "cell: control character U+2028", "full", F2, "title", "Draft a\u2028 reply")
cell("F", "cell: vertical tab", "full", F2, "title", "Draft a\x0b reply")
cell("F", "cell: null to empty text", "full", F2, "rationale", '""')
cell("F", "cell: empty text to null", "hostile", R + "FR-026.md", "statement", "")
cell("F", "cell: null to the word null", "full", F2, "rationale", "null")
cell("F", "cell: value to null", "full", F2, "title", "")
cell("F", "cell: value to empty text", "full", F2, "title", '""')
cell("F", "cell: bare quote", "full", F2, "rationale", '"')
cell("F", "cell: pipe adds a third cell", "full", F2, "title", "Draft | a reply")
cell("F", "cell: escaped pipe", "full", F2, "title", "Draft \\| a reply")
cell("F", "cell: 121 characters inline", "full", F2, "title", "x" * 121)
cell("F", "cell: raw backtick", "full", F2, "title", "Draft `a` reply")
cell("F", "cell: HTML entity for a letter", "full", F2, "title", "Draft &#97; reply")
cell("F", "int: 1 to 0", "full", F1, "mvp", "0")
cell("F", "int: 0 to null", "full", F2, "mvp", "")
cell("F", "int: +1", "full", F1, "mvp", "+1")
cell("F", "int: 01", "full", F1, "mvp", "01")
cell("F", "int: -0", "full", F2, "mvp", "-0")
cell("F", "int: 1.0", "full", F1, "mvp", "1.0")
cell("F", "int: 1_0 for 1", "full", F1, "mvp", "1_0")
cell("F", "int: true", "full", F1, "mvp", "true")
cell("F", "int: Arabic digit", "full", F1, "mvp", "\u0661")
cell("F", "int: full-width digit", "full", F1, "mvp", "\uff11")
cell("F", "int: quoted", "full", F1, "mvp", '"1"')
cell("F", "int: 5000 digits", "full", F1, "mvp", "1" * 5000)
cell("F", "int: beyond 64 bits", "full", F1, "mvp", "9" * 25)
edit("F", "type: int 1 to the text 1 in a marked block", "full", F2,
     lambda t: t.replace("| introduced_in | 1 |", "| introduced_in | (long) |") + block("introduced_in", "1"))
edit("F", "type: int 0 to the text 0 in a marked block (mvp)", "full", F2,
     lambda t: t.replace("| mvp | 0 |", "| mvp | (long) |") + block("mvp", "0"))
edit("F", "type: int 1 as block +1", "full", F2,
     lambda t: t.replace("| introduced_in | 1 |", "| introduced_in | (long) |") + block("introduced_in", "+1"))
cell("F", "type: text to digits in an INTEGER column", "hostile", R + "FR-025.md", "introduced_in", "33")
cell("F", "type: text to other text in an INTEGER column", "hostile", R + "FR-025.md", "introduced_in", "SL-034")
edit("F", "form: simple text in a marked block", "full", F2,
     lambda t: t.replace("| title | Draft a reply |", "| title | (long) |") + block("title", "Draft a reply"))
edit("F", "form: simple text in a fenced block", "full", F2,
     lambda t: t.replace("| title | Draft a reply |", "| title | (fenced) |") + block("title", "```text\nDraft a reply\n```"))
edit("F", "form: empty text in an empty marked block", "hostile", R + "FR-026.md",
     lambda t: t.replace('| statement | "" |', "| statement | (long) |") + block("statement", ""))
edit("F", "form: marked block with no line at all", "hostile", R + "FR-026.md",
     lambda t: t.replace('| statement | "" |', "| statement | (long) |") + block("statement", "@").replace("@\n", ""))
cell("F", "swap: two columns, title to rationale", "full", F2, "rationale", "Draft a reply")
cell("F", "cell: enum value", "full", F2, "lifecycle_status", "Approved")
cell("F", "cell: enum letter case", "full", F2, "lifecycle_status", "draft")
cell("F", "cell: token (LONG)", "full", F1, "statement", "(LONG)")
cell("F", "cell: (long) turned into null, block kept", "full", F1, "statement", "")
cell("F", "cell: (long) turned into (fenced), block kept", "full", F1, "statement", "(fenced)")
cell("F", "cell: (fields) turned into null, table kept", "full", F1, "custom_attributes", "")
cell("F", "cell: (fields) as (Fields)", "full", F1, "custom_attributes", "(Fields)")
cell("F", "cell: (fields) with no table", "full", F2, "custom_attributes", "(fields)")
edit("F", "cell: (fields) in a column that is not custom_attributes", "full", F2,
     lambda t: t.replace("| rationale |  |", "| rationale | (fields) |"))
cell("F", "cell: custom_attributes as raw JSON", "full", F2, "custom_attributes", '{"owner": "ops"}')
cell("F", "cell: custom_attributes null to an empty text", "full", F2, "custom_attributes", '""')
edit("F", "fields: null to an object with no key", "full", F2,
     lambda t: t.replace("| custom_attributes |  |", "| custom_attributes | (fields) |").replace(
         "| last_referenced |  |\n", "| last_referenced |  |\n\n| custom field | value |\n| --- | --- |\n"))
cell("F", "cell: raw custom_attributes text {a,a} respaced", "hostile", R + "FR-032.md", "custom_attributes", '{"a": 1,"a":2}')
cell("F", "cell: raw custom_attributes duplicate removed", "hostile", R + "FR-032.md", "custom_attributes", '{"a":2}')

# ------------------------------------------------------------------ marked blocks
sub("F", "marked: a word changed", "full", F1, "The system triages", "The " + S + " triages")
sub("F", "marked: a line removed", "full", F1, "| intake | done |\n", "")
sub("F", "marked: an empty line added at the end", "full", F1, "brief).\n<!--", "brief).\n\n<!--")
sub("F", "marked: an empty line added at the start", "full", F1, "statement -->\n## Scope", "statement -->\n\n## Scope")
sub("F", "marked: an inner empty line removed", "full", F1, "## Scope\n\n", "## Scope\n")
sub("F", "marked: an inner empty line doubled", "full", F1, "## Scope\n\n", "## Scope\n\n\n")
sub("F", "marked: trailing space on a line", "full", F1, "## Scope\n", "## Scope \n")
sub("F", "marked: padding of a table inside the value", "full", F1, "| intake | done |", "| intake  | done |")
sub("F", "marked: hard break spaces removed", "hostile", R + "FR-027.md", "hard break  \n", "hard break\n")
sub("F", "marked: final newline of the value removed", "hostile", R + "FR-027.md", "\na\n\n<!-- tamheed:end", "\na\n<!-- tamheed:end")
sub("F", "marked: value newline-only loses a newline", "hostile", R + "FR-027.md",
    "column=rationale -->\n\n\n<!--", "column=rationale -->\n\n<!--")
sub("F", "marked: value newline-only gains a newline", "hostile", R + "FR-027.md",
    "column=rationale -->\n\n\n<!--", "column=rationale -->\n\n\n\n<!--")
sub("F", "marked: outer spaces of a value removed", "hostile", R + "FR-027.md", "\n a \n", "\na\n")
sub("F", "marked: outer trailing space removed", "hostile", R + "FR-027.md", "\n a \n", "\n a\n")
sub("F", "marked: tab to a space", "hostile", R + "FR-037.md", "a\tb", "a b")
sub("F", "marked: U+007F removed", "hostile", R + "FR-037.md", "b\x7f", "b")
sub("F", "marked: raw U+2028 put in", "full", F1, "The system", "The\u2028system")
sub("F", "marked: raw NUL put in", "full", F1, "The system", "The\x00system")
sub("F", "marked: form feed put in", "full", F1, "The system", "The\x0csystem")
sub("F", "marked: marker text put in the value", "full", F1, "The system", "The <!-- tamheed:x system")
sub("F", "marked: an open code fence put in the value", "full", F1, "See [the", "```\nSee [the")
sub("F", "marked: an early end marker", "full", F1, "| intake", "<!-- tamheed:end column=statement -->\n| intake")
sub("F", "marked: end marker removed", "full", F1, "<!-- tamheed:end column=statement -->\n", "")
sub("F", "marked: end marker of another column", "full", F1, "tamheed:end column=statement", "tamheed:end column=title")
sub("F", "marked: opening marker of another column", "full", F1, "tamheed:value column=statement", "tamheed:value column=title")
sub("F", "marked: opening marker says field", "full", F1, "tamheed:value column=statement", "tamheed:value field=statement")
sub("F", "marked: marker with trailing space", "full", F1, "tamheed:value column=statement -->", "tamheed:value column=statement --> ")
sub("F", "marked: marker with other inner spacing", "full", F1, "tamheed:value column=statement", "tamheed:value  column=statement")
sub("F", "marked: marker keyword in capitals", "full", F1, "tamheed:value column", "tamheed:VALUE column")
sub("F", "marked: label removed", "full", F1, "**column: statement**\n", "")
sub("F", "marked: label of another column", "full", F1, "**column: statement**", "**column: title**")
sub("F", "marked: label says field", "full", F1, "**column: statement**", "**field: statement**")
sub("F", "marked: label doubled", "full", F1, "**column: statement**\n", "**column: statement**\n\n**column: statement**\n")
sub("F", "marked: label with trailing space", "full", F1, "**column: statement**\n", "**column: statement** \n")
sub("F", "marked: text between label and marker", "full", F1, "**column: statement**\n", "**column: statement**\n" + S + "\n")
edit("F", "marked: whole block removed", "full", F1, lambda t: t[:t.index("\n**column: statement**")])
edit("F", "marked: block doubled", "full", F1, lambda t: t + t[t.index("\n**column: statement**"):])
edit("F", "marked: block for a column that is null", "full", F1, lambda t: t + block("rationale", S + "|"))


def swap_blocks(t):
    i, j, k = t.index("**column: title**"), t.index("**column: statement**"), t.index("**column: rationale**")
    return t[:i] + t[j:k] + t[i:j] + t[k:]


edit("F", "marked: two blocks out of order", "hostile", R + "FR-027.md", swap_blocks)
sub("F", "marked: the value (long) becomes (fields)", "hostile", R + "FR-036.md", "-->\n(long)\n", "-->\n(fields)\n")
sub("F", "marked: the value of two quotes becomes an empty line", "hostile", R + "FR-036.md", '-->\n""\n', "-->\n\n")
sub("F", "marked: raw custom_attributes [1, 2] respaced", "hostile", R + "FR-030.md", "\n[1, 2]\n", "\n[1,2]\n")
sub("F", "marked: raw custom_attributes holds fields", "hostile", R + "FR-033.md", '{"a|b": 1}', '{"a": "|"}')
sub("F", "marked: script text changed", "hostile", R + "FR-042.md", "alert(1)", "alert(2)")
sub("F", "marked: Arabic text loses a word", "hostile", R + "FR-035.md", "\u0646\u0635 \u0646\u0635 ", "\u0646\u0635 ")
sub("F", "marked: Arabic mark added", "hostile", R + "FR-035.md", "\u0646\u0635", "\u0646\u064e\u0635")

# ------------------------------------------------------------------ fenced blocks
sub("F", "fenced: a word changed", "hostile", R + "FR-024.md", "\nafter\n", "\n" + S + "\n")
sub("F", "fenced: a line removed", "hostile", R + "FR-024.md", "\nafter\n", "\n")
sub("F", "fenced: word text to json", "hostile", R + "FR-024.md", "```text", "```json")
sub("F", "fenced: no word", "hostile", R + "FR-024.md", "```text", "```")
sub("F", "fenced: word TEXT", "hostile", R + "FR-024.md", "```text", "```TEXT")
edit("F", "fenced: fence too long", "hostile", R + "FR-024.md", lambda t: t.replace("```", "````"))
edit("F", "fenced: tilde fence", "hostile", R + "FR-024.md", lambda t: t.replace("```", "~~~"))
edit("F", "fenced: fence too short", "hostile", R + "FR-023.md", lambda t: t.replace("````", "```"))
sub("F", "fenced: closing fence removed", "hostile", R + "FR-024.md", "after\n```\n", "after\n")
sub("F", "fenced: closing fence with trailing space", "hostile", R + "FR-024.md", "after\n```\n", "after\n``` \n")
sub("F", "fenced: an empty line after the closing fence", "hostile", R + "FR-024.md", "after\n```\n", "after\n```\n\n")
sub("F", "fenced: a line before the fence", "hostile", R + "FR-024.md", "```text", S + "\n```text")
edit("F", "fenced: fence removed, cell (long)", "hostile", R + "FR-023.md",
     lambda t: t.replace("(fenced)", "(long)").replace("````text\n", "").replace("````\n", ""))
edit("F", "fenced: cell (long), fence kept (value is then the fence)", "hostile", R + "FR-024.md",
     lambda t: t.replace("(fenced)", "(long)"))
edit("F", "fenced: value made plain, fence kept", "hostile", R + "FR-023.md", lambda t: t.replace("\n```\nno", "\nno"))
sub("F", "json fence: CR LF loses the CR", "hostile", "data/progress_entries/PE-001.md", '"a\\r\\nb"', '"a\\nb"')
sub("F", "json fence: other escape of a letter", "hostile", R + "FR-037.md", '"a\\u2028b"', '"\\u0061\\u2028b"')
sub("F", "json fence: raw U+2028", "hostile", R + "FR-037.md", '"a\\u2028b"', '"a\u2028b"')
sub("F", "json fence: raw U+0085", "hostile", R + "FR-037.md", '"a\\u0085b"', '"a\x85b"')
sub("F", "json fence: value is a number", "hostile", R + "FR-037.md", '"a\\u2028b"', "12")
sub("F", "json fence: value is null", "hostile", R + "FR-037.md", '"a\\u2028b"', "null")
sub("F", "json fence: value is a list", "hostile", R + "FR-037.md", '"a\\u2028b"', '["a\\u2028b"]')
sub("F", "json fence: not JSON", "hostile", R + "FR-037.md", '"a\\u2028b"', S)
sub("F", "json fence: trailing space", "hostile", R + "FR-037.md", '"a\\u2028b"', '"a\\u2028b" ')
sub("F", "json fence: value changed", "hostile", R + "FR-021.md", '\\u0000', '\\u0001')
sub("F", "json fence: \\r as \\u000d", "hostile", R + "FR-020.md", '\\r', '\\u000d')
sub("F", "json fence: surrogate pair as two escapes", "hostile", R + "FR-020.md", '\\r', '\\r\\ud83d\\ude00')
sub("F", "json fence: empty body", "hostile", R + "FR-020.md", '"a\\rb"\n', '')
sub("F", "json fence: 100000 nested brackets", "hostile", R + "FR-020.md", '"a\\rb"', "[" * 100000 + "]" * 100000)

# ------------------------------------------------------------------ custom fields
FL = [("full", F1, "weight", "3", ["\"3\"", "3.0", "4", "true", "03", "+3", " 3e0", "NaN", "Infinity", "-Infinity", "null", "1e999",
                                   "9" * 5000, "", S, "(long)", "(fenced)"]),
      ("hostile", R + "FR-028.md", "b", "1", ['"1"', "true", "1.0", "1.", "-1"]),
      ("hostile", R + "FR-028.md", "a", "true", ["1", "false", "True", '"true"']),
      ("hostile", R + "FR-028.md", "f", "1.0", ["1", "1.00", "1e0", "true"]),
      ("hostile", R + "FR-028.md", "n", "null", ['"null"', '""', "", "0", "false"]),
      ("hostile", R + "FR-029.md", "k", "", ["[1, 1, null]", "[true, 1.0, null]", "[1,1.0,null]", "[1.0, 1, null]", "[1, 1.0]",
                                           "[1, 1.0, null, null]", "[ 1, 1.0, null]"]),
      ("hostile", R + "FR-029.md", "two words", "", ['"a|b"', '"a\\|b"', '"a\\u007Cb"', '"a b"', '"a\\\\u007cb"']),
      ("hostile", R + "FR-034.md", "sur", "", ['"\\uD800"', '"\\ud801"', '"\\ud83d\\ude00"', '"?"']),
      ("hostile", R + "FR-034.md", "ar", "", ['"\\u0646\\u0635"']),
      ("hostile", R + "FR-039.md", "big", "", ["1e+30", "1e30", "1000000000000000000000000000001"]),
      ("hostile", R + "FR-039.md", "ctl", "", ['"a\\nb"', '"a\\u000db"']),
      ("hostile", R + "FR-039.md", "deep", "", ["[[[1]]]", "[[[[1.0]]]]", "[[[[true]]]]"]),
      ("full", "data/risks/RISK-001.md", "review", "", ['{"round": 2, "by": "sec"}', '{"by":"sec","round":2}',
                                                       '{"by": "sec", "by": "sec", "round": 2}', '{"by": "sec", "round": 2.0}'])]
for store, p, key, _, news in FL:
    for v in news:
        cell("F", "field %s/%s = %s" % (p.split("/")[-1][:-3], key, ascii(v)[:24]), store, p, key, v)
sub("F", "field: row removed", "full", F1, "| weight | 3 |\n", "")
sub("F", "field: row added", "full", F1, "| weight | 3 |\n", "| weight | 3 |\n| extra | \"%s\" |\n" % S)
sub("F", "field: row added with null", "full", F1, "| weight | 3 |\n", "| weight | 3 |\n| extra | null |\n")
sub("F", "field: row doubled", "full", F1, "| weight | 3 |\n", "| weight | 3 |\n| weight | 3 |\n")
sub("F", "field: rows swapped", "full", F1, '| owner | "ops" |\n| weight | 3 |\n', '| weight | 3 |\n| owner | "ops" |\n')
sub("F", "field: key renamed", "full", F1, "| weight |", "| Weight |")
sub("F", "field: key empty", "full", F1, "| weight |", "|  |")
sub("F", "field: key a token", "full", F1, "| weight |", "| (long) |")
sub("F", "field: key NFKC-like change", "full", F1, "| weight |", "| we\u200bight |")
sub("F", "field: header words changed", "full", F1, "| custom field | value |", "| field | value |")
sub("F", "field: table doubled", "full", F1, "| weight | 3 |\n", '| weight | 3 |\n\n| custom field | value |\n| --- | --- |\n| owner | "ops" |\n')
edit("F", "field: table after the links block", "full", F1,
     lambda t: (lambda ft: t.replace(ft, "").replace(END, END + "\n" + ft))(t[t.index("| custom field"):t.index("<!-- tamheed:built")]))
sub("F", "field block: marked value changed", "hostile", R + "FR-039.md", "xxxx\n<!-- tamheed:end field=long", "xxxy\n<!-- tamheed:end field=long")
sub("F", "field block: json value changed", "hostile", R + "FR-039.md", '"a\\n<!-- tamheed:x"', '"a\\n<!-- tamheed:y"')
sub("F", "field block: json value indented", "hostile", R + "FR-039.md", '"a\\n<!-- tamheed:x"', ' "a\\n<!-- tamheed:x"')
sub("F", "field block: lines value gains a line", "hostile", R + "FR-039.md", "\na\nb\n", "\na\nb\nc\n")
sub("F", "field block: label of another field", "hostile", R + "FR-039.md", "**field: long**", "**field: lines**")
sub("F", "field block: label says column", "hostile", R + "FR-039.md", "**field: long**", "**column: long**")
sub("F", "field block: short string in a block", "hostile", R + "FR-039.md", "\na\nb\n", "\nab\n")
sub("F", "field block: mark as marked not fenced", "hostile", R + "FR-039.md", '```json\n"a\\n<!-- tamheed:x"\n```', "a\n<!-- tamheed:x")
edit("F", "field block: 100000 nested brackets", "hostile", R + "FR-039.md",
     lambda t: t.replace('"a\\n<!-- tamheed:x"', "[" * 100000 + "]" * 100000))
edit("F", "field block: 5000 digit integer", "hostile", R + "FR-039.md",
     lambda t: t.replace('"a\\n<!-- tamheed:x"', "7" * 5000))
edit("F", "field block: 900 digit integer", "hostile", R + "FR-039.md",
     lambda t: t.replace('"a\\n<!-- tamheed:x"', "7" * 900))

# ------------------------------------------------------------------ references
D1, D2 = "data/defects/DEF-001.md", "data/defects/DEF-002.md"
W, SL, AC = "data/waivers/WVR-001.md", "data/slices/SL-001.md", "data/acceptance_criteria/AC-001.md"
for lab, p, col, v in [
    ("other entity", D1, "found_in", "[PH-1](../phases/PH-1.md)"),
    ("no such file", D1, "found_in", "[SL-009](../slices/SL-009.md)"),
    ("right id, wrong family folder", D1, "found_in", "[SL-001](../phases/SL-001.md)"),
    ("right id, folder of no family", D1, "found_in", "[SL-001](../nothing/SL-001.md)"),
    ("right id, folder standup_reports", D1, "found_in", "[SL-001](../standup_reports/SL-001.md)"),
    ("right id, folder packages", D1, "found_in", "[SL-001](../packages/SL-001.md)"),
    ("right id, folder in capitals", D1, "found_in", "[SL-001](../Slices/SL-001.md)"),
    ("link text of another id", D1, "found_in", "[SL-002](../slices/SL-001.md)"),
    ("link text sentinel", D1, "found_in", "[%s](../slices/SL-001.md)" % S),
    ("link text empty", D1, "found_in", "[](../slices/SL-001.md)"),
    ("link text bold", D1, "found_in", "[**SL-001**](../slices/SL-001.md)"),
    ("plain text", D1, "found_in", "SL-001"),
    ("left-out form for an entity of the folder", D1, "found_in", "SL-001 (left out)"),
    ("emptied", D1, "found_in", ""),
    ("empty text", D1, "found_in", '""'),
    ("wikilink", D1, "found_in", "[[SL-001]]"),
    ("target with ./", D1, "found_in", "[SL-001](.././slices/SL-001.md)"),
    ("target from data/", D1, "found_in", "[SL-001](slices/SL-001.md)"),
    ("target with ../data/", D1, "found_in", "[SL-001](../../data/slices/SL-001.md)"),
    ("target with an anchor", D1, "found_in", "[SL-001](../slices/SL-001.md#links)"),
    ("target with a title", D1, "found_in", '[SL-001](../slices/SL-001.md "x")'),
    ("target with no .md", D1, "found_in", "[SL-001](../slices/SL-001)"),
    ("target in angle brackets", D1, "found_in", "[SL-001](<../slices/SL-001.md>)"),
    ("target backslash", D1, "found_in", "[SL-001](..\\slices\\SL-001.md)"),
    ("target lower-case id", D1, "found_in", "[sl-001](../slices/sl-001.md)"),
    ("target over-encoded", D1, "found_in", "[SL-001](../slices/SL%252D001.md)"),
    ("two links", D1, "found_in", "[SL-001](../slices/SL-001.md) [SL-001](../slices/SL-001.md)"),
    ("text after the link", D1, "found_in", "[SL-001](../slices/SL-001.md) x"),
    ("image link", D1, "found_in", "![SL-001](../slices/SL-001.md)"),
    ("null to a link", D1, "fixed_by", "[WBS-001](../wbs_items/WBS-001.md)"),
    ("null to an empty link", D1, "fixed_by", "[]()"),
    ("null to a left-out form", D1, "fixed_by", "RPT-001 (left out)"),
    ("one-family column, other family", SL, "phase_id", "[MS-001](../milestones/MS-001.md)"),
    ("one-family column, wrong folder", SL, "phase_id", "[PH-1](../slices/PH-1.md)"),
    ("one-family column, left-out form", SL, "phase_id", "RPT-001 (left out)"),
    ("one-family column, emptied", SL, "phase_id", ""),
    ("one-family column, self", AC, "slice_id", "[SL-002](../slices/SL-002.md)"),
    ("waiver emptied", W, "applies_to", ""),
    ("waiver to other defect", W, "applies_to", "[DEF-002](../defects/DEF-002.md)"),
    ("waiver to left-out", W, "applies_to", "RPT-001 (left out)"),
    ("waiver wrong family folder", W, "applies_to", "[DEF-001](../risks/DEF-001.md)"),
    ("left-out: emptied", D2, "found_in", ""),
    ("left-out: other id", D2, "found_in", "RPT-002 (left out)"),
    ("left-out: as a link", D2, "found_in", "[RPT-001](../standup_reports/RPT-001.md)"),
    ("left-out: as a link into a family", D2, "found_in", "[RPT-001](../slices/RPT-001.md)"),
    ("left-out: plain id", D2, "found_in", "RPT-001"),
    ("left-out: two spaces", D2, "found_in", "RPT-001  (left out)"),
    ("left-out: capitals", D2, "found_in", "RPT-001 (Left out)"),
    ("left-out: no id", D2, "found_in", "(left out)"),
    ("left-out: id in lower case", D2, "found_in", "rpt-001 (left out)"),
    ("left-out: over-encoded name", D2, "found_in", "RPT%2D001 (left out)"),
    ("left-out: bad name", D2, "found_in", "RPT/001 (left out)"),
    ("left-out: bad percent", D2, "found_in", "RPT%ZZ (left out)"),
    ("left-out: percent of bad UTF-8", D2, "found_in", "RPT%FF (left out)"),
    ("journal subject wrong folder", "data/progress_entries/PE-002.md", "subject_id", "[SL-001](../phases/SL-001.md)"),
    ("journal subject left-out other", "data/progress_entries/PE-004.md", "subject_id", "RPT-009 (left out)"),
    ("journal subject emptied", "data/progress_entries/PE-004.md", "subject_id", ""),
]:
    cell("F", "ref %s: %s" % (p.split("/")[-1][:-3], lab), "full", p, col, v)
HA, HP = "data/acceptance_criteria/AC-001.md", "data/progress_entries/PE-001.md"
for lab, p, col, v in [
    ("single-encoded target", HA, "requirement_id", "[FR-9/x](../requirements/FR-9%2Fx.md)"),
    ("raw slash target", HA, "requirement_id", "[FR-9/x](../requirements/FR-9/x.md)"),
    ("lower-case hex", HA, "requirement_id", "[FR-9/x](../requirements/FR-9%252fx.md)"),
    ("file name as text", HA, "requirement_id", "[FR-9%2Fx](../requirements/FR-9%252Fx.md)"),
    ("other hostile entity", HA, "requirement_id", "[FR-10%7Cx](../requirements/FR-10%257Cx.md)"),
    ("other hostile entity, raw text", HA, "requirement_id", "[FR-10|x](../requirements/FR-10%257Cx.md)"),
    ("dot at the end not encoded", HP, "subject_id", "[FR-12.](../requirements/FR-12..md)"),
    ("dot at the end single-encoded", HP, "subject_id", "[FR-12.](../requirements/FR-12%2E.md)"),
    ("dot dropped", HP, "subject_id", "[FR-12](../requirements/FR-12.md)"),
    ("wrong family", HP, "subject_id", "[FR-12.](../risks/FR-12%252E.md)"),
    ("percent id with a space", HP, "subject_id", "[FR-11 a%](../requirements/FR-11%2520a%2525.md)"),
    ("left-out form of an entity", HP, "subject_id", "FR-12%2E (left out)"),
    ("left-out ghost", HP, "subject_id", "RPT-001 (left out)"),
    ("target of bad UTF-8", HP, "subject_id", "[x](../requirements/%25FF.md)"),
]:
    cell("F", "hostile ref %s: %s" % (p.split("/")[-1][:-3], lab), "hostile", p, col, v)

# ------------------------------------------------------------------ links block
LL = "- `implements` from SL-001 (`../slices/SL-001.md`)\n"
OUTL = "- `derives_from` to [DEC-001](../decisions/DEC-001.md)\n"
for lab, old, new in [
    ("line removed", LL, ""),
    ("line doubled", LL, LL + LL),
    ("line added", LL, LL + "- `relates_to` from DEC-001 (`../decisions/DEC-001.md`)\n"),
    ("lines swapped", OUTL + LL, LL + OUTL),
    ("relation changed", "`implements` from", "`tests` from"),
    ("source as a link", "from SL-001 (`../slices/SL-001.md`)", "from [SL-001](../slices/SL-001.md)"),
    ("outgoing link as text", "to [DEC-001](../decisions/DEC-001.md)", "to DEC-001 (`../decisions/DEC-001.md`)"),
    ("path of a source changed", "`../slices/SL-001.md`", "`../slices/SL-002.md`"),
    ("target of the link changed", "[DEC-001](../decisions/DEC-001.md)", "[DEC-001](../decisions/DEC-002.md)"),
    ("link text changed", "[DEC-001]", "[" + S + "]"),
    ("list bullet", LL, LL.replace("- ", "* ")),
    ("heading level", "## Links", "# Links"),
    ("heading removed", "## Links\n\n", ""),
    ("sentence added", "## Links\n", "## Links\n\n" + S + "\n"),
    ("trailing space on a line", LL, LL[:-1] + " \n"),
    ("No links. added", LL, LL + "\nNo links.\n"),
    ("block name", "tamheed:built name=links", "tamheed:built name=table"),
    ("block name unknown", "tamheed:built name=links", "tamheed:built name=" + S),
    ("end marker removed", "<!-- tamheed:end-built name=links -->\n", ""),
    ("end marker of another name", "end-built name=links", "end-built name=table"),
    ("opening marker removed", "<!-- tamheed:built name=links -->\n", ""),
]:
    sub("F", "links: " + lab, "full", F1, old, new)


def cut_links(t):
    i = t.index("<!-- tamheed:built name=links -->")
    j = t.index("<!-- tamheed:end-built name=links -->\n") + len("<!-- tamheed:end-built name=links -->\n")
    return t[:i], t[i:j], t[j:]


edit("F", "links: block absent", "full", F1, lambda t: cut_links(t)[0] + cut_links(t)[2].lstrip("\n"))
edit("F", "links: block absent, entity with no relation", "full", D2, lambda t: cut_links(t)[0])
edit("F", "links: block emptied", "full", F1, lambda t: cut_links(t)[0] + "<!-- tamheed:built name=links -->\n<!-- tamheed:end-built name=links -->\n" + cut_links(t)[2])
edit("F", "links: block doubled", "full", F1, lambda t: "".join((cut_links(t)[0], cut_links(t)[1], "\n", cut_links(t)[1], cut_links(t)[2])))
edit("F", "links: block after the value block", "full", F1, lambda t: cut_links(t)[0] + cut_links(t)[2].lstrip("\n") + "\n" + cut_links(t)[1])
edit("F", "links: block before the record", "full", F2, lambda t: t.split("\n", 1)[0] + "\n\n" + cut_links(t)[1] + cut_links(t)[0].split("\n", 1)[1])
edit("F", "links: block before the field table", "full", F1,
     lambda t: t.replace(cut_links(t)[1], "").replace("| custom field", cut_links(t)[1] + "\n| custom field"))
sub("F", "links: No links. removed", "full", D2, "No links.\n", "")
sub("F", "links: No links. no full stop", "full", D2, "No links.\n", "No links\n")
sub("F", "links: stale line where there is none", "full", D2, "No links.\n", "- `defects.found_in` from DEF-001 (`../defects/DEF-001.md`)\n")
sub("F", "links: a journal row listed", "full", SL, "- `wbs_items", "- `progress_entries.subject_id` from PE-002 (`../progress_entries/PE-002.md`)\n- `wbs_items")
sub("F", "links: standup edge listed", "full", F1, LL, "- `relates_to` from RPT-001 (`../standup_reports/RPT-001.md`)\n" + LL)
sub("F", "links hostile: encoded path to %252F", "hostile", H9, "`../requirements/FR-10%7Cx.md`", "`../requirements/FR-10%257Cx.md`")
sub("F", "links hostile: raw id for the file name", "hostile", H9, "from FR-10%7Cx", "from FR-10|x")
sub("F", "links hostile: self edge loses one side", "hostile", R + "FR-13%0Ax.md",
    "- `relates_to` from FR-13%0Ax (`../requirements/FR-13%0Ax.md`)\n", "")
sub("F", "links: built block in package.md", "full", "data/package.md", "\n**column: mvp", "\n<!-- tamheed:built name=links -->\n\nNo links.\n\n<!-- tamheed:end-built name=links -->\n\n**column: mvp")
sub("F", "links: built block in registry.md", "full", "data/registry.md", "\n<!-- tamheed:record table=entity_types -->\n\n| column | value |\n| --- | --- |\n| type_id | adr |",
    "\n<!-- tamheed:built name=links -->\n\nNo links.\n\n<!-- tamheed:end-built name=links -->\n\n<!-- tamheed:record table=entity_types -->\n\n| column | value |\n| --- | --- |\n| type_id | adr |")

# ------------------------------------------------------------------ family table
T = "data/requirements.md"
RN = "| [NFR-001]"


def table_rows(f):
    def g(t):
        ls = t.split("\n")
        i = [n for n, l in enumerate(ls) if l.startswith("| [")]
        return "\n".join(ls[:i[0]] + f(ls[i[0]:i[-1] + 1]) + ls[i[-1] + 1:])
    return g


edit("F", "table: row removed", "full", T, table_rows(lambda r: r[:-1]))
edit("F", "table: row doubled", "full", T, table_rows(lambda r: r + r[-1:]))
edit("F", "table: rows reordered", "full", T, table_rows(lambda r: r[::-1]))
sub("F", "table: header name", "full", T, "| kind |", "| sort |")
sub("F", "table: value cell", "full", T, "Triage each email", S)
sub("F", "table: null to empty text", "full", T, "| brief L1 | 1 |  |", '| brief L1 | 1 | "" |')
sub("F", "table: token not a link", "full", T, "[(long)](requirements/FR-001.md)", "(long)")
sub("F", "table: token link to another file", "full", T, "[(long)](requirements/FR-001.md)", "[(long)](requirements/FR-002.md)")
sub("F", "table: id link broken", "full", T, "[FR-001](requirements/FR-001.md) |", "[FR-001](requirements/FR-01.md) |")
sub("F", "table: declared field cell", "full", "data/risks.md", '"ops"', '"dev"')
sub("F", "table: declared field emptied", "full", "data/register_entries.md", '"mail archive"', "")
sub("F", "table: declared column renamed", "full", "data/register_entries.md", "| granted_by |", "| granted |")
sub("F", "table: left-out cell emptied", "full", "data/defects.md", "RPT-001 (left out)", "")
sub("F", "table: Not registered line added", "full", T, "| id | kind", "Not registered in this store.\n\n| id | kind")
sub("F", "table: heading changed", "full", T, "# requirements", "# Requirements")
sub("F", "table: heading of another family", "full", T, "# requirements", "# risks")
sub("F", "table: heading removed", "full", T, "# requirements\n\n", "")
edit("F", "table: heading doubled", "full", T, lambda t: "# requirements\n\n" + t)
edit("F", "table: a line after the block", "full", T, lambda t: t + "\n" + S + "\n")
sub("F", "table: a line before the block", "full", T, "# requirements\n", "# requirements\n\n" + S + "\n")
edit("F", "table: a stale second table outside the block", "full", T, lambda t: t + "\n" + t[t.index("| id |"):t.index("\n<!-- tamheed:end")])
edit("F", "table: block doubled", "full", T, lambda t: t + t.split("\n", 1)[1])
edit("F", "table: second block of name links", "full", T, lambda t: t + "\n<!-- tamheed:built name=links -->\n\nNo links.\n\n<!-- tamheed:end-built name=links -->\n")
edit("F", "table: second block of unknown name", "full", T, lambda t: t + "\n<!-- tamheed:built name=other -->\n\nx\n\n<!-- tamheed:end-built name=other -->\n")
edit("F", "table: a record in the family file", "full", T, lambda t: t + "\n<!-- tamheed:record table=requirements -->\n")
sub("F", "table: opening marker removed", "full", T, "<!-- tamheed:built name=table -->\n", "")
sub("F", "table: end marker removed", "full", T, "<!-- tamheed:end-built name=table -->\n", "")
edit("F", "table: markers removed, table kept", "full", T, lambda t: re.sub(r"<!-- tamheed:.*\n\n?", "", t))
sub("F", "table: block name", "full", T, "built name=table -->", "built name=links -->", 2)
edit("F", "table: file emptied", "full", T, lambda t: "")
edit("F", "table: heading only", "full", T, lambda t: "# requirements\n")
edit("F", "table: byte order mark", "full", T, lambda t: "\ufeff" + t)
sub("F", "table: control character", "full", T, "Triage each", "Triage\x01each")
edit("F", "table: not UTF-8", "full", T, lambda t: t.encode() + b"\xff\n")
edit("F", "table hostile: rows reordered (FR-9 before FR-10)", "hostile", T, table_rows(lambda r: [r[1], r[0]] + r[2:]))
edit("F", "table: empty family gains a row", "hostile", "data/risks.md", lambda t: t.replace("\n\n<!-- tamheed:end", "\n| [RISK-001](risks/RISK-001.md) |\n\n<!-- tamheed:end"))
sub("F", "behind: Not registered line removed", "behind", "data/registers.md", "Not registered in this store.\n\n", "")
sub("F", "behind: Not registered line changed", "behind", "data/registers.md", "Not registered in this store.", "Registered in this store.")
edit("F", "behind: registry gains the register family", "behind", "data/registry.md",
     lambda t: t + "\n<!-- tamheed:record table=entity_types -->\n\n| column | value |\n| --- | --- |\n| type_id | register |\n| label | Register |\n| id_prefix | REG- |\n| generation_class | Conditional |\n| custom_attributes |  |\n")

# ------------------------------------------------------------------ edges
E = "data/trace-edges.md"
E1 = "| [FR-001](requirements/FR-001.md) | [DEC-001](decisions/DEC-001.md) | derives_from |\n"
for lab, old, new in [
    ("row removed", E1, ""),
    ("row doubled", E1, E1 + E1),
    ("row added", E1, E1 + "| [FR-002](requirements/FR-002.md) | [DEC-001](decisions/DEC-001.md) | derives_from |\n"),
    ("relation changed", "derives_from", "implements"),
    ("relation unknown", "derives_from", S),
    ("relation letter case", "derives_from", "Derives_from"),
    ("relation emptied", "derives_from", ""),
    ("relation as empty text", "derives_from", '""'),
    ("relation as (long)", "derives_from", "(long)"),
    ("relation as code", "derives_from", "`derives_from`"),
    ("ends swapped", E1, "| [DEC-001](decisions/DEC-001.md) | [FR-001](requirements/FR-001.md) | derives_from |\n"),
    ("end to another entity", "[DEC-001](decisions/DEC-001.md)", "[OQ-001](open_questions/OQ-001.md)"),
    ("end to no file", "[DEC-001](decisions/DEC-001.md)", "[DEC-009](decisions/DEC-009.md)"),
    ("right id, wrong family folder", "[DEC-001](decisions/DEC-001.md)", "[DEC-001](requirements/DEC-001.md)"),
    ("right id, wrong family folder at from", "[FR-001](requirements/FR-001.md)", "[FR-001](risks/FR-001.md)"),
    ("right id, folder of no family", "[DEC-001](decisions/DEC-001.md)", "[DEC-001](x/DEC-001.md)"),
    ("right id, folder entity_types", "[DEC-001](decisions/DEC-001.md)", "[DEC-001](entity_types/DEC-001.md)"),
    ("right id, folder standup_reports", "[DEC-001](decisions/DEC-001.md)", "[DEC-001](standup_reports/DEC-001.md)"),
    ("link text differs", "[DEC-001]", "[DEC-002]"),
    ("target with ../", "(decisions/", "(../data/decisions/"),
    ("end as plain text", "[DEC-001](decisions/DEC-001.md)", "DEC-001"),
    ("end in left-out form", "[DEC-001](decisions/DEC-001.md)", "RPT-001 (left out)"),
    ("standup edge added", E1, E1 + "| RPT-001 (left out) | [FR-001](requirements/FR-001.md) | relates_to |\n"),
    ("standup edge added as a link", E1, E1 + "| [RPT-001](standup_reports/RPT-001.md) | [FR-001](requirements/FR-001.md) | relates_to |\n"),
    ("end emptied", "[DEC-001](decisions/DEC-001.md)", ""),
    ("header word", "| relation |", "| kind |"),
    ("header removed", "| from_id | to_id | relation |\n", ""),
    ("delimiter removed", "| --- | --- | --- |\n", ""),
    ("fourth cell", "derives_from |", "derives_from | x |"),
    ("heading", "# Trace edges", "# Edges"),
    ("an empty line inside the table", E1, E1 + "\n"),
]:
    sub("F", "edges: " + lab, "full", E, old, new)
edit("F", "edges: text after the table", "full", E, lambda t: t + "\n" + S + "\n")
edit("F", "edges: a second table", "full", E, lambda t: t + "\n| from_id | to_id | relation |\n| --- | --- | --- |\n")
edit("F", "edges: all rows removed", "full", E, lambda t: "\n".join(t.split("\n")[:4]) + "\n")
sub("F", "edges hostile: raw id as text", "hostile", E, "[FR-10%7Cx]", "[FR-10|x]")
sub("F", "edges hostile: self edge end changed", "hostile", E, "[FR-13%0Ax](requirements/FR-13%250Ax.md) | relates_to", "[FR-9/x](requirements/FR-9%252Fx.md) | relates_to")
sub("F", "edges hostile: single encoded", "hostile", E, "FR-10%257Cx.md", "FR-10%7Cx.md")
sub("F", "edges hostile: wrong family folder", "hostile", E, "(requirements/FR-9%252Fx.md)", "(tests/FR-9%252Fx.md)")

# ------------------------------------------------------------------ registry, omissions, package
G = "data/registry.md"
REC = "<!-- tamheed:record table=entity_types -->"


def recs(f, path):
    def g(t):
        m = "<!-- tamheed:record"
        parts = t.split(m)
        return m.join([parts[0].rstrip("\n") + "\n\n"] + [p.rstrip("\n") + "\n\n" for p in f(parts[1:])]).rstrip("\n") + "\n"
    return path, g


for lab, kind, f in [("record removed", "F", lambda r: r[1:]), ("record doubled", "F", lambda r: r[:1] + r),
                     ("last record removed", "F", lambda r: r[:-1]), ("all records removed", "F", lambda r: []),
                     ("records reversed", "L", lambda r: r[::-1])]:
    edit(kind, "registry: " + lab, "full", *recs(f, G))
sub("F", "registry: label changed", "full", G, "| label | Assumption |", "| label | Guess |")
sub("F", "registry: class changed", "full", G, "| generation_class | Conditional |", "| generation_class | Always |")
sub("F", "registry: declared fields changed", "full", G, '[{"name": "owner_team"}]', '[{"name": "team"}]')
sub("F", "registry: type_id emptied", "full", G, "| type_id | adr |", "|  type_id |  |")
sub("F", "registry: type_id unknown", "full", G, "| type_id | adr |", "| type_id | zzz |")
sub("F", "registry: standup-report record removed key", "full", G, "| type_id | standup-report |", "| type_id | standup-reports |")
edit("F", "registry: heading", "full", G, lambda t: t.replace("# Registry", "# registry"))
edit("F", "registry: record of omissions", "full", G, lambda t: t.replace(REC, "<!-- tamheed:record table=omissions -->", 1))
edit("F", "registry: text between records", "full", G, lambda t: t.replace("\n" + REC, "\n" + S + "\n\n" + REC, 2))
O = "data/omissions.md"
cell("F", "omissions: reason changed", "full", O, "reason", S)
cell("F", "omissions: type changed", "full", O, "entity_type", "risk")
cell("F", "omissions: type as a link", "full", O, "entity_type", "[standup-report](registry.md)")
edit("F", "omissions: record removed", "full", O, lambda t: "# Omissions\n")
edit("F", "omissions: record added", "full", O, lambda t: t + "\n<!-- tamheed:record table=omissions -->\n\n| column | value |\n| --- | --- |\n| entity_type | risk |\n| reason | x |\n")
sub("F", "omissions hostile: reason changed in json", "hostile", O, "a|b", "a|c")
P = "data/package.md"
for col, v in [("name", "full2"), ("title", S), ("profile", "standard"), ("mode", "stage:1"), ("iteration", "2"), ("package_version", "4.0.1"),
               ("entry_point", "PRT-002"), ("entry_point", "[PRT-001](prompts/PRT-001.md)"), ("go_no_go", "go"),
               ("created_at", "2026-12-24T06:00:00+00:00"), ("custom_attributes", '""')]:
    cell("F", "package: %s = %s" % (col, v[:12]), "full", P, col, v)
sub("F", "package: mvp_definition block", "full", P, "One inbox.", "Two inboxes.")
sub("F", "package: heading", "full", P, "# Package", "# package")
edit("F", "package: second record", "full", P, lambda t: t + t.split("\n", 2)[2])
edit("F", "package: second record of another name", "full", P, lambda t: t + "\n" + t.split("\n", 2)[2].replace("| name | full |", "| name | other |"))
edit("F", "package: record removed", "full", P, lambda t: "# Package\n")

# ------------------------------------------------------------------ record structure
sub("F", "record: column row removed", "full", F2, "| priority |  |\n", "")
sub("F", "record: last column row removed", "full", F2, "| last_referenced |  |\n", "")
sub("F", "record: first column row removed", "full", F2, "| id | FR-002 |\n", "")
sub("F", "record: column row added", "full", F2, "| priority |  |\n", "| priority |  |\n| urgency |  |\n")
sub("F", "record: column row added with text", "full", F2, "| last_referenced |  |\n", "| last_referenced |  |\n| extra | %s |\n" % S)
sub("F", "record: column name is text of a person", "full", F2, "| priority |", "| %s |" % S)
sub("F", "record: two column rows swapped", "full", F2, "| rationale |  |\n| priority |  |\n", "| priority |  |\n| rationale |  |\n")
sub("F", "record: column row doubled", "full", F2, "| priority |  |\n", "| priority |  |\n| priority |  |\n")
sub("F", "record: column name in capitals", "full", F2, "| priority |", "| Priority |")
sub("F", "record: header words", "full", F2, "| column | value |", "| col | value |")
sub("F", "record: delimiter removed", "full", F2, "| --- | --- |\n", "")
sub("F", "record: delimiter with 3 cells", "full", F2, "| --- | --- |", "| --- | --- | --- |")
sub("F", "record: delimiter is not one", "full", F2, "| --- | --- |", "| === | --- |")
sub("F", "record: delimiter doubled", "full", F2, "| --- | --- |\n", "| --- | --- |\n| --- | --- |\n")
sub("F", "record: marker of another table", "full", F2, "record table=requirements", "record table=risks")
sub("F", "record: marker of unknown table", "full", F2, "record table=requirements", "record table=" + S)
sub("F", "record: marker removed", "full", F2, "<!-- tamheed:record table=requirements -->\n", "")
sub("F", "record: marker spacing", "full", F2, "<!-- tamheed:record table=", "<!--tamheed:record table=")
sub("F", "record: empty line inside the table", "full", F2, "| priority |  |\n", "| priority |  |\n\n")
sub("F", "record: row with no last pipe", "full", F2, "| title | Draft a reply |", "| title | Draft a reply")
sub("F", "record: row with one cell", "full", F2, "| priority |  |", "| priority |")
sub("F", "record: line of spaces between parts", "full", F2, "\n\n<!-- tamheed:built", "\n  \n<!-- tamheed:built")
edit("F", "record: text after the last part", "full", F2, lambda t: t + "\n" + S + "\n")
sub("F", "record: comment between parts", "full", F2, "\n\n<!-- tamheed:built", "\n\n<!-- note -->\n\n<!-- tamheed:built")
sub("F", "record: heading of another id", "full", F2, "# FR-002", "# FR-003")
sub("F", "record: heading with a title", "full", F2, "# FR-002", "# FR-002 Draft a reply")
sub("F", "record: heading level", "full", F2, "# FR-002", "## FR-002")
sub("F", "record: heading removed", "full", F2, "# FR-002\n\n", "")
edit("F", "record: empty line before the heading", "full", F2, lambda t: "\n" + t)
edit("F", "record: front matter before the heading", "full", F2, lambda t: "---\ntags: x\n---\n" + t)
cell("F", "record: id cell of another entity", "full", F2, "id", "FR-003")
cell("F", "record: id cell emptied", "full", F2, "id", "")
cell("F", "record: id cell as a link", "full", F2, "id", "[FR-002](../requirements/FR-002.md)")
sub("F", "hostile: heading is the raw id", "hostile", H9, "# FR-9%2Fx", "# FR-9/x")
sub("F", "hostile: id cell is the file name", "hostile", H9, "| id | FR-9/x |", "| id | FR-9%2Fx |")
sub("F", "hostile: id block changed", "hostile", H10, "-->\nFR-10|x\n", "-->\nFR-10|y\n")
sub("F", "hostile: id with newline loses it", "hostile", R + "FR-13%0Ax.md", "-->\nFR-13\nx\n", "-->\nFR-13 x\n")
edit("F", "record: two records in one entity file", "full", F2, lambda t: t + "\n" + t.split("\n", 2)[2])
edit("F", "file: byte order mark", "full", F2, lambda t: "\ufeff" + t)
edit("F", "file: UTF-16", "full", F2, lambda t: t.encode("utf-16"))
edit("F", "file: a byte that is not UTF-8", "full", F2, lambda t: t.encode().replace(b"Draft a", b"Draft \xff a"))
edit("F", "file: encoded surrogate", "full", F2, lambda t: t.encode().replace(b"Draft a", b"Draft \xed\xa0\x80 a"))
edit("F", "file: emptied", "full", F2, lambda t: "")
edit("F", "file: cut in the middle", "full", F1, lambda t: t[:400])
edit("F", "file: NUL bytes only", "full", F2, lambda t: b"\0" * 600)
edit("F", "file: package.md byte order mark", "full", P, lambda t: "\ufeff" + t)
edit("F", "file: trace-edges byte order mark", "full", E, lambda t: "\ufeff" + t)
edit("F", "file: contents of another entity", "full", F2, lambda t: rd(HERE / "full" / "out", F1))
edit("F", "file: merge conflict markers", "full", F2,
     lambda t: t.replace("| title | Draft a reply |\n", "<<<<<<< HEAD\n| title | Draft a reply |\n=======\n| title | %s |\n>>>>>>> x\n" % S))

# ------------------------------------------------------------------ files


def files(kind, label, store, fn):
    add(kind, label, store, fn)


def dele(p):
    def fn(out):
        q = out / p
        shutil.rmtree(q) if q.is_dir() else q.unlink()
        return p
    return fn


def new(p, text=None, src=None, repl=()):
    def fn(out):
        t = rd(out, src) if src else (text if text is not None else S + "\n")
        for a, b in repl:
            assert a in t
            t = t.replace(a, b)
        wr(out, p, t)
        return p
    return fn


def ren(a, b):
    def fn(out):
        tmp = out / (a + ".tmpname")
        (out / a).rename(tmp)
        (out / b).parent.mkdir(parents=True, exist_ok=True)
        tmp.rename(out / b)
        assert pathlib.Path(b).name in os.listdir((out / b).parent)
        return [a, b]
    return fn


for p in [F2, F1, D2, "data/progress_entries/PE-001.md", "data/requirements", T, "data/tests.md", G, O, P, E, "data",
          "reference/schema.sql", "reference/manifest.json", ".gitattributes"]:
    files("F", "deleted: " + p, "full", dele(p))
files("F", "deleted: hostile FR-12.", "hostile", dele(R + "FR-12%2E.md"))
files("F", "deleted: empty family table", "hostile", dele("data/risks.md"))
files("C", "deleted: reference/rules.json", "full", dele("reference/rules.json"))
files("C", "deleted: reference/", "full", dele("reference"))
N = R + "FR-003.md"
files("F", "added: a full new entity", "full", new(N, src=F2, repl=[("FR-002", "FR-003")]))
files("F", "added: copy of an entity under another name", "full", new(N, src=F2))
files("F", "added: entity in the folder of a family with no row", "hostile",
      new("data/risks/RISK-001.md", text="# RISK-001\n"))
files("F", "added: standup_reports/RPT-001.md", "full", new("data/standup_reports/RPT-001.md", "# RPT-001\n"))
files("F", "added: data/standup_reports.md", "full", new("data/standup_reports.md", "# standup_reports\n"))
for p in ["data/notes.md", "data/notes.txt", R + "notes.txt", R + "sub/FR-003.md", R + "FR-001.md.bak", R + "FR-001", "data/other/x.md",
          "reference/extra.json", "reference/sub/x.json", "stray.txt", "stray.md", "data/entity_types.md", "data/trace_edges.md",
          "data/packages/full.md", "data/registry/x.md", "data/omissions/risk.md", "data/requirements/readme.MD", "data/requirements/a b.md",
          "data/requirements/%zz.md", "data/requirements/%FF.md", "data/requirements/FR-0%2D9.md", "data/requirements/x%2f.md",
          "Reference2/rules.json", "other/data/requirements/FR-001.md"]:
    files("F", "added file: " + p, "full", new(p))
for p in [".hidden", "data/.hidden.md", R + ".hidden.md", ".obsidian/app.json", "data/.trash/FR-002.md", R + ".trash/FR-009.md", "reference/.x/y.json",
          "index.md", "guide/format.md", "guide/extra.md"]:
    files("U", "added file: " + p, "full", new(p))
files("U", "added: an empty folder data/new", "full", lambda out: ((out / "data/new").mkdir(), "data/new")[1])
files("U", "added: an empty folder at the root", "full", lambda out: ((out / "new").mkdir(), "new")[1])
files("F", "renamed: letter case of an entity", "full", ren(F2, R + "fr-002.md"))
files("F", "renamed: extension .MD", "full", ren(F2, R + "FR-002.MD"))
files("F", "renamed: other id", "full", ren(F2, N))
files("F", "moved: to another family", "full", ren(F2, "data/risks/FR-002.md"))
files("F", "moved: up to data/", "full", ren(F2, "data/FR-002.md"))
files("F", "renamed: family folder letter case", "full", ren("data/requirements", "data/Requirements"))
files("F", "renamed: family table letter case", "full", ren(T, "data/Requirements.md"))
files("F", "renamed: data letter case", "full", ren("data", "Data"))
files("F", "renamed: package.md letter case", "full", ren(P, "data/Package.md"))
files("F", "renamed: trace-edges letter case", "full", ren(E, "data/Trace-edges.md"))
files("F", "renamed: schema.sql letter case", "full", ren("reference/schema.sql", "reference/Schema.sql"))
files("F", "renamed: manifest letter case", "full", ren("reference/manifest.json", "reference/Manifest.json"))
files("F", "renamed: rules.json letter case", "full", ren("reference/rules.json", "reference/Rules.json"))
files("F", "renamed: reference letter case", "full", ren("reference", "Reference"))
files("F", "renamed: .gitattributes letter case", "full", ren(".gitattributes", ".GitAttributes"))
files("F", "renamed hostile: lower-case hex", "hostile", ren(H9, R + "FR-9%2fx.md"))
files("F", "renamed hostile: end dot not encoded", "hostile", ren(R + "FR-12%2E.md", R + "FR-12..md"))
files("F", "renamed hostile: over-encoded", "hostile", ren(H9, R + "FR%2D9%2Fx.md"))
files("F", "renamed hostile: space not encoded", "hostile", ren(R + "FR-11%20a%25.md", R + "FR-11 a%25.md"))


def swapfiles(a, b):
    def fn(out):
        x, y = rd(out, a), rd(out, b)
        wr(out, a, y), wr(out, b, x)
        return [a, b]
    return fn


files("F", "swapped: contents of two entities", "full", swapfiles(F1, F2))
files("F", "swapped: two family tables", "full", swapfiles(T, "data/risks.md"))


def todir(p):
    def fn(out):
        shutil.rmtree(out / p) if (out / p).is_dir() else (out / p).unlink()
        (out / p).mkdir()
        return p
    return fn


def tofile(p):
    def fn(out):
        shutil.rmtree(out / p)
        wr(out, p, "x\n")
        return p
    return fn


for p in [F2, T, P, E, "reference/schema.sql", "reference/manifest.json", ".gitattributes"]:
    files("F", "file is a folder: " + p, "full", todir(p))
files("C", "file is a folder: reference/rules.json", "full", todir("reference/rules.json"))
files("F", "folder is a file: data/requirements", "full", tofile("data/requirements"))
files("F", "folder is a file: data", "full", tofile("data"))
files("F", "added: a folder named like an entity", "full", lambda out: ((out / N).mkdir(), N)[1])

# ------------------------------------------------------------------ reference files
Q, M, J, A = "reference/schema.sql", "reference/manifest.json", "reference/rules.json", ".gitattributes"
edit("F", "schema: a word", "full", Q, lambda t: t.replace("CREATE TABLE", "create table", 1))
edit("F", "schema: a comment line added", "full", Q, lambda t: "-- x\n" + t)
edit("F", "schema: trailing space", "full", Q, lambda t: t.replace("\n", " \n", 1))
edit("F", "schema: no final newline", "full", Q, lambda t: t.rstrip("\n"))
edit("F", "schema: second final newline", "full", Q, lambda t: t + "\n")
edit("F", "schema: byte order mark", "full", Q, lambda t: "\ufeff" + t)
edit("F", "schema: not UTF-8", "full", Q, lambda t: t.encode() + b"\xff\n")
edit("F", "schema: emptied", "full", Q, lambda t: "")


def js(kind, label, path, f, **dump):
    def g(t):
        d = json.loads(t)
        r = f(d)
        d = d if r is None else r
        return json.dumps(d, **{**dict(ensure_ascii=False, indent=2, sort_keys=True), **dump}) + "\n"
    edit(kind, label, "full", path, g)


js("F", "manifest: a count", M, lambda d: d["counts"].__setitem__("requirements", 4))
js("F", "manifest: a count as text", M, lambda d: d["counts"].__setitem__("requirements", "3"))
js("F", "manifest: a count as 3.0", M, lambda d: d["counts"].__setitem__("requirements", 3.0))
js("F", "manifest: a count as true", M, lambda d: d["counts"].__setitem__("tests", True))
js("F", "manifest: a count removed", M, lambda d: d["counts"].pop("requirements") and None)
js("F", "manifest: a left_out item removed", M, lambda d: d["left_out"].pop() and None)
js("F", "manifest: left_out reordered", M, lambda d: d["left_out"].reverse())
js("F", "manifest: left_out id", M, lambda d: d["left_out"][0].__setitem__("key", "RPT-002"))
js("F", "manifest: left_out reason", M, lambda d: d["left_out"][0].__setitem__("reason", S))
js("F", "manifest: package", M, lambda d: d.__setitem__("package", S))
js("F", "manifest: engine version", M, lambda d: d["versions"].__setitem__("engine", "6.8.0"))
js("F", "manifest: tool version", M, lambda d: d["versions"].__setitem__("tool", "2"))
js("F", "manifest: tool version as int", M, lambda d: d["versions"].__setitem__("tool", 1))
js("F", "manifest: extra key", M, lambda d: d.__setitem__("time", "now"))
js("F", "manifest: other indent", M, lambda d: None, indent=4)
edit("F", "manifest: not JSON", "full", M, lambda t: S)
edit("F", "manifest: no final newline", "full", M, lambda t: t.rstrip("\n"))
edit("F", "manifest: duplicate key", "full", M, lambda t: t.replace('"package": "full",', '"package": "x",\n  "package": "full",'))
js("F", "rules: extra top key", J, lambda d: d.__setitem__("x", 1))
js("F", "rules: id_patterns changed", J, lambda d: d["id_patterns"].pop("risks") and None)
js("F", "rules: allowed value added", J, lambda d: d["allowed_values"]["risks"]["impact"].append("x"))
js("F", "rules: event type removed", J, lambda d: d["event_types"].pop() and None)
js("F", "rules: a plain word removed", J, lambda d: d.__setitem__("plain_words", {}))
js("F", "rules: column type changed", J, lambda d: [c for c in d["columns"]["requirements"] if c["name"] == "mvp"][0].__setitem__("type", "TEXT"))
js("F", "rules: column removed", J, lambda d: d["columns"]["requirements"].pop() and None)
js("F", "rules: column notnull changed", J, lambda d: d["columns"]["requirements"][1].__setitem__("notnull", 9))
js("F", "rules: a table removed from columns", J, lambda d: d["columns"].pop("risks") and None)
js("F", "rules: a table added to columns", J, lambda d: d["columns"].__setitem__("zzz", d["columns"]["risks"]))
js("F", "rules: a table with a bad name", J, lambda d: d["columns"].__setitem__("../x", d["columns"]["risks"]))
js("F", "rules: a family removed", J, lambda d: d["families"].pop() and None)
js("F", "rules: families reordered", J, lambda d: d["families"].reverse())
js("F", "rules: a reference removed", J, lambda d: d["references"].pop() and None)
js("F", "rules: a reference target changed", J, lambda d: [r for r in d["references"] if r["column"] == "phase_id"][0].__setitem__("target", "entity_index"))
js("F", "rules: in_links flipped", J, lambda d: d["references"][0].__setitem__("in_links", False))
js("F", "rules: in_links flipped to true on the journal", J, lambda d: [r for r in d["references"] if r["table"] == "progress_entries"][0].__setitem__("in_links", True))
js("C", "rules: engine version", J, lambda d: d["versions"].__setitem__("engine", "6.8.0"))
js("C", "rules: schema version", J, lambda d: d["versions"].__setitem__("schema", 11))
js("C", "rules: tool version", J, lambda d: d["versions"].__setitem__("tool", "2"))
js("U", "rules: schema version as text", J, lambda d: d["versions"].__setitem__("schema", "12"))
js("U", "rules: versions removed", J, lambda d: d.pop("versions") and None)
js("U", "rules: versions a list", J, lambda d: d.__setitem__("versions", [1]))
js("C", "rules: columns key removed", J, lambda d: d.pop("columns") and None)
js("C", "rules: families key removed", J, lambda d: d.pop("families") and None)
js("C", "rules: references key removed", J, lambda d: d.pop("references") and None)
js("F", "rules: a list at the top", J, lambda d: [d])
js("F", "rules: null at the top", J, lambda d: 0)
js("F", "rules: columns a list", J, lambda d: d.__setitem__("columns", []))
js("F", "rules: columns null", J, lambda d: d.__setitem__("columns", None))
js("F", "rules: a table of columns null", J, lambda d: d["columns"].__setitem__("risks", None))
js("F", "rules: a column with no name", J, lambda d: d["columns"]["risks"][0].pop("name") and None)
js("F", "rules: a column with no type", J, lambda d: d["columns"]["risks"][0].pop("type") and None)
js("F", "rules: a column with no pk", J, lambda d: d["columns"]["risks"][0].pop("pk") and None)
js("F", "rules: a column that is text", J, lambda d: d["columns"]["risks"].__setitem__(0, "id"))
js("F", "rules: a column name a list", J, lambda d: d["columns"]["risks"][0].__setitem__("name", ["id"]))
js("F", "rules: a column name a number", J, lambda d: d["columns"]["risks"][0].__setitem__("name", 5))
js("F", "rules: a column type unknown", J, lambda d: d["columns"]["risks"][0].__setitem__("type", "BLOB"))
js("F", "rules: families null", J, lambda d: d.__setitem__("families", None))
js("F", "rules: a family with no table", J, lambda d: d["families"][0].pop("table") and None)
js("F", "rules: a family table a list", J, lambda d: d["families"][0].__setitem__("table", []))
js("F", "rules: a family of a table with no columns", J, lambda d: d["families"][0].__setitem__("table", "zzz"))
js("F", "rules: references a number", J, lambda d: d.__setitem__("references", 5))
js("F", "rules: a reference with no target", J, lambda d: d["references"][0].pop("target") and None)
js("F", "rules: a reference column a dict", J, lambda d: d["references"][0].__setitem__("column", {}))
js("F", "rules: other indent", J, lambda d: None, indent=1)
js("F", "rules: ASCII escapes", J, lambda d: d.__setitem__("x", "\u0646"), ensure_ascii=True)
edit("F", "rules: not JSON", "full", J, lambda t: t.replace("{", "{{", 1))
edit("F", "rules: emptied", "full", J, lambda t: "")
edit("F", "rules: byte order mark", "full", J, lambda t: "\ufeff" + t)
edit("F", "rules: not UTF-8", "full", J, lambda t: t.encode() + b"\xff\n")
edit("F", "rules: no final newline", "full", J, lambda t: t.rstrip("\n"))
edit("F", "rules: 200000 nested brackets", "full", J, lambda t: "[" * 200000 + "]" * 200000)
edit("F", "rules: a 5000 digit number", "full", J, lambda t: t.replace("{", '{"n": ' + "1" * 5000 + ",", 1))
edit("F", "rules: duplicate key columns", "full", J, lambda t: t.replace("{", '{\n  "columns": {},', 1))
edit("F", "gitattributes: other text", "full", A, lambda t: "* text=auto\n")
edit("F", "gitattributes: a line added", "full", A, lambda t: t + "*.md -text\n")
edit("F", "gitattributes: no final newline", "full", A, lambda t: t.rstrip("\n"))
edit("F", "gitattributes: byte order mark", "full", A, lambda t: "\ufeff" + t)

# ------------------------------------------------------------------ data files, final newline (validate compares rows, not bytes)
for p in [F1, F2, T, P, G, E, O]:
    edit("U", "no final newline: " + p, "full", p, lambda t: t.rstrip("\n"))
sub("U", "table block: padding", "full", T, "| Triage each email |", "|   Triage each email   |")
sub("U", "table block: delimiter row", "full", T, "| --- | ---", "| :-- | ---")
sub("U", "table block: more empty lines", "full", T, "\n\n| id |", "\n\n\n| id |")
sub("U", "links block: more empty lines", "full", F1, "## Links\n", "## Links\n\n")
sub("U", "links block: no empty line after the marker", "full", F1, "name=links -->\n\n## Links", "name=links -->\n## Links")
sub("U", "delimiter row with no outer pipes", "full", F2, "| --- | --- |", "--- | ---")
sub("U", "trailing space after a row", "full", F2, "| priority |  |\n", "| priority |  | \n")

# ------------------------------------------------------------------ legal
sub("L", "legal: padding of a cell", "full", F2, "| title | Draft a reply |", "|    title |Draft a reply      |")
sub("L", "legal: padding of a null cell", "full", F2, "| priority |  |", "| priority |          |")
sub("L", "legal: null cell with no space", "full", F2, "| priority |  |", "|priority||")
sub("L", "legal: padding of the header", "full", F2, "| column | value |", "|  column  |value|")
sub("L", "legal: padding of an integer", "full", F2, "| mvp | 0 |", "| mvp |     0 |")
sub("L", "legal: padding of a token", "full", F1, "| statement | (long) |", "| statement |   (long)   |")
sub("L", "legal: padding of a link", "full", D1, "| found_in | [", "| found_in |     [")
sub("L", "legal: padding of a left-out cell", "full", D2, "RPT-001 (left out) |", "RPT-001 (left out)    |")
sub("L", "legal: padding of a field", "full", F1, "| weight | 3 |", "|  weight  |  3  |")
sub("L", "legal: padding of an edge", "full", E, "| derives_from |", "|    derives_from    |")
sub("L", "legal: delimiter with colons", "full", F2, "| --- | --- |", "| :--- | :---: |")
sub("L", "legal: delimiter long", "full", F2, "| --- | --- |", "|----------------------|:----|")
sub("L", "legal: delimiter one dash", "full", F2, "| --- | --- |", "| - | - |")
sub("L", "legal: delimiter of the field table", "full", F1, "| --- | --- |\n| owner", "| ---: | --- |\n| owner")
sub("L", "legal: delimiter of the edges", "full", E, "| --- | --- | --- |", "|---|:-:|--:|")
for p, s in [(F1, "full"), (P, "full"), (G, "full"), (E, "full"), (O, "hostile"), (R + "FR-024.md", "hostile"), (R + "FR-027.md", "hostile"),
             (R + "FR-039.md", "hostile"), (T, "full"), (Q, "full"), (M, "full"), (J, "full"), (A, "full"), ("data/progress_entries/PE-001.md", "hostile")]:
    edit("L", "legal: CRLF in " + p, s, p, lambda t: t.replace("\n", "\r\n"))
sub("L", "legal: one CR inside a cell", "full", F2, "Draft a", "Dra\rft a")
sub("L", "legal: one CR inside a marked value", "full", F1, "The system", "The\r system")
sub("L", "legal: CR inside a marker", "full", F2, "tamheed:record", "tamheed:\rrecord")


def allcr(out):
    for q in out.rglob("*"):
        if q.is_file():
            q.write_bytes(q.read_bytes().replace(b"\n", b"\r\n"))
    return "data"


files("L", "legal: CRLF in every file (full)", "full", allcr)
files("L", "legal: CRLF in every file (hostile)", "hostile", allcr)


def outside(t, f):
    """Apply f to each empty line that is outside every value block and built block."""
    res, inside, fence, name = [], False, None, None
    for ln in t.split("\n")[:-1]:
        m = re.match(r"<!-- tamheed:(value|built) (.*) -->$", ln)
        if not inside and m:
            inside, name = True, ln.replace("tamheed:value", "tamheed:end").replace("tamheed:built", "tamheed:end-built")
            fence = None
        elif inside:
            fm = re.match(r"(`{3,})(text|json)$", ln)
            if fence is None and fm and res[-1].startswith("<!-- tamheed:value"):
                fence = fm.group(1)
            elif fence and ln == fence:
                fence = None
            elif not fence and ln == name:
                inside = False
        if ln == "" and not inside:
            res.extend(f)
        else:
            res.append(ln)
    return "\n".join(res) + "\n"


for p, s in [(F1, "full"), (F2, "full"), (P, "full"), (G, "full"), (E, "full"), (O, "hostile"), (T, "full"), (R + "FR-024.md", "hostile"),
             (R + "FR-027.md", "hostile"), (R + "FR-039.md", "hostile"), (H10, "hostile")]:
    edit("L", "legal: three empty lines for each one in " + p, s, p, lambda t: outside(t, ["", "", ""]))
    if p != T:
        edit("L", "legal: no empty line between parts in " + p, s, p, lambda t: outside(t, []))
edit("L", "legal: empty lines at the end of an entity file", "full", F2, lambda t: t + "\n\n")
edit("L", "legal: empty lines at the end of the edges", "full", E, lambda t: t + "\n\n")
edit("L", "legal: edges reversed", "full", E, lambda t: "\n".join(t.split("\n")[:4] + t.split("\n")[4:-1][::-1]) + "\n")
edit("L", "legal: edges reversed (hostile)", "hostile", E, lambda t: "\n".join(t.split("\n")[:4] + t.split("\n")[4:-1][::-1]) + "\n")


# ================================================================== run
def values(snapshot):
    """Texts of rows that no finding may hold: the ids, table names and column names are out."""
    ids, vals = set(), set()
    for table, rows in snapshot.tables.items():
        for r in rows:
            first = True
            for c, v in r.items():
                if first or c in ("from_id", "to_id"):
                    ids.add(v)
                first = False
                if isinstance(v, str):
                    vals.update(x.strip() for x in [v, *v.split("\n")] if len(x.strip()) >= 8)
    names = set(snapshot.tables) | {c for rows in snapshot.tables.values() for r in rows for c in r}
    return {v for v in vals if v not in ids and v not in names and v not in ("entity_types",)}


def main():
    work = HERE / "work"
    clean, snaps, vals = {}, {}, {}
    for name in ("full", "hostile", "behind"):
        if not (HERE / name / "out").exists():
            (HERE / name).mkdir(exist_ok=True)
            export.export_data(fixtures.ALL[name](HERE / name), HERE / name / "out")
        clean[name] = HERE / name / "out"
        snaps[name] = export.read_store(HERE / name / name)
        vals[name] = values(snaps[name])
        r = validate.validate_snapshot(clean[name], snaps[name])
        assert r.code == 0, name
    results = []
    labels = collections.Counter(c[1] for c in CASES)
    assert max(labels.values()) == 1, [k for k, v in labels.items() if v > 1]
    for n, (kind, label, store, fn) in enumerate(CASES):
        out = work / "o"
        if out.exists():
            shutil.rmtree(out)
        shutil.copytree(clean[store], out)
        if n % 40 == 0:
            assert validate.validate_snapshot(out, snaps[store]).code == 0
        try:
            paths = fn(out)
        except Exception as e:
            print("BROKEN CASE", ascii(label), type(e).__name__, ascii(str(e))[:150])
            continue
        paths = [paths] if isinstance(paths, str) else list(paths)
        res = {"kind": kind, "label": label, "store": store, "paths": paths}
        try:
            r = validate.validate_snapshot(out, snaps[store])
            res["code"], res["findings"] = r.code, list(r.findings)
        except BaseException as e:
            res["code"], res["findings"] = "CRASH", [type(e).__name__ + " " + ascii(str(e))[:100], traceback.format_exc()[-600:]]
        text = "\n".join(res["findings"])
        res["leak"] = [v for v in [S, *vals[store]] if v in text]
        res["ascii"] = all(re.fullmatch(r"[ -~]*", f) for f in res["findings"]) if res["code"] != "CRASH" else True
        res["named"] = any(p in text for p in paths)
        results.append(res)
    shutil.rmtree(work / "o")
    (HERE / "results.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    want = {"F": 1, "L": 0, "C": 2}
    print("runs", collections.Counter(r["kind"] for r in results))
    print("codes", collections.Counter((r["kind"], r["code"]) for r in results))
    for r in results:
        flags = []
        if r["kind"] in want and r["code"] != want[r["kind"]]:
            flags.append("WANT %s GOT %s" % (want[r["kind"]], r["code"]))
        if r["kind"] == "U":
            flags.append("UNCLEAR GOT %s" % r["code"])
        if r["leak"]:
            flags.append("LEAK %d" % len(r["leak"]))
        if not r["ascii"]:
            flags.append("NOT ASCII")
        if r["code"] == 1 and not r["named"]:
            flags.append("FILE NOT NAMED")
        if flags:
            print(" ; ".join(flags), "|", r["store"], "|", ascii(r["label"]), "|", len(r["findings"]), "|",
                  ascii(r["findings"][0])[:170] if r["findings"] and not r["leak"] else "")


if __name__ == "__main__":
    main()
