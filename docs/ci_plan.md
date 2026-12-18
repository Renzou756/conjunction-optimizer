# CI plan: conjunction-optimizer (Phase 1)

CI catches breakage. **It doesn't measure accuracy**, and job names, test names and PR text never suggest it does.

## Principles

- CI uses **synthetic data only**, from `tests/synthetic.py`: a generator with known answers, kept with the tests.
- Tests that need the real ESA or CelesTrak data carry `@pytest.mark.realdata`. They are skipped in CI, run locally (`uv run pytest -m realdata`), and their result goes in each PR description.
- The rules are enforced as code: one standard-library script, `tools/check_rules.py`, runs both in CI and as a pre-commit hook.

## Synthetic generator (`tests/synthetic.py`), first version in Phase 1

Each case returns inputs plus the known answer. Phase 1 only needs the head-on case; later phases extend it in their own PRs.

**Decided (S0, 2026-12-17):** the CDM table generator moves to Phase 2. It is built right after the real training file's header is read, so its column names are never guessed (the user's choice). Rejected: building it in Phase 1 from the documented names and checking them in Phase 2 (a wrong guess would mean rework, and nothing in Phase 1 uses the tables).

| Case | Known answer | Used from |
|---|---|---|
| CDM table generator: random events with the Kelvins column names and dtypes (only the columns used), a monotone time-to-TCA sequence | Schema, ordering, event grouping | Phase 2 (after reading the real header; decision S0) |
| Head-on encounter, zero miss distance, isotropic 2D covariance σ, hard-body radius R | Pc = 1 − exp(−R² / 2σ²) | Phase 1 (closed form), Phase 3 |
| Isotropic covariance with miss distance d | Pc from the Rice distribution (Marcum Q) | Phase 3 |
| CDM sequences with a known covariance-shrink law and a known final Pc | Shrink parameters, final Pc | Phase 4 |
| Circular-orbit encounters where the Bombardelli & Hernando-Ayuso optimum is known | Minimum Δv and direction | Phase 5 |
| Planted secondary object on the post-burn path | Screening must flag it | Phase 5 |

## Jobs (GitHub Actions, on push to `main` and on every PR)

| Job | What | Runs on | Required |
|---|---|---|---|
| `lint` | `ruff check .` and `ruff format --check .` | ubuntu-latest | Yes |
| `rules` | `python tools/check_rules.py` | ubuntu-latest | Yes |
| `tests` | `uv run pytest -m "not realdata" --cov=conjopt`, on the lowest and newest supported Python (3.12 and 3.14; Phase 0 decision D2, the user's choice) | ubuntu-latest | Yes |
| `types` | `uv run pyright` in `basic` mode, **report-only** (`continue-on-error: true`) until Release, then required | ubuntu-latest | No, until Release |
| `clean-install` | Fresh checkout, then the README's exact setup command (`uv sync --frozen`), then the tests. On Linux the tests run with the network off (`pytest-socket`, `--disable-socket`) | ubuntu, macOS, Windows | Yes |
| `web` | `npm ci`, lint, typecheck, unit tests, build | ubuntu-latest | Added in Phase 8 |

The cost of the macOS runner only matters if the repo is private (macOS minutes count 10× there). If it stays private, run `clean-install` on macOS and Windows only on pushes to `main` and on a weekly schedule.

**Decided (P1, 2026-12-17):** the repo is public, so all jobs, including `clean-install` on all three OSes, run on every PR.

## `tools/check_rules.py` (standard library only)

Each rule fails with a clear message naming the file and line.

1. **No data files in git:** tracked files under `data/` or `results/` (except `results/reference/`), and tracked files with data extensions (`.csv`, `.parquet`, `.feather`, `.h5`, `.npz`, `.pkl`, `.zip`, `.tle`, `.omm`) outside `tests/fixtures/`.
2. **No large files:** any tracked file over 1 MB, except an allowlist in the script (for example committed figures, which are kept under 1 MB anyway).
3. **No hard-coded special cases** in `src/`: regex for comparisons against literal IDs (`event_id ==`, `mission_id ==`, `.isin([` with literals, `case_id`).
4. **No held-out access** outside `scripts/heldout_run.py` and `src/conjopt/data/splits.py`: no other file may reference `test_data.csv` or the held-out split names.
5. **Notebooks ran top to bottom:** execution counts are 1..n in order, and no output is an error. (Real-data notebooks can't run in CI, so CI checks their saved state.)
6. **Lockfile in sync:** `uv lock --check` (this runs as its own CI step, because it needs uv).

## Pre-commit

ruff (lint and format) and `tools/check_rules.py`. `uv lock --check` runs only in CI.

## Before the repo goes public (or at Release, whichever comes first)

Audit the full git history for data files and files over 1 MB (`git rev-list --objects --all` plus size). If anything turns up, stop and report it to the user. Only the user rewrites history.

## Done when (Phase 1)

- [ ] All required jobs are green on a PR that touches nothing else
- [ ] A deliberately broken PR (a committed CSV, a 2 MB file, an `event_id ==` literal) fails `rules`; shown in the PR description, then reverted
- [ ] The synthetic head-on case passes against its closed form ("checked on synthetic data")
- [ ] README setup command verified by `clean-install` on all three OSes
- [ ] The user is given the exact steps to make `lint`, `rules`, `tests` and `clean-install` required checks on `main`
