"use client";

import * as React from "react";
import {
  Bar,
  BarChart,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { formatShortDate } from "@/lib/utils";
import type { ScanRecord } from "@/types";

const RISK_COLORS: Record<string, string> = {
  "HIGH RISK": "#ef4444",
  SUSPICIOUS: "#f59e0b",
  "LOW RISK": "#10b981",
};

const CAT_COLORS = ["#22d3ee", "#14b8a6", "#8b5cf6", "#f59e0b", "#ef4444", "#6366f1"];

export function PersonalStatsCharts({ scans }: { scans: ScanRecord[] }) {
  const riskData = React.useMemo(() => {
    const counts: Record<string, number> = { "HIGH RISK": 0, SUSPICIOUS: 0, "LOW RISK": 0 };
    scans.forEach((s) => {
      counts[s.risk_level] = (counts[s.risk_level] || 0) + 1;
    });
    return Object.entries(counts)
      .filter(([, v]) => v > 0)
      .map(([name, value]) => ({ name, value }));
  }, [scans]);

  const categoryData = React.useMemo(() => {
    const counts: Record<string, number> = {};
    scans.forEach((s) => {
      const cat = s.scam_category || "None detected";
      counts[cat] = (counts[cat] || 0) + 1;
    });
    return Object.entries(counts)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 6)
      .map(([name, count]) => ({ name: name.length > 16 ? name.slice(0, 15) + "…" : name, count }));
  }, [scans]);

  const timelineData = React.useMemo(() => {
    const counts: Record<string, number> = {};
    [...scans].reverse().forEach((s) => {
      const key = formatShortDate(s.created_at);
      counts[key] = (counts[key] || 0) + 1;
    });
    return Object.entries(counts).map(([date, count]) => ({ date, count }));
  }, [scans]);

  if (!scans.length) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Personal Threat Overview</CardTitle>
          <CardDescription>
            Charts will appear automatically once you run your first message or link scan.
          </CardDescription>
        </CardHeader>
      </Card>
    );
  }

  return (
    <div className="grid lg:grid-cols-3 gap-5">
      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-base">Risk Distribution</CardTitle>
          <CardDescription className="text-xs">Personal scan statistics</CardDescription>
        </CardHeader>
        <CardContent className="h-56">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie data={riskData} dataKey="value" nameKey="name" innerRadius={48} outerRadius={78} paddingAngle={3}>
                {riskData.map((entry) => (
                  <Cell key={entry.name} fill={RISK_COLORS[entry.name] || "#22d3ee"} />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{ background: "#0e1730", border: "1px solid #1f2d52", borderRadius: 10, fontSize: 12 }}
              />
            </PieChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-base">Top Categories</CardTitle>
          <CardDescription className="text-xs">From your saved scans</CardDescription>
        </CardHeader>
        <CardContent className="h-56">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={categoryData} layout="vertical" margin={{ left: 10, right: 16 }}>
              <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11, fill: "#94a3b8" }} />
              <YAxis type="category" dataKey="name" width={105} tick={{ fontSize: 10, fill: "#94a3b8" }} />
              <Tooltip
                contentStyle={{ background: "#0e1730", border: "1px solid #1f2d52", borderRadius: 10, fontSize: 12 }}
              />
              <Bar dataKey="count" radius={[0, 6, 6, 0]}>
                {categoryData.map((_, i) => (
                  <Cell key={i} fill={CAT_COLORS[i % CAT_COLORS.length]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-base">Scans Over Time</CardTitle>
          <CardDescription className="text-xs">Personal activity timeline</CardDescription>
        </CardHeader>
        <CardContent className="h-56">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={timelineData}>
              <XAxis dataKey="date" tick={{ fontSize: 11, fill: "#94a3b8" }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#94a3b8" }} width={28} />
              <Tooltip
                contentStyle={{ background: "#0e1730", border: "1px solid #1f2d52", borderRadius: 10, fontSize: 12 }}
              />
              <Line type="monotone" dataKey="count" stroke="#22d3ee" strokeWidth={2.5} dot={{ r: 3.5 }} />
            </LineChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>
    </div>
  );
}
