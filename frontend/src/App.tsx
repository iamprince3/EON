import { lazy, Suspense, useState } from "react";
import { Activity, BookOpen, Cpu, GitBranch, LayoutDashboard, Scale, SunMedium } from "lucide-react";
import { EonWordmark } from "./components/EonWordmark";

const CommandCentre = lazy(() => import("./workspaces/CommandCentre"));
const GridStudio = lazy(() => import("./workspaces/GridStudio"));
const FrequencyLab = lazy(() => import("./workspaces/FrequencyLab"));
const DispatchStudio = lazy(() => import("./workspaces/DispatchStudio"));
const RenewableLab = lazy(() => import("./workspaces/RenewableLab"));
const DecisionLab = lazy(() => import("./workspaces/DecisionLab"));
const ResearchCentre = lazy(() => import("./workspaces/ResearchCentre"));

const WORKSPACES = [
  { id: "command", label: "Command Centre", icon: LayoutDashboard },
  { id: "grid", label: "Grid Studio", icon: GitBranch },
  { id: "freq", label: "Frequency Lab", icon: Activity },
  { id: "dispatch", label: "Dispatch Studio", icon: Cpu },
  { id: "renewable", label: "Renewable Lab", icon: SunMedium },
  { id: "decision", label: "Decision Lab", icon: Scale },
  { id: "research", label: "Research Centre", icon: BookOpen },
] as const;

export default function App() {
  const [activeTab, setActiveTab] = useState<string>("command");
  const activeWs = WORKSPACES.find((w) => w.id === activeTab) ?? WORKSPACES[0];

  return (
    <div className="min-h-screen flex flex-col md:flex-row bg-[#F7F6F2] text-[#1E2421]">
      {/* Persistent Left Navigation */}
      <aside className="w-full md:w-56 bg-white border-b md:border-b-0 md:border-r border-[#E2E4E0] flex flex-col shrink-0">
        <div className="p-4 border-b border-[#E2E4E0]">
          <EonWordmark />
          <div className="text-[10px] text-[#525B56] mt-1.5 tracking-wide">Engineering the Intelligence of Power</div>
        </div>
        <nav className="flex md:flex-col overflow-x-auto p-2 gap-1" aria-label="Workspaces">
          {WORKSPACES.map((ws) => {
            const Icon = ws.icon;
            const active = ws.id === activeTab;
            return (
              <button
                key={ws.id}
                onClick={() => setActiveTab(ws.id)}
                className={`flex items-center gap-2.5 px-3 py-2 rounded text-xs font-medium whitespace-nowrap transition-colors cursor-pointer ${
                  active
                    ? "bg-[#ECFDF5] text-[#059669] border border-[#A7F3D0]"
                    : "text-[#525B56] hover:bg-[#F7F6F2] hover:text-[#1E2421] border border-transparent"
                }`}
              >
                <Icon size={15} />
                <span>{ws.label}</span>
              </button>
            );
          })}
        </nav>
        <div className="mt-auto hidden md:block p-3 border-t border-[#E2E4E0] text-[10px] text-[#525B56]">
          <div>Offline Academic Simulator</div>
          <div className="font-mono-num">Localhost · No Live SCADA</div>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="bg-white border-b border-[#E2E4E0] px-5 py-3 flex items-center justify-between">
          <div>
            <h1 className="text-sm font-semibold text-[#1E2421]">{activeWs.label}</h1>
            <p className="text-[11px] text-[#525B56]">Energy Operation Network · V1.0 Academic Research Workstation</p>
          </div>
          <span className="text-[11px] font-mono-num px-2 py-0.5 bg-[#F7F6F2] border border-[#E2E4E0] rounded text-[#525B56]">
            OFFLINE ACADEMIC MODE
          </span>
        </header>

        <main className="flex-1 p-4 md:p-5 overflow-auto">
          <Suspense
            fallback={
              <div className="bg-white border border-[#E2E4E0] rounded p-6 text-xs text-[#525B56]">
                Loading {activeWs.label}…
              </div>
            }
          >
            {activeTab === "command" && <CommandCentre onNavigate={setActiveTab} />}
            {activeTab === "grid" && <GridStudio />}
            {activeTab === "freq" && <FrequencyLab />}
            {activeTab === "dispatch" && <DispatchStudio />}
            {activeTab === "renewable" && <RenewableLab />}
            {activeTab === "decision" && <DecisionLab />}
            {activeTab === "research" && <ResearchCentre />}
          </Suspense>
        </main>

        <footer className="bg-white border-t border-[#E2E4E0] px-5 py-2 text-[11px] text-[#525B56] flex justify-between">
          <span>EON — Developer: Prince Kumar · Offline Academic Research Simulator</span>
          <span className="font-mono-num">SciPy + NumPy + FastAPI + React</span>
        </footer>
      </div>
    </div>
  );
}
