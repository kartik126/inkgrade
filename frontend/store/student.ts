/**
 * Zustand store for the authenticated student in the student portal.
 * Independent from the teacher useAuthStore so a single browser can hold both.
 */
import { create } from "zustand";
import type { StudentInfo } from "@/lib/api";

interface StudentState {
  student: StudentInfo | null;
  isLoading: boolean;
  setStudent: (student: StudentInfo | null) => void;
  setLoading: (loading: boolean) => void;
  logout: () => void;
}

export const useStudentStore = create<StudentState>((set) => ({
  student: null,
  isLoading: true,
  setStudent: (student) => set({ student, isLoading: false }),
  setLoading: (isLoading) => set({ isLoading }),
  logout: () => set({ student: null, isLoading: false }),
}));
