# Evaluation: baseline-log-rules

Prompt v2, evidence checker off, knowledge base off. Simulated tickets.

| Metric | all | dev | test |
|---|---|---|---|
| Correct root cause | 16/24 (67%) | 11/12 (92%) | 5/12 (42%) |
| Correct on solvable tickets | 12/20 (60%) | 9/10 (90%) | 3/10 (30%) |
| Admitted missing data when it should | 4/4 (100%) | 2/2 (100%) | 2/2 (100%) |
| Wrong cause stated as fact | 1/24 (4%) | 0/12 (0%) | 1/12 (8%) |
| Key evidence cited (average) | 38% | 55% | 20% |
| Escalation decision correct | 23/24 (96%) | 12/12 (100%) | 11/12 (92%) |
| Answers rejected by the checker | 0 | 0 | 0 |

## Mistakes

| Ticket | Expected | Answer |
|---|---|---|
| TCK-002 | expired_api_key | rate_limited |
| TCK-008 | plan_limit_reached | insufficient_evidence |
| TCK-010 | webhook_url_wrong | insufficient_evidence |
| TCK-012 | webhook_secret_mismatch | insufficient_evidence |
| TCK-014 | webhook_disabled | insufficient_evidence |
| TCK-017 | duplicate_sku | insufficient_evidence |
| TCK-018 | timezone_misconfigured | insufficient_evidence |
| TCK-020 | platform_incident | insufficient_evidence |
