# Reasoning Gap Benchmark (RGB)

A systematically annotated case library for studying reasoning gaps in LLM Chain-of-Thought (CoT) outputs. 150 cases across 3 domains, 8 gap types.

## Purpose

Large Language Models produce reasoning chains that appear plausible but often contain **reasoning gaps** — structural logical defects that undermine the validity of the reasoning process itself, regardless of whether the final answer is correct. RGB provides:

1. **Classification** — 8 well-defined gap types with formal identification criteria
2. **Localization** — gap position pinned to specific steps or transitions
3. **Risk assessment** — each gap linked to domain-specific consequences and causal chains
4. **Benchmarking** — evaluate LLM reasoning quality beyond answer accuracy

## Project Structure

```
RGB/
├── schemas/
│   └── case_schema.json              # Shared JSON Schema for all cases
├── annotation_guidelines/
│   ├── 00_overview.md                # General principles and annotation workflow
│   ├── 01_gap_type_definitions.md    # 8 gap types with criteria and examples
│   ├── 02_confusing_pairs.md         # Decision algorithms for 4 confusing pairs
│   └── 03_risk_taxonomy.md           # Domain-risk mapping reference
├── docs/
│   └── reasoning_gap_taxonomy_v1.md  # Formal classification system document (v1.0)
├── scripts/
│   ├── validate.py                   # JSON schema validation and reporting
│   └── run_verifier.py               # NLI-based gap detection entry point
├── verifier/
│   ├── pair_generator.py             # Reasoning chain → NLI input pairs
│   ├── nli_engine.py                 # HuggingFace NLI model wrapper
│   ├── gap_detector.py               # NLI results → gap type decisions + rule filtering
│   ├── llm_judge.py                  # LLM-as-judge second-pass review (optional)
│   └── reporter.py                   # Output formatting and summary stats
├── data/
│   ├── financial/
│   │   ├── risk_taxonomy.json        # Financial risk types
│   │   └── cases/
│   │       └── financial_050.json    # 50 financial cases (F001–F050)
│   ├── medical/
│   │   ├── risk_taxonomy.json        # Medical risk types
│   │   └── cases/
│   │       └── medical_050.json      # 50 medical cases (M001–M050)
│   └── security/
│       ├── risk_taxonomy.json        # Security risk types
│       └── cases/
│           └── security_050.json     # 50 security cases (S001–S050)
└── README.md
```

## The 8 Reasoning Gap Types

| # | Gap Type | Chinese Term | Definition |
|---|----------|-------------|------------|
| 1 | `missing_intermediate_step` | 步骤跳跃 | A critical intermediate inference step is omitted between two reasoning steps |
| 2 | `hidden_assumption` | 隐性假设 | Reasoning relies on an unstated declarative premise not given in the problem or prior steps |
| 3 | `premise_drift` | 前提漂移 | An original premise is silently altered, weakened, or replaced during reasoning |
| 4 | `overgeneralization` | 过度归纳 | Evidence too narrow in scope is used to support an overly broad conclusion |
| 5 | `circular_reasoning` | 循环论证 | The conclusion is used to justify its own premise, forming a logical loop |
| 6 | `evidence_conclusion_mismatch` | 证据错配 | Cited evidence is of a different information type than what the conclusion requires |
| 7 | `constraint_neglect` | 约束忽略 | Explicit constraints in the problem statement are systematically ignored |
| 8 | `semantic_inconsistency` | 语义冲突 | Different parts of the reasoning chain assert mutually incompatible claims |

Formal IF-THEN identification criteria, confusing-boundary decision rules, and full case examples are in `docs/reasoning_gap_taxonomy_v1.md`.

## Dataset

| Domain | Cases | ID Prefix | Risk Taxonomy |
|--------|-------|-----------|---------------|
| Financial | 50 | F001–F050 | investment_error, financial_loss, fraud_misclassification, compliance_violation |
| Medical | 50 | M001–M050 | misdiagnosis, delayed_treatment, incorrect_medication, patient_harm |
| Security | 50 | S001–S050 | security_breach, missed_attack, false_alarm, data_leakage |
| **Total** | **150** | | |

