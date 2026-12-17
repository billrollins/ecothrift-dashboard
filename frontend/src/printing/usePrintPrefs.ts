import { useCallback, useEffect, useMemo, useState } from 'react';
import { PRINT_PREFS_EVENT, prefsLabelSize, readPrintPrefs, writePrintPrefs, type PrintPrefs } from './printPrefs';

/** This computer's printing choices for a screen, and the label size they give. */
export function usePrintPrefs() {
  const [prefs, setPrefs] = useState<PrintPrefs>(() => readPrintPrefs());
  useEffect(() => {
    const reread = () => setPrefs(readPrintPrefs());
    window.addEventListener(PRINT_PREFS_EVENT, reread);
    return () => window.removeEventListener(PRINT_PREFS_EVENT, reread);
  }, []);
  const save = useCallback((change: Partial<PrintPrefs>) => setPrefs(writePrintPrefs(change)), []);
  const size = useMemo(() => prefsLabelSize(prefs), [prefs.size]); // eslint-disable-line react-hooks/exhaustive-deps
  return { prefs, size, save };
}
