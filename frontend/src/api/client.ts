const API_BASE = "http://127.0.0.1:8000/api/v1";

export interface ExecutionMetadata {
  experiment_id: string;
  timestamp_utc: string;
  runtime_ms: number;
  model_version: string;
  scientific_hash: string;
  strategy_runtimes_ms?: Record<string, number>;
}

export interface HealthResponse {
  status: string;
  engine_version: string;
  numpy_version: string;
  scipy_version: string;
  mode: string;
}

export interface BenchmarkList {
  network: { id: string; name: string; buses: string }[];
  lfc: { id: string; name: string; areas: string }[];
  ems: { id: string; name: string; horizon_h: string }[];
}

export interface PowerFlowResponse {
  scientific_result: {
    method: "ac_nr" | "dc";
    bus_ids: number[];
    v_mag_pu: number[] | null;
    v_ang_deg: number[];
    p_gen_bus_mw: number[];
    q_gen_bus_mvar: number[] | null;
    branch_pf_mw: number[];
    branch_qf_mvar: number[] | null;
    p_loss_mw: number;
    iterations: number;
    max_mismatch_pu: number;
    mismatch_history: number[];
    pv_converted_to_pq?: number[];
    ybus_nnz: number;
    ybus_shape: number[];
    violations: string[];
    convergence_status: string;
    feasibility_status: string;
    optimality_status: string;
  };
  execution_metadata: ExecutionMetadata;
}

export interface LfcResponse {
  scientific_result: {
    name: string;
    n_areas: number;
    time_s: number[];
    df_hz: number[][];
    df_pu: number[][];
    ptie_mw: number[] | null;
    ace_pu: number[][];
    nadir_hz: number[];
    max_dev_hz: number[];
    rocof_initial_hz_s: number[];
    settling_time_s: (number | null)[];
    eigenvalues_real: number[];
    stable: boolean;
    convergence_status: string;
    feasibility_status: string;
    optimality_status: string;
  };
  execution_metadata: ExecutionMetadata;
}

export interface DcOpfResponse {
  scientific_result: {
    p_gen_mw: number[];
    v_ang_deg: number[];
    branch_pf_mw: number[];
    total_cost: number;
    lmp_currency_mwh: number[];
    binding_branches: number[];
    power_balance_error_mw: number;
    violations: string[];
    ac_opf_status: string;
    convergence_status: string;
    feasibility_status: string;
    optimality_status: string;
  };
  execution_metadata: ExecutionMetadata;
}

export interface EldResponse {
  scientific_result: {
    p_gen_mw: number[];
    total_cost: number;
    lambda_marginal: number;
    incremental_costs: number[];
    power_balance_error_mw: number;
    violations: string[];
    convergence_status: string;
    feasibility_status: string;
    optimality_status: string;
  };
  execution_metadata: ExecutionMetadata;
}

export interface StrategyMetric {
  strategy_id: string;
  total_operating_cost: number | null;
  renewable_utilization_pct: number | null;
  renewable_curtailment_mwh: number | null;
  power_balance_error_mw: number | null;
  energy_balance_error_mwh: number | null;
  terminal_soc_pct: number | null;
  frequency_nadir_hz: string | number;
  frequency_settling_time_s: string | number;
  max_frequency_deviation_hz: string | number;
  voltage_deviation_pu: string | number;
  transmission_losses_mw: string | number;
  unserved_energy_mwh: number | null;
  feasibility_status: string;
  convergence_status: string;
  optimality_status: string;
  uncertainty_cvar95_cost: number | null;
  uncertainty_worst_ens_mwh: number | null;
  violations: string[];
}

export interface DecisionCompareResponse {
  scientific_result: {
    strategies: Record<string, StrategyMetric>;
    trajectories: Record<
      string,
      {
        p_gen_mw: number[][];
        p_pv_disp_mw: number[];
        p_wind_disp_mw: number[];
        p_ch_mw: number[];
        p_dis_mw: number[];
        soc_trajectory: number[];
      }
    >;
    uncertainty_method: string;
  };
  execution_metadata: ExecutionMetadata;
}

export interface ExperimentSummary {
  experiment_id: string;
  experiment_type: string;
  benchmark_id: string;
  convergence_status: string;
  feasibility_status: string;
  optimality_status: string;
  model_version: string;
  scientific_hash: string;
  timestamp_utc: string;
  runtime_ms: number;
}

async function reqJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    const errBody = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(typeof errBody.detail === "string" ? errBody.detail : JSON.stringify(errBody.detail));
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => reqJson<HealthResponse>("/health"),
  benchmarks: () => reqJson<BenchmarkList>("/benchmarks"),
  getBenchmark: (id: string) => reqJson<Record<string, unknown>>(`/benchmarks/${id}`),
  runPowerFlow: (payload: Record<string, unknown>) =>
    reqJson<PowerFlowResponse>("/simulate/power-flow", { method: "POST", body: JSON.stringify(payload) }),
  runLfc: (payload: Record<string, unknown>) =>
    reqJson<LfcResponse>("/simulate/lfc", { method: "POST", body: JSON.stringify(payload) }),
  runEld: (payload: Record<string, unknown>) =>
    reqJson<EldResponse>("/optimize/eld", { method: "POST", body: JSON.stringify(payload) }),
  runDcOpf: (payload: Record<string, unknown>) =>
    reqJson<DcOpfResponse>("/optimize/dc-opf", { method: "POST", body: JSON.stringify(payload) }),
  runRenewables: (payload: Record<string, unknown>) =>
    reqJson<{ scientific_result: { t_cell_c: number[]; pv_avail_mw: number[]; wind_avail_mw: number[]; model_note: string } }>(
      "/simulate/renewables",
      { method: "POST", body: JSON.stringify(payload) }
    ),
  runEms: (payload: Record<string, unknown>) =>
    reqJson<{ scientific_result: Record<string, unknown>; execution_metadata: ExecutionMetadata }>("/optimize/ems", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  compareDecision: (payload: Record<string, unknown>) =>
    reqJson<DecisionCompareResponse>("/decision/compare", { method: "POST", body: JSON.stringify(payload) }),
  listExperiments: (limit = 25) => reqJson<{ experiments: ExperimentSummary[] }>(`/experiments?limit=${limit}`),
  exportUrl: (id: string, fmt: "json" | "csv") => `${API_BASE}/experiments/${id}/export?fmt=${fmt}`,
  listResearchDocs: () => reqJson<{ documents: string[] }>("/research/docs"),
  readResearchDoc: (name: string) => reqJson<{ name: string; content: string }>(`/research/docs/${encodeURIComponent(name)}`),
};
