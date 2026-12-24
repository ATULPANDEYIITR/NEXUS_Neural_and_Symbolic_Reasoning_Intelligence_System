# Configuration and knowledge-base format

NEXUS does not require environment variables, API keys, databases or network access. Configuration is supplied through JSON and command-line options.

## Create a knowledge base

Start from examples/knowledge_base.json. Each fact has a subject, predicate and object. Confidence defaults to 1.0 and must be a finite number between zero and one. A source label records provenance.

Each rule has a unique ID, a description, one or more conditions, a conclusion and a weight between zero and one. A variable starts with ?. Every variable in a conclusion must be bound by at least one condition.

The complete JSON Schema is schemas/knowledge-base.schema.json. Runtime validation is always applied by the Python loader.

## CLI options

- --data PATH: load a custom JSON knowledge base. Omit it to use packaged demonstration data.
- --min-confidence SCORE: only return facts at or above a score threshold.
- --json: emit machine-readable JSON for demo, infer and stats.
- --subject, --predicate and --object: combine any subset to filter facts.

The explain command accepts an exact subject, predicate and object triple.

## Environment file

.env.example is intentionally empty of settings. The current runtime does not read .env and has no environment-based secrets or configuration.
