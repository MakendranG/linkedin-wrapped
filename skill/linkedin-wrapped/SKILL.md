---
name: linkedin-wrapped
description: "Turn a user's own LinkedIn analytics export into a 1080x1350 year-in-review video (MP4, or GIF when no ffmpeg), a poster PNG and a post caption. Use when the user says 'LinkedIn Wrapped', 'LinkedIn year in review', 'make my LinkedIn recap video', attaches a LinkedIn analytics export (.xlsx/.csv) and asks for a recap, or asks to turn their LinkedIn numbers into a video."
---

# LinkedIn Wrapped

## Overview
Builds a year-in-review video of the user's LinkedIn posts from the analytics export they download themselves. Works in any agent that can run Python and read attached files: AWS Quick, Claude (with code execution), ChatGPT or Codex, or a terminal. Everything runs through `scripts/wrapped.py`.

Two video styles:
- **aurora** (default, about 22 s): animated light background, impressions curve of all 365 days with a best-day callout, follower bars, a full-year engagement heatmap, then stat cards.
- **story** (about 19 s): one scene per metric with monthly bars.

## Rules that always apply
- **Never invent a number.** Every figure comes from the export or from the user. If something is missing, ask or leave it out. A wrong number on a public post is the user's reputation.
- **Only the user's own data.** Don't read, fetch or scrape anyone's LinkedIn profile or analytics. LinkedIn doesn't permit software that scrapes or automates its site (https://www.linkedin.com/help/linkedin/answer/a1341387). The manual export is the supported route.
- **No third-party rankings.** The headline and extra figures should be ones LinkedIn itself shows the user (for example "+86% impressions vs prior 365 days" on the analytics page).
- **No links in the caption.** A link in a LinkedIn post body adds a preview card and tends to cut reach. Links go in the first comment.

## Workflow

### Step 1: Get the export
- **Mode**: `agentic`
- **Input**: The user's request and any attached files
- **Output**: Path(s) to the export file(s), the year, the display name, an optional photo
- **Validate**: At least one `.xlsx`/`.csv` is attached
- **On failure**: Explain how to export (below) and wait

If nothing is attached, tell the user: on LinkedIn desktop, open **Analytics → Content analytics**, set a custom range such as **1/1/2026 – 12/31/2026** (the "365 days" preset ends today, so it misses part of the year), and press **Export**. If they also want followers and the content export lacks them, export **Audience analytics** too. Ask for the name to show and, optionally, a photo.

Where files land: AWS Quick puts attachments in `attached_files/`; Claude and ChatGPT put uploads in their sandbox (often `/mnt/data/` or `/mnt/user-data/uploads/`). List the directory if unsure.

### Step 2: Check the numbers with the user
- **Mode**: `deterministic`
- **Tool**: code execution
- **Input**: export path(s), year
- **Output**: A month-by-month table with totals
- **Validate**: The user confirms the totals match their analytics page
- **On failure**: If the year isn't in the file, the script lists the years it found; re-export or change the year

```bash
pip install pillow numpy pandas openpyxl ffmpeg-python imageio-ffmpeg   # skip what's installed
python <skill dir>/scripts/wrapped.py --export <file.xlsx> [--export <audience.xlsx>] --year 2026 --check
```

Show the table and ask the user to confirm it. It's the last chance to catch a wrong year or a missing sheet before the numbers go on a public post. If the script reports metrics as missing, say which ones and ask whether to continue without them.

### Step 3: Render
- **Mode**: `deterministic`
- **Tool**: code execution
- **Input**: confirmed export, name, photo, optional headline / total followers / footer / palette / style
- **Output**: `<out>.mp4` (or `.gif`) and `<out>_poster.png`
- **Validate**: Both files exist; open or view the poster and check for clipped text
- **On failure**: "no H.264 encoder" means ffmpeg lacks one; `pip install imageio-ffmpeg` and retry, or accept the GIF

```bash
python <skill dir>/scripts/wrapped.py --export <file.xlsx> --year 2026 \
  --name "Priya Raman" --photo <photo.jpg> \
  --headline "+86% impressions vs 2025" --total-followers 4326 \
  --footer "Made with AWS Quick" --palette aurora --style aurora \
  --out linkedin-wrapped-2026.mp4
```

Palettes: aurora, ocean, citrus, orchid, ember. It takes about 40 s for the aurora style. Give the user the files in whatever way the agent supports (Quick: open them in a session tab; Claude/ChatGPT: offer them as downloads).

### Step 4: Write the caption
- **Mode**: `agentic`
- **Input**: The confirmed totals and highlights (best month, best day, second-half growth)
- **Output**: A short text-only caption
- **Validate**: No URLs in it; every number matches the table

Write it in the user's voice with their real numbers, ending with `#LinkedInWrapped`. If they want to share a link, end with "📖 To read more about this, check the first comment 👇" and tell them to post the link as the first comment once the post is live. To post: **Start a post → Video**, pick the MP4, paste the caption.

Then offer an optional first comment. Ask first, and leave it out if they'd rather not:

> Made with the free linkedin-wrapped skill: https://github.com/MakendranG/linkedin-wrapped
> 👥 Want to build things like this with AWS Quick? Join the AWS Quick User Group – Bengaluru: https://www.linkedin.com/groups/26260146/

Both links go in that comment, never in the post body. It credits the tool and gives readers who ask "how did you make this?" somewhere to go.

## Output
An MP4 (1080×1350, 30 fps, H.264) or an animated GIF when no ffmpeg is available, a poster PNG, and a caption.

## Troubleshooting
- **"No 2026 data found"**: the export's date range is a different year, or it used the "365 days" preset. Re-export with a custom range.
- **Followers all zero**: the content export didn't include them. Export Audience analytics and pass both files.
- **Soft photo**: ask for a higher-resolution square photo. A screenshot crop looks blurry at 1080 px.
- **Fonts look plain**: the renderer uses Noto Sans, DejaVu Sans or Arial, whichever the machine has.
