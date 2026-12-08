/**
 * The Projects window (#268, Bill 2026-12-08): a tab per Store department plus Requests, in one fixed shape. Left: the
 * list; right: the project (or the request) picked, or its form. The owner's add, edit and delete apply; anyone
 * else's is sent for approval and shows on Requests. Ticking a task applies for everyone.
 */
import {
  Alert, Box, Button, ButtonBase, Checkbox, Dialog, IconButton, MenuItem, Stack, Tab, Tabs, TextField,
  ToggleButton, ToggleButtonGroup, Typography,
} from '@mui/material';
import AddRounded from '@mui/icons-material/AddRounded';
import ArrowBackRounded from '@mui/icons-material/ArrowBackRounded';
import ArrowDownwardRounded from '@mui/icons-material/ArrowDownwardRounded';
import ArrowUpwardRounded from '@mui/icons-material/ArrowUpwardRounded';
import CloseRounded from '@mui/icons-material/CloseRounded';
import DeleteOutlineRounded from '@mui/icons-material/DeleteOutlineRounded';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { format, parseISO } from 'date-fns';
import { useSnackbar } from 'notistack';
import { useEffect, useState, type ReactNode } from 'react';
import {
  PROJECT_DEPARTMENTS,
  PROJECT_PRIORITIES,
  PROJECT_REQUESTS_KEY,
  PROJECTS_KEY,
  decideProjectRequest,
  deleteProject,
  fetchProjectRequests,
  saveProject,
  setTaskDone,
  useProjects,
  withdrawProjectRequest,
  type Project,
  type ProjectDepartment,
  type ProjectDraft,
  type ProjectPriority,
  type ProjectRequest,
  type ProjectsData,
  type SaveResult,
} from '../../../api/projects.api';
import { useAuth } from '../../../hooks/useAuth';
import { ccTokens } from '../../../theme';

export type ProjectsTab = ProjectDepartment | 'requests';

const LIST_W = 340;
const PRIORITY_INK: Record<ProjectPriority, string> = { high: ccTokens.badText, normal: ccTokens.brandDeep, low: ccTokens.ink3 };
const PRIORITY_BG: Record<ProjectPriority, string> = { high: ccTokens.badTint, normal: ccTokens.goodTint, low: ccTokens.neuTint };

const deptLabel = (key: string) => PROJECT_DEPARTMENTS.find((d) => d.key === key)?.label ?? key;
const priorityLabel = (key?: string) => PROJECT_PRIORITIES.find((p) => p.key === key)?.label ?? '';
const shortDate = (iso: string | null | undefined) => (iso ? format(parseISO(iso), 'MMM d') : '');
const longDate = (iso: string | null | undefined) => (iso ? format(parseISO(iso), 'EEE MMM d, yyyy') : '');

function errText(err: unknown): string {
  const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
  return detail || 'Something went wrong. Try again.';
}

function PriorityPill({ priority }: { priority: ProjectPriority }) {
  return (
    <Box component="span" sx={{
      px: 0.75, py: 0.1, borderRadius: 99, fontSize: 11, fontWeight: 800, lineHeight: '18px',
      color: PRIORITY_INK[priority], bgcolor: PRIORITY_BG[priority], whiteSpace: 'nowrap',
    }}>
      {priorityLabel(priority)}
    </Box>
  );
}

/** A big number with its label (the detail's top row). */
function Ban({ label, value, tone }: { label: string; value: ReactNode; tone?: 'bad' }) {
  return (
    <Box sx={{ minWidth: 0 }}>
      <Typography sx={{ fontSize: 10.5, fontWeight: 900, letterSpacing: 0.6, textTransform: 'uppercase', color: ccTokens.ink3 }}>
        {label}
      </Typography>
      <Typography noWrap sx={{ fontSize: 18, fontWeight: 900, lineHeight: 1.2, color: tone === 'bad' ? ccTokens.badText : ccTokens.ink }}>
        {value}
      </Typography>
    </Box>
  );
}

function emptyDraft(department: ProjectDepartment): ProjectDraft {
  return { name: '', description: '', department, person_id: null, target_date: null, priority: 'normal', done: false, tasks: [] };
}

function draftOf(p: Project): ProjectDraft {
  return {
    name: p.name,
    description: p.description,
    department: p.department,
    person_id: p.person_id,
    target_date: p.target_date,
    priority: p.priority,
    done: p.done,
    tasks: p.tasks.map((t) => ({ id: t.id, text: t.text })),
  };
}

// ── The window ───────────────────────────────────────────────────────────────

