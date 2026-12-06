# PhynixClub Resource: publication package

**Status:** not yet published. No browser or authenticated publishing tool was available in the build session, and production authentication must not be bypassed. Publish manually as below.

## Manual steps
1. Sign in at https://joinphynixclub.com.
2. Open **Explore**, then use the composer opened from Explore (not a direct composer URL).
3. Choose Resource type if offered. Select the intended destination only (no duplicate posts to other Clubs). Confirm it is public.
4. Paste the title and body below, publish, then open the permalink in a logged-out window to verify public visibility.
5. Replace the placeholder in `README.md` ("will be linked here"), `docs/index.html` (Links section) and `skills/agent-skill-audit/SKILL.md` metadata with the real permalink; check `/sitemap.xml` and `/rss.xml` for the entry.

## Title
Do AI Agent Skills Actually Work? A Free Skill Inspector and Benchmark Toolkit for Claude Code and Codex

## Body
Agent skills (`SKILL.md` folders) are easy to install and hard to judge. Each one adds instructions an agent may load into context, and nothing tells you whether it improved results or only made every session heavier. Agent Skill Lab is a free, open-source, local toolkit for answering that honestly.

### Why untested skills can add needless context
A skill's description is visible to the agent up front, and its body is loaded when the skill is used. Long bodies, repeated instructions and rarely needed detail all take up space the agent could use for your task. The specification recommends keeping the body under about 500 lines and moving optional material into separate reference files.

### Inspect a skill
- Browser, nothing uploaded: https://mr-arbab.github.io/agent-skill-lab/
- CLI (Python 3, no dependencies):
  `git clone https://github.com/mr-arbab/agent-skill-lab && cd agent-skill-lab && python3 skilllab.py inspect ./my-skill`

You get three separate lists: specification violations, heuristic warnings, and security advisories (pattern matches, not an audit), plus exact bytes, characters, words and lines. Token counts are labelled estimates (characters divided by 4).

### Run a fair paired evaluation
1. Create two identical, isolated workspaces from the same starter files.
2. Same agent, model, settings and prompt: one run without the skill, one with it. No retries.
3. Score with the same deterministic tests. Record pass/fail, duration, tokens and tool calls only if actually reported; leave the rest null.
4. `python3 skilllab.py compare baseline.json with-skill.json`

The repository includes an original benchmark task and instructions for Claude Code and Codex.

### The Agent Skill
`skills/agent-skill-audit` helps an agent inspect other skills safely and interpret evaluation evidence. It never installs, edits or runs inspected skills.

### Evidence and limitations
Verified: the offline test suite (fixtures, size limits, symlink and path-traversal protection, CLI/browser consistency, comparison arithmetic). Not verified: any live Claude or Codex benchmark; none has been run, so no performance or savings claim is made. Bundled example results are synthetic. One paired run is preliminary evidence. Heuristics produce false positives and negatives.

Repository (MIT): https://github.com/mr-arbab/agent-skill-lab

New resources and discussion on this topic are shared in PhynixClub, and you are welcome to join. The toolkit itself needs no registration.
