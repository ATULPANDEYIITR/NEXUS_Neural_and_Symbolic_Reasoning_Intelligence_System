"""Deterministic forward-chaining engine with confidence-aware explanations.

NEXUS uses weighted evidence scores as a transparent ranking heuristic. These
scores are not calibrated probabilities and are not produced by a trained
neural network. Rule conclusions use a conservative min-premise aggregation.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Iterator

from .models import Fact, KnowledgeBase, Pattern, Rule


@dataclass(frozen=True, slots=True)
class Proof:
    rule_id: str
    description: str
    premises: tuple[tuple[str, str, str], ...]
    confidence: float


@dataclass(frozen=True, slots=True)
class FactState:
    fact: Fact
    proof: Proof | None = None

    @property
    def is_derived(self) -> bool:
        return self.proof is not None


class ReasoningEngine:
    """Run bounded, deterministic inference over a validated knowledge base."""

    def __init__(self, knowledge_base: KnowledgeBase, *, max_rounds: int = 64) -> None:
        if isinstance(max_rounds, bool) or not isinstance(max_rounds, int) or not 1 <= max_rounds <= 256:
            raise ValueError("max_rounds must be an integer between 1 and 256")
        self.knowledge_base = knowledge_base
        self.max_rounds = max_rounds
        self._states: dict[tuple[str, str, str], FactState] = {}
        self._completed = False
        self._match_operations = 0
        self._rule_matches = 0
        self._rounds = 0
        for fact in knowledge_base.facts:
            current = self._states.get(fact.key)
            if current is None or fact.confidence > current.fact.confidence:
                self._states[fact.key] = FactState(fact=fact)

    @staticmethod
    def _unify(pattern: Pattern, fact: Fact, bindings: dict[str, str]) -> dict[str, str] | None:
        candidate = dict(bindings)
        for expected, actual in zip(pattern.values(), fact.key):
            if expected.startswith("?"):
                bound = candidate.get(expected)
                if bound is not None and bound != actual:
                    return None
                candidate[expected] = actual
            elif expected != actual:
                return None
        return candidate

    def _match_rule(self, rule: Rule) -> Iterator[tuple[dict[str, str], tuple[FactState, ...]]]:
        """Join rule conditions through constant/bound-variable indexes."""
        available = tuple(sorted(self._states.values(), key=lambda state: state.fact.key))
        indexes: tuple[dict[str, tuple[FactState, ...]], ...] = tuple(
            self._build_index(available, position) for position in range(3)
        )

        def visit(index: int, bindings: dict[str, str], premises: tuple[FactState, ...]):
            if index == len(rule.conditions):
                yield bindings, premises
                return
            pattern = rule.conditions[index]
            constraints: list[tuple[int, str]] = []
            for position, value in enumerate(pattern.values()):
                if value.startswith("?"):
                    if value in bindings:
                        constraints.append((position, bindings[value]))
                else:
                    constraints.append((position, value))
            pools = [indexes[position].get(value, ()) for position, value in constraints]
            if any(not pool for pool in pools):
                return
            candidates = min(pools, key=len) if pools else available
            for state in candidates:
                self._match_operations += 1
                if self._match_operations > 100_000:
                    raise RuntimeError("Inference safety limit reached (100,000 match operations)")
                merged = self._unify(pattern, state.fact, bindings)
                if merged is not None:
                    yield from visit(index + 1, merged, premises + (state,))

        yield from visit(0, {}, ())

    @staticmethod
    def _build_index(states: tuple[FactState, ...], position: int) -> dict[str, tuple[FactState, ...]]:
        mutable: dict[str, list[FactState]] = {}
        for state in states:
            mutable.setdefault(state.fact.key[position], []).append(state)
        return {value: tuple(items) for value, items in mutable.items()}

    @staticmethod
    def _resolve(pattern: Pattern, bindings: dict[str, str]) -> tuple[str, str, str]:
        return tuple(bindings[value] if value.startswith("?") else value for value in pattern.values())  # type: ignore[return-value]

    def run(self) -> tuple[FactState, ...]:
        """Apply rules until no score improves or the configured round limit is met."""
        if self._completed:
            return self.states
        self._match_operations = 0
        self._rule_matches = 0
        self._rounds = 0
        seen: set[tuple[str, tuple[tuple[str, str, str], ...], tuple[float, ...]]] = set()
        derivation_count = 0
        for round_number in range(1, self.max_rounds + 1):
            self._rounds = round_number
            changed = False
            for rule in self.knowledge_base.rules:
                for bindings, premises in self._match_rule(rule):
                    derivation_count += 1
                    self._rule_matches = derivation_count
                    if derivation_count > 50_000:
                        raise RuntimeError("Inference safety limit reached (50,000 rule matches)")
                    premise_keys = tuple(state.fact.key for state in premises)
                    premise_scores = tuple(round(state.fact.confidence, 12) for state in premises)
                    derivation_key = (rule.rule_id, premise_keys, premise_scores)
                    if derivation_key in seen:
                        continue
                    seen.add(derivation_key)
                    confidence = min(premise_scores) * rule.weight
                    conclusion = self._resolve(rule.conclusion, bindings)
                    current = self._states.get(conclusion)
                    if current is None or confidence > current.fact.confidence + 1e-12:
                        fact = Fact(
                            subject=conclusion[0],
                            predicate=conclusion[1],
                            object=conclusion[2],
                            confidence=confidence,
                            source=f"rule:{rule.rule_id}",
                        )
                        proof = Proof(rule.rule_id, rule.description, premise_keys, confidence)
                        self._states[conclusion] = FactState(fact=fact, proof=proof)
                        changed = True
            if not changed:
                self._completed = True
                return self.states
        raise RuntimeError(
            f"Reasoning did not reach a fixed point within {self.max_rounds} rounds; "
            "increase max_rounds or simplify the rule set"
        )

    @property
    def states(self) -> tuple[FactState, ...]:
        return tuple(sorted(self._states.values(), key=lambda state: state.fact.key))

    @property
    def derived(self) -> tuple[FactState, ...]:
        self.run()
        return tuple(state for state in self.states if state.is_derived)

    def query(
        self,
        *,
        subject: str | None = None,
        predicate: str | None = None,
        object: str | None = None,
        min_confidence: float = 0.0,
    ) -> tuple[FactState, ...]:
        if isinstance(min_confidence, bool) or not isinstance(min_confidence, (int, float)):
            raise ValueError("min_confidence must be a finite number between 0 and 1")
        if not math.isfinite(float(min_confidence)) or not 0.0 <= min_confidence <= 1.0:
            raise ValueError("min_confidence must be a finite number between 0 and 1")
        for field_name, value in (("subject", subject), ("predicate", predicate), ("object", object)):
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"{field_name} must be a non-empty string when provided")
        self.run()
        return tuple(sorted(
            (
                state for state in self._states.values()
                if (subject is None or state.fact.subject == subject)
                and (predicate is None or state.fact.predicate == predicate)
                and (object is None or state.fact.object == object)
                and state.fact.confidence >= min_confidence
            ),
            key=lambda state: (-state.fact.confidence, state.fact.key),
        ))

    def explain(self, key: tuple[str, str, str]) -> dict[str, object] | None:
        """Return the strongest known proof as a nested, cycle-safe tree."""
        self.run()

        def build(current_key: tuple[str, str, str], visited: frozenset[tuple[str, str, str]]) -> dict[str, object] | None:
            state = self._states.get(current_key)
            if state is None:
                return None
            base: dict[str, object] = {"fact": state.fact.to_dict()}
            if state.proof is None:
                base["evidence"] = {"type": "input", "source": state.fact.source}
                return base
            if current_key in visited:
                base["evidence"] = {"type": "cycle_guard"}
                return base
            base["evidence"] = {
                "type": "rule",
                "rule_id": state.proof.rule_id,
                "description": state.proof.description,
                "aggregation": "minimum premise confidence × rule weight",
                "premises": [build(premise, visited | {current_key}) for premise in state.proof.premises],
            }
            return base

        return build(key, frozenset())

    def statistics(self) -> dict[str, int | str]:
        self.run()
        return {
            "knowledge_base": self.knowledge_base.name,
            "input_facts": len(self.knowledge_base.facts),
            "rules": len(self.knowledge_base.rules),
            "unique_facts": len(self._states),
            "derived_facts": sum(state.is_derived for state in self._states.values()),
            "inference_rounds": self._rounds,
            "rule_matches": self._rule_matches,
            "match_operations": self._match_operations,
        }
