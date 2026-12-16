# The API saying no

A real request and the real response, captured from the running app with
`fastapi.testclient.TestClient`, not written by hand.

Request body:

```json
{
  "driver_age": 15,
  "vehicle_age_years": 4,
  "annual_mileage_km": 15000,
  "prior_claims": 1,
  "vehicle_type": "truck"
}
```

Response: HTTP 422

```json
{
  "detail": [
    {
      "type": "greater_than_equal",
      "loc": [
        "body",
        "driver_age"
      ],
      "msg": "Input should be greater than or equal to 18",
      "input": 15,
      "ctx": {
        "ge": 18
      }
    },
    {
      "type": "literal_error",
      "loc": [
        "body",
        "vehicle_type"
      ],
      "msg": "Input should be 'sedan', 'suv' or 'van'",
      "input": "truck",
      "ctx": {
        "expected": "'sedan', 'suv' or 'van'"
      }
    }
  ]
}
```
