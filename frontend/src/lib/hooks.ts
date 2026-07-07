"use client";

import {
  useQuery,
  useMutation,
  useQueryClient,
} from "@tanstack/react-query";
import { getToken } from "@/stores/auth";
import {
  get,
  post,
  put,
  type ProfileResponse,
  type CandidateJobsResponse,
  type JobAnalysisResponse,
  type ReportListResponse,
  type ReportResponse,
  type JobSearchResponse,
  type CVUploadResponse,
  type SkillResponse,
  type WorkflowResponse,
} from "./api";
import { showError, showSuccess } from "./toast";

export function useProfile() {
  const token = getToken();
  return useQuery({
    queryKey: ["profile"],
    queryFn: () => get<ProfileResponse>("/profile", token),
    enabled: !!token,
  });
}

export function useUpdateProfile() {
  const queryClient = useQueryClient();
  const token = getToken();
  return useMutation({
    mutationFn: (data: { name?: string; summary?: string }) =>
      put<ProfileResponse>("/profile", data, token),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["profile"] });
      showSuccess("Profile updated");
    },
    onError: (error: Error) => {
      showError(error.message);
    },
  });
}

export function useAddSkills() {
  const queryClient = useQueryClient();
  const token = getToken();
  return useMutation({
    mutationFn: (skills: string[]) =>
      post<SkillResponse[]>("/profile/skills", { skills }, token),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["profile"] });
      showSuccess("Skills added");
    },
    onError: (error: Error) => {
      showError(error.message);
    },
  });
}

export function useReplaceSkills() {
  const queryClient = useQueryClient();
  const token = getToken();
  return useMutation({
    mutationFn: (skills: string[]) =>
      put<SkillResponse[]>("/profile/skills", { skills }, token),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["profile"] });
      showSuccess("Skills updated");
    },
    onError: (error: Error) => {
      showError(error.message);
    },
  });
}

export function useUploadCV() {
  const queryClient = useQueryClient();
  const token = getToken();
  return useMutation({
    mutationFn: (file: File) => {
      const formData = new FormData();
      formData.append("file", file);
      return post<CVUploadResponse>("/cv/upload", formData, token);
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ["profile"] });
      showSuccess(
        data.name
          ? `CV uploaded — profile built for ${data.name}`
          : "CV uploaded — profile built",
      );
    },
    onError: (error: Error) => {
      showError(error.message);
    },
  });
}

export function useSearchJobs() {
  const token = getToken();
  return useMutation({
    mutationFn: (data: {
      query?: string;
      location?: string;
      num_pages?: number;
      date_posted?: string;
    }) => post<JobSearchResponse>("/jobs/search", data, token),
    onError: (error: Error) => {
      showError(error.message);
    },
  });
}

export function useRecommendations(limit = 20) {
  const token = getToken();
  return useQuery({
    queryKey: ["recommendations"],
    queryFn: () =>
      get<CandidateJobsResponse>(
        `/jobs/recommendations?limit=${limit}`,
        token,
      ),
    enabled: !!token,
  });
}

export function useJobAnalysis(jobId: number) {
  const token = getToken();
  return useQuery({
    queryKey: ["job-analysis", jobId],
    queryFn: () =>
      get<JobAnalysisResponse>(`/jobs/${jobId}/analysis`, token),
    enabled: !!token && !!jobId,
  });
}

export function useReports(limit = 50) {
  const token = getToken();
  return useQuery({
    queryKey: ["reports"],
    queryFn: () =>
      get<ReportListResponse>(`/reports?limit=${limit}`, token),
    enabled: !!token,
  });
}

export function useReport(reportId: number) {
  const token = getToken();
  return useQuery({
    queryKey: ["report", reportId],
    queryFn: () => get<ReportResponse>(`/reports/${reportId}`, token),
    enabled: !!token && !!reportId,
  });
}

export function useGenerateReport() {
  const queryClient = useQueryClient();
  const token = getToken();
  return useMutation({
    mutationFn: (data: { format?: string; title?: string }) =>
      post<ReportResponse>("/reports/generate", data, token),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["reports"] });
      showSuccess("Report generated");
    },
    onError: (error: Error) => {
      showError(error.message);
    },
  });
}

export interface WorkflowTaskStartResponse {
  task_id: string;
  message: string;
}

export interface WorkflowTaskStatusResponse {
  task_id: string;
  status: "pending" | "running" | "completed" | "failed";
  result: WorkflowResponse | null;
  error: string | null;
}

export function useRunWorkflow() {
  const queryClient = useQueryClient();
  const token = getToken();
  return useMutation({
    mutationFn: (data: {
      search_query?: string;
      search_location?: string;
      num_pages?: number;
      report_format?: string;
    }) => post<WorkflowTaskStartResponse>("/workflow/run", data, token),
    onError: (error: Error) => {
      showError(error.message);
    },
  });
}

export function useWorkflowStatus(taskId: string | null, enabled = false) {
  const token = getToken();
  return useQuery({
    queryKey: ["workflow-status", taskId],
    queryFn: () =>
      get<WorkflowTaskStatusResponse>(`/workflow/status/${taskId}`, token),
    enabled: !!token && !!taskId && enabled,
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      if (status === "completed" || status === "failed") return false;
      return 3000;
    },
  });
}
