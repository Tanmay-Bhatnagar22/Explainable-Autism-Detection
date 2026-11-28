import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Clock } from "lucide-react";
import { Badge } from "../ui/Badge";

export function TemporalAttentionChart({ weights }) {
  const data = (weights || []).map((weight, index) => ({
    frame: `F${index + 1}`,
    frameNumber: index + 1,
    weight,
    percentage: Number((weight * 100).toFixed(2)),
  }));

  return (
    <div className="space-y-3 rounded-lg border border-[#E2E8F0] bg-white p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Clock className="h-4 w-4 text-[#6366F1]" aria-hidden="true" />
          <h3 className="text-sm font-semibold text-[#0F172A]">
            Illustrative Temporal Attention (16 Frames)
          </h3>
        </div>
        <Badge variant="accent">Illustrative Only</Badge>
      </div>

      <p className="text-xs leading-relaxed text-[#64748B]">
        Fixed example weights indexed 1–16. Peaks do not correspond to specific
        timestamps, moments, or behaviours in the uploaded video.
      </p>

      <div
        className="h-56 w-full min-w-0"
        role="img"
        aria-label="Bar chart of 16 illustrative temporal attention weights summing to 100 percent"
      >
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
            <XAxis
              dataKey="frame"
              tick={{ fontSize: 11, fill: "#64748B" }}
              axisLine={{ stroke: "#CBD5E1" }}
              tickLine={false}
            />
            <YAxis
              tick={{ fontSize: 11, fill: "#64748B" }}
              axisLine={false}
              tickLine={false}
              unit="%"
            />
            <Tooltip
              formatter={(value) => [`${value}%`, "Illustrative weight"]}
              labelFormatter={(label) => `Frame index ${label.replace("F", "")}`}
              contentStyle={{
                fontSize: "12px",
                borderRadius: "6px",
                borderColor: "#E2E8F0",
              }}
            />
            <Bar dataKey="percentage" fill="#6366F1" radius={[3, 3, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <details className="text-xs text-[#64748B]">
        <summary className="cursor-pointer font-medium text-[#0F766E] hover:underline">
          View accessible text summary of 16 frame weights
        </summary>
        <div className="mt-2 grid grid-cols-4 gap-1.5 sm:grid-cols-8">
          {data.map((item) => (
            <div
              key={item.frameNumber}
              className="rounded border border-[#E2E8F0] bg-[#F8FAFC] px-2 py-1 text-center tabular-nums"
            >
              <span className="block text-[10px] text-[#64748B]">
                Frame {item.frameNumber}
              </span>
              <span className="font-medium text-[#0F172A]">
                {item.percentage.toFixed(1)}%
              </span>
            </div>
          ))}
        </div>
      </details>
    </div>
  );
}
