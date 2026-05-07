/**
 * Typed API client — all server communication goes through here.
 * Never call fetch() or axios directly from components.
 */
import axios from "axios";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
  headers: {
    "Content-Type": "application/json",
  },
});

// Attach JWT from cookie header on every request if present
apiClient.interceptors.request.use((config) => {
  // Token is stored as an httpOnly cookie — browser sends it automatically.
  // No action needed here for cookie-based auth.
  return config;
});

// Tracks whether we've already kicked off the unauthorized-recovery flow.
// Prevents a redirect storm if many in-flight requests 401 at once.
let unauthorizedHandled = false;

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401 && typeof window !== "undefined") {
      const path = window.location.pathname;
      const isStudent = path.startsWith("/student");
      const loginPath = isStudent ? "/student/login" : "/login";
      const onLogin = path.startsWith(loginPath);
      if (!unauthorizedHandled && !onLogin) {
        unauthorizedHandled = true;
        // The cookie is httpOnly — only the server can clear it. Without this,
        // middleware sees the stale cookie and bounces /login back to /dashboard.
        try {
          await apiClient.post(
            isStudent ? "/api/auth/student-logout" : "/api/auth/logout",
          );
        } catch {
          // ignore — best effort
        }
        window.location.href = loginPath;
      }
    }
    return Promise.reject(error);
  }
);

// ─── Auth ────────────────────────────────────────────────────────────────────

export interface LoginDto {
  email: string;
  password: string;
}

export interface RegisterDto {
  email: string;
  password: string;
  full_name: string;
}

export interface AuthUser {
  id: string;
  email: string;
  full_name: string;
  role: "teacher" | "admin";
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: AuthUser;
}

export const authApi = {
  login: (data: LoginDto) =>
    apiClient.post<TokenResponse>("/api/auth/login", data),
  register: (data: RegisterDto) =>
    apiClient.post<AuthUser>("/api/auth/register", data),
  me: () => apiClient.get<AuthUser>("/api/auth/me"),
  logout: () => apiClient.post("/api/auth/logout"),
};

// ─── Assignments ─────────────────────────────────────────────────────────────

export type AssignmentStatus = "draft" | "active" | "closed";

export interface RubricCriterion {
  id: string;
  criterion_text: string;
  points: number;
  description: string | null;
}

export interface Question {
  id: string;
  assignment_id: string;
  question_number: number;
  question_text: string;
  max_score: number;
  order_index: number;
  criteria: RubricCriterion[];
}

export interface Assignment {
  id: string;
  teacher_id: string;
  title: string;
  subject: string;
  description: string | null;
  total_marks: number;
  status: AssignmentStatus;
  created_at: string;
  updated_at: string;
}

export interface AssignmentDetail extends Assignment {
  questions: Question[];
}

export interface AssignmentListResponse {
  items: Assignment[];
  total: number;
  page: number;
  page_size: number;
}

export interface CreateAssignmentDto {
  title: string;
  subject: string;
  description?: string;
  total_marks: number;
}

export interface CreateQuestionDto {
  question_number: number;
  question_text: string;
  max_score: number;
  order_index: number;
  criteria: { criterion_text: string; points: number; description?: string }[];
}

// ─── Students ─────────────────────────────────────────────────────────────────

export interface Student {
  id: string;
  teacher_id: string;
  name: string;
  roll_number: string;
  class_name: string;
  section: string;
  created_at: string;
}

export interface StudentListResponse {
  items: Student[];
  total: number;
  page: number;
  page_size: number;
}

export interface CreateStudentDto {
  name: string;
  roll_number: string;
  class_name: string;
  section: string;
}

export interface SubmissionPage {
  id: string;
  submission_id: string;
  page_number: number;
  original_image_path: string;
  processed_image_path: string | null;
  storage_key: string;
  created_at: string;
}

export type SubmissionStatus = "pending" | "processing" | "graded" | "review_needed";

