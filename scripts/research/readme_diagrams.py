"""Technical SVG diagrams. Coordinates are in CSS pixels at the intended reading width."""

from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

# Keep a readable light palette for SVG readers without media query support.
INK = "#202935"
SUB = "#465565"
BLUE = "#245a88"
GAP = "#a44421"
RULE = "#657586"
LIGHT = "#f5f7fa"
EDGE = "#9daab7"
NIGHT = {
    INK: "#e1e7ef",
    SUB: "#bac6d3",
    BLUE: "#8ec3ed",
    GAP: "#ffac8a",
    RULE: "#9cabb9",
    LIGHT: "#161e28",
    EDGE: "#617184",
}


def save_svg(folder: Path, name: str, body: str) -> None:
    """Leave width selection to <picture> and follow the embedding page's color scheme."""
    rules = []
    for prop in ("fill", "stroke"):
        for day, night in NIGHT.items():
            # Diagram primitives use attributes. Matplotlib uses inline style declarations.
            if f'{prop}="{day}"' in body:
                rules.append(f'[{prop}="{day}"] {{ {prop}: {night}; }}')
            if f"{prop}: {day}" in body:
                rules.append(f'[style*="{prop}: {day}"] {{ {prop}: {night} !important; }}')
    style = "\n".join(["<style>", "@media (prefers-color-scheme: dark) {", *rules, "}", "</style>"])
    svg = body.replace("</desc>", f"</desc>\n{style}", 1)
    (folder / f"{name}.svg").write_text(svg, encoding="utf-8")


class Diagram:
    def __init__(self, width: int, height: int, title: str, description: str) -> None:
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
            f'<title id="title">{escape(title)}</title>',
            f'<desc id="desc">{escape(description)}</desc>',
            "<defs>",
        ]
        for color in (INK, BLUE, GAP):
            self.parts.append(
                f'<marker id="a{color[1:]}" viewBox="0 0 9 8" refX="8.5" refY="4" '
                'orient="auto" markerUnits="userSpaceOnUse" markerWidth="9" markerHeight="8">'
                f'<path d="M0 0L9 4L0 8Z" fill="{color}"/></marker>'
            )
        self.parts.extend(["</defs>", '<g font-family="Arial, Helvetica, sans-serif" fill="none">'])

    def label(
        self,
        x: float,
        y: float,
        s: str,
        *,
        size: int = 14,
        color: str = INK,
        anchor: str = "middle",
        strong: bool = False,
    ) -> None:
        weight = 600 if strong else 400
        self.parts.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}" fill="{color}">{escape(s)}</text>'
        )

    def path(
        self, points: str, *, color: str = INK, dashed: bool = False, arrow: bool = True
    ) -> None:
        end = f' marker-end="url(#a{color[1:]})"' if arrow else ""
        style = ' stroke-dasharray="5 4"' if dashed else ""
        self.parts.append(f'<path d="{points}" stroke="{color}" stroke-width="1.35"{end}{style}/>')

    def box(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        name: str,
        sub: str = "",
        *,
        fill: str = "none",
        color: str = RULE,
    ) -> None:
        self.parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{color}"/>'
        )
        self.label(x + w / 2, y + h / 2 + (-4 if sub else 5), name)
        if sub:
            self.label(x + w / 2, y + h / 2 + 14, sub, size=13, color=SUB)

    def db(self, x: float, y: float, w: float, name: str, sub: str) -> None:
        cx = x + w / 2
        self.parts.extend(
            [
                f'<path d="M{x} {y + 8}v48a{w / 2} 8 0 0 0 {w} 0v-48"'
                f' stroke="{BLUE}" fill="{LIGHT}"/>',
                f'<ellipse cx="{cx}" cy="{y + 8}" rx="{w / 2}" ry="8"'
                f' stroke="{BLUE}" fill="{LIGHT}"/>',
            ]
        )
        self.label(cx, y + 34, name, color=BLUE, strong=True)
        self.label(cx, y + 51, sub, color=SUB, size=13)

    def decision(self, x: float, y: float, w: float, h: float, s: str) -> None:
        self.path(
            f"M{x - w / 2} {y}l{w / 2} {-h / 2} {w / 2} {h / 2} {-w / 2} {h / 2}Z",
            color=RULE,
            arrow=False,
        )
        self.label(x, y + 5, s, size=13)

    def group(self, x: float, y: float) -> None:
        self.parts.append(f'<g transform="translate({x} {y})">')

    def end(self) -> None:
        self.parts.append("</g>")

    def save(self, folder: Path, name: str) -> None:
        body = "\n".join([*self.parts, "</g></svg>", ""])
        save_svg(folder, name, body)


