"use client";

import { useCallback, useState } from "react";
import { useRouter } from "next/navigation";
import { useUploadCV } from "@/lib/hooks";
import { showError } from "@/lib/toast";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Upload, Loader2, CheckCircle2 } from "lucide-react";

interface UploadResult {
  candidate_id: number;
  name: string | null;
  skills: string[];
  experience_count: number;
  projects_count: number;
  education_count: number;
  certifications_count: number;
}

export default function CVUploader() {
  const router = useRouter();
  const uploadCV = useUploadCV();
  const [dragActive, setDragActive] = useState(false);
  const [result, setResult] = useState<UploadResult | null>(null);

  const handleFile = useCallback(
    (file: File) => {
      if (file.type !== "application/pdf") {
        showError("Please upload a PDF file");
        return;
      }
      uploadCV.mutate(file, {
        onSuccess: (data) => {
          setResult(data);
        },
      });
    },
    [uploadCV],
  );

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragActive(false);
      const file = e.dataTransfer.files[0];
      if (file) handleFile(file);
    },
    [handleFile],
  );

  const onDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragActive(true);
  }, []);

  const onDragLeave = useCallback(() => {
    setDragActive(false);
  }, []);

  const onFileChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (file) handleFile(file);
    },
    [handleFile],
  );

  if (result) {
    return (
      <Card>
        <CardContent className="p-6">
          <div className="flex items-start gap-4">
            <CheckCircle2 className="h-10 w-10 text-green-500 shrink-0" />
            <div className="flex-1">
              <h3 className="font-semibold text-lg">CV Uploaded Successfully</h3>
              {result.name && (
                <p className="text-sm text-muted-foreground mt-1">
                  Name detected: {result.name}
                </p>
              )}
              <div className="flex flex-wrap gap-2 mt-3">
                {result.skills.slice(0, 8).map((skill) => (
                  <span
                    key={skill}
                    className="inline-flex items-center rounded-md bg-primary/10 px-2 py-1 text-xs font-medium text-primary"
                  >
                    {skill}
                  </span>
                ))}
                {result.skills.length > 8 && (
                  <span className="text-xs text-muted-foreground">
                    +{result.skills.length - 8} more
                  </span>
                )}
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-4 text-sm">
                <div className="rounded-md bg-muted p-2 text-center">
                  <div className="font-semibold">{result.experience_count}</div>
                  <div className="text-muted-foreground">Experience</div>
                </div>
                <div className="rounded-md bg-muted p-2 text-center">
                  <div className="font-semibold">{result.projects_count}</div>
                  <div className="text-muted-foreground">Projects</div>
                </div>
                <div className="rounded-md bg-muted p-2 text-center">
                  <div className="font-semibold">{result.education_count}</div>
                  <div className="text-muted-foreground">Education</div>
                </div>
                <div className="rounded-md bg-muted p-2 text-center">
                  <div className="font-semibold">{result.certifications_count}</div>
                  <div className="text-muted-foreground">Certs</div>
                </div>
              </div>
              <div className="flex gap-2 mt-4">
                <Button size="sm" onClick={() => router.push("/profile")}>
                  View Profile
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => setResult(null)}
                >
                  Upload Another
                </Button>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <div
      onDrop={onDrop}
      onDragOver={onDragOver}
      onDragLeave={onDragLeave}
      className={`relative rounded-lg border-2 border-dashed p-8 text-center transition-colors ${
        dragActive
          ? "border-primary bg-primary/5"
          : "border-muted-foreground/25 hover:border-muted-foreground/50"
      }`}
    >
      <input
        type="file"
        accept=".pdf"
        onChange={onFileChange}
        className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
        disabled={uploadCV.isPending}
      />
      {uploadCV.isPending ? (
        <Loader2 className="h-10 w-10 mx-auto animate-spin text-muted-foreground" />
      ) : (
        <>
          <Upload className="h-10 w-10 mx-auto text-muted-foreground" />
          <p className="mt-3 text-sm font-medium">
            Drag & drop your CV here, or click to browse
          </p>
          <p className="mt-1 text-xs text-muted-foreground">
            PDF files only
          </p>
        </>
      )}
      {uploadCV.isError && (
        <p className="mt-2 text-sm text-destructive">
          {uploadCV.error.message}
        </p>
      )}
    </div>
  );
}
