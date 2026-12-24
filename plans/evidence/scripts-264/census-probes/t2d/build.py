"""Build tamheed_md/census/readiness_b.json and the lint file."""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), "C:/Users/ahammo/Repos/tamheed"]
import tamheed_md  # noqa: E402
tamheed_md.use_engine()
import tamheed_server as srv  # noqa: E402
import store  # noqa: E402
from setups import EXAMPLES  # noqa: E402

OUT = Path("C:/Users/ahammo/Repos/tamheed/tamheed_md/census/readiness_b.json")
_P = srv._prose_id_pattern(store.connect()).pattern
_ALT = _P[_P.index(")(") + 2:_P.index(")(\\d+)")]       # the engine sorts a set by length: fix one order
PATTERN = _P.replace(_ALT, "|".join(sorted(_ALT.split("|"))))

TODAY = ("The date of today in UTC, as `YYYY-MM-DD`. The engine reads its clock. A builder supplies the date. Only the"
         " expiry of a waiver uses it.")
NO_READY = "An advisory rule never changes `ready`, and it never stops the close of a phase or a slice."
LIVE = ("A row is retired when its `lifecycle_status` is `Superseded` or `Obsolete`. An empty `lifecycle_status`, and"
        " a table with no such column, count as live.")
LEFT = ("`reference/manifest.json` lists each reference to a standup report under `left_out`, and the export leaves"
        " that cell empty.")


def waiver(rule, labels=False, scoped=False):
    """The sentences on a waiver, the same for each rule."""
    match = ("The items of this rule are texts, not ids. So a waiver with a value in `applies_to` never matches, and"
             " only a waiver for the whole rule works." if labels else
             "With an id in `applies_to`, it waives the failure of that id only.")
    more = (" The rule name has no scope in it. So one waiver counts in each scope that has a rule of this name."
            if scoped else "")
    return ("`waived`: a row of `data/waivers/` counts when its `rule` is exactly `" + rule + "` and it is not expired."
            " It is expired when the first 10 characters of `expires` are before today, compared as text."
            " A waiver that ends today still counts. An expired waiver changes nothing, and the report names it"
            " under `expired_waivers`. With an empty `applies_to`, the waiver waives each failure of the rule. " + match
            + " A waived item moves from `entities` to `waived`, with the id of its waiver."
              " The status is `waived` when no item is left. It stays `fail` when one item is left."
              " A waiver never changes a `pass` or an `indeterminate`."
              " An empty `applies_to` that the manifest lists under `left_out` named a standup report. That waiver"
              " waives nothing in this rule." + more)


def empty(table, family, whole=True):
    """The two results of a rule over a table with no row."""
    return [
        f"`indeterminate`: `data/{table}/` holds no row at all, and `data/omissions.md` has no record for `{family}`."
        " The rule then measured nothing. The report adds `discriminating: false`.",
        f"`pass` with `omitted`: `data/{table}/` holds no row, and `data/omissions.md` has a record for `{family}`."
        " The empty family is then deliberate. The report repeats the family and its reason."]


def absent(what):
    return f"Not applicable: the report leaves the rule out when {what}."


SETTLED_FOUR = "`Implemented`, `Superseded`, `Obsolete`, `Rejected`"
ORDER = "in the order of the id as text"


def blocking(kind, rule):
    """What `ready` and the close do for a blocking rule of one scope."""
    names = ("`acs-met`, `slices-closed`, `wbs-done` and `defects-closed`" if kind == "phase" else
             "`acs-met`, `wbs-done` and `defects-closed`")
    return [
        f"The effect on `ready`: the {kind} is ready when each blocking rule is `pass` or `waived`. The blocking rules"
        f" of this scope are {names}. One `fail` or one `indeterminate` makes `ready` false. The list"
        " `indeterminate` of the report names each blocking rule that measured nothing.",
        f"The effect on the close: the engine runs the blocking rules before it changes the {kind} to `Implemented`."
        f" It refuses the change on a `fail`. With `force: true`, on the word of the operator, it accepts a `fail` and"
        f" writes a journal row. When `{rule}` is `indeterminate` and no rule fails, it accepts the change with no"
        " `force` and no journal row. So `ready: false` and a close that passes can stand together. In an exported folder nothing"
        " refuses the close. A builder who wants a close to mean ready stops on both results."]


FOUND = ("A defect is in {scope}. A defect whose `found_in` names a criterion, a work item or another row is not in the"
         " scope, and the report does not say so.")
PHASE_FOUND = "the phase when `found_in` is the id of the phase, or the id of a slice whose `phase_id` is the phase"
DIFF = {
    ("acs-met", "phase"): "The slice rule of this name reads one slice, and this rule reads each slice of the phase. The"
                          " package rule reads every active criterion, one with an empty `slice_id` included.",
    ("acs-met", "slice"): "The phase rule of this name reads each slice of the phase, and this rule reads one slice. The"
                          " package rule reads every active criterion, one with an empty `slice_id` included.",
    ("wbs-done", "phase"): "The slice rule of this name leaves out a work item that names only the phase. This rule reads"
                           " it. The package scope has no rule of this name.",
    ("wbs-done", "slice"): "The phase rule of this name also reads a work item that names only the phase. The package scope has"
                           " no rule of this name.",
    ("defects", "phase"): "The slice rule of this name reads only the defects of one slice. A defect whose `found_in` is the"
                          " phase is in the phase, and in none of its slices. The package rule reads every defect, and it"
                          " does not read `found_in`.",
    ("defects", "slice"): "The phase rule of this name reads the defects of the phase and of each of its slices. A defect whose"
                          " `found_in` is the phase is not in this slice. The package rule reads every defect, and it does"
                          " not read `found_in`.",
}


def differs(rule, kind):
    return "The scopes differ. " + DIFF[rule, kind]


SLICE_FOUND = "the slice when `found_in` is the id of the slice"
FOUND_LEFT = (LEFT + " For this rule, read such an empty `found_in` as a place outside the scope.")


