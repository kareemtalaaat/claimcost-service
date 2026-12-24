# The four captures the brief asks for

The brief asks for four screenshots in `docs/`: an MLflow run comparison, the
pytest result, a Swagger `/docs` 422 example, and a running Docker container.
This machine has no Docker daemon, so the container work happens on GitHub
Actions; the log of that run is here. Everything else is captured output from the
real tools.

| Required | What is here | Status |
| --- | --- | --- |
| MLflow run comparison | `mlflow_run_comparison.md`, generated from the local sqlite tracking store with the MLflow client | **real**, four runs with their metrics and run ids |
| pytest result | `pytest_output.txt` and `ci_evidence.md` (the suite run inside the built container in CI) | **real**, 17 passed, in the container |
| Swagger `/docs` 422 example | `api_422_example.md`, a real request and a real 422 body captured through `TestClient` | **real response**, but the rendered Swagger page itself was not screenshotted because there is no browser here |
| Running Docker container | `screenshots/ci_run.png` (the run page: green, commit, artifact) plus `ci_job_log.txt` (the full job log) and `ci_evidence.md` (the key lines) | **real**, from the GitHub Actions run |
| The job log page itself | `ci_job_log.txt` | GitHub shows job logs only to a signed-in account, so the log is committed as text rather than screenshotted |

Nothing here is a mock-up. The two gaps are stated rather than filled with an
image that was not produced.
