"""Print the MLflow run with the lowest test MAE.

    python -m src.find_best
"""

from __future__ import annotations

import mlflow
from mlflow.tracking import MlflowClient

from src.config import load_config


def main() -> None:
    cfg = load_config()
    mlflow.set_tracking_uri(cfg["paths"]["mlflow_tracking_uri"])
    client = MlflowClient()
    experiment = client.get_experiment_by_name("claimcost")
    if experiment is None:
        print("no 'claimcost' experiment yet: run python -m src.train first")
        return
    runs = client.search_runs(
        [experiment.experiment_id],
        order_by=["metrics.test_mae_egp ASC"],
        max_results=10,
    )
    if not runs:
        print("no runs logged yet")
        return
    print(f"{len(runs)} runs, lowest test MAE first:")
    for run in runs:
        m = run.data.metrics
        print(f"  {run.info.run_id}  {run.data.tags.get('model_type', '?'):18s} "
              f"test MAE {m.get('test_mae_egp', float('nan')):,.0f} EGP  "
              f"R2 {m.get('test_r2', float('nan')):.3f}")
    best = runs[0]
    print(f"\nbest run: {best.info.run_id} ({best.data.tags.get('model_type')})")
    print(f"artifact uri: {best.info.artifact_uri}")


if __name__ == "__main__":
    main()
