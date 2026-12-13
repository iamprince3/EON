"""Project EON (Energy Operation Network) — Core Power System Engineering Package."""

__version__ = "1.0.0"

from eon_core.exceptions import (
    EonError,
    NetworkTopologyError,
    SolverConvergenceError,
    StaticCaseDynamicError,
    UnitConversionError,
)
from eon_core.schemas import (
    Branch,
    Bus,
    BusType,
    ConvergenceStatus,
    FeasibilityStatus,
    Generator,
    LfcArea,
    LfcCase,
    Load,
    NetworkCase,
    OptimalityStatus,
)

__all__ = [
    "__version__",
    "EonError",
    "NetworkTopologyError",
    "UnitConversionError",
    "SolverConvergenceError",
    "StaticCaseDynamicError",
    "BusType",
    "ConvergenceStatus",
    "FeasibilityStatus",
    "OptimalityStatus",
    "Bus",
    "Branch",
    "Generator",
    "Load",
    "NetworkCase",
    "LfcArea",
    "LfcCase",
]
