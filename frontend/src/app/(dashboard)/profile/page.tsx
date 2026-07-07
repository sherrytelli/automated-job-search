"use client";

import { useState } from "react";
import AuthGuard from "@/components/layout/auth-guard";
import { useProfile, useUpdateProfile } from "@/lib/hooks";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Separator } from "@/components/ui/separator";
import SkillTagList from "@/components/skill-tag-list";
import CVUploader from "@/components/cv-uploader";
import {
  Briefcase,
  FolderGit2,
  GraduationCap,
  Award,
  Save,
} from "lucide-react";
import { Skeleton } from "@/components/ui/skeleton";

function ProfileSkeleton() {
  return (
    <div className="space-y-4">
      <div className="space-y-2">
        <Skeleton className="h-4 w-16" />
        <Skeleton className="h-10 w-full" />
      </div>
      <div className="space-y-2">
        <Skeleton className="h-4 w-20" />
        <Skeleton className="h-24 w-full" />
      </div>
      <Skeleton className="h-9 w-32" />
    </div>
  );
}

function DetailCardSkeleton() {
  return (
    <Card>
      <CardHeader>
        <Skeleton className="h-5 w-28" />
      </CardHeader>
      <CardContent className="space-y-4">
        {Array.from({ length: 2 }).map((_, i) => (
          <div key={i} className="space-y-1">
            <Skeleton className="h-4 w-1/2" />
            <Skeleton className="h-3 w-1/3" />
            <Skeleton className="h-3 w-full" />
          </div>
        ))}
      </CardContent>
    </Card>
  );
}

export default function ProfilePage() {
  const { data: profile, isLoading } = useProfile();
  const updateProfile = useUpdateProfile();
  const [name, setName] = useState("");
  const [summary, setSummary] = useState("");
  const [initialized, setInitialized] = useState(false);

  if (profile && !initialized) {
    setName(profile.name ?? "");
    setSummary(profile.summary ?? "");
    setInitialized(true);
  }

  const handleSave = () => {
    updateProfile.mutate({ name, summary });
  };

  return (
    <AuthGuard>
      <div className="mx-auto max-w-4xl px-4 py-8 sm:px-6 lg:px-8">
        <h1 className="text-2xl font-bold mb-6">Profile</h1>

        <Tabs defaultValue="upload">
          <TabsList>
            <TabsTrigger value="upload">Upload CV</TabsTrigger>
            <TabsTrigger value="edit">Edit Profile</TabsTrigger>
            <TabsTrigger value="skills">Skills</TabsTrigger>
          </TabsList>

          <TabsContent value="upload" className="mt-6">
            <Card>
              <CardHeader>
                <CardTitle>Upload Your CV</CardTitle>
                <CardDescription>
                  Drag and drop your PDF CV to automatically extract your profile information.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <CVUploader />
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="edit" className="mt-6">
            <Card>
              <CardHeader>
                <CardTitle>Edit Profile</CardTitle>
                <CardDescription>
                  Update your name and summary.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                {isLoading ? (
                  <ProfileSkeleton />
                ) : !profile ? (
                  <p className="text-sm text-muted-foreground text-center py-8">
                    Upload a CV first to populate your profile.
                  </p>
                ) : (
                  <>
                    <div className="space-y-2">
                      <Label htmlFor="name">Name</Label>
                      <Input
                        id="name"
                        value={name}
                        onChange={(e) => setName(e.target.value)}
                        placeholder="Your name"
                      />
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="summary">Summary</Label>
                      <Textarea
                        id="summary"
                        value={summary}
                        onChange={(e) => setSummary(e.target.value)}
                        placeholder="Professional summary"
                        rows={4}
                      />
                    </div>
                    <Button onClick={handleSave} disabled={updateProfile.isPending}>
                      {updateProfile.isPending ? (
                        <span className="h-4 w-4 animate-spin mr-2 rounded-full border-2 border-current border-t-transparent" />
                      ) : (
                        <Save className="h-4 w-4 mr-2" />
                      )}
                      Save Changes
                    </Button>
                  </>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="skills" className="mt-6">
            <Card>
              <CardHeader>
                <CardTitle>Skills</CardTitle>
                <CardDescription>
                  Manage your skills. Add or remove skills to improve job matching.
                </CardDescription>
              </CardHeader>
              <CardContent>
                {isLoading ? (
                  <ProfileSkeleton />
                ) : !profile ? (
                  <p className="text-sm text-muted-foreground text-center py-8">
                    Upload a CV first to populate your skills.
                  </p>
                ) : (
                  <SkillTagList skills={profile.skills} editable />
                )}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>

        {profile && (
          <div className="mt-8 space-y-6">
            {profile.experience.length > 0 && (
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <Briefcase className="h-4 w-4" />
                    Experience
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  {profile.experience.map((exp, i) => (
                    <div key={exp.id ?? i}>
                      {i > 0 && <Separator className="mb-4" />}
                      <div className="font-medium">{exp.title}</div>
                      <div className="text-sm text-muted-foreground">
                        {exp.company}
                        {exp.start_date && (
                          <> &middot; {exp.start_date} - {exp.end_date ?? "Present"}</>
                        )}
                      </div>
                      {exp.description && (
                        <p className="mt-1 text-sm">{exp.description}</p>
                      )}
                    </div>
                  ))}
                </CardContent>
              </Card>
            )}

            {profile.projects.length > 0 && (
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <FolderGit2 className="h-4 w-4" />
                    Projects
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  {profile.projects.map((proj, i) => (
                    <div key={proj.id ?? i}>
                      {i > 0 && <Separator className="mb-4" />}
                      <div className="font-medium">{proj.name}</div>
                      {proj.description && (
                        <p className="mt-1 text-sm text-muted-foreground">
                          {proj.description}
                        </p>
                      )}
                      {proj.technologies && (
                        <p className="mt-1 text-xs text-muted-foreground">
                          Tech: {proj.technologies}
                        </p>
                      )}
                    </div>
                  ))}
                </CardContent>
              </Card>
            )}

            {profile.education.length > 0 && (
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <GraduationCap className="h-4 w-4" />
                    Education
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  {profile.education.map((edu, i) => (
                    <div key={edu.id ?? i}>
                      {i > 0 && <Separator className="mb-4" />}
                      <div className="font-medium">
                        {edu.degree && `${edu.degree} `}
                        {edu.field && `in ${edu.field}`}
                      </div>
                      <div className="text-sm text-muted-foreground">
                        {edu.institution}
                        {edu.start_date && (
                          <> &middot; {edu.start_date} - {edu.end_date ?? "Present"}</>
                        )}
                      </div>
                    </div>
                  ))}
                </CardContent>
              </Card>
            )}

            {profile.certifications.length > 0 && (
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <Award className="h-4 w-4" />
                    Certifications
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  {profile.certifications.map((cert, i) => (
                    <div key={cert.id ?? i}>
                      {i > 0 && <Separator className="mb-4" />}
                      <div className="font-medium">{cert.name}</div>
                      <div className="text-sm text-muted-foreground">
                        {cert.issuer}
                        {cert.date && <> &middot; {cert.date}</>}
                      </div>
                    </div>
                  ))}
                </CardContent>
              </Card>
            )}
          </div>
        )}
      </div>
    </AuthGuard>
  );
}
