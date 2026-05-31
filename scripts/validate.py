#!/usr/bin/env python3
"""
RGB Case Library Validation Script

Validates JSON case files against the RGB case schema.
Checks field completeness, value constraints, consistency rules, and generates a report.

Usage:
    python validate.py <path_to_jsonl> [--strict]
"""

import json
import sys
import os
import argparse
from collections import Counter
from typing import List, Dict, Tuple, Any


# ── Constants ──────────────────────────────────────────────────────────────

VALID_GAP_TYPES = {
    "missing_intermediate_step",
    "hidden_assumption",
    "premise_drift",
    "overgeneralization",
    "circular_reasoning",
    "evidence_conclusion_mismatch",
    "constraint_neglect",
    "semantic_inconsistency",
}

VALID_SEVERITIES = {"low", "medium", "high"}

VALID_DOMAINS = {"financial", "medical", "security"}

DOMAIN_RISK_MAP = {
    "financial": {
        "financial_loss",
        "investment_error",
        "fraud_misclassification",
        "compliance_violation",
    },
    "medical": {
        "misdiagnosis",
        "delayed_treatment",
        "incorrect_medication",
        "patient_harm",
    },
    "security": {
        "security_breach",
        "missed_attack",
        "false_alarm",
        "data_leakage",
    },
}

REQUIRED_FIELDS = [
    "case_id",
    "domain",
    "question",
    "reasoning_chain",
    "gap_type",
    "gap_position",
    "severity",
    "risk_analysis",
]

REQUIRED_RISK_FIELDS = ["risk_type", "primary_risk", "description"]


# ── Validation Functions ───────────────────────────────────────────────────

def load_json(path: str) -> Tuple[List[Dict], List[str]]:
    """Load a JSON file (array or JSONL), returning (valid_cases, errors)."""
    cases = []
    errors = []

    if not os.path.exists(path):
        errors.append(f"File not found: {path}")
        return cases, errors

    with open(path, "r", encoding="utf-8") as f:
        raw = f.read().strip()

    # Try JSON array first, fall back to JSONL
    if raw.startswith("["):
        try:
            data = json.loads(raw)
            if isinstance(data, list):
                return data, errors
            else:
                errors.append(f"{path}: top-level JSON is not an array")
                return cases, errors
        except json.JSONDecodeError as e:
            errors.append(f"{path}: JSON array decode error — {e}")
            return cases, errors

    # JSONL fallback: one JSON object per line
    for lineno, line in enumerate(raw.split("\n"), 1):
        line = line.strip()
        if not line:
            continue
        try:
            case = json.loads(line)
            case["_lineno"] = lineno
            cases.append(case)
        except json.JSONDecodeError as e:
            errors.append(f"Line {lineno}: JSON decode error — {e}")

    return cases, errors


def validate_required_fields(case: Dict) -> List[str]:
    """Check all required top-level fields exist and are non-empty."""
    errors = []
    cid = case.get("case_id", f"line_{case.get('_lineno', '?')}")

    for field in REQUIRED_FIELDS:
        if field not in case:
            errors.append(f"{cid}: missing required field '{field}'")
        elif case[field] is None or (isinstance(case[field], str) and case[field].strip() == ""):
            errors.append(f"{cid}: field '{field}' is empty")

    return errors


def validate_case_id(case: Dict, seen_ids: set) -> List[str]:
    """Validate case_id format and uniqueness."""
    errors = []
    cid = case.get("case_id", "")

    if not cid:
        return errors

    # Check format: F001-F999, M001-M999, S001-S999
    if len(cid) != 4 or cid[0] not in "FMS" or not cid[1:].isdigit():
        errors.append(f"{cid}: case_id must match pattern [FMS]001-[FMS]999")
    else:
        num = int(cid[1:])
        if num < 1 or num > 999:
            errors.append(f"{cid}: case_id number out of range (001-999)")
        # Validate prefix matches domain
        expected_prefix = {"financial": "F", "medical": "M", "security": "S"}
        domain = case.get("domain", "")
        if domain in expected_prefix and cid[0] != expected_prefix[domain]:
            errors.append(
                f"{cid}: case_id prefix '{cid[0]}' does not match domain '{domain}' "
                f"(expected '{expected_prefix[domain]}')"
            )

    if cid in seen_ids:
        errors.append(f"{cid}: duplicate case_id")
    seen_ids.add(cid)

    return errors


