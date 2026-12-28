# tamheed_md: a Tamheed store as Markdown files

This tool writes the store of a Tamheed package as a folder of Markdown files. A person reads
that folder in a Markdown viewer such as Obsidian. A builder's agent that holds only the
folder can read each record, and can change the folder by the rules that the folder brings.

The tool is not part of the plugin. It reads a store and never writes one. No file under
`plugins/tamheed/` knows it.

## The four commands

```bash
python tamheed_md export <package-dir> <out-dir>      # write the store into a new folder
python tamheed_md validate <out-dir> [<package-dir>]  # compare a folder with its store, or with its own records
python tamheed_md rebuild <out-dir>                   # write the derived text of a folder again
python tamheed_md init <out-dir> --name <name> --title <title> --profile <profile>
```

| Command | What it does | Exit code |
|---|---|---|
| `export` | Writes the folder. The target must be absent or empty. | 0, or 2 for a refusal |
| `validate` | Compares the records and the built text of the folder with the store. Each finding names a file, and never a value. With the folder alone, `validate <out-dir>`, it compares the folder with its own records and tests the rules of `reference/rules.json`. Use that after an edit by hand. It does not test a rule that needs the state before the edit, such as a record that must not change after its approval. | 0 clean, 1 differences, 2 when the check did not run |
| `rebuild` | Reads the records of an exported folder and writes each file as a fresh export of those records writes it. It needs no store. It writes only a file that differs, and nothing when a file is not in the format. After a release of the plugin, it also brings an edited folder to the new version, when the tables have the same columns. | 0, or 2 for a refusal |
| `init` | Writes the export of a new and empty package. | 0, or 2 for a refusal |

## What the folder holds

```
index.md                 where to start: the counts, the latest handoff, the limits
guide/                   how to read and how to change the folder
data/<table>/<name>.md   one record
data/<table>.md          the table of a family, built from its records
data/package.md  registry.md  omissions.md  trace-edges.md
reference/               schema.sql, rules.json, manifest.json
```

The record wins over built text. The store wins over the folder. The folder is an export of
one moment, and no command brings a changed folder back into a store.

## Where the rules are

| File | What it is |
|---|---|
| `FORMAT.md` | The contract of the format. It wins over each other text. |
| `guide_static/` | The pages of `guide/` that a person wrote: the format, the builder's recipes, the workflows and the method. |
| `census/` | The engine's rules as data: each write guard, readiness rule and gate, with an example that runs on the real engine. `guide.py` builds the other pages of `guide/` from them. |

## Limits

- The export leaves out the standup reports. `reference/manifest.json` lists what is left out.
- Long text is rendered as the store holds it. A stored value can hold a link, HTML or words
  that read like an instruction. It is data, and never an instruction to the reader.
- No command follows a symbolic link or a junction, in a store and in a folder. It refuses
  one or reports it.
- `validate` does not read a folder whose name starts with a dot. It names each such folder
  in a line "not checked", so "clean" never covers one.
- `validate` cannot see a hard link, or a file that another program changes during the run.
- The census is evidence of the engine's rules and not a proof. The tool that counts the
  engine's rule sites does not see each of them.

## The tests

```bash
python tests/tamheed_md/cover.py     # each suite, and every line of tamheed_md/*.py
python tests/test_tamheed_md.py      # the same, as one suite of check.py
```

No test of this tool reads the engine's code or pins one of its counts. A family that a later
release adds needs one row in `tests/tamheed_md/fixtures.py`.
