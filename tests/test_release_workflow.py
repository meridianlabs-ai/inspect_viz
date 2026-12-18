"""Tests that releases publish only from the checked Release Please outputs.

The shared release-please-python.yml reports `release_created` and `tag_name`
only for a release it has checked. Build, publish and docs run in the same
run as that job and are gated on its outputs, so no other release starts a
publish. The build packages the run's commit, so it waits for a job that
requires the release tag to name that commit.
"""

import pathlib
import re
import shutil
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
            "env.yaml": {"jobs": {"run": {"environment": "pypi"}}},
            "empty.yaml": {
                "permissions": {"id-token": "write"},
                "jobs": {"run": {"permissions": {}}},
            },
        }
    )
    assert found == {"inherits.yaml:call", "scalar.yaml:run", "env.yaml:run"}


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


BASH = shutil.which("bash")


def run_release_commit_check(
    tmp_path: pathlib.Path, tag: str, tagged: str | None
) -> subprocess.CompletedProcess[str]:
    """Run the release-commit step with a fake gh that resolves the tag to `tagged`.

    The fake is a bash function that accepts only the lookup of `tag`. PATH
    holds only an empty directory, so the step can use nothing but bash
    builtins and gh, as on the runner.
    """
    [step] = workflows()["release.yaml"]["jobs"]["release-commit"]["steps"]
    assert step["shell"] == "bash"
    assert step["env"]["TAG"] == TAG_NAME
    assert step["env"]["RUN_SHA"] == "${{ github.sha }}"
    lookup = f"api repos/owner/repo/commits/refs/tags/{tag} --jq .sha"
    answer = "return 1" if tagged is None else f"echo {tagged}"
    fake_gh = (
        "gh() {\n"
        f'  if [ "$*" != "{lookup}" ]; then\n'
        '    echo "unexpected gh call: $*" >&2; return 99\n'
        "  fi\n"
        f"  {answer}\n"
        "}\n"
    )
    env = {"PATH": str(tmp_path), "REPO": "owner/repo", "TAG": tag, "RUN_SHA": RUN_SHA}
    assert BASH is not None
    return subprocess.run(
        [BASH, "-e", "-o", "pipefail", "-c", fake_gh + step["run"]],
        env=env,
        capture_output=True,
        text=True,
    )


@pytest.mark.skipif(BASH is None, reason="the release-commit step runs in bash")
@pytest.mark.parametrize(
    ("tag", "tagged", "error"),
    [
        ("0.4.4", RUN_SHA, None),
        ("v0.4.1", RUN_SHA, None),
        (
            "0.4.4",
            "b" * 40,
            "names " + "b" * 40 + ", not this run's commit "
            f"{RUN_SHA}. Nothing was built or published. After verification and "
            "approval, a PyPI maintainer can build 0.4.4",
        ),
        ("", RUN_SHA, "is not a plain release tag"),
        ("../../heads/main", RUN_SHA, "is not a plain release tag"),
        (
            "0.4.4",
            None,
            "Could not look up the commit of the tag 0.4.4. If GitHub's API "
            "failed, choose Re-run failed jobs in this Release run.",
        ),
    ],
    ids=[
        "tag-on-run-commit",
        "v-tag-on-run-commit",
        "tag-elsewhere",
        "no-tag",
        "not-a-tag",
        "lookup-failed",
    ],
)
def test_release_commit_check(
    tmp_path: pathlib.Path, tag: str, tagged: str | None, error: str | None
) -> None:
    result = run_release_commit_check(tmp_path, tag, tagged)
    output = result.stdout + result.stderr
    assert "unexpected gh call" not in output, output
    if error is None:
        assert result.returncode == 0, output
    else:
        assert result.returncode == 1, output
        assert "::error::" in result.stdout and error in result.stdout, output
