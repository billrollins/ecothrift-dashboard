import { ThemeProvider, createTheme } from '@mui/material/styles';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { ProjectRequest, ProjectsData } from '../../../api/projects.api';
import { ProjectsDialog, type ProjectsTab } from './ProjectsDialog';

const client = vi.hoisted(() => ({ get: vi.fn(), post: vi.fn(), put: vi.fn() }));
vi.mock('../../../api/client', () => ({ default: client }));
vi.mock('../../../hooks/useAuth', () => ({ useAuth: () => ({ user: { id: 7 } }) }));

function data(isOwner: boolean): ProjectsData {
  return {
    is_owner: isOwner,
    today: '2026-12-08',
    departments: [
      { key: 'buying', label: 'Buying', open: 1, late: 0, next_target: '2026-12-14', waiting: 0 },
      { key: 'processing', label: 'Processing', open: 0, late: 0, next_target: null, waiting: 0 },
      { key: 'restoration', label: 'Restoration', open: 0, late: 0, next_target: null, waiting: 0 },
      { key: 'retail', label: 'Retail', open: 0, late: 0, next_target: null, waiting: 0 },
    ],
    projects: [{
      id: 3, name: 'Vendor list', description: 'Pick five', department: 'buying', person_id: null, person_name: '',
      target_date: '2026-12-14', priority: 'high', done: false, done_at: null, late: false,
      tasks: [{ id: 11, text: 'List vendors', done: false, done_by_name: '' }], tasks_done: 0, waiting_requests: 0,
      created_by_name: 'Bill R', updated_at: '2026-12-08T10:00:00Z',
    }],
    people: [{ id: 7, name: 'Sam T' }],
    waiting: 1,
  };
}

const editRequest: ProjectRequest = {
  id: 5, action: 'edit', project_id: 3, department: 'buying', title: 'Vendor list',
  proposed: { name: 'Vendor list for January', department: 'buying', person_id: null, target_date: '2026-12-14', priority: 'high', done: false, description: 'Pick five', tasks: [{ id: 11, text: 'List vendors' }, { id: null, text: 'Call them' }] },
  before: null,
  current: { name: 'Vendor list', department: 'buying', person_id: null, target_date: '2026-12-14', priority: 'high', done: false, description: 'Pick five', tasks: [{ id: 11, text: 'List vendors', done: false }] },
  note: 'Trucks moved', status: 'pending', requested_by_id: 9, requested_by_name: 'Sam T', created_at: '2026-12-08T10:00:00Z',
  decided_by_name: '', decided_at: null, reply: '',
};

function setup(isOwner: boolean, tab: ProjectsTab) {
  client.get.mockImplementation((url: string) => Promise.resolve({
    data: url === '/projects/' ? data(isOwner) : { requests: [editRequest] },
  }));
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <ThemeProvider theme={createTheme()}>
        <MemoryRouter>
          <ProjectsDialog tab={tab} onTab={() => undefined} onClose={() => undefined} />
        </MemoryRouter>
      </ThemeProvider>
    </QueryClientProvider>,
  );
}

describe('ProjectsDialog', () => {
  beforeEach(() => {
    client.get.mockReset();
    client.post.mockReset();
    client.put.mockReset();
  });

  it('shows the department list with the first project open, and ticks a task without a request', async () => {
    setup(false, 'buying');
    expect(await screen.findByRole('heading', { name: 'Vendor list' })).toBeInTheDocument();
    expect(screen.getByTestId('project-row-3')).toHaveTextContent('Dec 14 · 0/1 tasks');
    client.post.mockResolvedValue({ data: { id: 11, done: true, done_by_name: 'Sam T' } });
    fireEvent.click(screen.getByRole('checkbox', { name: 'Task 1: List vendors' }));
    await waitFor(() => expect(client.post).toHaveBeenCalledWith('/projects/tasks/11/', { done: true }));
  });

  it('staff edits are sent for approval with a reason', async () => {
    setup(false, 'buying');
    fireEvent.click(await screen.findByTestId('project-edit'));
    expect(screen.getByLabelText('Why (for Bill)')).toBeInTheDocument();
    const save = screen.getByTestId('project-save');
    expect(save).toHaveTextContent('Send for approval');
    client.put.mockResolvedValue({ data: { applied: false, request: editRequest } });
    fireEvent.click(save);
    await waitFor(() => expect(client.put).toHaveBeenCalledWith('/projects/3/', expect.objectContaining({ name: 'Vendor list', note: '' })));
  });

  it('the owner saves directly', async () => {
    setup(true, 'buying');
    fireEvent.click(await screen.findByTestId('project-edit'));
    expect(screen.getByTestId('project-save')).toHaveTextContent('Save');
    expect(screen.queryByLabelText('Why (for Bill)')).not.toBeInTheDocument();
  });

  it('Requests: the owner sees now against asked for, and answers', async () => {
    setup(true, 'requests');
    expect(await screen.findByText('Edit: Vendor list', { selector: 'h3' })).toBeInTheDocument();
    expect(screen.getByText('Vendor list for January')).toBeInTheDocument();
    expect(screen.getByText('2. Call them')).toBeInTheDocument();
    client.post.mockResolvedValue({ data: { ...editRequest, status: 'approved' } });
    fireEvent.click(screen.getByTestId('project-request-approve'));
    await waitFor(() => expect(client.post).toHaveBeenCalledWith('/projects/requests/5/decide/', { approve: true, reply: '' }));
  });

  it('Requests: staff see the request but cannot answer it', async () => {
    setup(false, 'requests');
    expect(await screen.findByText('Edit: Vendor list', { selector: 'h3' })).toBeInTheDocument();
    expect(screen.queryByTestId('project-request-approve')).not.toBeInTheDocument();
  });
});
