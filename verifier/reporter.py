"""Format verifier output and compute summary statistics."""

import json
from typing import List, Dict
from collections import Counter


TARGET_GAP_TYPES = {
    "missing_intermediate_step",
    "evidence_conclusion_mismatch",
    "semantic_inconsistency",
}


def build_output(cases: List[Dict]) -> List[Dict]:
    """Attach detected_gaps and evaluation flags to each case."""
    results = []
    for case in cases:
        annotated = case.get("gap_type", "")
        detected = case.get("detected_gaps", [])

        matched = annotated in [g["gap_type"] for g in detected]
        in_scope = annotated in TARGET_GAP_TYPES

        result = {
            **case,
            "evaluation": {
                "annotated_gap_type": annotated,
                "in_nli_scope": in_scope,
                "correctly_detected": matched,
            },
        }
        results.append(result)
    return results


def summarize(results: List[Dict], llm_review: bool = False) -> str:
    """Generate a text summary of verifier performance."""
    lines = []
    title = "NLI + LLM-Judge Report" if llm_review else "NLI Verifier — Baseline Report"
    lines.append("=" * 64)
    lines.append(f"  {title}")
    lines.append("=" * 64)
    lines.append(f"  Total cases:              {len(results)}")

    in_scope = [r for r in results if r["evaluation"]["in_nli_scope"]]
    lines.append(f"  In NLI scope (3 types):   {len(in_scope)}")

    correct = [r for r in in_scope if r["evaluation"]["correctly_detected"]]
    lines.append(f"  Correctly detected:       {len(correct)}")
    if in_scope:
        acc = len(correct) / len(in_scope) * 100
        lines.append(f"  Accuracy (in-scope):      {acc:.1f}%")
    lines.append("")

    # Per gap-type breakdown
    lines.append("-" * 64)
    lines.append("  Per Gap Type (in-scope only)")
    lines.append("-" * 64)
    type_counts = Counter(r["evaluation"]["annotated_gap_type"] for r in in_scope)
    type_correct = Counter(
        r["evaluation"]["annotated_gap_type"] for r in in_scope
        if r["evaluation"]["correctly_detected"]
    )
    for gt in sorted(TARGET_GAP_TYPES):
        total = type_counts.get(gt, 0)
        ok = type_correct.get(gt, 0)
        pct = (ok / total * 100) if total > 0 else 0.0
        lines.append(f"  {gt:<40s} {ok}/{total} ({pct:.1f}%)")
    lines.append("")

    # LLM review stats
    if llm_review:
        lines.append("-" * 64)
        lines.append("  LLM-Judge Filtering Stats")
        lines.append("-" * 64)
        total_nli = sum(r.get("nli_gap_count", 0) for r in results)
        total_llm = sum(r.get("llm_confirmed_count", 0) for r in results)
        reduction = (1 - total_llm / total_nli) * 100 if total_nli > 0 else 0
        lines.append(f"  NLI-detected gaps (total):     {total_nli}")
        lines.append(f"  LLM-confirmed gaps (total):    {total_llm}")
        lines.append(f"  False positives filtered:      {total_nli - total_llm} ({reduction:.1f}%)")
        avg_nli = total_nli / len(results) if results else 0
        avg_llm = total_llm / len(results) if results else 0
        lines.append(f"  Avg gaps/case (NLI):           {avg_nli:.1f}")
        lines.append(f"  Avg gaps/case (LLM):           {avg_llm:.1f}")
        lines.append("")

    # Detection count distribution
    lines.append("-" * 64)
    lines.append("  Detected Gap Count per Case")
    lines.append("-" * 64)
    count_dist = Counter(len(r.get("detected_gaps", [])) for r in results)
    for k in sorted(count_dist):
        lines.append(f"  {k} gap(s): {count_dist[k]} cases")
    lines.append("")
    lines.append("=" * 64)

    return "\n".join(lines)


def save_results(results: List[Dict], path: str):
    """Write full results to a JSON file."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
