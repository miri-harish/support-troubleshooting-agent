"""The closed list of root causes the agent may choose from."""

CAUSES = {
    "expired_api_key": "The API key the account uses has expired or was revoked.",
    "missing_scope": "The key is valid but lacks the permission scope the call needs.",
    "rate_limited": "The account sends more requests per minute than its plan allows.",
    "plan_limit_reached": "The account used up its monthly order quota.",
    "webhook_url_wrong": "The configured webhook URL does not exist or points to the wrong place.",
    "webhook_endpoint_slow": "The customer's endpoint is reachable but answers after the timeout.",
    "webhook_secret_mismatch": "The signing secret was rotated on one side only.",
    "webhook_disabled": "The webhook is switched off, so nothing is sent.",
    "invalid_payload": "The customer sends a request body that breaks the API schema.",
    "duplicate_sku": "Two products share one SKU, so stock updates hit the wrong item.",
    "timezone_misconfigured": "The account time zone is wrong, so reports are shifted.",
    "platform_incident": "A fault on our side, matching an incident in the affected component and time.",
    "insufficient_evidence": "The available data does not support any single cause.",
}

# Causes that support cannot fix alone and must hand to engineering.
ESCALATE = {"platform_incident"}