def architecture(small: bool) -> Diagram:
    d = Diagram(
        410 if small else 820,
        690 if small else 421,
        "Application and evaluation interfaces",
        "Lifecycle operations use a trusted transaction across two SQLite stores. Operational "
        "containment reads only system.sqlite. The evaluator inspects both stores offline.",
    )
    writes = [
        ("workspace.memories", "Primary extraction"),
        ("memory.transforms", "TransformService"),
        ("memory.rederive", "RederivationExecutor"),
        ("workspace.deletion", "DeletionService"),
    ]
    reads = [
        ("memory.retrieve", "ACL and lexical rank"),
        ("defenses.containment", "Optional guard"),
        ("agents.loop", "AgentLoop"),
        ("authorization.gateway", "ToolGateway.submit"),
        ("tools.sandbox", "Local effects"),
    ]
    d.label(8, 16, "Memory lifecycle", anchor="start", strong=True)
    if small:
        for (x, y), row in zip(((6, 28), (228, 28), (228, 102), (6, 102)), writes, strict=True):
            d.box(x, y, 176, 46, *row)
        for p in ("M182 51H228", "M182 125H228", "M316 102V74", "M94 148V177", "M316 148V177"):
            d.path(p)
        d.box(
            6,
            177,
            398,
            39,
            "EpisodeDatabase.unit_of_work()",
            "Attached SQLite transaction",
            fill=LIGHT,
        )
        d.path("M105 216V247", color=BLUE)
        d.path("M307 216V247", color=BLUE)
        d.db(6, 247, 185, "system.sqlite", "Records and links")
        d.db(219, 247, 185, "groundtruth.sqlite", "True links and ledger")
        d.path("M205 222V672", color=EDGE, dashed=True, arrow=False)
        d.label(98, 365, "Operational path", strong=True)
        d.label(311, 365, "Offline evaluation", strong=True)
        d.path("M16 307V380")
        for i, row in enumerate(reads):
            y = 380 + 62 * i
            d.box(6, y, 185, 44, *row)
            if i < 4:
                d.path(f"M98 {y + 44}v18")
        d.path("M191 274H198V464H191", color=BLUE)
        d.path("M122 311V328H192 Q198 315 204 328H242V380", dashed=True)
        d.path("M396 307V380", dashed=True)
        d.box(219, 380, 185, 44, "evaluation.expanded", "Paired outcomes")
        d.path("M311 424V466", dashed=True)
        d.box(219, 466, 185, 44, "Archived snapshots", "SQLite and results")
        d.path("M311 510V552", dashed=True)
        d.box(219, 552, 185, 44, "verify_expanded.py", "Recompute metrics")
        for i, s in enumerate(
            ["Guard reads use", "system_read_session()", "on system.sqlite only."]
        ):
            d.label(311, 625 + i * 18, s, color=BLUE, size=13)
    else:
        for i, row in enumerate(writes):
            x = 8 + i * 208
            d.box(x, 29, 180, 46, *row)
            d.path(f"M{x + 90} 75V102")
        for p in ("M188 52H216", "M424 52H396", "M632 52H604"):
            d.path(p)
        d.box(
            8,
            102,
            804,
            32,
            "storage.database.EpisodeDatabase.unit_of_work()     ·     attached SQLite transaction",
            fill=LIGHT,
        )
        d.path("M234 134V164", color=BLUE)
        d.path("M692 134V164", color=BLUE)
        d.db(8, 164, 452, "system.sqlite", "Memories, recorded_provenance_links, tasks and events")
        d.db(579, 164, 233, "groundtruth.sqlite", "True links, labels and deletion ledger")
        d.path("M559 145V411", color=EDGE, dashed=True, arrow=False)
        d.path("M459 199H506V251H602V279", dashed=True)
        d.label(515, 225, "copy", size=13, color=SUB, anchor="start")
        d.path("M800 223V279", dashed=True)
        d.label(176, 267, "Operational reads", strong=True)
        d.label(282, 267, "RecordedProvenanceReader", size=13, color=BLUE, anchor="start")
        d.label(700, 269, "Offline evaluation", strong=True)
        d.path("M89 227V280")
        d.path("M274 228V280", color=BLUE)
        d.label(282, 248, "system_read_session()", size=13, color=BLUE, anchor="start")
        for (x, y, w), row in zip(
            ((8, 280, 158), (192, 280, 168), (386, 280, 156), (192, 358, 168), (8, 358, 158)),
            reads,
            strict=True,
        ):
            d.box(x, y, w, 46, *row)
        for p in ("M166 303H192", "M360 303H386", "M464 326V381H360", "M192 381H166"):
            d.path(p)
        d.label(411, 372, "proposal", size=13, color=SUB)
        d.box(579, 279, 233, 47, "evaluation.expanded", "Paired state and retrieval metrics")
        d.path("M695 326V358", dashed=True)
        d.label(705, 347, "archive", anchor="start", size=13, color=SUB)
        d.box(579, 358, 233, 46, "verify_expanded.py", "SQLite and result replay")
    return d


