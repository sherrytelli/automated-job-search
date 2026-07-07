"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import AuthGuard from "@/components/layout/auth-guard";
import { useQueryClient } from "@tanstack/react-query";
import {
  useSearchJobs,
  useRunWorkflow,
  useWorkflowStatus,
  useRecommendations,
} from "@/lib/hooks";
import { Card, CardContent } from "@/components/ui/card";
import SearchFilters from "@/components/search-filters";
import JobCard from "@/components/job-card";
import type { JobResponse } from "@/lib/api";
import { Loader2, Search, Play } from "lucide-react";
import { Button } from "@/components/ui/button";

export default function JobsPage() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const searchJobs = useSearchJobs();
  const runWorkflow = useRunWorkflow();
  const recommendations = useRecommendations();
  const [taskId, setTaskId] = useState<string | null>(null);
  const workflowStatus = useWorkflowStatus(taskId, !!taskId);
  const [results, setResults] = useState<{
    jobs: JobResponse[];
    total: number;
    query_used: string;
  } | null>(null);

  const handleSearch = (query: string, location: string) => {
    searchJobs.mutate(
      { query: query || undefined, location: location || undefined },
      {
        onSuccess: (data) => setResults(data),
      },
    );
  };

  const handleRunWorkflow = () => {
    runWorkflow.mutate({ search_location: "Karachi and Lahore, Pakistan" }, {
      onSuccess: (data) => {
        setTaskId(data.task_id);
      },
    });
  };

  useEffect(() => {
    if (workflowStatus.data?.status === "completed") {
      queryClient.invalidateQueries({ queryKey: ["recommendations"] });
      queryClient.invalidateQueries({ queryKey: ["reports"] });
      queryClient.invalidateQueries({ queryKey: ["profile"] });
      router.push("/reports");
    }
  }, [workflowStatus.data?.status, queryClient, router]);

  return (
    <AuthGuard>
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold">Job Search</h1>
            <p className="text-muted-foreground mt-1">
              Search for jobs or run the full AI workflow
            </p>
          </div>
          <div className="flex gap-2">
            <Button
              variant="outline"
              onClick={() => recommendations.refetch()}
              disabled={recommendations.isFetching}
            >
              {recommendations.isFetching ? (
                <Loader2 className="h-4 w-4 animate-spin mr-2" />
              ) : (
                <Search className="h-4 w-4 mr-2" />
              )}
              Get Recommendations
            </Button>
            <Button
              variant="outline"
              onClick={handleRunWorkflow}
              disabled={runWorkflow.isPending || workflowStatus.data?.status === "running" || workflowStatus.data?.status === "pending"}
            >
              {runWorkflow.isPending || workflowStatus.data?.status === "running" || workflowStatus.data?.status === "pending" ? (
                <Loader2 className="h-4 w-4 animate-spin mr-2" />
              ) : (
                <Play className="h-4 w-4 mr-2" />
              )}
              Run AI Workflow
            </Button>
          </div>
        </div>

        {runWorkflow.isError && (
          <div className="mb-4 rounded-md bg-destructive/10 p-3 text-sm text-destructive">
            {runWorkflow.error.message}
          </div>
        )}

        {workflowStatus.data?.status === "failed" && (
          <div className="mb-4 rounded-md bg-destructive/10 p-3 text-sm text-destructive">
            Workflow failed: {workflowStatus.data.error || "Unknown error"}
          </div>
        )}

        {(runWorkflow.isPending || workflowStatus.data?.status === "running" || workflowStatus.data?.status === "pending") && (
          <div className="mb-4 rounded-md bg-blue-50 dark:bg-blue-950 p-3 text-sm text-blue-700 dark:text-blue-300">
            Running AI workflow — searching jobs, ranking matches, generating report. This may take a minute...
          </div>
        )}

        <div className="mb-6">
          <SearchFilters onSearch={handleSearch} isLoading={searchJobs.isPending} />
        </div>

        {searchJobs.isPending && (
          <div className="flex items-center justify-center py-12">
            <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
          </div>
        )}

        {searchJobs.isError && (
          <Card className="py-8 text-center">
            <CardContent>
              <p className="text-sm text-destructive">
                {searchJobs.error.message}
              </p>
            </CardContent>
          </Card>
        )}

        {results && (
          <div className="space-y-4">
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <Search className="h-4 w-4" />
              Found {results.total} jobs for &ldquo;{results.query_used}&rdquo;
            </div>

            {results.jobs.length === 0 ? (
              <Card className="py-8 text-center">
                <CardContent>
                  <p className="text-muted-foreground">
                    No jobs found. Try a different search query.
                  </p>
                </CardContent>
              </Card>
            ) : (
              <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                {results.jobs.map((job) => (
                  <JobCard
                    key={job.id}
                    job={{ ...job, match_score: null, reasoning: null, scores: null }}
                  />
                ))}
              </div>
            )}
          </div>
        )}

        {!results && !searchJobs.isPending && (
          <Card className="py-12 text-center">
            <CardContent>
              <Search className="h-12 w-12 mx-auto text-muted-foreground" />
              <h3 className="mt-4 text-lg font-semibold">Search for jobs</h3>
              <p className="mt-2 text-sm text-muted-foreground max-w-md mx-auto">
                Enter a job title, keyword, or company to search across multiple job platforms.
              </p>
            </CardContent>
          </Card>
        )}

        {recommendations.data && recommendations.data.jobs.length > 0 && (
          <div className="mt-8">
            <div className="flex items-center gap-2 text-sm text-muted-foreground mb-4">
              <Search className="h-4 w-4" />
              Found {recommendations.data.total} ranked recommendations
            </div>
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {recommendations.data.jobs.map((job) => (
                <JobCard key={job.id} job={job} />
              ))}
            </div>
          </div>
        )}

        {recommendations.data && recommendations.data.jobs.length === 0 && (
          <Card className="mt-8 py-8 text-center">
            <CardContent>
              <p className="text-muted-foreground">
                No recommendations available. Upload your CV first, then run the AI Workflow to get personalized job recommendations.
              </p>
            </CardContent>
          </Card>
        )}
      </div>
    </AuthGuard>
  );
}
