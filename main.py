"""Backward-compatible CLI launcher. Prefer the nexus module entry point."""

from nexus.cli import main


if __name__ == "__main__":
    raise SystemExit(main())
