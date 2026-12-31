# Bugs

Tick `- [x] (fixed in <build>)` once re-checked from the cited state.

## 2027-01-01 playtest - magna-carta-portable_en.iso sha1 07b78d81c36f
Evidence: `work/playtest/pt_opening-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in 8f64fa66: field.dialogue budget narrowed 380->290 px in docs/boxes.tsv; re-checked cold boot in work/playtest/pt_verify_eonis/0008.sheet1.png) step 0036 - text - HQ dialogue (Calintz talking to Eonis) - Single-line dialogue does not wrap before the speaker portrait and overflows behind Calintz's portrait, cutting off the end of the sentence after "any time" - "Yeah. But General Agreian should be contacting us any time"
- [x] (fixed in 8f64fa66: field.dialogue budget narrowed 380->290 px in docs/boxes.tsv; re-checked cold boot in work/playtest/pt_verify_eonis/0008.sheet1.png) step 0037 - text - HQ dialogue (Calintz talking to Eonis) - Both lines of dialogue run too far right into Calintz's portrait: "Bayer" touches the portrait on line 1, and "too." is cut off to "to" behind Calintz's portrait on line 2 - "Sorry for the short notice. You wanted to go home to Bayer / once things quieted down... Looks like that'll have to wait, to"
- [x] (fixed in 8f64fa66: field.dialogue budget narrowed 380->290 px in docs/boxes.tsv; re-checked cold boot in work/playtest/pt_verify_eonis/0008.sheet2.png) step 0038 - text - HQ dialogue (Eonis) - Single-line dialogue runs too far right behind Eonis's portrait, cutting off the end of "battlefield." to "battlefiel" - "They all worry about me, you know, being out on the battlefiel"
- [x] (fixed in 8f64fa66: 1255@6252 and 1255@6512 changed to "'s party: " + added to tests/test_joined.py; re-checked cold boot in work/playtest/pt_verify_eonis/0008.sheet3.png -> "Calintz's party: Eonis joined.") step 0039 - text - Party join banner - Missing space/possessive between party leader name and "Party" - "CalintzParty: Eonis joined."

## 2027-01-01 playtest - magna-carta-portable_en.iso sha1 07b78d81c36f
Evidence: `work/playtest/pt_combat-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in 8f64fa66: tools/gfx_textures.py battle_modes now uses opaque palette index 31 (2,2,6) outline instead of index 0 transparent black and LiberationSansNarrow-Bold; re-checked cold boot in work/qa/tour/dojo_battle/battle_sub/battle_styles.png and work/qa/dbg_bs_en_fixed.png) step 0001-0003 - text - Battle Change Style menu - The `Standard` and `Combo` mode badges in the middle mode-selector box are garbled/occluded: the colored swoosh overlaps the upper half of the text and black smudge/bar artifacts appear over the upper right of both badges (`Standard` is hard to read and dimmed `Combo` is nearly illegible), whereas `Standard` in the bottom battle HUD renders cleanly - "Standard" / "Combo"