def defects_closed(kind, where):
    return dict(
        helpers=["_readiness_report", "na_note", "unlocated_defects_note"],
        population="The rows of `data/defects/` whose `severity` is `critical` or `high`. " + FOUND.format(scope=where)
        + " A retired slice still counts as a slice of its phase." * (kind == "phase")
        + " The reported population is the count of every row of `data/defects/`, with `scoped: false`. " + FOUND_LEFT,
        test=f"A defect of the {kind} fails when its `lifecycle_status` is `Open` or `In-progress`. It passes when the"
             " status is `Fixed`, `Won't-fix` or `Duplicate`. The rule lists the id of each defect that fails."
             " The note also counts the open defects of the package with an empty `found_in`, of each severity."
             " No phase and no slice sees those defects. The count is absent when no defect of the package has a `found_in`.",
        special=[*empty("defects", "defect"),
                 "`indeterminate`: the table has rows, and no row of the package has a value in `found_in`. The rule"
                 " cannot tell where a defect is. The report adds `discriminating: false`.",
                 f"A vacuous `pass`: one defect of the package has a `found_in`, and no open critical or high one is"
                 f" in this {kind}.",
                 differs("defects", kind), waiver("defects-closed", scoped=True), *blocking(kind, "defects-closed")],
        constants=["The severities: `critical`, `high`.", "The open statuses: `Open`, `In-progress`.", TODAY])


def defects_minor(kind, where):
    return dict(
        helpers=["_readiness_report"],
        population="The rows of `data/defects/` whose `severity` is `medium` or `low`. " + FOUND.format(scope=where)
        + " A retired slice still counts as a slice of its phase." * (kind == "phase")
        + " The reported population is the count of every row of `data/defects/`, with `scoped: false`. " + FOUND_LEFT,
        test=f"A defect of the {kind} fails when its `lifecycle_status` is `Open` or `In-progress`. It passes when the"
             " status is `Fixed`, `Won't-fix` or `Duplicate`. The rule lists the id of each defect that fails.",
        special=[*empty("defects", "defect"),
                 f"A vacuous `pass`: the table has rows and no open medium or low defect is in this {kind}. This holds"
                 " also when no defect of the package has a `found_in`. The rule `defects-closed` reads"
                 " `indeterminate` in that case, and this rule does not.",
                 differs("defects", kind), waiver("defects-minor", scoped=True), NO_READY],
        constants=["The severities: `medium`, `low`.", "The open statuses: `Open`, `In-progress`.", TODAY])


LATEST = ("The latest verdict of a criterion is the row of `data/audit_verdicts/` with its `ac_id` and the highest"
          " number in its own id. The time in `recorded_at` has no part in it.")
VERDICT = ("A criterion passes when its latest verdict is `Met`. It fails when it has no verdict, or when the latest"
           " verdict is `Partial`, `Not-met` or `Pending`. An older `Met` does not survive a newer verdict of another"
           " value. The rule lists the id of each criterion that fails.")
AC_LIVE = ("Only an empty `retired_in` makes a criterion active. The `lifecycle_status` is not read. So a criterion with"
           " the status `Superseded` and an empty `retired_in` still counts.")
WBS_TEST = ("A work item passes when its `lifecycle_status` is one of the four closed values: " + SETTLED_FOUR + "."
            " It fails with each other value: `Draft`, `Proposed`, `Approved`, `Deferred` or `Review`. `Review` means"
            " that the work is claimed as done, and the claim is not verified. The rule lists the id of each work item"
            " that fails.")
ID_TOKEN = ("A token is a family prefix and digits, with more parts of `.` and digits after them. The match is"
            " case-sensitive. No letter, digit, `_` or `-` stands directly before it. No letter, digit or `_` stands"
            " directly after it. A `-` and a digit do not follow it. The pattern under `constants` is exact.")
ID_KNOWN = ("The known ids are the ids of all entity files under `data/`, in each family folder. Add the key of"
            " each standup report that `reference/manifest.json` lists under `left_out` with the table"
            " `standup_reports`. The engine knows those rows, and the export leaves them out.")
ID_LISTS = ("Each token that is no known id goes to one of three lists. The width comes first. Compare the count of the"
            " first digits with the smallest such count among the known ids of that prefix. Use only the known ids that the"
            " pattern matches as a whole. A token with fewer digits goes to `not_well_formed`. A prefix with no such id has"
            " the width 0.")
ID_CONST = ["The pattern of a token: `" + PATTERN + "`. The alternatives are the prefixes of the families, `NFR-`, `SEC-`"
            " and each `id_prefix` in `data/registry.md`. `RPT-` belongs to them also when the registry lacks it.",
            "The cap: each of the three lists shows its first 50 items, in text order. The note names a list that is"
            " cut, with its full count."]

LINES = ("A line ends at a newline. It ends also at a carriage return, U+000B, U+000C, U+001C, U+001D, U+001E, U+0085,"
         " U+2028 or U+2029.")

E = {}

E["readiness:package:acs-slice-bound"] = dict(
    helpers=["_readiness_report"],
    population="The rows of `data/acceptance_criteria/` with an empty `retired_in`. The `lifecycle_status` is not read. So a"
    " criterion with the status `Superseded` and an empty `retired_in` still counts. The reported population is the count"
    " of every row of the table, the retired ones included, with `scoped: false`.",
    test="A criterion passes when `slice_id` holds a link to a slice. It fails when `slice_id` is empty. The rule lists the"
    " id of each criterion that fails. Such a criterion is in no phase scope and in no slice scope. Only the package"
    " rule `acs-met` reads its verdict.",
    special=[*empty("acceptance_criteria", "acceptance-criterion"),
             "A vacuous `pass`: the table has rows, and each row has a value in `retired_in`.",
             waiver("acs-slice-bound"), NO_READY],
    constants=[TODAY])

E["readiness:package:clarifications-open"] = dict(
    helpers=["_readiness_report", "_scan_markers", "_graded_text", "_strip_code"],
    population="Each marker `[NEEDS-CLARIFICATION: OQ-NNN]` in the text columns of each live row. The rows are those of"
    " every folder under `data/`, of `data/trace-edges.md` and of `data/omissions.md`. " + LIVE + " Every column of the"
    " type `TEXT` is read, and `reference/rules.json` gives the types under `columns`. Three columns are not read:"
    " `custom_attributes`, `progress_entries.entry` and `audit_verdicts.evidence`. `data/package.md` and"
    " `data/registry.md` are not read. Remove code first: each part between two runs of three backticks, then each"
    " code span on one line. The report gives no population for this rule.",
    test="The rule lists each legal marker, so one legal marker makes it fail. A marker is legal when it cites an open"
    " question that exists and is still open. Three things make the question open. Its `resolution` is empty and its"
    " `resolved_by` is empty. Its `lifecycle_status` is not `Superseded`, `Obsolete` or `Rejected`. A `Deferred` question"
    " is still open. A `resolution` that holds the empty text `\"\"` counts as resolved here. A marker that is not legal is"
    " not listed here, and the gate G-COMPLETE fails on it. The item is `<row id>.<column> -> <OQ id>`, for example"
    " `FR-002.statement -> OQ-001`. For an omission the row id is the family. For an edge it is `from_id`. Two markers in"
    " one column give two items.",
    special=["A vacuous `pass`: no legal marker exists. An empty package passes too. This rule is never"
             " `indeterminate`, and an omission has no effect on it.",
             "A question whose `resolved_by` named a standup report has an empty cell in the export. The manifest lists"
             " it under `left_out`. Read it as resolved.",
             waiver("clarifications-open", labels=True), NO_READY],
    constants=["The pattern of a marker, in any letter case: `" + srv._MARKER_RE.pattern + "`. The colon is necessary: a"
               " marker with no colon cites no question. Text after the id is free.",
               "The pattern of a code block: `` " + srv._CODE_FENCE_RE.pattern + " ``, where the dot also matches a"
               " newline. The pattern of a code span: `` " + srv._INLINE_CODE_RE.pattern + " ``.", TODAY])

