"use client";

import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from "recharts";
import type { SkillGapResponse } from "@/lib/api";

export default function SkillGapChart({ skillGap }: { skillGap: SkillGapResponse }) {
  const data = [
    ...skillGap.strengths.map((s) => ({ name: s, value: 100, type: "strength" as const })),
    ...skillGap.transferable_skills.map((s) => ({ name: s, value: 70, type: "transferable" as const })),
    ...skillGap.missing_skills.map((s) => ({ name: s, value: 30, type: "missing" as const })),
  ];

  const colors = {
    strength: "#22c55e",
    transferable: "#eab308",
    missing: "#ef4444",
  };

  if (data.length === 0) return null;

  return (
    <div className="space-y-4">
      <div className="flex gap-4 text-xs">
        <span className="flex items-center gap-1">
          <span className="inline-block h-2.5 w-2.5 rounded-full bg-green-500" />
          Strength
        </span>
        <span className="flex items-center gap-1">
          <span className="inline-block h-2.5 w-2.5 rounded-full bg-yellow-500" />
          Transferable
        </span>
        <span className="flex items-center gap-1">
          <span className="inline-block h-2.5 w-2.5 rounded-full bg-red-500" />
          Missing
        </span>
      </div>
      <div className="h-[200px]">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} layout="vertical" margin={{ left: 80, right: 20 }}>
            <XAxis type="number" domain={[0, 100]} hide />
            <YAxis
              type="category"
              dataKey="name"
              tick={{ fontSize: 12 }}
              width={80}
            />
            <Tooltip
              formatter={(value, _name, props) => {
                const payload = props?.payload as { type: string } | undefined;
                const label = payload?.type === "strength"
                  ? "Matched"
                  : payload?.type === "transferable"
                    ? "Transferable"
                    : "Missing";
                return [`${value}%`, label];
              }}
            />
            <Bar dataKey="value" radius={[0, 4, 4, 0]} barSize={16}>
              {data.map((entry, index) => (
                <Cell key={index} fill={colors[entry.type]} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
