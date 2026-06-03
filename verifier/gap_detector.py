"""Map NLI results to gap type decisions, with rule-based filtering.

Rules (applied in order):
  1. NEUTRAL on adjacent pair             → missing_intermediate_step (threshold 0.7)
  2. NEUTRAL on evidence pair             → evidence_conclusion_mismatch (threshold 0.85)
  3. CONTRADICTION on cross pair          → semantic_inconsistency (threshold 0.75)
  4. Dedup: same position, different types → keep highest confidence
  5. Adjacent suppression: if step_N→step_N+1 is step_jump,
     suppress step_N→conclusion as ECM (same root cause)
  6. Burst cap: max 2 gaps per check_type per case
"""

from typing import List, Dict


# Stricter thresholds per check type (ECM over-fires more than others)
THRESHOLDS = {
    "missing_intermediate_step": 0.7,
    "evidence_conclusion_mismatch": 0.85,
    "semantic_inconsistency": 0.75,
}


def detect(pairs: List[Dict], threshold: float = 0.7) -> List[Dict]:
    """Convert NLI-labelled pairs into detected gap records, then apply rules.

    Args:
        pairs: list of pair dicts with nli_label and nli_score.
        threshold: base confidence threshold (overridden by per-type thresholds).

    Returns:
        list of detected gap dicts, each with gap_type, position, confidence.
    """
    raw = _extract_raw(pairs)
    filtered = _apply_rules(raw)
    return filtered


def _extract_raw(pairs: List[Dict]) -> List[Dict]:
    """NLI labels → raw gap candidates (before filtering)."""
    gaps = []

    for p in pairs:
        label = p.get("nli_label", "")
        score = p.get("nli_score", 0.0)
        check = p["check_type"]
        t = THRESHOLDS.get(check, 0.7)

        if check == "missing_intermediate_step":
            if label == "NEUTRAL" and score >= t:
                gaps.append({
                    "gap_type": "missing_intermediate_step",
                    "gap_position": p["position"],
                    "confidence": round(score, 4),
                    "check_type": check,
                })

        elif check == "evidence_conclusion_mismatch":
            if label == "NEUTRAL" and score >= t:
                gaps.append({
                    "gap_type": "evidence_conclusion_mismatch",
                    "gap_position": p["position"],
                    "confidence": round(score, 4),
                    "check_type": check,
                })

        elif check == "semantic_inconsistency":
            if label == "CONTRADICTION" and score >= t:
                gaps.append({
                    "gap_type": "semantic_inconsistency",
                    "gap_position": p["position"],
                    "confidence": round(score, 4),
                    "check_type": check,
                })

    return gaps


def _apply_rules(gaps: List[Dict]) -> List[Dict]:
    """Apply rule-based filters to reduce false positives."""

    # Rule 1: Dedup same position — keep highest confidence
    seen_positions = {}
    deduped = []
    for g in gaps:
        pos = g["gap_position"]
        if pos in seen_positions:
            existing = seen_positions[pos]
            if g["confidence"] > existing["confidence"]:
                # Replace with higher-confidence gap
                deduped = [d for d in deduped if d["gap_position"] != pos]
                deduped.append(g)
                seen_positions[pos] = g
        else:
            deduped.append(g)
            seen_positions[pos] = g

    # Rule 2: Adjacent suppression — if step_i→step_i+1 is step_jump,
    # suppress step_i→conclusion as ECM (same root cause)
    step_jump_positions = {
        g["gap_position"] for g in deduped
        if g["gap_type"] == "missing_intermediate_step"
    }

    # Build mapping: "between_step_X_and_step_Y" where Y=final → extract X
    # For a chain of N steps, final = N. ECM positions are "between_step_X_and_step_N"
    # If step_X→step_X+1 is also a step_jump, suppress the ECM to final.
    def _extract_from_step(pos: str):
        """Extract the 'from' step number from a position string."""
        # "between_step_2_and_step_5" → 2
        try:
            return int(pos.replace("between_step_", "").split("_and_step_")[0])
        except (ValueError, IndexError):
            return None

    def _extract_adjacent_steps(pos: str):
        """Extract (from, to) from a position string."""
        try:
            parts = pos.replace("between_step_", "").split("_and_step_")
            return int(parts[0]), int(parts[1])
        except (ValueError, IndexError):
            return None, None

    filtered = []
    for g in deduped:
        if g["gap_type"] == "evidence_conclusion_mismatch":
            from_step, to_step = _extract_adjacent_steps(g["gap_position"])
            if from_step is not None and to_step is not None:
                # Check if the adjacent pair (from_step → from_step+1) has step_jump
                adjacent_pos = f"between_step_{from_step}_and_step_{from_step + 1}"
                if adjacent_pos in step_jump_positions and from_step + 1 < to_step:
                    # Same root cause — suppress this ECM
                    continue
        filtered.append(g)

    # Rule 3: Burst cap — max 2 per check_type
    from collections import Counter
    type_counts = Counter()
    capped = []
    for g in filtered:
        if type_counts[g["gap_type"]] < 2:
            capped.append(g)
            type_counts[g["gap_type"]] += 1

    return capped
