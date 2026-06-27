const API_BASE = "/api/v1";

interface ApiOptions extends RequestInit {
  token?: string;
}

async function request<T>(
  endpoint: string,
  options: ApiOptions = {},
): Promise<T> {
  const { token, ...fetchOptions } = options;

  const headers: Record<string, string> = {
    ...(fetchOptions.headers as Record<string, string>),
  };

  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  if (
    fetchOptions.body &&
    !(fetchOptions.body instanceof FormData) &&
    !headers["Content-Type"]
  ) {
    headers["Content-Type"] = "application/json";
  }

  const res = await fetch(`${API_BASE}${endpoint}`, {
    ...fetchOptions,
    headers,
  });

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(error.detail || `Request failed: ${res.status}`);
  }

  return res.json();
}

export function get<T>(endpoint: string, token?: string) {
  return request<T>(endpoint, { method: "GET", token });
}

export function post<T>(
  endpoint: string,
  body?: unknown,
  token?: string,
) {
  return request<T>(endpoint, {
    method: "POST",
    body: body instanceof FormData ? body : JSON.stringify(body),
    token,
  });
}

export function put<T>(
  endpoint: string,
  body?: unknown,
  token?: string,
) {
  return request<T>(endpoint, {
    method: "PUT",
    body: JSON.stringify(body),
    token,
  });
}

export function del<T>(endpoint: string, token?: string) {
  return request<T>(endpoint, { method: "DELETE", token });
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface ProfileResponse {
  candidate_id: number;
  name: string | null;
  email: string | null;
  summary: string | null;
  skills: string[];
  experience: ExperienceItem[];
  projects: ProjectItem[];
  education: EducationItem[];
  certifications: CertificationItem[];
}

export interface ExperienceItem {
  id?: number;
  title: string;
  company: string;
  start_date: string | null;
  end_date: string | null;
  description: string | null;
}

export interface ProjectItem {
  id?: number;
  name: string;
  description: string | null;
  technologies: string | null;
}

export interface EducationItem {
  id?: number;
  institution: string;
  degree: string | null;
  field: string | null;
  start_date: string | null;
  end_date: string | null;
}

export interface CertificationItem {
  id?: number;
  name: string;
  issuer: string | null;
  date: string | null;
}

export interface JobResponse {
  id: number;
  external_id: string;
  title: string;
  company: string;
  location: string | null;
  salary_min: number | null;
  salary_max: number | null;
  description: string | null;
  url: string | null;
  source: string;
}

export interface CandidateJobResponse extends JobResponse {
  match_score: number | null;
  reasoning: string | null;
  scores: RankingScoresResponse | null;
}

export interface RankingScoresResponse {
  skills_match: number;
  experience_match: number;
  project_relevance: number;
  location_preference: number;
  education_fit: number;
}

export interface SkillGapResponse {
  match_score: number;
  strengths: string[];
  missing_skills: string[];
  recommendations: string[];
  transferable_skills: string[];
}

export interface JobAnalysisResponse {
  job: CandidateJobResponse;
  skill_gap: SkillGapResponse;
}

export interface JobSearchResponse {
  jobs: JobResponse[];
  total: number;
  query_used: string;
}

export interface CandidateJobsResponse {
  jobs: CandidateJobResponse[];
  total: number;
}

export interface ReportResponse {
  id: number;
  title: string;
  format: string;
  content: string;
  report_data: ReportDataResponse | null;
  created_at: string;
}

export interface ReportDataResponse {
  top_matches: JobMatchSummaryResponse[];
  missing_skills: MissingSkillResponse[];
  emerging_trends: EmergingTrendResponse[];
  learning_path: LearningRecommendationResponse[];
  summary: string;
}

export interface JobMatchSummaryResponse {
  job_id: number;
  title: string;
  company: string;
  location: string | null;
  match_score: number;
  reasoning: string | null;
  url: string | null;
}

export interface MissingSkillResponse {
  skill: string;
  frequency: number;
  priority: string;
}

export interface EmergingTrendResponse {
  skill: string;
  count: number;
  description: string | null;
}

export interface LearningRecommendationResponse {
  skill: string;
  priority: number;
  reason: string;
  estimated_effort: string | null;
}

export interface ReportListResponse {
  reports: ReportResponse[];
  total: number;
}

export interface CVUploadResponse {
  candidate_id: number;
  name: string | null;
  summary: string;
  skills: string[];
  experience_count: number;
  projects_count: number;
  education_count: number;
  certifications_count: number;
}

export interface WorkflowResponse {
  candidate_id: number;
  search_query: string | null;
  jobs_found: number;
  ranked_jobs_count: number;
  skill_gaps_count: number;
  report: string;
  report_data: Record<string, unknown> | null;
  error: string | null;
}

export interface SkillResponse {
  id: number;
  skill_name: string;
}

export interface HealthResponse {
  status: string;
  version: string;
}
