/** Needs attention's count on its sidebar row (Retail V2, 2026-12-24): products, only for who sees the row, errors ignored. */
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { renderHook, waitFor } from '@testing-library/react';
import type { ReactNode } from 'react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { getAttentionCount } from '../api/retail.api';
import { useNavBadgeCounts, useNavBadgeTones } from './useNavBadgeCounts';

const auth = vi.hoisted(() => ({ user: { id: 1, role: 'Employee', is_superuser: false } as object | null }));
vi.mock('./useAuth', () => ({ useAuth: () => ({ user: auth.user }) }));
vi.mock('./useRestorationBench', () => ({ useRestorationPartsOrders: () => ({ data: [] }) }));
vi.mock('./useWebStore', () => ({ useNeedsReplyCount: () => 0 }));
vi.mock('./useMyWork', () => ({ useMyWork: () => ({ work: { count: 0 } }) }));
vi.mock('../pages/hr/inbox/useHrInbox', () => ({ useHrInbox: () => ({ waiting: [] }) }));
vi.mock('../api/retail.api', () => ({ getAttentionCount: vi.fn() }));

const count = vi.mocked(getAttentionCount);

function badges(options: { onlineSales: boolean; attention?: boolean }) {
  // The app's own default is one retry (main.tsx); the hook turns it off itself.
  const client = new QueryClient({ defaultOptions: { queries: { retry: 1, retryDelay: 1 } } });
  const wrapper = ({ children }: { children: ReactNode }) => <QueryClientProvider client={client}>{children}</QueryClientProvider>;
  return renderHook(() => useNavBadgeCounts(options), { wrapper });
}

describe('useNavBadgeCounts: Needs attention', () => {
  beforeEach(() => {
    auth.user = { id: 1, role: 'Employee', is_superuser: false };
    count.mockReset();
  });

  it('counts products, not units, in grey', async () => {
    count.mockResolvedValue({ units: 29_812, products: 7512 });
    const { result } = badges({ onlineSales: false, attention: true });
    await waitFor(() => expect(result.current).toEqual({ needsAttention: 7512 }));
    expect(renderHook(() => useNavBadgeTones()).result.current.needsAttention).toBe('grey');
  });

  it('asks nothing for someone who does not see the row (the phone bars, or no Inventory), or is signed out', () => {
    badges({ onlineSales: false });
    badges({ onlineSales: false, attention: false });
    auth.user = null;
    badges({ onlineSales: false, attention: true });
    expect(count).not.toHaveBeenCalled();
  });

  it('shows no count when the call fails, and does not ask twice', async () => {
    count.mockRejectedValue(new Error('500'));
    const { result } = badges({ onlineSales: false, attention: true });
    await waitFor(() => expect(count).toHaveBeenCalledTimes(1));
    await new Promise((resolve) => setTimeout(resolve, 50));
    expect(count).toHaveBeenCalledTimes(1);
    expect(result.current).toEqual({});
  });
});
