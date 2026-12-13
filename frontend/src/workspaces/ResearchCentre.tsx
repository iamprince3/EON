import { useEffect, useState } from "react";
import { api, ExperimentSummary } from "../api/client";

const VALIDATION_SUMMARY = [
  { id: "V01–V22", scope: "Per-unit, Topology, Y-Bus, AC/DC-PF vs pandapower, LFC/AGC, ELD", status: "PASSED (Phase 02–05)" },
  { id: "V23", scope: "DC-OPF vs pandapower (case9 passed; case14 not executed)", status: "PARTIALLY VERIFIED" },
  { id: "V25–V28, V30–V33, V35–V39", scope: "PV, Wind, BESS Timestep, MILP Balance, S1–S4, Hash, Robustness, Perf", status: "PASSED (Phase 03–05)" },
  { id: "V29, V34", scope: "24-h EMS vs PyPSA/RTS-GMLC oracle (V29); Full coupled PF-OPF-LFC (V34)", status: "PARTIALLY VERIFIED" },
  { id: "V24, V40–V44", scope: "AC-OPF, 73-Bus 7-Day RTS-GMLC, 2-Stage CVaR, Robust, E2E CI", status: "DEFERRED / NOT EXECUTED" },
];

export default function ResearchCentre() {
  const [docs, setDocs] = useState<string[]>([]);
  const [selectedDoc, setSelectedDoc] = useState<string>("");
  const [docContent, setDocContent] = useState<string>("");
  const [experiments, setExperiments] = useState<ExperimentSummary[]>([]);

  useEffect(() => {
    api.listResearchDocs().then((r) => {
      setDocs(r.documents);
      if (r.documents.length > 0) {
        setSelectedDoc(r.documents[0]);
      }
    }).catch(() => {});
    api.listExperiments(25).then((r) => setExperiments(r.experiments)).catch(() => {});
  }, []);

  useEffect(() => {
    if (!selectedDoc) return;
    api.readResearchDoc(selectedDoc).then((r) => setDocContent(r.content)).catch(() => {});
  }, [selectedDoc]);

  return (
    <div className="space-y-4">
      <div className="bg-white border border-[#E2E4E0] rounded p-4">
        <h2 className="text-sm font-semibold">Research Centre — Mathematical Models, Validation Evidence & Exports</h2>
        <p className="text-xs text-[#525B56] mt-0.5">
          Direct access to Phase 01/01.1 scientific specifications (M01–M15), honest validation status, and reproducible SQLite experiment exports.
        </p>
      </div>

      {/* Validation Status Table */}
      <div className="bg-white border border-[#E2E4E0] rounded p-4 overflow-x-auto">
        <h3 className="text-xs font-semibold uppercase tracking-wider text-[#525B56] mb-2">Validation Protocol Evidence</h3>
        <table className="w-full text-xs text-left">
          <thead>
            <tr className="border-b border-[#E2E4E0] text-[#525B56]">
              <th className="py-1.5 pr-3">Check IDs</th>
              <th className="py-1.5 pr-3">Engineering Scope</th>
              <th className="py-1.5">Status</th>
            </tr>
          </thead>
          <tbody>
            {VALIDATION_SUMMARY.map((row) => (
              <tr key={row.id} className="border-b border-[#F1F2EE]">
                <td className="py-1.5 pr-3 font-mono-num font-semibold">{row.id}</td>
                <td className="py-1.5 pr-3">{row.scope}</td>
                <td className={`py-1.5 font-mono-num font-medium ${row.status.startsWith("PASSED") ? "text-[#059669]" : "text-[#D97706]"}`}>
                  {row.status}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Research Document Reader */}
        <div className="bg-white border border-[#E2E4E0] rounded p-4 space-y-2">
          <div className="flex items-center justify-between gap-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-[#525B56]">Phase 01/01.1 Research Library</h3>
            <select
              value={selectedDoc}
              onChange={(e) => setSelectedDoc(e.target.value)}
              className="border border-[#E2E4E0] rounded px-2 py-1 text-xs bg-white"
            >
              {docs.map((d) => (
                <option key={d} value={d}>{d}</option>
              ))}
            </select>
          </div>
          <pre className="h-[320px] overflow-auto p-3 bg-[#FAF9F6] border border-[#E2E4E0] rounded text-[11px] font-mono-num whitespace-pre-wrap">
            {docContent || "Select a research document to inspect."}
          </pre>
        </div>

        {/* Experiment Export Table */}
        <div className="bg-white border border-[#E2E4E0] rounded p-4 space-y-2">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-[#525B56]">Experiment Archive & Exports</h3>
          <div className="h-[320px] overflow-auto">
            <table className="w-full text-xs text-left">
              <thead>
                <tr className="border-b border-[#E2E4E0] text-[#525B56]">
                  <th className="py-1.5 pr-2">Type</th>
                  <th className="py-1.5 pr-2">Benchmark</th>
                  <th className="py-1.5 pr-2">Hash</th>
                  <th className="py-1.5">Export</th>
                </tr>
              </thead>
              <tbody>
                {experiments.map((ex) => (
                  <tr key={ex.experiment_id} className="border-b border-[#F1F2EE]">
                    <td className="py-1.5 pr-2">{ex.experiment_type}</td>
                    <td className="py-1.5 pr-2">{ex.benchmark_id}</td>
                    <td className="py-1.5 pr-2 font-mono-num text-[11px]">{ex.scientific_hash.slice(0, 10)}…</td>
                    <td className="py-1.5 flex gap-2">
                      <a href={api.exportUrl(ex.experiment_id, "json")} target="_blank" rel="noreferrer" className="text-[#059669] hover:underline">
                        JSON
                      </a>
                      <a href={api.exportUrl(ex.experiment_id, "csv")} target="_blank" rel="noreferrer" className="text-[#0D9488] hover:underline">
                        CSV
                      </a>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
