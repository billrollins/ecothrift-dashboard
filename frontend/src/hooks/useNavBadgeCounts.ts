import { useMemo } from 'react';
import { useQuery } from '@tanstack/react-query';
import { getAttentionCount } from '../api/retail.api';
import { canAccess } from '../auth/access';
import { partsNavWaitingCount } from '../pages/restoration/parts/partsBoard';
import { useAuth } from './useAuth';
import { useRestorationPartsOrders } from './useRestorationBench';
import { useNeedsReplyCount } from './useWebStore';
import type { NavBadgeTone } from '../navigation/NavWaitingBadge';
import { useMyWork } from './useMyWork';
import { useHrInbox } from '../pages/hr/inbox/useHrInbox';

function useRestorationPartsWaitingCount(enabled: boolean): number {
  // Same live list the command center writes on approve / deny / file, so the
  // sidebar badge drops as soon as the last waiting order leaves that cache.
  const live = useRestorationPartsOrders({
    bucket: 'live',
    enabled,
    refetchInterval: 30_000,
  });
  return partsNavWaitingCount(live.data ?? []);
}

const ATTENTION_REFRESH_MS = 10 * 60_000;

/** Products on Retail's Needs attention list. A plain number, so a failed call just leaves the row without one. */
function useAttentionCount(enabled: boolean): number {
  const { data } = useQuery({
    queryKey: ['retail', 'attention', 'count'],
    queryFn: getAttentionCount,
    enabled,
    staleTime: ATTENTION_REFRESH_MS,
    refetchInterval: ATTENTION_REFRESH_MS,
    retry: false,
  });
  return data?.products ?? 0;
}

/**
 * Counts to show on sidebar rows, keyed by nav item id.
 *
 * The sidebar stays generic: it renders whatever ids appear here, so a new
 * badge needs no navigation changes. Domain knowledge (which queue is worth
 * interrupting someone for) lives in this hook - Online Sales badges threads
 * where staff owes the next action (`needs_reply`).
 */
export function useNavBadgeCounts(options: {
  onlineSales: boolean;
  /** Count Needs attention: the sidebar, for someone who sees its row (the phone bars do not list it). */
  attention?: boolean;
}): Record<string, number> {
  const { user } = useAuth();
  const nextAction = useNeedsReplyCount({ enabled: options.onlineSales });
  const partsWaiting = useRestorationPartsWaitingCount(canAccess(user, ['restoration.parts:approve', 'restoration:full']));
  // Routines live on Today: the badge is the same "to do today" count Today shows
  // (useMyWork), never a separately computed number.
  const { work } = useMyWork();
  const routinesWaiting = work.count;
  // HR > Requests (#140): what waits on this manager or the owner. Staff answer nothing, so nothing is asked for.
  const hrWaiting = useHrInbox().waiting.length;
  const attention = useAttentionCount(Boolean(user && options.attention));

  return useMemo(() => {
    const counts: Record<string, number> = {};
    if (nextAction > 0) counts.onlineSalesCustomers = nextAction;
    if (partsWaiting > 0) counts.restorationPartsRequests = partsWaiting;
    if (routinesWaiting > 0) counts.today = routinesWaiting;
    if (hrWaiting > 0) counts.hrInbox = hrWaiting;
    if (attention > 0) counts.needsAttention = attention;
    return counts;
  }, [nextAction, partsWaiting, routinesWaiting, hrWaiting, attention]);
}

const BADGE_TONES: Record<string, NavBadgeTone> = { today: 'grey', needsAttention: 'grey' };

/**
 * Badge colour per nav id; red when not listed. The Today badge is a plain count of
 * everything due today, so it stays neutral grey, and so does Needs attention (thousands of products on a normal
 * day). Urgency colour lives on the nag icon only.
 */
export function useNavBadgeTones(): Record<string, NavBadgeTone> {
  return BADGE_TONES;
}
