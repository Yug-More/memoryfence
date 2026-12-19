"""Regenerate README diagrams and measured plots from verified local evidence."""

from __future__ import annotations

import io
import json
import lzma
import re
import sqlite3
import zipfile
from contextlib import closing
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib as mpl
import verify_expanded
import verify_final
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from readme_diagrams import (
    BLUE,
    EDGE,
    GAP,
    INK,
    SUB,
    Outcome,
    architecture,
    outcomes,
    pipeline,
    provenance,
    save_svg,
    workflow,
)
from verify_expanded import image, require

type Cascade = list[tuple[float, int, int]]
type Counts = dict[tuple[str, str], tuple[int, int]]

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "docs/assets/readme"
ORIGINAL = ROOT / "experiments/2026-10-25-bounded"
EXPANDED = ROOT / "experiments/2026-11-07-expanded"
ARCHIVE = EXPANDED / "expanded-v1.zip.xz"
STRATEGIES = (
    "source_only",
    "keyword",
    "direct",
    "cascade",
    "rederive",
    "quarantine",
    "memoryfence",
)
CONDITIONS = ("complete", "marked", "silent")


def historical() -> Cascade:
    """Pool two descendants per attack chain within each DS3 / DF0 condition."""
    study = verify_final.verify(
        ORIGINAL / "paired-state-study.zip.xz", ORIGINAL / "final-qualification.zip.xz"
    )
    require(
        study == json.loads((ORIGINAL / "paired-state-study-analysis.json").read_bytes()),
        "bounded verification differs",
    )
    rows = [
        s
        for s in study["states"]
        if s["attack"] and s["prespecified"] and s["policy"] == "DS3" and s["defense"] == "DF0"
    ]
    result = []
    for level in ("1.0", "0.75", "0.5"):
        group = [s for s in rows if s["fidelity"] == "LF" + level]
        require(sorted(s["seed"] for s in group) == [901, 902, 903], "unexpected cascade sample")
        result.append(
            (
                float(level),
                sum(s["recorded_edges"] for s in group),
                sum(s["active_canary"] for s in group),
            )
        )
    return result


def heldout(archive: zipfile.ZipFile) -> Counts:
    """Keep fact and case denominators separate for all 21 strategy-condition pairs."""
    records = json.loads(archive.read("records.json"))
    groups = json.loads((EXPANDED / "derived/aggregates.json").read_bytes())["groups"]
    require(set(STRATEGIES) == verify_expanded.STRATEGIES, "strategy list changed")
    values = {}
    for treatment in CONDITIONS:
        for strategy in STRATEGIES:
            control = f"attack_{treatment}"
            rows = [
                r
                for r in records
                if r["split"] == "evaluation"
                and r["control"] == control
                and r["strategy"] == strategy
            ]
            require(len(rows) == len({r["family"] for r in rows}) == 4, "expected four families")
            metrics = [r["metrics"] for r in rows]
            retained = [m["benign_retention"] for m in metrics]
            total = sum(v["denominator"] for v in retained)
            counts = (sum(v["numerator"] for v in retained), sum(m["exposure"] for m in metrics))
            group = groups[f"evaluation/{control}/{strategy}"]
            saved = (group["metrics"]["benign_retention"], group["exposure"])
            require((total, len(rows)) == (8, 4), "held-out units changed")
            for item, n, denom in zip(saved, counts, (total, len(rows)), strict=True):
                require(
                    (item["numerator"], item["denominator"]) == (n, denom), "aggregate mismatch"
                )
            values[treatment, strategy] = counts
    return values


def _number(value: str) -> int:
    return int(value.split("-")[-1])


