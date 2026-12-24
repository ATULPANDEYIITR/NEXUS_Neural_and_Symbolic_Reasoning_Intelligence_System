# NEXUS
## Neural and Symbolic Reasoning Intelligence System

NEXUS is an explainable hybrid reasoning toolkit. It combines confidence-weighted evidence with deterministic symbolic rules to derive new facts, answer structured queries, and show the proof behind every conclusion. Python is the configurable primary runtime. A native C++17 reference engine is included for portable symbolic inference.

> Model transparency: the current evidence layer is a neural-inspired scoring heuristic, not a trained neural network. A rule conclusion receives the minimum premise score multiplied by the rule weight. Scores are ranking signals, not calibrated probabilities. NEXUS does not claim to train or host an ML model.

## Capabilities

- Knowledge representation: subject-predicate-object facts with confidence scores and source provenance.
- Symbolic inference: weighted Horn-style rules with variables such as ?person.
- Multi-step reasoning: bounded forward chaining until the knowledge state stops improving.
- Explainability: every derived fact retains its rule, premises, score and a nested proof tree.
- Querying: filter by subject, predicate, object and minimum confidence.
- Interoperability: JSON input and output, JSON Schema, Python API and C++17 reference implementation.
- Goal-directed backward reasoning: prove one exact fact without materializing the complete forward closure.
- Indexed forward joins: use subject, predicate, object and bound-variable indexes to reduce candidate scans.
- Knowledge-base diagnostics: identify unreachable rules, missing predicate prerequisites and recursive predicate components.
- Operational metrics: inspect inference rounds, rule matches and join candidate scans.
- Operational simplicity: standard-library Python runtime, no API key, database, telemetry or paid service.

## Requirements and quick start

Python 3.10 or newer is required. CMake 3.20+ and a C++17 compiler are required only for the native component.

From the repository root:

    python -m nexus demo
    python -m nexus validate
    python -m unittest discover -s tests -v

Install the command-line entry point:

    python -m pip install .
    nexus demo

The demonstration uses synthetic data from the packaged knowledge base and runs offline.

## CLI

Run the complete demonstration:

    python -m nexus demo

Validate a custom knowledge base:

    python -m nexus validate --data examples/knowledge_base.json

Query derived facts:

    python -m nexus infer --data examples/knowledge_base.json --predicate matches_track

Filter by a triple and score threshold:

    python -m nexus infer --subject researcher_01 --min-confidence 0.80

Return machine-readable output:

    python -m nexus infer --predicate has_experience --json
    python -m nexus stats --json

Explain one conclusion from the forward closure:

    python -m nexus explain --subject researcher_01 --predicate matches_track --object explainable_neuro_symbolic_ai

Prove one exact conclusion using goal-directed backward chaining:

    python -m nexus prove --subject researcher_01 --predicate matches_track --object explainable_neuro_symbolic_ai
    python -m nexus prove --subject researcher_01 --predicate matches_track --object explainable_neuro_symbolic_ai --max-depth 48

Analyze rule reachability and recursion:

    python -m nexus analyze
    python -m nexus analyze --json

Show help and version:

    python -m nexus --help
    python -m nexus --version

The --data PATH option is supported by demo, validate, infer, explain and stats. The packaged demonstration data is used when it is omitted. The --json option is supported by demo, infer and stats. Explain always prints a JSON proof tree.

## Knowledge-base format

Copy examples/knowledge_base.json and edit its facts and rules. The schema is published at schemas/knowledge-base.schema.json.

A fact contains a subject, predicate and object, plus an optional confidence score and source label. A rule contains an ID, one or more conditions, one conclusion and an optional weight.

- Fact and pattern fields must be non-empty strings.
- Confidence and rule weight are finite numbers in the range 0 to 1. Both default to 1.0.
- A variable starts with ?. Every variable used in a conclusion must be bound by a condition.
- Rule IDs must be unique. Each rule needs 1 to 16 conditions.
- Duplicate input triples retain the strongest supplied confidence.

Example:

    {
      "schema_version": 1,
      "name": "Example",
      "facts": [
        {
          "subject": "alice",
          "predicate": "has_skill",
          "object": "python",
          "confidence": 0.90,
          "source": "profile"
        }
      ],
      "rules": [
        {
          "id": "R-001",
          "description": "A Python skill supports coding capability.",
          "conditions": [
            {"subject": "?person", "predicate": "has_skill", "object": "python"}
          ],
          "conclusion": {
            "subject": "?person",
            "predicate": "capable_of",
            "object": "coding"
          },
          "weight": 0.95
        }
      ]
    }

