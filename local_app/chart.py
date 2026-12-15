"""Gráficas SVG y tablas reproducibles sin dependencias externas."""
import csv
from html import escape
import io
import math


def series(curve, config, parameter):
    n = config["intervals"]
    if curve.__name__ == "sample":
        n = parameter
    elif curve.__name__ == "euler":
        n = parameter * 4
    x0, x1 = config["xmin"], config["xmax"]
    points = []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        y = curve(x, parameter)
        points.append((x, 0 if abs(y) < 1e-14 else y))
    return points


def pretty(number):
    return f"{number:.4g}".replace(".", ",")


def table(points, config):
    stream = io.StringIO()
    writer = csv.writer(stream, delimiter=";")
    writer.writerow([config["xlabel"], config["ylabel"]])
    for x, y in points:
        writer.writerow([f"{v:.12g}".replace(".", ",") for v in (x, y)])
    return stream.getvalue()


def graph(config, points, base, current, reference):
    """Use a common scale for both curves. A reference can have different x samples."""
    low = min(0, min(y for _, y in points + base))
    high = max(0, max(y for _, y in points + base))
    if high == low:
        high = 1

    def x_pos(x):
        return 92 + 526 * (x - config["xmin"]) / (config["xmax"] - config["xmin"])

    def y_pos(y):
        return 244 - 198 * (y - low) / (high - low)

    title = escape(config["title"])
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 314" role="img" '
        f'aria-label="{title}" font-family="system-ui, sans-serif" font-size="16" fill="#c1d9e7">',
        f'<title>{title}</title>',
        '<style>@media(max-width:420px){text{font-size:19px}}</style>',
        '<rect width="640" height="314" fill="#081b2e" rx="14"/>',
        f'<text x="20" y="25" fill="#d2ebf5">{escape(config["ylabel"])}</text>',
        f'<text x="615" y="300" text-anchor="end">{escape(config["xlabel"])}</text>',
    ]
    for i in range(5):
        x = config["xmin"] + (config["xmax"] - config["xmin"]) * i / 4
        y = low + (high - low) * i / 4
        xp, yp = x_pos(x), y_pos(y)
        svg.extend([
            f'<path d="M92 {yp:g} H618 M{xp:g} 46 V244" stroke="#1f4057" fill="none"/>',
            f'<text x="80" y="{yp + 5:g}" text-anchor="end">{pretty(y)}</text>',
            f'<text x="{xp:g}" y="268" text-anchor="middle">{pretty(x)}</text>',
        ])
    svg.append(f'<path d="M92 {y_pos(0):g} H618" stroke="#658ba2"/>')
    for data, color, dash in [(base, "#ffb879", "7 6"), (points, "#55f3d9", "none")]:
        if dash != "none" and current == reference:
            continue
        coords = " ".join(f"{x_pos(x):.2f},{y_pos(y):.2f}" for x, y in data)
        svg.append(f'<polyline points="{coords}" stroke="{color}" stroke-width="3" '
                   f'stroke-dasharray="{dash}" stroke-linejoin="round" fill="none"/>')
        if len(data) <= 35:
            for x, y in data:
                svg.append(f'<circle cx="{x_pos(x):.2f}" cy="{y_pos(y):.2f}" r="3.6" fill="{color}"/>')
    svg.append(f'<text x="618" y="25" text-anchor="end" fill="#55f3d9">p = {pretty(current)}</text>')
    if current != reference:
        svg.append(f'<text x="492" y="25" text-anchor="end" fill="#ffb879">ref. {pretty(reference)}</text>')
    svg.append("</svg>")
    return "".join(svg)
