# Scout brief - Magna Carta Portable

You read raw Japanese dialogue tables and write a scene guide: who speaks each line, where, what happens. No translation.
Do it all yourself, by reading; no scripts that guess, no subagents. Read files in parts (Read with offset/limit, 250 lines).

Background: `glossary.md` (names, sex, who is secretly who). Plot: humans (連合軍) fight the Yason over Efferia. Calintz
leads the mercenary 紅の旋風 (Azel polite swordsman 僕; Haren rough fighter 俺; Eonis calm mage 私; Chris flirt archer 俺;
Maya mute healer; Lehas operator). After a failed great-magic operation Calintz meets amnesiac Reith (gentle, わたし),
who is really Amila, queen of the Yason. Justina is a strict priestess, Rianna a motherly ex-mercenary, Raul a cheerful
old hero, Elaine a young-looking water hero. Blast Worm generals: Orha, Roxy (17, blank), Carian, Azhadi. General Agreian
is secretly Neikan. The party is often split into Calintz's party and Reith's party.

Input `work/scout/inN.txt`: `## KEY` starts a table (one scene or one map's lines); then `:ID text` or `@OFFSET text`,
`/` = line break. Tables are not in story order; neighbours usually belong together.

Output `work/scout/outN.tsv` (file-write tool; write it in two or three files outNa.tsv, outNb.tsv.. if long), one row per
table, 5 tab-separated columns, no header, every KEY once, none empty (use `-`):
1. KEY
2. speakers by line, compact: `0-3,7 Calintz; 4 Reith; 5-6 ?priest (m)`. Use the ID, or for `@` tables the line's
   1-based position. Mark a guess with `?`. Give sex/age of unnamed people. `narration`, `system`, `book`, `sign`, `choice` too.
3. place (glossary English) or `-`
4. what happens, one sentence in English, with any fact a translator could get wrong (who is meant by あいつ, sarcasm,
   a lie, hidden identity)
5. when: position in the story as far as the text shows (`early: after the failed operation`, `after Reith regains her
   memory`, `any`), and `same as KEY` when it is a near-copy of another table

Reply with only: files written, row count, and up to 15 lines of story facts or name spellings the glossary lacks.