See docs/configuration.md for validation and CLI details.

## Reasoning semantics

For a matched rule:

    derived_score = min(score of each premise) * rule weight

When multiple derivations support the same triple, NEXUS keeps the strongest known score. Inference is deterministic for a fixed knowledge base and rule order. This conservative aggregation avoids inflating scores through repeated rule application. It is not Bayesian inference, a neural-network forward pass or a calibrated probability estimate.

Python forward inference defaults to 64 rounds and accepts max_rounds from 1 to 256 through the API. It builds subject, predicate and object indexes and uses the smallest available candidate set for each rule condition. Query statistics report inference rounds, rule matches and match operations. The JSON loader accepts files up to 5 MiB, with at most 10,000 facts and 2,000 rules. Each rule can contain at most 16 conditions. A 100,000 match-operation ceiling and 50,000 derivation-match ceiling protect forward inference from unexpectedly broad joins.

Backward proof search is exposed by the BackwardReasoner API and the prove command. It evaluates a fully specified triple goal, freshens rule variables per invocation, searches premises recursively, and returns the strongest proof found. Its default maximum depth is 32 (API and CLI bound: 1–256) and its default operation budget is 100,000 (API bound: 1–1,000,000). Active-goal cycle detection and explicit limits prevent unbounded proof search. Neither search mode returns a silently partial closure or proof after a safety limit is exceeded.

## Python API

    from nexus import ReasoningEngine, load_knowledge_base

    knowledge_base = load_knowledge_base("examples/knowledge_base.json")
    engine = ReasoningEngine(knowledge_base)

    for result in engine.query(predicate="matches_track"):
        print(result.fact.to_dict())
        print(engine.explain(result.fact.key))

    print(engine.statistics())

## Native C++17 build

    cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON
    cmake --build build --config Release --parallel
    ctest --test-dir build --build-config Release --output-on-failure
    ./build/nexus_cpp

The C++ component is a compact reference engine for triple matching, confidence aggregation and bounded forward chaining. It is independent of Python and has its own CTest target. The root main.cpp remains a compatibility entry point; maintained native source files live under cpp/.

## Docker

Build and run the local CLI image:

    docker build -t nexus:1.0.0 .
    docker run --rm nexus:1.0.0 demo
    docker run --rm -v "$PWD/examples:/data:ro" nexus:1.0.0 validate --data /data/knowledge_base.json

The image runs as a non-root user and starts the CLI. NEXUS is not an HTTP service, so it exposes no port and has no live web URL.

## Development and CI

    make help
    make test
    make demo
    make validate

GitHub Actions runs Python tests and CLI checks on Python 3.10 through 3.13, and configures, builds and tests the C++17 target on Ubuntu. The workflow is .github/workflows/ci.yml.

## Configuration

The runtime currently needs no environment variables, API keys, external models, databases or service credentials. .env.example documents this intentionally empty configuration surface. Runtime configuration is passed through CLI flags and JSON input. See docs/configuration.md.

## Architecture

    JSON facts and rules
             |
             v
    Validation and bounded loading
             |
             v
    Variable unification and rule joins
             |
             v
    Bounded forward chaining
             |
             v
    Fact queries, proof trees and statistics
             |
             v
    CLI and JSON output

Python modules are organized into nexus/models.py, nexus/storage.py, nexus/engine.py and nexus/cli.py. The C++ reference implementation is under cpp/. More detail is in docs/architecture.md.

## Security and responsible use

NEXUS treats knowledge-base files as data, never as executable code. It enforces size and inference bounds, performs no network calls and stores no user data. Sample records are synthetic. Results are not validated predictions and must not be used as the sole basis for legal, medical, financial, security or safety-critical decisions. Read SECURITY.md before reporting a vulnerability.

## Troubleshooting and contributing

See docs/troubleshooting.md for common installation, input-validation, inference and CMake issues. Development conventions are in CONTRIBUTING.md.

## Project status

Version 1.1.0 adds goal-directed backward proofs, indexed forward joins, static rule-base analysis and inference telemetry while preserving the deterministic, auditable core. The evidence layer remains a transparent heuristic, not a trained neural model. Distributed execution, persistent graph storage, a browser interface and hosted deployment remain outside this local CLI release and require an explicit architecture, data-governance model and evaluation plan before implementation.
