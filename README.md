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

24 tickets with known answers: 20 solvable, 4 where the data is not enough and the right answer is to say so. In many tickets the customer blames the wrong thing.

| | Keyword rules | Log-code rules |
|---|---|---|
| Correct root cause | 6/24 (25%) | 16/24 (67%) |
| Correct on the 12 `test` tickets | 2/12 (17%) | 5/12 (42%) |
| Wrong cause stated as fact | 17/24 (71%) | 1/24 (4%) |

These two baselines use **no AI**. They are the scores the agent has to beat. AI runs appear in [`results/`](results) as `gemini-*` once the evaluation workflow has been run.

What the baselines show: trusting the customer's words fails most of the time, and mapping error codes fails when the cause sits in a config change, a duplicate record or a time window.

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
python -m supportagent compare results/baseline-log-rules results/gemini-v2-checker-on
python -m supportagent approve trace.json --by "Your Name"  # reviewed case becomes knowledge
```

To run the evaluation on GitHub, add the key as the repository secret `GEMINI_API_KEY`, then use **Actions → evaluate → Run workflow**.

## Experiments built in

| Question | How to test it |
|---|---|
| Does a better investigation prompt help? | `--prompt v1` against `--prompt v2` |
| Does the evidence checker reduce false claims? | run with and without `--no-verify` |
| Does it overfit? | tune on `--split dev`, report on `--split test` |

## Design decisions

- **Closed list of causes**, so answers can be graded by code and not by another AI.
- **"Insufficient evidence" is a valid answer.** The report counts wrong claims separately from admitted gaps.
- **Read-only SQL**: one `SELECT`, a 2-second limit, a 40-row limit.
- **A person approves** every knowledge article, and a ticket can never look up its own article during evaluation.

## Limitations

- 24 simulated tickets are a small sample; one ticket moves the total by about 4 points.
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
