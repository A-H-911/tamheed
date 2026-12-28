"""The generated guide pages (plan 264, T8). FORMAT.md, sections 7.3, 12 and 14, is the contract.

Each expectation comes from `rules`, a snapshot, the census files or FORMAT.md. No test types a
count or a name of the engine. A test never prints the text of a row or of a census entry: it
names the page, the entry or the fixture.
"""
import json
import posixpath
import re
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import quote, unquote

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import fixtures  # noqa: E402
from tamheed_md import (Census, Files, Snapshot, export, facts, file_name, guide, is_simple,  # noqa: E402
                        link_target, mdparse, mdrender, source, validate)

CENSUS_DIR = REPO / "tamheed_md" / "census"
STATIC = {f"guide/{name}.md" for name in ("format", "builders", "workflows", "method")}
NOT_HERE = "guide/not-in-this-export.md"
COVERAGE = "guide/coverage.md"
OPERATIONS = "guide/operations.md"
NOT_FOUND = "a rule that the counting tool does not find by itself"
RESERVED =";/?:@&=+$,"  # an anchor keeps these characters (FORMAT.md, section 14)

_TMP = tempfile.TemporaryDirectory()
PACKAGES: dict[str, Path] = {}
SNAPSHOTS: dict[str, Snapshot] = {}
PAGES: dict[str, Files] = {}
RULES: dict = {}
CENSUS: Census = {}


def setUpModule() -> None:  # noqa: N802 - the name that unittest calls
    RULES.update(facts.rules())
    CENSUS.update(guide.load_census())
    for name, build in fixtures.ALL.items():
        PACKAGES[name] = build(Path(_TMP.name))
        SNAPSHOTS[name] = source.read(PACKAGES[name])
        PAGES[name] = guide.pages(SNAPSHOTS[name], RULES, CENSUS)


def tearDownModule() -> None:  # noqa: N802
    _TMP.cleanup()


# --------------------------------------------------------------------------- readers of a page

def entries() -> list[dict]:
    return [entry for content in CENSUS.values() for entry in content["entries"]]


def text_of(page: str, fixture: str = "full") -> str:
    return PAGES[fixture][page].decode("utf-8")


def without_fences(text: str) -> tuple[str, list[str]]:
    """Give the text with no fenced block, and the body of each fenced block."""
    kept, bodies, fence = [], [], ""
    for line in text.split("\n"):
        start = re.match(r"`{3,}", line)
        if fence:
            if line == fence:
                fence = ""
            else:
                bodies[-1] += line + "\n"
        elif start:
            fence = start.group()
            bodies.append("")
        else:
            kept.append(line)
    assert not fence, "a fence has no closing line"
    return "\n".join(kept), bodies


def without_code(text: str) -> str:
    """Give the text that a viewer reads as Markdown: no fenced block and no code span."""
    return re.sub(r"(?s)(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)", "", without_fences(text)[0])


def links(text: str) -> list[str]:
    return re.findall(r"\]\(([^)]*)\)", without_code(text))


def section(text: str, entry_id: str) -> str:
    """Give the part of a page that holds one entry. Its heading must be there one time."""
    parts = text.split(f"\n### {entry_id}\n")
    assert len(parts) == 2, f"{entry_id}: {len(parts) - 1} headings"
    return re.split(r"(?m)^#{2,3} ", parts[1])[0]


def own_page(entry: dict) -> str | None:
    """Give the path of the page that an entry has for itself. The other entries have None."""
    page = entry.get("page")
    return None if page in (None, NOT_HERE, *STATIC) else f"{page[:-len('.md')]}/{entry['id']}.md"


def part_of(entry: dict) -> str:
    """Give the text that a page holds for one entry: its own page, or its part of the shared one."""
    page = own_page(entry)
    return text_of(page) if page else section(text_of(NOT_HERE), entry["id"])


def on_a_shared_line(entry: dict) -> bool:
    """Tell if an entry has a reason only. Such entries share the paragraph of the reason."""
    return "no_place_here" in entry and "statement" not in entry


def index_rows(text: str) -> dict[str, list[str]]:
    """Give each row of the tables of an index page that links to an entry: the target to the cells."""
    lines = [line for line in text.split("\n") if re.match(r"\| \[[^]]*\]\([^)]*/[^)]*\.md\) \|", line)]
    cells = [[cell.strip() for cell in re.split(r"(?<!\\)\|", line)[1:-1]] for line in lines]
    return {links(row[0])[0]: row for row in cells}


