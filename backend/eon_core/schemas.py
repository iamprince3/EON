"""Pydantic v2 data contracts, finite-number guards, and independent status enums (C04)."""

from __future__ import annotations

from enum import Enum, IntEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class _FiniteModel(BaseModel):
    """Base model enforcing strict finite floats (no NaN/Inf) and immutability."""

    model_config = ConfigDict(allow_inf_nan=False, frozen=True)


class BusType(IntEnum):
    """MATPOWER-compatible bus classification."""

    PQ = 1
    PV = 2
    SLACK = 3


class ConvergenceStatus(str, Enum):
    CONVERGED = "CONVERGED"
    NON_CONVERGED = "NON_CONVERGED"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    NOT_EVALUATED = "NOT_EVALUATED"


class FeasibilityStatus(str, Enum):
    FEASIBLE = "FEASIBLE"
    INFEASIBLE = "INFEASIBLE"
    NOT_EVALUATED = "NOT_EVALUATED"


class OptimalityStatus(str, Enum):
    OPTIMAL = "OPTIMAL"
    LOCAL_OPTIMUM = "LOCAL_OPTIMUM"
    INFEASIBLE = "INFEASIBLE"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    NOT_EVALUATED = "NOT_EVALUATED"


class Bus(_FiniteModel):
    bus_id: int = Field(..., ge=1)
    name: str = ""
    bus_type: BusType = BusType.PQ
    base_kv: float = Field(..., gt=0.0)
    v_mag_pu: float = Field(default=1.0, gt=0.0)
    v_ang_deg: float = Field(default=0.0)
    v_min_pu: float = Field(default=0.90, gt=0.0)
    v_max_pu: float = Field(default=1.10, gt=0.0)
    g_shunt_mw: float = Field(default=0.0, description="Shunt conductance demand at V=1 pu (MW)")
    b_shunt_mvar: float = Field(default=0.0, description="Shunt susceptance injection at V=1 pu (MVAr)")

    @model_validator(mode="after")
    def _check_v_bounds(self) -> Bus:
        if self.v_min_pu > self.v_max_pu:
            raise ValueError(f"Bus {self.bus_id}: v_min_pu ({self.v_min_pu}) > v_max_pu ({self.v_max_pu})")
        return self


class Branch(_FiniteModel):
    branch_id: int = Field(..., ge=1)
    from_bus: int = Field(..., ge=1)
    to_bus: int = Field(..., ge=1)
    r_pu: float = Field(default=0.0)
    x_pu: float = Field(...)
    b_pu: float = Field(default=0.0, description="Total line charging susceptance (pu)")
    rate_a_mva: float = Field(default=0.0, ge=0.0, description="Thermal rating (0 = unconstrained)")
    tap_ratio: float = Field(default=1.0, gt=0.0, description="Off-nominal tap ratio on from_bus")
    shift_deg: float = Field(default=0.0, description="Phase shift angle (degrees)")
    in_service: bool = Field(default=True)

    @model_validator(mode="after")
    def _check_impedance(self) -> Branch:
        if self.from_bus == self.to_bus:
            raise ValueError(f"Branch {self.branch_id}: self-loop on bus {self.from_bus}")
        if self.r_pu == 0.0 and self.x_pu == 0.0:
            raise ValueError(f"Branch {self.branch_id}: zero impedance (r=0, x=0) is invalid")
        return self


class Generator(_FiniteModel):
    gen_id: int = Field(..., ge=1)
    bus_id: int = Field(..., ge=1)
    p_mw: float = Field(default=0.0)
    q_mvar: float = Field(default=0.0)
    v_set_pu: float = Field(default=1.0, gt=0.0)
    p_min_mw: float = Field(default=0.0)
    p_max_mw: float = Field(default=100.0)
    q_min_mvar: float = Field(default=-9999.0)
    q_max_mvar: float = Field(default=9999.0)
    mva_base: float = Field(default=100.0, gt=0.0)
    in_service: bool = Field(default=True)
    cost_a: float = Field(default=0.0, ge=0.0, description="Quadratic cost coeff (currency/MW^2h)")
    cost_b: float = Field(default=20.0, description="Linear cost coeff (currency/MWh)")
    cost_c: float = Field(default=0.0, description="Fixed cost coeff (currency/h)")
    ramp_up_mw_h: float | None = Field(default=None, ge=0.0)
    ramp_down_mw_h: float | None = Field(default=None, ge=0.0)

    @model_validator(mode="after")
    def _check_limits(self) -> Generator:
        if self.p_min_mw > self.p_max_mw:
            raise ValueError(f"Generator {self.gen_id}: p_min_mw > p_max_mw")
        if self.q_min_mvar > self.q_max_mvar:
            raise ValueError(f"Generator {self.gen_id}: q_min_mvar > q_max_mvar")
        return self


class Load(_FiniteModel):
    load_id: int = Field(..., ge=1)
    bus_id: int = Field(..., ge=1)
    p_mw: float = Field(default=0.0)
    q_mvar: float = Field(default=0.0)
    in_service: bool = Field(default=True)


