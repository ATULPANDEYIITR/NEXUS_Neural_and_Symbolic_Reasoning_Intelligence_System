"""Command-line interface for NEXUS."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys
from typing import Sequence

from .analyzer import analyze_knowledge_base
from .backward import BackwardReasoner
from .engine import ReasoningEngine
from .models import NEXUSError
from .storage import dumps_json, load_knowledge_base


VERSION = "1.1.0"


class Console:
    """Small dependency-free console formatter that respects NO_COLOR."""

    def __init__(self) -> None:
        self.color = sys.stdout.isatty() and "NO_COLOR" not in os.environ

    def paint(self, value: str, code: str) -> str:
        return f"\033[{code}m{value}\033[0m" if self.color else value

    def heading(self, value: str) -> None:
        print(self.paint(value, "1;36"))

    def success(self, value: str) -> None:
        print(self.paint(f"✓ {value}", "32"))

    def fact(self, state: object) -> None:
        item = state.fact  # type: ignore[attr-defined]
        marker = "DERIVED" if state.is_derived else "INPUT"  # type: ignore[attr-defined]
        print(f"  [{marker:<7}] {item.subject} --{item.predicate}--> {item.object}")
        print(f"           score={item.confidence:.3f}  source={item.source}")


def _add_data_argument(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--data", type=Path, default=None, help="Path to a NEXUS knowledge-base JSON file")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="nexus",
        description="Explainable neural-inspired evidence scoring with deterministic symbolic inference.",
    )
    parser.add_argument("--version", action="version", version=f"NEXUS {VERSION}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    demo = subparsers.add_parser("demo", help="Run the included end-to-end reasoning example")
    _add_data_argument(demo)
    demo.add_argument("--json", action="store_true", help="Print machine-readable JSON")

    validate = subparsers.add_parser("validate", help="Validate a knowledge-base JSON file")
    _add_data_argument(validate)

    infer = subparsers.add_parser("infer", help="Run forward chaining and list matching facts")
    _add_data_argument(infer)
    infer.add_argument("--subject")
    infer.add_argument("--predicate")
    infer.add_argument("--object")
    infer.add_argument("--min-confidence", type=float, default=0.0)
    infer.add_argument("--json", action="store_true", help="Print machine-readable JSON")

    explain = subparsers.add_parser("explain", help="Explain the strongest proof for one fact")
    _add_data_argument(explain)
    explain.add_argument("--subject", required=True)
    explain.add_argument("--predicate", required=True)
    explain.add_argument("--object", required=True)

    prove = subparsers.add_parser("prove", help="Prove one exact fact using goal-directed backward chaining")
    _add_data_argument(prove)
    prove.add_argument("--subject", required=True)
    prove.add_argument("--predicate", required=True)
    prove.add_argument("--object", required=True)
    prove.add_argument("--max-depth", type=int, default=32)

    analyze = subparsers.add_parser("analyze", help="Analyze predicate dependencies, reachability and recursion")
    _add_data_argument(analyze)
    analyze.add_argument("--json", action="store_true", help="Print machine-readable JSON")

    stats = subparsers.add_parser("stats", help="Show knowledge-base and inference statistics")
    _add_data_argument(stats)
    stats.add_argument("--json", action="store_true", help="Print machine-readable JSON")
    return parser


def _state_payload(state: object, engine: ReasoningEngine) -> dict[str, object]:
    fact = state.fact  # type: ignore[attr-defined]
    return {
        **fact.to_dict(),
        "kind": "derived" if state.is_derived else "input",  # type: ignore[attr-defined]
        "explanation": engine.explain(fact.key),
    }


def run(args: argparse.Namespace) -> int:
    console = Console()
    kb = load_knowledge_base(args.data)
    engine = ReasoningEngine(kb)

    if args.command == "validate":
        console.success(f"{kb.name}: {len(kb.facts)} facts and {len(kb.rules)} rules are valid")
        return 0

    if args.command == "analyze":
        result = analyze_knowledge_base(kb)
        if args.json:
            print(dumps_json(result))
        else:
            console.heading(f"Rule analysis // {kb.name}")
            for key, value in result["summary"].items():
                print(f"  {key.replace('_', ' ').title():<24} {value}")
            if result["unreachable_rules"]:
                print("\\nUnreachable rules:")
                for rule_id in result["unreachable_rules"]:
                    print(f"  {rule_id}: missing {', '.join(result['unreachable_rule_requirements'][rule_id])}")
            if result["recursive_components"]:
                print("\\nRecursive predicate components:")
                for component in result["recursive_components"]:
                    print("  " + " -> ".join(component))
        return 0

    if args.command == "prove":
        solver = BackwardReasoner(kb, max_depth=args.max_depth)
        proof = solver.prove((args.subject, args.predicate, args.object))
        if proof is None:
            print("No proof was found within the configured search bounds.", file=sys.stderr)
            return 2
        print(dumps_json(proof))
        return 0

    if args.command == "stats":
        result = engine.statistics()
        print(dumps_json(result) if args.json else "\n".join(f"{key.replace('_', ' ').title():<18} {value}" for key, value in result.items()))
        return 0

    if args.command == "demo":
        states = engine.query()
        if args.json:
            print(dumps_json({"knowledge_base": kb.name, "statistics": engine.statistics(), "facts": [_state_payload(state, engine) for state in states]}))
            return 0
        console.heading(f"NEXUS // {kb.name}")
        print(kb.description)
        print("\nInference results")
        for state in states:
            console.fact(state)
        print()
        console.success(f"Reasoning complete: {engine.statistics()['derived_facts']} conclusion(s) derived")
        print("Scores are transparent evidence rankings, not calibrated probabilities.")
        return 0

    if args.command == "infer":
        if not 0.0 <= args.min_confidence <= 1.0:
            raise NEXUSError("--min-confidence must be between 0 and 1")
        states = engine.query(
            subject=args.subject,
            predicate=args.predicate,
            object=args.object,
            min_confidence=args.min_confidence,
        )
        if args.json:
            print(dumps_json([_state_payload(state, engine) for state in states]))
        else:
            console.heading(f"Matching facts ({len(states)})")
            for state in states:
                console.fact(state)
        return 0

    if args.command == "explain":
        key = (args.subject, args.predicate, args.object)
        explanation = engine.explain(key)
        if explanation is None:
            print("No matching fact was found after inference.", file=sys.stderr)
            return 2
        print(dumps_json(explanation))
        return 0

    raise NEXUSError(f"Unsupported command: {args.command}")


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return run(args)
    except (NEXUSError, OSError, ValueError, RuntimeError) as exc:
        print(f"nexus: error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
