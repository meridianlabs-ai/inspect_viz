"""Tests that releases publish only from the checked Release Please outputs.

The shared release-please-python.yml reports `release_created` and `tag_name`
only for a release it has checked. Build, publish and docs run in the same
run as that job and are gated on its outputs, so no other release starts a
publish. The build packages the run's commit, so it waits for a job that
requires the release tag to name that commit.
"""

import os
import pathlib
import re
import stat
import subprocess
from typing import Any

import pytest
import yaml

WORKFLOWS = pathlib.Path(__file__).parents[1] / ".github" / "workflows"
RELEASE_PLEASE = "meridianlabs-ai/actions/.github/workflows/release-please-python.yml@"
RELEASE_CREATED = "${{ needs.release-please.outputs.release_created }}"
TAG_NAME = "${{ needs.release-please.outputs.tag_name }}"
RUN_SHA = "a" * 40


def workflows() -> dict[str, dict[Any, Any]]:
    return {
        path.name: yaml.safe_load(path.read_text())
        for path in sorted([*WORKFLOWS.glob("*.yml"), *WORKFLOWS.glob("*.yaml")])
    }


def triggers(workflow: dict[Any, Any]) -> list[str]:
    # PyYAML reads the `on` key as True.
    on: str | list[str] | dict[str, Any] = workflow[True if True in workflow else "on"]
    return [on] if isinstance(on, str) else list(on)


def needs(job: dict[str, Any]) -> list[str]:
    value = job.get("needs", [])
    return [value] if isinstance(value, str) else list(value)


def permissions(workflow: dict[Any, Any], job: dict[str, Any]) -> dict[str, str]:
    """A job's permissions map: its own, else the workflow's."""
    value = job.get("permissions", workflow.get("permissions"))
    if isinstance(value, str):
        assert value in ("read-all", "write-all"), value
        return {"id-token": "write"} if value == "write-all" else {}
    return dict(value or {})


def publishing_jobs(all_workflows: dict[str, dict[Any, Any]]) -> set[str]:
    """Jobs, reusable calls included, with an environment or an OIDC token."""
    return {
        f"{name}:{job_name}"
        for name, workflow in all_workflows.items()
        for job_name, job in workflow["jobs"].items()
        if "environment" in job or permissions(workflow, job).get("id-token") == "write"
    }


def test_publishing_jobs_includes_inherited_permissions() -> None:
    found = publishing_jobs(
        {
            "inherits.yaml": {
                "permissions": {"id-token": "write"},
                "jobs": {"call": {"uses": "owner/repo/.github/workflows/x.yml@sha"}},
            },
            "scalar.yaml": {"permissions": "write-all", "jobs": {"run": {}}},
            "read.yaml": {"permissions": "read-all", "jobs": {"run": {}}},
        }
    )
    assert found == {"inherits.yaml:call", "scalar.yaml:run"}


def test_no_workflow_runs_on_release_events() -> None:
    on_release = [
        name
        for name, workflow in workflows().items()
        if "release" in triggers(workflow)
    ]
    assert on_release == [], f"publish from release.yaml instead: {on_release}"


def test_publishing_jobs_are_gated_on_the_checked_release() -> None:
    release = workflows()["release.yaml"]
    jobs = release["jobs"]
    uses = jobs["release-please"]["uses"]
    assert uses.startswith(RELEASE_PLEASE), uses
    assert re.fullmatch(r"[0-9a-f]{40}", uses.split("@")[1].split()[0])

    # Every job that can publish anywhere, in any workflow, is one of these.
    publishing = publishing_jobs(workflows())
    assert publishing == {"release.yaml:publish", "release.yaml:docs"}, publishing

    for name in ("release-commit", "notify-approval", "build", "publish", "docs"):
        job = jobs[name]
        assert "release-please" in needs(job), name
        assert job["if"] == RELEASE_CREATED, name
    assert "release-commit" in needs(jobs["build"])
    assert "build" in needs(jobs["publish"])
    assert "publish" in needs(jobs["docs"])
    assert jobs["publish"]["environment"]["name"] == "pypi"
    assert jobs["docs"]["with"]["tag"] == TAG_NAME


def test_slack_ping_runs_outside_release_please() -> None:
    jobs = workflows()["release.yaml"]["jobs"]
    assert jobs["release-please"]["with"]["approval-ping"] is False
    assert "SLACK_APPROVALS_WEBHOOK_URL" not in jobs["release-please"]["secrets"]
    for name, job in jobs.items():
        if name != "notify-approval":
            assert "notify-approval" not in needs(job), name


def run_release_commit_check(
    tmp_path: pathlib.Path, tag: str, tagged: str | None
) -> subprocess.CompletedProcess[str]:
    """Run the release-commit step with a fake gh that resolves tags to `tagged`."""
    [step] = workflows()["release.yaml"]["jobs"]["release-commit"]["steps"]
    assert step["env"]["TAG"] == TAG_NAME
    assert step["env"]["RUN_SHA"] == "${{ github.sha }}"
    gh = tmp_path / "gh"
    gh.write_text(
        "#!/bin/sh\n" + ("exit 1\n" if tagged is None else f"echo {tagged}\n")
    )
    gh.chmod(gh.stat().st_mode | stat.S_IEXEC)
    env = {
        "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
        "REPO": "owner/repo",
        "TAG": tag,
        "RUN_SHA": RUN_SHA,
    }
    return subprocess.run(
        ["bash", "-e", "-o", "pipefail", "-c", step["run"]],
        env=env,
        capture_output=True,
        text=True,
    )


@pytest.mark.parametrize(
    ("tag", "tagged", "passes"),
    [
        ("0.4.4", RUN_SHA, True),
        ("0.4.4", "b" * 40, False),
        ("", RUN_SHA, False),
        ("0.4.4", None, False),
    ],
    ids=["tag-on-run-commit", "tag-elsewhere", "no-tag", "lookup-failed"],
)
def test_release_commit_check(
    tmp_path: pathlib.Path, tag: str, tagged: str | None, passes: bool
) -> None:
    result = run_release_commit_check(tmp_path, tag, tagged)
    assert (result.returncode == 0) == passes, result.stdout + result.stderr
