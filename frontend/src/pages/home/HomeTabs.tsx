import { lazy, Suspense } from 'react';
import { LoadingScreen } from '../../components/feedback/LoadingScreen';
import { FloorPage } from '../../components/layout/FloorPage';
import { useInPhoneShell } from '../../components/layout/phoneShell';
import { t } from '../../i18n/routines';
import { useAuth } from '../../hooks/useAuth';
import { MyCalendarView } from './calendar/MyCalendar';
import { ProfileTab } from './ProfileTab';

/*
 * Dash Home tabs beyond Store, TimeClock, Routines and HR (Bill 2026-11-13, .ai/extended/home-and-hr-structure.md). This is the
 * skeleton (step 1): Calendar and Profile get their real pages in later Dash Updates; until then each tab shows
 * the pages that exist today so nothing is lost.
 */

const MessagesPage = lazy(() => import('../messages/MessagesPage'));

function useLang(): 'en' | 'es' {
  const { user } = useAuth();
  return user?.language === 'es' ? 'es' : 'en';
}

/** Calendar: when I work, store events and my meetings, two weeks at a time (pages/home/calendar/MyCalendar.tsx). */
export function CalendarHomeTab() {
  const lang = useLang();
  return (
    <FloorPage title={t('calendarTab', lang)} subtitle="When you work, store events and your meetings">
      <MyCalendarView />
    </FloorPage>
  );
}

export function MessagesHomeTab() {
  const lang = useLang();
  // On a phone the top bar already says Messages (#146).
  const phoneShell = useInPhoneShell();
  return (
    <FloorPage title={t('messagesTab', lang)}>
      <Suspense fallback={<LoadingScreen message="Loading…" />}>
        <MessagesPage hideTitle={phoneShell} />
      </Suspense>
    </FloorPage>
  );
}

/** Profile (#139): my photo, contact, work details and next review (pages/home/ProfileTab.tsx). */
export function ProfileHomeTab() {
  const lang = useLang();
  return (
    <FloorPage title={t('profileTab', lang)}>
      <ProfileTab />
    </FloorPage>
  );
}
