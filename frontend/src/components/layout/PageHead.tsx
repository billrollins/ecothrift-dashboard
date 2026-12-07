// A page's own header controls drawn in the app's top bar, so the page needs no second header row
// (Bill 2026-12-02: "Never use 2 rows when one works"). MainLayout renders the slot; a page portals into it.
import { useEffect, useState, type ReactNode } from 'react';
import { createPortal } from 'react-dom';

export const PAGE_HEAD_SLOT_ID = 'page-head-slot';

export function PageHead({ children }: { children: ReactNode }) {
  const [el, setEl] = useState<HTMLElement | null>(null);
  useEffect(() => { setEl(document.getElementById(PAGE_HEAD_SLOT_ID)); }, []);
  return el ? createPortal(children, el) : null;
}
