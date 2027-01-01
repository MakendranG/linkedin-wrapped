"""
LinkedIn Wrapped, story cut: a multi-scene 1080x1350 MP4 (about 17 s).

Scenes: intro -> impressions -> new followers -> engagement -> summary card.
Dark "squid ink" background, one accent color, monthly bar charts with the best month lit.

Usage:
    exec(open("scripts/render_story.py").read())
    render_story(cfg, "artifacts/wrapped-story.mp4")

cfg keys: name, year, photo (optional), monthly{impressions,followers,engagement} (12 each),
likes, comments (optional), ranks (optional list of strings the user can back up, e.g.
["Top 41% by engagement", "Top 44% by impressions"]), rank_source (optional, where the ranks came from),
extra_cells (optional list of [value, label] for the summary grid, e.g. [["4,326","total followers"]]),
summary (optional line), accent ("#FF9900"), footer ("Made with AWS Quick").
"""
import os, math, shutil, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import ffmpeg

SW, SH, FPS = 1080, 1350, 30
MON1 = ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
BG, INK, MUTED, DIM = (22, 30, 45), (245, 246, 248), (160, 168, 184), (58, 68, 88)
_FV = "/usr/share/fonts/google-noto-vf/NotoSans[wght].ttf"
_FB = ["/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"]
_FR = ["/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf", "C:/Windows/Fonts/arial.ttf"]
_fc = {}


def F(size, w=400):
    k = (int(size), w)
    if k in _fc:
        return _fc[k]
    f = None
    if os.path.exists(_FV):
        try:
            f = ImageFont.truetype(_FV, int(size)); f.set_variation_by_axes([w])
        except Exception:
            f = None
    if f is None:
        p = next((p for p in (_FB if w >= 600 else _FR) if os.path.exists(p)), None)
        f = ImageFont.truetype(p, int(size)) if p else ImageFont.load_default()
    _fc[k] = f
    return f


def rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def fmt(n):
    n = float(n)
    if abs(n) >= 1e6: return f"{n/1e6:.1f}M"
    if abs(n) >= 1000: return f"{n/1000:.1f}k"
    return str(int(round(n)))


def comma(n): return f"{int(round(n)):,}"
def eo(p): return 1 - (1 - p) ** 3
def cl(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, a, d): return eo(cl((t - a) / d))


def text(d, xy, s, f, fill, a=1.0, anchor="la"):
    if a <= 0: return
    d.text(xy, s, font=f, fill=tuple(fill) + (int(255 * a),), anchor=anchor)