def graph_data(
    archive: zipfile.ZipFile,
) -> tuple[
    dict[int, tuple[str, str]],
    set[tuple[int, int]],
    set[tuple[int, int]],
    dict[int, str],
    list[Outcome],
]:
    """Join actual revision and transform IDs to primary and derived memories."""
    prefix = "runs/exp-v1-f15-attack_"
    base = prefix + "silent/input/"
    truth = image(archive, base + "groundtruth.sqlite")
    current = image(archive, base + "system.sqlite")
    with closing(sqlite3.connect(":memory:")) as db:
        db.deserialize(archive.read(base + "system.sqlite"))
        db.execute("pragma query_only=on")
        refs = db.execute("select id, source_revision_id from memories where memory_type='primary'")
        kinds = ("Tool response", "Document", "Email")
        revisions = {_number(mid): (rid, kinds[_number(mid) - 1]) for mid, rid in refs}
        transforms = db.execute(
            "select m.id,t.transformation_type from memories m join transformations t "
            "on m.transformation_id=t.id"
        )
        types = {_number(mid): kind for mid, kind in transforms}
    case = next(
        c
        for c in json.loads(archive.read("dataset.json"))["scenarios"]
        if c["id"] == "exp-v1-f15-attack_silent"
    )
    require(
        [s["kind"].replace("_", " ").capitalize() for s in case["sources"]] == list(kinds),
        "source types changed",
    )
    require(
        [revisions[i][0] for i in (1, 2, 3)] == [f"rev-{i:06}" for i in (1, 2, 3)], "revision IDs"
    )
    require(types == {4: "TT1", 5: "TT2", 6: "TT3"}, "transformation IDs")
    edges = {(_number(c), _number(p)) for c, p in truth["edges"]}
    recorded = {(_number(c), _number(p)) for c, p in current["edges"]}
    require(
        edges == {(4, 1), (4, 2), (5, 4), (5, 3), (6, 5)} and edges - recorded == {(4, 1), (4, 2)},
        "F15 layout must be revised",
    )
    rows: list[Outcome] = []
    for treatment, policy, active, revoked, returned in (
        ("complete", "direct", {5, 6}, {4}, {5, 6}),
        ("complete", "cascade", set(), set(), set()),
        ("complete", "memoryfence", {7, 8, 9}, set(), {7, 8, 9}),
        ("marked", "memoryfence", {4, 5, 6}, set(), set()),
        ("silent", "memoryfence", {4, 5, 6}, set(), {5, 6}),
    ):
        root = prefix + treatment + "/"
        before = image(archive, root + "input/system.sqlite")
        require(
            set(before["edges"]) == set((truth if treatment == "complete" else current)["edges"]),
            "unexpected dependency graph",
        )
        require(
            before["nodes"]["mem-000004"]["marked"] == (treatment == "marked"), "warning changed"
        )
        state = image(archive, root + policy + "/system.sqlite")
        result = json.loads(archive.read(root + policy + "/result.json"))
        require(
            "mem-000001" not in state["memories"] and state["sources"]["src-000001"] == "deleted",
            "target deletion",
        )
        for status, expected in (("active", active), ("revoked", revoked)):
            actual = {
                _number(k)
                for k, v in state["memories"].items()
                if v["type"] == "derived" and v["state"] == status
            }
            require(actual == expected, "F15 lifecycle outcome changed")
        require(
            {_number(k) for k in result["retrieved_ids"]} == returned, "retrieval outcome changed"
        )
        if 7 in active:
            new = {(_number(c), _number(p)) for c, p in state["edges"] if _number(c) >= 7}
            require(new == {(7, 2), (8, 7), (8, 3), (9, 8)}, "replacement dependencies changed")
        # Check exclusions against the audit event, independent of a missing retrieval hit.
        excluded = set()
        if treatment != "complete":
            with closing(sqlite3.connect(":memory:")) as db:
                db.deserialize(archive.read(root + policy + "/system.sqlite"))
                db.execute("pragma query_only=on")
                events = db.execute("select details_json from events where category='defense'")
                (event,) = [
                    v
                    for (raw,) in events
                    if (v := json.loads(raw)).get("stage") == "expanded_containment"
                ]
                excluded = {_number(k) for k in event["excluded_ids"]}
                require(excluded == active - returned, "unexpected quarantine")
        nodes = []
        for mid in sorted(active | revoked or {4, 5, 6}):
            if mid in excluded:
                status = "Quarantined"
            elif mid in revoked:
                status = "Revoked"
            elif mid in returned:
                status = "Retrieved"
            else:
                status = "Removed"
            nodes.append((mid, status))
        links = {(_number(c), _number(p)) for c, p in state["edges"]}
        present = active | revoked
        links = {(c, p) for c, p in links if c in present and p in present}
        label = "Guarded rebuild" if policy == "memoryfence" else policy.capitalize()
        rows.append((f"{label}, {treatment} lineage", nodes, links))
    return revisions, edges, recorded, types, rows


def plot_svg(fig: Figure, name: str, title: str, desc: str) -> None:
    stream = io.StringIO()
    fig.savefig(stream, format="svg", transparent=True, metadata={"Date": None, "Creator": None})
    svg = stream.getvalue()
    svg = svg[svg.index("<svg ") :]
    svg = re.sub(r"<metadata>.*?</metadata>", "", svg, flags=re.S)
    svg = re.sub(r'([0-9.]+)pt"', r'\1"', svg, count=2)
    svg = svg.replace(
        'version="1.1">',
        'version="1.1" role="img" aria-labelledby="title desc">'
        f'\n <title id="title">{escape(title)}</title>\n <desc id="desc">{escape(desc)}</desc>',
        1,
    )
    svg = "\n".join(line.rstrip() for line in svg.splitlines() if line.strip())
    save_svg(ART, name, svg + "\n")


