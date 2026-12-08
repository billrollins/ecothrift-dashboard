/**
 * Department projects (#268, Bill 2026-12-08): the Store tab's department cards open them. The owner's add, edit and
 * delete apply; anyone else's becomes a request the owner approves or denies. Ticking a task applies for everyone.
 */
import { useQuery } from '@tanstack/react-query';
import api from './client';

export type ProjectDepartment = 'buying' | 'processing' | 'restoration' | 'retail';
export type ProjectPriority = 'high' | 'normal' | 'low';

export const PROJECT_DEPARTMENTS: { key: ProjectDepartment; label: string }[] = [
  { key: 'buying', label: 'Buying' },
  { key: 'processing', label: 'Processing' },
  { key: 'restoration', label: 'Restoration' },
  { key: 'retail', label: 'Retail' },
];

export const PROJECT_PRIORITIES: { key: ProjectPriority; label: string }[] = [
  { key: 'high', label: 'High' },
  { key: 'normal', label: 'Normal' },
  { key: 'low', label: 'Low' },
];

export interface ProjectTask {
  id: number;
  text: string;
  done: boolean;
  done_by_name: string;
}

export interface Project {
  id: number;
  name: string;
  description: string;
  department: ProjectDepartment;
  person_id: number | null;
  person_name: string;
  target_date: string | null;
  priority: ProjectPriority;
  done: boolean;
  done_at: string | null;
  late: boolean;
  tasks: ProjectTask[];
  tasks_done: number;
  waiting_requests: number;
  created_by_name: string;
  updated_at: string;
}

export interface ProjectDepartmentSummary {
  key: ProjectDepartment;
  label: string;
  open: number;
  late: number;
  next_target: string | null;
  waiting: number;
}

export interface ProjectsData {
  is_owner: boolean;
  today: string;
  departments: ProjectDepartmentSummary[];
  projects: Project[];
  people: { id: number; name: string }[];
  waiting: number;
}

/** What a save sends, and what a request holds as `proposed` / `current` / `before`. */
export interface ProjectDraft {
  name: string;
  description: string;
  department: ProjectDepartment;
  person_id: number | null;
  person_name?: string;
  target_date: string | null;
  priority: ProjectPriority;
  done: boolean;
  tasks: { id: number | null; text: string; done?: boolean }[];
}

export type ProjectRequestStatus = 'pending' | 'approved' | 'denied' | 'withdrawn';

export interface ProjectRequest {
  id: number;
  action: 'add' | 'edit' | 'delete';
  project_id: number | null;
  department: ProjectDepartment;
  title: string;
  proposed: Partial<ProjectDraft>;
  before: ProjectDraft | null;
  current: ProjectDraft | null;
  note: string;
  status: ProjectRequestStatus;
  requested_by_id: number | null;
  requested_by_name: string;
  created_at: string;
  decided_by_name: string;
  decided_at: string | null;
  reply: string;
}

export type SaveResult =
  | { applied: true; project?: Project }
  | { applied: false; request: ProjectRequest };

export const PROJECTS_KEY = ['projects'] as const;
export const PROJECT_REQUESTS_KEY = ['projects', 'requests'] as const;

export async function fetchProjects(): Promise<ProjectsData> {
  const { data } = await api.get<ProjectsData>('/projects/');
  return data;
}

export async function fetchProjectRequests(status?: ProjectRequestStatus): Promise<ProjectRequest[]> {
  const { data } = await api.get<{ requests: ProjectRequest[] }>('/projects/requests/', {
    params: status ? { status } : {},
  });
  return data.requests;
}

export async function saveProject(id: number | null, draft: ProjectDraft, note = ''): Promise<SaveResult> {
  const body = { ...draft, note };
  const { data } = id == null
    ? await api.post<SaveResult>('/projects/', body)
    : await api.put<SaveResult>(`/projects/${id}/`, body);
  return data;
}

export async function deleteProject(id: number, note = ''): Promise<SaveResult> {
  const { data } = await api.post<SaveResult>(`/projects/${id}/delete/`, { note });
  return data;
}

export async function setTaskDone(id: number, done: boolean): Promise<{ id: number; done: boolean; done_by_name: string }> {
  const { data } = await api.post(`/projects/tasks/${id}/`, { done });
  return data;
}

export async function decideProjectRequest(id: number, approve: boolean, reply = ''): Promise<ProjectRequest> {
  const { data } = await api.post<ProjectRequest>(`/projects/requests/${id}/decide/`, { approve, reply });
  return data;
}

export async function withdrawProjectRequest(id: number): Promise<ProjectRequest> {
  const { data } = await api.post<ProjectRequest>(`/projects/requests/${id}/withdraw/`, {});
  return data;
}

/** Projects and the per-department summary: the Store cards and the Projects window share this one query. */
export function useProjects(enabled = true) {
  return useQuery({ queryKey: PROJECTS_KEY, queryFn: fetchProjects, enabled, staleTime: 30_000 });
}

/** Owner's bell: project requests waiting on him. */
export function useWaitingProjectRequests(enabled: boolean): number {
  const query = useQuery({
    queryKey: [...PROJECT_REQUESTS_KEY, 'pending'],
    queryFn: () => fetchProjectRequests('pending'),
    enabled,
    refetchInterval: 60_000,
  });
  return enabled ? (query.data?.length ?? 0) : 0;
}