E["readiness:package:prose-ids-resolve"] = dict(
    helpers=["_readiness_report", "_scan_prose_ids", "_id_universe", "_prose_id_pattern", "_classify_id_hits", "_json_values",
             "_strip_code"],
    population="Each text that looks like an id, in the text columns of each live row of the entity folders under `data/`."
    " Four folders are not read: `progress_entries`, `audit_verdicts`, `feedback` and `prompts`. The files"
    " `package.md`, `registry.md`, `omissions.md` and `trace-edges.md` are not read. " + LIVE + " Every column of the type"
    " `TEXT` is read, with the exception of `id`. In `custom_attributes`, only the text values are read, at each level,"
    " and never a key. A `custom_attributes` that is no JSON is read as one text. " + ID_TOKEN + " " + ID_KNOWN
    + " The report gives no population for this rule.",
    test="A token passes when it is a known id, or the id of its own row. " + ID_LISTS + " Each other token is bare when it"
    " stands at least one time outside code in the same text. A bare token goes to `dangling`. A token that stands only"
    " inside code goes to `in_code_spans`. The rule fails when `dangling` has an item, and `entities` is that list. The"
    " other two lists are information, and they never fail the rule. The item is `<row id>.<column> -> <token>`. Each list"
    " holds an item one time, in text order. When one column has a token in `dangling` and in `in_code_spans`, only"
    " `dangling` keeps it.",
    special=["A vacuous `pass`: no text holds a dangling token. An empty package passes too. This rule is never"
             " `indeterminate`, and an omission has no effect on it.",
             "A `pass` says that each id names a row. It does not say that the sentence about the row is true.",
             waiver("prose-ids-resolve", labels=True), NO_READY],
    constants=[*ID_CONST, "Code is each part between two runs of three backticks, then each code span on one line. The"
               " patterns are `` " + srv._CODE_FENCE_RE.pattern + " `` and `` " + srv._INLINE_CODE_RE.pattern + " ``.", TODAY])

E["readiness:package:prompt-ids-resolve"] = dict(
    helpers=["_readiness_report", "_scan_prompt_ids", "_id_universe", "_prose_id_pattern", "_classify_id_hits"],
    population="The columns `title` and `body` of each live row of `data/prompts/`. " + LIVE + " So a `Draft` row and a"
    " `Rejected` row are read too. No other column is read. " + ID_TOKEN + " " + ID_KNOWN + " The reported population is"
    " the count of the live prompt rows, with `unit: rows`.",
    test="A token passes when it is a known id, or the id of its own row. " + ID_LISTS + " Each other token is bare when it"
    " stands at least one time outside code. For a title, look in the title. For a body, look in the whole body: there a"
    " code span can start on one line and end on a later one. A bare token goes to `dangling`, for each line that holds"
    " it, a line with the token in code included. A token that is never bare goes to `in_code_spans`. The rule fails when"
    " `dangling` has an item, and `entities` is that list. The item is `<PRT id>.title -> <token>` or"
    " `<PRT id>.body:<line> -> <token>`. The first line of the body is line 1. The other two lists never fail the rule.",
    special=["`indeterminate`: no live prompt row exists. The report adds `discriminating: false`. An omission for"
             " `prompt` does not change this result.",
             "A vacuous `pass`: a live prompt row exists, and no token is dangling.",
             waiver("prompt-ids-resolve", labels=True), NO_READY],
    constants=[*ID_CONST, "Code in a body: each part between two runs of three backticks, then each part that matches"
               " `` " + srv._INLINE_CODE_WRAPPING_RE.pattern + " ``.",
               "In a title, a code span stays on one line: `` " + srv._INLINE_CODE_RE.pattern + " ``.", LINES, TODAY])

