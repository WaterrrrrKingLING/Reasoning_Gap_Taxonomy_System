"""LLM-as-Judge: second-pass review of NLI-detected gaps.

Sends each case's detected gaps (with full reasoning chain context) to an LLM.
The LLM confirms or rejects each candidate, reducing false positives from NLI.

Supports: Anthropic (Claude) and OpenAI (GPT-4) backends.
"""

import json
import os
from typing import List, Dict


JUDGE_PROMPT = """You are reviewing a reasoning chain for structural logical gaps (推理链缺口). An NLI model has flagged several potential gaps. Your job is to carefully distinguish real gaps from false alarms.

NLI models tend to over-fire on reasoning chains — steps are naturally related by topic, so many flagged pairs are normal step-to-step transitions, not real gaps. Judge each one individually.

## Gap Type Definitions

- **missing_intermediate_step (步骤跳跃)**: A critical intermediate inference is omitted between two consecutive steps. The reader cannot follow how step_N leads to step_N+1 without filling in at least one reasoning action (calculation, comparison, rule application, hypothesis elimination).

- **evidence_conclusion_mismatch (证据错配)**: The cited evidence does not logically support the conclusion. The evidence and conclusion are about DIFFERENT TOPICS — e.g., using "CEO is famous" to argue "company is a good investment." The evidence cannot make the conclusion more or less likely no matter how you frame it.

- **semantic_inconsistency (语义冲突)**: Two steps make mutually incompatible claims that CANNOT both be true. Not just "different emphasis" — they must logically contradict each other.

## What is NOT a Gap

1. **Normal topic elaboration**: step_2 adds detail or context to step_1's claim. This is good reasoning.
2. **Relevant but insufficient evidence**: step_1 gives financial data, step_4 concludes about investment. Financial data IS the right type of evidence for investment — this is NOT evidence_conclusion_mismatch (it might be overgeneralization, but that's a different category).
3. **Compressed but followable**: A knowledgeable reader can trace the logic without adding a full intermediate step.
4. **Same point, different words**: Rephrasing or emphasizing a different aspect of the same claim is NOT semantic_inconsistency.

## Input

**Question**: {question}

**Full Reasoning Chain**:
{reasoning_chain}

**NLI-Detected Gaps** (each needs your review):
{detected_gaps}

## Instructions

Review each flagged pair carefully. Confirm real gaps, reject false alarms. Output a JSON array:

```json
[
  {{
    "gap_index": 0,
    "gap_type": "missing_intermediate_step",
    "gap_position": "between_step_1_and_step_2",
    "confirmed": true,
    "corrected_gap_type": null,
    "explanation": "Step 1 states a qualitative judgment, step 2 jumps to a quantitative 3% without showing the duration calculation. A reasoning action is missing."
  }},
  {{
    "gap_index": 1,
    "gap_type": "evidence_conclusion_mismatch",
    "gap_position": "between_step_1_and_step_4",
    "confirmed": false,
    "corrected_gap_type": null,
    "explanation": "Step 1 provides financial data relevant to the investment conclusion — wrong type claim by NLI, evidence type is actually appropriate."
  }},
  ...
]
```

- `confirmed`: true if a real gap, false if NLI over-fired.
- `corrected_gap_type`: if the gap is real but the type label is wrong, provide the correct type. Otherwise null.
- `explanation`: one sentence stating WHY it is or isn't a gap — reference the specific content of the steps.
- Maintain `gap_index` order.

Output ONLY the JSON array."""


class LLMJudge:
    """Review NLI-detected gaps using an LLM for confirmation/rejection."""

    def __init__(self, backend: str = "anthropic", model: str = None, api_key: str = None, base_url: str = None):
        self.backend = backend
        if backend == "anthropic":
            self.model = model or "claude-sonnet-4-6"
            self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        elif backend == "openai":
            self.model = model or "gpt-4o"
            self.api_key = api_key or os.environ.get("OPENAI_API_KEY")
            self.base_url = base_url or os.environ.get("OPENAI_BASE_URL")
        else:
            raise ValueError(f"Unknown backend: {backend}")

        if not self.api_key:
            raise ValueError(
                f"No API key found for {backend}. Set {backend.upper()}_API_KEY environment variable."
            )

    def review_case(self, case: Dict) -> Dict:
        """Review all NLI-detected gaps in a single case.

        Args:
            case: case dict with question, reasoning_chain, detected_gaps.

        Returns:
            case dict with detected_gaps updated (confirmed only, with llm_review field).
        """
        detected = case.get("detected_gaps", [])
        if not detected:
            return case

        # Build the prompt
        chain_text = "\n".join(
            f"  {s['step_id']}: {s['content']}"
            for s in case["reasoning_chain"]
        )

        gaps_text = "\n".join(
            f"  [{i}] type={g['gap_type']}, position={g['gap_position']}, confidence={g['confidence']:.4f}"
            for i, g in enumerate(detected)
        )

        prompt = JUDGE_PROMPT.format(
            question=case["question"],
            reasoning_chain=chain_text,
            detected_gaps=gaps_text,
        )

        # Call LLM
        response_text = self._call_llm(prompt)

        # Parse response
        reviews = self._parse_response(response_text, len(detected))

        # Apply reviews: keep only confirmed gaps
        confirmed = []
        for i, gap in enumerate(detected):
            review = reviews[i] if i < len(reviews) else {"confirmed": True}
            if review.get("confirmed", True):
                gap["llm_review"] = review
                # Apply type correction if any
                corrected = review.get("corrected_gap_type")
                if corrected:
                    gap["gap_type"] = corrected
                    gap["nli_original_type"] = detected[i]["gap_type"]
                confirmed.append(gap)

        case["detected_gaps"] = confirmed
        case["nli_gap_count"] = len(detected)
        case["llm_confirmed_count"] = len(confirmed)
        return case

    def _call_llm(self, prompt: str) -> str:
        if self.backend == "anthropic":
            return self._call_anthropic(prompt)
        else:
            return self._call_openai(prompt)

    def _call_anthropic(self, prompt: str) -> str:
        import anthropic

        client = anthropic.Anthropic(api_key=self.api_key)
        message = client.messages.create(
            model=self.model,
            max_tokens=2048,
            messages=[{"role": "user", "content": prompt}],
        )
        return message.content[0].text

    def _call_openai(self, prompt: str) -> str:
        import time
        from openai import OpenAI

        client = OpenAI(api_key=self.api_key, base_url=self.base_url)
        for attempt in range(5):
            try:
                response = client.chat.completions.create(
                    model=self.model,
                    max_tokens=2048,
                    messages=[{"role": "user", "content": prompt}],
                )
                return response.choices[0].message.content
            except Exception as e:
                if attempt == 4:
                    raise
                wait = 2 ** attempt
                print(f"  LLM call failed ({e}), retrying in {wait}s... (attempt {attempt + 1}/5)")
                time.sleep(wait)

    def _parse_response(self, text: str, expected_count: int) -> List[Dict]:
        """Extract JSON array from LLM response."""
        # Strip markdown code fences if present
        text = text.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            if text.endswith("```"):
                text = text[:-3]
            text = text.strip()
            if text.startswith("json"):
                text = text[4:].strip()

        try:
            reviews = json.loads(text)
            if isinstance(reviews, list):
                return reviews
        except json.JSONDecodeError:
            pass

        # Fallback: try to find JSON array in response
        import re
        match = re.search(r"\[[\s\S]*\]", text)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass

        # Final fallback: confirm all gaps
        print(f"  Warning: could not parse LLM response, keeping all gaps. Response: {text[:200]}...")
        return [{"confirmed": True} for _ in range(expected_count)]