def index_sentence(entry: dict) -> str:
    """Give the last cell of an index row.

    It is the summary of the entry. With none, it is the sentence that says when a test passes
    or fails, or else the first one.
    """
    if entry.get("summary"):
        return " ".join(entry["summary"].split()).replace("|", "\\|")
    lines = entry.get("test", entry.get("statement", "")).split("\n")
    found = [part for line in lines for part in re.split(r"(?<=[.?]) ", line) if part]
    marks = [f" {verb} {word} " for verb in ("passes", "fails", "passes only", "fails only")
             for word in ("when", "with", "for")]
    said = [part for part in found if "test" in entry and any(mark in part for mark in marks)]
    return [*said, *found][0].replace("|", "\\|")


def is_unseen(entry: dict) -> bool:
    return entry["engine_source"].startswith("unseen:")


def place_of(entry: dict) -> str:
    return entry["engine_source"].replace("unseen:", "")


def rows(text: str, header: str) -> list[list[str]]:
    """Give the cells of the table whose first header cell is `header`, with no header row."""
    lines = text.split("\n")
    at = next(n for n, line in enumerate(lines) if line.startswith(f"| {header} |"))
    found = []
    for line in lines[at + 2:]:
        if not line.startswith("|"):
            break
        found.append([cell.strip() for cell in re.split(r"(?<!\\)\|", line)[1:-1]])
    return found


def after(text: str, heading: str) -> str:
    """Give the part of a page under one heading of level 2."""
    return re.split(r"(?m)^## ", text.split(f"\n## {heading}\n")[1])[0]


# --------------------------------------------------------------------------- the tests

