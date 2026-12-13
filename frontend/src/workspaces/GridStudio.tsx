import { useEffect, useMemo, useState } from "react";
import { api, PowerFlowResponse } from "../api/client";
import { PlotlyChart } from "../components/PlotlyChart";
import { StatusBadge } from "../components/StatusBadges";

interface NetworkJson {
  name: string;
  base_mva: number;
  buses: { bus_id: number; name: string; bus_type: number; base_kv: number; v_min_pu: number; v_max_pu: number }[];
  branches: { branch_id: number; from_bus: number; to_bus: number; r_pu: number; x_pu: number; rate_a_mva: number; tap_ratio: number; shift_deg: number }[];
  generators: { gen_id: number; bus_id: number; p_mw: number }[];
  loads: { load_id: number; bus_id: number; p_mw: number; q_mvar: number }[];
}

export default function GridStudio() {
  const [benchmarkId, setBenchmarkId] = useState("case14");
  const [method, setMethod] = useState<"ac_nr" | "dc">("ac_nr");
  const [tol, setTol] = useState(1e-8);
  const [maxIter, setMaxIter] = useState(50);
  const [netCase, setNetCase] = useState<NetworkJson | null>(null);
  const [result, setResult] = useState<PowerFlowResponse | null>(null);
  const [selectedBusIdx, setSelectedBusIdx] = useState<number | null>(null);
  const [selectedBranchIdx, setSelectedBranchIdx] = useState<number | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setResult(null);
    setSelectedBusIdx(null);
    setSelectedBranchIdx(null);
    api
      .getBenchmark(benchmarkId)
      .then((d) => setNetCase(d as unknown as NetworkJson))
      .catch((e) => setError(e.message));
  }, [benchmarkId]);

  const runSimulation = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.runPowerFlow({
        benchmark_id: benchmarkId,
        method,
        tol,
        max_iter: maxIter,
        enforce_q_limits: true,
      });
      setResult(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Power flow simulation failed");
    } finally {
      setLoading(false);
    }
  };

  // Compute deterministic circular/grid SVG coordinates for buses
  const busCoords = useMemo(() => {
    if (!netCase) return new Map<number, { x: number; y: number }>();
    const n = netCase.buses.length;
    const map = new Map<number, { x: number; y: number }>();
    const cx = 310;
    const cy = 175;
    const rx = n <= 9 ? 190 : 250;
    const ry = n <= 9 ? 115 : 135;
    netCase.buses.forEach((b, idx) => {
      const angle = (2 * Math.PI * idx) / n - Math.PI / 2;
      map.set(b.bus_id, { x: cx + rx * Math.cos(angle), y: cy + ry * Math.sin(angle) });
    });
    return map;
  }, [netCase]);

  const sr = result?.scientific_result;

  return (
    <div className="space-y-4">
      {/* Controls Bar */}
      <div className="bg-white border border-[#E2E4E0] rounded p-4 flex flex-wrap items-end gap-4">
        <div>
          <label className="block text-[11px] font-medium text-[#525B56] mb-1">Benchmark Network</label>
          <select
            value={benchmarkId}
            onChange={(e) => setBenchmarkId(e.target.value)}
            className="border border-[#E2E4E0] rounded px-2.5 py-1.5 text-xs bg-white"
          >
            <option value="3bus_analytical">Analytical 3-Bus</option>
            <option value="case9">WSCC 9-Bus (MATPOWER)</option>
            <option value="case14">IEEE 14-Bus</option>
            <option value="case39">IEEE 39-Bus New England</option>
          </select>
        </div>
        <div>
          <label className="block text-[11px] font-medium text-[#525B56] mb-1">Solver Method</label>
          <select
            value={method}
            onChange={(e) => {
              setMethod(e.target.value as "ac_nr" | "dc");
              setResult(null);
            }}
            className="border border-[#E2E4E0] rounded px-2.5 py-1.5 text-xs bg-white"
          >
            <option value="ac_nr">AC Newton–Raphson (M04)</option>
            <option value="dc">DC Linear Approximation (M05)</option>
          </select>
        </div>
        <div>
          <label className="block text-[11px] font-medium text-[#525B56] mb-1">Tolerance (pu)</label>
          <input
            type="number"
            step="1e-8"
            value={tol}
            onChange={(e) => setTol(Number(e.target.value))}
            className="w-28 border border-[#E2E4E0] rounded px-2.5 py-1.5 text-xs font-mono-num"
          />
        </div>
        <div>
          <label className="block text-[11px] font-medium text-[#525B56] mb-1">Max Iterations</label>
          <input
            type="number"
            min={1}
            max={200}
            value={maxIter}
            onChange={(e) => setMaxIter(Number(e.target.value))}
            className="w-24 border border-[#E2E4E0] rounded px-2.5 py-1.5 text-xs font-mono-num"
          />
        </div>
        <button
          onClick={runSimulation}
          disabled={loading}
          className="px-4 py-1.5 text-xs font-medium bg-[#059669] text-white rounded hover:bg-[#047857] disabled:opacity-50 cursor-pointer"
        >
          {loading ? "Solving..." : "Run Power Flow"}
        </button>
        {sr && (
          <div className="flex flex-wrap items-center gap-2 ml-auto">
            <StatusBadge label="Convergence" value={sr.convergence_status} />
            <StatusBadge label="Feasibility" value={sr.feasibility_status} />
          </div>
        )}
      </div>

      {method === "dc" && (
        <div className="bg-[#FFFBEB] border border-[#FDE68A] text-[#92400E] text-xs px-3 py-2 rounded">
          <strong>DC Power Flow Approximation Notice:</strong> Assumes flat voltages (|V| = 1.0 pu), lossless lines (R = 0), and neglects reactive power (Q). AC voltage magnitudes and Q-flows are intentionally reported as N/A.
        </div>
      )}

      {error && (
        <div className="bg-[#FEF2F2] border border-[#FECACA] text-[#DC2626] text-xs p-3 rounded">{error}</div>
      )}

      {sr && sr.convergence_status === "NON_CONVERGED" && (
        <div className="bg-[#FEF2F2] border border-[#FECACA] text-[#DC2626] text-xs p-3 rounded">
          <strong>Solver Failure:</strong> Newton–Raphson failed to converge within {sr.iterations} iterations (max mismatch: {sr.max_mismatch_pu.toExponential(2)} pu).
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Interactive SVG Single-Line Diagram */}
        <div className="lg:col-span-2 bg-white border border-[#E2E4E0] rounded p-4">
          <div className="flex items-center justify-between mb-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-[#525B56]">
              Interactive Single-Line Diagram ({netCase?.name ?? benchmarkId})
            </h3>
            <span className="text-[11px] text-[#525B56]">Click any bus or branch to inspect</span>
          </div>
          <svg viewBox="0 0 620 350" className="w-full h-[330px] border border-[#F1F2EE] bg-[#FAF9F6] rounded">
            {/* Branches */}
            {netCase?.branches.map((br, idx) => {
              const p1 = busCoords.get(br.from_bus);
              const p2 = busCoords.get(br.to_bus);
              if (!p1 || !p2) return null;
              const pf = sr ? sr.branch_pf_mw[idx] : 0;
              const loadingPct = sr && br.rate_a_mva > 0 ? (Math.abs(pf) / br.rate_a_mva) * 100 : 0;
              const stroke = loadingPct > 100 ? "#DC2626" : loadingPct > 85 ? "#D97706" : selectedBranchIdx === idx ? "#0D9488" : "#94A3B8";
              const isTrafo = br.tap_ratio !== 1.0 || br.shift_deg !== 0.0;
              const mx = (p1.x + p2.x) / 2;
              const my = (p1.y + p2.y) / 2;
              return (
                <g
                  key={br.branch_id}
                  onClick={() => {
                    setSelectedBranchIdx(idx);
                    setSelectedBusIdx(null);
                  }}
                  className="cursor-pointer"
                >
                  <line x1={p1.x} y1={p1.y} x2={p2.x} y2={p2.y} stroke={stroke} strokeWidth={selectedBranchIdx === idx ? 3 : 1.75} />
                  {isTrafo && <circle cx={mx} cy={my} r={5} fill="#FFFFFF" stroke="#0D9488" strokeWidth={1.5} />}
                  {sr && (
                    <text x={mx} y={my - 4} fontSize="8" fill="#525B56" textAnchor="middle">
                      {pf.toFixed(1)}
                    </text>
                  )}
                </g>
              );
            })}

            {/* Buses */}
            {netCase?.buses.map((bus, idx) => {
              const pt = busCoords.get(bus.bus_id);
              if (!pt) return null;
              const vm = sr?.v_mag_pu ? sr.v_mag_pu[idx] : null;
              const fill =
                bus.bus_type === 3
                  ? "#059669"
                  : bus.bus_type === 2
                  ? "#0D9488"
                  : vm !== null && (vm < bus.v_min_pu || vm > bus.v_max_pu)
                  ? "#DC2626"
                  : "#1E2421";
              return (
                <g
                  key={bus.bus_id}
                  onClick={() => {
                    setSelectedBusIdx(idx);
                    setSelectedBranchIdx(null);
                  }}
                  className="cursor-pointer"
                >
                  <circle
                    cx={pt.x}
                    cy={pt.y}
                    r={selectedBusIdx === idx ? 11 : 8}
                    fill={fill}
                    stroke="#FFFFFF"
                    strokeWidth={2}
                  />
                  <text x={pt.x} y={pt.y + 3} fontSize="8" fill="#FFFFFF" textAnchor="middle" fontWeight="600">
                    {bus.bus_id}
                  </text>
                  {vm !== null && (
                    <text x={pt.x} y={pt.y - 12} fontSize="8.5" fill="#1E2421" textAnchor="middle">
                      {vm.toFixed(3)} pu
                    </text>
                  )}
                </g>
              );
            })}
          </svg>
        </div>

        {/* Inspector & Summary */}
        <div className="bg-white border border-[#E2E4E0] rounded p-4 space-y-3">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-[#525B56]">Network & Y-Bus Inspector</h3>
          {sr ? (
            <div className="space-y-2 text-xs">
              <div className="flex justify-between py-1 border-b border-[#F1F2EE]">
                <span className="text-[#525B56]">Y-Bus Shape / NNZ</span>
                <span className="font-mono-num font-medium">
                  {sr.ybus_shape[0]}×{sr.ybus_shape[1]} ({sr.ybus_nnz} nnz)
                </span>
              </div>
              <div className="flex justify-between py-1 border-b border-[#F1F2EE]">
                <span className="text-[#525B56]">Iterations / Max Mismatch</span>
                <span className="font-mono-num font-medium">
                  {sr.iterations} / {sr.max_mismatch_pu.toExponential(2)} pu
                </span>
              </div>
              <div className="flex justify-between py-1 border-b border-[#F1F2EE]">
                <span className="text-[#525B56]">Active Losses</span>
                <span className="font-mono-num font-medium">{sr.p_loss_mw.toFixed(4)} MW</span>
              </div>
              <div className="flex justify-between py-1 border-b border-[#F1F2EE]">
                <span className="text-[#525B56]">Runtime</span>
                <span className="font-mono-num font-medium">{result.execution_metadata.runtime_ms.toFixed(2)} ms</span>
              </div>
            </div>
          ) : (
            <p className="text-xs text-[#525B56]">Run power flow to inspect Y-Bus sparsity, residuals, and losses.</p>
          )}

          {selectedBusIdx !== null && netCase && (
            <div className="p-2.5 bg-[#F7F6F2] border border-[#E2E4E0] rounded text-xs space-y-1">
              <div className="font-semibold">Bus {netCase.buses[selectedBusIdx].bus_id} ({netCase.buses[selectedBusIdx].base_kv} kV)</div>
              <div>Type: {netCase.buses[selectedBusIdx].bus_type === 3 ? "SLACK" : netCase.buses[selectedBusIdx].bus_type === 2 ? "PV" : "PQ"}</div>
              {sr && (
                <>
                  <div className="font-mono-num">|V|: {sr.v_mag_pu ? `${sr.v_mag_pu[selectedBusIdx].toFixed(5)} pu` : "N/A (DC)"}</div>
                  <div className="font-mono-num">Angle: {sr.v_ang_deg[selectedBusIdx].toFixed(3)} deg</div>
                  <div className="font-mono-num">P_gen: {sr.p_gen_bus_mw[selectedBusIdx].toFixed(2)} MW</div>
                </>
              )}
            </div>
          )}

          {selectedBranchIdx !== null && netCase && (
            <div className="p-2.5 bg-[#F7F6F2] border border-[#E2E4E0] rounded text-xs space-y-1">
              <div className="font-semibold">
                Branch {netCase.branches[selectedBranchIdx].branch_id} ({netCase.branches[selectedBranchIdx].from_bus} → {netCase.branches[selectedBranchIdx].to_bus})
              </div>
              <div className="font-mono-num">
                r={netCase.branches[selectedBranchIdx].r_pu.toFixed(4)}, x={netCase.branches[selectedBranchIdx].x_pu.toFixed(4)} pu
              </div>
              {sr && (
                <div className="font-mono-num">
                  P_flow: {sr.branch_pf_mw[selectedBranchIdx].toFixed(2)} MW
                </div>
              )}
            </div>
          )}

          {sr && sr.mismatch_history.length > 0 && (
            <PlotlyChart
              height={160}
              data={[
                {
                  x: sr.mismatch_history.map((_, i) => i),
                  y: sr.mismatch_history,
                  type: "scatter",
                  mode: "lines+markers",
                  name: "Max Mismatch (pu)",
                  line: { color: "#059669" },
                },
              ]}
              layout={{ margin: { t: 18, r: 10, b: 30, l: 45 }, yaxis: { type: "log", title: "pu" }, xaxis: { title: "Iter" } }}
            />
          )}
        </div>
      </div>

      {/* Bus Data Table */}
      {sr && (
        <div className="bg-white border border-[#E2E4E0] rounded p-4 overflow-x-auto">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-[#525B56] mb-2">Bus Results Table</h3>
          <table className="w-full text-xs text-left">
            <thead>
              <tr className="border-b border-[#E2E4E0] text-[#525B56]">
                <th className="py-1.5 pr-3">Bus ID</th>
                <th className="py-1.5 pr-3">|V| (pu)</th>
                <th className="py-1.5 pr-3">Angle (deg)</th>
                <th className="py-1.5 pr-3">P_gen (MW)</th>
                <th className="py-1.5">Q_gen (MVAr)</th>
              </tr>
            </thead>
            <tbody>
              {sr.bus_ids.slice(0, 20).map((bid, i) => (
                <tr key={bid} className="border-b border-[#F1F2EE]">
                  <td className="py-1 pr-3 font-mono-num">{bid}</td>
                  <td className="py-1 pr-3 font-mono-num">{sr.v_mag_pu ? sr.v_mag_pu[i].toFixed(5) : "N/A (DC)"}</td>
                  <td className="py-1 pr-3 font-mono-num">{sr.v_ang_deg[i].toFixed(3)}</td>
                  <td className="py-1 pr-3 font-mono-num">{sr.p_gen_bus_mw[i].toFixed(2)}</td>
                  <td className="py-1 font-mono-num">{sr.q_gen_bus_mvar ? sr.q_gen_bus_mvar[i].toFixed(2) : "N/A (DC)"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
