# Troubleshooting

| Symptom | Resolution |
|---|---|
| No module named nexus | Run from the repository root, or install with python -m pip install . |
| Knowledge-base file not found | Check the path supplied to --data. Paths are expanded for ~ but remain relative to the current working directory. |
| Invalid JSON | Check JSON syntax and UTF-8 encoding. The error reports the approximate line and column. |
| Unbound variable in a conclusion | Bind the same ?variable name in one or more rule conditions. |
| No fact returned by explain | Run infer to inspect known triples; check spelling and rule matches. |
| CMake cannot find a C++ compiler | Install a C++17 toolchain and CMake 3.20 or newer, then rerun configuration. |
| Docker build fails | Build from the repository root so nexus/ is included in the build context. |

The engine is deterministic for a given input file and rule order. Synthetic examples demonstrate mechanics and do not make real-world assessments.
