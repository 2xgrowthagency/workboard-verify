# Crosscheck

**Independent QA for AI-built software.**

Your coding agent says checkout works. Have a second agent try it on mobile
and desktop before you ship. With the [Crosscheck skill](plugins/crosscheck/skills/crosscheck/SKILL.md),
a fresh, read-only agent tests the finished version instead of just reviewing
the builder’s proof.

## What a consent recheck proved

After a cookie consent fix, a verifier checked all 59 pages with JavaScript
on and off. None sent optional tracking requests before consent. All 10
required criteria passed, and the Crosscheck CLI verified the `PASS` receipt
for that version.

## Why 47 passing checks still meant `BLOCKED`

In one review, an agent using the Crosscheck skill verified a site preview at
three screen widths. All 47 browser assertions passed. But the full workflow
required a separate browser the agent wasn’t allowed to launch. Connecting to
an existing browser could expose other sessions. The agent reported `BLOCKED`
rather than treating a working preview as proof of the whole workflow.
The Crosscheck CLI couldn’t run, so this was the agent’s verdict, not a
CLI-validated result.

## How to use it

1. Finish the work and run the usual tests and reviews.
2. [Install the Crosscheck skill](#skill-setup) if needed. Give a fresh agent
   the [request and criteria](examples/qa-packet.md) and read-only access to
   the exact version. Ask: “Crosscheck this finished version against the request.”
3. On `FAIL`, have the builder fix the problem and ask for a fresh check.
   `BLOCKED` means the verifier couldn’t complete a required check or prove
   the result. Only `PASS` clears that version, and a change or expired
   evidence means you need a new check.

**Use it for** sign-in, checkout, consent, data or advice people will act on.
**Skip it for** typos and small copy edits in docs unless your project requires it.

You or your workflow start the verifier. The offline `crosscheck` CLI checks
the evidence, not the product. It doesn’t launch an agent or run your tests.

## Quickstart

**CLI requirements:** Git, a POSIX shell, Python 3.11+ (`venv`, `pip`), and
network access for Python dependencies. For hands-on QA, see [skill setup](#skill-setup).

Install the `crosscheck` CLI (`0.3.0-rc.1`) from source into a new venv (no
model account required):

```bash
git clone https://github.com/2xgrowthagency/workboard-verify.git
cd workboard-verify
./scripts/install-runtime.sh .venv-crosscheck
.venv-crosscheck/bin/crosscheck evaluate --help
```

Refuses to overwrite an existing `.venv-crosscheck`.

## Good at / not good at

**Good at**

- Scaling QA to risk via the
  [umbrella QA skill](plugins/crosscheck/skills/make-no-mistakes/SKILL.md):
  diff checks for small edits; focused tests and independent verification for
  riskier code, UI, document, or data changes.
- Checking an evidence bundle (including desktop/mobile screenshots and ordered
  traces for UI flows) against an exact target revision and freshness limit,
  then writing a `PASS`, `FAIL`, or `BLOCKED` receipt.

**Not good at**

- Running tests, launching a verifier, or enforcing a read-only target. Your
  harness must supply separate execution, a read-only target, and fresh
  evidence.
- Guaranteeing zero defects or granting merge/deploy authority. A `PASS` covers
  only the checked target and expires if the target changes or goes stale.
- Replacing Kun Chen's upstream `no-mistakes` skill or CLI (installed and
  authorized separately).

## Skill setup

Skills are separate from the Python runtime. Run from a reviewed checkout.

In Infinitary, [`make-no-mistakes` is superseded](docs/migration.md): use Careful for independent review and request Crosscheck separately for hands-on QA.

### Codex

Needs a Codex CLI with `codex plugin marketplace add` and `codex plugin add`
(`independent-qa-agent` is the marketplace ID):

```bash
codex plugin marketplace add "$PWD"
codex plugin add crosscheck@independent-qa-agent
```

Start a fresh task and invoke `$make-no-mistakes` or `$crosscheck`.

### Claude Code

Copies both skills into an existing project's `.claude/skills/` without
overwriting (`crosscheck` first):

```bash
./scripts/install-claude-skill.sh /path/to/target-project crosscheck
./scripts/install-claude-skill.sh /path/to/target-project make-no-mistakes
```

Start a fresh session in that project and invoke `/make-no-mistakes` or
`/crosscheck`.

See [migration](docs/migration.md) and
[instruction discovery checks](docs/integrations.md#instruction-discovery).

## Runtime usage

```bash
.venv-crosscheck/bin/crosscheck evaluate \
  --manifest /path/to/evidence/evidence-manifest.json \
  --evidence-root /path/to/evidence \
  --current-target /path/to/current-target.json \
  --target-root /path/to/read-only-product \
  --output /path/to/new-private-report-directory
```

Writes `qa-report.md`, `evidence-manifest.json`, and `crosscheck-receipt.json`
to `--output` (must be a new directory). Keep them with the evidence. Exit
codes: `0` (`PASS`), `1` (`FAIL`), `2` (`BLOCKED` or invalid inputs).

Before relying on a stored result, run
`.venv-crosscheck/bin/crosscheck verify-receipt` with a fresh
`--current-target`, the same evidence inputs, and
`--receipt /path/to/crosscheck-receipt.json` instead of `--output`.

Docs and examples: [contracts](docs/contracts.md),
[target profiles](plugins/crosscheck/runtime/crosscheck/profiles.json),
[evidence bundle](examples/evidence), [result comments](examples/comments),
and [integrations](docs/integrations.md).

## Development

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python tests/validate.py
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python tests/install_smoke.py
git diff --check
```

See [CONTRIBUTING.md](CONTRIBUTING.md).

[MIT license](LICENSE). Migration behavior derives from John Chan's public
v0.2.1 implementation.
