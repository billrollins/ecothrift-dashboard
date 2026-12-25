import type { NavItemDef } from './navTypes';

/** Single source of truth for staff sidebar links (post web_ui_cleanup). */
export const NAV_ITEM_CATALOG: Record<string, NavItemDef> = {
  dashboard: {
    id: 'dashboard',
    path: '/dashboard',
    label: 'Dashboard',
    icon: 'overview',
  },
  today: {
    id: 'today',
    path: '/today',
    label: 'Today',
    icon: 'today',
    // Routines and Hours & pay open inside Today.
    pathAliases: ['/routines', '/pay'],
  },
  /** Every photo dropped into the photo drawer (#93); in Processing since 2026-11-13 (was the avatar menu). */
  photoDrops: {
    id: 'photoDrops',
    path: '/photo-drops',
    label: 'Photo drops',
    icon: 'upload',
  },
  /** Photo projects (owner 2026-11-24): scan a tag, take a photo, Grok cleans up a copy. */
  photoProjects: {
    id: 'photoProjects',
    path: '/photo-projects',
    label: 'Photo projects',
    icon: 'scan',
  },
  /** Dash Home tabs (2026-11-13): HR, Calendar and Messages; icons for the tab bars only. */
  homeHr: {
    id: 'homeHr',
    path: '/dashboard?tab=hr',
    label: 'HR',
    icon: 'staff',
  },
  homeCalendar: {
    id: 'homeCalendar',
    path: '/dashboard?tab=calendar',
    label: 'Calendar',
    icon: 'calendar',
  },
  homeMessages: {
    id: 'homeMessages',
    path: '/dashboard?tab=messages',
    label: 'Messages',
    icon: 'messages',
  },
  routines: {
    id: 'routines',
    path: '/routines',
    label: 'Routines',
    icon: 'routine',
  },
  documents: {
    id: 'documents',
    path: '/documents',
    label: 'Documents',
    icon: 'documents',
    // Parked: pages exist, routes and account-menu link are off until a later tune.
  },
  orders: {
    id: 'orders',
    path: '/inventory/orders',
    label: 'Orders',
    icon: 'purchaseOrder',
  },
  preprocessing: {
    id: 'preprocessing',
    path: '/inventory/preprocessing',
    label: 'Preprocessing (old)',
    icon: 'manifest',
  },
  grokIntake: {
    id: 'grokIntake',
    path: '/buying/grok',
    label: 'Grok Bot',
    // Dash #321: what Grok Bot sent from B-Stock (orders, manifests) and what loaded; a PO only on the owner's click.
    icon: 'inbound',
    keywords: 'grok bot b-stock bstock intake orders wins files uploads',
  },
  prepSteps: {
    id: 'prepSteps',
    path: '/prep/steps',
    label: 'Preprocessing',  // Bill 2026-12-07: the manifest work is called Preprocessing (Truck Prep is processing's truck plan).
    icon: 'manifest',
    keywords: 'preprocessing manifest prep truck steps',
  },
  receiving: {
    id: 'receiving',
    path: '/inventory/receiving',
    label: 'Receiving',
    icon: 'inbound',
  },
  processing: {
    id: 'processing',
    path: '/inventory/processing',
    label: 'Processing',
    icon: 'processing',
  },
  // Items customers brought back, with the four one-tap actions (Dash Updates #83). Every staff login.
  processingReturns: {
    id: 'processingReturns',
    path: '/inventory/returns',
    label: 'Returns',
    icon: 'undo',
    keywords: 'returned customer return came back price again scrap restoration',
  },
  // Items reported from the floor with "Report a problem", with the four one-tap actions (Dash Updates #84). Every staff login.
  processingFloorIssues: {
    id: 'processingFloorIssues',
    path: '/inventory/floor-issues',
    label: 'Floor issues',
    icon: 'fixit',
    keywords: 'floor issue problem broken damaged missing parts dirty wrong price bad tag report came back',
  },
  // A full page of photos and the title, taped to a closed box (Dash Updates #95). Every staff login.
  processingPhotoSheets: {
    id: 'processingPhotoSheets',
    path: '/inventory/photo-sheets',
    label: 'Photo sheets',
    icon: 'printables',
    keywords: 'photo sheet print photos box picture title template what is inside',
  },
  // The 100-photo test (Dash Updates #264): one item under the camera, the AI picks its manifest line. Every staff login.
  /** Specials (#285, owner 2026-12-11): every special deal lives here; first the 2026 White Elephant tags and Convert. */
  specials: {
    id: 'specials',
    path: '/processing/specials',
    label: 'Specials',
    icon: 'printables',
    keywords: 'specials white elephant gift wrap convert tags deal x-rated kids generic',
  },
  /** THE BINS (#322, owner 2026-12-17): put stagnant stock in the weekly bins and print its pink bin label. */
  bins: {
    id: 'bins',
    path: '/processing/bins',
    label: 'THE BINS',
    icon: 'printables',
    keywords: 'bins the bins weekly bin label pink flush sale cheaper every day free thursday convert',
  },
  lightBox: {
    id: 'lightBox',
    path: '/processing/light-box',
    label: 'Light box',
    icon: 'scan',
    keywords: 'light box lightbox photo camera barcode upc match manifest line check in station test',
  },
  // #87: who did what today and how the room is doing. Leads and the owner, like Retail's Command Center.
  processingCommandCenter: {
    id: 'processingCommandCenter',
    path: '/processing/command-center',
    label: 'Command Center',
    icon: 'commandCenter',
    roles: ['Manager', 'Admin'],
    need: ['processing:manage', 'admin:manage'],
  },
  // #87: the same page with only your own line, for every processor.
  processingMyNumbers: {
    id: 'processingMyNumbers',
    path: '/processing/my-numbers',
    label: 'My numbers',
    icon: 'reportCard',
  },
  inventoryWorkbench: {
    id: 'inventoryWorkbench',
    path: '/inventory/search',
    label: 'Search',
    icon: 'findItem',
    // Inventory left the workspace list (#67): its pages are shortcuts in the workspaces that use them.
    area: 'inventory',
  },
  // Weekly numbers per category: in, out, on hand, supply, stale, recovery, flags (inventory review, owner 2026-10-22).
  inventoryReview: {
    id: 'inventoryReview',
    path: '/inventory/review',
    label: 'Review',
    icon: 'reports',
    area: 'inventory',
  },
  floorplans: {
    id: 'floorplans',
    path: '/floor-ops/floorplans',
    label: 'Floorplans',
    icon: 'floorplan',
    // Studios opens to every staff login for Social Studio (2026-10-21); the rest stay managers'.
    roles: ['Manager', 'Admin'],
    need: ['floorplan:write', 'studios:manage'],
  },
  inventoryCount: {
    id: 'inventoryCount',
    path: '/inventory/count',
    label: 'Run count',
    icon: 'count',
    area: 'inventory',
  },
  // Every inventory with its numbers; each opens to Summary / Shrinkage / Order estimates / Sessions
  // (inventory_effort Phase 6, owner 2026-10-06).
  inventories: {
    id: 'inventories',
    path: '/inventory/inventories',
    label: 'Inventories',
    icon: 'inventories',
    roles: ['Manager', 'Admin'],
    need: ['inventory.inventories:manage', 'inventory:manage'],
  },
  // Pricing standards (#180): commodities hold one steady price; deep stock steps down on approval.
  pricingStandards: {
    id: 'pricingStandards',
    path: '/inventory/pricing-standards',
    label: 'Pricing standards',
    icon: 'reprice',
    roles: ['Manager', 'Admin'],
    need: ['inventory.inventories:manage', 'inventory:manage'],
  },
  prFixit: {
    id: 'prFixit',
    path: '/inventory/pr-fixit',
    label: 'PR Fix-it',
    icon: 'fixit',
    area: 'inventory',
  },
  // Wrong tags found on the floor, traced to who checked them in (retail_tags_and_social Phase 1).
  // Everyone: managers see every one, others the tags they checked in or found.
  tagErrors: {
    id: 'tagErrors',
    path: '/inventory/tag-errors',
    label: 'Tag errors',
    icon: 'productReview',
    area: 'inventory',
  },
  // Its own page since Retail V2 (2026-12-24): scan, a New Price, or let the AI choose. Was PR Fix-it's reprice tab.
  quickReprice: {
    id: 'quickReprice',
    path: '/retail/quick-reprice',
    label: 'Quick reprice',
    icon: 'reprice',
    keywords: 'new price reprice ai choose scan price tag',
    area: 'inventory',
  },
  // Retail V2 (Bill 2026-12-24): what sat 30 days at one Price; each gets a New Price or goes in THE BINS.
  needsAttention: {
    id: 'needsAttention',
    path: '/retail/attention',
    label: 'Needs attention',
    icon: 'watchlist',
    keywords: 'needs attention flag thriftbucks 10% 30 days new price the bins slow',
    area: 'inventory',
  },
  vendors: {
    id: 'vendors',
    path: '/inventory/vendors',
    label: 'Vendors',
    icon: 'vendor',
  },
  posTerminal: {
    id: 'posTerminal',
    path: '/pos/terminal',
    // "Register" (Bill 2026-11-04, #67); it will hold checkout and returns.
    label: 'Register',
    icon: 'register',
  },
  posTestTerminal: {
    id: 'posTestTerminal',
    path: '/pos/test',
    label: 'Test terminal',
    // Always on the training register, any computer: practice and new roll-outs (owner, 2026-10-16).
    icon: 'register',
    roles: ['Employee'],
    need: ['pos.terminal:use', 'cashier:work'],
  },
  posDrawers: {
    id: 'posDrawers',
    path: '/pos/drawers',
    label: 'Drawers',
    icon: 'cashDrawer',
  },
  // The office cash, the safe and the bank (Retail 5): managers and the owner; a cashier's drops are on Drawers.
  posCash: {
    id: 'posCash',
    path: '/pos/cash',
    // "Cash Drops" (Bill 2026-11-04, #67): the drops, the safe and the bank deposit; its redesign is its own update.
    label: 'Cash Drops',
    icon: 'cash',
    roles: ['Manager', 'Admin'],
    need: ['pos.cash:manage', 'cashier:manage'],
  },
  posTransactions: {
    id: 'posTransactions',
    path: '/pos/transactions',
    label: 'Transactions',
    icon: 'receipt',
  },
  // A cashier finishes an online join on a phone beside her, away from the register (owner 2026-10-16). All staff.
  // It opens the Thrift+ Staff app (owner 2026-10-16), on its Finalize tab.
  thriftPlusFinalize: {
    id: 'thriftPlusFinalize',
    path: '/staff/find',
    pathAliases: ['/staff/finalize', '/staff/scan'],
    label: 'Thrift+ Staff', // the staff app (owner 2026-10-16): Finalize, Members, Scan, Join QR
    icon: 'thriftPlus',
  },
  // Thrift+ member lookup (owner 2026-10-20): Find, then the member's card. All staff.
  thriftPlusMembers: {
    id: 'thriftPlusMembers',
    path: '/pos/members',
    label: 'Thrift+ members',
    icon: 'thriftPlus',
  },
  posPrintables: {
    id: 'posPrintables',
    path: '/pos/printables',
    label: 'Printables',
    icon: 'printables',
    // On the Archive page since 2026-12-24, so no workspace gives it its area any more.
    area: 'cashier',
  },
  // The Retail pages nobody used for weeks (navigation/retailArchive.ts), one page (Bill 2026-12-24). Its row lights up
  // on them too, so an archived page still says where you are.
  retailArchive: {
    id: 'retailArchive',
    path: '/retail/archive',
    pathAliases: [
      '/inventory/count', '/inventory/inventories', '/inventory/pr-fixit', '/inventory/pricing-standards',
      '/inventory/review', '/pos/printables',
    ],
    label: 'Archive',
    icon: 'archive',
    // Whoever may open one of the pages on it.
    seenWithAnyOf: [
      'inventoryCount', 'inventories', 'prFixit', 'pricingStandards', 'thriftPlus', 'inventoryReview', 'posPrintables',
    ],
  },
  deliverySchedule: {
    id: 'deliverySchedule',
    path: '/pos/deliveries/schedule',
    pathAliases: ['/pos/deliveries/desk/schedule', '/pos/deliveries/field/schedule'],
    label: 'Schedule',
    icon: 'calendar',
  },
  deliveryTable: {
    id: 'deliveryTable',
    path: '/pos/deliveries/table',
    pathAliases: ['/pos/deliveries/desk/table', '/pos/deliveries/field/table'],
    label: 'Table',
    icon: 'deliveryList',
  },
  wishlist: {
    id: 'wishlist',
    path: '/buying/wishlist',
    label: "Today's best",
    // The morning list: auctions worth bidding on, each with a buy-at-or-under max.
    icon: 'wishlist',
  },
  estimateProfit: {
    id: 'estimateProfit',
    path: '/buying/estimate',
    label: 'Estimate Profit',
    // Paste a B-Stock link or drop its manifest: what a Target lot brings in, and the most to bid.
    icon: 'assumptions',
  },
  auctions: {
    id: 'auctions',
    path: '/buying/auctions',
    label: 'Auctions',
    // Rebuilt (Bill 2026-11-06): live lots, what each brings in, bid up to at 20% landed, room left.
    icon: 'auction',
  },
  auctionsOld: {
    id: 'auctionsOld',
    path: '/buying/auctions-old',
    label: 'Auctions (old)',
    icon: 'auction',
  },
  watchlist: {
    id: 'watchlist',
    path: '/buying/watchlist',
    label: 'Watchlist',
    icon: 'watchlist',
  },
  reportCards: {
    id: 'reportCards',
    path: '/buying/report-cards',
    label: 'Report cards',
    // Won trucks: predicted vs what they sold for (the valuation's check).
    icon: 'reportCard',
  },
  assumptions: {
    id: 'assumptions',
    path: '/admin/assumptions',
    label: 'Assumptions',
    icon: 'assumptions',
    roles: ['Manager', 'Admin'],
    need: ['settings:write', 'admin:manage'],
  },
  posSetup: {
    id: 'posSetup',
    path: '/admin/pos-setup',
    label: 'POS setup',
    icon: 'registerSetup',
    roles: ['Manager', 'Admin'],
    need: ['pos.setup:write', 'cashier:manage'],
  },
  onlineSalesListings: {
    id: 'onlineSalesListings',
    path: '/online-sales/listings',
    label: 'Listings',
    icon: 'listing',
    roles: ['Manager', 'Admin'],
    need: ['online_sales.listings:manage', 'online_sales:manage'],
  },
  onlineSalesHolds: {
    id: 'onlineSalesHolds',
    path: '/online-sales/holds',
    label: 'Holds',
    icon: 'hold',
    roles: ['Manager', 'Admin'],
    need: ['online_sales.listings:manage', 'online_sales:manage'],
  },
  onlineSalesCustomers: {
    id: 'onlineSalesCustomers',
    path: '/online-sales/messages',
    label: 'Messages',
    icon: 'messages',
    roles: ['Manager', 'Admin'],
    need: ['users.customers:manage', 'online_sales:manage'],
  },
  // Employees is first and default for Admin; Managers only see Customers.
  users: {
    id: 'users',
    path: '/admin/users',
    label: 'Staff',
    icon: 'staff',
    roles: ['Manager', 'Admin'],
    need: ['users.staff:manage', 'users.customers:manage', 'people:manage'],
  },
  // The Users page's Members tab, in Retail (#67: customers live in Retail). The same people who open it today.
  customers: {
    id: 'customers',
    path: '/admin/users',
    query: 'tab=members',
    label: 'Customers',
    icon: 'thriftPlus',
    roles: ['Manager', 'Admin'],
    need: ['users.customers:manage', 'people:manage'],
  },
  departments: {
    id: 'departments',
    path: '/admin/departments',
    label: 'Departments',
    icon: 'departments',
    roles: ['Manager', 'Admin'],
    need: ['hr.department:write', 'admin:manage'],
  },
  permissions: {
    id: 'permissions',
    path: '/people/permissions',
    label: 'Permissions',
    icon: 'permissions',
    roles: ['Manager', 'Admin'],
    need: ['people.permissions:read', 'people:manage'],
  },
  settings: {
    id: 'settings',
    path: '/admin/settings',
    pathAliases: ['/admin/assumptions', '/admin/permissions'],
    label: 'Settings',
    icon: 'settings',
    roles: ['Manager', 'Admin'],
    need: ['settings:write', 'admin:manage'],
  },
  labelStudio: {
    id: 'labelStudio',
    path: '/admin/label-studio',
    label: 'Label Studio',
    icon: 'labelDesign',
    roles: ['Manager', 'Admin'],
    need: ['labels:write', 'studios:manage'],
  },
  tars: {
    id: 'tars',
    path: '/restoration/bench',
    label: 'Bench',
    icon: 'workbench',
  },
  restorationQueue: {
    id: 'restorationQueue',
    path: '/restoration/overview',
    pathAliases: ['/restoration/queue'],
    label: 'Overview',
    icon: 'repairQueue',
  },
  restorationPartsRequests: {
    id: 'restorationPartsRequests',
    path: '/restoration/parts-requests',
    label: 'Parts Requests',
    icon: 'parts',
  },
  restorationTracking: {
    id: 'restorationTracking',
    path: '/restoration/tracking',
    label: 'Restoration list',
    icon: 'repairQueue',
  },
  restorations: {
    id: 'restorations',
    path: '/restoration/overview',
    pathAliases: ['/restoration/queue'],
    label: 'Restoration',
    icon: 'restoration',
    area: 'restoration',
  },
  /** @deprecated Prefer `restorations` - kept for preference migration. */
  restorationReturns: {
    id: 'restorationReturns',
    path: '/restoration/overview',
    pathAliases: ['/restoration/queue', '/inventory/restorations'],
    label: 'Restoration',
    icon: 'restoration',
    area: 'restoration',
  },
  /** Retail makes the day's post here (Lane F Phase 2); every staff login. */
  socialStudio: {
    id: 'socialStudio',
    path: '/studios/social',
    label: 'Social Studio',
    icon: 'listing',
    keywords: 'facebook post photos marketing',
  },
  announcements: {
    id: 'announcements',
    path: '/announcements',
    label: 'Announcements',
    icon: 'announce',
    roles: ['Manager', 'Admin'],
    need: ['announcements:manage', 'studios:manage'],
  },
  blogStudio: {
    id: 'blogStudio',
    path: '/blog-studio',
    label: 'Blog studio',
    icon: 'blog',
    superuserOnly: true,
    openInNewWindow: true,
    need: ['blog:write', 'studios:full'],
  },
  shifts: {
    id: 'shifts',
    path: '/admin/shifts',
    label: 'Shifts',
    icon: 'shifts',
    roles: ['Manager', 'Admin'],
    need: ['hr.shifts:write', 'admin:manage'],
  },
  payrollHours: {
    id: 'payrollHours',
    path: '/admin/time-payroll',
    label: 'Time & payroll',
    icon: 'payroll',
    superuserOnly: true,
    need: ['hr.payroll:read', 'hr.mod_requests:triage', 'admin:full'],
  },
  owner: {
    id: 'owner',
    path: '/owner',
    label: 'Owner',
    // The owner's home (2026-10-21): Scorecard, Needs you, owner links and AI spend. Replaced the morning brief.
    icon: 'owner',
    superuserOnly: true,
    pathAliases: ['/brief'],
    need: ['owner.page', 'admin:full'],
  },
  // Supply lists, the weekly count and (owner) the order (owner, 2026-10-26). Every staff login counts, so the
  // Facilities link is for everyone (it was on everyone's avatar menu before #67).
  // The Current floor plan with layers of pins (#105): every staff login looks; managers place pins.
  storeMap: {
    id: 'storeMap',
    path: '/facilities/store-map',
    label: 'Store map',
    icon: 'floorplan',
  },
  // Every store sign: its print PDF, status (to make, printed, up), copies up, and its pins (#106). Staff look and
  // print; managers change it (signage:manage).
  signage: {
    id: 'signage',
    path: '/facilities/signage',
    label: 'Signage',
    icon: 'print',
  },
  supplies: {
    id: 'supplies',
    path: '/supplies',
    label: 'Supplies',
    icon: 'purchaseOrder',
  },
  reports: {
    id: 'reports',
    path: '/owner/reports',
    label: 'Reports',
    // A tab of the Owner page since Dash Updates #5 (2026-11-02); /reports redirects.
    pathAliases: ['/reports'],
    // The owner's monthly reports (2026-10-14), one tab each: sales tax for now.
    icon: 'reports',
    superuserOnly: true,
    need: ['owner.page', 'admin:full'],
  },
  thriftPlus: {
    id: 'thriftPlus',
    path: '/thrift-plus',
    label: 'Thrift+',
    // Member service, ThriftBucks and the reward engine. Superuser-only until the Thrift+ launch (2026-10-20).
    icon: 'thriftPlus',
    superuserOnly: true,
    need: ['thriftplus:owner', 'cashier:full'],
  },
  keys: {
    id: 'keys',
    path: '/admin/keys',
    label: 'Keys',
    // Every key and key ring, and where each one is (owner, 2026-10-26). Owner and Admin only: the photos show the cuts.
    icon: 'permissions',
    roles: ['Admin'],
    need: ['keys:manage', 'admin:full'],
  },
  contractors: {
    id: 'contractors',
    path: '/admin/contractors',
    label: 'Contractors',
    // Contractor agreements to e-sign, and their templates (apps/esign, #21). Owner only; contractors have no Dash
    // account, so it stays off the staff side. Listed on the Owner page.
    icon: 'documents',
    superuserOnly: true,
    // The server's check is the superuser alone (apps/core/esign_host.py); the page also sends anyone else away.
    need: ['owner.page', 'admin:full'],
  },
  hrDocuments: {
    id: 'hrDocuments',
    path: '/hr/requests/documents',
    label: 'HR documents',
    // Documents sent to staff to e-sign (apps/esign, #62): HR > Requests > Documents. Owner only; staff sign theirs in
    // HR > Requests.
    icon: 'documents',
    superuserOnly: true,
    // The server's check is the superuser alone (apps/core/esign_host.py); the page also sends anyone else away.
    need: ['owner.page', 'admin:full'],
  },
  superRequests: {
    id: 'superRequests',
    path: '/owner/approvals',
    // "Approvals" (#67) so the only "Requests" is Home's.
    label: 'Approvals',
    // The Owner page's Approvals tab since Dash Updates #5 (2026-11-02); /admin/requests redirects.
    pathAliases: ['/admin/requests'],
    // Routine data work staged in production for the owner to approve (data_platform Phase 1).
    icon: 'requests',
    superuserOnly: true,
    need: ['owner.page', 'admin:full'],
  },
  icons: {
    id: 'icons',
    path: '/admin/icons',
    label: 'Icons',
    // Eco-Thrift's own icon set on one sheet (T75): every icon at 20 and 40 px, light and dark.
    icon: 'studio',
    superuserOnly: true,
    need: ['admin:full'],
  },
  designLab: {
    id: 'designLab',
    path: '/admin/design-lab',
    label: 'Design Lab',
    // #134: the Eco-Thrift theme, icons and one demo per page type at desktop and phone size, plus the page registry.
    icon: 'studio',
    superuserOnly: true,
    need: ['admin:full'],
  },
  // Everything planned for Dash (replaces Enhancements). Reached from the avatar menu and the bell; in no workspace sidebar.
  dashFixes: {
    id: 'dashFixes',
    path: '/dash-updates',
    label: 'Dash Updates',
    icon: 'enhancement',
  },
  /** Routine Control: every routine with its history, quick edits, retire / restore / delete. */
  adminRoutines: {
    id: 'adminRoutines',
    path: '/admin/routines',
    label: 'Routines',
    icon: 'routine',
    superuserOnly: true,
    need: ['routines:write', 'admin:full'],
  },
  retailQa: {
    id: 'retailQa',
    path: '/admin/retail-qa',
    label: 'Command Center',
    icon: 'commandCenter',
    roles: ['Manager', 'Admin'],
    need: ['retail_qa:manage', 'admin:manage'],
  },
  // My HR (#67, Bill 2026-11-04): every request kind in one place (/hr) and my profile & PIN. Every staff login.
  hrRequests: {
    id: 'hrRequests',
    // /hr/requests is the HR page's first tab; plain /hr would light up on every HR tab.
    path: '/hr/requests',
    label: 'Requests',
    icon: 'requests',
  },
  profile: {
    id: 'profile',
    path: '/me',
    pathAliases: ['/hr/me'],
    label: 'Profile',
    icon: 'checkIn',
  },
  /** Hiring: everyone who applied at ecothrift.us/careers, plus walk-ins. */
  applicants: {
    id: 'applicants',
    path: '/people/applicants',
    label: 'Applicants',
    icon: 'applicant',
    roles: ['Manager', 'Admin'],
    keywords: 'hiring applications candidates resumes careers',
    need: ['hiring:manage', 'people:manage'],
  },
  /** Booked interviews, the weekly interview hours, extra openings and blocks, scorecards. */
  interviews: {
    id: 'interviews',
    path: '/people/interviews',
    label: 'Interviews',
    icon: 'interview',
    roles: ['Manager', 'Admin'],
    keywords: 'hiring interview calendar schedule scorecard',
    need: ['hiring:manage', 'people:manage'],
  },
  /** Every hiring email: one version for all roles, or a role's own version; AI help on each. */
  /** New hires' first weeks: the first-day email, the checklist, the I-9 (Admin), the handbook. */
  onboarding: {
    id: 'onboarding',
    path: '/people/onboarding',
    label: 'Onboarding',
    icon: 'onboarding',
    roles: ['Manager', 'Admin'],
    keywords: 'onboarding new hire checklist i9 i-9 handbook first day quickbooks',
    need: ['hiring:manage', 'people:manage'],
  },
  /**
   * The schedule (#140, #239): the only place the week is built and changed. The sidebar lists it for its managers;
   * every staff login opens the same page from TimeClock's My schedule, read only unless the API lets them edit.
   */
  schedule: {
    id: 'schedule',
    path: '/people/schedule',
    label: 'Schedule',
    labelEs: 'Horario',
    icon: 'calendar',
    roles: ['Manager', 'Admin'],
    need: ['hr.schedule:write', 'people:manage'],
  },
  /**
   * The managers' Requests inbox (#140, Bill 2026-11-13, decisions 6 and 9): days off, new times, shift fixes, open
   * incidents and questions, each for whoever answers that kind today (pages/hr/inbox/useHrInbox.ts).
   */
  hrInbox: {
    id: 'hrInbox',
    path: '/people/requests',
    label: 'Requests',
    icon: 'requests',
    roles: ['Manager', 'Admin'],
    keywords: 'time off day off approve shift fix time change incident question inbox',
    need: ['hr.schedule:write', 'hr.mod_requests:triage', 'hr.questions:answer', 'people:manage', 'admin:manage'],
  },
  /** Incident reports to follow up (#131), for managers and the owner; anyone files one from Home > HR. */
  hrIncidents: {
    id: 'hrIncidents',
    path: '/people/incidents',
    label: 'Incidents',
    // No incident icon in the Eco set yet: a written report.
    icon: 'documents',
    roles: ['Manager', 'Admin'],
    keywords: 'incident report fall injury accident follow up',
    need: ['people:manage', 'admin:manage'],
  },
  /** Meetings (#243): Standard, Perf (incl. the 30/60/90-day check-ins) and PIP, private to the people in them. */
  checkins: {
    id: 'checkins',
    path: '/people/checkins',
    label: 'Meetings',
    icon: 'checkIn',
    roles: ['Manager', 'Admin'],
    keywords: 'meetings check-ins checkin 30 60 90 day review new hire meeting pip perf performance one on one',
    need: ['hiring:manage', 'people:manage'],
  },
  /** Staff purchases by payroll deduction, per pay period, to enter in QuickBooks Payroll. */
  payrollDeductions: {
    id: 'payrollDeductions',
    path: '/people/payroll-deductions',
    label: 'Payroll deductions',
    icon: 'deductions',
    roles: ['Manager', 'Admin'],
    keywords: 'payroll deduction staff purchases quickbooks paycheck',
    need: ['people.pay:read', 'people:manage'],
  },
  hiringEmails: {
    id: 'hiringEmails',
    path: '/people/emails',
    label: 'Emails',
    icon: 'email',
    roles: ['Manager', 'Admin'],
    keywords: 'hiring emails templates auto-reply not now interview reminder',
    need: ['hiring:manage', 'people:manage'],
  },
  /** The roles, the careers page, the form and the hiring emails (one YAML / JSON file). */
  jobs: {
    id: 'jobs',
    path: '/people/jobs',
    label: 'Jobs & careers page',
    icon: 'jobPost',
    roles: ['Manager', 'Admin'],
    keywords: 'hiring job postings careers page roles',
    need: ['hiring:manage', 'people:manage'],
  },
};
