# Debug and build tools

Python 3.11 with Pillow, NumPy, OpenCV, Capstone and Keystone; FFmpeg on PATH for the movies. Run everything from the project folder.
Tools that start the game use the headless PCSX2 fork in `E:\Projects\PCSX2\pcsx2-gsrunner`; it opens no window and plays no sound.

## Everyday commands

| Command | What it does |
|---|---|
| `py tools/prepare.py [--all]` | Run once: checks your disc image and extracts everything the other tools read. `--all` also redraws the pictures and movies and builds `work/build/en.iso` |
| `py tools/build.py --out work/build/en.iso` | Builds the English disc (updates an existing build in place). `--baseline` rebuilds every text file with the original text, `--only 7_20,ev` builds part of it |
| `py tools/verify.py work/build/en.iso [--text \| --disc]` | Re-extracts the disc and compares every record, picture and movie with what the build meant to write. `--disc` also proves that nothing else on the disc changed |
| `py tools/coverage.py ISO [--list] [--all]` | Compares the Japanese runs of the original and the built text files; what is left is explained in `docs/coverage.md` |
| `py tools/menus.py` | Every fixed-width menu box in the program against its widest English entry |
| `py tools/tr.py show \| add \| stat` | Look at, add and count translations |
| `py tools/term.py WORD…` | Where a Japanese term occurs and how it was translated |
| `py tools/social_preview.py [COVER]` | Draws `assets/social-preview.jpg` for the GitHub page |
| `py tools/strip_jp.py` | Run before a commit: no Japanese script text may be committed |

## Pictures and movies

| Command | What it does |
|---|---|
| `py tools/texscan.py OUT.png PATTERN… [new]` / `list PATTERN…` | Finds every picture inside a file, also those embedded in scenes |
| `py tools/art.py` | Title logo and buttons, stat icons, battle panel, victory/defeat, team and results headings |
| `py tools/manual.py [IDS]` | The 156 manual pages and their link table |
| `py tools/pages.py [IDS]` | Database pages and the captain's log |
| `py tools/movie.py N [--shots F,F] [--mux]` | Movies 2 (opening) and 3 (ending): removes the Japanese subtitles, draws the English, encodes, puts the stream back |

## Running and inspecting the game

| Command | What it does |
|---|---|
| `py tools/replay.py ISO OUTDIR SCRIPT [STATE]` | Plays a list of `step N buttons`, `shot NAME`, `save NAME`. Set `ARMO_CARD=DIR` to keep a memory card between runs; otherwise the card is thrown away |
| `py tools/ptest.py serve RUN CARD PORT [ISO]` | Live session for a playtest. Then `py tools/ptest.py RUN NAME . "macro" --port PORT` plays one step and saves pictures, inputs and a checkpoint in `RUN/raw/NAME`. The macro words (buttons, `talk:`, `go:`, `at:COL,ROW`) are explained at the top of the file |
| `py tools/auto.py ISO STATE OUT CYCLES "cross:20 circle:120!"` | Repeats a button macro and makes a contact sheet |
| `py tools/hot.py OLD.iso NEW.iso STATE OUT` | Carries a save state to a newer build by writing the changed program bytes into memory. Lists the game unpacked at boot stay old, so labels can look shifted; confirm with a fresh boot |
| `py tools/devmenu.py IN.iso OUT.iso 1e 49` | Private test copy in which mission script 1e is replaced by 49. With the `lanka` card this starts any mission script within a minute. Never distribute it |
| `py tools/uimap.py SHOTDIR` | Labelled screenshots and coordinates in `work/ui` |
| `py tools/dbg.py ISO STATE stack \| mem ADDR LEN \| bp ADDR [N]` | Return addresses, memory, breakpoints with registers |
| `py tools/crash.py ISO STATE [BUTTON]` | Lists the last functions entered before the game dies after a button press |
| `py tools/range.py START END` / `mips.py refs ADDR` / `mips.py callers ADDR` | Disassembly and cross references |
| `py tools/sheet.py OUT COLS SCALE img…` | Contact sheet |

**Finding a line you see on screen:** search the English text in `work/translation/en/*.en.json`. The key is the record ID, `file:offset`. `script.json` gives the kind of record, the speaker and every place that points to it.

## Addresses (SCPS_151.14; file offset = address - 0xFF000)

| Address | Meaning |
|---|---|
| 0x101978 | next character of a text object (follows the string stack) |
| 0x101C4C | draw one character; 0x101D28 is the line-break decision |
| 0x1068D4 | dialogue: next letter of the typewriter (hook to 0x120884, which looks ahead one word) |
| 0x101DC4 | end of a line: alignment, line height |
| 0x1017C8 | width of a character |
| 0x178F44 | read one character (hook at 0x178F5C) |
| 0x17A444 | formatted print into a buffer (hooks at 0x17A218 and 0x17A3D0) |
| 0x1791B4 | append text in two-byte letters |
| 0x17AC00 | script interpreter |
| 0x109D68 | set the width and row height of a list box |
| 0x10A9D8 | fill a list box from a table (12-byte entries: text, value, help text) |
| 0x110800 / 0x110A24 | build / check a save header |
| 0x139BC4, 0x13A4F4 | resting places of the turn-order tags and the battle modifier labels |
| 0x11D9A4, 0x11DBB4 | given name and family name fields |
| 0xE73B00 | English string pool (after the font data) |

Text object: +4 left, +6 top, +8 right, +0xA bottom, +0xC x, +0xE y, +0xC20 characters on the line, +0xC24 position after the last space, +0xC38 alignment (bit 0 word wrap, bit 2 centre, bit 3 right), +0xC42 fixed-width flag.

Code added by the patch lies in constructors and destructors nothing refers to: 0x11C148-0x11C2A7, 0x11D918, 0x11DA30, 0x11DB28, 0x11DC40, 0x120884 (word wrap of dialogue). Do not use these areas for anything else.

## Limits

- There is no hot reload. A save state keeps the old program and the text that was already loaded; pictures and text loaded later come from the disc. After a change to the program, start from a fresh boot or from a memory card save.
- Save states are only valid for the build that made them. Memory cards that work with every build, in `work/build/cards` (use a copy with `ARMO_CARD`): `team` (veterans and a saved Battle mode team), `lanka` (slot 1, before mission 2), `world4` (slot 3, world map before the first GUCF mission), `alhali` (slot 2, setup of that mission).

## Mission scripts

The script of a mission is pack-0 file 000e and up: 001e is mission 2, 002b Alhali City, 0049 the final battle. 000d is the developers' script selector; the released game never opens it.
