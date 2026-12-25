import { useQuery } from '@tanstack/react-query';
import { fetchBuyingNags } from '../api/buying.api';
import { canAccess } from '../auth/access';
import type { BuyingNags } from '../types/buying.types';
import { useAuth } from './useAuth';

export const NO_BUYING_NAGS: BuyingNags = { ending: [], buy_now: [], unrecorded: [], count: 0, tone: 'none' };

/**
 * The buyer's nags (whoever may purchase: they bid). Read every minute, also while this tab is in the background: the
 * five-minute alarm (`useBuyingAlarm`) hangs on it, and reading it has the server price his last-minute lots again.
 */
export function useBuyingNags(): BuyingNags {
  const { user } = useAuth();
  const buyer = canAccess(user, ['buying.purchase', 'buying:full']);
  const query = useQuery({
    queryKey: ['buying', 'nags'],
    queryFn: fetchBuyingNags,
    enabled: buyer,
    refetchInterval: 60_000,
    refetchIntervalInBackground: true,
    staleTime: 30_000,
  });
  return (buyer && query.data) || NO_BUYING_NAGS;
}
