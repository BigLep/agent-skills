# Lens registry

The one place review lenses are defined. Each lens file is an installed skill's file, kept current by `npx skills update -g`; nothing here is pinned or copied. Install commands are for reference: run one only after the user says yes.

## unit-test-quality

- Catches: unit tests that cannot fail, nondeterminism (sleeps, clocks, randomness, order), tests of privates, AI-written test smells. Each finding names the bug the test would or would not catch (its "would fail if" line). Unit tests only.
- Triggers: changed test files: `**/*_test.go`, `**/*.test.*`, `**/*.spec.*`, `**/test/**`, `**/tests/**`, `**/*.t.sol`.
- Lens file: `~/.agents/skills/unit-test-quality/SKILL.md`
- Install: `npx skills add FilOzone/team-skills -g -y --skill unit-test-quality` ([FilOzone/team-skills](https://github.com/FilOzone/team-skills))
- Cost: medium; grows with the number of tests.
- Compare with: `anorth/tests`.

## dependency-review

- Catches: dependency changes that break the project or could be hostile code, judged from [depsound](https://github.com/rvagg/depsound)'s diffs of the published artifacts.
- Triggers: changed manifests or lockfiles: `**/package.json`, `**/package-lock.json`, `**/pnpm-lock.yaml`, `**/yarn.lock`, `**/go.mod`, `**/go.sum`, `**/Cargo.toml`, `**/Cargo.lock`, and action versions in `.github/workflows/**`.
- Lens file: `~/.agents/skills/dependency-review/SKILL.md`
- Install: `npx skills add FilOzone/team-skills -g -y --skill dependency-review`
- Requires: `depsound` on PATH. Without it the lens is not runnable; report it with the hint `go install github.com/rvagg/depsound/cmd/depsound@latest`, and never install it.
- Writes: its review store, depsound's caches and temporary inputs, all outside the checkout, which its reviewer brief allows.
- Cost: high.
- Compare with: `anorth/dependencies`.

## anorth themes

- Themes and triggers: the "Always" and "When the diff matches" lists in `~/.agents/skills/deep-review/SKILL.md`. Each bullet there is one lens, named `anorth/<file stem>` after the theme file it links ("CI locally" links `themes/developer-experience.md`, so it is `anorth/developer-experience`), with that file (`~/.agents/skills/deep-review/themes/<file stem>.md`) as its lens file, triggered when the diff matches its one-line description. Treat both lists alike: no theme runs on every diff.
- Use only the theme files. The rest of that SKILL.md runs anorth's `review-diff` flow, which edits code.
- Install: `npx skills add anorth/agent-skills -g -y --skill deep-review` ([anorth/agent-skills](https://github.com/anorth/agent-skills))
- Cost: low each.

## docs-reviewer

- Status: planned, not available. Kubuxu's [docs-reviewer gist](https://gist.github.com/Kubuxu/7fb969564ee532ddbbb7a1deecb445b0); a cross-harness version is expected in [FilOzone/team-skills](https://github.com/FilOzone/team-skills).
- Would catch: outdated, contradictory, repeated or irrelevant docs, each cited against code.
- Triggers: changed `**/*.md` or `docs/**`. Until it lands, propose `anorth/comments` for doc changes and say docs-reviewer is planned.
