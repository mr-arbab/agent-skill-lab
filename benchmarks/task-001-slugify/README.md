# Paired evaluation: task-001-slugify

Original task with deterministic acceptance tests. The target skill must not contain the solution. Default policy: zero model calls. A live pilot (one baseline run, one with-skill run) needs the owner's separate approval because it consumes model usage.

## Setup (same for both runs)

```
mkdir -p /tmp/eval && cd /tmp/eval
cp -R <repo>/benchmarks/task-001-slugify/starter run-a
cp -R <repo>/benchmarks/task-001-slugify/starter run-b
```

Install the target skill only in `run-b`, using the agent's documented skill location (for Claude Code, `.claude/skills/<name>/` in the workspace; for Codex, see its documentation). Do not add it to `run-a` or to any global skill folder both runs can see.

## Run (one each, no retries)

Use the same agent, model and settings, and give both the contents of `TASK.md` as the prompt:

- Claude Code: `cd run-a && claude -p "$(cat <repo>/benchmarks/task-001-slugify/TASK.md)"`
- Codex: `cd run-a && codex exec "$(cat <repo>/benchmarks/task-001-slugify/TASK.md)"`

Repeat in `run-b`. Time each run (`time ...`).

## Score and compare

```
cd run-a && python3 -m unittest -q     # record pass/fail and counts
```

Copy `examples/run-template.json` to `baseline.json` and `with-skill.json`, fill in only what you observed (leave unknown values `null`), then:

```
python3 skilllab.py compare baseline.json with-skill.json
```

Token usage and tool-call counts: record only what your agent's own output or logs report.
