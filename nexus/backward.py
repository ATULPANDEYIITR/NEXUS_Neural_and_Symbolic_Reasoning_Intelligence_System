"""Goal-directed backward chaining with bounded proof search.

The solver answers one ground triple query by recursively matching rule
conclusions to the goal and proving their premises. Rule variables are
freshened per invocation so independent rules cannot capture one another.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterator

from .models import Fact, KnowledgeBase, Pattern, Rule


@dataclass(frozen=True, slots=True)
class _Solution:
    substitutions: dict[str, str]
    proof: dict[str, Any]
    confidence: float


class BackwardReasoner:
    """Prove a specific triple without materializing the complete fact closure."""

    def __init__(self, knowledge_base: KnowledgeBase, *, max_depth: int = 32,
                 max_operations: int = 100_000) -> None:
        if isinstance(max_depth, bool) or not isinstance(max_depth, int) or not 1 <= max_depth <= 256:
            raise ValueError("max_depth must be an integer between 1 and 256")
        if isinstance(max_operations, bool) or not isinstance(max_operations, int) or not 1 <= max_operations <= 1_000_000:
            raise ValueError("max_operations must be an integer between 1 and 1,000,000")
        self.knowledge_base = knowledge_base
        self.max_depth = max_depth
        self.max_operations = max_operations
        self._operations = 0
        self._scope = 0

    @staticmethod
    def _variable(value: str) -> bool:
        return value.startswith("?")

    @classmethod
    def _deref(cls, value: str, substitutions: dict[str, str]) -> str:
        seen: set[str] = set()
        while cls._variable(value) and value in substitutions and value not in seen:
            seen.add(value)
            value = substitutions[value]
        return value

    @classmethod
    def _unify_value(cls, left: str, right: str,
                     substitutions: dict[str, str]) -> dict[str, str] | None:
        left = cls._deref(left, substitutions)
        right = cls._deref(right, substitutions)
        if left == right:
            return substitutions
        if cls._variable(left):
            result = dict(substitutions)
            result[left] = right
            return result
        if cls._variable(right):
            result = dict(substitutions)
            result[right] = left
            return result
        return None

    @classmethod
    def _unify_values(cls, left: tuple[str, str, str], right: tuple[str, str, str],
                      substitutions: dict[str, str]) -> dict[str, str] | None:
        current = substitutions
        for a, b in zip(left, right):
            current = cls._unify_value(a, b, current)
            if current is None:
                return None
        return current

    @staticmethod
    def _values(pattern: Pattern) -> tuple[str, str, str]:
        return pattern.subject, pattern.predicate, pattern.object

    def _tick(self) -> None:
        self._operations += 1
        if self._operations > self.max_operations:
            raise RuntimeError(f"Backward proof search exceeded {self.max_operations:,} operations")

    def _canonical(self, values: tuple[str, str, str],
                   substitutions: dict[str, str]) -> tuple[str, str, str]:
        normalized: list[str] = []
        variables: dict[str, str] = {}
        for value in values:
            value = self._deref(value, substitutions)
            if self._variable(value):
                variables.setdefault(value, f"?V{len(variables)}")
                value = variables[value]
            normalized.append(value)
        return tuple(normalized)  # type: ignore[return-value]

    def _freshen(self, rule: Rule) -> tuple[Pattern, tuple[Pattern, ...]]:
        self._scope += 1
        prefix = f"?__rule_{self._scope}_"
        names: dict[str, str] = {}

        def fresh(pattern: Pattern) -> Pattern:
            values = []
            for value in self._values(pattern):
                if self._variable(value):
                    names.setdefault(value, prefix + value[1:])
                    values.append(names[value])
                else:
                    values.append(value)
            return Pattern(*values)

        return fresh(rule.conclusion), tuple(fresh(item) for item in rule.conditions)

    def _solve_goal(self, goal: tuple[str, str, str], substitutions: dict[str, str],
                    active: frozenset[tuple[str, str, str]], depth: int) -> Iterator[_Solution]:
        if depth > self.max_depth:
            return
        key = self._canonical(goal, substitutions)
        if key in active:
            return
        next_active = active | {key}
        for fact in self.knowledge_base.facts:
            self._tick()
            merged = self._unify_values(goal, fact.key, dict(substitutions))
            if merged is not None:
                yield _Solution(merged, {
                    "fact": fact.to_dict(),
                    "evidence": {"type": "input", "source": fact.source},
                }, fact.confidence)
        for rule in self.knowledge_base.rules:
            self._tick()
            conclusion, conditions = self._freshen(rule)
            merged = self._unify_values(goal, self._values(conclusion), dict(substitutions))
            if merged is not None:
                yield from self._solve_conditions(
                    rule.rule_id, rule.description, rule.weight, conditions, 0,
                    merged, (), next_active, depth, goal
                )

    def _solve_conditions(self, rule_id: str, description: str, weight: float,
                          conditions: tuple[Pattern, ...], index: int,
                          substitutions: dict[str, str], premises: tuple[_Solution, ...],
                          active: frozenset[tuple[str, str, str]], depth: int,
                          goal: tuple[str, str, str]) -> Iterator[_Solution]:
        if index == len(conditions):
            score = min((item.confidence for item in premises), default=0.0) * weight
            resolved = tuple(self._deref(value, substitutions) for value in goal)
            if any(self._variable(value) for value in resolved):
                return
            fact = Fact(*resolved, confidence=score, source=f"rule:{rule_id}")
            yield _Solution(substitutions, {
                "fact": fact.to_dict(),
                "evidence": {
                    "type": "rule", "rule_id": rule_id, "description": description,
                    "aggregation": "minimum premise confidence × rule weight",
                    "premises": [item.proof for item in premises],
                },
            }, score)
            return
        condition = self._values(conditions[index])
        for result in self._solve_goal(condition, substitutions, active, depth + 1):
            yield from self._solve_conditions(
                rule_id, description, weight, conditions, index + 1,
                result.substitutions, premises + (result,), active, depth, goal
            )

    def prove(self, goal: tuple[str, str, str]) -> dict[str, Any] | None:
        """Return the highest-scoring proof for a fully specified triple."""
        if not isinstance(goal, tuple) or len(goal) != 3:
            raise ValueError("goal must be a three-item (subject, predicate, object) tuple")
        if any(not isinstance(value, str) or not value.strip() for value in goal):
            raise ValueError("goal values must be non-empty strings")
        if any(value.startswith("?") for value in goal):
            raise ValueError("backward proof queries must be fully specified triples")
        self._operations = 0
        self._scope = 0
        best: _Solution | None = None
        for candidate in self._solve_goal(goal, {}, frozenset(), 0):
            if best is None or candidate.confidence > best.confidence:
                best = candidate
        if best is None:
            return None
        return {**best.proof, "search": {
            "mode": "backward-chaining", "operations": self._operations,
            "max_depth": self.max_depth,
        }}
