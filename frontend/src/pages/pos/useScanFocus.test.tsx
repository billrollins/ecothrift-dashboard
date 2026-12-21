import { Button, Dialog, DialogActions, DialogContent, Menu, MenuItem, TextField } from '@mui/material';
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useRef, useState } from 'react';
import { MemoryRouter, Route, Routes, useNavigate } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { useScanFocus } from './useScanFocus';

/**
 * The register's one focus rule (#329): the scan box gets the focus back after any window, button or return to the
 * page, and never takes it from a box being typed in or from an open window.
 */
function Register({ autoCloseMs, keysWindow = false }: { autoCloseMs?: number; keysWindow?: boolean }) {
  const scanRef = useRef<HTMLInputElement>(null);
  const [scan, setScan] = useState('');
  const [open, setOpen] = useState(false);
  const [menuAt, setMenuAt] = useState<HTMLElement | null>(null);
  const [cardOpen, setCardOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();
  useScanFocus(scanRef);
  const openWindow = () => {
    setOpen(true);
    if (autoCloseMs != null) setTimeout(() => setOpen(false), autoCloseMs);
  };
  return (
    <div>
      <input ref={scanRef} data-testid="scan" value={scan} onChange={(e) => setScan(e.target.value)} />
      <Button data-testid="pink" onClick={openWindow} disabled={busy}>Pink tag</Button>
      <Button data-testid="refresh" onClick={() => undefined}>Refresh</Button>
      <Button data-testid="menu-btn" onClick={(e) => setMenuAt(e.currentTarget)}>Sales</Button>
      <Button data-testid="card" onClick={() => setCardOpen(true)}>Card</Button>
      <Button data-testid="leave" onClick={() => navigate('/other')}>Leave</Button>
      <TextField slotProps={{ htmlInput: { 'data-testid': 'qty' } }} label="Qty" />
      <Dialog open={open} onClose={() => setOpen(false)}>
        <DialogContent>
          <TextField autoFocus slotProps={{ htmlInput: { 'data-testid': 'desc' } }} label="Description" />
        </DialogContent>
        <DialogActions>
          <Button data-testid="cancel" onClick={() => setOpen(false)}>Cancel</Button>
          <Button
            data-testid="ok"
            onClick={async () => {
              setBusy(true);
              await Promise.resolve();
              setOpen(false);
              setBusy(false);
            }}
          >
            OK
          </Button>
        </DialogActions>
      </Dialog>
      <Menu anchorEl={menuAt} open={menuAt !== null} onClose={() => setMenuAt(null)}>
        <MenuItem data-testid="menu-item" onClick={() => setMenuAt(null)}>Resume</MenuItem>
      </Menu>
      {/* Like the card step: opens without taking the focus and listens for 1 / 2 on the page. */}
      <Dialog open={cardOpen && keysWindow} onClose={() => setCardOpen(false)} disableAutoFocus>
        <DialogContent>Type this into CardX</DialogContent>
      </Dialog>
    </div>
  );
}

function renderRegister(props: { autoCloseMs?: number; keysWindow?: boolean } = {}) {
  return render(
    <MemoryRouter initialEntries={['/pos/terminal']}>
      <Routes>
        <Route path="/pos/terminal" element={<Register {...props} />} />
        <Route path="/other" element={<OtherPage />} />
      </Routes>
    </MemoryRouter>,
  );
}

function OtherPage() {
  const navigate = useNavigate();
  return <Button data-testid="back" onClick={() => navigate('/pos/terminal')}>Back to the register</Button>;
}

const scan = () => screen.getByTestId('scan');
const home = async () => waitFor(() => expect(scan()).toHaveFocus());

describe('useScanFocus: the scan box gets the focus back', () => {
  it('after a window closes by its Cancel button', async () => {
    const user = userEvent.setup();
    renderRegister();
    await home();
    await user.click(screen.getByTestId('pink'));
    await waitFor(() => expect(screen.getByTestId('desc')).toHaveFocus()); // the window's own autofocus
    await user.click(screen.getByTestId('cancel'));
    await home();
  });

  it('after a window closes by Escape', async () => {
    const user = userEvent.setup();
    renderRegister();
    await user.click(screen.getByTestId('pink'));
    await waitFor(() => expect(screen.getByTestId('desc')).toHaveFocus());
    await user.keyboard('{Escape}');
    await home();
  });

  it('after a window closes by a click on the backdrop', async () => {
    const user = userEvent.setup();
    renderRegister();
    await user.click(screen.getByTestId('pink'));
    await waitFor(() => expect(screen.getByTestId('desc')).toHaveFocus());
    const backdrop = document.querySelector('.MuiBackdrop-root') as HTMLElement;
    await user.click(backdrop);
    await home();
  });

  it('after a window closes by itself', async () => {
    const user = userEvent.setup();
    renderRegister({ autoCloseMs: 300 });
    await user.click(screen.getByTestId('pink'));
    expect(await screen.findByTestId('desc')).toBeInTheDocument();
    await waitFor(() => expect(screen.queryByTestId('desc')).not.toBeInTheDocument(), { timeout: 3000 });
    await home();
  });

  it('after a window closes once its work is done, while the button that opened it is disabled (the pink tag case)', async () => {
    const user = userEvent.setup();
    renderRegister();
    await user.click(screen.getByTestId('pink'));
    await waitFor(() => expect(screen.getByTestId('desc')).toHaveFocus());
    await user.click(screen.getByTestId('ok'));
    await home();
    await waitFor(() => expect(document.querySelector('[role="dialog"]')).toBeNull());
    expect(scan()).toHaveFocus();
  });

  it('after a menu closes', async () => {
    const user = userEvent.setup();
    renderRegister();
    await user.click(screen.getByTestId('menu-btn'));
    await user.click(await screen.findByTestId('menu-item'));
    await home();
  });

  it('after a button click that leaves the focus on the button', async () => {
    const user = userEvent.setup();
    renderRegister();
    await user.click(screen.getByTestId('refresh'));
    await home();
  });

  it('when the focus falls to the page', async () => {
    renderRegister();
    await home();
    act(() => scan().blur());
    await home();
  });

  it('when the browser window gets the focus back', async () => {
    renderRegister();
    await home();
    act(() => scan().blur());
    act(() => screen.getByTestId('refresh').focus());
    fireEvent.focus(window);
    await home();
  });

  it('when the tab is shown again', async () => {
    renderRegister();
    await home();
    act(() => scan().blur());
    document.dispatchEvent(new Event('visibilitychange'));
    await home();
  });

  it('when the cashier comes back to the register from another page', async () => {
    const user = userEvent.setup();
    renderRegister();
    await user.click(screen.getByTestId('leave'));
    await user.click(await screen.findByTestId('back'));
    await home();
  });
});

describe('useScanFocus: it never takes the focus from what rightly holds it', () => {
  it('a box being typed in on the page', async () => {
    const user = userEvent.setup();
    renderRegister();
    await user.click(screen.getByTestId('qty'));
    await user.keyboard('3');
    fireEvent.focus(window);
    await new Promise((r) => setTimeout(r, 20));
    expect(screen.getByTestId('qty')).toHaveFocus();
    expect(screen.getByTestId('qty')).toHaveValue('3');
  });

  it('an open window', async () => {
    const user = userEvent.setup();
    renderRegister();
    await user.click(screen.getByTestId('pink'));
    await waitFor(() => expect(screen.getByTestId('desc')).toHaveFocus());
    fireEvent.focus(window);
    document.dispatchEvent(new Event('visibilitychange'));
    await new Promise((r) => setTimeout(r, 20));
    expect(screen.getByTestId('desc')).toHaveFocus();
    await user.keyboard('Mug');
    expect(screen.getByTestId('desc')).toHaveValue('Mug');
    expect(scan()).toHaveValue('');
  });

  it('Tab: the focus stays where Tab put it', async () => {
    const user = userEvent.setup();
    renderRegister();
    await home();
    await user.tab();
    expect(screen.getByTestId('pink')).toHaveFocus();
    await new Promise((r) => setTimeout(r, 20));
    expect(screen.getByTestId('pink')).toHaveFocus();
  });
});

describe('useScanFocus: a scan is never lost', () => {
  it('a scan typed while the focus is on a button lands whole in the scan box', async () => {
    const user = userEvent.setup();
    renderRegister();
    await home();
    await user.tab();
    expect(screen.getByTestId('pink')).toHaveFocus();
    await user.keyboard('ABC12345');
    expect(scan()).toHaveValue('ABC12345');
    expect(scan()).toHaveFocus();
  });

  it('keys meant for an open window are left alone', async () => {
    const user = userEvent.setup();
    renderRegister({ keysWindow: true });
    await home();
    await user.tab();
    await user.tab();
    await user.tab();
    await user.tab();
    expect(screen.getByTestId('card')).toHaveFocus();
    await user.keyboard('{Enter}');
    await screen.findByText('Type this into CardX');
    await user.keyboard('1');
    expect(scan()).toHaveValue('');
  });
});
