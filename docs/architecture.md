# Architecture

## Overview

NEXUS is a local explainable hybrid reasoning toolkit. It combines a confidence-aware evidence layer with deterministic symbolic rules. Python is the configurable application runtime. The C++17 component is a compact native reference implementation of the same triple-pattern and forward-chaining semantics.

    Knowledge-base JSON
             |
             v
    Storage loader and model validation
             |
             v
    Reasoning engine: unification and rule joins
             |
             v
    Bounded forward chaining
             |
       +-----+-----+
       |           |
       v           v
    Fact queries  Proof trees
       |           |
       +-----+-----+
             |
             v
       CLI and JSON output

## Data model

A fact is a triple of subject, predicate and object with a score in [0, 1] and a provenance label. A rule contains one or more triple-pattern conditions and one triple-pattern conclusion. Any string beginning with ? is a variable. Variables appearing in a conclusion must be bound by a condition.

The JSON schema is schemas/knowledge-base.schema.json. The Python loader performs runtime validation independently of external schema validators.

## Inference

For every rule, NEXUS joins its conditions against the current fact set using deterministic variable unification. A matching rule derives the conclusion after substituting its bindings.

    derived_score = min(premise_scores) * rule_weight

This conservative aggregation never increases confidence above the weakest premise. Rule weights are constrained to [0, 1]. When several derivations support the same triple, the strongest known score is retained. This is a ranking heuristic, not a calibrated probability or a neural-network prediction.

Forward chaining repeats until no fact score improves or the configured round bound is reached. Python also caps rule matches at 50,000 and matching operations at 100,000 per run. Input facts and conclusions are keyed by triple, so duplicate input triples retain the strongest supplied score.

## Goal-directed backward reasoning

The BackwardReasoner starts from a fully specified triple goal, matches rule conclusions against that goal, freshens rule variables for each rule invocation and recursively proves the rule premises. It returns the strongest proof found with a nested proof tree. Search is bounded by maximum depth and operation count, and canonical active-goal detection prevents recursive rules from looping indefinitely. This path avoids materializing the entire forward closure when only one fact is needed.

## Indexed joins

Forward reasoning builds subject, predicate and object indexes for the current fact state. Rule conditions use constants and variables already bound by earlier conditions to select the smallest candidate bucket before unification. Conditions still preserve their defined semantics; the index narrows candidate facts rather than changing the match result. The engine reports rounds, successful rule matches and candidate match operations in its statistics.

## Rule-base analysis

The static analyzer computes predicate reachability from input facts, identifies rules whose conditions can never become available, lists the missing predicate prerequisites, and builds a predicate dependency graph. Strongly connected components expose recursive predicate dependencies. Component discovery is iterative to avoid recursion-depth failures on large knowledge bases.

## Explainability

Each derived triple retains the rule identifier, rule description, premise triples and score. The explain command follows the strongest stored proof recursively and has a cycle guard. Input facts terminate an explanation with their source label.

## Runtime boundaries

- Python standard library only.
- UTF-8 JSON input, maximum 5 MiB.
- 10,000 maximum input facts, 2,000 maximum rules and 16 conditions per rule.
- Python forward-inference round limit: 1–256; default 64.
- Python forward inference: 100,000 matching operations and 50,000 derivation matches per run.
- Backward proof search: depth 1–256 (default 32), operation budget 1–1,000,000 (default 100,000).
- No arbitrary code execution, plugin loading, network access or persistence side effects.

## Components

- nexus/models.py: immutable validated domain models.
- nexus/storage.py: bounded JSON loading and serialization.
- nexus/engine.py: matching, forward chaining, queries, proof trees and statistics.
- nexus/cli.py: command-line user experience.
- cpp/: C++17 reference implementation.
- tests/: Python and C++ behavior tests.
