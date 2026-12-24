# NEXUS delivery plan

## Definition of done

- [x] Preserve the initial repository state on a dedicated backup branch.
- [x] Read the original README, code, build configuration, commit history, issues and pull requests.
- [x] Document purpose, architecture, score semantics and operational limits.
- [x] Provide a configurable, validated JSON knowledge-base format.
- [x] Implement deterministic multi-step forward chaining and partial queries.
- [x] Explain derived conclusions with nested proof trees and cycle protection.
- [x] Provide an executable CLI with JSON output and actionable errors.
- [x] Retain a native C++17 symbolic-reasoning reference implementation.
- [x] Add Python unit, CLI and native C++ tests for core paths and edge cases.
- [x] Add repeatable local build and test commands plus a non-root container image.
- [x] Add CI for Python 3.10–3.13 and C++17.
- [x] Document setup, usage, configuration, architecture, security and troubleshooting.
- [ ] Verify the pushed GitHub Actions workflow is green.
- [ ] Perform fresh network clone and follow only the README in a clean environment.
- [ ] Build the Docker image in a Docker-enabled environment.
- [ ] Create the requested backup tag and a release tag; the available GitHub integration does not expose tag-creation operations.

## Prioritized milestones

1. **Preservation and baseline**: inspect the starter project, issues, PRs, history and remote settings; create a backup reference.
2. **Reasoning core**: validated facts and rules, variable unification, confidence aggregation, bounded forward chaining and explanations.
3. **Developer experience**: CLI, JSON output, sample knowledge base, schema and native C++17 implementation.
4. **Reliability and security**: input validation, resource ceilings, deterministic tests and no-secret checks.
5. **Delivery**: documentation, reproducible commands, Docker recipe and CI.
6. **Remote verification**: verify CI, reconcile this checklist, and publish a release only when the release path is available.

## Scope decisions

- Python is the configurable primary runtime. The C++17 implementation is a compact reference engine.
- No unrelated browser application or web service was added; the initial repository is a command-line starter.
- No trained neural network was invented. Confidence values are explainable ranking heuristics and are not calibrated probabilities.
- No third-party runtime libraries, API credentials, paid services, telemetry, database or persistent production resource is required.
- The sample data is synthetic. It demonstrates mechanics only and does not make real-world predictions.

## Inference score

For a matched rule, the derived score is the minimum premise score multiplied by the rule weight. Both input scores and rule weights are constrained to [0, 1]. When multiple derivations yield the same triple, the strongest known score is retained. If a resource limit is reached or a fixed point is not reached, inference fails explicitly instead of returning a partial result.


## Advanced 1.1.0 definition of done

- [x] Add goal-directed backward chaining for fully specified fact goals.
- [x] Freshen rule variables during proof search and detect recursive goal cycles.
- [x] Bound proof depth and operation count; return the strongest proof with a nested explanation.
- [x] Replace full fact scans during forward rule matching with subject/predicate/object and bound-variable indexes.
- [x] Report forward inference rounds, rule matches and candidate match operations.
- [x] Analyze predicate reachability, unreachable rules, missing prerequisites and recursive dependency components.
- [x] Expose `prove` and `analyze` in the CLI and public Python API.
- [x] Add tests for recursive rules, unknown goals, proof budgets, join selectivity, Cartesian joins and dependency analysis.
- [x] Update package, CMake and native CLI version metadata to 1.1.0.
- [x] Verify the local Python suite, GCC and Clang native suites, CLI acceptance paths and isolated wheel installation.
