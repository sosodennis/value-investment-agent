"""Check engineering runbook placement and local Markdown references offline."""

from __future__ import annotations

import argparse
import posixpath
import subprocess
from functools import cached_property
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

from github_slugger import GithubSlugger
from markdown_it import MarkdownIt

ENTRY_DOCUMENTS = {
    "AGENTS.md",
    "docs/README.md",
    "docs/issue-worktree-lifecycle.md",
    "fundamental-service/README.md",
    "fundamental-service/docs/operations-runbook.md",
    "finance-agent-core/docs/standards/refactor_lessons_and_cross_agent_playbook.md",
}
PARSER = MarkdownIt("commonmark")


class Snapshot:
    """Read current files or immutable Git objects without changing the checkout."""

    def __init__(self, root: Path, ref: str | None = None):
        self.root = root
        self.ref = ref
        self.documents: dict[str, tuple[set[str], tuple[str, ...]]] = {}

    def git(self, *args: str) -> bytes:
        return subprocess.check_output(["git", "-C", str(self.root), *args])

    @cached_property
    def files(self) -> set[str]:
        if self.ref:
            raw = self.git("ls-tree", "-rz", "--name-only", self.ref)
        else:
            raw = self.git(
                "ls-files", "-z", "--cached", "--others", "--exclude-standard"
            )
        files = set(raw.decode().strip("\0").split("\0")) - {""}
        return files if self.ref else {p for p in files if (self.root / p).is_file()}

    def exists(self, path: str) -> bool:
        return (
            path == "."
            or path in self.files
            or any(p.startswith(path.rstrip("/") + "/") for p in self.files)
        )

    def text(self, path: str) -> str:
        raw = (
            self.git("show", f"{self.ref}:{path}")
            if self.ref
            else (self.root / path).read_bytes()
        )
        return raw.decode("utf-8")

    def document(self, path: str) -> tuple[set[str], tuple[str, ...]]:
        if path in self.documents:
            return self.documents[path]
        tokens = PARSER.parse(self.text(path))
        slugger = GithubSlugger()
        anchors: set[str] = set()
        links: list[str] = []
        for index, token in enumerate(tokens):
            if token.type == "heading_open":
                children = tokens[index + 1].children or []
                title = "".join(
                    child.content
                    for child in children
                    if child.type in {"text", "code_inline", "image"}
                )
                anchors.add(slugger.slug(title))
            for child in token.children or []:
                if child.type == "link_open":
                    links.append(child.attrGet("href") or "")
                elif child.type == "image":
                    links.append(child.attrGet("src") or "")
        self.documents[path] = anchors, tuple(links)
        return self.documents[path]


def local_target(source: str, href: str) -> tuple[str, str] | None:
    url = urlsplit(href)
    if url.scheme or url.netloc:
        return None
    path = unquote(url.path)
    # Leading / denotes a rendered-site route, not a repository-relative link.
    if path.startswith("/"):
        return None
    target = (
        posixpath.normpath(posixpath.join(posixpath.dirname(source), path))
        if path
        else source
    )
    return target, unquote(url.fragment)


def problem(snapshot: Snapshot, target: str, fragment: str) -> str | None:
    if target == ".." or target.startswith("../"):
        return "outside repository"
    if not snapshot.exists(target):
        return "missing file"
    if (
        fragment
        and target.endswith(".md")
        and target in snapshot.files
        and fragment not in snapshot.document(target)[0]
    ):
        return "missing heading"
    return None


def is_runbook_candidate(path: str) -> bool:
    name = PurePosixPath(path).name.lower().replace("_", "-")
    return path.lower().endswith(".md") and "engineering" in name and "runbook" in name


def valid_runbook_path(path: str, files: set[str]) -> bool:
    if path == "docs/engineering-runbook.md":
        return True
    parts = PurePosixPath(path).parts
    return (
        len(parts) == 3
        and parts[1:] == ("docs", "engineering-runbook.md")
        and not parts[0].startswith(".")
        and any(p.startswith(parts[0] + "/src/") for p in files)
    )


def check(root: Path, base: str | None = None) -> tuple[list[str], int]:
    current = Snapshot(root)
    previous = Snapshot(root, base) if base else None
    changed = set()
    if base:
        changed = set(
            current.git("diff", "--name-only", "-z", "--no-renames", base)
            .decode()
            .strip("\0")
            .split("\0")
        ) - {""}
        changed |= current.files - previous.files
    runbooks = {p for p in current.files if is_runbook_candidate(p)}
    managed = (ENTRY_DOCUMENTS | runbooks) & current.files
    errors = [
        f"{path}: use docs/engineering-runbook.md or <module>/docs/engineering-runbook.md"
        for path in sorted(runbooks)
        if not valid_runbook_path(path, current.files)
    ]
    changed_docs = {p for p in changed if p.lower().endswith(".md")}
    removed_paths = previous.files - current.files if previous else set()
    possible_removed_directories = {
        parent.as_posix()
        for path in removed_paths
        for parent in PurePosixPath(path).parents
    }
    removed_targets = removed_paths | {
        path for path in possible_removed_directories if not current.exists(path)
    }
    changed_targets = changed_docs | removed_targets
    checked_sources = managed | changed_docs
    sources = (
        {p for p in current.files if p.lower().endswith(".md")}
        if changed_targets
        else managed
    )
    checked = 0
    for source in sorted(sources):
        for href in current.document(source)[1]:
            target = local_target(source, href)
            if target is None:
                continue
            path, fragment = target
            if source not in checked_sources and path not in changed_targets:
                continue
            checked += 1
            reason = problem(current, path, fragment)
            if not reason:
                continue
            # Outside managed entrypoints, report regressions against the same href.
            if (
                source not in managed
                and previous
                and source in previous.files
                and href in previous.document(source)[1]
                and problem(previous, path, fragment)
            ):
                continue
            errors.append(f"{source}: {href}: {reason}")
    return errors, checked


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parents[1]
    )
    parser.add_argument(
        "--base", help="Existing Git commit used to detect local link regressions"
    )
    args = parser.parse_args()
    errors, checked = check(args.root.resolve(), args.base)
    for error in errors:
        print(error)
    print(
        f"Engineering runbooks: {checked} local references checked; {len(errors)} errors."
    )
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
