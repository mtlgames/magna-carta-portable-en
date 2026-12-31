# Graphics text survey (phase 1)

Sources: every inline texture (`tools/utx.py`), splash, XMB images, a frame every 4 s of all 44 movies. D5: all of it
gets English. Names are PNG stems from `tools/utx.py` (first field = SMPF key); `work/gfx/utx/index.tsv` lists every
copy. Ranges are by key and need a per-file look when redrawing.

## Textures

| Group | Textures | Japanese / text |
|---|---|---|
| HUD atlas | `01002_1481_256x128` (exact copies in `29143` and preload bundle `65533` offset `68662`) | 編成 道具 装備 流派 情報 設定 整列 完; START, SHIELD |
| Icon atlas | `01008_1503_256x256` | element names 天 江 火 雷 風 水 山 地; HP LV EXP |
| Battle banners & modes | `00752_3781_256x256` (`battle_part3`), `00752_134917_256x256` (`battle_part1`, found in phase 8) | ジャスティーナ; 修羅 羅刹 夜叉 ovals and labels (Crazy/Back/Counter Attack, RESULTS, LEVEL UP are English) |
| Skill/stat badges | keys 04010-04530, 16840-16860: diamonds, plus 3x3 sheets of them | 屬 攻 体 態 術 防 速 率 |
| Monster pictures (first taken for badges) | keys 14633-14682, 42 distinct images | none: not in `gfx/surveyed.txt` |
| Dojo signs | `04677_1502`, `05050_1497`, `05060_1497`, `08137_1476`, `13194/13195/13198_1497`, `13208_1497`, `13214_1476` | 天道 拍周 晴陰 阿羅 流星 太坤 破邪 黑雲 + 道場 |
| Stone tiles | `03006_1481_256x256` (found while redrawing) | ten rotated badge kanji |
| Title logo | `29142_4927_256x256`, `29087_101203_256x256` (grayscale copy), `00765_68225_256x256` (`logo_part2`, found in phase 8) | katakana マグナカルタ ポータブル / マグナカルタ |
| Already English | area maps `1114x`, title menu `13133_1480`, `05210_1466` (EXTRA), maps, minimaps | none |

The contact sheets showed no other text on portraits, monsters, minimaps, model skins or book pages (the engraved
script on backgrounds is decorative).

## Disc images

- `PIC1.PNG`, `ICON0.PNG` (both folders): logo with a small katakana line. `GR_ICON0.PNG` ("NO DATA") is blurred
  until nothing reads as Japanese: kept.
- `SPLASH0.RAW`, `SPLASH1.RAW` (16-bit 512x272): Banpresto, Softmax; no Japanese.
- `PARAM.SFO` title: check in phase 7.

## Movies with burned-in Japanese (`MOVIE/*.PMF`)

| Kind | Movies |
|---|---|
| Subtitles | 180101 (opening crawl), 180111, 180115, 180216, 180217, 180233, 180291-180296, 180328, 180407, 181207, 181306, 181307, 181310, 181406, 1802171, 182216, 182223, 1825381, 991803, 991804 (epilogue crawl) |
| Staff roll (Japanese job titles) | 189992 |

182216, 182223 and 1802171 were missed at 4 s sampling. They turned up by listening for voices: every voiced movie has
burned-in subtitles. 181818 is the opening song, without subtitles.

## Redraws (phase 6)

| Text | English | Rebuild | Output |
|---|---|---|---|
| Textures, disc images | `gfx/textures.tsv` | `tools/gfx_textures.py` | `gfx/out/textures/` |
| Subtitles | `gfx/movies.tsv` | `tools/gfx_movies.py` | `work/gfx/out/movies/` |
| Opening and epilogue crawls, staff roll | `gfx/crawls.tsv` | `tools/gfx_crawls.py` | `work/gfx/out/crawls/` |

`python -X utf8 tools/graphics.py check` lists any surveyed item without an English file (pictures: `gfx/surveyed.txt`,
movies: the table above), pixels changed outside a box, and movies made from other lines than the tables hold now.
`tools/gfx_movies.py --check` counts the frames that really show each subtitle. `tools/pmf.py` swaps only the
keyframe groups that change and pads them to the old size, so a movie keeps its length and place on the disc.
Outputs hold original art and are not committed.

`tools/gfx_insert.py` (run by `tools/build.py`) writes each texture into every copy of the picture
(`work/gfx/utx/index.tsv`, including embedded copies in `.Emi` and `.usx` bundles such as `65534` `00003232.Emi`),
keeping the index of every unchanged pixel, and puts the disc pictures and same-size movies in place.
`tools/isocheck.py` proves nothing else on the disc changed.

## Not covered

- World textures with 9 mips (textures.md) and textures inside meshes/effects (`.usx`, `.efs`): signs painted on
  scenery would be missed. Check in the phase 8 tour.
- Three unreadable entries (archives.md) and two packages `tools/utx.py` rejects (entries 1642, 1659).
