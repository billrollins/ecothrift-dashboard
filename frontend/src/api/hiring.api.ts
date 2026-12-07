import api from './client';

export type Stage =
  | 'new'
  | 'reviewed'
  | 'contacted'
  | 'interview_scheduled'
  | 'interviewed'
  | 'offer'
  | 'hired'
  | 'not_now';

export type QuestionType = 'yes_no' | 'text' | 'long_text' | 'number' | 'choice' | 'multi' | 'date' | 'time';

export interface Question {
  key: string;
  label: string;
  type: QuestionType;
  required: boolean;
  options?: string[];
  must_be?: 'yes' | 'no';
  flag_label?: string;
  help?: string;
  after_roles?: boolean;
}

export interface Job {
  id: number;
  slug: string;
  title: string;
  tagline: string;
  summary: string;
  duties: string[];
  success: string[];
  looking_for: string[];
  nice_to_have: string[];
  physical: string[];
  works_with: string;
  schedule: string;
  hours: string;
  employment_type: 'full_time' | 'part_time' | 'full_or_part';
  pay_min: string | null;
  pay_max: string | null;
  pay_text: string;
  questions: Question[];
  interview_questions: Question[];
  /** This role's own versions of emails (template key → subject/body); others use the universal one. */
  emails: Record<string, { subject: string; body: string }>;
  department: number | null;
  status: 'draft' | 'open' | 'paused' | 'closed';
  /** Owns hiring for this role; gets the new-application alert. */
  hiring_manager: number | null;
  /** Who sits in this role's interviews. */
  interviewers: number[];
  hiring_manager_person: Person | null;
  interviewer_people: Person[];
  sort_order: number;
  application_count: number;
  updated_at: string;
}

export interface JobChip {
  id: number;
  slug: string;
  title: string;
}

export interface Flag {
  key: string;
  label: string;
  ok: boolean | null;
}

/** A heads-up flag against the roles (Dash #184): asks more pay, hours, days, a late start, a missed must-have. */
export interface Callout {
  key: string;
  kind: 'pay' | 'hours' | 'days' | 'start' | 'must_have';
  /** The chip: "Asks $22 (starts at $15)". */
  label: string;
  /** The mark in the list: "$22", "20h", "Days", "Late start". */
  short: string;
}

/** The interview invite's call-outs: a heading and one ready paragraph per flag, before the interview link. */
export interface InviteNotes {
  heading: string;
  items: { key: string; kind: Callout['kind']; label: string; text: string }[];
}

export interface ApplicationRow {
  id: number;
  first_name: string;
  last_name: string;
  full_name: string;
  email: string;
  phone: string;
  jobs: JobChip[];
  stage: Stage;
  stage_label: string;
  stage_changed_at: string | null;
  rating: number | null;
  red_flags: number;
  flags: Flag[];
  callouts?: Callout[];
  source: string;
  source_label: string;
  has_resume: boolean;
  /** Answer to 'Would you like to lead your area?' ('Yes', 'Maybe', …) or ''. */
  lead_interest: string;
  employee_user: number | null;
  not_now_reason: string;
  /** A practice run: emails say [Practice], its interviews never block a real time, no Create employee. */
  is_practice: boolean;
  created_at: string;
  /** Start of the next scheduled interview, or null. */
  next_interview: string | null;
  /** The newest offer's status ('sent', 'viewed', 'signed', 'declined', …) or ''. */
  offer_status: string;
  /** The Initial and the Reminder, by email and by text (owner 2026-10-12). */
  outreach: Outreach;
  /** Worked here before / interviewed before (an earlier application with this phone or email). */
  returning: { worked_here: boolean; interviewed_before: boolean };
}

export interface OutreachStep {
  /** When it went out, or null. */
  at: string | null;
  /** Due now. */
  due: boolean;
  /** The text reminder: when it comes due. */
  due_at?: string | null;
  /** The email reminder: when it goes by itself. */
  auto_at?: string | null;
  /** The first text: they asked not to be texted. */
  stopped?: boolean;
}

export interface Outreach {
  /** Still reaching out (New, Reviewed or Contacted, and no interview booked). */
  active: boolean;
  email_initial: OutreachStep;
  email_reminder: OutreachStep;
  text_initial: OutreachStep;
  text_reminder: OutreachStep;
}

/** ``offer``: the open offer's private link (owner 2026-10-19). */
export type TextWhich = 'initial' | 'reminder' | 'offer';

export interface AnswerEntry {
  key: string;
  label: string;
  type: QuestionType;
  answer: string | number | string[] | null;
  job?: string;
  must_be?: 'yes' | 'no';
  flag_label?: string;
  ok?: boolean | null;
}

export interface ApplicationEvent {
  id: number;
  kind: 'created' | 'stage' | 'note' | 'rating' | 'email' | 'text' | 'employee' | 'edit' | 'interview' | 'offer';
  kind_label: string;
  from_stage: string;
  to_stage: string;
  text: string;
  data: Record<string, unknown>;
  by_name: string;
  at: string;
}

export interface ApplicationDetail extends ApplicationRow {
  answers: AnswerEntry[];
  events: ApplicationEvent[];
  resume_file: { filename: string; size: number; content_type: string } | null;
  sms_consent: boolean;
  sms_consent_at: string | null;
  not_now_note: string;
  not_now_stage: string;
  not_now_reason_label: string;
  not_now_email_status: '' | 'sent' | 'not_sent' | 'failed';
  not_now_email_subject: string;
  not_now_email_body: string;
  not_now_at: string | null;
  received_email_sent: boolean;
  employee: {
    user_id: number;
    email: string;
    employee_number: string;
    position: string;
    pay_rate: string;
    level?: string;
    hire_date: string | null;
  } | null;
  interviews: Interview[];
  offers: Offer[];
  /** The applicant's live interview link (to copy and text), or ''. */
  booking_link: string;
  invited_at: string | null;
  onboarding: {
    id: number;
    status: 'active' | 'done' | 'cancelled';
    start_date: string;
    done: number;
    total: number;
    overdue: number;
    first_day_email_sent_at: string | null;
  } | null;
  /** May we text them (Phase 6), and is texting live. */
  texting: TextingState;
  /** Emails saved to send later (Dash #250), newest first. */
  drafts: SavedDraft[];
}