class CensusTest(unittest.TestCase):
    def test_load_census_gives_the_five_files(self) -> None:
        stored = {path.stem: json.loads(path.read_text(encoding="utf-8")) for path in CENSUS_DIR.glob("*.json")}
        self.assertTrue(CENSUS == stored)

    def test_each_entry_is_on_its_page(self) -> None:
        for entry in entries():
            with self.subTest(entry["id"]):
                if entry.get("page") in STATIC:
                    self.assertNotIn(entry["page"], PAGES["full"])
                elif on_a_shared_line(entry):
                    self.assertTrue(f"`{entry['id']}`" in text_of(NOT_HERE))
                    self.assertTrue(entry["no_place_here"] in text_of(NOT_HERE))
                else:
                    part = part_of(entry)
                    for key in ("summary", "statement", "builder_step", "no_place_here", "population", "test", "no_example"):
                        self.assertTrue(entry.get(key, "") in part, key)

    def test_an_own_page_starts_with_the_way_back_and_the_id(self) -> None:
        for entry in entries():
            page = own_page(entry)
            if page:
                first, empty, heading, _ = text_of(page).split("\n", 3)
                with self.subTest(entry["id"]):
                    self.assertEqual(links(first), [f"../{posixpath.basename(entry['page'])}"])
                    self.assertEqual((empty, heading), ("", f"# {entry['id']}"))

    def test_an_index_page_has_a_row_for_each_of_its_entries(self) -> None:
        tables = {f"guide/families/{family['table']}.md": family["table"] for family in RULES["families"]}
        for page in {OPERATIONS, "guide/gates.md", "guide/readiness.md", *tables}:
            found = index_rows(text_of(page))
            mine = [entry for entry in entries() if own_page(entry)
                    and (entry["page"] == page or tables.get(page) in entry.get("families", ()))]
            with self.subTest(page):
                self.assertEqual(sorted(found), sorted(
                    posixpath.relpath(own_page(entry) or "", posixpath.dirname(page)) for entry in mine))
            for entry in mine:
                row = found[posixpath.relpath(own_page(entry) or "", posixpath.dirname(page))]
                with self.subTest(f"{page}: {entry['id']}"):
                    self.assertTrue(row[0].startswith(f"[{entry['id']}]("))
                    self.assertTrue(row[-1] == index_sentence(entry))
                    self.assertEqual(row[1:-1], [entry[key] for key in ("scope", "severity") if key in entry])

    def test_an_index_page_holds_no_body_of_an_entry(self) -> None:
        for page in (OPERATIONS, "guide/gates.md", "guide/readiness.md"):
            total = sum(len(PAGES["full"][own_page(entry) or ""]) for entry in entries() if entry.get("page") == page)
            self.assertLess(len(PAGES["full"][page]), total, page)
        for page in PAGES["full"]:
            if page in {own_page(entry) for entry in entries()} | {NOT_HERE, "index.md"}:
                continue
            self.assertEqual(without_fences(text_of(page))[1], [], page)
            for entry in entries():
                for key in ("builder_step", "population"):
                    self.assertFalse(key in entry and entry[key] in text_of(page), f"{page}: {entry['id']}")

    def test_a_rule_shows_each_of_its_facts(self) -> None:
        for entry in entries():
            if "special_statuses" not in entry:
                continue
            part = part_of(entry)
            with self.subTest(entry["id"]):
                for value in (entry["scope"], entry["severity"], place_of(entry)):
                    self.assertTrue(f"`{value}`" in part, value)
                for item in entry["special_statuses"]:
                    self.assertTrue(item["status"] in part and item["condition"] in part)
                for item in entry["constants"]:
                    value = item["value"]
                    shown = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
                    self.assertTrue(item["name"] in part and shown in part, item["name"])

    def test_each_run_example_is_beside_its_rule(self) -> None:
        for entry in entries():
            if "example" not in entry or entry.get("page") in STATIC:
                continue
            with self.subTest(entry["id"]):
                bodies = without_fences(part_of(entry))[1]
                self.assertTrue([json.loads(body) for body in bodies] == [entry["example"]])

    def test_each_write_recipe_ends_with_the_two_steps(self) -> None:
        for entry in entries():
            page = own_page(entry)
            if not page or "families" not in entry and entry.get("kind") != "sql_write":
                continue
            recipe = re.split(r"\n\*\*(?:Example|No example)\.", text_of(page))[0].rstrip()
            *_, rebuild, check = recipe.split("\n")
            target = posixpath.relpath("guide/format.md", posixpath.dirname(page))
            with self.subTest(entry["id"]):
                self.assertTrue(rebuild.startswith("1. Rebuild") and f"({target}#The%20rebuild%20rule)" in rebuild)
                self.assertTrue(check.startswith("2. Check") and f"({target})" in check)

    def test_an_operation_that_only_reads_has_no_write_steps(self) -> None:
        self.assertNotIn("1. Rebuild", self.operation({"id": "x-entity_query"}))
        self.assertIn("1. Rebuild", self.operation({"id": "x", "families": ["*"]}))

    @staticmethod
    def operation(entry: dict) -> str:
        """Give the page of one made-up operation."""
        made = {"engine_source": "a.py:1:1", "page": OPERATIONS, "statement": "S.", "builder_step": "B.", **entry}
        return guide.pages(SNAPSHOTS["sparse"], RULES, {"x": {"entries": [made], "exclusions": []}})[
            own_page(made) or ""].decode("utf-8")


class CoverageTest(unittest.TestCase):
    def test_one_row_for_each_entry_and_each_exclusion(self) -> None:
        found = rows(text_of(COVERAGE), "id")
        expected = [f"`{item['id']}`" for content in CENSUS.values()
                    for item in (*content["entries"], *content["exclusions"])]
        self.assertEqual(sorted(row[0] for row in found), sorted(expected))

    def test_no_cell_is_empty(self) -> None:
        for row in rows(text_of(COVERAGE), "id"):
            self.assertTrue(len(row) == 4 and all(row), row[0])

    def test_the_last_cell_names_the_page_or_the_reason(self) -> None:
        found = {row[0]: row for row in rows(text_of(COVERAGE), "id")}
        for stem, content in CENSUS.items():
            for item in (*content["entries"], *content["exclusions"]):
                _, kind, engine_source, place = found[f"`{item['id']}`"]
                with self.subTest(item["id"]):
                    self.assertIn(item.get("kind", stem), kind)
                    note = f", {NOT_FOUND}" if is_unseen(item) else ""
                    self.assertEqual(engine_source, f"`{place_of(item)}`{note}")
                    if "page" in item:
                        target = posixpath.relpath(own_page(item) or item["page"], "guide")
                        anchor = f"#{quote(item['id'], safe=RESERVED)}" if item["page"] == NOT_HERE else ""
                        self.assertEqual(links(place), [target + anchor])
                    else:
                        reason = item.get("no_place_here", item.get("reason", ""))
                        self.assertTrue(place.replace("\\|", "|") == " ".join(reason.split()))

    def test_it_says_what_the_count_is(self) -> None:
        self.assertIn("evidence and not proof", text_of(COVERAGE))

    def test_it_gives_the_two_numbers_of_the_census(self) -> None:
        unseen = sum(map(is_unseen, entries()))
        self.assertIn(f"{len(entries()) - unseen} entries for a place that the tool counts", text_of(COVERAGE))
        self.assertIn(f"{unseen} entries for a rule that the tool cannot see", text_of(COVERAGE))

    def test_an_unseen_entry_says_so_on_its_page_and_no_other_does(self) -> None:
        for entry in entries():
            if own_page(entry):
                text = part_of(entry)
                with self.subTest(entry["id"]):
                    self.assertEqual(NOT_FOUND in text, is_unseen(entry))
                    self.assertTrue(not is_unseen(entry) or f"`{place_of(entry)}`" in text)

    def test_no_page_holds_the_mark_of_the_census(self) -> None:
        for page, content in PAGES["full"].items():
            self.assertNotIn(b"unseen:", content, page)


