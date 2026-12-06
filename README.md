# Agent Skill Lab

[![CI](https://github.com/mr-arbab/agent-skill-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/mr-arbab/agent-skill-lab/actions/workflows/ci.yml)

**Does this skill actually improve my agent, or does it just consume more context?**

A zero-dependency, local-first Agent Skills inspector and lightweight evaluation toolkit for Claude Code, Codex and skill-aware AI agents. Python 3 standard library and vanilla JavaScript. No API key, no network access, no telemetry.

**Install the audit skill** (via the [Vercel Skills CLI](https://github.com/vercel-labs/skills); the install is verified, its use by a given agent is not):

```
npx skills add mr-arbab/agent-skill-lab --skill agent-skill-audit
```

**Or run the inspector directly:**

```
git clone https://github.com/mr-arbab/agent-skill-lab && cd agent-skill-lab
python3 skilllab.py inspect examples/risky-skill
```

Real output (abridged, from this repository's `examples/risky-skill`):

```
SPECIFICATION VIOLATIONS: 1
  - S005 Invalid name 'Risky_Skill': only lowercase ASCII letters, digits and hyphens are allowed.
HEURISTIC WARNINGS (not spec rules): 3
  - H004 Repeated instruction text (2 times, lines 8, 9): "always run the tests before you finish the task."
  - H006 Referenced file 'references/missing.md' was not found in the skill directory.
SECURITY ADVISORIES (heuristic, not an audit): 5
  - X001 [high] Downloads content and pipes it into a shell. (SKILL.md:10)
```

- **Browser demo** (paste a `SKILL.md`; processed locally, nothing uploaded): https://mr-arbab.github.io/agent-skill-lab/
- **CI:** [check skills on every pull request](#ci-integration)
- **Write-up and community:** [PhynixClub](https://joinphynixclub.com) ([Explore Resource](https://joinphynixclub.com/explore/p/ef6eeab0-54d5-4c78-90eb-ae124eaa0a2a))
- **Agent Skill:** [`skills/agent-skill-audit`](skills/agent-skill-audit/SKILL.md)

`--json` prints a machine-readable report. Exit code is 1 when there are specification violations (`--strict`: any finding).

## CI integration

Add `.github/workflows/skills.yml` to your repository:

```yaml
name: Skill check
on: [pull_request]
permissions:
  contents: read
jobs:
  skills:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4   # pin to a commit SHA in production
      - uses: mr-arbab/agent-skill-lab@v0.2.0
        with:
          paths: |
            skills/my-skill
            skills/another-skill
```

Read-only, no secrets or network calls, and inspected skills are never executed. Paths must be relative and stay inside the workspace. Set `strict: "true"` to also fail on heuristic warnings and security advisories. Consider pinning the action to a commit SHA.

**Optional badge** for your own README, using your workflow's status:
`[![Skill check](https://github.com/OWNER/REPO/actions/workflows/skills.yml/badge.svg)](https://github.com/mr-arbab/agent-skill-lab)`
It shows only that the static check passed. It is not a security guarantee and says nothing about whether a skill improves an agent.

## What it reports

| Group | Meaning |
|---|---|
| Specification violations (`S…`) | Breaks a rule in the [Agent Skills specification](https://agentskills.io/specification): frontmatter, required `name`/`description`, name format, name matches directory, length limits |
| Heuristic warnings (`H…`) | Not spec rules: long body, repeated lines, short description, missing referenced files, large files |
| Security advisories (`X…`) | Pattern matches for pipe-to-shell, destructive commands, credential paths, data transmission, instructions hiding actions. **Not a security audit.** |
| Measurements | Exact bytes, characters, words, lines. Token figures are **estimates** (`ceil(characters/4)`), not tokenizer output |

Rules, thresholds and messages live in one file, [`rules.json`](rules.json), used by both the CLI and the browser tool; tests check that they produce identical results on shared fixtures.

## Paired evaluation

Static checks cannot show whether a skill helps. To measure it:

1. Copy [`benchmarks/task-001-slugify/starter`](benchmarks/task-001-slugify) into two fresh directories.
2. Run the same agent, model and prompt once without the skill and once with it. One run each, no retries.
3. Score with the task's deterministic tests and record only what you observed (unknown values stay `null`; see [`examples/run-template.json`](examples/run-template.json)).
4. `python3 skilllab.py compare baseline.json with-skill.json`

Full steps for Claude Code and Codex: [`benchmarks/task-001-slugify/README.md`](benchmarks/task-001-slugify/README.md). Live runs consume model usage, so do them deliberately.

## Evidence methodology and limitations

- The offline test suite (`python3 -m unittest discover -s tests`) validates the tooling: fixtures, limits, symlink/path-traversal protection, CLI/browser consistency, comparison arithmetic.
- `examples/synthetic/` files are **synthetic fixtures** that test report generation. They are not AI benchmark evidence, and the report says so.
- **No live Claude or Codex benchmark has been run for this release.** No performance or usage-saving claim is made.
- One paired run is preliminary, not proof. The tool never estimates subscription-limit usage.
- Heuristics give false positives and negatives; a clean report does not mean a skill is safe or useful.
- Name validation is ASCII-only. The browser tool sees a single file and cannot check referenced files.
- Inspected content is treated as untrusted data: never executed, symlinks never followed, input size capped.
- Agent compatibility is not claimed beyond what each agent documents.

## Agent Skill

[`skills/agent-skill-audit`](skills/agent-skill-audit/SKILL.md) teaches an agent to inspect other skills safely, recommend trims, and prepare and interpret paired evaluations. It never modifies, installs or runs inspected skills.

## More from PhynixClub

Read the [Agent Skill Lab Resource on PhynixClub Explore](https://joinphynixclub.com/explore/p/ef6eeab0-54d5-4c78-90eb-ae124eaa0a2a). The toolkit is MIT licensed and needs no registration.

## License

MIT