export interface Submission {
  id: string;
  assignment_id: string;
  student_id: string;
  status: SubmissionStatus;
  total_score: number | null;
  submitted_at: string;
  graded_at: string | null;
  pages: SubmissionPage[];
}

export interface SubmissionListItem {
  id: string;
  student_id: string;
  student_name: string;
  student_roll_number: string;
  status: SubmissionStatus;
  total_score: number | null;
  page_count: number;
  submitted_at: string;
}

export interface PageUploadResponse {
  page_id: string;
  page_number: number;
  storage_key: string;
  message: string;
}

export const studentsApi = {
  list: (params?: { class_name?: string; section?: string; page?: number }) =>
    apiClient.get<StudentListResponse>("/api/students", { params }),
  create: (data: CreateStudentDto) =>
    apiClient.post<Student>("/api/students", data),
  update: (id: string, data: Partial<CreateStudentDto>) =>
    apiClient.put<Student>(`/api/students/${id}`, data),
  bulkImport: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return apiClient.post<{ created: number; errors: string[] }>("/api/students/bulk", fd, {
      headers: { "Content-Type": "multipart/form-data" },
    });
  },
  createSubmission: (assignmentId: string, studentId: string) =>
    apiClient.post<Submission>(`/api/assignments/${assignmentId}/submissions`, { student_id: studentId }),
  listSubmissions: (assignmentId: string) =>
    apiClient.get<SubmissionListItem[]>(`/api/assignments/${assignmentId}/submissions`),
  getSubmission: (submissionId: string) =>
    apiClient.get<Submission>(`/api/submissions/${submissionId}`),
  uploadPage: (submissionId: string, file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return apiClient.post<PageUploadResponse>(`/api/submissions/${submissionId}/pages`, fd, {
      headers: { "Content-Type": "multipart/form-data" },
    });
  },
};

// ─── Grading review (Phase 7) ────────────────────────────────────────────────

export interface CriterionBreakdown {
  criterion: string;
  points_awarded: number;
  points_possible: number;
  reason: string;
}

export interface RubricCriterionDetail {
  id: string;
  criterion_text: string;
  points: number;
  description: string | null;
}

export interface GradingResultDetail {
  id: string;
  submission_id: string;
  question_id: string;
  question_number: number;
  question_text: string;
  max_score: string;

  rubric_criteria: RubricCriterionDetail[];

  transcribed_text: string | null;
  htr_confidence: string | null;
  htr_engine_used: string | null;

  score: string;
  partial_credit_breakdown: CriterionBreakdown[];
  ai_feedback: string;
  ai_reasoning: string;
  confidence: string;
  flags: string[];
  ai_provider: string;

  is_overridden: boolean;
  override_score: string | null;
  override_reason: string | null;
  override_by: string | null;

  effective_score: string;
  created_at: string;
}

export interface StudentFeedbackDetail {
  strengths: string[];
  areas_for_improvement: string[];
  overall_comment: string;
  suggested_topics: string[];
}

export interface SubmissionGradingResponse {
  submission_id: string;
  assignment_id: string;
  assignment_title: string;
  student_id: string;
  student_name: string;
  student_roll_number: string;
  status: SubmissionStatus;
  total_score: string | null;
  total_marks: number;
  submitted_at: string;
  graded_at: string | null;
  finalized_at: string | null;
  page_image_paths: string[];
  results: GradingResultDetail[];
  student_feedback: StudentFeedbackDetail | null;
}

export interface OverrideDto {
  override_score: number;
  override_reason: string;
}

export interface OverrideResponse {
  grading_result_id: string;
  is_overridden: boolean;
  override_score: string | null;
  override_reason: string | null;
  submission_total_score: string;
}

export interface FinalizeResponse {
  submission_id: string;
  status: SubmissionStatus;
  finalized_at: string;
  finalized_by: string;
}

