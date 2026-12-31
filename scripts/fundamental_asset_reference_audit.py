"""Inventory Fundamental Service assets and direct repository references."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from collections import defaultdict, deque
from pathlib import Path
from typing import Any


def _tracked_files(root: Path) -> list[str]:
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=root,
        capture_output=True,
        check=True,
    )
    return [path for path in result.stdout.decode("utf-8").split("\0") if path]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _multi_pattern_matcher(
    tokens: list[str],
) -> tuple[list[dict[str, int]], list[int], list[list[str]]]:
    transitions: list[dict[str, int]] = [{}]
    failures = [0]
    outputs: list[list[str]] = [[]]
    for token in tokens:
        state = 0
        for character in token:
            next_state = transitions[state].get(character)
            if next_state is None:
                next_state = len(transitions)
                transitions[state][character] = next_state
                transitions.append({})
                failures.append(0)
                outputs.append([])
            state = next_state
        outputs[state].append(token)

    queue: deque[int] = deque()
    for state in transitions[0].values():
        queue.append(state)
    while queue:
        state = queue.popleft()
        for character, next_state in transitions[state].items():
            queue.append(next_state)
            failure = failures[state]
            while failure and character not in transitions[failure]:
                failure = failures[failure]
            failures[next_state] = transitions[failure].get(character, 0)
            outputs[next_state].extend(outputs[failures[next_state]])
    return transitions, failures, outputs


def _find_tokens(
    text: str,
    transitions: list[dict[str, int]],
    failures: list[int],
    outputs: list[list[str]],
) -> set[str]:
    state = 0
    found: set[str] = set()
    for character in text:
        while state and character not in transitions[state]:
            state = failures[state]
        state = transitions[state].get(character, 0)
        found.update(outputs[state])
    return found


def _asset_class(path: str) -> str | None:
    if path.startswith("fundamental-service/src/fundamental_service/resources/"):
        return "package-resource"
    if path.startswith("fundamental-service/tests/fixtures/"):
        return "test-fixture"
    if re.match(r"docs/acceptance/issue-500-evidence/retained-execution-v\d+/", path):
        return "retained-qualification"
    if path.startswith("fundamental-service/docs/"):
        return "fundamental-service-doc"
    if path.startswith("docs/") or "/docs/" in path:
        return "repository-doc"
    if path.startswith(".agents/skills/") or "/.agent/" in path:
        return "skill-or-agent-guidance"
    return None


def build_inventory(
    root: Path, *, tracked_paths: list[str] | None = None
) -> dict[str, Any]:
    root = root.resolve()
    tracked = _tracked_files(root) if tracked_paths is None else tracked_paths
    candidates = [path for path in tracked if _asset_class(path) is not None]
    by_basename: dict[str, list[str]] = defaultdict(list)
    for path in candidates:
        by_basename[Path(path).name].append(path)
    tokens = sorted(
        (
            token
            for token in by_basename
            if len(token) >= 9 and token not in {"README.md", "SHA256SUMS"}
        ),
        key=lambda item: (-len(item), item),
    )
    transitions, failures, outputs = _multi_pattern_matcher(tokens)
    references: dict[str, list[dict[str, object]]] = defaultdict(list)
    scanned_files = 0
    scanned_bytes = 0
    for relative in tracked:
        path = root / relative
        if path.stat().st_size > 8_000_000:
            continue
        try:
            raw = path.read_bytes()
            if b"\x00" in raw:
                continue
            text = raw.decode("utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        scanned_files += 1
        scanned_bytes += len(raw)
        for line_number, line in enumerate(text.splitlines(), start=1):
            for token in _find_tokens(line, transitions, failures, outputs):
                for asset in by_basename[token]:
                    if asset == relative:
                        continue
                    references[asset].append(
                        {
                            "path": relative,
                            "line": line_number,
                            "matched_basename": token,
                        }
                    )

    assets = []
    for relative in candidates:
        category = _asset_class(relative)
        direct_references = references.get(relative, [])
        if category == "package-resource":
            disposition = "package-data candidate; trace its loader before any change"
        elif direct_references:
            disposition = (
                "has direct text references; verify their runtime or test meaning"
            )
        else:
            disposition = "unknown; absence of a direct basename match does not prove obsolescence"
        path = root / relative
        assets.append(
            {
                "path": relative,
                "category": category,
                "size_bytes": path.stat().st_size,
                "sha256": _sha256(path),
                "direct_references": direct_references,
                "disposition": disposition,
            }
        )

    contract_path = root / "fundamental-service/architecture-import-contract.json"
    contract = json.loads(contract_path.read_bytes()) if contract_path.exists() else {}
    pyproject = (root / "fundamental-service/pyproject.toml").read_text(
        encoding="utf-8"
    )
    package_data_lines: list[str] = []
    in_package_data = False
    for line in pyproject.splitlines():
        if line.startswith("["):
            in_package_data = line == "[tool.setuptools.package-data]"
        elif in_package_data and line.strip():
            package_data_lines.append(line.strip())
    return {
        "method": "git ls-files plus a one-pass UTF-8 text scan for candidate basenames; direct text matches are discovery evidence only",
        "tracked_files": len(tracked),
        "scanned_text_files": scanned_files,
        "scanned_text_bytes": scanned_bytes,
        "candidate_assets": len(assets),
        "counts_by_category": {
            category: sum(asset["category"] == category for asset in assets)
            for category in sorted({_asset_class(path) for path in candidates})
        },
        "asset_file_count_with_direct_references": sum(
            bool(asset["direct_references"]) for asset in assets
        ),
        "asset_file_count_without_direct_references": sum(
            not asset["direct_references"] for asset in assets
        ),
        "confirmed_obsolete_asset_count": 0,
        "package_data_declaration": package_data_lines,
        "dynamic_import_inventory": contract.get("dynamic_import_inventory", []),
        "assets": assets,
    }


def _self_test() -> None:
    import tempfile

    with tempfile.TemporaryDirectory(prefix="fundamental-asset-audit-") as temporary:
        root = Path(temporary)
        paths = {
            "fundamental-service/src/fundamental_service/resources/active-resource.json": "{}\n",
            "fundamental-service/tests/fixtures/referenced-fixture.json": "{}\n",
            "docs/acceptance/issue-500-evidence/retained-execution-v1/unknown.json": "{}\n",
            "fundamental-service/pyproject.toml": '[tool.setuptools.package-data]\nfundamental_service = ["resources/*.json"]\n',
            "fundamental-service/src/fundamental_service/loader.py": (
                "RESOURCE = 'active-resource.json'\n"
                "FIXTURE = 'referenced-fixture.json'\n"
            ),
        }
        for relative, content in paths.items():
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        subprocess.run(["git", "add", "--all"], cwd=root, check=True)
        result = build_inventory(root)
        by_path = {asset["path"]: asset for asset in result["assets"]}
        resource = by_path[
            "fundamental-service/src/fundamental_service/resources/active-resource.json"
        ]
        fixture = by_path["fundamental-service/tests/fixtures/referenced-fixture.json"]
        retained = by_path[
            "docs/acceptance/issue-500-evidence/retained-execution-v1/unknown.json"
        ]
        assert resource["direct_references"]
        assert fixture["direct_references"]
        assert retained["disposition"].startswith("unknown")
        assert len(resource["sha256"]) == 64


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parents[1]
    )
    parser.add_argument("--output", type=Path)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        _self_test()
        print("Fundamental Service asset reference audit self-test passed.")
        return 0
    result = build_inventory(args.root)
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
