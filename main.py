"""Entry point. Author: Lucas Chang"""

from __future__ import annotations

import sys
from pathlib import Path

# so `import app...` works when we run from the project root
ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from app.application import run  # noqa: E402


def main() -> int:
    return run(ROOT)


if __name__ == "__main__":
    raise SystemExit(main())
