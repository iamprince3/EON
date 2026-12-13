import { useState } from "react";
import { api, DcOpfResponse, EldResponse } from "../api/client";
import { PlotlyChart } from "../components/PlotlyChart";
import { StatusBadge } from "../components/StatusBadges";

export default function DispatchStudio() {
  const [demandMw, setDemandMw] = useState(350);
  const [opfBenchmark, setOpfBenchmark] = useState("case9");
  const [eldRes, setEldRes] = useState<EldResponse | null>(null);
  const [opfRes, setOpfRes] = useState<DcOpfResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const runEld = async () => {
    setLoading(true);
    setError(null);
    try {
      const gens = [
        { gen_id: 1, bus_id: 1, p_min_mw: 50, p_max_mw: 250, cost_a: 0.008, cost_b: 7.0, cost_c: 200 },
        { gen_id: 2, bus_id: 1, p_min_mw: 40, p_max_mw: 200, cost_a: 0.012, cost_b: 6.5, cost_c: 150 },
        { gen_id: 3, bus_id: 1, p_min_mw: 30, p_max_mw: 150, cost_a: 0.015, cost_b: 7.5, cost_c: 100 },
      ];
      const res = await api.runEld({ generators: gens, demand_mw: demandMw });
      setEldRes(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "ELD failed");
    } finally {
      setLoading(false);
    }
  };

  const runDcOpf = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.runDcOpf({ benchmark_id: opfBenchmark });
      setOpfRes(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "DC-OPF failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="bg-white border border-[#E2E4E0] rounded p-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-sm font-semibold">Dispatch Studio — ELD (M09) & DC-OPF (M10)</h2>
          <p className="text-xs text-[#525B56]">Convex economic allocation and linearized network-constrained optimal power flow.</p>
        </div>
        <StatusBadge label="AC-OPF" value="DEFERRED_P1" />
      </div>

      {error && <div className="bg-[#FEF2F2] border border-[#FECACA] text-[#DC2626] text-xs p-3 rounded">{error}</div>}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* ELD Panel */}
        <div className="bg-white border border-[#E2E4E0] rounded p-4 space-y-3">
          <div className="flex items-end justify-between gap-2">
            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-[#525B56]">Economic Load Dispatch (3-Unit Quadratic)</h3>
              <div className="flex items-center gap-2 mt-2">
                <label className="text-xs text-[#525B56]">Total Demand (MW):</label>
                <input
                  type="number"
                  value={demandMw}
                  onChange={(e) => setDemandMw(Number(e.target.value))}
                  className="w-24 border border-[#E2E4E0] rounded px-2 py-1 text-xs font-mono-num"
                />
                <button
                  onClick={runEld}
                  disabled={loading}
                  className="px-3 py-1 text-xs font-medium bg-[#059669] text-white rounded hover:bg-[#047857] cursor-pointer"
                >
                  Solve ELD
                </button>
              </div>
            </div>
            {eldRes && <StatusBadge label="Opt" value={eldRes.scientific_result.optimality_status} />}
          </div>

          {eldRes && (
            <>
              <div className="grid grid-cols-3 gap-2 text-xs">
                <div className="p-2 bg-[#F7F6F2] rounded">
                  <div className="text-[#525B56]">Total Cost</div>
                  <div className="font-mono-num font-semibold">${eldRes.scientific_result.total_cost.toFixed(2)}/h</div>
                </div>
                <div className="p-2 bg-[#F7F6F2] rounded">
                  <div className="text-[#525B56]">System λ</div>
                  <div className="font-mono-num font-semibold">${eldRes.scientific_result.lambda_marginal.toFixed(3)}/MWh</div>
                </div>
                <div className="p-2 bg-[#F7F6F2] rounded">
                  <div className="text-[#525B56]">Balance Error</div>
                  <div className="font-mono-num font-semibold">{eldRes.scientific_result.power_balance_error_mw.toExponential(2)} MW</div>
                </div>
              </div>
              <PlotlyChart
                height={220}
                data={[
                  {
                    x: eldRes.scientific_result.p_gen_mw.map((_, i) => `Gen ${i + 1}`),
                    y: eldRes.scientific_result.p_gen_mw,
                    type: "bar",
                    name: "Dispatch (MW)",
                    marker: { color: "#059669" },
                  },
                ]}
                layout={{ yaxis: { title: "MW" } }}
              />
            </>
          )}
        </div>

        {/* DC-OPF Panel */}
        <div className="bg-white border border-[#E2E4E0] rounded p-4 space-y-3">
          <div className="flex items-end justify-between gap-2">
            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-[#525B56]">MATPOWER DC-OPF</h3>
              <div className="flex items-center gap-2 mt-2">
                <select value={opfBenchmark} onChange={(e) => setOpfBenchmark(e.target.value)} className="border border-[#E2E4E0] rounded px-2 py-1 text-xs bg-white">
                  <option value="case9">WSCC 9-Bus</option>
                  <option value="3bus_analytical">Analytical 3-Bus</option>
                  <option value="case14">IEEE 14-Bus</option>
                </select>
                <button
                  onClick={runDcOpf}
                  disabled={loading}
                  className="px-3 py-1 text-xs font-medium bg-[#0D9488] text-white rounded hover:bg-[#0F766E] cursor-pointer"
                >
                  Solve DC-OPF
                </button>
              </div>
            </div>
            {opfRes && <StatusBadge label="Opt" value={opfRes.scientific_result.optimality_status} />}
          </div>

          {opfRes && (
            <>
              <div className="grid grid-cols-3 gap-2 text-xs">
                <div className="p-2 bg-[#F7F6F2] rounded">
                  <div className="text-[#525B56]">Total Cost</div>
                  <div className="font-mono-num font-semibold">${opfRes.scientific_result.total_cost.toFixed(2)}/h</div>
                </div>
                <div className="p-2 bg-[#F7F6F2] rounded">
                  <div className="text-[#525B56]">Binding Branches</div>
                  <div className="font-mono-num font-semibold">
                    {opfRes.scientific_result.binding_branches.length > 0 ? opfRes.scientific_result.binding_branches.join(", ") : "None"}
                  </div>
                </div>
                <div className="p-2 bg-[#F7F6F2] rounded">
                  <div className="text-[#525B56]">Balance Residual</div>
                  <div className="font-mono-num font-semibold">{opfRes.scientific_result.power_balance_error_mw.toExponential(2)} MW</div>
                </div>
              </div>
              <PlotlyChart
                height={220}
                data={[
                  {
                    x: opfRes.scientific_result.p_gen_mw.map((_, i) => `Gen ${i + 1}`),
                    y: opfRes.scientific_result.p_gen_mw,
                    type: "bar",
                    name: "Optimal Dispatch (MW)",
                    marker: { color: "#0D9488" },
                  },
                ]}
                layout={{ yaxis: { title: "MW" } }}
              />
            </>
          )}
        </div>
      </div>
    </div>
  );
}
