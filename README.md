# LinkedIn Wrapped

Turn your own LinkedIn analytics export into a 22-second, 1080×1350 year-in-review video: your photo, a curve of every day's impressions, follower growth, a full-year engagement heatmap and a finale with your totals.

![Five scenes of the video, rendered from sample data](docs/images/preview-scenes.jpg)

<sub>Rendered from sample data, not a real profile.</sub>

**Made your video?** Share it in the [AWS Quick User Group – Bengaluru](https://www.linkedin.com/groups/26260146/), where we post what we build with AWS Quick and help each other with skills like this one.

> A personal, open-source project. It isn't an official LinkedIn, AWS, Anthropic or OpenAI product, and none of them sponsor it.

## Pick how you want to use it

| | Where it runs | You need | Best for |
|---|---|---|---|
| **[Web studio](https://makendrang.github.io/linkedin-wrapped/web/)** | Your browser | Nothing to install | Anyone. Preview, tweak, download MP4 |
| **Agent skill** | AWS Quick, Claude, ChatGPT / Codex | One of those, with code execution | "Make my LinkedIn Wrapped" in a chat |
| **Command line** | Your computer | Python 3.9+ and ffmpeg | Scripting, or running it offline |

All three read the same input: the analytics export you download from LinkedIn yourself.

## Step 1: Export your analytics from LinkedIn

1. On LinkedIn (desktop), open your profile and choose **Analytics → Content analytics**.
2. Set a **custom range** for the year, for example **1/1/2026 – 12/31/2026**. The "365 days" preset ends today, so it misses part of the year and the totals won't match.
3. Press **Export**. You get an `.xlsx` file.
4. If your file has no follower numbers, do the same under **Audience analytics** and use both files.

No file yet? Try [`docs/sample-linkedin-export-2026.xlsx`](docs/sample-linkedin-export-2026.xlsx), which has made-up numbers in the same layout.

## Step 2a: Web studio (no install)

Open **https://makendrang.github.io/linkedin-wrapped/web/**, then:

1. **Data**: drop your export(s). Check the month table against your analytics page.
2. **Look**: pick a palette or your own three colors, add a headline (use a figure LinkedIn shows you, such as "+86% impressions vs 2025"), total followers and a badge.
3. **Scenes**: turn scenes off for a shorter cut.
4. **Share**: download the MP4 or a poster PNG, and copy a caption.

Everything runs in your browser. The file and photo never leave the tab. MP4 export uses the browser's built-in video encoder (recent Chrome, Edge, Firefox or Safari). Older browsers fall back to a WebM.

## Step 2b: As a skill in your AI agent

Download [`linkedin-wrapped-skill.zip`](https://github.com/MakendranG/linkedin-wrapped/releases/latest) from the latest release. It's the same skill for every agent below.

| Agent | Install |
|---|---|
| **AWS Quick** | Customize → Skills → import the zip → **Try it** |
| **Claude (app)** | Turn on code execution in Settings, then Customize → Skills → **Upload a skill** → pick the zip |
| **Claude Code** | Unzip into `~/.claude/skills/` (so you have `~/.claude/skills/linkedin-wrapped/SKILL.md`) |
| **ChatGPT / Codex** | Add it as a skill (ChatGPT and Codex use the same SKILL.md format), or in Codex unzip it into your skills folder |

Then attach your export and say **"make my LinkedIn Wrapped for 2026"**. The agent shows you the month-by-month numbers to confirm, renders the video (about 40 s), and writes a caption.

Step-by-step guides: [AWS Quick](docs/USING-IN-AWS-QUICK.md) · [Claude, ChatGPT and Codex](docs/USING-WITH-OTHER-AGENTS.md)

## Step 2c: Command line

```bash
pip install pillow numpy pandas openpyxl ffmpeg-python imageio-ffmpeg
python skill/linkedin-wrapped/scripts/wrapped.py \
  --export Content_2026.xlsx --year 2026 --name "Your Name" --photo me.jpg \
  --headline "+86% impressions vs 2025" --palette aurora --out wrapped.mp4
```

Add `--check` to print the month table and stop. `imageio-ffmpeg` brings its own ffmpeg binary, so you don't need a system install. With no ffmpeg at all, the script writes an animated GIF instead.

## Step 3: Post it

**Start a post → Video**, pick the MP4 and paste the caption. Keep links out of the post body, because LinkedIn adds a preview card that tends to cut reach. End with "📖 To read more about this, check the first comment 👇" and post the link as the first comment.

## What it will and won't do

- **It never invents a number.** Anything your export doesn't have is left off or asked for, because a wrong figure on a public post is your reputation.
- **It only uses your own export.** It doesn't sign in to LinkedIn, scrape profiles or automate the site. LinkedIn's help page says it doesn't permit that kind of software ([LinkedIn Help](https://www.linkedin.com/help/linkedin/answer/a1341387)).
- **No third-party rankings.** It shows figures LinkedIn itself shows you, so anyone can check them.

## Repository layout

```
.
├── web/
│   ├── index.html                 # the studio (UI, import, export)
│   └── renderer.js                # canvas renderer for every frame
├── skill/linkedin-wrapped/        # the agent skill (same contents as the release zip)
│   ├── SKILL.md
│   └── scripts/
│       ├── wrapped.py             # CLI entry point
│       ├── parse_export.py        # reads LinkedIn's .xlsx/.csv export
│       ├── render_aurora.py       # default video style
│       └── render_story.py        # shorter "story" style
├── docs/                          # guides, threat model, sample data, preview images
├── AGENTS.md                      # guidance for coding agents working on this repo
└── LICENSE, CONTRIBUTING.md, CODE_OF_CONDUCT.md, SECURITY.md, THIRD-PARTY-LICENSES.md
```

## Community

This started in the [AWS Quick User Group – Bengaluru](https://www.linkedin.com/groups/26260146/). Join to share your Wrapped, ask questions about the skill, and see what others are building with AWS Quick. It's free and open to anyone.

## Contributing

Issues and pull requests are welcome, especially new video styles and fixes for new LinkedIn export formats. See [CONTRIBUTING.md](CONTRIBUTING.md). Never attach anyone's real export to an issue: the sheet names and column headers are enough.

## Security

There's no server, no sign-in and no stored data. Report issues privately through [SECURITY.md](SECURITY.md). The design is described in [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md).

## License

MIT. Third-party components are listed in [THIRD-PARTY-LICENSES.md](THIRD-PARTY-LICENSES.md).

LinkedIn is a trademark of LinkedIn Corporation. AWS and AWS Quick are trademarks of Amazon.com, Inc. or its affiliates. Claude is a trademark of Anthropic. ChatGPT and Codex are trademarks of OpenAI.
