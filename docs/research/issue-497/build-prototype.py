"""Render the frozen health-overview comparison without financial calculations."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--verify-input-directory", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    index = json.loads((root / "sample-index.json").read_text())
    cases = []
    for reference in index["cases"]:
        raw = (root / reference["file"]).read_bytes()
        if hashlib.sha256(raw).hexdigest() != reference["sha256"]:
            raise ValueError(f"Frozen sample changed: {reference['file']}")
        case = json.loads(raw)
        if args.verify_input_directory:
            original = (args.verify_input_directory / case["file_name"]).read_bytes()
            if hashlib.sha256(original).hexdigest() != case["file_sha256"]:
                raise ValueError(f"Retained input changed: {case['file_name']}")
        cases.append(case)
    frozen = {**index, "cases": cases}
    colors = index["css_source"]["semantic_colors"]
    dark = index["css_source"]["dark_semantic_colors"]
    css = ":root{" + "".join(f"--{key}:{value};" for key, value in colors.items()) + "}"
    css += ".dark{" + "".join(f"--{key}:{value};" for key, value in dark.items()) + "}"
    payload = json.dumps(frozen, ensure_ascii=False, separators=(",", ":")).replace(
        "<", "\\u003c"
    )
    template = (root / "template.html").read_text()
    rendered = template.replace("/* SEMANTIC_COLORS */", css).replace(
        "/* FROZEN_SAMPLES */", payload
    )
    output = args.output or root / "prototype.html"
    output.write_text(rendered)
    print(
        json.dumps(
            {
                "output": str(output),
                "sha256": hashlib.sha256(rendered.encode()).hexdigest(),
                "cases": len(cases),
                "metrics": sum(len(case["metrics"]) for case in cases),
            }
        )
    )


if __name__ == "__main__":
    main()
