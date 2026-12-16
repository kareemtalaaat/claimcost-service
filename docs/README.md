# The four captures the brief asks for

The brief asks for four screenshots in `docs/`: an MLflow run comparison, the
pytest result, a Swagger `/docs` 422 example, and a running Docker container.
This environment has no browser and no Docker daemon, so what is here is the
honest version of each: captured output from the real tools, plus one clear gap.

| Required | What is here | Status |
| --- | --- | --- |
| MLflow run comparison | `mlflow_run_comparison.md`, generated from the local sqlite tracking store with the MLflow client | **real**, four runs with their metrics and run ids |
| pytest result | `pytest_output.txt`, the actual pytest output of `python -m pytest tests/ -q` | **real**, 9 passed |
| Swagger `/docs` 422 example | `api_422_example.md`, a real request and a real 422 body captured through `TestClient` | **real response**, but the rendered Swagger page itself was not screenshotted because there is no browser here |
| Running Docker container | `docker_run.md`, the exact commands and what to expect | **missing**: there is no Docker daemon in this environment, so the image was never built or run |

Nothing here is a mock-up. The two gaps are stated rather than filled with an
image that was not produced.