class FamilyPageTest(unittest.TestCase):
    def test_each_family_has_its_page_on_each_fixture(self) -> None:
        expected = {f"guide/families/{family['table']}.md" for family in RULES["families"]}
        for name, pages in PAGES.items():
            self.assertEqual({page for page in pages if re.fullmatch(r"guide/families/[^/]*", page)}, expected, name)

    def test_the_facts_of_the_schema(self) -> None:
        for name in PAGES:
            for family in RULES["families"]:
                table = family["table"]
                text = text_of(f"guide/families/{table}.md", name)
                with self.subTest(f"{name}: {table}"):
                    for key in ("type", "label", "prefix", "class"):
                        self.assertTrue(str(family[key]) in text.split("\n## ")[0], key)
                    self.assertEqual(rows(text, "column"), [
                        [f"`{column['name']}`", column["type"], "yes" if column["notnull"] else "no",
                         "" if column["default"] is None else f"`{column['default']}`"]
                        for column in RULES["columns"][table]])
                    for pattern in RULES["id_patterns"].get(table, []):
                        self.assertTrue(f"`{pattern}`" in after(text, "The id"))

    def test_the_allowed_values(self) -> None:
        for family in RULES["families"]:
            part = after(text_of(f"guide/families/{family['table']}.md"), "The allowed values")
            shown = {line.split("`")[1]: re.findall("`([^`]*)`", line)[1:]
                     for line in part.split("\n") if line.startswith("- ")}
            values = RULES["allowed_values"].get(family["table"], {})
            patterns = RULES["allowed_patterns"].get(family["table"], {})
            self.assertEqual(shown, {column: [str(value) for value in (*values[column], *patterns.get(column, ()))]
                                     for column in values}, family["table"])

    def test_the_references(self) -> None:
        for family in RULES["families"]:
            part = after(text_of(f"guide/families/{family['table']}.md"), "The reference columns")
            expected = [(item["column"], item["target"]) for item in RULES["references"]
                        if item["table"] == family["table"]]
            if not expected:
                self.assertNotIn("| column |", part)
                continue
            found = rows(part, "column")
            self.assertEqual([row[0] for row in found], [f"`{column}`" for column, _ in expected])
            for row, (_, target) in zip(found, expected):
                self.assertEqual(links(row[1]), [] if target == "entity_index" else [f"{target}.md"])

    def test_the_relations(self) -> None:
        for family in RULES["families"]:
            part = after(text_of(f"guide/families/{family['table']}.md"), "The relations")
            admitted = [name for name, rule in RULES["relations"].items() if isinstance(rule, str)
                        or any(side == "ANY" or family["type"] in side for side in rule.values())]
            found = {row[0]: row for row in rows(part, "relation")}
            self.assertEqual(list(found), [f"`{name}`" for name in admitted], family["table"])
            for name in admitted:
                rule = RULES["relations"][name]
                for side, cell in zip(("from", "to"), found[f"`{name}`"][1:]):
                    if isinstance(rule, dict) and rule[side] != "ANY":
                        self.assertEqual(re.findall("`([^`]*)`", cell), rule[side])
                    else:
                        self.assertNotIn("`", cell)

    def test_the_declared_fields(self) -> None:
        seen = 0
        for name, snapshot in SNAPSHOTS.items():
            files = mdrender.render(snapshot, RULES)
            for family in RULES["families"]:
                table = family["table"]
                lines = files[f"data/{table}.md"].decode("utf-8").split("\n")
                header = next(line for line in lines if line.startswith("| id |"))[2:-2].split(" | ")
                declared = header[len(RULES["columns"][table]):]
                part = after(text_of(f"guide/families/{table}.md", name), "The declared fields")
                self.assertEqual([line[3:-1] for line in part.split("\n") if line.startswith("- `")], declared, table)
                seen += len(declared)
        self.assertGreater(seen, 0)

    def test_the_same_names_as_the_writer_for_a_strange_declaration(self) -> None:
        snapshot = SNAPSHOTS["full"]
        for fields in ([{"name": "a b"}, {"name": "title"}, {"name": "a|b"}, {"name": 5}, "x", {"name": "a b"}], "x"):
            changed = [{**row, "custom_attributes": json.dumps({"fields": fields})}
                       for row in snapshot.tables["entity_types"]]
            made = snapshot._replace(tables={**snapshot.tables, "entity_types": changed})
            pages = guide.pages(made, RULES, {})
            files = mdrender.render(made, RULES)
            for family in RULES["families"]:
                part = after(pages[f"guide/families/{family['table']}.md"].decode("utf-8"), "The declared fields")
                names = [line[3:-1] for line in part.split("\n") if line.startswith("- `")]
                header = "| " + " | ".join([column["name"] for column in RULES["columns"][family["table"]]] + names)
                self.assertTrue(f"\n{header} |\n" in files[f"data/{family['table']}.md"].decode("utf-8"))

    def test_a_family_that_is_not_registered_says_so(self) -> None:
        for name, snapshot in SNAPSHOTS.items():
            for table, status in snapshot.registry_status.items():
                if f"guide/families/{table}.md" in PAGES[name]:
                    self.assertEqual("not registered in this store" in text_of(f"guide/families/{table}.md", name),
                                     status != "registered", f"{name}: {table}")


