# Review: LGM-1 on X (52.5 s, 1920x1080, 30 fps)

- Built storyline A (the leaderboard that keeps rebuilding); B (one room, then 14,852) and C (giant type) are in STORYLINES.md.
- Every number is from results/t25_accuracy.json (points off per answer, 3,762 unpublished rooms; flagships at minimal reasoning).
- Measured: `check` clean (0 findings); seams at 31 s and 47 s fixed after the first review (they opened on blank frames);
  rendered audio -16.4 LUFS, true peak -1.2 dBTP, no clipping. The sound was measured, not heard.
- Music is synthesised in code (scripts/music.py, 120 BPM, A minor), at the owner's request instead of a catalog track.
  Effects are the bundled library's click, impact and whoosh.
- Weakest shot: the board at phone width, where model names are about 8 px. With more time: a 1:1 cut with fewer rows.
- Kept on purpose: the frame-0 zero line is not drawn yet (it draws in at 0.8 s).
- 2026-11-10: the 42.5 s green scene now reads "Weights and code are public. So is every prediction." /
  "29 experiments, including the ones that failed." (it used to announce a network). Same timing and sound;
  `check` clean; re-rendered at CRF 8, -16.5 LUFS, true peak -1.2 dBTP. Seen as stills, not heard.