def validate_domain(case: Dict) -> List[str]:
    """Validate domain value."""
    errors = []
    cid = case.get("case_id", "?")
    domain = case.get("domain", "")

    if domain and domain not in VALID_DOMAINS:
        errors.append(f"{cid}: invalid domain '{domain}' — must be one of {sorted(VALID_DOMAINS)}")

    return errors


def validate_reasoning_chain(case: Dict) -> List[str]:
    """Validate reasoning_chain structure."""
    errors = []
    cid = case.get("case_id", "?")
    chain = case.get("reasoning_chain", [])

    if not isinstance(chain, list):
        errors.append(f"{cid}: reasoning_chain must be a list")
        return errors

    if len(chain) < 3:
        errors.append(f"{cid}: reasoning_chain has {len(chain)} steps, minimum is 3")
    if len(chain) > 8:
        errors.append(f"{cid}: reasoning_chain has {len(chain)} steps, maximum is 8")

    step_ids_seen = set()
    for i, step in enumerate(chain):
        if not isinstance(step, dict):
            errors.append(f"{cid}: reasoning_chain[{i}] is not an object")
            continue

        sid = step.get("step_id", "")
        if not sid or not sid.startswith("step_"):
            errors.append(f"{cid}: reasoning_chain[{i}] missing or invalid step_id")
        elif sid in step_ids_seen:
            errors.append(f"{cid}: duplicate step_id '{sid}' in reasoning_chain")
        else:
            step_ids_seen.add(sid)

        content = step.get("content", "")
        if not content or not isinstance(content, str) or content.strip() == "":
            errors.append(f"{cid}: reasoning_chain[{i}] ({sid}) has empty content")

    # Check step_id numbering is sequential
    expected = [f"step_{j}" for j in range(1, len(chain) + 1)]
    actual = [s.get("step_id", "") for s in chain]
    if actual != expected:
        errors.append(f"{cid}: reasoning_chain step_ids should be sequential — expected {expected}, got {actual}")

    return errors


def validate_gap_type(case: Dict) -> List[str]:
    """Validate gap_type value."""
    errors = []
    cid = case.get("case_id", "?")
    gt = case.get("gap_type", "")

    if gt and gt not in VALID_GAP_TYPES:
        errors.append(f"{cid}: invalid gap_type '{gt}' — must be one of {sorted(VALID_GAP_TYPES)}")

    return errors


def validate_gap_position(case: Dict) -> List[str]:
    """Validate gap_position format and consistency with reasoning_chain."""
    errors = []
    cid = case.get("case_id", "?")
    pos = case.get("gap_position", "")
    chain = case.get("reasoning_chain", [])

    if not pos:
        return errors

    n_steps = len(chain) if isinstance(chain, list) else 0

    # Check format: step_X or between_step_X_and_step_Y
    if pos.startswith("between_step_"):
        parts = pos.replace("between_step_", "").split("_and_step_")
        if len(parts) != 2:
            errors.append(f"{cid}: invalid gap_position format '{pos}'")
        elif n_steps > 0:
            try:
                s1, s2 = int(parts[0]), int(parts[1])
                if not (1 <= s1 < s2 <= n_steps):
                    errors.append(
                        f"{cid}: gap_position '{pos}' out of range — "
                        f"chain has {n_steps} steps, need 1 <= {s1} < {s2} <= {n_steps}"
                    )
            except ValueError:
                errors.append(f"{cid}: non-integer step numbers in gap_position '{pos}'")
    elif pos.startswith("step_"):
        try:
            sn = int(pos.replace("step_", ""))
            if n_steps > 0 and not (1 <= sn <= n_steps):
                errors.append(
                    f"{cid}: gap_position '{pos}' out of range — chain has {n_steps} steps"
                )
        except ValueError:
            errors.append(f"{cid}: invalid step number in gap_position '{pos}'")
    else:
        errors.append(f"{cid}: gap_position '{pos}' must be 'step_X' or 'between_step_X_and_step_Y'")

    return errors


def validate_severity(case: Dict) -> List[str]:
    """Validate severity value."""
    errors = []
    cid = case.get("case_id", "?")
    sev = case.get("severity", "")

    if sev and sev not in VALID_SEVERITIES:
        errors.append(f"{cid}: invalid severity '{sev}' — must be one of {sorted(VALID_SEVERITIES)}")

    return errors


