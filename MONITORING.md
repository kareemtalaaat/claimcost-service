# Monitoring, drift and rollback

## What to watch, at three levels

| Level | Signal | Where it comes from | Alert when |
| --- | --- | --- | --- |
| Service | request rate, latency p95, 5xx rate, 422 rate | the API's access log | 5xx above 1% of requests, or 422 above 10% (a spike usually means a client is sending the old schema) |
| Data | mean and standard deviation of `driver_age`, `vehicle_age_years`, `annual_mileage_km`, `prior_claims`; share of each `vehicle_type` | a daily aggregate of scored requests, stored next to the predictions | population stability index above 0.2 against the training distribution, for any feature |
| Model | rolling MAE and mean error against realised claim costs, once claims close (usually 30-60 days later) | the prediction log joined to the settled claims | rolling MAE 20% above the 10,864 EGP test MAE, or mean error beyond ±2,000 EGP |

## How drift would be detected

Two tests, run weekly on the last 30 days of scored requests against the training
distribution stored with the model:

- **PSI (population stability index)** for every feature and for the predicted cost, using ten quantile bins from the training data. The rule of thumb: below 0.1 no shift, 0.1 to 0.2 worth watching, above 0.2 a shift worth acting on.
- **Kolmogorov-Smirnov** for the numeric features, as a second opinion that does not depend on binning.

A simulated shifted feature is the test that proves the monitor works: multiply
`annual_mileage_km` by 1.5 for a sample of recent rows and confirm that PSI crosses
0.2 and the alert fires. That check belongs in the monitoring test suite, not in
the training pipeline.

## Retraining and rollback

1. **Trigger**: a PSI alert, or a rolling MAE 20% worse than the test MAE, or a new `vehicle_type` appearing in traffic.
2. **Retrain** with `python -m src.train` on the refreshed `claims.csv`. Every run is logged to MLflow with its parameters, CV and test metrics, and its model artifact.
3. **Compare** the new run with the incumbent in MLflow; `python -m src.find_best` prints the run with the lowest test MAE. Do not promote a model that is worse on CV *and* test.
4. **Promote** by replacing `reports/model.joblib` and restarting the service, or by redeploying the image with the new artifact. The API loads the model once at start, so a restart is the switch.
5. **Roll back** by redeploying the previous image tag, which carries the previous `reports/model.joblib`. Keep the last two image tags available for exactly this reason.
6. **Record** the decision in the run notes: the trigger, the run id promoted, and the rollback tag.

## What this project does not have

There is no live traffic and no scheduler here. The monitoring above is the plan
and the code to run it, not a running service, and the prediction log only exists
once the API is deployed somewhere that keeps its logs.
