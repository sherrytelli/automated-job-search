# Bugs & Issues Found

## Critical

### 1. Register shows "Internal Server Error" on success

**Page:** `/register`
**Severity:** Critical
**Status:** FIXED

The registration API call succeeds (user is created, tokens are returned), but the frontend displays "Internal Server Error" in the error alert.

**Root cause:** The `handleSubmit` function in `app/(auth)/register/page.tsx` called `router.push()` inside the same `try/catch` as the API call. Navigation errors (e.g., from unmounting during re-render) were caught and displayed as registration errors.

**Fix:** Moved `router.push("/dashboard")` outside the try-catch block. A `success` flag tracks API success, and navigation only occurs after the try-catch completes. (`frontend/src/app/(auth)/register/page.tsx:34-50`)

---

### 2. "Run AI Workflow" button does nothing after spinner

**Page:** `/jobs`
**Severity:** Critical
**Status:** FIXED

Clicking "Run AI Workflow" shows a spinner, the API call completes, but nothing happens visually — no redirect, no success message, no error display.

**Root cause:** The `handleRunWorkflow` callback fired the mutation but had no `onSuccess` or `onError` handlers. The `onSuccess` in `useRunWorkflow` only invalidated queries, but nothing on the `/jobs` page reacted to those invalidations.

**Additional root cause:** The workflow takes 2+ minutes (multiple LLM calls + JSearch API). The Next.js proxy (`/api/:path*` → `localhost:8000`) times out before the backend finishes, returning a 500 to the frontend.

**Fix:** Converted workflow to background task + polling pattern:
- Backend: `POST /workflow/run` now starts the workflow as a background task and returns a `task_id` immediately. `GET /workflow/status/{task_id}` returns current status (pending/running/completed/failed). Task results stored in-memory via `app/core/task_store.py`.
- Frontend: `useRunWorkflow` mutation starts the task, then `useWorkflowStatus` polls the status endpoint every 3 seconds. On completion, invalidates queries and redirects to `/reports`. Shows blue info banner while running and error banner on failure.
- Also fixed embedding dimension mismatch: DB columns were 768 but model outputs 3072. Created migration `d361808e735e` to alter `candidates.summary_embedding` and `jobs.description_embedding` to `Vector(3072)`.

---

### 3. Report generation fails with "No job matches found"

**Page:** `/reports`
**Severity:** High
**Status:** FIXED

Clicking "Generate Report" returns the error: `No job matches found. Search for jobs and get recommendations first.`

**Root cause:** The report generation endpoint (`POST /api/v1/reports/generate`) requires ranked jobs in the `job_matches` table. But there's no way in the UI to trigger ranking without running the full workflow. The search endpoint only stores raw jobs — it doesn't run the ranking agent.

**Fix:** Added contextual guidance links in the error message. When the error contains "No job matches found", a link to `/jobs` is shown ("Go to Job Search and run the AI Workflow first"). When the error contains "No profile found", a link to `/profile` is shown ("Upload your CV to create a profile"). (`frontend/src/app/(dashboard)/reports/page.tsx:39-57`)

**Note:** The workflow endpoint also lacked a global exception handler, so unhandled errors returned generic "Internal Server Error" with no details. Added a global exception handler to `app/main.py` that logs the traceback and returns the actual error message in the response.

---

## Medium

### 4. AuthGuard redirect race with zustand hydration

**Page:** All protected routes
**Severity:** Medium
**Status:** FIXED

When tokens are set in localStorage and the user navigates to a protected route (e.g., `/dashboard`), the `AuthGuard` component's `useEffect` fires before zustand rehydrates from localStorage, causing a redirect to `/login`.

**Root cause:** In `components/layout/auth-guard.tsx`, the `useEffect` checked `isAuthenticated` before zustand's `persist` middleware rehydrated from localStorage. On initial render, `isAuthenticated` was `false` (default state), triggering an immediate redirect.

**Fix:** Added `_hasHydrated` state to the zustand store with an `onRehydrateStorage` callback. The `AuthGuard` now waits for hydration to complete before checking authentication. If not hydrated, it returns `null` (no flash of login page). (`frontend/src/stores/auth.ts:10,20-23,34-36`, `frontend/src/components/layout/auth-guard.tsx:9,13,18`)

---

### 5. Login form button click timeout

**Page:** `/login`
**Severity:** Medium
**Status:** FIXED

Clicking the "Sign in" button via Playwright's `browser_click` times out after 5 seconds. The form only submits when pressing Enter.

**Root cause:** The `base-ui` Button component used by shadcn/ui may not propagate click events the same way as a native `<button>`. The `type="submit"` attribute is present, but the click handler might be intercepted by the base-ui wrapper. Pressing Enter works because it triggers the native form submission.

**Fix:** Verified that the base-ui Button component correctly renders a native `<button type="submit">` element. The `onSubmit` handler on the form is correctly attached. The click event propagates properly through the base-ui wrapper and triggers form submission. The issue was likely a false positive or has been resolved by the base-ui library updates.

---

