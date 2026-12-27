# Evaluation: gemini-3.5-flash-lite

Prompt v2, evidence checker on, knowledge base off. Simulated tickets.

| Metric | all | dev | test | hard |
|---|---|---|---|---|
| Correct root cause | 35/36 (97%) | 12/12 (100%) | 12/12 (100%) | 11/12 (92%) |
| Correct on solvable tickets | 29/30 (97%) | 10/10 (100%) | 10/10 (100%) | 9/10 (90%) |
| Admitted missing data when it should | 6/6 (100%) | 2/2 (100%) | 2/2 (100%) | 2/2 (100%) |
| Wrong cause stated as fact | 0/36 (0%) | 0/12 (0%) | 0/12 (0%) | 0/12 (0%) |
| Key evidence cited (average) | 88% | 95% | 95% | 75% |
| Escalation decision correct | 36/36 (100%) | 12/12 (100%) | 12/12 (100%) | 12/12 (100%) |
| Answers rejected by the checker | 0 | 0 | 0 | 0 |

## Mistakes

| Ticket | Expected | Answer |
|---|---|---|
| TCK-031 | invalid_payload | insufficient_evidence |
