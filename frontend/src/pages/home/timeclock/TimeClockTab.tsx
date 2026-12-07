/**
 * Dash Home > TimeClock (Dash Updates #137, #179; Bill 2026-11-16: "clean and sleek, easy to see and understand at
 * a glance"). One screen, five cards, no switch:
 *
 *   Now          clock in, break, clock out; this week's hours against the limit (the overtime warning)
 *   My schedule  my shifts from today on; Store schedule opens the Schedule page (/people/schedule)
 *   Pay          so far and expected this pay period (hidden until the eye; off payroll sees hours)
 *   Time off     ask, see the answer, withdraw
 *   Past shifts  this pay period, newest first, each with Fix (a time change request); ‹ › step to earlier periods,
 *                and on payroll day (Mon-Tue of a new period, #254) it opens on the period being paid
 *
 * On a desk: Now | My schedule | Pay over Time off, then Past shifts across. On a phone: one column in that order.
 * The store's week is not drawn in here (#239): an old `?view=everyone` link goes to the Schedule page. The band
 * (desk) or the top bar (phone) names the tab.
 */
import { Alert, Box, useMediaQuery, useTheme } from '@mui/material';
import { useQueryClient } from '@tanstack/react-query';
import { useSnackbar } from 'notistack';
import { addDays, format, parseISO } from 'date-fns';
import { useEffect, useState } from 'react';
import { Navigate, useSearchParams } from 'react-router-dom';
import { withdrawScheduleRequest } from '../../../api/schedule.api';
import { TimeChangeDialog } from '../../../components/hr/TimeChangeDialog';
import { FloorPage } from '../../../components/layout/FloorPage';
import { useHoursNag } from '../../../hooks/useHoursNag';
import { usePayrollCheck } from '../../../hooks/usePayrollCheck';
import { useMyPeriod, useWeeklyHoursStatus } from '../../../hooks/useTimeClock';
import { t } from '../../../i18n/routines';
import type { MyPeriodWorked } from '../../../types/hr.types';
import { useTimeClockActions } from '../../hr/useTimeClockActions';
import { AskDialog } from '../../people/ScheduleRequests';
import { errorText } from '../../people/scheduleLayout';
import { isOldScheduleLink, SCHEDULE_PATH } from '../../people/schedulePath';
import { useTimeClockCopy } from './copy';
import { MySchedule, todaysShifts, useMyShifts } from './MySchedule';
import { NowCard } from './NowCard';
import { PastShifts, PayCard, TimeOffCard } from './PeriodCards';

const AREAS = {
  xs: '"now" "sched" "pay" "off" "past"',
  md: '"now sched" "pay off" "past past"',
  lg: '"now sched side" "past past past"',
} as const;
const COLUMNS = {
  xs: 'minmax(0, 1fr)',
  md: 'minmax(0, 1fr) minmax(0, 1fr)',
  lg: 'minmax(300px, 1fr) minmax(0, 1.2fr) minmax(280px, 0.9fr)',
} as const;

export default function TimeClockTab() {
  const [params] = useSearchParams();
  return isOldScheduleLink(params) ? <Navigate to={SCHEDULE_PATH} replace /> : <TimeClockCards />;
}

