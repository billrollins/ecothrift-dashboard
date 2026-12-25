import { ThemeProvider, createTheme } from '@mui/material/styles';
import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter, useNavigate } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { Sidebar } from './Sidebar';

const auth = vi.hoisted(() => ({
  role: 'Admin' as 'Employee' | 'Manager' | 'Admin',
  superuser: true,
  /** Their department's "Starts in" workspace; null = no employee profile. */
  departmentStart: null as string | null,
  registerComputer: false,
}));

vi.mock('../../contexts/AuthContext', () => ({
  useAuth: () => ({
    user: {
      id: 1,
      role: auth.role,
      is_superuser: auth.superuser,
      language: 'en',
      employee: auth.departmentStart == null ? null : { department_start_workspace: auth.departmentStart },
    },
  }),
}));
const badges = vi.hoisted(() => ({
  counts: {} as Record<string, number>,
  asked: [] as { onlineSales: boolean; attention?: boolean }[],
}));
vi.mock('../../hooks/useNavBadgeCounts', () => ({
  useNavBadgeCounts: (options: { onlineSales: boolean; attention?: boolean }) => {
    badges.asked.push(options);
    return badges.counts;
  },
  useNavBadgeTones: () => ({ needsAttention: 'grey' }),
}));
vi.mock('../../hooks/useDeviceConfig', () => ({
  isRegisterDevice: () => auth.registerComputer,
}));

function renderSidebar(path = '/buying/auctions') {
  return render(
    <ThemeProvider theme={createTheme()}>
      <MemoryRouter initialEntries={[path]}>
        <Sidebar />
      </MemoryRouter>
    </ThemeProvider>,
  );
}

describe('Sidebar (the workspace you are in)', () => {
  beforeEach(() => {
    auth.role = 'Admin';
    auth.superuser = true;
    auth.departmentStart = null;
    auth.registerComputer = false;
    localStorage.clear();
  });

  it('has no Essentials group: Dashboard, Owner and Reports are not sidebar links', () => {
    renderSidebar();
    for (const name of ['Dashboard', 'Owner', 'Reports']) {
      expect(screen.queryByRole('button', { name })).not.toBeInTheDocument();
    }
  });

  it('puts Supplies in the Admin workspace, which opens when its page is entered by URL', () => {
    renderSidebar('/supplies');
    expect(screen.getAllByText('Supplies').length).toBeGreaterThan(0);
  });

  it('does not offer an Employee the Admin workspace, so no Supplies row', () => {
    auth.role = 'Employee';
    auth.superuser = false;
    renderSidebar('/buying/auctions');
    expect(screen.queryByText('Supplies')).not.toBeInTheDocument();
  });
});

/** Retail V2 (Bill 2026-12-24, "so it's not such a mess in there"). */
describe('Sidebar: the Retail workspace in its parts', () => {
  const RETAIL = '/pos/terminal';
  /** Captions and rows as they read down the panel. */
  const reads = () => {
    const panel = screen.getByText('Transactions').closest('.MuiList-root')!;
    return Array.from(panel.children).filter((el) => !el.hasAttribute('aria-hidden')).map((el) => el.textContent);
  };

  beforeEach(() => {
    auth.role = 'Employee';
    auth.superuser = false;
    auth.departmentStart = null;
    auth.registerComputer = false;
    badges.counts = {};
    badges.asked = [];
    localStorage.clear();
  });

  it('shows an Employee Register and Floor, and no Managers caption', () => {
    renderSidebar(RETAIL);
    expect(reads()).toEqual([
      'Register', // the caption
      'Register', 'Transactions', 'Drawers', 'Thrift+ Staff',
      'Floor',
      'Needs attention', 'Quick reprice', 'THE BINS', 'Search', 'Tag errors',
      'Test terminal', 'Archive',
    ]);
  });

  it('shows the owner the Managers part between the floor and the line', () => {
    auth.role = 'Admin';
    auth.superuser = true;
    renderSidebar(RETAIL);
    expect(reads()).toEqual([
      'Register',
      'Register', 'Transactions', 'Customers', 'Drawers', 'Thrift+ Staff',
      'Floor',
      'Needs attention', 'Quick reprice', 'THE BINS', 'Search', 'Tag errors',
      'Managers',
      'Command Center', 'Cash Drops', 'Thrift+', 'POS setup',
      'Test terminal', 'Archive',
    ]);
  });

  it('puts the number of products on Needs attention, and none on the workspace', () => {
    badges.counts = { needsAttention: 7512 };
    renderSidebar(RETAIL);
    expect(badges.asked[0]).toEqual({ onlineSales: false, attention: true });
    expect(screen.getByRole('button', { name: /^Needs attention/ })).toHaveTextContent('7,512');
    fireEvent.click(screen.getByRole('button', { name: /^Workspace, / }));
    expect(screen.getByRole('menuitemradio', { name: 'Retail' })).toBeInTheDocument(); // no "7512 waiting"
  });

  it('keeps you in your workspace when it lists the page a link opens', () => {
    const remembered = 'ecothrift.navC.workspace.v1.1';
    const openOn = (name: string) => screen.getByRole('button', { name: `Workspace, ${name}` });
    const plain = renderSidebar('/inventory/search');
    expect(openOn('Retail')).toBeInTheDocument(); // Search's home
    plain.unmount();
    localStorage.setItem(remembered, 'processing');
    const processing = renderSidebar('/inventory/search');
    expect(openOn('Processing')).toBeInTheDocument();
    processing.unmount();
    localStorage.setItem(remembered, 'storeSales');
    renderSidebar('/processing/bins');
    expect(openOn('Retail')).toBeInTheDocument();
  });

  it('follows its own tab, not the workspace another tab picked since', () => {
    localStorage.setItem('ecothrift.navC.workspace.v1.1', 'processing');
    function OpenSearch() {
      const navigate = useNavigate();
      return <button type="button" onClick={() => navigate('/inventory/search?q=ITM0000011')}>Item link</button>;
    }
    render(
      <ThemeProvider theme={createTheme()}>
        <MemoryRouter initialEntries={['/inventory/processing']}>
          <Sidebar />
          <OpenSearch />
        </MemoryRouter>
      </ThemeProvider>,
    );
    expect(screen.getByRole('button', { name: 'Workspace, Processing' })).toBeInTheDocument();
    localStorage.setItem('ecothrift.navC.workspace.v1.1', 'storeSales'); // the other tab
    fireEvent.click(screen.getByRole('button', { name: 'Item link' }));
    expect(screen.getByRole('button', { name: 'Workspace, Processing' })).toBeInTheDocument();
  });

  it('leaves the other workspaces as they were: no caption over their first pages', () => {
    renderSidebar('/inventory/processing');
    const rows = Array.from(screen.getByText('Receiving').closest('.MuiList-root')!.children).map((el) => el.textContent);
    expect(rows[0]).toBe('Receiving');
    expect(rows).toContain('In progress');
    expect(rows.slice(-2)).toEqual(['Restoration', 'Search']);
  });
});

