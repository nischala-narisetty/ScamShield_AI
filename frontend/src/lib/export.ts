import type { ScanRecord } from "@/types";

function escapeCsvCell(value: unknown): string {
  const str = String(value ?? "").replace(/\r?\n/g, " ");
  // Prevent CSV formula injection
  const neutralized = /^[=+\-@\t\r]/.test(str) ? "'" + str : str;
  return `"${neutralized.replace(/"/g, '""')}"`;
}

export function exportScansToCsv(scans: ScanRecord[], filename = "scamshield-scan-history.csv") {
  const headers = [
    "Scan ID",
    "Date",
    "Type",
    "Language",
    "Classification",
    "Risk Level",
    "Risk Score",
    "Category",
    "Tactics",
    "Message / URL",
    "Explanation",
    "Model Version",
  ];

  const rows = scans.map((s) => [
    s.id,
    s.created_at,
    s.scan_type,
    s.detected_language,
    s.classification,
    s.risk_level,
    s.risk_score,
    s.scam_category,
    (s.detected_tactics || []).join("; "),
    s.raw_content_stored ? s.message_text || s.url || "" : "[Privacy mode: raw content not stored]",
    s.explanation,
    s.model_version,
  ]);

  const csv = [headers, ...rows].map((row) => row.map(escapeCsvCell).join(",")).join("\n");
  const blob = new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

export function printAnalysisReport(title: string, htmlSections: { heading: string; body: string }[]) {
  const escapeHtml = (str: string) =>
    str
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");

  const win = window.open("", "_blank", "width=820,height=920");
  if (!win) return false;

  const sectionsHtml = htmlSections
    .map(
      (s) =>
        `<section style="margin-bottom:18px;padding:14px;border:1px solid #cbd5e1;border-radius:10px;">
          <h3 style="margin:0 0 8px 0;font-size:14px;color:#0f172a;">${escapeHtml(s.heading)}</h3>
          <p style="margin:0;font-size:13px;line-height:1.55;color:#334155;white-space:pre-wrap;">${escapeHtml(s.body)}</p>
        </section>`
    )
    .join("");

  win.document.write(`<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <title>${escapeHtml(title)}</title>
</head>
<body style="font-family:system-ui,-apple-system,sans-serif;padding:32px;color:#0f172a;max-width:760px;margin:0 auto;">
  <div style="border-bottom:2px solid #0891b2;padding-bottom:12px;margin-bottom:20px;">
    <h1 style="margin:0;font-size:22px;color:#0891b2;">ScamShield AI — Safety Analysis Report</h1>
    <p style="margin:4px 0 0;font-size:12px;color:#64748b;">Generated ${escapeHtml(new Date().toLocaleString("en-IN"))}</p>
  </div>
  ${sectionsHtml}
  <p style="margin-top:24px;font-size:11px;color:#64748b;border-top:1px solid #e2e8f0;padding-top:10px;">
    Disclaimer: ScamShield AI is an assistance tool and cannot guarantee that any message or URL is completely safe.
    For active financial fraud in India, call 1930 or visit cybercrime.gov.in.
  </p>
  <script>window.onload = function(){ window.print(); }</script>
</body>
</html>`);
  win.document.close();
  return true;
}
