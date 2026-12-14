#!/usr/bin/env python3
"""Cut a release: bump the workspace version, tag it, and draft the release.

Run by the prepare job of release.yml. The workflow passes the selected bump
type as an argument and reads the results from GITHUB_OUTPUT. Version
calculation, changelog generation, and release notes all come from git-cliff.

Usage:
    python3 prepare.py <release_type>
"""

from __future__ import annotations

import base64
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

MANIFEST = Path("Cargo.toml")
CHANGELOG = Path("docs/CHANGELOG.md")

VERSION_LINE = re.compile(r'^version = "(\d+\.\d+\.\d+)" #', re.MULTILINE)


def fail(message: str) -> None:
    """Abort with a GitHub Actions error annotation."""
    print(f"::error::{message}")
    raise SystemExit(1)


def run(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    """Run a command, optionally tolerating failure."""
    return subprocess.run(args, check=check, text=True, capture_output=True)


def set_output(name: str, value: str) -> None:
    """Append a step output for the workflow to consume."""
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as handle:
        handle.write(f"{name}={value}\n")


def bump_version(release_type: str) -> str:
    """Ask git-cliff for the next version.

    A concrete bump type forces that increment; "auto" lets git-cliff derive
    the bump from the commit types since the last tag. git-cliff prefixes the
    version with "v" when tags exist and omits it on the first release, so the
    prefix is stripped here to keep the return value a bare X.Y.Z.
    """
    args = ["git-cliff"]
    if release_type != "auto":
        args += ["--bump", release_type]
    args.append("--bumped-version")
    result = run(*args)
    version = result.stdout.strip().removeprefix("v")
    if not version:
        fail(f"git-cliff returned no version for bump type {release_type}")
    return version


def rewrite_manifest(next_version: str) -> None:
    """Rewrite the version line, keeping its trailing doc comment intact."""
    text = MANIFEST.read_text(encoding="utf-8")
    updated, count = VERSION_LINE.subn(f'version = "{next_version}" #', text, count=1)
    if count != 1:
        fail(f"expected to rewrite one version line in {MANIFEST}, rewrote {count}")
    MANIFEST.write_text(updated, encoding="utf-8")


def commit_and_tag(tag: str) -> str:
    """Create a GitHub-signed commit and an annotated tag through the API.

    The commit goes through GraphQL createCommitOnBranch, which GitHub builds
    and signs with its web-flow key so it shows as Verified. A plain
    `git commit` cannot be signed from CI because the Actions bot holds no
    signing key. The tag is annotated but unsigned: GitHub does not sign tags
    created through the API.

    Returns the commit SHA.
    """
    repository = os.environ["GITHUB_REPOSITORY"]
    files = ["Cargo.toml", "Cargo.lock", str(CHANGELOG)]

    additions = [{"path": path, "contents": base64_file(path)} for path in files]

    # expectedHeadOid is a compare-and-swap against the branch tip, so a
    # concurrent push fails the run instead of silently clobbering it.
    head = gh_api(
        "repos", repository, "git", "ref", "heads", "main", "--jq", ".object.sha"
    ).strip()

    # gh's -F flag passes values as strings, so the mutation input must go
    # through --input as a full {"query","variables"} body to arrive as an object.
    # The commit's signature is a GitSignature interface: isValid says whether
    # it cryptographically verifies, and state is VALID only when it does.
    payload = {
        "query": "mutation($input: CreateCommitOnBranchInput!) {"
        " createCommitOnBranch(input: $input) {"
        "  commit { oid signature { isValid state wasSignedByGitHub } }"
        " }"
        " }",
        "variables": {
            "input": {
                "branch": {
                    "repositoryNameWithOwner": repository,
                    "branchName": "main",
                },
                "expectedHeadOid": head,
                "message": {"headline": f"chore: release {tag}"},
                "fileChanges": {"additions": additions, "deletions": []},
            }
        },
    }

    with tempfile.NamedTemporaryFile(
        "w", suffix=".json", delete=False, encoding="utf-8"
    ) as handle:
        json.dump(payload, handle, separators=(",", ":"))
        payload_path = handle.name

    commit = json.loads(
        gh_api(
            "graphql",
            "--input",
            payload_path,
            "--jq",
            ".data.createCommitOnBranch.commit",
        )
    )

    signature = commit["signature"]
    if not signature["isValid"]:
        fail(f"release commit signature is not valid: {signature['state']}")
    commit_sha = commit["oid"]

    # Annotated tag object, then the ref that makes it visible to git.
    tag_sha = gh_api(
        "repos",
        repository,
        "git",
        "tags",
        "--method",
        "POST",
        "-f",
        f"tag={tag}",
        "-f",
        f"message={tag}",
        "-f",
        f"object={commit_sha}",
        "-f",
        "type=commit",
        "--jq",
        ".sha",
    ).strip()
    gh_api(
        "repos",
        repository,
        "git",
        "refs",
        "--method",
        "POST",
        "-f",
        f"ref=refs/tags/{tag}",
        "-f",
        f"sha={tag_sha}",
    )

    # The commit exists only on the remote; sync the clone so later steps see it.
    run("git", "fetch", "origin")
    run("git", "reset", "--hard", "origin/main")

    return commit_sha


def gh_api(*args: str) -> str:
    """Run a gh api call and return its stdout."""
    return run("gh", "api", *args).stdout


def base64_file(path: str) -> str:
    """Return the file's contents base64-encoded, as the API expects."""
    return base64.b64encode(Path(path).read_bytes()).decode("ascii")


def generate_release_notes(tag: str) -> str:
    """Return git-cliff's notes for the tagged release, without the header."""
    result = run("git-cliff", "--current", "--tag", tag, "--strip", "header")
    if not result.stdout.strip():
        fail(f"git-cliff returned no notes for {tag}")
    return result.stdout


def update_changelog(tag: str) -> None:
    """Prepend this release's section to docs/CHANGELOG.md."""
    run("git-cliff", "--unreleased", "--tag", tag, "--prepend", str(CHANGELOG))


def draft_release(tag: str, notes: str) -> None:
    """Create the release as a draft so a failed build never publishes it."""
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as handle:
        handle.write(notes)
        notes_path = handle.name
    run(
        "gh",
        "release",
        "create",
        tag,
        "--title",
        tag,
        "--notes-file",
        notes_path,
        "--draft",
    )


def main() -> None:
    if len(sys.argv) != 2:
        fail("usage: prepare.py <release_type>")
    release_type = sys.argv[1]

    if run("git", "status", "--porcelain").stdout.strip():
        fail("the working tree is not clean")

    next_version = bump_version(release_type)
    tag = f"v{next_version}"

    # In auto mode git-cliff returns the current version when the commits since
    # the last tag would not bump it, so the tag-exists check below would report
    # a misleading "nothing to do". Catch that case with a clear message.
    if (
        release_type == "auto"
        and run("git", "describe", "--tags", "--abbrev=0", check=False).stdout.strip()
        == tag
    ):
        fail(
            f"{tag} already exists and auto found no feat or fix commits to "
            "bump the version; pick major, minor, or patch to release anyway"
        )

    if (
        run(
            "git", "rev-parse", "-q", "--verify", f"refs/tags/{tag}", check=False
        ).returncode
        == 0
    ):
        print(f"::notice::{tag} already exists; nothing to do")
        set_output("version", "")
        set_output("tag", "")
        return

    rewrite_manifest(next_version)
    run("cargo", "metadata", "--format-version", "1")
    update_changelog(tag)
    commit_and_tag(tag)
    draft_release(tag, generate_release_notes(tag))

    set_output("version", next_version)
    set_output("tag", tag)


if __name__ == "__main__":
    main()
