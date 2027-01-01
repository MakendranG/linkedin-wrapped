# AGENTS.md

Guidance for coding agents (Codex, Claude Code and others) working in this repository.

## Layout
- `web/index.html`: the browser studio (UI, file import with SheetJS, MP4 export with WebCodecs + mp4-muxer).
- `web/renderer.js`: pure canvas renderer, `createRenderer(env)` → `{prepare, drawFrame, caption}`. No DOM access, so it can be tested in Node with `@napi-rs/canvas`.
- `skill/linkedin-wrapped/`: the agent skill. `SKILL.md` is the instruction file; `scripts/wrapped.py` is the CLI entry point.
- `docs/sample-linkedin-export-2026.xlsx` and `docs/sample-daily.json`: synthetic test data. Use these, never real exports.

## Rules
- Don't commit real LinkedIn exports, photos or videos. `.gitignore` blocks `*.xlsx`, `*.csv` and `*.mp4` except the sample data.
- Don't add code that signs in to, scrapes or automates linkedin.com. The only supported input is a file the user exported.
- Never invent or estimate numbers on the video. If an input is missing, leave that element out.
- Keep the web page and the Python renderer visually in step when you change a scene.

## Checks before a PR
```bash
python skill/linkedin-wrapped/scripts/wrapped.py --export docs/sample-linkedin-export-2026.xlsx --year 2026 --check
python skill/linkedin-wrapped/scripts/wrapped.py --export docs/sample-linkedin-export-2026.xlsx --year 2026 --out /tmp/test.mp4
```
The first should print 12 months with non-zero totals. The second should write `test.mp4` and `test_poster.png`. Attach the poster to the PR.
