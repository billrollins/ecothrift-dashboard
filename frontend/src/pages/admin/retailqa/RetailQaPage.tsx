import { addDays, format, parseISO } from 'date-fns';
import { useEffect, useMemo, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useSnackbar } from 'notistack';
import type { QaDayTile, QaJob, QaResolveKind } from '../../../api/routines.api';
import { LoadingScreen } from '../../../components/feedback/LoadingScreen';
import { canAccess } from '../../../auth/access';
import { useAuth } from '../../../hooks/useAuth';
import { useRoutineAssignees } from '../../../hooks/useRoutines';
import {
  useAssignQaBoard,
  useQaCallIn,
  useQaExclude,
  useQaLeftEarly,
  useQaNudge,
  useQaOverride,
  useQaPeople,
  useQaResolve,
  useQaSpots,
  useQaToday,
  useQaWeek,
  useUndoQaCallIn,
} from '../../../hooks/useRetailQa';
import { isoWeekKey, shiftWeek, weekMonday } from '../routines/gradeWeek';
import { displayName, shortName, type BoardIssue } from './commandCenter';
import { qaStatusWord } from './qaStatus';
import { commandKeyAction } from './commandKeys';
import { CommandHeader } from './CommandHeader';
import { IssuesBar } from './IssuesBar';
import { RoutinesCard } from './RoutinesCard';
import { RotationCard } from './RotationCard';
import { ScheduleCard } from './ScheduleCard';
import { NudgePopover } from './NudgePopover';
import { ScoreDialog } from './ScoreDialog';
import { SummaryDialogs } from './SummaryDialogs';
import { TagErrorsDialog, useTagErrorSummary } from './TagErrorsPanel';
import { WeekRoutinesModal } from './WeekRoutinesModal';
import './commandCenter.css';