export function ProjectsDialog({
  tab,
  onTab,
  onClose,
  fullScreen = false,
}: {
  tab: ProjectsTab | null;
  onTab: (tab: ProjectsTab) => void;
  onClose: () => void;
  fullScreen?: boolean;
}) {
  const open = tab !== null;
  const { data } = useProjects(open);
  const requestsQuery = useQuery({
    queryKey: [...PROJECT_REQUESTS_KEY, 'all'],
    queryFn: () => fetchProjectRequests(),
    enabled: open,
  });
  const waiting = (requestsQuery.data ?? []).filter((r) => r.status === 'pending').length;

  return (
    <Dialog
      open={open}
      onClose={onClose}
      fullScreen={fullScreen}
      maxWidth={false}
      aria-labelledby="projects-title"
      slotProps={{
        paper: {
          sx: fullScreen
            ? { bgcolor: ccTokens.bg }
            : { width: 'min(1120px, 96vw)', height: 'min(720px, 92vh)', m: 2, borderRadius: ccTokens.r, bgcolor: ccTokens.bg },
        },
      }}
    >
      {/* One row: title, tabs, close. */}
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, px: 2, minHeight: 56, borderBottom: `1px solid ${ccTokens.line}`, bgcolor: ccTokens.card, flexShrink: 0 }}>
        <Typography id="projects-title" component="h2" sx={{ fontSize: 18, fontWeight: 900, color: ccTokens.ink, flexShrink: 0 }}>
          Projects
        </Typography>
        <Tabs
          value={tab ?? false}
          onChange={(_, v: ProjectsTab) => onTab(v)}
          variant="scrollable"
          scrollButtons={false}
          sx={{ flex: 1, minWidth: 0, minHeight: 56, '& .MuiTab-root': { minHeight: 56, textTransform: 'none', fontWeight: 800, fontSize: 14 } }}
        >
          {PROJECT_DEPARTMENTS.map((d) => {
            const s = data?.departments.find((x) => x.key === d.key);
            return <Tab key={d.key} value={d.key} label={`${d.label} ${s?.open ?? ''}`.trim()} data-testid={`projects-tab-${d.key}`} />;
          })}
          <Tab value="requests" data-testid="projects-tab-requests" label={
            <Box component="span" sx={{ display: 'inline-flex', alignItems: 'center', gap: 0.75 }}>
              Requests
              <Box component="span" sx={{
                minWidth: 20, height: 20, px: 0.5, borderRadius: 99, fontSize: 11.5, fontWeight: 900, lineHeight: '20px', textAlign: 'center',
                bgcolor: waiting ? ccTokens.bad : 'transparent', color: waiting ? '#fff' : ccTokens.ink3,
              }}>
                {waiting}
              </Box>
            </Box>
          } />
        </Tabs>
        <IconButton aria-label="Close" onClick={onClose}><CloseRounded /></IconButton>
      </Box>
      <Box sx={{ flex: 1, minHeight: 0, display: 'flex' }}>
        {!data ? null : tab === 'requests' ? (
          <RequestsPane requests={requestsQuery.data ?? []} data={data} fullScreen={fullScreen} />
        ) : tab ? (
          <DepartmentPane key={tab} department={tab} data={data} fullScreen={fullScreen} onRequests={() => onTab('requests')} />
        ) : null}
      </Box>
    </Dialog>
  );
}

/** Two panes on a desk; one at a time on a phone (the list, or the picked item with a back arrow). */
function Panes({ list, detail, showDetail, fullScreen }: { list: ReactNode; detail: ReactNode; showDetail: boolean; fullScreen: boolean }) {
  if (fullScreen) {
    return <Box sx={{ flex: 1, minWidth: 0, display: 'flex', flexDirection: 'column' }}>{showDetail ? detail : list}</Box>;
  }
  return (
    <>
      <Box sx={{ width: LIST_W, flexShrink: 0, borderRight: `1px solid ${ccTokens.line}`, display: 'flex', flexDirection: 'column', minHeight: 0 }}>
        {list}
      </Box>
      <Box sx={{ flex: 1, minWidth: 0, display: 'flex', flexDirection: 'column', minHeight: 0, bgcolor: ccTokens.card }}>{detail}</Box>
    </>
  );
}

function ListHead({ children }: { children: ReactNode }) {
  return (
    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, px: 1.5, height: 52, flexShrink: 0, borderBottom: `1px solid ${ccTokens.line}` }}>
      {children}
    </Box>
  );
}

