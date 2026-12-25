# Provenance and release boundary

## Research lineage

This release corresponds to the KSC 2026 submission titled:

- Korean: **다중 홉 질문응답에서 중간 답변 수정 과정의 단계별 분석**
- English: **A Stage-wise Analysis of Intermediate Answer Revision in
  Multi-Hop Question Answering**

The submission status is stated only as provenance. This repository makes no
claim that the paper has been accepted or published.

The evaluated system separates an Answer Gate's action selection from candidate
generation and rule-based candidate adoption. The Gate uses a DistilBERT
encoder with a KEEP/REPAIR head and a SAME_DOCS/RERETRIEVE head. The analysis
then audits candidate production, rule acceptance, downstream answer effects,
and the effect of changing the evidence supplied to the generator.

## Model and trace provenance

The answer stack used in the original experiments was not trained entirely from
assets created for this paper:

1. A Llama 3 8B base model was adapted with LoRA.
2. The base answer adapter was trained from question-answer traces produced by
   the DeepRAG teacher workflow and was subsequently trained on examples with
   added distractor documents.
3. Intermediate teacher answers used as references in the auxiliary generator
   comparison came from the DeepRAG-associated Qwen2.5-72B teacher traces. The
   constructed comparison retained answers whose strings occurred in the
   official supporting documents; these are not asserted to be independently
   annotated official intermediate answers.
4. A separate repair adapter was trained from constructed repair, preserve, and
   target-evidence-removed examples. It was evaluated only in the auxiliary
   generator comparison; the main development-set analysis used the base answer
   generator.

These statements disclose the source of the teacher traces and adapters. This
repository does not redistribute or relicense DeepRAG source code, DeepRAG
training data, Qwen or Llama weights, any LoRA adapter, or model-generated
per-example traces. DeepRAG is an external upstream research contribution, not
a contribution of this repository.

## Data provenance

The main policy and date/year analyses use the official 2WikiMultiHopQA
development split. Of 12,576 questions, 400 previously reviewed questions and
10 technical-check questions were excluded, leaving 12,166 questions for the
reported policy comparison. The date/year audit evaluates 4,349 parseable
states from 2,480 questions. The auxiliary 96-example generator comparison uses
separate official training-split examples from 2WikiMultiHopQA and HotpotQA and
does not constitute a held-out generalization test.

Neither benchmark is redistributed. Dataset terms and official access points
are listed in `THIRD_PARTY_NOTICES.md`.

## What the release preserves

- Portable analysis functions for canonicalization, official relation/date
  matching, candidate acceptance, and aggregate consistency checks.
- A path-independent aggregate record for the four submitted tables and the
  answer-intervention analysis.
- Deterministic CSV table generation and unit tests.
- Documentation of the experiment boundary and known interpretive limits.

The aggregate configuration is the authoritative public record in this
repository. It was curated from final experiment reports and checked against the
submitted table values. It contains counts and summary metrics, not benchmark
questions, retrieved passages, gold answers, or model outputs.

## Source-script fingerprint record

The portable modules in this repository are path-independent rewrites of the
archived research analysis, not byte-identical copies. The following SHA-256
digests identify the private source scripts used when curating the release. The
source scripts themselves are not distributed because they contain
machine-specific paths and are coupled to private experiment artifacts.

| Archived logical path | SHA-256 |
|---|---|
| `official_relation_rules.py` | `e457f2219d6f705a82353bf2579db376bb5f71b088b8612dca405935651cb822` |
| `reviewer_date_audit_20261116.py` | `203ca18fda013ec94ac0875710fd0650a7300419a2ff0dff5e354ebb42bf39e0` |
| `run_controlled_repair_comparison.py` | `cc42959c431cc36c948b90a6ec30fb8531d17f729f38c67aedaa93e5301c1de4` |
| `summarize_controlled_comparisons.py` | `a003db47ffec0be757ed00b1f6401adfa583a3b183a02c8dc1eef2d252c2f035` |
| `dev_remaining_core/combine.py` | `3b3184e15117155064e2d158b183bad02f4a4c963f2b64315a7cbe46cba3f176` |
| `dev_policy_comparison/summarize.py` | `ae9e901443f7265811207f3e56b203913978372ef94afbbd169517740d552063` |
| `dev_answer_intervention/report.py` | `1f322d52ab953f6ead0478376312fff3327542b1120a2d26962e5cde410189fa` |
| `dev_evidence_gate_diagnostic/report.py` | `34c878827fe0d1ccfab756e7542146c8b97a86486137df4160dbcc22ee96ad86` |
| `matched_generator_qa/summarize.py` | `5eb8c32d17332c5fe1bbca6c724701eec94cbb142974d031a4f14b397f32b5c5` |
| `verify_evidence.py` | `b8e7b671584379fc59c142d2d37aef10f951900b4d243af7928a96ea3ed3c6d8` |

These fingerprints establish the curation lineage only. They do not make the
private scripts or omitted experimental assets part of the public release and
do not support a bit-identical reproduction claim.

## Material intentionally excluded

The following items remain outside Git history:

- raw 2WikiMultiHopQA and HotpotQA files;
- Wikipedia passages and Elasticsearch indexes;
- per-question predictions, retrieved evidence, prompts, response caches, and
  trajectory traces;
- Llama, Qwen, DistilBERT, Cross-encoder, Gate, and LoRA weights or checkpoints;
- experiment logs, temporary outputs, source archives, and machine-specific
  manifests;
- the submission manuscript and files containing author or template metadata;
- VLM work, error-aware follow-up experiments, and other ongoing research that
  is outside this paper's scope.

This boundary keeps the release small, avoids redistributing third-party data
or weights, and prevents unrelated active experiments from being folded into
the KSC submission record.

## Reproduction claim

The repository supports deterministic reconstruction and validation of the
released aggregate tables. It does **not** claim bit-exact reproduction of the
original model executions. The full execution pipeline is outside this
repository's supported scope; it depended on separately obtained benchmark
data, matching model adapters, an indexed Wikipedia corpus, and frozen request
and retrieval caches that are not publicly distributed here.
