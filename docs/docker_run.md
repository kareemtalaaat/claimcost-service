# The Docker step

**Built and run in CI.** This machine has no Docker daemon, so the image is built
and started on GitHub Actions on every push: `.github/workflows/ci.yml` runs the
suite inside the image, starts the container, prints `/health`, `whoami`, a real
prediction and the 422, and uploads the log. `docs/ci_evidence.md` records one
green run with its URL. The commands below are the same ones, for a local host.

```bash
# build
docker build -t claimcost-api:1.0 .

# run
docker run --rm -p 8000:8000 claimcost-api:1.0

# check it answers, in another shell
curl http://localhost:8000/health
curl -X POST http://localhost:8000/predict \
  -H 'Content-Type: application/json' \
  -d '{"driver_age":35,"vehicle_age_years":4,"annual_mileage_km":15000,"prior_claims":1,"vehicle_type":"suv"}'
```

What to expect: `/health` returns `{"status":"ok","model_loaded":true}`, and the
predict call returns a positive `estimated_cost_egp` in the region of 20,000 to
30,000 EGP for that policy, with a test MAE of about 10,864 EGP behind it.

What the image does, and why each line is there:

- `python:3.11-slim` is a pinned base, not `latest`.
- `requirements.txt` is copied and installed before the code, so editing a source file does not rebuild the dependency layer.
- `uvicorn src.api:app --host 0.0.0.0 --port 8000` is the same command used locally, so a container failure is a container failure and not a different entry point.
- A non-root `appuser` (uid 10001) owns `/app`, created after the install so pip still runs as root where it needs to.
- `.dockerignore` keeps `.venv`, `mlruns`, `mlflow.db`, `data/` and the tests out of the image.
