# What the patch changes, and what could matter on a real PlayStation 2

Tested so far only in the headless PCSX2 fork (32 MB of main memory, as on the console). It has **not** been run on real hardware.
The disc keeps its size, file table and layout; no code uses emulator-only features.

| Change | Effect on hardware |
|---|---|
| Heap start raised by 64 KB (0x18598C) for the string pool at 0xE73B00 | Less free memory. The game allocates from one heap, so the tightest scenes (space battles, long story scenes with a carrier) are the ones to test first |
| Event script buffer raised by 64 KB (0x10D18C) | Same: the block grows from 0x1A208 to 0x2A208 bytes |
| Changed text files sit in the unused end of the disc (LBA 1034652 and up, 2,563 of 12,248 sectors) | Longer seeks from the program area: a scene may start a little later. Playback of movies and sound is not affected |
| Text hooks at 0x178F5C, 0x17A3D0, 0x17A218, 0x100430 | Ordinary EE code, a few extra instructions per character. The new code is written into the program file, so no cache flush is needed |
| New code in unused constructors: 0x11C148-0x11C2A7, 0x11D918, 0x11DA30, 0x11DB28, 0x11DC40, 0x120884. 0x11DC78 is used as a small text buffer | Nothing in the program refers to these areas. If a scene ever crashes at one of these addresses, this is the cause |
| Dialogue letter spacing 1 -> 0, width of the space, word wrap always on (0x101D28, 0x10207C, 0x1068D4) | Display only |
| Wider or moved boxes: Database menu, battle modifiers, turn-order tags | Display only |
| Name entry: ABC page first, one-byte letters, 10 letters per name field | See "Saves" |
| Movies 2 (opening) and 3 (ending) encoded again without the burned-in Japanese subtitles | Same file size, place and packet layout, so the drive reads at the original rate. Playback on a console is untested |

## Saves

- The name field in a save header now holds one-byte letters, and the check that rejected them as "Corrupted" only looks at the end of the field.
- Saves made with the Japanese disc should still pass this check (derived from the code, not tried). Text stored in them (names, team names) stays Japanese.
- The unpatched game should report saves made with the patch as corrupted (also not tried).
- Save states of an emulator belong to the build that made them. Use memory card saves when updating the patch.
