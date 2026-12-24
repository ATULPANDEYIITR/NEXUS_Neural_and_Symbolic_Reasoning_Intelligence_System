# Security policy

## Supported version

Security fixes target the latest version on the default branch.

## Reporting a vulnerability

Do not publish credentials, private data or exploit details in a public issue. Use GitHub private vulnerability reporting when it is enabled for this repository. Otherwise contact the repository maintainer through a private channel and include affected versions, impact and a minimal reproduction.

## Security boundaries

- NEXUS reads user-supplied JSON and never evaluates it as code.
- Input files are limited to 5 MiB.
- Knowledge bases are limited to 10,000 facts and 2,000 rules; each rule is limited to 16 conditions.
- Python inference is bounded by a configurable round count, a 100,000 match-operation limit and a 50,000 derivation-match limit. C++ inference is bounded by a 256-round maximum and 100,000 matching operations.
- The CLI has no network listener, telemetry, credential requirement or external service integration.
- Confidence values are evidence-ranking heuristics. Do not use demonstration output for safety-critical, legal, medical, financial or operational decisions without domain validation and independent controls.

Do not attach live credentials or personal data when reporting a vulnerability.
