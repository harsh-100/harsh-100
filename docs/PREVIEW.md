# Maintaining the profile

- Hero, project cards and stack: edit `scripts/generate_assets.py`, then run `python3 scripts/generate_assets.py`.
- Stats cards: run `scripts/update_stats.py` with `GITHUB_TOKEN` set in the environment.
  The workflow currently renders them but does not save them to the repository.
- If you change projects or the stack, update the matching alt text and text lists in `README.md`.
- Each image has four variants (dark/light, desktop/mobile) chosen by `<picture>`. Check all four.
