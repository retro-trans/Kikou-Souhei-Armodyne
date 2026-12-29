# Kikou Souhei Armodyne — translation project

English fan translation and tools for **Kikou Souhei Armodyne** (機甲装兵アーモダイン) on PlayStation 2, Japanese edition (**SCPS-15114**). It is a tactical game by Omiya Soft and Sony Computer Entertainment, released only in Japan.

![Kikou Souhei Armodyne English translation patch, with the original Japanese PS2 cover](assets/social-preview.jpg)

## Contribute

All of the text is in English, but no human has proofread it yet, and most later missions have not been played to the end. What would help most:

- **Proofreading**, with or without Japanese. Some [name spellings](docs/coverage.md#uncertain-readings) also need a second opinion.
- **Playtesting** from the mission Pursuit onward, and on a real PlayStation 2.
- **Bug reports** with the patch version, the mission or menu, and a screenshot.

Join pow's Discord: **[discord.gg/nZBZfTDfCP](https://discord.gg/nZBZfTDfCP)**

## Play it

The latest release is **[v0.8.0](https://github.com/retro-trans/Kikou-Souhei-Armodyne/releases/tag/v0.8.0)**, the first public patch.

It covers the story, battles, menus, database and the in-game manual, and adds English subtitles to the opening and ending movies.

### Apply

The easiest way is [Retro Trans](https://github.com/retro-trans/retro-trans-tools/releases/latest):

1. Open Retro Trans and click **Refresh catalog**.
2. In **Automatic**, select your Japanese ISO. The app should recognize it as *Kikou Souhei Armodyne*.
3. Leave the target on **Latest**, choose a new file name and click **Patch**. The app downloads the patch and checks the result.

To patch by hand, download the patch for your disc:

| Platform | Edition | Required input | Patch |
|---|---|---|---|
| PS2 | Japanese (SCPS-15114) | Untouched Japanese ISO | [`Armodyne_EN_v0.8.0.xdelta`](https://github.com/retro-trans/Kikou-Souhei-Armodyne/releases/download/v0.8.0/Armodyne_EN_v0.8.0.xdelta) |

Apply it with [xdelta3](https://github.com/jmacd/xdelta-gpl/releases):

```sh
xdelta3 -d -s "Kikou Souhei Armodyne (Japan).iso" Armodyne_EN_v0.8.0.xdelta Armodyne_EN_v0.8.0.iso
```

| File | Size in bytes | SHA-1 |
|---|---|---|
| Japanese ISO | 2,144,141,312 | `3353684fc67641cfea1a08ba73799d039946d800` |
| Patch | 104,950,297 | `21392564273923dac32540803a64dfaa2c7f02ca` |
| English ISO | 2,144,141,312 | `bbe45dcf76f985a27e3983f5fff94d8b2b1af695` |

SHA-256 values are in the release's [build manifest](https://github.com/retro-trans/Kikou-Souhei-Armodyne/releases/download/v0.8.0/BUILD-MANIFEST.json).

If your copy is a CHD, extract it to an ISO first.

**Start the new ISO fresh and load a memory card save.** Emulator save states from another version do not work. Saves from the Japanese version are untested.

The patch has been tested in PCSX2 only. The [hardware notes](docs/hardware_notes.md) list what could matter on a real console.

## Translate it

You can correct the English, or use the same tools for another language. You need Windows, Python 3.11, FFmpeg on your PATH and your own copy of the game.

1. Name your Japanese ISO `Kikou Souhei Armodyne (Japan) [PS2].iso` and put it in the project folder.
2. Install the Python packages and build the English disc once. This checks your ISO, extracts what the tools need, and redraws the pictures and both movies.

```sh
py -3.11 -m pip install pillow numpy opencv-python capstone keystone-engine
py -3.11 tools/prepare.py --all
```

3. Edit the English in `work/translation/en/`. Then rebuild and check:

```sh
py -3.11 tools/build.py --out work/build/en.iso
py -3.11 tools/verify.py work/build/en.iso
```

`verify.py` must end with `PASS`. The codes used in the text, such as `{1}` for the captain's name and `|` for a new page, are explained at the top of [`tools/layout.py`](tools/layout.py).

Text inside pictures and movies needs its own tool before the rebuild:

| Text files | Tool |
|---|---|
| `pages_man*.txt`, `pages_glo.txt` | `tools/manual.py` |
| `pages_db*.txt`, `pages_log.txt` | `tools/pages.py` |
| `movie_2.txt`, `movie_3.txt` | `tools/movie.py 2`, `tools/movie.py 3` |

## What is here

| Path | Contents |
|---|---|
| [`work/translation/en/`](work/translation/en/) | The English text: script records, manual and database pages, movie subtitles |
| [`work/glossary/names.json`](work/glossary/names.json) | Names and terms |
| [`work/ui/`](work/ui/) | Labelled screenshots and coordinates of the game's screens |
| [`tools/`](tools/) | Extraction, build, checking, picture, movie and debugging tools |
| [`docs/coverage.md`](docs/coverage.md) | What is translated, what stays Japanese and what has been played |
| [`docs/debug_tools.md`](docs/debug_tools.md) | Every tool, with useful addresses in the program |
| [`docs/file_formats.md`](docs/file_formats.md) | How the disc and its files are laid out |
| [`docs/hardware_notes.md`](docs/hardware_notes.md) | Changes that could matter on a real console |
| [`BASE_RULES.md`](BASE_RULES.md) | Working rules for the translation |
| [`CHANGELOG.md`](CHANGELOG.md) | What changed in each version |

There is no disc image, extracted game data or Japanese script here. `prepare.py` reads those from your own disc.

## Using these tools

Run them from the project folder. These work once `prepare.py` has run:

```sh
py -3.11 tools/tr.py stat                          # translated records per group
py -3.11 tools/menus.py                            # menu entries against the width of their box
py -3.11 tools/coverage.py work/build/en.iso       # Japanese text left on the disc
py -3.11 tools/strip_jp.py --check                 # run before a commit: no Japanese sentences
```

The playtest tools use the [headless PCSX2 fork](https://github.com/headless-emu/pcsx2) and expect it in `E:\Projects\PCSX2`. Change that path at the top of the tool if yours is elsewhere. See [the tool guide](docs/debug_tools.md).

## Do not sell this

This patch is free. Do not sell it, and do not sell or share pre-patched discs or images. Bring your own copy of the game.

This is an unofficial fan translation. The game belongs to its rights holders.

## Credits

| Role | |
|---|---|
| Project lead | pow |

An AI model, Claude by Anthropic, did the translation, the tools and the testing in PCSX2 so far.

Omiya Soft and Sony Computer Entertainment made the original game. The project also uses Retro Trans, FFmpeg, xdelta3, Capstone, Keystone and PCSX2. The cover in the preview comes from [libretro-thumbnails](https://github.com/libretro-thumbnails/Sony_-_PlayStation_2).

## Status

- **Text:** 9,793 of 9,836 records are in English. The other 43 are letter tables, mostly for the name-entry screen.
- **Pictures and movies:** 156 manual pages, 178 database and log pages, the title screen and the battle graphics are redrawn. The small sample screenshots inside the manual are still Japanese.
- **Played to victory:** missions 1 to 3, Alhali City, Reinforcement Orders and Valley of Shadows.
- **Short runs only:** all 79 mission scripts start and run without a crash.
- **Not tested yet:** later missions to the end, a full playthrough and a real PlayStation 2.

### Human proofreading

None yet. The whole script was checked against the Japanese, but only by the AI model that translated it.

See the [coverage report](docs/coverage.md) and the [changelog](CHANGELOG.md) for details.