/** #86 (Bill 2026-11-10): "by default have users workspace default to their department". */
describe('Sidebar: where the menu starts with nothing remembered', () => {
  const REMEMBERED = 'ecothrift.navC.workspace.v1.1';
  // A page in no workspace, so the address does not pick the workspace.
  const HOME = '/';
  const openOn = (name: string) => screen.getByRole('button', { name: `Workspace, ${name}` });

  beforeEach(() => {
    auth.role = 'Employee';
    auth.superuser = false;
    auth.departmentStart = null;
    auth.registerComputer = false;
    localStorage.clear();
  });

  it("opens on the department's workspace, and remembers it", () => {
    auth.departmentStart = 'processing';
    renderSidebar(HOME);
    expect(openOn('Processing')).toBeInTheDocument();
    expect(screen.getByText('Receiving')).toBeInTheDocument();
    expect(localStorage.getItem(REMEMBERED)).toBe('processing');
  });

  it('opens a register computer on Retail, whatever the department', () => {
    auth.departmentStart = 'processing';
    auth.registerComputer = true;
    renderSidebar(HOME);
    expect(openOn('Retail')).toBeInTheDocument();
  });

  it('opens on Buying when the department sets none, or there is no department', () => {
    auth.departmentStart = '';
    const first = renderSidebar(HOME);
    expect(openOn('Buying')).toBeInTheDocument();
    first.unmount();
    localStorage.clear();
    auth.departmentStart = null;
    renderSidebar(HOME);
    expect(openOn('Buying')).toBeInTheDocument();
  });

  it('lets a remembered workspace win over the department and the register computer', () => {
    localStorage.setItem(REMEMBERED, 'restoration');
    auth.departmentStart = 'processing';
    auth.registerComputer = true;
    renderSidebar(HOME);
    expect(openOn('Restoration')).toBeInTheDocument();
    expect(localStorage.getItem(REMEMBERED)).toBe('restoration');
  });

  it('skips a department start the person cannot see', () => {
    auth.departmentStart = 'admin';
    renderSidebar(HOME);
    expect(openOn('Buying')).toBeInTheDocument();
  });

  it('hides nothing: the same workspaces are offered with or without a department start', () => {
    const offered = () => {
      const view = renderSidebar(HOME);
      fireEvent.click(screen.getByRole('button', { name: /^Workspace, / }));
      const names = screen.getAllByRole('menuitemradio').map((row) => row.textContent);
      view.unmount();
      localStorage.clear();
      return names;
    };
    const without = offered();
    auth.departmentStart = 'processing';
    const withStart = offered();
    expect(without.length).toBeGreaterThan(3);
    expect(withStart).toEqual(without);
  });
});
