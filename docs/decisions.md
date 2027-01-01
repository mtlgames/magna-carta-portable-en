# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D8 are the owner's standing answers from the harness prompt (one-shot run, 2026-12-28).

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-28 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-28 | Source for names | official English, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. The PS2 original had an official English release, *Magna Carta: Tears of Blood* (Atlus): that is the first source here. Use it for names and terms only; dialogue is our own translation. |
| D3 | 2026-12-28 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-28 | Abbreviations | engine work first (default), abbreviate | Skill default: full names and terms, engine work first. |
| D5 | 2026-12-28 | Graphics text left in Japanese | none (default), list | Translate all of it. Keep the Japanese logo only if it has no official English version. |
| D6 | 2026-12-28 | Specs and plans | need approval, pre-approved | Pre-approved; every checkpoint too. Never `gh release create`, never change the repo's visibility: the run ends at a built and verified release zip. |
| D7 | 2026-12-28 | Existing saves or savestates | - | None provided; build the debug tool. |
| D8 | 2026-12-28 | Review agent (no subagents) | claude, codex, opencode, antigravity | codex, through the skill's `scripts/review_agent.py`. |
| D9 | 2026-12-28 | Review agent, phase 6 | claude, codex | codex: the harness prompt names it and wins over other settings. `tools/review.py` runs it on batches and chapters. |
| D10 | 2026-12-28 | Line wrap | live with 24 characters, patch | Patch the seven native limits (24 -> 96) in the EBOOT and wrap in pixels at build time (`tools/fit.py`). The same dialogue took twice the pages at 24 characters. |
| D11 | 2026-12-28 | Labels that cannot fit | widen the menu, abbreviate | Last resort, camp screen only: stat labels P.Atk, P.Def, M.Atk, M.Def, HP, Cha. (32 to 43 px), Wpn., Arm., Acc. in the slot list, Equip, E/W Yason-Roven on the map exits. Descriptions and help text use the full words. |
| D12 | 2026-12-28 | Battle modes | transliterate, translate | 修羅 Standard, 羅刹 Combo, 夜叉 Counter: the official PS2 words. |
| D13 | 2026-12-28 | Ruin guardians | Guardian of the Mountain, Mountain Guardian | X Guardian: fits the 105 px name plate; one form everywhere. |
| D14 | 2026-12-28 | Dojo certificates and Priestess outfits (item names) | wider list, shorter name | "Ryusei Certificate I", "Seeker's Outfit": the item lists end at 140 px. Their descriptions name the dojo and the full title. |
| D15 | 2026-12-28 | Talisman names | full, compact | Compact (Element: Name, up to 106 px), the same in the item list, the talisman book and the recipes. |
| D16 | 2026-12-28 | Long style names in the battle HUD | shorten, move the clip | Keep the names. Gekisho Shinzan, Yakumo Dengeki and Ranka Shoretsu need 93 px, the HUD clips at 87: move the clip in phase 7. |
| D17 | 2026-12-28 | Element and status badges (textures) | words, codes | Codes where the badge holds one kanji: CEL ICE FIR LTN WND WTR MTN ERT; ATK DEF SPD RATE ART BODY STATE ELEM. |
| D18 | 2026-12-28 | Movies | leave Japanese subtitles, subtitle | Burned-in Japanese subtitles are replaced by English ones; the opening song's lyrics stay unsubtitled, as in the original. |
| D19 | 2026-12-28 | Subtitle size and time | 15 px, 19 px | 19 px (1/15 of the frame height), at most two lines, each up for a second or more even where the Japanese one is shorter. |
| D20 | 2026-12-28 | Menu words 動 and 情報 | MOV and Info, full words | "Move" and "Details" in the text and on the HUD tab: both fit. The tab keeps "Config" (設定), a word of its own; "Settings" does not fit its 30 px. |
| D21 | 2026-12-28 | Reith's dying words (お願い…わたしの代わりに…) | in my place, do this for me | "Do what I couldn't": the same in the scene, its replay, Calintz's memory of it and the movie. |
| D22 | 2026-12-28 | When a story chapter passes | corrections applied, reviewer says ok | Only when its last review read today's text and says ok (`tools/review.py gate`). A finding not applied needs its reason in `docs/story-declined.tsv`, and the reviewer sees it. |
| D23 | 2026-12-28 | Places and smith labels that cannot fit | widen the box, shorten the name, abbreviate the direction | Last resort: "N. Astine Marsh" and "S. Astine Marsh" in the location list (94 px; the full words need 110 and 112), so the name itself stays whole. ATK, DEF (32 px) and "pc." (18 px) in the smith's windows. Name plates (105 px) keep "Tears of Blood" for a nameless member (with "Member" 131) and "Elite Blast Worm" ("Enhanced" 122, "Boosted" 114, "Strong" 106). Running text uses the full words. |
| D24 | 2026-12-28 | When a batch finding is settled | no gate, record | Applied word for word, or today's text judged good enough by the reviewer (`tools/review.py settle`, part of `gate`). One left as it was needs its reason in `docs/batch-declined.tsv`. Pieces of one message go in together or not at all. Where a story review and a batch review disagree, the story review wins: it saw the scene. |
| D27 | 2026-12-29 | Battle HUD style names (replaces D16's plan) | move the clip, shorten, accept | Keep the names. The HUD's clip was not found (the panel cuts at x253; `CreateWindow(80, y, 87, 15)` in CELF is not this label). Gekisho Shinzan, Yakumo Dengeki, Ranka Shoretsu lose part of the last letter there only. |
| D26 | 2026-12-28 | Camp stat labels against their bars | move bars, keep | Keep D11's labels: they are readable and the bars' place is the game's own layout. |
| D25 | 2026-12-28 | Three technique cells that cannot fit (120 px) | drop "Palm", rename the technique | "Tenkei Shin'en Arts", not "Secrets" (133 px), so the style's name stays whole. "4th: Six-Head Dragon" (164 px in full) and "5th: Dragon Phoenix" (168 px in full) drop "Palm". The skill itself keeps its full name in the ability list: "Six-Headed Dragon", "Dragon and Phoenix". |
| D28 | 2027-01-01 | `patchaudit.py` `--max-carry` for re-encoded PMF movies | keep 16 MB default (drop movie redraws), raise to 96 MB | Raise `MAX_CARRY_MB` to 96 in `tools/release.py`. `patchaudit.py` reports 88.0 MB carried (0 MB verbatim original data): ~82 MB from the 26 re-encoded subtitled/crawl `.PMF` movies required by D3/D5/D18 (only changed GOPs re-encoded, zero-padded), 5.3 MB from the re-signed `~PSP` `EBOOT.BIN`, and ~0.7 MB text/textures. |
| D29 | 2027-01-01 | Publish v1.0 (replaces D6 on publishing) | publish, hold | The user asked to publish, then clean up. Released under `mtlgames`, the repo made public like the other released games; `clean.py --yes` run afterwards. |
