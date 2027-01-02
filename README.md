# Asset index

One file, [index.json](index.json), that lists every asset we publish: its newest version, thumbnail, tags, recipes, clothes, common sizes and what it fits. Programs can read it to browse everything without downloading any repositories.

```
https://raw.githubusercontent.com/StoryUniverseStudio/asset-index/main/index.json
```

## What each entry holds

Everything is under `assets`, by repository name.

| Field | Meaning |
|---|---|
| `source`, `version` | Which repository, and its newest version |
| `asset` | The address of its full `asset.json`, at that version |
| `title`, `description`, `type`, `tags` | What it is |
| `thumbnail` | The address of a square picture |
| `offers` | What you can append or link, and from which file. An action also has its slots, frames and speed |
| `presets` | Common sizes of a model, as settings |
| `movement` | Which settings move something |
| `provides`, `needs` | What it fits, for things that fit each other |
| `specifications` | The specification files that `provides` names, each with its address, its size and its Git blob ID |
| `recipes` | For assets put together from others. Each has a `path`, such as `saddlebags/Full saddlebags, on a horse.json`, the recipe's address, the versions it can make, and its `file_list` |
| `file_list` | The address, size and SHA-256 checksum of the list that names every file the recipe needs |
| `garments` | For clothes. Each has a `path`, such as `t-shirt/T-shirt`, which is what an outfit's `wears` calls it, its name and the address of its file |

`native_files`, beside `assets`, lists the files that someone needs to open each asset that isn't built from a recipe. It goes by repository name, then version. Each version has its Git `tree` and its `files`, with `path`, `size` in bytes and `sha`, which is the file's Git blob ID. It covers `asset.json`, Blender files, garment files and maps, for the newest version and for every version it opens with.

Fields are left out when an asset has nothing for them. The fields from `presets` to `needs` are explained in [Asset format](https://github.com/StoryUniverseStudio/asset-format), which also builds the recipes.

**Use the addresses as they are.** GitHub changes some characters in the names of attached files, so an address made from a recipe's name can be wrong.

## Making it again

`python3 make_index.py` needs Python 3.9 or later and the `gh` command. It reads only what is on GitHub, checks that each file list really names its recipe, and stops without writing if anything is missing. `--check` says what is out of date.

## Made with AI assistance

This was made with AI assistance, using **Claude Opus 5.6** by [Anthropic](https://www.anthropic.com/) (model ID `claude-opus-5-6`) in [Claude Code](https://claude.com/claude-code). A person directed the work.

## Licence

[CC0 1.0 Universal](https://creativecommons.org/publicdomain/zero/1.0/). The full text is in [LICENSE](LICENSE). Each asset's own repository gives its licence, which is CC0 too.
