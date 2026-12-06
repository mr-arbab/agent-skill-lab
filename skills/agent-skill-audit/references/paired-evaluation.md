# Paired evaluation

1. Pick one task with deterministic acceptance tests that the skill does not answer (see `benchmarks/` in the Agent Skill Lab repository).
2. Copy the starter files into two fresh directories: `run-a` (no skill) and `run-b` (skill installed per the agent's documentation).
3. Use the same agent, model, settings and prompt in both. One run each; no retries.
4. Run the acceptance tests in each directory. Record pass/fail, wall-clock seconds, and tokens or tool calls only if the agent reports them.
5. Save each result as JSON using `examples/run-template.json`, then run `skilllab.py compare`.
