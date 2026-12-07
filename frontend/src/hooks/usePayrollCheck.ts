/**
 * Payroll day (Dash Update #254, Bill 2026-12-07): payroll goes in on the Monday a new pay period opens, so on that
 * Monday and Tuesday everyone checks the hours of the period being paid. The bell shows "Payroll: check your hours"
 * until the person has looked at that period on TimeClock (remembered per person and period on this device).
 */
import { addDays, differenceInCalendarDays, format, parseISO } from 'date-fns';
import { useCallback, useEffect, useState } from 'react';
import { useAuth } from './useAuth';

/** Mirrors PAYROLL_ANCHOR_START and PAYROLL_PERIOD_DAYS in apps/hr/services/payroll_periods.py. */
const ANCHOR = '2026-06-08';
const PERIOD_DAYS = 14;
const PAYROLL_DAYS = 2;
const EVENT = 'ecothrift:payroll-checked';

export interface PayrollDue {
  date_from: string;
  date_to: string;
}

/** On the first two days of a period, the period payroll is paying; else null. `today` is yyyy-MM-dd. */
export function payrollDue(today: string): PayrollDue | null {
  const day = parseISO(today);
  const since = differenceInCalendarDays(day, parseISO(ANCHOR));
  const offset = ((since % PERIOD_DAYS) + PERIOD_DAYS) % PERIOD_DAYS;
  if (offset >= PAYROLL_DAYS) return null;
  const start = addDays(day, -offset);
  return { date_from: format(addDays(start, -PERIOD_DAYS), 'yyyy-MM-dd'), date_to: format(addDays(start, -1), 'yyyy-MM-dd') };
}

const keyFor = (userId: number | undefined, from: string) => `ecothrift.payroll.checked.${userId ?? 'anon'}.${from}`;

function readChecked(key: string): boolean {
  try {
    return localStorage.getItem(key) === '1';
  } catch {
    return false;
  }
}

/** Is it payroll day, has this person looked at the period yet, and a way to say they have. */
export function usePayrollCheck() {
  const { user } = useAuth();
  const due = payrollDue(format(new Date(), 'yyyy-MM-dd'));
  const key = due ? keyFor(user?.id, due.date_from) : '';
  const [checked, setChecked] = useState(() => (key ? readChecked(key) : true));
  useEffect(() => {
    setChecked(key ? readChecked(key) : true);
    const sync = () => setChecked(key ? readChecked(key) : true);
    window.addEventListener(EVENT, sync);
    return () => window.removeEventListener(EVENT, sync);
  }, [key]);
  const markChecked = useCallback((from: string) => {
    try {
      localStorage.setItem(keyFor(user?.id, from), '1');
    } catch {
      /* private mode: the bell row just stays */
    }
    window.dispatchEvent(new Event(EVENT));
  }, [user?.id]);
  return { due, checked, markChecked };
}
