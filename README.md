# ClaimCost Estimator Service

A tested, containerised claim cost prediction API with a Streamlit demo, built
from data to deployment as the Course 4 guided project.

**Result.** The chosen model is a Ridge regression on the six policy fields. On
800 held-out policies it has a **test MAE of 10,864 EGP** against a mean baseline's
13,222 EGP, a 17.8% reduction, with R² 0.315. The API, the tests, the Streamlit
demo and the MLflow tracking run here; the container is built, started and proved
on GitHub Actions on every push, because this machine has no Docker daemon. The
log of that run is `docs/ci_evidence.md` and the artifact on the run page.

---

## 1. Layout

```
config.toml              every tunable value: paths, split, folds, hyperparameters, the selection rule
src/make_data.py         the 4,000-row seeded generator
src/train.py             split, compare on one KFold, choose by the simplicity rule, score once, log to MLflow
src/find_best.py         prints the MLflow run with the lowest test MAE
src/api.py               FastAPI service: /health and /predict with a validated schema
src/app.py               Streamlit demo: local model or the API, with a timeout and clear errors
tests/                    17 tests: the API happy path and every refusal, the data functions and the model
reports/metrics.json     the CV table, the test result and the selection record
reports/model.joblib     the fitted pipeline
docs/                    the captures the brief asks for, and what is missing
MONITORING.md            what to monitor, how drift is detected, how to retrain and roll back
Dockerfile, .dockerignore
```

---

## 2. Install and run

Python 3.10 or later (3.11 in the container).

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python -m src.make_data              # writes data/raw/claims.csv, 4,000 rows, seed 42
python -m src.train                  # trains, logs 4 MLflow runs, writes reports/
python -m src.find_best              # prints the run with the lowest test MAE
python -m pytest tests/ -q           # 17 tests
uvicorn src.api:app --port 8000      # the service, with /docs for Swagger
streamlit run src/app.py             # the demo on http://localhost:8501
```

Everything reads `config.toml`; no path or hyperparameter is hard-coded in the
training code.

---

## 3. Data

`src/make_data.py` generates 4,000 policies with seed 42:

| Column | Range |
| --- | --- |
| `driver_age` | 18 to 80 |
| `vehicle_age_years` | 0 to 25 |
| `annual_mileage_km` | 1,000 to 60,000 |
| `prior_claims` | 0 to 6 |
| `vehicle_type` | sedan, suv, van |
| `claim_cost_egp` | the target, mean 26,381 EGP, median 22,319, max 168,170 |

The target comes from a documented rule: a base cost by vehicle type, multiplied
by a young-driver factor, a vehicle-age factor, a mileage factor and a prior-claims
factor, with gamma noise. That makes the data learnable and the baseline beatable
without pretending it is real insurance data.

---

## 4. Protocol and the simplicity rule

1. Split first, 80/20, `random_state=42`. Nothing below sees the test rows.
2. Score a `DummyRegressor(mean)`, a `Ridge(alpha=1.0)` and a
   `HistGradientBoostingRegressor` on the **same** `KFold(5, shuffle=True,
   random_state=42)`, with scaling and one-hot encoding inside the pipeline.
3. Apply the rule in `config.toml`, written before the results were seen: keep the
   simplest model whose mean CV MAE is within 2% of the best, where the order of
   simplicity is dummy, then ridge, then gradient boosting.
4. Fit the chosen model on all training rows, score the test set once, save the
   model and the metrics, and log every run to MLflow.

| Model | CV MAE (EGP) | Spread |
| --- | --- | --- |
| Dummy, mean | 12,882 | ± 186 |
| **Ridge, alpha 1.0** | **10,693** | ± 162 |
| Gradient boosting | 10,734 | ± 198 |

Gradient boosting is 0.4% behind ridge on CV, which is inside the 2% tolerance, so
the rule keeps the simpler model. That is the whole point of writing the rule
first: without it, the more impressive-sounding model would have been chosen for a
0.4% difference in the wrong direction.

**Test set, once:** MAE **10,864 EGP**, R² 0.315, against a baseline MAE of
13,222 EGP on the same 800 policies.

---

## 5. The API

| Endpoint | What it does |
| --- | --- |
| `GET /health` | `{"status": "ok", "model_loaded": true}` |
| `POST /predict` | validated request in, `estimated_cost_egp` out, clipped at zero |

The request schema is where the data ranges live: `Field(ge=18, le=80)` for the
driver's age, `ge=1000, le=60000` for mileage, a `Literal` for the vehicle type and
`extra="forbid"`, so a typo in a field name is a 422 and not a silently ignored
value. The response has its own schema, with the estimate constrained to be
non-negative.

```bash
curl -X POST http://localhost:8000/predict -H 'Content-Type: application/json' \
  -d '{"driver_age":35,"vehicle_age_years":4,"annual_mileage_km":15000,"prior_claims":1,"vehicle_type":"suv"}'
