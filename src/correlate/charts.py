"""Charts as plain SVG text. No JavaScript, no outside files. Every chart has a title, labelled axes and a
written caption saying what it shows and what it does not."""

from __future__ import annotations

import math
from html import escape

INK, MUTED, GRID, A, B = "var(--ink)", "var(--muted)", "var(--grid)", "var(--series-a)", "var(--series-b)"


def _frame(title: str, w: int, h: int, body: str, caption: str) -> str:
    return (
        f'<figure><svg viewBox="0 0 {w} {h}" style="max-width:{w}px" role="img" aria-label="{escape(title)}" xmlns="http://www.w3.org/2000/svg">'
        f"<title>{escape(title)}</title>"
        f'<text x="0" y="16" font-size="14" font-weight="600" fill="{INK}">{escape(title)}</text>{body}</svg>'
        f"<figcaption>{escape(caption)}</figcaption></figure>"
    )


def _text(x, y, s, anchor="start", size=11, fill=MUTED, weight="400"):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" fill="{fill}" font-weight="{weight}">{escape(str(s))}</text>'


def forest(rows: list[dict], title: str, x_label: str, caption: str) -> str:
    """rows: {label, train: (est, low, high) or None, test: (est, low, high) or None}. Odds ratios on a log scale."""
    left, right, top, row_h = 210, 40, 46, 24
    w = 720
    h = top + row_h * len(rows) + 60
    vals = [v for r in rows for k in ("train", "test") if r[k] for v in r[k][1:]]
    lo, hi = min(min(vals), 0.8), max(max(vals), 1.25)
    lo, hi = math.log(lo) - 0.05, math.log(hi) + 0.05

    def X(v):
        return left + (math.log(v) - lo) / (hi - lo) * (w - left - right)

    body = []
    ticks = [t for t in (0.25, 0.5, 0.67, 0.8, 1, 1.25, 1.5, 2, 3, 4, 6) if lo <= math.log(t) <= hi]
    base = top + row_h * len(rows)
    for t in ticks:
        body.append(f'<line x1="{X(t):.1f}" x2="{X(t):.1f}" y1="{top - 6}" y2="{base}" stroke="{GRID}" stroke-width="{1.5 if t == 1 else 0.6}"/>')
        body.append(_text(X(t), base + 16, f"{t:g}", "middle"))
    body.append(_text((left + w - right) / 2, base + 36, x_label, "middle", 12, INK))
    for i, r in enumerate(rows):
        y = top + i * row_h + row_h / 2
        body.append(_text(left - 8, y + 4, r["label"], "end", 11, INK))
        for k, color, dy in (("train", A, -4), ("test", B, 4)):
            if r[k]:
                est, lo_k, hi_k = r[k]
                body.append(f'<line x1="{X(lo_k):.1f}" x2="{X(hi_k):.1f}" y1="{y + dy:.1f}" y2="{y + dy:.1f}" stroke="{color}" stroke-width="2"/>')
                body.append(f'<circle cx="{X(est):.1f}" cy="{y + dy:.1f}" r="3.5" fill="{color}"/>')
    body.append(f'<circle cx="{left}" cy="32" r="4" fill="{A}"/>' + _text(left + 8, 36, "earlier period (training)"))
    body.append(f'<circle cx="{left + 170}" cy="32" r="4" fill="{B}"/>' + _text(left + 178, 36, "later period (test)"))
    return _frame(title, w, h, "".join(body), caption)


def _axes(w, h, left, top, right, bottom, x_label, y_label):
    out = [
        f'<line x1="{left}" x2="{w - right}" y1="{h - bottom}" y2="{h - bottom}" stroke="{GRID}"/>',
        f'<line x1="{left}" x2="{left}" y1="{top}" y2="{h - bottom}" stroke="{GRID}"/>',
        _text((left + w - right) / 2, h - 8, x_label, "middle", 12, INK),
        f'<text x="14" y="{(top + h - bottom) / 2:.1f}" font-size="12" fill="{INK}" text-anchor="middle" transform="rotate(-90 14 {(top + h - bottom) / 2:.1f})">{escape(y_label)}</text>',
    ]
    return out