function Blank({ text }: { text: string }) {
  return (
    <Box sx={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', p: 3 }}>
      <Typography sx={{ color: ccTokens.ink3, fontWeight: 700 }}>{text}</Typography>
    </Box>
  );
}

function useAfterSave() {
  const qc = useQueryClient();
  const { enqueueSnackbar } = useSnackbar();
  return (result: SaveResult, doneText: string) => {
    void qc.invalidateQueries({ queryKey: PROJECTS_KEY });
    enqueueSnackbar(result.applied ? doneText : 'Sent for approval', { variant: 'success' });
  };
}

// ── A department ─────────────────────────────────────────────────────────────

type Mode = { kind: 'view'; id: number | null } | { kind: 'edit'; id: number } | { kind: 'new' };

function DepartmentPane({ department, data, fullScreen, onRequests }: {
  department: ProjectDepartment;
  data: ProjectsData;
  fullScreen: boolean;
  onRequests: () => void;
}) {
  const [show, setShow] = useState<'open' | 'done'>('open');
  const all = data.projects.filter((p) => p.department === department);
  const rows = all.filter((p) => (show === 'open' ? !p.done : p.done));
  const [mode, setMode] = useState<Mode>({ kind: 'view', id: fullScreen ? null : (rows[0]?.id ?? null) });
  const selected = mode.kind !== 'new' ? all.find((p) => p.id === mode.id) ?? null : null;

  const list = (
    <>
      <ListHead>
        <ToggleButtonGroup size="small" exclusive value={show} onChange={(_, v) => v && setShow(v)}>
          <ToggleButton value="open" sx={{ textTransform: 'none', fontWeight: 800, px: 1.5 }}>
            Open {all.filter((p) => !p.done).length}
          </ToggleButton>
          <ToggleButton value="done" sx={{ textTransform: 'none', fontWeight: 800, px: 1.5 }}>
            Done {all.filter((p) => p.done).length}
          </ToggleButton>
        </ToggleButtonGroup>
        <Box sx={{ flex: 1 }} />
        <Button size="small" variant="contained" startIcon={<AddRounded />} onClick={() => setMode({ kind: 'new' })}
          sx={{ textTransform: 'none', fontWeight: 800 }} data-testid="projects-new">
          New
        </Button>
      </ListHead>
      <Box sx={{ flex: 1, minHeight: 0, overflowY: 'auto' }}>
        {rows.length === 0 ? (
          <Blank text={show === 'open' ? 'No open projects' : 'None done yet'} />
        ) : rows.map((p) => (
          <ProjectRow key={p.id} project={p} selected={selected?.id === p.id && mode.kind !== 'new'}
            onClick={() => setMode({ kind: 'view', id: p.id })} />
        ))}
      </Box>
    </>
  );

  let detail: ReactNode;
  if (mode.kind === 'new') {
    detail = (
      <ProjectForm
        key="new"
        initial={emptyDraft(department)}
        projectId={null}
        data={data}
        onCancel={() => setMode({ kind: 'view', id: fullScreen ? null : (rows[0]?.id ?? null) })}
        onSaved={(id) => setMode({ kind: 'view', id })}
      />
    );
  } else if (mode.kind === 'edit' && selected) {
    detail = (
      <ProjectForm
        key={`edit-${selected.id}`}
        initial={draftOf(selected)}
        projectId={selected.id}
        data={data}
        onCancel={() => setMode({ kind: 'view', id: selected.id })}
        onSaved={() => setMode({ kind: 'view', id: selected.id })}
      />
    );
  } else if (selected) {
    detail = (
      <ProjectDetail
        project={selected}
        isOwner={data.is_owner}
        today={data.today}
        fullScreen={fullScreen}
        onBack={() => setMode({ kind: 'view', id: null })}
        onEdit={() => setMode({ kind: 'edit', id: selected.id })}
        onDeleted={() => setMode({ kind: 'view', id: null })}
        onRequests={onRequests}
      />
    );
  } else {
    detail = <Blank text={rows.length ? 'Pick a project' : `No ${deptLabel(department)} projects yet`} />;
  }

  return <Panes list={list} detail={detail} showDetail={mode.kind !== 'view' || selected !== null} fullScreen={fullScreen} />;
}

function ProjectRow({ project: p, selected, onClick }: { project: Project; selected: boolean; onClick: () => void }) {
  return (
    <ButtonBase
      onClick={onClick}
      data-testid={`project-row-${p.id}`}
      sx={{
        width: '100%', display: 'block', textAlign: 'left', px: 1.5, py: 1.1, borderBottom: `1px solid ${ccTokens.line}`,
        borderLeft: `3px solid ${selected ? ccTokens.brand : 'transparent'}`,
        bgcolor: selected ? ccTokens.card : 'transparent', '&:hover': { bgcolor: ccTokens.card },
      }}
    >
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
        <Typography noWrap sx={{ flex: 1, minWidth: 0, fontWeight: 800, fontSize: 14.5, color: ccTokens.ink }}>{p.name}</Typography>
        <PriorityPill priority={p.priority} />
      </Box>
      <Typography noWrap sx={{ mt: 0.3, fontSize: 12.5, fontWeight: 600, color: ccTokens.ink2 }}>
        <Box component="span" sx={{ color: p.late ? ccTokens.badText : undefined, fontWeight: p.late ? 800 : 600 }}>
          {p.target_date ? (p.late ? `Late, ${shortDate(p.target_date)}` : shortDate(p.target_date)) : 'No date'}
        </Box>
        {` · ${p.tasks_done}/${p.tasks.length} tasks`}
        {p.person_name ? ` · ${p.person_name}` : ''}
        {p.waiting_requests ? ` · ${p.waiting_requests} waiting` : ''}
      </Typography>
    </ButtonBase>
  );
}

function PaneHead({ title, onBack, children }: { title: ReactNode; onBack?: () => void; children?: ReactNode }) {
  return (
    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, px: 2, height: 52, flexShrink: 0, borderBottom: `1px solid ${ccTokens.line}` }}>
      {onBack ? <IconButton size="small" aria-label="Back" onClick={onBack}><ArrowBackRounded /></IconButton> : null}
      <Typography noWrap component="h3" sx={{ flex: 1, minWidth: 0, fontSize: 17, fontWeight: 900, color: ccTokens.ink }}>{title}</Typography>
      {children}
    </Box>
  );
}

