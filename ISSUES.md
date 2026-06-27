# Bugs & Issues Found

## Critical

### 1. Register shows "Internal Server Error" on success

**Page:** `/register`
**Severity:** Critical

The registration API call succeeds (user is created, tokens are returned), but the frontend displays "Internal Server Error" in the error alert.

**Root cause:** The `handleSubmit` function in `app/(auth)/register/page.tsx` calls `post<TokenResponse>("/auth/register", ...)`. The backend returns `200` with `{ access_token, refresh_token, token_type }`. However, the error state is being set — likely because `setTokens` or the subsequent `router.push` triggers a re-render that causes an unhandled exception during zustand hydration or the `AuthProvider` state update. The user is actually registered and can login afterwards.

**Fix needed:** Investigate the error path in `handleSubmit`. The `catch` block catches the error from `post()`, but the error might be thrown by `setTokens()` or `router.push()` after a successful POST. Add error boundaries and log the actual error.

---

### 2. "Run AI Workflow" button does nothing after spinner

**Page:** `/jobs`
**Severity:** Critical

Clicking "Run AI Workflow" shows a spinner, the API call completes, but nothing happens visually — no redirect, no success message, no error display.

**Root cause:** In `app/(dashboard)/jobs/page.tsx:31-33`:

```ts
const handleRunWorkflow = () => {
  runWorkflow.mutate({});
};
```

The mutation fires but:
- The response is completely ignored (no `onSuccess` callback with navigation)
- There's no `onError` handler to show errors
- The `onSuccess` in `useRunWorkflow` only invalidates queries, but nothing on the `/jobs` page reacts to those invalidated queries
- The workflow takes 30-60+ seconds (multiple LLM calls), so even if it succeeds, the user has no idea

**Fix needed:**
- Add `onSuccess` to redirect to `/reports` or show the result inline
- Add `onError` to display the error message
- Show a persistent loading state with progress indication
- Consider polling or SSE for long-running workflows

---

### 3. Report generation fails with "No job matches found"

**Page:** `/reports`
**Severity:** High

Clicking "Generate Report" returns the error: `No job matches found. Search for jobs and get recommendations first.`

**Root cause:** The report generation endpoint (`POST /api/v1/reports/generate`) requires ranked jobs in the `job_matches` table. But there's no way in the UI to trigger ranking without running the full workflow. The search endpoint only stores raw jobs — it doesn't run the ranking agent.

**Fix needed:**
- Either auto-run ranking after search, or
- Show a clearer message guiding the user to run the AI Workflow first, or
- Add a "Rank jobs" step to the search flow

---

## Medium

### 4. AuthGuard redirect race with zustand hydration

**Page:** All protected routes
**Severity:** Medium

When tokens are set in localStorage and the user navigates to a protected route (e.g., `/dashboard`), the `AuthGuard` component's `useEffect` fires before zustand rehydrates from localStorage, causing a redirect to `/login`.

**Root cause:** In `components/layout/auth-guard.tsx`:

```ts
useEffect(() => {
  if (!isAuthenticated) {
    router.push("/login");
  }
}, [isAuthenticated, router]);
```

On initial render, `isAuthenticated` is `false` (default state) before zustand's `persist` middleware rehydrates from localStorage. The `useEffect` fires immediately and redirects.

**Fix needed:** Add a `isHydrated` state to the zustand store, or use `useAuthStore.persist.hasHydrated()` to delay the redirect check until hydration completes.

---

### 5. Login form button click timeout

**Page:** `/login`
**Severity:** Medium

Clicking the "Sign in" button via Playwright's `browser_click` times out after 5 seconds. The form only submits when pressing Enter.

**Root cause:** The `base-ui` Button component used by shadcn/ui may not propagate click events the same way as a native `<button>`. The `type="submit"` attribute is present, but the click handler might be intercepted by the base-ui wrapper. Pressing Enter works because it triggers the native form submission.

**Fix needed:** Verify that the form `onSubmit` handler is correctly attached and that base-ui's Button component passes through the `type="submit"` behavior.

---

### 6. Job search results have no match scores

**Page:** `/jobs`
**Severity:** Medium

After searching, job cards show no match score badge — they display `null` for `match_score`.

**Root cause:** The `handleSearch` callback in `jobs/page.tsx` maps raw `JobResponse` objects to `CandidateJobResponse` with explicit `null` values:

```ts
job={{ ...job, match_score: null, reasoning: null, scores: null }}
```

This is by design (search returns raw, unranked results), but it's confusing because the `JobCard` component expects match scores.

**Fix needed:** Either:
- Don't show the score badge at all when `match_score` is `null` (current behavior is correct — badge is hidden), OR
- Add a "Run ranking" action after search to score results

---

## Low

### 7. No error toast/notification system

**All pages**
**Severity:** Low

Errors are displayed inline in the page content (e.g., red text in a card). There's no toast notification system for transient errors like failed API calls.

**Fix needed:** Add a toast library (e.g., `sonner` or `react-hot-toast`) and wrap API error handling in a global error handler.

---

### 8. No loading skeleton states

**All pages**
**Severity:** Low

Pages show a centered spinner (`Loader2` icon) while loading. There are no skeleton placeholder layouts that match the final content shape.

**Fix needed:** Replace spinners with skeleton cards/rows that match the layout of the loaded content.

---

### 9. Workflow endpoint returns generic `unknown` type

**Page:** `/jobs`
**Severity:** Low

In `lib/hooks.ts:158`, the `useRunWorkflow` mutation types the response as `unknown`:

```ts
mutationFn: (data: {...}) => post<unknown>("/workflow/run", data, token),
```

The actual response is `WorkflowResponse` (defined in `lib/api.ts`). This means even if the result were used, TypeScript wouldn't provide type safety.

**Fix needed:** Change `post<unknown>` to `post<WorkflowResponse>`.

---

### 10. No mobile navigation menu

**Page:** All pages (mobile viewport)
**Severity:** Low

The navbar nav links are hidden on mobile (`hidden md:flex`). There's no hamburger menu or mobile drawer.

**Fix needed:** Add a mobile menu using the shadcn `Sheet` component (already installed).

---

### 11. Profile name shows email prefix instead of extracted name

**Page:** `/dashboard`
**Severity:** Low

The dashboard shows "Welcome back, test3" where "test3" is the email prefix, not the name extracted from the CV ("John Smith").

**Root cause:** The profile `name` field is `null` after CV upload because the test CV's name extraction returned `null` (the test PDF was minimal). The dashboard fallback uses the email prefix.

**Fix needed:** This is expected behavior when the CV doesn't contain a clear name. The profile editor allows setting the name manually.

---

## Summary

| Severity | Count | Key Issues |
|---|---|---|
| Critical | 3 | Register error display, workflow button dead end, report generation blocked |
| Medium | 3 | Auth race condition, login click timeout, no match scores after search |
| Low | 5 | No toasts, no skeletons, wrong type, no mobile nav, name fallback |

The most impactful fixes would be:
1. Making the "Run AI Workflow" button show results or redirect
2. Fixing the register error display
3. Adding the auth hydration check