def rate_over_time(points: list[dict], title: str, y_label: str, caption: str) -> str:
    """points: {at, rate, part} in time order."""
    w, h, left, top, right, bottom = 720, 300, 60, 50, 20, 56
    m = max(p["rate"] for p in points) * 1.15 or 1
    step = (w - left - right) / max(len(points) - 1, 1)
    body = _axes(w, h, left, top, right, bottom, "snapshot moment", y_label)
    for i in range(5):
        v = m * i / 4
        body.append(_text(left - 6, h - bottom - v / m * (h - top - bottom) + 4, f"{v * 100:.1f}%", "end"))
    for i, p in enumerate(points):
        x, y = left + i * step, h - bottom - p["rate"] / m * (h - top - bottom)
        body.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{A if p["part"] == "train" else B}"><title>{p["at"]}: {p["rate"]:.4f}</title></circle>')
        if i % max(len(points) // 6, 1) == 0:
            body.append(_text(x, h - bottom + 16, p["at"], "middle"))
    body.append(f'<circle cx="{left + 8}" cy="32" r="4" fill="{A}"/>' + _text(left + 18, 36, "earlier period (training)"))
    body.append(f'<circle cx="{left + 190}" cy="32" r="4" fill="{B}"/>' + _text(left + 200, 36, "later period (test)"))
    return _frame(title, w, h, "".join(body), caption)


def scatter_line(points: list[tuple[float, float]], diagonal_max: float, title: str, x_label: str, y_label: str, caption: str, connect: bool) -> str:
    w, h, left, top, right, bottom = 420, 340, 56, 40, 20, 50
    m = diagonal_max

    def X(v):
        return left + v / m * (w - left - right)

    def Y(v):
        return h - bottom - v / m * (h - top - bottom)

    body = _axes(w, h, left, top, right, bottom, x_label, y_label)
    for t in [m * i / 4 for i in range(5)]:
        body.append(_text(X(t), h - bottom + 14, f"{t:.2g}", "middle"))
        body.append(_text(left - 6, Y(t) + 4, f"{t:.2g}", "end"))
    body.append(f'<line x1="{X(0)}" y1="{Y(0)}" x2="{X(m)}" y2="{Y(m)}" stroke="{MUTED}" stroke-dasharray="4 4"/>')
    if connect:
        pts = " ".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in points)
        body.append(f'<polyline points="{pts}" fill="none" stroke="{A}" stroke-width="2"/>')
    else:
        for a, b in points:
            body.append(f'<circle cx="{X(min(a, m)):.1f}" cy="{Y(min(b, m)):.1f}" r="4" fill="{A}"/>')
    return _frame(title, w, h, "".join(body), caption)


def estimates(bars: list[tuple[str, float, float | None, float | None]], title: str, x_label: str, caption: str) -> str:
    """Horizontal estimates around zero: (label, value, low, high)."""
    w, left, right, top, row_h = 720, 260, 40, 40, 30
    h = top + row_h * len(bars) + 50
    vals = [abs(v) for _, est, lo, hi in bars for v in (est, lo, hi) if v is not None]
    m = max(vals) * 1.15 or 1

    def X(v):
        return left + (v + m) / (2 * m) * (w - left - right)

    base = top + row_h * len(bars)
    body = [f'<line x1="{X(0):.1f}" x2="{X(0):.1f}" y1="{top - 6}" y2="{base}" stroke="{GRID}" stroke-width="1.5"/>']
    for t in (-m, -m / 2, 0, m / 2, m):
        body.append(_text(X(t), base + 16, f"{t:+.2f}" if t else "0", "middle"))
    body.append(_text((left + w - right) / 2, base + 38, x_label, "middle", 12, INK))
    for i, (label, est, lo, hi) in enumerate(bars):
        y = top + i * row_h + row_h / 2
        body.append(_text(left - 8, y + 4, label, "end", 11, INK))
        if lo is not None and hi is not None:
            body.append(f'<line x1="{X(lo):.1f}" x2="{X(hi):.1f}" y1="{y:.1f}" y2="{y:.1f}" stroke="{A}" stroke-width="2"/>')
        body.append(f'<circle cx="{X(est):.1f}" cy="{y:.1f}" r="4" fill="{A}"/>')
    return _frame(title, w, h, "".join(body), caption)


def share_over_time(curve: list[dict], title: str, x_label: str, y_label: str, caption: str) -> str:
    """curve: {time, share, low, high} in time order; low and high may be None. Steps, starting from everyone."""
    w, h, left, top, right, bottom = 720, 320, 60, 40, 20, 56
    last = curve[-1]["time"]

    def X(v):
        return left + v / last * (w - left - right)

    def Y(v):
        return h - bottom - v * (h - top - bottom)

    def steps(key):
        pts, before = [(0.0, 1.0)], 1.0
        for p in curve:
            if p[key] is None:
                break
            pts += [(p["time"], before), (p["time"], p[key])]
            before = p[key]
        return pts

    def path(pts):
        return " ".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in pts)

    body = _axes(w, h, left, top, right, bottom, x_label, y_label)
    for i in range(5):
        body.append(_text(left - 6, Y(i / 4) + 4, f"{i * 25}%", "end"))
        body.append(_text(X(last * i / 4), h - bottom + 16, f"{last * i / 4:.0f}", "middle"))
    body.append(f'<polygon points="{path(steps("low") + steps("high")[::-1])}" fill="{A}" opacity="0.2"/>')
    body.append(f'<polyline points="{path(steps("share"))}" fill="none" stroke="{A}" stroke-width="2"/>')
    return _frame(title, w, h, "".join(body), caption)
