import { useEffect, useState } from "react";
import { api, ExperimentSummary, HealthResponse } from "../api/client";
import { PlotlyChart } from "../components/PlotlyChart";
import { StatusBadge } from "../components/StatusBadges";

interface CommandCentreProps {
  onNavigate: (tab: string) => void;
}

export default function CommandCentre({ onNavigate }: CommandCentreProps) {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [experiments, setExperiments] = useState<ExperimentSummary[]>([]);
  const [emsPreview, setEmsPreview] = useState<{
    demand: number[];
    pv: number[];
    wind: number[];
    cost: number;
    reUtil: number;
    socEnd: number;
    feasibility: string;
    convergence: string;
  } | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.health().then(setHealth).catch((e) => setError(e.message));
    api.listExperiments(10).then((r) => setExperiments(r.experiments)).catch(() => {});
  }, []);

  const runReferenceSnapshot = async () => {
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
      const ems = await api.runEms({
        benchmark_id: "indragrid_12_ems",
        generators: bm.generators,
        bess: bm.bess,
        demand_mw: bm.demand_mw,
        pv_avail_mw: ren.scientific_result.pv_avail_mw,
        wind_avail_mw: ren.scientific_result.wind_avail_mw,
      });
      const sr = ems.scientific_result as Record<string, unknown>;
      const socArr = sr.soc_trajectory as number[];
      setEmsPreview({
        demand: bm.demand_mw as number[],
        pv: sr.p_pv_disp_mw as number[],
        wind: sr.p_wind_disp_mw as number[],
        cost: sr.operating_cost as number,
        reUtil: sr.renewable_utilization_pct as number,
        socEnd: socArr[socArr.length - 1] * 100,
        feasibility: sr.feasibility_status as string,
        convergence: sr.convergence_status as string,
      });
      const exps = await api.listExperiments(10);
      setExperiments(exps.experiments);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to run reference snapshot");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 bg-white border border-[#E2E4E0] rounded p-4">
        <div>
          <h2 className="text-sm font-semibold text-[#1E2421]">EON Virtual Grid Operations & Research Workstation</h2>
          <p className="text-xs text-[#525B56] mt-0.5">
            Offline Academic Engineering Simulator — All telemetry and metrics are computed on demand from validated mathematical models (M01–M15).
          </p>
        </div>
        <div className="flex items-center gap-2">
          {health && <StatusBadge label="API" value={health.status} />}
          <button
            onClick={runReferenceSnapshot}
            disabled={loading}
            className="px-3 py-1.5 text-xs font-medium bg-[#059669] text-white rounded hover:bg-[#047857] disabled:opacity-50 cursor-pointer"
          >
            {loading ? "Calculating..." : "Run IndraGrid-12 Reference"}
          </button>
        </div>
      </div>

      {error && (
        <div className="bg-[#FEF2F2] border border-[#FECACA] text-[#DC2626] text-xs p-3 rounded">{error}</div>
      )}

      {/* KPI Strip: Real calculated values or explicit empty state */}
      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-3">
        {[
          { label: "Total Demand (24h Peak)", val: emsPreview ? `${Math.max(...emsPreview.demand).toFixed(1)} MW` : "NOT_EVALUATED" },
          { label: "RE Utilization", val: emsPreview ? `${emsPreview.reUtil.toFixed(2)} %` : "NOT_EVALUATED" },
          { label: "Generation Cost", val: emsPreview ? `₹${(emsPreview.cost / 1e6).toFixed(2)}M` : "NOT_EVALUATED" },
          { label: "Terminal BESS SOC", val: emsPreview ? `${emsPreview.socEnd.toFixed(1)} %` : "NOT_EVALUATED" },
          { label: "Solver Convergence", val: emsPreview ? emsPreview.convergence : "NOT_EVALUATED" },
          { label: "Physical Feasibility", val: emsPreview ? emsPreview.feasibility : "NOT_EVALUATED" },
        ].map((kpi) => (
          <div key={kpi.label} className="bg-white border border-[#E2E4E0] rounded p-3">
            <div className="text-[11px] text-[#525B56]">{kpi.label}</div>
            <div className="font-mono-num text-sm font-semibold text-[#1E2421] mt-1">{kpi.val}</div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 bg-white border border-[#E2E4E0] rounded p-4">
          <div className="flex items-center justify-between mb-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-[#525B56]">
              24-Hour Demand & Renewable Dispatch (Calculated)
            </h3>
            <span className="text-[11px] font-mono-num text-[#525B56]">IndraGrid-12 Synthetic</span>
          </div>
          {emsPreview ? (
            <PlotlyChart
              height={260}
              data={[
                { x: Array.from({ length: 24 }, (_, i) => i), y: emsPreview.demand, name: "Demand (MW)", type: "scatter", line: { color: "#1E2421", width: 2 } },
                { x: Array.from({ length: 24 }, (_, i) => i), y: emsPreview.pv, name: "Solar PV (MW)", type: "bar", marker: { color: "#059669" } },
                { x: Array.from({ length: 24 }, (_, i) => i), y: emsPreview.wind, name: "Wind (MW)", type: "bar", marker: { color: "#0D9488" } },
              ]}
              layout={{ barmode: "stack", xaxis: { title: "Hour (h)" }, yaxis: { title: "Power (MW)" } }}
            />
          ) : (
            <div className="h-[260px] flex items-center justify-center border border-dashed border-[#E2E4E0] rounded text-xs text-[#525B56]">
              Click "Run IndraGrid-12 Reference" to compute and plot genuine 24-h dispatch data.
            </div>
          )}
        </div>

        <div className="bg-white border border-[#E2E4E0] rounded p-4 space-y-3">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-[#525B56]">Quick Workspace Navigation</h3>
          <div className="grid grid-cols-1 gap-2">
            {[
              { id: "grid", name: "02 · Grid Studio", desc: "Interactive SLD, AC/DC Power Flow, Y-Bus" },
              { id: "freq", name: "03 · Frequency Lab", desc: "1/2-Area LFC, AGC & Eigenvalue Stability" },
              { id: "dispatch", name: "04 · Dispatch Studio", desc: "ELD & MATPOWER DC-OPF" },
              { id: "renewable", name: "05 · Renewable Lab", desc: "PV, Wind, BESS SOC & 24-h EMS" },
              { id: "decision", name: "06 · Decision Lab", desc: "S1–S4 Strategy Assurance & CVaR95" },
              { id: "research", name: "07 · Research Centre", desc: "Models M01–M15, Validation & Exports" },
            ].map((w) => (
              <button
                key={w.id}
                onClick={() => onNavigate(w.id)}
                className="text-left p-2 border border-[#E2E4E0] rounded hover:border-[#059669] hover:bg-[#F7F6F2] transition-colors cursor-pointer"
              >
                <div className="text-xs font-semibold text-[#1E2421]">{w.name}</div>
                <div className="text-[11px] text-[#525B56]">{w.desc}</div>
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Recent Experiment History */}
      <div className="bg-white border border-[#E2E4E0] rounded p-4">
        <h3 className="text-xs font-semibold uppercase tracking-wider text-[#525B56] mb-2">
          Recent SQLite Experiment History
        </h3>
        {experiments.length === 0 ? (
          <p className="text-xs text-[#525B56]">No experiments recorded yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead>
                <tr className="border-b border-[#E2E4E0] text-[#525B56]">
                  <th className="py-1.5 pr-3">Type</th>
                  <th className="py-1.5 pr-3">Benchmark</th>
                  <th className="py-1.5 pr-3">Convergence</th>
                  <th className="py-1.5 pr-3">Feasibility</th>
                  <th className="py-1.5 pr-3">Runtime</th>
                  <th className="py-1.5">Scientific SHA-256</th>
                </tr>
              </thead>
              <tbody>
                {experiments.map((ex) => (
                  <tr key={ex.experiment_id} className="border-b border-[#F1F2EE]">
                    <td className="py-1.5 pr-3 font-medium">{ex.experiment_type}</td>
                    <td className="py-1.5 pr-3">{ex.benchmark_id}</td>
                    <td className="py-1.5 pr-3 font-mono-num">{ex.convergence_status}</td>
                    <td className="py-1.5 pr-3 font-mono-num">{ex.feasibility_status}</td>
                    <td className="py-1.5 pr-3 font-mono-num">{ex.runtime_ms.toFixed(2)} ms</td>
                    <td className="py-1.5 font-mono-num text-[11px] text-[#525B56]">{ex.scientific_hash.slice(0, 14)}…</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
