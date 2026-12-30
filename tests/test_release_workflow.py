"""Tests that releases publish only from the checked Release Please outputs.

The shared release-please-python.yml reports `release_created` and `tag_name`
only for a release it has checked. Build, publish and docs run in the same
run as that job and are gated on its outputs, so no other release starts a
publish. Build and docs get the tag, so they use the release's commit rather
than the run's.
"""

import pathlib
import re
from typing import Any

import yaml

WORKFLOWS = pathlib.Path(__file__).parents[1] / ".github" / "workflows"
SHARED = "meridianlabs-ai/actions/.github/workflows/"
CHECKED_RELEASE = (
    "${{ needs.release-please.outputs.release_created "
    "&& needs.release-please.outputs.tag_name != '' }}"
)
TAG_NAME = "${{ needs.release-please.outputs.tag_name }}"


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
    # Every job that can publish anywhere, in any workflow, is one of these.
    publishing = publishing_jobs(workflows())
    assert publishing == {"release.yaml:publish", "release.yaml:docs"}, publishing

    jobs = workflows()["release.yaml"]["jobs"]
    for name in ("build", "publish", "docs"):
        assert "release-please" in needs(jobs[name]), name
        assert jobs[name]["if"] == CHECKED_RELEASE, name
    assert "build" in needs(jobs["publish"])
    assert "publish" in needs(jobs["docs"])
    assert jobs["publish"]["environment"]["name"] == "pypi"


def test_build_and_docs_use_the_release_tag() -> None:
    jobs = workflows()["release.yaml"]["jobs"]
    assert jobs["build"]["with"]["tag"] == TAG_NAME
    assert jobs["docs"]["with"]["tag"] == TAG_NAME


def test_shared_release_workflows_have_one_pin() -> None:
    # Their release checks work together, so the pins move together.
    jobs = workflows()["release.yaml"]["jobs"]
    pins = set()
    for name, workflow in (
        ("release-please", "release-please-python.yml"),
        ("build", "build-python-dist.yml"),
        ("docs", "publish-docs.yml"),
    ):
        path, _, pin = jobs[name]["uses"].partition("@")
        assert path == SHARED + workflow, name
        assert re.fullmatch(r"[0-9a-f]{40}", pin), name
        pins.add(pin)
    assert len(pins) == 1, pins
