"""Matriz de menciones para consultar y exportar con la biblioteca estándar."""
import csv
from html import escape
import io
import textwrap


def table(title, topics, terms):
    output = io.StringIO()
    writer = csv.writer(output, delimiter=";")
    writer.writerow(["Concepto", *[f"{i}. {label}" for i, label in enumerate(topics, 1)]])
    for term, counts in terms:
        if term.startswith(("+", "-", "=", "@")):
            term = "'" + term
        writer.writerow([term, *counts])
    return output.getvalue()


def graph(title, topics, terms):
    maximum = max(max(row) for _, row in terms)
    step = 610 / len(topics)
    elements = []
    def label(x, y, value, color="#e2eff7", size=18, anchor="start"):
        elements.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{color}" '
                        f'font-size="{size}">{escape(str(value))}</text>')

    label(30, 42, "CitoNauta · Mapa de ideas", "#63efda", 21)
    y = 82
    for line in textwrap.wrap(title, width=65):
        label(30, y, line, size=23)
        y += 30
    y += 16
    for i in range(len(topics)):
        label(352 + step*(i+0.5), y, i+1, anchor="middle")
    y += 16
    for term, row in terms:
        lines = textwrap.wrap(term, width=28)
        height = max(52, 23 * len(lines) + 10)
        for i, line in enumerate(lines):
            label(30, y + height/2 + 5 - 11 * (len(lines)-1) + 22*i, line, size=16)
        for j, value in enumerate(row):
            x = 352 + step*j
            alpha = 0.1 if not value else 0.4 + 0.6*(value/maximum)**0.5
            elements.append(f'<rect x="{x+3}" y="{y+3}" width="{step-6}" height="{height-6}" '
                            f'rx="8" fill="#68f4d9" opacity="{alpha:.3f}"/>')
            label(x+step/2, y+height/2+6, value or "·", "#001521" if value else "#b1d5df", anchor="middle")
        y += height
    y += 40
    label(30, y, "Apartados", "#63efda")
    for i, topic in enumerate(topics, 1):
        for line in textwrap.wrap(f"{i}. {topic}", width=96):
            y += 25
            label(30, y, line, size=16)
    y += 44
    label(30, y, "Recuento literal en títulos y párrafos. Un punto representa cero menciones.", "#b6cddc", 16)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 {y+30}" '
            f'font-family="system-ui,sans-serif"><title>{escape(title)}</title>'
            '<rect width="100%" height="100%" rx="18" fill="#081b2e"/>'
            + "".join(elements) + "</svg>")
