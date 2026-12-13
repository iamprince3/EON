import { useState } from "react";
import { api } from "../api/client";
import { PlotlyChart } from "../components/PlotlyChart";
import { StatusBadge } from "../components/StatusBadges";

export default function RenewableLab() {
  const [pvDcMw, setPvDcMw] = useState(220);
  const [pvInvMw, setPvInvMw] = useState(200);
  const [windRatedMw, setWindRatedMw] = useState(120);
  const [bessCapMwh, setBessCapMwh] = useState(400);
  const [bessPowerMw, setBessPowerMw] = useState(100);
  const [socInit, setSocInit] = useState(0.5);
  const [res, setRes] = useState<{
    pvAvail: number[];
    windAvail: number[];
    tCell: number[];
    ems: Record<string, unknown>;
    demand: number[];
  } | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const runRenewableEms = async () => {
    setLoading(true);
    setError(null);
    try {
      const bm = (await api.getBenchmark("indragrid_12_ems")) as Record<string, unknown>;
      const solarPlant = { ...(bm.solar_plant as Record<string, unknown>), p_rated_dc_mw: pvDcMw, p_inv_max_mw: pvInvMw };
      const windFarm = { ...(bm.wind_farm as Record<string, unknown>), p_rated_mw: windRatedMw };
      const bess = {
        ...(bm.bess as Record<string, unknown>),
        e_cap_mwh: bessCapMwh,
        p_ch_max_mw: bessPowerMw,
        p_dis_max_mw: bessPowerMw,
        soc_init: socInit,
      };
      const ren = await api.runRenewables({
        solar_plant: solarPlant,
        wind_farm: windFarm,
        irradiance_w_m2: bm.irradiance_w_m2,
        t_amb_c: bm.t_amb_c,
        wind_speed_ms: bm.wind_speed_ms,
      });
      const ems = await api.runEms({
        benchmark_id: "indragrid_12_ems",
        generators: bm.generators,
        bess,
        demand_mw: bm.demand_mw,
        pv_avail_mw: ren.scientific_result.pv_avail_mw,
        wind_avail_mw: ren.scientific_result.wind_avail_mw,
      });
      setRes({
        pvAvail: ren.scientific_result.pv_avail_mw,
        windAvail: ren.scientific_result.wind_avail_mw,
        tCell: ren.scientific_result.t_cell_c,
        ems: ems.scientific_result,
        demand: bm.demand_mw as number[],
      });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Renewable / EMS run failed");
    } finally {
      setLoading(false);
    }
  };

  const hours = Array.from({ length: 24 }, (_, i) => i);
  const socHours = Array.from({ length: 25 }, (_, i) => i);

  return (
    <div className="space-y-4">
      <div className="bg-white border border-[#E2E4E0] rounded p-4 grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3 items-end">
        {[
          { label: "PV DC (MW)", val: pvDcMw, set: setPvDcMw },
          { label: "PV Inv Max (MW)", val: pvInvMw, set: setPvInvMw },
          { label: "Wind Rated (MW)", val: windRatedMw, set: setWindRatedMw },
          { label: "BESS Cap (MWh)", val: bessCapMwh, set: setBessCapMwh },
          { label: "BESS Power (MW)", val: bessPowerMw, set: setBessPowerMw },
          { label: "Initial SOC (0-1)", val: socInit, set: setSocInit, step: 0.05 },
        ].map((f) => (
          <div key={f.label}>
            <label className="block text-[11px] text-[#525B56] mb-1">{f.label}</label>
            <input
              type="number"
              step={f.step ?? 10}
              value={f.val}
              onChange={(e) => f.set(Number(e.target.value))}
              className="w-full border border-[#E2E4E0] rounded px-2 py-1.5 text-xs font-mono-num"
            />
          </div>
        ))}
        <button
          onClick={runRenewableEms}
          disabled={loading}
          className="px-3 py-1.5 text-xs font-medium bg-[#059669] text-white rounded hover:bg-[#047857] disabled:opacity-50 cursor-pointer"
        >
          {loading ? "Optimizing..." : "Run 24-h EMS"}
        </button>
      </div>

      {error && <div className="bg-[#FEF2F2] border border-[#FECACA] text-[#DC2626] text-xs p-3 rounded">{error}</div>}

      {res && (
        <>
          <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
            <div className="bg-white border border-[#E2E4E0] rounded p-3">
              <div className="text-[11px] text-[#525B56]">RE Utilization</div>
              <div className="font-mono-num text-sm font-semibold mt-1">
                {res.ems.renewable_utilization_pct !== null ? `${(res.ems.renewable_utilization_pct as number).toFixed(2)} %` : "NOT_EVALUATED"}
              </div>
            </div>
            <div className="bg-white border border-[#E2E4E0] rounded p-3">
              <div className="text-[11px] text-[#525B56]">Curtailment</div>
              <div className="font-mono-num text-sm font-semibold mt-1">
                {res.ems.total_curtailment_mwh !== null ? `${(res.ems.total_curtailment_mwh as number).toFixed(2)} MWh` : "NOT_EVALUATED"}
              </div>
            </div>
            <div className="bg-white border border-[#E2E4E0] rounded p-3">
              <div className="text-[11px] text-[#525B56]">Power Residual (ε_P)</div>
              <div className="font-mono-num text-sm font-semibold mt-1">
                {res.ems.power_balance_error_mw !== null ? `${(res.ems.power_balance_error_mw as number).toExponential(2)} MW` : "NOT_EVALUATED"}
              </div>
            </div>
            <div className="bg-white border border-[#E2E4E0] rounded p-3">
              <div className="text-[11px] text-[#525B56]">Energy Residual (ε_E)</div>
              <div className="font-mono-num text-sm font-semibold mt-1">
                {res.ems.energy_balance_error_mwh !== null ? `${(res.ems.energy_balance_error_mwh as number).toExponential(2)} MWh` : "NOT_EVALUATED"}
              </div>
            </div>
            <div className="bg-white border border-[#E2E4E0] rounded p-3 flex items-center justify-between">
              <div>
                <div className="text-[11px] text-[#525B56]">Optimality</div>
                <div className="mt-1"><StatusBadge label="MILP" value={res.ems.optimality_status as string} /></div>
              </div>
            </div>
          </div>

          {res.ems.feasibility_status === "INFEASIBLE" && (
            <div className="bg-[#FEF2F2] border border-[#FECACA] text-[#DC2626] text-xs p-3 rounded">
              <strong>EMS Infeasible:</strong> {(res.ems.violations as string[]).join("; ") || "Optimization failed to find a feasible schedule."}
            </div>
          )}

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="bg-white border border-[#E2E4E0] rounded p-4">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-[#525B56] mb-2">
                24-Hour PV, Wind & Demand Balance (Simplified PV Model M11 + Wind M12)
              </h3>
              <PlotlyChart
                height={270}
                data={[
                  { x: hours, y: res.demand, name: "Demand (MW)", type: "scatter", line: { color: "#1E2421", width: 2 } },
                  { x: hours, y: res.pvAvail, name: "PV Available (MW)", type: "scatter", line: { color: "#059669" } },
                  { x: hours, y: res.windAvail, name: "Wind Available (MW)", type: "scatter", line: { color: "#0D9488" } },
                  ...(res.ems.operating_cost !== null
                    ? [{ x: hours, y: res.ems.curtailment_mw as number[], name: "Curtailment (MW)", type: "bar" as const, marker: { color: "#D97706" } }]
                    : []),
                ]}
                layout={{ xaxis: { title: "Hour (h)" }, yaxis: { title: "MW" } }}
              />
            </div>

            <div className="bg-white border border-[#E2E4E0] rounded p-4">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-[#525B56] mb-2">
                BESS Charge/Discharge & SOC Trajectory (M13)
              </h3>
              {res.ems.operating_cost !== null ? (
                <PlotlyChart
                  height={270}
                  data={[
                    { x: socHours, y: (res.ems.soc_trajectory as number[]).map((s) => s * 100), name: "SOC (%)", type: "scatter", line: { color: "#059669", width: 2 } },
                    { x: hours, y: res.ems.p_ch_mw as number[], name: "Charge (MW)", type: "bar", yaxis: "y2", marker: { color: "#0D9488" } },
                    { x: hours, y: (res.ems.p_dis_mw as number[]).map((v) => -v), name: "Discharge (MW)", type: "bar", yaxis: "y2", marker: { color: "#D97706" } },
                  ]}
                  layout={{
                    xaxis: { title: "Hour (h)" },
                    yaxis: { title: "SOC (%)", range: [0, 100] },
                    yaxis2: { title: "Power (MW)", overlaying: "y", side: "right" },
                  }}
                />
              ) : (
                <div className="h-[270px] flex items-center justify-center border border-dashed border-[#E2E4E0] rounded text-xs font-mono-num text-[#525B56]">
                  NOT_EVALUATED — EMS optimization infeasible; trajectory hidden.
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
