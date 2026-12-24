# CI evidence: the container built, started and proved

Workflow run: https://github.com/kareemtalaaat/claimcost-service/actions/runs/51619665614
Commit: 55fcfe6. Runner: GitHub Actions ubuntu-latest, Docker on the runner.

What the log below shows, in order: the test suite running inside the built image
(17 passed), the runtime image starting, `/health` answering 200, `whoami` and `id`
inside the running container (appuser, uid 10001, not root), a real `/predict`
response, a 422 for a wrong-typed request, and the MLflow run comparison from
`python -m src.train` and `python -m src.find_best`.

```
============================= test session starts ==============================
=============================== warnings summary ===============================
======================== 17 passed, 2 warnings in 1.44s ========================
#12 [runtime 1/1] RUN useradd --create-home --uid 10001 appuser     && chown -R appuser:appuser /app
== /health ==
HTTP/1.1 200 OK
== whoami inside the running container ==
appuser
uid=10001(appuser) gid=10001(appuser) groups=10001(appuser)
== /predict with a valid body ==
HTTP/1.1 200 OK
{"estimated_cost_egp":21215.79,"model":"Ridge"}
== /predict with a wrong type, expect 422 ==
HTTP/1.1 422 Unprocessable Entity
{"detail":[{"type":"int_parsing","loc":["body","driver_age"],"msg":"Input should be a valid integer, unable to parse string as an integer","input":"thirty five"}]}
== 422 schema published for POST /predict ==
== container logs ==
dummy_mean         CV MAE 12,882 +/- 186 EGP
ridge              CV MAE 10,693 +/- 162 EGP
gradient_boosting  CV MAE 10,734 +/- 198 EGP
best CV MAE: ridge at 10,693 EGP
test MAE 10,864 EGP | baseline 13,222 EGP | R2 0.315
mlflow run logged: e7f700611e824f7ab29960237f3646b8
4 runs, lowest test MAE first:
ridge              CV MAE   10,693 EGP  test MAE 10,864 EGP
gradient_boosting  CV MAE   10,734 EGP  test MAE CV comparison only
ridge              CV MAE   10,693 EGP  test MAE CV comparison only
dummy_mean         CV MAE   12,882 EGP  test MAE CV comparison only
best run: e7f700611e824f7ab29960237f3646b8 (ridge)
```

The run page is `screenshots/ci_run.png`, the full job log is `ci_job_log.txt` (GitHub
shows logs only to a signed-in account, so it is committed as text), and the same log
is attached to the run as the `claimcost-ci-log` artifact.
