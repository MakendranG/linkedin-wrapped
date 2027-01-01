"""
LinkedIn Wrapped: "Aurora" cut. A cinematic 1080x1350 (4:5) MP4, about 21 s.

Scenes
  1. Intro      - the year in giant outline type, your photo in a rotating gradient ring
  2. Reach      - impressions count up in gradient type; all 365 days draw as a glowing
                  cumulative curve; the best day gets a pulsing callout
  3. Audience   - new followers; monthly gradient bars with the best month lit
  4. Engagement - a full-year heatmap (one cell per day) that fills in week by week
  5. Finale     - glass stat cards, a headline figure and a confetti burst

Background: slowly drifting aurora light, film grain and a vignette. Transitions: zoom and fade.

Usage (any agent sandbox or Python 3.9+ with Pillow, numpy and ffmpeg-python; ffmpeg on PATH or
`pip install imageio-ffmpeg`. With no ffmpeg at all it writes an animated GIF instead):
    exec(open("scripts/render_aurora.py").read())
    render_aurora(cfg, "artifacts/wrapped-aurora.mp4")

cfg
  name, year, photo (path, optional)
  daily   {"dates": ["2026-01-01", ...], "impressions": [...], "engagement": [...], "followers": [...]}
          one value per day. Needed for the curve and the heatmap. Without it, monthly is used
          and the heatmap scene shows monthly bars instead.
  monthly {"impressions":[12], "engagement":[12], "followers":[12]}   (derived from daily if missing)
  total_followers  int, optional   (e.g. the "Total followers" figure on the analytics page)
  headline         str, optional   (e.g. "+86% impressions vs 2025", from the analytics page)
  accent           hex, default "#FF9900";  accent2 hex, default "#FF4F8B"
  footer           str, default "Made with AWS Quick"
Only pass numbers the user's own analytics show. The renderer never invents any.
"""
import os, math, shutil, tempfile, datetime as _dt
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import ffmpeg


def _ffmpeg_exe():
    """ffmpeg on PATH, else the binary bundled with the imageio-ffmpeg wheel, else None."""
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None

W, H, FPS = 1080, 1350, 30
BG0 = (8, 11, 24)
INK, MUTED, FAINT, CELL0 = (246, 247, 251), (150, 160, 186), (64, 74, 104), (28, 35, 58)
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MON1 = [m[0] for m in MON]

_FV = "/usr/share/fonts/google-noto-vf/NotoSans[wght].ttf"
_FB = ["/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"]
_FR = ["/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf", "C:/Windows/Fonts/arial.ttf"]
_fc = {}


def F(size, w=400):
    k = (int(size), int(w))
    if k in _fc:
        return _fc[k]
    f = None
    if os.path.exists(_FV):
        try:
            f = ImageFont.truetype(_FV, int(size)); f.set_variation_by_axes([int(w)])
        except Exception:
            f = None
    if f is None:
        p = next((p for p in (_FB if w >= 600 else _FR) if os.path.exists(p)), None)
        f = ImageFont.truetype(p, int(size)) if p else ImageFont.load_default()
    _fc[k] = f
    return f


def rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def fmt(n):
    n = float(n)
    if abs(n) >= 1e6: return f"{n/1e6:.1f}M"
    if abs(n) >= 1e4: return f"{n/1e3:.1f}k"
    return f"{int(round(n)):,}"


def comma(n): return f"{int(round(n)):,}"
def cl(x, a=0.0, b=1.0): return max(a, min(b, x))
def eo(p): p = cl(p); return 1 - (1 - p) ** 3
def eio(p): p = cl(p); return 4 * p ** 3 if p < .5 else 1 - (-2 * p + 2) ** 3 / 2
def back(p):
    p = cl(p); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (p - 1) ** 3 + c1 * (p - 1) ** 2
def P(t, a, d, fn=eo): return fn((t - a) / d) if d > 0 else (1.0 if t >= a else 0.0)


def fade(img, a):
    if a >= 1: return img
    img = img.copy(); img.putalpha(img.getchannel("A").point(lambda v: int(v * max(0, a)))); return img


def gradient(w, h, c1, c2, vertical=False):
    t = np.linspace(0, 1, h if vertical else w)
    c = np.array(c1)[None, :] * (1 - t[:, None]) + np.array(c2)[None, :] * t[:, None]
    arr = np.repeat(c[:, None, :], w, axis=1) if vertical else np.repeat(c[None, :, :], h, axis=0)
    return Image.fromarray(arr.astype(np.uint8), "RGB")


