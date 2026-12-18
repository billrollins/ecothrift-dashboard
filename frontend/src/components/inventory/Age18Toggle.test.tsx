import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import type { ReactNode } from 'react';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { Age18Toggle } from './Age18Toggle';

const api = vi.hoisted(() => ({ getAge18: vi.fn(), setAge18: vi.fn() }));
vi.mock('../../api/age18.api', () => api);

const wrap = (ui: ReactNode) =>
  render(<QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>{ui}</QueryClientProvider>);
const pressed = () => screen.getByTestId('age18-toggle').getAttribute('aria-pressed');

describe('the 18+ switch (#327)', () => {
  beforeEach(() => {
    api.getAge18.mockReset();
    api.setAge18.mockReset();
  });

  it('reads a known product and a tap saves at once', async () => {
    api.getAge18.mockResolvedValue({ age_18: false });
    api.setAge18.mockResolvedValue({ age_18: true });
    wrap(<Age18Toggle productId={7} processingRowId={3} />);
    await waitFor(() => expect(screen.getByTestId('age18-toggle')).not.toHaveProperty('disabled', true));
    expect(pressed()).toBe('false');
    fireEvent.click(screen.getByTestId('age18-toggle'));
    await waitFor(() => expect(pressed()).toBe('true'));
    expect(api.setAge18).toHaveBeenCalledWith({ productId: 7, processingRowId: 3, on: true });
  });

  it('with no product yet it only tells the form', () => {
    const onChange = vi.fn();
    wrap(<Age18Toggle value={false} onChange={onChange} />);
    fireEvent.click(screen.getByTestId('age18-toggle'));
    expect(onChange).toHaveBeenCalledWith(true);
    expect(api.getAge18).not.toHaveBeenCalled();
    expect(api.setAge18).not.toHaveBeenCalled();
  });
});
