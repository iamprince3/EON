"""Typed domain exceptions for Project EON."""


class EonError(Exception):
    """Base exception for all EON engineering core errors."""


class NetworkTopologyError(EonError):
    """Raised when a network has isolated buses, islands without slack, or invalid branch impedance."""


class UnitConversionError(EonError):
    """Raised when per-unit or SI base quantities are invalid or inconsistent."""


class SolverConvergenceError(EonError):
    """Raised when a numerical solver encounters a singular matrix or fatal numerical error."""


class StaticCaseDynamicError(EonError):
    """Raised when dynamic simulation is requested on a static-only power flow dataset."""
