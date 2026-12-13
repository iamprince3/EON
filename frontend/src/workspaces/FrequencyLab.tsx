import { useState } from "react";
import { api, LfcResponse } from "../api/client";
import { PlotlyChart } from "../components/PlotlyChart";
import { StatusBadge } from "../components/StatusBadges";

export default function FrequencyLab() {
  const [mode, setMode] = useState<"lfc_1area" | "lfc_2area">("lfc_2area");
  const [h, setH] = useState(5.0);
  const [d, setD] = useState(0.6);
  const [r, setR] = useState(0.05);
  const [tg, setTg] = useState(0.08);
  const [tt, setTt] = useState(0.3);
  const [ki, setKi] = useState(0.3);
  const [stepLoad, setStepLoad] = useState(0.01);
  const [duration, setDuration] = useState(60);
  const [result, setResult] = useState<LfcResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const runLfc = async () => {
    setLoading(true);
    setError(null);
    try {
      const area1 = { area_id: 1, s_base_mva: 2000, h_s: h, d_pu: d, r_pu: r, t_g_s: tg, t_t_s: tt, kp: 0.0, ki };
      const customCase =
        mode === "lfc_1area"
          ? { name: "Single-Area LFC", f_nominal_hz: 50.0, has_dynamic_params: true, areas: [area1] }
          : {
              name: "Two-Area LFC",
              f_nominal_hz: 50.0,
              has_dynamic_params: true,
              t12_pu_rad: 0.0867,
              areas: [area1, { ...area1, area_id: 2 }],
            };
      const res = await api.runLfc({
        benchmark_id: mode,
        case: customCase,
        step_load_pu: mode === "lfc_1area" ? [stepLoad] : [stepLoad, 0.0],
        duration_s: duration,
        dt_s: 0.05,
      });
      setResult(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "LFC simulation failed");
    } finally {
      setLoading(false);
    }
  };

  const sr = result?.scientific_result;

  return (
    <div className="space-y-4">
      <div className="bg-[#F7F6F2] border border-[#E2E4E0] text-[#525B56] text-xs px-3 py-2 rounded">
        <strong>Academic Benchmark Restriction:</strong> Parameters and responses apply strictly to synthetic single/two-area LFC models (M06–M08) and are not tuning recommendations for physical grid infrastructure.
      </div>

      {/* Controls */}
      <div className="bg-white border border-[#E2E4E0] rounded p-4 grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-9 gap-3 items-end">
        <div>
          <label className="block text-[11px] text-[#525B56] mb-1">Model</label>
          <select value={mode} onChange={(e) => { setMode(e.target.value as "lfc_1area" | "lfc_2area"); setResult(null); }} className="w-full border border-[#E2E4E0] rounded px-2 py-1.5 text-xs bg-white">
            <option value="lfc_1area">Single-Area</option>
            <option value="lfc_2area">Two-Area</option>
          </select>
        </div>
        {[
          { label: "H (s)", val: h, set: setH, step: 0.5 },
          { label: "D (pu)", val: d, set: setD, step: 0.1 },
          { label: "Droop R", val: r, set: setR, step: 0.01 },
          { label: "Tg (s)", val: tg, set: setTg, step: 0.02 },
          { label: "Tt (s)", val: tt, set: setTt, step: 0.05 },
          { label: "Ki (AGC)", val: ki, set: setKi, step: 0.05 },
          { label: "ΔPL1 (pu)", val: stepLoad, set: setStepLoad, step: 0.005 },
          { label: "Duration (s)", val: duration, set: setDuration, step: 10 },
        ].map((f) => (
          <div key={f.label}>
            <label className="block text-[11px] text-[#525B56] mb-1">{f.label}</label>
            <input
              type="number"
              step={f.step}
              value={f.val}
              onChange={(e) => f.set(Number(e.target.value))}
              className="w-full border border-[#E2E4E0] rounded px-2 py-1.5 text-xs font-mono-num"
            />
          </div>
        ))}
        <button
          onClick={runLfc}
          disabled={loading}
          className="col-span-2 sm:col-span-1 px-3 py-1.5 text-xs font-medium bg-[#059669] text-white rounded hover:bg-[#047857] disabled:opacity-50 cursor-pointer"
        >
          {loading ? "Running..." : "Simulate"}
        </button>
      </div>

      {error && <div className="bg-[#FEF2F2] border border-[#FECACA] text-[#DC2626] text-xs p-3 rounded">{error}</div>}

      {/* Functional Block Diagram */}
      <div className="bg-white border border-[#E2E4E0] rounded p-4">
        <div className="flex items-center justify-between mb-2">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-[#525B56]">
            Mathematical Control Loop (Per-Unit Frequency Internal, Hz Output)
          </h3>
          {sr && <StatusBadge label="Stability" value={sr.stable ? "STABLE" : "UNSTABLE"} />}
        </div>
        <svg viewBox="0 0 760 90" className="w-full h-[80px] bg-[#FAF9F6] border border-[#F1F2EE] rounded">
          <rect x="20" y="25" width="120" height="40" rx="4" fill="#FFFFFF" stroke="#059669" />
          <text x="80" y="49" fontSize="10" textAnchor="middle" fill="#1E2421">AGC PI (-Ki/s)</text>
          <line x1="140" y1="45" x2="185" y2="45" stroke="#525B56" strokeWidth="1.5" />
          <rect x="185" y="25" width="130" height="40" rx="4" fill="#FFFFFF" stroke="#1E2421" />
          <text x="250" y="49" fontSize="10" textAnchor="middle" fill="#1E2421">Governor 1/(1+Tg·s)</text>
          <line x1="315" y1="45" x2="360" y2="45" stroke="#525B56" strokeWidth="1.5" />
          <rect x="360" y="25" width="130" height="40" rx="4" fill="#FFFFFF" stroke="#1E2421" />
          <text x="425" y="49" fontSize="10" textAnchor="middle" fill="#1E2421">Turbine 1/(1+Tt·s)</text>
          <line x1="490" y1="45" x2="535" y2="45" stroke="#525B56" strokeWidth="1.5" />
          <rect x="535" y="25" width="145" height="40" rx="4" fill="#FFFFFF" stroke="#0D9488" />
          <text x="607" y="49" fontSize="10" textAnchor="middle" fill="#1E2421">Swing 1/(2H·s + D)</text>
          <text x="715" y="49" fontSize="10" textAnchor="middle" fill="#059669">Δf (Hz)</text>
        </svg>
      </div>

      {sr && (
        <>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <div className="bg-white border border-[#E2E4E0] rounded p-3">
              <div className="text-[11px] text-[#525B56]">Area 1 Frequency Nadir</div>
              <div className="font-mono-num text-sm font-semibold mt-1">{sr.nadir_hz[0].toFixed(4)} Hz</div>
            </div>
            <div className="bg-white border border-[#E2E4E0] rounded p-3">
              <div className="text-[11px] text-[#525B56]">Initial RoCoF (t=0+)</div>
              <div className="font-mono-num text-sm font-semibold mt-1">{sr.rocof_initial_hz_s[0].toFixed(4)} Hz/s</div>
            </div>
            <div className="bg-white border border-[#E2E4E0] rounded p-3">
              <div className="text-[11px] text-[#525B56]">Settling Time (±0.02 Hz)</div>
              <div className="font-mono-num text-sm font-semibold mt-1">
                {sr.settling_time_s[0] !== null ? `${sr.settling_time_s[0].toFixed(2)} s` : "Not settled"}
              </div>
            </div>
            <div className="bg-white border border-[#E2E4E0] rounded p-3">
              <div className="text-[11px] text-[#525B56]">Max Re(λ) Eigenvalue</div>
              <div className="font-mono-num text-sm font-semibold mt-1">{Math.max(...sr.eigenvalues_real).toFixed(4)}</div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="bg-white border border-[#E2E4E0] rounded p-4">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-[#525B56] mb-2">Frequency Deviation Δf(t)</h3>
              <PlotlyChart
                height={260}
                data={sr.df_hz.map((arr, idx) => ({
                  x: sr.time_s,
                  y: arr,
                  name: `Area ${idx + 1} Δf (Hz)`,
                  type: "scatter",
                  line: { color: idx === 0 ? "#059669" : "#0D9488", width: 2 },
                }))}
                layout={{ xaxis: { title: "Time (s)" }, yaxis: { title: "Δf (Hz)" } }}
              />
            </div>
            <div className="bg-white border border-[#E2E4E0] rounded p-4">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-[#525B56] mb-2">
                {sr.ptie_mw ? "Tie-Line Power ΔP_tie,12 (MW) & ACE" : "Area Control Error ACE (pu)"}
              </h3>
              <PlotlyChart
                height={260}
                data={
                  sr.ptie_mw
                    ? [{ x: sr.time_s, y: sr.ptie_mw, name: "ΔP_tie,12 (MW)", type: "scatter", line: { color: "#1E2421", width: 2 } }]
                    : [{ x: sr.time_s, y: sr.ace_pu[0], name: "ACE_1 (pu)", type: "scatter", line: { color: "#1E2421", width: 2 } }]
                }
                layout={{ xaxis: { title: "Time (s)" }, yaxis: { title: sr.ptie_mw ? "MW" : "pu" } }}
              />
            </div>
          </div>
        </>
      )}
    </div>
  );
}