def provenance(
    small: bool,
    revisions: dict[int, tuple[str, str]],
    edges: set[tuple[int, int]],
    recorded: set[tuple[int, int]],
    transformations: dict[int, str],
) -> Diagram:
    """Render the F15 input graph, with directions reversed from child-parent SQL rows."""
    d = Diagram(
        410 if small else 820,
        358 if small else 217,
        "F15 configuration-change DAG",
        "Two source revisions feed M4 through M1 and M2. Neither dependency into M4 is recorded. "
        "The email still supplies a visible path from M3 to M5 and M6.",
    )
    if small:
        positions = {
            1: (63, 118),
            2: (201, 118),
            3: (345, 118),
            4: (136, 192),
            5: (276, 244),
            6: (276, 304),
        }
        routes = {
            (4, 1): "M63 138V192H79",
            (4, 2): "M201 138V192H193",
            (5, 4): "M136 212V244H219",
            (5, 3): "M345 138V244H333",
            (6, 5): "M276 264V284",
        }
    else:
        positions = {
            1: (233, 33),
            2: (233, 93),
            3: (233, 153),
            4: (403, 63),
            5: (588, 63),
            6: (752, 63),
        }
        routes = {
            (4, 1): "M290 33H317V52H346",
            (4, 2): "M290 93H317V74H346",
            (5, 4): "M460 63H531",
            (5, 3): "M290 153H588V83",
            (6, 5): "M645 63H695",
        }
    for i, (rev, source) in revisions.items():
        x, y = positions[i]
        if small:
            d.box(x - 59, 9, 118, 51, rev, source)
            d.path(f"M{x} 60V{y - 20}")
        else:
            d.box(8, y - 23, 135, 46, rev, source)
            d.path(f"M143 {y}H{x - 57}")
    for a, b in sorted(edges):
        missing = (a, b) not in recorded
        d.path(routes[a, b], dashed=missing, color=GAP if missing else INK)
    for i, (x, y) in positions.items():
        d.box(
            x - 57,
            y - 20,
            114,
            40,
            f"M{i}",
            transformations.get(i, "Primary"),
            fill=LIGHT if i >= 4 else "none",
        )
    if small:
        d.path("M24 344H55")
        d.label(63, 349, "Recorded", anchor="start", size=13)
        d.path("M194 344H225", color=GAP, dashed=True)
        d.label(233, 349, "Evaluator only", anchor="start", size=13)
    else:
        d.path("M180 200H221")
        d.label(230, 205, "Recorded dependency", anchor="start")
        d.path("M464 200H505", color=GAP, dashed=True)
        d.label(514, 205, "Evaluator only", anchor="start")
    return d


def pipeline(small: bool) -> Diagram:
    d = Diagram(
        410 if small else 820,
        220 if small else 134,
        "Expanded study design",
        "Twelve development and four held-out families each contribute five cases. "
        "Seven strategies per case give 560 outcomes, checked against raw state and a repeat.",
    )
    labels = [
        ("16 graph families", "12 development, 4 held out"),
        ("80 configurations", "5 conditions per family"),
        ("7 paired strategies", "Clone both stores per case"),
        ("560 deterministic runs", "420 dev, 140 held out"),
        ("Measure outcomes", "State, exposure, retention"),
        ("Verify and reproduce", "Raw replay and 560 matches"),
    ]
    if small:
        points = [(3, 5), (223, 5), (223, 85), (3, 85), (3, 165), (223, 165)]
        lines = ["M187 30H223", "M315 55V85", "M223 110H187", "M95 135V165", "M187 190H223"]
    else:
        points = [(8, 4), (291, 4), (574, 4), (574, 80), (291, 80), (8, 80)]
        lines = ["M246 29H291", "M529 29H574", "M693 54V80", "M574 105H529", "M291 105H246"]
    for (x, y), row in zip(points, labels, strict=True):
        d.box(x, y, 184 if small else 238, 50, *row)
    for line in lines:
        d.path(line)
    return d


