# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release. In-game text uses the game's own NormalFont, which
already has Latin letters (docs/re/text.md).

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| fonts/LiberationSans-Bold.ttf, LiberationSans-Regular.ttf | https://github.com/liberationfonts/liberation-fonts 2.x | OFL 1.1 (`fonts/OFL-Liberation.txt`) | yes, as rendered glyphs | movie subtitles, small labels | none |
| fonts/LiberationSerif-Bold.ttf, LiberationSerif-Regular.ttf | same | OFL 1.1 | yes, as rendered glyphs | signs, logo line, crawls | none |
| fonts/LiberationSansNarrow-Bold.ttf | https://github.com/liberationfonts/liberation-sans-narrow | GPL v2 with font exception (`fonts/LiberationSansNarrow-LICENSE.txt`) | yes, as rendered glyphs | element and badge codes | none |
