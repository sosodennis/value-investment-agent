"""Check that architecture guidance points to its canonical owners."""

from __future__ import annotations

import argparse
from pathlib import Path


def check(root: Path) -> list[str]:
    root = root.resolve()
    required = (
        "AGENTS.md",
        "docs/README.md",
        ".agents/skills/architecture-standard-enforcer/SKILL.md",
        "finance-agent-core/.agent/architecture-modification-planner/SKILL.md",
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
    planner_path = (
        root / "finance-agent-core/.agent/architecture-modification-planner/SKILL.md"
    )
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
            "finance-agent-core/.agent/architecture-modification-planner/SKILL.md",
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

    planner_paths = list(root.rglob("architecture-modification-planner/SKILL.md"))
    if planner_paths != [planner_path]:
        failures.append(
            "repository must retain one canonical architecture-modification-planner skill"
        )
    enforcer_paths = list(root.rglob("architecture-standard-enforcer/SKILL.md"))
    expected_enforcer = root / ".agents/skills/architecture-standard-enforcer/SKILL.md"
    if enforcer_paths != [expected_enforcer]:
        failures.append(
            "repository must retain one canonical architecture-standard-enforcer skill"
        )
    return failures


def _self_test(root: Path) -> None:
    import tempfile

    assert check(root) == [], check(root)
    with tempfile.TemporaryDirectory(prefix="architecture-guidance-") as temporary:
        minimal = Path(temporary)
        for relative in (
            "docs/README.md",
            ".agents/skills/architecture-standard-enforcer/SKILL.md",
            "finance-agent-core/.agent/architecture-modification-planner/SKILL.md",
            ".agents/skills/service-architecture-review/SKILL.md",
            "fundamental-service/docs/fundamental-enterprise-grade-target-state.md",
        ):
            path = minimal / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                "canonical architecture-standard-enforcer service-architecture-review ../.agents/skills/service-architecture-review/SKILL.md finance-agent-core/.agent/architecture-modification-planner/SKILL.md fundamental-service/docs/fundamental-enterprise-grade-target-state.md agent architecture independent services Internal service ownership and dependency direction\n",
                encoding="utf-8",
            )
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
