import type { ComponentType } from 'react';
import type { SvgIconProps } from '@mui/material/SvgIcon';
import type { AccessNeed } from '../auth/access';
import type { EcoIconName } from '../icons/ecoIcons';
import type { UserRole } from '../types/accounts.types';

/** An icon from Eco-Thrift's own set; the names come from the set, so a missing one fails the type check. */
export type NavIconKey = EcoIconName;

export interface NavItemDef {
  id: string;
  path: string;
  label: string;
  /** Its name in the top bar for a Spanish reader, on the pages every staff login reads. */
  labelEs?: string;
  icon: NavIconKey;
  roles?: UserRole[];
  /** The link's query string (`tab=members`): it opens with it and lights up only with it. */
  query?: string;
  /** Words people might type to find this page (a menu search); never part of the link (#69). */
  keywords?: string;
  navigateHash?: string;
  inactiveWhenHash?: string;
  legacy?: boolean;
  /** Open this destination in a new browser window/tab instead of in-app navigation. */
  openInNewWindow?: boolean;
  /** Extra prefixes that also count as this item (desk/field twins, renamed paths). */
  pathAliases?: string[];
  /** Only visible to Django superusers (the Super Admin); the `roles` ranking can't express this. */
  superuserOnly?: boolean;
  /**
   * What it needs on People → Permissions (#53): its item(s) plus the dial step, e.g.
   * `['settings:write', 'admin:manage']`. Left out: its area's View step (the area is the workspace that lists it).
   * `roles` / `superuserOnly` stay as the rule for a user object without `access`.
   */
  need?: AccessNeed;
  /** A page that only lists others (the Archive): whoever may open one of these catalog entries sees it. */
  seenWithAnyOf?: string[];
  /** The permission area of a page no workspace lists as its own (only a guest link). */
  area?: string;
}

export interface NavGroupDef {
  id: string;
  /** null = no collapsible header (flat links) */
  label: string | null;
  itemIds: string[];
  /**
   * Pages set apart from the workspace's own list: shortcuts to another
   * workspace, and owner-only tools. Rendered after a hairline, and when
   * role filtering empties the list the hairline goes with it.
   */
  guestItemIds?: string[];
  /**
   * The second part of the workspace's own pages, under its own small caption after the daily ones, so the pages used
   * every shift sit on top (owner, 2026-10-19): HR's Setup, Buying's Legacy, Retail's Floor.
   */
  setupItemIds?: string[];
  /** The caption over that second part; "Setup" when left out. */
  setupLabel?: string;
  /** A caption over the daily pages too, when another captioned part follows (Retail: "Register"). */
  itemsLabel?: string;
  /**
   * The workspace's manager pages: always under the daily pages, after a line, captioned "Managers" (Bill
   * 2026-11-04, #67). Each still shows only to whoever its dial lets in.
   */
  managerItemIds?: string[];
  /** The caption over the manager pages; "Managers" when left out (HR's is "HR Admin"). */
  managerLabel?: string;
  roles?: UserRole[];
}

export interface ResolvedNavItem extends NavItemDef {
  Icon: ComponentType<SvgIconProps>;
}

export interface ResolvedNavGroup {
  id: string;
  label: string | null;
  /** Every page the workspace owns: the daily ones, its setup pages, then its manager pages. */
  items: ResolvedNavItem[];
  /** The part of ``items`` drawn under the ``setupLabel`` caption. */
  setupItems: ResolvedNavItem[];
  setupLabel?: string;
  itemsLabel?: string;
  /** The tail of ``items`` drawn under the line and the "Managers" caption. */
  managerItems: ResolvedNavItem[];
  managerLabel?: string;
  guestItems: ResolvedNavItem[];
}
