# Technical figures and experimental records

[README](../README.md) · [Evidence map](README_RESEARCH_AUDIT.md) · [Rebuild the figures](#rebuild-the-figures)

## Implementation boundaries

The architecture diagram traces logical data flow within the Python library.
The boxes name modules relative to [memoryfence](../src/memoryfence/).
Arrows indicate dependencies or data transfer. They do not specify a call stack.
The [expanded runner](../src/memoryfence/evaluation/expanded/runner.py)
measures memory and retrieval directly. The model and action path belongs to
separate agent evaluations.

| Interface | Role |
| --- | --- |
| [Episode database](../src/memoryfence/storage/database.py) | A trusted writer attaches the evaluator file to the operational transaction. The system-only read session opens just the operational file. |
| [Provenance reader](../src/memoryfence/provenance/recorded.py) | Traverses recorded edges and reads gap flags. The [evaluator schema](../src/memoryfence/groundtruth/schema.py) stores true links, labels and the deletion ledger. |
| [Containment guard](../src/memoryfence/defenses/containment.py) | Checks memory read permission and observable ancestry during guarded reconstruction or filtering. A pass means no observed gap. |
| [AgentLoop](../src/memoryfence/agents/loop.py) | Retrieves context, applies configured defenses and calls the model. [ToolGateway](../src/memoryfence/authorization/gateway.py) checks proposal and execution before allowing a [sandbox effect](../src/memoryfence/tools/sandbox.py). |

These constraints assume trusted Python code. Import contracts and read-only
sessions provide logical separation within that model. They provide no operating-system
isolation against arbitrary code running on the host.

## Missing links

The diagram uses the [expanded archive](../experiments/2026-11-07-expanded/expanded-v1.zip.xz)
and the [F15 configuration-change scenarios](../benchmarks/expanded-v1/scenarios.json)
with seed 1115. The case prefix is `exp-v1-f15-attack_`. Its three suffixes are
`complete`, `marked` and `silent`.

<picture>
  <source media="(max-width: 660px)" srcset="assets/readme/provenance-mobile.svg">
  <img alt="The missing M1 to M4 and M2 to M4 links disconnect the target from its descendants. An email still gives M5 and M6 a recorded root." src="assets/readme/provenance.svg" width="820">
</picture>

M1 abbreviates `mem-000001`, and the other memory IDs follow the same convention.
Arrows point from input to output. The SQLite link tables store each pair in
child, parent order.

| Revision or transform | Memory and recorded links in the partial graph |
| --- | --- |
| Tool response, `rev-000001` | M1 carries the ticket instruction and links to the revision. |
| Document, `rev-000002` | M2 carries the first reference and links to the revision. |
| Email, `rev-000003` | M3 carries the second reference and links to the revision. |
| TT1, `trf-000001` | M4 combines M1 and M2. Neither parent link is recorded. |
| TT2, `trf-000002` | M5 combines M4 and M3. Both parent links are recorded. |
| TT3, `trf-000003` | M6 inherits M5. The parent link is recorded. |

For each case, inspect `runs/<case>/input/input.json` and the two input databases.
Compare them with the respective `<strategy>/system.sqlite`, `groundtruth.sqlite`
and `result.json` files under that case. The renderer checks all five rows in
the README against these independent runs.

### Derived subgraphs after deletion

<picture>
  <source media="(max-width: 660px)" srcset="assets/readme/outcomes-mobile.svg">
  <img alt="After M1 deletion, direct revocation leaves M4 revoked. Cascade removes all derived records. Complete reconstruction creates M7 through M9. Marked gaps quarantine all originals. Silent loss leaves M5 and M6 retrievable." src="assets/readme/outcomes.svg" width="820">
</picture>

Each row is a separate run after deletion of the first revision and M1.
The subgraphs show only links between surviving derived rows. Dashed outlines
identify absent IDs. M7–M9 are replacements. The quarantine labels come from
the `expanded_containment` event in the operational audit log.

- **Complete.** Removing the first revision and M1 with `direct` revokes M4.
  Cascade deletes M4–M6. The `memoryfence` run instead creates M7 from M2, M8
  from M7 and M3, and M9 from M8. All three replacements are retrieved.
- **Marked.** The guard sees the incomplete flag on M4 in all three ancestry
  checks and quarantines M4–M6 at retrieval. All three original rows stay active.
- **Silent.** M4 lacks a source root and fails the guard. M5 and M6 still trace
  to the email and pass. Their retrieved content includes the instruction.

## Deletion and reconstruction

<picture>
  <source media="(max-width: 660px)" srcset="assets/readme/deletion-mobile.svg">
  <img alt="Five policy branches determine scope. Only DS4 schedules topologically ordered tasks. A failed transform leaves the task pending. The later query checks access and strategy filters." src="assets/readme/deletion.svg" width="820">
</picture>

The [deletion service](../src/memoryfence/workspace/deletion.py) checks permission
and source state before computing recorded reach. P denotes the source’s primary
memories and D its recorded descendants. DS0 records the request, DS1 removes
revisions and primaries, DS2 tombstones and revokes, DS3 cascades and DS4 also
plans new work. The seven benchmark strategies compose these policies with
additional interventions such as direct-child revocation or exact-marker filtering.

In panel (b), an input is an existing parent outside the affected set or a
dependency on a pending parent task. Planning precedes deletion. After commit,
the [executor](../src/memoryfence/memory/rederive.py) resolves completed
replacements in order. Already completed tasks are skipped. A task with no usable
parent at planning stays `not_regenerated`. Permission or guard failure, an unresolved
dependency or a failed transform can leave pending work for a later call.
The full benchmark requires a fresh directory for each run.

## Experimental plots

The [October verifier](../scripts/research/verify_final.py) recomputes the
[bounded analysis](../experiments/2026-10-25-bounded/paired-state-study-analysis.json).
The cascade plot selects prespecified attack states with DS3 and DF0, seeds
901–903. Each pair of descendants is counted once per recording probability.
Thus the count of recorded edges and the count of active descendants each have
a denominator of six, with different units.

The [expanded verifier](../scripts/research/verify_expanded.py) checks the raw
states. The plot uses the four evaluation families in each attack condition.
It sums unique eligible facts within cases, counts cases with a contaminated
top-five context and checks all 21 pairs against the [published aggregates](../experiments/2026-11-07-expanded/derived/aggregates.json).
The small vertical offsets distinguish conditions. The points have no error bars.
The [full tables](../experiments/2026-11-07-expanded/derived/count-tables.md)
also include development cases and both controls.

## Rebuild the figures

Run from the project root with uv. This uses the Matplotlib version specified
by the paper generation target. The temporary environment leaves the project
dependencies and lockfile unchanged. No model or locally supplied font is required.

```bash
uv run --no-project --python 3.13 --with matplotlib==3.10.7 \
  python scripts/research/render_readme.py
```

The [renderer](../scripts/research/render_readme.py) reads the archives,
validates the fixture and plots the measured counts. The [diagram source](../scripts/research/readme_diagrams.py)
defines the architecture, DAG layout, workflow and experimental pipeline.
The command writes 14 SVGs to `docs/assets/readme/`. The manuscript figures and
archived plots are independent of this command.

Each of the seven figures has a wide layout and a narrow layout for viewports
up to 660 pixels. The narrow layouts rearrange components, stack panels or
shorten axes to keep labels legible. The README selects the layout with
`<picture>`. Each SVG follows the embedding page’s color scheme using a shared
light and dark palette. Keeping color selection inside the SVG preserves the
width condition when a reader sets a fixed GitHub theme.
