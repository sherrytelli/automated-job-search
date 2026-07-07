"use client";

import { use } from "react";
import AuthGuard from "@/components/layout/auth-guard";
import { useJobAnalysis } from "@/lib/hooks";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import LinkButton from "@/components/link-button";
import { Separator } from "@/components/ui/separator";
import SkillGapChart from "@/components/skill-gap-chart";
import {
  MapPin,
  Building2,
  DollarSign,
  ExternalLink,
  ArrowLeft,
  Lightbulb,
  BookOpen,
  LinkIcon,
} from "lucide-react";

function JobDetailSkeleton() {
  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <div className="flex items-start justify-between gap-4">
            <div className="space-y-2 flex-1">
              <Skeleton className="h-7 w-2/3" />
              <Skeleton className="h-4 w-1/3" />
              <div className="flex gap-3 mt-2">
                <Skeleton className="h-4 w-24" />
                <Skeleton className="h-4 w-20" />
                <Skeleton className="h-5 w-16" />
              </div>
            </div>
            <div className="text-right space-y-1">
              <Skeleton className="h-9 w-16 ml-auto" />
              <Skeleton className="h-3 w-12 ml-auto" />
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <Skeleton className="h-9 w-28" />
        </CardContent>
      </Card>
      <Card>
        <CardHeader>
          <Skeleton className="h-5 w-32" />
        </CardHeader>
        <CardContent className="space-y-2">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-4 w-full" />
          ))}
        </CardContent>
      </Card>
      <Card>
        <CardHeader>
          <Skeleton className="h-5 w-28" />
        </CardHeader>
        <CardContent className="space-y-4">
          {Array.from({ length: 3 }).map((_, i) => (
            <Skeleton key={i} className="h-20 w-full" />
          ))}
        </CardContent>
      </Card>
    </div>
  );
}