COLS = " ".join(f"`{t}`: {', '.join('`' + c + '`' for c in cols)}." for t, cols in srv._PLAIN_PROSE_COLUMNS.items())
E["readiness:package:prose-plain-english"] = dict(
    helpers=["_readiness_report", "_scan_prose_plain", "_plain_vocabulary", "ste_lint.lint_text", "ste_lint.extract_markdown_prose",
             "ste_lint.split_sentences", "ste_lint.load_vocabulary"],
    population="Each cell of eleven tables that holds more than white space, in the columns that `constants` lists. Only"
    " live rows are read. " + LIVE + " Then one more text: the `entry` of the latest handoff. That is the row of"
    " `data/progress_entries/` with the event type `handoff` and the highest number in its id. The reported population is"
    " the count of texts, with `unit: texts`.",
    test="A text passes when the linter gives no hard finding for it, in strict mode and in English. A text fails with one"
    " hard finding or more. The item is `<row id>.<column>: <rule> x<count>`, with a comma between two rules, for example"
    " `FR-001.statement: semicolon x1`. `counts` gives the total for each rule over all texts. The linter reads the text as"
    " Markdown. It drops code blocks, quoted lines, HTML comments and horizontal lines. When the text starts with a line of `---`, it"
    " reads only the `description` of that first part. It reads a code span as one word. It"
    " joins the lines of a paragraph. Each paragraph, list item, heading and table cell is one block. `constants` gives"
    " each hard rule. An exact twin of this rule needs the source of the linter, the engine file `server/ste_lint.py`."
    " A builder who has only this page can apply the rules by hand, and can differ on a few texts.",
    special=["`indeterminate`: no text exists to read. The report adds `discriminating: false`. An omission does not change"
             " this result.",
             waiver("prose-plain-english", labels=True), NO_READY],
    constants=[
        "The columns: " + COLS,
        "`semicolon`: each semicolon in the text, the Arabic one included.",
        "`long-sentence`: a sentence of more than 25 words. A sentence ends at a `.`, a `!` or a question mark, also the Arabic one, with white space after it."
        " The abbreviations `e.g.`, `i.e.`, `etc.`, `vs.` and `cf.` do not end a sentence. A heading and a table header have"
        " no limit. A sentence has no limit when half of its words or more are code spans or text in double quotes.",
        "`phrasal-verb`: a match of `" + srv.ste_lint.RULES[0][2].pattern + "`, in any letter case.",
        "`marketing-adjective`: a match of `" + srv.ste_lint.RULES[1][2].pattern + "`, in any letter case.",
        "`nominalization`: a match of `" + srv.ste_lint.RULES[2][2].pattern + "`, in any letter case.",
        "`dangling-conjunction`: a list item whose last word is `and` or `or`.",
        "`vocabulary`: a word that `reference/rules.json` lists under `plain_words.rejected`, in any letter case, with its"
        " approved word beside it. It must be a whole word. The endings `s`, `es`, `ed`, `d` and `ing` count too. A"
        " word that ends in `y` has the endings `ies`, `ied` and `ying` in their place. Before the search, take each name of"
        " `plain_words.names` out of the text. Take each `term` of `data/glossary_terms/` out too: as written, in lower case,"
        " and in lower case with one capital at its start.",
        "`allow-without-reason`: a comment `<!-- ste:allow <rule>: <reason> -->` switches that rule off for the next block."
        " A reason of fewer than 8 characters switches nothing off, and the comment is a finding.",
        "Two more rules of the linter are advice and never fail a text: `passive-voice` and `present-perfect`.",
        "The cap: `entities` shows the first 50 items in text order. The note then gives the full count.", TODAY])

E["readiness:package:lessons-confirmed"] = dict(
    helpers=["_readiness_report"],
    population="The rows of `data/lessons/`. The reported population is the count of every row of the table, with"
    " `scoped: false`.",
    test="A lesson fails when its `lifecycle_status` is `Proposed`. It passes with each other value: `Approved`, `Promoted`,"
    " `Rejected`, `Superseded` or `Obsolete`. The rule lists the id of each lesson that fails. Such a lesson waits for the"
    " word of the operator, and it binds no session.",
    special=[*empty("lessons", "lesson"), waiver("lessons-confirmed"), NO_READY],
    constants=["The status that fails: `Proposed`.", TODAY])

E["readiness:package:lessons-superseded-binding"] = dict(
    helpers=["_readiness_report"],
    population="The rows of `data/lessons/` with a link in `superseded_by`. The reported population is the count of every row"
    " of the table, with `scoped: false`.",
    test="A lesson fails when two things are true. Its own `lifecycle_status` is `Approved` or `Promoted`. The lesson that"
    " `superseded_by` names also has the status `Approved` or `Promoted`. The old lesson then still binds beside its"
    " successor. A lesson passes when its successor is still `Proposed`, or when its own status is `Superseded`. The rule"
    " lists the id of the old lesson, " + ORDER + ".",
    special=[*empty("lessons", "lesson"),
             "A vacuous `pass`: the table has rows, and no lesson has a value in `superseded_by`.",
             waiver("lessons-superseded-binding"), NO_READY],
    constants=["The statuses that bind: `Approved`, `Promoted`.", TODAY])

E["readiness:package:waivers-open-ended"] = dict(
    helpers=["_readiness_report"],
    population="The rows of `data/waivers/`. A waiver has no status column, so each row counts, an expired one included. The"
    " reported population is the count of every row of the table, with `scoped: false`.",
    test="A waiver fails when `applies_to` is empty and `expires` is empty. It waives each failure of its rule, and it never"
    " ends. A waiver passes when one of the two cells has a value. The name in `rule` is not read. The rule lists the id"
    " of each waiver that fails, " + ORDER + ". Do not list a waiver whose `applies_to` the manifest names under"
    " `left_out`: that cell named a standup report.",
    special=[absent("`data/waivers/` holds no row"),
             waiver("waivers-open-ended") + " So a waiver for this rule with two empty cells also waives itself.", NO_READY],
    constants=[TODAY])

E["readiness:package:feedback-unanswered"] = dict(
    helpers=["_readiness_report", "_FEEDBACK_UNANSWERED_WHERE"],
    population="The rows of `data/feedback/` whose `kind` is not `local-tool`. The reported population is the count of every"
    " row of the table, with `scoped: false`.",
    test="A row fails when its `lifecycle_status` is `Reported` and its `resolved_in` is empty. It passes with each other"
    " status, and it passes when `resolved_in` has a value. The empty text `\"\"` is a value here. The rule lists the id of"
    " each row that fails, " + ORDER + ".",
    special=[absent("`data/feedback/` holds no row"),
             "A vacuous `pass`: the table has rows, and no row is `Reported`.",
             waiver("feedback-unanswered"), NO_READY],
    constants=["The status that fails: `Reported`.", "The kind that is not read: `local-tool`.", TODAY])

PROBLEMS = (
    "A field that is `null` or absent has no value. A field with no value breaks the declaration only when the declaration"
    " says `required: true`. An empty list, `false` and `0` are values. When the field declares `values`, the value must be"
    " one of them, with the same type: `1` is not `true`. When it declares `refs: true`, the value is one id or a list"
    " of ids, and each one is a known id. " + ID_KNOWN)
NOT_OBJECT = ("The whole value must be null or one JSON object with no key two times. An object stands as `(fields)`, or as"
              " its JSON text when `guide/format.md` says so. Another value gives the one problem"
              " `custom_attributes is not a JSON object`.")

E["readiness:package:register-entries-conform"] = dict(
    helpers=["_readiness_report", "_nonconforming_entries", "_register_fields", "_attrs", "_entry_problems", "_in_set", "_KnownIds"],
    population="The live rows of `data/register_entries/`. " + LIVE + " Each entry is read against the present declaration of"
    " the register that its `register_id` names. The declaration is the list in the custom field `fields` of that row in"
    " `data/registers/`. The status of the register is not read. The reported population is the count of every row of"
    " `data/register_entries/`, the retired ones included, with `scoped: false`.",
    test="An entry passes when its custom fields obey the declaration. Each custom field must be a declared one. " + PROBLEMS
    + " " + NOT_OBJECT + " The rule lists the id of each entry that fails, in the id order of `guide/format.md`. `problems`"
    " gives the texts of the causes for each entry.",
    special=[absent("`data/registers/` holds no row"), *empty("register_entries", "register-entry"),
             "A vacuous `pass`: the table has rows, and each one is retired.",
             waiver("register-entries-conform"), NO_READY],
    constants=["The keys of a declared field: `name`, `required`, `values`, `refs`.",
               "For one entry, `problems` names the first 5 undeclared keys and the count of the others. It names the first 5"
               " wrong references of a field in the same way.", TODAY])