def circle_photo(path, size, ring, accent):
    big = size * 2
    out = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    m = Image.new("L", (big, big), 0); ImageDraw.Draw(m).ellipse([0, 0, big - 1, big - 1], fill=255)
    if path and os.path.exists(path):
        im = Image.open(path).convert("RGB"); s = min(im.size)
        im = im.crop(((im.width - s) // 2, 0, (im.width - s) // 2 + s, s)).resize((big, big), Image.LANCZOS)
    else:
        im = Image.new("RGB", (big, big), accent)
    out.paste(im, (0, 0), m)
    ImageDraw.Draw(out).ellipse([ring, ring, big - 1 - ring, big - 1 - ring], outline=None)
    ringed = Image.new("RGBA", (big + 4 * ring, big + 4 * ring), (0, 0, 0, 0))
    ImageDraw.Draw(ringed).ellipse([0, 0, big + 4 * ring - 1, big + 4 * ring - 1], fill=accent + (255,))
    ringed.alpha_composite(out, (2 * ring, 2 * ring))
    return ringed.resize((size + 2 * ring, size + 2 * ring), Image.LANCZOS)


def bars(img, vals, accent, t0, t, box, hi=None, label_hi=None):
    """Monthly bars growing in sequence; the best month is lit in the accent color."""
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(img)
    vmax = max(vals) or 1
    n = len(vals); gap = 14; bw = (x1 - x0 - gap * (n - 1)) / n
    hi = int(np.argmax(vals)) if hi is None else hi
    for i, v in enumerate(vals):
        p = prog(t, t0 + i * 0.06, 0.55)
        h = (y1 - y0) * (v / vmax) * p
        bx = x0 + i * (bw + gap)
        col = accent if i == hi else DIM
        if h > 1:
            big = Image.new("RGBA", (int(bw * 2), int(h * 2) + 2), (0, 0, 0, 0))
            ImageDraw.Draw(big).rounded_rectangle([0, 0, int(bw * 2) - 1, int(h * 2) + 1], radius=int(min(bw, h * 2) * 0.35), fill=col + (255,))
            bar = big.resize((int(bw), int(h) + 1), Image.LANCZOS)
            img.alpha_composite(bar, (int(bx), int(y1 - h)))
        text(d, (bx + bw / 2, y1 + 34), MON1[i], F(24, 500), INK if i == hi else MUTED, 1, "mm")
        if i == hi and label_hi and p > 0.6:
            a = cl((p - 0.6) / 0.4)
            text(d, (bx + bw / 2, y1 - h - 22), label_hi, F(30, 700), accent, a, "ms")


def stat_scene(img, t, T, cfg, key, title, big_value, big_fmt, hi_label, caption, accent, extra=None):
    d = ImageDraw.Draw(img)
    a_in = prog(t, 0, 0.45)
    text(d, (80, 150 - 20 * (1 - a_in)), title, F(34, 700), accent, a_in)
    cu = prog(t, 0.15, 1.4)
    text(d, (76, 200), big_fmt(big_value * cu), F(220, 800), INK, a_in)
    vals = cfg["monthly"][key]
    bars(img, vals, accent, 0.5, t, (80, 640, 1000, 1010), label_hi=hi_label)
    a_cap = prog(t, 1.4, 0.5)
    y = 1130
    for ln in caption:
        text(d, (80, y + 16 * (1 - a_cap)), ln, F(38, 500), INK if ln is caption[0] else MUTED, a_cap)
        y += 56
    if extra: extra(img, d, t)


def render_story(cfg, out_path, progress=None):
    accent = rgb(cfg.get("accent", "#FF9900"))
    m = cfg["monthly"]; year = cfg.get("year", 2026)
    imp, fol, eng = [sum(m[k]) for k in ("impressions", "followers", "engagement")]
    bi, bf, be = (int(np.argmax(m[k])) for k in ("impressions", "followers", "engagement"))
    photo_big = circle_photo(cfg.get("photo"), 360, 8, accent)
    photo_small = circle_photo(cfg.get("photo"), 150, 5, accent)
    ranks = cfg.get("ranks") or []
    rsrc = cfg.get("rank_source")
    h1, h2 = sum(m["impressions"][:6]), sum(m["impressions"][6:])
    summary = cfg.get("summary") or (f"Reach grew {h2/h1:.1f}x in the second half" if h1 and h2 / h1 >= 1.2 else f"Best month: {MONTHS[bi]}")
    footer = cfg.get("footer", "Made with AWS Quick")
    scenes = [  # (name, length seconds)
        ("intro", 2.6), ("imp", 4.2), ("fol", 3.8), ("eng", 4.2), ("sum", 4.6)]
    starts, acc = {}, 0.0
    for n, L in scenes: starts[n] = (acc, L); acc += L
    total = acc; XF = 0.35

    def draw_scene(n, t):
        img = Image.new("RGBA", (SW, SH), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        if n == "intro":
            a = prog(t, 0, 0.6); s = 0.9 + 0.1 * a
            ph = photo_big.resize((int(photo_big.width * s), int(photo_big.height * s)), Image.LANCZOS)
            if a > 0:
                ph2 = ph.copy(); ph2.putalpha(ph2.getchannel("A").point(lambda v: int(v * a)))
                img.alpha_composite(ph2, ((SW - ph.width) // 2, 300 + (photo_big.height - ph.height) // 2))
            a2 = prog(t, 0.45, 0.6)
            text(d, (SW / 2, 800 + 20 * (1 - a2)), cfg.get("name", ""), F(58, 700), INK, a2, "mm")
            a3 = prog(t, 0.8, 0.6)
            text(d, (SW / 2, 880 + 20 * (1 - a3)), f"My {year} on LinkedIn", F(40, 400), MUTED, a3, "mm")
            a4 = prog(t, 1.2, 0.5)
            d.rounded_rectangle([SW / 2 - 60, 950, SW / 2 + 60, 956], 3, fill=accent + (int(255 * a4),))
        elif n == "imp":
            share = m["impressions"][bi] / imp * 100 if imp else 0
            stat_scene(img, t, None, cfg, "impressions", "IMPRESSIONS", imp, fmt, "+" + fmt(m["impressions"][bi]),
                       [f"{MONTHS[bi]} alone: {fmt(m['impressions'][bi])}", f"{share:.0f}% of the whole year"], accent)
        elif n == "fol":
            stat_scene(img, t, None, cfg, "followers", "NEW FOLLOWERS", fol, lambda v: "+" + comma(v), "+" + comma(m["followers"][bf]),
                       [f"Best month: {MONTHS[bf]}, +{comma(m['followers'][bf])}", f"{sum(1 for v in m['followers'] if v >= 100)} months with 100+ new followers"], accent)
        elif n == "eng":
            def extra(img, d, t):
                a = prog(t, 1.9, 0.5)
                chips = []
                if cfg.get("likes") is not None: chips.append((fmt(cfg["likes"]), "likes"))
                if cfg.get("comments") is not None: chips.append((comma(cfg["comments"]), "comments"))
                x = 620
                for v, l in chips:
                    text(d, (x, 262), v, F(64, 700), INK, a); text(d, (x, 340), l, F(28, 400), MUTED, a); x += 210
            cap = [f"Biggest month: {MONTHS[be]}, {comma(m['engagement'][be])} engagements"]
            eng_rank = next((r for r in ranks if "engag" in r.lower()), ranks[0] if ranks else None)
            cap.append((eng_rank + (f" on {rsrc}" if rsrc else "")) if eng_rank else "Reactions, comments and reposts")
            stat_scene(img, t, None, cfg, "engagement", "ENGAGEMENT", eng, fmt, comma(m["engagement"][be]), cap, accent, extra)
        elif n == "sum":
            a = prog(t, 0, 0.5)
            if a > 0:
                ph = photo_small.copy(); ph.putalpha(ph.getchannel("A").point(lambda v: int(v * a))); img.alpha_composite(ph, (80, 110))
            text(d, (270, 150), cfg.get("name", ""), F(44, 700), INK, a)
            text(d, (270, 212), f"{year} on LinkedIn", F(30, 400), MUTED, a)
            cells = [(fmt(imp), "impressions"), ("+" + comma(fol), "new followers")]
            if cfg.get("likes") is not None: cells.append((fmt(cfg["likes"]), "likes"))
            if cfg.get("comments") is not None: cells.append((comma(cfg["comments"]), "comments"))
            if len(cells) < 4: cells.append((fmt(eng), "engagements"))
            cells += [tuple(c) for c in cfg.get("extra_cells", [])]
            for i, (v, l) in enumerate(cells[:4]):
                p = prog(t, 0.25 + i * 0.12, 0.5)
                cx, cy = 80 + (i % 2) * 470, 360 + (i // 2) * 280
                d.rounded_rectangle([cx, cy + 20 * (1 - p), cx + 450, cy + 250 + 20 * (1 - p)], 28, fill=(32, 42, 62, int(255 * p)))
                text(d, (cx + 36, cy + 50 + 20 * (1 - p)), v, F(100, 800), accent if i == 0 else INK, p)
                text(d, (cx + 36, cy + 180 + 20 * (1 - p)), l, F(32, 400), MUTED, p)
            p = prog(t, 0.9, 0.5)
            text(d, (80, 960 + 16 * (1 - p)), summary, F(44, 600), INK, p)
            if ranks:
                text(d, (80, 1030 + 16 * (1 - p)), " · ".join(ranks[:2]) + (f" on {rsrc}" if rsrc else ""), F(30, 400), MUTED, p)
            p = prog(t, 1.3, 0.5)
            if footer:
                f = F(28, 600); w = f.getlength(footer) + 56
                d.rounded_rectangle([80, 1170, 80 + w, 1230], 30, outline=accent + (int(255 * p),), width=3)
                text(d, (80 + w / 2, 1200), footer, f, accent, p, "mm")
            text(d, (1000, 1200), "#LinkedInWrapped", F(28, 500), MUTED, p, "rm")
        return img

    frames = int(total * FPS)
    tmp = tempfile.mkdtemp(prefix="story_")
    try:
        for fi in range(frames):
            t = fi / FPS
            frame = Image.new("RGBA", (SW, SH), BG + (255,))
            for n, (s0, L) in starts.items():
                if t < s0 - XF or t > s0 + L: continue
                lt = t - s0
                a_in = 1 if n == "intro" else cl((lt + XF) / XF)
                a_out = 1 if n == "sum" else cl((s0 + L - t) / XF)
                a = min(a_in, a_out)
                if a <= 0: continue
                sc = draw_scene(n, max(0, lt))
                if a < 1:
                    sc.putalpha(sc.getchannel("A").point(lambda v, a=a: int(v * a)))
                frame.alpha_composite(sc, (0, int(-30 * (1 - a_out)) if a_out < 1 else 0))
            # thin progress bar across the top, one segment per scene, like a story
            d = ImageDraw.Draw(frame); segw = (SW - 160 - 8 * (len(scenes) - 1)) / len(scenes)
            for i, (n, (s0, L)) in enumerate(starts.items()):
                x = 80 + i * (segw + 8); d.rounded_rectangle([x, 56, x + segw, 62], 3, fill=DIM)
                p = cl((t - s0) / L)
                if p > 0: d.rounded_rectangle([x, 56, x + segw * p, 62], 3, fill=INK)
            frame.convert("RGB").save(os.path.join(tmp, f"f{fi:04d}.png"), compress_level=1)
            if progress and fi % 60 == 0: progress(f"{fi}/{frames}")
        for vc, extra in [("libx264", {"crf": 18}), ("libopenh264", {"b:v": "8M"}), ("h264", {"b:v": "8M"})]:
            try:
                (ffmpeg.input(os.path.join(tmp, "f%04d.png"), framerate=FPS)
                 .output(out_path, vcodec=vc, pix_fmt="yuv420p", movflags="+faststart", r=FPS, **extra)
                 .overwrite_output().run(capture_stdout=True, capture_stderr=True))
                break
            except ffmpeg.Error:
                continue
        else:
            raise RuntimeError("No H.264 encoder available in this ffmpeg build")
        shutil.copy(os.path.join(tmp, f"f{frames-1:04d}.png"), os.path.splitext(out_path)[0] + "_poster.png")
        return out_path
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
