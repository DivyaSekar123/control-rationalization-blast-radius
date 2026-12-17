"""Verify every anchored metric in docs/metrics.json directly against README.md."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
METRICS_PATH = ROOT / "docs" / "metrics.json"


def _normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text)


def _format_candidates(value: object) -> list[str]:
    if isinstance(value, float):
        cands = [f"{value:.2f}", f"{value:.1f}", str(value)]
        if value.is_integer():
            cands.append(str(int(value)))
        # Deduplicate while preserving order.
        seen: list[str] = []
        for item in cands:
            if item not in seen:
                seen.append(item)
        return seen
    return [str(value)]


def main() -> int:
    if not METRICS_PATH.is_file():
        print(f"Missing metrics file: {METRICS_PATH}")
        return 1

    payload = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    metrics: dict[str, object] = payload["metrics"]
    anchors: dict[str, list[str]] = payload["anchors"]
    checked_docs: list[str] = payload.get("checked_documents", [])

    # Verify companion documents exist on disk.
    missing_docs = [doc for doc in checked_docs if not (ROOT / doc).is_file()]
    if missing_docs:
        for doc in missing_docs:
            print(f"RECEIPTS FAIL: missing checked document '{doc}'")
        return 1

    readme_path = ROOT / "README.md"
    readme_text = _normalize_whitespace(readme_path.read_text(encoding="utf-8"))

    failures: list[str] = []
    for key, templates in anchors.items():
        if key not in metrics:
            failures.append(f"Anchor key '{key}' missing from metrics payload")
            continue
        value = metrics[key]
        candidates = _format_candidates(value)
        matched = False
        for template in templates:
            for cand in candidates:
                phrase = template.format(cand)
                if phrase in readme_text:
                    matched = True
                    break
            if matched:
                break
        if not matched:
            failures.append(
                f"Metric '{key}'={value!r} not found in README.md via anchors {templates}"
            )

    if failures:
        for fail in failures:
            print(f"RECEIPTS FAIL: {fail}")
        return 1

    print(f"Receipts OK: {len(anchors)} anchored metrics verified directly in README.md.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