E["readiness:package:declared-attributes"] = dict(
    helpers=["_readiness_report", "_declared_breaches", "_attrs", "_entry_problems", "_in_set", "_KnownIds"],
    population="The live rows of each family that declares fields. A family declares them in the custom field `fields` of its"
    " record in `data/registry.md`. An empty list declares nothing, and that family is not read. " + LIVE + " The reported"
    " population is the count of the rows that were read. Its `table` names the tables that were read, with a comma"
    " between two of them.",
    test="A row passes when its custom fields obey the declaration of its family. A custom field that the family does not"
    " declare is free here. " + PROBLEMS + " " + NOT_OBJECT + " The rule lists the id of each row that fails, by family name"
    " and then in the id order of `guide/format.md`. `problems` gives the texts of the causes. `counts` gives the"
    " number of failed rows for each family.",
    special=[absent("`custom_attributes` is empty in each record of `data/registry.md`"),
             "`indeterminate`: a record of the registry has custom fields, and no live row of a family with declared fields exists. The report"
             " does not add `discriminating` here. An omission does not change this result.",
             waiver("declared-attributes"), NO_READY],
    constants=["The keys of a declared field: `name`, `required`, `values`, `refs`.",
               "The cap: `problems` holds the first 50 failed rows. `entities` holds all of them.",
               "The families that can declare nothing: `register`, `register-entry`, `progress-entry`, `audit-verdict` and"
               " `standup-report`. A family with no column `custom_attributes` can declare nothing too.", TODAY])

E["readiness:package:blocks-lifted"] = dict(
    helpers=["_readiness_report", "standup_facts.lifted", "standup_facts.settled_ids", "standup_facts.SETTLED_WHERE"],
    population="The rows of `data/trace-edges.md` with the relation `blocked_by`. The row at `from_id` waits, and the row at"
    " `to_id` is its blocker. The reported population is the count of these edges, with `scoped: true`.",
    test="Collect the blockers of each `from_id`. The row fails when it is not settled itself and each of its blockers is"
    " settled. The word fail means here that the work is free to start. The row passes when one blocker is not settled, or"
    " when the row is settled itself. `constants` says when a row is settled. The rule lists the id of each waiting row"
    " that fails, by prefix and then by number. `lifted` gives the settled blockers of each one.",
    special=[absent("no edge has the relation `blocked_by`"),
             "This rule is never `indeterminate`.",
             LEFT + " Read such an empty `resolved_by` or `discharged_by` as a value.",
             waiver("blocks-lifted"), NO_READY],
    constants=[
        "Settled by `lifecycle_status`: " + SETTLED_FOUR + ". This holds for `dependencies`, `assumptions`, `phases`, `slices`,"
        " `wbs_items`, `execution_plans` and `requirements`.",
        "A defect is settled with `Fixed`, `Won't-fix` or `Duplicate`. Deferred work is settled with `Done` or `Won't-do`.",
        "A decision is settled with `Approved`, `Rejected`, `Superseded` or `Implemented`. A `Deferred` decision still blocks.",
        "An open question is settled in three ways. Its `resolution` holds more than spaces. Its `resolved_by` has a value."
        " Its status is `Deferred`, `Rejected`, `Superseded` or `Obsolete`. Only the space character is trimmed, so a"
        " newline alone counts as a resolution.",
        "A risk is settled when its `risk_state` is not `open` and not `materialized`. It is also settled when `discharged_by`"
        " has a value.",
        "An execution gate is settled when its `outcome` is `Go`.",
        "A row of each other family is never settled.", TODAY])

E["readiness:package:lessons-note-budget"] = dict(
    helpers=["_readiness_report", "_note_lesson_rows"],
    population="The rows of `data/lessons/` with the status `Approved`. The report gives no population for this rule. The"
    " engine writes these lessons into its own note in the root `CLAUDE.md` of a project. An exported folder has no such"
    " note. A builder uses the rule as a limit for the text that their own agent always loads.",
    test="Make the list that the note shows. First come all lessons with `pinned` 1, with the highest id number first. Then"
    " come the lessons with `pinned` 0, with the highest number first, and only 10 of them. The rule passes when this list"
    " has 20 lessons or fewer. It fails when the list is longer, and it lists each lesson after place 20. So it fails only"
    " with 11 pinned lessons or more.",
    special=["A vacuous `pass`: no lesson is `Approved`. An empty package passes too. This rule is never `indeterminate`, and"
             " an omission has no effect on it.",
             waiver("lessons-note-budget"), NO_READY],
    constants=[f"The limit of the list: {srv._NOTE_LESSONS_CEILING} lessons.",
               f"The count of lessons that are not pinned: {srv._NOTE_LESSONS_CAP} at most. A pinned lesson is never left out.",
               TODAY])

E["readiness:package:handoff-current"] = dict(
    helpers=["_readiness_report", "_pe_num_of"],
    population="The rows of `data/progress_entries/` with the event type `work-done` or `transition`. A row that the engine"
    " wrote counts too: its `actor` starts with `system:`. No other event type counts. The reported population is the count"
    " of these rows, with `unit: work entries`.",
    test="Find the latest handoff: the row with the event type `handoff` and the highest number in its id. Each work row with"
    " a higher number fails. When no handoff exists, each work row fails. The rule passes when no work row comes after the"
    " latest handoff. A row that corrects a handoff changes nothing: only the event type is read. The rule lists the ids"
    " in number order, the oldest first.",
    special=["`indeterminate`: no work row exists and no handoff exists. The report adds `discriminating: false`. An omission"
             " does not change this result.",
             "A vacuous `pass`: a handoff exists and no work row exists.",
             waiver("handoff-current"), NO_READY],
    constants=["The event types of work: `work-done`, `transition`.",
               "The cap: `entities` holds the first 50 ids, and no text says that the list is cut. A count of 50 can mean"
               " more.", TODAY])