export default function JobDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const jobId = parseInt(id, 10);
  const { data, isLoading, error } = useJobAnalysis(jobId);

  return (
    <AuthGuard>
      <div className="mx-auto max-w-4xl px-4 py-8 sm:px-6 lg:px-8">
        <LinkButton variant="ghost" size="sm" href="/jobs" className="mb-4">
          <ArrowLeft className="h-4 w-4 mr-1" />
          Back to jobs
        </LinkButton>

        {isLoading ? (
          <JobDetailSkeleton />
        ) : error ? (
          <Card className="py-8 text-center">
            <CardContent>
              <p className="text-sm text-destructive">{error.message}</p>
            </CardContent>
          </Card>
        ) : !data ? null : (
          <div className="space-y-6">
            {/* Job Header */}
            <Card>
              <CardHeader>
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <CardTitle className="text-xl">{data.job.title}</CardTitle>
                    <div className="flex items-center gap-2 mt-2 text-muted-foreground">
                      <Building2 className="h-4 w-4" />
                      <span>{data.job.company}</span>
                    </div>
                    <div className="flex flex-wrap items-center gap-3 mt-2 text-sm text-muted-foreground">
                      {data.job.location && (
                        <span className="flex items-center gap-1">
                          <MapPin className="h-3.5 w-3.5" />
                          {data.job.location}
                        </span>
                      )}
                      {(data.job.salary_min || data.job.salary_max) && (
                        <span className="flex items-center gap-1">
                          <DollarSign className="h-3.5 w-3.5" />
                          {data.job.salary_min && data.job.salary_max
                            ? `$${(data.job.salary_min / 1000).toFixed(0)}k - $${(data.job.salary_max / 1000).toFixed(0)}k`
                            : data.job.salary_min
                              ? `From $${(data.job.salary_min / 1000).toFixed(0)}k`
                              : `Up to $${(data.job.salary_max! / 1000).toFixed(0)}k`}
                        </span>
                      )}
                      <Badge variant="secondary">{data.job.source}</Badge>
                    </div>
                  </div>
                  <div className="text-right shrink-0">
                    <div className="text-3xl font-bold text-primary">
                      {data.skill_gap.match_score}%
                    </div>
                    <div className="text-xs text-muted-foreground">Match</div>
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                {data.job.url && (
                  <Button>
                    <a href={data.job.url} target="_blank" rel="noopener noreferrer" className="flex items-center">
                      Apply Now <ExternalLink className="ml-2 h-4 w-4" />
                    </a>
                  </Button>
                )}
              </CardContent>
            </Card>

            {/* Job Description */}
            {data.job.description && (
              <Card>
                <CardHeader>
                  <CardTitle className="text-base">Job Description</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="prose prose-sm max-w-none dark:prose-invert whitespace-pre-wrap text-sm">
                    {data.job.description}
                  </div>
                </CardContent>
              </Card>
            )}

            {/* AI Reasoning */}
            {data.job.reasoning && (
              <Card>
                <CardHeader>
                  <CardTitle className="text-base">AI Analysis</CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-sm text-muted-foreground italic">
                    {data.job.reasoning}
                  </p>
                  {data.job.scores && (
                    <div className="grid grid-cols-5 gap-2 mt-4">
                      {[
                        { label: "Skills", value: data.job.scores.skills_match },
                        { label: "Experience", value: data.job.scores.experience_match },
                        { label: "Projects", value: data.job.scores.project_relevance },
                        { label: "Location", value: data.job.scores.location_preference },
                        { label: "Education", value: data.job.scores.education_fit },
                      ].map((item) => (
                        <div key={item.label} className="text-center">
                          <div className="text-lg font-semibold">
                            {Math.round(item.value)}%
                          </div>
                          <div className="text-xs text-muted-foreground">
                            {item.label}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>
            )}

            {/* Skill Gap */}
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Skill Gap Analysis</CardTitle>
              </CardHeader>
              <CardContent className="space-y-6">
                <SkillGapChart skillGap={data.skill_gap} />

                {data.skill_gap.strengths.length > 0 && (
                  <div>
                    <h4 className="flex items-center gap-1.5 font-medium text-sm mb-2">
                      <Lightbulb className="h-4 w-4 text-green-500" />
                      Strengths
                    </h4>
                    <div className="flex flex-wrap gap-1.5">
                      {data.skill_gap.strengths.map((s) => (
                        <Badge key={s} variant="secondary" className="bg-green-50 text-green-700 border-green-200">
                          {s}
                        </Badge>
                      ))}
                    </div>
                  </div>
                )}

                {data.skill_gap.transferable_skills.length > 0 && (
                  <div>
                    <h4 className="flex items-center gap-1.5 font-medium text-sm mb-2">
                      <LinkIcon className="h-4 w-4 text-yellow-500" />
                      Transferable Skills
                    </h4>
                    <div className="flex flex-wrap gap-1.5">
                      {data.skill_gap.transferable_skills.map((s) => (
                        <Badge key={s} variant="secondary" className="bg-yellow-50 text-yellow-700 border-yellow-200">
                          {s}
                        </Badge>
                      ))}
                    </div>
                  </div>
                )}

                {data.skill_gap.missing_skills.length > 0 && (
                  <div>
                    <h4 className="flex items-center gap-1.5 font-medium text-sm mb-2">
                      <BookOpen className="h-4 w-4 text-red-500" />
                      Missing Skills
                    </h4>
                    <div className="flex flex-wrap gap-1.5">
                      {data.skill_gap.missing_skills.map((s) => (
                        <Badge key={s} variant="secondary" className="bg-red-50 text-red-700 border-red-200">
                          {s}
                        </Badge>
                      ))}
                    </div>
                  </div>
                )}

                {data.skill_gap.recommendations.length > 0 && (
                  <div>
                    <Separator className="my-4" />
                    <h4 className="font-medium text-sm mb-2">Recommendations</h4>
                    <ul className="space-y-1.5 text-sm text-muted-foreground">
                      {data.skill_gap.recommendations.map((rec, i) => (
                        <li key={i} className="flex items-start gap-2">
                          <span className="text-primary mt-0.5">•</span>
                          {rec}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        )}
      </div>
    </AuthGuard>
  );
}
