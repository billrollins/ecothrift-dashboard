# Staff navigation

Shared route data and hooks live in `frontend/src/navigation/`. The sidebar shell is `frontend/src/components/layout/Sidebar.tsx`.

## Anatomy (staff navigation redesign, phase 1)

One job per place:

| Place | Job | What is in it |
|-------|-----|---------------|
| **Sidebar** | The workspace you are in | Logo (click = Dashboard), the workspace switcher, the open workspace's pages. No pinned "Essentials" group. |
| **Top bar** | Right now | `ClockPill` (clock status; opens a protected clock dialog), `NotificationBell` (one bell), avatar. |
| **Avatar menu** | Me (HR side) | `AccountMenu`: name + role, ME, MY REQUESTS, OWNER (superuser), language, View as, sign out. |
| **Dashboard** | Store \| My day | Two tabs and nothing else (`FloorNav` on a desk, `PhoneTabBar` on a phone). Settings lives in Admin. |

- **Clock pill** (`components/layout/ClockPill.tsx`): "On shift since 8:58 AM" / "Not clocked in" from `useCurrentEntry`. Tapping only opens `ClockDialog` (today's shift + clock state). Every punch needs a second, explicit step: "Clock out now, 3:42 PM?" / "Clock in to Retail Open now, 8:58 AM?" with Cancel. It reuses `useTimeClockActions`, so every existing rule still applies (weekly-limit prompt, still-to-do routines guard, break must end first, forgotten punch is fixed in My day).
- **Bell** (`NotificationBell.tsx`): badge = unread Messages + Routines due (the old "!" nag count: routines, manager nudges, hours, buyer nags) + Approvals waiting (superuser only; pending `core/requests`, the Requests page's Waiting query). Rows open Messages, Dashboard > My day, and Requests. Nudge, hours and bid-now cards keep their place at the top of the panel; a new nudge opens the panel. Polling is unchanged (messages 60s, approvals 30s, the nag hooks as before).
- **Avatar menu** (`AccountMenu.tsx`): ME = My day, Schedule (Manager/Admin, its existing gate), My profile & PIN (`/me`). MY REQUESTS = Supplies (`/supplies`; there is no time-off request page yet). OWNER (superuser) = Owner page (`/owner`), Reports (`/reports`). Section labels are 12px semibold, letter-spaced, `#1F2937` (about 14:1 on white) with a divider above.
- **Dashboard tabs** (`dashboardTabs.ts`): `/dashboard?tab=store|myday|hr|routines|calendar|messages|profile` (Dash Home, 2026-11-13). With no `tab` in the URL the tab is the per-user choice remembered in `ecothrift.dashboard.tab.v1.<user id>` (localStorage), else Store for everyone. `myday` is Time clock (`pages/home/timeclock/TimeClockTab.tsx`, #137): the clock, this week's hours, my schedule, pay, time off and past shifts. The store's week is the Schedule page, `/people/schedule` (#239), one page for everyone; an old `?view=everyone` link goes there. A routine in the URL (`run`, `routine`, `draft`), `/routines*` and `/today?run=` mean Routines (`pages/home/RoutinesTab.tsx`, the list and the runner); `hours`, `/today` and `/pay` mean Time clock. The phone keeps `DashboardPhone` for Store and the bottom `PhoneTabBar`.

## Lifecycle workspaces

Reports is not a sidebar link. Owner is in the avatar menu and the first row of Admin. Supplies is in the Facilities workspace, for every staff login. Documents stays in the catalog but is unwired until that UI is tuned.

Workspaces (assigned digits; letter is the first letter of the short name):

1. **Buying** (`1` / `B`): Auctions, Estimate Profit, Vendors, Orders, Grok Bot, Preprocessing; Legacy: Today's best, Auctions (old), Watchlist, Report cards, Preprocessing (old)
2. **Processing** (`2` / `P`): Receiving, Processing, My numbers, Photo drops, Photo projects, Specials, THE BINS; In progress: Returns, Floor issues, Photo sheets, Light box; Managers: Command Center; shortcuts: Restoration, Search
3. **Restoration** (`3` / `R`): Overview, Bench, Parts Requests, Restoration list; shortcut: Search
4. **Retail** (`4`; `R` is Restoration's), in its parts since 2026-12-24:
   - **Register**: Register, Transactions, Customers (managers), Drawers, Thrift+ Staff
   - **Floor**: Needs attention, Quick reprice, THE BINS, Search, Tag errors
   - **Managers**: Command Center, Cash Drops, Thrift+ (owner), POS setup
   - after a line: Test terminal, Archive
5. **Online Sales** (`5` / `O`, managers): Listings, Holds, Messages
6. **Deliveries** (`6` / `D`): Schedule, Table
7. **Studios** (`7` / `S`): Social Studio; Managers: Label Studio, Floorplans, Announcements, Blog studio (owner)
8. **Facilities** (`8` / `F`): Store map, Signage, Supplies; Managers: Keys
9. **Admin** (`9` / `A`, managers): Owner, Approvals, Contractors and Routines (owner), Settings; owner tools after a line: Design Lab, Icons
10. **HR** (`0` / `H`, managers and the owner since #140): Requests (the managers' inbox), Schedule (the builder), Incidents, Staff, Applicants, Interviews, Onboarding, Meetings, Time & payroll (owner), Payroll deductions; Setup: Permissions, Departments, Shifts, Jobs & careers page, Emails, HR documents (owner). Staff reach their own HR from Home.

The same digit always opens the same workspace. A key for a workspace the user cannot see does nothing. **Dash Fixes** (`/dash-fixes`, every staff login) replaced Enhancements: it is in the avatar menu under MY REQUESTS (with **Report a fix**) and a row in the bell, in no workspace sidebar; `/admin/enhancement-requests` redirects to it. **Users** is Manager+; Employees is first and default for Admin, Customers is `?tab=customers`. Managers only see Customers.

Recently moved paths (e.g. `/inventory/workbench`, `/inventory/quick-reprice` and `/inventory/pr-fixit?tab=reprice`,
old count links) keep working as redirects in `App.tsx` for a bookmark window and deliberately have no catalog entry:
the catalog only holds links that appear in the sidebar or on the Archive page. Redirects older than that window are
removed (2026-10-21: about 25 from before October); an old URL then lands on the person's home page.

## The Archive (Retail > Archive, `/retail/archive`)

Pages nobody used for weeks left the Retail menu on 2026-12-24 (Bill: "archive a lot of those legacy things"). They are
on one page, `pages/retail/ArchivePage.tsx`, from the list in `retailArchive.ts`: Counting (Run count, Inventories, PR
Fix-it), Prices (Pricing standards, and the Thrift+ tabs Price calculator, Overstock and Floor stock), Numbers (Review)
and Printing (Printables). Every address still opens for the same people, and a person sees only what they may open.

**Archiving a page:** take its id out of `slotCNavLayout.ts`; keep its route and its catalog entry, and give the entry
its `area` or `need` (no workspace gives it one any more, and a page without one opens to everyone); add it to
`retailArchive.ts` and its path to `retailArchive` > `pathAliases` in the catalog, so the Archive row lights up on it.
The "No hiding from staff" test checks that every page a level had is in its sidebar or on its Archive.

## Shared data

| File | Purpose |
|------|---------|
| `navItemCatalog.ts` | All staff sidebar links (single source of truth) |
| `slotCNavLayout.ts` | Workspace groups + selector metadata |
| `retailArchive.ts` | The pages on Retail > Archive, and which of them a person sees |
| `navResolve.ts` | Role-filter a layout into renderable groups/items |
| `navIcons.tsx` | Icon key → MUI icon component |
| `useStaffNav.ts` | `isActive`, `navigateToItem` |
| `NavItemRow.tsx` | Shared nav row styling + waiting-work badge. Hover glows the icon in the workspace letter colour; selected stays green. |
| `WorkspaceSwitcher.tsx` | Trigger card + dropdown of workspace cards; digits jump while open |

**Adding a page:** one entry in `navItemCatalog.ts`, then assign its id to a workspace in `slotCNavLayout.ts`.
A page used every shift goes in `itemIds`; a second part goes in `setupItemIds`, drawn under its own small caption after
the daily pages (`setupLabel`: Setup when left out, Legacy, In progress, Retail's Floor; owner, 2026-10-19), and
`itemsLabel` puts a caption over the daily pages too (Retail's Register). Manager pages go in `managerItemIds`, and
`guestItemIds` sit after a line.

**Adding a badge:** return the count from `hooks/useNavBadgeCounts.ts` keyed by nav item id. The
sidebar renders whatever ids appear there, so no navigation code changes. Item counts also roll
up onto a tiny pip on that workspace's icon in the switcher menu. Gate the underlying query on
the workspace being visible so staff who cannot open a page do not poll it. Parts Requests reads
the live parts-orders list (approvals, cancel asks, reviews) so the badge clears when those
orders are handled, not on a 30s poll. A count is red (work someone waits on, "99+" at most) unless
`BADGE_TONES` says grey: a plain number, shown in full and left out of the workspace's pip (Needs
attention: its products, asked every 10 minutes).

## Collapse / workspace behavior

- Exactly **one workspace panel** visible at a time.
- **Sidebar click** (workspace panel): stay in the current workspace even when the link appears in multiple workspaces.
- **Any other way in** (bookmark, address bar, a link on a page): the workspace you are in keeps a page it lists itself (Search from Processing stays in Processing, THE BINS from Retail stay in Retail); otherwise the **lowest lifecycle #** workspace that owns the page (Search: Retail; THE BINS: Processing).
- With nothing remembered the menu opens via `startWorkspaceId` (#86): Retail on a register computer, then the
  person's department's **Starts in** workspace (Admin > Departments), then Buying.
- Manual workspace choice persists in `ecothrift.navC.workspace.v1`. Open the
  switcher (the trigger card at the top of the sidebar) and press the assigned digit
  (`1`–`9`, `0` for HR) or the highlighted first letter of a workspace
  short name to jump. An Employee's **4** is Retail and **6** (or **D**)
  Deliveries; **5** (Online Sales), **9** (Admin) and **0** (HR) do
  nothing for an Employee.
  Keys only listen while the menu is open, so they cannot steal a keystroke
  from a SKU scan or a price field. There is no Alt+digit shortcut.

## Checklist

- [ ] `npm run build` passes
- [ ] All staff links reachable (including Finalization/Disputes query routes)
- [ ] Role gates unchanged (Admin workspace hidden for Employee)
- [ ] New catalog items appear after layout assignment without sidebar code changes