def gtext(text, f, c1, c2, stroke=0):
    """Text filled with a left-to-right gradient, as an RGBA image cropped to the ink."""
    box = f.getbbox(text, anchor="la", stroke_width=stroke)
    w, h = box[2] - box[0] + 8, box[3] - box[1] + 8
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).text((4 - box[0], 4 - box[1]), text, font=f, fill=255, anchor="la", stroke_width=stroke, stroke_fill=255)
    g = gradient(w, h, c1, c2).convert("RGBA"); g.putalpha(m)
    return g


def soft_glow(img, radius, strength=1.0):
    """Blurred copy padded by 1.5x radius on every side, so the glow is never clipped into a box.
    Place it at (x - pad, y - pad) where pad = int(radius * 1.5)."""
    pad = int(radius * 1.5)
    base = Image.new("RGBA", (img.width + 2 * pad, img.height + 2 * pad), (0, 0, 0, 0)); base.alpha_composite(img, (pad, pad))
    img = base
    w, h = img.size
    s = img.resize((max(1, w // 4), max(1, h // 4)), Image.BILINEAR).filter(ImageFilter.GaussianBlur(max(1, radius / 4)))
    s = s.resize((w, h), Image.BILINEAR)
    if strength != 1.0:
        s.putalpha(s.getchannel("A").point(lambda v: min(255, int(v * strength))))
    return s


def blob(size, color, alpha=170):
    y, x = np.mgrid[0:size, 0:size]
    d = np.sqrt((x - size / 2) ** 2 + (y - size / 2) ** 2) / (size / 2)
    a = np.clip(1 - d, 0, 1) ** 2.2 * alpha
    arr = np.zeros((size, size, 4), np.uint8); arr[..., :3] = color; arr[..., 3] = a.astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


class Stage:
    """Background (aurora, grain, vignette) built once and cheap to composite per frame."""

    def __init__(self, a1, a2):
        self.b1, self.b2, self.b3 = blob(1100, a1, 105), blob(1000, (46, 200, 190), 70), blob(900, a2, 80)
        y, x = np.mgrid[0:H, 0:W]
        d = np.sqrt(((x - W / 2) / (W * .62)) ** 2 + ((y - H / 2) / (H * .62)) ** 2)
        v = (np.clip(d - .55, 0, 1) * 1.4) ** 1.5 * 230
        va = np.zeros((H, W, 4), np.uint8); va[..., 3] = np.clip(v, 0, 230).astype(np.uint8)
        self.vig = Image.fromarray(va, "RGBA")
        rng = np.random.default_rng(7)
        self.grain = []
        for _ in range(3):
            n = rng.integers(0, 255, (H // 2, W // 2), dtype=np.uint8)
            g = np.zeros((H // 2, W // 2, 4), np.uint8); g[..., :3] = n[..., None]; g[..., 3] = 13
            self.grain.append(Image.fromarray(g, "RGBA").resize((W, H), Image.NEAREST))

    def frame(self, t):
        im = Image.new("RGBA", (W, H), BG0 + (255,))
        im.alpha_composite(self.b1, (int(-380 + 120 * math.sin(t * .35)), int(-420 + 90 * math.cos(t * .28))))
        im.alpha_composite(self.b2, (int(560 + 110 * math.cos(t * .31)), int(780 + 120 * math.sin(t * .24))))
        im.alpha_composite(self.b3, (int(420 + 160 * math.sin(t * .22 + 1)), int(-120 + 100 * math.sin(t * .4))))
        im.alpha_composite(self.vig)
        im.alpha_composite(self.grain[int(t * FPS / 2) % 3])
        return im


def ring_sprite(size, width, c1, c2, c3):
    y, x = np.mgrid[0:size, 0:size]
    cx = cy = size / 2
    r = np.sqrt((x - cx) ** 2 + (y - cy) ** 2)
    ang = (np.arctan2(y - cy, x - cx) / (2 * np.pi)) % 1
    seg = ang * 3
    cols = [np.array(c) for c in (c1, c2, c3, c1)]
    col = np.zeros((size, size, 3))
    for i in range(3):
        m = (seg >= i) & (seg < i + 1); t = (seg - i)[m][:, None]
        col[m] = cols[i] * (1 - t) + cols[i + 1] * t
    a = np.clip(1 - np.abs(r - (size / 2 - width / 2 - 2)) / (width / 2), 0, 1)
    arr = np.zeros((size, size, 4), np.uint8); arr[..., :3] = col; arr[..., 3] = (np.clip(a * 1.6, 0, 1) * 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def circle_photo(path, size, fallback_text, accent):
    big = size * 2
    m = Image.new("L", (big, big), 0); ImageDraw.Draw(m).ellipse([0, 0, big - 1, big - 1], fill=255)
    if path and os.path.exists(path):
        im = Image.open(path).convert("RGB"); s = min(im.size)
        im = im.crop(((im.width - s) // 2, 0, (im.width - s) // 2 + s, s)).resize((big, big), Image.LANCZOS)
    else:
        im = gradient(big, big, accent, (40, 48, 80)).convert("RGB")
        ImageDraw.Draw(im).text((big / 2, big / 2), fallback_text, font=F(big * .36, 800), fill=INK, anchor="mm")
    out = Image.new("RGBA", (big, big), (0, 0, 0, 0)); out.paste(im, (0, 0), m)
    return out.resize((size, size), Image.LANCZOS)


def chip(d, x, y, text, c, a=1.0, size=24):
    f = F(size, 700); tw = f.getlength(text) + size * 1.6
    d.rounded_rectangle([x, y, x + tw, y + size * 2], size, outline=c + (int(200 * a),), width=2, fill=c + (int(28 * a),))
    d.text((x + tw / 2, y + size), text, font=f, fill=c + (int(255 * a),), anchor="mm")
    return tw


def render_aurora(cfg, out_path, progress=None):
    A1, A2 = rgb(cfg.get("accent", "#FF9900")), rgb(cfg.get("accent2", "#FF4F8B"))
    TEAL = (46, 214, 196)
    year = int(cfg.get("year", 2026)); name = cfg.get("name", "")
    daily = cfg.get("daily")
    if daily:
        dates = [_dt.date.fromisoformat(s) for s in daily["dates"]]
        di, de, df = (np.array(daily[k], float) for k in ("impressions", "engagement", "followers"))
        monthly = {k: [float(sum(v for d_, v in zip(dates, arr) if d_.month == m + 1)) for m in range(12)]
                   for k, arr in (("impressions", di), ("engagement", de), ("followers", df))}
    else:
        monthly = {k: [float(x) for x in cfg["monthly"][k]] for k in ("impressions", "engagement", "followers")}
        dates = None
    TI, TE, TF = (sum(monthly[k]) for k in ("impressions", "engagement", "followers"))
    bm_f = int(np.argmax(monthly["followers"]))
    share_dec = monthly["impressions"][11] / TI * 100 if TI else 0
    bm_i = int(np.argmax(monthly["impressions"]))
    if dates:
        bi = int(np.argmax(di)); best_day = (dates[bi], di[bi]); be = int(np.argmax(de))
        fdays = int((df > 0).sum())
    er = TE / TI * 100 if TI else 0
    total_f = cfg.get("total_followers"); headline = cfg.get("headline")
    footer = cfg.get("footer", "Made with AWS Quick")

    stage = Stage(A1, A2)
    ring = ring_sprite(460, 14, A1, A2, TEAL); ring_glow = soft_glow(ring, 40, 1.4)
    ini = "".join(w[0] for w in name.split()[:2]).upper() or "?"
    photo = circle_photo(cfg.get("photo"), 400, ini, A1)
    photo_s = circle_photo(cfg.get("photo"), 132, ini, A1)
    ring_s = ring_sprite(152, 6, A1, A2, TEAL)

    SC = [("intro", 3.0), ("reach", 4.8), ("aud", 4.2), ("eng", 4.8), ("fin", 5.4)]
    starts, acc = [], 0.0
    for n, L in SC: starts.append((n, acc, L)); acc += L
    TOTAL = acc; XF = .45

    # ---------- precomputed pieces ----------
    big_imp_final = gtext(fmt(TI), F(230, 900), A1, A2); big_imp_glow = soft_glow(big_imp_final, 60, .9)
    big_fol_final = gtext("+" + comma(TF), F(230, 900), A2, A1); big_fol_glow = soft_glow(big_fol_final, 60, .9)
    big_eng_final = gtext(comma(TE), F(230, 900), TEAL, A1); big_eng_glow = soft_glow(big_eng_final, 60, .9)
    year_outline = Image.new("RGBA", (W, 520), (0, 0, 0, 0))
    ImageDraw.Draw(year_outline).text((W / 2, 260), str(year), font=F(430, 900), fill=(0, 0, 0, 0), stroke_width=3, stroke_fill=(255, 255, 255, 70), anchor="mm")

    # cumulative curve points (chart box)
    CX0, CY0, CX1, CY1 = 80, 640, 1000, 1010
    series = np.cumsum(di) if dates else np.cumsum(monthly["impressions"])
    npts = len(series); vmax = series[-1] or 1
    cpts = [(CX0 + i * (CX1 - CX0) / (npts - 1), CY1 - v / vmax * (CY1 - CY0)) for i, v in enumerate(series)]

    # heatmap geometry: two half-year blocks of weeks x 7 days
    cells = []
    if dates:
        lv = np.quantile(de[de > 0], [.25, .5, .75]) if (de > 0).any() else [1, 2, 3]
        start = dates[0]; off = start.weekday()
        for i, (d_, v) in enumerate(zip(dates, de)):
            k = i + off; wk, wd = k // 7, k % 7
            half = 0 if d_.month <= 6 else 1
            cells.append((wk, wd, half, v, d_))
        w0 = {0: min(c[0] for c in cells if c[2] == 0), 1: min(c[0] for c in cells if c[2] == 1)}
        ncols = max(max(c[0] - w0[c[2]] for c in cells if c[2] == h) + 1 for h in (0, 1))
        gap = 4
        cw = min((920 - gap * (ncols - 1)) / ncols, (430 - 60) / 14 - gap)
        bwid = ncols * cw + (ncols - 1) * gap
        HX0 = (W - bwid) / 2
        HY = {0: 650, 1: 650 + 7 * (cw + gap) + 60}

        def lvl(v):
            if v <= 0: return 0
            return 1 + int(v > lv[0]) + int(v > lv[1]) + int(v > lv[2])
        LV = [CELL0, mix(CELL0, TEAL, .32), mix(CELL0, TEAL, .62), TEAL, (178, 255, 236)]

    # confetti
    rng = np.random.default_rng(3)
    conf = [(540 + rng.normal(0, 40), 1020, rng.uniform(-14, 14), rng.uniform(-34, -18), rng.uniform(6, 13),
             [A1, A2, TEAL, INK, (255, 210, 80)][rng.integers(0, 5)], rng.uniform(0, 6), rng.uniform(-.3, .3)) for _ in range(220)]

    def scene(n, t):
        L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
        if n == "intro":
            a = P(t, 0, .9)
            L.alpha_composite(fade(year_outline, a * .9), (0, int(120 - 40 * a)))
            pa = P(t, .2, .8, back)
            rr = ring.rotate(-t * 50, resample=Image.BICUBIC)
            rg = ring_glow.rotate(-t * 50, resample=Image.BILINEAR)
            s = .7 + .3 * pa
            for spr, al in ((rg, .9 * pa), (rr, pa)):
                sp = spr.resize((int(spr.width * s), int(spr.height * s)), Image.BILINEAR)
                L.alpha_composite(fade(sp, al), ((W - sp.width) // 2, 300 + (460 - sp.height) // 2))
            ph = photo.resize((int(400 * s), int(400 * s)), Image.LANCZOS)
            L.alpha_composite(fade(ph, pa), ((W - ph.width) // 2, 330 + (400 - ph.height) // 2))
            a2 = P(t, .8, .7)
            d.text((W / 2, 850 + 30 * (1 - a2)), name, font=F(66, 800), fill=INK + (int(255 * a2),), anchor="mm")
            a3 = P(t, 1.1, .7)
            d.text((W / 2, 925 + 30 * (1 - a3)), f"My {year} on LinkedIn", font=F(38, 500), fill=MUTED + (int(255 * a3),), anchor="mm")
            a4 = P(t, 1.5, .6)
            if footer:
                f = F(24, 700); tw = f.getlength(footer) + 40
                chip(d, (W - tw) / 2, 1000, footer, A1, a4)

        elif n == "reach":
            a = P(t, 0, .5)
            chip(d, 80, 110, "REACH", A1, a)
            cu = P(t, .15, 1.6)
            L.alpha_composite(fade(big_imp_glow, .8 * cu), (74 - 90, 182 - 90))
            L.alpha_composite(fade(gtext(fmt(TI * cu), F(230, 900), A1, A2), a), (74, 182))
            d.text((84, 470), "impressions in " + str(year), font=F(40, 500), fill=MUTED + (int(255 * P(t, .5, .6)),))
            # month ticks
            for i in range(12):
                x = CX0 + (i + .5) * (CX1 - CX0) / 12
                d.text((x, CY1 + 40), MON1[i], font=F(24, 600), fill=MUTED + (int(200 * a),), anchor="mm")
            pr = P(t, .45, 2.2, eio); k = max(1, int(pr * (npts - 1)))
            if pr > 0:
                S = 2; ox, oy = CX0 - 20, CY0 - 60
                bw, bh = CX1 - CX0 + 40, CY1 - CY0 + 80
                big = Image.new("RGBA", (bw * S, bh * S), (0, 0, 0, 0)); bd = ImageDraw.Draw(big)
                pts = [((x - ox) * S, (y - oy) * S) for x, y in cpts[:k + 1]]
                m = Image.new("L", big.size, 0)
                ImageDraw.Draw(m).polygon(pts + [(pts[-1][0], (CY1 - oy) * S), (pts[0][0], (CY1 - oy) * S)], fill=255)
                gfill = gradient(big.width, big.height, A1, A2).convert("RGBA")
                ga = np.linspace(110, 0, big.height)[:, None].repeat(big.width, 1).astype(np.uint8)
                gfill.putalpha(Image.fromarray(ga, "L"))
                big.paste(gfill, (0, 0), m)
                bd.line(pts, fill=A1 + (255,), width=5 * S, joint="curve")
                sm = big.resize((bw, bh), Image.LANCZOS)
                glow = Image.new("RGBA", (bw // 4, bh // 4), (0, 0, 0, 0))
                ImageDraw.Draw(glow).line([((x - ox) / 4, (y - oy) / 4) for x, y in cpts[:k + 1]], fill=A2 + (255,), width=4)
                glow = glow.filter(ImageFilter.GaussianBlur(5)).resize((bw, bh), Image.BILINEAR)
                L.alpha_composite(glow, (ox, oy)); L.alpha_composite(sm, (ox, oy))
                hx, hy = cpts[k]
                pulse = 1 + .25 * math.sin(t * 9)
                gd = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
                ImageDraw.Draw(gd).ellipse([60 - 26 * pulse, 60 - 26 * pulse, 60 + 26 * pulse, 60 + 26 * pulse], fill=A2 + (150,))
                L.alpha_composite(gd.filter(ImageFilter.GaussianBlur(10)), (int(hx - 60), int(hy - 60)))
                d.ellipse([hx - 10, hy - 10, hx + 10, hy + 10], fill=INK + (255,))
            if dates:
                ca = P(t, 2.75, .6, back)
                if ca > 0:
                    x, y = cpts[bi]
                    d.line([(x, y + 14), (x, CY1)], fill=INK + (int(90 * min(1, ca)),), width=2)
                    r = 16 + 10 * math.sin(t * 6)
                    d.ellipse([x - r, y - r, x + r, y + r], outline=A2 + (int(220 * min(1, ca)),), width=3)
                    lab = f"{best_day[0].strftime('%b %-d')} · {comma(best_day[1])} in one day"
                    f = F(28, 700); tw = f.getlength(lab) + 44
                    bx = cl(x - tw - 24, 60, W - 60 - tw); by = y - 20 - 60 * ca
                    d.rounded_rectangle([bx, by - 30, bx + tw, by + 30], 30, fill=(255, 255, 255, int(235 * min(1, ca))))
                    d.text((bx + tw / 2, by), lab, font=f, fill=BG0 + (int(255 * min(1, ca)),), anchor="mm")
            c1 = P(t, 3.1, .6)
            d.text((80, 1118 + 20 * (1 - c1)), f"{MON[bm_i]} alone brought {share_dec:.0f}% of the year", font=F(42, 800), fill=INK + (int(255 * c1),))
            h1, h2 = sum(monthly["impressions"][:6]), sum(monthly["impressions"][6:])
            if h1:
                c2 = P(t, 3.35, .6)
                d.text((80, 1180 + 20 * (1 - c2)), f"Reach grew {h2/h1:.1f}x in the second half", font=F(34, 500), fill=MUTED + (int(255 * c2),))

        elif n == "aud":
            a = P(t, 0, .5)
            chip(d, 80, 110, "AUDIENCE", A2, a)
            cu = P(t, .15, 1.6)
            L.alpha_composite(fade(big_fol_glow, .8 * cu), (74 - 90, 182 - 90))
            L.alpha_composite(fade(gtext("+" + comma(TF * cu), F(230, 900), A2, A1), a), (74, 182))
            sub = "new followers" + (f"  ·  {comma(total_f)} total" if total_f else "")
            d.text((84, 470), sub, font=F(40, 500), fill=MUTED + (int(255 * P(t, .5, .6)),))
            vals = monthly["followers"]; vmx = max(vals) or 1
            BX0, BY0, BX1, BY1 = 80, 640, 1000, 1010; bgap = 18; bw = (BX1 - BX0 - bgap * 11) / 12
            for i, v in enumerate(vals):
                p = P(t, .5 + i * .07, .7, back)
                h = max(0, (BY1 - BY0) * v / vmx * p)
                x = BX0 + i * (bw + bgap)
                hi = i == bm_f
                if h > 2:
                    g = gradient(int(bw), int(h) + 1, A2 if hi else (92, 104, 140), A1 if hi else (52, 60, 90), vertical=True).convert("RGBA")
                    mk = Image.new("L", (int(bw) * 2, (int(h) + 1) * 2), 0)
                    ImageDraw.Draw(mk).rounded_rectangle([0, 0, int(bw) * 2 - 1, (int(h) + 1) * 2 - 1], int(bw * .7), fill=255)
                    g.putalpha(mk.resize(g.size, Image.LANCZOS))
                    if hi:
                        L.alpha_composite(soft_glow(g, 50, 1.3), (int(x) - 75, int(BY1 - h) - 75))
                    L.alpha_composite(g, (int(x), int(BY1 - h)))
                d.text((x + bw / 2, BY1 + 40), MON1[i], font=F(24, 700 if hi else 600), fill=(INK if hi else MUTED) + (int(230 * a),), anchor="mm")
                if hi and p > .8:
                    d.text((x + bw / 2, BY1 - h - 26), "+" + comma(v), font=F(34, 800), fill=INK + (int(255 * cl((p - .8) / .2)),), anchor="ms")
            c1 = P(t, 2.2, .6)
            d.text((80, 1118 + 20 * (1 - c1)), f"Best month: {MON[bm_f]}, +{comma(vals[bm_f])}", font=F(42, 800), fill=INK + (int(255 * c1),))
            if dates:
                c2 = P(t, 2.45, .6)
                d.text((80, 1180 + 20 * (1 - c2)), f"Someone new followed on {fdays} days of the year", font=F(34, 500), fill=MUTED + (int(255 * c2),))

        elif n == "eng":
            a = P(t, 0, .5)
            chip(d, 80, 110, "ENGAGEMENT", TEAL, a)
            cu = P(t, .15, 1.6)
            L.alpha_composite(fade(big_eng_glow, .8 * cu), (74 - 90, 182 - 90))
            L.alpha_composite(fade(gtext(comma(TE * cu), F(230, 900), TEAL, A1), a), (74, 182))
            d.text((84, 470), "reactions, comments and reposts", font=F(40, 500), fill=MUTED + (int(255 * P(t, .5, .6)),))
            if dates:
                for half in (0, 1):
                    lab = f"Jan – Jun" if half == 0 else "Jul – Dec"
                    d.text((HX0, HY[half] - 38), lab, font=F(24, 700), fill=MUTED + (int(230 * a),))
                for (wk, wd, half, v, d_) in cells:
                    col = wk - w0[half]
                    order = col + (ncols if half else 0)
                    p = P(t, .45 + order * .028, .35, back)
                    if p <= 0: continue
                    x = HX0 + col * (cw + gap); y = HY[half] + wd * (cw + gap)
                    s = cw * min(1.15, p)
                    c = LV[lvl(v)]
                    d.rounded_rectangle([x + (cw - s) / 2, y + (cw - s) / 2, x + (cw + s) / 2, y + (cw + s) / 2], max(2, s * .25), fill=c + (255,))
                # best engagement day ring
                ca = P(t, 3.6, .5, back)
                if ca > 0:
                    wk, wd, half, v, d_ = cells[be]
                    x = HX0 + (wk - w0[half]) * (cw + gap) + cw / 2; y = HY[half] + wd * (cw + gap) + cw / 2
                    r = cw * .9 + 4 * math.sin(t * 7)
                    d.ellipse([x - r, y - r, x + r, y + r], outline=INK + (int(230 * min(1, ca)),), width=3)
                # legend
                lx = HX0 + bwid - 5 * 30 - 60
                ly = HY[1] + 7 * (cw + gap) + 24
                d.text((lx - 14, ly + 11), "less", font=F(22, 500), fill=MUTED + (int(200 * a),), anchor="rm")
                for i, c in enumerate(LV):
                    d.rounded_rectangle([lx + i * 30, ly, lx + i * 30 + 22, ly + 22], 5, fill=c + (int(255 * a),))
                d.text((lx + 5 * 30 + 6, ly + 11), "more", font=F(22, 500), fill=MUTED + (int(200 * a),), anchor="lm")
                cap1 = f"{er:.1f}% engagement rate"
                cap2 = f"Busiest day: {cells[be][4].strftime('%b %-d')}, {comma(cells[be][3])} engagements"
            else:
                cap1, cap2 = f"{er:.1f}% engagement rate", ""
            c1 = P(t, 3.0, .6)
            d.text((80, 1150 + 20 * (1 - c1)), cap1, font=F(42, 800), fill=INK + (int(255 * c1),))
            if cap2:
                c2 = P(t, 3.25, .6)
                d.text((80, 1212 + 20 * (1 - c2)), cap2, font=F(32, 500), fill=MUTED + (int(255 * c2),))

        elif n == "fin":
            a = P(t, 0, .6)
            L.alpha_composite(fade(ring_s.rotate(-t * 50, resample=Image.BICUBIC), a), (70, 90))
            L.alpha_composite(fade(photo_s, a), (80, 100))
            d.text((250, 128), name, font=F(44, 800), fill=INK + (int(255 * a),))
            d.text((250, 188), f"{year} on LinkedIn", font=F(30, 500), fill=MUTED + (int(255 * a),))
            cells4 = [(fmt(TI), "impressions", (A1, A2)), ("+" + comma(TF), "new followers", (A2, A1)),
                      (comma(TE), "engagements", (TEAL, A1))]
            cells4.append((comma(total_f), "total followers", (INK, MUTED)) if total_f else (f"{er:.1f}%", "engagement rate", (INK, MUTED)))
            for i, (v, lab, (g1, g2)) in enumerate(cells4):
                p = P(t, .3 + i * .14, .6, back)
                if p <= 0: continue
                cx, cy = 80 + (i % 2) * 470, 300 + (i // 2) * 290
                dy = 40 * (1 - min(1, p))
                card = Image.new("RGBA", (450, 260), (0, 0, 0, 0)); cd = ImageDraw.Draw(card)
                cd.rounded_rectangle([0, 0, 449, 259], 36, fill=(255, 255, 255, 18), outline=(255, 255, 255, 46), width=2)
                cd.rounded_rectangle([0, 0, 449, 6], 3, fill=g1 + (200,))
                tx = gtext(v, F(92, 900), g1, g2)
                card.alpha_composite(tx, (34, 56))
                cd.text((38, 190), lab, font=F(30, 500), fill=MUTED + (255,))
                L.alpha_composite(fade(card, min(1, p)), (cx, int(cy + dy)))
            if headline:
                p = P(t, 1.0, .6)
                hl = gtext(headline, F(56, 900), A1, A2)
                if hl.width > W - 160:
                    hl = hl.resize((W - 160, int(hl.height * (W - 160) / hl.width)), Image.LANCZOS)
                L.alpha_composite(fade(soft_glow(hl, 40, .8), p), (80 - 60, int(904 + 20 * (1 - p)) - 60))
                L.alpha_composite(fade(hl, p), (80, int(904 + 20 * (1 - p))))
            p = P(t, 1.3, .6)
            d.text((84, 1010 + 16 * (1 - p)), "Thanks to everyone who read, commented and shared.", font=F(32, 500), fill=MUTED + (int(255 * p),))
            p = P(t, 1.6, .6)
            if footer:
                chip(d, 80, 1170, footer, A1, p, 26)
            d.text((1000, 1196), "#LinkedInWrapped", font=F(28, 600), fill=MUTED + (int(255 * p),), anchor="rm")
            # confetti burst
            tc = t - .9
            if 0 < tc < 4.2:
                f = tc * 30
                for (x0, y0, vx, vy, s, c, rot, spin) in conf:
                    x = x0 + vx * f; y = y0 + vy * f + .45 * f * f
                    if y > H + 20: continue
                    al = int(255 * cl(1 - (tc - 3.0) / 1.2))
                    ang = rot + spin * f
                    dx, dy2 = math.cos(ang) * s, math.sin(ang) * s * .5
                    d.polygon([(x - dx, y - dy2), (x + dy2, y - dx * .5), (x + dx, y + dy2), (x - dy2, y + dx * .5)], fill=c + (al,))
        return L

    frames = int(TOTAL * FPS)
    proc, used, gif = None, None, None
    exe = _ffmpeg_exe()
    if exe is None:
        # No ffmpeg anywhere (some Claude/ChatGPT sandboxes): write an animated GIF instead.
        out_path = os.path.splitext(out_path)[0] + ".gif"; gif = []
        if progress: progress("no ffmpeg found, writing a GIF instead")
    else:
        # Frames are piped straight into ffmpeg: no frame files on disk (grainy PNGs need >1 GB).
        for vc, extra in [("libx264", {"crf": 17, "preset": "medium"}), ("libopenh264", {"b:v": "10M"}), ("h264", {"b:v": "10M"})]:
            try:
                proc = (ffmpeg.input("pipe:", format="rawvideo", pix_fmt="rgb24", s=f"{W}x{H}", framerate=FPS)
                        .output(out_path, vcodec=vc, pix_fmt="yuv420p", movflags="+faststart", r=FPS, **extra)
                        .overwrite_output().run_async(cmd=exe, pipe_stdin=True, pipe_stderr=True, quiet=False))
                proc.stdin.write(stage.frame(0).convert("RGB").tobytes())
                used = vc
                break
            except Exception:
                try:
                    if proc: proc.kill()
                except Exception:
                    pass
                proc = None
        if proc is None:
            raise RuntimeError("ffmpeg has no H.264 encoder (tried libx264, libopenh264, h264)")
    last = None
    try:
        for fi in range(frames):
            t = fi / FPS
            fr = stage.frame(t)
            for n, s0, Ln in starts:
                if t < s0 - XF or t > s0 + Ln: continue
                lt = t - s0
                a_in = 1.0 if n == "intro" else eo((lt + XF) / XF)
                a_out = 1.0 if n == "fin" else cl((s0 + Ln - t) / XF)
                al = min(a_in, a_out)
                if al <= 0: continue
                sc = scene(n, max(0.0, lt))
                z = 1.0 + (.06 * (1 - a_out) if a_out < 1 else 0) + (-.04 * (1 - a_in) if a_in < 1 else 0)
                if abs(z - 1) > 1e-3:
                    zw, zh = int(W * z), int(H * z)
                    zs = sc.resize((zw, zh), Image.BILINEAR)
                    if z > 1:
                        sc = zs.crop(((zw - W) // 2, (zh - H) // 2, (zw - W) // 2 + W, (zh - H) // 2 + H))
                    else:
                        sc = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sc.alpha_composite(zs, ((W - zw) // 2, (H - zh) // 2))
                fr.alpha_composite(fade(sc, al))
            d = ImageDraw.Draw(fr); segw = (W - 160 - 10 * (len(SC) - 1)) / len(SC)
            for i, (n, s0, Ln) in enumerate(starts):
                x = 80 + i * (segw + 10)
                d.rounded_rectangle([x, 52, x + segw, 58], 3, fill=(255, 255, 255, 60))
                p = cl((t - s0) / Ln)
                if p > 0: d.rounded_rectangle([x, 52, x + segw * p, 58], 3, fill=(255, 255, 255, 235))
            last = fr.convert("RGB")
            if gif is not None:
                if fi % 3 == 0: gif.append(last.resize((540, 675), Image.LANCZOS).quantize(160))
            elif fi > 0:
                proc.stdin.write(last.tobytes())
            if progress and fi % 90 == 0: progress(f"{fi}/{frames}")
    finally:
        rc, err = 0, b""
        if proc is not None:
            proc.stdin.close()
            err = proc.stderr.read() if proc.stderr else b""
            rc = proc.wait()
    if gif:
        gif[0].save(out_path, save_all=True, append_images=gif[1:] + [gif[-1]] * 15, duration=100, loop=0, optimize=True)
    if rc != 0:
        raise RuntimeError(f"ffmpeg ({used}) failed: " + err.decode(errors="ignore")[-400:])
    if last is not None:
        last.save(os.path.splitext(out_path)[0] + "_poster.png")
    return out_path