export interface ReviewQueueItem {
  submission_id: string;
  student_id: string;
  student_name: string;
  student_roll_number: string;
  status: SubmissionStatus;
  total_score: string | null;
  total_marks: number;
  min_confidence: string | null;
  flag_count: number;
  submitted_at: string;
  graded_at: string | null;
}

// ─── Analytics (Phase 8) ─────────────────────────────────────────────────────

export type ActivityKind = "submitted" | "graded" | "review_needed" | "finalized";

export interface ActivityItem {
  submission_id: string;
  student_name: string;
  assignment_id: string;
  assignment_title: string;
  kind: ActivityKind;
  total_score: string | null;
  total_marks: number;
  at: string;
}

export interface DashboardSummary {
  active_assignments: number;
  pending_review: number;
  graded_this_week: number;
  total_graded: number;
  avg_turnaround_minutes: number | null;
  recent_activity: ActivityItem[];
}

export interface ScoreStats {
  average: number;
  minimum: number;
  maximum: number;
  std_deviation: number;
  median: number;
  count: number;
}

export interface ScoreBin {
  label: string;
  lower_pct: number;
  upper_pct: number;
  count: number;
}

export interface QuestionStat {
  question_id: string;
  question_number: number;
  question_text: string;
  max_score: number;
  average_score: number;
  difficulty: number;
  submission_count: number;
}

export interface StudentBelowThreshold {
  student_id: string;
  student_name: string;
  student_roll_number: string;
  submission_id: string;
  total_score: string;
  total_marks: number;
}

export interface AssignmentAnalytics {
  assignment_id: string;
  assignment_title: string;
  total_marks: number;
  total_submissions: number;
  graded_count: number;
  score_stats: ScoreStats | null;
  score_distribution: ScoreBin[];
  question_stats: QuestionStat[];
  weakest_question_ids: string[];
  students_below_threshold: StudentBelowThreshold[];
  threshold_pct: number;
}

export interface StudentSubmissionPoint {
  assignment_id: string;
  assignment_title: string;
  subject: string;
  total_score: string | null;
  total_marks: number;
  score_pct: number | null;
  status: SubmissionStatus;
  graded_at: string | null;
  submitted_at: string;
}

export interface StudentProgress {
  student_id: string;
  student_name: string;
  student_roll_number: string;
  class_name: string;
  section: string;
  submissions: StudentSubmissionPoint[];
  average_score_pct: number | null;
  strengths: string[];
  areas_for_improvement: string[];
}

export const analyticsApi = {
  dashboardSummary: () =>
    apiClient.get<DashboardSummary>("/api/dashboard/summary"),
  assignmentAnalytics: (assignmentId: string, thresholdPct?: number) =>
    apiClient.get<AssignmentAnalytics>(`/api/assignments/${assignmentId}/analytics`, {
      params: thresholdPct != null ? { threshold_pct: thresholdPct } : undefined,
    }),
  studentProgress: (studentId: string) =>
    apiClient.get<StudentProgress>(`/api/students/${studentId}/progress`),
};

export const gradingApi = {
  getSubmission: (submissionId: string) =>
    apiClient.get<SubmissionGradingResponse>(`/api/submissions/${submissionId}/grading`),
  override: (resultId: string, data: OverrideDto) =>
    apiClient.post<OverrideResponse>(`/api/grading/${resultId}/override`, data),
  finalize: (submissionId: string) =>
    apiClient.post<FinalizeResponse>(`/api/submissions/${submissionId}/finalize`),
  reviewQueue: (assignmentId: string) =>
    apiClient.get<ReviewQueueItem[]>(`/api/assignments/${assignmentId}/review-queue`),
};

// ─── Student portal (Phase 9) ────────────────────────────────────────────────

export interface StudentInfo {
  id: string;
  name: string;
  roll_number: string;
  class_name: string;
  section: string;
}

export interface StudentLoginDto {
  roll_number: string;
  class_code: string;
}

export interface StudentTokenResponse {
  access_token: string;
  token_type: string;
  student: StudentInfo;
}

export interface ClassCode {
  id: string;
  class_name: string;
  section: string;
  code: string;
  created_at: string;
}

