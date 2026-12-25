# Moms Phone

A simple home screen for an Android phone: a clock, big tiles for a few chosen apps, and ad-free games. Made for a parent, looked after by family.

- `app/`: the Android app (`com.axiomaticroute.homescreen`).
- `content/`: the tiles (`layout.json`), icons and games. It is built into the app, and phones also download newer versions from this folder on `main`.
- `content/games/index.html`: the Games page. Each game is one line in its `GAMES` list, so nothing is deeper than Games, then the game.
- `tools/solitaire_deals.js`: finds Solitaire deals that can be won. `tools/solitaire_test.py` plays Solitaire and reports errors.
- `tools/jigsaw_pictures.py`: paints the jigsaw pictures. `tools/jigsaw_test.py` plays jigsaws and reports errors.
- `tools/check_verses.py`: checks the word-search verses against a King James text. `tools/word_search_test.py` plays the word search and reports errors.
- `content/games/coloring/pictures.js`: the coloring pictures. `tools/coloring_test.py` colors them and reports areas that are too small.
- Each game has its own folder in `content/games/`, its own test in `tools/<game>_test.py`, and often a level maker or checker beside it. All games save under one localStorage key each. Never change a saved format or reorder levels without reading old saves.
- Songs come from one shared Google Drive folder. Each folder inside it is an album, one level deep, ordered by file name. Its link is entered in Family settings, stays on the phone, and must never be put in this repository. Neither may the songs.
- Family photos for Jigsaw and Memory Match are chosen in Family settings and kept in the app's private storage. Games read them from `/photos/list.js` and `/photos/<id>.jpg`, which exist only inside the app. No photo may ever be put in this repository.
- Weather (Open-Meteo, National Weather Service alerts) and news use the town and pages chosen in Family settings. Those stay on the phone and must never be put in this repository.
- `tools/autoplay_test.py`: plays 13 boards of each Garden Tiles game and reports errors.

## Change her tiles or games
1. Edit `content/layout.json` or a game.
2. Run `python tools/make_manifest.py`. Phones only update when the version it writes goes up.
3. Push to `main`. Phones check when the home screen opens, at most every six hours, or from Family settings.

Tile types: `app` (needs `package`), `game` (needs `page` and `icon`), `phone`, `messages`, `camera`, `news` (hidden until news pages are chosen on the phone), `songs` (hidden until a folder is chosen on the phone; `replaces` names a tile it takes the place of). Add `"wide": true` for a full row. Apps that aren't installed are hidden and listed in Family settings.

## Build
`gradlew testDebugUnitTest assembleDebug` (JDK 17, Android SDK 36).

This folder can be read by anyone. Keep names, phone numbers, photos and keys out of it.