export interface SavedDraft {
  id: number;
  subject: string;
  body: string;
  text: string;
  ai: boolean;
  by_name: string;
  updated_at: string;
}

export interface Option {
  key: string;
  label: string;
}

export interface CountsResponse {
  counts: Record<Stage | 'open' | 'all', number>;
  stages: Option[];
  reasons: Option[];
  /** How many practice applicants exist (all stages, all roles). */
  practice: number;
}

export interface Paged<T> {
  count: number;
  results: T[];
}

export interface ListParams {
  stage?: string;
  job?: string;
  q?: string;
  flag?: '' | 'red' | 'green';
  ordering?: string;
  page_size?: number;
}

export const getApplications = (params: ListParams) =>
  api.get<Paged<ApplicationRow>>('/hiring/applications/', { params: { page_size: 200, ...params } });
export const getApplicationCounts = (params: Omit<ListParams, 'stage'>) =>
  api.get<CountsResponse>('/hiring/applications/counts/', { params });
export const getApplication = (id: number) => api.get<ApplicationDetail>(`/hiring/applications/${id}/`);
export const updateApplication = (id: number, data: Partial<{ first_name: string; last_name: string; email: string; phone: string; jobs: number[] }>) =>
  api.patch<ApplicationDetail>(`/hiring/applications/${id}/`, data);
export const addApplicant = (form: FormData) =>
  api.post<ApplicationDetail>('/hiring/applications/', form, { headers: { 'Content-Type': 'multipart/form-data' } });
export const setStage = (id: number, stage: Stage, note = '') =>
  api.post<ApplicationDetail>(`/hiring/applications/${id}/stage/`, { stage, note });
export const addNote = (id: number, text: string) =>
  api.post<ApplicationDetail>(`/hiring/applications/${id}/note/`, { text });
export const setRating = (id: number, rating: number | null) =>
  api.post<ApplicationDetail>(`/hiring/applications/${id}/rating/`, { rating });
// ── Review before send ─────────────────────────────────────────────────────

/** An email as the review screen shows it: the template, and the values Dash fills in (one chip each). */
export interface EmailDraft {
  key: string;
  label: string;
  to: string[];
  from: string;
  /** The template, with {placeholders} for the values Dash fills in. */
  subject: string;
  body: string;
  values: Record<string, string>;
  /** What each value is ("Interview time"). */
  fields: Record<string, string>;
  attachments: string[];
  practice: boolean;
  /** "The version for all roles" or "Retail Associate's own version". */
  source: string;
  /** "Do it without emailing" makes sense for this one. */
  skip_allowed?: boolean;
  /** The invite only: its call-outs, to untick, edit or add to before it goes. */
  notes?: InviteNotes | null;
  /** Written by AI from staff's words for this one email (Dash #192): no template behind it. */
  ai?: boolean;
  /** A saved draft (Dash #250). */
  saved?: boolean;
}

/** What to send: the edited template (linked values still {placeholders}), or nothing. */
export type EmailChoice =
  | { subject: string; body: string; notes?: { heading: string; items: string[] } }
  | { skip: true };

/** The text that goes with it (Phase 6): the template and its values, and whether it may go. */
export interface TextDraft {
  key: string;
  label: string;
  to: string;
  template: string;
  values: Record<string, string>;
  fields: Record<string, string>;
  /** They ticked the box (and did not ask to stop), and it is not a practice run. */
  allowed: boolean;
  /** Texting is live (else the text is held: recorded, not sent). */
  live: boolean;
  note: string;
  max: number;
}

/** What to text: the edited words (linked values still {placeholders}), or no text this time. */
export type TextChoice = { body: string } | { skip: true };

export interface EmailPreview {
  /** null: this action emails nobody (no address on file). */
  email: EmailDraft | null;
  /** null: no text goes with it. */
  text?: TextDraft | null;
}

export interface TextingState {
  state: 'agreed' | 'stopped' | 'never' | 'no_number';
  at: string | null;
  how: string;
  /** Their tick's wording also covers the first-day text (the 2026-10-07 wording; an older tick: interviews only). */
  first_day: boolean;
  /** What texting still waits on (empty = live). */
  waiting_on: string[];
}

export interface TextLogRow {
  id: number;
  at: string;
  key: string;
  label: string;
  status: 'held' | 'sent' | 'failed' | 'no_consent' | 'opted_out' | 'no_number' | 'practice';
  status_label: string;
  body: string;
  reason: string;
  edited: boolean;
  phone_last4: string;
  applicant: { id: number | null; name: string } | null;
}

export const getTextsLog = () =>
  api.get<{ waiting_on: string[]; counts: Record<string, number>; texts: TextLogRow[] }>('/hiring/texts/');
export const stopTexts = (id: number) => api.post<ApplicationDetail>(`/hiring/applications/${id}/texts-stop/`, {});

/** The action as a dry run: nothing saved, nothing sent; the email it would send comes back. */
const previewPost = (url: string, body: object) => api.post<EmailPreview>(url, { ...body, preview: true });

export const getNotNowDraft = (id: number, reason: string) =>
  api.get<EmailDraft>(`/hiring/applications/${id}/not-now-draft/`, { params: { reason } });
export const markNotNow = (
  id: number,
  data: {
    reason: string;
    note: string;
    send: boolean;
    subject: string;
    body: string;
    /** The AI draft the words started from (Dash #192). */
    ai_job?: string;
    /** The text to send from our number as well (only with their tick). */
    text?: { body: string };
  },
) => api.post<ApplicationDetail>(`/hiring/applications/${id}/not-now/`, data);
export const createPractice = (data: { job?: number | null; first_name?: string; last_name?: string; email?: string; phone?: string }) =>
  api.post<ApplicationDetail>('/hiring/applications/practice/', data);