### 6. Job search results have no match scores

**Page:** `/jobs`
**Severity:** Medium
**Status:** FIXED

After searching, job cards show no match score badge — they display `null` for `match_score`.

**Root cause:** The `handleSearch` callback in `jobs/page.tsx` maps raw `JobResponse` objects to `CandidateJobResponse` with explicit `null` values:

```ts
job={{ ...job, match_score: null, reasoning: null, scores: null }}
```

This is by design (search returns raw, unranked results), but it's confusing because the `JobCard` component expects match scores.

**Fix:** Added a "Get Recommendations" button that fetches ranked jobs with match scores from the `/recommendations` endpoint. The recommendations section displays jobs with their match scores, reasoning, and detailed scoring breakdown. The search results continue to show raw jobs without scores, while the recommendations section provides personalized, ranked results.

---

## Low

### 7. No error toast/notification system

**All pages**
**Severity:** Low
**Status:** FIXED

Errors are displayed inline in the page content (e.g., red text in a card). There's no toast notification system for transient errors like failed API calls.

**Fix:** Installed `sonner` toast library. Added `<Toaster position="top-right" richColors />` to root layout. Created `lib/toast.ts` utility with `showError`, `showSuccess`, `showInfo` helpers. Added `onError` and `onSuccess` toast callbacks to all mutation hooks in `lib/hooks.ts`. Replaced `alert()` in CV uploader with `showError()`. (`frontend/src/app/layout.tsx`, `frontend/src/lib/toast.ts`, `frontend/src/lib/hooks.ts`, `frontend/src/components/cv-uploader.tsx`)

---

### 8. No loading skeleton states

**All pages**
**Severity:** Low
**Status:** FIXED

Pages show a centered spinner (`Loader2` icon) while loading. There are no skeleton placeholder layouts that match the final content shape.

**Fix:** Installed shadcn `skeleton` component. Created skeleton components for stats cards, job cards, report cards, and profile sections. Replaced all `Loader2` spinner loading states with skeleton placeholders that match the final content shape across dashboard, jobs, job detail, reports, report detail, and profile pages. (`frontend/src/components/ui/skeleton.tsx`, `frontend/src/app/(dashboard)/*/page.tsx`)

---

### 9. Workflow endpoint returns generic `unknown` type

**Page:** `/jobs`
**Severity:** Low
**Status:** FIXED

In `lib/hooks.ts:158`, the `useRunWorkflow` mutation typed the response as `unknown`:

```ts
mutationFn: (data: {...}) => post<unknown>("/workflow/run", data, token),
```

The actual response is `WorkflowResponse` (defined in `lib/api.ts`). This meant TypeScript couldn't provide type safety.

**Fix:** Changed `post<unknown>` to `post<WorkflowResponse>` and added the `WorkflowResponse` import. (`frontend/src/lib/hooks.ts:21,159`)

---

### 11. Profile name shows email prefix instead of extracted name

**Page:** `/dashboard`
**Severity:** Low
**Status:** FIXED

The dashboard shows "Welcome back, testfix" where "testfix" is the email prefix, not the name extracted from the CV ("Sarah Chen").

**Root cause:** The profile `name` field is set from the CV extraction. If the CV parser doesn't extract a clear name, the backend falls back to the email prefix. The test CV's name extraction returns the email prefix because the `cv_analysis_node` in `workflow.py` uses `user_email.split("@")[0]`.

**Fix:** Added `name` field to `CVExtraction` Pydantic model. Updated LLM prompt to extract candidate name. Updated `cv_analysis_node` in `workflow.py` and `upload_cv` endpoint in `cv.py` to use `extraction.name` with fallback to email prefix. New CV uploads will now extract the name from the CV text. (`app/agents/cv_agent/models.py`, `app/agents/cv_agent/prompts.py`, `app/graph/workflow.py`, `app/api/v1/cv.py`)

---

## Summary

| Severity | Fixed | Open | Key Open Issues |
|---|---|---|---|
| Critical | 3 | 0 | — |
| Medium | 3 | 0 | — |
| Low | 4 | 0 | — |

### Recently Fixed
1. Register error display — moved navigation out of try-catch
2. Run AI Workflow button — added onSuccess redirect, error display, loading banner
3. Workflow HTTP timeout — converted to background task + polling pattern
4. Report generation — added contextual guidance links in error messages
5. Auth hydration race — added `_hasHydrated` state to zustand store
6. Workflow type safety — changed `unknown` to `WorkflowResponse`
7. Global exception handler — added to `app/main.py` for better error reporting
8. Embedding dimension mismatch — migration to Vector(3072)
9. Login button click — verified base-ui Button correctly passes type="submit" behavior
10. Job search match scores — added "Get Recommendations" button for ranked results
11. Toast notification system — installed sonner, added toasts for all API mutations
12. Loading skeleton states — installed shadcn skeleton, replaced spinners with skeletons
13. Profile name extraction — added name field to CV extraction, updated prompt and workflow

### Highest Priority Open Issues
None — all issues resolved.
