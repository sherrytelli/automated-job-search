"use client";

import AuthGuard from "@/components/layout/auth-guard";
import { useReports, useGenerateReport } from "@/lib/hooks";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import Link from "next/link";
import { formatDistanceToNow } from "date-fns";
import { FileText, Plus } from "lucide-react";

function ReportCardSkeleton() {
  return (
    <Card>
      <CardContent className="p-4 space-y-2">
        <Skeleton className="h-5 w-3/4" />
        <div className="flex gap-3">
          <Skeleton className="h-4 w-16" />
          <Skeleton className="h-4 w-24" />
        </div>
        <Skeleton className="h-4 w-full" />
      </CardContent>
    </Card>
  );
}

export default function ReportsPage() {
  const { data, isLoading } = useReports();
  const generateReport = useGenerateReport();

  const handleGenerate = () => {
    generateReport.mutate({ format: "markdown", title: undefined });
  };

  return (
    <AuthGuard>
      <div className="mx-auto max-w-4xl px-4 py-8 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold">Reports</h1>
            <p className="text-muted-foreground mt-1">
              View and generate job market analysis reports
            </p>
          </div>
          <Button onClick={handleGenerate} disabled={generateReport.isPending}>
            {generateReport.isPending ? (
              <span className="h-4 w-4 animate-spin mr-2 rounded-full border-2 border-current border-t-transparent" />
            ) : (
              <Plus className="h-4 w-4 mr-2" />
            )}
            Generate Report
          </Button>
        </div>

        {generateReport.isError && (
          <div className="mb-4 rounded-md bg-destructive/10 p-3 text-sm text-destructive">
            {generateReport.error.message}
            {generateReport.error.message.includes("No job matches found") && (
              <div className="mt-2">
                <Link href="/jobs" className="font-medium text-primary hover:underline">
                  Go to Job Search and run the AI Workflow first
                </Link>
              </div>
            )}
            {generateReport.error.message.includes("No profile found") && (
              <div className="mt-2">
                <Link href="/profile" className="font-medium text-primary hover:underline">
                  Upload your CV to create a profile
                </Link>
              </div>
            )}
          </div>
        )}

        {isLoading ? (
          <div className="space-y-3">
            {Array.from({ length: 4 }).map((_, i) => (
              <ReportCardSkeleton key={i} />
            ))}
          </div>
        ) : !data?.reports.length ? (
          <Card className="py-12 text-center">
            <CardContent>
              <FileText className="h-12 w-12 mx-auto text-muted-foreground" />
              <h3 className="mt-4 text-lg font-semibold">No reports yet</h3>
              <p className="mt-2 text-sm text-muted-foreground max-w-md mx-auto">
                Generate your first report to get AI-powered insights about your job
                search, including skill gaps and learning recommendations.
              </p>
              <Button className="mt-4" onClick={handleGenerate} disabled={generateReport.isPending}>
                Generate First Report
              </Button>
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-3">
            {data.reports.map((report) => (
              <Card key={report.id} className="hover:shadow-md transition-shadow">
                <CardContent className="p-4">
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex-1 min-w-0">
                      <Link
                        href={`/reports/${report.id}`}
                        className="font-semibold hover:underline"
                      >
                        {report.title}
                      </Link>
                      <div className="flex items-center gap-3 mt-1 text-sm text-muted-foreground">
                        <span>{report.format.toUpperCase()}</span>
                        <span>
                          {formatDistanceToNow(new Date(report.created_at), {
                            addSuffix: true,
                          })}
                        </span>
                      </div>
                      {report.report_data?.summary && (
                        <p className="mt-2 text-sm text-muted-foreground line-clamp-2">
                          {report.report_data.summary}
                        </p>
                      )}
                    </div>
                    <Link
                      href={`/reports/${report.id}`}
                      className="text-sm font-medium text-primary hover:underline shrink-0"
                    >
                      View
                    </Link>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>
    </AuthGuard>
  );
}
