"""Validated domain models for the NEXUS reasoning engine."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Mapping


class NEXUSError(Exception):
    """Base exception for expected NEXUS application errors."""


class ValidationError(NEXUSError):
    """Raised when a knowledge base is structurally or semantically invalid."""


def _text(value: Any, field: str, *, max_length: int = 256) -> str:
    if not isinstance(value, str):
        raise ValidationError(f"{field} must be a string")
    value = value.strip()
    if not value:
        raise ValidationError(f"{field} must not be empty")
    if len(value) > max_length:
        raise ValidationError(f"{field} must be at most {max_length} characters")
    if any(ord(char) < 32 and char not in "\t" for char in value):
        raise ValidationError(f"{field} contains unsupported control characters")
    return value


def _confidence(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"{field} must be a number between 0 and 1")
    result = float(value)
    if not math.isfinite(result) or not 0.0 <= result <= 1.0:
        raise ValidationError(f"{field} must be a finite number between 0 and 1")
    return result


@dataclass(frozen=True, slots=True)
class Fact:
    """A grounded proposition with a confidence score and provenance label."""

    subject: str
    predicate: str
    object: str
    confidence: float = 1.0
    source: str = "user-provided"

    @property
    def key(self) -> tuple[str, str, str]:
        return (self.subject, self.predicate, self.object)

    def to_dict(self) -> dict[str, Any]:
        return {
            "subject": self.subject,
            "predicate": self.predicate,
            "object": self.object,
            "confidence": round(self.confidence, 6),
            "source": self.source,
        }

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any], index: int) -> "Fact":
        if not isinstance(raw, Mapping):
            raise ValidationError(f"facts[{index}] must be an object")
        return cls(
            subject=_text(raw.get("subject"), f"facts[{index}].subject"),
            predicate=_text(raw.get("predicate"), f"facts[{index}].predicate"),
            object=_text(raw.get("object"), f"facts[{index}].object"),
            confidence=_confidence(raw.get("confidence", 1.0), f"facts[{index}].confidence"),
            source=_text(raw.get("source", "user-provided"), f"facts[{index}].source"),
        )


@dataclass(frozen=True, slots=True)
class Pattern:
    """A triple pattern. Values beginning with '?' are variables."""

    subject: str
    predicate: str
    object: str

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any], field: str) -> "Pattern":
        if not isinstance(raw, Mapping):
            raise ValidationError(f"{field} must be an object")
        return cls(
            subject=_text(raw.get("subject"), f"{field}.subject"),
            predicate=_text(raw.get("predicate"), f"{field}.predicate"),
            object=_text(raw.get("object"), f"{field}.object"),
        )

    def values(self) -> tuple[str, str, str]:
        return (self.subject, self.predicate, self.object)


@dataclass(frozen=True, slots=True)
class Rule:
    """A weighted Horn-style rule with one triple conclusion."""

    rule_id: str
    description: str
    conditions: tuple[Pattern, ...]
    conclusion: Pattern
    weight: float = 1.0

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any], index: int) -> "Rule":
        field = f"rules[{index}]"
        if not isinstance(raw, Mapping):
            raise ValidationError(f"{field} must be an object")
        raw_conditions = raw.get("conditions")
        if not isinstance(raw_conditions, list) or not raw_conditions:
            raise ValidationError(f"{field}.conditions must be a non-empty array")
        if len(raw_conditions) > 16:
            raise ValidationError(f"{field}.conditions cannot contain more than 16 patterns")
        conditions = tuple(
            Pattern.from_dict(item, f"{field}.conditions[{condition_index}]")
            for condition_index, item in enumerate(raw_conditions)
        )
        conclusion = Pattern.from_dict(raw.get("conclusion"), f"{field}.conclusion")
        bound_variables = {
            value
            for condition in conditions
            for value in condition.values()
            if value.startswith("?")
        }
        if any(not value[1:] for value in bound_variables):
            raise ValidationError(f"{field} contains an empty variable name")
        conclusion_variables = {value for value in conclusion.values() if value.startswith("?")}
        unbound = conclusion_variables - bound_variables
        if unbound:
            names = ", ".join(sorted(unbound))
            raise ValidationError(f"{field}.conclusion uses unbound variable(s): {names}")
        return cls(
            rule_id=_text(raw.get("id"), f"{field}.id", max_length=80),
            description=_text(raw.get("description", "No description supplied"), f"{field}.description", max_length=2_000),
            conditions=conditions,
            conclusion=conclusion,
            weight=_confidence(raw.get("weight", 1.0), f"{field}.weight"),
        )


@dataclass(frozen=True, slots=True)
class KnowledgeBase:
    """An immutable, validated collection of facts and inference rules."""

    name: str
    description: str
    facts: tuple[Fact, ...]
    rules: tuple[Rule, ...]

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any]) -> "KnowledgeBase":
        if not isinstance(raw, Mapping):
            raise ValidationError("The knowledge base root must be a JSON object")
        version = raw.get("schema_version", 1)
        if isinstance(version, bool) or version != 1:
            raise ValidationError(f"Unsupported schema_version {version!r}; expected 1")
        raw_facts = raw.get("facts", [])
        raw_rules = raw.get("rules", [])
        if not isinstance(raw_facts, list) or not isinstance(raw_rules, list):
            raise ValidationError("facts and rules must both be arrays")
        if len(raw_facts) > 10_000:
            raise ValidationError("A knowledge base cannot contain more than 10,000 facts")
        if len(raw_rules) > 2_000:
            raise ValidationError("A knowledge base cannot contain more than 2,000 rules")
        facts = tuple(Fact.from_dict(item, index) for index, item in enumerate(raw_facts))
        rules = tuple(Rule.from_dict(item, index) for index, item in enumerate(raw_rules))
        rule_ids = [rule.rule_id for rule in rules]
        if len(set(rule_ids)) != len(rule_ids):
            raise ValidationError("Rule identifiers must be unique")
        return cls(
            name=_text(raw.get("name", "NEXUS knowledge base"), "name"),
            description=_text(raw.get("description", "No description supplied"), "description", max_length=2_000),
            facts=facts,
            rules=rules,
        )
