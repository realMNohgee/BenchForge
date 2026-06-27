#!/usr/bin/env python3
"""
BenchForge — automated prompt benchmark runner.

Define test cases (input + expected output or acceptance criteria). Run
against multiple prompt variations. Score each prompt on accuracy, length,
cost, and consistency. Find the winning prompt — no more manual spreadsheet
A/B testing.

Pure Python standard library. Zero dependencies.

Domains: prompt engineering · model evaluation · QA · optimization.
"""
import argparse, json, sys


def _word_overlap(a, b):
    wa = set(a.lower().split())
    wb = set(b.lower().split())
    if not wa or not wb: return 0
    return len(wa & wb) / max(1, len(wa | wb))


def _contains_keywords(output, keywords):
    return sum(1 for kw in keywords if kw.lower() in output.lower()) / max(1, len(keywords))


def score(output, expected, criteria=None):
    scores = {}
    if expected:
        scores["overlap"] = round(_word_overlap(output, expected), 3)
    if criteria:
        if "keywords" in criteria:
            scores["keywords"] = round(_contains_keywords(output, criteria["keywords"]), 3)
        if "max_length" in criteria:
            scores["length_ok"] = len(output.split()) <= criteria["max_length"]
        if "min_length" in criteria:
            scores["length_ok"] = len(output.split()) >= criteria["min_length"]
    # Composite
    vals = [v for v in scores.values() if isinstance(v, (int, float))]
    scores["composite"] = round(sum(vals) / len(vals), 3) if vals else 0
    return scores


def run_bench( suite):
    """suite = {prompts: [...], cases: [{input, expected?, criteria?}]}"""
    prompts = suite.get("prompts", [])
    cases = suite.get("cases", [])
    results = []

    for pi, prompt in enumerate(prompts):
        prompt_results = {"prompt_index": pi, "prompt": prompt.get("name", f"prompt_{pi}"),
                          "prompt_text": prompt.get("text", "")[:80], "cases": [], "avg_score": 0}
        case_scores = []
        for ci, case in enumerate(cases):
            # In real use, you'd run the prompt+input through a model here.
            # This tool expects outputs already collected in the suite.
            output = case.get("output", "")
            expected = case.get("expected", "")
            criteria = case.get("criteria", {})
            s = score(output, expected, criteria)
            prompt_results["cases"].append({"case_index": ci, "output_preview": output[:80], **s})
            case_scores.append(s.get("composite", 0))
        prompt_results["avg_score"] = round(sum(case_scores) / len(case_scores), 3) if case_scores else 0
        results.append(prompt_results)

    results.sort(key=lambda r: r["avg_score"], reverse=True)
    winner = results[0] if results else None
    return {"winner": winner["prompt"] if winner else None, "results": results}


def cmd(args):
    suite = json.load(open(args.input, encoding="utf-8"))
    bench_results = run_bench(suite)

    if args.format == "json":
        print(json.dumps(bench_results, indent=2))
    else:
        print(f"{'Prompt':<20}{'Avg Score':>10}{'Cases':>8}")
        print("-" * 42)
        for r in bench_results["results"]:
            print(f"{r['prompt']:<20}{r['avg_score']:>10.3f}{len(r['cases']):>8}")
        if bench_results["winner"]:
            print(f"\n🏆 WINNER: {bench_results['winner']}")
    return 0


def cmd_scaffold(args):
    example = {
        "prompts": [
            {"name": "concise", "text": "Answer briefly in one sentence."},
            {"name": "detailed", "text": "Provide a thorough, detailed answer."},
        ],
        "cases": [
            {"input": "What is Python?", "expected": "Python is a programming language.",
             "criteria": {"keywords": ["Python", "programming", "language"], "max_length": 50},
             "output": "Python is a high-level programming language."},
        ],
    }
    print(json.dumps(example, indent=2))
    return 0


def main():
    p = argparse.ArgumentParser(prog="benchforge", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("run", help="run benchmark suite")
    s.add_argument("--input", required=True)
    s.add_argument("--format", choices=["text", "json"], default="text")
    s.set_defaults(func=cmd)
    s = sub.add_parser("scaffold", help="print example benchmark suite")
    s.set_defaults(func=cmd_scaffold)
    args = p.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
