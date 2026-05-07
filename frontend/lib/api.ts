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

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      window.location.href = "/login";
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
