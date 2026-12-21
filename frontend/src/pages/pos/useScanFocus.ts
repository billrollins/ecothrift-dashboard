/**
 * The register's one focus rule (Bill 2026-12-21, Dash Update #329): the scan box has the focus unless something
 * rightly holds it. Cashiers scan with a gun that types into whatever has the focus, so a focus left on a button, on
 * the page or on a closed window loses the scan or rings it in the wrong place.
 *
 * Rightly holds the focus:
 * - an open window of any kind (MUI Dialog, Drawer, Menu, Popover, Select list), whatever the focus is on;
 * - a box the cashier is typing in (a price, a description, a phone number, a search).
 *
 * Everything else sends the focus home, whatever led there: a window closed by any route (MUI hands the focus back to
 * the button that opened it, which is the bug this fixes), a button clicked, a box that went away, the page left and
 * come back to, the browser tab or window shown or focused again. Tab still moves through the page freely.
 *
 * A key typed while the focus is on something that takes no typing (a button, the page, a closing window) goes into
 * the scan box, so a scan that starts in that moment lands whole. Keys that belong to an open window are left alone.
 */
import { useEffect, type RefObject } from 'react';

const TYPING_INPUT_TYPES = new Set(['text', 'number', 'search', 'tel', 'email', 'url', 'password', '']);

/** A box a person types into, and can type into now. */
export function isTypingBox(el: Element | null): boolean {
  if (!el) return false;
  if (el instanceof HTMLTextAreaElement) return !el.readOnly && !el.disabled;
  if (el instanceof HTMLInputElement) {
    if (el.readOnly || el.disabled) return false;
    return TYPING_INPUT_TYPES.has((el.getAttribute('type') || '').toLowerCase());
  }
  return (el as HTMLElement).isContentEditable === true;
}

/**
 * True while any MUI window is open. A closing window (its exit fade still on screen) does not count: MUI turns its
 * focus guards off the moment it is told to close (tabindex 0 while open, -1 after).
 */
export function windowOpen(doc: Document = document): boolean {
  return doc.querySelector('.MuiModal-root:not(.MuiModal-hidden) [data-testid="sentinelStart"][tabindex="0"]') !== null;
}

/** Set a box's value so React sees it as typing. */
function setBoxValue(el: HTMLInputElement, value: string): void {
  const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')?.set;
  if (setter) setter.call(el, value);
  else el.value = value;
  el.dispatchEvent(new Event('input', { bubbles: true }));
}

/** A Tab this recent means the focus moved by keyboard on purpose: it stays where Tab put it. */
const TAB_GRACE_MS = 400;

export function useScanFocus(scanRef: RefObject<HTMLInputElement | null>, enabled = true): void {
  useEffect(() => {
    if (!enabled) return undefined;
    let timer: number | undefined;
    let lastTabAt = 0;
    /** Where Tab put the focus: it stays there until a click or a tap. */
    let tabbedTo: Element | null = null;

    /** Send the focus home now, unless something rightly holds it. */
    const reclaim = () => {
      timer = undefined;
      const box = scanRef.current;
      if (!box || !box.isConnected || box.disabled) return;
      if (document.visibilityState === 'hidden') return;
      if (windowOpen()) return;
      const active = document.activeElement;
      if (active === box) return;
      if (isTypingBox(active)) return;
      if (active && active === tabbedTo && active.isConnected) return;
      box.focus({ preventScroll: true });
    };
    /** After the events of this moment have run (a click's own handler, MUI's focus hand-back). */
    const soon = () => {
      if (timer !== undefined) window.clearTimeout(timer);
      timer = window.setTimeout(reclaim, 0);
    };

    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Tab') {
        lastTabAt = Date.now();
        return;
      }
      // A key typed where nothing takes typing goes into the scan box.
      if (e.defaultPrevented || e.isComposing || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key.length !== 1 || e.key === ' ') return;
      const box = scanRef.current;
      if (!box || !box.isConnected || box.disabled) return;
      const target = e.target instanceof Element ? e.target : null;
      if (target === box || isTypingBox(target)) return;
      if (windowOpen()) return;
      e.preventDefault();
      box.focus({ preventScroll: true });
      setBoxValue(box, box.value + e.key);
    };
    const onFocusIn = (e: FocusEvent) => {
      const target = e.target instanceof Element ? e.target : null;
      if (target === scanRef.current || isTypingBox(target)) return;
      if (Date.now() - lastTabAt < TAB_GRACE_MS) {
        tabbedTo = target;
        return;
      }
      soon();
    };
    const onFocusOut = (e: FocusEvent) => {
      if (e.relatedTarget == null) soon(); // the focus went to the page itself
    };
    const onPointerDown = () => {
      tabbedTo = null;
    };
    const onClick = () => {
      tabbedTo = null; // a button pressed, by mouse, tap or key: its work is done, the focus goes home
      soon();
    };
    const onVisible = () => {
      if (document.visibilityState === 'visible') soon();
    };
    // A window that goes away takes the focus with it (MUI portals live on <body>).
    const observer = new MutationObserver(soon);
    observer.observe(document.body, { childList: true });

    document.addEventListener('keydown', onKeyDown, true);
    document.addEventListener('focusin', onFocusIn);
    document.addEventListener('focusout', onFocusOut);
    document.addEventListener('pointerdown', onPointerDown, true);
    document.addEventListener('click', onClick, true);
    document.addEventListener('visibilitychange', onVisible);
    window.addEventListener('focus', soon);
    window.addEventListener('pageshow', soon);
    soon(); // the register just came on screen (first load, back from another page)
    return () => {
      if (timer !== undefined) window.clearTimeout(timer);
      observer.disconnect();
      document.removeEventListener('keydown', onKeyDown, true);
      document.removeEventListener('focusin', onFocusIn);
      document.removeEventListener('focusout', onFocusOut);
      document.removeEventListener('pointerdown', onPointerDown, true);
      document.removeEventListener('click', onClick, true);
      document.removeEventListener('visibilitychange', onVisible);
      window.removeEventListener('focus', soon);
      window.removeEventListener('pageshow', soon);
    };
  }, [scanRef, enabled]);
}
