/* LinkedIn Wrapped – canvas renderer (shared by the web studio and the Node test).
   Pure drawing code: no DOM access. env.makeCanvas(w, h) must return a 2D-capable canvas. */
function createRenderer(env) {
  const W = 1080, H = 1350, XF = 0.45;
  const MON = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
  const cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
  const eo = p => { p = cl(p); return 1 - Math.pow(1 - p, 3); };
  const eio = p => { p = cl(p); return p < .5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2; };
  const back = p => { p = cl(p); const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(p - 1, 3) + c1 * Math.pow(p - 1, 2); };
  const P = (t, a, d, fn = eo) => fn((t - a) / d);
  const fmt = n => { n = +n; if (Math.abs(n) >= 1e6) return (n / 1e6).toFixed(1) + "M"; if (Math.abs(n) >= 1e4) return (n / 1e3).toFixed(1) + "k"; return Math.round(n).toLocaleString("en-US"); };
  const comma = n => Math.round(n).toLocaleString("en-US");
  const hexRgb = h => { h = h.replace("#", ""); if (h.length === 3) h = h.split("").map(c => c + c).join(""); const n = parseInt(h, 16); return [n >> 16 & 255, n >> 8 & 255, n & 255]; };
  const rgba = (h, a) => { const [r, g, b] = hexRgb(h); return `rgba(${r},${g},${b},${a})`; };
  const mixHex = (a, b, t) => { const x = hexRgb(a), y = hexRgb(b); return "#" + x.map((v, i) => Math.round(v + (y[i] - v) * t).toString(16).padStart(2, "0")).join(""); };
  const sum = a => a.reduce((s, v) => s + (+v || 0), 0);
  const argmax = a => { let m = -Infinity, k = 0; a.forEach((v, i) => { if (v > m) { m = v; k = i; } }); return k; };
  const cumsum = a => { let s = 0; return a.map(v => s += (+v || 0)); };
  function seeded(seed) { return () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  const DISPLAY = "'Sora','DM Sans','Segoe UI',Helvetica,Arial,sans-serif";
  const BODY = "'DM Sans','Segoe UI',Helvetica,Arial,sans-serif";
  const BG = "#080B18", INK = "#F6F7FB", MUTED = "#96A0BA", CELL0 = "#1C233A";

  function rr(ctx, x, y, w, h, r) {
    r = Math.max(0, Math.min(r, w / 2, h / 2));
    ctx.beginPath(); ctx.moveTo(x + r, y); ctx.lineTo(x + w - r, y); ctx.quadraticCurveTo(x + w, y, x + w, y + r);
    ctx.lineTo(x + w, y + h - r); ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h); ctx.lineTo(x + r, y + h);
    ctx.quadraticCurveTo(x, y + h, x, y + h - r); ctx.lineTo(x, y + r); ctx.quadraticCurveTo(x, y, x + r, y); ctx.closePath();
  }

  // grain tiles, built once
  const grain = [];
  for (let k = 0; k < 3; k++) {
    const c = env.makeCanvas(270, 338), g = c.getContext("2d"), img = g.createImageData(270, 338), r = seeded(7 + k);
    for (let i = 0; i < img.data.length; i += 4) { const v = r() * 255 | 0; img.data[i] = img.data[i + 1] = img.data[i + 2] = v; img.data[i + 3] = 255; }
    g.putImageData(img, 0, 0); grain.push(c);
  }

  function prepare(data, cfg) {
    const S = { cfg, daily: !!(data.dates && data.dates.length) };
    const pal = cfg.colors; S.A1 = pal[0]; S.A2 = pal[1]; S.A3 = pal[2];
    let m;
    if (S.daily) {
      m = { imp: Array(12).fill(0), eng: Array(12).fill(0), fol: Array(12).fill(0) };
      data.dates.forEach((d, i) => { const k = +d.slice(5, 7) - 1; m.imp[k] += +data.imp[i] || 0; m.eng[k] += +data.eng[i] || 0; m.fol[k] += +data.fol[i] || 0; });
    } else m = { imp: data.monthly.imp.map(Number), eng: data.monthly.eng.map(Number), fol: data.monthly.fol.map(Number) };
    S.m = m; S.TI = sum(m.imp); S.TE = sum(m.eng); S.TF = sum(m.fol);
    S.bmI = argmax(m.imp); S.bmF = argmax(m.fol);
    const h1 = sum(m.imp.slice(0, 6)), h2 = sum(m.imp.slice(6)); S.growth = h1 > 0 ? h2 / h1 : null;
    S.er = S.TI ? S.TE / S.TI * 100 : 0;
    S.series = cumsum(S.daily ? data.imp : m.imp);
    if (S.daily) {
      const bi = argmax(data.imp.map(Number)); S.bestDay = { date: data.dates[bi], v: +data.imp[bi], i: bi };
      const be = argmax(data.eng.map(Number)); S.bestEng = { date: data.dates[be], v: +data.eng[be], i: be };
      S.folDays = data.fol.filter(v => +v > 0).length;
      const first = new Date(data.dates[0] + "T00:00:00Z"), off = (first.getUTCDay() + 6) % 7;
      S.cells = data.dates.map((d, i) => { const k = i + off; return { wk: k / 7 | 0, wd: k % 7, half: +d.slice(5, 7) <= 6 ? 0 : 1, v: +data.eng[i] || 0, d }; });
      const w0 = [0, 1].map(h => Math.min(...S.cells.filter(c => c.half === h).map(c => c.wk)));
      S.cells.forEach(c => c.col = c.wk - w0[c.half]);
      S.ncols = Math.max(...S.cells.map(c => c.col)) + 1;
      const pos = data.eng.map(Number).filter(v => v > 0).sort((a, b) => a - b);
      const q = f => pos.length ? pos[Math.min(pos.length - 1, Math.floor(f * pos.length))] : 1;
      S.lv = [q(.25), q(.5), q(.75)];
    }
    S.levels = [CELL0, mixHex(CELL0, S.A3, .32), mixHex(CELL0, S.A3, .62), S.A3, mixHex(S.A3, "#ffffff", .55)];
    const base = { intro: 3.0, reach: 4.8, aud: 4.2, eng: 4.8, fin: 5.4 };
    let acc = 0; S.sched = [];
    ["intro", "reach", "aud", "eng", "fin"].forEach(id => { if (cfg.scenes[id] !== false) { const d = base[id] * (cfg.speed || 1); S.sched.push({ id, start: acc, dur: d }); acc += d; } });
    S.total = acc;
    const r = seeded(3);
    S.conf = Array.from({ length: 220 }, () => ({ x: 540 + (r() - .5) * 80, y: 1020, vx: (r() - .5) * 28, vy: -18 - r() * 16, s: 6 + r() * 7, c: [S.A1, S.A2, S.A3, INK, "#FFD250"][r() * 5 | 0], rot: r() * 6, spin: (r() - .5) * .6 }));
    S.photo = cfg.photo || null;
    S.initials = (cfg.name || "?").trim().split(/\s+/).slice(0, 2).map(w => w[0] || "").join("").toUpperCase() || "?";
    return S;
  }

  function drawFrame(ctx, t, S) {
    const cfg = S.cfg, A1 = S.A1, A2 = S.A2, A3 = S.A3;
    let BASE = 1;
    const alpha = a => { ctx.globalAlpha = BASE * cl(a); };
    const font = (size, w, fam) => { ctx.font = `${w} ${size}px ${fam || DISPLAY}`; };
    function gtext(s, x, y, size, c1, c2, a, glow) {
      font(size, 800); ctx.textBaseline = "top"; ctx.textAlign = "left";
      const w = ctx.measureText(s).width, g = ctx.createLinearGradient(x, 0, x + Math.max(1, w), 0);
      g.addColorStop(0, c1); g.addColorStop(1, c2); ctx.fillStyle = g;
      if (glow) { ctx.save(); alpha(a * .55); ctx.shadowColor = c1; ctx.shadowBlur = 70; ctx.fillText(s, x, y); ctx.restore(); }
      alpha(a); ctx.fillText(s, x, y); return w;
    }
    function txt(s, x, y, size, w, color, a, align = "left", fam) { if (a <= 0) return; font(size, w, fam); ctx.textAlign = align; ctx.textBaseline = "middle"; ctx.fillStyle = color; alpha(a); ctx.fillText(s, x, y); }
    function chip(s, x, y, color, a, size = 24) {
      if (a <= 0) return 0; font(size, 700); const w = ctx.measureText(s).width + size * 1.6, h = size * 2;
      alpha(a); rr(ctx, x, y, w, h, h / 2); ctx.fillStyle = rgba(color, .12); ctx.fill(); ctx.strokeStyle = rgba(color, .8); ctx.lineWidth = 2; ctx.stroke();
      ctx.fillStyle = color; ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText(s, x + w / 2, y + h / 2 + 1); return w;
    }
    function ring(cx, cy, r, width, ang, a) {
      let g; if (ctx.createConicGradient) { g = ctx.createConicGradient(ang, cx, cy); g.addColorStop(0, A1); g.addColorStop(.33, A2); g.addColorStop(.66, A3); g.addColorStop(1, A1); }
      else { g = ctx.createLinearGradient(cx - r, cy, cx + r, cy); g.addColorStop(0, A1); g.addColorStop(1, A2); }
      ctx.save(); alpha(a); ctx.strokeStyle = g; ctx.lineWidth = width; ctx.shadowColor = A2; ctx.shadowBlur = 40; ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.stroke(); ctx.restore();
    }
    function photo(cx, cy, r, a) {
      ctx.save(); alpha(a); ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.clip();
      if (S.photo) { const im = S.photo, s = Math.min(im.width, im.height), sx = (im.width - s) / 2, sy = Math.max(0, (im.height - s) * .2); ctx.drawImage(im, sx, sy, s, s, cx - r, cy - r, 2 * r, 2 * r); }
      else { const g = ctx.createLinearGradient(cx - r, cy - r, cx + r, cy + r); g.addColorStop(0, A1); g.addColorStop(1, "#283050"); ctx.fillStyle = g; ctx.fillRect(cx - r, cy - r, 2 * r, 2 * r);
        font(r * .72, 800); ctx.fillStyle = INK; ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText(S.initials, cx, cy + 4); }
      ctx.restore();
    }
    function sub(s, y, a) { txt(s, 84, y, 40, 500, MUTED, a, "left", BODY); }
    function caption(s1, s2, a1, a2, y = 1140) { txt(s1, 80, y + 20 * (1 - a1), 42, 800, INK, a1); if (s2) txt(s2, 80, y + 62 + 20 * (1 - a2), 33, 500, MUTED, a2, "left", BODY); }
    const dateLabel = iso => { const d = new Date(iso + "T00:00:00Z"); return MON[d.getUTCMonth()] + " " + d.getUTCDate(); };

    const SC = {
      intro(lt) {
        const a = P(lt, 0, .9);
        ctx.save(); alpha(a * .85); font(430, 800); ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.lineWidth = 3; ctx.strokeStyle = "rgba(255,255,255,.28)"; ctx.strokeText(String(cfg.year), W / 2, 380 - 40 * a); ctx.restore();
        const pa = P(lt, .2, .8, back), s = .7 + .3 * pa;
        ring(W / 2, 530, 222 * s, 14, -Math.PI / 2 + lt * .9, pa);
        photo(W / 2, 530, 200 * s, pa);
        const a2 = P(lt, .8, .7); txt(cfg.name || "", W / 2, 850 + 30 * (1 - a2), 66, 800, INK, a2, "center");
        const a3 = P(lt, 1.1, .7); txt(`My ${cfg.year} on LinkedIn`, W / 2, 925 + 30 * (1 - a3), 38, 500, MUTED, a3, "center", BODY);
        const a4 = P(lt, 1.5, .6); if (cfg.footer) { font(24, 700); const w = ctx.measureText(cfg.footer).width + 38.4; chip(cfg.footer, (W - w) / 2, 1000, A1, a4); }
      },
      reach(lt) {
        const a = P(lt, 0, .5); chip("REACH", 80, 110, A1, a);
        const cu = P(lt, .15, 1.6); gtext(fmt(S.TI * cu), 74, 190, 230, A1, A2, a, true);
        sub(`impressions in ${cfg.year}`, 490, P(lt, .5, .6));
        const X0 = 80, Y0 = 650, X1 = 1000, Y1 = 1010;
        for (let i = 0; i < 12; i++) txt(MON[i][0], X0 + (i + .5) * (X1 - X0) / 12, Y1 + 40, 24, 600, MUTED, a * .85, "center", BODY);
        const n = S.series.length, vmax = S.series[n - 1] || 1;
        const pt = i => [X0 + i * (X1 - X0) / (n - 1), Y1 - S.series[i] / vmax * (Y1 - Y0)];
        const pr = P(lt, .45, 2.2, eio), k = Math.max(1, Math.round(pr * (n - 1)));
        if (pr > 0) {
          ctx.save(); alpha(a); ctx.beginPath(); ctx.moveTo(...pt(0)); for (let i = 1; i <= k; i++) ctx.lineTo(...pt(i));
          const [hx, hy] = pt(k); ctx.lineTo(hx, Y1); ctx.lineTo(X0, Y1); ctx.closePath();
          const gf = ctx.createLinearGradient(0, Y0, 0, Y1); gf.addColorStop(0, rgba(A1, .45)); gf.addColorStop(1, rgba(A2, 0)); ctx.fillStyle = gf; ctx.fill();
          ctx.beginPath(); ctx.moveTo(...pt(0)); for (let i = 1; i <= k; i++) ctx.lineTo(...pt(i));
          const gl = ctx.createLinearGradient(X0, 0, X1, 0); gl.addColorStop(0, A1); gl.addColorStop(1, A2);
          ctx.strokeStyle = gl; ctx.lineWidth = 5; ctx.lineJoin = "round"; ctx.shadowColor = A2; ctx.shadowBlur = 26; ctx.stroke();
          const pulse = 1 + .25 * Math.sin(lt * 9); ctx.shadowBlur = 30; ctx.fillStyle = rgba(A2, .55); ctx.beginPath(); ctx.arc(hx, hy, 22 * pulse, 0, Math.PI * 2); ctx.fill();
          ctx.shadowBlur = 0; ctx.fillStyle = INK; ctx.beginPath(); ctx.arc(hx, hy, 10, 0, Math.PI * 2); ctx.fill(); ctx.restore();
        }
        if (S.bestDay) {
          const ca = P(lt, 2.75, .6, back);
          if (ca > 0) {
            const [x, y] = pt(S.bestDay.i), c = Math.min(1, ca);
            ctx.save(); alpha(c * .35); ctx.strokeStyle = INK; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(x, y + 14); ctx.lineTo(x, Y1); ctx.stroke(); ctx.restore();
            ctx.save(); alpha(c); ctx.strokeStyle = A2; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(x, y, 16 + 8 * Math.sin(lt * 6), 0, Math.PI * 2); ctx.stroke(); ctx.restore();
            const lab = `${dateLabel(S.bestDay.date)} · ${comma(S.bestDay.v)} in one day`; font(28, 700);
            const tw = ctx.measureText(lab).width + 44, bx = cl(x - tw - 24, 60, W - 60 - tw), by = y - 20 - 60 * ca;
            alpha(c); rr(ctx, bx, by - 30, tw, 60, 30); ctx.fillStyle = "rgba(255,255,255,.94)"; ctx.fill();
            ctx.fillStyle = BG; ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText(lab, bx + tw / 2, by + 1);
          }
        }
        const share = S.TI ? S.m.imp[S.bmI] / S.TI * 100 : 0;
        caption(`${MON[S.bmI]} alone brought ${share.toFixed(0)}% of the year`, S.growth ? `Reach was ${S.growth.toFixed(1)}x higher in the second half` : "", P(lt, 3.1, .6), P(lt, 3.35, .6));
      },
      aud(lt) {
        const a = P(lt, 0, .5); chip("AUDIENCE", 80, 110, A2, a);
        const cu = P(lt, .15, 1.6); gtext("+" + comma(S.TF * cu), 74, 190, 230, A2, A1, a, true);
        sub("new followers" + (cfg.totalFollowers ? `  ·  ${comma(cfg.totalFollowers)} total` : ""), 490, P(lt, .5, .6));
        const v = S.m.fol, vmax = Math.max(...v) || 1, X0 = 80, Y0 = 650, X1 = 1000, Y1 = 1010, gap = 18, bw = (X1 - X0 - gap * 11) / 12;
        v.forEach((val, i) => {
          const p = P(lt, .5 + i * .07, .7, back), h = Math.max(0, (Y1 - Y0) * val / vmax * p), x = X0 + i * (bw + gap), hi = i === S.bmF;
          if (h > 2) {
            ctx.save(); alpha(a); const g = ctx.createLinearGradient(0, Y1 - h, 0, Y1);
            g.addColorStop(0, hi ? A2 : "#5C688C"); g.addColorStop(1, hi ? A1 : "#343C5A"); ctx.fillStyle = g;
            if (hi) { ctx.shadowColor = A2; ctx.shadowBlur = 45; }
            rr(ctx, x, Y1 - h, bw, h, Math.min(bw * .35, h / 2)); ctx.fill(); ctx.restore();
          }
          txt(MON[i][0], x + bw / 2, Y1 + 40, 24, hi ? 800 : 600, hi ? INK : MUTED, a * .9, "center", BODY);
          if (hi && p > .8) { font(34, 800); ctx.textAlign = "center"; ctx.textBaseline = "bottom"; ctx.fillStyle = INK; alpha(cl((p - .8) / .2)); ctx.fillText("+" + comma(val), x + bw / 2, Y1 - h - 14); }
        });
        caption(`Best month: ${MON[S.bmF]}, +${comma(v[S.bmF])}`, S.daily ? `Someone new followed on ${S.folDays} days of the year` : "", P(lt, 2.2, .6), P(lt, 2.45, .6));
      },
      eng(lt) {
        const a = P(lt, 0, .5); chip("ENGAGEMENT", 80, 110, A3, a);
        const cu = P(lt, .15, 1.6); gtext(comma(S.TE * cu), 74, 190, 230, A3, A1, a, true);
        sub("reactions, comments and reposts", 490, P(lt, .5, .6));
        if (S.daily) {
          const gap = 4, cw = Math.min((920 - gap * (S.ncols - 1)) / S.ncols, (430 - 60) / 14 - gap), bwid = S.ncols * cw + (S.ncols - 1) * gap, X0 = (W - bwid) / 2;
          const HY = [650, 650 + 7 * (cw + gap) + 60];
          ["Jan – Jun", "Jul – Dec"].forEach((s, h) => txt(s, X0, HY[h] - 26, 24, 700, MUTED, a, "left", BODY));
          const lvl = v => v <= 0 ? 0 : 1 + (v > S.lv[0]) + (v > S.lv[1]) + (v > S.lv[2]);
          S.cells.forEach(c => {
            const order = c.col + (c.half ? S.ncols : 0), p = P(lt, .45 + order * .028, .35, back);
            if (p <= 0) return; const x = X0 + c.col * (cw + gap), y = HY[c.half] + c.wd * (cw + gap), s = cw * Math.min(1.15, p);
            alpha(a); ctx.fillStyle = S.levels[lvl(c.v)]; rr(ctx, x + (cw - s) / 2, y + (cw - s) / 2, s, s, Math.max(2, s * .25)); ctx.fill();
          });
          const ca = P(lt, 3.6, .5, back);
          if (ca > 0) { const c = S.cells[S.bestEng.i], x = X0 + c.col * (cw + gap) + cw / 2, y = HY[c.half] + c.wd * (cw + gap) + cw / 2;
            ctx.save(); alpha(Math.min(1, ca)); ctx.strokeStyle = INK; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(x, y, cw * .9 + 4 * Math.sin(lt * 7), 0, Math.PI * 2); ctx.stroke(); ctx.restore(); }
          const lx = X0 + bwid - 5 * 30, ly = HY[1] + 7 * (cw + gap) + 22;
          txt("less", lx - 14, ly + 11, 22, 500, MUTED, a * .9, "right", BODY);
          S.levels.forEach((c, i) => { alpha(a); ctx.fillStyle = c; rr(ctx, lx + i * 30, ly, 22, 22, 5); ctx.fill(); });
          txt("more", lx + 5 * 30 + 6, ly + 11, 22, 500, MUTED, a * .9, "left", BODY);
          caption(`${S.er.toFixed(1)}% engagement rate`, `Busiest day: ${dateLabel(S.bestEng.date)}, ${comma(S.bestEng.v)} engagements`, P(lt, 3.0, .6), P(lt, 3.25, .6), 1165);
        } else {
          const v = S.m.eng, vmax = Math.max(...v) || 1, X0 = 80, Y0 = 650, X1 = 1000, Y1 = 1010, gap = 18, bw = (X1 - X0 - gap * 11) / 12, hi = argmax(v);
          v.forEach((val, i) => { const p = P(lt, .5 + i * .07, .7, back), h = Math.max(0, (Y1 - Y0) * val / vmax * p), x = X0 + i * (bw + gap);
            if (h > 2) { alpha(a); ctx.fillStyle = i === hi ? A3 : "#3A4466"; rr(ctx, x, Y1 - h, bw, h, Math.min(bw * .35, h / 2)); ctx.fill(); }
            txt(MON[i][0], x + bw / 2, Y1 + 40, 24, 600, MUTED, a * .9, "center", BODY); });
          caption(`${S.er.toFixed(1)}% engagement rate`, `Busiest month: ${MON[hi]}`, P(lt, 3.0, .6), P(lt, 3.25, .6));
        }
      },
      fin(lt) {
        const a = P(lt, 0, .6);
        ring(146, 166, 74, 6, -Math.PI / 2 + lt * .9, a); photo(146, 166, 66, a);
        txt(cfg.name || "", 250, 146, 44, 800, INK, a); txt(`${cfg.year} on LinkedIn`, 250, 198, 30, 500, MUTED, a, "left", BODY);
        const cards = [[fmt(S.TI), "impressions", A1, A2], ["+" + comma(S.TF), "new followers", A2, A1], [comma(S.TE), "engagements", A3, A1],
          cfg.totalFollowers ? [comma(cfg.totalFollowers), "total followers", INK, MUTED] : [S.er.toFixed(1) + "%", "engagement rate", INK, MUTED]];
        cards.forEach(([v, lab, c1, c2], i) => {
          const p = P(lt, .3 + i * .14, .6, back); if (p <= 0) return; const q = Math.min(1, p);
          const x = 80 + (i % 2) * 470, y = 300 + (i / 2 | 0) * 290 + 40 * (1 - q);
          alpha(q); rr(ctx, x, y, 450, 260, 36); ctx.fillStyle = "rgba(255,255,255,.07)"; ctx.fill(); ctx.strokeStyle = "rgba(255,255,255,.18)"; ctx.lineWidth = 2; ctx.stroke();
          ctx.fillStyle = c1; rr(ctx, x + 36, y, 120, 6, 3); ctx.fill();
          let size = 92; font(size, 800); while (ctx.measureText(v).width > 380 && size > 40) { size -= 4; font(size, 800); }
          gtext(v, x + 34, y + 60, size, c1, c2, q, false);
          txt(lab, x + 38, y + 206, 30, 500, MUTED, q, "left", BODY);
        });
        if (cfg.headline) { const p = P(lt, 1.0, .6); let size = 58; font(size, 800); while (ctx.measureText(cfg.headline).width > 920 && size > 30) { size -= 2; font(size, 800); } gtext(cfg.headline, 80, 905 + 20 * (1 - p), size, A1, A2, p, true); }
        txt(cfg.thanks || "Thanks to everyone who read, commented and shared.", 84, 1030, 32, 500, MUTED, P(lt, 1.3, .6), "left", BODY);
        const p2 = P(lt, 1.6, .6); if (cfg.footer) chip(cfg.footer, 80, 1170, A1, p2, 26);
        if (cfg.hashtag) txt(cfg.hashtag, 1000, 1196, 28, 600, MUTED, p2, "right", BODY);
        const tc = lt - .9;
        if (tc > 0 && tc < 4.2) { const f = tc * 30, fa = cl(1 - (tc - 3) / 1.2);
          S.conf.forEach(c => { const x = c.x + c.vx * f, y = c.y + c.vy * f + .45 * f * f; if (y > H + 20) return;
            ctx.save(); alpha(fa); ctx.translate(x, y); ctx.rotate(c.rot + c.spin * f); ctx.fillStyle = c.c; ctx.fillRect(-c.s, -c.s * .35, c.s * 2, c.s * .7); ctx.restore(); }); }
      }
    };

    // background
    ctx.save(); ctx.globalAlpha = 1; ctx.fillStyle = BG; ctx.fillRect(0, 0, W, H);
    [[A1, .42, 170 + 120 * Math.sin(t * .35), 130 + 90 * Math.cos(t * .28), 620], [A3, .26, 1060 + 110 * Math.cos(t * .31), 1280 + 120 * Math.sin(t * .24), 560], [A2, .30, 870 + 160 * Math.sin(t * .22 + 1), 330 + 100 * Math.sin(t * .4), 500]]
      .forEach(([c, o, x, y, r]) => { const g = ctx.createRadialGradient(x, y, 0, x, y, r); g.addColorStop(0, rgba(c, o)); g.addColorStop(1, rgba(c, 0)); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H); });
    const v = ctx.createRadialGradient(W / 2, H / 2, H * .3, W / 2, H / 2, H * .78); v.addColorStop(0, "rgba(0,0,0,0)"); v.addColorStop(1, "rgba(0,0,0,.78)"); ctx.fillStyle = v; ctx.fillRect(0, 0, W, H);
    if (cfg.grain !== false) { ctx.globalAlpha = .05; ctx.drawImage(grain[Math.floor(t * 15) % 3], 0, 0, W, H); }
    ctx.restore();

    // scenes with crossfade and zoom
    S.sched.forEach((sc, idx) => {
      const s0 = sc.start, L = sc.dur; if (t < s0 - XF || t > s0 + L) return;
      const lt = t - s0, first = idx === 0, last = idx === S.sched.length - 1;
      const aIn = first ? 1 : eo((lt + XF) / XF), aOut = last ? 1 : cl((s0 + L - t) / XF), a = Math.min(aIn, aOut);
      if (a <= 0) return;
      const z = 1 + (aOut < 1 ? .06 * (1 - aOut) : 0) - (aIn < 1 ? .04 * (1 - aIn) : 0);
      ctx.save(); ctx.translate(W / 2, H / 2); ctx.scale(z, z); ctx.translate(-W / 2, -H / 2);
      BASE = a; SC[sc.id](Math.max(0, lt)); ctx.restore(); BASE = 1;
    });

    // story progress segments
    ctx.save(); ctx.globalAlpha = 1; const n = S.sched.length, segw = (W - 160 - 10 * (n - 1)) / n;
    S.sched.forEach((sc, i) => { const x = 80 + i * (segw + 10); ctx.fillStyle = "rgba(255,255,255,.24)"; rr(ctx, x, 52, segw, 6, 3); ctx.fill();
      const p = cl((t - sc.start) / sc.dur); if (p > 0) { ctx.fillStyle = "rgba(255,255,255,.92)"; rr(ctx, x, 52, segw * p, 6, 3); ctx.fill(); } });
    ctx.restore();
  }

  function caption(S, tone, firstComment) {
    const c = S.cfg, lines = [];
    const share = S.TI ? (S.m.imp[S.bmI] / S.TI * 100).toFixed(0) : 0;
    if (tone === "short") lines.push(`My ${c.year} on LinkedIn: ${fmt(S.TI)} impressions, +${comma(S.TF)} followers, ${comma(S.TE)} engagements.`);
    else if (tone === "thanks") { lines.push(`A quick thank-you as ${c.year} wraps up.`, "", `${comma(S.TF)} of you hit follow this year, and my posts were seen ${comma(S.TI)} times. Thanks for reading, pushing back in the comments and sharing.`); }
    else { lines.push(`${MON[S.bmI]} alone brought ${share}% of my LinkedIn reach this year.`, "", `My ${c.year}: ${comma(S.TI)} impressions, +${comma(S.TF)} new followers and ${comma(S.TE)} engagements.` + (S.bestDay ? ` Best single day: ${MON[+S.bestDay.date.slice(5, 7) - 1]} ${+S.bestDay.date.slice(8, 10)}, with ${comma(S.bestDay.v)} impressions.` : "")); }
    if (firstComment) lines.push("", "📖 To read more about this, check the first comment 👇");
    lines.push("", c.hashtag || "#LinkedInWrapped");
    return lines.join("\n");
  }

  return { W, H, prepare, drawFrame, caption, fmt, comma };
}
if (typeof module !== "undefined") module.exports = { createRenderer };
