# Frontend Rules

## Component Architecture
- `app/` — Next.js pages and layouts only. No business logic.
- `components/ui/` — shadcn/ui base components. Do not modify these directly.
- `components/dashboard/` — Dashboard-specific composed components
- `components/assignments/` — Assignment and rubric builder components
- `components/grading/` — Review UI, grade cards, override forms
- `hooks/` — Custom React hooks (data fetching, UI state)
- `store/` — Zustand stores (auth, notifications)
- `lib/api.ts` — ALL API calls live here. Never call fetch() directly in a component.

## State Management Rules
- Server data (assignments, submissions, grades) → React Query only
- Client UI state (modals, form state, selected items) → Zustand or useState
- Auth state → Zustand store (`store/auth.ts`), hydrated from httpOnly cookie on load
- Never store sensitive data in localStorage

## API Client Pattern
```typescript
// lib/api.ts pattern — always follow this
export const assignmentsApi = {
  list: () => apiClient.get<Assignment[]>('/assignments'),
  create: (data: CreateAssignmentDto) => apiClient.post<Assignment>('/assignments', data),
  getById: (id: string) => apiClient.get<AssignmentDetail>(`/assignments/${id}`),
}

// In component — always use React Query
const { data, isLoading, error } = useQuery({
  queryKey: ['assignments'],
  queryFn: assignmentsApi.list,
})
```

## UI / UX Rules
- Every async action needs: loading state, error state, success state
- Empty states must have a clear CTA (not just "No data found")
- Destructive actions (delete, finalize) require a confirmation dialog
- AI-generated content must be visually distinguished (subtle badge or border color)
- Teacher overrides must be visually distinct from AI grades (different color)
- Mobile-first: every page must be usable at 375px width

## Forms
- All forms use React Hook Form + Zod schema validation
- Show inline validation errors (not just on submit)
- Disable submit button while request is in-flight
- Never use HTML `<form>` — use React Hook Form's form element pattern

## Real-time Updates (SSE)
- Grading progress updates come via SSE from `/api/events/submissions/{id}`
- SSE connection lives in `hooks/useGradingProgress.ts`
- Update React Query cache on SSE event (do not re-fetch)
- Close SSE connection when component unmounts

## File Upload
- Use `react-dropzone` for drag-and-drop upload
- Show per-file upload progress (multipart tracking)
- Validate file type (JPEG, PNG, PDF) and size (max 20MB) CLIENT-SIDE before uploading
- Show thumbnail preview of uploaded image
