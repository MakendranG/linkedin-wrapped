# Using LinkedIn Wrapped with Claude, ChatGPT or Codex

The skill is a folder with a `SKILL.md` and Python scripts. Claude, ChatGPT and Codex all read that same format, so you install one zip everywhere. The agent needs **code execution**, because the video is rendered by Python in its sandbox.

Download `linkedin-wrapped-skill.zip` from the [latest release](https://github.com/MakendranG/linkedin-wrapped/releases/latest). Inside is one folder, `linkedin-wrapped/`, with `SKILL.md` at its top level. Claude expects exactly that layout, so don't re-zip it with an extra folder around it.

## Claude (claude.ai or the desktop app)

1. **Settings → Capabilities**: turn on code execution. Skills can't run without it.
2. **Customize → Skills → + → Upload a skill**, and pick `linkedin-wrapped-skill.zip`.
3. In a new chat, attach your LinkedIn export and say: `make my LinkedIn Wrapped for 2026, name "Your Name"`.
4. Claude shows the month table. Check it against your LinkedIn analytics, then confirm.
5. It renders the video and offers the MP4 and poster as downloads.

If the sandbox has no ffmpeg and can't install one, you get an animated GIF instead of an MP4. LinkedIn accepts GIFs. For a full-quality MP4, use the web studio or the command line.

## Claude Code

```bash
mkdir -p ~/.claude/skills
unzip linkedin-wrapped-skill.zip -d ~/.claude/skills/
# now ~/.claude/skills/linkedin-wrapped/SKILL.md exists
```

Then, in any project: `make my LinkedIn Wrapped from ~/Downloads/Content_2026.xlsx`. Claude Code runs the script on your machine, so install ffmpeg first (`brew install ffmpeg` on a Mac), or let it `pip install imageio-ffmpeg`.

## ChatGPT

ChatGPT supports the same agent-skills format. Add the zip as a skill (the menu name varies by plan), then attach your export in a chat and ask for your LinkedIn Wrapped. If skills aren't available on your plan, you can still do it by hand: upload the zip and your export to a chat with code execution, and ask it to "unzip the skill, read SKILL.md and follow it".

## Codex

Codex loads SKILL.md skills too. Unzip the folder into your Codex skills directory, or clone this repo; `AGENTS.md` at the root tells Codex how the repo is laid out. Then ask: `use the linkedin-wrapped skill on ./Content_2026.xlsx for 2026`.

## Any agent, or no agent

The skill only wraps one command, so this works anywhere Python runs:

```bash
pip install pillow numpy pandas openpyxl ffmpeg-python imageio-ffmpeg
python linkedin-wrapped/scripts/wrapped.py --export Content_2026.xlsx --year 2026 --check   # check the numbers
python linkedin-wrapped/scripts/wrapped.py --export Content_2026.xlsx --year 2026 \
  --name "Your Name" --photo me.jpg --out wrapped.mp4
```

## What the agent will and won't do

- It shows you the numbers and waits for your OK before rendering, because a wrong figure on a public post is hard to take back.
- It won't open LinkedIn for you or read anyone's profile. LinkedIn doesn't permit software that scrapes or automates its site, and accounts that use it risk restriction ([LinkedIn Help](https://www.linkedin.com/help/linkedin/answer/a1341387)).
- It won't add rankings from other tools. Use figures from your own analytics page.
