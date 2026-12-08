import api from './client';

/**
 * Light box (`apps/lightbox`, Dash Update #264): the 100-photo test, and V2's Print (one unit checked in on the
 * answer's line, its tag printed by a desk computer the phone picks). Photos: signed links only.
 */

export type LightBoxState =
  | 'collecting'
  | 'thinking'
  | 'pick'
  | 'failed'
  | 'answered'
  | 'printing'
  | 'printed'
  | 'print_failed'
  | 'done';
export type LightBoxKind = 'line' | 'product' | 'none';

/** A manifest line of the truck, or a product on file. */
export interface LightBoxCandidate {
  n?: number | null;
  kind: LightBoxKind;
  id?: number | null;
  row_number?: number | null;
  title: string;
  brand?: string | null;
  model?: string | null;
  upc?: string | null;
  retail?: string | null;
  price?: string | null;
  left?: number | null;
  quantity?: number | null;
  open?: boolean | null;
  why?: string | null;
}

export interface LightBoxPick extends LightBoxCandidate {
  /** What picked it: a code that is on the truck, or the AI from the photos. */
  from: 'code' | 'ai' | '';
  confidence: string;
  reason: string;
}

/** What the last question did: where each code was found, what the AI read, how many it compared. */
export interface LightBoxSteps {
  kind: 'code' | 'ai' | 'blind';
  status: 'running' | 'done' | 'failed';
  lookups: { code?: string | null; where?: string | null; title?: string | null }[];
  read: { title: string; brand: string; packaging: string } | null;
  codes_read: string[];
  candidates: number;
  second_look: boolean;
  seconds: number | null;
}

/** The unit Print checked in: its SKU and the price on its tag. */
export interface LightBoxUnit {
  id: number;
  sku: string;
  price: string | null;
}

export interface LightBoxJob {
  id: number;
  status: 'queued' | 'sent' | 'printed' | 'failed';
  error: string;
  /** The desk computer's name. */
  station: string;
  at: string;
}

export interface LightBoxItem {
  id: number;
  state: LightBoxState;
  photos: { url: string | null; role: string }[];
  codes: string[];
  pick: LightBoxPick | null;
  /** The one thing that would settle it ("barcode", "back label"), or "". */
  need: string;
  others: LightBoxCandidate[];
  rounds: number;
  error: string;
  verdict: string;
  outcome: string;
  /** The line said Yes to, or the one chosen; null until answered. */
  answer: LightBoxCandidate | null;
  unit: LightBoxUnit | null;
  job: LightBoxJob | null;
  steps: LightBoxSteps | null;
}

/** A desk computer that prints for phones right now. */
export interface PrintStationInfo {
  id: number;
  name: string;
  printer: string;
}

/** The 409 answer when the retail on the tag needs a look before it prints. */
export interface RetailCheckAsk {
  code: 'retail_check';
  detail: string;
  retail: string | null;
  price: string | null;
  reasons: string[];
  typical: string | null;
}

/** One job a desk takes: the tags as its own print path takes them. */
export interface DeskPrintJob {
  id: number;
  item_ids: number[];
  labels: Array<{ id?: number; sku: string; title?: string; price: string; tag_retail?: string | null; brand?: string; product_number?: string | null }>;
}

export interface LightBoxOrder {
  id: number;
  number: string;
  vendor: string;
  lines: number;
  open_lines: number;
}

export interface LightBoxStation {
  order: LightBoxOrder;
  answered: number;
  max_photos: number;
}

export interface LightBoxGroup {
  items: number;
  first_try: number;
  after_extra: number;
  wrong: number;
  first_try_pct: number | null;
  after_extra_pct: number | null;
  wrong_pct: number | null;
}

export interface LightBoxSummary {
  items: number;
  dropped: number;
  all: LightBoxGroup;
  by_code: LightBoxGroup;
  by_photo: LightBoxGroup;
  photo_alone: { items: number; right: number; right_pct: number | null };
  not_on_manifest: number;
  wrong_but_on_the_list: number;
  asked_for_more: number;
  second_look: number;
  seconds_median: number | null;
  seconds_avg: number | null;
  item_to_item_median: number | null;
  ai_wait_median: number | null;
  cost_per_item: string | null;
  cost_total: string;
}

