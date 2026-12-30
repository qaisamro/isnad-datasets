"""Allow `python -m isnad ...`."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
