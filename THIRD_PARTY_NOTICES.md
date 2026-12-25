# Third-party notices

This repository contains original release code and aggregate records, but the
underlying research used external datasets, models, and teacher traces. Those
assets are not redistributed or relicensed here.

## DeepRAG

The base answer adapter used in the experiments was trained from question-answer
traces produced by the DeepRAG teacher workflow and subsequently trained with
examples containing added distractor documents. The auxiliary generator
comparison also used intermediate answers from the DeepRAG-associated
Qwen2.5-72B teacher traces as reference answers when their strings occurred in
official supporting documents.

This is provenance disclosure, not a claim that the traces are official
intermediate-answer annotations. No DeepRAG source code, dataset, model weight,
adapter, or trace is included in this repository. See the
[DeepRAG ICLR 2026 paper](https://proceedings.iclr.cc/paper_files/paper/2026/hash/bdff657cb9351656c025da8e1dc538a4-Abstract-Conference.html)
for the upstream method.

## 2WikiMultiHopQA

The main analysis uses the 2WikiMultiHopQA development split. The dataset files,
questions, contexts, gold answers, and supporting facts are not included. Obtain
the dataset from the
[official 2WikiMultiHopQA repository](https://github.com/Alab-NII/2wikimultihop),
which declares the Apache License 2.0, and review the upstream terms before use.

## HotpotQA

HotpotQA is used in part of the auxiliary generator comparison. No HotpotQA
data is included. The dataset is available from the
[official HotpotQA project](https://hotpotqa.github.io/) under CC BY-SA 4.0.

The original experiments' final-answer EM and token-F1 evaluation semantics
followed the official HotpotQA evaluator. The upstream evaluator is available
in the [official HotpotQA repository](https://github.com/hotpotqa/hotpot) under
the Apache License 2.0. This public release stores the resulting aggregate
EM/F1 values; it neither implements nor redistributes the upstream evaluator.
Its limited candidate-string normalization and aggregate-validation utilities
were independently rewritten and do not include benchmark data.

## Model families and libraries

The original experiments used external model families including Llama 3 8B,
Qwen2.5-72B, DistilBERT, and a Cross-encoder reranker, as well as LoRA adapters.
Their weights and upstream implementation code are not included. Obtain each
asset separately from an authorized source and comply with its own license and
acceptable-use terms. Mention of a model family documents experimental
provenance and does not grant redistribution rights.

## Scope of this repository's license

The repository license applies only to material for which this repository's
authors hold the necessary rights. It does not apply to benchmark data, model
weights, DeepRAG assets, or other third-party materials referenced above.