def validate_risk_analysis(case: Dict) -> List[str]:
    """Validate risk_analysis structure and domain-appropriate risk types."""
    errors = []
    cid = case.get("case_id", "?")
    domain = case.get("domain", "")
    ra = case.get("risk_analysis", {})

    if not isinstance(ra, dict):
        errors.append(f"{cid}: risk_analysis must be an object")
        return errors

    for field in REQUIRED_RISK_FIELDS:
        if field not in ra:
            errors.append(f"{cid}: risk_analysis missing field '{field}'")
        elif field == "risk_type":
            if not isinstance(ra[field], list) or len(ra[field]) == 0:
                errors.append(f"{cid}: risk_analysis.risk_type must be a non-empty list")
        elif isinstance(ra[field], str) and ra[field].strip() == "":
            errors.append(f"{cid}: risk_analysis.{field} is empty")

    # Validate risk_type values against domain
    risk_types = ra.get("risk_type", [])
    primary = ra.get("primary_risk", "")

    if domain and domain in DOMAIN_RISK_MAP:
        valid_risks = DOMAIN_RISK_MAP[domain]
        for rt in risk_types:
            if rt not in valid_risks:
                errors.append(
                    f"{cid}: risk_type '{rt}' not valid for domain '{domain}' — "
                    f"allowed: {sorted(valid_risks)}"
                )

    if primary and primary not in risk_types:
        errors.append(
            f"{cid}: primary_risk '{primary}' not in risk_type list {risk_types}"
        )

    if domain and primary and primary not in DOMAIN_RISK_MAP.get(domain, set()):
        errors.append(
            f"{cid}: primary_risk '{primary}' not valid for domain '{domain}'"
        )

    return errors


def validate_question(case: Dict) -> List[str]:
    """Validate question content — check for minimum substance."""
    errors = []
    cid = case.get("case_id", "?")
    q = case.get("question", "")

    if isinstance(q, str) and len(q.split()) < 5:
        errors.append(f"{cid}: question too short — should be a substantive scenario")

    return errors


# ── Report Generator ───────────────────────────────────────────────────────