function ProjectDetail({ project: p, isOwner, today, fullScreen, onBack, onEdit, onDeleted, onRequests }: {
  project: Project;
  isOwner: boolean;
  today: string;
  fullScreen: boolean;
  onBack: () => void;
  onEdit: () => void;
  onDeleted: () => void;
  onRequests: () => void;
}) {
  const qc = useQueryClient();
  const { enqueueSnackbar } = useSnackbar();
  const afterSave = useAfterSave();
  const [busyTask, setBusyTask] = useState<number | null>(null);
  const [asking, setAsking] = useState(false);

  async function tick(taskId: number, done: boolean) {
    setBusyTask(taskId);
    // Show the tick at once; the refetch confirms it.
    qc.setQueryData<ProjectsData>(PROJECTS_KEY, (old) => old && {
      ...old,
      projects: old.projects.map((x) => x.id !== p.id ? x : {
        ...x,
        tasks: x.tasks.map((t) => (t.id === taskId ? { ...t, done } : t)),
        tasks_done: x.tasks.filter((t) => (t.id === taskId ? done : t.done)).length,
      }),
    });
    try {
      await setTaskDone(taskId, done);
    } catch (err) {
      enqueueSnackbar(errText(err), { variant: 'error' });
    } finally {
      setBusyTask(null);
      void qc.invalidateQueries({ queryKey: PROJECTS_KEY });
    }
  }

  const daysLeft = p.target_date
    ? Math.round((parseISO(p.target_date).getTime() - parseISO(today).getTime()) / 86_400_000)
    : null;

  return (
    <>
      <PaneHead title={p.name} onBack={fullScreen ? onBack : undefined}>
        {p.waiting_requests ? (
          <Button size="small" onClick={onRequests} sx={{ textTransform: 'none', fontWeight: 800, color: ccTokens.warnText }}>
            {p.waiting_requests} waiting
          </Button>
        ) : null}
        <Button size="small" variant="outlined" onClick={onEdit} sx={{ textTransform: 'none', fontWeight: 800 }} data-testid="project-edit">
          Edit
        </Button>
        <IconButton size="small" aria-label={isOwner ? 'Delete project' : 'Ask to delete'} onClick={() => setAsking(true)}>
          <DeleteOutlineRounded />
        </IconButton>
      </PaneHead>
      <Box sx={{ flex: 1, minHeight: 0, overflowY: 'auto', px: 2, py: 1.75 }}>
        <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(4, minmax(0, 1fr))', gap: 1.5, mb: 2 }}>
          <Ban
            label={p.late ? 'Late' : 'Target'}
            tone={p.late ? 'bad' : undefined}
            value={p.target_date ? `${shortDate(p.target_date)}${!p.done && daysLeft != null ? ` · ${daysLeft < 0 ? `${-daysLeft}d over` : daysLeft === 0 ? 'today' : `${daysLeft}d`}` : ''}` : 'No date'}
          />
          <Ban label="Priority" value={<Box component="span" sx={{ color: PRIORITY_INK[p.priority] }}>{priorityLabel(p.priority)}</Box>} />
          <Ban label="Person" value={p.person_name || 'Not set'} />
          <Ban label="Tasks" value={`${p.tasks_done}/${p.tasks.length}${p.done ? ' · Done' : ''}`} />
        </Box>
        {p.description ? (
          <Typography sx={{ whiteSpace: 'pre-wrap', color: ccTokens.ink, fontSize: 14.5, mb: 2 }}>{p.description}</Typography>
        ) : null}
        <Typography sx={{ fontSize: 10.5, fontWeight: 900, letterSpacing: 0.6, textTransform: 'uppercase', color: ccTokens.ink3, mb: 0.5 }}>
          Tasks
        </Typography>
        {p.tasks.length === 0 ? (
          <Typography sx={{ color: ccTokens.ink3, fontSize: 14 }}>No tasks</Typography>
        ) : p.tasks.map((t, i) => (
          <Box key={t.id} sx={{ display: 'flex', alignItems: 'center', gap: 0.5, minHeight: 40, borderBottom: `1px solid ${ccTokens.line}` }}>
            <Checkbox
              checked={t.done}
              disabled={busyTask === t.id}
              onChange={(e) => void tick(t.id, e.target.checked)}
              inputProps={{ 'aria-label': `Task ${i + 1}: ${t.text}` }}
              size="small"
            />
            <Typography sx={{ flex: 1, minWidth: 0, fontSize: 14.5, color: t.done ? ccTokens.ink3 : ccTokens.ink, textDecoration: t.done ? 'line-through' : 'none' }}>
              {t.text}
            </Typography>
            <Typography noWrap sx={{ fontSize: 12, color: ccTokens.ink3, width: 120, textAlign: 'right', flexShrink: 0 }}>
              {t.done ? t.done_by_name : ''}
            </Typography>
          </Box>
        ))}
      </Box>
      <DeleteAsk
        open={asking}
        project={p}
        isOwner={isOwner}
        onClose={() => setAsking(false)}
        onDone={(result) => {
          setAsking(false);
          afterSave(result, 'Project deleted');
          void qc.invalidateQueries({ queryKey: PROJECT_REQUESTS_KEY });
          if (result.applied) onDeleted();
        }}
      />
    </>
  );
}