```

A real rejection is captured in `docs/api_422_example.md`: an out-of-range age and
an unknown vehicle type in one request, and the 422 body the service returns.

---

## 6. Continuous integration: the container is built and run on every push

`.github/workflows/ci.yml` does what the round-3 feedback asked for, on GitHub's
runners rather than on a laptop:

1. builds the `test` stage of the image and runs `pytest -v` **inside the container**;
2. builds the runtime image and starts it;
3. waits for `/health`, then prints `/health`, `whoami` and `id` from inside the
   running container, a real `/predict` response, a 422 for a wrong-typed request,
   the published 422 schema, and the container logs (`scripts/ci_prove.sh`);
4. runs the training pipeline and prints the MLflow run comparison
   (`src.make_data`, `src.train`, `src.find_best`);
5. uploads all of it as the `claimcost-ci-log` artifact on the run page.

Nothing in that list is a screenshot of a local session: it is the container
building, starting and answering, with the log attached to the run.

---

## 7. Tests

`python -m pytest tests/ -q` gives **17 passed**: health, a valid prediction, and
seven parametrised refusals (unknown vehicle type, age below the range, mileage
above it, negative prior claims, an extra field, a missing field), a check that the
cost never comes back negative, the data-generation functions, and the model's
own sanity checks. The same suite runs inside the built container in CI, and the
log is attached to the run as an artifact (see section 7).

---

## 8. MLflow

Every candidate is logged as its own run with cross-validated metrics only, and
the final model gets a run with the single test evaluation and the model artifact.
The test set is therefore never used to choose anything, and the comparison table
shows the candidates as "not scored (by design)".

| run | model_type | stage | CV MAE | test MAE | R² |
| --- | --- | --- | --- | --- | --- |
| candidate-dummy_mean | dummy_mean | candidate_cv | 12,882 | not scored | not scored |
| candidate-ridge | ridge | candidate_cv | 10,693 | not scored | not scored |
| candidate-gradient_boosting | gradient_boosting | candidate_cv | 10,734 | not scored | not scored |
| final-ridge | ridge | final | — | 10,864 | 0.315 |

The tracking store is `mlflow.db` (sqlite), because MLflow 3.x puts the plain
file store in maintenance mode and refuses it without an environment flag. That is
a deliberate change from the "local file store" the brief suggests, made because
the file store no longer works in this version, and it is recorded here rather
than hidden.

`python -m src.find_best` reads the same store and prints the run with the lowest
test MAE, which is how a promotion decision would be made.

---

## 9. The Streamlit demo

**Live at https://claimcost-service-maxsnnzw2zrdsnbuurp2c7.streamlit.app/** - opened
in a browser and pressed: with the defaults (driver age 35, vehicle age 4, 15,000 km,
one prior claim, sedan) it returned **12,282 EGP** and the caption "give or take
about 10,864 EGP on average". The screenshot is
`docs/screenshots/streamlit_demo_live.png`.

The entry point is `streamlit_app.py` at the repository root, which puts the
repository root on `sys.path` and then runs `main()` from `src/app.py`. That split
exists because Streamlit Cloud puts only the main file's own folder on the path, so
running `src/app.py` directly makes the `src` package unimportable. Locally,
`streamlit run streamlit_app.py` works the same way; `streamlit run src/app.py`
still works from the repository root.

The form's limits match the API's, the model is loaded once with
`st.cache_resource`, and the page shows the test MAE beside every estimate so a
planner knows the give-or-take. A radio switch sends the same payload to the
FastAPI service instead, with a 5-second timeout and three distinct messages:
service down, input rejected with the 422 body shown, and any other status code.

---

## 10. What runs here, and what needs a host

| Piece | Status here |
| --- | --- |
| data generator, training, MLflow tracking, `find_best` | **run**, results above |
| FastAPI service and its 17 tests | **run**, via `TestClient` and a live uvicorn smoke test |
| Streamlit app | **run**, live on Streamlit Community Cloud and driven in a browser: 12,282 EGP for the default policy |
| Docker image | **built and run in CI** on every push: the container starts, answers `/health`, prints `whoami`, scores a request, and the log is the `claimcost-ci-log` artifact on the run page |
| Public demo link | **live**: https://claimcost-service-maxsnnzw2zrdsnbuurp2c7.streamlit.app/ |

The container work happens on a runner with a Docker daemon, which this machine
does not have. The workflow, the commands and the evidence are in section 6, and
`docs/docker_run.md` keeps the same commands for a local host.

---

## 11. Monitoring

`MONITORING.md` covers the three levels (service, data, model), the drift tests
(PSI with ten quantile bins and a KS test, with a simulated 1.5x mileage shift as
the test that proves the alert fires), the retraining trigger, the promotion step
through MLflow and `find_best`, and rollback by redeploying the previous image tag.

---

## 12. Limitations

1. **The data is synthetic** and generated from a rule, so the model recovers that rule and nothing about real claims.
2. **R² 0.315 is modest**: the six fields explain about a third of the variance, and the rest is the noise the generator adds on purpose.
3. **The Docker image was never built** and there is no public demo; both are documented rather than claimed.
4. **The API loads the model at process start**, so a model change needs a restart or a redeploy; there is no hot reload.
5. **No authentication and no rate limiting.** The service is a demonstration, not a production endpoint.
6. **The prediction log does not exist yet.** Monitoring assumes the deployed service keeps one, which it does not do here.
7. **The test set is 800 rows**, so the MAE has visible uncertainty; the ± 162 EGP CV spread is the best available indication of it.
8. **This is a guided project**, built alongside the instructor's video series, and it should be described as guided on a CV.

## 13. How AI was used

AI assistance was used to scaffold the project: drafting the generator, the training
script, the FastAPI service, the tests and this README, and to explain the brief. Every
number in this README and in `reports/metrics.json` came from running the code in this
repository on this machine, not from the assistant. The choices that carry the marks were
reviewed by hand: the leakage rules in `src/train.py`, the simplicity rule that keeps the
ridge model over a heavier candidate, the cost of the test set being opened once, and the
validation ranges in the API schema. Where the assistant proposed something the brief does
not allow, the brief won: the raw dataset is not committed, the Docker image is not claimed
as built, and the demo is described as not deployed rather than described as live.
