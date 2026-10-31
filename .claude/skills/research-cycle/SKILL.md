---
name: research-cycle
description: Run one Operation Sunday research cycle in order - autonomous-research-lab, then backtesting-model-validation, then analytics-insights - passing the experiment record between them and stopping at any gate. Use when Sam asks to run a research cycle, test a model idea end to end, or "run the lab".
---

# Research cycle (orchestrator)

You are the orchestrator named in `docs/operation-sunday-agents/README.md`. Subagents can't call each other, so you run the three in sequence from the main session. Run one cycle per invocation.

## Before starting

1. Read `docs/operation-sunday-agents/README.md`, `workflow-config.json`, and `initial-backlog.md`, then list `docs/operation-sunday-agents/experiments/`.
2. Pick one research question: the one Sam gave, otherwise the top open backlog item that hasn't been tested yet. Past checks already closed injury, travel, surface, rest, wind, tracking stats, Spreadspoke and PFM; don't repeat them unless Sam asks.
3. Choose an experiment id `YYYY-MM-DD-<slug>`. Create an isolated git worktree for the candidate code (EnterWorktree, or `git worktree add`). Never stash or reset the shared tree.
4. Tell Sam in one line which question, id and budget you're using.

## Sequence

1. **Lab**: spawn `autonomous-research-lab` with the question, experiment id, worktree path and budgets from `workflow-config.json`. Wait for it to finish. It must return a frozen experiment record. If it hit a stopping condition, stop and report.
2. **Check the hand-off**: confirm `experiments/<id>/` has the record and that it passes `.venv\Scripts\python.exe -m acql.training.agent_record` (or the checker that README names). If that fails, stop.
3. **Validate**: spawn `backtesting-model-validation` with only the experiment id and record path, not the lab's reasoning, so it stays independent. Wait for `validation.json`.
4. **Interpret**: spawn `analytics-insights` with the id. It should run even when the verdict is rejected or inconclusive, since it explains why.
5. **Report to Sam**: give the verdict in one line (supported / rejected / inconclusive), the key numbers with their sample sizes, and the next questions from `insights.md`.

## Never

- Promote, merge or deploy a candidate, or touch `acql/model/pricing.py`, `predictions.py`, locks or site code. Promotion is Sam's decision alone.
- Run more than one experiment, raise the budgets, fetch data, or spend API credits without Sam saying so in chat.
- Commit or push. Leave the worktree in place for Sam to review.
