# Moms Phone

A simple home screen for an Android phone: a clock, big tiles for a few chosen apps, and ad-free games. Made for a parent, looked after by family.

- `app/`: the Android app (`com.axiomaticroute.homescreen`).
- `content/`: the tiles (`layout.json`), icons and games. It is built into the app, and phones also download newer versions from this folder on `main`.
- `tools/autoplay_test.py`: plays 13 boards of each Garden Tiles game and reports errors.

## Change her tiles or games
1. Edit `content/layout.json` or a game.
2. Run `python tools/make_manifest.py`. Phones only update when the version it writes goes up.
3. Push to `main`. Phones check when the home screen opens, at most every six hours, or from Family settings.

Tile types: `app` (needs `package`), `game` (needs `page` and `icon`), `phone`, `messages`, `camera`. Add `"wide": true` for a full row. Apps that aren't installed are hidden and listed in Family settings.

## Build
`gradlew testDebugUnitTest assembleDebug` (JDK 17, Android SDK 36).

This folder can be read by anyone. Keep names, phone numbers, photos and keys out of it.