export default function RetailQaPage() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { enqueueSnackbar } = useSnackbar();
  const [params, setParams] = useSearchParams();
  const today = useMemo(() => format(new Date(), 'yyyy-MM-dd'), []);
  const asked = params.get('day');
  const date = asked && !Number.isNaN(Date.parse(asked)) ? asked : today;
  const week = params.get('week') || isoWeekKey(new Date(`${date}T12:00:00`));
  const weekQuery = useQaWeek(week);
  const todayQuery = useQaToday(date);
  const peopleQuery = useQaPeople(week);
  const spotsQuery = useQaSpots({ week });
  const tagErrorsQuery = useTagErrorSummary(week);
  const assignees = useRoutineAssignees();
  const assign = useAssignQaBoard();
  const callIn = useQaCallIn();
  const undoCallIn = useUndoQaCallIn();
  const leftEarly = useQaLeftEarly();
  const exclude = useQaExclude();
  const override = useQaOverride();
  const nudge = useQaNudge();
  const resolve = useQaResolve();
  const [nudgeTarget, setNudgeTarget] = useState<{ runId: number; anchor: HTMLElement } | null>(null);
  const [nudgeStamp, setNudgeStamp] = useState<Record<number, string>>({});
  const data = weekQuery.data;
  const board = todayQuery.data;

  const [weekOpen, setWeekOpen] = useState(false);
  const [scoreOpen, setScoreOpen] = useState(false);
  const [summary, setSummary] = useState<'spot' | 'cross' | 'people' | 'tags' | null>(null);

  const tiles = useMemo(
    () => (data?.tiles?.length ? data.tiles : fallbackTiles(week, today, data?.cross_check_due)),
    [data, week, today],
  );

  function setDay(next: string, nextWeek?: string) {
    const search = new URLSearchParams(params);
    search.set('week', nextWeek || isoWeekKey(new Date(`${next}T12:00:00`)));
    search.set('day', next);
    setParams(search);
  }

  function moveWeek(delta: number) {
    const nextWeek = shiftWeek(week, delta);
    const monday = weekMonday(nextWeek);
    const selected = new Date(`${date}T12:00:00`);
    const offset = (selected.getDay() + 6) % 7;
    setDay(format(addDays(monday, offset), 'yyyy-MM-dd'), nextWeek);
  }

  async function markCalledIn(personId: number) {
    try {
      await callIn.mutateAsync({ user: personId, date });
      enqueueSnackbar('Called in');
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      enqueueSnackbar(typeof detail === 'string' ? detail : 'Could not mark called in', { variant: 'error' });
    }
  }

  async function clearCalledIn(personId: number) {
    const row = (board?.staff ?? []).find((item) => item.id === personId);
    if (!row?.call_in_id) return;
    try {
      await undoCallIn.mutateAsync(row.call_in_id);
      enqueueSnackbar('Call-in cleared');
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      enqueueSnackbar(typeof detail === 'string' ? detail : 'Could not clear that call-in', { variant: 'error' });
    }
  }

  async function markLeftEarly(personId: number) {
    try {
      await leftEarly.mutateAsync({ user: personId, date });
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      enqueueSnackbar(typeof detail === 'string' ? detail : 'Could not mark left early', { variant: 'error' });
    }
  }

  async function removeFromToday(personId: number) {
    try {
      await exclude.mutateAsync({ user: personId, date });
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      enqueueSnackbar(typeof detail === 'string' ? detail : 'Could not remove that person', { variant: 'error' });
    }
  }

  async function addPerson(input: { user: number; shift: number; time_in: string; time_out: string }) {
    try {
      await override.mutateAsync({ ...input, date });
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      enqueueSnackbar(typeof detail === 'string' ? detail : 'Could not add that person', { variant: 'error' });
    }
  }

  function nudgePerson(personId: number) {
    const owned = (board?.jobs ?? []).filter((job) => job.owner?.id === personId && job.run_id && job.status !== 'Done');
    const anchor = document.getElementById('schedRows') || document.body;
    if (!owned.length) {
      enqueueSnackbar('No open routine to nudge', { variant: 'info' });
      return;
    }
    if (owned.length === 1) {
      setNudgeTarget({ runId: owned[0].run_id as number, anchor });
      return;
    }
    void Promise.all(owned.map((job) => copyNudge(job.run_id as number))).catch(() => undefined);
  }

  async function copyNudge(runId: number) {
    const job = (board?.jobs ?? []).find((row) => row.run_id === runId);
    const text = job
      ? `${displayName(job.title, 'routine')} is ${job.status.toLowerCase()}${job.due_label ? `. ${job.due_label}` : ''}.`
      : 'Please finish this routine.';
    try {
      await navigator.clipboard.writeText(text);
      await nudge.mutateAsync({ run: runId, message: text });
      setNudgeStamp((prev) => ({ ...prev, [runId]: format(new Date(), 'HH:mm') }));
      setNudgeTarget(null);
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      enqueueSnackbar(typeof detail === 'string' ? detail : 'Could not copy that nudge', { variant: 'error' });
    }
  }

  function runnerReturn(runId: number) {
    const back = `/admin/retail-qa?week=${encodeURIComponent(week)}&day=${encodeURIComponent(date)}`;
    navigate(`/routines/run/${runId}?return=${encodeURIComponent(back)}`);
  }

  async function assignIssue(row: BoardIssue, userId: number) {
    try {
      if (row.assign_kind === 'cross_checker' && row.section_id) {
        await assign.mutateAsync({
          date, kind: 'cross_checker', section: row.section_id, user: userId,
        });
      } else if (row.assign_kind === 'cover' && row.section_id) {
        await assign.mutateAsync({
          date, kind: 'cover_section', section: row.section_id, user: userId,
        });
      } else if (row.assign_kind === 'owner' && row.section_id) {
        await assign.mutateAsync({
          date, kind: 'owner', section: row.section_id, user: userId,
        });
      } else if (row.run_id) {
        await assign.mutateAsync({
          date, kind: 'run', run: row.run_id, user: userId,
        });
      }
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      enqueueSnackbar(typeof detail === 'string' ? detail : 'Could not assign that routine', { variant: 'error' });
    }
  }

  async function unblockCross(sectionId: number) {
    try {
      await assign.mutateAsync({ date, kind: 'unblock_cross', section: sectionId });
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      enqueueSnackbar(typeof detail === 'string' ? detail : 'Could not unblock that cross-check', { variant: 'error' });
    }
  }

  async function resolveRun(target: { runId?: number | null; key?: string | null; sectionId?: number | null }, kind: QaResolveKind) {
    try {
      await resolve.mutateAsync({ ...target, date, kind });
      enqueueSnackbar(kind === 'done' ? 'Marked done' : 'Forgiven');
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      enqueueSnackbar(typeof detail === 'string' ? detail : 'Could not clear that routine', { variant: 'error' });
    }
  }

  async function assignJob(job: { group: string; run_id: number | null; section_id: number | null }, userId: number | '') {
    try {
      if (job.group === 'section' && job.section_id) {
        await assign.mutateAsync({
          date, kind: 'owner', section: job.section_id, user: userId === '' ? null : userId,
        });
      } else if (job.run_id) {
        await assign.mutateAsync({
          date, kind: 'run', run: job.run_id, user: userId === '' ? null : userId,
        });
      }
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      enqueueSnackbar(typeof detail === 'string' ? detail : 'Could not assign that routine', { variant: 'error' });
    }
  }

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      const action = commandKeyAction(event);
      if (!action) return;
      if (action.type === 'escape') {
        setWeekOpen(false);
        setScoreOpen(false);
        setSummary(null);
        return;
      }
      if (weekOpen || scoreOpen || summary) return;
      if (action.type === 'week') moveWeek(action.delta);
      if (action.type === 'day' && tiles[action.index]) setDay(tiles[action.index].date, week);
    }
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [tiles, week, date, weekOpen, scoreOpen, summary]);

  if (weekQuery.isLoading && !data) return <LoadingScreen message="Loading Command Center..." />;

  const issues = (board?.issues ?? []).map((row) => (
    row.run_id && nudgeStamp[row.run_id] ? { ...row, nudged_at: nudgeStamp[row.run_id] } : row
  ));
  const weekNumber = week.includes('-W') ? `Week ${Number(week.split('-W')[1])}` : week;
  const jobs = (board?.jobs ?? []).map((row) => (
    row.run_id && nudgeStamp[row.run_id] ? { ...row, nudged_at: nudgeStamp[row.run_id] } : row
  ));
  const staff = board?.staff ?? [];
  const workers = staff
    .filter((row) => {
      const word = qaStatusWord(row.status);
      return word === 'Expected' || word === 'Late' || word === 'In';
    })
    .map((row) => ({ id: row.id, name: row.name }));
  // Superusers clear missed routines; nobody nudges on a past day (owner, 2026-10-08).
  const superuser = canAccess(user, ['retail_qa:owner', 'admin:full']);
  // A section row clears only its aisle; other rows clear their run, or the day's routine when it has no run.
  const resolveJob = superuser
    ? (job: QaJob, kind: QaResolveKind) => void resolveRun(
      { runId: job.group === 'section' ? null : job.run_id, key: job.key, sectionId: job.section_id }, kind,
    )
    : undefined;
  const resolveIssue = superuser
    ? (row: BoardIssue, kind: QaResolveKind) => void resolveRun(
      { runId: row.section_id ? null : row.run_id, key: row.routine_key, sectionId: row.section_id }, kind,
    )
    : undefined;
  const resolveWeekRun = superuser
    ? (runId: number, kind: QaResolveKind) => void resolveRun({ runId }, kind)
    : undefined;
  const canNudge = date >= today;
  const closedLabel = board && !(board.graded ?? board.open)
    ? (board.closed_label || 'Store closed')
    : null;

  return (
    <div className="cc-page">
      <CommandHeader
        store={board?.store || data?.store || 'Eco-Thrift'}
        openToday={data?.open_today ?? Boolean(board?.open)}
        week={week}
        weekNumber={weekNumber}
        date={date}
        today={today}
        tiles={tiles}
        weekLetter={data?.letter ?? null}
        weekThirds={data?.thirds ?? { doing: null, owner: null, cross: null }}
        projectedLetter={data?.projected?.letter}
        weekData={data}
        board={board}
        tagErrors={tagErrorsQuery.data}
        summary={summary}
        onSummary={setSummary}
        onScore={() => setScoreOpen(true)}
        onMoveWeek={moveWeek}
        onSelectDay={(next) => setDay(next, week)}
      />
      {superuser && data?.spot_walks?.warning ? (
        <div className="walk-nag" role="alert">
          <b>WARNING</b>
          <span>
            {data.spot_walks.warning}. Goal is {data.spot_walks.goal}. The grade leaves missing walks out, so only you see this.
          </span>
        </div>
      ) : null}
      {date !== today ? (
        <div className="not-today">
          <span>Viewing {format(parseISO(date), 'EEE MMM d')}. You are not on today.</span>
          <button type="button" onClick={() => setDay(today)}>Back to today</button>
        </div>
      ) : null}
      <div className="body">
        <ScheduleCard
            date={date}
            staff={staff}
            off={board?.off}
            people={assignees.data ?? []}
            onCallIn={(id) => void markCalledIn(id)}
            onClearCallIn={(id) => void clearCalledIn(id)}
            onLeftEarly={(id) => void markLeftEarly(id)}
            onRemove={(id) => void removeFromToday(id)}
            onNudgePerson={nudgePerson}
            onAddPerson={(input) => void addPerson(input)}
            closedLabel={closedLabel}
          />
        <main className="col-right">
          <IssuesBar
            issues={issues}
            staff={staff}
            jobs={jobs}
            workers={workers}
            onCallIn={(id) => void markCalledIn(id)}
            onAssign={(row, userId) => void assignIssue(row, userId)}
            onUnblock={(runId) => {
              const issue = issues.find((row) => row.run_id === runId);
              if (issue?.section_id) void unblockCross(issue.section_id);
            }}
            onNudge={(id, el) => setNudgeTarget({ runId: id, anchor: el })}
            onOpenCross={() => setSummary('cross')}
            onDoSpot={() => board?.spot?.run_id && runnerReturn(board.spot.run_id)}
            onOpenShifts={() => navigate('/admin/shifts')}
            onRemove={(id) => void removeFromToday(id)}
            onResolve={resolveIssue}
            canNudge={canNudge}
            closedLabel={closedLabel}
          />
          <RoutinesCard
            date={date}
            jobs={jobs}
            people={assignees.data ?? []}
            onAssign={(job, userId) => void assignJob(job, userId)}
            onNudge={(id, el) => setNudgeTarget({ runId: id, anchor: el })}
            onResolve={resolveJob}
            canNudge={canNudge}
            onWeekView={() => setWeekOpen(true)}
            closedLabel={closedLabel}
          />
          <RotationCard />
        </main>
      </div>
      <SummaryDialogs
        open={summary === 'tags' ? null : summary}
        onClose={() => setSummary(null)}
        week={week}
        today={today}
        tiles={tiles}
        board={board}
        weekData={data}
        spots={spotsQuery.data?.spots ?? []}
        people={peopleQuery.data?.people ?? []}
        onDoSpot={() => board?.spot?.run_id && runnerReturn(board.spot.run_id)}
        onOpenRun={(runId) => runnerReturn(runId)}
        workers={workers}
        canEdit={date === today}
        onAssignChecker={(sectionId, userId) => void assignIssue({
          id: '',
          severity: 'amber',
          sentence: '',
          action: 'reassign',
          person_id: null,
          run_id: null,
          section_id: sectionId,
          assign_kind: 'cross_checker',
          exclude_user_id: null,
          can_act: true,
          icon: 'alert',
          nudged_at: null,
        }, userId)}
        onUnblock={(sectionId) => void unblockCross(sectionId)}
      />
      <ScoreDialog
        open={scoreOpen}
        onClose={() => setScoreOpen(false)}
        weekNumber={weekNumber}
        weekLetter={data?.letter ?? null}
        projectedLetter={data?.projected?.letter}
        weekThirds={data?.thirds ?? { doing: null, owner: null, cross: null }}
        weekItems={Array.isArray(data?.score_items) ? data.score_items : board?.score_items?.week ?? []}
        dayItems={board?.score_items?.day ?? []}
        tiles={tiles}
        weekData={data}
        board={board}
        posOnTask={data?.pos_on_task || board?.pos_on_task}
      />
      <NudgePopover
        anchor={nudgeTarget?.anchor ?? null}
        owner={shortName((jobs.find((row) => row.run_id === nudgeTarget?.runId)?.owner?.name) || 'Owner')}
        message={(() => {
          const job = jobs.find((row) => row.run_id === nudgeTarget?.runId);
          return job
            ? `${displayName(job.title, 'routine')} is ${job.status.toLowerCase()}${job.due_label ? `. ${job.due_label}` : ''}.`
            : 'Please finish this routine.';
        })()}
        onCopy={() => nudgeTarget && void copyNudge(nudgeTarget.runId)}
        onClose={() => setNudgeTarget(null)}
      />
      <TagErrorsDialog
        open={summary === 'tags'}
        onClose={() => setSummary(null)}
        week={week}
        summary={tagErrorsQuery.data}
        failed={tagErrorsQuery.isError}
      />
      <WeekRoutinesModal open={weekOpen} onClose={() => setWeekOpen(false)} week={week} onResolve={resolveWeekRun} />
    </div>
  );
}

function fallbackTiles(week: string, today: string, due?: string | null): QaDayTile[] {
  const monday = weekMonday(week);
  return Array.from({ length: 7 }, (_, i) => {
    const day = addDays(monday, i);
    const iso = format(day, 'yyyy-MM-dd');
    return {
      date: iso,
      weekday: format(day, 'EEE'),
      open: true,
      graded: true,
      letter: null,
      projected_letter: null,
      doing: null,
      spot: null,
      cross: due && iso >= due ? null : null,
      is_today: iso === today,
      is_future: iso > today,
    };
  });
}