export interface LightBoxRecent {
  id: number;
  thumb: string | null;
  from: string;
  pick: string;
  answer: string;
  outcome: 'first_try' | 'after_extra' | 'wrong' | '';
  photo_alone: boolean | null;
  seconds: number | null;
  cost: string;
  photos: number;
  codes: number;
}

export type PhotoRole = 'front' | 'angle' | 'code';

export interface LightBoxEvidence {
  photo?: Blob | null;
  role?: PhotoRole;
  codes?: string[];
}

const MULTIPART = { headers: { 'Content-Type': 'multipart/form-data' } };

function evidenceForm(evidence: LightBoxEvidence, order?: number): FormData {
  const form = new FormData();
  if (order) form.append('order', String(order));
  if (evidence.photo) form.append('photo', evidence.photo, 'lightbox.jpg');
  if (evidence.role) form.append('role', evidence.role);
  form.append('codes', JSON.stringify(evidence.codes ?? []));
  return form;
}

const params = (order?: number) => (order ? { order } : {});

export const fetchLightBoxStation = (order?: number) =>
  api.get<LightBoxStation>('/lightbox/state/', { params: params(order) }).then((r) => r.data);

/** A new item with its first photo, its first codes, or both. The question starts at once. */
export const startLightBoxItem = (evidence: LightBoxEvidence, order?: number) =>
  api.post<LightBoxItem>('/lightbox/items/', evidenceForm(evidence, order), MULTIPART).then((r) => r.data);

/** Another photo or more codes for the same item (or nothing: ask again after a failed question). */
export const addToLightBoxItem = (id: number, evidence: LightBoxEvidence = {}) =>
  api.post<LightBoxItem>(`/lightbox/items/${id}/more/`, evidenceForm(evidence), MULTIPART).then((r) => r.data);

export const fetchLightBoxItem = (id: number) => api.get<LightBoxItem>(`/lightbox/items/${id}/`).then((r) => r.data);

export const answerLightBoxItem = (id: number, answer: { yes: boolean; kind?: LightBoxKind; id?: number | null }) =>
  api.post<LightBoxItem>(`/lightbox/items/${id}/verdict/`, answer).then((r) => r.data);

export const dropLightBoxItem = (id: number) => api.post<LightBoxItem>(`/lightbox/items/${id}/drop/`).then((r) => r.data);

export const searchLightBoxLines = (q: string, order?: number) =>
  api.get<{ results: LightBoxCandidate[] }>('/lightbox/lines/', { params: { q, ...params(order) } }).then((r) => r.data.results);

export const fetchLightBoxResults = (order?: number) =>
  api.get<{ summary: LightBoxSummary; recent: LightBoxRecent[] }>('/lightbox/results/', { params: params(order) }).then((r) => r.data);

/** Print: one unit checked in on the answer's line (once), its tag sent to the desk. 409 = a retail check first. */
export const printLightBoxItem = (id: number, body: { station: number; key: string; retail_check?: 'confirm' | 'none' }) =>
  api.post<LightBoxItem>(`/lightbox/items/${id}/print/`, body).then((r) => r.data);

export const fetchPrintStations = () =>
  api.get<{ stations: PrintStationInfo[] }>('/lightbox/print/stations/').then((r) => r.data.stations);

/** A desk with Print for phones on: it is online, and it takes the jobs waiting for it. */
export const printHeartbeat = (body: { key: string; name: string; printer: string; ready: boolean }) =>
  api.post<{ jobs: DeskPrintJob[] }>('/lightbox/print/heartbeat/', body).then((r) => r.data.jobs);

export const finishPrintJob = (id: number, body: { key: string; ok: boolean; error?: string }) =>
  api.post(`/lightbox/print/jobs/${id}/done/`, body).then((r) => r.data);
