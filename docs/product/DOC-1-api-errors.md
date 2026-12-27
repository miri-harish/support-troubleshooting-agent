# API error codes
- 401: the key is unknown, expired or revoked. Check `api_keys.status` and `expires_at`.
- 402: the monthly order quota of the plan is used up. Compare `usage_monthly.orders` with `plan_limits.orders_per_month`.
- 403: the key is valid but lacks a scope. Compare the call with `api_keys.scopes`.
- 422: the request body breaks the schema. The log names the field.
- 429: too many requests per minute for the plan. Compare `peak_requests_per_minute` with `plan_limits.requests_per_minute`.