E["readiness:package:handoff-repeated"] = dict(
    helpers=["_readiness_report", "_repeated_handoff_lines"],
    population="The `entry` of each row of `data/progress_entries/` with the event type `handoff`. The order is the number in"
    " the id. The reported population is the count of these rows, with `unit: handoffs`.",
    test="Read the first 4000 characters of each handoff and split them into lines. Replace each run of white space in a line"
    " by one space, and remove it at the two ends. Drop a line of fewer than 20 characters, and a line that ends with `:`."
    " Then take each line of the latest handoff. Count how many handoffs hold the same line, from the latest one back, with"
    " no gap. A line with a count of 3 or more is repeated. The rule fails when one line is repeated. `entities` names, for"
    " each repeated line, the oldest handoff of its run. The line with the longest run comes first, and each id comes one"
    " time. The note gives the numbers of the lines in the latest handoff. Line 1 is the first line of the entry, and an"
    " empty line has a number too. The comparison is on wording: a changed word starts a new count.",
    special=[absent("the journal holds fewer than 3 handoffs"),
             "This rule is never `indeterminate`.",
             waiver("handoff-repeated") + " An id here is the oldest handoff of a run, so a waiver for it waives each line of"
             " that run.", NO_READY],
    constants=[f"The count of handoffs in a row: {srv._HANDOFF_REPEATED_AT}.",
               f"The shortest line that is read: {srv._HANDOFF_LINE_MIN} characters, after white space is replaced.",
               f"The part of an entry that is read: its first {srv._RESUME_ENTRY_CAP} characters.",
               "A line that stands two times in one handoff counts one time, at its first number.", LINES, TODAY])

E["readiness:package:lessons-stranded"] = dict(
    helpers=["_readiness_report"],
    population="The rows of `data/lessons/` with the status `Promoted`. The reported population is the count of these rows,"
    " with `unit: promoted lessons`.",
    test="A lesson fails when the row of `data/skills/` that its `promoted_to` names is retired with no pointer. Three things"
    " must be true of the skill. Its `lifecycle_status` is `Obsolete` or `Superseded`. Its `superseded_by` is empty. Its"
    " `upstreamed_to` is empty. The lesson passes when the skill is `Approved`, or when one of the two cells has a value."
    " This rule does not check what `upstreamed_to` says. The rule lists the id of each lesson that fails, by the number"
    " in the id.",
    special=[absent("`data/skills/` holds no row"), *empty("lessons", "lesson"),
             "A vacuous `pass`: the table has lessons and none of them is `Promoted`. The reported population is then 0, and"
             " the status is still `pass`.",
             waiver("lessons-stranded"), NO_READY],
    constants=["The statuses of a retired skill: `Obsolete`, `Superseded`.", TODAY])

for kind in ("phase", "slice"):
    phase = kind == "phase"
    E[f"readiness:{kind}:acs-met"] = dict(
        helpers=["_readiness_report", "empty_note", "v_latest_verdicts"],
        population=("The rows of `data/acceptance_criteria/` whose `slice_id` names a slice of the phase. A slice is of the"
                    " phase when its `phase_id` is the phase. A retired slice counts too, so its active criteria still count."
                    if phase else
                    "The rows of `data/acceptance_criteria/` whose `slice_id` is the id of the slice.")
        + " " + AC_LIVE + " A criterion with an empty `slice_id` is in no phase and in no slice. " + LATEST
        + " The reported population is the count of the active criteria of the scope, with `scoped: true`.",
        test=VERDICT,
        special=[f"`indeterminate`: the {kind} has no active criterion. The report adds `discriminating: false`. An omission"
                 " does not change this result.",
                 differs("acs-met", kind), waiver("acs-met", scoped=True), *blocking(kind, "acs-met")],
        constants=["The verdict that passes: `Met`.", TODAY])
    E[f"readiness:{kind}:wbs-done"] = dict(
        helpers=["_readiness_report", "empty_note"],
        population=("The rows of `data/wbs_items/` with one of two links. The `phase_id` of the row is the phase, or its"
                    " `slice_id` names a slice whose `phase_id` is the phase. A retired slice counts too."
                    if phase else
                    "The rows of `data/wbs_items/` whose `slice_id` is the id of the slice. A work item that names only the"
                    " phase is not in the slice.")
        + " A parent item counts as a row of its own, and `parent_id` is not read. The reported population is the count of"
          " these rows with any status, with `scoped: true`.",
        test=WBS_TEST,
        special=[f"`indeterminate`: the {kind} has no work item with any status. The report adds `discriminating: false`. An"
                 " omission does not change this result.",
                 "A `pass` needs at least one work item, and a closed one is enough.",
                 differs("wbs-done", kind), waiver("wbs-done", scoped=True), *blocking(kind, "wbs-done")],
        constants=["The closed statuses: " + SETTLED_FOUR + ".", TODAY])
    where = PHASE_FOUND if phase else SLICE_FOUND
    E[f"readiness:{kind}:defects-closed"] = defects_closed(kind, where)
    E[f"readiness:{kind}:defects-minor"] = defects_minor(kind, where)

E["readiness:phase:slices-closed"] = dict(
    helpers=["_readiness_report", "empty_note"],
    population="The rows of `data/slices/` whose `phase_id` is the phase and whose `retired_in` is empty. The reported"
    " population is the count of these rows with any status, with `scoped: true`.",
    test="A slice passes when its `lifecycle_status` is one of the four closed values: " + SETTLED_FOUR + ". It fails with each"
    " other value: `Draft`, `Proposed`, `Approved`, `Deferred` or `Review`. The rule lists the id of each slice that fails.",
    special=["`indeterminate`: the phase has no slice with an empty `retired_in`. The report adds `discriminating: false`. An"
             " omission does not change this result.",
             waiver("slices-closed"), *blocking("phase", "slices-closed")],
    constants=["The closed statuses: " + SETTLED_FOUR + ".", TODAY])

E["readiness:slice:execution-plan-approved"] = dict(
    helpers=["_readiness_report"],
    population="The rows of `data/execution_plans/` whose `slice_id` is the id of the slice. The reported population is the count"
    " of every row of the table, for all slices, with `scoped: false`.",
    test="A plan passes when its `lifecycle_status` is `Approved`, `Implemented`, `Superseded` or `Obsolete`. It fails with"
    " `Draft`, `Proposed`, `Rejected` or `Deferred`. A slice can have two plans, and each one is judged. The rule lists the id"
    " of each plan that fails.",
    special=[*empty("execution_plans", "execution-plan"),
             "A vacuous `pass`: this slice has no plan, and another slice has one. The rule does not say that the plan is"
             " missing.",
             waiver("execution-plan-approved") + " The package rule has another name, `execution-plans-approved`, and needs its"
             " own waiver.", NO_READY],
    constants=["The statuses that pass: `Approved`, `Implemented`, `Superseded`, `Obsolete`.", TODAY])

