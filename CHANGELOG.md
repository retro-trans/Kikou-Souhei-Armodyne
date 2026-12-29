# Changelog

## 0.8.0 (2026-12-29)

First public release. The same game image as 0.1.2, byte for byte, under a new version number. 0.1.2 was public for a short time and is withdrawn.

## 0.1.2 (2026-12-28)

Two manual pages that 0.1.1 did not redraw. Everything else in the game is the same as in 0.1.1.

- Manual, Arts: "Comrades Power" is now "Comrade Power" here too.
- Manual, Veterans: the highlight of the "sub-members" link sits on the words again.
- New tool `tools/prepare.py`: makes all working files from a disc image. A build from a fresh copy of this repository gives the same disc, byte for byte.
- New tool `tools/social_preview.py`: draws the picture for the GitHub page.

## 0.1.1 (2026-12-28)

Fixes from a playtest: Alhali City, Reinforcement Orders and Valley of Shadows won, and the menus open by then.

- Sortie rules now read "[S] banned" instead of "[S]No", on the mission list, in Mission Info and in the Battle mode rules.
- "Drop Mission": its help line and its question now also say "Drop".
- "Can't sortie: No pilot. No weapon." is punctuated; the two reasons ran together.
- The art "Comrades Power" is now "Comrade Power", also in its art book.
- Manual: the "Management" labels on the Contents page fit their buttons, and a line on the Veterans page no longer touches the heading below it.
- "Can't sortie: [S] N/G" now reads "[S] banned."
- Save list: the mark of a suspended mission was hidden under the mission name. It now reads "Susp." and the name starts 8 pixels further right.
- Results screen: a thin line of leftover marks from the Japanese heading is gone.
- New test tool `tools/ptest.py`: plays from a live emulator session, reads conversations and runs battle turns.

## 0.1.0 (2026-12-28)

First complete build.

### Translation
- All 9,793 translatable text records in English: story, member talk, battle cries, missions, menus, help, database.
- 156 manual pages, 178 database and log pages, the title screen and the battle graphics redrawn in English.
- English subtitles in the opening and ending movies.
- Glossary of names and terms in `work/glossary/names.json`.

### Engine
- Variable-width text everywhere, one-byte Latin text and a new string pool, so lines are no longer limited by the length of the Japanese.
- Dialogue wraps by whole words, also when a long captain's name makes a line longer.
- Name entry opens on the ABC page; 10 letters each for given name and family name. Saves with such names load correctly.
- Recruits are named "X. Miller"; the memory card browser shows "ARMODYNE" and the captain's name.
- Menus, turn-order tags and battle labels resized for English.

### Fixed during testing
- A dialogue line with a long name could disturb the spacing of all later lines.
- Silent lines ("......") and the ranges in the mission info ("4-6", "2-3 times") were still Japanese.
- Refund prices ran into the text of the "Deploy" and "Equip" choices.
- "No space" now reads "Not for space".
- Loading a suspended mission crashed the game: its two choices were lost behind a pooled question. All places that join texts now copy the full text.
- The grade icons (M, N, E) of machines and weapons were shifted by one or missing, and the songs in the Battle mode BGM list were shifted by one. Lists that go on with untranslated items are now rebuilt to their real end, and `verify.py` checks this.
- "Name and finish the team" and "Choose from the veterans" were cut off in their menus; shortened.
- The saved-team list ran under its scroll bar.

### Tools
- Extractor, builder, verifier, coverage scan, width checks, page and movie tools, headless replay, a crash finder, a mission script selector for private tests and other debugging helpers. See `docs/debug_tools.md`.

### Known limits
- Tested in PCSX2 only, not on a console.
- Later missions have been checked in short runs, not played through. See `docs/coverage.md`.
