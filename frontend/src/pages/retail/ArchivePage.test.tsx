import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { RETAIL_ARCHIVE } from '../../navigation/retailArchive';
import ArchivePage from './ArchivePage';

type TestUser = { id: number; role: string; is_superuser: boolean; access?: string[] };
const auth = vi.hoisted(() => ({ user: null as TestUser | null }));
vi.mock('../../hooks/useAuth', () => ({ useAuth: () => ({ user: auth.user }) }));

/** What the page shows this person: each section with its rows as "name -> address". */
function archiveOf(user: Partial<TestUser>) {
  auth.user = { id: 1, role: 'Employee', is_superuser: false, ...user };
  const view = render(<MemoryRouter initialEntries={['/retail/archive']}><ArchivePage /></MemoryRouter>);
  const shown = screen.queryAllByRole('heading', { level: 2 }).map((heading) => [
    heading.textContent,
    ...Array.from(heading.closest('.MuiCard-root')!.querySelectorAll('a')).map(
      (a) => `${a.querySelector('.MuiListItemText-primary')?.textContent} -> ${a.getAttribute('href')}`,
    ),
  ]);
  view.unmount();
  return shown;
}

describe('Retail > Archive (Bill 2026-12-24)', () => {
  it('shows the owner every page that left the menu, each at its own address', () => {
    expect(archiveOf({ role: 'Admin', is_superuser: true })).toEqual([
      ['Counting', 'Run count -> /inventory/count', 'Inventories -> /inventory/inventories', 'PR Fix-it -> /inventory/pr-fixit'],
      [
        'Prices', 'Pricing standards -> /inventory/pricing-standards', 'Price calculator -> /thrift-plus?tab=calculator',
        'Overstock -> /thrift-plus?tab=overstock', 'Floor stock -> /thrift-plus?tab=floor',
      ],
      ['Numbers', 'Review -> /inventory/review'],
      ['Printing', 'Printables -> /pos/printables'],
    ]);
  });

  it('shows a Manager the same less Thrift+, and an Employee no empty section', () => {
    const [counting, prices] = archiveOf({ role: 'Manager' });
    expect(counting).toHaveLength(4);
    expect(prices).toEqual(['Prices', 'Pricing standards -> /inventory/pricing-standards']);
    expect(archiveOf({})).toEqual([
      ['Counting', 'Run count -> /inventory/count', 'PR Fix-it -> /inventory/pr-fixit'],
      ['Numbers', 'Review -> /inventory/review'],
      ['Printing', 'Printables -> /pos/printables'],
    ]);
  });

  it('goes by the permission dials: the Thrift+ tabs for whoever may open Thrift+, nothing for nobody', () => {
    expect(archiveOf({ access: ['thriftplus:owner'] })).toEqual([
      ['Prices', 'Price calculator -> /thrift-plus?tab=calculator', 'Overstock -> /thrift-plus?tab=overstock', 'Floor stock -> /thrift-plus?tab=floor'],
    ]);
    expect(archiveOf({ access: [] })).toEqual([]);
    render(<MemoryRouter><ArchivePage /></MemoryRouter>);
    expect(screen.getByText('Nothing here for you')).toBeInTheDocument();
  });

  it('says what each was in five words at most', () => {
    for (const { pages } of RETAIL_ARCHIVE) {
      for (const page of pages) expect(page.was.split(' ').length, page.was).toBeLessThanOrEqual(5);
    }
  });
});