class IndexTest(unittest.TestCase):
    def expected_statistics(self, snapshot: Snapshot) -> str:
        lines = ["| table | rows | registered |", "| --- | --- | --- |"]
        for family in RULES["families"]:
            table = family["table"]
            state = "yes" if snapshot.registry_status[table] == "registered" else "no"
            lines.append(f"| [{table}](data/{table}.md) | {len(snapshot.tables[table])} | {state} |")
        for name, table in (("registry", "entity_types"), ("omissions", "omissions"), ("trace-edges", "trace_edges")):
            lines.append(f"| [{name}](data/{name}.md) | {len(snapshot.tables[table])} |  |")
        return "\n" + "\n".join(lines) + "\n\n"

    def expected_start(self, snapshot: Snapshot) -> str:
        def link(table: str, key: str) -> str:
            text = key if is_simple(key) else file_name(key)
            return f"[{text}](data/{table}/{link_target(file_name(key))}.md)"

        lines = ["- The package: [package](data/package.md)"]
        entry = snapshot.tables["packages"][0]["entry_point"]
        if entry in [row["id"] for row in snapshot.tables["prompts"]]:
            lines.append(f"- The kickoff prompt: {link('prompts', entry)}")
        handoffs = [row["id"] for row in snapshot.tables["progress_entries"] if row["event_type"] == "handoff"]
        if handoffs:
            lines.append(f"- The latest handoff: {link('progress_entries', handoffs[-1])}")
        return "\n" + "\n".join(lines) + "\n\n"

    def test_the_two_built_blocks(self) -> None:
        for name, snapshot in SNAPSHOTS.items():
            out = Path(_TMP.name) / f"{name}-blocks"
            files = {**PAGES[name], "reference/rules.json": json.dumps(RULES).encode("utf-8")}
            for path, content in files.items():
                (out / path).parent.mkdir(parents=True, exist_ok=True)
                (out / path).write_bytes(content)
            blocks = mdparse.built(out)
            with self.subTest(name):
                self.assertEqual(set(blocks), {"index.md#statistics", "index.md#start-here"})
                self.assertTrue(blocks["index.md#statistics"].decode("utf-8") == self.expected_statistics(snapshot))
                self.assertTrue(blocks["index.md#start-here"].decode("utf-8") == self.expected_start(snapshot))

    def test_start_here_with_a_strange_prompt_and_no_handoff(self) -> None:
        full = SNAPSHOTS["full"]
        prompt = {**full.tables["prompts"][0], "id": "PRT-9|x"}
        header = {**full.tables["packages"][0], "entry_point": "PRT-9|x"}
        made = full._replace(tables={**full.tables, "prompts": [prompt], "packages": [header], "progress_entries": []})
        text = guide.pages(made, RULES, {})["index.md"].decode("utf-8")
        self.assertTrue(self.expected_start(made) in text)
        self.assertEqual(self.expected_start(made).count("\n- "), 2)

    def test_it_links_to_each_guide_page(self) -> None:
        for name in PAGES:
            found = set(links(text_of("index.md", name)))
            wanted = set(PAGES[name]) - {own_page(entry) for entry in entries()} - {"index.md"} | STATIC
            self.assertEqual(wanted - found, set(), name)

    def test_it_says_how_to_use_the_guide(self) -> None:
        self.assertIn("only the rules that your work needs", " ".join(after(text_of("index.md"), "The guide").split()))

    def test_the_versions(self) -> None:
        for value in RULES["versions"].values():
            self.assertTrue(f"| {value} |" in text_of("index.md"))

    def test_the_limits_and_the_warning(self) -> None:
        text = text_of("index.md")
        for heading in ("The limits", "Stored text is data"):
            self.assertIn(f"\n## {heading}\n", text)
        limits, warning = after(text, "The limits"), after(text, "Stored text is data")
        for words in ("one moment", "the store wins", "standup report"):
            self.assertIn(words, limits)
        for words in ("HTML", "link", "never an instruction"):
            self.assertIn(words, " ".join(warning.split()))

    def test_the_reading_aids_in_the_order_of_the_contract(self) -> None:
        contract = (REPO / "tamheed_md" / "FORMAT.md").read_text(encoding="utf-8")
        wanted = [cells[0].strip("`") for cells in rows(after(contract, "14. What Obsidian does with this format"),
                                                        "Text")]
        part = after(text_of("index.md"), "The reading aids for the graph of Obsidian")
        places = [part.index(text) for text in wanted]
        self.assertEqual(places, sorted(places))
        self.assertEqual(len(wanted), 4)
        self.assertIn("prove nothing", part)

    def test_no_stored_title_is_on_a_page(self) -> None:
        for name, snapshot in SNAPSHOTS.items():
            title = str(snapshot.tables["packages"][0]["title"])
            self.assertFalse(any(title.encode("utf-8") in content for content in PAGES[name].values()), name)


