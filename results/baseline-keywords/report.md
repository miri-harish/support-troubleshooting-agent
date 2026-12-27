# Evaluation: baseline-keywords

Prompt v2, evidence checker off, knowledge base off. Simulated tickets.

| Metric | all | dev | test | hard |
|---|---|---|---|---|
| Correct root cause | 7/36 (19%) | 4/12 (33%) | 2/12 (17%) | 1/12 (8%) |
| Correct on solvable tickets | 5/30 (17%) | 3/10 (30%) | 1/10 (10%) | 1/10 (10%) |
| Admitted missing data when it should | 2/6 (33%) | 1/2 (50%) | 1/2 (50%) | 0/2 (0%) |
| Wrong cause stated as fact | 23/36 (64%) | 8/12 (67%) | 9/12 (75%) | 6/12 (50%) |
| Key evidence cited (average) | 0% | 0% | 0% | 0% |
| Escalation decision correct | 28/36 (78%) | 9/12 (75%) | 10/12 (83%) | 9/12 (75%) |
| Answers rejected by the checker | 0 | 0 | 0 | 0 |

## Mistakes

| Ticket | Expected | Answer |
|---|---|---|
| TCK-001 | expired_api_key | platform_incident |
| TCK-002 | expired_api_key | rate_limited |
| TCK-003 | missing_scope | expired_api_key |
| TCK-004 | missing_scope | expired_api_key |
| TCK-005 | rate_limited | platform_incident |
| TCK-006 | rate_limited | duplicate_sku |
| TCK-007 | plan_limit_reached | expired_api_key |
| TCK-008 | plan_limit_reached | platform_incident |
| TCK-011 | webhook_endpoint_slow | webhook_url_wrong |
| TCK-012 | webhook_secret_mismatch | webhook_url_wrong |
| TCK-013 | webhook_secret_mismatch | webhook_url_wrong |
| TCK-014 | webhook_disabled | webhook_url_wrong |
| TCK-016 | invalid_payload | rate_limited |
| TCK-018 | timezone_misconfigured | insufficient_evidence |
| TCK-019 | platform_incident | expired_api_key |
| TCK-020 | platform_incident | webhook_url_wrong |
| TCK-023 | insufficient_evidence | webhook_url_wrong |
| TCK-024 | insufficient_evidence | timezone_misconfigured |
| TCK-025 | expired_api_key | platform_incident |
| TCK-027 | plan_limit_reached | insufficient_evidence |
| TCK-028 | missing_scope | expired_api_key |
| TCK-029 | invalid_payload | insufficient_evidence |
| TCK-030 | webhook_endpoint_slow | webhook_url_wrong |
| TCK-031 | invalid_payload | duplicate_sku |
| TCK-032 | timezone_misconfigured | insufficient_evidence |
| TCK-033 | insufficient_evidence | webhook_url_wrong |
| TCK-034 | insufficient_evidence | platform_incident |
| TCK-035 | webhook_disabled | insufficient_evidence |
| TCK-036 | platform_incident | insufficient_evidence |
