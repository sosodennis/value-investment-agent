"""Check that architecture guidance points to its canonical owners."""

from __future__ import annotations

import argparse
import re
import subprocess
from collections import defaultdict
from pathlib import Path

SKILL_NAME = re.compile(
    r"""^name:[ 	]*["']?([a-zA-Z0-9-]+)["']?[ 	]*$""", re.MULTILINE
)


def check_skill_entries(root: Path) -> list[str]:
    entries = subprocess.run(
        [
            "git",
            "ls-files",
            "--cached",
            "--others",
            "--exclude-standard",
            "-z",
            "--",
            ":(glob)**/SKILL.md",
        ],
        cwd=root,
        capture_output=True,
        check=True,
        encoding="utf-8",
    ).stdout
    skills_by_name: dict[str, list[str]] = defaultdict(list)
    failures = []
    for relative in sorted(set(entries.split("\0"))):
        path = Path(relative)
        entry = root / path
        if not entry.is_file():
            continue
        if path.parts[-4:-2] == (".agent", "skills") or path.parts[-3:-2] == (
            ".agent",
        ):
            failures.append(f"skill outside Codex discovery root: {relative}")
            continue
        if path.parts[-4:-2] != (".agents", "skills"):
            continue
        sections = entry.read_text(encoding="utf-8").split("---", 2)
        frontmatter = sections[1] if len(sections) == 3 and not sections[0] else ""
        names = SKILL_NAME.findall(frontmatter)
        if len(names) != 1:
            failures.append(f"skill entry must declare one name: {relative}")
            continue
        skills_by_name[names[0]].append(relative)

    for name, entries in sorted(skills_by_name.items()):
        if len(entries) > 1:
            failures.append(f"duplicate active skill {name}: {', '.join(entries)}")
    return failures


def check(root: Path) -> list[str]:
    root = root.resolve()
    required = (
        "AGENTS.md",
        "docs/README.md",
        ".agents/skills/architecture-standard-enforcer/SKILL.md",
        ".agents/skills/architecture-modification-planner/SKILL.md",
        ".agents/skills/service-architecture-review/SKILL.md",
        "fundamental-service/docs/fundamental-enterprise-grade-target-state.md",
    )
    failures = [
        f"missing canonical guidance owner: {path}"
        for path in required
        if not (root / path).is_file()
    ]
    if failures:
        return failures

    agents = (root / "AGENTS.md").read_text(encoding="utf-8")
    index = (root / "docs/README.md").read_text(encoding="utf-8")
    enforcer = (
        root / ".agents/skills/architecture-standard-enforcer/SKILL.md"
    ).read_text(encoding="utf-8")
    planner_path = root / ".agents/skills/architecture-modification-planner/SKILL.md"
    planner = planner_path.read_text(encoding="utf-8")
    service_skill_path = root / ".agents/skills/service-architecture-review/SKILL.md"
    service_skill = service_skill_path.read_text(encoding="utf-8")
    target_state = (
        root / "fundamental-service/docs/fundamental-enterprise-grade-target-state.md"
    ).read_text(encoding="utf-8")

    checks = (
        ("AGENTS.md", "architecture-standard-enforcer", agents),
        ("AGENTS.md", "service-architecture-review", agents),
        (
            "docs/README.md",
            "../.agents/skills/service-architecture-review/SKILL.md",
            index,
        ),
        (
            "service architecture skill",
            ".agents/skills/architecture-modification-planner/SKILL.md",
            service_skill,
        ),
        (
            "service architecture skill",
            "fundamental-service/docs/fundamental-enterprise-grade-target-state.md",
            service_skill,
        ),
        ("agent enforcer", "agent architecture", enforcer),
        ("planner", "independent services", planner),
        (
            "Fundamental target state",
            "Internal service ownership and dependency direction",
            target_state,
        ),
    )
    for owner, expected, content in checks:
        if expected.casefold() not in content.casefold():
            failures.append(
                f"{owner} does not point to its canonical owner: {expected}"
            )

    return failures + check_skill_entries(root)


def _self_test(root: Path) -> None:
    import tempfile

    assert check(root) == [], check(root)
    with tempfile.TemporaryDirectory(prefix="architecture-guidance-") as temporary:
        minimal = Path(temporary)
        subprocess.run(["git", "init", "--quiet", str(minimal)], check=True)
        for relative in (
            "docs/README.md",
            ".agents/skills/architecture-standard-enforcer/SKILL.md",
            ".agents/skills/architecture-modification-planner/SKILL.md",
            ".agents/skills/service-architecture-review/SKILL.md",
            "fundamental-service/docs/fundamental-enterprise-grade-target-state.md",
        ):
            source = root / relative
            path = minimal / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(source.read_bytes())
        (minimal / "AGENTS.md").write_text(
            "architecture-standard-enforcer service-architecture-review\n",
            encoding="utf-8",
        )
        failures = check(minimal)
        assert not failures, failures
        (minimal / "AGENTS.md").write_text(
            "architecture-standard-enforcer\n", encoding="utf-8"
        )
        failures = check(minimal)
        assert any(
            "service-architecture-review" in failure for failure in failures
        ), failures
        duplicate = minimal / "frontend/widget/.agents/skills/alternate/SKILL.md"
        duplicate.parent.mkdir(parents=True)
        duplicate.write_text("---\nname: architecture-standard-enforcer\n---\n")
        failures = check_skill_entries(minimal)
        assert any(
            "duplicate active skill architecture-standard-enforcer" in failure
            for failure in failures
        ), failures
        duplicate.unlink()
        legacy = minimal / "frontend/.agent/skills/old/SKILL.md"
        legacy.parent.mkdir(parents=True)
        legacy.write_text("---\nname: old\n---\n")
        failures = check_skill_entries(minimal)
        assert any(
            "skill outside Codex discovery root" in failure for failure in failures
        ), failures


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parents[1]
    )
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        _self_test(args.root)
        print("Architecture guidance owner controls passed.")
        return 0
    failures = check(args.root)
    if failures:
        for failure in failures:
            print(failure)
        return 1
    print("Architecture guidance has one canonical owner per skill and contract.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
