"""conjopt: decision optimizer for satellite collision avoidance.

Forecasts the final collision probability (Pc) of a conjunction event from its CDM history,
then plans the minimum-dv burn that keeps Pc <= 1e-4. See docs/pitch.md.
"""

__version__ = "0.0.1"
