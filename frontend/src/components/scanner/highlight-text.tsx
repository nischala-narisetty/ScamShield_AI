"use client";

import * as React from "react";
import type { IndicatorEvidence } from "@/types";

export function HighlightedMessage({
  text,
  indicators,
}: {
  text: string;
  indicators: IndicatorEvidence[];
}) {
  if (!indicators?.length) {
    return (
      <p className="text-sm leading-relaxed whitespace-pre-wrap font-telugu text-foreground/90">
        {text}
      </p>
    );
  }

  // Find non-overlapping highlight spans from actual detected evidence phrases
  const lower = text.toLowerCase();
  const spans: { start: number; end: number; indicator: IndicatorEvidence }[] = [];

  for (const ind of indicators) {
    const needle = ind.phrase.trim().toLowerCase();
    if (!needle) continue;
    const idx = lower.indexOf(needle);
    if (idx === -1) continue;
    const end = idx + needle.length;
    const overlaps = spans.some((s) => !(end <= s.start || idx >= s.end));
    if (!overlaps) {
      spans.push({ start: idx, end, indicator: ind });
    }
  }

  spans.sort((a, b) => a.start - b.start);

  if (!spans.length) {
    return (
      <p className="text-sm leading-relaxed whitespace-pre-wrap font-telugu text-foreground/90">
        {text}
      </p>
    );
  }

  const parts: React.ReactNode[] = [];
  let cursor = 0;
  for (let i = 0; i < spans.length; i++) {
    const sp = spans[i];
    if (sp.start > cursor) {
      parts.push(<span key={`t-${i}`}>{text.slice(cursor, sp.start)}</span>);
    }
    const cls =
      sp.indicator.severity === "high"
        ? "bg-red-500/20 text-red-700 dark:text-red-300 border-b-2 border-red-500"
        : sp.indicator.severity === "medium"
        ? "bg-amber-500/20 text-amber-800 dark:text-amber-300 border-b-2 border-amber-500"
        : "bg-cyan-500/15 text-cyan-800 dark:text-cyan-300 border-b-2 border-cyan-500";
    parts.push(
      <mark
        key={`h-${i}`}
        title={`${sp.indicator.tactic}: ${sp.indicator.reason}`}
        className={`rounded px-1 py-0.5 font-medium ${cls}`}
      >
        {text.slice(sp.start, sp.end)}
      </mark>
    );
    cursor = sp.end;
  }
  if (cursor < text.length) {
    parts.push(<span key="tail">{text.slice(cursor)}</span>);
  }

  return (
    <p className="text-sm leading-7 whitespace-pre-wrap font-telugu text-foreground/95">
      {parts}
    </p>
  );
}