function DeleteAsk({ open, project, isOwner, onClose, onDone }: {
  open: boolean;
  project: Project;
  isOwner: boolean;
  onClose: () => void;
  onDone: (result: SaveResult) => void;
}) {
  const [note, setNote] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  useEffect(() => { if (open) { setNote(''); setError(''); } }, [open]);

  async function go() {
    setBusy(true);
    setError('');
    try {
      onDone(await deleteProject(project.id, note));
    } catch (err) {
      setError(errText(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Dialog open={open} onClose={onClose} slotProps={{ paper: { sx: { width: 420, p: 2.5, borderRadius: ccTokens.r } } }}>
      <Typography sx={{ fontWeight: 900, fontSize: 17, mb: 1 }}>
        {isOwner ? `Delete "${project.name}"?` : `Ask to delete "${project.name}"?`}
      </Typography>
      <Typography sx={{ color: ccTokens.ink2, fontSize: 14, mb: 1.5 }}>
        {isOwner ? 'It goes with its tasks. This cannot be undone.' : 'It is deleted if Bill approves.'}
      </Typography>
      {!isOwner ? (
        <TextField size="small" fullWidth label="Why" value={note} onChange={(e) => setNote(e.target.value)} inputProps={{ maxLength: 300 }} sx={{ mb: 1.5 }} />
      ) : null}
      <Box sx={{ minHeight: 24 }}>{error ? <Typography sx={{ color: ccTokens.badText, fontSize: 13 }}>{error}</Typography> : null}</Box>
      <Stack direction="row" spacing={1} justifyContent="flex-end">
        <Button onClick={onClose} sx={{ textTransform: 'none' }}>Cancel</Button>
        <Button variant="contained" color="error" disabled={busy} onClick={() => void go()} sx={{ textTransform: 'none', fontWeight: 800 }}>
          {isOwner ? 'Delete' : 'Send for approval'}
        </Button>
      </Stack>
    </Dialog>
  );
}

// ── The form (add or edit) ───────────────────────────────────────────────────

function ProjectForm({ initial, projectId, data, onCancel, onSaved }: {
  initial: ProjectDraft;
  projectId: number | null;
  data: ProjectsData;
  onCancel: () => void;
  onSaved: (id: number | null) => void;
}) {
  const qc = useQueryClient();
  const afterSave = useAfterSave();
  const [draft, setDraft] = useState<ProjectDraft>(initial);
  const [newTask, setNewTask] = useState('');
  const [note, setNote] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const set = (part: Partial<ProjectDraft>) => setDraft((d) => ({ ...d, ...part }));
  const isOwner = data.is_owner;

  function addTask() {
    const text = newTask.trim();
    if (!text) return;
    set({ tasks: [...draft.tasks, { id: null, text }] });
    setNewTask('');
  }
  function moveTask(i: number, by: -1 | 1) {
    const tasks = [...draft.tasks];
    const j = i + by;
    if (j < 0 || j >= tasks.length) return;
    [tasks[i], tasks[j]] = [tasks[j], tasks[i]];
    set({ tasks });
  }

  async function submit() {
    setBusy(true);
    setError('');
    const pending = newTask.trim();
    const body = pending ? { ...draft, tasks: [...draft.tasks, { id: null, text: pending }] } : draft;
    try {
      const result = await saveProject(projectId, body, note);
      afterSave(result, projectId ? 'Project saved' : 'Project added');
      void qc.invalidateQueries({ queryKey: PROJECT_REQUESTS_KEY });
      onSaved(result.applied ? (result.project?.id ?? projectId) : projectId);
    } catch (err) {
      setError(errText(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <PaneHead title={projectId ? `Edit ${initial.name}` : 'New project'} onBack={onCancel} />
      <Box sx={{ flex: 1, minHeight: 0, overflowY: 'auto', px: 2, py: 1.75 }}>
        <Stack spacing={1.5}>
          <TextField size="small" label="Name" value={draft.name} onChange={(e) => set({ name: e.target.value })}
            inputProps={{ maxLength: 200 }} autoFocus={!projectId} required />
          <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', sm: 'repeat(4, minmax(0, 1fr))' }, gap: 1.5 }}>
            <TextField select size="small" label="Department" value={draft.department}
              onChange={(e) => set({ department: e.target.value as ProjectDepartment })}>
              {PROJECT_DEPARTMENTS.map((d) => <MenuItem key={d.key} value={d.key}>{d.label}</MenuItem>)}
            </TextField>
            <TextField select size="small" label="Person" value={draft.person_id ?? ''}
              InputLabelProps={{ shrink: true }} SelectProps={{ displayEmpty: true }}
              onChange={(e) => set({ person_id: e.target.value === '' ? null : Number(e.target.value) })}>
              <MenuItem value="">Not set</MenuItem>
              {data.people.map((p) => <MenuItem key={p.id} value={p.id}>{p.name}</MenuItem>)}
            </TextField>
            <TextField size="small" type="date" label="Target date" value={draft.target_date ?? ''}
              onChange={(e) => set({ target_date: e.target.value || null })} InputLabelProps={{ shrink: true }} />
            <TextField select size="small" label="Priority" value={draft.priority}
              onChange={(e) => set({ priority: e.target.value as ProjectPriority })}>
              {PROJECT_PRIORITIES.map((p) => <MenuItem key={p.key} value={p.key}>{p.label}</MenuItem>)}
            </TextField>
          </Box>
          <TextField size="small" label="Description" value={draft.description} multiline minRows={3} maxRows={6}
            onChange={(e) => set({ description: e.target.value })} />
          <Box>
            <Typography sx={{ fontSize: 10.5, fontWeight: 900, letterSpacing: 0.6, textTransform: 'uppercase', color: ccTokens.ink3, mb: 0.5 }}>
              Tasks
            </Typography>
            {draft.tasks.map((t, i) => (
              <Box key={t.id ?? `new-${i}`} sx={{ display: 'flex', alignItems: 'center', gap: 0.5, mb: 0.75 }}>
                <Typography sx={{ width: 22, textAlign: 'right', fontSize: 13, fontWeight: 800, color: ccTokens.ink3 }}>{i + 1}</Typography>
                <TextField size="small" fullWidth value={t.text} inputProps={{ maxLength: 300, 'aria-label': `Task ${i + 1}` }}
                  onChange={(e) => set({ tasks: draft.tasks.map((x, k) => (k === i ? { ...x, text: e.target.value } : x)) })} />
                <IconButton size="small" aria-label="Move up" disabled={i === 0} onClick={() => moveTask(i, -1)}><ArrowUpwardRounded fontSize="small" /></IconButton>
                <IconButton size="small" aria-label="Move down" disabled={i === draft.tasks.length - 1} onClick={() => moveTask(i, 1)}><ArrowDownwardRounded fontSize="small" /></IconButton>
                <IconButton size="small" aria-label="Remove task" onClick={() => set({ tasks: draft.tasks.filter((_, k) => k !== i) })}><DeleteOutlineRounded fontSize="small" /></IconButton>
              </Box>
            ))}
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
              <Box sx={{ width: 22 }} />
              <TextField size="small" fullWidth placeholder="Add a task" value={newTask} inputProps={{ maxLength: 300, 'aria-label': 'New task' }}
                onChange={(e) => setNewTask(e.target.value)}
                onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); addTask(); } }} />
              <Button size="small" onClick={addTask} disabled={!newTask.trim()} sx={{ textTransform: 'none', fontWeight: 800, minWidth: 92 }}>
                Add task
              </Button>
            </Box>
          </Box>
          {projectId ? (
            <Box sx={{ display: 'flex', alignItems: 'center' }}>
              <Checkbox size="small" checked={draft.done} onChange={(e) => set({ done: e.target.checked })} inputProps={{ 'aria-label': 'Project done' }} />
              <Typography sx={{ fontSize: 14, fontWeight: 700 }}>Project done</Typography>
            </Box>
          ) : null}
          {!isOwner ? (
            <TextField size="small" label="Why (for Bill)" value={note} onChange={(e) => setNote(e.target.value)} inputProps={{ maxLength: 300 }} />
          ) : null}
        </Stack>
      </Box>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, px: 2, height: 60, flexShrink: 0, borderTop: `1px solid ${ccTokens.line}` }}>
        <Typography noWrap sx={{ flex: 1, minWidth: 0, color: ccTokens.badText, fontSize: 13, fontWeight: 700 }}>{error}</Typography>
        <Button onClick={onCancel} sx={{ textTransform: 'none' }}>Cancel</Button>
        <Button variant="contained" disabled={busy || !draft.name.trim()} onClick={() => void submit()}
          sx={{ textTransform: 'none', fontWeight: 800 }} data-testid="project-save">
          {isOwner ? 'Save' : 'Send for approval'}
        </Button>
      </Box>
    </>
  );
}

