import { useEffect, useRef } from "react";
import Plotly from "plotly.js-basic-dist-min";

interface PlotlyChartProps {
  data: Plotly.Data[];
  layout?: Partial<Plotly.Layout>;
  height?: number;
}

export function PlotlyChart({ data, layout = {}, height = 300 }: PlotlyChartProps) {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const baseLayout: Partial<Plotly.Layout> = {
      paper_bgcolor: "#FFFFFF",
      plot_bgcolor: "#FFFFFF",
      font: { family: "Inter, sans-serif", size: 11, color: "#1E2421" },
      margin: { t: 28, r: 16, b: 40, l: 52 },
      height,
      xaxis: { gridcolor: "#E2E4E0", zerolinecolor: "#CBD5E1" },
      yaxis: { gridcolor: "#E2E4E0", zerolinecolor: "#CBD5E1" },
      legend: { orientation: "h", y: 1.12, x: 0 },
      ...layout,
    };
    Plotly.react(el, data, baseLayout, { responsive: true, displaylogo: false });
    return () => {
      Plotly.purge(el);
    };
  }, [data, layout, height]);

  return <div ref={ref} className="w-full" />;
}
