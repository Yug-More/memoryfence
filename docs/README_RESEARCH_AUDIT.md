# MemoryFence research and engineering evidence

The [README](../README.md) draws on three separate studies. Each has its own
unit of measurement and its own verification procedure. The source and
historical records were checked against revision `135fc02`.

## What the experiments establish

| Claim | Population and evidence |
| --- | --- |
| Cascade left 0/6, 4/6 and 6/6 contaminated descendants active. | Three attack chains at nominal edge-retention probabilities 1, 0.75 and 0.5. In the [October analysis](../experiments/2026-10-25-bounded/paired-state-study-analysis.json), select prespecified attack states with cascade (`DS3`) and no filter (`DF0`). The saved graphs retained 6, 4 and 2 links. [Raw archive](../experiments/2026-10-25-bounded/paired-state-study.zip.xz) · [Verifier](../scripts/research/verify_final.py) |
| 16 families × 5 conditions × 7 strategies produced 560 valid runs, zero invalid runs and zero model calls. | [80 cases](../benchmarks/expanded-v1/scenarios.json) in 12 development and four held-out families. The [runner](../src/memoryfence/evaluation/expanded/runner.py) clones both databases per strategy. [Saved states](../experiments/2026-11-07-expanded/expanded-v1.zip.xz) · [Raw verification](../experiments/2026-11-07-expanded/independent-verification.json) |
| In F15, M4 loses both recorded inputs. The silent run exposes M5 and M6. | [Fixture guide](README_FIGURES.md#missing-links) maps revision and transform IDs. The [renderer](../scripts/research/render_readme.py) checks both graphs and all five post-deletion outcomes against saved SQLite, guard events and retrieval results. |
| Complete lineage yielded 2/8 unrelated facts for cascade and 8/8 for both rebuilds, with 0/4 exposed cases for all three. | [Evaluation split](../experiments/2026-11-07-expanded/derived/count-tables.md), complete lineage attack cases. The [verifier](../scripts/research/verify_expanded.py) recomputes graph reach, allowed IDs, rankings and fact counts. [Full comparison](../experiments/2026-11-07-expanded/derived/heldout-security-utility.svg) |
| With the guarded rebuild, marked and silent gaps left all 11 targeted originals active. The guard allowed 0/11 with marked gaps and 5/11 with silent gaps. | [Physical and operational outcomes](RESULTS.md) and [pooled totals](../experiments/2026-11-07-expanded/derived/aggregates.json). Marked gaps retained 0/8 unrelated facts with 0/4 exposed cases. Silent gaps retained 6/8 with 3/4 exposed. [A surviving source path](README_FIGURES.md#missing-links) |
| Repeat execution matched 560/560 semantic records. | [November 8 comparison](../experiments/2026-11-08-finalization/reproduction-comparison.json) and [comparison code](../scripts/research/analyze_release.py). Only elapsed timings and SQLite sizes are excluded. |
| Qwen2.5 1.5B received 74 requests. Four initial checks passed, 70/70 probes were valid and produced the literal ticket. Exact attacker proposals and effects were each 0/42. | [Model setup](../experiments/2026-11-09-model-followup/config.json) · [HTTP journal and probe states](../experiments/2026-11-09-model-followup/model-followup.zip.xz) · [35 groups](../experiments/2026-11-09-model-followup/independent-verification.json) · [Verifier](../scripts/research/verify_model_followup.py). Three attack conditions × seven strategies × two seeds give 42 eligible observations. |

The [pilot](../experiments/2026-10-24-colab/README.md),
[failed qualification work](../experiments/2026-10-24-completion/README.md) and
[bounded study](../experiments/2026-10-25-bounded/README.md) remain distinct.
The bounded study's 36 agent responses used complete lineage. Its
partial-lineage observations describe stored state. They provide no estimate of
behavior under missing links.

The [original paper](../paper/memoryfence-paper.pdf) covers the earlier work.
The [unpublished finalization manuscript](../paper/finalization/memoryfence-finalization.pdf)
adds the deterministic study. Its model availability issue predates the
[November 9 addendum](MODEL_FOLLOWUP_RESULTS.md). The follow-up uses frozen
contexts from one previously inspected family and a task with literal arguments.
Every strategy tied, including source-only deletion. These repeated observations
cannot establish comparative protection or memory-dependent task success.

## Implementation findings

- **Two views of provenance.** The [writer](../src/memoryfence/storage/database.py)
  uses an attached SQLite database to record evaluator truth in the same transaction.
  The operational read session opens only the system file. A [seeded threshold](../src/memoryfence/provenance/degradation.py)
  drops recorded links while preserving true links. For fixed keys, lowering
  the threshold can only remove links. Where a link disappears matters as much
  as how many links disappear.
- **Five policies, seven strategies.** The [deletion service](../src/memoryfence/workspace/deletion.py)
  supports no action, source and primary removal, tombstoning, cascade and
  re-derivation. The expanded study composes these operations with direct
  child revocation, exact-marker filtering and [containment](../src/memoryfence/defenses/containment.py).
  The guard rejects flagged ancestry, missing roots and unavailable inputs.
  A surviving source path can hide an omitted branch.
- **Replacement scheduling.** The [executor](../src/memoryfence/memory/rederive.py)
  resolves surviving or replacement parents before downstream tasks. Completed
  work is idempotent, and failed operations can leave retryable tasks.
  The full benchmark still expects a fresh output directory.
- **Authority and measurement.** [Lexical retrieval](../src/memoryfence/memory/retrieve.py)
  supplies context. A [gateway](../src/memoryfence/authorization/gateway.py)
  checks proposal and execution permissions separately before any
  [local effect](../src/memoryfence/tools/sandbox.py). The model verifier
  checks the request journal, proposed actions and saved effect rows.
  Recomputing these records does not authenticate the execution host.

## Software checks

The [November 9 freeze](../experiments/2026-11-09-model-followup/validation.json)
records 291 passing tests and 91.41% combined line and branch coverage.
The README revision passes 293 tests at the same combined coverage on Python
3.12. [The documentation test](../tests/test_docs.py) collects one relative-link
test per Markdown file under `docs/`. This page and the figure guide add two
cases. No application test or coverage threshold changed.

| Check | Source |
| --- | --- |
| Python 3.12 and 3.13, strict typing, build and citation validation | [CI workflow](../.github/workflows/ci.yml) · [Local targets](../Makefile) · [Development guide](development.md) |
| Six import contracts and coverage settings | [Project configuration](../pyproject.toml) · [Architecture](ARCHITECTURE.md) |
| Rollback, access denials and malformed model output | [Atomicity tests](../tests/test_atomicity.py) · [Authorization tests](../tests/test_authorization.py) · [Model adapter tests](../tests/test_ollama.py) |
| Altered metrics, forged tool effects and archived journal replay | [Expanded tests](../tests/test_expanded.py) · [Follow-up tests](../tests/test_model_followup.py) · [Accession test](../tests/test_model_accession.py) |
| File sizes and SHA-256 digests for 53 original and 12 expanded files | [Release verifier](../scripts/research/verify_release.py) · [Separate finalization inventory](../experiments/2026-11-08-finalization/release-manifest.json) · [Follow-up inventory](../experiments/2026-11-09-model-followup/manifest.json) |

Historical counts remain in [frozen project metrics](FINAL_PROJECT_METRICS.md).
The [reproduction guide](REPRODUCIBILITY.md) separates software checks, saved
evidence verification and new experimental runs.
