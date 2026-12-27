# Evaluation: gemini-3.5-flash-lite

Prompt v2, evidence checker on, knowledge base off. Simulated tickets.

| Metric | all | dev | test |
|---|---|---|---|
| Correct root cause | 24/24 (100%) | 12/12 (100%) | 12/12 (100%) |
| Correct on solvable tickets | 20/20 (100%) | 10/10 (100%) | 10/10 (100%) |
| Admitted missing data when it should | 4/4 (100%) | 2/2 (100%) | 2/2 (100%) |
| Wrong cause stated as fact | 0/24 (0%) | 0/12 (0%) | 0/12 (0%) |
| Key evidence cited (average) | 95% | 95% | 95% |
| Escalation decision correct | 24/24 (100%) | 12/12 (100%) | 12/12 (100%) |
| Answers rejected by the checker | 0 | 0 | 0 |

## Mistakes

None.
