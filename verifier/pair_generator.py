"""Generate NLI input pairs from a reasoning chain.

Three pair types:
  - adjacent:     (step_i, step_i+1)  → for missing_intermediate_step
  - evidence:     (step_i, conclusion) → for evidence_conclusion_mismatch
  - cross:        (step_i, step_j)     → for semantic_inconsistency (j > i+1)
"""

from typing import List, Dict


def generate_pairs(reasoning_chain: List[Dict]) -> List[Dict]:
    """Convert a reasoning chain into NLI (premise, hypothesis) pairs.

    Args:
        reasoning_chain: list of {"step_id": "step_N", "content": "..."}.

    Returns:
        list of pair dicts with keys: premise, hypothesis, position, check_type.
    """
    steps = [s["content"] for s in reasoning_chain]
    n = len(steps)
    pairs = []

    # Adjacent pairs → missing_intermediate_step
    for i in range(n - 1):
        pairs.append({
            "premise": steps[i],
            "hypothesis": steps[i + 1],
            "position": f"between_step_{i + 1}_and_step_{i + 2}",
            "check_type": "missing_intermediate_step",
        })

    conclusion = steps[-1]

    # Evidence→conclusion pairs → evidence_conclusion_mismatch
    for i in range(n - 1):
        pairs.append({
            "premise": steps[i],
            "hypothesis": conclusion,
            "position": f"between_step_{i + 1}_and_step_{n}",
            "check_type": "evidence_conclusion_mismatch",
        })

    # Cross-step pairs → semantic_inconsistency
    for i in range(n):
        for j in range(i + 2, n):
            pairs.append({
                "premise": steps[i],
                "hypothesis": steps[j],
                "position": f"between_step_{i + 1}_and_step_{j + 1}",
                "check_type": "semantic_inconsistency",
            })

    return pairs