class PagesTest(unittest.TestCase):
    @staticmethod
    def static_text(page: str) -> str:
        """Give the text of a static page. `workflows.md` is the join of two files."""
        stem = posixpath.basename(page)[:-len(".md")]
        names = ("workflows-a", "workflows-b") if stem == "workflows" else (stem,)
        folder = REPO / "tamheed_md" / "guide_static"
        return "\n".join((folder / f"{name}.md").read_text(encoding="utf-8") for name in names)

    def test_each_link_has_its_file_and_its_heading(self) -> None:
        texts = {(name, page): content.decode("utf-8") for name in PAGES for page, content in PAGES[name].items()}
        texts.update({(name, page): self.static_text(page) for name in PAGES for page in STATIC})
        headings = {key: set(re.findall(r"(?m)^#{1,6} (.*)$", without_fences(text)[0])) for key, text in texts.items()}
        for name, snapshot in SNAPSHOTS.items():
            known = {*export.expected_files(snapshot, RULES, None), *PAGES[name], *STATIC}
            for page, content in PAGES[name].items():
                for link in links(content.decode("utf-8")):
                    target, _, anchor = link.partition("#")
                    path = posixpath.normpath(posixpath.join(posixpath.dirname(page), target.replace("%25", "%")))
                    self.assertIn(path, known, f"{name}: {page}")
                    if anchor:
                        self.assertEqual(anchor, quote(unquote(anchor), safe=RESERVED), f"{name}: {page}")
                        self.assertIn(unquote(anchor), headings[name, path], f"{name}: {page} to {path}")

    def test_the_set_of_pages(self) -> None:
        single = {"index.md", NOT_HERE, COVERAGE, OPERATIONS, "guide/gates.md", "guide/readiness.md"}
        families = {f"guide/families/{family['table']}.md" for family in RULES["families"]}
        own = {page for page in map(own_page, entries()) if page}
        self.assertEqual(set(PAGES["full"]), single | families | own)

    def test_two_calls_give_equal_bytes(self) -> None:
        for name, snapshot in SNAPSHOTS.items():
            self.assertTrue(guide.pages(snapshot, RULES, guide.load_census()) == PAGES[name], name)

    def test_the_bytes_of_a_page(self) -> None:
        for name, pages in PAGES.items():
            for page, content in pages.items():
                self.assertNotIn(b"\r", content, f"{name}: {page}")
                self.assertTrue(content.endswith(b"\n") and not content.endswith(b"\n\n"), f"{name}: {page}")

    def test_no_tag_stands_outside_code(self) -> None:
        """A viewer reads a tag as HTML and hides it. Only the marker lines of the two blocks do that."""
        for page, content in PAGES["full"].items():
            found = re.findall(r"<(?!!-- tamheed:)[^ ]", without_code(content.decode("utf-8")))
            self.assertEqual(found, [], page)

    def test_the_results_are_stated_one_time(self) -> None:
        sentence = "is a recorded decision of the maintainer of the engine"
        found = [page for page, content in PAGES["full"].items()
                 if sentence in " ".join(content.decode("utf-8").split())]
        self.assertEqual(found, ["guide/readiness.md"])


