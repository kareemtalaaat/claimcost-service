#!/usr/bin/env bash
set -euo pipefail

{
  echo "== /health =="
  curl -sS -i http://localhost:8000/health
  echo
  echo "== whoami inside the running container =="
  docker exec claimcost whoami
  docker exec claimcost id
  echo
  echo "== /predict with a valid body =="
  curl -sS -i -X POST http://localhost:8000/predict \
    -H 'content-type: application/json' \
    -d @scripts/sample_request.json
  echo
  echo "== /predict with a wrong type, expect 422 =="
  curl -sS -i -X POST http://localhost:8000/predict \
    -H 'content-type: application/json' \
    -d '{"driver_age":"thirty five","vehicle_age_years":4,"annual_mileage_km":15000,"prior_claims":1,"vehicle_type":"suv"}'
  echo
  echo "== 422 schema published for POST /predict =="
  curl -sS http://localhost:8000/openapi.json | python -c "import json,sys; d=json.load(sys.stdin); print(json.dumps(d['paths']['/predict']['post']['responses'].get('422'), indent=1))"
  echo
  echo "== container logs =="
  docker logs claimcost
} 2>&1 | tee ci-evidence.log
