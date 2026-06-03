#!/usr/bin/env python3
"""Run the NLI-based gap verifier across all 150 RGB cases.

Usage:
    python scripts/run_verifier.py                              # all domains (NLI only)
    python scripts/run_verifier.py --domain financial           # single domain
    python scripts/run_verifier.py --threshold 0.75             # custom threshold
    python scripts/run_verifier.py --llm-review                 # NLI + LLM-as-judge review
    python scripts/run_verifier.py --llm-review --llm-backend openai --llm-model gpt-4o
"""

import argparse
import json
import os
import sys

# Make verifier importable when run from project root
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from verifier.pair_generator import generate_pairs
from verifier.nli_engine import NLIEngine
from verifier.gap_detector import detect
from verifier.reporter import build_output, summarize, save_results

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
OUTPUT_DIR = os.path.join(DATA_DIR, "verifier_results")

DOMAINS = ["financial", "medical", "security"]


def load_cases(domain: str) -> list:
    path = os.path.join(DATA_DIR, domain, "cases", f"{domain}_050.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def main():
    parser = argparse.ArgumentParser(description="NLI Reasoning Gap Verifier")
    parser.add_argument("--domain", choices=DOMAINS, help="Run on a single domain")
    parser.add_argument("--threshold", type=float, default=0.7, help="NLI confidence threshold (default: 0.7)")
    parser.add_argument("--model", default="roberta-large-mnli", help="NLI model name")
    parser.add_argument("--output", help="Custom output file path")
    parser.add_argument("--device", type=int, default=-1, help="GPU device (-1 = CPU)")
    parser.add_argument("--batch-size", type=int, default=32, help="NLI batch size")

    # LLM-as-judge options
    parser.add_argument("--llm-review", action="store_true", help="Enable LLM-as-judge second-pass review")
    parser.add_argument("--llm-backend", default="anthropic", choices=["anthropic", "openai"])
    parser.add_argument("--llm-model", help="LLM model name (default: claude-sonnet-4-6 / gpt-4o)")
    parser.add_argument("--llm-base-url", help="Custom API base URL (e.g., proxy/mirror)")

    args = parser.parse_args()

    domains = [args.domain] if args.domain else DOMAINS

    # Load all cases
    all_cases = []
    for domain in domains:
        try:
            cases = load_cases(domain)
            all_cases.extend(cases)
            print(f"Loaded {len(cases)} cases from {domain}")
        except FileNotFoundError:
            print(f"Warning: data file not found for {domain}, skipping")

    if not all_cases:
        print("No cases loaded. Aborting.")
        sys.exit(1)

    print(f"Total: {len(all_cases)} cases")

    # ── Stage 1: NLI ──
    print(f"Loading NLI model: {args.model} ...")
    engine = NLIEngine(model_name=args.model, device=args.device)
    print("Model loaded.")

    for i, case in enumerate(all_cases):
        chain = case["reasoning_chain"]
        pairs = generate_pairs(chain)
        pairs = engine.run(pairs, batch_size=args.batch_size)
        gaps = detect(pairs, threshold=args.threshold)
        case["detected_gaps"] = gaps

        if (i + 1) % 50 == 0:
            print(f"  NLI processed {i + 1}/{len(all_cases)} cases")

    # ── Stage 2: LLM-as-Judge (optional) ──
    if args.llm_review:
        from verifier.llm_judge import LLMJudge

        print(f"Loading LLM judge ({args.llm_backend}/{args.llm_model or 'default'}) ...")
        judge = LLMJudge(backend=args.llm_backend, model=args.llm_model, base_url=args.llm_base_url)
        print("Judge ready.")

        for i, case in enumerate(all_cases):
            case = judge.review_case(case)
            if (i + 1) % 10 == 0:
                print(f"  LLM reviewed {i + 1}/{len(all_cases)} cases")

    print("Done.")

    # ── Report ──
    results = build_output(all_cases)
    report = summarize(results, llm_review=args.llm_review)
    print()
    print(report)

    # ── Save ──
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    default_name = "verifier_results_llm.json" if args.llm_review else "verifier_results.json"
    output_path = args.output or os.path.join(OUTPUT_DIR, default_name)
    save_results(results, output_path)
    print(f"\nFull results saved to: {output_path}")


if __name__ == "__main__":
    main()
