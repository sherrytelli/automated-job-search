"use client";

import { use } from "react";
import AuthGuard from "@/components/layout/auth-guard";
import { useReport } from "@/lib/hooks";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import LinkButton from "@/components/link-button";
import ReportViewer from "@/components/report-viewer";
import { formatDistanceToNow } from "date-fns";
import {
  ArrowLeft,
  TrendingUp,
  AlertTriangle,
  BookOpen,
} from "lucide-react";
import Link from "next/link";

function ReportDetailSkeleton() {
  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <div className="space-y-2">
            <Skeleton className="h-7 w-2/3" />
            <div className="flex gap-3">
              <Skeleton className="h-5 w-20" />
              <Skeleton className="h-4 w-24" />
            </div>
          </div>
        </CardHeader>
      </Card>
      <Card>
        <CardHeader>
          <Skeleton className="h-5 w-28" />
        </CardHeader>
        <CardContent className="space-y-3">
          {Array.from({ length: 3 }).map((_, i) => (
            <div key={i} className="flex items-center justify-between p-3 rounded-lg bg-muted/50">
              <div className="space-y-1 flex-1">
                <Skeleton className="h-4 w-1/2" />
                <Skeleton className="h-3 w-1/3" />
              </div>
              <Skeleton className="h-5 w-12" />
            </div>
          ))}
        </CardContent>
      </Card>
      <Card>
        <CardHeader>
          <Skeleton className="h-5 w-24" />
        </CardHeader>
        <CardContent className="space-y-2">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-4 w-full" />
          ))}
        </CardContent>
      </Card>
    </div>
  );
}

export default function ReportDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const reportId = parseInt(id, 10);
  const { data: report, isLoading, error } = useReport(reportId);

  return (
    <AuthGuard>
      <div className="mx-auto max-w-4xl px-4 py-8 sm:px-6 lg:px-8">
        <LinkButton variant="ghost" size="sm" href="/reports" className="mb-4">
          <ArrowLeft className="h-4 w-4 mr-1" />
          Back to reports
        </LinkButton>

        {isLoading ? (
          <ReportDetailSkeleton />
        ) : error ? (
          <Card className="py-8 text-center">
            <CardContent>
              <p className="text-sm text-destructive">{error.message}</p>
            </CardContent>
          </Card>
        ) : !report ? null : (
          <div className="space-y-6">
            <Card>
              <CardHeader>
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <CardTitle className="text-xl">{report.title}</CardTitle>
                    <div className="flex items-center gap-3 mt-1 text-sm text-muted-foreground">
                      <Badge variant="secondary">{report.format.toUpperCase()}</Badge>
                      <span>
                        {formatDistanceToNow(new Date(report.created_at), {
                          addSuffix: true,
                        })}
                      </span>
                    </div>
                  </div>
                </div>
              </CardHeader>
            </Card>

            {report.report_data && (
              <>
                {report.report_data.top_matches.length > 0 && (
                  <Card>
                    <CardHeader>
                      <CardTitle className="flex items-center gap-2 text-base">
                        <TrendingUp className="h-4 w-4" />
                        Top Matches
                      </CardTitle>
                    </CardHeader>
                    <CardContent>
                      <div className="space-y-3">
                        {report.report_data.top_matches.map((match) => (
                          <div
                            key={match.job_id}
                            className="flex items-start justify-between gap-4 p-3 rounded-lg bg-muted/50"
                          >
                            <div>
                              <Link
                                href={`/jobs/${match.job_id}`}
                                className="font-medium hover:underline text-sm"
                              >
                                {match.title}
                              </Link>
                              <div className="text-xs text-muted-foreground mt-0.5">
                                {match.company}
                                {match.location && <> &middot; {match.location}</>}
                              </div>
                            </div>
                            <Badge
                              variant={
                                match.match_score >= 80
                                  ? "default"
                                  : match.match_score >= 60
                                    ? "secondary"
                                    : "outline"
                              }
                              className="shrink-0"
                            >
                              {match.match_score}%
                            </Badge>
                          </div>
                        ))}
                      </div>
                    </CardContent>
                  </Card>
                )}

                {report.report_data.missing_skills.length > 0 && (
                  <Card>
                    <CardHeader>
                      <CardTitle className="flex items-center gap-2 text-base">
                        <AlertTriangle className="h-4 w-4" />
                        Missing Skills
                      </CardTitle>
                    </CardHeader>
                    <CardContent>
                      <div className="space-y-2">
                        {report.report_data.missing_skills.map((skill) => (
                          <div
                            key={skill.skill}
                            className="flex items-center justify-between"
                          >
                            <span className="text-sm">{skill.skill}</span>
                            <div className="flex items-center gap-2">
                              <span className="text-xs text-muted-foreground">
                                Found in {skill.frequency} jobs
                              </span>
                              <Badge
                                variant={
                                  skill.priority === "high"
                                    ? "destructive"
                                    : skill.priority === "medium"
                                      ? "secondary"
                                      : "outline"
                                }
                                className="text-xs"
                              >
                                {skill.priority}
                              </Badge>
                            </div>
                          </div>
                        ))}
                      </div>
                    </CardContent>
                  </Card>
                )}

                {report.report_data.learning_path.length > 0 && (
                  <Card>
                    <CardHeader>
                      <CardTitle className="flex items-center gap-2 text-base">
                        <BookOpen className="h-4 w-4" />
                        Learning Path
                      </CardTitle>
                    </CardHeader>
                    <CardContent>
                      <div className="space-y-3">
                        {report.report_data.learning_path.map((item) => (
                          <div
                            key={item.skill}
                            className="p-3 rounded-lg bg-muted/50"
                          >
                            <div className="flex items-center justify-between">
                              <span className="font-medium text-sm">
                                {item.skill}
                              </span>
                              <span className="text-xs text-muted-foreground">
                                Priority {item.priority}
                              </span>
                            </div>
                            <p className="text-xs text-muted-foreground mt-1">
                              {item.reason}
                            </p>
                            {item.estimated_effort && (
                              <p className="text-xs text-primary mt-1">
                                Est. effort: {item.estimated_effort}
                              </p>
                            )}
                          </div>
                        ))}
                      </div>
                    </CardContent>
                  </Card>
                )}

                {report.report_data.emerging_trends.length > 0 && (
                  <Card>
                    <CardHeader>
                      <CardTitle className="flex items-center gap-2 text-base">
                        <TrendingUp className="h-4 w-4" />
                        Emerging Trends
                      </CardTitle>
                    </CardHeader>
                    <CardContent>
                      <div className="space-y-2">
                        {report.report_data.emerging_trends.map((trend) => (
                          <div key={trend.skill} className="flex items-center justify-between">
                            <div>
                              <span className="text-sm font-medium">{trend.skill}</span>
                              {trend.description && (
                                <p className="text-xs text-muted-foreground">
                                  {trend.description}
                                </p>
                              )}
                            </div>
                            <Badge variant="secondary" className="shrink-0">
                              {trend.count}x
                            </Badge>
                          </div>
                        ))}
                      </div>
                    </CardContent>
                  </Card>
                )}
              </>
            )}

            <Card>
              <CardHeader>
                <CardTitle className="text-base">Full Report</CardTitle>
              </CardHeader>
              <CardContent>
                <ReportViewer report={report} />
              </CardContent>
            </Card>
          </div>
        )}
      </div>
    </AuthGuard>
  );
}