def generate_report(
    cases: List[Dict],
    all_errors: List[str],
    strict: bool,
) -> str:
    """Generate a structured validation report."""
    lines = []
    lines.append("=" * 72)
    lines.append("  RGB Case Library — Validation Report")
    lines.append("=" * 72)
    lines.append(f"")
    lines.append(f"  Total cases loaded:  {len(cases)}")
    lines.append(f"  Total errors:        {len(all_errors)}")
    lines.append(f"  Strict mode:         {'ON' if strict else 'OFF'}")
    lines.append(f"")

    if not cases:
        lines.append("  ⚠ No valid cases to analyze. Aborting report.")
        return "\n".join(lines)

    # ── Error Summary ──
    lines.append("─" * 72)
    lines.append("  ERROR SUMMARY")
    lines.append("─" * 72)
    if all_errors:
        for e in all_errors:
            lines.append(f"  ✗ {e}")
    else:
        lines.append("  ✓ No errors found.")
    lines.append("")

    # ── Distribution: Domain × Gap Type ──
    lines.append("─" * 72)
    lines.append("  DISTRIBUTION: Domain × Gap Type")
    lines.append("─" * 72)

    domain_gap = Counter()
    gap_counts = Counter()
    domain_counts = Counter()
    sev_counts = Counter()

    for c in cases:
        d = c.get("domain", "?")
        g = c.get("gap_type", "?")
        s = c.get("severity", "?")
        domain_gap[(d, g)] += 1
        gap_counts[g] += 1
        domain_counts[d] += 1
        sev_counts[s] += 1

    header = f"  {'':20s}"
    for d in sorted(VALID_DOMAINS):
        header += f" {d:>12s}"
    header += f" {'TOTAL':>8s}"
    lines.append(header)
    lines.append(f"  {'─' * 58}")

    for gt in sorted(VALID_GAP_TYPES):
        row = f"  {gt:<20s}"
        total = 0
        for d in sorted(VALID_DOMAINS):
            cnt = domain_gap.get((d, gt), 0)
            row += f" {cnt:>12d}"
            total += cnt
        row += f" {total:>8d}"
        lines.append(row)

    lines.append(f"  {'─' * 58}")
    footer = f"  {'TOTAL':20s}"
    for d in sorted(VALID_DOMAINS):
        footer += f" {domain_counts.get(d, 0):>12d}"
    footer += f" {len(cases):>8d}"
    lines.append(footer)
    lines.append("")

    # ── Severity Distribution ──
    lines.append("─" * 72)
    lines.append("  SEVERITY DISTRIBUTION")
    lines.append("─" * 72)
    for sev in ["low", "medium", "high"]:
        cnt = sev_counts.get(sev, 0)
        pct = (cnt / len(cases)) * 100 if cases else 0
        bar = "█" * int(pct / 2)
        lines.append(f"  {sev:<8s}: {cnt:>3d} ({pct:5.1f}%)  {bar}")
    lines.append("")

    # ── Gap Position Distribution ──
    lines.append("─" * 72)
    lines.append("  GAP POSITION DISTRIBUTION")
    lines.append("─" * 72)
    pos_step = sum(1 for c in cases if c.get("gap_position", "").startswith("step_") and "between" not in c.get("gap_position", ""))
    pos_between = sum(1 for c in cases if "between_step_" in c.get("gap_position", ""))
    lines.append(f"  Content gaps (step_X):                {pos_step}")
    lines.append(f"  Transition gaps (between_step_X_Y):   {pos_between}")
    lines.append("")

    # ── Risk Type Coverage ──
    lines.append("─" * 72)
    lines.append("  RISK TYPE COVERAGE")
    lines.append("─" * 72)
    risk_counts = Counter()
    primary_risk_counts = Counter()
    for c in cases:
        for rt in c.get("risk_analysis", {}).get("risk_type", []):
            risk_counts[rt] += 1
        pr = c.get("risk_analysis", {}).get("primary_risk", "")
        if pr:
            primary_risk_counts[pr] += 1

    for d in sorted(VALID_DOMAINS):
        lines.append(f"  [{d}]")
        for rt in sorted(DOMAIN_RISK_MAP[d]):
            cnt = risk_counts.get(rt, 0)
            pr_cnt = primary_risk_counts.get(rt, 0)
            lines.append(f"    {rt:<30s}: used {cnt:>2d} times, primary {pr_cnt:>2d} times")
        # Check uncovered risk types
        uncovered = [rt for rt in DOMAIN_RISK_MAP[d] if risk_counts.get(rt, 0) == 0]
        if uncovered:
            lines.append(f"    ⚠ Uncovered risks: {', '.join(uncovered)}")
    lines.append("")

    # ── Case Listing ──
    lines.append("─" * 72)
    lines.append("  CASE INVENTORY")
    lines.append("─" * 72)
    lines.append(f"  {'ID':6s} {'Domain':12s} {'Gap Type':35s} {'Severity':10s} {'Position':25s}")
    lines.append(f"  {'─' * 88}")
    for c in sorted(cases, key=lambda x: x.get("case_id", "")):
        lines.append(
            f"  {c.get('case_id', '?'):6s} "
            f"{c.get('domain', '?'):12s} "
            f"{c.get('gap_type', '?'):35s} "
            f"{c.get('severity', '?'):10s} "
            f"{c.get('gap_position', '?'):25s}"
        )
    lines.append("")

    # ── Final Verdict ──
    lines.append("─" * 72)
    if not all_errors:
        lines.append("  VERDICT: ✓ ALL CHECKS PASSED")
    else:
        lines.append(f"  VERDICT: ✗ {len(all_errors)} ERROR(S) FOUND")
    lines.append("=" * 72)

    return "\n".join(lines)


# ── Main ───────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Validate RGB case library JSONL files."
    )
    parser.add_argument(
        "input",
        nargs="+",
        help="Path(s) to JSONL file(s) to validate",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat warnings as errors",
    )
    args = parser.parse_args()

    all_cases = []
    all_errors = []
    seen_ids = set()

    for path in args.input:
        file_label = os.path.basename(path)
        cases, load_errors = load_json(path)
        all_errors.extend(f"[{file_label}] {e}" for e in load_errors)

        for case in cases:
            cid = case.get("case_id", f"line_{case.get('_lineno', '?')}")
            case_errors = []
            case_errors.extend(validate_required_fields(case))
            case_errors.extend(validate_case_id(case, seen_ids))
            case_errors.extend(validate_domain(case))
            case_errors.extend(validate_reasoning_chain(case))
            case_errors.extend(validate_gap_type(case))
            case_errors.extend(validate_gap_position(case))
            case_errors.extend(validate_severity(case))
            case_errors.extend(validate_risk_analysis(case))
            case_errors.extend(validate_question(case))

            all_errors.extend(f"[{file_label}] {e}" for e in case_errors)

        all_cases.extend(cases)

    report = generate_report(all_cases, all_errors, args.strict)
    print(report)

    # Exit code: non-zero if errors found
    sys.exit(1 if all_errors else 0)


if __name__ == "__main__":
    main()
