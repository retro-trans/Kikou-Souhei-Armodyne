# Coverage report, build 0.1.2

Source: *Kikou Souhei Armodyne* (Japan), SCPS-15114, PlayStation 2. Target language: English.
Translation coverage and playtest coverage are separate things and are listed separately.

## Translation

### Text records

| Group | Where | Records | English | Kept |
|---|---|---:|---:|---:|
| Story scenes, member talk, help, traits, names of recruits | 7_20 | 2,967 | 2,967 | 0 |
| Database of missions, people, machines, weapons, parts, arts | 6_36 | 2,418 | 2,418 | 0 |
| Battle cries and voices | 8_db | 826 | 826 | 0 |
| Mission scripts | pack-0 files 000d-00cf | 2,680 | 2,680 | 0 |
| Names of database pages | 7_10 | 172 | 172 | 0 |
| Battle mode rules and maps | bank 000b | 113 | 113 | 0 |
| Menus and system messages | program file | 660 | 617 | 43 |
| **Total** | | **9,836** | **9,793** | **43** |

The 43 kept records are not messages: the kana and full-width letter tables behind the name-entry screen, and a character table.
The Kana and Kanji pages of the name-entry screen still work; the ABC page now comes first.

### Text in pictures and movies

| Asset | Count | State |
|---|---:|---|
| Manual pages | 156 | Text redrawn in English. The small sample screenshots inside them still show Japanese menus (see below) |
| Database pages and captain's log | 178 | Redrawn in English |
| Title logo and buttons, stat icons, battle panels, headings | 9 files | Redrawn in English |
| Opening movie, ending movie | 2 | Burned-in Japanese subtitles removed, English subtitles drawn |

### Japanese left on purpose

| What | Why |
|---|---|
| Sample screenshots inside manual pages | About 10-pixel lettering in shrunken pictures; the numbered explanations beside them are in English |
| Team labels in the map files (157 runs) | Nothing in the game loads them |
| Developer menu in pack-0 file 000d and one word in 7_20 | Cannot be reached in the released game |
| Decals and signs on models too small to read | Decoration |
| 5,363 old strings that are still in the files | Nothing points to them any more; the English text sits elsewhere |

`py tools/coverage.py ISO` reproduces the scan: 12,411 Japanese runs in the original text files, 5,547 still present as bytes, 184 of them not explained by "unreachable". Those 184 are the rows above and the 19 keyboard tables.

### Review

- Accuracy: all 40 working pages of the script were read line by line against the Japanese by the translator (an AI model). No human reviewer has read it yet.
- Editorial and proofreading: names, terms and spelling were checked over the whole corpus (218 names, no doubled words, no spacing slips), and scenes were read again in the running game.
- Build checks: every record is read back from the finished disc and compared; 10,249 references, control codes, glyphs, line widths and page counts are checked.

### Uncertain readings

The game gives most names only in katakana, so their Latin spelling is a choice. These are worth a second opinion:

- **Credits**, readings of kanji names without a source: Kekkairou (傑怪老), Yoshinori Ishiyama, Atsuhito Watanabe, Takafumi Fujisawa, Tomikazu Kirita, and the family names Hamada and Higuchi.
- **Characters**: Mulk and Lur Xecran, Baldus Voct, Fary Rin, Aron Leve, Nami Syura, Myce Gary, Ray Balavia, Mebyss Darel, Albaro Banza, Diff Maguit.
- **Places**: Korat, Anadol, Bakhusk, Mongolo, Suard Base.

## Playtest

All runs were made in the headless PCSX2 fork, with cold boots and ordinary memory card saves unless noted.

**Played from start to finish**
- Title, opening movie, name entry and missions 1 to 3 (0.1.0).
- Alhali City and Reinforcement Orders, won (0.1.0). Valley of Shadows, won on 0.1.1.
- One Battle mode match, AI against AI, with a saved team: result, record, save.

**Used in the game**
- Setup and Mission Prep: Member Rooms, sub-members, veterans, discharge, Hangar and equipment, Supply (every category), recruiting, Stock, training with results, Talk, Mission Info, Database (all sections), Settings, manual with its links.
- World map, headquarters scenes, tutorials.
- Save, overwrite, load, Suspend and both ways to go on from it, Retry; team save and load.

**Checked in short runs only**
- All 79 mission scripts (000e-005c): each was started in place of mission 2 in a private test image and run for 45 button presses. No crash or freeze, and no Japanese or cut-off text in the pictures looked at (three per script, a few scripts in full). This shows the openings, not what happens later in a mission. The sweep ran on a build made before the last four fixes; five scripts (10, 2f, 49, 55, 5c) were run again on the final build.
- Final battle: opening and victory scenes. Ending movie: its first half, in the game's own player.

**Not tested**
- Pursuit, Stanovoy Laboratory and every later mission played to victory, and the route branches between missions.
- A complete playthrough with one save.
- Human against human battles, and battles with a loaded player team other than the one above.
- Saves made with the Japanese disc.
- A real PlayStation 2.
