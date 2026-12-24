# Changelog

All notable project changes are documented here.

## [1.1.0] - 2026-12-24

### Added

- Goal-directed backward chaining for exact fact goals, including proof trees, rule-variable freshening and recursive-goal protection.
- Indexed forward joins that reduce candidate scans using subject, predicate, object and bound-variable indexes.
- Static rule-base diagnostics for reachability, unreachable rules, missing prerequisites and recursive predicate components.
- CLI commands `prove` and `analyze`, public Python API exports and inference execution metrics.
- Regression tests for backward proofs, recursive reasoning, proof budgets, join performance and static analysis.

### Changed

- Advanced package and native executable version metadata to 1.1.0.
- Extended statistics with round counts, rule matches and match-operation counts.

## [1.0.0] - 2026-12-24

### Added

- Configurable JSON knowledge bases with validated facts, triple patterns and weighted rules.
- Deterministic forward chaining, partial fact queries, statistics and explainable proof trees.
- Python CLI commands for demo, validation, inference, explanation and statistics.
- Native C++17 reference reasoner with CMake and CTest coverage.
- Synthetic example knowledge base and published JSON Schema.
- Python and C++ tests, GitHub Actions CI, Dockerfile, Makefile and project documentation.

### Security

- Input-size, fact-count, rule-count, condition-count and inference-iteration bounds.
- No dynamic code evaluation, external API calls, telemetry, credentials or runtime dependencies.
