# Reproducibility

## Supported reproduction scope

This repository self-containedly supports only **aggregate-table reconstruction
and validation**: rebuilding the released CSV tables from the canonical
aggregate configuration and checking cross-field invariants.

A full execution of retrieval, Answer Gate decisions, candidate generation, and
final answering is outside this repository's supported reproduction scope. The
later list of assets and settings is provenance and reference information, not
a complete runnable pipeline or a claim that users can reproduce the original
model execution from this repository.

## Rebuild and validate the released tables

Python's standard library is sufficient.

```bash
python scripts/build_tables.py \
  --config configs/submitted_main.json \
  --output-dir results/generated

python scripts/build_tables.py \
  --config configs/submitted_main.json \
  --check

python -m unittest discover -s tests -v
```

The first command writes regenerated CSV files beneath `results/generated/`.
The `--check` command validates the canonical aggregate record without writing
new files. The tests check normalization, official calendar-value handling,
candidate-acceptance behavior, and aggregate constraints.

The committed tables are:

- `results/table_1_forced_actions.csv`
- `results/table_2_policy_comparison.csv`
- `results/table_3_generator_comparison.csv`
- `results/table_4_evidence_control.csv`
- `results/answer_intervention.csv`

## Interpretation of the four tables

- **Table 1** is a forced-action audit. SAME_DOCS and RERETRIEVE are both
  executed independently of the Gate choice; their counts must not be summed as
  independent samples.
- **Table 2** compares complete policies on the same 12,166 development
  questions. Relaxed adoption can alter later retrieval and context, so the
  result is not a fixed-candidate intervention.
- **Table 3** is an auxiliary constructed comparison on 96 training-split
  examples. Its generator metrics and pipeline metrics use different prompts
  and inputs and should not be combined with the main development analysis.
- **Table 4** replaces the first input document with official evidence using
  answer information. It diagnoses evidence sensitivity; it is not a deployable
  retrieval method or a final-QA result.

`answer_intervention.csv` records a separate fixed-state intervention over the
initial 4,000-question subset. Its state-level downstream deltas are not pooled
with the question-level scores in Table 2.

## Reference: assets used by the original execution

The original end-to-end experiment depended on at least the following external
assets:

- the separately obtained 2WikiMultiHopQA and HotpotQA data governed by their
  upstream licenses;
- a matching Wikipedia passage corpus and Elasticsearch BM25 index;
- a matching Cross-encoder reranker and the retrieval configuration combining
  BM25 and reranker ranks with equal-weight reciprocal-rank fusion;
- the trained two-head Answer Gate checkpoint;
- the Llama 3 8B base answer LoRA and, for the auxiliary comparison, the repair
  LoRA;
- the frozen decomposition plans, prompts, request cache, and retrieval cache;
- compatible local inference and evaluation environments.

The reported retrieval path takes the top 100 BM25 candidates, reranks them,
combines the two ranks using equal-weight RRF, and supplies at most five
documents. Candidate generation uses deterministic decoding with temperature 0
and seed 2026 in the reported comparisons.

None of the listed datasets, indexes, weights, adapters, caches, or per-example
traces are contained in this repository. The original orchestration and serving
pipeline is also not released here. This list therefore must not be read as a
complete rerun recipe. Anyone independently assembling related assets must
obtain them from authorized sources and follow their respective terms.

## Why an independently reconstructed execution may differ

Even when high-level settings match, model-serving implementations, model and
tokenizer revisions, Wikipedia preprocessing, Elasticsearch versions and tie
breaking, and hardware kernels can change generated text or retrieval order.
The response and retrieval caches used to control unrelated drift in the
original comparisons are not released because they contain benchmark and model
output material. For these reasons, the committed aggregate record—not an
independently reconstructed execution—is the reference for the submitted
numerical tables.

## Evaluation limits

- The 2WikiMultiHopQA development split was observed during development; it is
  not a private test set.
- Official correctness in the main audit is restricted to parseable date/year
  relations and does not cover every answer type.
- The 95% policy intervals reported in the paper use 2,000 question-level
  bootstrap resamples; they characterize sampling uncertainty for those paired
  outputs, not stochastic repeated model runs.
- The official-value and official-document interventions use answer information
  and must not be presented as realizable system performance.