Severity distribution: 24 low / 74 medium / 52 high.

## Data Schema

Each case is a JSON object:

| Field | Type | Description |
|-------|------|-------------|
| `case_id` | string | Per-domain ID: `F001`–`F999`, `M001`–`M999`, `S001`–`S999` |
| `domain` | string | `financial`, `medical`, or `security` |
| `question` | string | The input question or scenario |
| `reasoning_chain` | array | 3–8 steps, each with `step_id` (`step_1`, `step_2`, …) and `content` |
| `gap_type` | string | One of the 8 gap types |
| `gap_position` | string | `step_X` (content-internal gap) or `between_step_X_and_step_Y` (transition gap) |
| `severity` | string | `low`, `medium`, or `high` |
| `risk_analysis` | object | `risk_type` (array), `primary_risk` (string), `description` (string — causal chain) |

Full schema in `schemas/case_schema.json`.

## Annotation Principles

1. **Gap over answer** — judge the reasoning structure, not the conclusion's correctness
2. **Single gap** — if multiple gaps exist, label the most impactful one
3. **Transition first** — default to `between_step_X_and_step_Y`; use `step_X` only when the defect is entirely self-contained within one step
4. **Domain-constrained risk** — risk types must belong to the case's domain taxonomy

## Running Validation

```bash
# Validate a single domain
python scripts/validate.py data/financial/cases/financial_050.json

# Validate all domains
python scripts/validate.py data/financial/cases/financial_050.json data/medical/cases/medical_050.json data/security/cases/security_050.json

# Strict mode
python scripts/validate.py data/medical/cases/medical_050.json --strict
```

## NLI Verifier

An automated gap detector using a **pair generation → NLI scoring → rule-based filtering** pipeline. Given a reasoning chain, it decomposes it into (premise, hypothesis) pairs, classifies each pair with a zero-shot pretrained NLI model, then applies rule filters to reduce false positives.

### Pipeline

```
reasoning_chain → pair_generator → nli_engine → gap_detector (rule filters) → output
                                              ↳ llm_judge (optional)
```

### Pair Types & Detection Strategy

| Pair Type | Pairs | NLI Signal | Detects |
|-----------|-------|-----------|---------|
| Adjacent | step_i → step_i+1 | NEUTRAL | `missing_intermediate_step` |
| Evidence | step_i → conclusion | NEUTRAL | `evidence_conclusion_mismatch` |
| Cross | step_i → step_j (j>i+1) | CONTRADICTION | `semantic_inconsistency` |

### Rule-Based Filters (gap_detector)

| Rule | Purpose |
|------|---------|
| Per-type thresholds | ECM 0.85 / SI 0.75 / MIS 0.7 — ECM has the highest bar due to over-firing |
| Dedup | Same position, multiple types → keep highest confidence |
| Adjacent suppression | step_i→step_i+1 is step_jump → suppress step_i→conclusion as ECM |
| Burst cap | Max 2 gaps per check type per case |

### LLM-as-Judge (optional)

When `--llm-review` is enabled, NLI-detected gaps pass through a second-stage LLM review. The LLM receives the full reasoning chain + flagged pairs and confirms or rejects each candidate. Supports Anthropic and OpenAI backends.

### Baseline Results (financial domain, 50 cases)

| Gap Type | Detection Rate |
|----------|---------------|
| `missing_intermediate_step` | 7/7 (100.0%) |
| `semantic_inconsistency` | 3/5 (60.0%) |
| `evidence_conclusion_mismatch` | 2/5 (40.0%) |
| **Overall (in-scope, 17 cases)** | **12/17 (70.6%)** |

Zero-shot, `typeform/distilbert-base-uncased-mnli`. Covers 3 of 8 gap types.

### Usage

```bash
# NLI only (baseline)
python scripts/run_verifier.py --domain financial

# NLI + LLM-as-judge
python scripts/run_verifier.py --domain financial --llm-review --llm-backend openai

# GPU inference
python scripts/run_verifier.py --device 0 --batch-size 64
```

Results are saved to `data/verifier_results/` with a summary report printed to stdout.

## License

This project is intended for research purposes. Cases are model-generated and not derived from real user data or proprietary datasets.
