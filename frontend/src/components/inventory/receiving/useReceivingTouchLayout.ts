import useMediaQuery from '@mui/material/useMediaQuery';

/** A touch screen with no mouse: a phone or a tablet, at any width and in any mode ("desktop site" too). */
export const RECEIVING_TOUCH_QUERY = '(hover: none) and (pointer: coarse)';
/** A mouse or trackpad drives the page: a computer. */
export const RECEIVING_MOUSE_QUERY = '(pointer: fine)';
/** A phone-sized window. */
export const RECEIVING_NARROW_QUERY = '(max-width:767.95px)';

/**
 * Receiving's two layouts (Dash Update #281): the touch layout (order list, then the order in steps) or the desk
 * workspace.
 *
 * It asks what drives the page, not only how wide it is. A phone in "desktop site" mode, a phone on its side and a
 * tablet are touch screens wider than a phone, and they still get the touch layout. A computer has a mouse, so it
 * always gets the workspace, at any window width (Bill 11-24: a computer never shows a phone layout). A narrow window
 * with no mouse also counts as touch, for a phone whose browser does not report touch.
 */
export function receivingTouchLayout(touch: boolean, mouse: boolean, narrow: boolean): boolean {
  return touch || (narrow && !mouse);
}

export function useReceivingTouchLayout(): boolean {
  const touch = useMediaQuery(RECEIVING_TOUCH_QUERY, { noSsr: true });
  const mouse = useMediaQuery(RECEIVING_MOUSE_QUERY, { noSsr: true });
  const narrow = useMediaQuery(RECEIVING_NARROW_QUERY, { noSsr: true });
  return receivingTouchLayout(touch, mouse, narrow);
}