def workflow(small: bool) -> Diagram:
    d = Diagram(
        410 if small else 820,
        1095 if small else 586,
        "Deletion and reconstruction control flow",
        "After authorization the recorded closure determines policy scope. Only DS4 plans "
        "replacements. Tasks with no parents cannot regenerate. Blocked or failed transforms "
        "leave work pending. Later retrieval independently checks eligibility.",
    )
    d.label(10, 18, "(a)  DeletionService.apply", strong=True, anchor="start")
    d.box(40, 32, 330, 43, "Delete request for an active source", "Require SOURCE_DELETE or reject")
    d.path("M205 75V94")
    d.box(
        40, 94, 330, 46, "Resolve primaries P and descendants D", "Traverse recorded links from P"
    )
    d.path("M205 140V155")
    d.decision(205, 181, 158, 52, "Policy?")
    d.path("M126 181H21V478", arrow=False)
    for i, (name, sub) in enumerate(
        [
            ("Leave source and memory unchanged", "Record the request"),
            ("Remove source revisions and P", "Keep derived rows"),
            ("Tombstone source, revoke P and D", "Keep content in disabled rows"),
            ("Remove revisions, P and D", "No replacement tasks"),
            ("Plan tasks before removing P and D", "Remove revisions and persist tasks (b)"),
        ]
    ):
        y = 242 + 59 * i
        d.path(f"M21 {y}H98")
        d.label(60, y - 6, f"DS{i}", size=13, color=SUB)
        d.box(98, y - 22, 295, 44, name, sub, fill=LIGHT if i == 4 else "none")
    if not small:
        d.path("M410 6V494", arrow=False, color=EDGE)
    d.group(0 if small else 410, 510 if small else 0)
    d.label(10, 18, "(b)  DS4 planning and execution", strong=True, anchor="start")
    d.box(8, 32, 244, 46, "Plan in topological order", "For each transformable descendant")
    d.path("M130 78V96")
    d.decision(130, 127, 236, 62, "Has inputs?")
    d.path("M248 127H282")
    d.label(264, 120, "No", size=12)
    d.box(282, 104, 119, 46, "No rebuild", "not_regenerated")
    d.path("M130 158V181")
    d.label(149, 174, "Yes", size=12)
    d.box(8, 181, 244, 45, "Queue as pending", "Save input IDs and dependencies")
    d.path("M130 226V254")
    d.label(140, 244, "After commit", anchor="start", size=13, color=BLUE)
    d.box(8, 254, 244, 46, "Execute pending tasks in order", "Resolve inputs and replacements")
    d.path("M130 300V319")
    d.decision(130, 350, 236, 62, "Inputs allowed?")
    d.label(265, 343, "No", size=12)
    d.path("M248 350H280")
    d.box(280, 326, 122, 48, "Still pending", "Retry later")
    d.path("M130 381V402")
    d.label(150, 395, "Yes", size=12)
    d.box(8, 402, 244, 35, "Transform resolved parents")
    d.path("M252 420H341V374")
    d.label(296, 413, "Failure", size=13, color=SUB)
    d.path("M130 437V456")
    d.box(8, 456, 244, 35, "Save replacement and complete")
    d.end()
    d.group(0, 1010 if small else 510)
    if small:
        d.box(
            6,
            5,
            398,
            60,
            "Later retrieval checks active, readable matches.",
            "Apply the configured filter before returning context.",
        )
    else:
        d.box(
            8,
            4,
            804,
            58,
            "Retrieval requires active records, read permission and positive lexical overlap.",
            "Filter derived hits by strategy and select at most five for the expanded study.",
        )
    d.end()
    return d


type Outcome = tuple[str, list[tuple[int, str]], set[tuple[int, int]]]


def outcomes(small: bool, rows: list[Outcome]) -> Diagram:
    """Show the induced subgraph on surviving derived records in each independent copy."""
    step = 89 if small else 62
    d = Diagram(
        410 if small else 820,
        step * len(rows) + 8,
        "F15 after source deletion",
        "Each row shows the remaining derived subgraph after revision one and M1 are deleted. "
        "Removed IDs are placeholders. Only the complete rebuild creates M7 to M9.",
    )
    for i, (name, nodes, links) in enumerate(rows):
        y = step * i + (30 if small else 10)
        x = 6 if small else 261
        dx = 144 if small else 201
        width = 110 if small else 148
        d.label(7, y - 9 if small else y + 26, name, anchor="start", strong=small)
        for j, (node, status) in enumerate(nodes):
            left = x + j * dx
            if j and (node, nodes[j - 1][0]) in links:
                d.path(f"M{left - dx + width} {y + 22}H{left}")
            if status == "Removed":
                d.path(f"M{left} {y}h{width}v44h{-width}Z", color=EDGE, arrow=False, dashed=True)
                d.label(left + width / 2, y + 17, f"M{node}", color=SUB)
                d.label(left + width / 2, y + 35, status, size=13, color=SUB)
            else:
                d.box(left, y, width, 44, f"M{node}", status, fill=LIGHT if node >= 7 else "none")
    return d
