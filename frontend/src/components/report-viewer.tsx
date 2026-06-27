"use client";

import ReactMarkdown from "react-markdown";
import type { ReportResponse } from "@/lib/api";

export default function ReportViewer({ report }: { report: ReportResponse }) {
  return (
    <div className="prose prose-sm max-w-none dark:prose-invert">
      <ReactMarkdown>{report.content}</ReactMarkdown>
    </div>
  );
}
