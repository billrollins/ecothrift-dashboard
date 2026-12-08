/** Print for phones (light box V2): the desk computer's side. */
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';

const api = vi.hoisted(() => ({ printHeartbeat: vi.fn(), finishPrintJob: vi.fn() }));
vi.mock('../api/lightbox.api', () => api);
const labels = vi.hoisted(() => ({ printProcessingLabelsStaggered: vi.fn() }));
vi.mock('../pages/inventory/processing/printProcessingLabel', () => labels);
const server = vi.hoisted(() => ({ isAvailable: vi.fn(), getSettings: vi.fn() }));
vi.mock('../services/localPrintService', () => ({ localPrintService: server }));

import { PhonePrintCard } from '../components/printing/PhonePrintCard';
import {
  PHONE_STATION_KEY,
  getPhoneStationStatus,
  readPhoneStation,
  stationTick,
  writePhoneStation,
} from './phonePrintStation';

const JOB = { id: 11, item_ids: [9], labels: [{ id: 9, sku: 'ITM0001234', title: 'Govvep LED Floor Lamp', price: '18.00' }] };

describe('Print for phones', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.removeItem(PHONE_STATION_KEY);
    server.isAvailable.mockResolvedValue(true);
    server.getSettings.mockResolvedValue({ label_printer: 'ZD421' });
    api.printHeartbeat.mockResolvedValue([]);
    api.finishPrintJob.mockResolvedValue({});
  });

  it('is off until turned on; the key is made once and kept', () => {
    expect(readPhoneStation()).toEqual({ on: false, name: 'Processing desk', key: '' });
    const on = writePhoneStation({ on: true });
    expect(on.key.length).toBeGreaterThanOrEqual(8);
    expect(writePhoneStation({ name: 'Back room' }).key).toBe(on.key);
    expect(readPhoneStation()).toEqual({ on: true, name: 'Back room', key: on.key });
  });

  it('asks Dash, prints what phones sent, and reports each job', async () => {
    await stationTick();
    expect(api.printHeartbeat).not.toHaveBeenCalled();             // off: nothing

    const { key } = writePhoneStation({ on: true });
    api.printHeartbeat.mockResolvedValueOnce([JOB]);
    labels.printProcessingLabelsStaggered.mockResolvedValueOnce({ succeeded: 1, failed: 0, succeededItemIds: [9] });
    await stationTick();
    expect(api.printHeartbeat).toHaveBeenCalledWith({ key, name: 'Processing desk', printer: 'ZD421', ready: true });
    expect(labels.printProcessingLabelsStaggered).toHaveBeenCalledWith(JOB.labels);
    expect(api.finishPrintJob).toHaveBeenCalledWith(11, { key, ok: true, error: '' });
    expect(getPhoneStationStatus()).toMatchObject({ state: 'ok', printed: 1 });

    api.printHeartbeat.mockResolvedValueOnce([JOB]);
    labels.printProcessingLabelsStaggered.mockResolvedValueOnce({ succeeded: 0, failed: 1, succeededItemIds: [] });
    await stationTick();
    expect(api.finishPrintJob).toHaveBeenLastCalledWith(11, { key, ok: false, error: 'The printer did not print it. Check the label printer.' });

    server.isAvailable.mockResolvedValueOnce(false);               // the print server is off: say so, take nothing
    await stationTick();
    expect(api.printHeartbeat).toHaveBeenLastCalledWith({ key, name: 'Processing desk', printer: '', ready: false });
    expect(getPhoneStationStatus().state).toBe('no_server');
  });

  it('the Printing screen turns it on under a name', async () => {
    render(<PhonePrintCard />);
    expect(screen.getByTestId('phone-print-status')).toHaveTextContent('Off');
    const name = screen.getByLabelText('Name phones see');
    await userEvent.clear(name);
    await userEvent.type(name, 'Back room{Enter}');
    await userEvent.click(screen.getByLabelText('Print for phones'));
    expect(readPhoneStation()).toMatchObject({ on: true, name: 'Back room' });
  });
});
