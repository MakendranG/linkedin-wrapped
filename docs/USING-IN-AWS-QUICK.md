# Using LinkedIn Wrapped in AWS Quick, end to end

About 10 minutes the first time, 2 minutes after that.

## What you need

- AWS Quick on desktop or web. Rendering runs in Quick's cloud sandbox, so your computer doesn't do any of the work.
- A LinkedIn account with posts during the year. LinkedIn's creator analytics need some activity to show numbers.
- Optional: a photo. Your LinkedIn profile picture works well. A blurry crop of a screenshot won't.

## 1. Export your LinkedIn analytics

1. On LinkedIn (desktop), open your profile and choose **Analytics**, then **Content analytics**.
2. Set the period. For a calendar year use a custom range such as **1/1/2026 – 12/31/2026**. The preset "365 days" ends today, so it misses part of the year.
3. Press **Export**. LinkedIn downloads an `.xlsx` workbook with daily impressions and engagements, and new followers by day.

Why an export and not your profile URL: impressions and follower growth are private analytics, and a profile page doesn't show them. LinkedIn only gives them to you (the export) or to apps you sign in to through its own API.

## 2. Install the skill

1. Download `linkedin-wrapped-skill.zip` from the [latest release](https://github.com/MakendranG/linkedin-wrapped/releases/latest). It's the same zip Claude and ChatGPT use.
2. In AWS Quick, open **Customize → Skills** and import the zip.
3. Choose **Try it** to open a chat with the skill.

Want colleagues in your Quick account to have it too? After it works for you, choose **Publish**, then **Share**. Publishing and sharing are separate steps in Quick, and the skill stays private until you share it.

## 3. Make the video

In a Quick chat, attach your `.xlsx` and, if you like, a photo. Then say something like:

> make my LinkedIn Wrapped for 2026. Name: Priya Raman. Use orange and pink.

Quick then:

1. Reads the export and adds up each metric by month.
2. Shows you a table and asks you to confirm it. This is where you catch a wrong year or a missing sheet, so read it.
3. Asks for anything your export didn't have. Leave it blank and that tile is simply left off.
4. Renders the Aurora video (about 40 s), checks one frame from each scene, and opens the MP4 and poster PNG.
5. Writes a caption.

You can also ask for the shorter story style: "also make the story cut".

### Options you can ask for

| Ask for | What changes |
|---|---|
| "use the ocean palette" | Colors (aurora, ocean, citrus, orchid, ember) |
| "headline: +86% impressions vs 2025" | The finale headline. Use a figure LinkedIn shows you. |
| "total followers 4,326" | A fourth stat card |
| "footer: AWS Quick User Group Bengaluru" | The chip at the bottom |
| "story cut" | The shorter style |

## 4. Post it

1. On LinkedIn, **Start a post → Video** and pick the MP4. The 4:5 portrait size fills more of the mobile feed than landscape.
2. Paste the caption. Add two or three lines of your own about what surprised you.
3. Keep links out of the post body. End with "📖 To read more about this, check the first comment 👇", then post the link as the first comment once the post is live.

## Troubleshooting

| What you see | Why | What to do |
|---|---|---|
| "Couldn't find daily numbers for 2026" | The Year you asked for isn't in the export | Re-export with the right date range, or tell Quick the right year |
| Followers missing | Some exports put followers on the Audience page's export | Export from **Audience analytics** too and attach both |
| Numbers look a few percent off vs LinkedIn | LinkedIn's preset range ends today, not on Dec 31 | Use a custom 1/1 – 12/31 range |
| Photo looks soft | It came from a screenshot or video frame | Attach a higher-resolution photo |
| "No H.264 encoder" / you got a GIF | The sandbox's ffmpeg has no video encoder | Use the [web studio](https://makendrang.github.io/linkedin-wrapped/web/) for an MP4, or run the CLI locally |

## Skill or agent?

Use the skill. It's a step-by-step workflow with bundled scripts, and it works with whatever agent you already chat with. An agent adds a persona, its own knowledge and scheduled runs, and a once-a-year recap needs none of those. If you want a one-click "LinkedIn Wrapped" entry for your team, you can create an agent that uses this skill, but the skill is what does the work.
