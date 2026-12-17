# conjunction-optimizer

A decision optimizer for satellite collision avoidance. From the series of Conjunction Data Messages (CDMs) received for an encounter, it forecasts the final collision probability (Pc) with calibrated uncertainty, then recommends the minimum-Δv burn, and when to make it, that keeps Pc ≤ 1e-4 without creating a new close approach with another catalogued object. The results are shown in an interactive simulator where the user plays satellite operator.

**Status: in development.**

## Setup

Requires [uv](https://docs.astral.sh/uv/) and Python 3.12–3.14 (uv installs a suitable Python if none is found).

```bash
uv sync --frozen
```

`--frozen` installs exactly what `uv.lock` pins. Run the tests:

```bash
uv run pytest
```

## Data credit

Contains data from the ESA Kelvins Collision Avoidance Challenge, CC BY 4.0.
