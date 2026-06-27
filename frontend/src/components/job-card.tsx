"use client";

import Link from "next/link";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { MapPin, Building2, DollarSign, ExternalLink } from "lucide-react";
import type { CandidateJobResponse } from "@/lib/api";

function formatSalary(min: number | null, max: number | null) {
  if (!min && !max) return null;
  const fmt = (n: number) =>
    n >= 1000 ? `$${(n / 1000).toFixed(0)}k` : `$${n}`;
  if (min && max) return `${fmt(min)} - ${fmt(max)}`;
  if (min) return `From ${fmt(min)}`;
  return `Up to ${fmt(max!)}`;
}

function ScoreBadge({ score }: { score: number | null }) {
  if (score === null) return null;
  const color =
    score >= 80
      ? "bg-green-100 text-green-800"
      : score >= 60
        ? "bg-yellow-100 text-yellow-800"
        : "bg-red-100 text-red-800";
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ${color}`}>
      {score}% match
    </span>
  );
}

export default function JobCard({ job }: { job: CandidateJobResponse }) {
  const salary = formatSalary(job.salary_min, job.salary_max);

  return (
    <Card className="hover:shadow-md transition-shadow">
      <CardHeader className="pb-2">
        <div className="flex items-start justify-between gap-2">
          <div className="flex-1 min-w-0">
            <Link
              href={`/jobs/${job.id}`}
              className="font-semibold hover:underline line-clamp-1"
            >
              {job.title}
            </Link>
            <div className="flex items-center gap-2 mt-1 text-sm text-muted-foreground">
              <Building2 className="h-3.5 w-3.5 shrink-0" />
              <span className="truncate">{job.company}</span>
            </div>
          </div>
          <ScoreBadge score={job.match_score} />
        </div>
      </CardHeader>
      <CardContent className="pb-4">
        <div className="flex flex-wrap items-center gap-3 text-sm text-muted-foreground">
          {job.location && (
            <span className="flex items-center gap-1">
              <MapPin className="h-3.5 w-3.5" />
              {job.location}
            </span>
          )}
          {salary && (
            <span className="flex items-center gap-1">
              <DollarSign className="h-3.5 w-3.5" />
              {salary}
            </span>
          )}
          <span className="text-xs bg-muted rounded px-1.5 py-0.5">
            {job.source}
          </span>
        </div>
        {job.description && (
          <p className="mt-2 text-sm text-muted-foreground line-clamp-2">
            {job.description}
          </p>
        )}
        {job.reasoning && (
          <p className="mt-2 text-sm text-primary/80 italic line-clamp-2">
            {job.reasoning}
          </p>
        )}
        <div className="mt-3 flex items-center gap-2">
          <Link
            href={`/jobs/${job.id}`}
            className="text-sm font-medium text-primary hover:underline"
          >
            View analysis
          </Link>
          {job.url && (
            <a
              href={job.url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
            >
              Apply <ExternalLink className="h-3 w-3" />
            </a>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
