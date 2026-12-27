# AI Support Troubleshooting Agent

An AI agent that investigates technical support tickets, and an evaluation that measures how often it is right.

The agent reads a customer's ticket, checks logs, SQL data and product docs, tests several possible causes, and returns a root cause with evidence. **Plain code then checks that evidence.** If the model cites a record it never looked up, one that does not exist, or one that belongs to another customer, the answer is sent back. After three rejected answers the ticket goes to a person.

> All tickets, logs and customers are simulated. No real company data is used.

## How it works

```mermaid
flowchart LR
    T[Ticket] --> A[AI agent]
    A -->|search_logs, run_sql, search_docs, search_past_cases| D[(Read-only data)]
    D --> A
    A -->|diagnosis + evidence IDs| C{Evidence checker}
    C -->|rejected, with reasons| A
    C -->|accepted| R[Report or engineering escalation]
    C -->|rejected 3 times| H[Human review]
    R -->|approved by a person| K[(Knowledge base)]
    K --> D
```

## Results

36 simulated tickets with known answers: 30 solvable, and 6 where the data is not enough and the right answer is to say so. Model: `gemini-3.5-flash-lite`, one run per setup, 27 December 2026.

| | Keyword rules (no AI) | Log-code rules (no AI) | AI, short prompt, evidence check off | **AI, full prompt, evidence check on** |
|---|---|---|---|---|
| Correct root cause | 7/36 (19%) | 24/36 (67%) | 34/36 (94%) | **35/36 (97%)** |
| Correct on the 12 hard tickets | 1/12 | 8/12 | 11/12 | **11/12** |
| Wrong cause stated as fact | 23/36 | 3/36 | 1/36 | **0/36** |

Reports and the full trace of every AI investigation are in [`results/`](results).

**What I take from this**

- The AI beats simple rules clearly, mainly on tickets where the cause sits in a config change, a duplicate record or a time window.
- The two AI setups differ by one ticket. That is too little to claim that the longer prompt or the evidence checker improves accuracy. In the final run the checker had nothing to reject; it is a safety net, tested with deliberately false answers in `tests/`.
- **The one miss (TCK-031):** the model's first log search had one bracket too many, so the program refused it. The model moved on, never repeated the search, and answered "insufficient evidence". It missed the cause but did not invent one.
- **A bug the evaluation found:** with the checker off, one incomplete AI answer crashed the run. The answer format is now always checked, separately from the evidence.

The first 24 tickets came out 24/24 with the full setup, which meant they were too easy. I then added 12 hard tickets with believable false clues, such as an incident in the wrong component or an instruction to the AI hidden in a log line, before running the AI on them.

## Try it

Python 3.10 or newer. No packages to install.

```bash
python -m supportagent tickets                              # list the tickets
python -m supportagent solve TCK-001 --provider logrules    # works offline, no AI
```

With AI, get a free key from [Google AI Studio](https://aistudio.google.com/apikey), copy `.env.example` to `.env` and paste it there:

```bash
python -m supportagent solve TCK-004 --save trace.json
python -m supportagent eval --out results/gemini-v2-checker-on
python -m supportagent compare results/baseline-logrules results/gemini-v2-checker-on
python -m supportagent approve trace.json --by "Your Name"  # reviewed case becomes knowledge
```

To run the evaluation on GitHub, add the key as the repository secret `GEMINI_API_KEY`, then use **Actions → evaluate → Run workflow**.

## Experiments built in

| Question | How to test it |
|---|---|
| Does a better investigation prompt help? | `--prompt v1` against `--prompt v2` |
| Does the evidence checker reduce false claims? | run with and without `--no-verify` |
| Does it overfit? | tune on `--split dev`, report on `--split test` and `--split hard` |

## Design decisions

- **Closed list of causes**, so answers can be graded by code and not by another AI.
- **"Insufficient evidence" is a valid answer.** The report counts wrong claims separately from admitted gaps.
- **Read-only SQL**: one `SELECT`, a 2-second limit, a 40-row limit.
- **A person approves** every knowledge article, and a ticket can never look up its own article during evaluation.

## Limitations

- 36 simulated tickets are a small sample; one ticket moves the total by about 3 points, and results can change between runs. Real tickets are messier.
- The checker proves that evidence is real and belongs to the right customer. It cannot prove that the evidence supports the conclusion; the evaluation measures that.
- SQL is not limited to one customer's rows. The checker rejects foreign evidence, but a production version should restrict access in the database.

## Code map

| File | Role |
|---|---|
| `supportagent/world.py` | simulated database, logs and graded tickets |
| `supportagent/tools.py` | the four read-only tools |
| `supportagent/agent.py` | investigation loop and evidence checker |
| `supportagent/evaluate.py` | grading, reports, comparisons |
| `supportagent/knowledge.py` | approved cases and TF-IDF search |
| `supportagent/providers.py` | Gemini client and the two baselines |

Run the tests with `pip install pytest && python -m pytest`.

Built by Harish Miri with Claude as AI coding agent.
