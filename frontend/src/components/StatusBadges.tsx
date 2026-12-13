interface BadgeProps {
  label: string;
  value: string;
}

export function StatusBadge({ label, value }: BadgeProps) {
  let cls = "bg-[#F7F6F2] text-[#525B56] border-[#E2E4E0]";
  if (value === "CONVERGED" || value === "FEASIBLE" || value === "OPTIMAL" || value === "OK" || value === "STABLE") {
    cls = "bg-[#ECFDF5] text-[#059669] border-[#A7F3D0]";
  } else if (value === "LOCAL_OPTIMUM" || value === "DEFERRED_P1") {
    cls = "bg-[#FFFBEB] text-[#D97706] border-[#FDE68A]";
  } else if (value === "NON_CONVERGED" || value === "INFEASIBLE" || value === "UNSTABLE" || value === "ERROR") {
    cls = "bg-[#FEF2F2] text-[#DC2626] border-[#FECACA]";
  }

  return (
    <span className={`inline-flex items-center gap-1.5 px-2 py-0.5 text-xs font-medium border rounded ${cls}`}>
      <span className="text-[10px] uppercase tracking-wider opacity-75">{label}:</span>
      <span className="font-mono-num font-semibold">{value}</span>
    </span>
  );
}