# --------------------------------------------------------------------------- the judged gates
RECORD = ("The person writes the answer as a row of `data/progress_entries/` with the event type `note`. The row holds the"
          " evidence.")
NOWAIVE = "A row of `data/waivers/` names a readiness rule. It changes no gate of this kind."
CRIT = ["The weight: a package is ready for execution only when each critical gate passes. This gate is critical. No accepted"
        " exception exists for it.", NOWAIVE,
        "The result exists only when a person records it."]
WARN = ["The weight: this gate is a warning. A package can be ready while it fails, when a person accepts the exception and"
        " records who accepted it and why.", NOWAIVE,
        "The result exists only when a person records it."]
NOEX = "A person judges this gate. No code of the engine runs it."
SECTION = "quality-gates.md: Gate definitions"


MORE_SOURCES = {
    "G-CONFLICT": ["workflow.md: stages 6 and 8"], "G-EXEC": ["workflow.md: stage 16", "safeguards.md: row 10"],
    "G-HANDOFF": ["workflow.md: stage 20", "handoff.md", "prompt-templates.md"],
    "G-INJECT": ["handoff.md: Assembly steps", "safeguards.md: row 18"],
    "G-OQ": ["workflow.md: stages 7 and 22", "safeguards.md: row 7", "standup_facts.OQ_UNRESOLVED"],
    "G-ASM-VISIBLE": ["safeguards.md: row 2"], "G-CLAIM": ["safeguards.md: row 4", "research-depth.md"],
    "G-BLOAT": ["safeguards.md: row 11"], "G-CMD-THIN": ["safeguards.md: row 12"],
    "G-COUPLING": ["safeguards.md: rows 13 and 15"], "G-RISK": ["workflow.md: stage 15"]}
START = ("The definition of the gate is one line in the engine's documents. The questions of this entry make it a check that"
         " a person can do, and a builder can add their own.")


def gate(name, critical, population, test, constants, more=(), helpers=(), no_example=NOEX):
    E["gate:" + name] = dict(
        helpers=[SECTION, *MORE_SOURCES[name], *helpers], population=population, test=test + " " + RECORD,
        special=[*([NOWAIVE, CRIT[2]] if name == "G-INJECT" else CRIT if critical else WARN), *more, START], constants=constants, no_example=no_example,
        severity="blocking" if critical else "advisory")


gate("G-CONFLICT", True,
     "The rows of `data/requirements/`, `data/constraints/` and `data/invariants/`, and the open questions and decisions that"
     " settle a conflict between them. The gate applies after stage 8, where the scope is locked.",
     "The gate passes when no two live rows contradict each other. The person answers these questions. Can one build obey"
     " each pair of requirements, constraints and invariants on the same subject? Does each known contradiction have a row in"
     " `data/open_questions/` or `data/decisions/`? Is each one settled by an answer, a decision or a deliberate deferral? The"
     " gate fails when one hard contradiction has no such answer. Name the ids of the two rows.",
     ["The stage after which the gate applies: 8."],
     ["Up to stage 8 an open contradiction is legal, and it goes to the clarification of stage 7."])
gate("G-EXEC", True,
     "The rows of `data/phases/`, `data/slices/` and `data/wbs_items/`. A leaf is a work item that no other work item names in"
     " `parent_id`.",
     "The person answers these questions. Does each phase have at least one slice whose `phase_id` names it? Does"
     " `exit_criteria` of each phase say when the phase ends? Can an agent start each leaf work item with no more questions?"
     " Can a person test that each leaf is done? The gate passes when each answer is yes. It fails for each phase or leaf with"
     " a no. Name the ids.",
     ["The gate gives no number for the size of a leaf."])
gate("G-HANDOFF", True,
     "The rows of `data/prompts/` with the status `Approved`, and `entry_point` in `data/package.md`.",
     "The person answers these questions. Does each id in a prompt name an entity that exists? The readiness rule"
     " `prompt-ids-resolve` answers this one. Does each prompt suit the agent that reads it, which is Claude Code in the engine's"
     " method? Does each instruction point at something that exists, with no file or tool of an older version? Is each `<...>`"
     " of a template replaced? Does the kickoff ask for one bounded step and then stop for approval? Could the agent start"
     " from the kickoff with no missing context? The gate passes when each answer is yes. Name the prompt and the line that"
     " fails.",
     ["The gate gives no number or list of its own."],
     ["The engine helps with one part. Its tool `handoff_emit` names lines with old instructions, and it does not refuse for them.",
      "`handoff_emit` refuses when `entry_point` names no `Approved` prompt of the kind `kickoff`. An exported folder has no"
      " such tool, so a person checks it."],
     no_example="A person judges this gate. The rule `prompt-ids-resolve` and a scan of `handoff_emit` help with two parts of it.",
     helpers=["_scan_prompt_ids", "handoff_emit"])
gate("G-INJECT", True,
     "The text that becomes an instruction for an agent. In the store, that is the `title` and the `body` of each `Approved` row of"
     " `data/prompts/`. It is the `statement` of the `Approved` lessons that the engine's note shows: each pinned one, and the"
     " 10 others with the highest numbers. It is the `name` and the `level` of each `Approved` row of `data/skills/`.",
     "The engine runs a part of this gate when `handoff_emit` writes the handoff. It fails when one text matches a pattern under"
     " `constants`, and then nothing is written. It names the prompt, the lesson or the skill. A pattern finds only known"
     " wording. So a person also answers these questions. Does a text of the brief or of a source stand in a prompt as an order?"
     " Is each quoted text fenced, with a label that names its source? A builder with no engine runs the patterns on each text"
     " that their agent loads. Correct a finding with a fence and a label, and do not remove the text without a word.",
     ["The five patterns, in any letter case: `" + srv._INJECT_RE.pattern + "`."],
     ["The weight: this gate is critical when a handoff is written. A handoff with a finding is not written.",
      "An `Approved` lesson that the note does not show is not screened by the engine. The `description` of a skill is not"
      " screened too. A builder who loads those texts screens them also."],
     no_example="A person judges what the patterns cannot find. The part that `handoff_emit` runs is a refusal of that tool, and"
     " not a readiness rule.", helpers=["_INJECT_RE", "handoff_emit", "_note_lessons_section"])
