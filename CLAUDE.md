# CLAUDE.md – conjunction-optimizer

## Project goal

A decision optimizer for satellite collision avoidance. Input: the CDMs received so far for a conjunction event. Output: a calibrated forecast of the final collision probability (Pc), and a small menu of actions, chosen by minimum Δv, that keep Pc ≤ 1e-4 without creating a new close approach: the cheapest safe burn, a conservative burn, "wait for the next CDM", and "do nothing". Each comes with Δv, propellant, residual Pc and closest new approach. The showpiece is an interactive simulator where the user plays satellite operator. The source of truth for requirements is `docs/pitch.md`.

Downstream outputs: a method write-up, a blog post, a demo video and an arXiv preprint. Save figures as files (`figures/`, by script) from the start.

## Data

- **ESA Kelvins Collision Avoidance Challenge dataset**: Zenodo record 4463683, CC BY 4.0, about 221 MB. 15,321 events and 199,082 CDMs (2015–2019), 103 fields. It is expected to contain `train_data.csv` and `test_data.csv`; verify this in Phase 2. It is downloaded by script into `data/raw/` (gitignored), with a checksum check.
- **CelesTrak GP data and SOCRATES**: public orbital elements and predicted close approaches, used for the simulator and for secondary screening. Fetched by script and cached in `data/raw/celestrak/` (gitignored).
- **Development data** = ESA training events minus the mission-grouped holdout.
- **Held out, untouched until Phase 6:** (a) the official test set (`test_data.csv`, about 2,167 events, about 150 high-risk); (b) a mission-grouped holdout carved from the training set. Both are frozen at the start of Phase 2, from mission IDs and counts only. The user has never looked at the official test events.
- **Privacy and data rules (the user's choice):** no raw or derived data files in git (CI uses synthetic data only). Figures built on development data may be committed and published with the credit "Contains data from the ESA Kelvins Collision Avoidance Challenge, CC BY 4.0". No held-out event is loaded, plotted, printed or scored before Phase 6.
- **Known quirks** (to verify in Phase 2): the data is anonymized (no dates or identities; positions relative to the target); CDMs after a real maneuver were removed; no real collisions; the hard-body radius isn't given; risk is log10 Pc, with a floor value for negligible risk.

## Hard constraints

- Python 3.12–3.14, managed with uv and a committed lockfile. FastAPI backend; React front end (in `web/`, from Phase 8).
- Methods: a calibrated forecaster plus constrained optimization on linearized relative motion. No RL.
- Maneuver threshold Pc = 1e-4 (NASA CA Handbook).
- Free hosting tiers only.
- Validation wording, used everywhere (code comments, notebooks, PRs, the app, the write-up):
  - "looks correct (by eye)"
  - "checked on synthetic data"
  - "measured on development data"
  - "measured on held-out data" (the only real accuracy figure)
  - "simulated outcome" (any hit or miss in the simulator)
- CI never claims to measure accuracy.

## Working rules

1. **Propose first, build second.** Explain what should happen and why, list the alternatives considered, and wait for explicit approval before writing or running code.
2. When a decision could go either way, ask before building on it.
3. Keep code modular, documented and runnable, with clear names.
4. End substantive replies with the decisions made and the open questions.
5. Flag every new dependency and say why it's needed.
6. **Library first.** Logic is plain functions in `src/conjopt/`. Notebooks, scripts, tests and the app stay thin and call those functions.
7. No hard-coded special cases (such as `if event_id == ...` or `if mission_id == ...`) in library code.

Also:
- Use decision tables (decision, options, recommendation, what it blocks). Audit read-only before asking, so the user decides with real numbers. Tag user decisions "(the user's choice)" and record rejected options with the reason.
- Judgment calls of taste or by eye are the user's: build side-by-side figures or a viewer and stop at a checkpoint.
- A locked decision isn't revisited. If one turns out to be impossible, stop and ask.

## Git and PRs

- One branch per PR, from `main`. Small PRs, squash-merged, each leaving `main` working.
- Every PR description follows the template: Summary · Done when (checklist) · New dependencies · Checks run locally · Real-data tests · Regression check · Decisions made during this PR · Steps for the user after merge.
- After opening a PR: wait for CI, fix any failure, then **stop and wait for review. Never merge. Never start the next PR until told to.**
- **Only the user does these:** merging, repo settings (visibility, branch protection, required checks), rewriting history or force-pushing, tags and releases, deleting unmerged branches, deploy settings, and deleting anything that holds data. Claude writes the exact steps instead.
- **Branch clean-up (the user's choice, 2026-12-10):** once `gh pr view <n>` shows a PR as `MERGED`, Claude deletes its head branch on GitHub and locally, and syncs `main`. The work stays in `main`'s history, and GitHub's "Restore branch" button on the merged PR brings the branch back. Claude never deletes a branch whose PR is open, closed unmerged, or missing.
- If a PR gets too big, split it (6 → 6a, 6b) and update the plan.
- Handoff notes are local and never committed (`*handoff*.md` is gitignored).

## Decisions made so far

- 10 phases: Setup, CI, Data analysis, Geometry and Pc, Risk model, Optimizer, Held-out evaluation, Simulator design, Simulator build and deploy, Release (the user's choice).
- Timeline about 12 weeks, aiming at mid-March 2027 (the user's choice).
- Free hosting tiers only (the user's choice).
- Replay pass bar: zero missed dangers, plus fewer unnecessary burns or less total Δv than the "burn when latest Pc ≥ 1e-4" policy (the user's choice).
- Data rules as above (the user's choice).
- Splits are frozen at the start of Phase 2, before any analysis.
- Repo `Renzou756/conjunction-optimizer` created private 2026-12-10, made **public** 2026-12-17 at the user's request (the user's choice). The pre-public history audit found no data files and no file over 1 MB.
- Phase 0, D1: package name `conjopt` (the user's choice). Rejected: `conjunction_optimizer` (long in every import), `cola` (ambiguous).
- Phase 0, D2: Python 3.12–3.14; CI tests on 3.12 and 3.14 (the user's choice). Rejected: 3.11–3.13, because current numpy (2.5) and scipy (1.18) require Python ≥ 3.12, so a 3.11 floor would pin older numerical libraries for the lowest-version CI job. All planned libraries (LightGBM, PyTorch, MAPIE, sgp4, Skyfield, CVXPY, FastAPI) publish wheels or pure-Python packages for 3.12–3.14 (PyPI audit, 2026-12-10).
- Phase 0, D3: build backend `hatchling`, matching the user's other projects (the user's choice). Rejected: `uv_build` (newer, fewer features; no strong reason to differ).
- Claude deletes head branches of merged PRs (see "Git and PRs") (the user's choice).
- Phase 0, D4: one initial commit (README stub + `.gitignore`) pushed directly to `main` so PR 1 has a base; everything after goes through PRs (the user's choice).
- Phase 1, P1: the repo is public, so every CI job, including `clean-install` on Linux, macOS and Windows, runs on every PR (the user's choice). Rejected: macOS/Windows only on `main` and weekly (only needed to save minutes on a private repo).
- Phase 1, P2: pre-commit hooks are installed on the user's machine (`uv run pre-commit install`) (the user's choice).
- Phase 1, P3: new dev dependency `pytest-socket`, so the network-off test run fails any test that opens a socket (the user's choice). Rejected: a hand-written socket block in `conftest.py` (reinvents it), no isolation (a test could quietly depend on cached real data).
- Phase 1, P4 (superseded by S0): the synthetic CDM generator was to take its column names from the public Kelvins challenge documentation, with a Phase 2 header test.
- Phase 1, PR 7 decisions (the user's choice, 2026-12-17):
  - S0: the CDM table generator moves to Phase 2, built right after reading the real training file's header (from `train_data.csv` only). PR 7 holds only the head-on case. Rejected: building it now from the documented names (a wrong guess means rework; nothing in Phase 1 uses it).
  - S2: every synthetic draw uses a fixed seed (`DEFAULT_SEED` in `tests/synthetic.py`). Rejected: a new random draw each run (failures could not be repeated).
  - S3: the head-on test samples 1,000,000 points and compares the share inside R with Pc = 1 − exp(−R²/2σ²), within 5 standard errors. Rejected: scipy numerical integration (the sampling check stays independent of the Phase 3 Pc code).
  - S4 (applies in Phase 2): the `risk` floor is a setting, default −30, checked against the real data. Rejected: hard-coding it.
- Phase 1, P5: GitHub Actions pinned by major tag (`actions/checkout@v7`, `astral-sh/setup-uv@v10`), as in aorta-branch (the user's choice). Rejected for now: commit-hash pinning; worth revisiting at Release.
- Phase 1, held-out split names are `heldout_official` and `heldout_missions`. `tools/check_rules.py` flags them, and `test_data.csv`, in any code file other than `scripts/heldout_run.py` and `src/conjopt/data/splits.py`. Phase 2 uses these names (or updates the checker in the same PR).
- Phase 3, visuals (the user's choice, 2026-12-17):
  - V1: four figures: (1) 3D anatomy of an encounter on a synthetic case: both objects, their uncertainty ellipsoids and the encounter plane; (2) the 2D b-plane view: combined covariance as 1σ/2σ/3σ rings, miss point, hard-body circle, Pc; (3) a GIF of one development event's ellipse shrinking CDM by CDM, beside its Pc-over-time against 1e-4; (4) the reproduction scatter, our Pc against the CDM's own risk, with unmatched events highlighted.
  - V2: static matplotlib versions for the paper; the 3D figure also in Plotly, shown interactively in the notebook and saved as a standalone `.html` with `write_html` for the blog and README (GitHub doesn't render Plotly output inside notebooks). Not an aorta-style custom dashboard.
  - V3: no styling checkpoint. Figures must be correct and labelled with their data tier; looks are not a requirement.
  - Dependencies approved for Phase 3: `matplotlib` (all figures and the GIF) and `plotly` (interactive 3D). No ffmpeg/MP4.
  - Drawing code lives in the library (plain functions), so the simulator reuses the same geometry.

## Repository layout (planned)

Claude Code does not see the chat project's files, so everything it needs lives in the repo or in the reference folder beside it.

```
src/conjopt/          library: data, geometry, pc, risk, optimize, screen, sim, api
config/               versioned YAML configs, loaded into frozen dataclasses
tests/                pytest; tests/synthetic.py = generator with known answers
notebooks/            thin; call the library
scripts/              thin CLIs: download, freeze_splits, heldout_run
figures/              committed figures (small PNG/SVG) + figures/README.md index
docs/                 pitch.md, phaseN_plan.md, ci_plan.md, method write-up
tools/check_rules.py  rules enforced as code (standard library only)
web/                  React front end (Phase 8)
data/                 gitignored: raw/, interim/
results/              gitignored, except committed reference outputs for the regression check
```

## CI

See `docs/ci_plan.md`. In short: ruff lint and format, pytest on the lowest and newest supported Python (3.12 and 3.14), pyright (report-only until Release), a clean install from the README command on Linux, macOS and Windows (network off on Linux for tests), and `tools/check_rules.py` in CI and pre-commit. Tests that need real data carry `@pytest.mark.realdata`, run locally, and their result goes in each PR.

## Settings and regression

- Changeable settings live in versioned YAML under `config/`, loaded into a typed, frozen dataclass that rejects unknown keys.
- Each core phase (3, 4, 5) freezes its config at `version: 1`. Later changes need a reason and a new version.
- From Phase 4 on, a byte-identical check reruns the frozen pipeline on development inputs and compares the result with committed reference outputs. Every PR reports the result.
- Held-out protocol: scoring rules are written and committed before the run; `scripts/heldout_run.py` writes a lock file and refuses a second run.

## Phase 0 – Setup (done 2026-12-11)

Aim: an empty but working repo, so that Phase 1 can add CI. See `docs/phase0_plan.md`.
PR plan: initial commit on `main` (README stub, `.gitignore`); PR 1 docs only (CLAUDE.md, docs/); PR 2 Python skeleton (uv project, package, smoke test, README setup command).

## Next steps

1. ~~Phase 0: create the repo; answer D1–D4.~~ Done 2026-12-10 (repo private; `conjopt`, Python 3.12–3.14, `hatchling`, initial commit on `main`).
2. ~~Phase 0: PR 1 (docs only).~~ Merged 2026-12-10.
3. ~~Phase 0: PR 2 (`setup/skeleton`).~~ Merged 2026-12-11. **Phase 0 done.**
4. Phase 1 (CI), started 2026-12-11 in the Phase 0 chat. Spec in `docs/ci_plan.md`. PR plan:
   - ~~PR 4 `docs/phase1-decisions`: records the Phase 1 and Phase 3 decisions above (docs only).~~ Merged.
   - ~~PR 5 `ci/workflows`: `.github/workflows/ci.yml` (`lint`, `tests` on 3.12 and 3.14, `types` report-only, `lock`, `clean-install` on three OSes with the network off on Linux); adds `pytest-socket`.~~ Merged.
   - ~~PR 6 `ci/rules`: `tools/check_rules.py` and its tests, the `rules` job, `.pre-commit-config.yaml`; a demo commit that breaks the rules, then reverted.~~ Merged 2026-12-18.
   - PR 7 `ci/synthetic`: `tests/synthetic.py` with the head-on case checked against its closed form (the CDM table generator moved to Phase 2, decision S0)
   - At the end of Phase 1, the user sets branch protection and required checks (Claude writes the steps).