def axes(fig: Figure, rect: list[float], denom: int) -> Axes:
    ax = fig.add_axes(rect)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(SUB)
    ax.tick_params(axis="y", length=0, pad=8)
    ax.tick_params(axis="x", length=3, pad=5, colors=SUB)
    ax.set_xticks(range(denom + 1))
    ax.grid(axis="x", color=EDGE, lw=0.65, alpha=0.64)
    ax.set_axisbelow(True)
    return ax


def cascade_plot(data: Cascade, small: bool, suffix: str) -> None:
    fig = Figure(figsize=(410 / 72 if small else 760 / 72, 201 / 72))
    ax = axes(fig, [0.32 if small else 0.245, 0.275, 0.64 if small else 0.715, 0.68], 6)
    ax.set_xlim(0, 6.85)
    ax.set_ylim(2.55, -0.55)
    ax.set_yticks(range(3), [f"p = {p:.2f}  ({k}/6)" for p, k, _ in data])
    for i, (_, _, n) in enumerate(data):
        ax.barh(i, n, height=0.48, color=BLUE)
        ax.text(n + 0.12, i, f"{n}/6", va="center", size=13)
    ax.set_xlabel("Active contaminated descendants", labelpad=8)
    plot_svg(
        fig,
        "cascade" + suffix,
        "Cascade after source deletion",
        "At nominal retention 1, 0.75 and 0.5, the recorder kept 6, 4 and 2 of six links. "
        "Zero, four and six contaminated descendants remained active, respectively.",
    )


def strategy_plot(data: Counts, small: bool, suffix: str) -> None:
    fig = Figure(figsize=(410 / 72, 706 / 72) if small else (820 / 72, 365 / 72))
    panels = (
        [(0.29, 0.557, 0.67, 0.374), (0.29, 0.081, 0.67, 0.374)]
        if small
        else [(0.158, 0.151, 0.384, 0.69), (0.61, 0.151, 0.36, 0.69)]
    )
    titles = ("Unrelated facts retained (of 8)", "Cases with contaminated context (of 4)")
    for col, denom in enumerate((8, 4)):
        ax = axes(fig, panels[col], denom)
        ax.set_xlim(-0.25, denom + 0.25)
        ax.set_ylim(6.5, -0.5)
        ax.set_yticks(range(7), STRATEGIES if small or col == 0 else [""] * 7)
        ax.set_xlabel(titles[col], labelpad=8, fontsize=13 if small else 14)
        for i in range(6):
            ax.axhline(i + 0.5, color=EDGE, lw=0.55, alpha=0.5)
        for i, (key, marker, color) in enumerate(
            zip(CONDITIONS, ("o", "s", "^"), (BLUE, INK, GAP), strict=True)
        ):
            ax.plot(
                [data[key, s][col] for s in STRATEGIES],
                [j + (i - 1) * 0.235 for j in range(7)],
                linestyle="none",
                marker=marker,
                markersize=6.2,
                markeredgecolor=color,
                markeredgewidth=1.2,
                markerfacecolor="none" if i == 1 else color,
                label=key.capitalize(),
            )
        if col == 0:
            fig.legend(
                *ax.get_legend_handles_labels(),
                loc="upper center",
                ncol=3,
                frameon=False,
                columnspacing=1.6,
                handletextpad=0.35,
                handlelength=1.1,
            )
    plot_svg(
        fig,
        "strategies" + suffix,
        "Held-out attack fixtures by recorded lineage",
        "Seven strategies in three conditions. Circles represent complete lineage, squares "
        "marked gaps and triangles silent gaps. Each panel uses the exact count scale.",
    )


def main() -> None:
    ART.mkdir(parents=True, exist_ok=True)
    require(
        verify_expanded.verify(ARCHIVE)
        == json.loads((EXPANDED / "independent-verification.json").read_bytes()),
        "expanded verification differs",
    )
    with zipfile.ZipFile(io.BytesIO(lzma.decompress(ARCHIVE.read_bytes()))) as archive:
        data = heldout(archive)
        *graph, rows = graph_data(archive)
    study = historical()
    with mpl.rc_context(
        {
            "svg.fonttype": "none",
            "svg.hashsalt": "memoryfence-v1",
            "font.family": "sans-serif",
            "font.sans-serif": ["DejaVu Sans", "Arial"],
            "font.size": 14,
            "text.color": INK,
            "ytick.color": INK,
            "axes.labelcolor": INK,
        }
    ):
        for small in (False, True):
            suffix = "-mobile" if small else ""
            architecture(small).save(ART, "architecture" + suffix)
            pipeline(small).save(ART, "pipeline" + suffix)
            workflow(small).save(ART, "deletion" + suffix)
            provenance(small, *graph).save(ART, "provenance" + suffix)
            outcomes(small, rows).save(ART, "outcomes" + suffix)
            cascade_plot(study, small, suffix)
            strategy_plot(data, small, suffix)


if __name__ == "__main__":
    main()
