"""Tests that releases publish only from the checked Release Please outputs.

The shared release-please-python.yml reports `release_created` and `tag_name`
only for a release it has checked. Build, publish and docs run in the same
run as that job and are gated on its outputs, so no other release starts a
publish.
"""

import pathlib
import re
from typing import Any

import yaml

WORKFLOWS = pathlib.Path(__file__).parents[1] / ".github" / "workflows"
RELEASE_PLEASE = "meridianlabs-ai/actions/.github/workflows/release-please-python.yml@"
RELEASE_CREATED = "${{ needs.release-please.outputs.release_created }}"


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
    publishing = {
        f"{name}:{job_name}"
        for name, workflow in workflows().items()
        for job_name, job in workflow["jobs"].items()
        if "environment" in job
        or (job.get("permissions") or {}).get("id-token") == "write"
    }
    assert publishing == {"release.yaml:publish", "release.yaml:docs"}, publishing

    for name in ("build", "publish", "docs"):
        job = jobs[name]
        assert "release-please" in needs(job), name
        assert job["if"] == RELEASE_CREATED, name
    assert "build" in needs(jobs["publish"])
    assert "publish" in needs(jobs["docs"])
    assert jobs["publish"]["environment"]["name"] == "pypi"
    assert jobs["docs"]["with"]["tag"] == "${{ needs.release-please.outputs.tag_name }}"