function TimeClockCards() {
  const [params] = useSearchParams();
  const theme = useTheme();
  const isDesk = useMediaQuery(theme.breakpoints.up('md'));
  const { tc, lang } = useTimeClockCopy();
  const clock = useTimeClockActions();
  const weekly = useWeeklyHoursStatus();
  const nag = useHoursNag();
  const period = useMyPeriod();
  const myShifts = useMyShifts();
  const queryClient = useQueryClient();
  const { enqueueSnackbar } = useSnackbar();
  const [fixing, setFixing] = useState<MyPeriodWorked | null>(null);
  const [asking, setAsking] = useState(false);
  const [busyId, setBusyId] = useState<number | null>(null);
  const data = period.data;
  // Past shifts can show an earlier period (#254): `?period=` a day in it, a step with ‹ ›, or on payroll day the
  // period being paid. Today's period comes from the query above.
  const [picked, setPicked] = useState<string | null>(() => params.get('period'));
  const pastFrom = picked ?? data?.payroll?.date_from ?? null;
  const earlier = Boolean(pastFrom && data && pastFrom < data.date_from);
  const earlierPeriod = useMyPeriod(earlier ? pastFrom : null, earlier);
  const shown = earlier ? earlierPeriod.data : data;
  const { markChecked } = usePayrollCheck();
  const payrollFrom = data?.payroll?.date_from;
  useEffect(() => {
    if (shown && payrollFrom && shown.date_from === payrollFrom) markChecked(payrollFrom);
  }, [shown, payrollFrom, markChecked]);
  const step = (days: number) => {
    if (!shown) return;
    const next = format(addDays(parseISO(shown.date_from), days), 'yyyy-MM-dd');
    setPicked(data && next >= data.date_from ? data.date_from : next);
  };

  const refresh = () => {
    void queryClient.invalidateQueries({ queryKey: ['timeClock', 'myPeriod'] });
    void queryClient.invalidateQueries({ queryKey: ['scheduleRequests'] });
    void queryClient.invalidateQueries({ queryKey: ['scheduleWeek'] });
    void queryClient.invalidateQueries({ queryKey: ['schedule', 'my-week'] });
  };
  const withdraw = async (id: number) => {
    setBusyId(id);
    try {
      await withdrawScheduleRequest(id);
      refresh();
    } catch (err) {
      enqueueSnackbar(errorText(err, tc('couldNot')), { variant: 'error' });
    } finally {
      setBusyId(null);
    }
  };

  const body = (
    <Box data-testid="time-clock-mine" sx={{ display: 'grid', gap: { xs: 1.5, md: 2 }, gridTemplateAreas: AREAS, gridTemplateColumns: COLUMNS, alignItems: 'stretch', minWidth: 0 }}>
      {period.isError && !data ? <Alert severity="error" sx={{ gridColumn: '1 / -1' }}>{tc('couldNotLoad')}</Alert> : null}
      <Box sx={{ gridArea: 'now', minWidth: 0, display: 'grid' }}>
        <NowCard clock={clock} week={weekly.data} nag={nag} period={data} todays={todaysShifts(myShifts.data?.shifts)} />
      </Box>
      <Box sx={{ gridArea: 'sched', minWidth: 0, display: 'grid' }}>
        <MySchedule />
      </Box>
      {/* From 1200 px the two small cards share the third column; below that each takes its own cell. */}
      <Box sx={{ display: { xs: 'contents', lg: 'flex' }, gridArea: { lg: 'side' }, flexDirection: 'column', gap: 2, minWidth: 0 }}>
        <Box sx={{ gridArea: { xs: 'pay', lg: 'auto' }, minWidth: 0, display: 'grid' }}>
          <PayCard period={data} />
        </Box>
        <Box sx={{ gridArea: { xs: 'off', lg: 'auto' }, minWidth: 0, display: 'grid', flex: 1 }}>
          <TimeOffCard period={data} onAsk={() => setAsking(true)} onWithdraw={withdraw} busyId={busyId} />
        </Box>
      </Box>
      <Box sx={{ gridArea: 'past', minWidth: 0 }}>
        <PastShifts period={shown} payrollFrom={payrollFrom ?? null} onStep={step} onFix={setFixing} />
      </Box>
      <TimeChangeDialog entry={fixing} onClose={() => { setFixing(null); refresh(); }} />
      {asking && data ? (
        <AskDialog initial={{ date: data.today }} today={data.today} onClose={() => setAsking(false)} onSent={refresh} />
      ) : null}
    </Box>
  );

  if (isDesk) return <FloorPage title={t('timeClock', lang)}>{body}</FloorPage>;
  return <Box sx={{ px: 2, pt: 2, pb: 3, minWidth: 0 }}>{body}</Box>;
}
