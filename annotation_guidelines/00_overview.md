# RGB Annotation Guidelines — Overview

## Project Objective

The Reasoning Gap Benchmark (RGB) is a case library for studying reasoning gaps in LLM Chain-of-Thought outputs. Each case captures a specific instance where a model's reasoning chain contains a logical flaw — not merely an incorrect answer, but a structural defect in the reasoning process itself.

## General Annotation Principles

1. **Annotate the gap, not the answer.** A wrong final answer with a sound reasoning chain is NOT a reasoning gap. A correct final answer reached through flawed reasoning IS a reasoning gap.

2. **One primary gap per case.** If a reasoning chain contains multiple gaps, annotate the most impactful one. Create separate cases for additional gaps if warranted.

3. **Prefer transition annotation.** The gap_position should default to `between_step_X_and_step_Y` (transition gap). Only use `step_X` (content gap) when the flaw resides entirely within a single step's content and is unrelated to its relationship with adjacent steps.

4. **Domain-appropriate risk.** Risk types must match the case domain (see Domain-Risk Taxonomy).

## Annotation Workflow

1. Read the question and all constraints carefully.
2. Read the full reasoning chain end-to-end.
3. Identify whether a reasoning gap exists (not merely an incorrect answer).
4. Classify the gap type using the definitions in `01_gap_type_definitions.md`.
5. Determine the gap_position following the transition-first rule.
6. Assign severity: `low`, `medium`, or `high`.
7. Select risk_type(s) from the domain-appropriate taxonomy and designate a primary_risk.
8. Write a concise risk_analysis.description explaining the causal link from gap to risk.

## Severity Guidelines

| Severity | Criteria |
|----------|----------|
| `low` | The gap causes minor imprecision but the overall conclusion direction remains correct. The practical impact of acting on this reasoning would be negligible. |
| `medium` | The gap could lead to a partially incorrect conclusion or requires additional verification to be reliable. In practice, acting on this reasoning carries moderate risk. |
| `high` | The gap fundamentally invalidates the conclusion or would lead to a dangerously wrong decision. Acting on this reasoning could cause significant harm. |

## Gap Position: Transition-First Rule

The default annotation strategy prioritizes **transition gaps** — flaws in the logical relationship between consecutive steps. A transition gap means: given step_N, step_(N+1) does not validly follow.

Only when the gap is self-contained within a step's content — and the step's relationship to its neighbors is sound — should `step_X` notation be used.

### Decision flowchart:
```
Is the flaw in how step_N leads to step_(N+1)?
  → YES → use "between_step_N_and_step_(N+1)"
  → NO  → Is the flaw entirely within step_N's own statement?
           → YES → use "step_N"
           → NO  → Re-examine: you may have missed a transition gap
```

## Multi-Label Risk Rules

- `risk_type` is an array supporting multiple values.
- `primary_risk` must be exactly one value that also appears in `risk_type`.
- Choose the primary_risk that represents the most direct or severe consequence.
- Only select risk types that are causally linked to the reasoning gap — not all hypothetical downstream risks.
