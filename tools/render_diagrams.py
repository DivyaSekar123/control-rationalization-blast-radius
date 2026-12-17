"""Copy committed SVG hero banner and architecture templates into docs/."""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TMPL = ROOT / "docs" / "templates"
DOCS = ROOT / "docs"


def main() -> int:
    for name in ("banner.svg", "architecture.svg"):
        shutil.copyfile(TMPL / name, DOCS / name)
    print("Generated docs/banner.svg and docs/architecture.svg.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
