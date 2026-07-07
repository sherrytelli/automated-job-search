"use client";

import AuthGuard from "@/components/layout/auth-guard";
import { useProfile, useRecommendations } from "@/lib/hooks";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import LinkButton from "@/components/link-button";
import JobCard from "@/components/job-card";
import Link from "next/link";
import {
  Briefcase,
  GraduationCap,
  FolderGit2,
  Trophy,
  ArrowRight,
  Upload,
} from "lucide-react";

function StatsSkeleton() {
  return (
    <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
      {Array.from({ length: 4 }).map((_, i) => (
        <Card key={i}>
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <Skeleton className="h-10 w-10 rounded-lg" />
              <div className="space-y-1">
                <Skeleton className="h-7 w-12" />
                <Skeleton className="h-3 w-16" />
              </div>
            </div>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}

function JobCardSkeleton() {
  return (
    <Card>
      <CardContent className="p-4 space-y-3">
        <Skeleton className="h-5 w-3/4" />
        <Skeleton className="h-4 w-1/2" />
        <div className="flex gap-2">
          <Skeleton className="h-5 w-16" />
          <Skeleton className="h-5 w-20" />
        </div>
      </CardContent>
    </Card>
  );
}

function ProfileStats({ profile }: { profile: NonNullable<ReturnType<typeof useProfile>["data"]> }) {
  const stats = [
    { label: "Skills", value: profile.skills.length, icon: Trophy },
    { label: "Experience", value: profile.experience.length, icon: Briefcase },
    { label: "Projects", value: profile.projects.length, icon: FolderGit2 },
    { label: "Education", value: profile.education.length, icon: GraduationCap },
  ];

  return (
    <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
      {stats.map((stat) => {
        const Icon = stat.icon;
        return (
          <Card key={stat.label}>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-muted">
                  <Icon className="h-5 w-5 text-muted-foreground" />
                </div>
                <div>
                  <div className="text-2xl font-bold">{stat.value}</div>
                  <div className="text-xs text-muted-foreground">{stat.label}</div>
                </div>
              </div>
            </CardContent>
          </Card>
        );
      })}
    </div>
  );
}

export default function DashboardPage() {
  const { data: profile, isLoading: profileLoading } = useProfile();
  const { data: recommendations, isLoading: recsLoading } = useRecommendations(5);

  return (
    <AuthGuard>
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-2xl font-bold">Dashboard</h1>
            <p className="text-muted-foreground mt-1">
              Welcome back{profile?.name ? `, ${profile.name}` : ""}
            </p>
          </div>
        </div>

        {profileLoading ? (
          <div className="space-y-8">
            <StatsSkeleton />
            <Card>
              <CardHeader className="pb-2">
                <Skeleton className="h-5 w-20" />
              </CardHeader>
              <CardContent>
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-4 w-3/4 mt-2" />
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <Skeleton className="h-5 w-16" />
              </CardHeader>
              <CardContent>
                <div className="flex flex-wrap gap-2">
                  {Array.from({ length: 6 }).map((_, i) => (
                    <Skeleton key={i} className="h-6 w-20" />
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>
        ) : !profile ? (
          <Card className="py-12 text-center">
            <CardContent>
              <Upload className="h-12 w-12 mx-auto text-muted-foreground" />
              <h3 className="mt-4 text-lg font-semibold">No profile yet</h3>
              <p className="mt-2 text-sm text-muted-foreground max-w-md mx-auto">
                Upload your CV to get started. Our AI will extract your skills, experience,
                and education to build your profile.
              </p>
              <LinkButton className="mt-4" href="/profile">
                Upload CV <ArrowRight className="ml-2 h-4 w-4" />
              </LinkButton>
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-8">
            <ProfileStats profile={profile} />

            {profile.summary && (
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-base">Summary</CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-sm text-muted-foreground">{profile.summary}</p>
                </CardContent>
              </Card>
            )}

            {profile.skills.length > 0 && (
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-base">Skills</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="flex flex-wrap gap-2">
                    {profile.skills.map((skill) => (
                      <Badge key={skill} variant="secondary">
                        {skill}
                      </Badge>
                    ))}
                  </div>
                </CardContent>
              </Card>
            )}

            <div>
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-lg font-semibold">Top Recommendations</h2>
                <LinkButton variant="ghost" size="sm" href="/jobs">
                  View all <ArrowRight className="ml-1 h-4 w-4" />
                </LinkButton>
              </div>

              {recsLoading ? (
                <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                  {Array.from({ length: 3 }).map((_, i) => (
                    <JobCardSkeleton key={i} />
                  ))}
                </div>
              ) : !recommendations?.jobs.length ? (
                <Card className="py-8 text-center">
                  <CardContent>
                    <p className="text-sm text-muted-foreground">
                      No job recommendations yet.{" "}
                      <Link href="/jobs" className="text-primary hover:underline">
                        Search for jobs
                      </Link>{" "}
                      to get started.
                    </p>
                  </CardContent>
                </Card>
              ) : (
                <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                  {recommendations.jobs.map((job) => (
                    <JobCard key={job.id} job={job} />
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </AuthGuard>
  );
}
