import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

export function AblationComparisonChart({ behavioral, ablation }) {
  const data = [
    {
      metric: "Accuracy (%)",
      "With Attention": Number((behavioral.accuracy * 100).toFixed(2)),
      "Without Attention": Number((ablation.accuracy * 100).toFixed(2)),
    },
    {
      metric: "ROC-AUC (×100)",
      "With Attention": Number((behavioral.roc_auc * 100).toFixed(2)),
      "Without Attention": Number((ablation.roc_auc * 100).toFixed(2)),
    },
  ];

  return (
    <div
      className="h-64 w-full min-w-0"
      role="img"
      aria-label="Comparison bar chart of behavioural model accuracy and ROC-AUC with and without temporal attention"
    >
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 10, right: 16, left: -8, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
          <XAxis
            dataKey="metric"
            tick={{ fontSize: 12, fill: "#475569" }}
            axisLine={{ stroke: "#CBD5E1" }}
            tickLine={false}
          />
          <YAxis
            domain={[0, 100]}
            tick={{ fontSize: 11, fill: "#64748B" }}
            axisLine={false}
            tickLine={false}
          />
          <Tooltip
            contentStyle={{
              fontSize: "12px",
              borderRadius: "6px",
              borderColor: "#E2E8F0",
            }}
          />
          <Legend wrapperStyle={{ fontSize: "12px" }} />
          <Bar dataKey="With Attention" fill="#0F766E" radius={[4, 4, 0, 0]} />
          <Bar dataKey="Without Attention" fill="#94A3B8" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
