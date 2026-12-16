# MLflow run comparison

Captured from the local tracking store (`mlflow.db`, sqlite) with the MLflow
client, not typed by hand. Four runs: one per candidate with cross-validated
metrics only, then the final run with the single test evaluation and the model
artifact.

| run name | model_type | stage | CV MAE (EGP) | test MAE (EGP) | test R2 | run id |
| --- | --- | --- | --- | --- | --- | --- |
| candidate-dummy_mean | dummy_mean | candidate_cv | 12882 | not scored (by design) | not scored (by design) | `ca27cd3dac3049f3b99746004b7b7dc7` |
| candidate-ridge | ridge | candidate_cv | 10693 | not scored (by design) | not scored (by design) | `53d5eff82e244f8e86b8856b256d9798` |
| candidate-gradient_boosting | gradient_boosting | candidate_cv | 10734 | not scored (by design) | not scored (by design) | `8f94d7f242c94e0da762c603bad28350` |
| final-ridge | ridge | final | nan | 10864 | 0.315 | `080ee9998ff64366ad390b8552f9d1b7` |

The model artifact is logged only on the final run, so the candidate runs
cannot be mistaken for evaluated models.
