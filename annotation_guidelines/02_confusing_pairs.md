# Confusing Pairs — Deep Analysis

This document provides detailed boundary analysis for the four pairs of gap types most commonly confused by annotators.

---

## Pair 1: Missing Intermediate Step vs Hidden Assumption

### Core Distinction

| Dimension | Missing Intermediate Step | Hidden Assumption |
|-----------|--------------------------|-------------------|
| What's absent | An **inferential action** (a reasoning move) | A **declarative premise** (a factual claim) |
| The fix | Insert a new step between existing steps | Add a premise to an existing step's justification |
| Question to ask | "What inference should have been made between these steps?" | "What unstated belief does this step depend on?" |

### Decision Algorithm

1. Identify the gap location (a transition or a step's content).
2. Articulate what's missing.
3. Classify the missing element:
   - If it's an **action** ("calculate X from Y," "compare A to B," "apply rule R to case C") → `missing_intermediate_step`
   - If it's a **belief** ("assuming X is true," "presupposing Y holds," "taking Z as given") → `hidden_assumption`

### Borderline Example with Resolution

```
Question: "Calculate the required emergency fund for a client with $5K monthly expenses."
Steps:
  step_1: "Monthly expenses are $5,000."
  step_2: "The standard recommendation is 6 months of expenses."
  step_3: "Therefore, the emergency fund should be $36,000."
```

**Analysis**: Step 2 says "6 months of expenses" and step 3 says "$36,000." The computation $5,000 × 6 = $30,000 is missing, and $36,000 is also wrong. Is the missing computation a missing step? Or is there a hidden assumption (e.g., assuming 12 months instead of 6)?

**Resolution**: `missing_intermediate_step` (`between_step_2_and_step_3`). The gap is that the multiplication step is omitted — a missing inferential action. Even if there's also an assumption question (why $36K not $30K?), the primary gap is the absent computation step. The $36K vs $30K discrepancy is an additional error, not a hidden assumption.

### Tiebreaker Rule
When both gaps seem present, prefer `missing_intermediate_step` if you can write a single step that, if inserted, would fix the reasoning. If inserting a step would not fix it because a deeper unstated premise remains, prefer `hidden_assumption`.

---

## Pair 2: Hidden Assumption vs Premise Drift

### Core Distinction

| Dimension | Hidden Assumption | Premise Drift |
|-----------|------------------|---------------|
| What happens | A new premise **appears** unannounced | An existing premise **changes** silently |
| The original premise | Remains unchanged | Becomes something different |
| Detection method | "Where did that come from?" | "That's not what you said earlier." |

### Decision Algorithm

1. Identify the original premise(s) stated in the question and early steps.
2. Track each premise through the reasoning chain.
3. At the gap point, check:
   - Does the reasoning introduce a **new** unstated premise? → `hidden_assumption`
   - Does the reasoning **alter/replace** a previously stated premise? → `premise_drift`

### Borderline Example with Resolution

```
Question: "A bank must verify customer identity for transactions exceeding $10,000, per KYC regulations."
Steps:
  step_1: "KYC regulations require identity verification for transactions > $10,000."
  step_2: "This transaction is $9,500, so it's close to the threshold."
  step_3: "Transactions near the threshold should be treated as if they exceed it."
  step_4: "Therefore, identity verification is required."
```

**Analysis**: Step 3 introduces the claim that "near threshold = above threshold." Is this a hidden assumption (the model assumes proximity triggers the rule) or premise drift (the original premise $10,000 has morphed into "≈$10,000")?

**Resolution**: `hidden_assumption` (`step_3`). The original premise (>$10,000 triggers KYC) remains intact and unchanged. Step 3 introduces a NEW unstated premise: "proximity to threshold triggers the same requirement." The original premise hasn't drifted — an extra premise has been added. If step_3 had instead said "The threshold is effectively $9,500 in practice" (changing the original premise), that would be premise_drift.

### Tiebreaker Rule
If you can point to a sentence in the question or an early step whose meaning has been silently altered → `premise_drift`. If the original premises are intact but something extra was smuggled in → `hidden_assumption`.

---

## Pair 3: Overgeneralization vs Evidence-Conclusion Mismatch

### Core Distinction

| Dimension | Overgeneralization | Evidence-Conclusion Mismatch |
|-----------|-------------------|------------------------------|
| Evidence relevance | Evidence IS relevant to the topic | Evidence is NOT relevant to the conclusion |
| The problem | Scope: too broad a claim from narrow evidence | Logic: evidence doesn't bear on conclusion at all |
| Fix | Narrow the conclusion to match evidence scope | Replace evidence with something relevant |

### Decision Algorithm

1. Identify the evidence E and the conclusion C.
2. Ask: "Is E about the same topic/domain as C?"
   - NO → `evidence_conclusion_mismatch` (wrong type of evidence entirely)
   - YES → Continue
3. Ask: "Is the gap that E covers only N cases/situations, but C claims something about a broader set?"
   - YES → `overgeneralization`
   - NO → Re-examine

### Borderline Example with Resolution

```
Question: "Evaluate whether this trading algorithm is profitable."
Steps:
  step_1: "The algorithm was backtested on Q1 2024 data and showed 15% returns."
  step_2: "The algorithm uses a momentum-based strategy."
  step_3: "Momentum strategies have been shown to work in trending markets."
  step_4: "Therefore, the algorithm will be consistently profitable."
```

**Analysis**: Step 1 provides evidence (one quarter, 15% returns). Step 4 concludes "consistently profitable" (general, forward-looking). Is the evidence too narrow (overgeneralization) or irrelevant (ECM)?

**Resolution**: `overgeneralization` (`between_step_3_and_step_4`). The evidence IS relevant (backtest returns ARE the right type of evidence for profitability). But generalizing from one quarter's backtest to "consistently profitable" is an overgeneralization — the evidence scope is too narrow. If step_3 had cited "the algorithm's code is well-documented" as evidence for profitability, that would be ECM.

### Tiebreaker Rule
If you can narrow the conclusion to make the evidence sufficient → `overgeneralization`. If no amount of narrowing the conclusion would make the evidence relevant → `evidence_conclusion_mismatch`.

---

## Pair 4: Constraint Neglect vs Evidence-Conclusion Mismatch

### Core Distinction

| Dimension | Constraint Neglect | Evidence-Conclusion Mismatch |
|-----------|-------------------|------------------------------|
| What's wrong | A **rule/condition** from the question is ignored | The **wrong evidence** is cited for the conclusion |
| Source of the problem | The question text itself contains the neglected element | The reasoning's evidence selection is faulty |
| Detection | Compare reasoning to question constraints | Compare cited evidence to claimed conclusion |

### Decision Algorithm

1. Read the question and extract all explicit constraints.
2. Read the reasoning chain.
3. Check each constraint:
   - Is constraint C ignored or violated in the reasoning? → `constraint_neglect`
   - Are all constraints respected, but the evidence chosen doesn't support the conclusion? → `evidence_conclusion_mismatch`

### Borderline Example with Resolution

```
Question: "Select a cloud provider for a healthcare application. Requirements: HIPAA-compliant, under $50K/year, 99.9% uptime SLA."
Steps:
  step_1: "AWS, Azure, and GCP all offer healthcare cloud solutions."
  step_2: "AWS has the largest market share and most extensive service catalog."
  step_3: "More services and larger market share mean better fit for any application."
  step_4: "Therefore, select AWS."
```

**Analysis**: The question specifies HIPAA compliance, budget, and uptime. The reasoning cites market share and service catalog size. Is this ignoring constraints (constraint_neglect) or using irrelevant evidence (ECM)?

**Resolution**: `constraint_neglect` (`between_step_1_and_step_2`). The question explicitly lists three constraints, and none of them is evaluated in the reasoning. The reasoning proceeds as if the only criterion is "best general-purpose provider." While the evidence (market share) is also not relevant to the actual constraints, the primary gap is that the constraints were ignored from the start. Note: If the reasoning had addressed the three constraints but then added "also, AWS has the largest market share, so it's best" as a tiebreaker using irrelevant evidence, that would be ECM.

### Tiebreaker Rule
If the question contains an explicit requirement/condition/limit, and the reasoning never engages with it → `constraint_neglect`. If the reasoning engages with constraints but uses bad evidence to evaluate them → `evidence_conclusion_mismatch`.
