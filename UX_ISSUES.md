# User Experience & Frontend Issues Audit

Checklist of identified issues from a user's perspective, ordered by impact.

---

## High-Impact UX Bugs

- [x] **1. Switching saved resumes shows the wrong PDF** — `frontend/src/pages/BuilderPage.tsx:139-152`
  - Clicking an older resume in **History** loads its `latex_code` and `jd_text`, but never clears or recompiles `pdfUrl`. The right pane keeps showing the previous resume's PDF, so **Download PDF** downloads the wrong file.

- [x] **2. Split-pane divider freezes over the PDF iframe** — `frontend/src/pages/BuilderPage.tsx:429-448`
  - Dragging the divider rightward moves the cursor over the PDF `<iframe>`, which swallows `mousemove`/`mouseup` events, causing resizing to stall or stay stuck dragging after mouse release.

- [x] **3. Silent dropzone failures & zero upload feedback** — `frontend/src/pages/BuilderPage.tsx:73-94`
  - Dropping an unsupported file (e.g., `.doc`, `.png`) or multiple files fails silently (`onDropRejected` is not handled).
  - No loading spinner while parsing a PDF/DOCX and no filename badge confirming which file was loaded.

- [x] **4. Corrupt `localStorage` white-screens the whole app** — `frontend/src/context/AuthContext.tsx:15-18`
  - `JSON.parse(localStorage.getItem("user"))` has no `try/catch`.

- [x] **5. Session expiry (`401`) silently wipes unsaved work** — `frontend/src/api/client.ts:100-106`
  - Hard redirects with `window.location.href = "/login"`, discarding unsaved edits without warning or displaying a `"Session expired"` message on the login page.

- [x] **6. Concurrent `Generate` + `Recompile` race** — `frontend/src/pages/BuilderPage.tsx:273-300`
  - Clicking **Recompile** doesn't disable **Generate** (and vice versa), allowing out-of-order responses to overwrite each other.

- [x] **7. Delete actions have no confirmation or undo** — `frontend/src/pages/BuilderPage.tsx:341-348`, `frontend/src/pages/ProfilePage.tsx:162-169`
  - One misclick on the trash icon permanently deletes a saved resume or an entire Experience/Project entry with all its bullets.

- [x] **8. Save errors are invisible on long Master Profiles** — `frontend/src/pages/ProfilePage.tsx:97-101`
  - **Save Master Profile** is at the bottom of a long form while the error banner renders at the top (off-screen).

---

## Onboarding & Master Profile Friction

- [x] **9. Allows saving an empty `Full Name` with a green success toast** — `frontend/src/pages/ProfilePage.tsx:108-133`
  - No required-field markers or inline validation; users only learn `Full Name` is required after going to `/builder` and clicking Generate.

- [ ] **10. First-time users must type everything manually** — `frontend/src/pages/ProfilePage.tsx` *(deferred — requires a new backend AI resume-to-JSON import endpoint)*
  - No option to upload an existing resume to pre-fill the Master Profile.

- [x] **11. Missing field labels once you start typing** — `frontend/src/pages/ProfilePage.tsx:172-243`
  - Education/Experience/Project/Certification inputs use only placeholders (no `<label>`).

- [x] **12. URL fields aren't validated** — `frontend/src/pages/ProfilePage.tsx:108-133`
  - Plain `type="text"` allows URLs like `linkedin.com/in/jane` without `https://`, breaking clickable LaTeX `\href` links.

- [x] **13. Blank lines in bullet textareas send empty bullets** — `frontend/src/pages/ProfilePage.tsx:316-327`
  - `value={exp.bullets.join("\n")}` + `split("\n")` leaves empty `""` entries in saved JSON.

- [x] **14. React `key={idx}` bugs on delete** — `frontend/src/pages/ProfilePage.tsx`
  - Deleting an earlier Education/Experience/Project entry shifts indices instead of using stable keys.

- [x] **15. Awkward onboarding CTA & missing top Save / empty states** — `frontend/src/pages/ProfilePage.tsx:73-88`
  - No `"Save & Go to Builder"` button at the bottom, no Save button near the top, and no empty-state hints for blank sections.

- [x] **16. Auth form polish missing** — `frontend/src/pages/LoginPage.tsx`, `frontend/src/pages/RegisterPage.tsx`
  - No password show/hide toggle, no `autoComplete` attributes, and no hint about the 72-byte password cap.

- [x] **17. Logged-in users still see marketing/auth CTAs on `/`** — `frontend/src/pages/LandingPage.tsx:25-38`, `frontend/src/components/Navbar.tsx`
  - Landing page shows `"Get Started"` / `"Login"` when already signed in, and the Navbar doesn't show who is logged in.

---

## Builder & Editor Experience

- [x] **18. Every download is named `tailored_resume.pdf` / `.tex`** — `frontend/src/pages/BuilderPage.tsx:166-181`
  - Should derive a clean filename from the resume title or user's name.

- [x] **19. No keyboard shortcuts or unsaved-changes guard** — `frontend/src/pages/BuilderPage.tsx`, `frontend/src/pages/ProfilePage.tsx`
  - `Cmd/Ctrl + S` opens the browser "Save Page" dialog instead of triggering **Recompile**.
  - Navigating away or closing the tab silently discards unsaved edits.

- [x] **20. Bad auto-titles & no rename / "New Resume" button** — `frontend/src/pages/BuilderPage.tsx:317-355`
  - Auto-title grabs the first line of the JD (often `"About the job"`). Users can't set/edit a custom title or detach from an active saved resume to start a new one.

- [x] **21. Non-dismissible error banner & no actionable links** — `frontend/src/pages/BuilderPage.tsx:357-362`
  - No `×` button to dismiss errors, and missing-profile errors don't link directly to `/profile`.

- [x] **22. Long generation has no progress feedback or cancel** — `frontend/src/pages/BuilderPage.tsx:300-310`
  - Tailoring + compiling + repairing + tightening can take 15–45+ seconds with only a generic spinner.

- [x] **23. No JD character counter / limit warning** — `frontend/src/pages/BuilderPage.tsx:288-296`
  - Backend enforces `10..50,000` chars for JD and `max_length` caps on profile fields, none of which are surfaced in the UI.

- [x] **24. No guidance when a resume stays 2+ pages** — `frontend/src/pages/BuilderPage.tsx:259-269`
  - Only shows an amber `2 Pages` pill with no explanation or suggestions.

- [x] **25. No "Copy LaTeX" or "Open PDF in new tab" fallback** — `frontend/src/pages/BuilderPage.tsx:440-448`
  - Helpful for Overleaf users and mobile/Safari browsers where inline blob PDF previews can be flaky.

---

## Mobile, Responsive & Accessibility

- [x] **26. Unusable split-screen on mobile/tablets & clipped toolbar** — `frontend/src/pages/BuilderPage.tsx:228-450`
  - No Editor / Preview tab toggle on narrow screens; toolbar overflows inside `overflow-hidden` and clips buttons.

- [x] **27. Accessibility gaps** — `frontend/src/pages/BuilderPage.tsx`, `frontend/src/pages/ProfilePage.tsx`
  - Icon-only trash buttons lack `aria-label`.
  - Missing `<label>` elements on Profile entry fields and inconsistent `focus-visible` rings.

---

## Product / Value Gaps

- [ ] **28. No JD Match / missing-keywords summary**
  - Without showing matched vs. missing keywords, the zero-hallucination guardrail can look like the AI "forgot" skills.

- [ ] **29. No account management**
  - Missing change-password, account deletion, and `"Forgot password?"` flows.
