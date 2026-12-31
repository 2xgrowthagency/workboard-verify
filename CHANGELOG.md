# Changelog

## Unreleased

- In Infinitary, use Careful for independent review and request Crosscheck
  separately for hands-on QA. They [replace `make-no-mistakes`](docs/migration.md)
  without dropping risk-based checks. Outside Infinitary the wrapper still
  applies.
- Use `crosscheck` instead of `independent-verification`. The older skill stays as a
  [fallback](docs/migration.md#existing-users). Local and Claude-script copies do not
  update automatically; Codex GitHub marketplace installs can refresh at startup when
  the tracked branch changes.
- `install-claude-skill.sh` installs `crosscheck` when you do not name a skill; older
  skill names remain accepted.

## 0.3.0-rc.1 — candidate, not released

Approved Crosscheck naming:
- Rename the canonical runtime, distribution, CLI, plugin metadata and examples to Crosscheck.
- Preserve installed legacy skill identities, the unreleased final-boss CLI/import aliases,
  exact old report/receipt consumption and idempotent legacy comment reconciliation.
- Recapture the synthetic Crosscheck demo and bind its current screenshot/trace bytes.
- Prepare explicit Claude packaging with fail-closed missing-source behavior; managed
  instructions and four references are now integrated byte-for-byte from the approved package.

Source-review rework (same unreleased candidate):
- Recheck live target, expiry and destination after lookup and delivery; return explicit stale publication state.
- Receipt schema 1.1 binds exact report bytes and criterion totals; add explicit report RISK while preserving RISKS.
- Receipt consumption requires the persisted report and preserves PASS=0, FAIL=1, BLOCKED=2.
- Keep manifest schema 1.0 and receipt schema 1.1; the synthetic screenshot/trace now show Crosscheck. Independent process QA is still required.

- Stage the 2x-owned product (original working name Final Boss); preserve existing marketplace and legacy skill identity.
- Add versioned manifest/receipt schemas, deterministic evidence gate and offline CLI reports.
- Add eight profiles, current viewport proof, safe ordered trace/video requirements and privacy review binding.
- Add exact-target receipt revalidation, structured blockers/rework and separate idempotent comment publication.
- Add executable corpus, GitHub transport cases, installation smoke and Python CI matrix.
- Wire canonical Codex/Claude instruction discovery while retaining legacy installation paths.
- Fresh independent process QA and owner release verification remain required.

## 0.1.0 — organizational baseline

Initial independent-verification skill and qa-agent plugin. The separate personal
v0.2.1 source supplies the migration behavior audited in docs/migration.md.
