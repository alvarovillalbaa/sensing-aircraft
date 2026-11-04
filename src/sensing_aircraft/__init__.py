"""AE-01 local analytic sizing; no hardware or flight-control interface."""
from .model import evaluate, route, validate_inputs
from .optimization import optimize, pareto

__all__ = ["evaluate", "route", "validate_inputs", "optimize", "pareto"]
__version__ = "0.1.0"
