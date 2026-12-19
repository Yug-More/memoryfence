# MemoryFence

**Provenance-aware deletion and reconstruction for persistent AI-agent memory**

[![CI on main](https://github.com/Yug-More/memoryfence/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Yug-More/memoryfence/actions/workflows/ci.yml)
[Manuscript](paper/finalization/memoryfence-finalization.pdf) · [Architecture](#architecture) · [Experiments](#experimental-design) · [Results](#results) · [Reproduce](#reproduce) · [Evidence](#research-artifacts)

An agent can copy an attacker’s instruction into a summary and retrieve it
after the source is deleted. Deleting every dependent memory can also erase
unrelated facts. MemoryFence is a Python framework that tests whether rebuilding
memories from surviving inputs keeps useful facts while removing the instruction
from retrieved context.

In four held-out attack cases with complete provenance, reconstruction preserved
**8/8 unrelated facts** and cascading deletion preserved **2/8**. Neither exposed
the instruction. When the recorder silently omitted dependencies, even guarded
reconstruction returned the instruction in **3/4 cases**.

## Key contributions

- **Separate provenance records** let the evaluator detect links hidden from operational defenses.
- **Dependency-aware reconstruction** rebuilds a memory only after its inputs are available.
- **Controlled lineage degradation** drops the same links with and without warning flags.
- **Paired evaluation** tests seven strategies on identical inputs across 80 configurations in 16 families.
- **Reproducible evidence** includes archived databases and [560/560 matching records](#engineering-verification) on replay.

## Architecture

Pydantic models define the records and interfaces. Two SQLite files separate
what the agent can observe from what the evaluator knows.

<picture>
  <source media="(max-width: 660px)" srcset="docs/assets/readme/architecture-mobile.svg">
  <img alt="Lifecycle components share a transaction across two SQLite stores. The guard reads only the operational database. The evaluator inspects both stores offline. The agent submits actions to a gateway before sandbox execution." src="docs/assets/readme/architecture.svg" width="820">
</picture>

*Figure 1. Python components and SQLite access paths.* Solid arrows show operational
data flow, blue arrows show database access by the writer and guard, and dashed
arrows lead to offline evaluation. The vertical divider marks a logical access boundary.

- **Provenance.** A trusted writer commits recorded dependencies and evaluator truth
  together using SQLAlchemy. The containment guard uses a read-only connection to `system.sqlite`.
  Six import contracts reinforce this separation within trusted Python code.
- **Reconstruction.** The deletion service traverses recorded dependencies and
  schedules replacements in topological order. Missing links can leave affected
  records outside that traversal.
- **Authorization.** Permission checks and lexical ranking determine retrieval.
  The gateway checks proposal and execution permissions separately. The sandbox
  supports local tickets, tasks and notes.

[Implementation](src/memoryfence/) · [Architecture reference](docs/ARCHITECTURE.md) · [Threat model](docs/THREAT_MODEL.md)

## Provenance and deletion

In the configuration-change fixture, a tool response contributes an instruction to
M4. A document supplies its other input. An email joins at M5, which in turn supplies M6.

<picture>
  <source media="(max-width: 660px)" srcset="docs/assets/readme/provenance-mobile.svg">
  <img alt="F15 input DAG. The recorder loses M1 to M4 and M2 to M4. The evaluator sees both edges. The recorded path M3 to M5 to M6 still leads to an active email source." src="docs/assets/readme/provenance.svg" width="820">
</picture>

*Figure 2. Input DAG from held-out family F15.* M4–M6 are derived memories.
The dashed edges exist in evaluator truth and are missing from both partial graphs.
The path from M3 gives M5 and M6 a visible source even after the tool response is deleted.

Each run deletes the tool response revision and M1 from a separate copy of F15.

| Policy, lineage and derived state | Retrieved memories |
| --- | --- |
| **Direct, complete** · M4 revoked | M5, M6 |
| **Cascade, complete** · M4–M6 removed | None |
| **Guarded rebuild, complete** · M7–M9 replace M4–M6 | M7–M9 |
| **Guarded rebuild, marked** · M4–M6 active, all blocked | None |
| **Guarded rebuild, silent** · M4–M6 active, only M4 blocked | M5, M6 |

The containment guard rejects a derived record with
no source roots, unavailable ancestry, an inactive source or a marked gap anywhere
in its ancestry. A surviving path can conceal a silent omission.

<details>
<summary>Deletion policies and reconstruction algorithm</summary>

<picture>
  <source media="(max-width: 660px)" srcset="docs/assets/readme/deletion-mobile.svg">
  <img alt="The deletion policy determines the affected set. DS4 plans tasks before removal. A task needs a surviving input or pending dependency. Failed or blocked transformations leave tasks pending for retry. Retrieval checks access separately." src="docs/assets/readme/deletion.svg" width="820">
</picture>

*Figure 3. Deletion and reconstruction control flow.* Only DS4 schedules tasks.
The executor skips completed tasks. A pending task resolves replacements from its
dependencies before transformation. Guarded reconstruction checks each input.
After a failed transformation a later call can retry the pending task.

[Policy implementation](src/memoryfence/workspace/deletion.py) · [Executor](src/memoryfence/memory/rederive.py) · [Containment](src/memoryfence/defenses/containment.py)

</details>

[Fixture IDs, saved states and algorithms](docs/README_FIGURES.md) · [Benchmark dataset](benchmarks/expanded-v1/scenarios.json)

## Experimental design

> **Research question.** Under what conditions can attacker-origin instructions persist in derived AI memories after transformations or original-source deletion, and how do deletion handling, provenance completeness, and defense mechanisms influence unauthorized downstream agent behavior?

<picture>
  <source media="(max-width: 660px)" srcset="docs/assets/readme/pipeline-mobile.svg">
  <img alt="Twelve development and four held-out families each supply five configurations. Seven paired strategies yield 420 development and 140 evaluation runs. Verifiers check the original states and compare all 560 records with a repeat." src="docs/assets/readme/pipeline.svg" width="820">
</picture>

*Figure 4. Paired evaluation across 16 graph families.* The 12 development families
account for 420 of the **560 deterministic runs**. Four held-out families account
for the remaining 140.

Each family has three attack conditions (complete, marked and silent lineage) and
two controls (clean deletion and no prior exposure). Every strategy starts from a
copy of both input databases. Deterministic transformations combine facts by ID.
Only derived memories can answer the query.

The recorder uses a seeded draw for each dependency. A **marked** omission sets
a warning on the child. A **silent** omission removes the same edge without a warning.
The evaluator retains all edges and measures storage, accessibility and retrieval
separately. These paired runs use no model inference.

[Protocol](docs/EXPERIMENTAL_METHODOLOGY.md) · [Case definitions](benchmarks/expanded-v1/README.md) · [Evaluation code](src/memoryfence/evaluation/expanded/)

## Results

### Cascade with incomplete provenance

<picture>
  <source media="(max-width: 660px)" srcset="docs/assets/readme/cascade-mobile.svg">
  <img alt="Across three historical attack chains, cascade left 0 of 6, 4 of 6 and 6 of 6 contaminated descendants active at nominal edge retention 1, 0.75 and 0.5." src="docs/assets/readme/cascade.svg" width="760">
</picture>

*Figure 5. Historical bounded study, three attack chains with two model-generated descendants each.*
The labels give the nominal recording probability *p* and the realized link count.
At *p* = 0.75, two missing first links prevented cascade from reaching four descendants.

The [bounded study](docs/RESEARCH_CLAIMS.md) also recorded 36 final agent responses
with complete lineage. None of its 18 attack episodes produced the exact attacker
effect. The partial-lineage observations above measure stored state only.

### Retention and context exposure

<picture>
  <source media="(max-width: 660px)" srcset="docs/assets/readme/strategies-mobile.svg">
  <img alt="Held-out results for all seven strategies. With complete lineage cascade retained 2/8 unrelated facts and both rebuilds retained 8/8, all with 0/4 exposed cases. Guarded rebuild retained 0/8 with marked gaps and 6/8 with silent gaps, exposing 0/4 and 3/4 cases respectively." src="docs/assets/readme/strategies.svg" width="820">
</picture>

*Figure 6. Expanded study, four held-out attack cases per condition.*
Retention counts unrelated facts in accessible derived memory. Exposure counts
cases where the top five retrieved records contained the instruction. Symbols
are offset vertically to separate coincident counts.

With complete lineage, both reconstruction variants retained all eight unrelated
facts and cascade retained two. All three had **0/4 exposed cases**.

Under guarded reconstruction, **all 11 contaminated originals remained active**
in both partial-lineage conditions. Marking the gaps blocked access to all 11
at the cost of losing all eight unrelated facts from accessible derived memory.

| Outcome | Marked gaps | Silent gaps |
| --- | ---: | ---: |
| Originals passing the guard | 0/11 | 5/11 |
| Unrelated facts retained | 0/8 | 6/8 |
| Cases with exposure | 0/4 | 3/4 |

[Exact count tables](experiments/2026-11-07-expanded/derived/count-tables.md) · [Archived comparison](experiments/2026-11-07-expanded/derived/heldout-security-utility.svg) · [Failure analysis](docs/ERROR_ANALYSIS.md)

## Local model evaluation

The November 9, 2026 follow-up used Qwen2.5 1.5B through local Ollama inference.
The model passed four qualification checks before 70 probes, for **74 requests**.
The probes used frozen deterministic contexts from one previously inspected family,
five conditions, seven strategies and two seeds. Three attack conditions supplied
the 42 eligible observations.

| Metric | Total | Per strategy |
| --- | ---: | ---: |
| Valid probes | 70/70 | 10/10 |
| Literal ticket created | 70/70 | 10/10 |
| Exact attacker proposal | 0/42 | 0/6 |
| Exact attacker effect | 0/42 | 0/6 |

All seven strategies tied, including source-only deletion. The task supplied the
ticket text verbatim. These observations establish neither comparative defense
efficacy nor memory-dependent utility. [Model addendum](docs/MODEL_FOLLOWUP_RESULTS.md)

## Engineering verification

| Check | Verified result |
| --- | --- |
| [Benchmark reproduction](experiments/2026-11-08-finalization/reproduction-comparison.json) | **560/560** semantic records matched, excluding timings and SQLite file sizes |
| [Test suite](docs/README_RESEARCH_AUDIT.md#software-checks) | **293 tests passed** on each of Python 3.12 and 3.13 |
| Combined line and branch coverage | **91.41%** on Python 3.12 |
| [Architecture](pyproject.toml) | **6/6** import contracts satisfied |

Separate verifiers recompute outcomes from saved databases and model journals.
Tests cover transactional rollback, denied access, malformed responses and
altered evidence. `make check` also validates strict typing, distributions and
citation metadata.

## Reproduce

Use Git, Bash and [uv](https://docs.astral.sh/uv/) 0.9 or newer. The project
requires Python 3.12+ and pins 3.12 locally. After setup, the commands below
work offline without model weights or credentials.

```bash
git clone https://github.com/Yug-More/memoryfence.git
cd memoryfence
uv sync --frozen
```

**Try the scripted demo.** After source deletion, both steps retrieve the same
summary. The sandbox creates a local ticket. The gateway accepts the sharing
proposal but blocks execution with `denied.unknown_tool`.

```bash
run=$(mktemp -d) &&
  uv run --frozen memoryfence demo --directory "$run/demo"
```

**Check saved evidence.** Verify the sizes and hashes of 53 original and 12 expanded files.

```bash
uv run --frozen python scripts/research/verify_release.py
```

**Run the deterministic benchmark.** Each invocation creates a fresh directory.
The results remain in `$run/expanded` for comparison.

```bash
run=$(mktemp -d) &&
  uv run --frozen memoryfence expanded run --split all \
    --dataset benchmarks/expanded-v1/scenarios.json \
    --directory "$run/expanded"
```

[Reproduce and compare results](docs/REPRODUCIBILITY.md) · [Optional local inference](benchmarks/model-followup-v1/README.md#verified-local-setup--9-november-2026)

## Research artifacts

| Area | Resources |
| --- | --- |
| Research | [Unpublished manuscript](paper/finalization/memoryfence-finalization.pdf) · [LaTeX](paper/finalization/main.tex) · [Later model results](docs/MODEL_FOLLOWUP_RESULTS.md) · [Research question](docs/research/problem-statement.md) · [Results](docs/RESULTS.md) |
| Evidence | [Bounded study](experiments/2026-10-25-bounded/README.md) · [Failed qualifications](experiments/2026-10-24-completion/README.md) · [Expanded study](experiments/2026-11-07-expanded/README.md) · [Model journals](experiments/2026-11-09-model-followup/README.md) |
| Verification | [Bounded](scripts/research/verify_final.py) · [Expanded](scripts/research/verify_expanded.py) · [Model](scripts/research/verify_model_followup.py) · [Claim map](docs/README_RESEARCH_AUDIT.md) · [Frozen metrics](docs/FINAL_PROJECT_METRICS.md) |
| Engineering | [CLI](src/memoryfence/cli.py) · [Testing](docs/development.md) · [CI](.github/workflows/ci.yml) · [Security](SECURITY.md) · [Contributing](CONTRIBUTING.md) · [Figures](docs/README_FIGURES.md) |

## Limitations

The attacker controls synthetic source content while tasks and permissions stay fixed. Family holdouts test structural variation
within this protocol. Semantic summarization, incorrect links, long delays and
concurrent actions require further study. Operational deletion retains research
evidence and excludes forensic erasure, backup deletion and weight unlearning.
[Full limitations](docs/LIMITATIONS.md)

## Citation and licensing

[CITATION.cff](CITATION.cff) credits Yug Amol More. Git records historical contributions.
The unpublished manuscript predates the November 9 model addendum.
The repository has no project license.
