"""Static analysis for predicate dependencies in a NEXUS knowledge base."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from .models import KnowledgeBase


def analyze_knowledge_base(knowledge_base: KnowledgeBase) -> dict[str, Any]:
    """Summarize predicate reachability, rule prerequisites and recursion."""
    inputs = {fact.predicate for fact in knowledge_base.facts}
    outputs = {rule.conclusion.predicate for rule in knowledge_base.rules}
    predicates = inputs | outputs | {
        condition.predicate for rule in knowledge_base.rules for condition in rule.conditions
    }
    reachable = set(inputs)
    reachable_rules: set[str] = set()
    changed = True
    while changed:
        changed = False
        for rule in knowledge_base.rules:
            if rule.rule_id not in reachable_rules and {
                item.predicate for item in rule.conditions
            }.issubset(reachable):
                reachable_rules.add(rule.rule_id)
                changed = True
                if rule.conclusion.predicate not in reachable:
                    reachable.add(rule.conclusion.predicate)
                    changed = True

    dependencies: dict[str, set[str]] = defaultdict(set)
    for rule in knowledge_base.rules:
        for condition in rule.conditions:
            dependencies[condition.predicate].add(rule.conclusion.predicate)
    graph = {name: sorted(dependencies.get(name, set())) for name in sorted(predicates)}

    # Iterative Kosaraju SCC discovery avoids recursion-depth failures.
    visited: set[str] = set()
    finish: list[str] = []
    for root in sorted(predicates):
        if root in visited:
            continue
        stack: list[tuple[str, bool]] = [(root, False)]
        while stack:
            node, expanded = stack.pop()
            if expanded:
                finish.append(node)
            elif node not in visited:
                visited.add(node)
                stack.append((node, True))
                stack.extend((neighbor, False) for neighbor in reversed(graph[node]) if neighbor not in visited)

    reverse: dict[str, list[str]] = {name: [] for name in predicates}
    for source, targets in graph.items():
        for target in targets:
            reverse[target].append(source)
    for values in reverse.values():
        values.sort()
    assigned: set[str] = set()
    components: list[list[str]] = []
    for root in reversed(finish):
        if root in assigned:
            continue
        component: list[str] = []
        stack = [root]
        assigned.add(root)
        while stack:
            node = stack.pop()
            component.append(node)
            for neighbor in reverse[node]:
                if neighbor not in assigned:
                    assigned.add(neighbor)
                    stack.append(neighbor)
        if len(component) > 1 or root in graph[root]:
            components.append(sorted(component))
    components.sort()

    unreachable = [rule.rule_id for rule in knowledge_base.rules if rule.rule_id not in reachable_rules]
    missing = {
        rule.rule_id: sorted({item.predicate for item in rule.conditions} - reachable)
        for rule in knowledge_base.rules if rule.rule_id not in reachable_rules
    }
    return {
        "knowledge_base": knowledge_base.name,
        "summary": {
            "facts": len(knowledge_base.facts), "rules": len(knowledge_base.rules),
            "predicates": len(predicates), "reachable_predicates": len(reachable),
            "unreachable_rules": len(unreachable), "recursive_components": len(components),
        },
        "reachable_predicates": sorted(reachable),
        "unreachable_rules": unreachable,
        "unreachable_rule_requirements": missing,
        "predicate_dependencies": graph,
        "recursive_components": components,
    }
