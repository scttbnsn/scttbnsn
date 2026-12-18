"""Render the profile as a static NFO sheet for GitHub's image proxy."""

import re
from html import escape
from pathlib import Path

from card_art import LOGO
from public_repos import REPOS

W = 920
PAPER = "#dedbd0"
FADED = "#a5a297"
RUST = "#d38b56"
EDGE = "#68665e"
BIO = [
    ("Alias", "Scott Benson"),
    ("Group", "CodesWhat"),
    ("Base", "Silicon Alley"),
    ("Role", "AI developer / prompt whisperer"),
    ("Shell", "living tissue over metal endoskeleton"),
    ("Speaks", "english, bad english, help files"),
]


def text(x, y, label, size=15, color=PAPER, anchor="start", weight="normal"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'text-anchor="{anchor}" font-weight="{weight}">{escape(label)}</text>'
    )


def portrait():
    rows = (
        Path(__file__)
        .with_name("portrait.txt")
        .read_text(encoding="ascii")
        .splitlines()
    )
    if len(rows) != 132 or any(not re.fullmatch(r"[.#]{104}", row) for row in rows):
        raise ValueError("Expected a 104 × 132 monochrome portrait")
    runs = "".join(
        f"M{run.start()} {y}h{len(run.group())}"
        for y, row in enumerate(rows)
        for run in re.finditer(r"#+", row)
    )
    return (
        f'<path id="portrait" transform="translate(650 290) scale(2)" '
        f'stroke="{PAPER}" fill="none" shape-rendering="crispEdges" d="{runs}"/>'
    )


def wordmark():
    colors = {
        "█": "#e9e6da",
        "▀": "#e9e6da",
        "▄": "#e9e6da",
        "▓": "#bcb9ad",
        "▒": "#bcb9ad",
        " ": EDGE,
        ".": EDGE,
        ":": EDGE,
        "+": EDGE,
        "x": EDGE,
    }
    lines = []
    for i, line in enumerate(LOGO):
        spans = "".join(
            f'<tspan fill="{colors[part[0]]}">{part}</tspan>'
            for part in re.findall(r"[█▀▄]+|[▓▒]+|[ .:+x]+", line)
        )
        lines.append(
            f'<text x="23" y="{85 + 15*i}" font-size="16" textLength="874" '
            f'lengthAdjust="spacingAndGlyphs">{spans}</text>'
        )
    return "\n".join(lines)


def divider(y, label):
    return (
        f'<path stroke="{EDGE}" d="M20 {y}h354m172 0h354M20 {y+3}h354m172 0h354"/>'
        + text(W // 2, y + 6, label, 15, RUST, "middle", "bold")
    )


def identity(github):
    lines = [text(48, 330, "scott@silicon-alley_", 24, weight="bold"), portrait()]
    for index, (key, value) in enumerate(BIO):
        y = 373 + index * 26
        left = 58 + 9 * len(key)
        right = 578 - 9 * len(value)
        lines.extend(
            [
                text(48, y, key, color=FADED),
                f'<path d="M{left} {y}H{right}" stroke="#58564e" stroke-dasharray="2 3"/>',
                text(588, y, value, anchor="end"),
            ]
        )
    for x, key, label in [
        (48, "repos", "repos"),
        (229, "commits", "commits"),
        (472, "prs", "PRs"),
    ]:
        number = f"{github.get(key, 0):,}"
        lines.append(text(x, 541, number, 14, RUST, weight="bold"))
        lines.append(text(x + (len(number) + 1) * 8.5, 541, label, 14, FADED))
    return lines


def releases(stars):
    for index, (repo, _, description) in enumerate(REPOS):
        y = 625 + index * 32
        yield text(48, y, f"{index+1:02}", 13, FADED)
        yield text(98, y, repo.split("/")[1], weight="bold")
        yield text(361, y, description, color="#b4b1a6")
        count = stars.get(repo)
        if count is not None:
            yield text(871, y, f"{count:,} *", 15, FADED, "end")


def build_card(mode, github, stars):
    bottom = 624 + 32 * len(REPOS)
    height = bottom + 62
    border = "#30302d" if mode == "dark" else "#10100f"
    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" '
            f'viewBox="0 0 {W} {height}" role="img" aria-labelledby="title">',
            '<title id="title">Scott Benson · Silicon Alley · CodesWhat</title>',
            '<style>text{font-family:"JetBrains Mono",Menlo,Consolas,"Liberation Mono",monospace;'
            "white-space:pre}</style>",
            '<pattern id="scan" patternUnits="userSpaceOnUse" width="3" height="3">'
            '<path d="M0 2.5h3" stroke="#000" opacity=".13"/></pattern>',
            f'<rect width="{W}" height="{height}" fill="#10100f" stroke="{border}"/>',
            text(20, 33, "▓▒░ SCTTBNSN.NFO", 13, FADED, weight="bold"),
            text(900, 33, "[ scottbenson.dev ]", 13, FADED, "end"),
            wordmark(),
            text(
                460, 225, ". .: [ S I L I C O N   A L L E Y ] :. .", 12, FADED, "middle"
            ),
            f'<path d="M20 275V{bottom-10}M900 275V{bottom-10}" stroke="{EDGE}" stroke-dasharray="5 3"/>',
            divider(263, "[ FILE INFO ]"),
            *identity(github),
            divider(583, "[ RELEASES ]"),
            *releases(stars),
            divider(bottom, "[ EOF ]"),
            text(20, bottom + 39, "github.com/scttbnsn", 13, FADED),
            text(
                460, bottom + 39, "·  greetz to the maintainers  ·", 13, FADED, "middle"
            ),
            text(900, bottom + 39, "CodesWhat ░▒▓", 13, FADED, "end"),
            f'<rect width="{W}" height="{height}" fill="url(#scan)"/>',
            "</svg>\n",
        ]
    )
