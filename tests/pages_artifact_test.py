"""Offline regression tests for the Pages artifact readiness gate."""

import copy
import runpy
import unittest
from pathlib import Path
from urllib.error import URLError

module = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts" / "wait-pages-artifact.py"))
ready = module["ready"]
wait = module["wait"]
SHA = "a" * 40
ARTIFACT = {
    "name": "github-pages", "id": 7, "expired": False,
    "workflow_run": {"id": 3, "head_sha": SHA},
}


class ArtifactTests(unittest.TestCase):
    def test_exact_artifact(self):
        self.assertTrue(ready({"artifacts": [ARTIFACT]}, 7, 3, SHA))

    def test_eventual_visibility(self):
        results = iter([{"artifacts": []}, {"artifacts": [ARTIFACT]}])
        sleeps = []
        self.assertTrue(wait(lambda: next(results), 7, 3, SHA, sleep=sleeps.append))
        self.assertEqual(sleeps, [6])

    def test_times_out_bounded(self):
        sleeps = []
        self.assertFalse(wait(lambda: {"artifacts": []}, 7, 3, SHA, sleep=sleeps.append, attempts=3))
        self.assertEqual(sleeps, [6, 6])

    def test_transient_network_failure(self):
        results = iter([URLError("temporary"), {"artifacts": [ARTIFACT]}])
        def fetch():
            result = next(results)
            if isinstance(result, Exception):
                raise result
            return result
        self.assertTrue(wait(fetch, 7, 3, SHA, sleep=lambda _: None))

    def test_reject_wrong_id_expired_run_commit(self):
        for field, value in [("id", 8), ("expired", True),
                             ("workflow_run", {"id": 4, "head_sha": SHA}),
                             ("workflow_run", {"id": 3, "head_sha": "b" * 40})]:
            with self.subTest(field=field):
                artifact = copy.deepcopy(ARTIFACT)
                artifact[field] = value
                with self.assertRaises(ValueError):
                    ready({"artifacts": [artifact]}, 7, 3, SHA)

    def test_reject_duplicate_artifacts(self):
        with self.assertRaises(ValueError):
            ready({"artifacts": [ARTIFACT, ARTIFACT]}, 7, 3, SHA)


if __name__ == "__main__":
    unittest.main()
