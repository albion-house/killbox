#!/usr/bin/env python3
"""Wait for the exact uploaded Pages artifact to appear in run metadata."""

import json
import os
import re
import time
from urllib.error import URLError
from urllib.request import Request, urlopen


def ready(payload, artifact_id, run_id, sha):
    artifacts = [a for a in payload["artifacts"] if a["name"] == "github-pages"]
    if not artifacts:
        return False
    if len(artifacts) != 1 or artifacts[0]["id"] != artifact_id:
        raise ValueError("Unexpected or duplicate github-pages artifact; refusing deploy.")
    artifact = artifacts[0]
    run = artifact["workflow_run"]
    if artifact["expired"] is not False or run["id"] != run_id or run["head_sha"] != sha:
        raise ValueError("Artifact expired or does not belong to this run and commit.")
    return True


def wait(fetch, artifact_id, run_id, sha, sleep=time.sleep, attempts=10):
    for index in range(attempts):
        try:
            if ready(fetch(), artifact_id, run_id, sha):
                return True
        except (URLError, TimeoutError):
            # A transient network error must not permit an unverified deploy.
            pass
        if index + 1 < attempts:
            sleep(6)
    return False


def main():
    repository = os.environ["GITHUB_REPOSITORY"]
    run_id = int(os.environ["GITHUB_RUN_ID"])
    artifact_id = int(os.environ["EXPECTED_ARTIFACT_ID"])
    sha = os.environ["GITHUB_SHA"]
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
        raise ValueError("Invalid repository name")
    if run_id <= 0 or artifact_id <= 0 or not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise ValueError("Invalid artifact, run or commit identifier")
    url = (
        f"https://api.github.com/repos/{repository}/actions/runs/{run_id}/artifacts"
        "?name=github-pages&per_page=100"
    )

    def fetch():
        request = Request(url, headers={"Accept": "application/vnd.github+json"})
        with urlopen(request, timeout=8) as response:
            return json.load(response)

    # Public repository metadata requires no API token or added permissions.
    if not wait(fetch, artifact_id, run_id, sha):
        raise SystemExit("Pages artifact metadata not visible; refusing unverified deploy.")
    print(f"Verified Pages artifact {artifact_id} for run {run_id}.")


if __name__ == "__main__":
    main()
