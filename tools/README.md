# Tools for publishing and checking PlanMark

- `mkmanifest.py <version> "<plain-words notes>"` sets the version in `app/js/workspace.js` and rewrites `app/manifest.json`.
  The Windows app only takes an update when the manifest version goes up and every file hash matches.
- `tests/` are browser checks (Playwright + Chrome). They expect the repository at `/home/claude/planmark` and this folder's
  contents copied to `/home/claude/t`:
  `mkdir -p /home/claude/t && cp tools/tests/* /home/claude/t/ && cd /home/claude/t && python3 test_log.py`
  `test_search.py` and `soak.py` need a real plan set at `/home/claude/real/reiner.pdf`, which is not kept here; skip them without it.
  `many.py` / `many2.py` need `many.pdf` (a set with ~7,000 markups); the recipe is in the 1.9.7 commit notes.
