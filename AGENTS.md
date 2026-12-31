# Asset index: notes for AI agents

`index.json` lists every published asset. `README.md` explains its fields.

- **Never edit `index.json` by hand.** Run `python3 make_index.py` after releasing any asset, then commit and push. It takes under a minute.
- **It has no versions or tags.** The newest one on `main` is always the right one. To pin something, use the version inside an entry.
- **It stops if a recipe has no file list,** or if an `asset.json` doesn't match its tag. Fix the release, not the index.
- **Changing what a field means** breaks programs that read it. Add a new field, or raise `index` at the top.
