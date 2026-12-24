# Contributing

## Development setup

- Python 3.10 or newer.
- CMake 3.20 or newer and a C++17 compiler for the native component.
- No third-party Python runtime packages are required.

Run the checks from the repository root:

    python -m compileall -q nexus tests
    python -m unittest discover -s tests -v
    cmake -S . -B build -DBUILD_TESTING=ON
    cmake --build build --parallel
    ctest --test-dir build --output-on-failure

## Change expectations

- Keep inference deterministic and explanations reproducible.
- Validate untrusted input at model boundaries.
- Add tests for new rules, edge cases and error paths.
- Do not describe heuristic confidence as calibrated probability or trained-model output.
- Keep Python and C++ behavior aligned where both implement the same semantics.
- Avoid new runtime dependencies unless a clear capability requires them.
- Never commit secrets, user knowledge bases or generated build artifacts.

Use Conventional Commit messages such as feat: add rule provenance or fix: reject unbound rule variables.