export const clearPractice = () => api.post<{ deleted: number }>('/hiring/applications/practice-clear/', {});
export const uploadResume = (id: number, file: File) => {
  const form = new FormData();
  form.append('resume', file);
  return api.post<ApplicationDetail>(`/hiring/applications/${id}/resume/`, form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
};
export const getResumeBlob = (id: number) =>
  api.get<Blob>(`/hiring/applications/${id}/resume/`, { responseType: 'blob' });
export const createEmployee = (
  id: number,
  data: {
    pay_rate: string;
    start_date: string;
    position: string;
    employment_type: string;
    level?: string;
    department: number | null;
    start_onboarding?: boolean;
    send_first_day?: boolean;
    start_time?: string;
    email?: EmailChoice;
  },
) =>
  api.post<{
    user_id: number;
    employee_number: string;
    username: string;
    onboarding: number | null;
    first_day_sent: boolean;
    application: ApplicationDetail;
  }>(
    `/hiring/applications/${id}/create-employee/`,
    data,
  );
export const previewCreateEmployee = (id: number, data: Omit<Parameters<typeof createEmployee>[1], 'email'>) =>
  previewPost(`/hiring/applications/${id}/create-employee/`, data);

export const getJobs = () => api.get<Job[]>('/hiring/jobs/');
export const createJob = (data: Partial<Job>) => api.post<Job>('/hiring/jobs/', data);
export const updateJob = (id: number, data: Partial<Job>) => api.patch<Job>(`/hiring/jobs/${id}/`, data);
export const deleteJob = (id: number) => api.delete(`/hiring/jobs/${id}/`);

export interface CareersDoc {
  format: string;
  public: boolean;
  page: Record<string, unknown>;
  form: { questions: Question[] };
  email: Record<string, unknown>;
  interviews?: InterviewSettings;
  /** Hiring manager and interviewers (staff emails) that new roles start with. */
  defaults?: { hiring_manager: string; interviewers: string[] };
  offer?: OfferSettings;
  onboarding?: { items: Record<string, unknown>[] };
  handbook?: { title: string; text: string; acknowledgment: string };
  /** Applicant texts (Phase 6): the short address used as {place}, and one line per text. */
  texts?: Record<string, string>;
  jobs: Record<string, unknown>[];
}

export interface Person {
  id: number;
  email: string;
  name: string;
}

export interface StaffEntry extends Person {
  role: string;
}

/** Every key a careers file may point at (also what the AI bundle carries). */
export interface CareersIndexes {
  staff: StaffEntry[];
  departments: { id: number; slug: string; name: string }[];
  question_types: string[];
  job_statuses: string[];
  employment_types: string[];
  not_now_emails: string[];
  not_now_reasons: Option[];
  stages: Option[];
  email_placeholders: Record<string, string[]>;
  never_ask: string[];
  /** The store mailboxes hiring mail may come from, reply to or alert. */
  mailboxes?: string[];
}

export interface AiChoices {
  purpose: string;
  /** The model Settings > AI assigns to hiring (or the app default). */
  default_model: string;
  default_effort: string;
  models: { slug: string; label: string; provider: string }[];
  efforts: string[];
}

export interface CareersResponse {
  doc: CareersDoc;
  brief: string;
  preview_key: string;
  sms_consent_text: string;
  reasons: Option[];
  indexes: CareersIndexes;
  ai: AiChoices;
}

export interface CheckResponse {
  ok: boolean;
  errors: string[];
  warnings: string[];
  changes: string[];
  doc: (CareersDoc & { has_jobs?: boolean }) | null;
  model?: string;
  detail?: string;
}

export const getCareers = () => api.get<CareersResponse>('/hiring/careers/');
export const checkCareers = (doc: unknown) => api.post<CheckResponse>('/hiring/careers/check/', { doc });
export const saveCareers = (doc: unknown) => api.put<CareersResponse>('/hiring/careers/', { doc });
export const setCareersPublic = (on: boolean) => api.post<{ public: boolean }>('/hiring/careers/public/', { public: on });
/** The download for AI: instructions + indexes + the current careers file. */
export const getCareersBundle = () => api.get<Record<string, unknown>>('/hiring/careers/bundle/');
/** Whole-file AI edit (now a background run; poll with getAiJob). */
export const draftCareersWithAi = (request: string, model = '', effort = '') =>
  startAi({ kind: 'careers', request, model, effort });

// ── Interviews (Phase 2) ────────────────────────────────────────────────────

export interface ScorecardAnswer {
  key: string;
  label: string;
  rating: number | null;
  note: string;
}

export interface Scorecard {
  answers?: ScorecardAnswer[];
  overall?: '' | 'hire' | 'maybe' | 'no';
  lead_potential?: '' | 'yes' | 'maybe' | 'no';
  notes?: string;
}

export interface Interview {
  id: number;
  application: number;
  applicant_name: string;
  applicant_phone: string;
  applicant_email: string;
  practice: boolean;
  roles: string[];
  job: number | null;
  job_title: string;
  start: string;
  end: string;
  when: string;
  interviewer: number | null;
  interviewer_person: Person | null;
  place: string;
  status: 'scheduled' | 'done' | 'no_show' | 'cancelled';
  status_label: string;
  booked_by: 'applicant' | 'staff';
  scorecard: Scorecard;
  scored_by_name: string;
  scored_at: string | null;
  interview_questions: Question[];
  /** The roles they applied for: the interviewer picks which scorecard to use (owner 2026-10-13). */
  scorecards?: { job: number; title: string; questions: number }[];
  reminder_sent_at: string | null;
}

export interface OpenTime {
  start: string;
  end: string;
  day: string;
  date: string;
  label: string;
}

export interface InterviewSettings {
  length_minutes: number;
  min_notice_hours: number;
  link_days: number;
  place: string;
}

/** The first text or the reminder, to copy and send from a phone (owner 2026-10-12): the words and the number. */
export const getTextDraft = (id: number, which: TextWhich) =>
  api.post<{ which: TextWhich; phone: string; body: string; sends: string }>(`/hiring/applications/${id}/text-draft/`, {
    which,
  });

/** Sends the first text, the reminder or the offer from our own number (#218), then records it. */
export const sendText = (id: number, which: TextWhich) =>
  api.post<ApplicationDetail>(`/hiring/applications/${id}/text-send/`, { which });

/** "Text sent": records the hand-sent text with its words. */
export const markTextSent = (id: number, which: TextWhich, body: string) =>
  api.post<ApplicationDetail>(`/hiring/applications/${id}/text-sent/`, { which, body });

export const inviteToInterview = (id: number, send: boolean, email?: EmailChoice) =>
  api.post<{ link: string; sent: boolean; application: ApplicationDetail }>(`/hiring/applications/${id}/invite/`, {
    send,
    email,
  });
export const previewInvite = (id: number) => previewPost(`/hiring/applications/${id}/invite/`, { send: true });
/** The optional "Don't miss out" email: they have the link but have not booked (Bill, 2026-10-09). */
export const remindToBook = (id: number, email?: EmailChoice) =>
  api.post<{ link: string; sent: boolean; application: ApplicationDetail }>(`/hiring/applications/${id}/remind-to-book/`, { email });
export const previewRemindToBook = (id: number) => previewPost(`/hiring/applications/${id}/remind-to-book/`, {});
export const getInterviews = (params: { when?: 'today' | 'upcoming' | 'past' | ''; application?: number }) =>
  api.get<Interview[]>('/hiring/interviews/', { params });
/** Bookable times: only what a manager opened, and (with ``application``) only for that applicant's roles. */
export const getOpenTimes = (exclude?: number, application?: number) =>
  api.get<{ times: OpenTime[]; settings: InterviewSettings }>('/hiring/interviews/open-times/', {
    params: { ...(exclude ? { exclude } : {}), ...(application ? { application } : {}) },
  });

/** One day's interview availability: open blocks (slot start "HH:MM"), the positions, and what is booked. */
export interface InterviewDay {
  blocks: string[];
  jobs: number[];
  booked: { time: string; name: string; application: number }[];
}
export const getInterviewDays = (from: string, to: string) =>
  api.get<{ length_minutes: number; days: Record<string, InterviewDay> }>('/hiring/interview-days/', {
    params: { from, to },
  });
/** Those days get exactly these blocks ([] closes them); ``jobs`` [] = all positions. */
export const setInterviewDays = (data: { dates: string[]; blocks: string[]; jobs: number[] }) =>
  api.post<{ length_minutes: number; days: Record<string, InterviewDay> }>('/hiring/interview-days/', data);
export const bookInterviewForApplicant = (application: number, start: string, email?: EmailChoice, text?: TextChoice) =>
  api.post<Interview>('/hiring/interviews/', { application, start, email, text });
export const previewBookInterview = (application: number, start: string) =>
  previewPost('/hiring/interviews/', { application, start });
export const rescheduleInterview = (id: number, start: string, email?: EmailChoice, text?: TextChoice) =>
  api.post<Interview>(`/hiring/interviews/${id}/reschedule/`, { start, email, text });
export const previewReschedule = (id: number, start: string) =>
  previewPost(`/hiring/interviews/${id}/reschedule/`, { start });
export const setInterviewInterviewer = (id: number, interviewer: number | null) =>
  api.post<Interview>(`/hiring/interviews/${id}/interviewer/`, { interviewer });
export const cancelInterviewStaff = (id: number, email?: EmailChoice, text?: TextChoice) =>
  api.post<Interview>(`/hiring/interviews/${id}/cancel/`, { email, text });
export const previewCancelInterview = (id: number) => previewPost(`/hiring/interviews/${id}/cancel/`, {});
export const markNoShow = (id: number) => api.post<Interview>(`/hiring/interviews/${id}/no-show/`, {});
/** ``autosave``: saved as they type, no history line (2026-10-12); Close and Mark done write one. */
export const saveScorecard = (id: number, scorecard: Scorecard & { done?: boolean; autosave?: boolean }) =>
  api.post<Interview>(`/hiring/interviews/${id}/scorecard/`, scorecard);

/** Score on another role they applied for; answers to shared questions are kept. */
export const setScorecardRole = (id: number, job: number) =>
  api.post<Interview>(`/hiring/interviews/${id}/scorecard-role/`, { job });

// ── AI help (background runs; Heroku stops a request at 30 seconds) ─────────

export type AiAction = 'polish' | 'shorter' | 'fuller' | 'warmer' | 'voice' | 'review' | 'custom';

export const AI_ACTIONS: { key: AiAction; label: string }[] = [
  { key: 'polish', label: 'Polish' },
  { key: 'shorter', label: 'Shorter' },
  { key: 'fuller', label: 'Fuller' },
  { key: 'warmer', label: 'Warmer' },
  { key: 'voice', label: 'In my voice' },
];

export interface AiJob<R = Record<string, unknown>> {
  id: string;
  kind: 'job' | 'email' | 'careers' | 'questions' | 'reply';
  status: 'running' | 'done' | 'failed';
  result: R;
  error: string;
  model: string;
}

export const startAi = (payload: Record<string, unknown>) =>
  api.post<{ id: string; status: string }>('/hiring/ai/', payload);
export const getAiJob = <R = Record<string, unknown>>(id: string) => api.get<AiJob<R>>(`/hiring/ai/${id}/`);

/** Start an AI run and wait for it (polling every 2 s, up to 5 minutes). Throws with the reason on failure. */
export async function runAi<R = Record<string, unknown>>(
  payload: Record<string, unknown>,
  onTick?: (seconds: number) => void,
): Promise<AiJob<R>> {
  const { data } = await startAi(payload);
  return waitForAi<R>(data.id, onTick);
}

/** Poll a started AI run until it is done (every 2 s, up to 5 minutes). Throws with the reason on failure. */
export async function waitForAi<R = Record<string, unknown>>(id: string, onTick?: (seconds: number) => void): Promise<AiJob<R>> {
  const started = Date.now();
  for (;;) {
    await new Promise((resolve) => setTimeout(resolve, 2000));
    const seconds = Math.round((Date.now() - started) / 1000);
    onTick?.(seconds);
    const { data: job } = await getAiJob<R>(id);
    if (job.status === 'done') return job;
    if (job.status === 'failed') throw new Error(job.error || 'The AI run failed. Try again.');
    if (seconds > 300) throw new Error('The AI is taking too long. Try again, or pick a faster model.');
  }
}

// ── Follow up / Not now, written by AI (Dash #192) ──────────────────────────

export type ReplyWhich = 'follow_up' | 'not_now';

/** The AI's draft: the review's email and text (null: it wrote no text). */
export interface ReplyDraft {
  which: ReplyWhich;
  reason: string;
  email: EmailDraft;
  text: TextDraft | null;
}

/** Start the AI on a Follow up or Not now email from what staff typed, and wait for the draft. */
export async function draftReply(
  id: number,
  data: { which: ReplyWhich; context: string; reason?: string },
  onTick?: (seconds: number) => void,
): Promise<{ job: string; draft: ReplyDraft }> {
  const { data: started } = await api.post<{ id: string; status: string }>(`/hiring/applications/${id}/reply-draft/`, data);
  const job = await waitForAi<ReplyDraft>(started.id, onTick);
  return { job: job.id, draft: job.result };
}

export const sendFollowUp = (id: number, aiJob: string, email?: EmailChoice, text?: TextChoice) =>
  api.post<{ sent: boolean | null; text_status: string | null; application: ApplicationDetail }>(
    `/hiring/applications/${id}/follow-up/`,
    { ai_job: aiJob, email, text },
  );

// ── Saved drafts (Dash #250) ────────────────────────────────────────────────

/** Save the email (and text) to send later; ``draft`` updates that one. Nothing is sent. */
export const saveDraft = (
  id: number,
  data: { subject: string; body: string; text?: string; context?: string; ai?: boolean; draft?: number },
) => api.post<{ draft: number; application: ApplicationDetail }>(`/hiring/applications/${id}/drafts/`, data);

/** The review screen's email and text for a saved draft. */
export const previewDraft = (id: number, draft: number) => api.get<EmailPreview>(`/hiring/applications/${id}/drafts/${draft}/`);

export const sendDraft = (id: number, draft: number, email?: EmailChoice, text?: TextChoice) =>
  api.post<{ sent: boolean | null; text_status: string | null; application: ApplicationDetail }>(
    `/hiring/applications/${id}/drafts/${draft}/send/`,
    { email, text },
  );

export const deleteDraft = (id: number, draft: number) =>
  api.post<ApplicationDetail>(`/hiring/applications/${id}/drafts/${draft}/delete/`, {});

/** Every email Eco-Thrift sends about hiring, in the order an applicant meets them. */
export const EMAIL_TEMPLATES: { key: string; label: string; group: string; to: string; when: string }[] = [
  { key: 'received', group: 'Applying', label: 'Auto-reply', to: 'Applicant', when: 'Right after they apply.' },
  { key: 'alert', group: 'Applying', label: 'New application alert', to: 'You (notify) and the hiring manager', when: 'Right after someone applies.' },
  { key: 'interview_invite', group: 'Interviews', label: 'Interview link', to: 'Applicant', when: 'When you press Email interview link.' },
  { key: 'interview_nudge', group: 'Interviews', label: "Don't miss out (reminder to book)", to: 'Applicant', when: 'Only when you press Remind them to book (they have the link but have not booked).' },
  { key: 'interview_booked', group: 'Interviews', label: 'Interview booked', to: 'Applicant (with calendar file)', when: 'When they or you book a time.' },
  { key: 'interview_changed', group: 'Interviews', label: 'Interview moved', to: 'Applicant (with calendar file)', when: 'When the time changes.' },
  { key: 'interview_cancelled', group: 'Interviews', label: 'Interview cancelled', to: 'Applicant', when: 'When it is cancelled.' },
  { key: 'interview_reminder', group: 'Interviews', label: 'Reminder', to: 'Applicant', when: 'The day before.' },
  { key: 'interview_notice', group: 'Interviews', label: 'Staff notice', to: 'Interviewer and hiring manager (with calendar file)', when: 'When an interview is booked, moved, cancelled or reassigned.' },
  { key: 'offer_letter', group: 'Offers', label: 'Offer letter', to: 'Applicant (they sign it)', when: 'Filled in and frozen when you press Make offer.' },
  { key: 'offer_sent', group: 'Offers', label: 'Offer email', to: 'Applicant', when: 'With the link to read and sign the offer.' },
  { key: 'offer_signed', group: 'Offers', label: 'Offer signed (welcome)', to: 'New hire (signed PDF attached)', when: 'Right after they sign.' },
  { key: 'offer_notice', group: 'Offers', label: 'Offer signed / declined notice', to: 'You (notify) and the hiring manager', when: 'When an offer is signed or declined.' },
  { key: 'first_day', group: 'Onboarding', label: 'First-day email', to: 'New hire', when: 'When you press Start onboarding (or send it again).' },
  { key: 'not_now.default', group: 'Not now', label: 'Not moving forward', to: 'Applicant', when: 'Only when you press Send in Not now.' },
  { key: 'not_now.withdrew', group: 'Not now', label: 'Withdrew', to: 'Applicant', when: 'Only when you press Send in Not now.' },
  { key: 'not_now.position_closed', group: 'Not now', label: 'Position filled', to: 'Applicant', when: 'Only when you press Send in Not now.' },
  { key: 'not_now.no_show', group: 'Not now', label: 'No-show', to: 'Applicant', when: 'Only when you press Send in Not now.' },
];

/** Applicant texts (Phase 6), for those who ticked the text box. Keys are the careers file's ``texts``. */
export const TEXT_TEMPLATES: { key: string; label: string; when: string; placeholders: string[] }[] = [
  { key: 'interview_booked', label: 'Interview booked', when: 'When they or you book a time.', placeholders: ['first_name', 'role', 'when', 'place', 'link'] },
  { key: 'interview_changed', label: 'Interview moved', when: 'When the time changes.', placeholders: ['first_name', 'role', 'when', 'place', 'link'] },
  { key: 'interview_cancelled', label: 'Interview cancelled', when: 'When it is cancelled.', placeholders: ['first_name', 'role', 'when', 'place', 'link'] },
  { key: 'interview_reminder', label: 'Interview reminder', when: 'The day before.', placeholders: ['first_name', 'role', 'when', 'place', 'link'] },
  { key: 'first_day', label: 'First-day reminder', when: 'The day before a new hire starts.', placeholders: ['first_name', 'role', 'start_date', 'start_time', 'supervisor', 'place'] },
];

// ── Offers (Phase 3) ────────────────────────────────────────────────────────

export interface Offer {
  id: number;
  application: number;
  job: number | null;
  status: 'sent' | 'viewed' | 'signed' | 'declined' | 'expired' | 'withdrawn';
  status_label: string;
  position: string;
  pay_rate: string;
  employment_type: 'part_time' | 'full_time' | 'seasonal';
  /** Pay level they start at (entry, senior, manager); '' = the level the pay falls in. */
  level: string;
  start_date: string;
  start_time: string | null;
  schedule: string;
  supervisor: number | null;
  supervisor_person: Person | null;
  respond_by: string;
  note: string;
  letter_subject: string;
  letter_text: string;
  acknowledgments: string[];
  sent_at: string | null;
  viewed_at: string | null;
  signed_at: string | null;
  declined_at: string | null;
  decline_reason: string;
  withdrawn_at: string | null;
  signer_name: string;
  /** The applicant's link while the offer is open, else ''. */
  link: string;
  has_pdf: boolean;
  created_at: string;
}

export interface OfferTerms {
  job?: number | null;
  position?: string;
  pay_rate: string;
  start_date: string;
  start_time?: string;
  schedule?: string;
  employment_type?: string;
  level?: string;
  supervisor?: number | null;
  respond_by?: string;
  note?: string;
}

export const previewOffer = (applicationId: number, terms: OfferTerms) =>
  api.post<{ subject: string; letter: string; acknowledgments: string[]; consent: string }>(
    `/hiring/applications/${applicationId}/offer-preview/`,
    terms,
  );
export const makeOffer = (applicationId: number, terms: OfferTerms, send: boolean, email?: EmailChoice) =>
  api.post<{ offer: Offer; link: string; sent: boolean; application: ApplicationDetail }>(
    `/hiring/applications/${applicationId}/offer/`,
    { ...terms, send, email },
  );
export const previewOfferEmail = (applicationId: number, terms: OfferTerms) =>
  previewPost(`/hiring/applications/${applicationId}/offer/`, { ...terms, send: true });
export const resendOffer = (id: number, email?: EmailChoice) =>
  api.post<{ sent: boolean; offer: Offer }>(`/hiring/offers/${id}/resend/`, { email });
export const previewResendOffer = (id: number) => previewPost(`/hiring/offers/${id}/resend/`, {});
export const withdrawOffer = (id: number) => api.post<Offer>(`/hiring/offers/${id}/withdraw/`, {});
export const getOfferPdf = (id: number) => api.get<Blob>(`/hiring/offers/${id}/pdf/`, { responseType: 'blob' });

/** The offer letter's own settings in the careers file. */
export interface OfferSettings {
  respond_days: number;
  signer_name: string;
  signer_title: string;
  acknowledgments: string[];
  consent: string;
}

// ── Onboarding (Phase 4) ────────────────────────────────────────────────────

export type OnboardingOwner = 'new_hire' | 'manager' | 'owner';
export type OnboardingKind = 'tick' | 'count' | 'i9' | 'handbook' | 'auto';

export interface OnboardingTask {
  id: number;
  key: string;
  label: string;
  help: string;
  owner: OnboardingOwner;
  owner_label: string;
  due: string;
  due_label: string;
  due_date: string;
  kind: OnboardingKind;
  auto: string;
  /** A person may tick it: ticks and counts, plus the first-day email and the check-ins that Dash also watches. */
  can_tick?: boolean;
  status: 'open' | 'done' | 'skipped';
  done_at: string | null;
  /** Who ticked it, or "Dash" when Dash saw it done. */
  done_by: string;
  note: string;
  data: { count?: number; size?: string };
  overdue: boolean;
}

export interface OnboardingRow {
  id: number;
  user: { id: number; name: string; email: string; username: string; has_password: boolean; last_login: string | null };
  application: number | null;
  position: string;
  start_date: string;
  start_time: string | null;
  manager: Person | null;
  status: 'active' | 'done' | 'cancelled';
  status_label: string;
  first_day_email_sent_at: string | null;
  created_at: string;
  completed_at: string | null;
  done: number;
  total: number;
  overdue: number;
  next_due: string | null;
}

export interface OnboardingDetail extends OnboardingRow {
  tasks: OnboardingTask[];
  i9: { done: boolean; section2_done_at: string | null; keep_until: string | null; can_open: boolean };
  handbook: { signature: number; version: number; signed_at: string; has_pdf: boolean } | null;
}

export interface I9Detail {
  id: number;
  hire_date: string;
  documents_seen: string;
  section2_done_at: string | null;
  section2_by: string;
  keep_until: string;
  files: { id: number; kind: 'form' | 'document'; kind_label: string; label: string; filename: string; content_type: string; size: number; uploaded_at: string }[];
}

export interface HandbookState {
  draft: { title: string; text: string; acknowledgment: string };
  confirm_marks: number;
  draft_changed: boolean;
  versions: { version: number; title: string; published_at: string; signatures: number }[];
}

export interface MyOnboarding {
  onboarding: OnboardingDetail | null;
  emergency_contact: { name: string; phone: string };
  handbook: {
    version: number;
    title: string;
    text: string;
    acknowledgment: string;
    consent: string;
    signed: { id: number; signed_at: string; signer_name: string } | null;
  } | null;
  place: string;
}

export const getOnboardings = (status: 'active' | 'done' | 'cancelled' | 'all' = 'active') =>
  api.get<OnboardingRow[]>('/hiring/onboarding/', { params: { status } });
export const getOnboarding = (id: number) => api.get<OnboardingDetail>(`/hiring/onboarding/${id}/`);
export const getOnboardingPeople = () => api.get<StaffEntry[]>('/hiring/onboarding/people/');
export const startOnboarding = (data: {
  user?: number;
  application?: number;
  start_date?: string;
  start_time?: string;
  manager?: number | null;
  position?: string;
  send_email: boolean;
  email?: EmailChoice;
}) => api.post<{ onboarding: OnboardingDetail; sent: boolean }>('/hiring/onboarding/', data);
export const previewStartOnboarding = (data: Omit<Parameters<typeof startOnboarding>[0], 'email'>) =>
  previewPost('/hiring/onboarding/', data);
export const setOnboardingTask = (
  id: number,
  taskId: number,
  data: { status: 'open' | 'done' | 'skipped'; data?: { count: number; size: string }; note?: string },
) => api.post<OnboardingDetail>(`/hiring/onboarding/${id}/tasks/${taskId}/`, data);
export const sendFirstDayEmail = (id: number, email?: EmailChoice) =>
  api.post<{ sent: boolean; onboarding: OnboardingDetail }>(`/hiring/onboarding/${id}/first-day-email/`, { email });
export const previewFirstDayEmail = (id: number) => previewPost(`/hiring/onboarding/${id}/first-day-email/`, {});
export const cancelOnboarding = (id: number) => api.post<OnboardingDetail>(`/hiring/onboarding/${id}/cancel/`, {});
export const getOnboardingPasswordLink = (id: number) =>
  api.post<{ link: string; expires_at: string; username: string | null }>(`/hiring/onboarding/${id}/set-password-link/`, {});

export const getI9 = (id: number) => api.get<I9Detail>(`/hiring/onboarding/${id}/i9/`);
export const uploadI9File = (id: number, file: File, kind: 'form' | 'document', label: string) => {
  const form = new FormData();
  form.append('file', file);
  form.append('kind', kind);
  form.append('label', label);
  return api.post<I9Detail>(`/hiring/onboarding/${id}/i9/files/`, form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
};
export const deleteI9File = (id: number, fileId: number) => api.delete<I9Detail>(`/hiring/onboarding/${id}/i9/files/${fileId}/`);
export const getI9FileBlob = (id: number, fileId: number) =>
  api.get<Blob>(`/hiring/onboarding/${id}/i9/files/${fileId}/`, { responseType: 'blob' });
export const finishI9Section2 = (id: number, documents_seen: string) =>
  api.post<I9Detail>(`/hiring/onboarding/${id}/i9/section2/`, { documents_seen });

export const getHandbook = () => api.get<HandbookState>('/hiring/handbook/');
export const publishHandbook = () => api.post<HandbookState & { version: number }>('/hiring/handbook/publish/', {});
export const getHandbookPdf = (signatureId: number) =>
  api.get<Blob>(`/hiring/handbook/signatures/${signatureId}/pdf/`, { responseType: 'blob' });

export const getMyOnboarding = () => api.get<MyOnboarding>('/hiring/me/onboarding/');
export const tickMyTask = (taskId: number, status: 'open' | 'done') =>
  api.post<MyOnboarding>(`/hiring/me/onboarding/tasks/${taskId}/`, { status });
export const saveMyEmergencyContact = (name: string, phone: string) =>
  api.post<MyOnboarding>('/hiring/me/emergency-contact/', { name, phone });
export const signMyHandbook = (body: { name: string; signature: string; acknowledged: boolean; consent: boolean }) =>
  api.post<MyOnboarding>('/hiring/me/handbook/sign/', body);

/** Home > HR > Files (#138): what I signed for HR (offer letter, every handbook version, check-ins), newest first. */
export interface MyHrFile {
  key: string;
  kind: 'offer' | 'handbook' | 'checkin';
  title: string;
  signed_at: string | null;
  /** A path under /api: open it with `getMyHrFilePdf`. */
  pdf: string;
}
export interface MyHrFiles {
  /** The current handbook, and whether I signed this version. */
  handbook: { version: number; title: string; signed: { id: number; signed_at: string } | null } | null;
  files: MyHrFile[];
}
export const getMyHrFiles = () => api.get<MyHrFiles>('/hiring/me/files/');
export const getMyHrFilePdf = (path: string) => api.get<Blob>(path, { responseType: 'blob' });

// ── Check-ins (Phase 5) ─────────────────────────────────────────────────────

export interface CheckInForm {
  questions: { key: string; label: string; type: 'text' | 'long_text' }[];
  areas: string[];
  area_ratings: string[];
  employee_statement: string;
  /** This check-in also decides pay (the 90-day one by default). */
  pay_review?: boolean;
  /** This check-in also sets their level (Entry, Senior, Manager): "Level after this review". */
  level_review?: boolean;
}

export interface CheckInPay {
  decision: '' | 'raise' | 'no_change';
  /** The rate in Dash when the check-in was saved. */
  current: string;
  new_rate: string;
  effective: string;
  note: string;
}

export interface CheckInAnswers {
  questions: Record<string, string>;
  areas: Record<string, { rating: string; note: string }>;
  pay?: CheckInPay;
  /** Level after this review (entry, senior, manager); signing sets it on the employee. */
  level?: string;
  level_before?: string;
}

export interface CheckInRow {
  id: number;
  day: number;
  due_date: string;
  status: 'scheduled' | 'done' | 'skipped';
  status_label: string;
  user: Person;
  manager: Person | null;
  onboarding: number | null;
  due: boolean;
  overdue: boolean;
  signed_at: string | null;
  has_pdf: boolean;
  skipped_reason: string;
  started: boolean;
  /** #243: Standard, Perf (the 30/60/90 check-ins too) or PIP. */
  kind: MeetingKind;
  kind_label: string;
  /** "30-day check-in", "PIP: Attendance", "1:1". */
  label: string;
  topic: string;
  /** "14:30", or null when no time is set. */
  meet_time: string | null;
  minutes: number;
  location: string;
  /** PIP: when they come back to review it. */
  follow_up_date: string | null;
  /** One of the 30/60/90-day onboarding check-ins (always Perf). */
  is_checkin: boolean;
  /** When the invite last went out (Send). */
  sent_at: string | null;
  /** Invited besides the manager: with them and the owner, the only staff who see it. */
  invitees: Person[];
}

export type MeetingKind = 'standard' | 'perf' | 'pip';

export interface CheckInDetail extends CheckInRow {
  form: CheckInForm;
  answers: CheckInAnswers;
  employee_comments: string;
  close_onboarding: boolean;
  can_close_onboarding: boolean;
  manager_name: string;
  employee_name: string;
  /** Today's rate in Dash, on a check-in still to be signed. */
  current_pay: string;
  /** Their level in Dash today, on a check-in still to be signed. */
  current_level: string;
  /** What the employee takes away (their printout; theirs to read once signed). */
  highlights?: string;
  /** The people running it only: never in the employee's own view. */
  prep_notes?: string;
  /** The standard questions and areas to pick from (`form` holds the ones shown). */
  standard?: { areas: string[]; questions: CheckInForm['questions'] };
  /** Who is double-booked at this time ("Carrie: Busy"). */
  clashes?: string[];
}

export interface BusyBlock { id: number | null; title: string; kind: MeetingKind | null; start: string | null; minutes: number }
export interface PersonDay {
  id: number;
  name: string;
  shifts: { start: string; end: string; label: string }[];
  meetings: BusyBlock[];
}

export const getCheckins = (when: 'due' | 'upcoming' | 'done' | 'all' = 'due') =>
  api.get<CheckInRow[]>('/hiring/checkins/', { params: { when } });
export const getCheckin = (id: number) => api.get<CheckInDetail>(`/hiring/checkins/${id}/`);
export const saveCheckin = (
  id: number,
  data: Partial<{
    answers: CheckInAnswers;
    employee_comments: string;
    close_onboarding: boolean;
    manager: number;
    invitees: number[];
    due_date: string;
    meet_time: string | null;
    topic: string;
    kind: MeetingKind;
    minutes: number;
    location: string;
    follow_up_date: string | null;
    user: number;
    prep_notes: string;
    highlights: string;
    areas_shown: string[];
    questions_shown: string[];
  }>,
) => api.patch<CheckInDetail>(`/hiring/checkins/${id}/`, data);
export const signCheckin = (
  id: number,
  data: {
    answers: CheckInAnswers;
    employee_comments: string;
    close_onboarding: boolean;
    manager_name: string;
    manager_signature: string;
    employee_name: string;
    employee_signature: string;
    acknowledged: boolean;
  },
) => api.post<CheckInDetail>(`/hiring/checkins/${id}/sign/`, data);
export const skipCheckin = (id: number, reason: string) => api.post<CheckInDetail>(`/hiring/checkins/${id}/skip/`, { reason });
export const getCheckinPrint = (id: number, copy: 'staff' | 'full') =>
  api.get<Blob>(`/hiring/checkins/${id}/print/`, { params: { copy }, responseType: 'blob' });
export const getCheckinPdf = (id: number) => api.get<Blob>(`/hiring/checkins/${id}/pdf/`, { responseType: 'blob' });
export const scheduleCheckins = (data: { user: number; start_date: string; manager?: number | null }) =>
  api.post<CheckInRow[]>('/hiring/checkins/schedule/', data);
export const createMeeting = (data: {
  user: number;
  kind: MeetingKind;
  due_date: string;
  meet_time?: string | null;
  minutes?: number;
  location?: string;
  topic?: string;
  invitees?: number[];
}) => api.post<CheckInDetail>('/hiring/checkins/meetings/', data);
export const getAvailability = (date: string, people: number[], exclude?: number | null) =>
  api.get<PersonDay[]>('/hiring/checkins/availability/', { params: { date, people: people.join(','), exclude: exclude || undefined } });
export interface RecordRow { date: string; what: string; detail: string; note: string; kind?: string; minutes?: number }
export interface StaffRecord {
  start: string;
  end: string;
  last_review: string | null;
  counts: { call_ins: number; no_shows: number; missed: number; late: number; early: number; fixes: number };
  hours: { worked: number; scheduled: number };
  rows: { call_ins: RecordRow[]; missed: RecordRow[]; late: RecordRow[]; early: RecordRow[]; fixes: RecordRow[] };
}
/** A person's record for a review: call-ins, no-shows, late in, left early, time fixes, hours (#243). */
export const getStaffRecord = (user: number, days: number, sinceLast = false, exclude?: number | null) =>
  api.get<StaffRecord>('/hiring/record/', { params: { user, days, since: sinceLast ? 'last' : undefined, exclude: exclude || undefined } });
export const getNextFree = (people: number[], minutes: number, from: string, exclude?: number | null, at?: string | null, back = false) =>
  api.get<{ date: string; time: string }>('/hiring/checkins/next-free/', {
    params: { people: people.join(','), minutes, from, exclude: exclude || undefined, at: at || undefined, back: back ? 1 : undefined },
  });
export const finishMeeting = (id: number, data: { answers?: CheckInAnswers; employee_comments?: string; close_onboarding?: boolean }) =>
  api.post<CheckInDetail>(`/hiring/checkins/${id}/finish/`, data);
export const sendMeeting = (id: number, data: { email: boolean; text: boolean }) =>
  api.post<{
    result: { alerts: number; emails: number; texts: number; texts_held: number; no_email: string[]; no_phone: string[] };
    meeting: CheckInDetail;
  }>(`/hiring/checkins/${id}/send/`, data);
export const bookFollowUp = (id: number) => api.post<CheckInDetail>(`/hiring/checkins/${id}/follow-up/`, {});
export const getMyCheckins = () => api.get<(CheckInRow & Partial<CheckInDetail> & { agenda: string })[]>('/hiring/me/checkins/');