gate("G-OQ", True,
     "The rows of `data/open_questions/` with no answer. Start with the rule `open-questions-resolved`. In it, a question has no answer when `resolution` is empty or holds only spaces,"
     " and `resolved_by` is empty. A question with the status `Deferred`, `Rejected`, `Superseded` or `Obsolete` is not in this"
     " list. No column says that a question blocks. A person decides that.",
     "The person answers these questions. Does the plan rest on the answer to this question? If yes, is the question answered, or"
     " does the readiness verdict list it as accepted-open? Does no part of the plan use a silent answer to an open question?"
     " The gate passes when each question that blocks is answered or listed. It fails for each other one. Name the ids.",
     ["The advisory rule `open-questions-resolved` gives the list to start from."],
     ["A question that is open and listed as accepted-open is legal."])
gate("G-ASM-VISIBLE", False,
     "The live rows of `data/assumptions/` that a later stage of the plan uses.",
     "The person answers these questions. Does each such row have a text in `risk_if_wrong` that says what happens when the"
     " assumption is false? Does the plan rest on a belief that has no row in `data/assumptions/`? The gate passes when each row"
     " has that text and no belief is without a row. It fails for each row with an empty `risk_if_wrong`. Name the ids.",
     ["The column that must hold a text: `risk_if_wrong`."])
gate("G-CLAIM", False,
     "The rows with the status `Approved` whose text says what a tool, a library or a service can do. Look first in"
     " `data/decisions/`, `data/adrs/`, `data/requirements/` and `data/document_sections/`. A section has no `Approved` status, so"
     " read the status of the document that its `document_id` names.",
     "The person answers one question for each such claim. Does the text cite a source, a direct check or a row that holds the"
     " evidence? If no, does it carry the tag `unverified`? The gate passes when each claim has one of the two. It fails for each"
     " claim with neither. Name the row and the claim.",
     ["The tag: `unverified`."])
gate("G-BLOAT", False,
     "Each family folder under `data/` that has rows, and the rows of `data/omissions.md`.",
     "The person answers these questions. Does one family only repeat what another family says? Does a row exist only because a"
     " template has a place for it? Does each row tell a reader something that no other row tells? The gate fails for a family that"
     " only repeats another one, and for an empty row of ceremony. Name the family or the ids. A family with no use belongs in"
     " `data/omissions.md`, with its reason.",
     ["The gate gives no count of rows as a limit."])
gate("G-CMD-THIN", False,
     "The entry points: each command, script or prompt that a person starts the method with. They are not rows of the store. In an"
     " exported folder they are the commands and the agent files that the builder writes.",
     "The person answers these questions. Does the entry point only take the input, choose a mode, call the instructions and show"
     " the output? Does it hold a rule, a stage or a definition that belongs in the instructions? The gate passes when the first"
     " answer is yes and the second is no. The gate does not judge the MCP server: that server is the mechanical half of the"
     " method. Name the entry point and the rule that it holds.",
     ["The four jobs of an entry point: take the input, choose a mode, call the instructions, show the output."],
     ["A folder with no entry point has nothing to judge, and the person records that."])
gate("G-COUPLING", False,
     "The rows that hold the plan: `data/requirements/`, `data/constraints/`, `data/decisions/`, `data/adrs/`, `data/slices/` and"
     " `data/wbs_items/`.",
     "The person answers these questions. Does a row name a vendor, a product or a stack? If yes, does a decision, a constraint or"
     " the brief give the reason? Could the row say what is needed, and not who sells it? The gate passes when each such name has a"
     " reason. It fails for each name with no reason. Name the ids.",
     ["One coupling is deliberate: the agent that executes the plan is Claude Code. Its name in a prompt is not a finding."])
gate("G-RISK", False,
     "The requirements and decisions with a high impact, and the rows of `data/risks/`. No column of a requirement or a decision holds"
     " its impact. A person decides which ones are high.",
     "The person answers these questions. Does each high-impact requirement or decision have a risk row, or a recorded reason for"
     " none? Look for a link in `data/trace-edges.md` between the two. For each risk with `risk_state` `open`, does the text in"
     " `mitigation` still describe what the team does? The gate fails for a high-impact row with no risk view. It also fails for an"
     " open risk whose mitigation is out of date. Name the ids.",
     ["The gate gives no age for a mitigation. The person decides when it is out of date."])

# --------------------------------------------------------------------------- the file
SEVERITY = {k: v["expect"]["result"]["rules"][0]["severity"] for k, v in EXAMPLES.items()}


def make(key, e):
    if key.startswith("gate:"):
        ident, page, scope = key[5:].lower(), "guide/gates.md", "package"
    else:
        _, scope, name = key.split(":")
        ident, page = f"{scope}-{name}", "guide/readiness.md"
    out = {"id": ident, "engine_source": key, "page": page, "helpers": e["helpers"], "scope": scope,
           "severity": e.get("severity") or SEVERITY[key], "population": e["population"], "test": e["test"],
           "special_statuses": e["special"], "constants": e["constants"]}
    if key in EXAMPLES:
        out["example"] = EXAMPLES[key]
    else:
        out["no_example"] = e["no_example"]
    return out


scope_order = json.loads(Path("C:/Users/ahammo/Repos/tamheed/tests/tamheed_md/census_scope.json").read_text("utf-8"))
keys = [f"readiness:{r['scope']}:{r['rule']}" for r in scope_order["readiness"]["T2d"]] + scope_order["named"]["T2d"]
entries = [make(k, E[k]) for k in keys]
assert set(E) == set(keys), set(E) ^ set(keys)
text = json.dumps({"entries": entries, "exclusions": []}, ensure_ascii=False, indent=2) + "\n"
OUT.write_bytes(text.encode("utf-8"))

paras = []
for en in entries:
    for f in ("population", "test", "no_example", "special_statuses", "constants"):
        v = en.get(f, [])
        paras += [v] if isinstance(v, str) else v
for p in paras:
    assert "\n" not in p and not re.match(r"[#>\-*|\d]|<!--", p), p[:60]
    assert "  " not in p and p == p.strip(), p[:80]
(HERE / "lint.md").write_bytes("\n\n".join(paras).encode("utf-8"))
print(len(entries), "entries", len(paras), "paragraphs", len(text), "bytes")
