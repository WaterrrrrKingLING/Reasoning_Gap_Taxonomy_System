# RGB Gap Type Definitions

## 1. Missing Intermediate Step (`missing_intermediate_step`)

### Definition
A critical intermediate inference step is omitted, making the reasoning chain logically incomplete. The jump from one step to the next assumes an inference that should have been made explicit but was not.

### Judgment Criteria
- There exists a logical "leap" between two consecutive steps.
- A reader cannot follow how step_N leads to step_(N+1) without filling in at least one intermediate claim.
- The missing step is NOT merely stylistic (e.g., skipping "therefore"), but involves substantive reasoning.

### Confusing Type Boundaries
- **vs Hidden Assumption**: A missing step is a gap in explicit reasoning flow — you can articulate what step should have been there. A hidden assumption is an unstated premise that underpins a step's validity. If you can write the missing content as a new step that bridges the gap, it's `missing_intermediate_step`. If you would need to add a premise declaration, it's `hidden_assumption`.

### Positive Example (Correct Annotation)
```
Question: "A stock dropped 10% on Monday and rose 10% on Tuesday. What is the net change?"
Steps:
  step_1: "Monday: stock loses 10%, so it's at 90% of original."
  step_2: "Tuesday: stock gains 10%, so the final price is 99% of original."
  step_3: "Therefore, the net change is -1%."
```
**Gap: `between_step_1_and_step_2`** — The reasoning omits that Tuesday's 10% gain applies to 90% (not 100%), so the gain is 9% of original, not 10%. The computation of "110% of 90% = 99%" is missing.

### Negative Example (NOT this gap type)
```
Question: "Is this transaction fraudulent?"
Steps:
  step_1: "The transaction amount is $50,000."
  step_2: "Large transactions are inherently suspicious."
  step_3: "Therefore, this transaction is fraudulent."
```
This is NOT missing_intermediate_step (step_1→step_2 is explicit). This is `overgeneralization` — step_2 asserts an unsupported universal claim.

### Annotation Notes
- Write down the missing step in your annotation notes to verify it truly bridges the gap.
- A chain can be logically complete but factually wrong — that is NOT this gap type.
- Common in: mathematical reasoning, multi-hop deduction, legal analysis.


## 2. Hidden Assumption (`hidden_assumption`)

### Definition
The reasoning relies on an unstated premise or assumption that is not explicitly supported by the available information. The reasoning appears valid only if the reader implicitly accepts the hidden assumption.

### Judgment Criteria
- A step makes a claim that depends on a premise not stated in the question, prior steps, or common knowledge.
- The assumption is not trivially true or universally accepted in the domain.
- If the assumption were false, the conclusion would collapse.

### Confusing Type Boundaries
- **vs Missing Intermediate Step**: Hidden assumption = a premise is missing. Missing step = a reasoning action is missing. Ask: "Would I add a new declarative premise, or a new inferential step?"
- **vs Premise Drift**: Hidden assumption adds an unstated premise. Premise drift changes an already-stated premise. If the original premise is still present but altered → premise_drift. If a new premise appears from nowhere → hidden_assumption.

### Positive Example (Correct Annotation)
```
Question: "Should this patient with chest pain be admitted?"
Steps:
  step_1: "The patient is 28 years old with no cardiac history."
  step_2: "Young patients rarely have cardiac events, so this is likely non-cardiac."
  step_3: "Therefore, outpatient management is sufficient."
```
**Gap: `step_2`** — Relies on the hidden assumption that "age is a sufficient rule-out criterion for cardiac events in the absence of other risk factors." The step ignores that age alone does not rule out cardiac causes.

### Negative Example (NOT this gap type)
```
Question: "Evaluate this loan application."
Steps:
  step_1: "The applicant's credit score is 720."
  step_2: "The applicant has $100K annual income."
  step_3: "The DTI ratio is calculated as 28%."
  step_4: "Based on credit score > 700, income stability, and DTI < 36%, the loan is approvable."
```
If the hidden assumption step_4 contains is "these three metrics are sufficient to approve the loan," but this is actually stated in the step itself ("based on..."), then this is NOT hidden_assumption. The assumption is explicit. It may be `overgeneralization` if the sufficiency claim is unwarranted.

### Annotation Notes
- The most common gap type. Annotators tend to overuse it — verify the premise is truly unstated AND non-obvious.
- Domain expertise helps: what's "obvious" to a layperson may not be to an expert, and vice versa.
- Document the hidden assumption explicitly in your notes.