class MadeUpCensusTest(unittest.TestCase):
    """Shapes that the five files can hold, with made-up content."""

    def page(self, entry: dict, page: str) -> str:
        census = {"made-up": {"entries": [{"id": "x-1", "engine_source": "a.py:1:1", **entry}], "exclusions": []}}
        return guide.pages(SNAPSHOTS["sparse"], RULES, census)[page].decode("utf-8")

    def rule(self, value: object) -> str:
        return self.page({"page": "guide/gates.md", "scope": "s", "severity": "v", "population": "P.", "test": "T.",
                          "special_statuses": [], "constants": [{"name": "c", "value": value}],
                          "no_example": "None."}, "guide/gates/x-1.md")

    def test_the_forms_of_a_constant(self) -> None:
        for value, shown in (("a", "`a`"), ("A `b` c.", "A `b` c."), ("<`>", "`` <`> ``"), ("`a`", "`` `a` ``"),
                             (7, "`7`"), (["a", 1], '`["a", 1]`'), ("a\nb", '`"a\\nb"`')):
            self.assertTrue(f"\n- **c.** {shown}\n" in self.rule(value), ascii(value))

    def test_an_operation_that_no_group_takes_stays_on_the_page(self) -> None:
        text = self.page({"page": OPERATIONS, "statement": "S.", "builder_step": "B.", "kind": "tool"}, OPERATIONS)
        self.assertEqual(index_rows(text), {"operations/x-1.md": ["[x-1](operations/x-1.md)", "S."]})

    def test_the_sentence_of_a_row(self) -> None:
        for statement, shown in (("One. Two.", "One."), ("Read `a.b` now. Two.", "Read `a.b` now."), ("No stop", "No stop"),
                                 ("Do these:\n\n1. One.", "Do these:"), ("One.\nTwo.", "One."), ("a|b. c", "a\\|b.")):
            text = self.page({"page": OPERATIONS, "statement": statement, "builder_step": "B."}, OPERATIONS)
            self.assertEqual(index_rows(text)["operations/x-1.md"][-1], shown)

    def test_the_summary_of_an_entry_is_in_its_row_and_first_on_its_page(self) -> None:
        rule = {"page": "guide/gates.md", "scope": "s", "severity": "v", "population": "P.", "test": "Look. It fails when a.",
                "special_statuses": [], "constants": []}
        plain = {"page": OPERATIONS, "statement": "First. Two.", "builder_step": "B."}
        for entry, old in ((rule, "It fails when a."), (plain, "First.")):
            page, own = entry["page"], f"{entry['page'][:-len('.md')]}/x-1.md"
            target = own[len("guide/"):]
            for source in ("a.py:1:1", "unseen:a.py:1"):
                made = {**entry, "engine_source": source}
                without = self.page(made, own)
                self.assertEqual(index_rows(self.page(made, page))[target][-1], old)
                with_one = {**made, "summary": "The whole a|b rule."}
                self.assertEqual(index_rows(self.page(with_one, page))[target][-1], "The whole a\\|b rule.")
                self.assertEqual(self.page(with_one, own),
                                 without.replace("\n# x-1\n", "\n# x-1\n\nThe whole a|b rule.\n"))
                for absent in ("", " \n", None, 7, ["a"]):
                    made_absent = {**made, "summary": absent}
                    self.assertEqual(index_rows(self.page(made_absent, page))[target][-1], old)
                    self.assertEqual(self.page(made_absent, own), without)

    def test_the_index_pages_say_what_the_sentence_is(self) -> None:
        for page in ("index.md", "guide/readiness.md", "guide/gates.md"):
            text = " ".join(text_of(page).split())
            self.assertIn("a summary of the rule", text, page)
            self.assertIn("holds the whole rule", text, page)

    def test_the_sentence_of_a_rule_says_when_it_passes_or_fails(self) -> None:
        for test, shown in (("Look. Is it so? The row passes when it is.", "The row passes when it is."),
                            ("A row passes only with a name. Two.", "A row passes only with a name."),
                            ("One.\n\n1. Two.\n\nIt fails for each a|b.", "It fails for each a\\|b."),
                            ("One. It has no `pass` and never fails, so read it.", "One."), ("One failure fails it.",) * 2):
            entry = {"page": "guide/gates.md", "scope": "s", "severity": "v", "population": "P.", "test": test,
                     "special_statuses": [], "constants": []}
            self.assertEqual(index_rows(self.page(entry, "guide/gates.md"))["gates/x-1.md"][-1], shown)

    def test_an_id_that_is_no_file_name_is_refused(self) -> None:
        for entry_id in ("", "a/b", "../a", ".a", "a b", "a|b", "a\n", "\u00e9"):
            with self.assertRaises(ValueError, msg=ascii(entry_id)):
                self.page({"id": entry_id, "page": OPERATIONS, "statement": "S.", "builder_step": "B."}, OPERATIONS)

    def test_two_ids_with_one_path_are_refused(self) -> None:
        made = {"engine_source": "a.py:1:1", "statement": "S.", "builder_step": "B."}
        for first, second, page, is_refused in (("x-1", "x-1", OPERATIONS, True), ("x-a", "X-A", OPERATIONS, True),
                                                ("x-a", "X-A", "guide/readiness.md", False)):
            census = {"x": {"entries": [{**made, "id": first, "page": OPERATIONS}, {**made, "id": second, "page": page}],
                            "exclusions": []}}
            with self.subTest(second):
                if is_refused:
                    self.assertRaises(ValueError, guide.pages, SNAPSHOTS["sparse"], RULES, census)
                else:
                    self.assertIn("guide/readiness/X-A.md", guide.pages(SNAPSHOTS["sparse"], RULES, census))

    def test_an_example_with_a_long_run_of_backticks(self) -> None:
        example = {"fixture": "full", "steps": ["```` a"], "before": [], "expect": {}, "after": []}
        text = self.page({"page": OPERATIONS, "statement": "S.", "builder_step": "B.", "example": example},
                         "guide/operations/x-1.md")
        self.assertTrue("\n`````json\n" in text)

    def test_a_reason_with_a_bar_and_two_lines(self) -> None:
        row = rows(self.page({"no_place_here": "a|b\nc"}, COVERAGE), "id")[0]
        self.assertEqual(row[3], "a\\|b c")


class ExportTest(unittest.TestCase):
    @staticmethod
    def pages_for(snapshot: Snapshot) -> Files:
        return guide.pages(snapshot, RULES, CENSUS)

    def test_export_then_validate_is_clean(self) -> None:
        for name, package in PACKAGES.items():
            with self.subTest(name):
                out = Path(_TMP.name) / f"{name}-out"
                export.export_data(package, out, self.pages_for)
                report = validate.validate(out, package, self.pages_for)
                # `hostile` gives two notes: a note is no finding, and the code stays 0
                self.assertEqual((report.code, report.findings), (0, []))

    def test_a_changed_count_in_the_statistics_is_found(self) -> None:
        out = Path(_TMP.name) / "changed"
        export.export_data(PACKAGES["full"], out, self.pages_for)
        page = out / "index.md"
        old = page.read_bytes()
        new = re.sub(rb"(\(data/[a-z_]+\.md\) \| )\d+", rb"\g<1>999", old, count=1)
        self.assertFalse(new == old)
        page.write_bytes(new)
        self.assertEqual(validate.validate(out, PACKAGES["full"], self.pages_for).code, 1)


if __name__ == "__main__":
    unittest.main()
