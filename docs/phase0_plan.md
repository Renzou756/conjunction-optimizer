# conjunction-optimizer: Phase 0 brief (Setup)

Written 2026-12-10 for a fresh Claude Code chat. Give it as a file, not pasted text.
It holds no sensitive data, so it is committed as `docs/phase0_plan.md` in PR 1.

## 0. Where the project stands

| # | Phase | Status |
|---|---|---|
| 0 | Setup | **This phase** |
| 1 | CI | Next (spec: `ci_plan.md`) |
| 2–9 | Data analysis, Geometry and Pc, Risk model, Optimizer, Held-out evaluation, Simulator design, Simulator build and deploy, Release | Not started |

Read first: `CLAUDE.md` and `pitch.md` in the reference folder beside the repo. There's no handoff yet. Where `CLAUDE.md` and this brief disagree on facts, `CLAUDE.md` wins; tell the user what differed.

## 1. Goal

An empty but working repository that Phase 1 can put CI around:
- The planning documents committed under `docs/`, plus `CLAUDE.md` at the root.
- A uv-managed Python package that installs with one command and passes a smoke test.
- A `.gitignore` that keeps data, results and handoff notes out of git from the first commit.

Acceptance criteria rows served: none directly. This phase enables all of them, and starts row 2 (held-out data can't be committed by accident).

## 2. Hard rules (every PR and every local step)

- **Data:** nothing under `data/` or `results/` is committed. Don't download the ESA or CelesTrak data in this phase.
- **Validation wording:** as in `CLAUDE.md`. Nothing in this phase claims any accuracy.
- **Dependencies:** runtime is `numpy`, `scipy`, `pandas` and `pyyaml` only. Dev group: `ruff`, `pyright`, `pytest`, `pytest-cov`, `pre-commit`. Anything else is flagged and justified, and waits for approval.
- **Workflow:** propose first and wait for approval. One branch per PR from `main`. Lint, format and tests pass locally. Stop after opening each PR; never merge.

## 3. Things only the user does

| Task | The exact steps Claude writes |
|---|---|
| Create the repo `Renzou756/conjunction-optimizer` | Already on the day-one checklist. If it's missing, give the `gh repo create` command and stop |
| Merge PR 1 and PR 2 | "Squash and merge" on GitHub, then delete the branch |
| Branch protection | Not yet. It comes at the end of Phase 1, once the CI checks exist |

## 4. Decisions

Locked:

| Decision | Value |
|---|---|
| Repo | `Renzou756/conjunction-optimizer` |
| Layout | `src/` layout, as in `CLAUDE.md` "Repository layout" |
| Environment | uv, with `uv.lock` committed |
| Config | YAML loaded into frozen dataclasses (the loader itself comes in Phase 3) |
| Licence | Deferred to Release. Don't add one now |

To ask before building:

| # | Decision | Options | Recommended | Blocks |
|---|---|---|---|---|
| D1 | Package name | `conjopt` / `conjunction_optimizer` / `cola` | `conjopt` (short, unique) | PR 2 |
| D2 | Supported Python | 3.11–3.13 / 3.12–3.14 / 3.11–3.14 | 3.11–3.13. Check first that LightGBM, PyTorch, MAPIE, sgp4 and Skyfield publish wheels for the newest version; report what you find | PR 2 |
| D3 | Build backend | `hatchling` / `uv_build` | `hatchling` (widely used, simple) | PR 2 |

Read-only audit to run first: check PyPI for wheel availability of the libraries in D2 on the candidate Python versions, and report a small table.

Do not build anything that depends on an unanswered decision.

### Outcome (2026-12-10)

| # | Decision | Result |
|---|---|---|
| — | Repo | Created by Claude at the user's request, **private** (visibility still the user's call) |
| D1 | Package name | `conjopt` (the user's choice) |
| D2 | Supported Python | **3.12–3.14**, CI on 3.12 and 3.14 (the user's choice). The audit found numpy 2.5 and scipy 1.18 require Python ≥ 3.12; every other planned library has 3.12–3.14 wheels or is pure Python |
| D3 | Build backend | `hatchling` (the user's choice) |
| D4 (added) | Base for PR 1 | The repo started empty, so one initial commit (README stub + `.gitignore`) went straight to `main`; PR 1 then carries the docs only (the user's choice) |

## 5. The work

**PR 1, `docs/planning` (docs only):**
- `CLAUDE.md` (from the reference folder) at the root
- `docs/pitch.md`, `docs/phase0_plan.md` (this file), `docs/ci_plan.md`
- `.gitignore`: Python defaults, `.venv/`, `data/`, `results/` (with `!results/reference/` for later), `*handoff*.md`, `.env`, `*.lock.heldout`, notebook checkpoints, `node_modules/`, `web/dist/`
- `README.md` stub: one paragraph on what the project is, "Status: in development", the data credit line

(After D4, `.gitignore` and the README stub landed in the initial commit on `main` instead.)

**PR 2, `setup/skeleton`:**
- `pyproject.toml`: name, Python range (D2), build backend (D3), runtime and dev dependencies as in §2, ruff config (line length 100, rules `E,F,I,B,UP,SIM`), pyright `basic`, a pytest marker `realdata` registered
- `uv.lock`
- `src/<D1>/__init__.py` with `__version__ = "0.0.1"`, and empty subpackages `data/`, `geometry/`, `pc/`, `risk/`, `optimize/`, `screen/`, `sim/`, each with a one-line docstring saying which phase fills it
- `tests/test_smoke.py`: imports the package and checks the version
- `config/`, `scripts/`, `notebooks/`, `figures/`, `tools/` with a `.gitkeep` or a README line each; `figures/README.md` as the figure index (empty table: file, what it shows, data tier, used in)
- README "Setup" section with the one setup command (`uv sync`) and the test command

## PR plan

| PR | Branch | Contents | Tests | Done when |
|---|---|---|---|---|
| 1 | `docs/planning` | Docs, `.gitignore`, README stub | None (docs only) | Files match the reference folder; `git status` shows nothing under `data/` after a test `mkdir data && touch data/x.csv` |
| 2 | `setup/skeleton` | uv project and package skeleton | `test_smoke.py` | `uv sync` from a clean clone works; `uv run pytest` passes; `uv run ruff check .` and `ruff format --check .` pass; `uv run pyright` runs (report only) |

## Order

D1–D3 audit and questions → PR 1 → wait for merge → PR 2 → wait for merge → update the `CLAUDE.md` "Next steps" log → write the Phase 0 handoff note (local, never committed).

## Deferred to later phases

- CI workflows, `tools/check_rules.py`, pre-commit hooks, `tests/synthetic.py` → Phase 1
- Data download and split freeze → Phase 2
- Config loader → Phase 3
- Licence → Release

## Out of scope

Any data download, any modelling code, any front-end code.

## First message to send in the new chat (verbatim)

> We're starting Phase 0 (Setup) of conjunction-optimizer. The brief is `phase0_plan.md` in the reference folder next to the repo, along with `CLAUDE.md`, `pitch.md` and `ci_plan.md`. Read all four. Then restate the goal of this phase, run the read-only audit for decision D2, and ask me D1–D3. Don't write any files until I approve.
