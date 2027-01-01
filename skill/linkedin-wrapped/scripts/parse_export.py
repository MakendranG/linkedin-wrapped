"""
Read LinkedIn analytics exports (.xlsx / .xls / .csv) into daily and monthly numbers.

    exec(open("scripts/parse_export.py").read())      # or: from parse_export import parse_linkedin_export
    res = parse_linkedin_export(["Content_2026.xlsx", "Followers_2026.xlsx"], year=2026)

Returns
    daily    {"dates": ["2026-01-01", ...every day of the year], "impressions": [...],
              "engagement": [...], "followers": [...]}   (0 on days the export has no row)
    monthly  {"impressions": [12], "engagement": [12], "followers": [12]}
    found    {"impressions": <days with data>, ...}
    missing  metrics not found in any file. Ask the user for them, never guess.
    years    years present in the files (use when the requested year isn't there)

In every sheet it looks for a header row with a "Date" column next to "Impressions",
"Engagements" or "New followers". LinkedIn changes its export now and then; anything it
can't find is listed in "missing".
"""
import datetime as _dt
import pandas as _pd

_WANT = {"impressions": ["impressions"], "engagement": ["engagements", "engagement"], "followers": ["new followers"]}


def _to_date(v):
    if v is None or (isinstance(v, float) and _pd.isna(v)):
        return None
    if isinstance(v, _dt.datetime):
        return v.date()
    if isinstance(v, _dt.date):
        return v
    if isinstance(v, (int, float)) and 20000 < v < 80000:
        return (_dt.datetime(1899, 12, 30) + _dt.timedelta(days=float(v))).date()
    s = str(v).strip()
    for f in ("%m/%d/%Y", "%Y-%m-%d", "%d/%m/%Y", "%b %d, %Y", "%Y-%m-%d %H:%M:%S"):
        try:
            return _dt.datetime.strptime(s[:19], f).date()
        except ValueError:
            pass
    try:
        return _pd.to_datetime(s).date()
    except Exception:
        return None


def _to_num(v):
    try:
        return float(str(v).replace(",", "").strip() or 0)
    except ValueError:
        return 0.0


def parse_linkedin_export(paths, year):
    if isinstance(paths, (str, bytes)) or hasattr(paths, "__fspath__"):
        paths = [paths]
    acc = {k: {} for k in _WANT}
    found, years = {}, set()
    for path in paths:
        p = str(path)
        sheets = {"csv": _pd.read_csv(p, header=None, dtype=object)} if p.lower().endswith(".csv") else \
            _pd.read_excel(p, sheet_name=None, header=None, dtype=object)
        for df in sheets.values():
            rows = df.values.tolist()
            for r, row in enumerate(rows):
                hdr = [str(x).strip().lower().replace("_", " ") if x is not None else "" for x in row]
                if "date" not in hdr:
                    continue
                di, hit = hdr.index("date"), False
                for key, names in _WANT.items():
                    if key in found:
                        continue
                    ci = next((i for i, h in enumerate(hdr) if h in names), None)
                    if ci is None:
                        continue
                    n = 0
                    for row2 in rows[r + 1:]:
                        d = _to_date(row2[di] if di < len(row2) else None)
                        if not d:
                            continue
                        years.add(d.year)
                        acc[key][d] = acc[key].get(d, 0.0) + _to_num(row2[ci] if ci < len(row2) else 0)
                        n += 1
                    if n:
                        found[key] = n
                        hit = True
                if hit:
                    break
    y = int(year)
    days = [_dt.date(y, 1, 1) + _dt.timedelta(days=i) for i in range((_dt.date(y + 1, 1, 1) - _dt.date(y, 1, 1)).days)]
    daily = {"dates": [d.isoformat() for d in days]}
    seen = {}
    for k in _WANT:
        daily[k] = [int(round(acc[k].get(d, 0))) for d in days]
        seen[k] = sum(1 for d in days if d in acc[k])
    monthly = {k: [sum(v for d, v in zip(days, daily[k]) if d.month == m) for m in range(1, 13)] for k in _WANT}
    return {"daily": daily, "monthly": monthly, "found": seen,
            "missing": [k for k in _WANT if not seen[k]], "years": sorted(years)}