class NetworkCase(_FiniteModel):
    name: str
    base_mva: float = Field(default=100.0, gt=0.0)
    f_nominal_hz: float = Field(default=50.0, gt=0.0)
    buses: tuple[Bus, ...]
    branches: tuple[Branch, ...]
    generators: tuple[Generator, ...]
    loads: tuple[Load, ...] = ()
    provenance: str = ""
    license: str = ""

    @model_validator(mode="after")
    def _check_unique_ids(self) -> NetworkCase:
        bus_ids = [b.bus_id for b in self.buses]
        if len(bus_ids) != len(set(bus_ids)):
            raise ValueError("Duplicate bus_id detected in NetworkCase")
        if not any(b.bus_type == BusType.SLACK for b in self.buses):
            raise ValueError("NetworkCase must contain at least one SLACK bus")
        return self


class SolarPlant(_FiniteModel):
    """M11 simplified PV plant specification."""

    plant_id: int = Field(..., ge=1)
    bus_id: int = Field(..., ge=1)
    p_rated_dc_mw: float = Field(..., gt=0.0)
    p_inv_max_mw: float = Field(..., gt=0.0)
    gamma_per_c: float = Field(default=-0.004, le=0.0)
    noct_c: float = Field(default=45.0)
    eta_inv: float = Field(default=0.96, gt=0.0, le=1.0)
    eta_sys: float = Field(default=0.86, gt=0.0, le=1.0)


class WindFarm(_FiniteModel):
    """M12 wind farm turbine curve specification."""

    farm_id: int = Field(..., ge=1)
    bus_id: int = Field(..., ge=1)
    p_rated_mw: float = Field(..., gt=0.0)
    v_in_ms: float = Field(default=3.0, ge=0.0)
    v_rated_ms: float = Field(default=12.0, gt=0.0)
    v_out_ms: float = Field(default=25.0, gt=0.0)

    @model_validator(mode="after")
    def _check_speeds(self) -> WindFarm:
        if not (self.v_in_ms < self.v_rated_ms <= self.v_out_ms):
            raise ValueError("WindFarm requires v_in_ms < v_rated_ms <= v_out_ms")
        return self


class BessUnit(_FiniteModel):
    """M13 Battery Energy Storage System specification."""

    bess_id: int = Field(..., ge=1)
    bus_id: int = Field(..., ge=1)
    e_cap_mwh: float = Field(..., gt=0.0)
    p_ch_max_mw: float = Field(..., gt=0.0)
    p_dis_max_mw: float = Field(..., gt=0.0)
    eta_ch: float = Field(default=0.95, gt=0.0, le=1.0)
    eta_dis: float = Field(default=0.95, gt=0.0, le=1.0)
    sigma_h: float = Field(default=0.0, ge=0.0, lt=1.0, description="Hourly standing loss fraction (1/h)")
    soc_min: float = Field(default=0.10, ge=0.0, le=1.0)
    soc_max: float = Field(default=0.90, ge=0.0, le=1.0)
    soc_init: float = Field(default=0.50, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def _check_soc(self) -> BessUnit:
        if self.soc_min > self.soc_max:
            raise ValueError("BessUnit: soc_min > soc_max")
        if not (self.soc_min <= self.soc_init <= self.soc_max):
            raise ValueError("BessUnit: soc_init must lie in [soc_min, soc_max]")
        return self


class LfcArea(_FiniteModel):
    """Academic LFC area parameters (strictly per-unit on area s_base_mva)."""

    area_id: int = Field(..., ge=1)
    s_base_mva: float = Field(default=1000.0, gt=0.0)
    h_s: float = Field(..., gt=0.0, description="Inertia constant H (seconds)")
    d_pu: float = Field(..., ge=0.0, description="Load damping D (pu MW / pu Hz)")
    r_pu: float = Field(..., gt=0.0, description="Governor droop R (pu Hz / pu MW)")
    t_g_s: float = Field(..., gt=0.0, description="Governor time constant Tg (s)")
    t_t_s: float = Field(..., gt=0.0, description="Turbine time constant Tt (s)")
    t_rh_s: float | None = Field(default=None, gt=0.0, description="Reheat time constant Trh (s)")
    f_hp: float | None = Field(default=None, ge=0.0, le=1.0, description="HP turbine fraction")
    grc_pu_s: float | None = Field(default=None, gt=0.0, description="Generation rate constraint (pu/s)")
    b_pu: float | None = Field(default=None, gt=0.0, description="Frequency bias B (pu MW / pu Hz)")
    kp: float = Field(default=0.0, ge=0.0)
    ki: float = Field(default=0.3, ge=0.0)
    kd: float = Field(default=0.0, ge=0.0)

    @property
    def effective_bias_pu(self) -> float:
        return self.b_pu if self.b_pu is not None else (self.d_pu + 1.0 / self.r_pu)


class LfcCase(_FiniteModel):
    """Single-area or two-area academic LFC/AGC benchmark."""

    name: str
    f_nominal_hz: float = Field(default=50.0, gt=0.0)
    has_dynamic_params: Literal[True] = True
    areas: tuple[LfcArea, ...] = Field(..., min_length=1, max_length=2)
    t12_pu_rad: float | None = Field(
        default=None, gt=0.0, description="Synchronizing torque coeff on Area 1 base (pu MW/rad)"
    )
    provenance: str = ""

    @model_validator(mode="after")
    def _check_two_area(self) -> LfcCase:
        if len(self.areas) == 2 and self.t12_pu_rad is None:
            raise ValueError("Two-area LfcCase requires t12_pu_rad > 0")
        return self
