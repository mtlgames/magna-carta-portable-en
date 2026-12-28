# Graphics text survey (phase 1)

Sources: every inline texture (`tools/utx.py`), splash, XMB images, a frame every 4 s of all 44 movies. D5: all of it
gets English. Names are PNG stems from `tools/utx.py` (first field = SMPF key); `work/gfx/utx/index.tsv` lists every
copy. Ranges are by key and need a per-file look when redrawing.

## Textures

| Group | Textures | Japanese / text |
|---|---|---|
| HUD atlas | `01002_1481_256x128` and its dimmed copy (`65533_68662_256x128`) | 編成 道具 装備 流派 情報 設定 整列 完; START, SHIELD |
| Icon atlas | `01008_1503_256x256` | element names 天 江 火 雷 風 水 山 地; HP LV EXP |
| Battle banners | `00752_3781_256x256` | ジャスティーナ (Crazy/Back/Counter Attack are English) |
| Skill/stat badges | keys 04010-04530, 14633-14682, 16840-16860: diamonds, plus 3x3 sheets of them | 屬 攻 体 態 術 防 速 率 |
| Dojo signs | `04677_1502`, `05050_1497`, `05060_1497`, `08137_1476`, `13194/13195/13198_1497`, `13208_1497`, `13214_1476` | 天道 拍周 晴陰 阿羅 流星 太坤 破邪 黑雲 + 道場 |
| Title logo | `00765_2657_256x256` + the other logo halves (`65533_103070`) | katakana マグナカルタ ポータブル |
| Already English | area maps `1114x`, title menu `13133_1480`, `05210_1466` (EXTRA), maps, minimaps | none |

The contact sheets showed no other text on portraits, monsters, minimaps, model skins or book pages (the engraved
script on backgrounds is decorative).

## Disc images

- `PIC1.PNG`, `ICON0.PNG` (both folders), `GR_ICON0.PNG`: logo with a small katakana line.
- `SPLASH0.RAW`, `SPLASH1.RAW` (16-bit 512x272): Banpresto, Softmax; no Japanese.
- `PARAM.SFO` title: check in phase 7.

## Movies with burned-in Japanese (`MOVIE/*.PMF`)

| Kind | Movies |
|---|---|
| Subtitles | 180101 (opening crawl), 180111, 180115, 180216, 180217, 180233, 180291-180296, 180328, 180407, 181207, 181306, 181307, 181310, 181406, 1825381, 991803, 991804 (epilogue crawl) |
| Staff roll (Japanese job titles) | 189992 |

The other movies showed none at 4 s sampling; re-sample at 1 s before redrawing (platform-psp.md, Video).

## Not covered

- World textures with 9 mips (textures.md) and textures inside meshes/effects (`.usx`, `.efs`): signs painted on
  scenery would be missed. Check in the phase 8 tour.
- Three unreadable entries (archives.md) and two packages `tools/utx.py` rejects (entries 1642, 1659).