// ── Requests ─────────────────────────────────────────────────────────────────

const ACTION_LABEL = { add: 'Add', edit: 'Edit', delete: 'Delete' } as const;
const STATUS_LABEL = { pending: 'Waiting', approved: 'Approved', denied: 'Denied', withdrawn: 'Withdrawn' } as const;
const STATUS_INK = { pending: ccTokens.warnText, approved: ccTokens.goodText, denied: ccTokens.badText, withdrawn: ccTokens.ink3 } as const;

function RequestsPane({ requests, data, fullScreen }: { requests: ProjectRequest[]; data: ProjectsData; fullScreen: boolean }) {
  const [show, setShow] = useState<'waiting' | 'answered'>('waiting');
  const rows = requests.filter((r) => (show === 'waiting' ? r.status === 'pending' : r.status !== 'pending'));
  const [pickedId, setPickedId] = useState<number | null>(fullScreen ? null : (rows[0]?.id ?? null));
  const picked = requests.find((r) => r.id === pickedId) ?? null;

  const list = (
    <>
      <ListHead>
        <ToggleButtonGroup size="small" exclusive value={show} onChange={(_, v) => v && setShow(v)}>
          <ToggleButton value="waiting" sx={{ textTransform: 'none', fontWeight: 800, px: 1.5 }}>
            Waiting {requests.filter((r) => r.status === 'pending').length}
          </ToggleButton>
          <ToggleButton value="answered" sx={{ textTransform: 'none', fontWeight: 800, px: 1.5 }}>Answered</ToggleButton>
        </ToggleButtonGroup>
      </ListHead>
      <Box sx={{ flex: 1, minHeight: 0, overflowY: 'auto' }}>
        {rows.length === 0 ? <Blank text={show === 'waiting' ? 'Nothing waiting' : 'None answered yet'} /> : rows.map((r) => (
          <ButtonBase
            key={r.id}
            onClick={() => setPickedId(r.id)}
            data-testid={`project-request-row-${r.id}`}
            sx={{
              width: '100%', display: 'block', textAlign: 'left', px: 1.5, py: 1.1, borderBottom: `1px solid ${ccTokens.line}`,
              borderLeft: `3px solid ${r.id === pickedId ? ccTokens.brand : 'transparent'}`,
              bgcolor: r.id === pickedId ? ccTokens.card : 'transparent', '&:hover': { bgcolor: ccTokens.card },
            }}
          >
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <Typography noWrap sx={{ flex: 1, minWidth: 0, fontWeight: 800, fontSize: 14.5, color: ccTokens.ink }}>
                {ACTION_LABEL[r.action]}: {r.title}
              </Typography>
              <Typography sx={{ fontSize: 11.5, fontWeight: 900, color: STATUS_INK[r.status] }}>{STATUS_LABEL[r.status]}</Typography>
            </Box>
            <Typography noWrap sx={{ mt: 0.3, fontSize: 12.5, fontWeight: 600, color: ccTokens.ink2 }}>
              {deptLabel(r.department)} · {r.requested_by_name} · {shortDate(r.created_at)}
            </Typography>
          </ButtonBase>
        ))}
      </Box>
    </>
  );

  const detail = picked
    ? <RequestDetail key={picked.id} req={picked} data={data} fullScreen={fullScreen} onBack={() => setPickedId(null)} />
    : <Blank text={rows.length ? 'Pick a request' : 'Nothing to answer'} />;
  return <Panes list={list} detail={detail} showDetail={picked !== null} fullScreen={fullScreen} />;
}