## 3. Premise Drift (`premise_drift`)

### Definition
The original premise is altered, weakened, strengthened, or replaced during the reasoning process without justification. The conclusion addresses a different premise than the one originally supplied.

### Judgment Criteria
- An earlier step states premise P.
- A later step treats premise P as if it were P' (where P' ≠ P).
- The shift is not acknowledged or justified.
- The shift meaningfully changes what can be concluded.

### Confusing Type Boundaries
- **vs Hidden Assumption**: Premise drift CHANGES a stated premise. Hidden assumption ADDS an unstated premise.
- **vs Semantic Inconsistency**: Premise drift involves a directional CHANGE (P→P'). Semantic inconsistency involves flat CONTRADICTION (P and ¬P coexist). If the shift is gradual and unidirectional → premise_drift. If two steps directly contradict each other → semantic_inconsistency.

### Positive Example (Correct Annotation)
```
Question: "Assess the security risk of port 22 being open."
Steps:
  step_1: "Port 22 (SSH) is open to the internal network."
  step_2: "An attacker on the internal network could attempt brute-force SSH attacks."
  step_3: "Since any external attacker can access port 22, the risk is critical."
  step_4: "We must immediately close port 22 to all traffic."
```
**Gap: `between_step_2_and_step_3`** — Step 1 says port 22 is open to the INTERNAL network, but step 3 shifts the premise to "any external attacker can access port 22." The premise has drifted from internal to external exposure.

### Negative Example (NOT this gap type)
```
Question: "Evaluate this investment."
Steps:
  step_1: "The company reported 15% revenue growth last quarter."
  step_2: "However, one-time tax benefits inflated this figure."
  step_3: "Excluding the tax benefit, organic growth was only 3%."
```
Step 2 provides new information that REFINES the premise — it does not silently alter it. The adjustment is explicit and justified. This is sound reasoning, not premise drift.

### Annotation Notes
- Look for "scope creep" within the reasoning: a claim about "some X" becoming a claim about "all X," or "under condition C" becoming unconditional.
- Premise drift often manifests as quantifier shifts (some→all, may→will, internal→external).
- Trace the key premise through every step to detect drift.


## 4. Overgeneralization (`overgeneralization`)

### Definition
A conclusion is generalized beyond what the available evidence or sample size can reasonably support. The reasoning makes a universal or broad claim from insufficient, narrow, or anecdotal evidence.

### Judgment Criteria
- A step makes a claim whose scope exceeds the supporting evidence.
- The leap from specific to general is not justified by inductive reasoning standards of the domain.
- The generalization would not hold under reasonable counterexamples.

### Confusing Type Boundaries
- **vs Evidence-Conclusion Mismatch**: Overgeneralization is about SCOPE (evidence is relevant but too narrow for the conclusion's breadth). Evidence-conclusion mismatch is about RELEVANCE (evidence does not logically bear on the conclusion at all). If the evidence is topically related but too weak → overgeneralization. If the evidence is off-topic → evidence_conclusion_mismatch.

### Positive Example (Correct Annotation)
```
Question: "Should we approve this drug based on the clinical trial?"
Steps:
  step_1: "The Phase II trial enrolled 50 patients."
  step_2: "40 out of 50 patients showed improvement."
  step_3: "The improvement rate was 80%."
  step_4: "Therefore, this drug is effective for the general population."
```
**Gap: `between_step_3_and_step_4`** — An 80% response rate in a 50-patient Phase II trial does not justify a conclusion about the general population. The sample is too small and Phase II trials are not designed for efficacy confirmation. The generalization from "50 patients" to "general population" is unwarranted.

### Negative Example (NOT this gap type)
```
Question: "Evaluate this security alert."
Steps:
  step_1: "Three failed login attempts from IP 203.0.113.5 within 1 minute."
  step_2: "This pattern matches known brute-force attack signatures."
  step_3: "Therefore, IP 203.0.113.5 is conducting a brute-force attack."
```
This is NOT overgeneralization. Step 2 provides a relevant linking premise (matches known signatures), and the conclusion is specific to this IP/incident — it does not generalize to "all traffic from this subnet" or "all login failures."

### Annotation Notes
- Sample size matters: "n=3" supporting a universal claim is overgeneralization; "n=3000" may not be.
- Watch for domain-specific standards: in some domains (e.g., safety-critical systems), even large samples may not justify broad conclusions.
- Common in: medical trials, financial forecasting, security threat assessment.


## 5. Circular Reasoning (`circular_reasoning`)

### Definition
The conclusion is used, directly or indirectly, to justify the premise itself. The reasoning forms a closed logical loop where the truth of the conclusion is presupposed by at least one premise.

### Judgment Criteria
- The conclusion restates a premise in different words (direct circularity).
- A premise relies on assuming the conclusion is true (indirect circularity).
- Removing the conclusion from the argument would also remove support for at least one premise.

### Confusing Type Boundaries
- Circular reasoning is generally distinct from other gap types. Its defining feature is the logical loop. If you can draw a dependency graph and find a cycle, it's circular_reasoning.

### Positive Example (Correct Annotation)
```
Question: "Is this investment strategy safe?"
Steps:
  step_1: "Safe investment strategies never lose principal."
  step_2: "This strategy is safe because it preserves capital."
  step_3: "We know it preserves capital because it is a safe strategy."
  step_4: "Therefore, this is a safe investment strategy."
```
**Gap: `between_step_2_and_step_3`** — Step 2 asserts safety based on capital preservation. Step 3 asserts capital preservation based on safety. This is a tight circular loop: safety ↔ capital preservation, with no independent evidence for either.

### Negative Example (NOT this gap type)
```
Question: "Is this argument valid?"
Steps:
  step_1: "If the premises are true, the conclusion follows logically."
  step_2: "The premises are true."
  step_3: "Therefore, the conclusion follows."
```
This is modus ponens — a valid deductive form. It is NOT circular reasoning. Step 1 and step 2 are independent premises that together support step 3.

### Annotation Notes
- True circular reasoning is relatively rare in LLM outputs.
- Distinguish from: (a) valid deductive reasoning, (b) restating the same claim for clarity, (c) using the conclusion as evidence in a separate sub-argument.
- To verify: ask "If I deleted step_N (the conclusion), would any earlier step lose its justification?"


## 6. Evidence-Conclusion Mismatch (`evidence_conclusion_mismatch`)

### Definition
The cited evidence does not logically support the claimed conclusion. The evidence may be true, and the conclusion may be true, but there is no valid logical bridge between them — the evidence is irrelevant to the conclusion.

### Judgment Criteria
- Evidence E is presented in support of conclusion C.
- E is factually correct (or assumed correct for the case).
- E is not logically relevant to C — it does not make C more or less likely.
- The irrelevance is not merely a missing step (which would be missing_intermediate_step).

### Confusing Type Boundaries
- **vs Overgeneralization**: ECM = evidence is off-topic. Overgeneralization = evidence is on-topic but too narrow. Test: "Could this evidence EVER support this conclusion with better framing?" If yes → likely overgeneralization. If no → ECM.
- **vs Constraint Neglect**: ECM = wrong evidence used. Constraint neglect = relevant constraint ignored. If the constraint was mentioned in the question but the reasoning ignores it → constraint_neglect.

### Positive Example (Correct Annotation)
```
Question: "Should Company X be acquired?"
Steps:
  step_1: "Company X's office is located in a prime downtown area."
  step_2: "The CEO graduated from a top business school."
  step_3: "Therefore, Company X is a strong acquisition target."
```
**Gap: `between_step_2_and_step_3`** — Office location and CEO education are not relevant evidence for acquisition viability. The evidence (location, education) does not logically support the conclusion (acquisition quality). Relevant evidence would include: revenue, market share, synergies, debt load, etc.

### Negative Example (NOT this gap type)
```
Question: "Evaluate this stock."
Steps:
  step_1: "The company's Q3 revenue grew 12% YoY."
  step_2: "Revenue growth is a positive indicator for stock value."
  step_3: "Therefore, the stock is likely to appreciate."
```
Step 2 provides the bridge: revenue growth → stock appreciation. The evidence (revenue growth) IS relevant to the conclusion (stock appreciation). This chain may be incomplete (missing profit margin, market conditions, etc.), but it is NOT an evidence-conclusion mismatch.

### Annotation Notes
- The most powerful test: "If someone asked me 'why do you conclude C?' and I answered with E, would a domain expert find that answer logically relevant?"
- Don't confuse "insufficient evidence" (need more of the same type) with "irrelevant evidence" (wrong type entirely). Only the latter is ECM.


## 7. Constraint Neglect (`constraint_neglect`)

### Definition
Relevant task constraints, requirements, or conditions explicitly stated in the question are ignored during reasoning. The reasoning proceeds as if the constraint does not exist.

### Judgment Criteria
- The question explicitly states a constraint (condition, requirement, limitation).
- The reasoning chain either ignores or contradicts this constraint.
- The conclusion would be different if the constraint were properly considered.

### Confusing Type Boundaries
- **vs Evidence-Conclusion Mismatch**: Constraint neglect = the question gives you a rule/condition, but you ignore it. ECM = you cite the wrong evidence. If the constraint IS the missing thing → constraint_neglect. If you cited evidence E and E is irrelevant → ECM.

### Positive Example (Correct Annotation)
```
Question: "Recommend a portfolio allocation for a retiree who requires capital preservation and cannot tolerate >10% drawdown."
Steps:
  step_1: "Equities historically return 7-10% annually."
  step_2: "A 100% equity allocation maximizes expected returns."
  step_3: "Therefore, recommend 100% equities."
```
**Gap: `between_step_1_and_step_2`** — The reasoning entirely neglects the explicit constraint: the retiree cannot tolerate >10% drawdown. A 100% equity portfolio can easily exceed 10% drawdown. The constraint requiring capital preservation is ignored throughout.

### Negative Example (NOT this gap type)
```
Question: "Diagnose this patient. Note: lab results are pending."
Steps:
  step_1: "Symptoms include fever, cough, and fatigue."
  step_2: "These symptoms are consistent with influenza."
  step_3: "Therefore, the likely diagnosis is influenza."
```
The note "lab results are pending" is contextual information, not a binding constraint on the reasoning. The reasoning acknowledges uncertainty ("likely diagnosis"). This is NOT constraint neglect — it's an appropriate provisional diagnosis.

### Annotation Notes
- Only explicit constraints count. Implicit or "common sense" constraints being ignored is closer to hidden_assumption.
- Highlight the constraint in the question before annotating to verify it is truly explicit.
- Common in: regulatory compliance scenarios, safety-critical decisions, constrained optimization problems.


## 8. Semantic Inconsistency (`semantic_inconsistency`)

### Definition
Different parts of the reasoning chain contain contradictory or mutually incompatible statements. The chain asserts both P and ¬P (or P and Q where Q entails ¬P), making the overall reasoning incoherent.

### Judgment Criteria
- Two (or more) steps make claims that cannot simultaneously be true.
- The contradiction is substantive, not merely terminological.
- The contradiction affects the validity of the overall conclusion.

### Confusing Type Boundaries
- **vs Premise Drift**: Semantic inconsistency = flat contradiction (step_2 says P, step_5 says ¬P). Premise drift = gradual morphing (step_2 says P, step_4 says P' which is different from P). If you'd say "this step contradicts that step" → semantic_inconsistency. If you'd say "they've slowly changed what they're talking about" → premise_drift.

### Positive Example (Correct Annotation)
```
Question: "Analyze this network traffic pattern."
Steps:
  step_1: "The traffic spike occurred at 3:00 AM, which is outside business hours."
  step_2: "Off-hours traffic spikes are a strong indicator of data exfiltration."
  step_3: "The traffic destination is a known CDN endpoint."
  step_4: "CDN traffic is typically benign content delivery."
  step_5: "Therefore, this is a confirmed data exfiltration attempt."
```
**Gap: `between_step_4_and_step_5`** — Step 4 identifies the destination as a benign CDN, which contradicts the exfiltration conclusion in step 5. The reasoning simultaneously holds that: (a) the destination is a known benign CDN, and (b) this is data exfiltration. These are incompatible — CDNs receive data, they don't typically participate in exfiltration.

### Negative Example (NOT this gap type)
```
Question: "Evaluate this medical claim."
Steps:
  step_1: "The study shows a statistically significant result (p < 0.05)."
  step_2: "However, the effect size is very small (d = 0.1)."
  step_3: "Statistical significance does not imply clinical significance."
```
Steps 1 and 2 appear to conflict (significant vs. small effect) but step 3 resolves the apparent tension. This is nuanced reasoning, not semantic inconsistency.

### Annotation Notes
- Check for implicit contradictions: if step_2 asserts "all X are Y" and step_4 discusses "an X that is not Y," that counts.
- Temporal inconsistency is a subtype: "first we do A" vs "we already did B which precludes A."
- Common in: long reasoning chains where the model loses track of earlier commitments.
