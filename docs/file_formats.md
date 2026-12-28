# File formats

**Disc.** The normal file system holds only the program and modules. Sector 590628 lists three packs (sector, size): pack 0 (files), pack 1 (voices and music), pack 2 (movies). Pack 0 begins with 0x74F pairs (offset, size), encrypted with a pseudo-random sequence (seed 0). `tools/armo.py` reads and writes all of this, including the compressed files.

**Banks.** Pack-0 files 6, 7, 8, 0xA and 0xB are banks: a table of 24-bit big-endian offsets, then the entries. The game copies entries with 16-byte moves, so **each entry must keep its offset modulo 16**. A bank that ignores this hangs the game.

**Text.** Shift-JIS with control codes: 03 name, 07 wait for a button, 08 colour, 0B / 0C / 0D right / centre / left, 0E font, 17 / 18 position. `tools/layout.py` describes the notation used in the translation files.

**Long strings.** Text in fixed-size places that is too long becomes `10 hi lo`, a number in the string pool that is loaded behind the font. The code is a jump, not an insert: text that the game appends after it is lost. The game joins texts with strcpy, so the 33 joining calls (`JOINS` in build.py) go through a copy that expands the code.

**Lists in the program file.** Items are read by number, one after another with a single zero between them. Padding inside a list makes an empty item and shifts all later ones; only the end may be padded.

**Pictures.** A run of 16-byte entries: 24-bit offset from the entry itself, flags (0x80 on the last), width, height, bits per pixel, 0x20, number of colours, 4 zero bytes. The palette (32-bit colours) comes first, then the pixels.

**Manual links.** Bank 6 entry 0x32: for each page a list of rectangles with their target page.

**Movies.** MPEG-2 program streams. The English versions keep the size, the audio, the pack headers and the position of every key frame.

**Saves.** 0x80-byte header (checksum, size, type, version, captain's name at +0x10, place, date), then the data.
