# workboard-verify

QA skills and an offline verification CLI (`crosscheck`) that match checks to
change risk and verify evidence against the exact version under review.

**Who it's for:** Developers and reviewers who want quick checks for small edits
and reproducible, evidence-backed verification for riskier changes.

**Requirements:** Git, a POSIX shell, Python 3.11+ (`venv`, `pip`), and network
access for Python dependencies. Codex or Claude Code is optional (skills only).

## Quickstart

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

## Optional skill setup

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
