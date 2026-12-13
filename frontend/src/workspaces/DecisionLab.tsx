import { useState } from "react";
import { api, DecisionCompareResponse } from "../api/client";
import { PlotlyChart } from "../components/PlotlyChart";
import { StatusBadge } from "../components/StatusBadges";

export default function DecisionLab() {
  const [seed, setSeed] = useState(42);
  const [res, setRes] = useState<DecisionCompareResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const runComparison = async () => {
    setLoading(true);
    setError(null);
    try {
      const bm = (await api.getBenchmark("indragrid_12_ems")) as Record<string, unknown>;
      const ren = await api.runRenewables({
        solar_plant: bm.solar_plant,
        wind_farm: bm.wind_farm,
        irradiance_w_m2: bm.irradiance_w_m2,
        t_amb_c: bm.t_amb_c,
        wind_speed_ms: bm.wind_speed_ms,
      });
      const cmp = await api.compareDecision({
        benchmark_id: "indragrid_12_ems",
        generators: bm.generators,
        bess: bm.bess,
        demand_mw: bm.demand_mw,
        pv_avail_mw: ren.scientific_result.pv_avail_mw,
        wind_avail_mw: ren.scientific_result.wind_avail_mw,
        dt_h: 1.0,
        seed,
      });
      setRes(cmp);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Strategy comparison failed");
    } finally {
      setLoading(false);
    }
  };

  const strategies = res ? Object.values(res.scientific_result.strategies) : [];
  const hours = Array.from({ length: 25 }, (_, i) => i);

  return (
    <div className="space-y-4">
      <div className="bg-white border border-[#E2E4E0] rounded p-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-sm font-semibold">Decision Lab — Grid Decision Assurance Engine (M15)</h2>
          <p className="text-xs text-[#525B56] mt-0.5">
            Side-by-side S1–S4 evaluation on identical IndraGrid-12 inputs. S4 uses reproducible scenario-based forecast-error evaluation (distinct from robust or two-stage stochastic optimization).
          </p>
        </div>
        <div className="flex items-center gap-2">
          <label className="text-xs text-[#525B56]">PRNG Seed:</label>
          <input
            type="number"
            value={seed}
            onChange={(e) => setSeed(Number(e.target.value))}
            className="w-20 border border-[#E2E4E0] rounded px-2 py-1 text-xs font-mono-num"
          />
          <button
            onClick={runComparison}
            disabled={loading}
            className="px-4 py-1.5 text-xs font-medium bg-[#059669] text-white rounded hover:bg-[#047857] disabled:opacity-50 cursor-pointer"
          >
            {loading ? "Evaluating S1–S4..." : "Compare S1–S4"}
          </button>
        </div>
      </div>

      {error && <div className="bg-[#FEF2F2] border border-[#FECACA] text-[#DC2626] text-xs p-3 rounded">{error}</div>}

      {res && (
        <>
          <div className="bg-white border border-[#E2E4E0] rounded p-4 overflow-x-auto">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-[#525B56] mb-2">
              Comparative Engineering & Assurance Matrix (15 Metrics)
            </h3>
            <table className="w-full text-xs text-left">
              <thead>
                <tr className="border-b border-[#E2E4E0] text-[#525B56]">
                  <th className="py-2 pr-3">Strategy</th>
                  <th className="py-2 pr-3">Cost (INR)</th>
                  <th className="py-2 pr-3">RE Util (%)</th>
                  <th className="py-2 pr-3">Curtailment (MWh)</th>
                  <th className="py-2 pr-3">ENS (MWh)</th>
                  <th className="py-2 pr-3">Term SOC</th>
                  <th className="py-2 pr-3">ε_P (MW) / ε_E (MWh)</th>
                  <th className="py-2 pr-3">CVaR95 (INR)</th>
                  <th className="py-2 pr-3">Worst Scen ENS</th>
                  <th className="py-2 pr-3">Freq / Voltage / Loss</th>
                  <th className="py-2">Independent Statuses</th>
                </tr>
              </thead>
              <tbody>
                {strategies.map((s) => (
                  <tr key={s.strategy_id} className="border-b border-[#F1F2EE]">
                    <td className="py-2 pr-3 font-semibold">{s.strategy_id}</td>
                    <td className="py-2 pr-3 font-mono-num">
                      {s.total_operating_cost !== null ? s.total_operating_cost.toLocaleString("en-IN", { maximumFractionDigits: 0 }) : "NOT_EVALUATED"}
                    </td>
                    <td className="py-2 pr-3 font-mono-num">
                      {s.renewable_utilization_pct !== null ? `${s.renewable_utilization_pct.toFixed(2)}%` : "NOT_EVALUATED"}
                    </td>
                    <td className="py-2 pr-3 font-mono-num">
                      {s.renewable_curtailment_mwh !== null ? s.renewable_curtailment_mwh.toFixed(2) : "NOT_EVALUATED"}
                    </td>
                    <td className="py-2 pr-3 font-mono-num">
                      {s.unserved_energy_mwh !== null ? s.unserved_energy_mwh.toFixed(2) : "NOT_EVALUATED"}
                    </td>
                    <td className="py-2 pr-3 font-mono-num">
                      {s.terminal_soc_pct !== null ? `${s.terminal_soc_pct.toFixed(1)}%` : "NOT_EVALUATED"}
                    </td>
                    <td className="py-2 pr-3 font-mono-num">
                      {s.power_balance_error_mw !== null && s.energy_balance_error_mwh !== null
                        ? `${s.power_balance_error_mw.toExponential(1)} / ${s.energy_balance_error_mwh.toExponential(1)}`
                        : "NOT_EVALUATED"}
                    </td>
                    <td className="py-2 pr-3 font-mono-num">
                      {s.uncertainty_cvar95_cost !== null ? s.uncertainty_cvar95_cost.toLocaleString("en-IN", { maximumFractionDigits: 0 }) : "NOT_APPLICABLE"}
                    </td>
                    <td className="py-2 pr-3 font-mono-num">
                      {s.uncertainty_worst_ens_mwh !== null ? `${s.uncertainty_worst_ens_mwh.toFixed(2)} MWh` : "NOT_APPLICABLE"}
                    </td>
                    <td className="py-2 pr-3 font-mono-num text-[11px] text-[#525B56]">{s.frequency_nadir_hz}</td>
                    <td className="py-2 flex flex-wrap gap-1">
                      <StatusBadge label="Conv" value={s.convergence_status} />
                      <StatusBadge label={s.strategy_id === "S4" ? "Nominal Feas" : "Feas"} value={s.feasibility_status} />
                      <StatusBadge label="Opt" value={s.optimality_status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="bg-white border border-[#E2E4E0] rounded p-4">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-[#525B56] mb-2">Operating Cost Trade-Off (INR)</h3>
              {strategies.some((s) => s.total_operating_cost !== null) ? (
                <PlotlyChart
                  height={250}
                  data={[
                    {
                      x: strategies.filter((s) => s.total_operating_cost !== null).map((s) => s.strategy_id),
                      y: strategies.filter((s) => s.total_operating_cost !== null).map((s) => s.total_operating_cost as number),
                      type: "bar",
                      name: "Expected / Deterministic Cost",
                      marker: { color: ["#525B56", "#059669", "#0D9488", "#D97706"] },
                    },
                  ]}
                  layout={{ yaxis: { title: "INR" } }}
                />
              ) : (
                <div className="h-[250px] flex items-center justify-center border border-dashed border-[#E2E4E0] rounded text-xs font-mono-num text-[#525B56]">
                  NOT_EVALUATED — No valid strategy cost available.
                </div>
              )}
            </div>

            <div className="bg-white border border-[#E2E4E0] rounded p-4">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-[#525B56] mb-2">BESS SOC Comparison (S1 vs S2 vs S3)</h3>
              {["S1", "S2", "S3"].some((sid) => res.scientific_result.strategies[sid]?.total_operating_cost !== null) ? (
                <PlotlyChart
                  height={250}
                  data={["S1", "S2", "S3"]
                    .filter((sid) => res.scientific_result.strategies[sid]?.total_operating_cost !== null)
                    .map((sid, idx) => ({
                      x: hours,
                      y: res.scientific_result.trajectories[sid].soc_trajectory.map((v) => v * 100),
                      name: `${sid} SOC (%)`,
                      type: "scatter",
                      line: { color: ["#525B56", "#059669", "#0D9488"][idx], width: 2 },
                    }))}
                  layout={{ xaxis: { title: "Hour (h)" }, yaxis: { title: "SOC (%)", range: [0, 100] } }}
                />
              ) : (
                <div className="h-[250px] flex items-center justify-center border border-dashed border-[#E2E4E0] rounded text-xs font-mono-num text-[#525B56]">
                  NOT_EVALUATED — Optimization trajectories unavailable.
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
