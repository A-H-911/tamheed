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
            page = entry.get("page", NOT_HERE)
            with self.subTest(entry["id"]):
                if page in STATIC:
                    self.assertNotIn(page, PAGES["full"])
                elif "no_place_here" in entry and "statement" not in entry:
                    self.assertTrue(f"`{entry['id']}`" in text_of(page))
                    self.assertTrue(entry["no_place_here"] in text_of(page))
                else:
                    part = section(text_of(page), entry["id"])
                    for key in ("statement", "builder_step", "no_place_here", "population", "test", "no_example"):
                        self.assertTrue(entry.get(key, "") in part, key)

    def test_a_rule_shows_each_of_its_facts(self) -> None:
        for entry in entries():
            if "special_statuses" not in entry:
                continue
            part = section(text_of(entry["page"]), entry["id"])
            with self.subTest(entry["id"]):
                for key in ("scope", "severity", "engine_source"):
                    self.assertTrue(f"`{entry[key]}`" in part, key)
                for item in entry["special_statuses"]:
                    self.assertTrue(item["status"] in part and item["condition"] in part)
                for item in entry["constants"]:
                    value = item["value"]
                    shown = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
                    self.assertTrue(item["name"] in part and shown in part, item["name"])

    def test_each_run_example_is_beside_its_rule(self) -> None:
        for entry in entries():
            page = entry.get("page", NOT_HERE)
            if "example" not in entry or page in STATIC:
                continue
            with self.subTest(entry["id"]):
                bodies = without_fences(section(text_of(page), entry["id"]))[1]
                self.assertTrue([json.loads(body) for body in bodies] == [entry["example"]])

    def test_a_family_page_holds_the_entries_that_name_the_family(self) -> None:
        for family in RULES["families"]:
            text = text_of(f"guide/families/{family['table']}.md")
            for entry in entries():
                named = family["table"] in entry.get("families", ()) and "page" in entry
                self.assertEqual(text.count(f"\n### {entry['id']}\n"),
                                 int(named or entry.get("page") == f"guide/families/{family['table']}.md"),
                                 f"{family['table']}: {entry['id']}")

    def test_each_write_recipe_ends_with_the_two_steps(self) -> None:
        for page in [OPERATIONS, *(f"guide/families/{family['table']}.md" for family in RULES["families"])]:
            for entry in entries():
                if "families" not in entry and entry.get("kind") != "sql_write" or entry.get("page") != page:
                    continue
                recipe = re.split(r"\n\*\*(?:Example|No example)\.", section(text_of(page), entry["id"]))[0].rstrip()
                *_, rebuild, check = recipe.split("\n")
                target = posixpath.relpath("guide/format.md", posixpath.dirname(page))
                with self.subTest(entry["id"]):
                    self.assertTrue(rebuild.startswith("1. Rebuild") and f"({target}#The%20rebuild%20rule)" in rebuild)
                    self.assertTrue(check.startswith("2. Check") and f"({target})" in check)

    def test_an_operation_that_only_reads_has_no_write_steps(self) -> None:
        read = self.operations({"id": "x-entity_query"})
        write = self.operations({"id": "x", "families": ["*"]})
        self.assertNotIn("1. Rebuild", section(read, "x-entity_query"))
        self.assertIn("1. Rebuild", section(write, "x"))

    @staticmethod
    def operations(entry: dict) -> str:
        """Give the page of the operations for a census with one made-up entry."""
        made = {"engine_source": "a.py:1:1", "page": OPERATIONS, "statement": "S.", "builder_step": "B.", **entry}
        return guide.pages(SNAPSHOTS["sparse"], RULES, {"x": {"entries": [made], "exclusions": []}})[
            OPERATIONS].decode("utf-8")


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
                    self.assertEqual(engine_source, f"`{item['engine_source']}`")
                    if "page" in item:
                        anchor = "" if item["page"] in STATIC else f"#{quote(item['id'], safe='')}"
                        self.assertEqual(links(place), [posixpath.relpath(item["page"], "guide") + anchor])
                    else:
                        reason = item.get("no_place_here", item.get("reason", ""))
                        self.assertTrue(place.replace("\\|", "|") == " ".join(reason.split()))

    def test_it_says_what_the_count_is(self) -> None:
        self.assertIn("evidence and not proof", text_of(COVERAGE))


class FamilyPageTest(unittest.TestCase):
    def test_each_family_has_its_page_on_each_fixture(self) -> None:
        expected = {f"guide/families/{family['table']}.md" for family in RULES["families"]}
        for name, pages in PAGES.items():
            self.assertEqual({page for page in pages if page.startswith("guide/families/")}, expected, name)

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
            wanted = {page for page in PAGES[name] if page.startswith("guide/")} | STATIC
            self.assertEqual(wanted - found, set(), name)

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
                        self.assertEqual(anchor, quote(unquote(anchor), safe=""), f"{name}: {page}")
                        self.assertIn(unquote(anchor), headings[name, path], f"{name}: {page} to {path}")

    def test_the_set_of_pages(self) -> None:
        single = {"index.md", NOT_HERE, COVERAGE, OPERATIONS, "guide/gates.md", "guide/readiness.md"}
        self.assertEqual({page for page in PAGES["full"] if not page.startswith("guide/families/")}, single)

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
                          "no_example": "None."}, "guide/gates.md")

    def test_the_forms_of_a_constant(self) -> None:
        for value, shown in (("a", "`a`"), ("A `b` c.", "A `b` c."), ("<`>", "`` <`> ``"), ("`a`", "`` `a` ``"),
                             (7, "`7`"), (["a", 1], '`["a", 1]`'), ("a\nb", '`"a\\nb"`')):
            self.assertTrue(f"\n- **c.** {shown}\n" in self.rule(value), ascii(value))

    def test_an_operation_that_no_group_takes_stays_on_the_page(self) -> None:
        text = self.page({"page": OPERATIONS, "statement": "S.", "builder_step": "B.", "kind": "tool"}, OPERATIONS)
        self.assertIn("S.", section(text, "x-1"))

    def test_an_example_with_a_long_run_of_backticks(self) -> None:
        example = {"fixture": "full", "steps": ["```` a"], "before": [], "expect": {}, "after": []}
        text = self.page({"page": OPERATIONS, "statement": "S.", "builder_step": "B.", "example": example}, OPERATIONS)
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
                self.assertEqual(validate.validate(out, package, self.pages_for), validate.Report(0, []))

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