interface DiffRow { field: string; now: string; next: string; changed: boolean }

function fieldsOf(d: Partial<ProjectDraft> | null, people: ProjectsData['people']) {
  if (!d) return null;
  const person = d.person_id ? (d.person_name || people.find((p) => p.id === d.person_id)?.name || 'Someone') : 'Not set';
  return {
    Name: d.name ?? '',
    Department: d.department ? deptLabel(d.department) : '',
    Person: person,
    'Target date': d.target_date ? longDate(d.target_date) : 'No date',
    Priority: priorityLabel(d.priority),
    Done: d.done ? 'Yes' : 'No',
    Description: d.description ?? '',
  };
}

function RequestDetail({ req, data, fullScreen, onBack }: { req: ProjectRequest; data: ProjectsData; fullScreen: boolean; onBack: () => void }) {
  const qc = useQueryClient();
  const { user } = useAuth();
  const { enqueueSnackbar } = useSnackbar();
  const [reply, setReply] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const pending = req.status === 'pending';
  // What it is now: the live project while waiting; what it was when answered after.
  const base = pending ? req.current : req.before;
  const nowFields = fieldsOf(req.action === 'add' ? null : base, data.people);
  const nextFields = fieldsOf(req.action === 'delete' ? null : req.proposed, data.people);

  const showNow = req.action !== 'add';
  const showNext = req.action !== 'delete';
  const isEdit = req.action === 'edit';
  const keys = (Object.keys(nextFields ?? nowFields ?? {}) as (keyof NonNullable<typeof nowFields>)[])
    .filter((k) => isEdit || k !== 'Done');
  const rows: DiffRow[] = keys.map((k) => {
    const now = nowFields ? nowFields[k] : '';
    const next = nextFields ? nextFields[k] : '';
    return { field: k, now, next, changed: req.action === 'edit' ? now !== next : true };
  });

  const nowTasks = req.action === 'add' ? [] : (base?.tasks ?? []);
  const nextTasks = req.action === 'delete' ? [] : (req.proposed.tasks ?? []);
  const nowTaskText = new Map(nowTasks.map((t) => [t.id, t.text]));
  const keptIds = new Set(nextTasks.map((t) => t.id).filter(Boolean));

  async function act(fn: () => Promise<ProjectRequest>, doneText: string) {
    setBusy(true);
    setError('');
    try {
      await fn();
      enqueueSnackbar(doneText, { variant: 'success' });
      void qc.invalidateQueries({ queryKey: PROJECTS_KEY });
      void qc.invalidateQueries({ queryKey: PROJECT_REQUESTS_KEY });
    } catch (err) {
      setError(errText(err));
    } finally {
      setBusy(false);
    }
  }

  const mine = req.requested_by_id === user?.id;
  return (
    <>
      <PaneHead title={`${ACTION_LABEL[req.action]}: ${req.title}`} onBack={fullScreen ? onBack : undefined}>
        {error ? <Typography noWrap sx={{ maxWidth: 280, color: ccTokens.badText, fontSize: 13, fontWeight: 700 }}>{error}</Typography> : null}
        <Typography sx={{ fontSize: 13, fontWeight: 900, color: STATUS_INK[req.status] }}>{STATUS_LABEL[req.status]}</Typography>
      </PaneHead>
      <Box sx={{ flex: 1, minHeight: 0, overflowY: 'auto', px: 2, py: 1.75 }}>
        <Typography sx={{ fontSize: 13.5, color: ccTokens.ink2, mb: 1.5 }}>
          <b>{req.requested_by_name}</b> asked {format(parseISO(req.created_at), 'EEE MMM d, h:mm a')} · {deptLabel(req.department)}
          {req.note ? <><br />“{req.note}”</> : null}
        </Typography>
        {pending && req.action !== 'add' && !req.current ? (
          <Alert severity="warning" sx={{ mb: 1.5 }}>That project was deleted since. Deny this one.</Alert>
        ) : null}
        <Box component="table" sx={{ width: '100%', borderCollapse: 'collapse', fontSize: 14, '& td, & th': { borderBottom: `1px solid ${ccTokens.line}`, py: 0.75, px: 1, verticalAlign: 'top', textAlign: 'left' } }}>
          <thead>
            <Box component="tr" sx={{ '& th': { fontSize: 10.5, fontWeight: 900, letterSpacing: 0.6, textTransform: 'uppercase', color: ccTokens.ink3 } }}>
              <th style={{ width: 120 }}>Field</th>
              {showNow ? <th>{pending ? 'Now' : 'Before'}</th> : null}
              {showNext ? <th>Asked for</th> : null}
            </Box>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.field}>
                <Box component="td" sx={{ fontWeight: 800, color: ccTokens.ink2 }}>{r.field}</Box>
                {showNow ? (
                  <Box component="td" sx={{ whiteSpace: 'pre-wrap', color: isEdit && r.changed ? ccTokens.ink3 : ccTokens.ink, textDecoration: isEdit && r.changed ? 'line-through' : 'none' }}>
                    {r.now}
                  </Box>
                ) : null}
                {showNext ? (
                  <Box component="td" sx={{ whiteSpace: 'pre-wrap', fontWeight: isEdit && r.changed ? 800 : 400, bgcolor: isEdit && r.changed ? ccTokens.goodTint : 'transparent' }}>
                    {r.next}
                  </Box>
                ) : null}
              </tr>
            ))}
            <tr>
              <Box component="td" sx={{ fontWeight: 800, color: ccTokens.ink2 }}>Tasks</Box>
              {showNow ? (
                <td>
                  {nowTasks.length === 0 ? <Box sx={{ color: ccTokens.ink3 }}>None</Box> : nowTasks.map((t, i) => {
                    const gone = isEdit && !keptIds.has(t.id);
                    return (
                      <Box key={t.id ?? `o${i}`} sx={{ textDecoration: gone ? 'line-through' : 'none', color: gone ? ccTokens.badText : ccTokens.ink }}>
                        {i + 1}. {t.text}
                      </Box>
                    );
                  })}
                </td>
              ) : null}
              {showNext ? (
                <td>
                  {nextTasks.length === 0 ? <Box sx={{ color: ccTokens.ink3 }}>None</Box> : nextTasks.map((t, i) => {
                    const changed = isEdit && (!t.id || !nowTaskText.has(t.id) || nowTaskText.get(t.id) !== t.text);
                    return (
                      <Box key={t.id ?? `n${i}`} sx={{ fontWeight: changed ? 800 : 400, bgcolor: changed ? ccTokens.goodTint : 'transparent' }}>
                        {i + 1}. {t.text}
                      </Box>
                    );
                  })}
                </td>
              ) : null}
            </tr>
          </tbody>
        </Box>
        {!pending ? (
          <Typography sx={{ mt: 2, fontSize: 13.5, color: ccTokens.ink2 }}>
            {STATUS_LABEL[req.status]}{req.decided_by_name ? ` by ${req.decided_by_name}` : ''}{req.decided_at ? ` · ${format(parseISO(req.decided_at), 'EEE MMM d, h:mm a')}` : ''}
            {req.reply ? <><br />“{req.reply}”</> : null}
          </Typography>
        ) : null}
      </Box>
      {pending && (data.is_owner || mine) ? (
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, px: 2, height: 60, flexShrink: 0, borderTop: `1px solid ${ccTokens.line}` }}>
          {data.is_owner ? (
            <>
              <TextField size="small" placeholder="Reply (optional)" value={reply} onChange={(e) => setReply(e.target.value)}
                inputProps={{ maxLength: 300, 'aria-label': 'Reply' }} sx={{ flex: 1, minWidth: 0 }} />
              <Button color="error" variant="outlined" disabled={busy} onClick={() => void act(() => decideProjectRequest(req.id, false, reply), 'Denied')}
                sx={{ textTransform: 'none', fontWeight: 800 }} data-testid="project-request-deny">
                Deny
              </Button>
              <Button variant="contained" disabled={busy || (req.action !== 'add' && !req.current)}
                onClick={() => void act(() => decideProjectRequest(req.id, true, reply), 'Approved')}
                sx={{ textTransform: 'none', fontWeight: 800 }} data-testid="project-request-approve">
                Approve
              </Button>
            </>
          ) : (
            <>
              <Box sx={{ flex: 1 }} />
              <Button variant="outlined" disabled={busy} onClick={() => void act(() => withdrawProjectRequest(req.id), 'Withdrawn')}
                sx={{ textTransform: 'none', fontWeight: 800 }}>
                Withdraw
              </Button>
            </>
          )}
        </Box>
      ) : null}
    </>
  );
}
