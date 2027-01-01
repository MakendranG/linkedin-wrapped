#!/usr/bin/env python3
"""
LinkedIn Wrapped: one command from a LinkedIn analytics export to a video.

    python scripts/wrapped.py --export Content_2026.xlsx [--export Followers_2026.xlsx] \
        --year 2026 --name "Priya Raman" --photo me.jpg \
        --headline "+86% impressions vs 2025" --total-followers 4326 \
        --style aurora --out wrapped.mp4

Prints a month-by-month table and the totals first, so a person (or the agent running it)
can check the numbers against their LinkedIn analytics page. Use --check to stop after the table.

Needs: Python 3.9+, pillow, numpy, pandas, openpyxl, ffmpeg-python, and ffmpeg on PATH
(or `pip install imageio-ffmpeg`). With no ffmpeg at all, it writes an animated GIF instead.
"""
import argparse, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
PALETTES = {"aurora": ("#FF9900", "#FF4F8B"), "ocean": ("#38BDF8", "#818CF8"), "citrus": ("#FACC15", "#FB7185"),
            "orchid": ("#C084FC", "#F472B6"), "ember": ("#F97316", "#EF4444")}


def load(name):
    ns = {"__name__": "wrapped_" + name}
    with open(os.path.join(HERE, name + ".py"), encoding="utf-8") as f:
        exec(compile(f.read(), name + ".py", "exec"), ns)
    return ns


def main(argv=None):
    ap = argparse.ArgumentParser(description="Turn a LinkedIn analytics export into a year-in-review video.")
    ap.add_argument("--export", action="append", help="LinkedIn export (.xlsx/.csv). Repeat for content + audience exports.")
    ap.add_argument("--daily-json", help="Instead of --export: JSON with dates/impressions/engagement/followers lists.")
    ap.add_argument("--year", type=int, required=True)
    ap.add_argument("--name", default="")
    ap.add_argument("--photo")
    ap.add_argument("--headline", help="A figure LinkedIn shows you, e.g. '+86%% impressions vs 2025'.")
    ap.add_argument("--total-followers", type=int)
    ap.add_argument("--footer", default="", help="Small badge text, e.g. 'Made with AWS Quick'.")
    ap.add_argument("--palette", default="aurora", choices=sorted(PALETTES))
    ap.add_argument("--style", default="aurora", choices=["aurora", "story"])
    ap.add_argument("--out", default="linkedin-wrapped.mp4")
    ap.add_argument("--check", action="store_true", help="Print the table and stop.")
    a = ap.parse_args(argv)

    if a.daily_json:
        with open(a.daily_json) as f:
            daily = json.load(f)
        missing = []
    elif a.export:
        res = load("parse_export")["parse_linkedin_export"](a.export, a.year)
        daily, missing = res["daily"], res["missing"]
        if not any(res["found"].values()):
            yrs = ", ".join(map(str, res["years"])) or "none"
            raise SystemExit(f"No {a.year} data found in the export(s). Years present: {yrs}. Re-export with a 1/1-12/31 custom range.")
    else:
        ap.error("give --export or --daily-json")

    tot = {k: sum(daily[k]) for k in ("impressions", "engagement", "followers")}
    print(f"{'Month':<6}{'Impressions':>13}{'Engagements':>13}{'Followers':>11}")
    for m in range(12):
        row = [sum(v for d, v in zip(daily["dates"], daily[k]) if int(d[5:7]) == m + 1) for k in ("impressions", "engagement", "followers")]
        print(f"{MON[m]:<6}{row[0]:>13,}{row[1]:>13,}{row[2]:>11,}")
    print(f"{'Total':<6}{tot['impressions']:>13,}{tot['engagement']:>13,}{tot['followers']:>11,}")
    if missing:
        print("Missing from the export: " + ", ".join(missing) + ". Those parts of the video will show zero; "
              "export Audience analytics too for followers.", file=sys.stderr)
    if a.check:
        return 0

    a1, a2 = PALETTES[a.palette]
    if a.style == "aurora":
        out = load("render_aurora")["render_aurora"]({
            "name": a.name, "year": a.year, "photo": a.photo, "daily": daily, "total_followers": a.total_followers,
            "headline": a.headline, "accent": a1, "accent2": a2, "footer": a.footer}, a.out, progress=print)
    else:
        monthly = {k: [sum(v for d, v in zip(daily["dates"], daily[src]) if int(d[5:7]) == m + 1) for m in range(12)]
                   for k, src in (("impressions", "impressions"), ("followers", "followers"), ("engagement", "engagement"))}
        cells = [[f"{a.total_followers:,}", "total followers"]] if a.total_followers else []
        out = load("render_story")["render_story"]({
            "name": a.name, "year": a.year, "photo": a.photo, "monthly": monthly, "ranks": [a.headline] if a.headline else [],
            "extra_cells": cells, "accent": a1, "footer": a.footer}, a.out)
    print("Wrote", out, "and", os.path.splitext(out)[0] + "_poster.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
