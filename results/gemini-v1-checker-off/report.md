# Evaluation: gemini-3.5-flash-lite

Prompt v1, evidence checker off, knowledge base off. Simulated tickets.

| Metric | all | dev | test | hard |
|---|---|---|---|---|
| Correct root cause | 34/36 (94%) | 12/12 (100%) | 11/12 (92%) | 11/12 (92%) |
| Correct on solvable tickets | 29/30 (97%) | 10/10 (100%) | 9/10 (90%) | 10/10 (100%) |
| Admitted missing data when it should | 5/6 (83%) | 2/2 (100%) | 2/2 (100%) | 1/2 (50%) |
| Wrong cause stated as fact | 1/36 (3%) | 0/12 (0%) | 0/12 (0%) | 1/12 (8%) |
| Key evidence cited (average) | 93% | 100% | 95% | 85% |
| Escalation decision correct | 36/36 (100%) | 12/12 (100%) | 12/12 (100%) | 12/12 (100%) |
| Answers rejected by the checker | 1 | 0 | 1 | 0 |

## Mistakes

| Ticket | Expected | Answer |
|---|---|---|
| TCK-010 | webhook_url_wrong | insufficient_evidence |
| TCK-033 | insufficient_evidence | invalid_payload |
