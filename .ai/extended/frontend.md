<!-- Last updated: 2026-11-10 (the menu starts in your department #86; Add photo and the photo drawer #82) -->

# Eco-Thrift Dashboard — Frontend Context

## Tech Stack

- **React 18.3**, **TypeScript 5.9**, **Vite 7**, **MUI v7**
- Additional: TanStack React Query, React Router v7, notistack, date-fns, recharts, react-hook-form, @zxing/library, react-pdf / pdfjs-dist
- Routine chrome (Today, Pay, staff lists, phone tab bar, runner) is bilingual via `frontend/src/i18n/routines.ts` (`t`, `pick`, `triggerLabel`) and `User.language`. No i18n library. The profile menu holds the EN / ES toggle (`setLanguage` → `PATCH /auth/me/`). Clock-in tiles and the Change menu live in `frontend/src/components/hr/ShiftPicker.tsx` (`ShiftPicker`, `ShiftMenu`, `ShiftChip`): department eyebrow, then the position name.

## Entry Point

`main.tsx` — Provider hierarchy (outer → inner):

1. `BrowserRouter`
2. `QueryClientProvider` (TanStack React Query: retry 1, no refetch on focus, 30s stale)
3. `ThemeProvider` (MUI)
4. `LocalizationProvider` (MUI X Date Pickers, AdapterDateFns)
5. `CssBaseline`
6. `AppSnackbarProvider` (notistack, maxSnack 3, autoHide 4s; **error toasts stay until dismissed**, with an X, and an identical error is not stacked; a call that sets `persist` or `autoHideDuration` keeps it)
7. `AppErrorBoundary` (the whole app): a crash shows **Something went wrong** + Reload and is sent to the owner's error alerts (`POST /api/core/errors/report/`); a deploy that replaced the app's files (an old tab's lazy page fails to load, or Vite's `vite:preloadError`) shows **A new version of Dash is ready** + Reload, not reported. `MainLayout` has a second one around the page area (`variant="page"`, clears when the path changes) so the sidebar stays.
8. `AuthProvider`
9. `App`

**Landing:** `/`, unknown URLs and sign-in without `?next=` go through `HomeRedirect` → `utils/landing.ts`: a cashier (Employee role, not superuser) on a computer set up as a register (`pos_device_config`) starts at `/pos/terminal`; everyone else at `/dashboard`.

## Routing

`App.tsx` uses React Router v7 with route guards:

- **ProtectedRoute** — requires `isAuthenticated`; redirects to `/login` if not
- **StaffRoute** — redirects Consignees to `/consignee`
- **ManagerRoute** — requires Admin or Manager; redirects to `/dashboard` otherwise
- **SuperAdminRoute** — requires Django `is_superuser`; redirects to `/dashboard` otherwise (gates the Blog Studio)

**Public routes:** `/login`, `/forgot-password`, `/reset-password`

**Staff routes** (MainLayout): Dashboard; Essentials (**Dashboard**); top bar **envelope** (unread staff messages; opens **Messages** `/messages`, two panes on a desk, list then thread on a phone; Thrift+ Staff has it at `/staff/messages` with its own top bar), account menu (the name row opens **Me** `/me`: my details and emergency contact, password and register PIN, Hours & pay, my shifts, onboarding and check-ins, sign out on all devices; **Today** `/today`, **Language** EN / ES). Thrift+ Staff (`/staff`) has the same page on its **Me** tab. Me shows **My week** (`components/hr/MyWeek.tsx`: this week and next from the schedule; flexible shifts read "About 9am-3pm") and, when set, the usual weekly shifts. **People → Schedule** (`/people/schedule`, Manager+, `pages/people/SchedulePage.tsx`): a section per department, one row per person, one column per day; every department's shifts are green timeline bars with the times inside (Dash Updates #74); on a desk one sideways scroll runs through this week and next (names and hours sticky; a wheel tick moves one day; the header and hours follow once next Monday is reached), weekends shaded, coverage as its own band; dragged times turn orange until **Save** / **Cancel**; a call-in keeps its bar with a red line; a day opens to add, change or remove a shift or record a call-in (Called in / No call, no show); Copy last week, Fill from usual shifts, Clear week (type *clear* to confirm); Hours (planned for the week, then worked of planned so far with a green check or the amber difference; `hoursPace`) and Call-ins (30 / 90 days) columns. On phones (`down('md')`), Dashboard and Today use a slim top bar (hamburger + title) + `PhoneTabBar` (Dashboard / Today) sitting in the layout flow so the page ends at the top of the bar. A routine open on Today (`/today?run=`), and catalog demo / edit, replace that bar with `RoutinePhoneBar`. Staff `/routines` redirects to Today; the catalog is superuser-only (`/routines/catalog`) and add / edit / delete lives in Admin - Routines. **Today** is the punch, the day's routines (runner in place) and **Hours & pay** on every device (`TodayPhone` / `TodayDesk`). `/pay`, `/hr/time-clock` and `/hr/time-history` redirect to `/today?hours=1`. There is no Day at a glance dialog. Desk Dashboard / Today share `FloorPage` (green band + `FloorNav` Dashboard / Today, Settings for Manager+). **Dashboard** (owner 2026-10-22): one screen, the same for staff and the owner. Desk: Sales on the left (`SalesFlipCard`: the 90-day trend, its back the 14-week calendar), the four department cards 2x2 on the right (`DepartmentCard`: goal, this week's Actual with a share-of-goal bar, this week's days; its back the past 8 weeks); below `lg` the two stack. Phone (`DashboardPhone`): today hero, the Sales card (trend; its back every week, a week opens its days), then the cards stacked. The corner button (`FlipCard.tsx`) is a labelled button; the hidden side is inert. The turn is flat (the card squeezes to a line and opens on the other side): the first 3D turn drew the card taller than its slot and the page jumped. Tap an Actual, a day or a week total for `DepartmentDetailsDrawer` (side drawer on a desk, bottom sheet on a phone); Retail opens its QA summary. Today's focus was removed. **Buying** (auctions, watchlist, **vendors**, **orders**, preprocessing); Inventory (**Inbound:** receiving, processing); **Retail Floor** (Catalog workbench, quick reprice, floorplans); POS (terminal, drawers, cash, transactions); **Studios** (Manager+: Label Studio, Floorplans, Blog Studio); **Admin** (Manager+: Users at `/admin/users` — Employees first and default for Admin, Customers via `?tab=customers`; Managers only see Customers; then Departments `/admin/departments` (directory + hub; Manager+ edit description/location/manager, Superuser create/rename/deactivate/delete), Shifts, Routines (Routine Control, superuser) `/admin/routines` (`?view=routines|sections`) — see `routines.md`, Time & payroll (superuser) `/admin/time-payroll`, Settings house at `/admin/settings` (System / Printing / Store / Assumptions / Retail QA / Permissions / AI (superuser): `AiPanel.tsx` + `api/aiSettings.api.ts` + `hooks/useAiSettings.ts`)). Floorplan editor AI: `BuildSvgDialog.tsx` (Super Admin, palette sidebar), `AdjustPlanDialog.tsx` (Manager+, AppBar), shared `AiModelEffortFields.tsx`; Apply commits one undo step, the person saves). Super Admin **Enhancements** `/admin/enhancement-requests` is a Restoration guest. Staff **Consignment** routes remain (`/consignment/*`) but are **hidden from sidebar**; **Consignee portal** (`/consignee/*`) unchanged.

**Users directory (`/admin/users`):** Employees scan identity → # → **Dept** → **Job** → Role → Type → Phone → Tenure → Access. Customers scan identity → # → Phone → **Notes** → Holds → Account → Since. Dept, job, role, type, phone, and notes save on the row (`InlineCell`); name and access still open the drawer.

**Settings + department week grids.** `GET /api/core/settings/` is a full array (`asSettingRows` unwraps a leftover `{ results }` payload). Dashboard department week cells keep a 6px gutter so hover/focus rings are not clipped under the day letters.

**HR — Time & payroll (`TimePayrollPage`, Super Admin):** No page title. One-line period toolbar (From/To, past periods, week/period/month chips, current-week hours). Content capped at **1680px**. Pending sits left of the **Payroll** total (`N` employees · `N` shifts). One card: tabs on the top edge — **Roster**, **By employee**, **Change requests**, **QuickBooks numbers** (`QuickBooksNumbers.tsx`: pick a pay period, default the last finished one; per person regular hours, overtime hours, rate, overtime rate, gross; **Copy** as tab-separated columns, **CSV**, **Close period** / **Reopen period**). The roster's edit dialog lists the entry's changes (`TimeEntryHistory.tsx`). **By employee**: Employee, # Shifts, Rate, Ind. weeks (stacked Mon–Sun lines), Time (Regular over Overtime), Payroll, plus a totals footer. OT uses a muted dash at zero and amber only at **≥ 1 h**. Hours and pay are computed from 2-decimal shift hours so `$` matches the printed hours; overtime pays 1.5x the rate (`payFor`). Pagination footer hides on a single page.

**Restoration — TARS:** `/restoration/overview` (scoreboard + queue), `/restoration/bench` (grade table + purchase desk), `/restoration/parts-requests` (superuser command center). `/restoration/tars` redirects in-dashboard. Parts Requests nav badge counts approvals, cancel asks, and reviews from the live orders query (`useNavBadgeCounts` / `partsNavWaitingCount`). Domain: [`.ai/extended/restoration.md`](restoration.md). Initiative: [`finalize_tars_app`](../initiatives/_archived/finalize_tars_app.md).

**Enhancement requests:** staff file Restoration / Processing asks from `RequestsDrawer` (bottom sheet on the bench and Processing — fixed grabber, does not shift the page). Superuser board at `/admin/enhancement-requests` (Restoration workspace guest item **Enhancements**). Initiative: [`enhancement_requests`](../initiatives/_archived/enhancement_requests.md).

**Buying (StaffRoute):** **`AuctionListPage`** at **`/buying/auctions`** — **Phase 5 UI:** toolbar **Active auctions**, **Filters** + **Clear all**, marketplace row (**All** + chips) and filter row (**Profitable**, **Needed**, **Thumbs up**, **Watched**, **Has manifest**); multi-select tooltips via **`multiSelectChipTooltip`**; default sort **`-priority,end_time`**, valuation DataGrid columns (thumbs, vendor chip, est. revenue, profitability/need pills, priority steppers Admin, time colors **>4h / <4h / <1h**), watchlist row tint (≤**100** watchlist IDs); **category need panel** (desktop **`md+` only**): Min/Window/Full + bars + **Margin** + **Recovery** + detail **Profitability** tiles (**useBuyingCategoryNeed**; **`GET /api/buying/category-need/`** — **v2.17.0**). Marketplace + filter chip filters (Ctrl/⌘ multi-select where applicable), retail tooltips, list queries use **`keepPreviousData`** for stable server pagination; list hooks use **`refetchOnMount: false`** and **`staleTime`** so optimistic thumbs/watch/archive do not refetch the grid (see **Buying — desktop auction list** below). **`AuctionDetailPage`** (**v2.15.0** decision-flow layout — see **`.ai/extended/ux-spec.md`**): **`AuctionUrgencyStrip`** (full-width real-time banner: countdown, price, bids, status), **`AuctionDecisionSummary`** (margin ratio, risk flags, opportunity signal), then 3×2 CSS grid: **`ValuationMaxBidCard`** (multi-tick gauge, color-bordered tiles) | **`AuctionBiddingCard`** (priority, need, buy now, starting price, est. profit, profitability) | **`ValuationCostsCard`** (inputs/outputs split with est. profit + margin) | **`AuctionDetailsInfoCard`** (condition chip, avg retail/item) | **`ValuationCategoryTableCard`** (recovery rate color coding) | **manifest card** (compact metadata when loaded, full drop zone when empty). Below: **`CategoryDistributionBar`**, **Manifest Rows** DataGrid, price history chart. **`AiManifestComparisonStrip`** in manifest card. Admin overrides via **`PATCH …/valuation-inputs/`**. **`WatchlistPage`** at **`/buying/watchlist`**. **B-Stock manifest pull (superuser, 2026-09-22):** the daily routine's runner is **`pages/routines/runners/BstockPullRunner.tsx`** (kind `bstock_pull`; open B-Stock, bookmark hand-off, Pull / Stop / Disconnect, results; `preview` prop makes it static in the catalog and editor). The bookmarklet lands on **`/routines/bstock-login`** (**`BstockLoginHandoffPage`**, any staff user; it tells a non-owner why and drops the token); **`main.tsx`** calls **`captureBstockTokenFromHash()`** before routing so a sign-in bounce keeps the token (sessionStorage, 15-minute life). Nothing is saved until the owner taps Send; the page then pings other tabs through a `localStorage` storage event so the runner refreshes, and closes itself when a runner tab is open (the runner stamps `bstock.runnerOpenAt`). **`PendingBstockLoginNotice`** (staff layout) offers a login a sign-in bounce left waiting. The runner keeps every pull on the run (`earlier_job_ids`) and marks a quiet day (`nothing_to_pull`) so it can be submitted. Helpers: **`bstockHandoff.ts`**. Auction detail and the list manifest tooltip show **`manifest_source`** / **`manifest_pull_error`**; the empty drop zone uses **`manifest_pull_eligible`**. **`buying.api.ts`** + hooks **`useBuyingAuctions`**, **`useBuyingAuctionsInfinite`**, **`useBuyingAuctionSummary`**, **`useBuyingMarketplaces`**, **`useBuyingAuctionDetail`**, **`useBuyingManifestRows`**, **`useBuyingAuctionSnapshots`**, **`useBuyingWatchlist`**, **`useBuyingWatchlistInfinite`**, **`useBuyingCategoryNeed`**, **`useBuyingThumbsUpMutation`**, **`useBuyingValuationInputsMutation`**. Initiative: **`.ai/initiatives/_archived/bstock_auction_intelligence.md`**.

**Buying decision pages (2026-09-24, `bstock_daily_buying` Phases 4 to 6):**
- **`AuctionDetailPage`** now opens with the decision panel, and the older cards follow under "Valuation details and overrides".
  - Data: `useBuyingAuctionDecision`, key `['buying','auctions',id,'decision']`.
  - The components are in `components/buying/decision/`:
    - `AuctionDecisionHeader`: countdown, current bid, your max with Set max and the Comfortable / Model / Stretch tiers (`PATCH …/buyer/`), the verdict bar, and Watch / Refresh / Pass;
    - `AuctionKpiCards`: Need, Hazards, Profit and Time to sell;
    - `AuctionSideRail`: landed cost, similar lots, seller scorecard, and notes that autosave;
    - `ScoreBadge`.
  - Below them:
    - `AuctionOutcomeCard`: We won it / We lost it, and the report card;
    - `ManifestAnalysisCard`: truck value v2, match coverage, the top-10 value badge, and hazard chips that filter;
    - the manifest tabs All / Flagged / Matched / No match (`hazard=any`, `matched=1|0`);
    - the columns Value, Match, Sells in, Need (the line category's level) and Hazards.
  - Hazard labels and colours come from `components/buying/manifestHazards.ts`.
  - `utils/auctionMaxBid.ts` subtracts `handling_cost`.
- **`WishListPage`** ("Today's best", `/buying/wishlist`, first in the Buying nav) holds:
  - the strip;
  - need tiles (click to filter);
  - Rank by Focus / Profit / Need / Speed / Ending;
  - "Show ones over max";
  - a desk table (lg) or phone cards, with Watch / Open / Pass.

  Data: `useBuyingWishlist({includeOver, rank, category})`, refetched every minute.

  It also has a "Your shortlist" panel: a right column on lg, above the list on smaller screens. It holds the watched live lots from `useBuyingWatchlist`, showing the price against `max_bid` or else `price_target`.
- **`ReportCardsPage`** (`/buying/report-cards`, nav `reportCards`, via `useBuyingReportCards`) holds:
  - the valuation check: trucks judged out of 5, actual ÷ predicted, the multiplier in use, and the last 90 days won and lost;
  - each won truck with its stage (judged / selling / not selling yet) and predicted vs actual.
- **Buying nags** (`useBuyingNags`, superusers only, refetched every minute) show as `BuyingNagCards` in the bell (`NotificationBell`) and count in `nagSummary` (4th argument) and on Today (`useTodayModel`).

**Inventory route behavior (M3)**:

- (**`v2.20.0`**) **`/inventory/receiving`** resolves to the first PO from **`GET /api/inventory/orders/for-receiving/`** (**`ReceivingEntryRedirect`**) or **`/inventory/orders`**; **`/inventory/receiving/:id`** — **`ReceivingOrderPage`**. Receiving + Processing floor order pickers share **`FLOOR_ORDER_PICKER_PARAMS`** (same statuses + milestone sort); vendor glyph badge colors encode receiving/processing status (`orderPickerDisplay.ts`). Photos: grids use **`attachmentThumbUrl`** (`thumbnail_file` → `s3_file` fallback); every BOL/truck/pallet image opens **`ImageViewerDialog`** with high-res; **Replace** stays a separate control. **`ReceivingCompleteDialog`** lists missing slots with per-slot override reasons when needed.
- **Shared file viewers:** **`ImageViewerDialog`** and **`CsvViewerDialog`** under `frontend/src/components/common/` (accessible MUI dialogs, loading/error, download actions). **`ImageViewerDialog`**: 100% = contain-fit (no default scrollbars); zoom/pan above 100%; always **Download**; optional **Replace** (`onReplaceFile` file picker) and **Crop / Rotate** (90°) with **Save** via `onSaveEdited`. Receiving wires authenticated **`GET …/receiving/photos/{id}/download/`** + **`POST …/receiving/photos/{id}/replace/`** (in-place high-res + thumbnail swap) for both crop-save and viewer Replace. Order wrapper **`PurchaseOrderManifestDialog`** lazily calls `getOrderManifestPreview` / `downloadOrderManifest` (blob + **`downloadBlob`**) — reuse from Order detail, Preprocessing (**View raw manifest**), and Processing header when `has_manifest`.
- **`OrderListPage` (`/inventory/orders`)**: server-paginated DataGrid (Status, Order #, Description, Dates, Condition, Items, Cost/Retail/Priced/Sold/Profit); checkbox selection drives Cost/Retail/Priced/Sold/Profit strip; receive action on Order #; URL-backed filters (`orderList/urlState.ts`); metrics from **`usePurchaseOrderSummary`** / **`usePurchaseOrderPageMetrics`**.

- *(Removed 2026-11-20, Dash Update #191: the Order window `components/objects/OrderCard.tsx` is the only order view; see `extended/inventory-pipeline.md`.)* **`OrderDetailPage`** handled order status management, **Raw Manifest** CSV upload/replace (`useUploadManifest` → `POST …/upload-manifest/`; multipart **`FormData`** without forcing boundary), and post-preprocessing actions (**Open Item Processor** → **`/inventory/processing/{id}`**, Mark Complete). Filename is clickable → **`PurchaseOrderManifestDialog`** (preview ≤10 rows + authenticated full download). **Preprocessing** unlocks when **`manifest_file`** exists. **Start Preprocessing** navigates to **`/inventory/preprocessing/:id`**.
- **`PreprocessingPage`** (`/inventory/preprocessing/:id`) is a standalone 3-step wizard: Standardize Manifest → AI Cleanup → **Final Decisions** (stepper labels). Step 3 UI is **`PreprocessingReviewTable`** (staging **`PreprocessingRow`**); **`ManualReviewPanel`** is used for **`GET …/manual-review/`** responses (paginated **`ManifestRow`** pricing grid — also embedded read-only on Item Processor). Has own sidebar nav entry **Preprocessing**. **localStorage** persists last order ID. **Finalize** / **Open processing** navigates to **`/inventory/processing/{id}`**. Raw Column Reference shows the stored **≤10-row** sample; **View raw manifest** opens the shared CSV dialog.
- **Standardize Manifest** auto-refreshes preview after formula/search changes and has an explicit **Refresh Preview** button; blank formulas render blank standardized fields. Commit creates **`ManifestRow`** spine + linked **`PreprocessingRow`** overlays.
- **AI Cleanup (Step 2, offline only):** **`CleanupStep`** → **`RowProcessingPanel`** — **Download cleanup CSV**, upload completed **12/13-column Grok** or **7-column narrow** CSV, validate locally (`cleanupCsv.ts`), then toolbar **Run Cleanup** → **`POST …/apply-cleanup-csv/`**. Post-apply **`soft_warnings`** in UI. **In-app Run AI Cleanup** (batch loop / concurrency) **removed from Step 2**; API hooks **`useAICleanupRows`** etc. remain unused. Local Grok: **`workspace/ai-cleanup-grok/`**. Review: [`.ai/initiatives/_archived/preprocessing_ai_cleanup_review.md`](../initiatives/_archived/preprocessing_ai_cleanup_review.md).
- **Final Decisions** uses **`PreprocessingReviewTable`**: searchable staging grid, product match column (`PreprocessingMatchCell`), summary chips, inline edits, bulk pricing toolbar, per-row **`ai_status`** chips.
- **`ProcessingWorkspacePage`** (**`/inventory/processing`**, **`/inventory/processing/:id`**) — manifest-queue Item Processor: **`ProcessingWorkspaceHeader`**, **`ProcessingFilterRow`** (segments, hide dispositioned default on, product chip), sortable **`ProcessingQueueTable`** with bulk checkboxes, **paginated infinite scroll** over **`processing-workspace`** (**`flattenRows`**), **queue OR active card** in the main column — active row detail from **`processing-row-detail`** (on row click only; **`v2.22.1`** removed hover prefetch), collapsible read-only **Manifest pricing audit** (**`useManualReview`** → **`GET …/manual-review/`**, **`ManualReviewPanel`** `readOnly`), **`ProcessingBulkActionBar`** + **`AssignSharedProductDialog`** / **`CheckInTogetherDialog`** / **`BulkDispositionModal`** (**row-first `processing_row_ids` / dispute `processing_rows`** — **v2.22.0**; **swap UI not shipped**; destructive merge removed P6), **`ProcessingWorkspaceFooter`**, **`ProcessingSessionLog`**, **print-after-check-in** (`localPrintService`), print-multiple + dispute. **`ProcessingActiveCard`** seeds editable shelf **`price`** from **`row.price`** (bookmark **`shelf_price`**). **v2.23.0:** list rows include API **`searchString`**; substring helpers use **`processingWorkspaceSearchBlob`**. Mutations consume **`workspace_patch`** for incremental cache merges (**`useProcessingWorkspace.ts`**); **`useProcessingRowDetail`** uses **`retry: false`** and **`refetchOnWindowFocus: false`** (**v2.22.1**). **v2.21.1 hotfix:** duplicate UPC hints may be blank (`likelyDuplicateOf: []`) because the full-PO JSON scan was removed from list/patch payloads for large-order responsiveness. Legacy **`/inventory/processing-legacy`** batch grid **removed** (**web_ui_cleanup** 2026-05-30). **P9 (2026-06-12):** row detail offers manager-only **Break apart… / Make set…** + **Restart row…** (`ProcessingTransformDialogs.tsx`; hooks `useProcessingBreakApartRow`/`useProcessingMakeSetRow`/`useProcessingRestartRow`); queue shows sub rows as `12.1` with `↳ … (from #12)` titles (`queueRowNumLabel`).
- **`ProcessingEntryRedirect`** (**`/inventory/processing`**) — optional **`?order=`** query or **`lastProcessingOrderId`** + eligible PO list.
- **`ItemListPanel`** / **POS `TransactionListPage`**: inventory item search param **`q`** and receipt **`receipt_number`** filter apply only after **Enter** or **Search** (draft typing does not refetch); orders **DataGrid** uses lean list rows with **`has_manifest`** for preprocess affordance
- **Quick reprice:** `pages/retail/QuickRepricePage.tsx` at **`/retail/quick-reprice`** (its own page again since 2026-12-24): scan an item, it gets a New Price and its label prints. **AI choose** picks a New Price or THE BINS (`?mode=ai`); the other modes set it by hand. Today's scans stay in the browser until local midnight; **`?sku=`** puts that item in the scan box in every mode; nothing is done before Enter or the button, and a scan replaces it. `/inventory/quick-reprice` and `/inventory/pr-fixit?tab=reprice` redirect there with their `sku`.
- **Needs attention:** `pages/retail/AttentionPage.tsx` at **`/retail/attention`**: products that sat 30 days at one Price (ThriftBucks at 10%). The API of this page and of AI choose: `api/retail.api.ts`.
- **Archive:** `pages/retail/ArchivePage.tsx` at **`/retail/archive`**: the pages that left the Retail menu on 2026-12-24 (Run count, Inventories, PR Fix-it, Pricing standards, Review, Printables, and the Thrift+ tabs Calculator, Overstock and Floor stock), from `navigation/retailArchive.ts`. Every address still works for the same people. On the Thrift+ page an archived tab shows in the tab bar only while it is open.

**Consignee routes** (ConsigneeLayout): `/consignee`, `/consignee/items`, `/consignee/payouts`

**Standalone (outside MainLayout):** **`/blog-studio`** — **Blog Studio** (`ProtectedRoute` + **SuperAdminRoute**), **`React.lazy`**-loaded so the net-new **TipTap** editor builds as its own chunk and stays out of the main staff bundle. Full-screen three-pane studio scoped to its own fonts/CSS (`frontend/src/pages/blog/BlogStudioPage.tsx`, `StudioEditor.tsx`, `blogStudio.css`); opened in a **new window** from a superuser-only Admin nav item. Staff data via `api/blog.api.ts` + `hooks/useBlogStudio.ts` (`/api/blog/`, see `apps.blog`). Autosave is a debounced PATCH; draft/scheduled URL previews use the current title-derived slug and saved slugs keep tracking title until first publish, then lock. Series: assign via dropdown, **rename inline** (`updateBlogSeries` / `useUpdateBlogSeries`) when a series is selected, or create via prompt. Editor tools include preview, rich paste cleanup, word/character/selection counts, shortcut hints, image controls, callouts, tables, code/pull-quote/drop-cap/columns blocks, and safe no-iframe link cards with selected-card removal. Blog Studio and public blog rendering use the **Bold Modern** typography group (DM Serif Display + DM Sans, sage accents).

**Redirects:** `/` and `*` → `/dashboard`

## Public site (`frontend-public/`)

Separate Vite + React 18.3 + TypeScript build for shoppers (`ecothrift.us` / `www`). **Not** bundled with the staff dashboard.

- **Dev:** `cd frontend-public && npm run dev` → **http://localhost:5174** (proxies `/api` → Django `:8000`). Started by `scripts/dev/start_website.bat` (public only) or `scripts/dev/start.bat` (full stack).
- **Prod:** `npm run build` → `frontend-public/dist`, collected under `STATIC_ROOT/site` (`base: '/static/site/'`). `PublicSiteMiddleware` serves `index.html` on public hosts.
- **Routes:** `/` Home, `/shop` + `/shop/:slug` catalog, `/checkout`, `/order/:number`, `/blog` + `/blog/:slug`, `/visit`, `/sell`, `/404`.
- **Stack:** React Router v7, shared design tokens in `styles.css`, `useSeo` + JSON-LD, client cart (`localStorage`), code-split lazy routes.
- **Safety net:** `components/ErrorBoundary.tsx` wraps the site: a crash shows "Something went wrong" + Reload and goes to the owner's error alerts (path starts `ecothrift.us`); an old tab after a deploy shows "This page was updated" + Reload.
- **API:** `AllowAny` `/api/webstore/catalog/*`, `checkout/`, `order-status/<number>/`, **`GET /api/webstore/config/`** — `hours` comes from AppSetting `online_sales.hours` (Python weekdays 0=Mon … 6=Sun) plus `overrides` / `today` / `resume_label` from `StoreHoursOverride`. Home, Visit, footer, checkout, holds, and account build the schedule from that payload; `StoreHoursBlock` prints a two-column weekly grid plus dated **Holiday hours** lines (`Mon, Sep 7 (Labor Day): 9 AM to 6 PM, note.`) when overrides are in the 7-day window. Visit/Home `.vinfo` rows are label | value (brand-green small-cap labels). **`GET /api/webstore/public/announcements/`** feeds `AnnouncementBanner` (Layout, above `.hdr`), `AnnouncementCard` (Home / Visit / Shop), and `AnnouncementGallery`. Dash CRUD: `/announcements` (Studios, Manager+) and Settings → Store → Holiday & special hours.
- Staff catalog: **`WebStorePage`** (`/admin/web-store`), Admin workspace, Manager/Admin. (The web orders page and its `/api/webstore/orders/` staff API were removed 2026-10-21.)
- **Listing photos:** public grid, PDP, cart, and holds use the full gallery file with `object-fit: contain`. Click the PDP photo for `ListingLightbox` (full). Staff can still frame main / grid / thumb in Listing Studio.

**Online Sales (staff):** Listing Studio drop / multi-select opens `ListingPhotoEditorDialog` (Main 1600×1200 default; Full / Grid / Thumb chips; one Apply). `useListingDraft` autosaves title, price, and Facebook fields. Mark posted turns on when Posted URL is entered. Messages (`MessagesPanel`): owner chip + Owner column, Unassign, Mine filter; Resolve asks first. Reply sends `notify` (Email the customer / Post without email). Hold drawer: **Undo Complete** for a staff Complete misclick; **Reopen hold** still needs an internal note.

## Layouts

### MainLayout

- **Sidebar** (**252px**): workspace nav — pinned Essentials (Dashboard) + workspaces (Buying → Processing → Restoration → Retail → Online Sales → Deliveries → Studios → Facilities → Admin → HR); logo, version footer. Waiting-work badges come from `useNavBadgeCounts` (Messages = `needs_reply`; Parts Requests = live approvals / cancel asks / reviews) and roll up onto the workspace pip; a grey one (Needs attention: how many products) is a plain number and stays off the pip. **Overflow:** drawer paper and the nav scroll area use **`overflow-x: hidden`** (vertical scroll only); nav list is full-width with **`minWidth: 0`**; long labels **`noWrap`** + ellipsis (see **v2.2.4** `CHANGELOG`).
- **AppBar**: sticky, default color, user avatar + menu (logout)
- **Outlet** for page content
- Mobile: temporary drawer with hamburger toggle. Phone-shell routes (`showsPhoneTabBar`: `/dashboard`, `/today`, the superuser routines catalog) keep the hamburger, show logo + page title, and mount `PhoneTabBar` (Dashboard / Today) as an in-flow footer. A routine open on Today, and demo / edit, hide it so `RoutinePhoneBar` can own the bottom.
- Version in sidebar footer from `getAppVersion()` → `/api/core/system/version/`

**Floor pages (desk):** `FloorPage` + `FloorPageBand` + `FloorNav` (`frontend/src/navigation/floorNav.ts`, `frontend/src/components/layout/FloorPage.tsx`). Band is one 60px row on the runner green gradient: title 20/800, optional inline subtitle or chips, `FloorNav` on the right. The nav is identical on every page (white pill = active); nothing hangs below it. Content column is `maxWidth: 1440` on `dutyColors.paper` except Dashboard, which keeps the olive body. Cards use `dutyCardSx` / `dutyHeroSx` / `ColumnCard`. Phone tabs reuse the same ids and Dashboard / Today labels.

**Today (`/today`):** A compact clock card (clock in / break / clock out), today's routines (`MyWorkList`: Next up, then Do now red / Due soon amber / Later today grey, In progress, Coming up, Anytime, Done today), and Hours & pay. Routines open in place through the URL (`/dashboard?tab=myday&run=12`, or `&routine=&draft=`; `pages/routines/todayRunner.ts`; `/today` is the old address and redirects, since Dash Updates #7): the desk slides the shift column away and shows the phone runner beside the list, the phone shows it full screen. Old `/routines/run/...` links redirect there. Phone is `TodayPhone`; desk is `TodayDesk`. Counts come from one model (`myWork.ts` / `useMyWork`): the Today badge is everything due today (grey); the bell (`NotificationBell`, which replaced the old `!` nag, removed in #7) counts nagging runs with the rest of what waits on you.

**Hours & pay (on Today, `HoursPayPanel`):** This week's hours and hours left, with tags for near or at the weekly limit, flagged shifts and pending time changes. Then the current and past biweekly periods from `GET /hr/time-entries/my_pay/` (empty periods hidden) and recent shifts (tap one for Request time change). One Show pay toggle reveals dollars; it is local `useState` and resets on every visit. The hourly rate is never shown. Open by default on a desk (`?hours=0` folds it), where it fills the column and shows as many shifts as fit; folded by default on a phone (`?hours=1` opens it). **Weekly hours nag** (`hooks/useHoursNag.ts`, `HoursNagCard`): while clocked in, amber with an hour or less left, red at the limit (40, or 40 plus the overtime allowance the owner gave that person; `hours_limit` already includes it). Past it, Hours & pay shows a big red "Over your hours" box (`overHoursFlagLine` in `weekStatus.ts`), and People a red chip on the row and an alert on the employee drawer (`hours_flag`, `components/hr/OverHoursFlag.tsx`); it counts in the nag icon and the Today chip through `components/routines/nagSummary.ts`. Clocking in at the limit asks first (`ClockInLimitDialog`). **Forgotten clock-out:** a punch open 14h+ comes back from `GET /hr/time-entries/current/` with `stale`; the clock card becomes `ForgottenClockOutCard` (pick when you left, default the suggested time) and `POST /hr/time-entries/{id}/fix_forgotten/` closes it there and files a time change request (`apps/hr/services/forgotten_punch.py`). A plain self clock-out of a stale punch is refused (`stale_punch`).

### Staff navigation (workspace sidebar, 2026-05-30)

Shared module: **`frontend/src/navigation/`**

| File | Purpose |
|------|---------|
| `navItemCatalog.ts` | Single source of truth for all staff sidebar links |
| `slotCNavLayout.ts` | Lifecycle workspace groups + selector metadata |
| `navResolve.ts` | `resolveNavItem` / `resolveNavGroups` — role-filter layout into renderable items |
| `retailArchive.ts` | The pages on Retail > Archive, and which of them a person sees |
| `useStaffNav.ts` | Active route detection + navigation |
| `NavItemRow.tsx` | Shared row component |

Shell: **`frontend/src/components/layout/Sidebar.tsx`** — one workspace panel visible; sidebar clicks keep the current workspace (shared links like Search items); any other way in keeps the workspace you are in when it lists the page, else opens the lowest lifecycle # workspace that owns it (**`resolveWorkspaceForRoute`**); manual choice in `ecothrift.navC.workspace.v1.<user id>` (per person, so a shared register computer doesn't hand one person's workspace to the next). With no saved choice (`startWorkspaceId`, #86): a register computer starts in Retail, then the person's department's **Starts in** workspace (`user.employee.department_start_workspace`, set on Admin > Departments), then Buying. Only a workspace the person can see is picked; nothing is hidden. Open the switcher and press the assigned digit (`1`–`9`, `0` HR) or the short-name letter. Keys listen only while the menu is open. There is no Alt+digit shortcut.

**Retail** reads in its parts (2026-12-24): Register, Floor, Managers, then Test terminal and Archive after a line.

Adding a staff nav link: one object in `navItemCatalog.ts` + assign its id to a workspace in `slotCNavLayout.ts`. See **`frontend/src/navigation/README.md`**. Item flags: **`superuserOnly`** (dropped for non-`is_superuser` in `navResolve`) and **`openInNewWindow`** (`navUtils.navigateForNavItem` → `window.open(path, '_blank', 'noopener')`) — both used by **`blogStudio`** (Studios workspace).

### ConsigneeLayout

- **Top nav**: logo, My Items / My Payouts / Summary, Logout
- **Outlet** for page content
- Centered content, max-width 1200px

## Hidden UI (`web_ui_cleanup`)

Sidebar entries removed. Consignment bookmarks still work. Documents routes are off until that UI is tuned.

| Area | Hidden from nav | Routes |
|------|-----------------|--------|
| **Consignment (staff)** | Accounts, Items, Payouts (+ account detail) | `/consignment/accounts`, `/consignment/accounts/:id`, `/consignment/items`, `/consignment/payouts` |
| **Documents** | Account-menu link off. Pages stay in `frontend/src/pages/documents/`. | `/documents*` unwired — catch-all goes to Dashboard. Rewire when the UI is tuned. |

**HR (account menu):** Today (`/today`: punch, the day's routines with the runner in place, Hours & pay). Pay, the staff Routines list and My QA are gone (their URLs redirect to Today). Desk Dashboard / Today share `FloorNav` (same names as the phone tab bar). Digit 9 and letter L are free. **Admin:** Users (Employees first and default for Admin, Customers second; Managers only see Customers), Departments (directory + hub), Shifts, Routines / Routine Control (superuser — Routines, Sections), Time & payroll (superuser), Settings (System / Printing / Store / Assumptions / Retail QA / Permissions / AI for superusers). Retail QA Command Center stays on Cashier (`/admin/retail-qa`, Manager+). **Studios:** Label Studio, Floorplans, Blog Studio. **Consignee portal** (`/consignee/*`) unchanged.

## Settings page (owner, 2026-10-07)

`/admin/settings`: tabs are areas, and expandable sections sit inside each tab. A search box at the top finds any setting on any tab.
- **Tabs, in order:** Store · Thrift+ (Super User) · Buying · Inventory · Retail QA · Printing · AI (Super User) · People · System.
- **Deep links:** `?tab=&section=&key=` open the section and highlight the setting. The old tabs `assumptions` and `permissions` open Buying and People.

**Adding a setting:**
1. Give it an entry in `pages/admin/settings/settingsRegistry.ts`: label, help, tab, and kind (the editor).
2. Name it in exactly one section of `settingsLayout.ts`. `settingsRegistry.test.ts` fails when an entry has no home, or two homes.
3. If a section edits it with its own editor (store hours, the surcharge, Retail QA tables), make it a `custom` piece in `SettingsPieces.tsx`.

**Kinds (editors):**
- switch, text, money, date, list (chips), html (live preview in a sandboxed frame);
- readonly (shown, set elsewhere);
- the numeric kinds (fraction, percent, weight, days, count, and so on);
- `hidden` (edited on its own page);
- `state` (background-job data kept in the settings table: never a setting row; shown readable under System → Background jobs).

**Stages:**
- A section can be tagged `pre-launch`, such as Thrift+ → Launch.
- A `legacy` section hides behind "Show legacy". Remove it with one edit to the layout.

**On every row:**
- who changed it last, and when;
- **Undo** (`GET /api/core/settings/history/?key=`, then it puts back `old_value`);
- a lock icon on owner-only settings (`thrift_plus_*`, `pos.staff_purchases`; the server enforces it in `AppSettingViewSet._owner_only`).

**Unsorted:** a key the registry does not know shows under System → Unsorted, as raw JSON. It should stay empty.

## State Management

- **TanStack React Query** — server state (API data, caching, invalidation)
- **AuthContext** — auth state (user, login, logout)
- **No Redux** — local component state + React Query + context only

## Code Organization

- **api/** — one module per backend app: `core.api`, `accounts.api`, `hr.api`, `inventory.api`, `ai.api`, `pos.api`, `consignment.api`, **`buying.api`**, `client.ts`
- **hooks/** — one per domain: `useAuth`, `usePOS`, `useEmployees`, `useInventory`, **`useProcessingWorkspace`**, `useAI`, `useDashboard`, `useConsignment`, `useCashManagement`, `useSickLeave`, `useTimeClock`, `useTimeEntries`, **`useBuyingAuctions`**, **`useBuyingAuctionsInfinite`**, **`useBuyingAuctionSummary`**, **`useBuyingMarketplaces`**, **`useBuyingAuctionDetail`**, **`useBuyingManifestRows`**, **`useBuyingAuctionSnapshots`**, **`useBuyingWatchlist`**, **`useBuyingWatchlistInfinite`**, **`useEnhancementRequests`**, **`useNavBadgeCounts`**
- **pages/** — by section: `hr/`, `inventory/`, `pos/`, `consignment/`, `consignee/`, `admin/`, **`buying/`**, **`restoration/`**
- **types/** — one per app: `accounts.types`, `pos.types`, `inventory.types`, `consignment.types`, `hr.types`, **`buying.types`**, **`enhancementRequests.types`**, `common.types`

## Theme

Canonical staff colours: [`.ai/extended/brand.md`](brand.md). `theme/index.ts` — MUI `createTheme`:

- **Primary**: `#2e7d32` (Eco green), light `#60ad5e`, dark `#1b5e20` (theme file still lists `#005005`; new UI uses `#1b5e20`)
- **Secondary**: `#558b2f`
- **Typography**: Inter, Roboto, Helvetica, Arial; h4/h5/h6 fontWeight 600
- **Shape**: borderRadius 8
- **Component overrides**: MuiButton (textTransform none, fontWeight 500), MuiCard (subtle shadow). **Buying grid snappiness (v2.13.1):** **`MuiIconButton`** and **`MuiCheckbox`** — **`defaultProps.disableRipple: true`**, **`styleOverrides.root.transition: 'none'`** — reduces perceived lag on checkbox / star / thumbs / archive interactions in **`AuctionListDesktop`**.
- **Icons (T75):** Eco-Thrift's own set, one file: `frontend/src/icons/ecoIcons.tsx` (recipe at the top: 24 grid, 1.75 line, round caps; line = currentColor, a 15% wash, one kraft detail `var(--eco-icon-accent, #b8955f)`; page icons wash + exactly one kraft detail, action icons line only). `NOTES` (name, use, metaphor) and `ART` (drawing) per icon; `ECO_ICONS[name]` is an MUI `SvgIcon` component (`sx`, `fontSize`, `color` work). Sidebar `NavIconKey` = the set's names; `PageHeader` shows the route's sidebar icon. Buttons import `IconAdd`, `IconClose`... Look at them all: Admin > Icons (`/admin/icons`). New icons: add a NOTES line and an ART entry; `src/icons/ecoIcons.test.tsx` checks the recipe. Drawing kit (check, sheet, write): `workspace/icons/iconkit.py`.
- **Routines / Documents** chrome: `frontend/src/components/duty/tokens.ts` (`dutyColors`) — brand green for actions and pass; sage desk; ink is `#1a1f1c`, not navy.

## Nothing may shift the page (house rule)

**No element may push existing content up, down, or sideways when it appears.** A warning that pops in above a table moves the row the user was reaching for, which on a shop floor means a mis-click on a real item. This applies to alerts, banners, hints, inline validation, empty states, and "N items need attention" strips.

Enforced as an always-on rule in [`.cursor/rules/no-content-shift.mdc`](../../.cursor/rules/no-content-shift.mdc), because a rule that has to be looked up is a rule that gets broken while writing the component.

**The test before any `{cond ? <X/> : null}`:** can `cond` change while someone is looking at this screen? If yes, it is a violation. A conditional is only safe when it is fixed for the life of the record on screen — a note that either exists on this item or does not.

Use instead, in order of preference:

- **Always render it, change only what it says** — the alternate state is usually real information rather than blank space (`{unclaimed ? 'Mark where it is now.' : \`Measured from ${grade}.\`}`).
- **A reserved slot** — render the container at a fixed height whether or not it has content (`<Box sx={{ minHeight: 74 }}>{data ? <Thing /> : null}</Box>`).
- **Colour, not size** — borders switch colour at the same width; never add a border, padding or margin that was not there before.
- **A toast** (`notistack` `enqueueSnackbar`) — for the outcome of something the user just did.
- **A badge and a drawer** — for standing conditions the user reads when they choose to. See `StudioNotices.tsx` in TARS: conditions collect behind a header badge and open in a right drawer. The Enhancement **Requests** grabber is `position: fixed` on the bottom edge and fades in; it must never sit in document flow.
- **A modal** — for anything requiring an answer before continuing.

Cards and rows in a list must be **fixed height with every slot always rendered**, empty or not, so filling in a field never reflows the list beneath the hand. Prefer **dimming** a row that no longer applies over removing it.

**Do not** mount `<Alert>` into a page body. `RestorationQueueCard.tsx` and `TarsGradeTable.tsx` are the reference implementations.

## Universal object modal (Item first, 2026-10-28)

One modal per kind of object, opened from its id anywhere on the site. The **Item** modal is the model; product and order follow it.

- **Open it:** `<ObjectLink type="item" id={…} label={sku} />` or `<ItemSkuLink itemId sku />` (`components/objects/`). `MainLayout` puts one `ObjectModalProvider` around every staff page, so a link works on any page; a page wraps its own provider only to keep the open object in its URL (Inventory search `?open=item:5`, Orders). A link clicked inside the modal swaps its content with a Back arrow.
- **One API per object:** `GET /api/inventory/items/<id>/card/` (`services/item_card.py`) returns the whole card in one call; `?lite=1` is the hover card (a few queries). Read-only, staff only; cost shows because the item API already shows it to staff.
- **Layout:** header (photo, SKU with copy, title, brand · model, status and condition chips, tag price, retail, sold for) then sections that leave out empty rows: **Overview** (product, brand, model, category, condition, UPC, source, specs, notes) · **Where it is** (now, location, pallet, checked in who/when, tag printed, on the floor since, last scan) · **Money** (tag, retail, retail on the tag, retail check, manifest retail, cost estimate, sold for, store keeps, ThriftBucks, sale channel) · **Restoration** (only when there is a job: stage, scale, grade prices, bench, bench time, notes, work done) · **Journey** (one dated timeline: order, delivery, check-in, restoration, tag printed, history events, register sales, notes, count scans) · **Links** (product, order, check-in, restoration job, salvaged-from item, Inventory search).
- **Google it** (`GoogleItLink`, `components/objects/GoogleItLink.tsx`): sits next to the copy button in an object window's header (Item, Product) and opens a Google search for brand + title + model in a new tab (a word the title already has is not repeated; "Generic" skipped). Every object window uses this one component.
- **Edit:** the modal is read-only; **Edit** swaps in the existing editor (`ItemManagePanel`, its save and print) with "Back to the item". No new edit paths in the modal.
- **Size:** desktop a large dialog (two columns: facts left, Restoration / Journey / Links right); phone (`sm` and below) a full-screen sheet, one column.
- **Hover card** (`ItemPeek`): wrap an item name in a list with `<ItemPeek itemId>`. Desktop: shows after ~0.3 s of hover and **follows the mouse** at a 16 px offset like the Dashboard Sales chart tooltip, flips near the window edge, never catches the mouse (`pointer-events: none`) and hides when the mouse leaves the name (Bill, 2026-10-28); click the SKU for the full item. The lite card starts loading the moment the mouse arrives and stays cached a minute. Phone: a small (i) after the name, or a long press; that card stays anchored and has "Open the full item". Used on Restoration Overview (name and SKU), Processing's checked-in table (title cell), and every `ObjectLink type="item"` (Inventory search, Processed items, Shrink, Sold online).
- **Retail windows (2026-11-02, Dash Updates #37/#48):** `register` (`RegisterWindow`, `GET /api/pos/registers/<id>/card/`, `apps/pos/register_card.py`), `drawer` (`DrawerWindow`, #36, `GET /api/pos/drawers/<id>/card/`, `apps/pos/drawer_card.py`: cash now by bill and coin, every count with expected and the difference, the day's journey; blind while open for non-managers: expected, difference and cash by method left out by the server; non-managers see today's drawers only; opens from the Drawers page "This drawer", the Register window's Drawer line and the terminal's Drawer chip), `history` (`TransactionsWindow`: its id is the scope as one string, `historyKey({register|drawer|member|cashier, from, to, title})`, read by the carts list + summary) and `sale` (`SaleWindow`: the shared `SaleDetail`). Files in `components/pos/windows/`; English/Spanish in `retailCopy.ts`; the shared look (`Section`, `Facts`, `CopyId`, `Stat`, `Timeline`) is `components/objects/windowParts.tsx`, also used by the Item window.
- **The next object** (product, order, …) copies this: one `…/card/` endpoint, one `…Card.tsx` body inside `ObjectModal`, the same header → sections → journey → links order, read-only with Edit handing over to the existing editor.

## Add photo and the photo drawer (Dash Updates #82, 2026-11-10)

**Every staff screen that asks for a photo uses `components/photos/AddPhoto.tsx`.** Never write a new `<input type="file" accept="image/*">` on a staff screen.

- `<AddPhoto onPhotos={(files) => ...} />` is the button. `multiple`, `max`, `label`, `usedWhere` (the screen's name; a drawer photo then reads "Used in ...") and any MUI Button prop. `AddPhotoTrigger` (render prop) and `useAddPhoto` give the same choices behind a trigger of your own (a drop box, a tile).
- Three ways, always: Take photo, Photo drawer, From files. Order: phone = Take photo, Photo drawer, From files; computer = Photo drawer, From files, Take photo (`photoMethods.ts`; a phone is a window under 900 px or a touch-only device, asked of the real window so the desk's phone frame still counts as a computer). Take photo is the phone's own camera on a phone and a webcam window (`CameraDialog`) on a computer.
- The control hands back plain `File` objects, so each screen keeps its own upload call and its own shrink step.
- The drawer: Home > **Photo drops** (`/photo-drops`, `pages/photoDrops/PhotoDropsPage.tsx`), crop and rotate only (`PhotoTouchUp`). API `/api/core/photo-drops/` (`apps/core/photo_drops.py`, `services/photo_drops.py`): mine only, JPEG at most 2048 px plus a 480 px thumbnail under `photo-drops/<user id>/`, `used/` marks it, 30-day clean-up. The drawer list refetches every 4 seconds while it is on screen.
- Left alone on purpose: the customer Thrift+ app, the staff screens that photograph a member's face (see the #82 report), the key camera, the delivery driver's run, Social Studio's phone app, the article editor's inline image, and pickers for graphics or documents (label backgrounds, floorplan art, resumes, I-9 scans, CSV, JSON, PDF).

## Error toasts say the server's words (2026-10-28)

A failed API call never shows "Request failed with status code 403". The API client (`api/client.ts`) puts the server's own words on every failed request's `message` (`detail`, `error` or the first non-field error), so the many `err instanceof Error ? err.message : fallback` toasts read right. For new code use `apiErrorMessage(err, fallback)` (`utils/apiError.ts`): server words, else the error's message, else the fallback. View as's 403 (`code: VIEW_AS_READ_ONLY`) always says **"View as is read-only. Use Back to make changes."**

## Buying — desktop auction list (`AuctionListDesktop`, v2.18.0 list columns + layout; v2.13.1 grid perf; need v2.14.0)

Staff **`/buying/auctions`** on **`md+`** uses **MUI X DataGrid** with **checkbox** selection. **v2.18.0:** columns **`Top category %`** (lead category word + share), **`P/R %`**, **Category** hover (full retail-weighted mix + **From Manifest** / **AI Estimate**); **expand** column header **expand all / collapse all** for the page; **compact** cell/header padding and **vertical centering**. **Expand/collapse** per row for the inline detail strip is the **last** column (after **Time left**). Multiple rows may be expanded. Expanded row shows a compact **pipe-separated** metrics strip under the row via **`slots.row`** + **`getRowHeight`** (**`GridRow`** wrapper). **Shift+click** a row toggles expand without navigating.

**Performance:** Column **`GridColDef[]`** is built **once** (stable `useMemo` deps: admin flag + callbacks); frequently changing values (**`watchlistIds`**, **`rows`**, selection, sort model, **expanded ids** `Set`) live in a **`useRef`** (`GridCellState`) read inside **`renderCell`** / **`renderHeader`** so optimistic watch/thumbs/archive updates **do not** replace the entire columns array (avoids full-grid re-renders). **`TimeRemainingCell`** subscribes to its own 1 s timer when **`end_time`** is within the live window — parent **`countdownTick`** from **`useLiveBuyingCountdownTick`** is kept for mobile but **void**’d in desktop columns so it does not invalidate column memo every second. **`useBuyingWatchlistToggleMutation`** optimistically sets **`watchlist_sort`** on the auction row via **`patchAllBuyingAuctionLists`** so the star cell’s row data updates. Mutations use **`void queryClient.cancelQueries`** instead of **`await`** before optimistic patches.

**v2.19.0 (see `CHANGELOG`):** Auction list/watchlist rows use **`my_thumbs_up`** (highlight) and **`thumbs_up_count`** (tally); default ordering **`-watchlist_sort,-thumbs_up_count,-priority,-need_score`**; **`normalizeBuyingListOrdering`** in **`buyingAuctionList.ts`** maps legacy **`thumbs_up`** sort tokens for stored session ordering.

**v2.19.1 (see `CHANGELOG`):** **`useBuyingValuationInputsMutation`** — `cancelQueries` for detail, **`setQueryData` before predicate** `invalidateQueries` (excludes the written detail), **`onError`** snackbar. **`AuctionDetailPage`** `scheduleDebouncedManifestInvalidate` only **`manifest_rows`** + **`auctions/summary`**. **`AuctionValuationCard`**: **pending** readouts, **select all** on **ValuationInlineField** focus.

**v2.18.2 (see `CHANGELOG`):** List hooks avoid refetch-on-mount churn (`refetchOnMount: false`, `staleTime`); bulk thumbs/watch/archive no longer invalidate full list queries (trust optimistic patches + `removeAuctionFromAllBuyingLists` where needed). Single-row archive uses **`useBuyingArchiveGrace`** (2 s cancel window, pulse on icon). Neighbor page prefetch. **`AuctionSecondaryCard`**: max-bid gauge **0 → break-even**; shared dark tooltip on tiles + chart. **`AuctionValuationCard`**: category mix **Units** + footer total. UI patterns: **`.ai/extended/ux-spec.md`**.

## Vite Config

`vite.config.ts`:

- Port 5173
- **Proxy**: `/api` and `/db-admin` (Django `contrib.admin`) → `http://127.0.0.1:8000`. **`/admin/*`** is **not** proxied — it is served by Vite as the React SPA (in-app admin pages: settings, users, etc.).
- Build: `dist`, no sourcemaps

**Guardrail — Django admin vs React `/admin/*`:** Do **not** add `path('admin/', admin.site.urls)` in `ecothrift/urls.py` or a Vite proxy of **`/admin`** to Django. That breaks **hard refresh** and direct URLs for React staff routes (`/admin/settings`, `/admin/users`, `/admin/pos-setup`, …). Keep Django **contrib.admin** at **`/db-admin/`** only; exact `/admin` may redirect to `/db-admin/` for bookmarks. See archived initiative **`.ai/initiatives/_archived/django_admin_legacy_navigation.md`**.

## Version Display

Sidebar footer shows `v{appVersion.version}` from `getAppVersion()` → `/api/core/system/version/`. The backend reads semver from repo root `.version` (no `v` prefix in the JSON `version` field).

---

## Frontend Inventory UX Updates (Post-1.4.0 Pass)

- `OrderDetailPage` now includes a destructive reset path with a guided modal:
  - loads reverse-sequence artifact preview from `delete-preview`,
  - requires typed order-number confirmation,
  - executes purge via `purge-delete`,
  - redirects back to order list on success.
- Preprocessing section was restructured into a 3-step accordion workflow:
  1) Upload Manifest CSV,
  2) Review Raw Manifest Sample,
  3) Map + Standardize Manifest.
- Accordions now support multi-open behavior (multiple sections can be open concurrently).
- Raw manifest sample behavior:
  - server query capped to top 100 rows,
  - search input filters against full raw manifest server-side,
  - table viewport tuned for approximately 10 visible rows before vertical scroll.
- Standardized preview behavior:
  - preview request capped to top 100 normalized rows,
  - search input filters against full normalized result server-side (`search_term`),
  - table viewport tuned for approximately 20 visible rows before vertical scroll.
- Sidebar nav consistency pass:
  - Inventory and POS now use collapsible grouped sections (matching HR behavior),
  - prevents visual "spill" between unrelated menu groups.

## Frontend Inventory UX Updates (1.5.0 Pass)

- Preprocessing extracted into a dedicated standalone page (`PreprocessingPage.tsx` at `/inventory/orders/:id/preprocess`):
  - 3-step chip-based MUI Stepper: Upload Manifest → Standardize Manifest → Set Prices (optional)
  - Full-width spacious layout with no accordions; each step is an open flat content area
  - Forward/back navigation between all steps at all times
  - From Step 3, the only forward action is "Go to Item Processor"
- `OrderDetailPage` simplified: the full preprocessing accordion block (~260 lines) removed; replaced with a single "Open Preprocessing" card button navigating to the new route
- Pre-arrival pricing Step 3 redesign:
  - Removed pricing mode toggle (`% of Retail` vs `Manual`)
  - `Retail %` input and "Apply to All" button always visible as a tool at the top
  - Added "Clear All" button
  - All proposed price inputs always editable (no `disabled` prop)
  - Removed explicit "Save Prices" button; auto-save triggers on Apply All, Clear All, and individual field blur
  - Saving indicator (spinner + "Saving..." text) shown during in-flight API calls
- `retail_value` mapping enforced as required at standardization step:
  - `handleStandardizeManifest` blocks and shows a warning snackbar if `retail_value` has no source header mapped
  - Step 3 shows a warning Alert for any rows missing `retail_value`, explaining they will be skipped by "Apply to All"
- Infinite render loop bug fixed:
  - `manualPrices` initialization `useEffect` now depends on stable `rowsKey` string (row IDs joined) instead of `manifestRows ?? []` array reference which created a new array each render

## Frontend AI Preprocessing (1.6.0)

### New Files
- `frontend/src/api/ai.api.ts` — `sendAIChat()`, `getAIModels()`
- `frontend/src/hooks/useAI.ts` — `useAIModels()`, `useAIChat()`
- `frontend/src/components/common/ModelSelector.tsx` — Reusable Claude model dropdown, persisted to localStorage
- `frontend/src/components/inventory/RowProcessingPanel.tsx` — Flat-form AI cleanup + matching + review component
- ~~`MatchReviewPanel.tsx`, `FinalizePanel.tsx`, `ProductMatchingPanel.tsx`~~ — legacy ManifestRow-era match panels, **deleted 2026-06-10** (unmounted dead code; Fable audit F2 — current flow uses `PreprocessingMatchCell` in Final Decisions)
- `frontend/src/hooks/useStandardManifest.ts` — Formula-based state (replaces old rules-based)
- `frontend/src/components/inventory/StandardManifestBuilder.tsx` — Expression text input with autocomplete

### Key Components

**RowProcessingPanel** (`components/inventory/RowProcessingPanel.tsx`) — **Step 2 offline AI Cleanup only** (2026-04+):

- Download standardized cleanup CSV (`useDownloadCleanupCsv` → **`GET …/download-cleanup-csv/`**).
- Upload Grok **12/13-column** or legacy **7-column narrow** CSV; client validation via **`parseCleanupCsv`** (`cleanupCsv.ts`).
- Parent **`PreprocessingPage`** toolbar **Run Cleanup** posts validated rows to **`apply-cleanup-csv`**.
- Upload log + **`soft_warnings`** alert after apply.

**Removed from this panel (legacy — API hooks still in `useInventory.ts`):** in-app model selector, batch size, concurrency worker pool, expandable AI suggestion rows, Run/Pause/Cancel for **`ai-cleanup-rows`**. Planned restoration via slim batch endpoint — see [`preprocessing_ai_cleanup_review`](../initiatives/_archived/preprocessing_ai_cleanup_review.md).

### Routing Changes
- `/inventory/preprocessing` — Reads `lastPreprocessOrderId` from localStorage, redirects to `/inventory/preprocessing/:id` or shows message
- `/inventory/preprocessing/:id` — `PreprocessingPage`
- `/inventory/orders/:id/preprocess` — Legacy redirect to `/inventory/preprocessing/:id`
- `/inventory/processing` — `ProcessingEntryRedirect` (`?order=` supported; else eligible PO list + `lastProcessingOrderId`)
- `/inventory/processing/:id` — `ProcessingWorkspacePage` (Item Processor workspace)
- `/inventory/processing-legacy` — `ProcessingPage` (legacy batch grid + drawer)
- Sidebar: "Preprocessing" entry added between "Orders" and "Processing" in Inventory section

### Render Loop Fix (1.6.0)
- `PreprocessingPage.tsx` `useEffect` for templateName: replaced `order` object dependency with scalar `orderVendorCode` and `orderPreviewTemplateName`
- `rawManifestParams` useMemo: changed `order?.manifest_file` (object ref) to `!!order?.manifest_file` (boolean)
- `matchSummary` prop: memoized with `useMemo` instead of inline object literal

## Processing Page Overhaul (1.9.0)

### New Files
- `frontend/src/hooks/useLocalPrintStatus.ts` — polls `/health` every 30s; returns `{ online, version, printersAvailable, lastChecked }`
- `frontend/src/components/inventory/ProcessingDrawer.tsx` and `ProcessingStatsBar.tsx` — history: removed 2026-10-21 with the old Processing page; the Item Processor is `ProcessingWorkspacePage`.

### ProcessingPage.tsx (redesign)
- **Layout**: "Command Center + Side Drawer" — PageHeader → Order Context Bar → Scanner Card → Tabbed Queue Card → Stats Bar + right-anchored Drawer
- **Order selector**: MUI `Autocomplete` with search, vendor name, status chips per option
- **Progress ring**: `CircularProgress` (determinate, 52px) overlaid with `%` text; stats chips for on-shelf/pending/batch counts
- **Scanner input**: always-visible `TextField` with F2 hotkey; Enter finds item by SKU and opens Drawer
- **Tabs**: `Batches (N)` / `Items (N)` / `Checked In (N)` with MUI `Badge` counts; compact DataGrid per tab
- **Items tab**: checkbox `checkboxSelection` for bulk; `rowSelectionModel` uses `{ type: 'include', ids: Set<number> }`; floating "Bulk Check-In" button when selection > 0
- **Checked In tab**: sorted `checked_in_at` desc; per-row printer icon reprint button
- **ProcessingDrawer**: source context `Accordion` (collapsed), Copy from Last button, form fields, print toggle, Save/Check-In/Reprint/Next buttons; auto-focuses first field on open
- **Batch label printing**: `printBatchLabels()` sends N `/print/label` calls via `Promise.allSettled` with 200ms stagger; `printProgress` state drives inline Alert
- **Auto-advance**: `advanceToNext()` finds next item in queue by index after check-in; toggle in StatsBar
- **Sticky defaults**: `processing_sticky_defaults` in localStorage; loaded on drawer open for empty fields
- **Hotkeys**: single `keydown` listener — F2, Ctrl+Enter, Escape, Ctrl+P, N
- **useItems / useBatchGroups**: now accept `enabled` param (false when no order selected)
- **queueNotBuilt**: triggers on `delivered` OR `processing` status with zero items