export interface StudentSubmissionListItem {
  submission_id: string;
  assignment_id: string;
  assignment_title: string;
  subject: string;
  status: SubmissionStatus;
  total_score: string | null;
  total_marks: number;
  submitted_at: string;
  graded_at: string | null;
}

export interface StudentCriterionBreakdown {
  criterion: string;
  points_awarded: number;
  points_possible: number;
  reason: string;
}

export interface StudentQuestionResult {
  grading_result_id: string;
  question_number: number;
  question_text: string;
  max_score: string;
  score: string;
  feedback: string;
  partial_credit: StudentCriterionBreakdown[];
  is_overridden: boolean;
  student_flag_open: boolean;
}

export interface StudentFeedbackBlock {
  strengths: string[];
  areas_for_improvement: string[];
  overall_comment: string;
  suggested_topics: string[];
}

export interface StudentSubmissionDetail {
  submission_id: string;
  assignment_id: string;
  assignment_title: string;
  subject: string;
  status: SubmissionStatus;
  total_score: string | null;
  total_marks: number;
  submitted_at: string;
  graded_at: string | null;
  finalized_at: string | null;
  questions: StudentQuestionResult[];
  feedback: StudentFeedbackBlock | null;
}

export interface StudentFlagRequest {
  grading_result_id?: string;
  reason: string;
}

export interface StudentFlagResponse {
  id: string;
  submission_id: string;
  grading_result_id: string | null;
  reason: string;
  status: string;
  created_at: string;
}

export const studentAuthApi = {
  login: (data: StudentLoginDto) =>
    apiClient.post<StudentTokenResponse>("/api/auth/student-login", data),
  me: () => apiClient.get<StudentInfo>("/api/student/me"),
  logout: () => apiClient.post("/api/auth/student-logout"),
};

export const studentPortalApi = {
  listSubmissions: () =>
    apiClient.get<StudentSubmissionListItem[]>("/api/student/submissions"),
  getSubmission: (submissionId: string) =>
    apiClient.get<StudentSubmissionDetail>(`/api/student/submissions/${submissionId}`),
  flagSubmission: (submissionId: string, data: StudentFlagRequest) =>
    apiClient.post<StudentFlagResponse>(
      `/api/student/submissions/${submissionId}/flag`,
      data,
    ),
};

export const classCodesApi = {
  list: () => apiClient.get<ClassCode[]>("/api/class-codes"),
  upsert: (class_name: string, section: string) =>
    apiClient.post<ClassCode>("/api/class-codes", { class_name, section }),
  regenerate: (class_name: string, section: string) =>
    apiClient.post<ClassCode>("/api/class-codes/regenerate", { class_name, section }),
};

export const assignmentsApi = {
  list: (page = 1, pageSize = 20) =>
    apiClient.get<AssignmentListResponse>("/api/assignments", { params: { page, page_size: pageSize } }),
  get: (id: string) =>
    apiClient.get<AssignmentDetail>(`/api/assignments/${id}`),
  create: (data: CreateAssignmentDto) =>
    apiClient.post<Assignment>("/api/assignments", data),
  update: (id: string, data: Partial<CreateAssignmentDto>) =>
    apiClient.put<Assignment>(`/api/assignments/${id}`, data),
  delete: (id: string) =>
    apiClient.delete(`/api/assignments/${id}`),
  publish: (id: string) =>
    apiClient.post<Assignment>(`/api/assignments/${id}/publish`),
  addQuestion: (assignmentId: string, data: CreateQuestionDto) =>
    apiClient.post<Question>(`/api/assignments/${assignmentId}/questions`, data),
  updateQuestion: (questionId: string, data: Partial<CreateQuestionDto>) =>
    apiClient.put<Question>(`/api/assignments/questions/${questionId}`, data),
  deleteQuestion: (questionId: string) =>
    apiClient.delete(`/api/assignments/questions/${questionId}`),
};
