# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool, not started (phases 0-1 done 2026-12-28). No build yet.
- **Done:** repo wired; phase 1 recon in `docs/re/` (SMPF archives, string tables, textures, graphics and movie survey);
  tools `smpf.py`, `msg.py`, `utx.py`, `recon_check.py`.
- **Next:** phase 2. Reach any scene from a cold boot. Leads: `PSPCMDLINE.TXT` (`-ell?fieldid=583,...`; SHIP key 583 is
  `Field/00000583.fld`), `PSX2GAME.INI` switches, `CONSOLECOMMAND.TXT`; preload copies of the inis are in the CELF files.
- **Later:** collect names and terms from the PS2 English release (D2) before phase 6. Font not located (phase 5,
  `docs/re/text.md`). Three SMPF entries unexplained (`docs/re/archives.md`).
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Non-blocking: keyboard input in the windowed emulator (`tools/ppsspp/`) is
  unverified, because testing it takes over the screen. Press Space (Start) on the title once.
