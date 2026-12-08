<!-- Line 1 release: ## [2.359.0] -->
<!-- Last reviewed: 2026-12-08 (2.359.0) -->
# Changelog

All notable changes to this project are documented here at the **version level**.
Commit-level detail belongs in commit messages, not here.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versioning follows [Semantic Versioning](https://semver.org/).

---

## [Unreleased]

## [2.359.0] - 2026-12-08

User-facing theme: **Department projects on the Store tab**

> **For Bill:** Each department card on the Store tab now has a Projects line. Click it to open that department's projects: name, description, person, target date, your priority and a task list. You add, edit and delete directly. When staff add or change a project it comes to you as a request (bell and Owner page) to approve or deny; anyone can tick a task done.

### Added
- Department projects: each Store department card shows a Projects line (open, next target, late, waiting) that opens a Projects window (a tab per department plus Requests). A project has a name, description, department, person (optional), target date, priority and a list of tasks. Bill adds, edits and deletes directly; staff changes become requests he approves or denies (a bell row and the Owner page Needs you); anyone ticks tasks done. New app `apps.projects` (migration 0001, `/api/projects/`). Dash Update #268.

## [2.358.0] - 2026-12-08

User-facing theme: **Light box: the 100-photo test on your phone**

> **For Bill:** Processing > In progress > Light box is live for your test. Point your phone at an item from the Walmart truck on a white background: a barcode in view runs by itself, or tap Process. It shows the manifest line it found; tap Yes or No. The Results tab counts how often it was right, the seconds and the cost per item. It does not check anything in or change any item yet.

### Added
- Light box (Processing > In progress): the 100-photo test. Point the phone at an item from truck WLMRT-ORC-KLRT; a barcode in view or one tap on Process finds its manifest line, you answer Yes or No, and a Results tab shows how often it was right, the seconds per item and the cost per item. A barcode is checked against this truck, then all products, then past manifest lines, then an outside lookup (UPCitemdb, barcode digits only; switch `lightbox_outside_upc_lookup`). Photos are staff photos: private, never public. Nothing writes to items, products or manifest lines. New app `apps.lightbox` (migrations 0001, 0002); two Settings > AI rows (Haiku 5.5 for the match, Sonnet 5.5 medium for a second look). Dash Update #264.

### Fixed
- Tests only: the hiring check-in due-list test no longer depends on today's date (it began failing 2026-12-08, when the 60-day check-in entered the week-ahead window). No product change.

## [2.357.0] - 2026-12-08

User-facing theme: **Offers say "Not sent yet" until they are emailed or texted**

> **For Bill:** An offer you make with Copy link only now shows an amber "Not sent yet" until you email or text it. Before, it showed as Sent the moment it was made. Offers already made are unchanged.

### Changed
- Hiring: an offer made with Copy link only now shows "Not sent yet" (amber) until it is emailed or texted; it no longer shows as Sent that day. Emailing it, Email again, or the offer text (from our number, or "Text sent" by hand) marks it Sent and keeps the first time. The offer card reads "made" then "sent". Offers already made keep their Sent mark. Dash Update #262.

## [2.356.0] - 2026-12-07

User-facing theme: **Clean Restrooms rotation, next-truck pricing switch**

> **For Bill:** Each week one person owns the restrooms; on Monday and Thursday they get a Clean Restrooms pop-up at clock-in, and Retail QA shows who has it and whether it was done. Preprocessing can now price by Type and Few/Deep: it's off until you turn it on for the next truck. The Deep stock markdown step is gone.

### Added
- Clean Restrooms rotation (Carrie): one person owns the restrooms a week at a time, in turn (Carrie this week, then Jess, then the other Retail staff A-Z). On Monday and Thursday, when that week's person is clocked in, a "Clean Restrooms" pop-up asks for Done (records it) or Later. Retail QA has a Clean Restrooms card: who has this week, Mon/Thu Done or Missed, swap a week, edit the order. Dash Update #256.
- Preprocessing: first Price by Type and Few/Deep (Bill 12-07: "Yes, next truck"). Behind a switch (Settings > Inventory, off until the next truck). On: the Price step prices each line by its Type (Everyday, Toys, Big, Home, Tech, Seasonal, Apparel, Not sure) and how many identical units there are on the truck and the floor (Few 1-9, Deep 10+); Christmas 65% until Dec 20; Apparel Deep has set Prices ($2 / $3 / $5 by retail); Deep Tech and Seasonal start at 40%. Send carries Type and Few/Deep onto the Processing rows and check-in onto the items. Dash Update #257.

### Removed
- Pricing standards: the Deep stock markdown step, its Stepped report and its six settings (never used in prod). Nothing is ever marked down; a Price only drops through ThriftBucks. Dash Update #257.

## [2.355.0] - 2026-12-07

User-facing theme: **Preprocessing Final tab**

> **For Bill:** Preprocessing now has a Final tab: one click turns a truck's manifest into its finished list, and you can fix any cell by double-clicking it, with Undo.

### Added
- Preprocessing: Final tab (Bill: "With editing now"): a truck's manifest becomes its finished list in one click (Start Final runs the clean-up, category, pack, retail and price rules). Each row shows Qty, Pack, Retail, Ext. retail and Price; double-click a cell to change it (categories from a list). Cells changed by a person are shaded amber, by the AI blue; Undo steps back through your changes. Read only once the truck is in Processing. Dash Update #247.

## [2.354.0] - 2026-12-07

User-facing theme: **Payroll-day hours check (for real), Preprocessing name**

> **For Bill:** The payroll-day hours check listed in the last release was missing; it is in now. Prep Truck is renamed Preprocessing everywhere staff see it.

### Changed
- Preprocessing: new name (Bill): "Prep Truck" is now called Preprocessing (menu, order card button, page header, notes on processing rows). The Raw / Standard page moved to /preprocessing; old /prep/truck links still work. "Truck Prep" now means Processing's truck plan before receiving. Dash Update #247.

### Fixed
- TimeClock payroll-day hours check (#254) is now really in: the v2.353.0 release notes listed it, but its code was left out of that release. Dash Update #254.

## [2.353.0] - 2026-12-07

User-facing theme: **Payroll-day hours check, Home calendar, new Prep page**

> **For Bill:** On payroll day TimeClock opens on the period being paid so everyone can check their hours, and the bell reminds them. Home > Calendar shows your shifts, store events and your meetings. The new Prep page shows a truck's manifest as uploaded and in our columns, with better category, brand and title rules.

### Changed
- TimeClock: Past shifts steps back through pay periods (‹ ›) with the period total; on payroll day (Mon–Tue of a new period) it opens on the period being paid, marked Payroll, and the bell says "Payroll: check your hours" until you look. Dash Update #254.
- Home > Calendar: two weeks of your shifts, store events (closed days, holiday hours, sales) and the meetings you're in; Store schedule is a plain link. Dash Update #253.
- Prep Truck: new Prep page (Raw and Standard) at /prep/truck: pick an order and see its manifest exactly as uploaded (Raw) or in our columns with our rules (Standard); a cell a rule changed says why. Read only, nothing saved. Standard rules tuned on the Walmart truck: category right on 87% of lines (was 73%), brand 90% (was 61%), titles 60 characters at most, Target display codes removed. The same rules feed Prep Truck steps. Dash Update #247.

## [2.352.0] - 2026-12-07

User-facing theme: **Processing: Bring here moves a scanned item from another order onto this one**

> **For Bill:** Scan an item that was checked in on the wrong order, like MISFIT, and a Bring here window moves it onto the order you are working, as a new line or onto the manifest line you pick. Lines can now be moved off MISFIT.

### Changed
- Processing: scan an item that was checked in on the wrong order (like MISFIT) and Bring here moves it to this order, as a new line or onto the manifest line you pick; lines can now move off MISFIT. Dash Update #252.

## [2.351.0] - 2026-12-07

User-facing theme: **Record counts missed days, applicant email drafts, Check in opens on your order**

> **For Bill:** A staff Record now shows scheduled days with no clock-in and nothing logged as Missed. Applicant emails can be saved as drafts and sent later from the applicant page. Checking in a product while processing an order now starts on that order instead of MISFIT.

### Changed
- People: a staff member's Record now counts "Missed, not logged": a scheduled shift that ended with no clock-in and no call-in (today only after the shift ends, never future days), with its own number and rows beside call-ins and no-shows. Dash Update #249.
- Applicants: Save draft on a Follow up email. Drafts show on the applicant page; open one to edit, send (logged as a Follow-up email) or delete. Migration hiring 0026. Dash Update #250.
- Processing: Check in from a product opens on the order you're working, not MISFIT (pick another from the list). Dash Update #251.

## [2.350.0] - 2026-12-03

User-facing theme: **People: Meetings replace Check-ins (Standard, Perf, PIP), private, with a day calendar**

> **For Bill:** Meetings open in one window: who, when, where, a day calendar of shifts and busy times, and the next free time. Perf and PIP get a Review window with their record, talk, pay and level, and wrap-up; private notes stay with you. Staff who left drop off check-ins, onboarding and reminders. Managers see only meetings they run or are invited to.

### Changed
- People: Meetings replace Check-ins: Standard, Perf and PIP, private to the people in them (others see only Busy); who, when, where, a day calendar with shifts, next free time back and forth, no past dates.
- Perf and PIP open a Review window: Record (call-ins, no-shows, late in, left early, time fixes, hours), Talk, Pay & level, Wrap-up; private notes beside it; Mark done (signing optional).
- Send: a Dash message to everyone in the meeting, plus email with a calendar invite and text when ticked.
- Staff who left (switched off or past their end date) drop off check-ins, onboarding, hiring pickers, routine reminders and the owner's check-ins count.
- Managers now see only meetings they organize or are invited to. Migrations: hiring 0023, 0024 (old check-ins become Perf), 0025. Dash Update #243.

## [2.349.0] - 2026-12-02

User-facing theme: **Processing: links in Notes open with one click**

> **For Bill:** When a row's Notes hold a web link (Wayfair puts the product page there), the Notes window now shows it under the text as a link, by its site, that opens in a new tab.

### Changed
- **Processing: links in a row's Notes open with one click** (Dash Update #241, staff ask 12-02: Wayfair puts the product page in the notes). The Notes window lists each web link in the notes under the text box, by its site (for example "wayfair.com"), opening in a new tab. The line keeps its place when there is no link, so nothing moves.

## [2.348.0] - 2026-11-30

User-facing theme: **Processing: move an Added line to another order**

> **For Bill:** An Added line in Processing now has Move to another order at the right end of Row details: pick the order (the trucks being worked now come first), confirm, and the line with its check-ins and items goes there. Tags, SKUs and prices stay, the cost is re-figured from the new order, and every move is recorded; moving it back is the undo. On a manifest line the same spot holds Dispute.

### Added
- **Processing: move an Added line to another order** (Dash Update #240, owner 11-30: "Allow my processors to move a added manifest line and its associated checkins to a diff order"). On an Added line, in the queue and on the line's own screen: Move to another order. Pick one of the orders being processed now (a check-in in the last 7 days, newest first) or find any other open order by number, then Confirm. The line goes to the end of that order with its check-ins and items. SKUs, tags, prices, statuses and shelf locations stay, so nothing is reprinted; each item's cost follows the new order; both trucks' numbers are right at once. The message says where it went, with a link to it. Moving it back is the undo. Not on manifest lines, and not off or onto a finalized, closed or cancelled order. Every move is kept on the line and in each item's history (the Item window shows it). On the line's own screen the action has one spot, the right end of the Row details bar: Move on an Added line, Dispute on a manifest line; the search switch moved beside its Search button, and Added lines no longer show a dispute sign that led nowhere.

### Fixed
- **Processing:** two lines added to one order at the same moment could ask for the same line number, and one of them failed. They now each get their own.

## [2.347.0] - 2026-11-30

User-facing theme: **B-Stock dispute page, and one Schedule page**

> **For Bill:** Truck page > Open the dispute: the summary with what the dispute is worth, one table of the whole manifest to search, filter and sort, Remove from dispute / Put back on each line, the photos, and a B-Stock view button that shows exactly what they see. Schedule is now one page for everyone at the same address: you edit it, staff read it; it opens on Monday to Sunday, the days slide both ways, Today puts today first.

### Added
- **B-Stock dispute page in Dash** (Dash Update #238, owner 11-30). Summary, Manifest, Photos: the same as B-Stock's page, plus Remove from dispute / Put back on every disputed line of a draft. A removed line greys out in its place, the top changes with the click, nothing moves. Nothing in Processing changes; filing freezes the dispute as before.
- **B-Stock view.** One button shows their very page full screen, with an X to leave.
- **One table, fast** on both pages: the whole manifest with Disputed, Disputed %, Disputed value and Dispute type in front; search, filter (disputed, dispute type, pallet, category) and sort by any column.
- **What happened -> what B-Stock sees** (owner 11-30: "create a map so we can mark what really happend and Bstock facgin maps"). The dispute window in Processing has new choices (not as described significant / minor, bad condition sells as is / cannot sell near normal price) and says what B-Stock sees for each; the dispute table shows What happened per line and opens that window. B-Stock reads only Did not receive or Damaged.
- **A retail cut counts as not as described** (owner 11-30: "if we change retail by more than 30% DOWN it is the same as missing"). Such a line counts 100% of the MSRP the seller listed.
- Settings (Truck disputes): damaged line 85%, retail cut 30%.

### Changed
- **One rule for what a dispute is worth**: price paid (the bid; no shipping, no fees) x (disputed % - 5%), never below $0. Not received counts 100%, damaged 85%, partly damaged its own % up to 85%. The Processing header, Close the truck, the Truck page, the Order window and the dispute all use it; the old 95% rate and the price + fees sum are gone.
- **The MSRP is the seller's own** (owner 11-30: "the MSRP is the one used in the manifest NOT our adjusted msrp") wherever a dispute is worked out and on the Truck page.
- **B-Stock's page and packet are simpler** (owner 11-30: "Extremely simple for Bstock"). Summary, Manifest, Photos (BOL, truck, pallets), one Download packet (Excel, BOL.jpg, Truck.jpg, and the folders Pallet photos and Damaged item photos, with clear names); no counts of what came, no adjustments, no notes.
- **Schedule: one page for everyone** (Dash Update #239, owner 11-30: "this IS the page that should open. NOT a secpond page. As owner/super this should open for me as a editable schedul not as read only"). Store schedule on TimeClock and the sidebar's Schedule both open `/people/schedule`: whoever may edit builds the week there, everyone else reads the same page. The read-only `/schedule` page of v2.346.0 is gone; it and the older links land on the one page, and the Build link on TimeClock went with it. Every staff login can open the page; saving is still refused by the server for anyone but the schedule's managers and the owner.
- **Schedule on a desktop: Monday to Sunday, sliding without an end** (owner 11-30: "remove the (i)", "scroll still needs to work; forward backword all", "Today also needs to exist this puts today as the first day"). It opens on Monday to Sunday with all seven days in view across the whole window (this replaces about five), each shift's times on their own line over its bar. The wheel, a trackpad, the scrollbar and the arrows slide the days forward and back without an end; Today puts today first. Dragging a bar's ends, orange until Save, works as before. The info button is gone. A phone keeps the one-day layout.

## [2.346.0] - 2026-11-30

User-facing theme: **Store schedule: its own full page, Monday to Sunday on a desktop**

> **For Bill:** Store schedule now opens as its own page, not inside Home. On a desktop it shows the whole week, Monday to Sunday, with no sideways scrolling; each shift's times sit on their own line. The managers' Schedule builder is unchanged.

### Changed
- **Store schedule: its own full page, Monday to Sunday on a desktop** (Dash Update #239, owner 11-30: "clicking Stopre schedule needs to open the full page not a page INSIDE home ... Store schedule on desktop needs to show Monday - Sunday by default, use more space if needed"). Store schedule on TimeClock (and the Calendar tab's tile) now opens `/schedule`, a page of its own named in the top bar, read only for everyone. On a desktop it uses the whole window and shows all seven days with no sideways scrolling from 1366 px up; each shift's times sit on their own line over its bar, and the hours columns stay. The week buttons go to the next or an earlier week. A phone keeps the one-day layout. Old links (`/dashboard?tab=myday&view=everyone`, and a staff login opening `/people/schedule`) land on it. The Schedule builder is unchanged.

## [2.345.0] - 2026-11-27

User-facing theme: **Applicants: texts go from our own number**

> **For Bill:** Send Initial Text (and the reminder and offer texts) now sends straight from the store's (888) number with one press. No more copy and paste into your phone.

### Changed
- **Applicants: texts go from our own number** (Dash Update #218). Send Initial Text, the reminder text and the offer text now show the number and the words exactly as they go, and one press sends them from the store's (888) number (the same sender as Thrift+ codes and staff texts). No more copying into a phone. A number that replied STOP is never texted, and a text that did not leave says why and is not marked sent. The texts start "Eco-Thrift: Hi <name>!" so our name is not said twice.

## [2.344.0] - 2026-11-27

User-facing theme: **Register: special items in the Pink tag window**

> **For Bill:** Pink tag now opens with one-tap buttons for special items, $1.99 Flannels and $0.99 Non-flannel clothing, at exactly their price, never discounted. The free-form line below gains a Taxable switch. Sales count toward the order the goods came from; nothing is marked sold.

### Added
- **Register: special items in the Pink tag window** (Dash Update #237). Pink tag opens with one big button per special item, then the free-form Description and Price as before, plus a Taxable switch (on unless turned off). A tap adds the line at exactly its set price (no Black Friday or other sale), marks nothing sold and carries its order, so the order's card counts those sales in "sold for". First two: $1.99 Flannels (WLMRT-O99-8G11) and $0.99 Non-flannel clothing (WLMRT-O8T-R7L5, best guess). New ones are added in the admin (Special items) when the owner asks.

## [2.343.0] - 2026-11-25

User-facing theme: **Prep Truck: Undo send and Send again**

> **For Bill:** A truck sent from Prep Truck can now be taken back (Undo send) or sent again after changes, as long as nothing on it has been checked in. The Send window also shows the lines exactly as they will go to Processing before you confirm. Once the first item is checked in, the truck stays in Processing and the bar says so.

### Added
- **Prep Truck: Undo send and Send again** (Dash Update #233, the rest). While nothing on the truck is checked in, a sent truck can be taken back out of Processing (Undo send; the prep stays as it is) or sent again after changes (the Processing rows are replaced, the manifest rows keep their ids). At the first check-in (also an item, a disputed row or an unfulfilled line) both close and the bar says why. A check-in that lands in the middle of a send rolls the send back.

### Changed
- **Prep Truck: the Send window shows what will be written.** Before the confirm it lists the counts (lines, matched products, new products, priced by the truck rule, priced at check-in, still open in a step) and the first 25 lines as they will go over.
- **Prep Truck: the manifest rows keep the seller's words.** Send writes the manifest rows from the seller's own columns (as old Preprocessing does) and puts Prep Truck's values on top as the final layer, so Processing still shows "manifest said" beside the final value. Pallet and lot ids land on the manifest rows. A line sold by the unit goes over whole and is split with Processing's own Break apart. Trucks sent by v2.342.0 keep working.

## [2.342.0] - 2026-11-25

User-facing theme: **Prep Truck now sends a truck to Processing for real**

> **For Bill:** The Send step in Prep Truck is no longer a preview. Press Send to Processing, confirm once, and the truck is ready in Processing with the titles, categories, retail and prices you set. A truck is sent once. Also in this release: the Processing row screen lost a header (buttons moved to the search row), the Photo drawer lets you pick whose drawer, and a pallet side in Receiving takes up to 4 photos in one pick.

### Changed
- **Prep Truck: Send hands the truck to Processing for real** (Dash Update #233, owner 11-25: "WTF would it not send to processing ... normal. I need Prep A to WORK"). The Send step's button is "Send to Processing". One confirm shows how many lines go over, how many are matched to a product, how many are new products, and how many have no price or retail. Send writes every line (title, brand, model, category, quantity, retail, price, condition, UPC and item number, search words, a matched product) into the truck's own staging and manifest rows and finalizes it through the same code old Preprocessing uses, so Processing opens the truck exactly as before. A line with no price gets the truck rule's price; a line with no price and no retail goes over at $0 with a note to price it at check-in. After Send the bar reads "Sent to Processing" with an "Open in Processing" button. A truck is sent once; sending again and an Undo send button are the next pieces.
- **Processing row screen: one header less** (Dash Update #235, owner 11-25: "move buttons to search row in manifest details like Quen undoo, redo refres. move x/n checked in complete disputed x checkins down to the Row details header. this removes a header and saves room"). Queue, Refresh, Undo and Redo sit at the right end of the scan and search row. The progress and the count chips moved into the Row details heading, and the green row header is gone.
- **Receiving on a computer: up to 4 pallet photos in one pick** (Dash Update #234, owner 11-25: "On pallet photos on desktop when selecting files or drawer allow me to select up to 4"). Clicking an empty side of a pallet takes as many photos as that pallet has empty sides, from files, from the drawer or dropped in. The first photo goes on the side clicked, the rest on the pallet's other empty sides in order. A filled side is never written over; Replace still takes one photo.

### Added
- **Photo drawer: the owner picks whose drawer** (Dash Update #234, owner 11-25: "As owener/super when i choose from drawer. Allow me to select what drawer (what user drawer) i want. So: whos drawer[] Mine and have memory so last drawer i had open is what i use"). A superuser's Photo drawer window has "Whose drawer": Mine, or anyone whose drawer holds photos (with the count). The last drawer picked is remembered on that computer. Only looking and using: adding, replacing and deleting stay the drawer owner's own. Everyone else sees only their own drawer, as before.

## [2.341.0] - 2026-11-25

User-facing theme: **Processing keys and undo, Prep Truck in the menu, and Thrift+ explains Black Friday**

> **For Bill:** Processing: row fields keep their size, Tab highlights a change, Enter saves them all, and Ctrl+Z undoes the last action. The New product window has details first and one AI box. Prep A is now called Prep Truck, with a button on each order; old Preprocessing moved under Legacy until Prep Truck's Send hands a truck to Processing. During Black Friday the Thrift+ page tells members that all ThriftBucks are applied instantly and that they still get 3-day returns.

### Changed
- **Processing row keys, the product window and undo** (Dash Update #230, owner 11-25 after talking with the processors). The row's fields keep their size when you edit and fill the width. Tab moves on and leaves the change highlighted; Enter saves every highlighted change; "Apply changes" and "Cancel all" sit at the end of the line. New product window: product details first with a Clear button, one AI line (a request box that Suggest and Duplicate both use), then the optional product page with Clear, Fill and Clear then fill. Ctrl+Z undoes the last action on the page and Ctrl+Y does it again, with a hint in the row header.
- **Prep A is now "Prep Truck", and old Preprocessing moved under Legacy** (Dash Update #232, owner 11-25: "why is preprocessing still there? Prep A... should be call PreProcessing or Prep Truck. and should be a button on the Purchase orders page if needed."). Buying menu: Prep Truck sits after Orders; the old page is "Preprocessing (old)" under Legacy. The order card has a **Prep Truck** button that opens that truck in Prep Truck, with "Preprocessing (old)" beside it. The old page stays reachable because it is still the one that hands a truck to Processing: Prep Truck's Send is a dry run until it is wired in (#233).
- **Thrift+ page says what Black Friday means for members** (Dash Update #231, owner 11-25: "During Black Friday all thriftbucks are applied instantly. As a member you still get 3-day returns."). While the Black Friday day is on, the Thrift+ page on phones and computers, signed out and signed in, carries a Black Friday card under the band with those two lines. Other days unchanged.

## [2.340.0] - 2026-11-25

User-facing theme: **Truck Prep A (Steps) is live: prep a truck in 8 steps**

> **For Bill:** Buying > Prep A: Steps takes a truck through Load, Clean, Match products, Category, Retail, Price, Packs and Send, one full table per step. Fixes and AI jobs run on the lines you select, and every AI job shows its changes before you apply them. Send is still a dry run: it shows what Processing would get and changes nothing yet.

### Added
- **Truck Prep A: Steps** (Dash Update #225; owner 11-25: "you can ship and delpoly Truck Prep A. I will start with that. Prep Wayfair in Prod and dev from there."). Buying > Prep A: Steps (`/prep/steps`). A truck goes through 8 steps in order: Load, Clean, Match products, Category, Retail, Price, Packs, Send. Each step is one full table with the manifest beside the result, a header that says what ran (code or which AI model, lines changed, time, cost) and an Undo. Standard fixes and AI jobs run on the selected lines; every AI job previews its changes before anything is applied. Price has a truck target (55% of retail to start) with outliers in red and "Scale to hit target". Click a row number to see one line from manifest to result.
- **Send is still a dry run.** It shows what each line would hand to Processing (search words, product match, product draft, price, retail, pieces) and writes nothing to the manifest. Truck Prep keeps its work in its own tables (`apps/prep_steps`).
- **A manifest nobody has opened yet is read on Load.** If a truck has an uploaded manifest and no lines, Load reads the file the standard way first (the same step opening Preprocessing does).
- AI models: bulk jobs use the Fast model (Spark Contributor), retail checks and the strong custom prompt use Sonnet 5.5. Each job is its own row in Settings > AI (`PREP_STEPS_*`, made on first use).

## [2.339.0] - 2026-11-25

User-facing theme: **Processing: likely products always open, colour coded, beside the attached products**

> **For Bill:** On a manifest row, likely products now show without a click, to the right of the attached products. Green means yes, yellow maybe, grey probably not. Check-ins take four lines, each list shows its counts, and the blue notes no longer move the page. Product search also shows the product's own photo.

### Changed
- **Processing row screen: likely products always open beside the attached products** (Dash Update #229, owner 11-25 after talking with the processors: "Product likli is an extra click. They dont like that"; "Checkin Area gerts WAY too much space"). Product search runs across the top and its results float over the lists. Attached products (left) and Likely products (right) sit side by side at a fixed height, open without a click. Likely products are colour coded: green yes, yellow maybe, grey probably not. Green means the same code, or 85%+ on the words with the same sizes and counts and the brand named on the row. Each list shows its counts, each attached product shows how many were checked in and the last price, and check-ins take four lines with a scroll. The blue notes ("Same product as row 65", split rows) are now chips in a fixed place, so opening a row never moves the page.
- **Processing product search shows the product's own photo** (owner 11-25: "turn on the product photo in search; i dont care"). Staff screen only; a photo-sheet photo shows when a product has no photo of its own.

## [2.338.0] - 2026-11-25

User-facing theme: **Black Friday on phones: just Home, Scan and Thrift+**

> **For Bill:** While Black Friday is on, the phone site's bottom bar shows only Home, Scan and Thrift+. The menu keeps Visit and every help and info page. In store, On the truck and Categories are out of the way until the sale ends. The desktop site is not changed by this release.

### Changed
- **Black Friday on phones: only Home, Scan and Thrift+** (Dash Update #228, owner 11-24: "No in store tab Just Home Scan Thrift+ ... You can have visit"; "all help an info are still there too"). While the Black Friday day is on, the phone site's bottom bar is three even tabs (Home, Scan, Thrift+), the menu keeps Home, Scan a tag, Thrift+, Visit and every Help and info row, and home offers no way into In store, On the truck or Categories (no Shop by category, no On the truck block, no Best finds "See all"). Their addresses still answer when typed. Other days unchanged; the desktop site unchanged.
- **Processing product search: a switch for the product's own thumbnail** (`product_find.SEARCH_SHOWS_PRODUCT_THUMB`, off in this release). With it off, search shows photo-sheet photos only, as before.

## [2.337.0] - 2026-11-24

User-facing theme: **Processing: New pack size at check-in, and a new product from a pasted vendor page**

> **For Bill:** In the check-in window, New pack size makes a linked product for a different pack (for example 3 boxes × 100) with price and retail scaled from the base, and nothing else changes. New product on a row has a paste box: paste the vendor page and the AI fills the product for you to review.

### Added
- **Pack sizes** (Dash Update #224, owner 11-24; takes in #207): one standard on Product (count per unit, unit name, units in the pack, base product; written "3 boxes × 100" / "100 ct"; migration `inventory/0136_product_pack_fields`). "New pack size" in the check-in window: opens with the product's own count (asks Yes / No to fix the product when you correct it), you say the new pack, price and retail scale from the base, "Another base" picks any product as the base, and "Make it and check in" makes the linked product, attaches it to the row and opens its check-in. Nothing else changes; a pack never shows the retail-differs line. Endpoints `products/<id>/pack/`, `products/<id>/new-pack/`.
- **New product from a pasted page:** New product on a row has a paste box; paste the vendor page's text and the AI drafts title, brand, model, category, retail, pack, identifiers, specs and tags for review, with the model, seconds and cost shown; nothing is saved until Save. Settings > AI action "New product from a pasted page" (`core/0023_product_from_page_action`, Fast tier). Endpoint `products/from-page/`.

## [2.336.0] - 2026-11-24

User-facing theme: **Processing quick wins: search that sees every line, check-in defaults that stay put, products in three clear areas**

> **For Bill:** Search now looks at the whole order and tells you when matches sit outside your filter; Enter shows them. The manifest row sets only the first check-in; later check-ins of that product copy the last one, and a red line offers to update the row when retail differs. Likely products fold into one line (Is this / Like this with a %, X for not this). A button opens the vendor site and Google for the row.

### Changed
- **Processing quick wins 1** (Dash Update #223, owner 11-24): search looks at every line of the order and says how many matches sit outside the filter ("2 more outside the filter · Show them"); Enter shows the results from a row page; queue search pause 450 to 200 ms with stale requests cancelled. The manifest row's retail and price start only the first check-in of a product on the row; later check-ins start from the last check-in of that product, and a check-in no longer writes its price onto the row. One red line when a plain product's retail differs from the row, with "Update the row". Three product areas: Attached, Search (floating results with photo, keyboard), Likely (one folded line: "Is this" or "Like this" with a %, X for "not this product" saved on the row, "Open all likely"); new `ProcessingRow.not_product_ids` (migration `inventory/0135`). Row header: "Search Walmart + Google" and a per-person switch "Search every row I open".

## [2.335.0] - 2026-11-24

User-facing theme: **The new desktop site, built desktop-first, ready but switched off**

> **For Bill:** The new ecothrift.us for computers (same pages as the phone site, a real desktop layout) and its Black Friday home are live but hidden: customers keep today's site. You see it in Owner > Testing: Desktop: New, or New + Black Friday. It goes on for everyone when you say.

### Added
- **The desktop site** (Dash Update #211): `frontend-public/desktop.html` + `src/desktop/`, a third build pass (`vite build --mode desktop`). Every page of the phone site at the same address, designed for a computer: Home (the specials as equal boxes, Best finds, Shop by category, On the truck, Visit with the drawn map), the store list (filters and every category with its count on the left, sort, a grid of equal cards), Item (picture left, price, member line, facts, Get directions), Thrift+ (the standard ThriftBucks example beside Join free; a member's balance, QR, ThriftBucks and account side by side), Visit, About, Categories, Questions, Returns, Sign in and Join, Scan a tag (on a computer: type a tag number to see its price, a QR to scan in the store with a phone), Careers and a role, Blog, Terms, Privacy, Not found. Same feeds and words as the phone site (imported, never copied). No phone parts on a computer: no bottom bar, no menu button, no phone column.
- **Black Friday on the desktop site:** the home's first screen is the sale in the owner's words and one button, Get directions; every page in the sale's colours and the Black Friday price only.
- **Switch** AppSetting `storefront.desktop_site` (`"off"` default | `"on"`, `apps/core/middleware.py`): on, computers (never phones) get the desktop site on the phone site's pages and `/scan`. Off: nothing changes.
- **Owner > Testing, Desktop:** two new picks beside Black Friday (the old site and its panel, what customers' computers get): New (the desktop site on his linked computer) and New + Black Friday (the desktop site with Black Friday forced for his requests only).

## [2.334.0] - 2026-11-24

User-facing theme: **Black Friday: one price for everyone, the Black Friday site on phones and computers, and an Owner Testing tab**

> **For Bill:** Friday and Saturday every item rings up and scans at our tag less the ThriftBucks it would show on Saturday (at least 10% off), the same for guests and members, retail crossed out; phones get the Black Friday front page from Thursday, computers the Black Friday panel. Owner > Testing lets you link your phone and computer and see Mobile (Legacy, New, Black Friday) or Desktop (Black Friday) for 24 hours. Items marked sold by mistake still price and scan.

### Added
- **Black Friday price** (Dash Update #220, rulebook F5): `black_friday_price(item)` in `apps/pos/services/black_friday.py`, the one method: our tag less the ThriftBucks the item would show on Saturday (the nightly engine's `step` run forward night by night), never below the floor; a 10%-off minimum is one switch. AppSetting `pos.black_friday` `{show_from, start, end, bucks_on, ten_percent_min}` (store time; off when missing): the register charges from `start` to `end`, the website and scanners show it from `show_from`. `manage.py black_friday_prices` exports it for the ad (`--project`, `--json`, `--summary`). `Cart.recalculate` puts it on every sale line of an open sale as a dollar store sale (`CartLine.sale_off`, label `black_friday`, migration `pos/0053_black_friday`), before Thrift+; a Black Friday line collects no ThriftBucks and writes nothing to the ledger, so sales numbers count no Thrift+ revenue for it.
- **Build** for a member on Black Friday (`CartMember.builds`, migration `thriftplus/0035_black_friday`, `POST /api/thriftplus/register/build/`): pays the tag and keeps the ThriftBucks; the Thrift+ panel offers it beside the Black Friday price (the default).
- **Register line:** a Black Friday chip, the retail crossed out (only a retail the tag may print, new `retail` on the line) and the Black Friday price; no Sale savings row for it.
- **Receipt** (print server 1.10.1 unchanged): the item name carries "(Retail $X)" or "(Black Friday)" and the price paid; no ThriftBucks collected or missed and no "Join for" line on a Black Friday line.
- **Scanners** (the phone scanner and the current one): the scan card's price is the Black Friday price with no ThriftBucks (`black_friday: true`), labelled Black Friday; the trip shows its dollar total. A signed-out phone scans at once while it is on (session `black_friday`).
- **Website:** the window turns the phone site's Black Friday theme on by itself (`storefront.day` reads bf), its prices are the Black Friday price with no ThriftBucks, and the browser bar goes black. A computer keeps the desktop site. Home leads with the sale in the owner's words and one tap to scan; the guest's scanner shows one small join note that never blocks.

- **Black Friday takes over the front page** (owner 11-24): the first screen is the sale in his words and one button. Phones: Scan, on the phone site (`phone/pages/home/BlackFridayHero`; the header, search and bottom bar stay, the rest of home is below). Computers: Get directions, on the desktop site's own home (`components/BlackFridayPanel`, under the desktop header and menu; the visit block stays below). The server stamps the day on the desktop site's pages and the panel's first paint on its home (`templates/public/black_friday_shell.html`), so nothing swaps.
- **A desktop page is never a mobile page** (owner 11-24: "NEVER NEVER NEVER have the desktop app have Mobile elements or be Mobile view"): a computer is never sent to the phone site, Black Friday included. Written into `.ai/extended/phone-site.md` ("One website").
- **Frozen prices:** each item's Black Friday number is saved the first time it is worked out (`pos.BlackFridayPrice`, migration `pos/0054_black_friday_price`; `manage.py black_friday_prices --freeze` saves the whole floor at once), so the ad, website, scanners and register cannot drift apart as stock sells. A new tag works it out again.
- **Try it before Friday:** a training register charges the Black Friday price as soon as the setting is there.
- **Guest Wi-Fi:** the scan limit for phones that are not signed in is 3,000 a minute while Black Friday shows (one Wi-Fi is one address). Drinks stay at their price. The scanner phones use today wears the Black Friday look too.

- **Owner page, Testing tab** (owner 11-24: "testing settings so i can see ... how i want ... unselect and go to prod after 24 hours ... not accidently get stuck on a version no one sees"): `/owner/testing`. One pick for Mobile (Live, Legacy, New, Black Friday) and one for Desktop (Live, Black Friday; New is listed when the desktop layout exists); a pick runs 24 hours and then reads as Live by itself, and End now ends it at once. Only the owner's linked devices follow the picks: the tab's QR (a phone) or Link this computer sets the signed `eco_test` cookie once (and drops the old 30-day preview cookie). A linked device with a pick on shows a floating TEST badge with the version and its end time. Black Friday as a test shows for that request only (`black_friday.force`), so no customer and no shared list is touched. `apps/core/services/site_testing.py`, `GET/POST /api/core/owner/testing/`, AppSetting `owner.site_testing`.

### Changed
- **Home, normal days:** the Black Friday teaser now says one price for everyone (it said members' ThriftBucks come off in full) and runs through Sat Nov 28.
- **BO-HO-GO card hidden** on home until the owner decides (the register cannot ring it): one flag, `BOHO_ON` in `pages/home/Specials.tsx`.

## [2.333.1] - 2026-11-24

User-facing theme: **Photo editor: brands stay, a prompt written for each photo, a clean white background**

> **For Bill:** Remove background (and Studio shot, Room scene, Holiday scene, Clean up) now keeps every brand name, logo and maker label and takes off only our green tag and other price tags. Before each AI run a quick AI looks at the photo and writes the instructions for it (for your pans: keep the red brand circle, remove the green tag). After a white Remove background, the gray marks Grok leaves in the background are cleaned to pure white; the item is never touched.

### Added
- **Clean white backdrop after Remove background:** Grok's faint gray scribbles in a white backdrop are cleared (only near-white pixels connected to the picture's edge; the shadow fades softly, the item's own whites stay).
- **Prompt writer for every AI run** (owner's idea, 2026-11-24): before Grok runs, a text model that reads photos looks at the picture with the house rules and writes the prompt for that photo, naming the brand labels to keep and the price tags to remove (Settings > AI `PHOTO_PROMPT`, Standard tier, migration `core/0022_photo_prompt_action`; about a cent and a few seconds; falls back to the plain prompt if it fails).

### Fixed
- **Photo editor, AI Remove background (and Studio, Room, Holiday, Clean up) kept removing brand marks:** a pan's brand circle went with our green tag. Now every brand name, logo, maker's label and marking stays; only our green Eco-Thrift label and other price tags come off (owner 2026-11-24). Settings > AI wording updated by migration `core/0021_photo_bg_keeps_brands`. Test added.

## [2.333.0] - 2026-11-24

User-facing theme: **Photo editor: a strip of versions, an Edit tab (our own tools) and an AI tab (Grok)**

> **For Bill:** Open any photo in Photo projects. Under the picture is a strip: Raw first, then every version. Tap one to look at it; the next edit starts from it. X deletes a version (Undo for 5 seconds); the star makes it Main, the one the project grid shows. **Edit**: crop (Free or a ratio: the frame stays still, you drag and pinch the photo behind it, then Apply), turn, Crop to content, light, color, looks and a new background color or see-through, then Save as new version. **AI**: Remove background (white, black or any color), Optimize, Studio shot, Room scene, Holiday scene, Clean up, or your own words; each run lands in the strip in about 20 seconds, the same shape as the picture it started from. Nothing ever crops by itself. Each photo's one edited copy from before is now its first version.

### Added
- **Photo editor versions:** `core.ProjectPhotoVersion` (made from, Edit or AI, action, caption, prompt, file + thumbnail, size, see-through, working / done / failed + error, made by / at) and `ProjectPhoto.main_version` + `raw_is_main` (migration `core/0020_photo_versions`, which also turns each v2.332 edited copy into that photo's first version). Main = the starred version, else the newest finished one, else Raw. API: `POST /api/core/project-photos/<id>/versions/` (an Edit picture), `/ai/` (start a run), `/main/` (star); `/api/core/photo-versions/<id>/` (delete, files too), `file/`, `thumb/`, `again/` (Run again).
- **Edit tab** (`frontend/src/components/photoEditor/`, one shared editor for desk and phone): crop with Free, 1:1, 4:5, 2:3, 3:2, 4:3, 16:9, 9:16 in a fixed frame (drag, pinch, mouse wheel and a zoom slider move the photo; zoom from "whole photo fits" to 5x, the gap shows the background), Free frame corners and edges, turn left / right, Crop to content (a button), Brightness, Contrast, Saturation, Warmth, Hue, Looks (Auto, Vivid, Warm, Cool, B&W), Background (see-through, white, black, lime, any color; a busy photo offers AI Remove background). Our own pixel math (iPhone Safari ignores canvas filters); kept as PNG when see-through, else JPEG.
- **AI tab:** Remove background (white, black or a picked color), Optimize, Filters (Studio shot, Room scene, Holiday scene, Clean up) and Free edit (the person's words plus the standing "keep the item exactly as it is"). Every run is a new version from the one on screen, shown at once as a working tile in its own slot; a run still working after 5 minutes shows failed with Run again. The answer keeps the source's shape (Grok answers in the shape it is sent, tested for 1:1, 4:5 and 16:9; any few-pixel difference is padded with the backdrop color, never trimmed).
- **AI image router edit call** (`image_router.edit_image`: xAI `/images/edits`, OpenAI `/images/edits`, Google Nano Banana with the picture as a part): photo editor runs are logged in AI usage at the model's per-image price and run on the model picked in Settings > AI. Four new actions on the Image tier under Processing > Photo projects: `PHOTO_REMOVE_BACKGROUND`, `PHOTO_OPTIMIZE`, `PHOTO_FILTER`, `PHOTO_FREE_EDIT` (Grok Imagine 2.0 by default).

### Changed
- **Docs:** customers have one website, www.ecothrift.us, and never read "app" (rulebook V15 in `.ai/extended/thrift-plus-decisions.md`; `.ai/extended/phone-site.md` "One website", owner 2026-11-24). Photo projects and its editor are written up in `.ai/extended/photo-projects.md`.
- Photo projects grid shows each photo's Main version; the old Original / Edited dialog and its Remove background / Clean up / Square thumbnail buttons are replaced by the editor (1:1 + Crop to content does what Square thumbnail did). The old `edited*` / `edit_*` columns are no longer read and are dropped in a later release.

## [2.332.1] - 2026-11-24

User-facing theme: **Photo projects: scanned tags now find the item**

> **For Bill:** A scanned tag showed "not found" in Photo projects even for real items. Fixed: the item name now shows after the scan. Photos you already saved with a tag were linked to the item anyway.

### Fixed
- **Photo projects: a scanned tag said "not found"** for real items (ITM0210580). The tag lookup asked for a title field the item does not have and failed; it now reads the product title, and a photo saved with a tag shows that item. Photos already saved with a tag were linked to the item all along. Test added.

## [2.332.0] - 2026-11-24

User-facing theme: **Photo projects: scan a tag, take a photo, and let Grok clean it up**

> **For Bill:** Processing > Photo projects is live. Make a project, tap Scan + photo, scan the tag, take the photo, add a note, Save, repeat. Open any photo for Remove background, Clean up or Square thumbnail (Grok, about 20 seconds); the original is always kept. You see every project; whoever makes one picks who else sees it.

### Added
- **Photo projects** (Processing > Photo projects, `/photo-projects`): a phone-first photo app. Make a project (name, optional description, who else can see it); tap **Scan + photo**, scan the tag (or type it, or tap No tag), take the photo, add a note if you like, Save, and it is back to scanning. The owner sees every project; the creator picks who else can. Each photo opens to **Remove background**, **Clean up** (keeps the setting, removes tags and stickers) or **Square thumbnail**, run by Grok Imagine 2.0 in about 20 seconds; the original is always kept beside the edited copy, with Download. Deleting a photo is immediate; a deleted project disappears now and is removed for good after 30 days. New `core.PhotoProject` and `core.ProjectPhoto` (migration `core/0019_photo_projects`), API `/api/core/photo-projects/` and `/api/core/project-photos/`, service `apps/core/services/photo_projects.py`, tests `apps/core/tests/test_photo_projects.py`.

## [2.331.0] - 2026-11-20

User-facing theme: **The phone site goes live for every phone (the switch goes on right after this release); the new scanner waits for the owner's phone check.** (Dash Update #185)

> **For Bill:** Every phone now gets the new site. Desktops keep the current site, and the scanner stays the current one until you check it on your phone (camera in Safari and in the installed app, a Google and a text sign-in, a join). Rollback is one switch.

### Changed
- `.ai/extended/thrift-plus-surfaces.md`, table "The phone site": the site rows checked (the owner's preview walk), the scanner rows code-checked and waiting for his real-phone check; C12 points at the home card (the Thrift+ band is gone); a phone row for C18 (the receipt claim).
- `.ai/extended/phone-site.md`: a Going live section (AppSetting `storefront.phone_site` on 2026-11-20; `storefront.phone_scan` still off).

## [2.330.0] - 2026-11-20

User-facing theme: **The ThriftBucks example is final (an 18-round critic cycle, signed off by the owner) and is now the same one component on the home's Example window, the Questions page and the phone scanner's What is Thrift+? sheet.** (Dash Update #185; the phone site is still switched off)

> **For Bill:** The example you signed off is in: "ThriftBucks start after 7 days", a growth strip, "Today this item has 20 ThriftBucks", then Keep them (Pay $100, 20 ThriftBucks off next visit, Full value) or Use them (Pay $90, $10 off today, Half value), "Non-member: pays $100. All sales final.", and "Join Thrift+ free". The phone scanner's What is Thrift+? sheet now shows the very same example and says what the live scanner says. Plus Mainline's latest work merged in.

### Changed (Phone site, still switched off)
- `shell/ThriftBucksExample.tsx`/`.css`: the final example (critic cycle with the 7-model panel, 18 rounds, last full-panel grade A; the owner's own final pass); its content is `ThriftBucksExampleBody`, shown in the home's Example window, on Questions and in the phone scanner's What is Thrift+? sheet (`scan/trip/Sheets.tsx`).
- Phone scanner sheet: the live scanner's words (How we price, Keep them., Or use them now., After 7 days on our floor...).
- `.ai/extended/thrift-plus-decisions.md`: V12 has the final words and number rules; the no-fine-print rule is V14 (Dash Update #203 took V13).

## [2.329.0] - 2026-11-20

User-facing theme: **A non-member's receipt says "Claim 12.60 ThriftBucks": join free the same day by its QR and that trip's ThriftBucks are added.**

> **For Bill:** A non-member's receipt now leads with "Claim 12.60 ThriftBucks ... Join free today and they are yours." Its QR carries the sale: if they join and finish that same day, the app adds the trip's ThriftBucks (usable from tomorrow) and tells them so.

User-facing theme: **A non-member's receipt says "Claim 12.60 ThriftBucks": join free the same day by its QR and that trip's ThriftBucks are added.** (Dash Update #204; print server 1.10.1)

> **For Bill:** A non-member's receipt now leads with "Claim 12.60 ThriftBucks ... Join free today and they are yours." Its QR carries the sale: if they join and finish that same day, the app adds the trip's ThriftBucks (usable from tomorrow) and tells them so.

### Added (Thrift+, Dash Update #204, rulebook B15)
- **Claim link on the receipt:** a finished non-member sale on its own day sends `thrift_plus.claim_url` = `HTTPS://ECOTHRIFT.US/J/<TOKEN>` (the sale id plus a 60-bit HMAC, capitals so the QR packs as alphanumeric and stays the member QR's size). `thriftplus/services/receipt_claim.py`; `register.cart_block` adds it; `posReceipt.thriftPlusReceipt` passes it to the print server (1.10.1 puts it in the QR; an older server ignores it).
- **`/J/<token>`** (any case) redirects to `/scan?view=join&claim=<TOKEN>` (`core.views.receipt_claim_link`; a short-link pass-through on the public host like `/i/`).
- **`POST /api/thriftplus/public/me/claim-receipt/`** `{token}`: a member who finished joining the day of the sale (store time), on a membership made that day, gets the trip's ThriftBucks through the register's re-ring (kept, usable from tomorrow, no instant redemption, no credit; items stay AS IS). Refused: BAD_TOKEN, TOO_LATE, ALREADY_CLAIMED (one claim per sale; a sale with a member), NOT_CLAIMABLE (void, training, open), NOT_NEW, NOT_FINISHED, NOTHING. Logged as event `receipt_claim`; 20 tries an hour per member.
- **Both scanners** (live `/scan` and the phone site's): `?claim=` is kept on the phone for that day (`scanner/receiptClaim.ts`, shared), sent once the join is finished, and "12.60 ThriftBucks from today's trip are in your account." / "Use them from tomorrow." shows as an overlay (`ReceiptClaimNote.tsx`; on the phone site from the shell, `phone/shell/ReceiptClaim.tsx`, since a signed-in member leaves /scan for /thriftplus at once).

### Fixed
- **A finished non-member sale lost "would have collected":** completing a sale closes its items' rewards, so the cart read back for the receipt (and reprints) had an empty `guest_line` and no "If member" ThriftBucks. The non-member block of a finished sale now reads the closed rewards, as the re-ring does.

## [2.328.0] - 2026-11-20

User-facing theme: **One ThriftBucks example everywhere (retail $200.00, our tag $100.00, 20.00 ThriftBucks), and nowhere says we check every item. Plus: the phone site's category photos redone.**

> **For Bill:** The scanner's "What is Thrift+?" sheet and ecothrift.us/thriftplus now show the same example as the phone site (keep 20.00 ThriftBucks or pay $90.00 today; a non-member pays $100.00). The home page says "sorted and priced by people who know thrift" (was "inspected"), and the Processing job no longer says "check every item". The phone site's 22 category photos and the About sofa are new plain product photos you passed.

User-facing theme: **One ThriftBucks example everywhere (retail $200.00, our tag $100.00, 20.00 ThriftBucks), and nowhere says we check every item. Plus: the phone site's category photos redone.** (Dash Updates #197, #203, #202)

> **For Bill:** The scanner's "What is Thrift+?" sheet and ecothrift.us/thriftplus now show the same example as the phone site (keep 20.00 ThriftBucks or pay $90.00 today; a non-member pays $100.00). The home page says "sorted and priced by people who know thrift" (was "inspected"), and the Processing job no longer says "check every item". The phone site's 22 category photos and the About sofa are new plain product photos you passed.

### Changed
- Scanner (ecothrift.us/scan), What is Thrift+? sheet: the standard example (rulebook V12) first; the lines say "After 7 days on our floor...", "Keep them." and "Or use them now." (were "They grow as an item sits", "Kept for next time, the Default", "Or redeem them instantly"); How we price says the same (`frontend/src/pages/thriftplus/scanner/tripSheets.tsx` `THRIFTBUCKS_EXAMPLE`; test in `ThriftPlusScannerPage.test.tsx`).
- ecothrift.us/thriftplus: the example in the Get ThriftBucks poster's place (the poster still shows the old $49.36 lamp); Meet Thrift+ text says "After 7 days on our floor..."; Spanish draft of both, and the Spanish "finish at any register" line is now "join on your phone in a minute" (`frontend-public/src/data/thriftPlusAbout.ts`, `pages/ThriftPlusPage.tsx`, `.css`; new `ThriftPlusPage.test.tsx`).
- Never claim we check, test or inspect every item (rulebook V13, `brand.md` Words): ecothrift.us home and its server shell say "sorted and priced by people who know thrift" (`frontend-public/src/pages/HomePage.tsx`, `apps/core/templates/public/home_shell.html`); the phone site's About says "We sort it and price it" / "Sorted and priced by people" (`frontend-public/src/phone/pages/words.ts`); the Processing job seed text drops "check every item" (`apps/hiring/migrations/0002_seed_roles.py`, `0004_role_page_text.py`; the live job is a prod data change).
- Social Weekend pick slot hint: "collect", not "earn" (`frontend/src/api/marketing.api.ts`).
- `.ai/extended/thrift-plus-surfaces.md`: new table "The ThriftBucks example", every surface that explains ThriftBucks, with the proposed poster and sign changes (not reprinted); `thrift-plus-decisions.md` V12 sweep note and V13; `.ai/reference/thrift-plus-posters/11-website.md`.

### Changed (Phone site: category photos, Dash Update #202)
- All 22 category photos and the About sofa redone as plain product photos on white (gpt-image-2.6, cropped, 300 px JPEGs; the sofa 900 px), passed by Bill ("all A", health redone). Unused `c-chair.jpg` and `c-mattress.jpg` removed. Trail: workspace/critic/category-photos/.

## [2.327.0] - 2026-11-20

User-facing theme: **The phone site's header, Visit block and footer were each taken through a critic cycle with a 7-model AI panel (all ended at A-), and the home lost its fine print, its extra explainers and its old lime.** (Dash Update #185; the phone site is still switched off)

> **For Bill:**
> - **Header:** the logo is centred, every small word is at least 13 px, and the Omaha line sits on the light page. On tall phones the logo row stays; on smaller ones only search and the bottom bar stay.
> - **Visit:** the map is drawn from your aerial photo (Eco-Thrift is the west half of the building, next to Mega Saver), with a working Call button and today's hours marked.
> - **Footer:** the black link bar and the footer logo are gone, replaced by four light tiles (About, Questions, Careers, Returns). About is three plain rows, with no "we check every item". Returns opens its own short page.
> - **Quick fixes:**
>   - Best finds shows only pieces with a real photo.
>   - The Thrift+ band and How it works are gone, so the top card is the one ThriftBucks explainer.
>   - No fine print on the main screens: the words that keep a claim true are in the line or behind a link (rulebook V13).
>   - The soft lime replaces the old lime everywhere.
>   - The white edge under the search button is fixed.

### Added
- `pages/Returns.tsx`: a short Returns screen (three steps from terms section 8, non-members AS IS, a link to the full policy); the home's returns card, the footer and the menu open it.
- Tests: `pages/home/Finds.test.tsx`, `pages/home/Visit.test.tsx`, more `shell/TopBar.test.tsx`.

### Changed (Phone site, still switched off)
- Header and bars (`shell/TopBar.tsx`, `BottomBar.tsx`, `shell.css`): 74 px logo row with equal side columns; 13 px account and bar labels; one balance size; the store line on the page ground; Black Friday search button; what stays fixed is decided once at load (logo row only at 740 px tall or more).
- Visit (`pages/home/Visit.tsx`): drawn map true to the southwest corner, Eco-Thrift the west half next to Mega Saver; Call button; "Southwest corner, next to Mega Saver"; today's hours row marked.
- Footer and info pages (`pages/home/Footer.tsx`, `About.tsx`, `Questions.tsx`, `Menu.tsx`, `words.ts`): Help and info tiles; About cut to three rows with no checking or testing claim; Questions has one ThriftBucks answer with the standard example window; menu names match.
- Best finds: only pieces with their own photo (`apps/storefront/services/snapshot.py` `best_finds`); a card whose photo fails is left out; no fine print.
- Home: the Thrift+ band and How it works removed (one explainer); cards link to `/thriftplus` and `/returns`.
- No fine print on the home cards, the store list or the Thrift+ page (rulebook V13); BO-HO-GO says "Thrift+ members · Clothing".
- `kit.css`: `--lime` is the soft lime `#e3efbe` (was `#c8e382`); the search button uses the tag colours; `phone.html` theme colour matches the header green.
- `.ai/extended/thrift-plus-decisions.md`: V13. `.ai/extended/brand.md`: one lime.

## [2.326.0] - 2026-11-20

User-facing theme: **Settings > AI rebuilt: one Refresh gets every model, price and score in seconds; actions sit on Fast / Standard / Best tiers, listed by workspace with their cost per run; AI suggests the tiers.**

> **For Bill:** Settings > AI now has three parts. **Models:** one Refresh asks every provider (OpenAI is in now, and image models from OpenAI, Google and xAI), Artificial Analysis and three models at once, in seconds; new prices fill in, and a price that differs from yours shows "Check" until you pick. Tick models to Try them side by side (answers or pictures, with time and cost) or archive them; click any name, id or price to change it; Text / Image and Live / Archived switch the list; a Released column shows when each model came out. OpenAI and Google image prices are filled from their own pricing pages. **Tiers:** Fast, Standard and Best (plus Image) each have one model and one effort; archiving or swapping a model only changes this map, so actions are never stale. **Actions:** every AI job in Dash by Workspace > Page > Function, its tier, what it runs on, runs in 30 days and cost per run; "AI: suggest tiers" proposes a tier per action and you click to take it.

User-facing theme: **Settings > AI rebuilt: one Refresh gets every model, price and score in seconds; actions sit on Fast / Standard / Best tiers, listed by workspace with their cost per run; AI suggests the tiers.** (Dash Update #195)

> **For Bill:** Settings > AI now has three parts. **Models:** one Refresh asks every provider (OpenAI is in now, and image models from OpenAI, Google and xAI), Artificial Analysis and three models at once, in seconds; new prices fill in, and a price that differs from yours shows "Check" until you pick. Tick models to Try them side by side (answers or pictures, with time and cost) or archive them; click any name, id or price to change it; Text / Image and Live / Archived switch the list; a Released column shows when each model came out. OpenAI and Google image prices are filled from their own pricing pages. **Tiers:** Fast, Standard and Best (plus Image) each have one model and one effort; archiving or swapping a model only changes this map, so actions are never stale. **Actions:** every AI job in Dash by Workspace > Page > Function, its tier, what it runs on, runs in 30 days and cost per run; "AI: suggest tiers" proposes a tier per action and you click to take it.

### Changed (Settings > AI, Dash Update #195)
- **Tier map** (`core.AiTier`, migration `core/0018_ai_tiers`): Fast, Standard, Best (text) and Image, one model and one effort each. Actions point at a tier; an action may still have its own model or effort. `ai_model` / `ai_effort` resolve action, then tier, then `.env` `AI_MODEL`. Archiving a model clears the tiers and actions on it. The migration keeps every action on the model and effort it ran on (Spark actions on Fast, Opus 5.5 on Best, blank ones on Standard with no model = `AI_MODEL`, as before). `best_text_models()` gives the best model per provider (for #196).
- **Actions by workspace:** each action has workspace, page, function and a one-line description, listed in the sidebar's workspace order, with runs and cost per run from `AIUsage` (thinking tokens included) at the model it runs on now, cost per run on each tier, and 30-day spend. Three AI jobs that picked their model in code got rows: `PRODUCT_STANDARDIZE` (intake standardize; Fast, effort high, as before), `HIRING_REPLY` (Sonnet 5.5 as its own model, as before) and `AI_TIER_REVIEW`. Sonnet 5.5 and Gemini 3.8 Flash, still called by code while archived, are back on the list as the stock-photo finder's and photo check's own models.
- **AI: suggest tiers:** one call to the `AI_TIER_REVIEW` model with every text action (what it does, runs, tokens, cost per run on each tier) and the tier map (price, Artificial Analysis Intelligence Index and cost per test task); a proposed tier waits on the action until it is taken or dismissed.
- **Refresh replaces "Refresh prices" and "Update":** provider list APIs (Anthropic, OpenAI, xAI, Google, Meta), Artificial Analysis (`ARTIFICIAL_ANALYSIS_API_KEY`; without it "no AA data") and a three-model price triage run in parallel. A blank price is filled from AA (or two agreeing triage models); a saved price is never overwritten: a different one waits as a flag with Use / Keep saved. Models a provider stopped listing are named. The old Opus web price check (`check_ai_prices`, minutes) is removed.
- **Models table:** a Text / Image toggle and a Live / Archived toggle (with counts; image models show $ per image and arena Perf), checkboxes with bulk Try and Archive (Unarchive in the Archived view), click-to-edit model id, name, AA model and prices (the edit dialog and per-row buttons are gone). Perf (AA Intelligence Index, or the text-to-image arena ELO for image models) and AA cost per task (AA's cost for one test question, thinking included). The tier picker lists Model, Perf, Cost, best first.
- **Image models from every provider:** `services/image_router.py` calls xAI, OpenAI (gpt-image) and Google (Nano Banana, Imagen); Label Studio's background image uses it. Image models carry a per-image price: xAI's from its own model list; OpenAI's and Google's from their pricing pages, read 2026-11-20 (`IMAGE_PAGE_PRICES`: OpenAI at medium quality 1024x1024, which the router now asks for; Google at 1K), filling only a blank price; a typed price wins and every picture is logged at it. Try sends one prompt to several text and image models at once.
- **OpenAI routing:** `gpt-*` / `o<digit>*` models route to OpenAI (`OPENAI_API_KEY`, chat completions). Thinking tokens of xAI and Gemini now count in the usage log, so their logged cost includes thinking.
- Tests: `apps/core/tests/test_ai_settings.py` (tier resolution follows a swap and an archive, the migration's mapping, Refresh merging and price flags, AA matching, two-of-three triage, action order and cost per run, the tier review, router token counts); `AiPanel.test.tsx`.

## [2.325.0] - 2026-11-20

User-facing theme: **The phone site's home now opens with "No Thrift+? You're paying way too much.", proved by today's floor, with one standard ThriftBucks example; the header never moves.** (Dash Update #185; the phone site is still switched off)

> **For Bill:** The first card on the phone site's home says, in your words, "No Thrift+? You're paying way too much." Under it, three quiet lines from today's floor: how many of our items carry ThriftBucks, the typical share of the tag, and 3-day returns for members. Then Join free and Example. Example opens a small window with one normal item (retail $200.00, our tag $100.00, 20.00 ThriftBucks; keep them, or pay $90.00 today; a non-member pays $100.00, all sales final); it closes with the × or a tap outside. That example is now the one standard every surface should use (rulebook V12). No fine print on the card. After it: Black Friday (until Nov 27), BO-HO-GO (Nov 27 to Dec 31; both leave by themselves) and 3-day returns, "Thrift+ members only". The price tag is now an ink block with soft lime numbers, and special deals (Black Friday, door busters, BO-HO-GO) get a gold tag, never on black. The count of what is in store is gone, the lime strip above the header on home is gone (the header sits in the same place on every page), and the site says "items", never "pieces".

### Added
- `home.json` `bucks`: the share of floor items that carry ThriftBucks today and the typical item's share of its tag (`apps/storefront/services/snapshot.py`; test in `apps/storefront/tests/test_feeds.py`).
- `shell/ThriftBucksExample.tsx`: the standard ThriftBucks example in a window over the page (rulebook V12).

### Changed (Phone site, still switched off)
- Home specials, normal days: the "In store today" count card is replaced by the Thrift+ card (rulebook V11); BO-HO-GO shows on normal days until Dec 31 ("Starts Fri Nov 27", then "Through Dec 31"); the returns card says "Thrift+ members only" in its headline (`pages/home/Specials.tsx`, new `Specials.test.tsx`).
- No strip above the header on home (`shell/TopBar.tsx`); a future notice goes under the store line or above Best finds (`.ai/extended/phone-site.md`).
- "items" instead of "pieces" in the store list, Categories, About, the item page, Questions and the stock-photo line.
- `.ai/extended/thrift-plus-decisions.md`: V11 (the card) and V12 (the standard example; how wording decisions are kept).
- Price tag: an ink block with soft lime numbers (was black with lime), from `--tag-bg` / `--tag-num` in `kit.css`; every tag-like chip uses them. A gold deal tag (`<Tag deal />`, `--deal-bg` / `--deal-num`) on Black Friday, the door busters and BO-HO-GO; the Black Friday teaser card is cranberry and the door busters card cream, so gold is never on black. `.ai/extended/brand.md` has the phone tokens.

## [2.324.1] - 2026-11-20

User-facing theme: **The order window's empty Manifest card takes a dropped file again.**

> **For Bill:** When an order has no manifest, the Manifest card in the order window is a drop box again, like the old order page: drag a CSV or TSV onto it, or click it to browse. Staff still just see "No manifest yet."

User-facing theme: **The order window's empty Manifest card takes a dropped file again.**

> **For Bill:** When an order has no manifest, the Manifest card in the order window is a drop box again, like the old order page: drag a CSV or TSV onto it, or click it to browse. Staff still just see "No manifest yet."

### Fixed (Order window: manifest drop box)
- `OrderCard.tsx`: with no manifest, the owner's Manifest card is a dashed drop zone (drag a CSV/TSV or click to browse; Enter/Space too), restored from the retired order page (v2.323.0). Test: `OrderVendorCards.test.tsx` drops a file and checks the upload.

## [2.324.0] - 2026-11-20

User-facing theme: **Receipts: the Thrift+ block shows ThriftBucks today with their expiry, the balance and a QR to ecothrift.us (print server 1.10.0); applicants get AI-written Follow up and Not now emails and texts.**

> **For Bill:** Member receipts now show today's ThriftBucks with their expiry date, the member's balance, and www.ecothrift.us with a QR; the fine print is gone. It reaches the registers when print server 1.10.0 is installed on each one. On any applicant there is now a Follow up button next to Not now. Type or paste what you want to tell them, press Write it with AI, and the email (and a short text) opens in the usual review: edit, Send or Cancel. It goes from our hiring mailbox (and our number, only to people who ticked the text box) and shows on their history. Not now has the same box: pick the reason, type what to tell them, and the AI's email replaces the standard one ("Use the standard email" goes back).

User-facing theme: **Receipts: the Thrift+ block shows ThriftBucks today with their expiry, the balance and a QR to ecothrift.us (print server 1.10.0); applicants get AI-written Follow up and Not now emails and texts.** (Dash Updates #193, #192)

> **For Bill:** Member receipts now show today's ThriftBucks with their expiry date, the member's balance, and www.ecothrift.us with a QR; the fine print is gone. It reaches the registers when print server 1.10.0 is installed on each one. On any applicant there is now a Follow up button next to Not now. Type or paste what you want to tell them, press Write it with AI, and the email (and a short text) opens in the usual review: edit, Send or Cancel. It goes from our hiring mailbox (and our number, only to people who ticked the text box) and shows on their history. Not now has the same box: pick the reason, type what to tell them, and the AI's email replaces the standard one ("Use the standard email" goes back).

### Changed
- **Receipts: the Thrift+ member block says what is worth knowing** (Dash Update #193; print server 1.10.0). The block now reads "+13.68 ThriftBucks today, expires Dec 20" (a redeemed-instantly trip keeps its "-35.00 ThriftBucks instantly: $17.50 off"), "Your balance: 42.10 ThriftBucks" (after this sale; a Thrift+ credit line only when there is credit), "See expiration details and more at www.ecothrift.us" and a QR to the website. The fine print paragraph and the block's "35.00 used" are gone (ThriftBucks used stays above Subtotal). Non-member and return receipts keep their blocks (a return prints no balance). Dash sends the same payload; the change is in the print server, which needs a release and an install on each register.

### Added (Applicants: Follow up / Not now written by AI)
- `apps/hiring/reply.py`: an AI draft (`HiringAiJob` kind `reply`, migration `hiring 0022`, background run polled like the other hiring AI) from staff's words, the application (roles, stage, answers, flags from `callouts`, interviews, latest history) and the store facts (one location from the careers file, the store hours setting); Sonnet 5.5 at medium; house voice from the Not now template; braces and the AI's own sign-off stripped, then the presser's name and the house sign-off. The result is the review's email draft (`ai: true`, no template link) and a text draft (`texts.draft_words`: offered only with their tick; practice, no number, no tick or stopped say why).
- `POST hiring/applications/<id>/reply-draft/` (`which` follow_up / not_now, `context`, `reason`), `POST .../follow-up/` (`ai_job`, `email`, `text`): mails through `emails.send`, logs "Emailed: Follow-up email" with the words and the notes it came from; the stage stays. Not now keeps its one path: `not-now/` takes `ai_job` (the email's edits are measured against the AI's words) and `text`, sent through `texts.send_words` → `texting.service.send` (consent checked there).
- Applicant page: Follow up on every stage; `FollowUpDialog` and `AiWriteBox` (`ReplyUi.tsx`, fixed-height status line, "Writing… Ns"); the Not now dialog gets the same box, the text block and "Send email and text". The review hides the "filled in by Dash" legend when an email has no Dash values. Tests `test_reply.py` (AI mocked) and `replyUi.test.tsx`.

## [2.323.0] - 2026-11-20

User-facing theme: **One order window for everyone: it shows everything, and the owner edits right in it (auto-save). The order edit page and its intake drawer (undo, delete) are gone.**

> **For Bill:** Click an order and you see it all: the dates and the step it is on (All dates opens every date and time), costs with margin, units, and the manifest (file, day, rows, categories, value; the file opens the preview/download). You click any value to change it and it saves itself: no Edit, no Save. Staff see the same window read only and change orders through their pages (Receiving and so on). The intake timeline drawer, its undo steps, manifest remove and Delete are gone, and so are Preprocessing's "Undo" and "Rewind finalize" buttons that opened it; ask Claude Code for those cleanups.

User-facing theme: **One order window for everyone: it shows everything, and the owner edits right in it (auto-save). The order edit page and its intake drawer (undo, delete) are gone.** (Dash Update #191, Item-style windows)

> **For Bill:** Click an order and you see it all: the dates and the step it is on (All dates opens every date and time), costs with margin, units, and the manifest (file, day, rows, categories, value; the file opens the preview/download). You click any value to change it and it saves itself: no Edit, no Save. Staff see the same window read only and change orders through their pages (Receiving and so on). The intake timeline drawer, its undo steps, manifest remove and Delete are gone, and so are Preprocessing's "Undo" and "Rewind finalize" buttons that opened it; ask Claude Code for those cleanups.

### Changed (Order window: the only order view)
- `OrderCard.tsx`: reads `/card/` and `detail-surface`. Header with the step buttons (Start Preprocessing, Receiving, Start Processing, Finish truck, Close the truck, Truck Plan; same gates as before). Lifecycle: the five dates, "Current" on the last step done, the later steps, and **All dates** (created, manifest uploaded, standardized, AI cleanup, review saved, finalized, receiving, processing, truck finalized, claim filed, closed, last changed); Lifecycle has its own column (last on a phone), so opening it moves nothing else. Costs (purchase, fees, shipping, total, retail, margin, est. shrink, Truck Plan), Units (condition, items, pallets, manifest, where), Manifest (upload when none, owner only), notes/claims.
- Read and edit look the same: `InlineEditableValue` shows the value in the surrounding font; for the owner (superuser, not viewing as) a click turns it into an input in place (text, money, count, date, condition list); Enter or leaving saves, Escape puts it back. `useOrderAutosave` sends one PATCH after half a second of quiet (dates set the status while ordered → delivered, as before), refreshes the window, flashes green or red.

### Removed
- `OrderDetailPage.tsx` (the order edit page) and `OrderIntakeTimelineDrawer.tsx` (intake timeline, undo to a step, remove manifest, purge delete), with their frontend hooks and API calls. Preprocessing's "Undo" (standardize) and "Rewind finalize…" buttons, which opened that drawer. The server endpoints stay for Claude Code cleanups: `undo-preview/`, `undo/`, `delete-preview/`, `purge-delete/`, `remove-manifest/`.
- Shared order rules now in `components/inventory/orderDetail/orderSteps.ts`. No API change: `detail-surface` already carries every field. Tests: `test_po_manifest_meta_surface.py` (the fields the window reads), `OrderVendorCards.test.tsx` (lifecycle, costs, manifest with and without, All dates, staff read only, owner edit saves).

### Fixed (housekeeping)
- `apps/hiring/callouts.py` and its tests wrote en/em dashes as typed characters, failing `apps/routines/tests.py` NoDashesTests (red on main since v2.318.0); they are now `\u2013` / `\u2014` escapes. Flags read the same.

## [2.322.0] - 2026-11-20

User-facing theme: **The phone site's scanner uses the whole screen, and eleven things found in a full walk are fixed.** (Dash Update #185; the phone site is still switched off)

> **For Bill:** Before your phone walk, a tester went through every screen at two phone sizes on real data. Fixed: truck and Best finds cards no longer show a category picture in place of the product (a plain tile when a piece has no photo of its own); a mistyped address on a phone gets the new site's page; typing a tag as the site shows it (0156211) works in the scanner; list counts are all in pieces; "0.00 ThriftBucks" everywhere; the install card and trip total no longer cut off; Scan no longer downloads the whole store list; signing out mid-join leaves a clean address; a missing blog picture no longer shows a broken icon; the price is in view on an item page with a photo on a small phone. Also: the scanner's sign-in, join and selfie steps use the whole screen (their buttons are in view without scrolling); a member who has not finished joining sees "Finish joining" in the top bar; the 1 MB camera file for iPhones loads only when the camera is about to open; the store list refreshes when a shopper comes back to the tab.

### Changed (Phone site, still switched off)
- Scanner: every `/scan` view hides the site's logo and search rows (`html[data-scan]`); the decoder warms with the scanning view only; typed 6 or 7 digits become `ITM` + 7 digits; sign-out leaves `/scan`.
- Top bar: "Finish joining" for a member with `needs_phone` or finish steps left.
- Home sliders: a card without its own photo shows a category text tile; home cards say "0.00 ThriftBucks".
- Store list: counts in pieces in the switch, the chips and the result line.
- Serving: on a phone that gets the phone site, every page path except `/shop`, `/checkout` and `/hold` is the phone site (so a mistyped address gets its not-found page); old Shopify redirects still run first (`apps/core/middleware.py` `phone_owns`, `CLASSIC_ONLY_RE`).
- `lib/stock.ts`: revalidates with the ETag when the tab comes back after two minutes; `/scan` no longer loads it.
- Install card and trip total fit at 360 to 390 px; blog pictures that fail are removed; item photo height shrinks on short screens.

### Fixed (tests)
- `apps/core/tests/test_ai_settings.py` counts the two Settings > AI purposes v2.320.0 added (`STOREFRONT_STOCK_PHOTO`, `STOREFRONT_PHOTO_CHECK`); it failed on main since then.

## [2.321.0] - 2026-11-19

User-facing theme: **The Owner page's owed line runs on into the next 3 weeks, dropping as ThriftBucks expire.**

> **For Bill:** You asked how many ThriftBucks expire today, tomorrow and on. Owner → "Owed to members" is now one line on one time scale: green for the last 8 weeks up to today (dotted mark), then orange for the next 21 days, stepping down each day by the ThriftBucks that expire then (if nobody spends or collects). Under the orange part, a bar per day shows how big that day's drop is (hover a bar: the day, the amount, how many members). Below: expiring tomorrow, in 7 days and in 21 days. The Thrift+ page is left alone for its later overhaul.

User-facing theme: **The Owner page's owed line runs on into the next 3 weeks, dropping as ThriftBucks expire.** (Dash Update #188, Thrift+)

> **For Bill:** You asked how many ThriftBucks expire today, tomorrow and on. Owner → "Owed to members" is now one line on one time scale: green for the last 8 weeks up to today (dotted mark), then orange for the next 21 days, stepping down each day by the ThriftBucks that expire then (if nobody spends or collects). Under the orange part, a bar per day shows how big that day's drop is (hover a bar: the day, the amount, how many members). Below: expiring tomorrow, in 7 days and in 21 days. The Thrift+ page is left alone for its later overhaul.

### Added (Owner page: owed, then expiring by day)
- `apps/thriftplus/services/ledger.py` `expiring_by_day(on, days=21)`: replays `lots()` for every real (non-practice) membership with ThriftBucks rows; lots with something left and use-by today or later, grouped by expiry day (use-by + 1) through `on + days`, with members per day; `total` and `members` count every unused lot, any day. Read-only; one query per membership (a few hundred: fine). Same math as the 11-19 one-off.
- `GET /api/thriftplus/rewards/expiring/?days=21` (managers; `days` 1 to 90).
- Owner page, "Owed to members": `OwedChart` replaces the owed sparkline. Points placed by date (the last week's short segment is no longer stretched), past in green, today dashed, the projection in orange as steps (owed now minus what expires through each day), drop bars from the bottom (hover titles), two caption lines; fixed height loading or loaded, and the time scale is fixed before the expiring numbers arrive, so nothing moves. Tests `test_expiring_bucks.py` (partly spent, voided, own use-by, past-date and practice lots, the API) and `OwnerPage.test.tsx`.

## [2.320.0] - 2026-11-19

User-facing theme: **The phone site's Best finds now show each piece's own catalog photo, pulled daily from the seller's truck list.** (Dash Update #185; the phone site is still switched off)

> **For Bill:** Your order: "yes we need this scheduled for daily. Pick the best items we have ensure they have nice stock photos", with "a small disclaimer once you do click into the product details", and your rule "NEVER EVER EVER use photos you got from us for other purposes ... you CAN use the photo sheets photos". Each morning (with the daily routines job) Dash looks at the pieces on the floor and gives each one a photo-sheet photo if it has one, else the seller's own catalog photo from its truck list. Wayfair's lists carry one for every row (the address in the list is broken, Dash rebuilds the real one): on a test copy, 100 floor pieces got their photo at no cost. Walmart and other lists have none, so those pieces only show a photo-sheet photo for now. Best finds now features only pieces with a photo. The item page says "Stock photo. The piece in our store may not match it exactly." under a seller photo. A wrong photo: Dash admin, Stock photos, Reject (that piece is not looked up again for 90 days). An AI web search for photos is built but OFF (it found 0 of 7 in a test).

### Added (Phone site: stock photos)
- `apps/storefront` `StockPhoto` (migration `storefront 0001`, which also adds two Settings > AI purposes): one photo per piece, from the seller's manifest image (Wayfair: rebuilt from the image number in `Image URL`), or an AI web search when `storefront.stock_photos_web` is on (off). Admin list with Reject.
- `storefront_stock_photos` command, run at the end of `materialize_routines` (never stops the routines; 10-minute cap; at most `storefront.stock_photos_manifest_daily` = 300 downloads; `storefront.stock_photos` off stops it).
- Feeds: a public photo is a photo-sheet photo, else a found or approved stock photo; never an Add item photo. Best finds = the best pieces that have a photo. The photo address serves only those.
- Item page: the photo on top; the "Stock photo" line under a seller photo, in reserved space.
- `.ai/extended/thrift-plus-surfaces.md`: a table maps every customer row to its phone-site version (not yet checked on a real phone).

### For #186 and #187 (Mainline)
- `find_stock_photo(*, key, title, brand='', model='', identifiers=None, product=None, manifest_row=None, web=None)`, `manifest_image_url(manifest_row)`, `StockPhoto` statuses found / approved / rejected / none with `approved_by` / `approved_at`.

## [2.319.0] - 2026-11-19

User-facing theme: **Sign brand board v2: real kraft, pallet wood and denim, and Atkinson Hyperlegible headlines on signs and Dash titles.**

> **For Bill:** The brand board every sign is built from now has its final materials: kraft cardboard, pallet wood and denim as real surfaces with the words right on them (your pick R). Headlines on Customer, Thrift+ and Information signs use Atkinson Hyperlegible instead of Nunito, and Dash's new-look page titles (Design Lab, the home HR tab) use it too. Colours are unchanged.

User-facing theme: **Sign brand board v2: real kraft, pallet wood and denim, and Atkinson Hyperlegible headlines on signs and Dash titles.** (Dash Update #134)

> **For Bill:** The brand board every sign is built from now has its final materials: kraft cardboard, pallet wood and denim as real surfaces with the words right on them (your pick R). Headlines on Customer, Thrift+ and Information signs use Atkinson Hyperlegible instead of Nunito, and Dash's new-look page titles (Design Lab, the home HR tab) use it too. Colours are unchanged.

### Changed (sign brand board v2, #134)
- **Sign materials**: kraft, pallet wood and denim are now real surfaces that fill the panel, with the words straight on them (R, picked by Bill 11-19 after four rounds; art-directed with Astra, plates in `design/signage/art/materials/r4/`). Board v2, `brand-board.md` section 3, sample signs `templates/texture-sign-r.html.j2`.
- **Headline font**: Atkinson Hyperlegible Next replaces Nunito as the title font of sign pairing 1 (Customer, Thrift+, Information) and of Dash's Eco theme (Design Lab); Manrope stays the text font. Nunito no longer loads in `index.html` (the Thrift+ scanner loads its own for numbers).

## [2.318.1] - 2026-11-19

User-facing theme: **The public store feeds no longer use any photo staff took for Add item.** (Dash Update #185)

> **For Bill:** Your rule: "NEVER EVER EVER use photos you got from us for other purposes. like the add item photos. you CAN use the photo sheets photos." The phone site's public data feed (v2.317.0) showed the Add item photo on Best finds, and its public photo address served it. Now no feed carries one and that address answers "not found". Customers never saw them (the phone site is still switched off). Photo-sheet photos and checked stock photos come next.

### Fixed (Phone site feeds: photos)
- `apps/storefront`: the snapshot no longer reads `Product.photo_thumb`; the item endpoint gives no photo; `photo/<pid>/` answers 404 for every product until approved sources (photo sheets, pulled stock photos) are wired in. Test `NoInternalPhotosTests` holds the rule. `.ai/extended/phone-site.md` states it.

## [2.318.0] - 2026-11-19

User-facing theme: **Applications show flags, and the interview invite can call them out.**

> **For Bill:** Each application now shows amber flags when the answers don't match the job: pay asked above the $15 start ("Asks $22 (starts at $15)"), hours or days that don't fit, or a late start date. They show on the card and as tiny marks in the list; they never block anything. When you send the interview link, the review now has "Things to call out": one ready paragraph per flag (the pay one explains the 90 days at $15, then Entry / Senior / Lead). Untick one, change its words, or add your own line before you press Send. With nothing ticked, the email reads as before. The paragraphs are edited once in People → Emails → Interview link.

User-facing theme: **Applications show flags, and the interview invite can call them out.** (Dash Update #184, HR)

> **For Bill:** Each application now shows amber flags when the answers don't match the job: pay asked above the $15 start ("Asks $22 (starts at $15)"), hours or days that don't fit, or a late start date. They show on the card and as tiny marks in the list; they never block anything. When you send the interview link, the review now has "Things to call out": one ready paragraph per flag (the pay one explains the 90 days at $15, then Entry / Senior / Lead). Untick one, change its words, or add your own line before you press Send. With nothing ticked, the email reads as before. The paragraphs are edited once in People → Emails → Interview link.

### Added (Hiring: application flags and invite call-outs)
- **Flags** (`apps/hiring/callouts.py`): worked out from the answers against the roles applied for, nothing stored. Pay above `Job.pay_min` (free text "$20", "15.50", "$18-20"; the low end counts), hours outside the role's hours (its hours text, or full / part time), fewer than 3 of the days the schedule names, a clear start date more than 21 days after applying, and missed must-haves. With more than one role, a flag shows only when no role fits. `callouts` on the application list and card.
- **Dash**: amber chips in the card's Flags section (must-haves keep their red / green marks); short marks in the list line ("$22", "45h") for New, Reviewed and Contacted.
- **Interview invite**: the review shows the call-outs (heading + one paragraph per flag, filled from the job and `hr.pay_levels`) to untick, edit or add to; the ones kept go in before the interview link. A send without review keeps them all; none → the email is unchanged.
- **Settings**: careers file `email.flag_notes` (heading, pay, hours, days, start, must_have), edited on People → Emails → Interview link (Call-outs card) or through the careers file; a blank paragraph falls back to the default.

## [2.317.0] - 2026-11-19

User-facing theme: **A new, fast phone site and Thrift+ scanner are in the release, switched off: customers see no change, and the owner previews it with a signed link.** (outside initiatives)

> **For Bill:** This is the whole phone rebuild in the look you approved, shipped dark. Nothing changes for customers: the current site and the current scanner keep serving until you turn on two settings (`storefront.phone_site`, then `storefront.phone_scan`). Your own phone gets it from a signed preview link (it works for a week; the phone then stays on the new site for 30 days; `?site=classic` goes back). Nobody can turn the preview on by guessing the address. Desktops keep the current site.

### Added (Phone site, dark)
- **A second, lean entry in the public site** (`frontend-public/phone.html`, `src/phone/`): home (specials, Best finds, categories, Thrift+, On the truck, how it works, visit), the In store and Coming lists with search, item pages, categories, the Thrift+ member page, About, Questions, Careers (roles, apply in short steps, interview, offer), Terms, Privacy, Blog, the emailed sign-in page. React and the router only, one bundled font, no UI library. The current site's build is unchanged.
- **The Thrift+ scanner rebuilt for the phone site** (`src/phone/scan/`): sign-in and join, the code screen, add phone, finish joining with the selfie, the camera, the scan answer and trip, My QR, the balance and the account. Same addresses, same calls, same stored data and the same sign-in words as the live scanner, which stays in place.
- **Public feeds** (`apps/storefront`): the searchable stock and the home data are built once, kept gzipped in the server's memory and refreshed every 5 minutes; a request does no database work. The phone downloads the stock once and searches it locally. Never in a feed: cost, notes, draft prices, 18+ products. A coming piece states its retail and "Priced on arrival".
- **Serving** (`apps/core/middleware.py`): the two switches (absent = off), the signed owner preview (`manage.py phone_preview_link`, cookie `eco_site`), the home data stamped into the page, and a rollback that also reloads open tabs. Vite's hashed files are now served as never-changing (`WHITENOISE_IMMUTABLE_FILE_TEST`), for the current site too.
- **Update and install on the phone site:** a bar when a newer release is out, and an install card (Android button, iPhone steps). No service worker.
- Docs: `.ai/extended/phone-site.md`.

### Tests
- `apps/storefront/tests` (17), `apps/core/tests/test_phone_site.py` (37), 324 public front-end tests (218 for the phone scanner, ported from the live scanner's cases). The phone scanner's tests run in the `thriftplus` lane.

## [2.316.0] - 2026-11-19

User-facing theme: **A markdown now resets an item's ThriftBucks to 0 and starts a new 7-day wait.** (outside initiatives)

> **For Bill:** Your rule (rulebook P3a, 11-19): ThriftBucks never carry over a markdown. The engine used to keep them and only cap them at 95% of the new tag, so a console table marked from $1,491.71 to $100.00 still showed 95.00. Now the register and the scanner give none the moment a tag is lowered, and that night's run sets the ThriftBucks to 0 and starts the 7-day wait again. A raised tag keeps its clock, and the day-90 exit clock does not restart. The pieces already marked down are corrected by a request (Superuser, Requests: "Reset ThriftBucks kept through a markdown").

### Changed (Thrift+: a markdown resets ThriftBucks)
- **Reward engine**: lowering an item's tag sets its ThriftBucks to 0 and makes that night day 1 of a new 7-day wait; after it they grow on the new tag. The day is kept on the item (`ItemReward.reset_on`, thriftplus migration 0034) and logged with the old tag, the new tag and the ThriftBucks it had.
- **Register and scanner**: an item marked down since last night's run gives no ThriftBucks at once, before the nightly run sees it.
- **Request kind `thriftplus.markdown_reset`**: lists floor items whose ThriftBucks survived an earlier markdown and sets each to what a reset on its markdown day gives. It only lowers, logs every change on the item, and finds nothing on a second run.
- **Rulebook**: P3a added; P3 no longer says ThriftBucks shrink only on a retag.

### Fixed (docs)
- `CHANGELOG.md`: a second copy of the file header (with its own `[Unreleased]` heading) sat between 2.308.0 and 2.307.0 since 11-16; removed.

## [2.315.0] - 2026-11-19

User-facing theme: **The register finds an old tag even when the scanner types in lower case, and keeps every scan it cannot find.**

> **For Bill:** Old tags (printed before October 28) hold the plain item number in their QR. The register matched it letter for letter, so a scanner typing in lower case (Caps Lock on) got "Item not found" on old tags while new tags still worked. It now matches the item number in any case. Every scan it still cannot find is kept as a register event with exactly what the scanner sent, so the next time a tag will not scan we can see why.

### Fixed (Register: old tags that would not scan)
- **Register scan** matches the item number in any case: a scanner typing in lower case (Caps Lock on) got "Item not found" on pre-October 28 tags, whose QR is the plain item number (sale R-20261119-026: a fan and a counter stool). No two items share a number that differs only by case.
- **Every scan the register cannot find** is kept as a register event ("Scanned code not found", pos migration 0052) with exactly what the scanner sent, and logged as REGISTER_SCAN_NOT_FOUND. Practice-register scans are not kept.

## [2.314.0] - 2026-11-19

User-facing theme: **Standardize no longer times out on a big manifest: a 1,155-row truckload saves in seconds, not 41.**

> **For Bill:** Standardize does not use the AI; it saves each manifest row. It saved them one at a time, about two database calls per row, so the Walmart truckload (order 461, 1,155 rows) took 41 seconds and Heroku cut the page off at 30 with "Failed to standardize manifest", although the save finished. It now reads all the rows once and saves them in two batches. Nothing changes on the page.

### Fixed (Preprocessing: Standardize on a big manifest)
- **Standardize Manifest** reads the order's manifest rows in one query and writes them in two bulk saves, instead of a query pair per row. A 1,155-row truckload (order 461) took 41 seconds and hit Heroku's 30-second cut-off ("Failed to standardize manifest") although the save finished; it now takes a few seconds. Same result, same rows kept on a rerun.

## [2.313.0] - 2026-11-18

User-facing theme: **Thrift+ sign-in codes can now come from our own number, (888) 812-7905: the terms cover it.**

> **For Bill:** Sign-in codes were costing about 6 cents each through Twilio Verify ($36 so far in November). The Thrift+ terms (section 10.3) now cover codes and sign-in links texted from our own toll-free number, so the switch "thrift_plus.own_number_codes" can go on; codes then cost about a penny. Members who joined before today are not asked to agree again; staff can text a sign-in link only to members who joined under the new terms, and everyone else uses the Sign-in QR as before. A phone stays signed in for a year, renewed each time it is used.

### Changed (Thrift+ texts from our own number: the terms)
- **Thrift+ terms, section 10.3 (English and Spanish), version November 18, 2026:** the texts we send are sign-in codes and sign-in links the member asks for, in the app or from a cashier (before: codes only). New joins agree to this version (`register.TERMS_VERSION` 2026-11-18).
- **Text sign-in link (Staff app)** is offered only for members who agreed to the November 18 terms or later. Members who joined before keep the Sign-in QR; nobody is asked to agree again.
- No change to how codes work or how long a phone stays signed in (one year, renewed on use).

## [2.312.0] - 2026-11-17

User-facing theme: **Report it to Bill: every new incident report texts Bill at once, a "Report something" button sits in every staff top bar, and the Report It to Bill policy is ready to send for everyone's signature (Dash Update #183).**

> **For Bill:** Every new incident report now texts you (it still lands in your Dash messages too). Who gets the text is Settings → People → **Incidents**, "Incident alerts go to", set to you. The text goes out from our number only while "Staff texts from our number" is on (Settings → People → Texts); until then it is kept as held. Every staff member has a small red **Report something** button in the top bar beside the bell: one tap opens the incident form, from any page. The policy "Report It to Bill the Same Day" is a document ready to send: HR → Requests → Documents → **Sent to everyone**, pick it, **Send**. The same panel shows who has signed, who hasn't, and who joined later.

### Added (Report it to Bill, Dash Update #183)
- `apps/hr/incident_views.py`: `text_alert` texts the `hr.incident_alerts_to` person (a user id) on each new report via `texting.send_staff_text` (key `incident_alert`; held while staff texts are off); never the person who filed it. The Dash message to owners is unchanged. The setting is owner-only (`core` `ADMIN_ONLY`).
- Migration `hr 0028_report_to_bill`: seeds `hr.incident_alerts_to` with Bill's login, and the e-sign template "Report It to Bill the Same Day" (kind `policy`, the policy's words, one tick: "I have read this policy and will follow it."). Nothing is sent.
- Settings: a `person` setting kind (pick from active staff, shows who has no phone on file); People → Incidents.
- Frontend: `components/layout/ReportSomethingButton.tsx` (top bar, staff logins; the incident form in place) and its `useFileIncident` hook, now also used by Home → HR, whose button reads "Report something".
- Tests: `apps/hr/tests/test_incidents.py` (alert text, owner-only setting, policy seed); `ReportSomethingButton.test.tsx`.

## [2.311.0] - 2026-11-17

User-facing theme: **Ad results dump: paste a whole ad results page, the AI builds the ad with its dates, budget, spend, goal, results and the categories to watch, and Dash shows whether those categories sold more while it ran (Dash Update #182).**

> **For Bill:** On the Owner page, the Social card has **Paste ad results** (the Numbers page's new Ads panel has it too). On Facebook, open the ad's View results, select all, copy, paste, tap **Read it**. One card fills: start, end, spent, daily budget, goal, reach, views, engagements, link clicks and the rest, the audience (place, ages, women/men), and **Watch**: the categories the post sells, with percents that must add to 100 (or tap **ALL** for the whole store). Fix anything, then **Save ad**. Paste the same ad again later and it updates, never doubles. If the post isn't in Social Studio, the card asks for its photos (and its text, if the paste had none). The **Ads** panel on Numbers lists every ad, cheapest extra unit first: units a day in its categories during the ad against the 28 days before, its category and the whole store beside it, and **$ per extra unit sold**. The Owner card shows the top ad. Two flags: another ad running in the same days, and a subcategory most sales don't carry yet (80% of Toys & games sales have no subcategory, so "Board games" rests on few items). Game Night on prod, Nov 13-16 (open days): Board games & puzzles 0.9 → 3.8 a day, Toys & games 36.5 → 39.8, whole store 180.9 → 186.8. Nothing about who made the ad, the ad account or payment is sent to the AI or kept.

### Added (Ad results dump, Dash Update #182)
- `MarketingSpend` (migration `marketing 0006_ad_results`): `end_day`, `daily_budget`, `goal`, `audience`, `results`, `category_weights`, `post_text`, `photos` (M2M `SocialPhoto`); a boost row is the ad. The AI purpose `AD_RESULTS` seeded on Spark Contributor.
- `apps/marketing/services/ads.py`: scrub (cuts created by / ad account / payment lines, masks card numbers, emails, phones), the AI read (one forced tool call), category weights (real taxonomy keys, sum 100 or ALL), match to a saved ad and a Studio post, save/update, the read per open day with context rows, overlap and no-subcategory flags, the top ad. `POST /api/marketing/ads/read/`, `GET/POST /api/marketing/ads/` (owner); `ads` on the Numbers page, `top_ad` on the Owner Social card.
- Frontend: `pages/studios/social/AdResultsDialog.tsx` + `adResultsModel.ts`; the Ads panel on `SocialNumbersPage.tsx`; Paste ad results and the top ad on the Owner page's Social card.
- Tests: `apps/marketing/tests/test_ads.py`; `AdResultsDialog.test.tsx`; `test_ai_settings.py` counts the new purpose; `test_social.py`'s week test now asks for next week from today (its fixed date had passed, so it failed on main too).

## [2.310.0] - 2026-11-17

User-facing theme: **Schedule requests have one timeline, the same for whoever asked and whoever answered: asked, approved or declined (by whom, when, the reply), and what changed on the schedule (Dash Update #181).**

> **For Bill:** Every day off or new-times request now reads as a short timeline: **Asked** (who, when, their note), **Approved / Declined / Withdrawn** (who, when, the reply) and **Schedule** (what approving did: "Tue Nov 17: 9-5 (no change)", "Wed Nov 18: 8-2 → 10-4", "Thu Nov 19 10-6 removed"). On the schedule, an answered request leaves a small dot on its day (green approved, red declined; it never moves anything), and opening that day shows the timeline above the shift. Staff open the same card from their TimeClock **Time off** rows, Home → HR → Requests and the schedule's **My requests**; in HR → Requests, **Answered** rows show what changed and a **Timeline** link. Requests answered before this release say "Schedule: Not recorded" (the old times were not kept). A "few hours off" request kind was left out (its own update).

### Added (Schedule request timelines, Dash Update #181)
- `ScheduleRequest.change` (migration `hr 0027_schedule_request_change`): `{before: [shift], after: [shift]}`, each `{date, start, end}`, written by `decide_request` (approve: the shifts removed, or the day's times before and after; decline: empty). Withdrawing now stamps `decided_by` / `decided_at` too. `request_payload` carries `change`.
- Frontend: `RequestTimeline`, `RequestTimelineDialog` and `useChangeLines` in `pages/people/ScheduleRequests.tsx`; the schedule's `AnsweredMark` dot (absolute, top-left) and the shift dialog's answered card (`SchedulePage.tsx`); the inbox's Answered change line and Timeline link (`HrInboxPage.tsx`); tap-to-open on TimeClock Time off rows (`PeriodCards.tsx`) and Home → HR → Requests (`HrTab.tsx`).
- Tests: `apps/hr/tests/test_schedule.py` (the change kept on approve, decline, withdraw; Bill's unchanged-times case); `SchedulePage.test.tsx` (dot and day timeline; staff dot; not recorded); `HrInboxPage.test.tsx` (Answered change line and timeline).

## [2.309.0] - 2026-11-16

User-facing theme: **Pricing standards: commodities hold one steady price, and deep stock steps down every two weeks when it is not selling fast enough, only when a manager approves (Dash Update #180).**

> **For Bill:** The two standards from the PO 428 truck are now in Dash. **Commodities** (batteries, diapers, wipes, laundry, cleaners, trash bags, motor oil, paper...) get one steady price: 65% of retail for a name brand, 55% for a store brand (Great Value, Equate, SuperTech, Parent's Choice; Target's up&up and the other stores' own brands count too). At check-in, under the price box, a product that is one shows "Commodity, name brand: $6.50 (65% of retail), holds steady" with **Use**; one that only looks like one asks **Name brand / Store brand / Not one**, and the pick is saved on the product and fills the price. **Retail → Pricing standards** (managers) has four tabs. **Deep stock**: every product with 24+ of the exact same item on the shelf, how fast it is selling, and whether it is due a step (every two weeks, if it is not on pace to sell out within 8 weeks of going out: 10% of retail off, never below 30% of retail, 45% for a commodity). Nothing changes until you tick and approve; then the new tags print through the print server. **Stepped**: every step, how many have sold since, with Reprint and Undo. **Sat 60 days**: commodities still on the shelf after 60 days, with "Not a commodity". **Price a truck**: pick an order and price its commodity lines in one go before check-in. All the numbers are in Settings → Inventory → Pricing standards. **ThriftBucks:** a commodity's tag holds steady and members' ThriftBucks still grow as it sits (the rulebook already holds them while a stack of 10+ is selling). A deep-stock step is a retag, and members keep the ThriftBucks they already had, so on a slow stack they get both; Mainline accepted that as "keep it flowing" (a switch to reset ThriftBucks on a step was not built; it needs the reward engine). No rule in the Thrift+ rulebook changed.

### Added (Pricing standards, Dash Update #180)
- `Product.price_standard` (migration `inventory 0134_product_price_standard`, with `db_default=''`): '' not decided, `name_brand`, `store_brand`, `no`. Only a person sets it.
- `apps/inventory/services/pricing_standards.py`: the owner settings (nine AppSetting keys `pricing_commodity_*` / `pricing_deep_*`, defaults in code, out-of-range values fall back); house rounding from PO 428 (retail under $1 to 25 cents, under $10 to 50 cents, else the dollar; a floor rounds up); `suggest()` from the PO 428 keyword rules (classes S1/S2 = name brand, the store brands), with exclusions for toys, seasonal goods and durable goods that carry a consumable's word (checked on four other local trucks: no Skibidi Toilet toys, battery-powered sprayers, Clorox brooms or litter boxes; 416 of the 479 PO 428 commodities match, most of the rest are items that sheet lumped in that are not commodities); `deep_stock()` (lot start = earliest floor day of the units on the shelf, the Thrift+ engine's day 1; rate since then; due when not on pace and 14 days past the start or last step; products whose tags vary more than 2x are "mixed" and never stepped); `step()` writes one `BulkPriceChange` per product (rule `standard: deep_stock`) and `ItemHistory` lines through `bulk_price`, so Bulk work's Undo works; `stepped()`, `sat_too_long()`, `truck()` / `apply_truck()` (writes `ProcessingRow.final_price`/`shelf_price`, the manifest line's `proposed_price`, a pricing note, and confirms undecided matched products).
- `apps/inventory/api_pricing_standards.py` under `/api/inventory/pricing-standards/`: `product/<id>/` and `product/<id>/mark/` (staff, the check-in line); `deep-stock/`, `deep-stock/step/`, `stepped/`, `sat/`, `trucks/`, `truck/<po>/`, `truck/<po>/apply/` (managers). The `inventory.inventories:manage` item (which already opens bulk price changes) now opens `inventory/pricing-standards/` too.
- Frontend: `components/inventory/CommodityLine.tsx` in the check-in dialog above Price coach (room held from the start); `pages/inventory/PricingStandardsPage.tsx` at `/inventory/pricing-standards` (Retail → Managers, `pricingStandards`); the reprints and undo reprints use the bulk print queue (the existing price tag through the print server; no new tag, no print server release); `api/pricingStandards.api.ts`; the nine settings in the Settings registry and layout.
- Tests: `apps/inventory/tests/test_pricing_standards.py` (suggestion, prices, settings, the check-in line and marks, due / on pace / waiting / at the floor / mixed, step and undo, the report, sat, the truck preview and apply, who may); `CommodityLine.test.ts`; `slotCNavLayout.test.ts` expects the new manager item.

## [2.308.0] - 2026-11-16

User-facing theme: **TimeClock is one clean screen: clock in, my schedule, pay, time off and past shifts, with the store schedule one tap away; and the name is "TimeClock" everywhere (Dash Update #179).**

> **For Bill:** TimeClock is rebuilt as one screen with five cards and no Mine | Everyone switch. **Now**: your clock (when you have a shift today, one big "Clock in · Office" button; other shifts are under Other shift), break and clock out, and this week's hours against your limit with the overtime warning. **My schedule**: your next shifts, today on top; **Store schedule** beside the title opens the whole week for everyone, with a TimeClock button to come back (managers also get Build). **Pay**: so far and expected for the pay period, hidden until you tap the eye (family off payroll see hours). **Time off**: one Request button and your requests with the answer. **Past shifts**: this pay period, newest first, each with **Fix**. On a desk the first three cards sit side by side with Past shifts underneath; on a phone it is one column in that order. The helper sentences are gone. The tab, page title, clock window and top bar all say **TimeClock** (Spanish keeps "Reloj de turno").

### Changed (TimeClock tab, Dash Update #179)
- `pages/home/timeclock/` rebuilt: `TimeClockTab.tsx` lays out five cards in a grid (`now | sched | side` then `past` from 1200 px; two columns from 900 px; one column on a phone). `MineView.tsx`, `ClockCard.tsx` and `WeekHoursCard.tsx` are gone; `Panel.tsx` is the one card and row style (44 px title row, 40 px rows, 48 px on a phone, today's row mint with a bar; fixed slots so nothing shifts).
- `NowCard.tsx`: `ShiftHeroCard` (new `bare` and `picker` props) inside the card. Clocked out, `clockInChoices()` offers the shifts of today's scheduled department (one contained "Clock in · {shift}" button when there is exactly one), every other shift under Other shift (`ShiftMenu`); with nothing scheduled today every shift is a tile. Every punch still asks again; the limit dialog and the clock-out routine guard are unchanged. This week: `worked / limit h`, the bar, and one line with a fixed height: "N h left", or the overtime warning from `weekWarning` (unchanged).
- `MySchedule.tsx`: my shifts from today on from `GET /hr/schedule/my-week/` (this week and next), five rows then "+N more", a Next week label where it starts. Store schedule sets `?view=everyone` (old staff Schedule links still land there): the read-only week grid with a back button; Build goes to `/people/schedule` for `hr.schedule:write` / `people:manage`.
- `PeriodCards.tsx`: Pay (So far, Expected {date}; the eye replaces Show pay / Hide pay with the same accessible names; `on_payroll` rules unchanged), Time off (Request, each request with its answer, Withdraw while waiting), Past shifts (`pastRows()` in `shifts.ts`: days worked plus past days scheduled or asked off, newest first; status pill and Fix in fixed slots; two-line rows on a phone instead of table cards).
- `ShiftPicker.tsx` exports `useClockGroups` and `DEPT_TONE` (used by the Now card).
- Rename: `t('timeClock')` and `t('myDay')` say **TimeClock** in English (the Home tab, the desk band title, the phone top bar title, the clock dialogs); comments, test names and the icon registry's use text follow. The bar's own override in `PhoneTabBar.tsx` (from #146) is now redundant but left alone. The onboarding checklist item "Time clock explained" is a saved setting and was not renamed.
- Tests: `TimeClockTab.test.tsx` rewritten (the five cards and no switch; pay behind the eye; off payroll; Fix and Request; Store schedule and back; Build for managers; the Clock in button for today's department; `pastRows`, `upcomingShifts`, `clockInChoices`, `weekWarning`); `FloorNav.test.tsx`, `phoneFirstRoutes.test.ts` expect "TimeClock".

## [2.307.0] - 2026-11-16

User-facing theme: **TimeClock tab: the week's schedule right beside the clock, a real dashboard look, and the name "TimeClock" everywhere (Dash Update #179).**

> **For Bill:** the TimeClock tab now has a **This week** panel next to the clock-in card. It shows your hours against your limit (with the overtime warning), how many hours and shifts are on the schedule, your next shift, and all seven days as rows: your shift each day, the department, hours worked, a day off you asked for, the store hours and how many people work that day. Today is highlighted. **Full schedule** (green button, top right of the panel) opens the whole week for everyone right there on the tab, and tapping any day row does the same. Managers also get **Build schedule**, which goes to the Schedule builder. Under Mine, the pay-period numbers are one row of five: worked so far, pay so far, expected, scheduled ahead and time off waiting (pay still hidden until Show pay; family off payroll still see hours only). The tables have the same look as Orders and Processing. The tab, the page title, the clock window and the top bar all say **TimeClock** now (Spanish keeps "Reloj de turno").

### Changed (TimeClock tab, Dash Update #179)
- New `pages/home/timeclock/ThisWeekPane.tsx` replaces `WeekHoursCard`: a header (the week, Full schedule, Build schedule for `hr.schedule:write` / `people:manage`, the same need as the `/people/schedule` route), hours worked against the limit with the bar and the fixed-height overtime warning (`weekWarning`, unchanged), On the schedule (my hours and shift count this week) and Next shift, then seven dense day rows built by `weekStrip()` from `GET /hr/schedule/week/` (the same `['scheduleWeek', monday]` query as the full schedule, so opening it is instant). Each row: day (TODAY in place of the weekday), my shift, its caption (department and "flexible", hours worked from my_period, or a day off asked), store hours, how many people are on the schedule. An approved day off replaces the shift. Rows have fixed heights and seven skeleton rows hold the room while loading (no layout shift).
- Full schedule and the day rows switch to Everyone (`?view=everyone`) and scroll the switch into view. The Mine | Everyone switch is kept (decision 4 in `.ai/extended/home-and-hr-structure.md`).
- `WeekHoursCard.tsx` is now `weekHours.ts` (only `weekWarning` and `nextShiftText`).
- Mine: the pay-period tiles are the rich kit's `KpiStrip` (5 across on a desk, 2 on a phone) with a new Time off tile (requests waiting); Scheduled ahead shows its shift count. `on_payroll` rules unchanged. The Shifts and Time off tables take the rich kit's micro headers, striped rows and the today bar (not its fixed layout, so cells still wrap and still turn into cards on a phone).
- Rename: `t('timeClock')` and `t('myDay')` say **TimeClock** in English (the Home tab, the desk band title, the phone top bar title, the clock dialogs); comments, test names and the icon registry's use text follow. The bar's own override in `PhoneTabBar.tsx` (from #146) is now redundant but left alone (the bar belongs to #146). The onboarding checklist item "Time clock explained" is a saved setting and was not renamed.
- Tests: `TimeClockTab.test.tsx` (`weekStrip`: shifts, worked hours, day off asked and approved, store closed, flexible, crew counts; `clockShort`; `myWeekTotals`; Full schedule and a day row open Everyone; Build schedule only for managers); `FloorNav.test.tsx`, `phoneFirstRoutes.test.ts` expect "TimeClock".

## [2.306.1] - 2026-11-16

User-facing theme: **Changelog dates put back (docs only).**

> **For Bill:** nothing in Dash changed. The last release accidentally rewrote the 11-12 release dates in the changelog and the machine log; they are back as they were.

### Fixed (docs)
- CHANGELOG.md and docs/machines.md: v2.306.0 rewrote every 2026-11-12 date to 2026-11-16 by mistake; the dates are restored, and v2.306.0 carries 2026-11-16.

## [2.306.0] - 2026-11-16

User-facing theme: **Home on a phone: one clean bottom bar with the seven Home tabs, each full size and labelled in full, that slides sideways; the old green desktop band is gone from Calendar, Messages and Profile, and the top bar shows every page name in full (Dash Update #146).**

> **For Bill:** on a phone, Home has one bar at the bottom: Store, TimeClock, HR, Routines, Calendar, Messages, Profile. Each button is full size (60 px tall) and as wide as its whole name, so nothing wraps or runs into the next one. About four and a half show at once; swipe the bar left or right and it glides and settles on a button. A soft fade at an edge means more buttons wait that way. The tab you are on is underlined in green and always slid into view, also after turning the phone. Calendar, Messages and Profile no longer draw the green desktop band under the top bar (the top bar already names the page), and Messages drops its second "Messages" title. The top bar no longer cuts the page name ("Calen…" is now "Calendar"): on a phone the clock button says just **Out**, **Break** or the time you clocked in ("10:45"). A tablet shares the width evenly; the desk is unchanged.

### Changed (Home phone tab bar, Dash Update #146)
- `PhoneTabBar` is a horizontal scroller (was MUI BottomNavigation squeezing seven actions into the width): each tab is a 60 px tall button, at least 76 px wide and grown to fit its full label (`white-space: nowrap`, same weight open or closed), `scroll-snap-type: x proximity` with native momentum and `overscroll-behavior-x: contain`, no scrollbar, safe-area padding at the bottom. The open tab is centred when it is hidden or under an edge (smooth on a tap, instant on first paint and when the row resizes, via ResizeObserver), left alone when it shows. The open-tab line and the edge fades have fixed slots and only change colour or opacity, so nothing shifts. `aria-current="page"` on the open tab.
- `FloorPage` drops its desk band inside MainLayout's phone shell (new `PhoneShellContext`, `components/layout/phoneShell.ts`) and uses a 16 px gutter there. Found on a 375 px phone: Calendar, Messages and Profile still drew the band (title only); Store, Time clock, HR and Routines already left it out. The desk band and FloorNav are unchanged at md and up.
- The bar's Time clock tab reads **TimeClock** (Bill 2026-11-12, one word; only the bar label here, #179 renames the rest).
- Phone top bar: the page name keeps its full width (`flexShrink: 0`) and the empty middle gives way (its side padding is 4 px in the phone shell). The clock pill's phone text is one short word or the time: Out / Fuera, Break / Pausa, `h:mm` without AM/PM, `!` for a forgotten punch (new keys `clockedOutShort`, `onBreakShort`), with tighter padding below sm. The full sentence stays from sm up and in its accessible name. Checked at 360 px with every page name and every pill state: nothing cut, no sideways scroll.
- Messages: `MessagesPage` takes `hideTitle`; the Home tab passes it in the phone shell, so only New message stays in that row.
- Tests: `ClockPill.test.tsx` (short phone text), `MessagesPage.test.tsx` (no title with `hideTitle`, New message stays), `PhoneTabBar.test.tsx` (open tab marked, 48 px floor, sideways scroll with unwrapped labels, the open tab scrolled into view, left alone when it shows), `FloorPage.test.tsx` (band on a desk, none in the phone shell).

## [2.305.0] - 2026-11-13

User-facing theme: **Home and HR, steps 2 to 5 of the plan: Time clock replaces Today, HR and Profile are rebuilt for staff, and the HR workspace is for managers and the owner, with one Requests inbox and the Schedule builder (Dash Updates #137, #138, #139, #140).**

> **For Bill:** on Home, **Time clock** is the clock card with this week's hours, then **Mine** (this pay period: pay so far and expected, your shifts, fix a shift, time off) or **Everyone** (the week, read only). **Routines** has the to-do list and runs a routine right there. **HR** is each person's own HR: files to sign and signed, Training and SOPs (coming soon), their requests with where each stands, and the onboarding banner while they are new. **Profile** is new: photo (tap to take one), contact details, work details and the next review. In the sidebar, the **HR** workspace is now for managers and you only. It opens on **Requests**: days off, new times, shift fixes, incident reports and questions in one list, each answered right on its row. **Schedule** is the only place the week is changed, and **Incidents** lists the reports to follow up. On a phone, the bottom bar has the Home tabs, so the green band no longer covers its title with a second row of tabs.

### Changed (Home > HR for staff, Dash Update #138; decisions 5 and 8 of .ai/extended/home-and-hr-structure.md)
- The HR tab on Dash Home is now the staff member's own HR page (was five tiles linking out): **Files** (documents waiting for their signature first, then everything they signed, newest first, each opening its PDF: e-sign documents, the signed offer letter, every handbook version, signed check-ins; a new handbook version shows as "Read and sign"), **Training** and **SOPs** (coming soon), and **Requests** (Time off, Fix a shift, Report an incident, then each request with its status and the answer once there is one; an incident opens its report). Everyone sees only their own, managers included. English and Spanish.
- The flows are the existing ones: the schedule's day off / new times dialog, Hours & pay's time change (after a "Which shift?" list of their last 14 shifts) and HR > Incidents' report form. HR questions are no longer started here (Bill: issues go to him); questions already asked still show with their answer.
- A banner on top while their onboarding is in progress (how far along, the handbook to sign), or a check-in coming up this week or signed in the last two weeks: the same rules as Today's banner, which can go once Time clock is rebuilt.
- Built from the page kit on the Eco-Thrift theme (`pages/home/HrTab.tsx`). On a desk the Home band names the tab; on a phone the top bar does and the band is left out (its tab bar repeated the bottom bar). The body waits for every list before it draws, so nothing pushes the page down later.
- API: `GET /api/hiring/me/files/` (their signed offer, handbook signatures and check-ins with PDF paths, plus the current handbook and whether they signed it) and `GET /api/hiring/me/offers/<id>/pdf/` (their own signed offer only). No migration.
- Tests: `apps/hiring/tests/test_my_files.py` (every kind, newest first, a new handbook version to sign, every PDF opens for its owner and for nobody else), `pages/home/HrTab.test.tsx` (Files order across time zones, to-sign first).

User-facing theme: **Home > Time clock replaces Today: the clock card with this week's hours and the overtime warning, then Mine (this pay period's shifts, pay so far and expected, fix a shift, time off) or Everyone (the week's schedule, read only) (Dash Update #137).**

> **For Bill:** Home > Time clock. On top: clock in, break and clock out, and beside it this week's hours against the 40 (or their overtime allowance), with one warning line: hours left, "clock out by 4:30" in the last hour, "clock out now" at the limit, and a heads-up when the schedule would push the week past it. It also shows the next shift. Below, a switch. **Mine:** the pay period with hours worked, pay so far and pay expected if they work the rest of their schedule (pay hidden until Show pay; family off payroll see hours only). Then every shift with a Fix button that sends you a time change request, and time off (unpaid) with each request's answer. **Everyone:** this week's schedule, the same grid you build on, read only. Staff no longer have a separate Schedule page; old links open Everyone. Building the week stays a manager tool in the HR workspace. The routine list and running a routine moved to the Routines tab.

### Changed (Home > Time clock, Dash Update #137; .ai/extended/home-and-hr-structure.md decisions 3, 4, 8 and 12)
- The `myday` tab renders `pages/home/timeclock/TimeClockTab.tsx` (was TodayPage). Clock card (`ClockCard`: ShiftHeroCard, PunchActions and the punch, limit and owed-routine dialogs from Today) beside `WeekHoursCard` (hours against `hours_limit`, a bar, one warning line in a fixed slot, the next scheduled shift). Then a Mine | Everyone switch kept in the URL (`?view=everyone`). Built from the page kit (PageToolbar, Section, StatTile, StatusPill, EmptyState) inside StackOnPhone, so its tables are cards on a phone. The band (desk) and the top bar (phone) name it; the body has no title.
- Mine (`MineView`): pay period tiles (worked so far; pay so far and expected, or hours ahead and expected hours when off payroll; pay behind Show pay), the shifts table (scheduled, worked, hours, status: on the clock, fix asked, needs a fix, fixed, fix declined, scheduled, not worked, day off; Fix opens the existing TimeChangeDialog), and Time off (the existing AskDialog; withdraw while waiting).
- Everyone: `SchedulePage` gets an `embedded` prop: read only for everyone (managers too), no page title, no Requests button, no ask-on-tap, sticky day header at the top of the tab.
- Staff Schedule page retired (Bill: no two pages "the same but different"). The `schedule` sidebar item is Manager/Admin with `hr.schedule:write` and moves from My HR (now Requests and Profile) to HR Admin, so managers keep it. The HR app's tabs are left to #140 (the Schedule builder). `/people/schedule` sends staff to Time clock > Everyone. The Calendar tab's schedule tile opens Everyone.
- Routines tab (`pages/home/RoutinesTab.tsx`): the to-do list plus the routine runner (beside it on a desk, full screen on a phone). Every routine link (`todayHref`, `/routines/run/N`, `/today?run=N`, old `?tab=myday&run=N`) opens it there. Its runner's Done, the B-Stock return and the bell's Routines row go to Routines. `/today`, `/pay` and the bell's hours card go to Time clock.
- Removed: `TodayPage`, `TodayDesk`, `TodayPhone`, `TodayHeader` and their tests (their parts live in Time clock and Routines).

### Added (server)
- `GET /api/hr/time-entries/my_period/` (`apps/hr/services/my_period.py`): the signed-in person's current pay period. Every day with what was scheduled and worked; each shift's latest fix request; days off; hours and pay so far (as `my_pay`); hours still ahead on the schedule (later days in full, today from now, nothing once clocked out today); expected pay with overtime split per Mon-Sun week; each week's worked, ahead and cleared hours; their schedule requests. Off payroll (#121): every pay figure is null.
- `my_pay` respects `on_payroll`: off payroll gets `total_pay` 0 and `on_payroll: false`.
- Tests: `apps/hr/tests/test_my_period.py` (so far, ahead and expected with overtime; today after clocking out; off payroll; own data only, fix requests and days off; `my_pay` off payroll). Front end: `TimeClockTab.test.tsx` (warning lines, shift rows, next shift, pay hidden, off payroll, Fix and time off, Everyone read only, one heading on a desk), `RoutinesTab.test.tsx`, and the routing tests moved from Time clock to Routines.

User-facing theme: **Home > Profile rebuilt: my photo, my contact details, my work details and my next review, on one clean page (Dash Update #139).**

> **For Bill:** Home > Profile is new, phone first. At the top: your photo (tap it to take or pick one, or remove it), your name, job and department, EMP number, role and time here. Then **Contact** (phone and emergency contact are the person's to change with Edit, as before; name and email stay yours to change), **Work** (department, job, level, employment, pay rate, overtime allowance and start date, read only for staff; someone not on payroll sees "Not on payroll"), **Next review** (the next 30/60/90-day check-in, or the review date you set, whichever is first, with how far off it is) and **Sign-in** (password, register PIN, sign out on all devices). Hours, pay totals, shifts, messages and requests are not on it: those are the Time clock, Messages and HR tabs. In the staff window the photo is the same circle (you can set it there too, tap it), and **Employment** has a new **Next review** date that shows on their Profile. Your own photo also shows in the top bar. The /me page (Thrift+ Staff, HR > Me) is unchanged.

### Added (Home > Profile, Dash Update #139)
- `frontend/src/pages/home/ProfileTab.tsx`: the Profile tab, built from the page kit (Section, FieldRow, StatusPill) inside the Home band, which names the tab (the body has no title). Phone: one column (who I am, Contact, Work, Next review, Sign-in); desk: Contact and Sign-in beside Work and Next review. Fixed slots: the photo circle keeps its size while it uploads, empty values show a dash, a missing emergency contact is a pill in its row.
- `components/staff/StaffPhoto.tsx`: one photo circle for Profile and the staff window: tap for New photo (a phone offers the camera or the library) / Remove photo. `PersonAvatar` draws bigger initials on big circles.
- `User.photo` (`staff/photos/`, one 480 px square JPEG cut from the middle of the picture, turned the way the phone held it; `services/staff_photo.py`), `EmployeeProfile.next_review_date`, `AccountEvent` kind `photo_changed` (who set or removed it). Migration `accounts/0023_staff_photo_next_review`.
- API: `POST` / `DELETE /api/auth/me/photo/` (any staff login, their own); `POST` / `DELETE /api/accounts/users/<id>/photo/` (the staff window: owner or Full, as the window). `GET /api/auth/me/page/` adds `details.photo_url`, the work details (`employment_type`, `level`, `pay_rate`, `on_payroll`, `overtime_allowance_hours`) and `next_review` (`kind` check-in or review, `date`, `label`, `with`, `days`): a scheduled check-in or `next_review_date`, whichever is first. `UserSerializer.photo_url`; `next_review_date` on the employee profile.
- The Me page's dialogs (contact, register PIN, sign out everywhere) moved to `pages/me/MeDialogs.tsx` so both pages share them and one query.
- Tests: `apps/accounts/tests/test_profile_tab.py` (11: work details and next review in the payload, a sooner check-in first, done check-ins ignored, work details stay read only, photo square 480 px from JPEG and PNG, not a photo refused, remove, staff window photo and review date seen on the Profile, staff refused); `ProfileTab.test.tsx` (8), `StaffWindow.test.tsx` (+2).

User-facing theme: **The HR workspace is for managers and the owner: one Requests inbox, the Schedule builder and Incidents on top (Dash Update #140, step 5 of the Home and HR plan).**

> **For Bill:** the HR workspace in the sidebar now opens on **Requests**: everything waiting on you in one list, the longest waiting first. Days off and new times, shift fixes (yours alone, as before), open incident reports and questions to HR. Type a reply and press Approve or Decline right on the row; a question gets Send, an incident gets Add note or Close, and Open the report shows the whole report. A name opens the staff window. **Answered** shows the last 30 days with who answered. The Requests link carries a red count. **Schedule** under it is the builder: the only place the week is changed. Everywhere else the week shows (HR > Schedule, Home), it is read-only, for managers too. **Incidents** lists the reports to follow up. Staff no longer see the HR workspace: their requests, the week and their profile are on Home. The HR page from Home (Requests, Me, Schedule, Incidents) no longer repeats the managers' pages; an old link to one of them opens the page in the workspace.

### Changed (HR workspace, Dash Update #140; `.ai/extended/home-and-hr-structure.md` decisions 4, 6 and 9)
- HR sidebar workspace: managers and the owner only (group `roles` Manager/Admin; each page keeps its own dial, so someone granted one HR page still finds it there). Order: Requests, Schedule, Incidents, Staff, Applicants, Interviews, Onboarding, Check-ins, Time & payroll (owner), Payroll deductions; under Setup: Permissions, Departments, Shifts, Jobs & careers page, Emails, HR documents (owner). The "My HR" items (Requests, Schedule, Profile) left the sidebar; HR > Requests is a Home page in the page registry.
- New **Requests** inbox, `/people/requests` (`pages/hr/inbox/HrInboxPage.tsx`, `useHrInbox.ts`), on the page kit (PageShell; the top bar names it; its table turns into cards on a phone). It reads the existing APIs, so no server change: schedule requests (answered by the schedule's managers), time-entry change requests (the owner, `hr.mod_requests:triage`), open incidents (the incidents API's `can_manage`), HR questions (`hr.questions:answer`). A person's own requests never show in their inbox. Waiting / Answered (last 30 days). The sidebar badge (`hooks/useNavBadgeCounts.ts`, item `hrInbox`) counts the waiting rows from the same queries; staff answer nothing, so nothing is fetched for them.
- **Schedule builder**: `SchedulePage` takes `build`; only `/people/schedule` passes it (kit page, no title in the body). Without it (HR > Schedule, any embed) the week is read-only, managers included. The `/hr/schedule` alias left the sidebar item. The week grid's tables are marked `eco-no-stack` (a desk view; the phone has its own day view).
- **Incidents** page, `/people/incidents` (`pages/hr/HrIncidentsPage.tsx`): the incidents list on the kit (`HrIncidents kit` drops the staff intro and the list heading). Staff still file and follow theirs at HR > Incidents.
- The split: the HR page (`/hr`, `pages/hr/HrPage.tsx`) keeps Requests, Me and Incidents for everyone; its People, Hiring, Onboarding and Time & payroll tabs (the same pages as the workspace) are gone, and their old addresses (`/hr/hiring/jobs` and so on, `MOVED`) open the page in the workspace.
- Texts stays out of HR: Bill made it owner only, on the Owner page (v2.302.0).
- Bundled with #137, #138 and #139 (one release): the HR page's Schedule tab went too (staff read the week on Time clock > Everyone, managers build it in HR > Schedule; `/hr/schedule` goes to `/people/schedule`, which sends staff to Everyone). `pages/people/MyOnboardingBanner.tsx` is removed (the onboarding banner is on Home > HR now). The Home band's row of tabs is hidden below 900 px (`FloorPageBand`): the phone tab bar at the bottom has the same tabs, and the row covered the tab's title.
- One inbox: HR > Requests for staff (`pages/hr/HrRequests.tsx`, `/hr`) no longer has the managers' "Waiting on you" block; whoever answers a kind gets a line there that opens the inbox. The **Sign-in** bar (#121, who is locked out) moved from that page to the top of the inbox (People at Manage).
- Tests: `pages/hr/inbox/HrInboxPage.test.tsx` (who sees which kind, own requests left out, approve / answer / note / close in place, the owner's shift fixes, Answered, the Sign-in bar), `HrRequests.test.tsx` (a manager gets the link, not the rows), `HrPage.test.tsx` (four tabs for everyone, moved addresses), `SchedulePage.test.tsx` (read-only outside the builder, no body title in it), `slotCNavLayout.test.ts` (the workspace for managers and the owner; a hiring grant keeps Applicants).

## [2.304.0] - 2026-11-13

User-facing theme: **Local dev only: an "As Bill" button on the sign-in page signs you in with one click (Dash Update #144). Production never has it.**

> **For Bill:** on your PC's dev server (http://localhost:5173, or any worktree port 5173 to 5199), the sign-in page has an "As Bill (local dev)" button under "Forgot password?". One click signs you in as you and lands on the Dashboard, like a normal sign-in. dash.ecothrift.us never shows it and its server answers "not found", and a phone or another PC opening your dev server does not get it either.

### Added (Dash Update #144)
- **`POST /api/auth/dev-login/`** (`apps/accounts/views.py` `dev_login_view`): hands out the same access token, user data and refresh cookie as `login_view` (both now share `_signed_in_response`) for user 1, or the active superuser `DEV_LOGIN_USER` names (id, username or email).
  - Live only when `DEBUG` and `DEV_LOGIN_ENABLED` are on and the request comes from this PC: Host `localhost` or `127.0.0.1` (any port), a loopback client address, and any `X-Forwarded-For`, `X-Forwarded-Host`, `Origin` or `Referer` also local.
  - Everything else, and every method but POST, gets Django's own 404, as if the route did not exist.
  - `DEV_LOGIN_ENABLED` (`ecothrift/settings.py`) is `DEBUG and not running tests`; `settings_production.py` forces it `False`.
- **Sign-in page** (`pages/LoginPage.tsx`): the "As Bill (local dev)" button shows only when `import.meta.env.DEV` and the page is opened as `localhost` or `127.0.0.1`. It is last in the card and there from the first paint, so nothing moves. `AuthContext` gains `devLogin`.
- **Vite dev proxy** (`frontend/vite.config.ts`): `/api` adds `X-Forwarded-For` / `-Host` (`xfwd`), so the backend sees the browser's real address behind `changeOrigin`; a phone on the LAN or Tailscale reaching the dev server is refused.
- Tests: `apps/accounts/tests/test_dev_login.py` (signs in locally on any port; 404 with DEBUG off, when not enabled, under tests by default, for a non-local host, from another address, through the proxy from a phone, and for other methods; production settings force it off); `LoginPage.test.tsx` (button absent when not DEV or not localhost; one click signs in and lands on `/`).

## [2.303.0] - 2026-11-13

User-facing theme: **Design Lab round 3: three rich page types (Data table, Command center, Station) built from Orders, Processing and the bench; every page type opens as a live demo page; object windows open as real modals; new Elements and Registry tabs (Dash Update #134).**

> **For Bill:** Admin > Design Lab now has six tabs: Theme, Icons, Templates, Windows, Elements, Registry. The empty band above the tabs is gone.
> - **Templates:** "Open live demo" opens each page type in a new tab inside the real Dash shell on made-up data, exactly as it would look live. "Phone" shows the same live page at phone width.
> - **Three new page types, copied from your best pages:** Data table (Orders: KPI strip, views, rich two-line money columns), Command center (Processing: order strip, stat band, scanner first, dense queue, work card in place), Station (the bench: dark deck, panes, big finish keys).
> - **Windows** open as real pop-up windows; clicking a related row inside opens it in the same window, with Back.
> - **Elements** shows every building block with a live preview.
> - **Registry** (was Pages) tracks pages, templates, windows and elements, each with your tick boxes.

### Added (Design Lab round 3, Dash Update #134)
- **Rich kit** (`components/page/RichKit.tsx`), the parts the worked pages already share, written once with no colours of their own:
  - MicroLabel, KpiStrip/Kpi, StatBand/StatGroup/StatBlock, FactStrip/Fact;
  - ScanBar (focused, Enter acts, Esc clears, fixed status slot);
  - ChipRail, BulkBar, Pane/PaneHeader/PaneBody;
  - TwoLine and `bandTone`;
  - `denseTableSx` and `dataGridSx`.
  
  The theme gains a `deck` palette entry (a station's dark band, deep green: `deck`, `deckRaised`, `deckInk`, `deckLabel`, `deckAccent`).
- **Three page types** in `navigation/pageRegistry.ts`: `data-table`, `command-center`, `station`.
  - Orders, Auctions, Transactions and Search are now Data table; Processing, Preprocessing and both Command Centers are Command center; the Bench, Register, Test register, Thrift+ Staff, Quick reprice and Run count are Station.
  - "Tool" is now "Editor" (Label Studio, the store map, floorplans, the studios, PR Fix-it).
  - Each type names a real page for its demo (`demoTitle`).
- **Live demos**: `/admin/design-lab/demo/<type>` (`pages/designlab/DemoPage.tsx`), inside the shell with the Eco-Thrift theme. The top bar names a real page of that type (`pageTitleFor`). New demos in `pages/designlab/demos/`: DataTableDemo, CommandCenterDemo, StationDemo.
- **Object windows open as real modals** (`pages/designlab/WindowDialog.tsx`; full screen on a phone; a related row swaps in place with Back). The Universal Surface is renamed **Object window**: `components/objectWindow/ObjectWindow.tsx`, `windowDemos.ts`, `windowCheckId`. Saved ticks keep their `surface-<object>` ids.
- **Tabs**: Templates (`TemplatesTab.tsx`, with a 390 px phone frame of the live page), Windows, Elements (`ElementsTab.tsx`, `elementCatalog.tsx`), Registry (`RegistryTab.tsx`). Old `?view=pages` and `?view=surfaces` links still land on the right tab.

### Changed
- The Design Lab's tab bar sticks right under the top bar. It stuck 24 px low: the page area's padding.
- `StackOnPhone`: when a table's first column is left out on a phone (a tick box), the next cell heads the card.
- Removed the side-by-side frames (`DeviceView.tsx`); the live demos replace them.
- Tests: `pages/designlab/designLab.test.ts` (a demo for every page type, element ids), StackOnPhone (hidden first column), pageRegistry (demo titles).

## [2.302.0] - 2026-11-13

User-facing theme: **Texts are owner only, on your Owner page; Photo drops moved to Processing; the avatar menu is final.**

> **For Bill:** as you asked, only you can read texts now: the Texts inbox is a tab on your Owner page, and managers can no longer open it or see its unread count (they can still text a staff member a set-password link). Photo drops left the avatar menu: it is in the Processing sidebar, and the photo drawer has a "See all" link that opens in a new tab. The avatar menu is now Dash Updates, Ask for an update, Language, Change password and Sign out, plus your Owner page and View as.

### Changed (avatar menu final; Texts owner only)
- Texts (#132) is owner only (Bill 2026-11-13: "texts cost money and need to be secure; for now I, owner, only see them, and it's just an inbox"). The inbox, a conversation and replies need the owner (`IsOwner`); managers get 403. `texting/status/` shows the unread count to the owner only (0 for managers). Managers can still text a set-password link (`set-password-link/`, unchanged).
- Texts is a tab of the Owner page (`/owner/texts`); `/texts` redirects there. It left the avatar menu.
- Photo drops left the avatar menu: it is in the Processing sidebar (after My numbers) and the photo drawer has a "See all" link (opens in a new tab so the form stays). Catalog item `photoDrops`; page registry list-detail.
- The avatar menu is now: Dash Updates, Ask for an update, Owner page and View as (owner), Language, Change password, Sign out.
- Tests: owner-only inbox and unread count (server); Owner page tabs, Processing sidebar (front end).

## [2.301.0] - 2026-11-13

User-facing theme: **The new vector Eco-Thrift logo across Dash and ecothrift.us, at the same size and in the same place as the old one (Dash Update #143).**

> **For Bill:** the sidebar, the sign-in pages, the phone top bar, the consignee bar, the Design Lab, the website header and footer, the "under construction" page and both favicons now use the vector logo from `design/brand/logo/`. It is sharp on phones and big screens. Nothing moved: every header, footer and sign-in card is the same height as before. The favicons are a little lighter green, because they now use the designer's true colours. The Social Studio photo mark uses a PNG made from the same master. Receipts, labels and price tags are unchanged.

### Changed (logo swap, Dash Update #143)
- Dash shows the masters' SVGs (`frontend/src/assets/eco-thrift-logo-color.svg`, `-white.svg`, `eco-thrift-mark-color.svg`): MainLayout (the sidebar logo is set by width, 198 px or 174 px, which is what the old PNG's art measured; the block keeps its fixed 64 / 56 px height; the phone top-bar mark is 32 px), ConsigneeLayout, LoginPage and AuthCard (each keeps the old PNG's box with `object-fit: contain`, so the menu and the form do not move), Design Lab ThemeTab and DeviceView.
- ecothrift.us: the header and footer (`frontend-public/src/assets/eco-thrift-logo-color.svg`, `-white.svg`) and the holding page (`/static/site/eco-thrift-logo-color.svg`) are the same 244 x 60 and 220 x 54 boxes as before.
- PNGs made from the master where SVG can't go: the Dash favicon (`eco-thrift-mark-color-32.png`), the site `favicon.png` (32 px) and `apple-touch-icon.png` (180 px on white), the Social Studio photo mark (`eco-thrift-logo-white-600w.png`, drawn into an exported canvas). The old public addresses `logo-full-halfsize.png` and `logo-full-240x80.png` are remade at their old sizes, so outside links show the new logo.
- Removed the 18 old logo PNGs from `frontend/src/assets` and `frontend-public/src/assets` (none is used any more). `design/brand/logo/README.md` lists every copy in the apps and what it is made from.
- Left alone: the print server's receipt and label logo, `frontend/src/printing/tagCanvas.ts` (`label-logo-bw.png`), and the Thrift+ app icons.
- Checked in headless Edge at 1280 x 800 and 390 x 844, before and after: the top bar, sidebar logo block, sign-in card, website header and footer, and holding header measure the same.

## [2.300.2] - 2026-11-13

User-facing theme: **The store-sign sources and the sign brand board are saved with the app in `design/signage/`, files only (Dash Update #142; signs work #111 to #134).**

> **For Bill:** the brand board every new store sign is built from (logo, colours, materials, type, pictograms, the Spanish footer, Warning A on a real door) is now kept with the app at `design/signage/brand-board.png`, together with the sign list, the sign samples so far (hours, Thrift+, register returns, AS IS, 18+, Employees only, the Warning looks) and the required-notices and trespass research. The board's logo section now names the new vector logo files. Nothing in Dash or on the website changes.

### Added (sign sources, Dash Update #142)
- `design/signage/` from the Retail Signage lane (8 commits, 58 files, no app code): `signs.md` (the full sign list), `copy/*.json` (sign words, Spanish under `es`), `templates/*.html.j2` (hours, Thrift+ Family and Sky, notice, Warning looks A to F, the brand board, the pictogram set), `art/` (logo PNGs, kraft, wood and denim plates, the Thrift+ sky, two wall photos, Warning photo plates, each photo with a JSON sidecar) and `research/` (Nebraska / Omaha required notices, trespass).
- `design/signage/tools/`: `build.py` (copy + template to vector PDF through headless Edge, a 600 dpi flat PDF for the Canon PRO-100, a PNG preview and checks), `mockup.py` (a sign on a wall photo at true scale) and `brand_board.py` (Warning A, its door mock-up, then the board). They run from `workspace/signage/.venv` (jinja2, pymupdf, pillow, numpy, opencv-python-headless, qrcode).
- `design/signage/brand-board.md` and `brand-board.png` (150 dpi, rebuilt on this branch): sign brand board v1. Section 1 points the logo at the vector masters in `design/brand/logo/` (`svg/` for builds, `pdf/` for print; v2.300.1) instead of `art/logos/*.png`. The templates still use `art/logos/eco-full-*.png` (21 places).

## [2.300.1] - 2026-11-13

User-facing theme: **The Eco-Thrift logo as vector master files: 23 versions in SVG, PDF, EPS and PNG, made from the designer's original and Bill's 2025 update (Dash Update #134).**

> **For Bill:** `design/brand/logo/` (and your OneDrive Brand folder, "Vector Logo 2026-11-13"). The main logo, the logo with the store line, the leaf mark, the words alone and the 2021 stacked logo, each in colour, colour on dark, black, white and forest green. The README says which file to use where. Nothing in Dash or on the website uses them yet.

### Added (brand, Dash Update #134)
- `design/brand/logo/`: the leaf mark and the 2021 wordmark translated exactly from the designer's Illustrator file (every shape and both gradients). Bill's 2025 lockup is rebuilt from his GIMP file in the real fonts: Varela Round with GIMP's synthetic bold (each edge widened by 1/48 em), Crimson Pro Bold and Montserrat Bold. Each piece is placed by its ink in that file, within 2.5 px (0.1 mm) at 600 dpi. All filled paths: no fonts, strokes or pictures inside. EPS files are level 3, so the gradients stay vector.
- `design/brand/logo/tools/make.py` rebuilds `svg/`, `pdf/`, `eps/` and `png/` in about 30 seconds (Edge from `docs/machines.md`, PyMuPDF from the sign tool venv); `source/` keeps the designer's AI file.

## [2.300.0] - 2026-11-13

User-facing theme: **Design Lab phase 2: the top bar names kit pages, kit tables turn into cards on a phone, the theme fonts load everywhere (Dash Update #134).**

> **For Bill:** pages built with the new page kit now get their title in the top bar (and never twice), and their tables turn into cards on a phone. Older pages look the same until they move to the kit, one page type at a time. The theme fonts now load for the whole app.

### Changed (Design Lab phase 2: the shared shell pieces, Dash Update #134)
- The top bar names the page on every page built with the kit: `PageShell` tells the shell it is there (`components/page/kitSignal.ts`) and MainLayout shows the page's sidebar name (`pageTitleFor` in `navigation/pageRegistry.ts`) as the page heading. Pages not on the kit keep their own titles and show nothing new, so no page has two titles. A kit page must not repeat its title in the body.
- `PageShell` wraps its page in `StackOnPhone`, so every table on a kit page turns into cards on a phone. Older pages are untouched; turning it on for every page is one switch once they are checked.
- The theme's fonts (Manrope, Nunito) load in `index.html` with the others (they loaded from the Design Lab only).
- Tests: MainLayout names a kit page and leaves an older page alone; `pageTitleFor`.

## [2.299.0] - 2026-11-13

User-facing theme: **Design Lab: Universal Surfaces, the one window every object opens in (Dash Update #134).**

> **For Bill:** Admin > Design Lab > Surfaces. The standard object window as ten elements (Bar, Identity, Numbers, Attention, Actions, Facts, Related, Photos, Notes, Timeline), a map of 19 objects and what each links to, with your Standard / Design / Done ticks, and each object on made-up data at desktop and phone size side by side. Clicking a related row opens that object. No real window changed yet: they move onto it one object at a time.

### Added (Universal Surfaces, OOUX, Dash Update #134)
- `components/surface/UniversalSurface.tsx` writes down the shape the object windows already share (components/objects, StaffWindow) as ten elements in order: Bar, Identity, Numbers, Attention (at most one), Actions (one main button, the rest under More), Facts, Related (opens in the same window, Back returns), Photos (the three-way photo picker), Notes, Timeline. Full screen on a phone with the main button kept at the bottom; no colours of its own.
- `navigation/objectCatalog.ts`: 19 objects (Product, Item, Check-in, Category, Location, Auction, Order, Vendor, Restoration order, Purchase order, Supply, Sale, Register, Drawer, Customer, Staff member, Meeting, Incident, Delivery), their kinds, what each links to, and the window each uses today. "Location" is the thing an item is in (gondola shelf, showcase, rack, floor space, back-room bin). Calendar stays a page type: each thing on it opens its own surface.
- Design Lab > Surfaces: the ten elements and their rules, the object map with ticks (saved with the page ticks as `surface-<object>`), each object desktop and phone side by side. The Pages and Surfaces tabs share one tick component (`designChecks.tsx`).
- Tests: `navigation/objectCatalog.test.ts` (links only to known objects, a demo per object, tick ids the server accepts).

## [2.298.0] - 2026-11-13

User-facing theme: **Dash Home: seven tabs, everyone lands on Store, and a short avatar menu (step 1 of the Home and HR plan).**

> **For Bill:** the Home page now has the tabs you laid out: Store, Time clock (the old Today, for now), HR, Routines, Calendar, Messages and Profile, on the desk and on the phone. Everyone opens on Store; clocking in is still the time button in the header. HR shows Files, Requests and Report an incident, with Training and SOPs marked coming soon. Routines shows today's to-do list. Calendar says it is being designed and links to this week's schedule. Messages and Profile show today's pages until they are rebuilt. The avatar menu lost every Home link; it keeps Dash Updates, Language and Sign out, your Owner page and View as, plus Texts (managers) and Photo drops until they get another home. The rest of the plan (Time clock, HR tab, Profile, the managers' HR workspace, Calendar) is with Mainline as separate updates.

### Changed (Dash Home, step 1 of .ai/extended/home-and-hr-structure.md)
- Dash Home has seven tabs: Store, Time clock, HR, Routines, Calendar, Messages, Profile (desk tab bar and phone bar). Everyone lands on Store (was: staff landed on Today); a remembered tab still wins. Time clock is the old Today/My day tab (id `myday` kept so clock, bell and routine links still work); its rebuild is Dash Update step 2.
- New tabs (`pages/home/HomeTabs.tsx`): HR (Files, Requests, Report an incident; Training and SOPs "coming soon"), Routines (today's to-do list; opening one still runs it on Time clock), Calendar (being designed; a link to this week's schedule for now), Messages (the messages page), Profile (the current /me page until its rebuild).
- The routines-waiting badge moved from Today to the Routines tab (`FLOOR_TABS.badgeId`).
- Avatar menu: no Home links any more (Store, Today, Schedule, Profile, Requests, Messages removed; they are Home tabs). Kept: Texts (managers), Photo drops, Dash Updates, Ask for an update, Owner page (owner), Language, View as (owner), Change password, Sign out.
- Page registry: the HR, Calendar and Messages tab items are Home pages. Tests rewritten for the new tabs and menu.

## [2.297.0] - 2026-11-13

User-facing theme: **Design Lab, phase 1: the Eco-Thrift app theme, the page kit, and a superuser Design Lab page with every page type at desktop and phone size, plus a page registry (Dash Update #134).**

> **For Bill:** Admin > Design Lab. Tabs: Theme (every colour, font and part, from the sign brand board), Icons, one tab per page type (Overview, List and detail, Record, Calendar, Report, Form, Settings) showing the desktop page and the same page on a phone screen side by side, and Pages: all 82 Dash pages by workspace with their page type, a Template / Design / Done tick box for each that you tick yourself (saved, with who and when), an Open button and a Copy brief button for the coder. No other page changes yet; pages move onto the new look one page type at a time.

### Added (Design Lab phase 1, Dash Update #134; modelled on Dark Horse's)
- `frontend/src/theme/eco.ts`: one theme file of named tokens (canvas, card, fill, line, ink, inkSoft about 9:1, inkFaint; forest, leaf as the one accent, mint, kraft, oat, bark, denim, sky, mist; good, wait, problem, info each with a soft wash and a text shade), Nunito for titles and Manrope for reading, three shadows, and the MUI theme built from them. Only the Design Lab wears it in phase 1 (its fonts load from the Design Lab too).
- `frontend/src/components/page/PageKit.tsx` (PageShell, PageToolbar, Section, StatTile, StatusPill, FilterBar, EmptyState, FieldRow) and `StackOnPhone.tsx` (every table becomes cards under 600px; `eco-no-stack` opts out): no colours of their own; the top bar names the page, the body never repeats it.
- `frontend/src/navigation/pageRegistry.ts`: every sidebar page with its page type (seven types, plus Tool for full-screen stations and Reference), phone- or desktop-first, its workspace, and the checklist (on its template, design approved, done); `designBrief` writes the hand-off text. The owner ticks the steps on the Pages tab: `/api/core/design-lab/checks/` (superusers; `apps/core/design_lab.py`) keeps them in one AppSetting (`design_lab.page_checks`, every change in AppSettingHistory), steps kept in order. No migration. The sidebar is not generated from it yet (phase 2).
- `/admin/design-lab` (superusers, Admin sidebar beside Icons): Theme, Icons, seven page-type demos on made-up Eco-Thrift data, and Pages. On a desk each page type shows side by side (desktop laid out at 1200px and zoomed to fit, a 390px phone screen whose breakpoints answer as a phone), or Desktop or Phone alone (`?device=`); a real phone sees the phone page.
- Tests: `apps/core/tests/test_design_lab.py` (ticks in order, history, bad input, owner only), `theme/eco.test.ts` (contrast and the 12px floor), `navigation/pageRegistry.test.ts` (every sidebar page has a type, listed once; the brief), `components/page/StackOnPhone.test.tsx`.

## [2.296.0] - 2026-11-13

User-facing theme: **The staff window: one window for a staff member, opened from anywhere their name, avatar or EMP number shows, with a cleaner header and one Password reset that emails, texts, or both (Dash Update #136).**

> **For Bill:** the employee drawer is now the **staff window**, and it opens wherever a staff name shows: Users > Employees and Cannot sign in, Schedule (names and requests), Time & payroll (roster, change requests, by employee, deductions), HR requests and incidents, Onboarding and Check-ins, Permissions, Departments and Shifts, Processing, sales and Transactions (cashier), Drawers, Texts, staff Messages, Thrift+ Staff and Dash Updates. A name you can open underlines when you point at it. The **header** has the photo circle, the name with a small **View as** next to it, the EMP number (with copy), the role, and chips only when something is off: **Inactive**, **Not on payroll**, **Locked out**, **No password**; under it the job, department, time here, last sign-in and pay. **Password reset** is one button (top right): it opens a window with **Email** and **Text** (both ticked when we have the email and the phone); it sends one link both ways, good for 48 hours, and says where each went. In person, **Show a QR instead** gives the old scan-on-their-phone link. Texting needs **Settings > People > Staff texts from our number** on, as for Cannot sign in. **Deactivate** (and **Unlock sign-in** when someone is locked out) are in the **⋮** menu by the header. The rest is in tabs: **Access**, **Profile**, **Employment**, and the new **Schedule and time** (this week's shifts and hours, call-ins, the last two weeks of punches). Who can open it is the same as before (you, or someone you gave Full on people); for managers names stay plain text, as today.

### Added (staff window, Dash Update #136)
- `frontend/src/components/staff/StaffWindow.tsx`: the window, a new `staff` type in the object window (`ObjectModal`, `openObject({ type: 'staff', id: userId })`; `?object=staff:7` style refs parse too). Replaces `components/users/EmployeeDetailDrawer.tsx` (removed). Tabs keep one minimum height so switching never jumps the window; the punch list scrolls in place.
- `StaffLink` (`components/staff/StaffLink.tsx`): the one opener. Wraps a name, avatar or EMP number, looks exactly like it (same font, no layout change), stops the click from reaching the row under it, and is plain content when the viewer cannot open staff records (`canOpenStaffWindow`: `users.staff:manage` or `people:full`, the Users > Employees gate), when there is no id, or outside a window provider. `useStaffWindow()` for code that opens it directly (Users > Employees rows).
- Wired (User id in brackets): Cannot sign in rows and their role/EMP line (`user_id`); Schedule name cells and the day-editor title (`person.id`); schedule change requests (`employee`); Time & payroll roster and change-request grids and the edit / request dialogs (`employee_id`, `employee`); Time & payroll By employee (`employee_id`); Payroll deductions (`employee.id`); HR requests questions and time changes (`employee`); HR incidents list and detail (`reported_by`); Onboarding list, detail and its manager (`user.id`, `manager.id`); Check-ins list and detail with the manager (`user.id`, `manager.id`); hired applicant's EMP number (`employee.user_id`); Permissions people (`id`); Processing command center cards and table (`user_id`); dashboard Restoration "finished by" (`user_id`); Shift cards (`employee`); Department home staff, also scheduled, and manager (`id`, `manager`); Departments list manager; Transactions list, Transactions window table, sale detail (cashier, voided by), Sale window header (`cashier`, `voided_by`); Drawers cashier and paid in/out by (`current_cashier`, `performed_by`); Texts thread header for a staff number (`user_id`); staff Messages sender (`sender_id`); Thrift+ Staff tab (`user_id`); Dash Updates table reporter (`submitted_by`).
- Not wired, name only in the data (needs a serializer id first): time-entry history "by", incident note authors and closed by, schedule request decided by, HR question answered by, approvals requested/decided by, POS covering for, Drawer window cashier/opened by, deduction entered by, onboarding task done by, Texts message by, message thread started by, tag-error found/fixed by, item card checked in by, settings updated by. Left as they are on purpose: names that already open something (Processing "by person" and tag-error processor links filter to their items; inventory count "Counted by" lists the items), pickers and menus (View as picker, add-person menus, handoff and drawer pickers, e-sign signer checkboxes), and rows that are themselves one button (Texts inbox rows, Transactions window phone rows).

### Changed (Password reset, Dash Update #136)
- `POST /api/accounts/users/<id>/password-reset/` `{email, text}` (owner or Full, as the drawer was): one 48-hour set-password link, emailed and/or texted from our number (`send_staff_text`), one link both ways (a new link spends the last one). Answers each channel's result, never the link; 502 when nothing went. The emailed copy says 48 hours (`send_staff_password_reset(lasts=...)`).
- `UserSerializer.locked_out`: true while too many wrong tries lock sign-in; only one person's record asks (the window), lists answer null.
- The window's **Password reset** replaces "Set password" and "Send reset link" (the old endpoints stay for Cannot sign in and Onboarding). 6 server tests (`apps/accounts/tests/test_staff_window_reset.py`), 14 front-end tests (`StaffWindow.test.tsx`, `StaffLink.test.tsx`).

## [2.295.0] - 2026-11-13

User-facing theme: **Wi-Fi time clock pilot retired and removed (Dash Update #63).**

> **For Bill:** the pilot is gone, as you asked. Using only Wi-Fi it would have paid you 21 of your 59 real hours from Nov 3 to 13: phones drop off Wi-Fi when idle, so some days it never saw you, it caught 1 of 5 clock-ins and no clock-outs. Every part of it is removed from Dash (the Me-page card, the store PC helper, its tables). Nothing about real clock-ins or payroll changes. What we built, the numbers and why it failed are written up in .ai/reference/reports/2026-11-13-wifi-clock-pilot-retired.md, with all the code and data saved in the off-site archive, so it can be picked up again later.

### Removed (Wi-Fi time clock pilot, Dash Update #63)
- Bill retired the pilot 11-13: in shadow mode it caught 21 of 58.9 real hours (Nov 3 to 13), never saw the phone on 4 of 9 days, matched 1 of 5 clock-ins, logged no clock-outs, and asked 4 to 8 false "was this a break?" questions a day. Phones drop off Wi-Fi when idle.
- Removed: `apps/hr/wifi_clock.py`, `wifi_views.py`, `kiosk_service.py` (only the pilot read it), `apps/hr/approval_kinds.py` (request kind `hr.wifi_clock_pilot`), the `/api/hr/wifi-clock/` URLs, the Me-page Wi-Fi card and its API calls, `scripts/wifi_clock/` (helper and installer), tests. Migrations `hr/0026_retire_wifi_clock_pilot` (drops the four pilot tables) and `accounts/0022_retire_wifi_clock_pilot` (drops `EmployeeProfile.wifi_mac`). Production rows were exported first.
- Record of what was built, the numbers and why it failed: `.ai/reference/reports/2026-11-13-wifi-clock-pilot-retired.md`; code, history, data and a repo bundle in the off-site archive it names. The helper task on the store PC was stopped and removed. `gate_on_miss` on routines stays; its hint now says no clock-in check reads it.
- Test fix: `test_ai_settings` expected 22 AI actions; v2.293.0 added the incident review action (23).

## [2.294.0] - 2026-11-13

User-facing theme: **Texts through our Twilio number: "Text it" on a set-password link sends from (888) 812-7905, and a new Texts page shows every text people send to that number, with replies from Dash (Dash Update #132).**

> **For Bill:** owner and managers now have **Texts** (avatar menu, and a **Texts** row on the bell with the number of new ones). Every text anyone sends to (888) 812-7905 is kept there, one row per number, named when the number belongs to a staff member (or a Thrift+ member). Open one to read the whole conversation and **reply from our number** (replies have their own switch, off until Twilio's toll-free approval covers them; until then they are kept on the page but not sent). STOP, START and HELP are still answered automatically (they show as already read), and a number that said STOP cannot be replied to. On **Users > Cannot sign in**, the employee drawer and Onboarding, **Text it** on a set-password link now texts it from our number and says "Texted to ***-0101"; if our number cannot send it, the button turns into **Text from my phone** (the old way). All of this is behind **Settings > People > Texts**: **Staff texts from our number** (off until the Twilio keys are in the server; while off, Text it opens your phone as before) and **Replies from the Texts page**.

### Added (texting: staff texts and the Texts inbox)
- `apps/texting`: `InboundText` (every text to our number: number, words, time, matched staff member, STOP/START/HELP word, picture count, Twilio id, read by/when; migration `0004_inbound_texts`, which also adds the `staff` text kind and two switches, both off: `texting.staff_texts` and `texting.inbox_replies`). The webhook keeps each text before the unchanged STOP / START / HELP handling; a Twilio retry of the same message is kept once.
- `service.send_staff_text` (set-password links, inbox replies): no consent row, never to a number on the stop list, "Eco-Thrift:" first and the STOP line; held with the reason until the switch is on, the Twilio key is set, and it is production (`staff_waiting_on`); a reply also needs `texting.inbox_replies` (the toll-free verification was submitted for sign-in codes and links only). Link tokens are hidden in the record. Sign-in texts now share the same send step. D20 is lifted for these texts only (Bill, 2026-11-13); every consent-based text stays parked.
- API (owner and managers): `GET /api/texting/status/`, `GET /api/texting/inbox/`, `GET /api/texting/inbox/<number>/` (marks read), `POST /api/texting/inbox/<number>/reply/`, `POST /api/texting/set-password-link/` (the words are built from the link's own token, never taken from the screen).
- Front end: the **Texts** page (`/texts`), its avatar-menu item and bell row, the switch on Settings > People, and **Text it** in the set-password dialog. 7 server tests, 5 front-end tests.

## [2.293.0] - 2026-11-13

User-facing theme: **HR > Incidents: an AI review tidies a report's wording and asks about what is missing; you keep or revert each change and answer the questions into the report (Dash Update #133).**

> **For Bill:** open a report in **HR > Incidents** and tap **AI review** (next to Edit; whoever may edit the report sees it). In about 10–15 seconds a review card opens at the top. **Each box the AI tidied** (exact spot, what happened, injuries, witnesses, cameras, follow-up) shows the **Original** and the **Tidied** wording with **Keep** and **Revert**, plus **Keep all** / **Revert all**. Nothing changes until someone taps: Keep puts the tidied words in, Revert puts the original back, and every change is in the report's History with the old text ("was … now …"), so the original is never lost. **Questions from the AI** (who, when, where, injuries, witnesses, cameras, what happens next) each have an answer box: **Add to report** adds the answer to the right box as its own line, also in History. **Done with the review** closes the card; **Review again** runs a fresh one. The AI may only reword: it is told never to add a fact, and a tidied box that brings in a number the original does not have, or grows much longer, is thrown out. It runs on Spark Contributor (about $0.0004 a review); **Settings > AI** has a new row, "HR: AI review of an incident report", to switch the model. English and Spanish.

### Added (#133: incident AI review)
- `apps/hr/incident_ai.py`: `run_review` (house router `llm_complete`, purpose `INCIDENT_REVIEW`, Spark Contributor at low effort unless Settings > AI picks a model; logged to AIUsage with the user, failures too), `decide` (keep / revert one box or all; a box someone changed since the review is never overwritten: one box answers 400, "all" skips it and says so), `answer` (adds the answer to the question's box as its own line; a box in the review gets the line in both versions so Keep / Revert still work; one answer per question; refused when it would not fit), `finish`. The guard `tidy_is_safe` drops a tidied box with new numbers, an empty one, or one more than 1.4× + 60 characters longer. At most 6 questions, each tied to a box.
- The review is kept as an `IncidentNote` of the new kind `ai_review` (`changes` = model, done, fields old/new/choice, questions with answers); a new run closes an open one. Keep, Revert and answers are ordinary `edit` notes with a short line saying where they came from. Migration `hr/0025_incident_ai_review` (the new note kind; seeds the Settings > AI purpose `INCIDENT_REVIEW`, model Spark Contributor when nobody has picked one).
- API: `POST /api/hr/incidents/<id>/ai-review/`, `ai-review/decide/ {choice, field?}`, `ai-review/answer/ {index, answer}`, `ai-review/done/`, each with `{lang}`; same rights as editing the report. The report carries `ai_review` (the open review, each box marked `now` = old / new / changed).
- Page: `IncidentReviewPanel` in the report dialog (boxes under review show only inside the card), the **AI review** button with a fixed width, History line "ran an AI review: N wording changes suggested · N questions". Fixed slots so nothing moves: Keep / Revert keep their width and check mark slot, the "changed since the review" line keeps its row, answer boxes are one line.
- Tests: 11 server tests (review changes nothing, unsafe tidy dropped, Keep then Revert with the original in History, Keep all / Revert all as one edit, Revert first changes nothing, a box changed since is not overwritten, answers saved into the box and Keep still works, Done and a new run, who may run it, an AI failure changes nothing and is logged, the safety check). Browser check at phone width on local with a real Spark call.

## [2.292.0] - 2026-11-13

User-facing theme: **Buying: a quick search of the live auction list (find_lots).**

> **For Bill:** this is for Mainline's own use when you ask "is there a truck for X?". It reads only what B-Stock listed in the last hour or so (the same list as Buying > Auctions), shows whether a lot is Buy Now or an auction with its real end, retail per unit (gear vs diapers), the price now, landed %, and the most to bid at 20%. No change to any page.

### Added (buying: find live lots)
- `python manage.py find_lots --q <words> [--min-per-unit N] [--max-landed 0.25]`: searches the same live list as Buying > Auctions (lots a B-Stock search returned in the last 3 hours) and prints, per lot, Buy Now or auction, retail per unit, the price (Buy Now price or current bid), landed % now, the most to bid at 20% landed, the real end (the Buy Now window end for Buy Now lots), manifest state and the link. Read only. Made after a baby-gear search on 11-13 read raw rows and showed lots that had already sold. 2 tests.

## [2.291.0] - 2026-11-12

User-facing theme: **HR > Incidents: any staff member writes up an incident on site (a fall, a car in the lot, an animal, an upset visitor) on a phone right after it happens; managers and the owner follow up and close it; nothing is ever deleted (Dash Update #131).**

> **For Bill:** staff file one from **HR > Incidents** (avatar menu > HR, the new **Incidents** tab) with the red **Report an incident** button. The form is one phone screen: when, what kind, where (a place list, an exact spot, and **Mark it on the store map** to drop a red pin), who was involved (customer, visitor, staff, vendor; name and phone if given), what happened, injuries and help given (first aid, 911 called), witnesses, cameras that may have it, photos, and follow-up needed. It is stamped with who sent it and when. **You get a Dash message** (the bell's Messages row) on each new report, with a line that opens it. **You and managers see every report** on the same Incidents tab (Open / Closed / All), add follow-up notes, and **Close** or **Reopen** one; staff see their own and can fix their report while it is open. An edit keeps the old text: the report's History shows "was … now …" for every change. Reports, notes and photos cannot be deleted (not in Dash, not in the Django admin). Each marked spot also shows on **Facilities > Store map** on a new **Incidents** layer (red pins, named only by kind and date) so you can see where things keep happening.

### Added (#131: incident reports)
- `hr.IncidentReport` (when, kind, place + exact spot, optional `map_pin`, people as JSON `[{role, name, contact}]`, what happened, injuries, first aid, 911, witnesses, cameras, follow-up, status open/closed, reported by, closed by/at), `hr.IncidentNote` (history: note, edit with `changes` = old/new per field, closed, reopened, photo added) and `hr.IncidentPhoto` (`core.S3File`, up to 8). All `PROTECT`; admin has no delete. Migration `hr/0024_incident_reports`.
- Data migration `floorplan/0009_incidents_layer` (after #130's `0008_floorplan_current_periods`): adds only the `incidents` map layer (red, `ref_type` `hr.incident`); no plan or pin is touched.
- API `/api/hr/incidents/` (team members only): list `{can_manage, reports}` (own reports unless Manager/Admin/owner or a People grant at Manage), create (multipart with photos, or JSON), retrieve, PATCH (the reporter while open, or a manager; each changed field logged with its old value; moving the map spot replaces the pin and logs both spots), `notes/`, `photos/` (add; stream one), `close/` and `reopen/` (managers). No delete. A spot must be on a Current plan and on the map.
- The owner notice: on each new report, a Dash staff message from the reporter to each active superuser (not to the reporter), sent after the save commits; a failed notice never loses the report.
- Page: HR tab **Incidents** for every staff login (`HrIncidents`, `incidents/IncidentForm`, `IncidentDetailDialog`, `IncidentMap` using the shared `StoreMapView`, `AddPhoto` and `PickedPhotos`), English and Spanish. Full screen on a phone. `?report=<id>` opens a report. Fixed slots so nothing moves: the map-spot row, the form's message line, the list's status chip and counts. Store map: an Incidents pin's panel links to its report.
- Tests: server — file and the owner's message (none to self), staff see only their own, required text and no future time, an edit keeps the old text (no line when nothing changed), notes/close/reopen rights, no delete, photos on filing and later, the map spot (pin named by kind and date only, move logged, not-Current plan and off-map refused), customers refused.

## [2.290.0] - 2026-11-12

User-facing theme: **Studios > Floorplans: the owner makes a plan Current or unsets it at any time and is told what happened; replacing the Current plan keeps the old one as a dated past version with its pins, and a new plan of another size gets the pins after the owner lines them up. Eco-Thrift is one store (Dash Update #130).**

> **For Bill:** on Studios → Floorplans the star is yours and always works. On a plan that is not Current it opens **Make Current**: the plan that was Current stays as a **past version** with its pins, and the new one gets a copy of them. If the new plan is a different size, the window shows the new plan with the old one laid over it in orange, pins and all: drag it (or type a scale and a move) until the walls match, then **Copy the pins and make Current**. Pins that would land off the plan show red and are set at its edge. On the Current plan the star opens **Unset current** (the store map then shows no plan until you pick one; the pins stay). Every time, a message says exactly what was done. Each card says how many pins it has and, for a past version, until when it was Current. On Facilities → Store map, **Version** shows any past plan with the pins it had, read-only. One store: new floor plans and registers need no location, and the location pickers are gone (floor plans, store map, POS store setup, employees, departments). Folding the three locations into one (Canfield, 8425 West Center Road) is a step Mainline runs in production.

### Added (#130: floor plan versions, one store)
- `FloorPlanCurrentPeriod` (plan, started/ended at and by, `pins_copied`, `transform`): each stretch a plan is Current. Migration `floorplan/0008_floorplan_current_periods` (opens a period for every plan that is Current now, started at its last change), after #129's `0007_mappin_status`.
- `apps/floorplan/versions.py`: `make_current` (old plan keeps its pins; the new plan, when it has none, gets a copy of the last Current plan's pins, every field carried; a size difference needs `{scale, dx, dy}`; copies more than 240" off the plan are set at its edge), `unset_current`, `preview`.
- API: `GET plans/{id}/current-preview/`, `POST plans/{id}/make-current/ {transform?}` (409 `align_required` without one when sizes differ), `POST plans/{id}/unset-current/`; both answer with `changed` and `message`. Plan rows carry `pin_count` and `last_current_end`. `store-map/` returns `versions` and `is_history`, takes `?plan=` for a past version, and shows the store's own Current plan (`?location=` and `locations` are gone).
- Pins on a plan that is not Current are history: add, change and delete are refused; `?ref_type=` pin lists return Current-plan pins only.
- `WorkLocation.the_store()`; a new floor plan or register without a location goes to it. `manage.py fold_locations [--apply] [--into ID] [--name] [--address]`: moves every row that points at another location (found through the foreign keys) to the kept one, ends another location's Current plan as a past version, deletes the emptied locations and renames the kept one "Canfield" at 8425 West Center Road, Omaha NE 68124. Dry run by default (runs in a transaction, checks constraints, rolls back). `setup_initial_data` names the store "Canfield"; `backfill_phase4_sales` uses the store instead of creating "Eco-Thrift Main".
- Frontend: `CurrentPlanDialog` and `AlignPinsStep` (scale/move fields apply on Enter or leaving the field; drag the old plan; Best guess / No change), `pinTransform.ts`. Floorplans cards keep a fixed chip slot (Current / Past version). Store map: **Version** picker in place of the store picker. Location fields removed from Floorplans create/import, POS store setup (register form, supplemental drawer, the Location column; the Locations tab is **Store**: edit only, Add only on an empty database), the employee drawer and the department dialog.

### Tests
- 13 server tests for versions (unset, already Current, owner only, same-size copy, align required, transform applied, edge clamp, bad transform, back to a past version, unset then make, history pins locked, list fields, delete closes the period, create without a location), 3 for `fold_locations` (dry run changes nothing, apply leaves one store with the office plan as a past version, two supplemental drawers stop it); store-map tests updated (pins are copied, not moved). 3 vitest for the transform. Browser check on local: align, drag, scale, make Current, Unset, Version picker, POS store setup.

## [2.289.0] - 2026-11-12

User-facing theme: **Facilities > Signage: the store map fills the screen on the right and never moves; the list is on the left; a sign is only Draft or Production, and each spot on the map is To hang or Up (Dash Update #129).**

> **For Bill:** the Signage page is now two sides. **Left:** Signage, **New**, the Drafts / Production tabs, the filters (**All · To hang · All up**) and the list. **Right:** the store map, from just under the top bar to the bottom of the screen, the whole store in view. Picking a sign only lights up its pins and dims the rest: the map and the list do not move. The old per-sign status (To make / Printed / Up) and "copies up" are gone: a sign is a **Draft** or in **Production**, and each **spot on the map** is **To hang** (orange) or **Up** (green). Tap a pin and the bar over the map says whose spot it is, with **To hang | Up** to switch it and a bin to take it off; with a sign picked, **Add a spot** puts a new one (it starts as To hang). Each row says "1 of 2 up · 1 to place · Front door". Where the status used to be, each row has an **Options** drop-down: **Versions**, **Print**, **Download**, Open the PDF, and for managers Add a version, Replace the PDF, Edit, Remove. Tap a sign's picture for the gallery (arrows walk the versions; the one in use says so; managers have **Use this version**); the rows of thumbnails are gone. What each sign said before carries over: a sign marked Up has all its spots Up, otherwise its "copies up" count marks that many of its spots Up. Drafts and voting are unchanged. On a phone the list is on top and the map below, each with a fixed share of the screen.

### Changed (#129: Signage layout and spot status)
- `floorplan.MapPin.status` (`wanted` "To hang" / `up` "Up", default `wanted`), served and patchable on `/api/floorplan/pins/` (managers) and in `/api/floorplan/store-map/`. Migration `floorplan/0007_mappin_status`.
- Data migration `signage/0003_pin_status_from_sign`: a sign with status Up → all its pins `up`; otherwise its first `copies_up` pins (oldest first) → `up`. `Sign.status` and `Sign.copies_up` stay in the table (and the Django admin) as the record, but the API no longer serves or takes them; `?status=` is gone from the sign list; approving a draft no longer writes the status.
- Signs carry `pins_up` beside `pins` (spots on the Current map, and those Up).
- Page: `MainLayout` gives `/facilities/signage` no padding and no page scroll; the page is a left column (380 px; 420 from lg; on a phone the top 42%) and the map side. Rows are a fixed 64 px whatever is picked; the filter row and the map bar are a fixed 44 px, so nothing shifts as the text changes. The row drop-down replaces the status picker; the picture opens the gallery (`VersionViewer` with the in-use mark and **Use this version**, owner-only on a theme as before). Edit no longer has Status / Up fields.
- `StoreMapView`: optional `fill` (takes its parent's height; zoom 1 fits the whole plan in the box) and `pinColor` (a pin's own colour). `ImageViewerDialog`: optional `extraActions`. Both default to the old behaviour (the Store Map page is unchanged).
- Tests: server — spots and spots up per sign, a spot is To hang until a manager marks it Up (staff 403, bad value 400), the API no longer serves status / copies up, the data migration step; page — rows and their counts, the drop-down (staff and manager), the To hang / All up filters, a picked row keeps its place, the theme gallery rule.

## [2.288.0] - 2026-11-12

User-facing theme: **Family workers on the staff list and off payroll, every staff member back on Users → Employees, and a Cannot sign in view with Unlock and reset links (Dash Update #121).**

> **For Bill:** Open **HR → People → Staff** (Admin → Users → Employees). Everyone is there now, you, Carrie and Ray included: the list used to stop at about the letter N because it loaded the first 200 logins of every kind, customers too. Family who are not paid show a grey **Not on payroll** mark beside their name; open a person to find the **On payroll** switch under Pay (off = left out of the pay numbers, the QuickBooks CSV, the payroll sheet and the Owner page labor cost, but still on the schedule and the time clock). Employment type has a new choice, **As needed**. On the numbers strip at the top, the new **LOCKED OUT** number counts who was locked out today; tap it (or the **Cannot sign in** button above the list) to see each person with what happened and when, for example "Locked out at 9:35 am today after 5 wrong passwords. Ray set a new password at 9:37 am.", and one tap to **Unlock**, **Text a reset link** (opens Messages on your phone with the link written in) or **Email a reset link**. Managers see a one-line **Sign-in** bar at the top of **HR → Requests** ("Ray Phillip is locked out (9:35 am)") with **Help**, where they can text or email Ray a reset link. Raylan and Sawyer are added, and you, Carrie and them taken off payroll, by a command run after the ship.

### Added (#121: family workers, Cannot sign in)
- `EmployeeProfile.on_payroll` (default on) and the employment type `as_needed`; migration `accounts/0021_family_on_payroll` (also the account event kinds `unlocked` and `reset_emailed`). Off payroll is left out of every pay number (`apps/hr/services/payroll_people.py`): `TimeEntryViewSet.payroll`, `pay_periods.period_numbers` and its CSV, `owner_page.labor_cost` (labor hours and cost), and payroll deduction at the register (`staff_purchases.eligibility` refuses, the people picker leaves them out). The Time & payroll roster keeps their shifts with pay 0, `on_payroll: false` and "Not on payroll" in the Pay cell; the per-person pay table skips them. Schedule, time clock and staff lists are unchanged. The drawer has the On payroll switch; the list a Not on payroll mark; create accepts `on_payroll`.
- Cannot sign in: `services/sign_in_trouble.py` and `GET /api/accounts/sign-in-trouble/` (managers and the owner): active staff locked out now, locked out today or with no password, each with a plain sentence of what happened and when. `POST .../<id>/unlock/` (owner and Admin level: clears the lock on the username, the email and the address of the last lockout), `.../<id>/email-link/` (managers: a one-hour emailed reset link), `.../<id>/link/` (a 48-hour set-password link with the person's phone; a manager gets it only for an Employee). `locked_out_today` on `GET /api/accounts/users/stats/`. Users → Employees: LOCKED OUT on the strip, the Cannot sign in toggle (`?show=cannot-sign-in`), Access says Locked out. HR → Requests: the managers' Sign-in bar (fixed height). The set-password dialog has **Text it** (`sms:` with the link, sent from the phone; Dash sends nothing).
- `manage.py family_workers` (dry run unless `--apply`): checks Bill (`--bill-id`, default 1) and Carrie (`--carrie-id`, default 2) are Rollins with employee records; Carrie Full time; Bill and Carrie $0 and off payroll; creates Raylan and Sawyer (`--raylan-email/--raylan-phone`, `--sawyer-email/--sawyer-phone`; skipped without an email, never guessed) as Employees, As needed, $0, off payroll, no password; Carrie as the emergency contact on Bill, Raylan and Sawyer (`--carrie-phone`, else her login's phone; the old contact is reported); any other active staff Rollins off payroll. Safe to run twice.

### Fixed (#121)
- Users → Employees showed 5 of 9 active staff: it asked for the first 200 active logins of every kind by last name (customers included) and dropped the non-staff in the browser, so staff after about "N" (Phillip, Rollins) never arrived. `GET /api/accounts/users/?staff=1` now filters on the server; the same fix for the staff pickers in Time & payroll (which also listed customers), Drawers, Transactions and the delivery drivers.
- A new password from a reset link did not end a lockout, so someone who reset within the 15 minutes was still locked out. It now clears it.
- 18 new server tests (`apps/hr/tests/test_family_workers.py`, `apps/accounts/tests/test_sign_in_trouble.py`).

## [2.287.0] - 2026-11-12

User-facing theme: **Facilities > Signage: a draft is approved only after 3 people have voted (the one approving among them), and themes are approved by the owner alone (Dash Update #128).**

> **For Bill:** in a draft, **Approve into production** now waits for votes. Until 3 people (you included) have each said yes or no and ranked the versions, the button stays where it is, greyed out, and says what is missing: **Vote first** if you have not voted yet, or **Needs 2 more votes** / **Needs 1 more vote**. A yes or no without a ranking does not count yet. Signs keep the manager rule: any manager who has voted can approve once there are 3 votes. A **theme** is yours alone: managers see **Owner approves themes**, and on the Production tab only you see **Use this** on a theme's versions. The server refuses the same things with the same plain words, so nobody gets around it from another screen.

### Changed (#128: 3 votes before approving)
- `apps/signage/voting.py`: `MIN_VOTERS = 3`; `full_voters()` (a need vote plus, when the draft has versions, a rank); `approve_block()` returns why this person cannot approve (theme and not superuser; not a full voter; fewer than 3 full voters) as a button label and a sentence; `approve_block_now()` reads it fresh for the endpoint.
- `POST /api/signage/signs/{id}/approve/`: a theme by a non-owner → 403 "Only the owner approves a theme." (draft or production); a draft that fails the gate → 400 with the sentence ("Vote first: ..." / "Needs N more votes: 3 people (you included) must vote before a draft is approved."). Switching the version of a production sign is unchanged.
- Each draft's `votes` carries `approve_block` (label or null) for the reader. No migration.
- Page: the approve button keeps a fixed width (no shift as its text changes), is disabled with the label while blocked; Production hides **Use this** on a theme unless the reader is the owner.
- Tests: 6 server tests (approver must have voted, 3 counting the approver, need vote without a rank, theme owner-only, owner also needs 3, production switch) and 3 page tests (Vote first, Needs 2 more votes, theme Use this); the old approve test now votes first.

## [2.286.0] - 2026-11-12

User-facing theme: **Facilities > Signage: Drafts, where staff vote whether a sign is needed and rank its versions, and Production, with previews, a version gallery, Print and Download (Dash Update #122).**

> **For Bill:** Signage now has two tabs. **Drafts** are signs (and sign themes) still being made: each row shows the name, where it goes and how many, and on the right either **Vote on the best** or, once you have voted, the % who say it is needed and the top version. Open one and you answer **Does the store need this sign?** (Yes / No), then tap the best version, then the next best, until all are ranked (the last one fills itself). Each version shows the number you gave it in its corner. You see no one else's votes until you have said yes or no and picked a best; after that you see everything: the % yes, each version's average rank, how many picked it best, and the versions in order with the best on the left. Anyone can leave a note ("I think it needs to be more..."). Tap a picture to see it larger, with arrows and Download the PDF. A manager has **Add a version** (a PDF, and a PNG preview or one drawn from the PDF), **Approve into production** (the top version is picked for you; you can choose another), Edit and Remove. **Production** is the old list (To make, Printed, Up): compact rows with a small picture; open one for its preview (tap for larger), Print, Download, its versions (**Use this** switches which one prints) and its spots on the store map. The signs already on the list are in Production. On a phone, or a narrow window, an open sign takes the screen and **All signs** goes back.

### Added (#122: sign drafts and voting)
- `Sign.stage` (draft / production; existing signs migrate as production, new ones start as drafts), `kind` (sign / theme), `slug` (the draft package name), `dash_update`, `location`, `quantity`, `chosen_version`, `approved_by`, `approved_at`; new `SignVersion` (label, position, `pdf` and `preview` as `core.S3File`), `SignNeedVote` (one yes/no per person), `SignVersionRank` (one rank per person per version, each rank used once) and `SignNote`. Migration `signage/0002_sign_drafts_voting`.
- API on `/api/signage/signs/`: `?stage=`; `POST {id}/vote/ {needed}`, `POST {id}/rank/ {version}` (the person's next rank; with one version left it takes the last rank; `{clear: true}` starts over), `POST {id}/notes/`, `DELETE {id}/notes/{nid}/` (writer or manager), all staff; managers: `POST {id}/versions/` (multipart `pdf`, optional `png`, `label`; no PNG = first page drawn at 100 dpi with pymupdf), `DELETE {id}/versions/{vid}/` (not the one in use), `POST {id}/approve/ {version}` (a draft goes to production as To make with that version's PDF as its print file; on a production sign it switches the version). `GET {id}/versions/{vid}/pdf|preview/` streams the files to staff. Each sign carries `votes` {my_needed, has_voted, results}; `results` and each version's `avg_rank` / `rankers` / `firsts` are null until the reader has voted (a yes/no in and a best picked), the same for managers.
- Loading draft packages (spec: `workspace/signage/DRAFT-PACKAGE-SPEC.md`, one folder per sign or theme with `draft.json` and a PNG + PDF per version), in two steps because the folders are on the office PC and the app runs on Heroku. Step 1, `scripts/s3/upload_sign_drafts.py <folder> [...] [--env-file .envprod] [--apply]`: checks every package (slug, kind, fields, files and their signatures, 20 MB cap; notes a PNG over 1.5 MB or a label that leans), uploads the files to `<AWS_LOCATION>/signage/drafts/<slug>/<sha256 12>-<file>` (same file, same key; a file already there is not sent again) and writes the manifest to `signage/drafts/manifests/<UTC time>.json` (a copy in `workspace/signage/manifests/`); store values come from the environment or the env file and are never printed. Step 2, `manage.py load_sign_drafts --manifest-key <key> [--apply] [--user email]`: refuses a manifest uploaded under another store folder or with a file missing; creates the `S3File` rows, drafts and versions; idempotent by slug (a draft's fields follow the manifest; versions match by label: new label added, new files replace the old ones with the votes kept, a label no longer listed is kept and reported); never touches a sign in production or removed. The dry run does the same work in a transaction and rolls it back. Checks live in `apps/signage/packages.py` (plain Python).
- Page: Drafts and Production tabs; compact rows with a preview thumbnail; the draft window (full screen on a phone); the production card with preview, Print, Download, open, version gallery and the store map; previews come through the API with the sign-in (`useSignPreview`).
- 16 new server tests (voting, hidden results, ranking, average order, notes, approve, versions; package checks, manifest, load, rerun by slug, production untouched, wrong folder); the page tests rewritten for both tabs (8). Tried on local_shared with the on-camera and sold-as-is packages: upload, dry run, load, a second load (no change) and a second upload (nothing sent).

## [2.285.0] - 2026-11-12

User-facing theme: **Settings > AI: every model's input and output price is checked on the web, with a Refresh prices button that shows each change and its source before anything is saved (Dash Update #110).**

> **For Bill:** in Settings > AI, next to Update, there is now **Refresh prices**. It sends Claude Opus 5.5 (high effort, with web search) every model that is not archived, with the prices we have now, and it reads each provider's own pricing page. After a few minutes a window opens with three lists: **Changes** (what we have, what it found, and a link to the page it read it on), **Could not verify** (it found no price on a page, so nothing changes), and **Confirmed**. Untick any change you don't want, then **Save**. Nothing is saved until you do, and each save is kept with who and when. Update still looks for new models; it now also gets the price of any model that shows "set", and fills those in on its own (a price that is already there is never overwritten without your review). A line above the list says when prices were last checked and what was found; if a check fails it says so instead of staying quiet. It never makes up a price: a number with no page behind it is thrown away.

### Fixed (#110: AI model prices)
- Root cause of the models left on "set": the automatic check (`ai_prices.run`, started by Update) only ever looked at models Update had **just added** in that click and that had no price, so a model added before (claude-haiku-5-5 since 10-07) was never checked again; and the screen showed nothing when that check failed or found nothing, so no one could tell. It also read the providers' pages as raw downloaded text cut at 80,000 characters, with no web search, so a model not on the first part of a long page (Google's runs past the cut) came back blank.
- The check now goes through the house router (`llm_complete`, logged in `AIUsage` as `ai_price_check`) as Claude Opus 5.5 at high effort with Anthropic's server tools `web_search_20260209` and `web_fetch_20260209` (12 uses each) and the strict tool `report_prices`. It sends every non-archived text model with our current input and output price per 1M tokens and the providers' pricing page links; each row comes back verified or not, with prices, a source link and a note. A price is used only when the model says it verified it, gives an http(s) source, the call actually searched or read a page, and the number fits the field; anything else is "could not verify" with a reason.
- Router: `llm_complete(server_tools=...)` (Anthropic only) streams the call, sends a `pause_turn` back unchanged up to 5 times, adds up tokens over the resumed requests, reports `web_search_requests` / `web_fetch_requests`, and logs the searches' fee ($10 per 1,000) in the cost and their counts in `AIUsage.context`.
- `POST /api/core/ai/models/price-check/` starts a check in its own process (`manage.py check_ai_prices`): Refresh prices sends `--review` (saves nothing) and who asked; Update sends `{"auto": true}`, which runs only when a price is missing and fills only models with no price at all. `POST .../price-check/apply/` saves the picked changes from the kept check (not from the browser), skips a model whose price changed since the check, and logs old, new, source, who and when in `AppSettingHistory` under `ai_model_prices`. A price typed in the table is logged there too. A check older than 20 minutes still "running" shows as stopped.
- Settings > AI: Refresh prices button, a status line (when, who, confirmed / to review / could not verify), and the review window (Changes with checkboxes, Could not verify, Confirmed, each with the checker's note, and the searches it made).
- The price cells in the model list kept the price they first showed, so a price saved by the check (or in another tab) still read "set" until the page was reloaded. They now follow the saved price unless you are typing in them.
- 11 new server tests for the check (model call faked) and 3 for the router's web tools; 4 new front-end tests.

## [2.284.0] - 2026-11-12

User-facing theme: **Photo sheets: move and zoom a picture inside its frame, one picture contrast setting for a weak printer, and a Clean up with AI that cleans every word and label from all Dash knows (Dash Update #108).**

> **For Bill:** on a photo sheet, click a picture on the sheet and it gets a blue ring. Drag it to move the picture inside its frame; zoom with the mouse wheel, two fingers on a phone, or the + and − and slider in the bar under the sheet. The frame and the layout never move, only what shows inside the frame. **Reset** puts that one picture back (in the bar, or the small round arrow on its tile), and **Done** or Esc lets go. It is saved with the sheet and prints exactly as the preview shows it. Under the pictures there is now **Picture contrast**: As taken, More, Strong, Strongest. Each step prints the pictures' middle tones darker for a printer that prints light; white stays white and the words were already solid black. A new sheet starts at the contrast of the last sheet saved, since it is the same printer. **Clean up with AI** now cleans every word and label on the sheet (the title, the short name, the brand, the condition, size, in the box, good to know, each fact's label, the picture line, and "not assembled") and reads everything Dash knows: the product, the truck's manifest row, the item, its history and notes, floor issues and disputes, and the sheet's pictures. A word anyone typed stays exactly as typed; every other word may be cleaned. It says what it read and marks what it changed "From AI: check it". Each fact's label can now be changed by hand too (Size could read "Size, assembled").

### Added (#108: photo sheets)
- Per-picture crop in the sheet's `photos` JSON: `zoom` (0.5 to 5, 1 = as Fit or Fill shows it), `x`, `y` (the picture centre's shift as a share of the frame). `sheetCrop.ts` places the picture and holds it in its frame (a bigger picture always covers it, a smaller one stays inside); `sheetPlan` never reads the crop, so frames do not move. Drag, wheel and two-finger pinch on the picked picture; a crop bar with zoom slider, Reset and Done; a tile Reset. A turn or a new Fit/Fill resets that picture's crop. "May print fuzzy" now counts the zoom.
- `PhotoSheet.contrast` (0 to 3), `labels` (changed fact labels only) and `typed` (the boxes a person typed; null on older sheets, where every word counts as typed), migration `inventory/0133_photo_sheet_contrast`. Contrast is an SVG gamma curve plus a little saturation on the pictures only; a new sheet starts at the newest sheet's contrast.
- Clean up with AI (`photo_sheets.ai_draft`) sends the sheet's words with `typed_by_person`, the product and its profile, the item's manifest row (for a product sheet, the newest row matched to it), the item, up to 25 history events, 15 live notes, floor issues and live disputes, and up to 4 sheet pictures as image blocks; it answers every word, each label, the caption and `not_assembled` (only ever ticks it). Model: Settings > AI for SUGGEST_PRODUCT, else Spark Contributor, as Add item's Clean up. The answer lists what it read.
- 7 new server tests (crop, contrast, labels, typed, the AI's context); 11 new front-end tests (crop placement and limits, frames fixed, preview equals print, contrast curve, labels, the typed-words-win merge).

## [2.283.0] - 2026-11-12

User-facing theme: **Search boxes keep the space you type again (Dash Update #107).**

> **For Bill:** in four search boxes a space you typed vanished as soon as you typed it, so "desk lamp" came out "desklamp" (a space put in afterwards between two words stayed, which is why it looked random). Fixed in: **Inventory search** (Inventory → Search), the **Add item** search box (the "Find the product" box in Add item), the **Deliveries desk: Days** search, and the **Deliveries desk: Total deliveries** search. Scanning a tag still turns the tag's link into its SKU in the box, and the search still ignores spaces at the start or end.

### Fixed (#107: typed spaces)
- Root cause: those boxes trimmed their own text on every keystroke, so a trailing space was gone before the next letter came. Inventory search and Add item ran the typed value through `skuFromScan` (which trims); the two Deliveries desk pages keep the box in the URL and wrote it back trimmed. A space typed between existing words survived because it was not at the end.
- New `scanBoxText` in `utils/scanCode.ts`: a whole tag link becomes its SKU, anything else stays as typed. Inventory search and Add item use it on every keystroke; trimming happens only where the search is sent (`q.trim()` for the Inventory search request and its cache key; Add item already trimmed its query).
- `deskDaysStateToParams` / `deskTotalStateToParams` keep `q` as typed in the URL; the API params still trim.
- Swept `frontend/` and `frontend-public/` for the same pattern (trim or `skuFromScan` in an `onChange`, a URL written trimmed and read back into the box, debounced values synced back): no other search box has it. The remaining trim-on-change fields are number boxes (truck line #, units, refunds).
- 1 new front-end test file (5 tests): types "a b" key by key, pausing after the space past the debounce, into each of the four boxes; all five fail on the old code.

## [2.282.0] - 2026-11-12

User-facing theme: **Store Map: one Current floor plan with layers of pins, and Signage, the list of store signs with their print PDFs and where they hang (Dash Updates #105 and #106).**

> **For Bill:** in Studios → Floorplans each plan now has a star. Tap it on the plan that matches the store today and it becomes the **Current** plan (only you can do this; there is one Current plan per store). Facilities → **Store map** shows the Current plan to every staff login, with layers you turn on and off. Each layer holds pins with a name and a note: managers tap **Add a pin**, tap the spot, name it, and drag a pin to move it. Signage is the first layer; cameras, fire extinguishers, fixtures, keys and shelves can be added the same way later. The pins are kept apart from the drawing, so editing the plan in Studios never moves or loses them, and if you later make a new plan Current, the pins move over to it at the same spots. Facilities → **Signage** is the list of store signs. Each sign has a name, a status you mark off as it goes (**To make**, **Printed**, **Up**), how many copies are up, a note, and its PDF: **Print** and **Download** right there, and managers add or replace the PDF from the page. Tap a sign and the store map beside it lights up where that sign hangs; tap a pin on the map and it shows that sign. Managers tap **Add a spot** and then the spot on the map, and drag a pin to move it. Every staff login can look and print; changing the list is for managers. The list starts empty: the only sign files I found are the three Thrift+ posters and the register sign in the off-site archive, and those wait for your word before they go in.

### Added (#106: Signage)
- New app `apps/signage`: `Sign` (name, status to make / printed / up, copies up, note, PDF in the shared file store `core.S3File`), migration `signage/0001_initial`, which also points the store map's Signage layer at signs (`ref_type = signage.sign`).
- API `/api/signage/signs/` (staff read; Manager/Admin write under the new `signage:manage` item, Admin area): `?status=`, each sign's spot count on the Current map; `signs/{id}/pdf/` GET streams it (`?download=1` as a file), POST uploads a PDF (checked, 20 MB cap), DELETE takes it off. Renaming a sign renames its pins; removing a sign hides it and drops its pins.
- Pins on a layer that points at records must name a live one (`ref_id` checked generically from the layer's `ref_type`), so later layers (FF&E, shelves) work the same way.
- Facilities → **Signage** (`/facilities/signage`, `?sign=<id>` opens one): status filter with counts, Print / Download / open, the map with that sign's spots, Add a spot, drag, remove a spot. Store map: a sign pin offers **Open the sign**.
- 10 new server tests, 3 new front-end tests.

### Added (#105: Current plan and map layers)
- `FloorPlan.is_current` (one per location, DB constraint), `MapLayer` and `MapPin` (migration `floorplan/0006_current_plan_layers_pins`, seeds the `signage` layer). `POST /api/floorplan/plans/{id}/make-current/` (superuser) moves the old Current plan's pins over; delete clears the flag; `is_current` is read-only otherwise.
- `GET /api/floorplan/store-map/` (staff): the Current plan, layers, pins and the stores that have one. `layers/` (read-only) and `pins/` (staff read, Manager/Admin write under `floorplan:write`; a pin stays on its plan and layer and may sit at most 240" off the plan).
- Facilities → **Store map** (`/facilities/store-map`): layer chips with counts, the plan drawn read-only with pins at one screen size at every zoom, a pin's name and note, Add a pin / drag to move / Edit / Remove for managers. `StoreMapView` is reusable (Signage uses it next).
- Studios → Floorplans: a Current chip and the owner's star with a confirm.
- 12 new server tests, 4 new front-end tests.

## [2.281.0] - 2026-11-12

User-facing theme: **Add item: the "Suggested $X (similar items)" price now comes from the same kind of item at a similar retail, and shows which items it used (Dash Update #104).**

> **For Bill:** the suggested price on Add item's check-in step was matched by title words, so a $499 KitchenAid Artisan mixer was priced from $14 mixer mats and $200 Sony earbuds from $10 no-name ones. Now it only uses items we sold that are in the same category and subcategory, whose retail was between half and double this one's, and that are closest to it (by meaning when the product is already in the catalog, else by name). It takes what share of retail those sold for and applies it to this retail. Under the suggestion you see the items it used, each with what it sold for and its retail. When there are not at least 3 such sales, it shows no number and says "price it by eye"; with no retail it says "type the retail". Change the retail box and the suggestion follows. On our data the mixer now gets **$203** (5 stand mixers, 41% of retail) and the earbuds **$79** (noise-cancelling earbuds and headphones, 40%).

### Changed (#104: similar-items price on Add item)
- `services/add_item.py` `suggest_price`: comps are sold items in the same taxonomy category (subcategory first, the category when the subcategory has under 3 such sales) with their own retail from 0.5x to 2x this retail, ranked by exact cosine on stored vectors for an existing product (within 0.10 of the nearest, at least 0.6) or by title trigram similarity for a new one; up to 8 products. Price = median sold-for/retail share x this retail. Needs 3 sales from 2 products, else no price with `missing` = `retail`, `category` or `match`. An existing product with no retail typed uses its items' median retail. Own sales (2 or more) still come first. New response fields `retail_used`, `share_of_retail`, `missing`, and `typical_retail` per comp.
- `GET /api/inventory/add-item/price/` takes `subcategory` and `retail`; Clean up with AI passes its subcategory and retail estimate when our sales fill in the price.
- `AddItemCheckInStep.tsx`: sends the retail box (after typing stops) and the subcategory; shows "N similar sold at a median X% of their retail" and up to 4 comps with sold price and retail (all on hover); a plain no-match or no-retail line instead of a weak number.
- Measured in local_shared, before -> after (title, category, retail): KitchenAid Artisan stand mixer $3.61 to $35.82 depending on title wording (mixer mats, hand mixers) -> $203.38; Sony WF-1000XM4 earbuds $11.06 (cheap earbuds) -> $79.03; about 20-80 ms warm. 4 new or rewritten server tests.

## [2.280.0] - 2026-11-12

User-facing theme: **Disputes: one dispute record everywhere (Dash Update #102).**

> **For Bill:** every dispute is now a row dispute. "Mark as disputed" on a Prior check-ins row opens the same Dispute window as the queue: pick the item, what is wrong, a photo, and it counts in the header, Close the truck and the B-Stock list, with Undo. The old item marks in production (150 "did not come", 15 broken, 1 missing pieces) move into row disputes with the same numbers, and the 162 old open disputes from May are marked resolved. That move is a one-time step run only after Mainline shows you the before and after. One guess for you to confirm: an item checked in as **Salvage** no longer counts as damaged in the truck claim (it was sold or shelved); to claim one, dispute it.

### Changed (#102: one dispute record)
- `ManifestRowDispute.item` (migration `inventory/0132_row_dispute_item`): a dispute about one checked-in item. It adds to the damaged / lost numbers only, never again to received or to the row's handled units; the row reads Disputed. API `POST …/row-disputes/` takes `item_id`.
- Truck accounting (`manifest_line_accounting`): an item a row dispute names is counted by that dispute only. Item marks still count for items no row dispute names (older data until the fold runs).
- **Salvage is a selling condition, not a dispute** (guessed for Bill): a Salvage item no longer counts as Damaged on the truck, Close the truck or the B-Stock list. In production that takes 57 items (all sold or on the shelf) off 13 trucks' claims; no truck is finalized and nothing was filed. To claim one, dispute it.
- Prior check-ins "Mark as disputed" opens `RowDisputeDialog` for the check-in's items (one item per dispute, photos needed, no "did not come"). The old `DisputeItemsDialog` is gone. Its icon is now red whenever an item in the check-in is disputed (before, the red showed only on hover); the row detail's items carry `row_disputed`.
- New `manage.py fold_item_disputes` (dry run by default, `--apply`, `--order`): turns item marks into row disputes linked to their items and resolves the old open processing `Dispute` rows; a truck whose per-line numbers would move is left alone and reported STOPPED.
- 4 new server tests (two older truck tests now mark the broken unit scrapped instead of Salvage), 1 new front-end test plus one more check.

## [2.279.0] - 2026-11-12

User-facing theme: **Disputes: photos for every reason except "did not come", carried to B-Stock (Dash Update #101).**

> **For Bill:** you said "we need to take photos if it is anything other than missing." In the Dispute window, every reason but **Did not come** now shows **Add photo** (take one, the photo drawer, or a file) and will not save without at least one. The photos show on the dispute in the window, and on the B-Stock dispute page each damaged line says how many photos it has, with a "Photos of the damage, by line" section and the photos in the zip download. "Did not come" still needs no photo.

### Added (#101: dispute photos)
- New `ManifestRowDisputePhoto` (migration `inventory/0131_manifest_row_dispute_photo`): each photo kept at 2048px with a thumbnail. `POST …/row-disputes/` takes a form with `photos` files; every reason but did not come needs at least one (up to 6); a bad picture or a refused dispute leaves no file behind.
- B-Stock list: each Damaged / Damaged (partial) line carries its photos (kept with the list when filed); the public page shows them by line (`/dispute/{token}/line-photo/{id}/`) and the zip adds them. Undone disputes' photos leave the list.
- `RowDisputeDialog.tsx`: the shared Add photo and picked photos (turn, crop, remove) for the four reasons that need them; photos are shrunk before they go up. 9 new server tests, 2 new front-end tests.

## [2.278.0] - 2026-11-12

User-facing theme: **Processing: dispute a manifest row straight from the queue, with no product or check-in (Dash Update #100).**

> **For Bill:** you said a dispute is row based and "it does not make sense to create a product and check in just to dispute that it did not come." Every manifest row on the Processing queue now has a **Dispute** button (the warning sign at the end of the row). Pick what is wrong (**Did not come** is first), how many units, and a note if you like, then **Dispute**. Nothing else is made. Those units come off what is left to process, the row reads Disputed, and they count right away in the header's Disputes so far, Close the truck and the B-Stock list. Made a mistake? Open it again and press **Undo**: the units go back to the row. Photos for broken and the rest come next (#101).

### Added (#100: dispute a manifest row from the queue)
- New `ManifestRowDispute` (migration `inventory/0130_manifest_row_dispute`) and `services/row_disputes.py`: reason (did not come, arrived broken, wrong item came, missing parts, other), units, % of value lost for the two partial reasons, note, who/when; undo keeps the record. API `GET/POST /api/inventory/orders/{id}/row-disputes/` and `POST …/row-disputes/{dispute_id}/undo/` (staff, like Processing).
- The units count as handled on the queue row (`qty_dispositioned`, list and row detail) and the row reads Disputed; the truck accounting adds them to the same buckets as item disputes (did not come = not received; broken and wrong item = damaged; the rest = partly damaged at their %), so the header, Close the truck, the pallet ledger and the B-Stock list need no change and no second dispute system.
- Queue: a Dispute button on every manifest row (`ProcessingQueueTable.tsx`, the action column added rows already used for Delete) and `RowDisputeDialog.tsx` (rules in `rowDispute.ts`). 11 server tests (`test_row_disputes.py`), 7 front-end tests.

### Fixed
- Processing header **Left to process**: a row with any disputed unit dropped out entirely, so its units still to do were not counted. A disputed row now counts what it has left.

## [2.277.0] - 2026-11-11

User-facing theme: **Photo sheets: print a full-page sheet of pictures with a clear title, for items in a box (Dash Update #95).**

> **For Bill:** your "BIG need". **Photo sheet** is now a button on the Processing row, the check-in window, the item window and the product window, and there is a **Photo sheets** page under Processing > In progress that also makes a sheet with no item at all. Copy a picture from the web and press **Ctrl+V** (or drag it in, or paste its link); **Find pictures** opens an image search for the title. Dash picks the layout from how many pictures there are (1, 2, 1 big and 2 small, 1 big and 3 small, 4 in a grid; upright or sideways) and you can switch with a tap; the preview is the paper. The sheet prints as exactly one letter page: the full title, the condition in bold, "In the box, not assembled" when ticked, a few facts, and under the pictures "Product picture" or "Photo of this item". **Price** and **Item number** are tick boxes, off unless you want them. **Print sheet again** is one tap. Guessed until you say: the caption starts as "Product picture"; nothing prints in place of the price when Price is off. Not fixed: a staged main picture with three small ones can leave about half an inch of white at the right.

### Added (#95 Photo sheets)
- **Photo sheets**: a full Letter page of photos and the full title, to tape on a closed box so a shopper can see what is inside. Ten templates (1 photo; 2 photos; 1 big and 2 small; 1 big and 3 small; 4 in a grid; each upright and sideways): Dash picks one from how many photos there are and which way of turning the paper gives them more of it, and a tap on a small picture switches it, with a true-to-paper preview. Each photo's space takes the photo's own shape and the spaces line up on one grid, so photos fill the sheet edge to edge with no white bands; the words go under the photos or in a column beside them, whichever leaves the photos more paper. Pasting is the main way in (Bill: the pictures are mostly copied from a web search, since the item stays in its box): Ctrl+V of a copied picture anywhere on the sheet window, a picture dragged in from another tab or the desktop, or a pasted picture link (the server fetches public web addresses only); "Find pictures" opens an image search for the title in a new tab; the shared Add photo (take, photo drawer, files) stays. A picture's plain white border is trimmed so the item fills its space, and a picture on white may sit in a wider space (white on white) while a staged room picture crops a little at its edges to close a gap. A small picture is flagged "This picture is small and may print fuzzy", never refused. Under the pictures the sheet says "Product picture" or "Photo of this item" (the processor picks). "In the box, not assembled" prints bold with the condition. Every picture starts on Fit so the item is never cut, and can be set to Fill (cropped to an even grid), turned, swapped (tap one then another, or drag), or taken off. The title prints big and bold, shrinks to two lines (three at most), never cut; a long manifest title can have a short plain name that prints big with the full title under it; the brand prints small above it unless the title starts with it. Condition prints as its own bold line under the title; Size, In the box and Good to know go with the photos, big enough to read standing up; an empty one does not print. Price, and the item number with its barcode, print only when ticked, and only on a sheet for one tagged item. "Clean up with AI" fills the empty boxes (and a short name) from what Dash knows about the product (every word editable; the sheet works without it). Prints from the browser's own print window as exactly one page, nothing but the sheet; every photo is decoded before the print window opens.
- Where: a Photo sheet button on the Processing row's product line, the check-in window, the item window and the product window (the last two also offer Print sheet again, one tap, when a sheet is saved); a Photo sheets page under Processing > In progress, which also makes a sheet with no item at all. A sheet is saved with its item or product; the next item of the same product starts from it, photos and all. New table `inventory.PhotoSheet` (migration 0129).

## [2.276.0] - 2026-11-11

User-facing theme: **Add item with AI: dump anything, then one "Clean up with AI" (Dash Update #96).**

> **For Bill:** you asked to "just dump some text" when adding an item. Find item > Add item > **Add it with AI** now opens one screen: a big box, **Anything you know about it** (paste a web page, a model number, a sentence, a list), **Add photos** (take, drawer or files, several), and the usual boxes, which you can fill or leave empty. Press **Clean up with AI** and it fills the rest: title, brand, model, category, condition, tags, identifiers, specifications, a price to start and the retail. **What you typed in a box always wins.** Each box the AI filled has a small **AI** mark like Processing's Suggest; tap it to see what was there. Nothing to go on, or the AI fails: it says so plainly and your boxes stay as they were. What you typed in the big box and every photo are kept with the item.

### Added (#96: Add item, Clean up with AI)
- New `POST /api/inventory/add-item/clean-up/` (`add_item.clean_up`): the big box (cut at 12,000 characters), up to 4 photos and the filled boxes go to the model; the answer is cleaned to our rules (taxonomy names only, conditions, a 12 or 13 digit UPC, money) and merged so a typed box is never changed (identifiers and specifications gain only the names left out). Model: Settings > AI `SUGGEST_PRODUCT`, else Spark Contributor at low effort (reads photos; about $0.001 and 11 to 13 s a call). Every call logged in AIUsage (`inventory.add_item_ai`), failures too.
- The price to start is the AI's; our sales of similar items fill it only when the AI cannot tell (tried: a $499 mixer got $5.78 from mixer accessories, $200 earbuds got $11).
- Check-in takes several photos (`photos`): the first is the product photo, the rest are saved and listed on the check-in record with the big box text (`defaults_snapshot.add_item`: `more_photos`, `source_text`). Tags, identifiers and specifications are saved on the new product.
- One new-product screen for Copy, AI and Type it (`AddItemNewProductStep.tsx`): photos in the shared row (`PickedPhotos`: tap to turn or crop, X to take out; a drawer photo is marked used only once the item is checked in), AI marks with a way back per box, Original / AI values for all, condition and price to start carried into the check-in step. Rules in `addItemModel.ts`. 9 server tests (`test_add_item_clean_up.py`), 8 front-end tests (model and the screen).

### Fixed
- Add item check-in step: the photo preview could show as a broken image (the preview link was dropped when React re-ran the effect).
- Picked photos row (`PickedPhotos`, Add item and Ask for an update): the same broken-image fault on a local server (React's dev double run); production was not affected.

## [2.275.0] - 2026-11-11

User-facing theme: **Processing: fast, smart product search inside a manifest row (Dash Update #98).**

> **For Bill:** you said Add product / Search product was "SUPER slow and clunky". Opening a manifest row now shows likely products at once, with no typing: an exact code match first (UPC, SKU, item number), then the row's brand and title, then products close in meaning. There is a clear **Search products** box and button. The search no longer needs every word to be in the title: it looks at codes, tags, titles and meaning together, ranks them, and an extra or missing word no longer empties the list. Each result shows brand, model, UPC, category, how many sold, the average price and how many are on the shelf, and why it is listed; **Use** attaches it. Measured on ten real rows of the big Target truck (local copy, 203,827 products): a search went from about half a second (535 ms, first one 1.6 s) to 22 ms, and the likely list is ready in about 80 ms. Not verified: search by meaning from typed words could not be tried on this PC; it only runs when no word matches.

### Changed (#98: product search inside a manifest row)
- New `services/product_find.py` with `GET /api/inventory/processing-rows/<id>/likely-products/` and `GET /api/inventory/product-find/?q=&row=`: codes first, then all words, then all but one or two, ranked with rare words weighted; close in meaning fills the rest. No migration (existing trigram and vector indexes).
- `ProcessingProductFinder` replaces the old search box inside a Processing row: likely products shown at once, a Search products box and button, results with brand, model, UPC, category, sold, average price and on-shelf count. `ProductSearchAutocomplete` and its other two users are unchanged.
- Measured on order 384: search median 535 ms to 22 ms; likely list median 79 ms.

## [2.274.1] - 2026-11-11

User-facing theme: **Photo drops and Add photo: the critic-cycle fixes (Dash Update #93).**

> **For Bill:** both screens went through two critic rounds and finished at A- (from B+ and B); you stopped the cycle there. What changed: a photo saves the moment it is taken, and a failed save stays on screen as "Not saved" with Try again; From files takes several at once; tiles show the whole photo; "Used" is marked only when the form really saves and says where. The big view has Turn left, Turn right, Crop, Undo and a close button, and a turned or cropped photo keeps its place and its Used mark. In Ask for an update and Add item, tap a picked photo to turn or crop it. Two bugs were found and fixed (the drawer re-drew in a loop while loading; a retried photo was held back while the mouse was over the drawer). Not done: Receiving's own big photo viewer still looks different (four other screens share it). Five small questions for you are in the decisions file.

### Changed (#93 critic cycle: Photo drops and Add photo)
- Photo drops (`pages/photoDrops`, `components/photos`): a photo saves the moment it is taken; a failed save stays as "Not saved" with Try again; From files takes several; tiles show the whole photo; "Used" is set only when the form saves and names the place; a photo from another device waits while a hand is over the drawer.
- Big view: Turn left, Turn right, Crop, Undo, close, and Cancel once changed. A turned or cropped photo keeps its time, place and Used mark (server: `replaces` on the photo-drops API; 2 new tests; no migration).
- Ask for an update and Add item: tap a picked photo to turn or crop it. A PC with no camera is offered the drawer or files. Receiving's boxes show the whole photo ("Bill of lading", "Truck photo").
- Fixed: the drawer re-rendered in a loop while loading; a retried or edited photo was held back while the mouse was over the drawer.

## [2.274.0] - 2026-11-11

User-facing theme: **Processing: the search is always in reach, and a scan just works after Back to queue or a check-in (Dash Update #97).**

> **For Bill:** you asked that a processor never has to click or delete between items. Now: one scan bar shows on the queue, the row page and the check-in window. **Back to queue** puts the cursor in the queue search with the old words selected, so the next scan replaces them. **After a check-in** (saved or closed) the cursor goes back to the search with its words selected, so the next scan goes straight to the next item. A scan made anywhere on these screens goes to the search; a scan that lands in a price, quantity or note box is taken back out and nothing is saved. A scan that matches one row opens it (a group of rows checked in together now counts as one row, so scanning those UPCs works where it used to do nothing), and a scan that matches nothing says so in a fixed spot. Not tried with a real hand scanner or a real saved check-in: it was tested by sending keys at scanner speed. Tell me if a real scanner behaves differently.

### Changed (#97: Processing scan flow)
- One scan bar on the Processing queue, the row page and the check-in window (`ProcessingScanBar.tsx`, `ProcessingWorkspacePage.tsx`, `ProcessingCheckInDialog.tsx`). Back to queue and closing the check-in window (saved or not) put the cursor in the search with its words selected.
- New `processingScanRouting.ts`: a key typed outside a typing box goes to the search; a scanner burst that lands in a price, retail, cost, quantity, count, note or percent box is taken back out, its Enter is held, and the scan goes to the search. UPC and search boxes take scans as before.
- A scan that matches one row opens it, and rows checked in as one group count as one row. A scan that matches nothing says so in a fixed spot on the bar. Recent searches open only on a click. Front end only; 9 new tests in `processingScanFlow.test.tsx`.

## [2.273.0] - 2026-11-11

User-facing theme: **Truck Plan: never blank; every truck starts with the default plan (Dash Update #99).**

> **For Bill:** you said a truck plan "can be marked default plan but it should never be blank." Every truck now opens with a plan already filled from one store default, marked **Default plan** until someone changes it. The default until you write your own: tags start at 55% of retail; target 2 x what we paid; watch for missing and broken items and mark them the day you find them; dispute due 4 business days after delivery. To change it for every truck still on the default: open any Truck Plan and tap **Edit the default plan** (superuser only). Changing one truck's plan makes it that truck's own; "Back to the default" puts it back. "No truck plan yet" is gone from the header, the Truck Plan window and the Order window. One effect: On track now uses the 55% start for trucks with no plan of their own, so unpriced lines get an estimate where they used to show none.

### Added (#99: Truck Plan default)
- One store default plan (`AppSetting` `truck_plan_default`, read live by `services/truck_plan.py`): pricing start 55% of retail, what to watch for, the 4-business-day dispute rule. Every truck with no plan of its own shows it, marked "Default plan", on the header line, the Truck Plan window and the Order window. No migration and no data job.
- "Edit the default plan" in the Truck Plan window (superuser only; cannot be saved blank; history kept). Saving a change on a truck makes it that truck's own plan; "Back to the default" removes it. Changing the default reaches only trucks still on it.

### Changed (#99)
- The "No truck plan yet / Make the plan" state is gone. On track uses the default pricing start for trucks with no plan of their own.

## [2.272.3] - 2026-11-11

User-facing theme: **The top of Processing, the Truck Plan and Close the truck: the critic-cycle fixes (Dash Update #91).**

> **For Bill:** three screens went through your 2+1 critic cycle. Final grades: top of Processing A- (from B-), Truck Plan A (from B), Close the truck A- (from C+). What changed: the header's buttons are always in reach (the red count-down used to push Close the truck and Close PO off the screen at common widths) and a phone shows every fact; the numbers agree with each other and say which way to lean ("$X over" / "$X under", with the advice in the hover), and tapping a block leads somewhere (Left, Added and Disputed filter the list; money opens the plan; the dispute opens Close the truck). The Truck Plan reads as a plan: target first, five plain lines, fits one screen, keeps what you typed, and cannot be saved blank. Close the truck's top sentence is true for every truck, catches slips (a date in the future, an amount far over the dispute), asks once before closing with work still open, and its copied list pastes clean. One word everywhere: **dispute** (your word and B-Stock's), not "claim". A dispute past its due day now shows as missed ("Dispute day passed, $X not filed") and leaves the count-down, so you can see what was lost. Questions for you are in the decisions file: is a dispute past its day really dead, and which number goes into B-Stock (the Truck page still says 95% of the price).

### Changed (#91 critic cycle: the top of Processing, the Truck Plan, Close the truck)
- **Top of Processing** (`ProcessingWorkspaceHeader.tsx`, `truckSummaryDisplay.ts`): the order row wraps so Close the truck and Close PO stay in reach; the count-down sits on the Truck Plan line; Left uses the same per-line count as On track; percent done never passes 100; On track reads "$X over" or "$X under" with the advice in its hover; blocks lead somewhere (filters, the plan, Close the truck).
- **Truck Plan** (`TruckPlanCard.tsx`): target first, five plan rows as plain statements, sums behind one link, typing kept across close and reload, a blank plan cannot be saved, a dispute date before delivery is refused.
- **Close the truck** (`CloseTruckCard.tsx`, `services/truck_close.py`): a top sentence that is true for every truck, the dispute shown once with its sum one tap away, slips caught, one question before closing with work open, money back can be written after closing, a clean copied list. The Orders strip sits in the heading row.
- **One word, "dispute"**, in everything people read on these screens, the Orders strip and the Owner page ("Truck disputes not filed"). No code or field names changed.
- **A dispute past its due day is "missed"**: "Dispute day passed, $X not filed" on the header, apart on the Orders strip, and its own line on the Owner page; it leaves the count-down. Server rows carry `missed`.

## [2.272.2] - 2026-11-11

User-facing theme: **Processing Command Center, My numbers and the Price coach: the critic-cycle fixes (Dash Update #94).**

> **For Bill:** three screens went through your 2+1 critic cycle. Final grades: Command Center B+, My numbers A-, Price coach A- (all three started at C). What changed: a real error is fixed, the week's pace divided a no-punch day's items by other days' hours (Ashley showed 47 items an hour; her clocked days ran 17 to 20), and pace now counts only clocked days. The Command Center opens with the answer in words: the room against the goal, the room's pace, what cannot be said about people while sign-ins are shared, and who is new and climbing; while sign-ins are shared nobody is rated against the room, each person is shown against their own clocked days. "Needs a look" gives each problem its next move. My numbers leads with the person's own day as a scoreboard. The Price coach answers every typed price with a plain fact about this same product's tags near that price, says how many on the shelf are from this truck, and no longer moves the window. Both pages are faster than before. Not done: the Command Center still shows two money totals (put on the floor, and checked in) because they count different things, and it is long on a phone; the coach's wider "similar" group is still loose. Six questions for you are in the decisions file, the first being whether there is a per-person number to expect (items or dollars an hour).

### Changed (#94 critic cycle: Processing Command Center, My numbers, Price coach)
- **Command Center** opens with the answer in a few sentences (the room against its goal, its pace, what can and cannot be said about people, who is new and climbing). Fixed: the week's pace no longer divides a no-punch day's items by other days' hours (Ashley showed 47 an hour; her clocked days ran 17 to 20), for a person and for the room. While sign-ins are shared nobody is rated against the room: pace is grey and each person is shown against their own clocked days. Hours with no check-ins show no pace (never 0.0). "Needs a look" gives each problem its next move and says how many days it has run; the owner checking in a few items is not a missed punch. Phone: one short card a person. The picked day is in the address.
- **My numbers** leads with the person's own day as a scoreboard and their pace against their own clocked days; the shared sign-in note reaches the processor too; a clocked day with nothing under their name counts their hours first; tag errors say when they are already fixed; the room is one quiet line for the same day or week.
- **Price coach** answers every typed price with one plain fact about this same product's tags near it; names its group and, when the evidence is wider, gives this product's own record first and counts only the others after it (the parts add up); says how many on the shelf are from this truck; the list groups equal items with the sales always in it; the window no longer moves when the coach loads, fails or the price changes; it sits right under the price, above the store-wide estimate.

## [2.272.1] - 2026-11-11

User-facing theme: **Processing > Returns, Floor issues and Report a problem: the critic-cycle fixes (Dash Update #92).**

> **For Bill:** three screens went through your 2+1 critic cycle. Final grades: Returns B+, Floor issues B+, Report a problem A- (from B, B and B-). What changed for a processor: the line that says what just happened and where the item goes has its own fixed spot, so rows no longer jump; a second scan replaces the first, and a scan that lands in a price or scrap-reason box is refused (a real bug: a scan plus Enter could scrap an item with the tag number as its reason); Back to shelf and Scrap wait 5 seconds with Undo; the floor's reason and suggested price come in already filled. Report a problem reads the tag with the phone camera, holds its shape on a phone, says what is still needed above Send, and ends on a Sent screen with Report another. Not done, and waiting for you: a take-back after a decision is saved; plain words inside the shared Send to Restoration window. Also in this release: the Heroku build no longer caches the front-end packages (it made the last two builds slower, 174 to 182 seconds against about 147).

### Changed
- **Processing > Returns and Floor issues, and the Report a problem window (Dash Update #92, critic cycle 2+1).** Returns and Floor issues: a bar that stays at the top holds the find box and one line that says what just happened and where the item goes (it never covers a row and nothing moves); Back to shelf as is and Scrap give a few seconds to Undo before they save; a second scan replaces the first; a scan that lands in the price or scrap box is refused, never saved; the item in hand is named when it is not on the list, with "already handled" when it was; the floor's reason, what Restoration needs and the floor's price come in ready; Done shows today's count; the steps box says what each of the four buttons is for. Report a problem: the phone's camera reads the tag (digits alone work when typing); the window holds its shape from open to send at phone and desktop size; the line above Send always says what is still needed; after sending, the window shows what was sent and offers Report another; closing with a note asks once (Keep going); a new item scanned starts a clean report. The four actions, what they do, and the bad-tag trace are unchanged.
- Root `package.json`: `cacheDirectories` removed. Caching `frontend/node_modules` and `frontend-public/node_modules` made the Heroku build slower (174 s and 182 s against 142 to 157 s before), as #85 said to check; `build:deploy` (no second type check) stays.

## [2.272.0] - 2026-11-11

User-facing theme: **Register: a clearer return, from "Start a return" to a printed return receipt (Carrie's request, Dash Update #90).**

> **For Bill:** the Return button now opens four clear steps, shown on a line at the top. **1 Start a return:** four big ways in (scan an item's tag, scan their Thrift+ QR, find the member, type the ticket number); scanning works the moment the window opens. **2 The ticket:** tap what is coming back; each item asks its reason from a short list (Does not work, Broken or damaged, Missing parts, Not as described, Changed mind, Other) with a note. **3 Check:** what is coming back, why, and what the customer gets. **4 Return complete:** a clear done screen, and the return receipt prints by itself (Print again is there; a failed print never undoes the return). One return receipt per original sale; "Another return for this customer" goes to their next ticket, which gets its own. The money rules did not change. The reason shows on Processing > Returns as the "why", and in Transactions > Returns. Not built yet: sale receipts have no barcode, so "scan the receipt" is not one of the ways in (typing the ticket number works); a RETURN band on the slip and each reason on its own line need a later print server release. One thing for you to confirm: the rulebook said staff do not ask why (W1); the reason is now recorded but never decides a return, and the screen says "Any reason is fine".

### Changed
- **Register: a clearer return, from "Start a return" to a printed return receipt (Dash Update #90; Carrie and Bill 2026-11-10).** The Return window is now four steps, with a line on top that says where you are. **Start a return:** four big ways in (scan an item's tag, scan their Thrift+ QR, find the member, type the ticket number) over one box that has the cursor the moment the window opens, so a scan works with no tap; the box still finds by a date, a total, an email or words from the item. **The ticket:** the sale as the customer knows it (number, day, items, what was paid); tap or scan what is coming back, and each picked item asks why, from a short list with an optional note ("Same reason for the other N" when several of one thing came back). **Check:** each item with its reason and what the customer gets, then Confirm. **Return complete:** a big done screen that says what happened and what the customer got; **the return receipt prints by itself, one per original sale**, with Print again; a receipt that does not print is said there and never undoes the return; "Another return for this customer" goes to their next ticket, which gets its own receipt. The reason is kept on each returned line, shows as the item's why on Processing > Returns, and has a Why column in Transactions > Returns. **No money rule changed.** The member's window no longer opens by itself after a return (the done screen says it); it is one tap away.
- The return receipt goes through the print server's existing receipt route, so no print server install is needed. What a later print server release would add (a RETURN band, the reason on its own line, a barcode on sale receipts so "Scan the receipt" can work): `.ai/extended/print-server.md` § Return receipt.

### Database
- `thriftplus.0033_return_reason`: `ReturnRecord.reason` and `reason_note` (both with a database default, so code from before them still writes a return).

## [2.271.1] - 2026-11-10

User-facing theme: **Notes only: the night's decisions and the questions waiting for Bill.** Nothing changes on any Dash screen.

> **For Bill:** no screen changed and nothing was deployed (docs-only releases no longer deploy). The decisions behind the nine Processing updates, and the seven questions the subs left for you, are in `.ai/extended/processing-enhancements-decisions.md`.

### Changed
- New `.ai/extended/processing-enhancements-decisions.md` (Bill's words, decisions D1-D20, what shipped, what waits for him). `.ai/reference/owner-qa-log.md`, the plan in `.ai/reference/reports/2026-11-10-unfinished-work.md` and `.ai/context.md` brought up to date.
- `.ai/protocols/mainline_updates.md` § Roles (Bill 11-10): Mainline coordinates, marks Done on its own say and deletes a sub when its update is complete; a sub works on one update at a time; Mainline runs Fable 5.2 at Extra effort, subs at medium; no row, no work.

## [2.271.0] - 2026-11-10

User-facing theme: **Processing: a Command Center, Close the truck, and a Price coach at check-in (the three Bill asked Mainline to pick); and shipping is much faster.**

> **For Bill:** you asked for three Processing updates of my own; here they are, live. **Processing > Command Center (#87):** who did what, for a day and its week: items checked in, tag dollars, both per hour on the clock, average tag, big items ($25 and up), tag errors; the room against the day's share of the weekly goal; a "new" mark on anyone in their first 30 days. Every processor has **My numbers** (their own line). First thing it shows: nearly all check-ins are under one sign-in, so the numbers only mean something when each processor checks in as themselves. **Close the truck (#88):** one button on the top of Processing, the Order window and the Truck page: what did not come, what came broken, the claim by B-Stock's 5% rule (the same number as the header), a list to copy into B-Stock, where you record filed and money back, then Finalize. A red count-down shows on a truck whose claim is not filed, and on the Owner page's Needs you. It also fixed a real error: trucks with combined lines showed far too much missing (one Target truck read $52,748 missing; the right number is $19,144). **Price coach (#89):** under the price box at check-in, one line from our own sales: what things like this sold for, how fast, and what is still sitting. Settings > Inventory turns it off. **Shipping (#85):** the same test run that took 276 seconds takes about 61.

### Added (#87: Processing Command Center)
- **Processing Command Center (Dash Updates #87).** A read-only page in the Processing workspace: per processor, for a day and its week (Monday to that day), items checked in, tag dollars, hours on the clock, items and dollars an hour, average tag, big items ($25 and up) with their share of the dollars, tag errors traced to them and items sent to Restoration. Above the table: the room's dollars against the day's share of the weekly Processing goal and the week so far (the Dashboard's own Processing number), and the room's check-in pace. A person whose first check-in was under 30 days ago is marked **New** and shows the room's pace beside theirs. Leads and the owner see everyone (**Command Center**, under the line like Retail's); every processor has **My numbers**, the same page with only their own line. Hours are Processing punches on the time clock: with no punch the per-hour cells are blank, never guessed. No pay data. One call, `GET /api/inventory/processing-command-center/?date=&mine=` (`apps/inventory/services/processing_command_center.py`); no migration.

### Added (#88: Close the truck)
- **Processing: Close the truck (Dash Update #88).** One guided step for a truck, from the top of Processing, the Order window and the Truck page: what did not come, what came broken or damaged and what was added, each with retail; the claim, by the same rule as the top of Processing; a claim list to copy into B-Stock; "filed on" and "amount asked", then "amount back" and the date; and Close the truck (Finalized). A person files on B-Stock; Dash sends nothing. Closing changes no item. A truck with nothing to claim closes with one button.
- **A count-down for claims nobody filed**: "Dispute due in 2 days, $412 not filed" on the top of Processing, a strip on the Orders list, and "Truck claims not filed" on the Owner page's Needs you.
- Server: `services/truck_close.py`, `GET …/truck-close/`, `POST …/truck-close/{filed|not-filed|money-back|finalize}/`, `GET /inventory/orders/unfiled-claims/`; `BStockDispute.amount_asked` and `refund_received_on` (migration `inventory/0128_truck_claim`). Tests: `apps/inventory/tests/test_truck_close.py`, `closeTruckDisplay.test.ts`.

### Fixed (#88)
- **Trucks with combined lines looked far shorter than they were.** Lines combined in Processing are checked in on the first line, so the others counted as missing on the Truck page, the pallet numbers and the dispute page (one real Target truck: $52,748 missing instead of $19,144). The group's check-ins are now spread over its lines.

### Added (#89: Price coach)
- **Price coach** at the price box in Processing check-in: one plain line from our own sales, for example "9 like this sold, most at $12 to $15, in about 2 weeks. 4 priced $25 and up are still on the shelf after 90 days." Tap it for the items it rests on. A gentle note when the typed price is in a range that has mostly sat. Facts only: it never changes or blocks a price, and on an error or a slow answer it shows nothing.
- Evidence in order: the same product, then similar products, then the same category and brand; under 5 items it says "Not enough like this yet." Server: `apps/inventory/services/price_coach.py`, `GET /api/inventory/price-coach/`. No migration.
- Settings > Inventory > **Price coach at check-in** turns it off (on by default).

### Changed (#85: faster ship and deploy)
- **Tests run much faster.** In tests only, passwords use a fast hasher (`ecothrift/settings.py`, inside the tests-only block); a normal process and production keep Django's real one, proven by `apps/core/tests/test_test_only_settings.py`.
- **`scripts/dev/lean_test.py` runs its checks side by side** and has a per-ship mode, `changed`: only the server tests of the apps whose files changed against `origin/main`, the front-end tests related to the changed files, the type check, compile and the migrations check. Server tests use `pytest-xdist` when installed (new `requirements-dev.txt`, never installed by Heroku). The type check covers both front ends and reuses its last result. New: `compile`, `docs-only`. A front-end test that fails beside the other checks is run once more alone before it counts.
- **Heroku build:** no second type check (`heroku-postbuild` runs the new `build:deploy` = `vite build`), and both `node_modules` folders are cached between builds. `ship.bat` now runs the type check itself when a front end is in the release and stops before the commit on an error.
- **Docs-only releases are shipped and not deployed:** `deploy.bat` stops when nothing but docs differs from what Heroku runs (`--even-docs` overrides). `ship.md` and `deploy.md` § Project steps carry the new lean rule: per ship `lean_test.py changed`; the full suite runs nightly.
- **A worktree keeps its own test database** (`test_<name>_<worktree folder>`, set in the tests-only settings block; `ECOTHRIFT_TEST_DB` overrides): coders working side by side no longer collide in one shared test database. The main checkout keeps `test_local_shared`. The first run in a new worktree builds it (all migrations, a few minutes).
- No migration. No Dash screen changes.


## [2.270.0] - 2026-11-10

User-facing theme: **Processing Enhancements: a richer top of Processing with a Truck Plan, a photo drawer with one "Add photo" everywhere, Returns and Floor issues pages; and the menu opens on your own department.**

> **For Bill:** five updates you asked for on 11-10, live together. **Top of Processing (#81):** what we paid, the Target Price (2x paid; you can change it), what we are on track to do with "$X over / under", items, disputes against the 5% line and what the dispute is worth, delivered and dispute due. The load description opens the **Truck Plan**; the order number opens the Order window. **Photos (#82):** on your phone, avatar menu > **Photo drops** > Take photo; it is in your drawer on any computer in a few seconds. Every staff "Add photo" now offers Take photo, Photo drawer, From files. **Processing > Returns (#83):** every item a customer brings back lands here with four buttons: Price again, Back to shelf as is, Send to Restoration, Scrap. Returns nobody handled since launch show as waiting the first time. **Processing > Floor issues (#84):** "Report a bad tag" is now **Report a problem** (Today, the register header, Search, the item window): scan the tag, say what is wrong; it lands on Floor issues with the same four buttons. **Menu (#86):** someone with no remembered workspace starts in their own department (Admin > Departments > "Starts in"). Questions waiting for you are in the rows: what else belongs in the Truck Plan; 30 days for the photo drawer; the four steps; keep the old returns or start empty; the list of floor problems.

### Changed (#86: the menu starts in your department)
- **The menu opens on your own department (Dash Updates #86).** A person with no remembered workspace now starts in their department's workspace: Retail, Processing or Restoration. A register computer still opens on Retail, a person's own last choice still wins, and every workspace they could see before is still in their list. Each department has a new **Starts in** setting on Admin > Departments (a dropdown of the workspaces; Office is left on the default, Buying). `hr.Department.start_workspace` (migration `hr.0023_department_start_workspace`, filled from the department names), carried to the menu as `employee.department_start_workspace` in the sign-in and `/api/auth/me/` payloads; the order lives in `startWorkspaceId` (`frontend/src/navigation/slotCNavLayout.ts`). The phone uses the same menu, so it follows the same rule; its Home page is unchanged.

### Added (Dash Updates #82: photos)
- **Photo drops** (avatar menu, Home): every staff login has a photo drawer. Take a photo on the phone, rotate or crop it, save; it shows on any computer within a few seconds. A used photo stays, marked Used, until its owner deletes it; photos older than 30 days are removed.
- **Add photo**, one shared control (`components/photos/AddPhoto.tsx`) with the same three ways everywhere: Take photo, Photo drawer, From files. A phone lists the camera first; a computer lists the drawer first.
- Server: `core.PhotoDrop` (migration `core/0017_photo_drop`), `/api/core/photo-drops/` (mine only), `purge_photo_drops` (the same 30-day clean-up runs about once an hour when a drawer is opened, so no Scheduler job is needed).

### Changed (Dash Updates #82: photos)
- These staff screens now use Add photo: Receiving (desk and phone), Add item, Bad tag, Dash Updates report, Routines (both photo buttons), We need (Supplies), Tax exempt and the $100+ serial photo at the Register, Announcements, Blog hero, Online Sales listing photos, and Replace in the photo viewer.

### Added (#81: Processing header and Truck Plan)
- **Processing: a richer top and a Truck Plan (Dash Update #81).** The top of Processing now has three rows. The order row: the order number opens the Order window (the arrow beside it switches orders), the load description opens the Truck Plan, then Delivered and Dispute due. A Truck Plan line: the plan in one line, or "No truck plan yet" with a button (it never blocks processing). The numbers, in four groups: **Money** (Paid, Target, On track with "$X over" / "$X under"), **Items** (Total, Left, Added), **Disputes so far** (Disputed with the 5% line, Dispute worth) and **Work** (Pallet, Rate with the time). Hover a block for the sum behind it.
- **Truck Plan window** (from the load description and from the Order window): pricing start (% of retail), what to watch for, who is on it, dispute due, known issues, beside the truck's money and disputes so far. Any staff can save the plan; only a superuser can change the Target Price total (2 x Paid by default; who and when are kept).
- Server: `services/truck_plan.py`, `GET /inventory/orders/{id}/truck-summary/`, `GET/PUT …/truck-plan/`, `POST …/truck-plan/target/`; model `TruckPlan` and three `PurchaseOrder.target_price_*` fields (migration `inventory/0125_truck_plan`). Tests: `apps/inventory/tests/test_truck_plan.py` (target, on track, dispute worth with the 50-of-100 example), `truckSummaryDisplay.test.ts`.

### Changed (#81)
- The header's On shelf, Sold, Missing and Elapsed blocks are folded into the new ones (Total's hover has on shelf and sold; Pallet's hover has missing on finished pallets; Rate shows the time). Nothing was made owner-only.

### Added (#83: Returns)
- **Processing > Returns** (Dash Updates #83; Processing Enhancements, Bill 2026-11-10). A new page in the Processing menu, under "In progress": every item a customer brought back, with the simple steps and four one-tap actions, each recorded with who and when: **Price again** (new price, prints the tag, back on the shelf), **Back to shelf as is**, **Send to Restoration** (the usual request window) and **Scrap** (with a reason). When one is done the item leaves the list; Done shows what happened to each one. A scan or typed words find an item; an item in hand that is not listed can be added.
- Every Thrift+ return at the register now puts its items on that list by itself. The refund is not changed in any way. Returns already waiting (never marked handled) show there the first time the page opens; one whose item is already back in stock is recorded as handled instead.
- Shared with Floor issues (#84): `inventory.ProcessingReentry` (migration `0126_processing_reentry`), `apps/inventory/services/reentry.py`, `/api/inventory/reentries/`, and the front end's `ReentryList` and `ReentryActionPanel` (the list takes its source, return or floor, as a prop).
- A returned item stays "sold" until someone decides. Putting it back in stock moves its old sale to a new item number (the rule the register already uses when a sold tag is scanned), so the tag in hand is live again and the sale and its receipt are untouched.

### Changed (#83)
- Thrift+ > Register > Returned items says Processing decides on its Returns page; an item handled there leaves that list too, and "handled" there takes it off Returns.

### Added (#84: Floor issues)
- **Report a problem**: the old "Report a bad tag" button and dialog (`components/badTags`) extended, not copied. Scan or type the tag, pick what is wrong (the item: Broken or damaged, Missing parts, Does not work, Dirty, Other; the tag: the five that existed), optional note and photo, Send to Processing. On Today, the register header, Search, the item window and the Floor issues page.
- **Processing > Floor issues** (`/inventory/floor-issues`, under "In progress" beside Returns): the shared list from #83 with source "floor", the report's photo on the row, and the report button for an item in hand that is not on the list.
- Server: `inventory.FloorIssue` (migration `0127_floor_issue`), `services/floor_issues.py`, `/api/inventory/floor-issues/`; `stocktake/0009_bad_tag_found_on_floor` (one new "found where" choice). A tag problem still writes its bad-tag trace and PR Fix-it row; closing either side closes the other.
- **A floor report does not change the item's status** (decision D20): the open "back in Processing" row is the marker, so pallet and truck counts and disputes are not touched.

### Fixed
- Five files used a dash character the wording test forbids (`SalesOverviewSection`, `LiveLotsPage`, `SchedulePage` and two tests); `noDashes.test.ts` passes again.

## [2.269.3] - 2026-11-10

User-facing theme: **Housekeeping: old plans cleared out, one list of open work.** Nothing changes on any Dash screen.

> **For Bill:** no screen changed. The 62 archived plan files left the project (they are off site in `!archive/ecothrift-dashboard/`), everything started and not finished is in one list with a draft plan, and your question log, the Retail and Buying end goals and today's audit are now backed up on GitHub. Heroku has the nine shared AI key names, including the new OpenAI one.

### Changed
- `.ai/initiatives/_archived/` (62 files) removed; the index points at the off-site archive. `.ai/context.md` Active work opens with the 2026-11-10 direction (Dash Updates becomes the only list; Retail and Buying only).
- New in `.ai/`: `reference/reports/2026-11-10-dash-audit.md`, `reference/reports/2026-11-10-unfinished-work.md` (the one list, the clean-up record, draft plan v2), `reference/owner-qa-log.md`, `reference/end-goals/` (Retail, Buying; drafts), `reference/buying-auctions-mvp/auction-detail-spec.md`, `extended/cash-drops-decisions.md`, `extended/critic-fix-cycle.md`, `protocols/critic-cycle.md`, `initiatives/contractor_agreements.md`.
- House standards: T86 (house keys, D24) and T87 (the nine AI key names on Heroku; four were missing, Heroku release v617) done; T88 (partner links) recorded, blocked on T67. `extended/development.md` Environment Variables carries the house-keys note.
- No code, no migration.

## [2.269.2] - 2026-11-10

User-facing theme: **A save no longer fails with "status code 499".**

> **For Bill:** saving a product (and any other save) sometimes failed with a red "Request failed with status code 499". The save never reached Dash; pressing Save again worked. That no longer happens.

### Fixed
- `Procfile`: gunicorn `--keep-alive 95`. Heroku's router (Router 2.0) keeps connections to the dyno open for 90 seconds; gunicorn's gthread worker closed an idle one after 2 seconds, so a request with a body (PATCH, POST) sometimes went out on a connection gunicorn had just closed. The router answered 499 (logged as H28, service about 5 ms) and the app never saw the request. Reads were retried by the router, so only saves showed it. 95 is Heroku's own setting for gunicorn (their `python-getting-started` config): the router now closes idle connections first.

## [2.269.1] - 2026-11-09

User-facing theme: **A Thrift+ member's name opens their Member window in more places.**

> **For Bill:** click a member's name to open their window (ThriftBucks, credit, trips, Make it right) from the register's member card, the Return window (the member found and the receipt's "For ..."), the Transactions window, the Users page member drawer, the staff app's Finalize card, and the Thrift+ Members tab ("Open member window").

### Added
- `components/thriftplus/MemberName.tsx`: a member's name as a link to their Member window; plain text where no window can open.
- Used in: `MemberCard` (register member dialog and /pos/members), `ReturnWindow` and `ReturnsSummaryStep`, `TransactionsWindow`, `MemberDrawer` (Users page), `finalizePeople` (staff app; the staff app now has the object window), and an "Open member window" button on the Thrift+ Members tab.
- Not linked yet: the suspended-sale tab (it resumes the sale) and the late returns list (no person on its rows).

## [2.269.0] - 2026-11-09

User-facing theme: **Thrift+: Fix a price on any sale (owner), and Make it right on the member window.**

> **For Bill:** open the sale (Transactions, or the member's trip) and tap **Fix a price**: pick the line, type the right price for one, and it shows "Juan gets $21.94 Thrift+ credit ($20.50 + $1.44 tax)" before Save. Members get Thrift+ credit; anyone else cash or a card refund (you hand it over; Dash records it). The sales and sales tax reports count it with returns, on the day you fix it. On a member's window, **Make it right** gives or takes Thrift+ credit or ThriftBucks; only you can set a ThriftBucks use-by date (up to 90 days) or Undo an adjustment. In Transactions, the member's name now opens their window.

### Added
- `PriceFix` (`thriftplus/0032`, with `LedgerEntry.use_by`) and `apps/thriftplus/services/price_fix.py`: the difference between the rung and the right unit price, in the share the line was paid, at 100% (money + tax; ThriftBucks used on it back in the same share; ThriftBucks the item earned stay). One per line; a returned line can't be fixed; `returns.refund_parts` returns a fixed line on its fixed price. `POST /api/thriftplus/price-fix/` (owner only: `thriftplus:owner` or superuser; without `confirm` it only works it out). Rulebook W16.
- Reports: `sales_numbers.by_day` / `for_carts` and the Transactions block count price fixes with returns (pre-tax and ThriftBucks back off item sales, tax refunded); the sales tax report adds them to its Thrift+ returns block (`price_fixes` count and amounts) on the day fixed.
- Sale window: **Fix a price** (owner) with the result before Save, a Price fixes section and "Price fixed" in its history (`PriceFixDialog.tsx`, `sale_card.price_fixes`).
- Member window: **Make it right** (managers and the owner; cashiers see "ask a manager") opens the member's money with Give or take. Owner only: a use-by date on ThriftBucks given (today to 90 days; `lots`, `expire_lots`, `owed_bucks` and expired-income days read it) and **Undo** on an adjustment (`POST accounts/<id>/undo/`, writes the reversing row).
- Transactions: the Thrift+ member's name opens their window (`thrift_row.person_id`).
- Tests: `apps/thriftplus/tests/test_price_fix.py` (5).

## [2.268.2] - 2026-11-09

User-facing theme: **Preprocessing: AI Cleanup no longer dies every few minutes while you watch it.**

> **For Bill:** a long AI Cleanup (like the 1,252-line Walmart truck) kept stalling and saying "picked up again 2x after a server restart". The page itself was causing it: it checked progress every 2 seconds, and the server restarts a worker after 500 requests, which killed the job. Now the page checks every 5 seconds, workers restart after 2,000 requests, and a job that does die is picked up in about 90 seconds instead of over 3 minutes. The product standard count is for the whole order (1248/1252), not just since the last restart.

### Fixed
- `apps/inventory/services/ai_cleanup_job.py`: `_Beat` (was `_FinishBeat`) beats the heartbeat every 30 s for the whole life of the job thread, not just the finish; `STALE_SECONDS` is now 90 (was 195, which had to outlast a 150 s model call). `standard_total` / `standard_rows` count the whole order, so a restart no longer shows "471/475".
- `WebAiCleanupPanel.tsx`: polls every 5 s (was 2 s).
- `Procfile`: gunicorn `--max-requests 2000 --max-requests-jitter 200` (was 500 / 50). Each recycle kills that worker's job threads; on 11-09 the worker recycled about every 8 minutes with one Preprocessing page open. Memory is about 330 MB of 512 MB.

## [2.268.1] - 2026-11-09

User-facing theme: **Preprocessing: AI Cleanup shows its finishing steps, and a long finish is never restarted by mistake.**

> **For Bill:** after the last line is cleaned, the AI Cleanup box now says "All lines cleaned. Finishing 1 of 2: product standard (504/1252 lines)", then "Finishing 2 of 2: matching lines to products", with its own progress bar. Final Decisions opens when that is done. The "~0s left" that looked stuck is gone.

### Fixed
- `apps/inventory/services/ai_cleanup_job.py`: the job records a `phase` (`cleaning`, `standard`, `matching`) and the product standard's `standard_total` / `standard_rows` / `standard_failed`. While the finishing steps run (product standard, then `complete_ai_cleanup` matching), a side thread (`_FinishBeat`) beats the heartbeat every 30 s, so a match step longer than the 195 s stale limit is no longer taken for a dead job and started again (WLMRT-O8T-R7L5, 11-09: "picked up again 1x"). Test: `test_matching_runs_as_its_own_phase_and_the_heartbeat_keeps_beating`.
- `WebAiCleanupPanel.tsx`: shows the finishing step and its progress; rows/s and time left only while lines are being cleaned.

## [2.268.0] - 2026-11-06

User-facing theme: **Buying: the auction list rebuilt (step 1 of the buying rebuild); old buying pages under Legacy.**

> **For Bill:** **Buying → Auctions** now lists every live lot with **Your max** (the most to bid at 20% landed) and the **profit at your max** from what the seller's past trucks really sold in 90 days. Ending soon first; lots already over your max sit at the bottom. Get manifest is one tap on the row. The old list, Today's best, Watchlist and Report cards are under **Legacy** in the sidebar.

### Added
- `GET /api/buying/live-lots/` (`services/live_lots.py`) and the new `/buying/auctions` page (`LiveLotsPage.tsx`): live lots (listed in the last 3 h), brings in from the newest recovery fit, your max at 20% landed, where the price stands, profit at max with its multiple; sorts Ending soon / Best x / Most profit; contract lots apart; clean titles. Tests: `apps/buying/tests/test_live_lots.py`, `LiveLotsPage.test.tsx`. Critic cycle: 3 rounds (trail in `workspace/critic/auctions-list/`).

### Changed
- Buying sidebar (Bill 2026-11-06): Auctions (rebuilt) and Estimate Profit on top with the intake tools (Vendors, Orders, Preprocessing); pages not yet rebuilt (Today's best, Auctions (old) at `/buying/auctions-old`, Watchlist, Report cards) under a "Legacy" caption. Nothing is hidden; every page still opens.

## [2.267.0] - 2026-11-05

User-facing theme: **Retail redesign: returns on the Register (#71), Transactions with returns (#72) and Cash Drops part 1 (#70); receipt numbers use the store's date.**

### Changed (Retail redesign phase 1, Dash Update #71: Register with returns)
- **Returns are on the Register.** A **Return** button sits first in the Register's header (any drawer state) and opens the Return window: find the receipt, tick the items, summary, Confirm, then the member's window opens. Same rules as before: the 3 days, AS IS and the Settings rules, 80% back as Thrift+ credit, ThriftBucks taken back and given back, a manager's own PIN and a reason past the 3 days (a mark against Retail), the training register writes nothing. The window keeps one height on every step.
- Owner page: "Late returns taken" opens Transactions → Returns, late only; "Returned items waiting for staff" opens Thrift+ → Register, where they are handled.

### Changed (Retail redesign phase 2, Dash Update #72: Transactions with returns)
- **Transactions has two tabs: Checkouts and Returns.** Returns lists every Thrift+ return on the day it came back (item, member, credit, who took it), with the same search, dates and cashier filters, and "Late returns only". Late ones carry a Late chip; managers also see why, the cashier it counts against and who allowed it. A row opens its sale. It replaces the managers' Late returns list.

### Changed (Retail redesign phase 3, Dash Update #70: Cash Drops, first part)
- **Cash Drops** (was Cash, Retail → Managers) shows where the day's cash ends up: the **cash drop box** (every envelope waiting for the bank, each with its bills, to check at the deposit), the safe, the **office drawer** (a recount) and the bank history.
- **Cover:** the person stepping in ticks that they take the drawer while they cover. When the cashier taps Back they see the cash sales, drops and paid in / out made meanwhile, count the bills and coins that changed, and tap **Accept the drawer** (logged on the drawer).
- **Handover:** the count can include the coins too (or skip them, as before).

### Removed
- The Returns page and its Retail menu item. `/pos/returns` opens the Register's Return window (`?practice=1` the test terminal's).
- The register's old one-line return dialog (unused since 2026-10-20) and its two frontend API calls.
- Cash page: the free-hand Draw and Return buttons (they let the office drawer's bills drift from its total), the bank transaction Edit and Delete, and the dead "new bank transaction" form.

### Fixed
- Receipt numbers carry the store's date: after 6 PM they had tomorrow's (the server's clock is UTC), so a ticket's short number found nothing in the evening. Numbers already printed keep theirs.
- Returns: finding by a date lists the whole day (up to 100 tickets, was 30, so morning sales were out of reach) and says when it stops there.

## [2.266.0] - 2026-11-05

User-facing theme: **Buying: AI routing (Dash Update #78): no AI in the estimate, Spark for volume mapping, a monthly Opus review of the misses.**

> **For Bill:** the estimate stays instant table math with no AI. Manifest category mapping now runs on Spark Contributor (cheap). Once a month, when new trucks have been scored, Opus 5.5 reads the misses and writes a short review with any proposed rate changes, at the bottom of **How good is it?** It is advice only and never changes a rate.

### Added
- `MissReview` (`buying/0041`) and `services/miss_review.py`: the monthly miss review (purpose `BUYING_MISS_REVIEW`, Opus 5.5 medium), run at the end of `compute_daily_category_stats` only when 28+ days have passed and the fit shows something new; forced tool output, at most 5 proposals, stored with its cost; a failed call is stored and tried the next night. `GET /api/buying/estimate-scores/` carries `review`. Tests: `apps/buying/tests/test_ai_routing.py` (also a guard that Estimate Profit and the lightweight valuation make no AI call).
- The review block at the bottom of "How good is it?" (`EstimateScores.tsx` + test).

### Changed
- `buying/0042`: KEY_MAPPING, CATEGORY_AI and TITLE_CATEGORY_ESTIMATE move to Spark Contributor at low effort where no model was picked (all three were blank in prod, on the env fallback gemini-3.5-flash-lite); labels say "volume: Spark". Spark measured on KEY_MAPPING: 6-11 s a batch, 40 of 50 keys matching the stored mapping.

## [2.265.2] - 2026-11-05

User-facing theme: **Staff mobile app scope written down (Dash Update #68).**

### Docs
- Staff mobile app scope (Dash Update #68): every workspace app's bottom buttons, More, desk-only pages and the build order, in `.ai/extended/mobile-app-decisions.md` (with the #66 decisions it builds on). Page for Bill: https://claude.ai/artifact/BRmz1MVxkiCAdJem5A9iMt . No app change.

## [2.265.1] - 2026-11-05

User-facing theme: **Side-menu links light up again on HR and Studios pages (Dash Update #69).**

> **For staff:** Applicants, Interviews, Onboarding, Check-ins, Payroll deductions, Emails, Jobs and Social Studio now show as the page you are on, and their addresses no longer carry extra words.

### Fixed
- Eight menu entries kept their search words in the link's query field, so each link opened with a junk `?query` and never showed as active. Search words now have their own field (`keywords`); the link query is `query` (Quick reprice, Customers). A new test opens every catalog link and checks it lights up and has no spaces in its address.

## [2.265.0] - 2026-11-05

User-facing theme: **Buying: Estimate Profit scored against what our trucks really sold (Dash Update #77).**

> **For Bill:** Estimate Profit now says what a lot brings in during its **first 90 days of selling**, from what this seller's past trucks really sold (unsold and missing counted as zero), and how far off that has been: "Blind test on 8 Target trucks: usually off 7.3 points of retail". Tap **How good is it?** to see each past truck (e.g. PO 318: sold 36.2% in 90 days, blind estimate 24.6%).

### Added
- `services/recovery_fit.py`, `RecoveryFit` and `EstimateLog` (`buying/0040`): 90-day recovery per seller and seller category from 2026 POs, a blind leave-one-truck-out score of every scored truck, fitted nightly at the end of `compute_daily_category_stats` (and `manage.py fit_recovery_rates [--dry-run]`). Flags per truck: sold dollars with no manifest row, $0-retail rows. Every estimate is saved and gets a forward score once its lot becomes a PO and sells 90 days. `GET /api/buying/estimate-scores/?seller=` (staff). Tests: `apps/buying/tests/test_recovery_fit.py`.
- "How good is it?" on each Estimate Profit result (`components/buying/EstimateScores.tsx` + test): the blind test, each scored truck with its flags, seller categories, the last fit on the same trucks, the forward test.

### Changed
- Estimate Profit reads the newest fit (switch `buying_estimate_rates`: `recovery` default, `sold` = the #73 sold-items rates, to be removed next buying ship). Its "How sure" line is the blind test in points and in dollars on the lot. Local copy: Target blind median miss 7.3 points on 8 trucks (A3's 4.9 used sold-to-date on mixed ages).

## [2.264.0] - 2026-11-05

User-facing theme: **The menus are sorted by position: Retail, Facilities and HR, and the avatar menu is Home (Bill, 2026-11-04; Dash Update #67, Mobile app step 2).**

> **For staff:** Cashier is now **Retail** (key 4): Register (was Terminal), Transactions, Customers, and the floor's pages too: Search, Run count, Review, Tag errors, Quick reprice. Manager pages sit under a line, captioned Managers, in every workspace. **HR** (key 0) is for everyone: your Requests, Schedule and Profile. **Supplies** moved to the new **Facilities** (key 8). Your avatar menu is the Home list: Store, Today, Schedule, Profile, Requests, Messages. "My day" is now called "Today" everywhere. Nothing you could open before is gone, and old links still work.

### Changed
- Workspaces (keys): 1 Buying, 2 Processing, 3 Restoration, 4 Retail (was Cashier), 5 Online Sales, 6 Deliveries, 7 Studios, 8 Facilities (new: Supplies, Keys), 9 Admin (Owner page, Approvals, Contractors, Routines, Settings), 0 HR (replaces People: My HR for everyone, HR Admin for managers, now also Departments, Shifts, Time & payroll and, for the owner, HR documents).
- Inventory is no longer a workspace: its pages are shortcuts in Retail (Search also in Processing and Restoration) and keep the Inventory permission dial. PR Fix-it is off the menu (its address still opens); its Quick reprice tab is a Retail link.
- Retail (Bill): Register (was Terminal), Transactions, Customers (the Users page's Members tab), then Returns, Drawers, Thrift+ Staff and Quick reprice until they fold into Register and Cash Drops; managers: Command Center (from Admin), Cash Drops (was Cash; same page until its redesign), POS setup, Thrift+, Inventories. The owner's "Requests" in Admin is named Approvals.
- Every workspace draws its manager pages after a line under a "Managers" caption (HR's is "HR Admin"); Studios' Label Studio, Floorplans, Announcements and Blog studio and Facilities' Keys sit there.
- Avatar menu: Store, Today, Schedule, Profile, Requests, Messages, then Dash Updates and Ask for an update, then Owner (owner only). HR and Supplies left it (both are in the side menu for everyone).
- Permissions page dial names: Cashier → Retail, People → HR (same ids and grants).
- "My day" is "Today" everywhere: the Dashboard tab, the phone button and the avatar menu.
- Saved workspaces move over: Inventory → Retail, People → HR.

## [2.263.0] - 2026-11-05

User-facing theme: **Schedule much better (clear a week, green bars for every department, hours that show who is on track; Dash #74) and the desktop Weekly Sales card rebuilt (12/36-week trend back to Jan 1, Today first, $5K gridlines).**

> **For managers:** **Clear week** (top right, beside Copy last week) empties the week shown once you type *clear*. Every department now shows its shifts as green bars, like Retail. **Hours** shows the week's plan on top and, under it, hours worked of the hours planned so far: a green check is on track, an amber number is how far behind (−) or ahead (+).

### Added
- `POST /api/hr/schedule/clear-week/ {start}` (Manager+): removes every scheduled shift Monday to Sunday of that week; call-ins (they lose only the link to the shift), requests and clock times stay. Schedule page: **Clear week** button with a type-*clear*-to-confirm dialog (no browser confirm). Tests in `apps/hr/tests/test_schedule.py`, `SchedulePage.test.tsx`.

### Changed
- Schedule lean pass (Bill, 2026-11-05: "bloated", "busy, smooshed"):
  - One table for every department, with the day names once at the top. They stick to the top of the page and slide with the days.
  - No scrollbars and no inner scroll box. The normal mouse wheel over the days steps one day per notch; over the names, or past the first or last day, the page scrolls. ‹ › arrows step a day, and **Today** puts today at the far left.
  - Each department is a shaded band that carries its coverage: a full-width strip on the bars' timeline, grey where nobody is on, with words only on a short day or Closed.
  - Thin lines between days. Weekends shaded; today is a green outline with a green pill on its name (no fill).
  - Bars sit on white with the full times inside, or just beside a short shift. A called-in shift is a red bar. Bar-end grips show on the hovered day. The clocked line is faint when on plan.
  - Hours are three labelled columns, **Worked | Due | Week**, in a muted band, on desk and phone. Worked is green on track and amber when off.
  - Call-ins show as a small count beside the name.
  - On the phone the week tools fold into **Week tools**.
- Schedule round 2 (Bill, 2026-11-05):
  - One sideways scroll for every department across this week and next. Names and hours stay put, the week buttons land on a Monday, and the header, hours and week buttons follow once next Monday is reached.
  - Saturday and Sunday are shaded, with a line before each Monday. Coverage rows are their own band.
  - Days are wider, with each shift's times inside its bar in bigger type.
  - Dragged times turn orange and wait for **Save** / **Cancel**, so several can be changed at once.
  - A call-in keeps the shift's bar, with a red line under it and the reason on hover. Call-in counts moved under the name; the Call-ins column is gone.
  - "Worked of planned so far" counts today through now on both sides.
- Schedule: every department draws its shifts as the green timeline bars Retail uses; the flexible "only what differs from usual" chips and the usual-week line under each name (Dash Updates #55) are gone. Call-ins, notes, request marks, the purple clock line, drag-to-edit and coverage rows stay (only Retail flags gaps). Each shift's times sit on one line just above its bar, so they are never cut off; phone rows show first name and last initial. Coverage: a count that changes over its span reads as a range ("2-3 on 9-5"), several gaps as a count ("1 only ×2", the hover lists them).
- Schedule **Planned · worked** column (was Hrs): planned for the week; under it worked of planned so far (today counted in whole quarter hours) with a green check within half an hour or the amber difference; the hover says it in full with where the week ends at this pace (`hoursPace` in `scheduleLayout.ts`).
- Desktop Weekly Sales card (`SalesOverviewSection.tsx`): one title line like the department cards; **Today** big with **Last <same weekday>** beside it and today's Returns and Thrift+ with it; **This week** with **Last wk to date** in the same shape, smaller; **Rolling 7 days** and **Weekly goal** side by side. Rolling 7 is decorated by the goal (gold with a trophy at or over, green from 80%, red under 80%); hovering it shows "% of goal" inside the box. The goal box is the plain reference (click opens the goal dialog). On a wide card (1920) the week line shares a row with the two boxes, and Returns / Thrift+ sit in today's row over them. Phone dashboard unchanged.
- Trend chart: 12 weeks by default, **36 wk** zoom, scroll back to 2026-01-01 with ‹ › (4 weeks), **Now**, and the mouse wheel (a week a notch); gridlines every $5K ($0, $5K ... labels); a legend under the chart replaces the in-chart goal label; on desktop the dates are evenly spaced (goal-crossing points no longer widen their week), no week shading, no gold glow. `apps/pos/services/dashboard_metrics.py`: `daily_history` since 2026-01-01 (older days cached 6 h) and `last_week_to_date`.
- Tests: `SalesOverviewSection.test.tsx` (layout, the three Rolling 7 tones, the hover, ‹ / Now / wheel, 36 wk). Critic cycle 5 + 2: 7 rounds, B+ to A (trail in `workspace/critic/sales-card/`).

## [2.262.0] - 2026-11-05

User-facing theme: **Thrift+ no longer crashes when Chrome translates it, and staff can finish a stuck online join in the store (Dash #80, #79); Buying: Get manifest on any live lot (Dash #76) and the price-slip fix as a Request.**

> **For staff:** a customer whose Thrift+ app won't let them finish joining: open them in the Thrift+ Staff app's **Find**, tap **Edit name or phone** and read their mobile number back to them, then **Finish here: their selfie and I agree** and hand them the store phone. They take their own selfie and tap I agree themselves; never tap it for them. No ID check.
>
> **For Bill:** on an auction with no manifest, tap **Get manifest**. With your B-Stock login on, the rows arrive in about a minute. If it is off, tap **Connect B-Stock**, then your Send to Eco-Thrift bookmark on B-Stock: that is the only tap (no more "Send?").

### Added
- #79: **Finish here** on a person's sheet in the Thrift+ Staff app (J8, J13, J19): a stuck join on their own phone with both names and a confirmed phone is finished on the store phone with the customer's own selfie and their own tap on I agree (no ID check, never an Assisted join). `members.finish_in_store`, `POST /api/thriftplus/people/<id>/finish-in-store/` (logged `finished_in_store`), `finalize/StoreFinish.tsx`. Edit name or phone now also confirms a number already on file that was never confirmed, when staff type it again; the customer's selfie is always taken new on this screen. The register's not-finished words point staff to it. Tests: `apps/thriftplus/tests/test_finish_in_store.py`, `FinalizeThriftPlusPage.test.tsx`.
- `ManifestRequest` (`buying/0039`, also `ManifestPullJob.kind` shortlist / requests, with a database default) and `GET`/`POST /api/buying/auctions/{id}/manifest-request/` (superuser) in `services/manifest_requests.py`. Requested lots skip the 36 h window, freshness and retry wait, never the hard checks; refused with the reason otherwise. Every running pull takes waiting requests before its own list. The tap, a login hand-over, a job ending `done` and the 10-minute `pull_shortlist_manifests` (backstop) start a requests job off the request thread; a silent requests job is taken over after 3 minutes. Tests: `apps/buying/tests/test_manifest_requests.py`.
- One ceiling for every signed-in manifest pull: kill switch, #75's back-off (a 429 on the manifest host now starts it), and `buying_manifest_calls_per_hour` (200) / `buying_manifest_calls_per_day` (600) from `ManifestPullLog.api_calls`. Waiting requests say why.
- Auction page (no-manifest card, superuser): **Get manifest** and one line (waiting for the login with **Connect B-Stock** / paused, why / pulling / failed, reason + Retry); the rows load in place. `components/buying/ManifestRequestLine.tsx` + test.
- Request kind `buying.fix_price_slip` (`apps/buying/approval_kinds.py`, Dash #75 follow-up): the slip plan is frozen at staging, applies only where the price still equals the old value, with an undo.

### Changed
- B-Stock login hand-off (`/routines/bstock-login`): sends by itself for the signed-in owner, then closes or shows the page he came from. Stated cost: any page opening that link with a B-Stock login could swap in that login (it only changes whose account pulls manifests). No password is stored; the app never signs in to B-Stock.

### Fixed
- Edit name or phone in the Thrift+ Staff app: saving only a name sent a blank phone, which removed the number on file (the form says "Leave blank to keep it"). Blank now keeps it.
- #80: the member app (/scan) and the Staff app crashed ("Something went wrong" / "Algo salió mal") when Chrome translated the page: tapping Send my code on Add your mobile number swapped the button's words for a spinner and React lost the translated text node (`removeChild` NotFoundError; 7 crashes for one member on 11-05). A guard in `frontend/src/utils/translateGuard.ts`, installed before the first render, makes `removeChild` and `insertBefore` forgiving of nodes the translator moved; translation stays on. Words that swap with a spinner or a button are wrapped in a `<span>` (member app Primary, Finish joining, Account buttons, the code step's resend line; Finalize, Assisted join and the person sheet), so no translated words are left behind. Test: `translateGuard.test.tsx` reproduces the crash without the guard.

## [2.261.0] - 2026-11-05

User-facing theme: **Buying: Estimate Profit for a B-Stock lot (Dash Update #73, ship 1); real Buy Now prices, lots that really are open, and a safe quick check of B-Stock (Dash Update #75); print server 1.9.13 starts on any PC.**

> **For Bill:** open **Buying → Estimate Profit**, paste a B-Stock lot link (or drop its manifest CSV anywhere on the page) and tap **Estimate**. You get brings in (low / likely / high), profit, and the most to bid at 20% and 23% landed. Auctions now show the real Buy Now price while it is live, and ended lots close on their own.

### Added
- `apps/buying/services/estimate_profit.py` and `POST /api/buying/estimate-profit/` (staff; multipart `link`, `file`, `seller`, `price`, `freight`, `close_date`; read-only). **Rates (Bill 11-05):** per seller + seller category, sum(sale price) / sum(retail) over every sold item linked to a manifest row (sold_for > 0, retail $0.01-$9,999), band x0.7 / x1.3; under 5 sold items uses the seller's average ("weak estimate" over 30% of retail); a seller with under 50 sold items gets "not yet" (Wayfair today). Whole truck with no manifest = retail x the seller's average ("wide range"). Seller from the lot link, else the CSV's columns (TCIN Target, ASIN/LPN Amazon, HMD Home Depot, Inventory Source/Warehouse Walmart), else the Seller box. Target season rule (Halloween / Christmas, hand-set, shelf date = close + 21 days) and the missing-pieces rule (likely = low rate). Landed = price + 5% fee + freight (typed, else the shipping formula with the city at the end of the title; says why when none); bid up to `(retail x pct - freight) / 1.05` at 20% and 23%. Measured on the 8 Apr-Jul Target trucks (`workspace/b73/loo_sold.py`): median 15.7 points of retail above sold-so-far, worst 29.7, shown on every Target result. Also: a stored manifest more than 25% off B-Stock's retail is set aside (whole truck, warning); an ended lot's last bid is never the price; very high retail a pallet greys the numbers ("check retail"). Tests: `apps/buying/tests/test_estimate_profit.py`.
- Page `/buying/estimate` (**Buying → Estimate Profit**): link, CSV drop (anywhere on the page), Seller, price and freight; tags, four headline numbers, how sure, Cost, Rules used, Your number (saves to the lot's "your revenue", `revenue_override`, admins), by seller category (folded). Test: `EstimateProfitPage.test.tsx`. Critic cycle: 7 rounds, C+ to A (trail in `workspace/critic/estimate-profit/`).
- Safe B-Stock calls: kill switch (`buying_bstock_calls_off`), cap per hour (`buying_bstock_calls_per_hour`, 300), back-off on a 429 or 403 (5 min doubling to 2 h, no retry in place), one background call at a time with a random 4-12 s gap, and a call log with daily totals (`GET /api/buying/bstock-calls/`, `manage.py bstock_calls`). The hourly sweep now searches sellers one after another instead of all at once.
- `manage.py bstock_quick_check`: one public search of every seller, newest first (about 2 calls), plus one state call for watched lots. Heroku Scheduler every 10 minutes with `--burst` (**add the line at deploy**): from :00 to :04 and :30 to :34, when most lots go live, it checks every 60-90 s, so new and Buy Now lots show within 1-2 minutes; at other times once per 10 minutes. About $5 a month of dyno time; no always-on worker.
- `Auction.last_listed_at` (written only by search results) and `Auction.buy_now_ends_at` (migration `buying/0038`, also seeds the two settings).

### Fixed
- B-Stock prices of $10,000 or more were stored at 1/100 (a $10,750 Buy Now read $107.50): B-Stock sends whole dollars, never cents. `fix_bstock_price_slip` (dry run by default) repairs the history: 23 lots, 74 price snapshots on prod (11-05); apply only as an approved Dash request.
- Lots no longer stay "open" forever: an ended lot (end time over an hour ago) closes after every sweep; auction state's closed / canceled are read. The first sweep after deploy closes the ~7,500 stale ones.
- Buy Now: read from B-Stock's `buyNow` flag and window (`buyNowEndTime`); while the window is open the shown price is the Buy Now price, not a bid. The auction page shows "Buy now $X until 3:00 PM" only while it is live, and "Listed on B-Stock: N min ago / No longer listed".
- Print server 1.9.13: the build packs `mfc140u.dll` (the MFC runtime `win32ui` needs), so PCs without the Visual C++ runtime no longer crash on start ("DLL load failed while importing win32ui", register 2, 11-05). Already published on S3 and the Settings download on 11-05.

## [2.260.1] - 2026-11-04

User-facing theme: **The sidebar logo has room to breathe (Bill, 2026-11-04).**

### Changed
- Sidebar logo a little smaller (art 48px tall in the 64px block, 8px above and below; it was 53px); header height unchanged.

## [2.260.0] - 2026-11-04

User-facing theme: **Contractor agreements and documents to sign in Dash (e-sign), and a tidier Dash Updates list (Bill, 2026-11-04; Dash Updates #21, #62).**

> **For staff:** documents sent to you to sign now show at the top of **HR → Requests** under **Documents to sign**. Tap **Read and sign**; once everyone has signed, the **Signed copy** is there too.

### Added
- Host adapter `apps/core/esign_host.py` (`ESIGN_HOST_ADAPTER`): the owner is the superuser alone; signers are current staff logins (active, employee record not ended); mail through the store's mailbox (`apps.hiring.emails`); private files under `documents/esign/`; links on `https://STAFF_DASHBOARD_HOST` (or `ESIGN_PUBLIC_BASE_URL`); kinds Contractor agreement, Handbook, Policy, Onboarding, Agreement, Other; in-app signing at `/hr/sign/<party>`. Tests: `apps/core/tests/test_esign_host.py`.
- `apps.esign` in `INSTALLED_APPS`, `/api/esign/` routes, `pypdf` in requirements; `manage.py purge_esign` (daily: purges documents whose 90-day delete wait is over).
- **Contractors** (`/admin/contractors`, owner only, on the Owner page's links): contractor agreements from a versioned template; the contractor signs by an emailed single-use link (no Dash account), the owner countersigns ("Countersign now"); optional W-9 upload (owner-only download); Record notice (ends 14 days out); templates, purge log.
- **HR → Requests → Documents** (owner): send documents to staff (one person, or Send to everyone), templates, uploaded PDFs with placed boxes, purge log. **Documents to sign** on HR → Requests for everyone (English and Spanish).
- Owner pages adapted from Dark Horse's (`frontend/src/pages/esign/`); `@/` alias (Vite and tsconfig) and `src/services/api.ts`, the seam the shared client imports.
- The owner pages use the package's own calls: `requires_w9` on create, `downloadW9`, and Send's `emailed`. The sender sees the private link only when the email did not go; when it went, no link is shown.

> **For the owner:** Dash Updates says **Parked** instead of On hold, Done shows only the last 3 (Show all for the rest), and an update's panel has **Delete**, which asks first and removes it for good.

### Changed
- Dash Updates: "On hold" reads "Parked" (English and Spanish; the stored status stays `hold`); Done shows the last 3.

### Added
- Dash Updates: the owner can delete an update with its notes and screenshots (`DELETE /api/core/dash-fixes/<id>/`, superuser only; the line closes up). Asks on the page first.

## [2.259.1] - 2026-11-04

User-facing theme: **Schedule hover shows the clocked times, and a bigger sidebar logo (Bill, 2026-11-04).**

> **For staff:** On the Schedule, point at a shift bar or the purple line under it and the clocked times pop up at once ("Clocked 8:55 am-3:10 pm"). The bar already shows the scheduled times. The Eco-Thrift logo at the top of the side menu is bigger; the header is the same height.

### Changed
- Schedule: the shift bar's hover (it was the browser's slow tooltip with the scheduled times) and the clock line's hover both show the day's clocked times, with no delay; no clock-in that day, no hover.
- Sidebar logo: drawn taller with the PNG's clear bands cropped, so the art fills the 64px block (about 53px tall instead of 32); side padding halved. Header height unchanged.

## [2.259.0] - 2026-11-04

User-facing theme: **Tags print retail again after a check-in quantity change, and Wi-Fi clock-in turns on from the Staff app (Bill, 2026-11-04; Dash Updates #65, #63).**

> **For staff:** If you raised the quantity on a check-in after the first units printed, the extra tags left off "Retail $x". New tags print it again. Units already on the shelf are fixed too: reprint a tag that is missing its retail from Inventory search.

### Fixed
- Units added by a check-in edit (raising the quantity) now carry the retail check: they copy the answer from a checked unit with the same retail, or run the check; a flag nobody answered stays unchecked (no retail printed), as before (Dash Update #65, reported by Ashley). 653 units since 10-22 had no check.
- New command `backfill_added_retail_check` (dry run by default, `--apply`) gives those units their check.

> **For staff:** Nothing changes for you yet. In the pilot, the owner turns on auto clock-in from the installed Thrift+ Staff app: Me → Auto clock-in → "I'm on the store Wi-Fi". No phone settings to change.

### Added
- Me → **Auto clock-in** card in Thrift+ Staff (pilot people only, installed app only, not a browser tab): the button gets a one-time code from Dash (`/api/hr/wifi-clock/me/`, 5 minutes, one use) and opens the store PC helper on the Wi-Fi; the helper reads that one phone's address from the PC's neighbour table and claims the code (`POST /api/hr/wifi-clock/claim/`, device token). The card shows On and has Turn off. Replaces reading a MAC aloud.
- The helper always beats (even with no phones yet) and reports where phones reach it (`WifiClockDevice.lan_address`, private IPv4 only); its join listener runs as the base `python.exe` with no window. Migration `hr/0022_wifi_clock_join`.
> **For the owner:** Staff app → Me → **Auto clock-in** turns on the Wi-Fi clock pilot for your phone: tap it while on the store Wi-Fi and the store PC learns the phone by itself. No Wi-Fi address to read out. Pilot people only, installed app only; still shadow mode (no punches).

### Added
- Wi-Fi clock join (Dash Update #63): `GET /api/hr/wifi-clock/me/` and `POST /api/hr/wifi-clock/claim/` give a one-time code; the store PC helper reads that one phone's address from its neighbour table and claims it. The helper also reports its LAN address on every beat. `WifiClockCard` on the Me page (compact view).
- Migration `hr/0022_wifi_clock_join` (`WifiClockDevice.lan_address`).

## [2.258.0] - 2026-11-03

User-facing theme: **HR → Requests: every HR request in one place (Bill, 2026-11-03; Dash Updates #59, HR command center step 2).**

> **For staff:** HR now opens on **Requests**. Ask for a day off or new times, or **Ask HR a question**, right there. **My requests** lists everything you asked: days off, new times, time changes and questions, each with its answer. Managers see **Waiting on you** and answer each one in place. To pick up a shift, ask for new times that day; to drop one, ask for the day off.

### Added
- HR → **Requests** tab, first and at `/hr` (Me moved to `/hr/me`): ask for a day off or new times (the Schedule's requests) or ask HR a question; **My requests** merges your schedule requests, time-change requests and questions, newest first, with who answered and what they said. **Waiting on you** shows the waiting ones to whoever answers that kind; approvers are unchanged: schedule asks `hr.schedule:write`, time changes the owner (`hr.mod_requests:triage`), questions People at Manage.
- HR questions: model `hr.HrQuestion` (migration hr 0021), API `/api/hr/questions/` (ask and list your own; `answer` for People at Manage, who see everyone's), new permission item `hr.questions:answer` (People, Manage).
- Shift swaps with another person are not built (they need the other person's yes); noted on the tab.

## [2.257.0] - 2026-11-03

User-facing theme: **Schedule requests and drag-to-change times, the time kiosk removed, blind drawer counts and disputed items on the truck claim (Bill, 2026-11-03; Dash Updates #57, #60, #61, #64, #36, #1).**

> **For staff:** The purple line under a shift on the Schedule is when that person actually clocked in and out, so you can see early or late at a glance (you see your own; managers see everyone's). Hrs now reads scheduled / actual, like "34 / 31.5". Every department has a coverage row, Sunday is a full day, and every section can be folded. On a phone the Schedule shows one day at a time: tap a day at the top to see everyone's shifts as bars. Managers can drag the end of a bar to change the times, or tap it to open the day bigger.
>
> **Ask for a change:** on the Schedule, tap one of your own days (today or later) to ask your manager for a day off or different times, with a note. A run of days off is one ask. Days off are unpaid. **My requests** at the top shows what you asked and your manager's answer, and you can withdraw an ask while it waits. A day you asked about has a dashed blue frame. Managers: **Requests** at the top shows everything waiting; approve or decline with a reply, there or from the day itself. Approving changes the schedule for you.

### Added
- Schedule requests (Dash Updates #60, #61): anyone asks for unpaid days off (one day or a run, up to 60) or new times on one day (a different start or end, or a day they don't usually work), with a note; staff tap their own day today or later, or use **My requests**. Managers (`hr.schedule:write`) see every waiting request under **Requests (n)** and on the day (a dashed blue frame, the ask on hover) and approve or decline with a reply. Approving a day off removes those shifts; approving new times changes that day's shift, or adds one in their home department. Staff see only their own requests and can withdraw one that waits. New model `ScheduleRequest` (migration hr 0019), built to be listed later in the HR Requests tab (#59). API: `/api/hr/schedule/requests/` (list, ask, withdraw) and `/api/hr/schedule/requests/<id>/decide/`; the week also returns `requests`. Swapping a shift with someone is not built.
- Schedule: managers drag either end of a shift bar to change its times (snaps to 15 minutes; saves on release, the bar holds still until the week reloads). A tap on a bar opens the day enlarged: the shift on a wide timeline with its start and end above it, drag in 5-minute steps, the clocked times under it, and the same department, times and note fields as before.
- Actual times: each clock-in to clock-out is a thin bright purple line under the scheduled bar; hovering it shows the clocked times at once (a punch still open runs to now; one left open since before yesterday is a forgotten clock-out and is not drawn). Hrs shows scheduled / actual. Managers see everyone's; staff see only their own.
- Coverage for every department: Retail keeps its Floor coverage across store hours with red gaps and amber single coverage; Processing, Restoration and Office show how many are on and when, without flags (Office has one person).
- Phone (below desktop width): one day at a time, a section per department, everyone's bars across the screen with hour marks, scheduled / actual hours and that section's coverage. Bars drag and open there too.

### Changed
- Sunday is always a full-width day (no narrow columns). Retail folds like every other section. Flexible rows draw today as bars (so the clock strip has something to sit under), and any day someone clocked in.
- The week API (`/api/hr/schedule/week/`) also returns `actual` (clock-in spans) and `actual_hours` per person; the week view passes the reader so staff get only their own.

### Removed
- The kiosk pages (`/kiosk` and the public `/clock`), the Kiosk menu item, and the "Scan your card" button on the sign-in page. Old `/kiosk` and `/clock` links now open the Dashboard.
- Kiosk cards: the Kiosk card block on the employee drawer (issue, reprint, revoke, print) and the card fields on the employee profile. The print server is unchanged (the card printed through its generic image route).
- The "Kiosk badge issued" onboarding item, from the checklist and from open onboardings. The handbook draft default now says "Clock in on Dash" and no longer asks for a badge back; the published handbook is unchanged until it is republished.
- Behind the scenes: the kiosk API (`/api/hr/kiosk/*`, `/api/hr/clock/*`), the kiosk audit log (`KioskEvent`), and `/api/auth/verify-password/` (only the kiosk used it). `apps/hr/kiosk_service.py` keeps only the clock-in rules the Wi-Fi clock pilot reads (staff roles, open punch, stale punch, the clock-in gate); the routine "Ask why when missed" switch stays for the same reason.

### Migration
- `accounts/0020_remove_kiosk_card` drops the card columns; `hr/0020_remove_kiosk_event` drops `hr_kioskevent`; `hiring/0021_remove_kiosk_badge` (data) removes the badge item from the stored careers checklist and deletes its onboarding tasks.

### Changed
- **Drawer counts stay blind** (Bill, 2026-11-03; Dash Updates #36): while a drawer is open, cashiers no longer see **Cash now** (the bills and coins in it), its cash sales, or what Dash expects, in the Drawer window, on the terminal's Drawer chip and cash window, or on the Drawers page. Dash does not send those numbers to a cashier at all. Managers and the owner (anyone with manager approvals at the register or Cashier at Manage) still see everything. A cashier sees Expected beside Counted right after their own count, and everyone sees the whole drawer once it closes. The training register's practice drawer is unchanged.
- **Disputed items count toward the truck claim** (Bill, 2026-11-03; Dash Updates #1): an item marked disputed in Processing (cosmetic damage, missing pieces and so on) adds its "% of value lost" of the manifest price to the B-Stock claim and the expected refund. The Truck page shows **Disputed: N items, $X value lost** and a Disputed column; the Order window shows **Disputed: N items, $X toward the claim**; the B-Stock dispute page and Excel list them as "Damaged (partial)". Broken items still count in full, once.
- Wi-Fi clock pilot email and its test: "12:10 to 12:45" instead of a dash (house no-dashes rule).
- Migration `hr/0019_schedule_requests` adds `ScheduleRequest`.

## [2.256.0] - 2026-11-03

User-facing theme: **HR app on the avatar menu, phone joins finish in the app, and the Wi-Fi time clock pilot (Bill, 2026-11-03; Dash Updates #56, #58, #63).**


> **For staff:** The avatar menu has a new **HR** link at the top. It opens one HR page with tabs: **Me** and **Schedule** for everyone, and for managers **People**, **Hiring** and **Onboarding**. The owner also sees **Time & payroll**. Each tab shows the same pages as before, so nothing moved away. Requests, time off and schedule changes come next.

### Added
- HR app at `/hr` (`/hr/<tab>/<section>`): tabs Me, Schedule, People (Staff, Permissions), Hiring (Applicants, Interviews, Jobs & careers page, Emails), Onboarding (Onboarding, Check-ins), Time & payroll (Time & payroll, Payroll deductions) around the existing pages. A tab or section shows only when that person can open its page (the same permission dials as the sidebar); no new data or API. The old URLs and the People and Admin sidebar entries stay.
- Avatar menu: **HR** first in the Me section (English and Spanish).



> **For staff:** Someone who joins Thrift+ on their own phone is finished there: a name, their phone checked with a text, a selfie and a tap on I agree make them a member. There is no Finalize and no ID check for them at the register any more. Finalize and the ID check are now only for **Assisted join** (a flip phone or no phone). In the Staff app, a phone join that is not done yet says **In their app**; their sheet says they finish in the Thrift+ app. In Dash → Users → Members the stages are **In the app**, **Needs Finalize** (Assisted joins only), Member and Off.

### Changed
- Thrift+ joining (rulebook J2, J8, J13, J15–J17, J20, J22): a pending join on the member's own phone becomes active once it has a first and last name, a verified phone, the selfie and I agree (`members.finish_on_phone`, run on every member payload and after Edit name or phone). An Assisted join (its `assisted_join` event) never finishes this way; it still goes through Finalize with the ID check. Pending rows carry `assisted`.
- Register member card: Finalize only for an Assisted join; a phone join not finished shows "Not finished" and "They finish in the Thrift+ app". `MEMBER_PENDING` says the same. Staff app Find: "Check their ID now" and a scanned QR's ID check only for Assisted joins; others show "In their app".
- Dash Users → Members: new stage `joining` ("Finishing in the app"); Needs Finalize is Assisted joins only; the strip counts both. Thrift+ → Members: "Not finished" replaces "Needs Finalize" and the "the register asks the phone" lines.
- Member app: "Then you're a Thrift+ member" / "You're a Thrift+ member. Show your member QR at the register."; the "Finish joining at any register" and "with your photo ID" lines are gone.
- Store terms (English and Spanish, same version): A.3, §1.3, §10.1, §10.2 and the ID FAQ say joining finishes in the app; the photo ID is looked at only when staff help you join or for an 18+ item. ecothrift.us Thrift+ copy and the marketing post line no longer say "finish at any register".
- Removed: the last "Scan a blank card" field (Thrift+ person fields).

### Migration
- `thriftplus.0031_finished_on_phone` (data only, reversible): pending phone joins that already have a name, a verified phone, a selfie and I agree become members (11 in production on 11-03, read-only count; 53 others stay pending until they finish in the app).



> **For staff:** Nothing changes for you. The owner is testing a clock that notices when his phone is on the store Wi-Fi. It only watches his phone and makes no punches.

### Added
- Wi-Fi time clock pilot (D23, `{master}/standards/time-clock.md`), shadow mode: a store PC helper (`scripts/wifi_clock/helper.py`, sign-in task from `install.ps1`, no window) reports "seen" / "not seen" for registered phones every 60 s with a device token (only its hash in Dash); every other device on the Wi-Fi is dropped on the PC and never sent, kept or logged. Dash logs what it would have done (`hr.WifiPilotEvent`: arrive, leave, short misses, would clock in with the arrival and the shift start, would clock out, break and left questions) against a pilot schedule that does not show on the staff Schedule, and emails the person ("Would have clocked you in at 8:58", the clock-out, "Was this a break?" with Yes / No). It writes no time entries and touches nothing in payroll.
- `hr.wifi_clock_pilot` request (Superuser → Requests): the phone's Wi-Fi address on the profile (`EmployeeProfile.wifi_mac`, masked in the preview and scrubbed after apply), the helper's token hash, and the pilot schedule. Staged through `POST /api/hr/wifi-clock/stage-setup/`.
- Migrations: `accounts/0019_wifi_clock_pilot`, `hr/0018_wifi_clock_pilot`.

## [2.255.0] - 2026-11-03

User-facing theme: **The new price tag and the Thrift+ Perks tag, drawn by the print server at 1.5" x 1" (Bill, 2026-11-03; Dash Updates #8). Needs print server 1.9.12.**

### Changed
- With Settings → Printing → "Use the new price tag drawing" on, price tags (Classic or Thrift+ Perks) go to the print server as data and it draws them at the label size (`/print/tags`, kinds `price` and `perks`). Dash no longer sends any tag as a picture. A print server older than 1.9.12 gets the old price tag instead.
- The Perks tag's QR prints with bigger dots on 1.5" x 1" labels (4 dots a square, was 3), so it scans more easily; the bottom strip is a little slimmer. Same link.
- **One Printing window** (Bill, Dash Updates #9): the sidebar's foot shows **Print server · v1.9.12 · Online** under the Dash version on every page; a click opens the Printing window, and Settings → Printing shows the same screen. Top to bottom: the print server (with Update when a new one is out); **This computer**: receipt printer, label printer and label size in one row, each with its test prints under it; **Tags**: big samples of the price tag (**Old** or **Thrift+**) and of what an item going to Restoration gets (**Restoration** tag or a **Price tag**).
- Every printing choice is now **this computer's**, with the store standard as the default: 1.5 x 1 labels, the Thrift+ Perks price tag, the Restoration tag. Price tags always go to the print server as data ("Old" is the side-stripe tag the store has always printed).

### Removed
- The "Print server" chips on Processing and PR Fix-it (the sidebar button replaces them); the whole store / this computer choice, the dpi pick, custom sizes, the "Use the new price tag drawing" switch, and the drawer pin control.

## [2.254.0] - 2026-11-03

User-facing theme: **Schedule at a glance: a section per department, Retail coverage, and only the days that differ (Bill, 2026-11-03; Dash Updates #55).**

> **For staff:** The Schedule page has a new look. Each department has its own section, with Retail at the top. Retail shifts are bars from open to close, and the **Floor coverage** row under Retail shows how many people are on the floor: red means nobody, amber means just one person. Other departments show each person's **usual week** under their name (like "Mon-Fri 9-5"), and the grid only shows days that are different: a day off, an extra shift, or different times. A **call-in** now replaces the shift: a red "Called in" with the time crossed out (managers see call-ins). Today's column is shaded, and the small dot by a name means on shift (green), on break (amber) or late (red). Tap the (i) next to Schedule for a reminder.

### Changed
- People → Schedule (`/people/schedule`) redesigned (Dash Updates #55): a section per home department, Retail first; Processing, Restoration and Office collapse (remembered on that device). Retail draws each shift as a bar on one week-wide timeline (the store's open hours shaded) with a **Floor coverage** row under it: Retail-shift head count through store hours, minus call-ins, flagging gaps (red) and single coverage (amber). Flexible departments say each person's usual week once (from Admin → Shifts assignments) and only draw a day off, an extra shift or changed times; a usual shift draws nothing but still opens on tap.
- A call-in replaces its shift cell (red tint, "Called in", struck-through time); the Call-ins column shows only when there is one ("1 call-in this week", 30/90-day totals on hover) instead of "0 / 0" on every row.
- Every row is one fixed height: the On shift / Off badges are a small status dot, the department caption is gone (the section says it), shift notes are a small mark with the note on hover, and cell text is regular weight. Hours sit next to the name; a closed day nobody works (Sunday) is a narrow column; today's column is tinted across every section.
- Header: week navigation is the main control with a This week button; Copy last week and Fill from usual shifts are quieter text buttons; the explanation moved into an (i) tooltip.
- Phone: the same sections stacked; each scrolls sideways on its own (no page-wide sideways scroll) with names pinned, opening at today. The one-day card view is retired.
- The week API (`/api/hr/schedule/week/`) also returns each person's `usual` shifts and `fixed` flag, and `store_hours` per day from the store hours setting and its overrides. No migration.

## [2.253.0] - 2026-11-03

User-facing theme: **Supplies: paste the product page and AI fills the item (Bill, 2026-11-03; Dash Updates #20).**

### Added
- Supplies → a list → **Add item → Paste the product page** (Dash Updates #20). Staff copy the whole page from Amazon, Uline or any vendor (Ctrl+A, Ctrl+C) and paste it; a link is now optional. The AI fills name, description, vendor and site, item # / SKU (the ASIN on Amazon), the item link if the text has one, pack size, unit and price, and the form shows the **per-unit cost** under the price. Every field the AI filled carries an **AI** tag until someone edits it; nothing saves until Save. Junk (a search page, a cart, random text) gets a plain "That doesn't look like a product page" message.

### Changed
- The supply fill's reply is checked on the server: a price, item number or link that is not in the pasted text is dropped, never guessed. Its price field is a plain number now, so Gemini models accept the schema (they rejected it before).
- Settings → AI: **Supplies: fill an item from a pasted product page** defaults to Spark contributor when no model was picked (migration `supplies.0004`, data only). About 9 s a fill; logged to AI spend as `supplies.ai_fill`.

## [2.252.0] - 2026-11-03

User-facing theme: **Staff permissions on one page: a dial per area for each level, department and person (Bill, 2026-11-03; Dash Updates #53, phase 1).**

### Added
- People → Permissions (`/people/permissions`): one dial per sidebar area (None · View · Work · Manage · Full; each step includes the ones below). Tabs: Levels (Employee and Manager; the Owner is locked at Full), Departments (a department only adds), People (each person's level, what they end up with per area and where it came from, exceptions with an end date and a note, View as) and History (who changed what, when). Open an area to tick or untick single items; the dial then reads "Work +1". Managers can read the page; only the owner changes it.
- The basics stay on for every staff login and sit on no dial: clock and kiosk, Today, Dashboard and Me, messages, assigned routines and documents, Dash Updates report.
- Day one changes nobody: the Employee and Manager presets are what each level had before.

### Changed
- Giving more works everywhere: a grant (a higher dial, a department, or one item for one person) opens the menus, pages, buttons and server checks that were Manager- or owner-only, including inline checks and a manager's register PIN. Taking away hides menus, pages and buttons now; the server lock follows in phase 2.
- The Admin group is retired into the Owner: its three extras (staff accounts, valuation overrides, the permissions grid) are the Owner's. Someone granted staff accounts edits Employee accounts only: never the owner's or a Manager's, and never makes a Manager.
- Settings → People → Permissions now links to the new page; `/admin/permissions` redirects there.

### Migrations
- `accounts.0018_staff_permissions`: new tables `AccessSet` (levels, departments, exceptions) and `AccessEvent` (History). No data changes.

## [2.251.0] - 2026-11-03

User-facing theme: **Drinks are never taxed (Bill, 2026-11-03; Dash Updates #31).**

### Added
- Register: a **Drinks** tile beside Pink tag. The cashier types what the drink is and its price; the line is never taxed. The cart shows "Drink · no tax" on the line, and the receipt prints "(No tax)" after it. The rest of the sale is taxed as usual, and a discount aimed at a drink is untaxed too.

### Changed
- The per-line "No tax" button is gone: a line's tax comes from its category. Drinks are never taxed; everything else is. Lines marked "No tax" before today keep their mark.
- The register's quick tiles sit in rows of three.
- Thrift+ 3-day returns: a line that paid no tax (a drink, or a tax-exempt sale) gives no tax back.
- Sales tax report: "Exempt sales" now says drinks.
- Drinks is a register category kept on the line (no database change, no migration).

## [2.250.0] - 2026-11-03

User-facing theme: **Thrift+ for customers without a smartphone: Assisted join, and a tap on I agree instead of a signature (Bill, 2026-11-03; Dash Updates #33).**

### Added
- Thrift+ Staff app → Find → **No smartphone? Assisted join** (rulebook J22). Staff type the first and last name, then either **Text them a code** (their flip phone gets our join code; staff type the 6 digits on the store phone) or **No phone: check their ID** (the name must match the photo ID). Then the usual Finalize screen: photo, the customer taps I agree, the ID check, Done. No card is printed; a no-phone member is found at the register by name and photo, and can add a phone later. API: `register/assist/send/`, `assist/check/`, `assist/no-phone/` (staff only).

### Changed
- Thrift+ terms are agreed with a **tap on "I agree to the Thrift+ terms and photo release"**, not a finger signature (rulebook J5), in the member app's Finish joining, on Finalize and on the register's member card. Terms §1.3–1.4 (English and Spanish) say "tap I agree"; terms version November 3, 2026. Earlier signatures stay; nobody is asked again. `me/signature/` takes `{agree: true}` (a drawing still works for apps not yet reloaded); `register/finish/` takes `agree`.

### Removed
- The Thrift+ signature pad (`ThriftSignaturePad.tsx`).

## [2.249.0] - 2026-11-03

User-facing theme: **Banners that mean "this is not normal" live in the top bar and never push the page down (Bill, 2026-11-03; Dash Updates #54).**

### Changed
- Top bar banners (Bill, Dash Updates #54): "this is not normal" notices now live in the top bar's empty space between the logo and the clock, never in a band that pushes the page down. The "Viewing as …" notice moved there too, with its Back button and its end time. When more than one is on (for example viewing as a cashier on the training register), they take turns, with dots beside them to pick one; they hold still while the mouse is over them. The top bar keeps the same height, so nothing on the page moves. On a phone they use a few short words. Screens without a top bar (Thrift+ Staff, a field phone) keep the old band across the top.

## [2.248.1] - 2026-11-03

User-facing theme: **Coin ridges and a practice register that looks exactly like the real one (Bill, 2026-11-03).**

### Changed
- Coins show their edge: wide ridges on the quarter, fine ridges on the dime, a smooth nickel (cash window tiles and coin labels).
- Training register: the warning moved into the top bar's empty space between the logo and the clock, so it no longer pushes the page down. The page below reads exactly like the real register ("POS Terminal", the register's name, the Drawer chip). On a phone the top bar says "PRACTICE · Not a real sale". The full-screen "This is just a test" warning at payment stays.

## [2.248.0] - 2026-11-03

﻿User-facing theme: **Online Sales listing templates: Standard and Phone / device, with a phone test report (Bill, 2026-11-03; Dash Updates #51).**

### Added
- Listing Studio: a Template picker (Standard, Phone / device). Phone / device adds a Phone test: "Did we test it?" first; then Turns on, Charges, Holds a charge (Pass / Fail / Not checked), Carrier locked (and which carrier) and Demo locked; also screen and touch, buttons, speaker and mic, cameras, Wi-Fi, iCloud / Google lock, battery health %, storage and a note for buyers. Beside it, the report as the shop will show it.
- Shop listing: "Tested by Eco-Thrift" with the date, one row per check with a mark and the result in words. Shown only when tested is Yes; Bill's five always, the other checks only when checked. Switching back to Standard keeps the test but hides it.
- Facebook copy carries the report as plain text.
- The server checks every value (apps/webstore/listing_templates.py, one registry so more templates can be added) and stamps the test date and who saved it. Migration webstore 0024.

## [2.247.0] - 2026-11-03

User-facing theme: **Colour-coded cash and an Oddballs button (Bill, 2026-11-03; Dash Updates #52).**

### Added
- Oddballs: a $2 bill, 50¢ pieces and $1 coins. On the register's cash window, the button sits at the end of the coin row and opens a small pop-up; on drawer counts it is one row at the end. The button shows the count ("Oddballs × 2") and never changes size. Oddballs count toward what is paid and what is counted, but are never given as change. At a close they get their own line and always go with the drop (the till never keeps them).

### Changed
- Each bill wears the colour of the real note ($100 blue, $50 pink, $20 green, $10 orange, $5 purple, $1 grey); coins are in metal tones (penny copper, the rest silver). The label is always written on it. This applies on every counter: the register's cash window and its give-back pieces, the opening, handover, spot-check and closing counts, the counted-vs-expected table, the close-out guide, the drawer's contents, deposits and safe swaps, and the till-fund and Cash page counters.

## [2.246.1] - 2026-11-02

User-facing theme: **A tidier Cashier menu now that the retail windows open everywhere (Bill, 2026-11-02; Dash Updates #49).**

### Changed
- Cashier menu: Terminal, Thrift+ Staff, Transactions, Returns, Drawers, Cash. Thrift+ members left the menu (it was the same find as Thrift+ Staff; a member opens as the Member window); /pos/members still works.
- Cash management is now Cash, for managers and the owner only (menu, page and the Register window's link); a cashier's drops stay on Drawers.
- Returns: after the credit, the member's window opens.

## [2.246.0] - 2026-11-02

User-facing theme: **Item-style windows for a product, an order, a vendor and a restoration job: each opens the same rich way everywhere (Bill, 2026-10-28; Dash Updates #11-#14).**

### Added
- Order window (Dash Updates #12): an order opens in a read-only window like the Item window. Order number with copy, status, condition, vendor and what it is; Cost, Cost of retail (landed cost as a share of manifest retail), Sold so far and Recovered (sold as a share of cost); money (purchase, shipping, fees, total landed, retail, est. shrink); units (manifest, pallets, items, where they are, disputed); the truck claim, disputes and notes; the journey from ordered to closed; links to its vendor, Receiving, Processing and Truck. Edit shows the order page it showed before. API: `GET /api/inventory/orders/<id>/card/` (one count over its items).
- Vendor window (Dash Updates #13): a vendor opens in a read-only window, from an order's vendor link. Name, code with copy, type; for the last 90 days, 12 months or all time: Spent, Cost of retail, Recovered, Days to sell, and the vendor page's other numbers; contact; the newest orders (each opens its Order window). Edit opens the vendor page. It uses the vendor page's own numbers (no new API).
- Restoration job window (Dash Updates #14): a restoration job opens in a read-only window, from the item's "Restoration job" link (it used to jump to the Restoration page). Photo, job number with copy, stage, hold-out, the item's SKU (opens its window), the product; Done price, Value added, Bench time and, once sold, Sold for; what Processing asked for (needs, done and as-is prices, value at stake, queue note, what it waits on); the work (scale, grade before → after, grade prices, bench, where it went, parts cost, each action); its history in words; links to the item, product, order and check-in. Edit opens the job on the Restoration page. API: `GET /api/inventory/restoration-jobs/<id>/card/`.
- Object windows show money with thousands commas ($24,179.97).
- Product window (Dash Updates #11): a product opens in a read-only window like the Item window, wherever its link is. Photo (the product's own; the newest item's only if the product has none), product number with copy, Google it, title, brand · model, category, Inactive mark; On the shelf, Sold and Avg sold, with average tag, retail and days to sell in one line; details (UPC and other numbers, tags, stock by status); the newest 10 items (each opens its Item window, "All" opens the full page); the orders it came on (each opens its Order window); a journey (created, checked in per order, first and last sale). Edit shows the product editor as before; "Open full page" stays. The numbers come from one count, so a product with thousands of items opens as fast as one with a few. API: `GET /api/inventory/products/<id>/card/`.

## [2.245.0] - 2026-11-02

User-facing theme: **Safe and bank: a Safe card for the office cash and the safe, bank deposits built from the drop bags, and change from the bank, seen only by managers and the owner (Bill, 2026-11-02; Dash Updates #45, #46, #47).**

### Added (Retail 5 step 1, #45)
- The safe: a Safe card on the Cash page (owner and managers) with the safe by bill and coin. The owner sets what the office cash should hold and a cap on its total. When the office is short of a bill or coin, or over the cap, the card says why and the bell tells managers and the owner "Office cash: swap with the safe". Swap with the safe opens prefilled with Dash's suggestion (take from the safe what the office lacks, put in what it holds over); one record moves both, all or nothing, and neither can go below zero. Count the safe is blind: managers see the safe's total, only the owner sees it by bill and the difference. Migration `pos.0048`.
- Bank deposits (Retail 5 step 2, #46): Bank deposit on the Safe card: tick the bags it covers (drawers' cash drops and close-out drops not yet deposited); the count starts as their bills and can be changed; from the office or the safe. The bags' sum shows beside the count; far off needs a note. The cash leaves the office or the safe (never below zero); each bag goes to the bank once. "Deposit waiting for the bank" stays on the card until Mark deposited. Migration `pos.0049`.
- Change from the bank (Retail 5 step 3, #47): Change from the bank on the Safe card: count the bills and coins that came back, into the safe (or the office). Taken as paid from the bank account. Migration `pos.0050`.

### Changed
- Bank transactions: new deposits and change come only from the Safe card (they move the cash); one that moved cash can no longer be edited or deleted; Mark deposited is safe to tap twice. The old New Bank Transaction button is gone.

## [2.244.0] - 2026-11-02

User-facing theme: **Two Processing fixes from Ashley: mark checked-in items as disputed, and the Restoration done price is no longer typed twice (Ashley, Dash Updates #1, #2).**

### Added
- Processing: mark checked-in items as disputed (Ashley, Dash Updates #1). In Prior check-ins, a new Dispute icon (after Reprint and Undo) opens "Mark as disputed": pick the item(s) of that check-in (items not on the shelf can't be picked), what's wrong (Broken, Missing pieces, Cosmetic damage, Missing key piece, Bad condition, Other), the % of value lost, and a description. It shows a dispute already there and can clear it. It marks the item (the Disputed N% chip); it does not file a claim with the supplier. Saves each item on its own and says which, if any, did not save.

### Changed
- Sending to Restoration (Ashley, Dash Updates #2): the Done price starts as the Price typed above and follows it until someone types a different one, so it is no longer typed twice, in every check-in form and when "Goes to" changes to Restoration on a past check-in (that box opened empty before). A done price already saved is kept.

## [2.243.0] - 2026-11-02

User-facing theme: **Register: a percent off several items at once, and the frontend tests are all green again (Carrie and Bill, 2026-11-02; Dash Updates #30, #17).**

### Fixed
- Tests (Dash Updates #17): the old failing frontend tests pass again. The print-label tests follow the print server 1.9.10 split (restoration tags and the test label go to it as data; price tags are still drawn in Dash), and the words check allows Bill's "Earned" on the Transactions numbers. The whole frontend suite is green.

### Added
- Register: a percent off several items at once (Carrie, Dash Updates #30). In Discount, "Apply to" has Several items: tick the items (or All items), type the percent, and each item gets its own discount line, exactly as if each was done by hand, so tax, "No tax" items, Thrift+, the card fee and returns work as before. Dollar amounts stay for the whole ticket or one item; Google Review stays one per sale. Over the discount cap, one manager's PIN covers all of them. Nothing is added unless every item can take it.

## [2.242.0] - 2026-11-02

User-facing theme: **Closing a drawer: Expected beside Counted, then what to keep for tomorrow, what to swap with the office and what to drop (Bill and Carrie, 2026-11-02; Dash Updates #44, #26).**

### Added
- Closing (Retail 4 step 5, #44 with #26): Close drawer is the count window: the bills by hand, the coin counter's total (or "Count coins by coin"), the note only when the count is far off; the button shows the total. After the blind count: Expected and Counted side by side, big, with Short / Over and the bills that are off. Then the close-out: Keep for tomorrow (the register's till, by piece), Get from the office (the pieces the count lacks; give the office the same dollars back from the rest) and Drop (the rest). Short of the till: the office tops it up. Saved on the drawer and shown in the Drawer window. The office ledger is unchanged (everything counted still goes into the office). Migration `pos.0047`.

## [2.241.0] - 2026-11-02

User-facing theme: **Retail windows: a sale and a Thrift+ member each open in one rich window, like the Item window (Bill, 2026-11-02; Dash Updates #15, #16).**

### Added
- Thrift+ Member window (Bill, Dash Updates #16): one window for a member, opened from a sale's member link. Photo, name, member number with copy, standing (Member, Needs ID check, Off), second adult and practice marks, when they joined; ThriftBucks (with use-by), credit and trips, and collected / used in one line. Trips (each opens its sale; See all opens the member's Transactions), returns (credit, waiting or handled), the people on the membership (each opens their own window) and what changed their standing (joined, ID checked, second adult, returns, turned off). No phone, email or ID details. "Open the card" shows the member card with its actions (finish joining, add a second adult). English and Spanish. API: the member card with `?window=1`. Next: the member names in the Transactions window and on the member card's people list open it too.
- Transaction window (Bill, Dash Updates #15): one window for a sale wherever it opens (the Transactions page's rows now open it, the Transactions and Register windows, a member's trips). Receipt with copy, status (Completed, Voided, Practice, Open, Set aside) and a Returned mark, when, register and cashier; Total, Items and Saved. The sale's lines each open their Item window; totals, how it was paid, Reprint, Fix card type and Void work as before. A Thrift+ return is not a sale of its own: the returned lines show on the sale they came from (credit given, ThriftBucks taken back, waiting or handled, who). History (paid, reprints, card type fixed, returns, void) and links to the Register and the member. English and Spanish; one column on a phone. API: `GET /api/pos/carts/<id>/card/`.

### Changed
- Transactions page: a row opens the Transaction window instead of its own dialog.

## [2.240.0] - 2026-11-02

User-facing theme: **Spot check after a cover: when the cashier takes the register back, count just the bills and coins that changed (Bill, 2026-11-02; Dash Updates #43).**

### Added
- Spot check after a cover (Retail 4 step 4, #43): when the drawer's cashier takes the register back, Dash lists the bills and coins that changed while someone covered ("While Dee covered, these changed: $20 +2 · $1 −3") and offers a count of just those, blind until it is in. Once per cover, by the drawer's cashier or a manager; on the Register and Drawer timelines, its difference hidden from cashiers while the drawer is open. Nothing is offered when nothing moved. Migration `pos.0046`.

## [2.239.1] - 2026-11-02

User-facing theme: **Every staff member can send messages in Dash (Carrie, 2026-11-02; Dash Updates #29).**

### Changed
- Messages: every staff login can start a message, to one person or a whole department, not only managers (Carrie, Dash Updates #29). Picking a department says who it reaches ("Goes to everyone in Retail (6 people)"). One-time secrets (PINs) stay the owner's and managers'. The compose box is in English and Spanish.

## [2.239.0] - 2026-11-02

User-facing theme: **Opening and handover counts are one big count window: a row per bill and coin, the total on the button, and Right on / Short / Over right after (Bill, 2026-11-02; Dash Updates #41, #42).**

### Changed
- Opening count (Retail 4 step 1, #41): Open drawer is a count window with one big row per bill and coin (−, the number, +), full screen on a phone. The button shows the total ("Open drawer · $160.00"), so a wrong number shows before it is sent. After the count it says Right on, or Short / Over and only the bills and coins that are off, against the register's till. Blind until the count is in, as before. English and Spanish.
- Handover count (Retail 4 step 2, #42): Handoff on the Drawers page is the same count window, bills only: pick who takes the drawer (not the person who has it), count the bills ("Hand over · $200.00"), then both see Right on, or Short / Over and the bills that are off. The count becomes the drawer's bills.

## [2.238.0] - 2026-11-02

User-facing theme: **Navigation finish: an Owner page with tabs, the Schedule open to everyone with who is on right now, a tidier sidebar logo, and routine links straight to My day (Bill, 2026-11-02).**

### Changed
- Navigation tidy-up (Dash Updates #7): routine links open My day directly (`/dashboard?tab=myday&run=…`) instead of going through `/today` first; the old `!` routines nag (`RoutinesNag`, unused since the bell replaced it) is removed. Old `/today` links still work.
- Schedule for everyone (Bill, Dash Updates #6): every staff login opens the week's Schedule from the avatar menu, read-only, with each person's state right now from the time clock: On shift, On break, Late, or Off. Late is for fixed (Retail) shifts only, once the shift has started with no clock-in and no call-in; flexible departments' times are the plan. Call-ins, their counts and shift notes stay the managers'; only managers change the week. English and Spanish; on a phone your own row comes first.
- Owner page with tabs (Bill, Dash Updates #5): one owner-only page from the avatar menu, with Overview (the old Owner page), Reports, Approvals (the Requests page, with the waiting count on the tab) and Dash Updates (every update, private ones too). Each tab has its own address (/owner, /owner/reports, /owner/approvals, /owner/updates); /reports and /admin/requests still work and land on their tab. The avatar menu's OWNER section has one link, Owner. No Money tab: Overview already has the Scorecard, what is owed, supplies and AI spend.
- Sidebar logo: its block is now the top bar's height (64 px on a desk, 56 on a phone) with the logo 44 px tall, so there is less empty space above and below it and the grey line under it meets the line under the top bar (Bill, Dash Updates #32).
- Time clock tests: the closed-day warning test pins the old Sunday + Monday closure (Mondays reopened in v2.233.1).

## [2.237.0] - 2026-11-02

User-facing theme: **Drawer window: one drawer in one window, with the cash in it by bill and coin and every count beside what Dash expected (Bill, 2026-11-02; Dash Updates #36).**

### Added
- Drawer window: who has it, when it opened, the cash in it now by bill and coin, each count (opening, handover, closing) with what was counted, what Dash expected and the difference (tap a count for it by bill), the drawer's sales and today's timeline. Counts stay blind: while a drawer is open a cashier sees what was counted, not what was expected. Cashiers see today's drawers; past drawers are for managers. English and Spanish; full screen on a phone. Opens from the Drawers page ("This drawer"), the Register window's Drawer line and the terminal's "Drawer $X". API: `GET /api/pos/drawers/<id>/card/`.

## [2.236.0] - 2026-11-02

User-facing theme: **Retail windows: the Register and Transactions windows open the same way wherever a register, a drawer's sales or a member's trips show (Bill, 2026-11-02; Dash Updates #37, #48).**

### Added
- Register window: click a register's name (Drawers page) for one window like the Item window: code with copy, status (Open, Closed today, Not opened today, Off), who is on it, today's sales, count and average, today's money by how paid, the last 5 sales, today's timeline (drawer opened, handoffs, covers, drops, paid in/out, Open drawer button, reprints) and links. Edit hands over to POS setup (managers). Counts stay blind: while a drawer is open a cashier does not see its cash line. A practice register shows its practice sales, never money. English and Spanish; full screen on a phone. API: `GET /api/pos/registers/<id>/card/`.
- Transactions window: the sales of one register, drawer or Thrift+ member, with Today / Yesterday / This week / This month / All and a day-by-day arrow; total, count, average on top; newest first, 25 at a time; a table on a desk, one line per sale on a phone. Opens from the Register window (All today, This week), the Drawers page (This drawer's sales) and the member card (Recent trips: See all). New list filters `register` and `member` (a person: their membership's sales) on `/api/pos/carts/` and its summary.
- Sale window: a sale opened from those lists shows the Transactions page's sale detail (lines, totals, payment, Reprint, Fix card type, Void with a manager's PIN); a member card trip opens it too. The rich Transaction window is a later update (#15).

### Changed
- The Transactions page's sale dialog now uses the shared sale detail (`components/pos/SaleDetail.tsx`); nothing about it changed.

## [2.235.0] - 2026-11-02

User-facing theme: **Register payment is three buttons: Cash, Card, Split. Cash opens a big bill-and-coin window with a one-tap fix, and Dash says which bills to give back from what the drawer holds (Bill, 2026-11-02).**

### Added
- Register: Cash / Card / Split buttons replace the Method list. Card goes straight to the card step. Cash and Split open the cash window (full screen on a phone): big bill and coin tiles, a minus edge on a tapped tile to take one off, Undo and Clear, then Complete. Split takes the cash part, then "Card for $X" (the 3% surcharge is on the card part only).
- The cash window shows the change as the bills and coins to hand back, from what the drawer holds.
- "Drawer $X" in the terminal header opens the drawer's bills and coins with counts and dollars.
- English and Spanish for the new words.

### Changed
- A handoff or takeover counted by bill now sets the drawer's bills, so the drawer's contents are the last count plus sales less drops (coins stay as Dash knew them until the office close).

## [2.234.1] - 2026-11-02

User-facing theme: **Three quick retail fixes from Carrie: the change line clears itself, the closing checklist stays open until 8:30 PM, and the week's sales total is big on the Dashboard (Carrie, 2026-11-02).**

### Changed
- Register: after a cash sale, "Give back $X" clears itself after 20 seconds (or as soon as the next item is scanned); the X still closes it.
- Closing checklist: stays open until 8:30 PM (it showed as missed at 6:30 PM, the shift end). After 8:30 PM it can no longer be filled in. The 7:00 PM reminder now goes out. Routine Control can change the time.
- Dashboard, Store tab: a big "This week $X" line under Sales on a desk; on a phone the week amount is larger.
- Routines now treat Monday as an open day (the store reopened Mondays in v2.233.1); routine tests that check closed-day grading pin the old Sunday + Monday closure.

## [2.234.0] - 2026-11-02

User-facing theme: **Dash Fixes is now Dash Updates, with a desktop table that refreshes itself and shows which session is working on each update (Bill, 2026-11-02).**

### Changed
- Dash Fixes is renamed **Dash Updates** (page, your menu, the bell). "Report a fix" is now **Ask for an update**. Old links open the new page.
- On a desktop the list is a full-width table, one row per update: #, update and description, project and step, who asked and when, size, status (with what it waits on and the session working on it), dependencies, last updated. Phones keep the cards.
- The list refreshes every 15 seconds, so statuses change while work happens.

### Added
- Coding sessions can set an update's status, add a note and read new notes through a protected coder link, so the list stays current while work is under way. The way Mainline runs updates (one session per update, status kept current, notes read before every ship) is written in `.ai/protocols/mainline_updates.md`.

## [2.233.1] - 2026-11-02

User-facing theme: **Eco-Thrift is open Mondays again: Monday - Saturday 9 AM - 6 PM, closed Sunday (Bill, 2026-11-02).**

### Changed
- Store hours everywhere Dash and the website show them: Monday - Saturday 9 AM - 6 PM, closed Sunday (website, store hours in Settings, the "we're closed" holding page, Online Sales hold times). The saved hours setting is switched over only if it still had the old Sunday + Monday closure.
- Receipts print "Mon - Sat 9 AM - 6 PM / Sun Closed" from print server 1.9.11 (update the print server on each register; the Print server chip says Needs update).

## [2.233.0] - 2026-11-02

User-facing theme: **A cleaner Dash: the sidebar holds only your workspace, the top bar has a clock pill and one bell, your menu holds Me / My requests / Owner, the Dashboard is Store | My day, and Dash Fixes is the one list of everything planned for Dash (Bill, 2026-11-02).**

### Added
- **Dash Fixes** (your menu → My requests): anyone can report a fix with an explanation and up to 3 screenshots; the page they were on is filled in. Everyone sees the line in order: in line, working, almost done (waiting on …), on hold, done in which version, not doing. The owner approves or declines requests, marks items private, answers questions, and orders the list with the AI file (Download for AI / Upload JSON with a review before saving): projects, steps, dependencies ("after #3"), size. The two open Processing requests moved in; the old Enhancements page is gone (its link opens Dash Fixes).
- **Clock pill** in the top bar: "On shift since 8:58 AM" / "Not clocked in". Tapping opens your shift; clocking in or out always asks again ("Clock out now, 3:42 PM?"). The My day clock card asks the same way.
- **One bell** replaces the "!" and the envelope: messages, routines due, approvals (owner) and Dash Fixes updates.

### Changed
- Sidebar: the top links (Dashboard, Owner, Reports, Supplies) are gone. The logo opens the Dashboard; Supplies is in Admin; Owner and Reports are in the owner's menu.
- Your menu (avatar): Me (My day, Schedule, My profile & PIN), My requests (Supplies, Dash Fixes, Report a fix), Owner (Owner page, Reports), Language, Sign out. Clear section labels.
- Dashboard: two tabs, Store and My day (Today is now My day; old Today links still work). Settings left the header (it is in Admin). Store opens first for managers, My day for staff; your last choice is remembered.
- My day: the clock and count chips are gone from its header (the clock pill and bell show them).

## [2.232.4] - 2026-10-31

User-facing theme: **A Thrift+ member can be put on a past sale through a Request; fuller Transactions numbers (Bill, 2026-10-31).**

### Added
- New Request: put a Thrift+ member on a past sale (a late re-ring), for someone left off a sale after the 30-minute window. The owner approves it in Dash → Requests; the sale can then be returned as a Thrift+ sale.
- Transactions: subtotal, earned, saved, instant and cash + card lines (pushed earlier without a version; recorded here).

## [2.232.3] - 2026-10-29

User-facing theme: **Restoration tags and the test label are drawn by the print server (print server 1.9.10) (Bill, 2026-10-29).**

### Fixed
- Restoration tags and the test label printed shrunk and cut off on the left. The print server now draws them itself and fits them to the label, like price tags. Update the print server to 1.9.10 on each PC (the Print server chip says Needs update; click it).
- Settings → Printing (and the Print server chip window): "Test price tag" and "Test restoration tag" buttons, each printing one sample through its real path.

## [2.232.1] - 2026-10-28

User-facing theme: **Test fix only (2026-10-28).**

### Fixed
- A Thrift+ scanner test that could fail under load now waits properly. No change in the app.

## [2.232.0] - 2026-10-28

User-facing theme: **The Thrift+ Perks price tag, and a QR that opens on a customer's phone (Bill, 2026-10-28).**

### Added
- New price tag design, Thrift+ Perks: pick it in Settings → Printing (Classic stays the default; works while the new price tag drawing is on).
- Every Perks tag says 3-DAY RETURNS WITH THRIFT+ or AS IS · NO RETURNS along the bottom.
- The tag's QR opens the item on a customer's phone: members see it in the Thrift+ app, anyone else sees it with Get Thrift+.

### Changed
- Every scanner in the store reads the new QR as the tag number; old tags still work.

## [2.231.0] - 2026-10-28

User-facing theme: **Labels of any size, a test label, and a print-server chip (Bill, 2026-10-28).**

### Added
- One label-size setting for the whole store: Settings > Printing > "What labels are you using?" Pick 1.5x1, 2.25x1.25, 3x2 or type your own, plus the printer's dpi. A computer can use its own size.
- "Print a test label" prints a ruler and the size so you can check the setting, and "Reprint last label" reprints the last tag.
- New print-server chip on Processing and PR Fix-it: Online, Needs update (click to download) or Offline. Click it to change the label size or printer without leaving the page.

### Changed
- Restoration tags now print at the exact size of the labels in the printer, laid out to fit. Price tags can do the same: turn on "Use the new price tag drawing" in Settings > Printing after a test label looks right. Until then they print as before.
- Restoration tag redone for 1.5x1: big SKU, the work in big words, scannable QR, sent date and who sent it.

## [2.230.0] - 2026-10-28

User-facing theme: **Listing photos keep the original, with edits saved beside it (Bill, 2026-10-28).**

### Changed
- Listing photos: click a photo to edit it. The original upload is kept and edits (turn, crop, brightness, contrast) are saved beside it, so any edit can be changed or undone later. The crop starts free-shape, and Main/Grid/Thumb start with a proper box instead of a stretched one.

## [2.229.1] - 2026-10-28

User-facing theme: **Load the PR Supply List sheet into Supplies as an approved Request (Bill, 2026-10-28).**

### Added
- Your PR Supply List sheet can be loaded into Supplies as a Request you approve in Dash: Retail, Processing and Restoration with every Amazon item, min and max, and the sheet's counts as last week's count.

## [2.229.0] - 2026-10-28

User-facing theme: **Edit a product's category (Bill, 2026-10-28).**

### Added
- Edit category: the Product window and the Item window now show the product's category and subcategory with an Edit button. Pick from the store's category list; it stays as set and the cleanup passes won't change it back.

## [2.228.0] - 2026-10-28

User-facing theme: **Inventory Review phase 4: a recovery estimate for each item, behind an owner switch (Bill, 2026-10-28).**

### Added
- New owner switch, Recovery estimate (Settings → Inventory, off until you turn it on). It shows what similar items keep of retail, like "Similar items keep 31% of retail (n=212)", with a suggested price range at Processing check-in and in Preprocessing pricing.
- It's worked out from the category, subcategory, vendor, price range, condition and the most similar products that sold, and it leans on the bigger groups when a small one has few sales.
- With it on, check-in marks a price above or below the range, and Inventory review flags categories, vendors and price ranges priced high or low.
- With it on, the price estimate uses it when there is no trained price model.

## [2.227.0] - 2026-10-28

User-facing theme: **Supplies: receive deliveries, spend, and "We need…" requests (Bill, 2026-10-28).**

### Added
- Receive supplies: anyone can tick a delivery in when it arrives, all of it or part of it. Who and when are kept, and the order page shows "2 of 3 in".
- Supply spend on the order page, per vendor or per list, by week or by month. The Owner page shows this week's and this month's spend.
- "We need…": anyone on the team can ask for a supply, with a link or a photo and which list. Managers and the owner approve it onto a list with a min and max, or decline it with a reason. The person who asked sees the answer on Supplies.
- The Owner page Needs you shows supply requests waiting for an answer.

## [2.226.1] - 2026-10-28

User-facing theme: **Phones and tablets get their own subcategory (TAX-78, 2026-10-28).**

### Changed
- Electronics has a new subcategory, Phones & tablets, for the devices themselves; cases, screen protectors and mounts stay in Phone & tablet cases (ruling TAX-78).

## [2.226.0] - 2026-10-28

User-facing theme: **Whole stacks on the Bench, and Take out of queue (Bill, 2026-10-28).** Fix-it lane P3, phase B.

### Added
- A whole stack can go on the Bench as one item: "Put the whole group on the Bench". The bench, Finish and the scoreboard count every unit (value added = units × the grade gain, minus parts).
- Finishing a stack sends every unit to Processing, and Receive checks them all in at once with one price. Salvaged parts still need the unit pulled out first.
- New "Take out of queue…" for a unit or a stack: give it back to Processing with a reason, or check it in here without Restoration (set the price and print the tags). Both show on the Done tab. Neither is allowed once Bench work has started.
- Processing's Prior check-ins show what Restoration said when it gave a check-in back.

## [2.225.1] - 2026-10-28

User-facing theme: **Hover card follows the mouse; clearer error messages; Google it (Bill, 2026-10-28).** Fix-it lane P4 follow-up.

### Added
- New "Google it" link in the Item and Product windows, next to the copy button: searches Google for the brand, title and model in a new tab.

### Changed
- The item hover card now follows your mouse and never gets in its way; it goes away when you move off the name.
- When something can't be saved, the message now says why in plain words instead of "Request failed with status code…". While viewing as someone, it says "View as is read-only. Use Back to make changes."

## [2.225.0] - 2026-10-28

User-facing theme: **The new Processing → Restoration request and the restoration tag (Bill, 2026-10-28).** Fix-it lane P5.

### Changed
- Sending an item to Restoration now asks what it needs (Test, Clean, Assemble, Repair, Check parts) and one price: what it sells for when done. The as-is prices fill in from settings, and you can change any of them. No more hours, parts or value-after guesses from Processing.
- The Restoration queue now lists the best use of a minute first ($/min under At stake). Click any header to sort another way.
- One in ten Assemble items (a setting) is picked at random to sell flat-packed, as is. The queue marks it HOLDOUT, so we can compare price and days to sell later.

### Added
- Items sent to Restoration now print a restoration tag instead of the green price tag: a black RESTORATION band, the scannable SKU, the work in big words, and the date sent and who sent it. No price.
- Reprint a restoration tag from the print icon on the Restoration queue row.
- On the Bench, a quick "What did you find?" pick (starting from what Processing asked) records what each item really needed; you can change it at Finish.

## [2.224.0] - 2026-10-28

User-facing theme: **Stacks on Restoration Overview: several units of one product as one card (Bill, 2026-10-28).** Fix-it lane P3, phase A.

### Added
- Restoration Overview: several units of one product show as one stack card, with a ×N badge and the stack's total at stake. Note, destination, scale and prices cover every unit.
- Tap ×N to see the units. Split into equal groups, pull some out, or make groups of N, with a preview first. Undo, or "Stack back together" later.
- Scanning a unit that is in a stack opens the stack with that unit lit; "Just this one → Bench" takes only that unit.
- Loose cards of the same item from the same order get a "Stack these" button.
- Processing and Add item can send more than one unit to Restoration in one check-in.

## [2.223.0] - 2026-10-28

User-facing theme: **Undo a check-in; a Restoration scan takes only the scanned item (Ashley, 2026-10-28).** Fix-it lane P2.

### Added
- Processing can undo a check-in in one step: move every item somewhere else, or delete it. From Prior check-ins or from the Restoration queue. It's blocked once anything is sold or Restoration has started on it, and every undo is logged.

### Fixed
- Scanning an item into the Restoration queue now takes only that item, not its whole check-in. One scan had sent 12 wind spinners to Restoration.

## [2.222.0] - 2026-10-28

User-facing theme: **Item hover card and the universal Item window (Bill, 2026-10-28).** Fix-it lane P4.

### Added
- Hover over an item name on Restoration Overview, Processing's checked-in list or any item SKU to see the full title, photo, price, retail, condition, specs and where it is. On a phone, tap the small (i) or press and hold the name.
- Click an item number to open the new Item window: everything about the item in one place for Retail, Processing and Restoration: overview and specs, where it is, money, restoration work, and its whole journey from order to sale. Edit is one button away.
- On a phone the Item window opens full screen.
- SKUs on Shrink and Sold online now open the Item window too.

## [2.221.1] - 2026-10-28

User-facing theme: **Restoration overview tabs and pickers work again (Ashley, 2026-10-28).** Fix-it lane P1.

### Fixed
- Restoration Overview: switching between Queue, Bench, Holding and Done now always shows that tab's own items. Before, items with several units could leave the old tab's rows on screen.
- Restoration Overview: Destination and Scale can be picked on every row again. The rows that wouldn't respond were those leftover copies.
- Restoration Overview on phones: all four tabs fit on screen, so Done is reachable.

## [2.221.0] - 2026-10-26

User-facing theme: **Supplies: department lists, a Monday count and the week's order (Bill, 2026-10-26).** New app apps/supplies.

### Added
- New Supplies page for everyone: one supply list per department or by name, with vendor, link, Amazon ID, pack size, min, max and price. Links open in a new tab.
- Managers build lists by hand, from a CSV (template to download), or by pasting a link: the AI fills the name and pack (and the price if you paste the page text); you check it before saving.
- Weekly supply count, due Monday 3 pm (change it in Settings → Store → Supplies). Phone-first: a number for every item, last week's count shown grey for reference.
- After the deadline the week's order builds itself by rule: at or under min, order back up to max in whole packs. Every line says why.
- Owner order page: vendor by vendor with totals, one button that puts every Amazon item in the cart, and Ordered ticks with who and when. The Owner page shows missed counts and "Supply order ready".

## [2.220.0] - 2026-10-26

User-facing theme: **Key Log: every key, every key ring, where everything is (Bill, 2026-10-26).** New app apps/keys.

### Added
- New Admin → Keys page (owner and Admin only): every key with its photo, name and notes; every key ring; and "Where is everything": each ring and who has it now, plus keys on no ring.
- Key rings have a home (a place or a person) and a check out / check in log saying who has it and since when.
- Taking a key photo: a live camera with a key box at 5x zoom where the phone allows it (Android), or the phone's own camera (iPhone 5x lens) and then crop to the box.
- The AI reads each key photo (type, keyway, brand, stamped code, cuts) and saves it on the key; you can fix any of it by hand.
- Find a key: take a photo; the closest 9 logged keys come up numbered, and the AI says which one matches (or none) for you to check.

## [2.219.0] - 2026-10-26

User-facing theme: **Inventory Review phase 3: Vendors, Price points and Flags tabs (Bill, 2026-10-26).** Initiative: inventory review.

### Added
- Inventory → Review has Vendors and Price points tabs with the same numbers as Categories. Tap a vendor or a price range to see its items in Inventory search.
- New Flags tab: what each flag means, its limit, and which categories, vendors and price ranges carry it right now. Managers can change a limit right there.
- Inventory search can filter by vendor and price range (from Review).

### Fixed
- The "All" line now shows the same totals on every tab.

## [2.218.0] - 2026-10-26

User-facing theme: **Inventory Review phase 2: Inventory → Review with a Categories tab (Bill, 2026-10-22).** Initiative: inventory review.

### Added
- New Inventory → Review page. For each category, see in, out, on hand, weeks of supply, stale, bulk, recovery and days to sell for the last week or the last 4 weeks, with flags for overstocked, short, stale-heavy, slowing and missing data.
- Tap a category to see its subcategories, then a subcategory to see its items in Inventory search. The stale number opens just the stale items.
- The flag limits are settings under Settings → Inventory → Inventory review.

### Changed
- The weekly inventory numbers now rebuild every night with the buying stats. No separate job is needed.

## [2.217.0] - 2026-10-26

User-facing theme: **Restoration needs estimates from every Processing path; search ignores spaces (Bill, 2026-10-26).** Fix-it lane x-resto-est.

### Changed
- Everything Processing sends to Restoration now needs estimates: the work, hours or parts cost, and what it's worth after, the same as Add item. This covers check-in, edit check-in, check in together, the product + check-in and the Goes to dropdown. The estimate shows in the Restoration queue.
- The Inventory item editor can't send an item to Restoration any more; it points you to the check-in, which asks for the estimates.
- Search ignores spaces: "barstool" finds "Bar Stool" in Inventory search and Add item.

### Fixed
- "Check in together" shows up again on a row that has the same product as other rows.
- On a phone, the Add items buttons fit on one line each.

## [2.216.0] - 2026-10-26

User-facing theme: **Inventory Review phase 1: what we keep on each sale, and nightly weekly inventory numbers (Bill, 2026-10-22).** Initiative: inventory review.

### Added
- Each sale now records what the store keeps after Thrift+ ThriftBucks, and how many ThriftBucks the item earned, so recovery numbers stop overstating member sales.
- A request in Dash → Requests fills that in for past sales; nothing about old sale prices changes.
- New nightly weekly inventory numbers by category, subcategory, vendor and price point: in, out, on hand, stale, bulk, sales, keep, and days to sell. Two years of history are built on the first run. This is the data for the coming Inventory → Review page.

## [2.215.2] - 2026-10-26

User-facing theme: **Claude models work in the AI router again (2026-10-26).** Fix-it lane r-anthropic-temperature.

### Fixed
- AI features set to a Claude model (e.g. Claude Haiku) work again; they were failing with a 'temperature' error before reaching Anthropic.

## [2.215.1] - 2026-10-22

User-facing theme: **Misfit filter takes quick adds; the + check-in asks about a wrong-looking retail (Bill, 2026-10-22).** Fix-it lane x-add-item-2.

### Fixed
- "Misfit only" in Find item now also shows PR Fix-it quick adds (untagged finds with no purchase order).
- Adding more of a product with the + button now asks about a retail that looks wrong (It is right / Fix it / No retail on tag) instead of failing, and a stopped check-in no longer leaves an empty row on the order.

## [2.215.0] - 2026-10-22

User-facing theme: **Add item is back: things we sell that came with no purchase order ("Misfit" items) (Bill, 2026-10-22).** Fix-it lane x-add-item.

### Added
- **Add item:** Find item > Add item adds things we sell that came with no purchase order ("Misfit" items). Search by name, brand or model, or scan a tag or barcode; each result shows a photo, the typical price and how many sold.
- **New products, fast:** not in the list? Copy a near match and edit it, or let the AI draft it from a rough title and an optional photo, in our exact categories. You check it before anything is saved.
- **Check-in like Processing:** quantity, condition, Floor / Back stock / Restoration, a suggested price from what it (or similar items) sold for, the retail check, and the tags print. Restoration needs estimates: the work, hours or parts cost, and what it's worth after.
- **Find item:** a "Misfit only" switch, every item shows who checked it in and when, and Find item now works on a phone (cards instead of the wide table).

## [2.214.1] - 2026-10-22

User-facing theme: **Dashboard cards flip without moving the page (Bill, 2026-10-22).** Fix-it lane x-dash-flipfix.

### Fixed
- Turning a Dashboard card over no longer pushes the rest of the screen around; the card now flips inside its own space.

## [2.214.0] - 2026-10-22

User-facing theme: **Social Studio posts on more channels: Instagram, Google Business Profile, Nextdoor and TikTok beside Facebook (Bill, 2026-10-22).** Initiative: retail_tags_and_social (phase 6).

### Added
- **More channels:** Post it now covers Instagram, Google Business Profile, Nextdoor and TikTok as well as Facebook. Each gets its own wording (local hashtags on Instagram and TikTok, short text for Google) and photos in its size: tall 9:16 for Stories and TikTok, 4:3 for Google.
- **One channel at a time:** pick a channel, copy, post, paste its link. Post it then moves to the next channel.
- **Numbers per channel:** numbers are typed per channel, and the Numbers page shows which channel does best.
- **Settings:** choose the channels in Settings > Store > Social Studio (Facebook, Instagram and Google to start). Open each account first.

## [2.213.0] - 2026-10-22

User-facing theme: **Dashboard is one screen: Sales on the left, the four department cards on the right (Bill, 2026-10-22).** Fix-it lane x-dash-cards.

### Changed
- **One screen:** Sales on the left, the four department cards on the right (stacked on phone). Today's focus is gone; everyone sees the department cards and goals.
- **One number per card** for this week (Monday to today) against its goal: Buying purchased inventory, Processing processed inventory at our price, Restoration items finished, Retail quality score. Card weeks now run Monday to today, the same week as the day row.
- **Flip:** the corner button on each card and on Sales turns it over to past weeks, so the front stays small.

### Added
- **Details:** tap a card's number, a day or a week to see what's behind it: Buying's orders with cost (each opens its order), who processed what with price and retail (opens their items in Inventory search), and who restored what with the value added.

### Fixed
- Retail's Spot / Do / Cross summary and the Dashboard load much faster.
- On Sundays the sales "This Week" showed an empty week.

## [2.212.0] - 2026-10-22

User-facing theme: **Social Studio post numbers, a spend ledger, and a Social card on the Owner page (Bill, 2026-10-22).** Initiative: retail_tags_and_social (phase 5).

### Added
- **Post numbers:** each posted post takes its Facebook numbers after 1 day and after 7 days (reach, reactions, comments, shares, messages, link clicks); the week shows "Numbers due" until they're typed.
- **Numbers page** in Social Studio: the best posts, which post types and categories do best, and a rough read on whether post days sell more than the same weekday without a post (with how many days it rests on).
- **Marketing spend ledger** (boosts, print, events), $0 to start; only the owner adds to it.
- **Owner page Social card:** this week's posts, reach, engagement, the best post, spend, and the sales read.

## [2.211.0] - 2026-10-22

User-facing theme: **Social Studio suggests post ideas from what's in the store (Bill, 2026-10-22).** Initiative: retail_tags_and_social (phase 4).

### Added
- **Post ideas:** Social Studio suggests 3 to 5 post ideas a day from what's in the store: new stock with prices, the week's photos, loads coming, sales and the season. Each comes with its photos and a list of what to photograph. Tap Use this idea to fill in the post. The ideas are written each posting morning, so they're waiting in Today's post.
- **Fast AI buttons** under the hook and the words (New hooks, Shorter, Another take) give 3 options in a few seconds.
- **Post it on a desk** opens a side drawer: copy the text, then copy, drag or download the photos into Facebook.
- The AI runs on Gemini 3.8 Flash (about 1.4 cents per day's ideas); it shows under AI spend on the Owner page and can be changed in Settings → AI.

## [2.210.2] - 2026-10-22

User-facing theme: **The camera turns off the moment you leave the app (Bill, 2026-10-22).** Outside initiatives.

### Fixed
- **Thrift+ Member, Thrift+ Staff and Social Studio scanners (and the selfie camera):** switching apps, locking the phone or closing the app now stops the camera right away. Before, the phone could keep showing "A site is using your camera" after the app was closed, because the camera was only released on the page's next screen update, which a hidden page may never run.

## [2.210.1] - 2026-10-22

User-facing theme: **Staff see the department goals on the Dashboard again (Bill, 2026-10-22).** Outside initiatives.

### Fixed
- **Dashboard:** the weekly department cards and goals show for everyone again (v2.200.0 had made them owner-only), under Today's focus.

## [2.210.0] - 2026-10-22

User-facing theme: **Social Studio becomes a phone app with tag scans and photo tags (Bill, 2026-10-22).** Initiative: retail_tags_and_social (phase 3).

### Added
- **Social Studio phone app:** open dash.ecothrift.us/social and add it to the home screen. The buttons at the bottom are Post, Photos, Scan, Schedule and Me.
- **Scan a tag** with the camera, take photos of the item, and each photo carries its tag: price, retail (only when it passed the retail check), Thrift+ 3-day returns or AS IS, and today's ThriftBucks for Thrift+ members.
- **Edit any photo:** crop, turn, brighten, and move or hide its tag.

### Changed
- **The fixed post frames are gone;** each photo goes out on its own (this also removes the old frame line that said members "earn" ThriftBucks).
- **Thrift+ Member app:** an item shows its retail only when the tag may print it (it passed the retail check), so the app and the tag always agree.

### Fixed
- Two checks that failed since the last releases: a stray dash in the post editor, and the copy rule mistaking the register's Cover for the retired Thrift+ "cover".

## [2.209.1] - 2026-10-22

User-facing theme: **Checklists with photos save again (Carrie's "Could not save", 2026-10-22).** Outside initiatives.

### Fixed
- **Checklist photos:** a full-size phone photo made the checklist too big to save ("Could not save."). Photos are now shrunk on the phone before they're sent (long side 1,600 px), and the server takes larger saves.

## [2.209.0] - 2026-10-22

User-facing theme: **Cash by bill and coin, blind drawer counts, and Cover at the register (Bill, 2026-10-21, critic review point 3).** Outside initiatives (critic-review release list).

### Added
- **Cash by bill and coin:** the cashier taps the bills and coins the customer hands over; Dash says exactly what change to give from what's in the drawer, and keeps the drawer's contents by bill and coin. Typing an amount still works.
- **Blind drawer counts:** opening, handoff and closing counts are done without seeing what Dash expects; the difference by bill and coin shows after. A close more than $5 off needs a note (an owner setting).
- **Handoffs count the bills only;** coins are counted at the end of the day in the office.
- **Paid in / Paid out** on the Drawers page, and cash drops, always say why.
- **The office close:** bills by hand, coins by coin or the coin counter's total; the till comes out of the office drawer at opening, drops and the closing count go back into it, all in the office ledger.
- **Cover:** someone stepping in at a register taps Cover and types their own register PIN once. An orange banner says "Covered by …" and the sales made meanwhile are theirs (Transactions shows "covering for …"). It ends when the drawer's own cashier taps Back with their PIN, after 10 minutes with no sales, or when the drawer is handed off or closed.
- Settings → Store → Register money (owner only): the close-note amount and the discount cap.

## [2.208.0] - 2026-10-22

User-facing theme: **View as: the owner sees Dash exactly as any employee does (Bill, 2026-10-21).** Outside initiatives.

### Added
- **View as:** from the account menu, the eye next to a person in Users, or their drawer, see Dash exactly as that employee does (their menu, Today, Dashboard, Thrift+ Staff) without signing out.
- While viewing, nothing can be saved, sent or punched. A bright band across the top says who you're viewing, with **Back to Bill**. It ends on Back, on sign-out, or after 2 hours, and each start and stop is logged on the person's history.

### Fixed
- Stray dashes in the Tag errors and Social Studio screens (house punctuation rule).

## [2.207.1] - 2026-10-22

User-facing theme: **Print server 1.9.9: retail on price tags (Bill, 2026-10-22).** Install it on every register and the processing label PCs: Settings → Printing → Download.

### Changed
- **Print server 1.9.9** (published to Settings → Printing): price tags print "Retail $x" above the logo when Dash sends a checked retail (tag truth, v2.207.0).

## [2.207.0] - 2026-10-21

User-facing theme: **Honest retail on tags, a Social Studio for a post a day, and a wider tax screen (Bill, 2026-10-21).** Initiative: retail_tags_and_social (phases 1 and 2).

### Added
- **Retail check at check-in:** check-in stops on a retail that looks wrong (over 6× the tag, over 2× what that product usually carries, or a guessed retail) and asks: it's right, fix it, or no retail on the tag.
- **Retail on tags** prints only when the retail passed that check (Settings → Inventory). Registers need the next print server to show it.
- **Bad tags:** report one from Today, from section checks and cross-checks, or at the register: scan it, pick why, add a photo if you like. It lands on PR Fix-it with who checked it in, the truck, the manifest row and the pallet. New Inventory → Tag errors page; Retail QA shows the week's tag errors by processor and by truck.
- **Fresh-tag check** (new daily Retail routine): 10 items from the last processing day; misses go to PR Fix-it and count in Retail QA's Do score.
- **Studios → Social Studio:** a post a day Tue-Sat, each with a type and a category from what's on the floor; a photo library (shoot on the floor, build the post later); branded frames with photo spots and a checklist of what's missing; one tap copies the text and saves the pictures, and pasting the Facebook link marks it posted. New "Today's post" Retail routine, due 11:30.

### Changed
- **Sales tax screen** uses the full width on a computer (two columns) and shows each day as a card on a phone.
- **Register:** with the line sale off, the four tiles sit in two even rows.

## [2.206.0] - 2026-10-21

User-facing theme: **B-Stock disputes from Dash, a restoration list, estimated stock without a full count, and online sales leaving inventory (Bill, 2026-10-21, critic review point 2).** Outside initiatives (critic-review release list).

### Added
- **B-Stock disputes** (Finish truck → B-Stock dispute): one link shows B-Stock every missing or damaged line in their layout, with pallet photos, the truck photo and BOL, and Excel or zip downloads. Dash records the dispute's status, B-Stock's dispute ID and the refund, and shows when B-Stock opened the link and what they downloaded.
- **Restoration list** (Restoration → Restoration list): every item in restoration, oldest first, with what was done (tested, assembled, repaired, salvaged), where it goes next and how many days it has been there; finished items show where they landed.
- **Shrink by age:** estimated stock on hand without a full count. A shelf item not seen for 90 to 180 days counts as partly gone, and lost past 180 days; items the last count couldn't find count as lost unless marked back stock. The days and percentages are your settings (Settings → Inventory → Shrink by age).
- **Sold online** (Online Sales → Listings → Sold online): record an item sold on Facebook or elsewhere online and paid there; it leaves inventory, with Undo. Every sale now records where it happened (in store, or an online hold paid at the register), and marking a listing sold takes its item out of inventory too.

### Changed
- **Finish truck, the Pallets window and the dispute page** work on a phone as well as a computer.

## [2.205.1] - 2026-10-21

User-facing theme: **Print server 1.9.8: COPY band on reprints and the tax-exempt line (Bill, 2026-10-21).** Install it on every register (REG-01, REG-02, TRAIN): Settings → Printing → Download.

### Changed
- **Print server 1.9.8** (published to Settings → Printing): reprinted receipts print a big "COPY - NOT THE ORIGINAL" band at the top and bottom; tax-exempt sales print "Tax exempt: <organization> #<number>" under the totals.

## [2.205.0] - 2026-10-21

User-facing theme: **Tax-exempt sales for non-profits (Bill, 2026-10-21).** Outside initiatives.

### Added
- **Tax exempt sale:** tap "Tax exempt sale" on the register and enter the organization's name and its tax-exempt certificate number (or take a photo of the certificate). The whole sale is untaxed, and Dash keeps who did it.
- **Receipt** says "Tax exempt: <organization> #<number>" (needs the updated print server 1.9.8).
- **Transactions** shows the organization and number, with a link to the certificate photo.
- **Sales tax report and CSV** list every tax-exempt sale with the organization and number.

## [2.204.0] - 2026-10-21

User-facing theme: **No tax on a line, for pop (Bill, 2026-10-21).** Outside initiatives.

### Added
- **No tax on a line:** tap "No tax" on any cart line at the Terminal (pop, for example) and the rest of the sale is taxed as usual. The receipt and Transactions say "No tax", and the sales tax report shows Exempt sales separately (also in the CSV).

## [2.203.0] - 2026-10-21

User-facing theme: **Managers approve with their own PIN, Thrift+-paid sales say so, and the register never fails silently (Bill, 2026-10-21, critic review point 3).** Outside initiatives (critic-review release list).

### Added
- **Manager OK:** price changes at the register, discounts over 20% (an owner setting) and every void need a manager's register PIN and a reason; Dash keeps who asked, who approved, when and why. Five wrong PINs lock PIN entry on that register only, for 15 minutes. A voided sale shows who voided it, when and why.
- **Paid with Thrift+:** when Thrift+ credit or ThriftBucks cover the whole sale, the register shows "Nothing to pay" and one button, "Complete: paid with Thrift+"; no cash step, the drawer stays shut, and the receipt, Transactions and sale detail say "Paid with ThriftBucks …" / "Thrift+ credit $…". A Requests item fixes the one past sale recorded as cash.
- **Print failures are loud:** when a receipt doesn't print, the register shows a box that stays (and says the drawer didn't open), with Print again and Open drawer; every failure is logged.
- **Open drawer** button at the register; Dash logs who and when.
- **Reprints** are marked COPY and logged.

### Changed
- **Late returns need a manager's own PIN** (or the owner signed in) and show who allowed them; the shared owner PIN is gone.
- **Every discount names its reason;** "In-store credit (return)" is no longer picked for you.

## [2.202.0] - 2026-10-21

User-facing theme: **A backlog page for parked work, and a big cleanup of dead pages (Bill, 2026-10-21, critic review point 7).** Outside initiatives (critic-review release list).

### Added
- **Backlog page** (`.ai/initiatives/backlog.md`): the parked areas (Documents, Deliveries, the model factory, Online Sales, Consignment), with what's built and what's left.

### Removed
- Old unused pages and code (about 14,000 lines): the old inventory workbench, the old item list, web orders, product review, the old TARS studio, card batch printing, and about 25 old links that only forwarded elsewhere. Nothing you use changes.
- The "All-Time Revenue History (DB1 + DB2 + DB3)" panel on Transactions.

## [2.201.0] - 2026-10-21

User-facing theme: **Thrift+ guardrails at the register and alerts for the owner (Bill, 2026-10-21, critic review point 6).** Outside initiatives (critic-review release list).

### Added
- **"Member is here":** a member found by name or phone keeps their ThriftBucks until the cashier taps Member is here (logged with who tapped). Their QR still spends at once.
- **Returns on the member card:** return trips in the last 30 days, with a warning to staff at 3 (both numbers are your settings in Settings → Thrift+). A warning only.
- **Owner page alerts:** Needs you warns when the nightly ThriftBucks run didn't finish, or a member sale's ThriftBucks were never recorded.

### Changed
- **Deleting a member account stays the owner's alone;** everyone else uses Deactivate, which keeps everything.

## [2.200.0] - 2026-10-21

User-facing theme: **The Dashboard is for staff: today's sales and one focus number per department (Bill, 2026-10-21, critic review point 4).** Outside initiatives (critic-review release list).

### Changed
- **Dashboard:** today's and past weeks' sales, plus one focus number per department (items sold today, items processed today, restoration jobs finished today, buying as % of processed this week), each beside the same day last week. You pick each department's number in Settings → Store → Dashboard. Two tiles per row on a phone, four on a computer.
- The weekly department cards and goals still show, for the owner only.

## [2.199.0] - 2026-10-21

User-facing theme: **A real schedule with flexible hours, recorded call-ins, and a handbook that matches (Bill, 2026-10-21, critic review point 5).** Outside initiatives (critic-review release list).

### Added
- **People → Schedule:** managers build each week (Copy last week, Fill from usual shifts). Retail shifts are fixed; other departments flex (a setting). Week grid on a computer, one day at a time on a phone.
- **Call-ins and no-shows** are recorded with the reason; each person's call-ins over 30 and 90 days show beside them.
- **My week** on the Me page for every staff member.

### Changed
- **Me page** uses two columns on a computer (one on a phone).
- **Handbook draft** now says: no sick leave, the schedule and call-in rules, overtime at 1.5. Publish a new handbook version (People → Onboarding → Handbook) so staff sign it.

## [2.198.0] - 2026-10-21

User-facing theme: **Staff messages in Dash, with one-time secrets for register PINs (Bill, 2026-10-21).** Outside initiatives (critic-review release list).

### Added
- **Staff messages:** an envelope at the top of Dash and Thrift+ Staff shows unread messages. The owner and managers can message one person or a whole department, anyone can reply, and you can see who read each message. Also on the Me page. All inside Dash: no email or texts.
- **One-time secrets:** a message can carry a secret (like a PIN) that the person sees once with Show; Dash records when and on which device, then deletes it.
- **Owner request "Issue register PINs":** gives each named manager a PIN and sends it to them once in Dash. Nobody else ever sees the PIN.

## [2.197.0] - 2026-10-21

User-facing theme: **Pay numbers ready for QuickBooks, overtime at 1.5, and locked pay periods (Bill, 2026-10-21, critic review point 5).** Outside initiatives (critic-review release list).

### Added
- **QuickBooks numbers** (Time & payroll → QuickBooks numbers): each person's regular hours, overtime hours, rate and gross for a pay period, with Copy and CSV, ready to type into QuickBooks Online.
- **Close a pay period** to lock its time entries until you reopen it.
- **Every change to a time entry is recorded** (who, when, before and after), shown in the edit dialog.

### Changed
- **Overtime past 40 a week is paid at 1.5** everywhere pay shows.
- **Nobody can change their own time;** they ask, and a manager changes it.

### Removed
- **Sick leave** (Eco-Thrift doesn't offer it).

## [2.196.0] - 2026-10-21

User-facing theme: **An Owner page for Bill, AI spend on it, and the morning brief retired (Bill, 2026-10-21, critic review points 4 and 9).** Outside initiatives (critic-review release list); standards T37 partly done.

### Added
- **Owner page** (owner only, in the menu next to Dashboard): this week's and month's Net item sales, buying and processing against your targets (buying 40-50% of processing, processing 120% of sales; an owner setting), labor, what Thrift+ members are owed and its 8-week trend, everything waiting on you (Requests, time changes, people over their hours, late returns, offers, check-ins, data checks, site errors), the latest site errors, and links to every owner page. One column on a phone (Needs you first), two on a computer.
- **AI spend:** every AI call is recorded (feature, who or which job, cost) and shown on the Owner page for Today / This week / This month, by feature and by who.

### Removed
- **The morning brief** (unused). The Owner page replaces it; Reports keeps Sales tax. Old /brief links open the Owner page.

## [2.195.0] - 2026-10-21

User-facing theme: **The store's own date after 7 PM, tax refunds on the tax screen, and no Summer 50% tile (Bill, 2026-10-21, critic review point 8).** Outside initiatives (critic-review release list).

### Fixed
- **Evening dates:** after about 7 PM, new drawers, the dashboard's "Today", the open-drawer alert and week hours use the store's date, not tomorrow's.

### Changed
- **Sales tax screen:** shows the tax refunded on Thrift+ returns and the tax collected after refunds (also in the CSV and by day), beside the gross numbers.
- **Sales on the register:** the "Summer 50% off" tile is gone unless you turn it on. Sale names and percents are your settings (Settings → Store → Sales), and only you can turn the store sale on or off.

## [2.194.0] - 2026-10-21

User-facing theme: **Pallet numbers through processing, and finishing a truck on one screen (Bill, 2026-10-21, critic review point 2).** Outside initiatives (critic-review release list).

### Added
- **Pallet numbers:** Receiving records each pallet's label number as it comes off the truck (the manifest's pallet ids are offered). Processing shows the pallet being worked and, pallet by pallet, what arrived against the manifest, with a running missing % as each pallet is finished. Every item knows the pallet it came off.
- **Finish a truck** (Orders → a truck → Finish truck): what the manifest listed, what B-Stock took off (unfulfilled), what arrived, what's missing or broken, and extras, in units and dollars. "What we can expect back" uses B-Stock's rule: 95% of the sale price, no fees or shipping, after the first 5% of the load (both are settings in Settings → Inventory → Truck finalize). Mark a truck finalized to freeze its numbers; a manager can reopen it.

## [2.193.1] - 2026-10-21

User-facing theme: **A database backup before the first deploy of each day (Bill, 2026-10-21, critic review point 8).** Outside initiatives (critic-review release list).

### Changed
- **Deploys:** the first deploy each day (store time) takes a Heroku database backup first; later deploys that day skip it, and the deploy prints one line saying which. A deploy with nothing new stops before the backup. `deploy.bat --dry-run` shows the decision and pushes nothing.

## [2.193.0] - 2026-10-21

User-facing theme: **A Me page for every staff login (Bill, 2026-10-21, critic review point 3).** Outside initiatives (critic-review release list).

### Added
- **Me page** (click your name in the account menu, or the Me tab in Thrift+ Staff): your details and emergency contact, change password, set your register PIN, Hours & pay, your shifts, onboarding and check-ins, and **Sign out on all devices**.
- An Admin can clear a forgotten register PIN on the employee's drawer.

## [2.192.0] - 2026-10-21

User-facing theme: **Lock the till: finished sales and drawers are protected, and the server checks the money (Bill, 2026-10-21, critic review point 3).** Outside initiatives (critic-review release list).

### Changed
- **Only managers can change or delete a finished sale or a drawer.** Cashiers ring sales through the register as before.
- **The server works out the change** from the cash handed over and refuses amounts that don't add up; receipts show the change.
- **Drawer counts and drops are checked:** bad numbers get a plain message, drops need cash and an open drawer, a handoff must go to a real staff member.

### Fixed
- **A double tap on Complete can no longer count a sale twice.**
- **The supplemental drawer Audit / Recount records what was counted** (it was recording $0); short and over are kept apart.

## [2.191.0] - 2026-10-21

User-facing theme: **Errors can't be missed, a crash never leaves a blank page, and cashiers start at the register (Bill, 2026-10-21, critic review point 8).** Outside initiatives (critic-review release list).

### Changed
- **Error messages stay on screen** until you close them (X), so a "payment failed" can't be missed. Success messages still fade.
- **Cashiers signing in on a register start at the Terminal**, in the Cashier menu, not Buying. Each person's menu choice is remembered for them, not shared by everyone on that computer.

### Added
- **Crash screen:** if a screen crashes, Dash shows "Something went wrong" with Reload instead of a blank page. After a deploy, an open tab shows "A new version of Dash is ready" with Reload. The public site does the same.
- **Errors recorded for the owner:** server errors and screen crashes, with a count and the latest ones (shown on the Owner page when it lands).

## [2.190.0] - 2026-10-21

User-facing theme: **Every staff member can have their own register PIN (Bill, 2026-10-21, critic review point 3).** Outside initiatives (critic-review release list).

### Added
- **Register PIN per person:** each staff member can have their own 4-6 digit register PIN (set on the Me page, coming next). It is kept scrambled; a PIN alone says who it is; five wrong tries lock PIN entry on that register for 15 minutes (only that register). The register will use it for manager approvals and Cover.
- **Docs:** the critic-review digest (Bill's decisions, point by point, and the release list) and the B-Stock dispute material.

## [2.189.3] - 2026-10-21

User-facing theme: **Dash moves between PCs cleanly: one file says where things are on each machine, and nothing else names a drive; nothing changes on screen (master's D21, Bill 2026-10-21).** Standards T77-T79.

### Added
- **`docs/machines.md`** (D21): the Bench row (computer name, board UUID), current build machine Bench, the tool paths scripts may need (psql 18, headless Edge), and a ship and deploy log that starts with one history row for v1.0.0-v2.189.2. Each ship and deploy adds a row from now on.
- **Path lint:** `python scripts/dev/lean_test.py paths` fails when a tracked file holds a drive-letter path; it runs in the `quick` and `ship` suites. It skips `docs/machines.md`, every `CHANGELOG.md`, `.ai/comm/` and archive or retired folders.

### Changed
- **Relative paths everywhere else:** master's files are written `{master}/...`, this repo's paths are repo-relative, and the main checkout is found with `git worktree list` (AGENTS.md, `.ai/` docs and protocols, the runner protocol, reports, notebooks, the env-sync script headers).
- **Protocols re-copied from master** with this repo's steps kept: startup v1.2 (checks which machine it is on), ship v4 and deploy v4 (a log row each), and the header and path updates check_comm v4.1, standards-review v1.1, env-sync v1.2, initiative-create v1.1, initiative-review v2.1.
- **Print server installer:** the old V2 folders are found on the system drive (`%SystemDrive%`) instead of a written `C:`; same result on every store PC. No print-server version change.
- `.claude/launch.json`: dropped eight dev-server entries for finished worktrees.

## [2.189.2] - 2026-10-21

User-facing theme: **Clear history on a TARS item now clears an action's own "started" line when it was stamped in the same clock tick as the action, and the tests that failed now and then pass every time (Bill, 2026-10-21).** Outside initiatives (TARS, tests).

### Fixed
- **TARS history, Clear history:** history lines were split by action using the clock, so an action's own "started" line, stamped in the same clock tick as the action, counted toward the action before it and was never cleared as replaced. Lines are now split by the order they were written (the action's "started" line id); time is only the fallback for an action with no such line. Found by a test that failed now and then.

### Tests
- Made the known flaky tests reliable without loosening what they check: the TARS Clear history test gets a coarse-clock twin that fails on the old code; the routines "mine" overlap test pins Thursday 1 pm instead of reading the clock (it failed after 3 pm); the Thrift+ scanner's 3-second Scan again window runs on a test clock instead of a real wait; the Requests, Hold detail and scanner tests fill text boxes in one change where typing is not the point, and the scanner count-up lands at once; the no-dashes check reads files in parallel without jsdom; B-Stock pull runner waits up to 5 s for its mocked requests; the webstore pickup-code test no longer fails on an all-digit code (about 1 run in 22).

## [2.189.1] - 2026-10-21

User-facing theme: **Dash runs on Heroku's newest stack; nothing changes on screen (Bill, 2026-10-21).** Standards T29.

### Changed
- **Heroku stack heroku-24 → heroku-26** (Ubuntu 26.04), after the Python 3.14 and Node 24 move in v2.189.0. This release is the first build on it.

## [2.189.0] - 2026-10-20

User-facing theme: **Dash runs on current software underneath; nothing changes on screen (Bill, 2026-10-20: "do it").** Standards T25-T28, T30, T33.

### Changed
- **Python 3.14** (`.python-version`), **Django 5.2.18** (LTS), DRF 3.18.3, simplejwt 5.5.1, django-cors-headers 4.9.0, django-filter 26.2, dj-database-url 3.1.2, gunicorn 26.2.0, whitenoise 6.12.0, Pillow 11.3.0.
- **psycopg 3.3.6** replaces psycopg2: the bulk buying upsert and the old import commands use psycopg 3; two category-stats queries use `= ANY(%s)` (psycopg 3 refuses a tuple for `IN %s`).
- **Exact version pins** for every Python package (pymupdf 1.28.2, anthropic 1.15.0, openai 3.35.1, bleach 6.4.0, requests 2.34.2, msal 1.39.0, PySocks 1.7.1, pytest 9.1.1, pytest-django 4.14.0).
- **Node 24** (`engines` node 24.x, npm 11.x); MUI 7.3.11, MUI X 8.29.5, Vite 7.3.7, Vitest 4.1.12 (React stays 18.3).
- `CheckConstraint(check=...)` becomes `condition=...` (Django 6 deprecation); no schema change.
- The Heroku stack move (heroku-26, T29) is its own release next.

## [2.188.1] - 2026-10-20

User-facing theme: **Sales are counted the way the owner thinks about them: item sales to match buying spend, with Thrift+ as extra (Bill, 2026-10-20).** Outside initiatives (POS, Thrift+).

### Changed
- **Dashboard Sales is now Net item sales:** each item's price after markdowns, minus all the ThriftBucks it collected (kept or redeemed instantly), minus 3-day returns on the day they happen. The weekly goal, the chart and the AI brief use it. Two small lines under it show **Returns** and **Thrift+ revenue** for the same period.
- **Transactions totals** are one block for your filters: Item sales, Returns, Net item sales, Thrift+ revenue, Tax, Fees (customers paid / we pay, 1% of debit cards), and Paid with (cash, card as debit / credit / not set, Thrift+ credit, earlier ThriftBucks). Thrift+ revenue is the half not given on instant redemptions plus ThriftBucks that expire unused; a returned item takes back 80% of its item sales (and 80% of its Thrift+ revenue when it was redeemed instantly). Example: the $80 lamp with 35 ThriftBucks is $45.00 item sales.

### Added
- **Settings → Store: "Debit card fee we pay"** (default 1%).

## [2.188.0] - 2026-10-20

User-facing theme: **The register and returns plan (releases 2 and 3) and the Thrift+ revision Phases 2-4, shipped together (Bill, 2026-10-20: "the more that is done and can be ship/deployed together the better").** Outside initiatives (POS, Thrift+).

### Added
- **Suspend (register):** a button above the sale sets it aside and starts a new one. Each set-aside sale is a bookmark tab (member first name or "Sale", items, total, time). Click to bring it back; right-click to delete. Its items can't be sold on any register until it's back or deleted. Closing the drawer warns, and closing anyway deletes them.
- **Returns page** (Cashier menu, `/pos/returns`), built to be fast: find the receipt by the member (QR, name, phone, email), the receipt # / date / total, or an item (scan a tag or type words). The receipt opens split into **Returnable** and **AS IS**; tick what comes back (scan a tag to tick it), see the summary (credit, ThriftBucks), **Confirm**. Several items go back at once, and the member's view opens after.
- **Owner PIN** (Settings → Thrift+): the owner sets and resets it; anyone given it can OK a return past the 3 days. Five wrong tries lock it for 15 minutes; every use is logged. A late return asks for a reason and is recorded as a **mark against Retail** on the cashier who rang the sale, listed under **Late returns** (managers and the owner).
- **Thrift+ Member app bottom bar:** Scan · Bucks · My QR · Account. Account shows your name, phone and photo ("Ask at the register to change your photo") and Sign out.
- **"Put Thrift+ on your home screen"** card on phones (Install on Android, three picture steps on iPhone); hidden for 2 weeks when dismissed, always in Account, never inside the installed app.
- **Phone required:** a member with no mobile number (Google or older email joins) sees one "Add your mobile number" screen first: a 6-digit text, then it's saved.
- **Website sign-in** matches the app: Continue with Google, or your mobile number and a 6-digit text (email stays a small link for members who joined with one).
- **Our own texting number, built OFF:** sign-in codes from (888) 812-7905 with STOP and HELP answered, and a **Text sign-in link** button in the Staff app. Both stay off (`thrift_plus.own_number_codes`) until Twilio approves the toll-free verification; codes keep going through Verify.

### Fixed
- **Add to Home Screen** from any ecothrift.us page installs the Thrift+ app instead of making a bookmark.
- In the app, the selfie and signature steps show the right next step after each save.
- The register's old 3-day-return dialog is gone; returns live on the Returns page.

### Database
- pos 0037 (suspended sales), thriftplus 0027 (owner PIN, late-return marks) and 0028 (own-number codes, the switch seeded off). No existing data changes.

## [2.187.2] - 2026-10-20

User-facing theme: **Onboarding runs by itself once an offer is signed, with the owner's checklist, three pay levels and an overtime flag (Bill, 2026-10-20).** Initiative: hiring_onboarding.

### Added
- **Signing an offer does the rest:** the new hire gets their Dash login, the onboarding checklist, the 30/60/90-day check-ins and the first-day email (once). If something blocks it (no email, or a Dash account already uses it), the offer still signs and the applicant's history says why; Create employee and Start onboarding still work. Practice runs never send anything.
- **Catch-up request:** "Start hires whose offer was already signed" (Dash → Requests) starts the hires who got stuck before this and can set overtime allowances.
- **Three pay levels:** Entry $15–17, Senior $18–19, Manager $20+ (a setting only the owner edits). The level shows next to pay on the offer, Create employee, Add employee and the employee page, with a warning (never a block) when pay is outside its range. The 90-day review sets the level. Existing employees got the level their pay falls in.
- **Over their hours:** a big red flag when someone's week goes past 40 plus their overtime allowance (none unless set): on the kiosk, their Hours & pay, People, and the morning brief, with a link to fix the time entry ("Forgot to clock out?").

### Changed
- **The onboarding checklist** follows the owner's list: handbook; I-9; schedule; 2 T-shirts; first-day email and orientation day; QuickBooks; added to WhatsApp; signed in to Dash; first payroll, no issues (about 3 weeks in); the 30, 60 and 90-day check-ins (they tick themselves when signed or skipped); then emergency contact, time clock, kiosk badge, first clock-in, team intro, training and the Nebraska report. An edited checklist keeps its items and gains the new ones; onboardings already in progress are unchanged.

## [2.187.1] - 2026-10-20

User-facing theme: **Members at the register, simple (Bill, 2026-10-20: register and returns plan, release 1).** Outside initiatives (Thrift+).

### Added
- **Register: one "Thrift+ member" button.** Scan their QR or search by name, phone, email or member #, and they go on the sale. Tap the member to see their ThriftBucks, credit, trips and people, **Add a 2nd person**, or **Finalize** someone who joined online (just the ID check: Name matches, Photo matches, 18 or older, then **Match**).
- **Thrift+ members page** in the Cashier menu (`/pos/members`): look up any member and see the same view.
- **Refresh** on the register's cart: reloads the sale with the member's current ThriftBucks, credit and status.
- **Returns popup at checkout:** after a member's sale with a 3-day-return item, the cashier taps through "Say: Returns are valid through Fri Oct 23 and are 80% store credit" (with the closed-days note when it applies).

### Changed
- The register's "Thrift+ finish joining" and "Thrift+ 3-day return" buttons and the scan/phone boxes are gone; the one member button replaces them. Returns move to their own page next.

## [2.187.0] - 2026-10-20

User-facing theme: **The loose ends, all at once (Bill, 2026-10-20: "GET IT ALL DONE NOW").** Outside initiatives, plus standards T62 and T69.

### Added
- **Dash sign-in:** staff are signed out after 4 hours with no activity, checked on the server; registers and the time kiosk keep a longer 24-hour limit. The sign-in page then says "Signed out after 4 hours idle." Both limits are an owner-only setting (`auth.idle_hours`). Standards T69.

### Changed
- **Thrift+ Member app, Finish joining is required:** no skip and no ×. A pending member with steps left always lands on it when they open the app; only Sign out leaves it (rulebook J17).
- **One customer system:** the old separate customer record is retired; a website customer is now their Thrift+ member, which holds the confirmed email, notes and member number. Database update `thriftplus.0026` carries the 86 old records over and deletes nothing; the old table is dropped in a later release. Standards T62.
- **Register:** no more CUS- customer scans; the Thrift+ member QR is the customer on a sale.
- **Dash speed:** Dash loads page by page. The first download is about 80% smaller (4.9 MB to 0.9 MB), so Dash, the Thrift+ scanner and Thrift+ Staff start faster, especially on phones. The scanner's loading screen shows the version too.
- **Tests:** every test suite passes again (stale tests brought up to date, dashes in labels became plain hyphens, `tests_*.py` collected by pytest).
- **Docs:** the Thrift+ launch checklist and launch hub are archived (launched 10-16); the rulebook carries V10 (price words in ads) and the 10-16 production note from the main folder; adviser follow-up lines removed.

### Fixed
- **POS, already sold:** scanning a tag that's already sold, or the same tag twice, rings the next unsold unit of that item instead of showing "already sold" or selling one item twice. "Already sold" shows only when none is left. Raising a line's quantity adds the next real units, or says how many are left.
- **POS, completing a sale:** bad money amounts (letters, negatives, too many decimals, missing cash) get a clear message instead of a server error.
- **Buying:** deleting a B-Stock manifest also removes the AI category mappings that manifest created, so a CSV from the wrong marketplace leaves no wrong mappings behind. Mappings set by hand or seeded, and ones another manifest uses, are kept.
- **Charts** (dashboard, auction, inventory report, Thrift+ calculator) no longer log a size warning when they first draw.
- **Routines, My Work:** "due today" uses the date it's given, not the computer clock. Tests also lock in that Opening, Midday and Closing never get a second checklist for a day after someone finishes one.
- **Webstore:** the two index renames the database kept skipping are now a real update (`webstore.0021`).

## [2.186.3] - 2026-10-20

User-facing theme: **The member receipt says the last return day, the 80%, and that AS IS items are final (Bill, 2026-10-20).** Outside initiatives (Thrift+).

### Added
- **Receipt (print server 1.9.7):** inside the 3-DAY RETURN box: "Returns through Fri Oct 23 · 80% of value as store credit". Inside the SOLD AS IS box (and a non-member's ALL SALES FINAL box): "Items below are final sale and can't be returned." Still no solid black. Install 1.9.7 on REG-01, REG-02 and TRAIN (Settings → Printing → Download).
- **Dash** sends the last return day with every member receipt and reprint (`returns_until`); an older Dash leaves the print server to count sale day + 3.

## [2.186.2] - 2026-10-20

User-facing theme: **The text opt-in screenshot shows today's sign-in screen (Bill, 2026-10-20).** Outside initiatives (Thrift+).

### Changed
- **ecothrift.us/sms-opt-in.png:** retaken from the live sign-in screen, now with "At the store? Scan the store's sign-in QR" (v2.186.0). The text-message line under Send my code is unchanged, word for word, from what Twilio's toll-free review was given.

## [2.186.1] - 2026-10-20

User-facing theme: **When the store is closed on a day of a sale's 3-day return window, the member hears it at the sale (Bill, 2026-10-20).** Outside initiatives (Thrift+).

### Added
- **Register (Thrift+ panel):** when a member's sale has a closed day in its 3 days, a yellow box tells the cashier what to say, e.g. "Tell them: Heads up: we're closed Sun Oct 18 and Mon Oct 19. Returns for today's items end Sat Oct 17." The window itself stays 3 calendar days (rulebook W2).
- **Thrift+ Member app:** the same line shows under the 3-day returns badge on a returnable item.
- Closed days come from Dash **Settings → Hours** (the open-day checkboxes and Holiday hours), so a holiday closure added there shows up on its own.

### Fixed
- **Settings → Hours:** with every weekday ticked open (7 days a week), Sunday was still counted as closed. An empty closed-day list now means open every day.

## [2.186.0] - 2026-10-20

User-facing theme: **The Thrift+ Staff app finds anyone and fixes things fast: one search box, a sign-in QR, retake photo, edit name or phone; the version in the corner (Bill, 2026-10-20).** Thrift+ revision, Phase 1.

### Added
- **Find (Thrift+ Staff):** the bar is now **Find · Scan · Join QR**. One box finds **anyone with Thrift+**, still to finish or already a member: a name, any part of the phone number, an email, or the member number; or scan their member QR. The newest online joins show underneath. A member's QR opens their sheet; someone still to finish goes to the ID check.
- **Quick fixes on a person's sheet**, for any staff member: **Check their ID now**, **Sign-in QR**, **Retake photo** (or Take their photo), **Edit name or phone** (a number typed by staff counts as checked in person; never one already on another membership), and Resend join email for email joins.
- **Sign-in QR:** works once, for five minutes, with a countdown. In the Thrift+ app the member taps **At the store? Scan the store's sign-in QR** and is signed straight in; with no app, the phone's camera signs that browser in. Nothing is emailed or texted.
- **The version, small and grey in the bottom-right corner** of the member app and the Staff app, and in the ecothrift.us footer. It is off the splash screens.
- **One list of every join, sign-in and finalize surface** (`.ai/extended/thrift-plus-surfaces.md`), and a ship rule: a change to any of them ships only when every row is updated.

### Changed
- The Staff app's Finalize and Members tabs folded into Find (the old addresses open Find). Dash's sidebar link opens Find.
- **Website and Dash sign-in stays alive while it is used:** a refresh after a day hands out a fresh week, instead of signing everyone out a week after they signed in.
- The register's pending-join message says what's left: "check their photo ID against their photo".

### Fixed
- The register's "Finish on the store phone" QR now shows for people who already took their selfie and signed in the app (the usual case).
- A person's sheet no longer says "Signed in" to the app for a session that was ended.

## [2.185.2] - 2026-10-20

User-facing theme: **The owner can allow a late Thrift+ return at the register (Bill, 2026-10-20: bought Friday, closed Sunday and Monday, back Tuesday).** Outside initiatives (Thrift+).

### Added
- **Thrift+ 3-day return (register):** an item whose only problem is the 3 days can now be picked when the owner is signed in. Tick **Owner OK: late return** and say why (required), then give the credit. Cashiers still see it greyed out with the reason. The server already allowed this for the owner only, with a note, and logs who allowed it (rulebook O1, W2).

## [2.185.1] - 2026-10-20

User-facing theme: **The text opt-in screenshot Twilio's reviewers were given now opens (Bill, 2026-10-20).** Outside initiatives (Thrift+).

### Added
- **ecothrift.us/sms-opt-in.png:** a screenshot of the live Thrift+ sign-in screen (Continue with Google, Mobile number, Send my code, and the text-message line with Terms and Privacy), the opt-in proof in the toll-free verification.

## [2.185.0] - 2026-10-20

User-facing theme: **Thrift+ is phone or Google, and the website says how our texts work, for Twilio's toll-free review (Bill, 2026-10-20).** Outside initiatives (Thrift+).

### Changed
- **Thrift+ sign-in and join:** Continue with Google, or a **Mobile number** (the phone's number pad, "We'll text you a 6-digit code."). Joining no longer takes an email. Members who joined by email before tap **Joined with an email? Use your email** on the sign-in screen.
- **Under every Send my code:** "A phone number gets one text with your code each time you ask. Msg & data rates may apply. Reply STOP to cancel, HELP for help. Terms · Privacy".
- **/privacy (Text messages):** we text only a Thrift+ sign-in code or link you ask for; we do not share mobile numbers or text-message consent with third parties or affiliates for marketing or promotional purposes; Twilio delivers the texts; STOP and HELP.
- **/terms (store terms, Text messages):** who sends (our own toll-free number), what, how often, rates, STOP and HELP with the store phone and email, texts optional (Google instead), and the no-sharing line.
- **Rulebook:** J18 (phone or Google; our own toll-free number, (888) 812-7905, verification submitted 10-20).

## [2.184.1] - 2026-10-20

User-facing theme: **Clear my scans no longer hides a scan made in the same instant as the clear (found by a test that failed now and then).** Outside initiatives (Thrift+).

### Fixed
- **Thrift+ Member, Clear my scans:** the clear hid scans by time, so a scan stamped in the same clock tick as the clear was hidden too. It now remembers the last scan it hid (by scan number). A small database update (migration 0024) fills that in for members who already cleared, so the same scans stay hidden.

## [2.184.0] - 2026-10-19

User-facing theme: **A tidier sidebar (daily pages on top, a small Setup section below) and Text the offer, like the interview text (Bill, 2026-10-19).** Outside initiatives (navigation, People).

### Added
- **Text the offer (People):** an open offer's card has **Text the offer**. It opens the same dialog as the interview text: on a phone, **Open text message** with the number and the words filled in; anywhere, tap to copy the number and the message (the offer's private link, one text). **Text sent** puts it on the history.

### Changed
- **Sidebar, Cashier:** Terminal, Thrift+ Staff, Transactions, Drawers and Cash management on top; **Setup** below with Test terminal, Printables, POS setup and Thrift+; Command Center after a line.
- **Sidebar, People:** Users, Applicants, Interviews, Onboarding and Check-ins on top; **Setup** below with Payroll deductions, Jobs & careers page and Emails.
- "Cash Management" reads "Cash management", like the other pages. Workspace descriptions in the switcher match what is in them (Admin no longer lists Users; Studios lists announcements).

## [2.183.0] - 2026-10-19

User-facing theme: **The Transactions page shows totals, Thrift+ members and their ThriftBucks, and finds a sale by receipt or member name (Bill, 2026-10-19).** Outside initiatives (POS).

### Added
- **Totals strip** on Transactions: sales, total, average sale, each payment method, Thrift+ sales and voided, for whatever filters are set (completed sales only).
- **Date chips:** Today, Yesterday, This week, This month, Last 30 days, All time.
- **Thrift+ columns:** the member's name, ThriftBucks **Earned**, **Used** (kept ThriftBucks and Thrift+ credit) and **Instant** (taken off right away). Blank for guests.
- **One Search box** finds a receipt number or a member's name, and searches as you type.

### Changed
- The table fills most of the screen (compact rows, a smaller header, the "Press Enter" hint gone), and Status no longer cuts off to "Complet...".

## [2.182.5] - 2026-10-19

User-facing theme: **Both Thrift+ apps show their version on the splash screen, muted (Bill, 2026-10-19).** Outside initiatives (Thrift+).

### Added
- **Thrift+ Member and Thrift+ Staff:** the loading screen each app shows when it opens now has the version under the spinner in small grey text (for example v2.182.5), so anyone can tell which release a phone is running. The version comes from the release itself, set when the app is built. Dash's own loading screens are unchanged.

## [2.182.4] - 2026-10-19

User-facing theme: **Finalize is one screen: their photo with Retake, the ID check, a signature only if needed, Done, then Add a person; and the selfie camera opens in the installed app (Bill, 2026-10-19).** Outside initiatives (Thrift+).

### Changed
- **Finalize Thrift+ (Thrift+ Staff):** one screen for everyone after scanning or picking them: their photo (the selfie) with **Retake photo**, or **Take their photo** when there is none; the signature box only when they didn't sign in the app ("Signed the terms in the app." otherwise); **Name matches**, **Face matches the photo**, **18 or older**; then **Done**. The old four steps are gone. After Done: **Add a person** (first and last name, the ID, a photo, "Both are here, and … approves") or **Finalize another**.
- **The server** asks for the face check whenever a photo is on file (or a new photo), and for a signature only when there isn't one yet.

### Fixed
- **The selfie camera didn't open in the installed Thrift+ Member app:** the scanner kept the back camera open behind Finish joining, and phones open one camera at a time. The scanner now lets go of its camera while Finish joining is open, and the selfie camera tries once more if the camera is still busy.

## [2.182.3] - 2026-10-19

User-facing theme: **"Continue with Google" no longer stalls (Bill, 2026-10-19).** Outside initiatives (Thrift+).

### Fixed
- **Google sign-in stalled after picking the account:** the site's Cross-Origin-Opener-Policy header was Django's default "same-origin", which cuts the link between the page and Google's sign-in popup, so the sign-in never came back. It is now "same-origin-allow-popups", as Google's Identity Services require.

## [2.182.2] - 2026-10-19

User-facing theme: **The selfie camera has a face oval: "Fit your face in the oval", so the face is close enough to match the photo ID (Bill, 2026-10-19).** Outside initiatives (Thrift+).

### Changed
- **Finish joining → selfie:** "Take my selfie" opens the front camera inside the app with an oval to fit the face in ("Fit your face in the oval"), then "Take photo". The photo is cropped to the frame around the oval, so a face that fills the oval fills the photo (mirrored on screen like a mirror, not in the photo). Where the camera can't open in the app, the phone's own camera opens as before.
- **Continue with Google** is switched on (the Google client ID is set on Heroku).

## [2.182.1] - 2026-10-19

User-facing theme: **Thrift+ email sign-in limits now hold for their whole 15 minutes or hour, instead of ending about 5 minutes after the second try.** Outside initiatives (Thrift+).

### Fixed
- **Email sign-in limits keep their window:** the limits on sign-in emails (3 per 15 minutes and 6 an hour per email, 10 an hour per address) and on code tries (10 per 15 minutes per address) used `cache.incr`, which on the database cache re-saves the count with the default 5-minute timeout, so a count ended about 5 minutes after its second try. They now count in the same window-keeping counter as the phone-code limits (start and count stored, re-saved with the time left). Counts saved before this release still count.

## [2.182.0] - 2026-10-19

User-facing theme: **Join Thrift+ with Google, a phone or an email; take a selfie and sign in the app; at the register staff just scan, check the photo ID against the selfie, and tap Verified (Bill, 2026-10-19: "SMOOTH and CLEAR and SIMPLE").** Rule J17. Outside initiatives (Thrift+).

### Added
- **Join and Sign in (the Thrift+ Member app):** "Continue with Google", or first and last name plus one **Email or phone** box and "Send my code" (a 6-digit code by email, or by text through Twilio Verify; email is suggested first because it's free). The code signs them in on the spot. Google shows once its client ID is set; texts only to US numbers, with our own limits (30 s between texts, 5 an hour per number, 10 per address, a 15-minute lock after 5 wrong codes); answers never say whether someone is a member.
- **Finish joining in the app:** two steps, "Step 1 of 2": a **selfie** (front camera, sent as a JPEG) and a **signature** under the terms; then "Show this QR at the register with your photo ID." The Member QR has a "Finish joining" button while steps are left.
- **Finalize and the register's Finish joining:** for someone with a selfie and a signature: their selfie big, then "Name matches", "Face matches the selfie", "18 or older" and **Verified** (Retake photo if the selfie is bad). Otherwise the photo and signature are taken there as before. **No phone step**: the phone is optional everywhere. Finalize cards show the selfie and a "Ready: selfie + signed" chip.

### Changed
- **Confirmed** (Needs Finalize, never deleted after 24 hours) means the email **or** the phone was verified.
- **Terms and privacy (version October 19, 2026):** joining with Google, a mobile number or an email; the selfie and signature in the app; the only texts are sign-in codes the customer asks for ("Message and data rates may apply"); we never sell or share mobile numbers. The signed terms version is now 2026-10-19. Rule changes J4, J5, J11, X1 point to J17; the attorney confirms the in-app signature and selfie. (Rule "One way to join" renumbered J16; it shared J15.)
- **Docs:** the nightly ThriftBucks job (`recompute_rewards`, daily 07:00 UTC, added by the owner 10-19) is recorded; the Twilio Verify keys are documented (the old texting sender stays off).

## [2.181.0] - 2026-10-19

User-facing theme: **Thrift+ ThriftBucks discount only what isn't selling: products under 10 units grow like single items, products of 10+ units grow only while they have more than 90 days of supply, and a new Overstock list shows the lots over a year of supply for the owner's weekly call. Families, sell targets and approvals are gone (Bill, 2026-10-19).** thrift_plus_families Phase 2 (rulebook P6).

### Changed
- **The supply rule (rulebook P6):** every unit grows ThriftBucks on its own clock. A product with 10 or more units on the floor holds its ThriftBucks on a night it has 90 days of supply or less (floor units ÷ sales a day, as if one more sold now, over the real age of its oldest floor unit, 7 to 90 days) and grows like a single item otherwise. Fewer than 10 units: like single items. A restocked unit starts its own clock. ThriftBucks never go down. The 10 units, 90 days and 365 days are in the engine's saved setting (code defaults; the Calculator's Save keeps them).
- **Leaving families:** units that were held or approved as a family grow on from the ThriftBucks they have, from the next nightly run, with no jump.
- **Thrift+ → ThriftBucks:** reasons "Selling fine (10+ units)" and "Over 90 days of supply"; the summary shows how many 10+ unit products are selling fine.

### Added
- **Thrift+ → Overstock** (replaces Families; `?tab=families` opens it): every product with 10+ floor units and more than a year of supply, not yet marked first, then the biggest tag dollars. Each lot shows units, tags, retail, cost, age, sales in 90 and 180 days, the estimate per 90 days and its supply in days, with flags for "bought to sell near the tag" (cost 40%+ of the tag) and "mixed tags" (prices more than 2× apart: maybe unlike items under one name). The owner marks Back stock, Bundle, Dollar bin, Liquidate, Donate or Keep, with a note; stamped who and when; Clear undoes it. Managers can look. It never changes ThriftBucks. `OverstockMark` (migration `thriftplus.0022`).

### Removed
- Pricing families: the possible/approved/not-a-family/exit states, sell targets, the shared %, default approval, the Families page and its API (`/api/thriftplus/families/`), the nightly flagging and the AI family check. `assign_reward_families` does nothing now (kept so any leftover Scheduler job doesn't fail). The `RewardFamily` and `FamilyLink` tables stay, unused, for history.

## [2.180.1] - 2026-10-19

User-facing theme: **Receipts with no solid black, so the printer stops reprinting their top (print server 1.9.6; Bill, 2026-10-19).** Outside initiatives (POS).

### Fixed
- **Print server 1.9.6:** receipts (mostly members' with 3-day returns) still printed their top over and over on 1.9.5. Test prints on the office printer showed solid black makes the POS-80 stall or restart. 3-DAY RETURN and SOLD AS IS are now matching double-framed headings in heavy type, and the Thrift+ box is a double-framed box with black text. Each register installs 1.9.6 from Settings → Printing → Download.

## [2.180.0] - 2026-10-19

User-facing theme: **Thrift+ families approved by default: every family's ThriftBucks rise slowly now instead of sitting frozen, and the owner reviews the big lots after (Bill, 2026-10-16).** thrift_plus_families.

### Changed
- **Families are approved by default:** each night, after the ThriftBucks run, every possible family is approved at the default target (clear its floor count in 90 days), starting at the middle of its units' current ThriftBucks. From then on it rises 0.25% of the tag a night while it sells slower than that, and holds at or above it; never down. A new family keeps its first night's ThriftBucks before it is approved. The first night approves every family still waiting (2,597 families, 29,186 floor units on 10-16). "Find new families" approves what it finds the same way.
- **Thrift+ → Families opens on "To review":** families approved by default and not yet reviewed, biggest money at stake first, with an "Approved by default" chip. On an approved family the owner can change the target and **Save** (that stamps it as his and takes it off the list), or choose Not a family or Exit. The header counts "X of Y families reviewed".

## [2.179.1] - 2026-10-17

User-facing theme: **Receipts no longer print their top over and over (print server 1.9.5; Bill, 2026-10-17).** Outside initiatives (POS).

### Fixed
- **Print server 1.9.5:** a receipt (most often a member's with 3-day returns) sometimes printed its top, logo to the 3-DAY RETURN bar, many times before the whole receipt. The receipt picture went to the printer in one ~80 KB piece; solid black slows a thermal printer, its memory filled, and Windows restarted the job from the top. It now goes in small strips at the printer's own speed. Each register installs 1.9.5 from Settings → Printing → Download.

## [2.179.0] - 2026-10-16

User-facing theme: **Two apps on one phone: Thrift+ Member (customers, ecothrift.us) and Thrift+ Staff (dash.ecothrift.us/staff: Finalize, Members, Scan, Join QR), and member photos in the avatar circles (Bill, 2026-10-16).** Outside initiatives (Thrift+).

### Added
- **Thrift+ Staff app** at dash.ecothrift.us/staff: its own home-screen app (dark "T+ STAFF" icon) with a bottom bar: **Finalize**, **Members** (Manager and up), **Scan** (a test scanner: the item card as a member or non-member sees it; records no scan; works with Thrift+ off) and **Join QR**. The bar hides while a customer is part way through Finalize. The old Finalize address forwards here, and the Dash menu item is now "Thrift+ Staff".
- **Member photos:** the Members list and drawer show each person's photo (initials when there is none). In the drawer, tap a circle to take or replace the photo, or the empty "+" circle to add a second person (the Add a person button is gone).

### Changed
- **Thrift+ Member** is the customer app's name, installed only from ecothrift.us: dash.ecothrift.us sends /scan, /qr, /join and /card to ecothrift.us, so the two apps never cover each other and both install. A phone that installed the member app from dash.ecothrift.us removes it once and installs it from ecothrift.us/scan.

## [2.178.2] - 2026-10-16

User-facing theme: **One way to join Thrift+ (ecothrift.us/join) with a required First and Last name, one name rule everywhere, no more "Customer" last names, and a Staff pill on Members (Bill, 2026-10-16).** Outside initiatives (Thrift+).

### Changed
- **Join** (ecothrift.us/join, the Thrift+ app): First name and Last name boxes, both required (rule J15). An older app's single name box still works when it has two words.
- **One name rule** for every way a name is saved: never "Customer"; a full name in one box is split; a single name gets "Member" as the last name; all lower case or ALL CAPS is capitalized. Holds and messages keep the whole name the customer typed. A login with no name doesn't become a member.
- **The register signs no one up:** "Thrift+ sign up" becomes **Thrift+ finish joining** (find an online join, or show the Join QR). The training register keeps practice sign-ups. **Dash → Thrift+ → Members** has no New member.
- **ecothrift.us sign-in:** a new email is sent to Join Thrift+ instead of a separate "Create account".
- **Dash → Users → Members:** a **Staff** pill next to State; the drawer's Edit and Add a person take First and Last name, both required, and a member's login takes the same name.

### Added
- **Superuser → Requests: "Members: fix names, delete unverified old logins"** (`members.names_cleanup`): fixes every name by the rule and deletes old ecothrift.us logins whose email was never verified, with their pending memberships. Active members and anyone with ThriftBucks history are kept.

## [2.178.1] - 2026-10-16

User-facing theme: **Members show the 12-digit member code as Member #, and Since shows the date and time (Bill, 2026-10-16).** Outside initiatives (Thrift+).

### Changed
- **Dash → Users → Members:** Member # is the main member's 12-digit member code ("7166 7172 0440", the number under their QR), not the membership's database id ("#80"). The search finds a code typed with or without spaces, or scanned.
- **Since** shows the date and the time, in a wider column (the room comes from Name and Phone); the member drawer's Since shows the time too.

## [2.178.0] - 2026-10-16

User-facing theme: **Users → Members for everyday lookups: a compact list of 50 a page, a phone layout, See QR at the top of the drawer, and Add a person (name, ID, photo) (Bill, 2026-10-16).** Thrift+ Rewards.

### Added
- **Member drawer, See QR:** the first button. It shows the main member's QR big, with the number in fours, to scan at the register or on Finalize.
- **Member drawer, Add a person:** a second adult on an active membership with nobody added yet. Needs their name, the photo ID checked (and 18+ if it shows), a photo, and "both are here, and the main member approves". Phone and email stay the main member's.

### Changed
- **Members list:** 50 a page (was 25), shorter rows (48px) and header, so far more fit on a screen.
- **On a phone:** each member is two short lines: the name (and "+ Sam" for a second adult) with the stage, then #number · ••phone's last 4 · ThriftBucks. Long names end in "…".
- **Users page header:** one short line ("Members and staff. Open a row for the whole record.", none on a phone), with tighter tabs and numbers.

## [2.177.1] - 2026-10-16

User-facing theme: **Finalize cards show the member number in full, the number in their QR (Bill, 2026-10-16).** Thrift+ Rewards.

### Changed
- **Finalize Thrift+ cards:** line 2 starts with the whole member number in groups of four (4021 5583 1907), the same number as their QR, in place of the last 4. It never shrinks; the phone and the date give way first.

## [2.177.0] - 2026-10-16

User-facing theme: **Finalize's people: a compact card (name, member #, phone's last 4, when they joined) that opens everything we know, with Finish now, Resend join email, and the owner's Delete and start over (Bill, 2026-10-16).** Thrift+ Rewards.

### Changed
- **Finalize Thrift+ cards:** two short lines, phone first: the name and To finish / Finished; then #member number · ••phone's last 4 (or "no phone yet") · when they joined ("Today 9:12 AM"). A long name ends in "…"; the date gives way before the number.
- **Tap a card:** a panel slides up with the member number in full, email (confirmed or not), phone, when they joined and finished (and by whom), photo ID and 18+, the signature, the app sign-in, the photo and their QR.
  - To finish: **Finish now** and **Resend join email**.
  - The owner only: **Delete and start over** (type the name to confirm). The membership and everything on it goes; they join again from the beginning.

## [2.176.0] - 2026-10-16

User-facing theme: **Users → Members: every member in one list with the facts that matter, three stages (Needs Finalize, Member, Off), sign-in link on top and Delete account at the bottom; staff are not customers; a legacy cleanup to approve (Bill, 2026-10-16).** Thrift+ Rewards.

### Added
- **Users → Members** (was Customers; the old `?tab=customers` address still opens it). Every member, newest first, in two-line cells: Name / Member # · Since / ThriftBucks (short: 135, 1.2K, 1.2M) · Returns (times they actually returned something) · Phone / Email · Holds / Last visit · State / Notes. Marks for a linked staff member, a message waiting and an old account. Filters: All, Needs Finalize, Member, Off. The strip counts Members, Needs Finalize, new this week, ThriftBucks out and messages waiting.
- **The member drawer:** on top, Send sign-in link, Open messages and Holds; then ThriftBucks (now and collected), Thrift+ credit, returns, sales and spend, last visit, holds, messages; the profile (name, email, phone, notes); at the very bottom, Deactivate or Reactivate, and **Delete account** for the superuser only (it shows the counts, then the full name typed; it deletes the account, its links, its transactions and their payments).
- **Superuser → Requests: "Members: legacy cleanup"** (`members.legacy_cleanup`): every old ecothrift.us customer becomes a member (linked to the member with the same email, or new at Needs Finalize), every customer password and old app login is removed, and the customer records on staff logins are removed. Staff passwords and logins are not touched. Safe to run again.

### Changed
- **Three stages, no others:** Unconfirmed (signed up, email not confirmed: not listed, deleted after 24 hours), Needs Finalize (email confirmed; finish at a register), Member. Off is a deactivated or revoked member. Thrift+ → Members says Needs Finalize too.
- **Finalizing at a register confirms the email**, so nobody is stuck because they didn't click the email.
- **Staff are not customers:** a staff login never gets a customer record or the Customer group, never shows on Members, and is never counted there; staff still use their own ecothrift.us pages with their Dash password. A customer login merged into a staff login has its customer record dropped. Thrift+ → Staff no longer shows website accounts.
- **Every 10 minutes** (`expire_online_holds`) also deletes sign-ups that never confirmed their email within 24 hours and never reached a register (the membership only; a website login with the same email stays).

### Fixed
- A system login (`@system.local`) is never merged into a member.

## [2.175.0] - 2026-10-16

User-facing theme: **Finalize lists the newest 50 online joins, and a pending member's QR at the register says "Needs to finalize Thrift+" and shows their QR for the store phone to scan (Bill, 2026-10-16).** Thrift+ Rewards.

### Changed
- **Finalize Thrift+:** before anything is typed, the list shows the newest 50 online joins, newest first, in their own scrolling box. Each says "To finish" or "Finished"; a finished one can't be picked. Search is unchanged.
- **Terminal:** scanning the QR of someone who joined online and hasn't finished opens "Needs to finalize Thrift+" with their member QR big on the screen. The Finalize app on the store phone scans it straight off the register, or the cashier finishes there as before. The pending person now carries their QR (`qr`, staff screens only).

## [2.174.2] - 2026-10-16

User-facing theme: **Receipt words: no minus on a member's ThriftBucks used, and a non-member's "You missed out on:" over "12.60 ThriftBucks and 3-day returns" (Bill, 2026-10-16).** Print server 1.9.4 (Settings → Printing → Download on each register). Outside initiatives (POS).

### Changed
- **Receipts (print server 1.9.4):** the member block reads "+20.00 ThriftBucks today · 35.00 used"; the non-member block reads "You missed out on:" over "12.60 ThriftBucks and 3-day returns".

## [2.174.1] - 2026-10-16

User-facing theme: **The receipt, decided line by line: returns and AS IS items in their own groups with a ThriftBucks column, and a short black Thrift+ block (Bill, 2026-10-16).** Print server 1.9.3 (Settings → Printing → Download on each register). Outside initiatives (POS).

### Changed
- **Receipts (print server 1.9.3):** the logo with the address and hours; receipt number, date and cashier on one line; a member's items under a black 3-DAY RETURN bar and a SOLD AS IS heading, each with ITEM · THRIFTBUCKS · PRICE headers ("+9.60"); a non-member's under ALL SALES FINAL · SOLD AS IS with an IF MEMBER column; Items total before ThriftBucks used; payment on one line.
- **The black block:** "+20.00 ThriftBucks today · -35.00 used" and the ThriftBucks rewards line at normal size with new words ("Use them starting tomorrow; they expire 30 days after you collect them"); a non-member's "You missed +12.60 ThriftBucks and 1 return". No use-by dates, no balances (rules B12, V6; the attorney confirms the new words).

## [2.174.0] - 2026-10-16

User-facing theme: **One customer account and no customer passwords; delete test members, deactivate real ones; a Join page that spells it out (Bill, 2026-10-16).** Thrift+ Rewards.

### Added
- **One customer account** (J13): a Thrift+ member and their ecothrift.us account (holds, messages, orders) are the same account. An emailed link or code in the app also signs in to the website, and the other way round; signing out of either ends both. A website customer with no membership gets one that is "not ready" until a register finishes it. A deactivated or revoked member can't sign in on either side.
- **Superuser → Requests: "One customer account (merge, no passwords)"** (`thriftplus.one_account`): links every website login and Thrift+ member by email, makes the missing memberships and website logins, and removes every customer password. Staff passwords are not touched. Safe to run again.
- **Deactivate and Reactivate** (J14), Thrift+ → Members (managers): the normal way to take a member off. Nothing is erased; Reactivate puts it back as it was. Revoke stays for theft or abuse.
- **Delete (testing)**, Thrift+ → Members (superuser): lists everything the customer left (sales, ThriftBucks, credit, returns, scans, history, the ecothrift.us login, holds), asks for the name typed out, then erases all of it as if they never existed. A paid sale's cash comes back out of an open drawer and its items go back on the shelf.
- **Start staff memberships fresh**, Thrift+ → Staff (superuser, type START FRESH): deletes every staff membership and every customer membership with a staff email, then makes each staff member a fresh, empty one. Dash logins are not touched.

### Changed
- **Join Thrift+ page** (ecothrift.us/join, phone and computer): two boxes in order. "Now, from anywhere": Name (so we know who you are), Email (to sign in, no password). "At the store": Phone (to look up your account), ID (to check your name and that you're 18+), Photo (a quick check at the register, so you don't need your ID every time). Then "That's all it takes to collect ThriftBucks and get 3-day returns."
- **No customer passwords** (J13): the website sign-in and account pages and the Thrift+ app no longer ask for, set or reset one. "Forgot password" sends a sign-in link; an old reset link opens the sign-in screen. Staff keep their Dash password.

## [2.173.0] - 2026-10-16

User-facing theme: **Thrift+ on the store phones: Finalize installs as its own app with a Join QR and terms in a popup, today's ThriftBucks read as ready tomorrow, and a scanner camera that fixes itself when it goes black (Bill, 2026-10-16).** Thrift+ Rewards.

### Added
- **Finalize Thrift+ as a home-screen app** (J13): dash.ecothrift.us/thriftplus/finalize installs like /scan, with its own name ("Finalize") and a dark icon, so a store phone can have both apps. It runs full screen, outside the Dash menu. Signing in from the app comes back to Finalize (`/login?next=`).
- **Join QR on Finalize:** "Not joined yet? Show the Join QR" opens the ecothrift.us/join QR and address full screen, to show a customer.
- **Restart the camera** on the scanner and on Finalize: a round button top right. A second tap within 10 seconds reloads the page.

### Changed
- **Finalize: the terms open in a popup** on the signing screen (the full terms, from the public site's copy). No link leaves the page. The phone's Back or a swipe only closes a popup; a pull-down doesn't reload; a long press opens no menu; a reload asks first part way through.
- **Scanner app: ThriftBucks ready tomorrow morning** (B5). The pill, the balance and My account count only the ThriftBucks that work now, and show today's as "+4.50 tomorrow" or "ready tomorrow morning". Each of today's rows says "ready tomorrow morning". The register already spent only next-day ThriftBucks; nothing changes there.

### Fixed
- **Scanner camera going black:** the camera restarts by itself when the phone ends or mutes it, when no new frame comes for 3 seconds, or when a start hangs. It does this at most three times a minute; after that it shows "Tap to restart the camera".

## [2.172.2] - 2026-10-16

User-facing theme: **The receipt prints as one clean picture: a solid black Thrift+ block, the logo with the address and hours under it, ThriftBucks under every item, and two test buttons in Settings (Bill, 2026-10-16: "these printed SOOO ugly").** Print server 1.9.2 (Settings → Printing → Download on each register). Outside initiatives (POS).

### Changed
- **Receipts (print server 1.9.2):** the whole receipt prints as one picture at the printer's width, so the black block is solid (1.9.1's white-on-black lines printed striped). The text tape prints instead if the picture ever fails.
  - Under the logo: the address and store hours (no phone).
  - Under every item, ThriftBucks first and the mark set apart: "+9.60 ThriftBucks ... 3-day return"; a non-member's "Join for +9.60 ThriftBucks ... 3-day return".
  - The black block says this trip only, no balances: a member's "You collected 20.00 ThriftBucks, use by Nov 19" or "You used 35.00 ThriftBucks", and "You have 2 items that qualify for 3-day returns"; a non-member's "You missed out on 12.60 ThriftBucks and 1 item that qualifies for a 3-day return".
  - A bigger Google review line; Thrift+ credit that paid part of the total is a payment row.
- **The register** sends each line's ThriftBucks, and for a non-member whether the line would be a 3-day return for a member (`join_mark` on the Thrift+ cart lines).
- **Settings → Printing:** two test buttons, Test member receipt and Test non-member receipt (the plain and training test receipts are gone).

## [2.172.1] - 2026-10-16

User-facing theme: **A cleaner receipt: everything Thrift+ in one black block at the bottom, and one small Google review line above it (Bill, 2026-10-16: "it is SOOOO busy").** Print server 1.9.1 (live in Settings → Printing; each register installs it from Download). Outside initiatives (POS).

### Changed
- **Receipts (print server 1.9.1):** the black block at the bottom of the tape (printed white on black) says:
  - for a member: THRIFT+ MEMBER and the first name, this trip's ThriftBucks (collected with the use-by date, or redeemed instantly, plus ThriftBucks used), Thrift+ credit used, the balances, and "SOLD AS IS unless marked 3-day return above", then the 3-day returns and B12 lines in small type;
  - for a non-member: NON-MEMBER, "You missed 12.60 ThriftBucks today", how to join free, and "All sales final. Sold AS IS.";
  - with Thrift+ off: the NO REFUNDS block as before.
- **Google review:** one small line right above the block ("Google review: 5% off your next visit, max $5"). The framed coupon and its fine print are gone, and so are the Thrift+ lines after payment, the non-member line under the items and the big THANK YOU.

## [2.172.0] - 2026-10-16

User-facing theme: **A Test terminal any computer can open: practice sales on the training register, never touching the computer's real register setup (Bill, 2026-10-16).** Outside initiatives (POS).

### Added

- **Cashier → Test terminal** (`/pos/test`): always the TRAIN register, marked "Test terminal — practice only, nothing is real". It opens the training drawer by itself at $0 (shared, so several computers can practice at once) and never changes the computer's saved register. Sales ring and print as usual, marked TRAINING, and write nothing real.

### Fixed

- Two practice sales finishing together can't collide on a TRAIN receipt number.

## [2.171.0] - 2026-10-16

User-facing theme: **Finalize Thrift+ on a cashier's phone: finish an online join anywhere in the store, with the customer's signature (Bill, 2026-10-16, launch day).** thrift_plus Phase 5 (register).

### Added

- **Cashier → Finalize Thrift+** (any staff phone): scan the customer's member QR or search their name or email; enter the phone number and read it back; "I checked their photo ID" and 18+; a photo with the phone's camera (or "No photo today"); the customer signs on the phone under "I agree to the Thrift+ terms and photo release. I can read them at ecothrift.us/terms."; Finish. The membership is active at once.
- **The signature (J5)** is stored with the member (with the date and the terms version). The register's Finish joining has the same signature pad, optional there.

## [2.170.4] - 2026-10-16

User-facing theme: **The Labor Day sale is retired at the register (Bill, 2026-10-16).** Outside initiatives (POS).

### Removed

- The register's "Labor Day off / on" chip: it shows only while a sale is actually on (so it can be turned off), never as a way to turn one on. Production's Labor Day setting is switched off for good, so the calendar no longer starts it each September.

## [2.170.3] - 2026-10-16

User-facing theme: **Settings → Printing can print Thrift+ test receipts (member, non-member, training) before launch (Bill, 2026-10-16).** thrift_plus Phase 6 (launch). Print server 1.9.0 is released (Settings download).

### Added

- **Settings → Printing:** "Test Thrift+ member receipt", "Test non-member receipt" and "Test training receipt" print the print server's own Thrift+ samples the way the register sends a sale (needs print server 1.9.0).

## [2.170.2] - 2026-10-15

User-facing theme: **A "Lock upright" button for the Thrift+ scanner, and clean screens for a sideways phone (Bill, 2026-10-15).** thrift_plus Phase 4 (app).

### Fixed

- **The turned page is gone:** a sideways phone no longer shows the scanner turned back inside a sideways browser (v2.170.1, "ugly").
- **Lock upright:** on phones whose browser allows it (Android), a "Lock upright" button on the camera puts the scanner in full screen and locks the screen in portrait, like the phone's own rotation lock. Tap it again, or leave full screen, to let it turn. iPhone browsers can't lock, so they don't show it.
- **Sideways without the lock (iPhones):** the camera keeps scanning full screen with "Turn your phone upright for the full app"; a code read sideways says "Got it! Turn your phone upright to see it."; the Member QR shows alone, large, for the cashier; anything else asks to turn the phone upright, and nothing open is lost. The home-screen app still locks portrait (APP D16 v2).

## [2.170.1] - 2026-10-15

User-facing theme: **The Thrift+ app stays upright when a phone is tilted, and ecothrift.us/account pages load directly (Bill, 2026-10-15).** thrift_plus Phase 4 (app); outside initiatives (website).

### Fixed

- **The scanner stays in portrait:** turning a phone sideways no longer re-lays the app out. The page turns itself back so it stays fixed to the phone, like a portrait-locked app (camera preview and swipes included); the home-screen app asks the phone to lock portrait too. Tablets and computers are unchanged.
- **ecothrift.us/account pages** (sign-in, history, messages) load directly and on refresh; before, an old Shopify redirect sent every /account address to the home page. Shopify's old /account/login and /register now open the sign-in, and /account/orders and /addresses the account page.
- **What is Thrift+? and the home band** show the final posters (poster 1 now scans the Threshold lamp's label) and the new phone picture.

## [2.170.0] - 2026-10-15

User-facing theme: **Thrift+ app (still off for customers): zoom on the camera, and every code the camera reads gets a clear answer (Bill, 2026-10-15, after using it on the floor).** thrift_plus Phase 4 (app), APP D13 to D15.

### Added

- **Zoom:** chips over the camera (1×, 2×, 3×, and .5× where the phone has it) and pinch to zoom, using the phone's own zoom; on phones without it, the telephoto camera or a digital zoom. The level is remembered.
- **Every code gets an answer card** with [Scan again] (that code is then ignored for 3 s):
  - a product barcode or other code: "That's not our price tag", with a picture of our green tag;
  - our tag code that isn't found: "We can't find that item. It's priced as marked, with no ThriftBucks. Sold AS IS, so no 3-day returns." (rulebook P11);
  - an ecothrift.us link: "That QR code is a link", with [Open link].

## [2.169.0] - 2026-10-15

User-facing theme: **Staff logins are ecothrift.us customer accounts too, and the owner can merge a customer login (another email) into a staff login (Bill, 2026-10-15).** Outside initiatives (people), with thrift_plus.

### Added

- **Staff are website customers too (owner 10-15):** every active staff login is also an ecothrift.us customer account (made with the staff login, or when someone becomes staff). On the website's sign-in a staff email goes to the password step: staff sign in with their Dash password, never an emailed link; "Forgot password" there sends the Dash reset link.
- **Dash → Thrift+ → Staff:** each row shows the website account and the Thrift+ membership; **Create missing (N)** makes both. **Merge a customer login…** (the owner) moves a customer login made with another email (e.g. an outlook address) into the staff login: its website account, holds, messages and a Thrift+ membership with that email. The staff login wins; the customer login is switched off and its address freed.

### Changed

- A staff login's email, name, phone and on/off can't be changed, switched off or sent a customer link from Dash → Customers (People only). The website never changes a staff password (Dash does).
- The "What is Thrift+?" page's posters are the final print versions (the bold key phrases, "damaged after the sale", the register steps as bullets).

## [2.168.0] - 2026-10-15

User-facing theme: **The public site shows Thrift+ (once it opens for customers): an app band first on the home page, "Bring your phone" on Visit, and a "What is Thrift+?" page from the three posters; and every staff login gets its own Thrift+ membership, with a merge for staff who were customers first (Bill, 2026-10-15).** thrift_plus Phase 6 (launch).

### Added

- **ecothrift.us/thriftplus, "What is Thrift+?":** the three posters with a short text each, Join / Open the app / Full terms, English | Español (Spanish on its own on a Spanish phone, like /terms), and a "Thrift+" link in the site menu. /thriftplus/warranty still opens /terms#s8.
- **Home:** an app band under the hero ("Scan any tag. See its ThriftBucks.") with "Open the app" and "What is Thrift+?". **Visit:** a "Bring your phone" block with "Open the app" and "Join". **/terms:** "New to Thrift+? See what it is →".
- All of it shows only while Thrift+ is open for customers (or to staff and the owner's preview); until then /thriftplus opens /terms.
- **Staff Thrift+ memberships (owner 10-15):** every staff login gets a Thrift+ membership on its own (new staff, or someone added to the employee, manager or admin group), and its email follows the Dash email. A staff email in the app's "Email me a link" (or Join) signs that person in; it never makes a customer join. **Dash → Thrift+ → Staff:** each staff member's membership, "Create missing staff memberships" (owner only), and "Merge a customer membership…" with suggestions, a preview of what moves (ThriftBucks, credit, member codes, second adult, history) and a confirm (owner only).

## [2.167.2] - 2026-10-15

User-facing theme: **Thrift+ app (still off for customers): the new ThriftBuck note (layout A, owner 10-15) in the falling-ThriftBucks animation; the stack art is gone.** thrift_plus Phase 4 (app), APP D3.

### Changed

- The falling ThriftBuck shows the owner's note A (the terms QR, the Eco-Thrift seal, Thrift+; no symbol, no oval). The stack-of-notes picture is removed from the app.
- **The Sell page is hidden** until consignment starts (owner 10-15): /sell goes to the home page; the header and footer links are gone; it is out of the sitemap.
- **/terms:** no consignment wording while Eco-Thrift doesn't do consignment (owner 10-15): the FAQ now says ThriftBucks work "on anything you buy at Eco-Thrift"; §3.1 and §5.2 match (English and Spanish).

## [2.167.1] - 2026-10-15

User-facing theme: **Thrift+ app (still off for customers): the top-right pill is two buttons, the member's ThriftBucks balance and their Member QR; and a tap on an item in This trip shows its tag again (Bill, 2026-10-15).** thrift_plus Phase 4 (app), APP D11 and D12.

### Changed

- **Top right, every screen (members):** the balance (tap: Your ThriftBucks, Thrift+ credit and every ThriftBuck in the order the register uses them, the rewards line, My account, Sign out, "Show my member QR") and a big QR button (tap: the Member QR and "Add your member QR to your home screen", nothing else). Non-members keep "Sign in".
- **This trip:** tap an item to see its tag again ("N in your trip"), with **Remove** (Undo as usual) and **Back to trip**; a left swipe, Escape or the left arrow go back. A second look is not counted as a scan.

## [2.167.0] - 2026-10-15

User-facing theme: **Thrift+ (still off for customers): join and sign in by email with no password and no texts, finish joining at the register, the Thrift+ terms page in English and Spanish, the brush logo, and "Non-member" (Bill, 2026-10-15).** thrift_plus Phase 4 (app) and 5 (register); standards T76.

### Added

- **Join Thrift+ online (J8):** ecothrift.us/join (or "Join Thrift+" in the app) asks only a name and an email. One email, "Confirm your email for Thrift+", carries a link and a 6-digit code; either one confirms the email and signs the phone in (for a year, renewed on use). The new member shows the Member QR with "Finish joining at any register. Show them this code."
- **Sign in by email (J11):** "Email me a link": a link and a 6-digit code that work once, for 15 minutes. Customers have no password; the answer never says whether an email belongs to a member ("If that email belongs to a member, we've sent a link"); resend after 0:30; requests limited per email and per address, and logged. Staff sign in with their Dash email and password ("Staff sign in").
- **Finish joining at the register:** scan the member's QR (or "Joined online?" to find them by name or email); the cashier asks the phone number and reads it back, checks the ID and takes the photo; the phone is verified in person (who and when). One phone number per membership.
- **Dash:** "Send sign-in link" by a member's email (J12: add an email later, and the link goes out); a "Joined online, not finished" filter; Overview counts pending joins on their own.
- **ecothrift.us/terms:** the Thrift+ terms (all you need to know, the chart, FAQ, full terms §1 to §12, 3-day returns at #s8) with an **English | Español** toggle: Spanish on its own on a Spanish-language phone, remembered; /thriftplus and /thriftplus/warranty lead there. The store terms stay as its last section.

### Changed

- **The brush Thrift+ logo** in the app's header and the home-screen icons (owner 10-15: one logo).
- **"Non-member"** for "Guest" wherever a customer reads: "Non-members pay the tag.", "Scan without signing in", receipts "Non-member: All sales final. Sold AS IS." (print server 1.9.0 too).
- **/privacy:** sign-in links by email (the Email section); "a return" for the old "a warranty return".

## [2.166.0] - 2026-10-14

User-facing theme: **Thrift+ (still off for customers): the register on the owner's 10-12 and 10-14 rules, a training register that can't touch real money or stock, and no Thrift+ card: members show the Member QR in the app or give their phone number (Bill, 2026-10-14: "have it all live today for testing"; "we are doing away with the card altogether").** thrift_plus Phase 5 (register), Phase 4 (app).

### Added

- **Register, paying with Thrift+:** Thrift+ credit first (after tax), then the member's kept ThriftBucks, used automatically as one discount line before tax (the cashier can tap "don't use them today"), then an instant redemption only on what is left. Kept is the Default; the instant choice is hidden when credit and kept ThriftBucks pay the whole total, and the panel shows the real instant figure before the tap. A re-ring keeps the trip's ThriftBucks (no instant).
- **ThriftBucks lots:** ThriftBucks collected on a sale are usable from the next day for 30 days, soonest first; the nightly run expires lots past their date (Overview counts them as Thrift+ income, and what the store owes is unexpired ThriftBucks plus credit). Member money in Dash lists each lot with its use-by date.
- **3-day returns (B16-B20):** sale day + 3 (only the owner can approve a late one, with a note); which items qualify comes from the W6 guide; the refund is 80% tax included, 80% of the ThriftBucks used come back, the member keeps 20% of what the item collected, and any shortfall comes off the credit. The return dialog asks for a quick damage glance. **Reports → Sales tax** has a Thrift+ returns section.
- **Training register:** a practice sale rings and prints as normal, marked TRAINING, and writes nothing real. The TEST stop comes before any card payment; a SOLD tag is not moved; no delivery job; the TRAIN drawer, its drops and its sales stay out of the drawer and cash lists and the open-drawer alert; a return is worked out and nothing is written; a practice member works only there. Switching a device to or from TRAIN asks to confirm, and the Register API can no longer mark a register as training.
- **Receipts:** each Thrift+ item carries its mark (3-day returns or AS IS) and the receipt carries the Thrift+ block and the training flag (print server 1.9.0 prints them; it installs separately on each register).
- **No Thrift+ card (owner 2026-10-14):** at the register a member shows the **Member QR** in the Thrift+ app or gives their phone number: **Find by phone** lists the adults on that membership with their photos, and the cashier picks one (returns too). Sign-up makes the member's code; nothing is printed. Receipts print the member's first name and the rewards line ("ThriftBucks are Thrift+ rewards: use within 30 days of collecting. No cash value."). No register, receipt, email, app or Dash text says "card" (a payment card is "the way you paid").
- **Scanner app, Member QR:** the top-right button on every screen (guests: Sign in) opens the member's QR and code to show at the register, then their ThriftBucks and credit. **ecothrift.us/qr** opens straight on it; members stay signed in for a year, renewed on each visit; the scanner can be added to a phone's home screen ("Add your member QR to your home screen": Android's install prompt, or how to do it in iPhone Safari). Card sign-in and the account's card rows are gone.
- **Dash:** "Replace member code" stops a member's code at once (a lost phone or a seen QR); the app makes a new one. The Card batches tab is retired.

### Changed

- **Words:** "Free to join. Nothing owed."; no cover, InstantBucks, store credit or warranty words in the register, the app or the server's messages; the app's Thrift+ lines and return words match the rulebook (D2).
- The monthly cover and the staff cover exemption are gone; the instant share is a setting (0.50). QA check TP-04 (cover) is retired.

## [2.165.0] - 2026-10-12

User-facing theme: **Thrift+ (still off for customers): pricing families. Identical items on the floor hold their ThriftBucks until the owner decides each family on the new Families tab: approve with a sell target (the units then share one ThriftBucks % that rises slowly while behind the target), not a family, or exit (Bill, 2026-10-13).** thrift_plus_families Phase 1.

### Added

- **Possible families:** every product with 2+ floor units (generic ones included) is a possible family, found first in every nightly ThriftBucks run (and "Find new families"). Its units keep the ThriftBucks of their first night (the launch start) and grow no more until decided, so launch-day ThriftBucks are the same either way.
- **Approved family:** its units share one ThriftBucks % of the tag (starting at the middle of their current values), rising 0.25% of the tag a night while the family sells slower than its target and holding at or above it; never down. Sales are estimated conservatively, as if one more sold now ((sold + 1) ÷ days). **Not a family:** each unit grows on its own again. **Exit:** it holds.
- **Thrift+ → Families** (Dash; managers look, the owner decides): the queue in order of money at stake with progress ("0 of 2,464 decided"), filters (size, flag, search), and cards with units, tags, retail, cost, age, sales (90 and 180 days), the estimate, ThriftBucks now and flags (huge lot, won't sell in 90 days, bought to sell near the tag, junk volume, fast seller). Approve with a target (suggested: clear the floor in 90 days), Not a family, Exit, Reopen; keyboard A / N / X; approve what's shown at its suggestion in bulk (never a lot of 50+); "Mark the rest not a family".

### Changed

- Identical units no longer pace by sell-through as "bulk": the families replace it.

## [2.164.1] - 2026-10-14

User-facing theme: **Reports: the morning brief and sales tax on one page, Brief first (Bill, 2026-10-14).** Outside initiatives.

### Changed

- **Reports** (the owner only) now opens on the **Brief** tab (the AI supervisor's morning brief), with **Sales tax** beside it. The sidebar has one **Reports** link under Dashboard; the Brief link is gone and /brief opens Reports.

## [2.164.0] - 2026-10-13

User-facing theme: **Reports (the owner only): a Sales tax tab with the numbers for the Nebraska return, for a month, a quarter or a year (Bill, 2026-10-13: "I file").** Outside initiatives.

### Added

- **Reports** (Dash sidebar, under Brief; the owner only): the owner's standard reports for a period, one tab each, starting with **Sales tax**.
- **Sales tax:** pick a month (it opens on last month), a quarter or a year. **For the return:** gross sales, exempt sales (none at the register), net taxable sales, state tax (5.5%), local tax (the rest of the 7%) and the total at the rate, each with a copy button; then the tax collected on receipts and the cents of rounding between them. Below: what makes up taxable sales (merchandise after sale prices, discounts, delivery fees, assembly), what isn't a sale (CardX card surcharges), voided sales from the period (left out, flagged in case one was voided after filing), payments, and each day. **Download CSV** gives the same.
- From completed register sales only (online holds are paid at the register; training-register sales left out), by store day in Central time. History imported from the old systems is in the same records, so past months work too.

## [2.163.1] - 2026-10-12

User-facing theme: **Hiring: when someone applied for more than one role, the interviewer picks which role's scorecard to use (Bill, 2026-10-13).** Outside initiatives.

### Added

- **Scorecard for (role):** the scorecard of an applicant with several roles opens with a menu of their roles (each with its number of questions); booking still starts on the first role. Switching shows that role's questions and keeps the answers to questions both share, the overall, lead potential and notes; anything typed is saved first, and the history notes the switch. Only roles they applied for can be picked.

## [2.163.0] - 2026-10-12

User-facing theme: **Thrift+ (still off for customers): staff test the new scanner on the real camera and real tags (This trip on top, every action on the bottom buttons, 3-day returns or AS IS on every tag), and the reward engine runs on the Calculator's saved setting, as of launch day (Bill, 2026-10-13).** thrift_plus_rewards.

### Added

- **Calculator: Save this setting** (the owner only). The engine runs on it: the % of the tag a day after the wait, and the launch start for stock already on the floor (it counts at a share of its real age, at most so many days). It opens on the owner's starting setting: **0.75% a day after 7 days; old stock at 30% of its age, at most 45 days; never below 5% of the tag**. While Thrift+ is off, saving also rebuilds every floor item's ThriftBucks for **launch day** (a request in Superuser → Requests, approved by the save; a few minutes), and every run before launch computes launch day, so staff see launch-day ThriftBucks.
- **The trip scanner** (`/scan`, for staff while Thrift+ is off; the demo the owner picked):
  - **This trip** bar under the header: the cart and its count, the ThriftBucks back, the items' badges; a tap flips between the camera and the trip's lines.
  - A scanned tag fills the screen as a big price tag: **3-day returns** or **AS IS · no returns** (tap: what it means), the retail price (tap: where retail prices come from), our price, the ThriftBucks back, and **Price feel off? Tell us.** Every report ends with thanks and a little information.
  - Every action is on the bottom buttons: **See this trip**, **Pass** / **Add to trip** (swiping the tag right or left does the same), **Scan more**.
  - Trip lines: ×1 opens − and +, slide left to remove (Undo), Clear my trip (Undo), AS IS marked.
  - The header: tap for what Thrift+ is (with a link to the full terms); the Your ThriftBucks pill shows Thrift+ credit and every ThriftBuck in the order the register uses them, with My account and Sign out.

### Changed

- The old scanner screens (item card stack, My list page, ThriftBucks tiles, the card styles and look switches, the first-run tour) are gone.

## [2.162.0] - 2026-10-12

User-facing theme: **Hiring: interview texts fit in one message, with a short link (ecothrift.us/i/...) and "or reply with a good time" (Bill, 2026-10-12: an applicant couldn't open the link).** Outside initiatives.

### Changed

- **Interview texts (Initial and Reminder):** short enough to arrive as one message (a longer text comes in pieces, and some phones show the pieces apart, cutting the link in half). They now read "Hi Angie, it's Eco-Thrift! Book your Retail Associate interview: https://ecothrift.us/i/abc2345 (or reply with a good time)". The role drops out if a long name or title would go over. The reply line gives a way in when a phone blocks links from unknown numbers.

### Added

- **Short interview links:** ecothrift.us/i/ and a 7-character code (no look-alike characters) that opens the applicant's booking page. Each applicant keeps one code. It works only while their booking link does (not after hiring or Not now, or once it expires); a wrong or old code shows the page's "link has expired" note, and a visitor who tries 30 wrong codes in an hour is turned away. Emails keep the full link.

## [2.161.2] - 2026-10-12

User-facing theme: **Hiring: on a phone, Send Initial Text and Send Reminder Text open a text message with the number and the words already in it (Bill, 2026-10-12).** Outside initiatives.

### Changed

- **Text an applicant from a phone:** the text window has **Open text message**, which opens Messages with the applicant's number and the message filled in; send it, then press **Text sent** as before. Tapping the phone or the message still copies each one. On a computer nothing changes.

## [2.161.1] - 2026-10-12

User-facing theme: **Hiring: the "Don't miss out" email goes by itself 24 hours after someone applies (never later; applicants already in progress get theirs by hand), four named Send buttons, and simpler marks that match between the list and the candidate's page (Bill, 2026-10-12).** Outside initiatives.

### Changed

- **Reminder email timing:** automatic 24 hours after they **apply** (once the initial email has gone and they haven't booked), within a day after that and never later. Applicants who applied before v2.161.0 went live get it by hand only ("Send Reminder Email"). v2.161.0's first run had sent it to 4 applicants already in progress.
- **Reach them buttons:** **Send Initial Email**, **Send Reminder Email**, **Send Initial Text**, **Send Reminder Text** (each stays until that step is sent); "Copy interview link" is gone.
- **List marks:** no interview mark and no days since applying (the timeline shows both). Contacted rows show **Contacted N×**. From Interview scheduled on, only the resume mark.
- **Candidate page:** the same marks under the name, so the list and the page match.

## [2.161.0] - 2026-10-12

User-facing theme: **Hiring: reach applicants by email and by text (an Initial and a Reminder each), see each candidate at a glance in the list, copy a phone or email with one click, a scorecard that saves as you type, and interview questions edited as a list on each role with AI review (Bill, 2026-10-12). Also the Thrift+ work since v2.160.1 (training register, staff test mode, practice members, ThriftBucks and InstantBucks, a simpler scanner); Thrift+ stays off for customers.** Hiring outside initiatives; thrift_plus_rewards.

### Added

- **Hiring: Reach them** (an applicant's next step, while they haven't booked): four rows with what's sent, due or coming.
  - **Email · interview link:** due as soon as they apply; Send opens the review as before.
  - **Email · reminder** ("Don't miss out"): goes **by itself** a day after the interview-link email if they still haven't booked (the 10-minute mail job). "Send now" sends it early.
  - **Text · interview link** and **Text · reminder** (due a day after the first text): texting isn't wired, so **Text** shows the phone and the message, each copied with a tap; send it from your phone, then **Text sent** records it with its words. Anyone with a phone, except a number that asked to stop.
  - Nothing is due once they book an interview or move past Contacted. Past interview-link and reminder emails are filled in from the history.
- **Hiring list at a glance** (a second line under each name, same width): role and days since applying, then marks for interview, resume, email (first and reminder), text (first and reminder), must-haves, **worked here before** (an employee record with this phone or email) and **interviewed before** (an earlier application with an interview done). Hover for the words.
- **Interview questions on each role** (Jobs and careers page, Edit): a list to add, edit, reorder and delete; a question keeps its key when its words change, so earlier scorecards stay linked. **AI help** reviews the whole list (Review the list, Fewer and sharper, Polish, In my voice, or a note) and returns each question marked Keep, Reworded, New or Drop with why; tick the ones to use. Nothing saves until Save.
- **Thrift+ training register** (Device setup: "Training register"): looks and acts like launch day with a striped "TRAINING REGISTER: NOT A REAL SALE" banner and a full-screen "THIS IS JUST A TEST" before every payment. A practice sale writes nothing real (no item sold, no drawer cash, no ThriftBucks, left out of reports); the receipt says TRAINING.
- **Thrift+ staff test mode:** with Thrift+ off, staff (Dash email) and practice members sign in to the scanner from "Staff sign in" and use it as if live, under a yellow test bar. **Practice members** (Dash Thrift+ Members, or a sign-up on the training register): a 555 phone and a made-up card, refused on real registers, left out of every count.
- **Scanner test tools:** `/scan?type=1` skips the camera and offers a list of test tags; "Clear my scans" on My list (old scans hidden, the rows kept).

### Changed

- **Hiring applicant page:** the phone and the email copy on a click ("Copied"); the Call, Text and Email buttons are gone (the phone's bottom bar too). "Copy interview link" and "Book a time" stay.
- **Interview scorecard:** saves as you type ("Saving…", "Saved"); the buttons are **Close** and **Mark done** (it used to close without saving). Typing writes no history line; Close and Mark done write one.
- **Thrift+ words:** **ThriftBucks** (the full value, kept for a later visit) and **InstantBucks** (80%, off today's price); never a symbol, never "Rewards". The monthly cover is shown plain ("6.50 of 10.00"). Scanner, register, Dash, receipts, server messages.
- **Thrift+ scanner, simpler:** the item card is a centered price tag (Retail, OUR PRICE, the price) with the ThriftBucks under it; no Pass or Add buttons (a small close; swiping still works); "Details" is a tap on the item; the header pill is the item count and "+45.20 ThriftBucks"; My list shows each item's ThriftBucks and the list's total, with no dollar estimate and no InstantBucks choice (the member tells the cashier). Thrift+ is written in the ThriftBucks font. Settings has "Thrift+ scanner: price first".

### Not yet

- The register still takes ThriftBucks off after tax; the rulebook (F3) takes them off before tax. Next in the register work.
- The printed receipt's words need a print-server release.

## [2.160.1] - 2026-10-09

User-facing theme: **Thrift+ scanner: a taller header with a bigger item-count pill, and a new cart picture (a green cart with a kraft shopping bag) on the pill, the empty cart and the help popup.** Bill, 2026-10-09; thrift_plus_rewards.

### Changed

- **Scanner cart picture:** the "N items · +$X" pill shows a flat, matte green cart with a kraft shopping bag instead of the document icon; the empty cart screen and the cart help popup use it too, replacing the glossy 3D cart (`cart-bag.webp`).
- **Scanner header:** taller (the field photo), with a bigger logo and a bigger pill so the cart reads clearly.

## [2.160.0] - 2026-10-09

User-facing theme: **Thrift+ scanner update, Phases 1 to 3 (Bill, 2026-10-09). Paper, not coins: a coupon brick for the Rewards Balance, a velvet rope for the cover, and coupons that fall into the cover, then the balance, with a shower when the cover is paid. Tap Rewards Balance to see every reward in the order it is used, with use-by dates. Form 5 money: Full rewards (saved in full, the default) or Instant rewards (80% off today), on the scanner and the register. Settings shows the staff preview link ready to tap.** thrift_plus_rewards.

### Added

- **Rewards Balance page** (tap the tile): Return $ first (store credit from returns, used first, never expires), then saved rewards with the soonest use-by date first (each good for 30 days after its receipt), then today's instant rewards when chosen. The server sends the lots with the member's account (`/api/thriftplus/public/me/` → `rewards`, `ledger.reward_lots`).
- **Bank it and Shower:** a swipe right fills the cover first (coupons fall onto the cover bar), showers coupons over the screen when this trip pays the cover in full, then drops coupons onto the Rewards Balance ("+$X this trip"). Each coupon stays hidden until its fall starts; phones set to reduce motion get no animation.
- **Settings > Thrift+ staff preview code:** the full link with the code in it (`https://ecothrift.us/scan?preview=…`), ready to tap.

### Changed

- **Form 5 money (scanner and register):** past the cover, rewards are saved in full to the Rewards Balance (**Full rewards**, the scanner's default) or **80%** comes off today's price (**Instant rewards**, rounded up to the cent). The 5% banking extra is gone. Cart totals now carry `full_value` and `instant_value` (and fill `bank_value`, which members' carts had been missing); item cards carry `reward_instant`.
- **Cart:** the Full / Instant toggle with "You pay today" and "Rewards you can spend tomorrow"; each item shows MSRP, tag and rewards; "Pays $X toward this month's cover first"; "Your balance at the register" (Return $ used first, then the Rewards Balance by use-by date).
- **Cover popup:** when it resets, and "Don't worry: even when the cover isn't paid, you keep every Thrift+ benefit: the Limited Warranty, holding items online, and more perks to come."
- **Scanner tiles:** "Banked rewards" is **Rewards Balance** (coupon brick); the cover has a velvet rope instead of the cart, which stays on the item-count pill. Both pictures stay still. The item card has nothing beside its reward, and says "or $X off today" (80%). The gold coins are gone everywhere.
- **Register Thrift+ panel:** "Full rewards" and "Instant 80%" instead of "Bank" and "Rebate now"; "Rewards Balance" instead of "Banked".

### Not yet

- The register does not yet apply Return $ first by itself, or drop a reward when its use-by date passes (the scanner marks it "past its date"). Warranty refunds are still 95% (the rulebook says 80%).

### Tests

- `apps/thriftplus/tests/test_register.py`: 80% today, saving in full, no bonus, saving the scanner's default, the register's numbers at 80%. `test_public_api.py`: the item card and cart under form 5. `test_reward_lots.py`: lots soonest first, spends take the soonest, a return takes its own, past-due marked. Thrift+ and POS: 319 green.
- Front end: `TicketRain.test.ts` (what a swipe right plays), the scanner page (tiles, Full or instant prompt, cart toggle and "You pay today", MSRP/Tag/Rewards, the Rewards Balance page, the cover popup), the demo math, the register panel, Settings' preview link. 302 green; tsc clean.

## [2.159.0] - 2026-10-09

User-facing theme: **Hiring emails that are clear and professional: a short bold top line and one "Pick your interview time" button instead of a long web address, and a new optional "Don't miss out" email for applicants who haven't booked.** Bill, 2026-10-09; outside initiatives (hiring).

### Added

- **"Don't miss out" reminder (optional):** on an applicant who has the interview link but no interview, **Remind them to book** (the first button) emails "Don't miss out: book your interview" with the same private link and one "Pick your interview time" button. It is read before it goes, like the link email, and logged on their timeline. Edit its words in People > Emails ("Don't miss out (reminder to book)").

### Changed

- **Every hiring email now has a plain, professional HTML version** (white page, no cards or colour bands): a short first line shows in bold at the top, and the first "Short words: {link}" line shows as one small green button with those words, on one line (a later one, or longer words, is a plain link); every other address is a link. Email apps that show only text get the same words.
- **The interview link email:** "We'd like to meet you" in bold at the top, then one "Pick your interview time" button. Your saved copy moves to the new look on deploy (migration `0015`, only because it was still the original words).
- **People > Emails:** a line under each email says how to make the bold top line and the button.

### Tests

- `apps/hiring/tests/test_hiring.py` (+3): the link email's bold top line and its one short button; the reminder only between the link and a booking, reviewed and logged; the saved email moves only when untouched. Hiring suite 107 green.

## [2.158.2] - 2026-10-09

User-facing theme: **Thrift+ policy signed (Bill and Carrie): Instant and Full rewards, warranty returns at the register, families wait for the owner. The rulebook is now the only Thrift+ source.** Bill, 2026-10-09. Initiative: thrift_plus_rewards (documents only, no code).

### Changed

- **Rulebook** (`.ai/extended/thrift-plus-decisions.md`): Instant reward (80% of the Full reward) and Full reward (usable sale + 1 to sale + 30); an unfilled cover takes no benefit away; warranty qualifies on primary function only, 7 calendar days, owner-only exceptions when the store was closed; not covered: clothing, consumables, no primary function, parts, marked AS IS, $10 or less after the reward (a setting); 18+ items and crossbows no longer excluded as a group; refunds settled on the return day (80% back as Thrift+ credit, rewards used come back with a fresh 30 days, the member keeps 20% of the rewards the item earned); returns as a cart line from a Return button with a fast member, trip and item lookup, no swaps; launch stock at one third of its age (max 45 days); back stock age freezes and resets; families earn nothing until the owner confirms them; a new owner-only authorizations list.
- **Retired pages:** the Thrift+ rulebook, launch kit, warranty review, legal memo and 09-17 card poster pages are saved in `.ai/reference/retired-pages/` before deletion. Only the final forms grid page stays.

## [2.158.1] - 2026-10-09

User-facing theme: **Staff sign in to the Thrift+ scanner with their Dash email and password; the online-shop password change asks for the current password.** Bill, 2026-10-09. Initiative: thrift_plus_rewards (scanner), and outside initiatives (online-shop account).

### Fixed

- **Scanner: staff sign-in.** A staff member (Admin, Manager, Employee) signs in on the scanner's sign-in screen with their Dash email (or username) and password. It lands on their own staff membership, made the first time they sign in (rulebook J6). The same lockout as Dash applies (5 wrong tries, 15 minutes). A shop customer's password is not a staff sign-in.
- **Online shop: Change password.** The form sent no current password, so the server answered "Current password is incorrect." every time for an account that already had a password. It now has a Current password field (leave it empty right after signing in with an email link).

### Tests

- `apps/thriftplus/tests/test_public_api.py` (2): a staff member signs in with their Dash email and gets one membership (made once); a shop customer's password is refused as a staff sign-in.

## [2.158.0] - 2026-10-08

User-facing theme: **Retail QA: Mark done and Forgive on every routine (checklists, section checks, cross checks, spot walks), and both now score as done.** Bill, 2026-10-08.

### Changed

- **Every routine clears:** a superuser marks done or forgives any missed or past-due routine, from Needs your attention, the Routines card (a row the day never made a run for gets one) or the Week view (tap a missed dot). Overdue rows today can be cleared too.
- **How they score:** **Mark done** (it was done, not recorded) and **Forgive** (not done, on purpose: the team was on something else) both score exactly as a clean, finished routine on time: they count as done for the person and the day, a cleared section check counts its aisle (a person's whole section check counts all their aisles), and a cleared cross check or spot walk scores 100. The record keeps which it was and who cleared it: "Forgiven by Bill" on the row, a ring dot in the Week view.
- **A section row clears only its aisle**, never the owner's other aisles.
- **API:** `POST /api/routines/qa/resolve/` ({date, key, section?, kind, note}) for a board row by what it is; the run endpoint takes any routine now.

### Tests

- `apps/routines/test_resolve_missed.py` (6): both kinds count as done for the person; a cleared cross check and spot walk score 100; a row with no run is cleared by what it is (section rows only their aisle); superuser only.
- `RoutinesCard.test.tsx`: Mark done on a past-due row with no run.

## [2.157.0] - 2026-10-08

User-facing theme: **Eco-Thrift's own icons: every sidebar page, workspace, page header and common button now uses one icon set drawn for Eco-Thrift (green line, a soft wash, one kraft-brown detail), instead of Material's.** Standards T75 (Bill via master, 2026-10-08).

### Added

- **One icon set** (`frontend/src/icons/ecoIcons.tsx`): 63 page icons and 21 action icons on a 24 grid with a 1.75 line. The recipe is at the top of the file: three colour roles (line, a 15% wash, and one kraft detail, the brown of a kraft price tag), page icons get a wash and exactly one kraft detail, action icons are line only. One line per icon names it by meaning, where it is used and what it shows.
- **Sidebar and workspaces:** every page has its own icon by meaning (Command Center a gauge, Receiving a carton arriving, Inventory a clothes hanger, Thrift+ a member card...), where many pages shared one before. The names come from the set, so a page naming a missing icon fails the type check.
- **Page headers** show the page's icon beside the title, taken from the sidebar page the route belongs to (`PageHeader`; `icon` overrides it, `icon={false}` turns it off).
- **Admin > Icons** (`/admin/icons`, owner only, under the line): the whole set at 20 and 40 px on the sidebar, selected, the dark band and one colour.

### Changed

- **Common buttons** (close, add, edit, delete, search, save, print, copy, back, download, upload, refresh, undo, open in new window, scan, AI suggest, archive, more, filter, confirm): Eco-Thrift's action icons across Dash, POS included (296 swaps in 166 files; no page code changed). The Thrift+ customer scanner keeps its own look.
- **`/privacy`:** "email sending" for "email delivery" (the storefront copy check does not allow "delivery" on the public site).

### Tests

- `src/icons/ecoIcons.test.tsx`: the recipe for every icon (one wrapper, 1.75 line, no stray fill or stroke; page icons have a wash and exactly one kraft detail; action icons line only), every sidebar page and workspace names an icon in the set, and the page header icon by route.

## [2.156.0] - 2026-10-08

User-facing theme: **Retail QA (Command Center): a superuser clears a missed routine with Mark done or Forgive, and Nudge is gone from missed routines and past days.** Outside initiatives (Bill, 2026-10-08).

### Added

- **Mark done / Forgive (superusers only):** on a missed opening, midday or closing checklist or section check, from Needs your attention (the button says **Resolve**) or the red **Missed** chip on the Routines card. **Mark done**: it was done but not recorded; it counts as done on time. **Forgive**: it wasn't done, and it counts for and against no one (left out of that person's numbers). Either way the run turns Done, the row shows "Marked done by ..." or "Forgiven by ...", and the run keeps who, when and the reason it was missed (`generated.resolved`). A cleared section check counts that aisle as checked for the day's grade. Cross checks and spot walks can't be cleared this way (they are scored from their counts).
- **API:** `POST /api/routines/qa/runs/<id>/resolve/` ({kind: 'done' | 'forgiven', note}), superuser only; refused for a run that is done, not due yet, or not a checklist or section check. Board rows carry `resolved` ({kind, label, by_name}).

### Changed

- **No Nudge on a missed routine:** Needs your attention shows a missed routine with Resolve (superusers) or no button (managers), never Nudge; the Routines card drops Nudge from missed rows. Nothing offers Nudge on a past day.
- **No dashes in labels:** the stocktake report's percent bands read "20 to 29%" (was a dash), and an interview block names itself "start to end"; the house no-dash test is green again.

### Tests

- `apps/routines/test_resolve_missed.py` (4): superuser only (a manager gets 403), marked done counts on time and forgiven counts for no one, the rules, a missed routine's issue asks for Resolve with no nudge.
- `RoutinesCard.test.tsx` (3 new): Mark done / Forgive for a superuser and no Nudge; no Nudge for anyone on a missed row; the "Forgiven by" line.

## [2.155.1] - 2026-10-08

User-facing theme: **No email boxes at Thrift+ sign-up (Bill: no box where none is needed): one optional email field with one plain line. Members with an email get their receipts and Thrift+ updates, and store news they can turn off.** Standards T74.

### Changed

- **Thrift+ sign-up (register and Dash):** the two email boxes are gone. Under the optional email: "We'll email your receipts and Thrift+ updates. Store news emails have an unsubscribe link." Account email needs no consent; store news (marketing) needs only an unsubscribe link in every news email, honored promptly.
- **Turning store news off:** in Dash (a "Store news: on/off" chip, staff change it when asked), in My account (off from any sign-in, back on with the password sign-in), or with the unsubscribe link once news emails go out. Only turning off, or back on, is recorded in the shared `EmailConsent`.
- **`/terms` and `/privacy`:** the emails we send to members who give an email, and how to stop store news; no boxes described.
- **API:** `GET /api/thriftplus/accounts/email-note/`; `POST /api/thriftplus/people/<id>/news/` ({on}); the portal's `me/emails/` takes {news}. The sign-up no longer takes `emails_*`.

### Tests

- `apps/thriftplus/tests/test_email_consent.py` rewritten (7): the line under the field; an email gets updates and news with no row; no email, no email; staff add an email and turn news off; unsubscribe-all turns news off; the portal's off and back on.
- Legal page tests, `ThriftPlusPage.test.tsx` and `AccountScreens.test.tsx` updated.

## [2.155.0] - 2026-10-08

User-facing theme: **Email first: Thrift+ sign-up asks for an email (optional) and two unticked email choices instead of texts, and the Terms and Privacy pages carry no text program. A "Price check" button on every page of ecothrift.us opens the price scanner while Thrift+ is on.** Standards T73 (house decision D20, Bill 2026-10-08). Thrift+ itself stays behind its switch.

### Changed

- **Thrift+ sign-up (register and Dash):** an optional email, and two separate, never pre-ticked boxes in master's words: "Email me my Thrift+ updates (savings, gift card balance, receipts, returns)." and "Email me Eco-Thrift store news." They work only once an email that looks right is typed; neither is needed to join; only ticked boxes are recorded, in the shared `EmailConsent` (v2.154.0) with the words, version, staff member and how. The text boxes from v2.150.0 are gone; the texts consents already recorded stay, unused.
- **Dash, Thrift+ → Members:** each person's email and both choices (staff change them when asked), and "Add an email" for members who joined without one.
- **Scanner → My account** (opens with Thrift+): an Emails section. Stopping works from any sign-in; starting needs the email-and-password sign-in.
- **`/terms` and `/privacy`** (dated October 8, 2026): no text-messaging program; both say "Eco-Thrift does not currently send text messages." Terms list the emails we always send (receipts, holds, warranty returns, job applications) and the two we send only on request, and how to stop them.
- **API:** sign-up takes `email`, `emails_thriftplus`, `emails_news`; `GET /api/thriftplus/accounts/email-wording/`, `POST /api/thriftplus/people/<id>/emails/` and `.../email/`, `POST /api/thriftplus/public/me/emails/`. The `texts` endpoints are removed.

### Added

- **"Price check" on ecothrift.us:** a quiet green button with a scan mark in the header of every page, opening the Thrift+ price scanner (`/scan`). On phones it takes the wide spot in the header row. It shows only while the Thrift+ switch is on (`thrift_plus_open` in `/api/webstore/config/`).
- `Person.email` (migration `thriftplus.0011`).

### Docs

- The Thrift+ rulebook (`.ai/extended/thrift-plus-decisions.md`, rebuilt from the 10-01 list): every rule with its status, customer words, source and build state; the owners decide on its page. The final-forms grid compares four ways to treat banked rewards and refunds. Standards: T73 (email-first), T59, T71, T72 superseded.

### Tests

- `apps/thriftplus/tests/test_email_consent.py` (7): master's words word for word; the email kept and only the ticked box recorded; email optional and no ticks, no rows; a bad email or a tick without one stops the sign-up; staff add an email and change choices; the portal (a card session can stop, a password session can start).
- `apps/core/tests/test_public_legal_pages.py`: no text program on either page, "no texts" and how to stop emails on both.
- `apps/webstore/tests/test_price_check_flag.py`: the site config follows the Thrift+ switch.
- `ThriftPlusPage.test.tsx` and `AccountScreens.test.tsx` updated for email.

## [2.154.0] - 2026-10-08

User-facing theme: **Email first: the job application has no text box, and Eco-Thrift texts no one** (Bill, decision D20; standards T73, which replaces T71). Initiative: `hiring_onboarding`.

### Changed

- **The application's text tick is gone.** In its place one line says we'll email them about their application: interview times, reminders, and their first day if they're hired. No box: mail about a job someone applied for needs no opt-in. The thank-you page says we'll email an interview link (it said call or text).
- **The offer page no longer offers the first-day text tick.**
- **Texting is parked** (`apps/texting` `PARKED`): kept in the repo, switched off, nothing deleted. Consents already recorded stay; nobody is texted.

### Added

- **A shared email-consent record** (`apps/texting` `EmailConsent`, migration `texting.0003`): who, which kind (job, Thrift+, store news, or all = unsubscribe), in or out, when, how, the wording and its version, newest wins. For the Thrift+ sign-up email boxes; hiring does not use it.

## [2.153.0] - 2026-10-08

User-facing theme: **The 90-day check-in decides pay.** Initiative: `hiring_onboarding`.

### Added

- **A Pay review box on the 90-day check-in.** It shows today's rate in Dash. The manager picks **Give a raise** (new hourly rate and the date it starts) or **No change yet**, and writes what the raise is for or what would earn one. The check-in can't be signed until that is done. The decision is on the signed PDF and on the employee's My check-ins.
- **A raise updates the rate in Dash when the check-in is signed**, and onboarding's history notes it. QuickBooks runs payroll, so the rate is changed there by hand; Dash says so.
- **Which check-ins decide pay is in the careers file** (`checkin.pay_review_days`, default `[90]`).

## [2.152.0] - 2026-10-08

User-facing theme: **Applicants book an interview in two steps: a day on a calendar, then a time.** Initiative: `hiring_onboarding`.

### Changed

- **The applicant's interview page** (`/careers/interview`) starts with a month calendar. Only days with open times can be tapped, and each shows how many times it has. Tapping a day shows its times in Morning, Afternoon and Evening groups. Arrows move to the next or last open day, and "All days" goes back to the calendar. On a phone one step shows at a time and the Book button stays in reach; on a computer the calendar and the times sit side by side. The same page is used to change a booked time.
- **Dash's Book a time dialog works the same way** (book for an applicant, Reschedule): a calendar of open days, then that day's times. It fills the screen on a phone, one step at a time; on a computer the two sit side by side, with the chosen time shown next to Book it.

## [2.151.0] - 2026-10-08

User-facing theme: **Interview times are opened day by day, not as standing weekly hours.** Initiative: `hiring_onboarding`.

### Changed

- **People → Interviews has an Interview days card in two steps.** First tap the days on a calendar that share the same times. Then open the times on an 8 AM to 8 PM grid, one block per interview (tap, drag, or a quick fill like 9 to 5). Choose **All positions** or tick the roles the times are for, then save. Tapping a day that already has times loads them so you can change or close it. Days show how many times are open and booked.
- **Applicants can book only the times you opened, for their role.** The weekly hours (any weekday, two weeks ahead) and the Extra openings card are gone. Nothing is open until a manager opens days. The settings card keeps interview length, notice, link days and place.
- **Careers page:** the growth line says each area "needs a great leader", not that it has a lead, and no longer repeats that pay grows with skill. A new role's pay line starts as "From $15/hr" (the page says pay is based on skill once). Production already had these words; this matches the defaults.

## [2.150.0] - 2026-10-08

User-facing theme: **Thrift+ sign-up asks about texts the way the carriers require: two separate boxes, never pre-ticked, with the exact words shown, and every choice recorded.** Standards T59 (brought forward, T72) so Eco-Thrift's one Twilio registration can go in as soon as the business profile is approved. Thrift+ itself stays behind its switch.

### Added

- **Text choices at Thrift+ sign-up** (the register and Dash, for the main member and a second adult): "Thrift+ account texts" and "Store news texts", each with its consent words word for word as the Twilio campaign quotes them. The boxes only work once a 10-digit mobile number is typed; neither is needed to join or to buy. Only a ticked box is recorded (no consent, no text).
- **Every choice is recorded** in the shared texting store (`apps/texting`, v2.149.0): the kind, in or out, when, how ("Thrift+ sign-up (staff: name)", "Staff: name (they asked)", "Thrift+ My account (the member)"), the staff member, the wording and its version (`thriftplus-sms-2026-10-07`, `news-sms-2026-10-07`). STOP ends both.
- **Dash, Thrift+ → Members:** each person's two choices as chips; staff tap one to change it when the member asks.
- **Scanner → My account** (opens with Thrift+): a Texts section. Turning a kind off works from any sign-in; turning one on needs the email-and-password sign-in.
- **API:** `GET /api/thriftplus/accounts/text-wording/`, `POST /api/thriftplus/people/<id>/texts/`, `POST /api/thriftplus/public/me/texts/`; sign-up takes `texts_thriftplus` and `texts_news`; a membership's detail shows each person's `texts`.

### Changed

- `.gitignore` ignores `*.tsbuildinfo` everywhere; the stray `frontend-public/tsconfig.tsbuildinfo` from v2.148.2 is removed.

### Tests

- `apps/thriftplus/tests/test_text_consent.py` (8): the words match the campaign word for word; only ticked boxes are recorded with the words shown; no ticks, no rows; a tick without a mobile number stops the sign-up; staff changes and STOP; the portal (a card session can stop but not start; a password session can start).
- `ThriftPlusPage.test.tsx`: the boxes start unticked, wait for a mobile number, and only the ticked one is sent. `AccountScreens.test.tsx`: the Texts section turns kinds off and on; a card session can only stop.

## [2.149.1] - 2026-10-08

User-facing theme: **Dash never keeps a Social Security, bank or routing number, even when someone types one.** Initiative: `hiring_onboarding` (its acceptance audit).

### Changed

- **Numbers shaped like an SSN, a routing number or a bank account are masked** (shown as "[number removed]") wherever people type free text in hiring: application answers, notes, the Not now note, and the I-9 "documents seen" box, which now says "names only". A phone number, a ZIP+4, a date and a pay rate are left alone.
- **The careers file refuses a question that asks for one** (Social Security, bank account, routing, a license or passport number). Before, it saved. Those numbers go on paper or in QuickBooks.

## [2.149.0] - 2026-10-08

User-facing theme: **Texts to applicants are built, and held until texting is live: Dash shows every text it would send, word for word, and sends none.** Initiative: `hiring_onboarding` Phase 6 (the part its gates allow).

### Added

- **Applicant texts**, for applicants who ticked the text box on the application:
  - interview booked, moved and cancelled;
  - the day-before interview reminder;
  - the day-before first-day reminder for new hires.
  - Before anyone's first text: the opt-in confirmation, the 10DLC campaign's own wording.
- **Nothing is sent yet.** Texting goes live only when all of these are in place: the send step to Twilio (Dash is the house sender; master dropped its planned `notify` package), the Eco-Thrift Twilio key, and the switch (turned on once the 10DLC campaign is approved). Until then every text is **held**: recorded on the applicant's history ("Text held: Interview booked", with **See the text**), not sent. Dev never texts.
- **New text-tick wording** (master, T71), on the application form: "Text me about my application and, if I'm hired, my first day (interview times, reminders, first-day details)…". A tick on the old wording covers interview texts only, never a first-day text. A new hire on the old wording is offered the new tick (optional, never pre-ticked) on the offer page when they sign.
- **Consent records** (house standard texting.md): every tick, STOP and "please don't text me" is recorded with who, which kind, when, how and the wording version. Every application that already ticked the box got its record. No consent, no text; STOP ends every kind. The kinds are job texts, Thrift+ account texts and store news, so the Thrift+ sign-up ticks (T59) use the same records.
- **On the applicant page:** whether they may be texted, and **They asked: stop texts** to record it.
- **On the review screen:** booking, moving and cancelling an interview show the text under the email, with the same chips, a character count and **Text them too** (or no text this time).
- **People → Emails → Texts:** edit each text (it must start with "Eco-Thrift:" and say how to stop; two texts at most), the short address used as `{place}`, a phone-style preview, what texting still waits on, and every text held or sent.

### Fixed

- **The review screen opened behind the dialog it came from** on a computer: Book a time, Reschedule, Make offer, Start onboarding and Create employee. The time picker was left waiting with its buttons greyed out and the review out of reach. It now opens on top. (A phone was not affected.)

Migrations: `hiring.0013` (the text event kind, `Onboarding.first_day_text_at`), `texting.0001`–`0002` (new app; consent records backfilled from applications).

## [2.148.2] - 2026-10-07

User-facing theme: **The website's contact email is retail@ecothrift.us.** House rule from Bill via master (2026-10-07, standards T70): Eco-Thrift has three mailboxes (`bill_rollins@`, `retail@`, `warehouse@`), and every public or default address is `retail@`.

### Changed

- **Public site (`ecothrift.us`):** the contact email is `retail@ecothrift.us` (was `sales.ecothrift@outlook.com`). It shows in the footer Contact link, on `/terms` and on `/privacy`. Twilio had rejected a profile partly because the email's domain did not match the website.
- **`/terms` and `/privacy`** say "Last updated: October 7, 2026".
- Checked, no change needed: Dash and online-sales email senders and reply-tos already use `retail@` (code defaults and production config); hiring sends from the store mailbox (v2.148.0).

### Docs

- Thrift+ owners' meeting decisions recorded (`thrift_plus_launch_kit.md`, `thrift_plus_rewards.md`, `calendar.md`): Member Price Always, gift card refill with a 5% bonus, nothing expires, a 7-day Limited Warranty refunded as a gift card, signup needs photo, info, ID check and signature. The launch kit page is now one to-do in six groups.
- `standards.md`: T70 (email rule), T71 (applicant text tick covers the first day, hiring coder), T60 closed (replaced: Eco owns the texting sender).

## [2.148.1] - 2026-10-07

User-facing theme: **Housekeeping from the house standards: no stray AI keys on Heroku, and the B-Stock log in `workspace/`.** Outside initiatives (standards T23, T43).

### Changed

- **The B-Stock request log** (`buying.scraper`) goes to `workspace/logs/bstock_api.log` on a PC, not `logs/`. On Heroku it goes to the console only (`heroku logs`): no file, and no folder made at start-up, since a dyno's disk does not last. (T43)
- **Production config:** the 12 old `AI_MODEL_<PURPOSE>` keys are removed from Heroku (Heroku v420, 2026-10-07; no code change). Settings → AI chooses every model; `AI_MODEL` stays as the fallback. (T23)

## [2.148.0] - 2026-10-07

User-facing theme: **30, 60 and 90-day check-ins: they show up when due, are filled in together in a meeting, signed by both with a finger, and the employee reads them in Dash. Applicants is a timeline that works on a phone, and every hiring email can be read and edited before it goes.** Initiative: `hiring_onboarding` Phase 5.

### Added

- **Check-ins**, made when onboarding starts (30, 60 and 90 days after the first day; the days are in the careers file) and assigned to the new hire's manager. **Schedule check-ins** covers someone hired earlier. Onboardings already started get theirs.
- **People → Check-ins**:
  - due this week (overdue in red), coming up, and done;
  - fill it in the meeting on a phone or tablet: what is going well, more training needed, goals for the next 30 days, five areas each rated Doing well / On track / Needs work with a note, and the employee's comments;
  - **Sign together**: both names and both finger signatures on that device. Then it locks and a PDF with an audit trail is kept;
  - the last check-in can close onboarding; **Skip** takes a reason.
- **My check-ins** (`/check-ins`) for the employee: the dates coming up, and each signed check-in to read, with its PDF. The banner on Today points there when one is due this week or was just signed.
- **The AI brief** has a hiring section: check-ins due or overdue, overdue onboarding items, applicants waiting, interviews today and offers out.
- The careers JSON carries `checkin` (days, questions, areas, ratings, the employee's statement).
- **Dev test data:** `python manage.py seed_hiring_demo` (re)builds applicants in every stage and three hires with onboarding and check-ins, with dates relative to today. `--clear` removes them. It runs only with DEBUG on and sends no email.

### Changed

- **People → Applicants is a timeline** (owner's ask, 2026-10-07):
  - The stages run down the left as a timeline. Each stage shows its count and the names in it, with a note beside each name: the interview time ("Tomorrow 10:00 AM"), where the offer stands (Opened, Signed), or how many days they have waited (amber when long).
  - **Interviews today** sits at the top. Hired and Not now are folded; open them, or search, to see their names.
  - Pick a name and they open in the main part of the page, not a drawer. With nobody picked, it shows who needs you first: interviews today, new applicants waiting longest, interviewed people to decide on, and offers out.
- **The applicant page is laid out around the next step.** One card says what to do now and holds the buttons for it:
  - send the interview link;
  - the booked interview, with its scorecard;
  - the finished interview, to decide on;
  - the offer and where it stands;
  - Create employee, or onboarding.
  - Below it: must-haves and answers, with notes and history beside them.
- **On a phone** the timeline is the list, with big rows. A name opens a full page with Back (the phone's Back button works too), a bar that stays at the top, answers that fold, and **Call · Text · Email · Resume** fixed at the bottom.
- **Read every hiring email before it goes** (owner's ask, 2026-10-07). The buttons that email an applicant open the email first, filled in for that person, with **Send** and **Cancel**: Email interview link, Book a time for them, Reschedule, Cancel interview, Email the offer, Email again, the first-day note (Create employee, Start onboarding, send again) and Not now.
  - Every value Dash fills in (name, interview time, link, pay…) is a green chip. Tap one to **type over it**: it turns amber, says "no longer from Dash", and can be put back.
  - Edits are for this email only; **Edit the template** opens it on People → Emails. Untouched values are filled in when it goes, so the link is the real one.
  - **Cancel** undoes the whole action (nothing is booked, moved, cancelled or made). Booking, moving, cancelling and starting onboarding also offer **Do it without emailing**. With no email on file, Copy the message is there to text it.
  - The applicant's history keeps the exact words sent (**See the email**), marked **edited** when they differ from the template.
  - On a phone the email opens full screen; on a computer it slides in from the right.
- **Hiring emails come from retail@ecothrift.us.** On People → Emails, Send from, Replies go to and New-application alerts are dropdowns of the store mailboxes (retail@, bill_rollins@ and warehouse@ecothrift.us); alerts can go to more than one. The careers file refuses any other address. The email groups (Applying, Interviews, Offers, Onboarding, Not now) start closed and open with a click.

Migration: `hiring.0012` (check-ins; backfills onboardings already started).

## [2.147.0] - 2026-10-07

User-facing theme: **Settings is easy to find your way around: a search box finds any setting, tabs are areas, and sections expand. Every setting has a proper editor (no raw JSON), shows who changed it last, and can be undone. Users moved to People.** Owner's ask, 2026-10-07.

### Changed

- **Settings (`/admin/settings`):**
  - **Search** finds any setting on any tab (name, description or section). It opens the tab and section and highlights the setting.
  - **Tabs:** Store · Thrift+ (Super User) · Buying (was Assumptions) · Inventory · Retail QA · Printing · AI (Super User) · People · System.
  - **Expandable sections** in each tab show how many settings each holds and how many changed this week, and are remembered on the computer. Thrift+ → Launch is tagged Pre-launch; a Legacy section hides behind "Show legacy".
  - **Proper editors:** on/off switches, $, dates, chips for lists, HTML with a live preview, and read-only for what the print server sets.
  - **Background-job data** (AI cleanup jobs, the AI price check, learned seller numbers, the shipping formula) shows as readable tables, never raw JSON.
  - **The settings that had no home now have one:** the two product-standard switches, four Thrift+ rewards and returns settings, and the email signature. The careers file links to People → Jobs.
  - **Each setting** shows who changed it last and when, **Undo** (puts back the value before the last change), and a lock on owner-only settings.
  - **Deep links:** `?tab=&section=&key=`. The old tabs `assumptions` and `permissions` open Buying and People.
- **Users moved from Admin to People** (staff start to finish: users, applicants, interviews, onboarding, jobs).
- **Code:**
  - `settings/settingsLayout.ts` (where each setting lives), `SettingsPieces.tsx`, `RetailQaTables.tsx`.
  - Removed: `AssumptionsPanel`, `StorePanel`, `SystemPanel`.
  - New endpoint `GET /api/core/settings/history/?key=`.

### Fixed

- Inventory names read "Mon, Oct 5 to Tue, Oct 6" (no en dash), so the no-dashes check passes for these files.

### Tests

- `settingsRegistry.test.ts`: every setting has exactly one home on its own tab; owner tabs; old links; job state kept out.
- `SettingsPage.test.tsx`: the tabs, Pre-launch tag, chips and "changed by"; job state as tables and Unsorted; search jumps tabs.
- `apps/core/tests/test_settings_history.py`: a change is on record and Undo puts it back; staff can't read the history.

## [2.146.0] - 2026-10-07

User-facing theme: **Onboarding: Start onboarding emails the first-day note and gives each new hire a checklist that runs to done; the I-9 is kept apart for Admins; the new hire signs the staff handbook on their phone. Plus staff purchases (payroll deduction, Thrift+ free for staff), switched off until the owner turns them on.** Initiative: `hiring_onboarding` Phases 4 and 4b.

### Added

- **Start onboarding**, from Create employee (on by default) or from People → Onboarding for any employee:
  - a checklist from the careers file, with due dates from the first day (before day 1, day 1, 3 business days, week 1, day 20);
  - the **first-day email**: when and where, who to ask for, what to wear, and the I-9 documents to bring. It's editable on People → Emails → Onboarding.
- **People → Onboarding**:
  - the list, with progress and overdue items in red;
  - each person's checklist: ticks, "Not needed", and T-shirts with a count and size;
  - **Set password code** (the QR for day one), **Email the first-day note again**, and **Cancel onboarding**.
- **Items Dash ticks itself:** the emergency contact, signing in to Dash, the first clock-in, a shift on the schedule, the kiosk badge, the handbook, and the I-9.
- **Form I-9 (Admin only, kept apart from the employee record):** upload the form and copies of the documents, note what was seen, then **Section 2 done**. Each I-9 shows its keep-until date.
- **The staff handbook:**
  - a short first draft on People → Onboarding → Handbook, with a preview;
  - facts still to settle are marked `[confirm: …]`, and publishing waits until none are left;
  - each published version is signed in Dash with a tick, a typed name and a finger signature, and the signed PDF has an audit trail.
- **My onboarding** (`/onboarding`) for the new hire: the emergency contact, the handbook to read and sign, and their own ticks. A banner on **Today** links to it.
- The careers JSON carries `onboarding` (the checklist) and `handbook` (the draft) for AI edits.

- **Staff purchases** (owner, 2026-10-07), both **off** until the owner turns them on in Settings → Store → Staff purchases (Admin only):
  - **Payroll deduction** at the register ("Payroll deduction (staff)"): pick the staff member, and the sale comes out of their next paycheck, all at once. It is capped at 25% (a setting) of their last paycheck for the whole pay period, so new hires with no paycheck yet don't qualify. Someone else must ring it, and each item has been on the floor a day.
  - **People → Payroll deductions**: each pay period's purchases per person, to enter in QuickBooks Payroll, with **Mark entered**.
  - **Thrift+ free for staff**: a membership marked as a staff member's own (Thrift+ → Members) pays no monthly cover while they are active staff.

### Changed

- **Create employee no longer emails a set-password link.** On day one the new hire scans the Set password code and picks their own password (D16). A manager can show it for a new hire from onboarding.

### Fixed

- Calendar dates on the onboarding pages show the right day; the time formatter read them as UTC.
- **Signed offer PDFs:** the letter's fingerprint (SHA-256) is set in monospace. A proportional font joined "ff" in the hash into one ligature, so a hash copied out of the PDF didn't match.
- **A core test** expected 18 seeded AI actions; hiring's careers action (since v2.136.0) makes 19.
- **The handbook draft** has the owner's answers (breaks, call-ins, payday, shirts, phones, staff buying, reporting) and what still fits from the 2024 handbook. One fact is left to confirm: paid sick leave.

Migration: `hiring.0011` (onboarding, I-9, handbook), `pos.0034` (payroll deduction; seeds the switches off), `thriftplus.0010` (staff memberships).

## [2.145.0] - 2026-10-07

User-facing theme: **Everything Thrift+ waits for one switch in Settings, which is off until launch. The customer scanner now runs on real tags and prices, with My account and a new-password page. Thrift+ gets a rewards Calculator: the last inventory's stock under any reward rules, guests and members side by side.** Initiative: `thrift_plus_rewards` (owner, 2026-10-07).

### Added

- **Settings → Store → Thrift+** (Super User only): the **Thrift+ is on** switch (off in production), the staff preview code, test registers, the rewards start and the floor.
- **While Thrift+ is off:**
  - The scanner and member portal API (`/api/thriftplus/public/*`) answers 403 `THRIFT_PLUS_OFF`, and `/scan` shows "Thrift+ coming soon. Ask at the register."
  - A staff phone opens it at `/scan?preview=<code>` (setting `thrift_plus_preview_code`, random at first; migration `thriftplus.0009`).
  - Registers charge the tag except the test registers (as before), and Dash's Thrift+ page stays Super-User-only.
- **Thrift+ → Calculator** (what-if only; nothing changes):
  - **Which stock:** the stock the last inventory counted that is still on the shelf, or all shelf stock.
  - **What it shows:** items, $ retail; guests (the tag) and members (tag − reward), each with total, average price and % of retail. Also a line over the 90 days after launch, and breakdowns by age, % off, price and category.
  - **Inputs:**
    - wait, % of the tag a day, steps (nightly or weekly), curve, floor;
    - same product and similar items (same brand and category) grow slower, with back-stock estimates; demand by category (beta, credibility-blended);
    - shotgun start: oldest age on launch day, old stock at X% of its real age, most % off on launch day.
  - The defaults are the live engine, tested to the cent.
- **Scanner on the real API** (`/api/thriftplus/public/`): real tag lookups and prices, real sign-in, cart, history and price signals.
- **My account** (`/scan?view=account`): rewards, credit and cover, people and cards, recent activity; stop a lost card, take the second adult off, leave.
- **New-password page** (`/scan?reset=<token>`).

### Removed

- The scanner's sample tags, "Start over (mock)" and the "mock sign-in" note.

### Fixed

- Thrift+ portal: stopping a card and removing a person did the change, then answered 405. They now return the updated membership.

### Changed

- Every `thrift_plus_*` setting can be changed only by the Super User.
- The owner's demand dimensions (specialty, collectible, expired consumable, high volume...) are written up as a future improvement: `.ai/extended/thrift-plus-demand-dimensions.md`.

### Tests

- `apps/thriftplus` (78):
  - the switch: off says opens soon, the preview code gets in, on lets everyone in, only the Super User changes it;
  - the calculator (6);
  - the portal fix.
- Frontend: the scanner (coming soon while off), the calculator, settings (48).

## [2.144.1] - 2026-10-06

User-facing theme: **The register makes one sale per scan even when the server is slow, and voiding a sale takes its cash out of the drawer.** Outside initiatives (owner, 2026-10-06: "the drawer fix needs to be in").

### Fixed

- **A slow register no longer opens duplicate sales.** Right after a deploy the server answers slowly. Each repeated scan or Enter made its own sale, so one item landed in 3–4 sales at the same second (12:31 and 14:40 on 10-06). The register now waits for the one sale it is making, and ignores the same scan pressed again while it is on its way.
- **Voiding a sale that was never paid leaves its items alone.** Voiding those duplicate sales had put the paid item back on the shelf. That happened to 2 items on 10-06; Superuser → Requests #14 marks them sold again.
- **Voiding a paid cash sale takes its cash out of the drawer**, and only the cash part of a split sale, so the drawer no longer looks short at close. A sale can't be voided twice.
- **Transactions:** a sale voided before payment shows "Not paid" instead of its cart number, which looked like a broken receipt number.

### Tests

- `apps/pos/tests/test_cart_void.py` (4): a paid cash sale's cash and item come back; split and card; voiding an unpaid copy leaves the paid sale alone; a second void is refused.

## [2.144.0] - 2026-10-06

User-facing theme: **Staff sign in with a simple username (their first name: bill, carrie...) or their email. A manager's Set password button shows a QR and a link; the person picks their own password, and nothing is emailed. Passwords need 8 or more characters, wrong tries lock for 15 minutes, and account changes are logged.** Standards row T61 (house standard D16, Bill 2026-10-06).

### Added

- **Usernames:** the first name in lower case; the last initial on a clash (`bills`, `carrier`). Existing staff get theirs in the migration (bill, carrie, david, ashley, michael, maria). A manager can edit one on the employee panel.
- **Sign in with username or email:** the box reads "Username or email". Older clients that send `email` still work.
- **Set password** on the employee panel:
  - A one-time link, good for 48 hours, shown once with a QR to scan on a phone, plus the person's username. Nothing is emailed.
  - The person picks their own password; their current one works until then. A new link cancels the old one.
  - A new employee needs no typed password: create them, then Set password.
- **Lockout:** 5 wrong tries on a name, or 30 from one address, lock it for 15 minutes. An unknown name counts the same.
- **Account record** (`AccountEvent`): created, role changed, switched off or on, username changed, link issued, password set or changed, locked out. Never a password. `GET accounts/users/<id>/events/`.

### Changed

- **Passwords:** 8 or more characters with Django's checks (not common, not all digits, not like the name), on Set password, Change password, the reset link and new accounts.
- **Delete** switches a person off and keeps their history. The owner can't be switched off.
- **Code:**
  - `accounts/services/usernames.py`, `lockout.py`; `staff_password.check_password_rules`.
  - Migrations: `accounts.0009` (username, AccountEvent) and `accounts.0010` (fills staff usernames; reverse clears them).
- **Still open** (`standards.md`): T68, an owner role and access by area with a route-coverage test; T69, sign-out after 4 hours idle.

### Tests

- `test_usernames_passwords.py` (12): the username rule, sign in by username or email, lockout (and an unknown name), Set password link to a new password and sign-in, the password rules, switch off instead of delete, username edits checked and logged, admins only.
- Hiring tests (61) pass with the new rules.

## [2.143.0] - 2026-10-06

User-facing theme: **Offers signed with a finger: make an offer from the applicant, they read and sign it on their phone, and the signed PDF lands in Dash and in their email. Plus practice runs, to try the whole flow with Carrie without a real applicant.** Initiative: `hiring_onboarding` Phase 3.

### Added

- **Make offer** on an applicant (from Interview scheduled on):
  - the role, pay, type, start date and time, schedule, who they report to (default: the role's hiring manager), a reply-by date (default 3 days) and an optional personal note;
  - **Preview the letter**, then **Email the offer** or **Make offer, copy link** to text it from your phone;
  - what you send is frozen; a new offer withdraws the open one. The stage moves to Offer.
- **The applicant's page** (`ecothrift.us/careers/offer?t=…`, phone-first):
  - the letter, four ticks (can get to the store, OK with the pay and schedule, can do the duties, can meet the physical requirements with or without accommodation), the e-sign agreement and their typed legal name;
  - a signature pad for a finger, with Clear;
  - **Sign and accept**, or **I can't accept this offer** with an optional reason;
  - after the reply-by date it says Expired; after signing, **Download your signed copy**.
- **On signing:** the stage moves to Hired; a signed PDF (the letter, the ticks, the signature and an audit trail: sent to, opened, signed, IP, device, a fingerprint of the letter) is stored privately and emailed to the new hire; a notice goes to you and the hiring manager. A decline sends a notice too.
- **The offer card** on the applicant: status and timeline, **Copy link**, **Email again**, **Withdraw**, **Signed PDF**, **Show letter**, and **Not now (Offer declined)**.
- **Create employee** fills in the role, pay, start date and type from the signed offer.
- **Practice run** (People → Applicants):
  - **Make practice applicant**: pick a role and, optionally, who the emails go to (tap a staff name), a name and a phone. Anything left blank gets a placeholder; must-have answers pass.
  - **Copy practice form link**: the real application form on their phone, where they can leave everything blank and press Send.
  - Practice applicants carry a **Practice** tag (Applicants, the applicant, Interviews). Every email about them starts with **[Practice]**, and so does the calendar entry. Their interviews never take a real applicant's time. Their offer PDF is stamped PRACTICE RUN, and Create employee is off.
  - **Delete all practice runs** removes them with their interviews, offers and files.
- **People → Emails → Offers:** Offer letter, Offer email, Offer signed (welcome) and the signed / declined notice, with AI help and role versions; an **Offer settings** card for who signs for Eco-Thrift, days to reply, the ticks and the e-sign agreement. All of it is in the careers JSON (`offer`).

### Fixed

- The done screens on the careers pages (applied, interview, offer) keep their side margins on a phone.
- The Not now dialog no longer promises "7 days".
- **The Applicants tab counts were wrong** when two applicants were in the same stage (the count showed 1). They count everyone now.

Migration: `hiring.0009` (offers), `hiring.0010` (practice runs).

## [2.142.0] - 2026-10-06

User-facing theme: **The inventory page opens fast. It took close to a minute; the header now loads in a fraction of a second, and PR Fix-it's list is quicker too.** Initiative: `inventory_effort` (owner: "this page takes FOREVER").

### Fixed

- **The cause** (measured on production, inventory 14):
  - The inventory page's header made one call that also loaded every session and problem. It took 54 s and 454 queries.
  - Each problem row also loaded the inventory's two lists of ~31,000 item ids, about 250 MB for 500 rows. PR Fix-it's list used the same query.
- **Problems now leave those lists out** (`InventoryCount.HEAVY_FIELDS`, deferred). On production the query went from 54 s to 0.08 s.
- **The header asks for the summary only** (`counts/<id>/?light=1`). The Sessions tab still loads sessions and problems.

### Changed

- **Summary tab:** a done inventory keeps its report (`summary_cache['report']`), with problems and fixed read live. The counted items are read once, not twice.
- **Order estimates:** "sold so far" is kept 10 minutes (it reads every sale of those orders), and the page says when it was read.
- **Data quality:** "needs a person" is checked in 3 queries instead of about 600.

### Tests

- `test_counts.py` (66): a done inventory's report is kept while its problems stay live, and the header is light.

## [2.141.0] - 2026-10-06

User-facing theme: **Each inventory gets a Data quality tab: the data errors the count exposed, each with how many, examples, and its fix. Three are fixed in bulk through Requests the owner approves, with an undo. Shrinkage gets a "Sold online" estimate.** Initiative: `inventory_effort` Phase 7.

### Added

- **Inventories → the inventory → Data quality.** Each finding shows how many, examples, the data-quality register ID and the fix. Three fixes are Requests: a button stages one, and the Super User approves it on Requests, with a preview and an undo.
  - **No order, but the old tag says which** (ITM-16):
    - Items retagged from the old system in March and April with no order get the order of the old tag named in their notes.
    - On the dev copy: 9,211 items (4,510 on the shelf, 4,701 sold, $46k of sales), 89 orders.
    - A plain update, so no order is re-costed.
  - **Sold tags found on the shelf** (SHR-05): each keeps its tag on the shelf; the old sale moves to a new item number, and its problems are marked fixed. 196 on the dev copy.
  - **Found on the floor, but the system has it as scrapped, intake or lost** (SHR-06): back on the shelf. 61 on the dev copy.
  - **Guard:** an old tag that was already retagged in the spring is left alone by both, so no item counts twice. The finding says to take the old tag off (11).
  - **Listed with their rule:** no order and nothing says which (371), counted with no retail (412), priced above retail (5), price $0 (1), the same tag in two sessions (37), maker's barcodes scanned (196), our tag with no item (4), counted then sold (31, normal).
- **Shrinkage: "Sold online"** (owner): a new estimate. It is not true shrink, asks for no price, and counts as no sale. It has its own total.

### Changed

- **Code:**
  - New `services/quality.py` and three kinds in `stocktake/approval_kinds.py`; `duplicate_tag.undo_move_sale`.
  - Endpoints: `counts/<id>/quality/`, `counts/<id>/quality/request/`.
  - Migration `stocktake.0007` changes choices only.
- **Data-quality register:** ITM-16, SHR-05, SHR-06 and an imputation row.

### Tests

- `test_counts.py` (65): each fix applied and undone, the retagged-copy guard, managers only, and "Sold online" changes nothing on the item.

## [2.140.0] - 2026-10-06

User-facing theme: **Every inventory is in one list, and each one opens to its own page with Summary, Shrinkage, Order estimates and Sessions tabs. A manager starts an inventory; a scan never does.** Initiative: `inventory_effort` Phase 6 (the owner's design).

### Added

- **Inventory → Inventories** (managers). One row per inventory, newest on top. Each row shows:
  - In progress or Done.
  - Counted (items, $ at price, price % of retail) and not found (items, $).
  - Coverage, sections done of all, sessions, hours, and who counted.
  - Problems still in PR Fix-it, and how many not-found items have an estimate.
- **The inventory page** (`/inventory/inventories/<id>`), with tabs:
  - **Summary:** the inventory report.
  - **Shrinkage:** what it did not find. Each item reads "Shrink (general)" until it is estimated as back stock, owner took, sold as generic, stolen, broken or scrap. Estimates only; nothing changes on the item.
  - **Order estimates:** per order, cost, sold so far and the found items still unsold. Set the sell-at to 100%, 50% or a custom %, with a Total line. A switch adds the items estimated as back stock.
  - **Sessions:** each section with its sessions (one person, one section), mark bad, scans and delete; it lists the sections not done yet.
  - **Header:** In progress / Done, PR Fix-it (N in carts), and End inventory or Reopen.
- **Start inventory** (managers), on Run count or on Inventories.

### Changed

- **Run count** counts only into the inventory in progress. With none in progress it says so, and a manager sees Start inventory. The Super User edits sections there (**Edit sections**). The manager tabs are Count | Inventories.
- **PR Fix-it** works one inventory at a time: the newest by default, with a picker for an earlier one or all. A scanned tag still finds its problem in any inventory.
- **Old links** (Count sessions, the report, Not found) open the matching tab of the inventory page.
- **Code:**
  - New `services/inventories.py`.
  - Endpoints: `inventories/`, `counts/start/`, `counts/<id>/orders/`, `fixit/inventories/`; `issues/?count=`.
  - Migration `stocktake.0006` adds `summary_cache`, the list's numbers kept when an inventory is done.

### Tests

- `test_counts.py` (60): only a manager starts an inventory, no run without one, the list's numbers kept at End and dropped at Reopen, order estimates count found and back stock once, PR Fix-it per inventory.
- Nav and count vitest (64).

## [2.139.0] - 2026-10-06

User-facing theme: **Interviews: applicants pick their own interview time from a private link, you see every interview in People → Interviews, and you score it on your phone.** Initiative: `hiring_onboarding` Phase 2.

### Added

- **Invite to interview** on an applicant:
  - **Email interview link**, or **Copy link (to text)** to send it from your own phone;
  - opening the link from the email is the email confirmation;
  - **Book for them** when you set the time together on the phone.
- **The applicant's page** (`ecothrift.us/careers/interview?t=…`, phone-first):
  - pick a day and a time from the open times;
  - change or cancel later with the same link;
  - an old or expired link says so.
- **Emails**, all editable in the careers JSON:
  - booked, moved and cancelled, each with a calendar file (`.ics`) for the applicant;
  - a notice, with the calendar file, to the interviewer and the hiring manager;
  - a reminder the day before, sent by the 10-minute mail job (no new Scheduler entry).
- **Stages move on their own:** booked → Interview scheduled; cancelled → Contacted; Done → Interviewed; **No-show** opens the Not now draft with No-show picked.
- **People → Interviews:**
  - Today / Upcoming / Past;
  - change the interviewer, reschedule, cancel, No-show, **Scorecard / Done**;
  - the weekly hours (default Monday to Friday, 9 AM to 5 PM, 30-minute interviews, 14 days ahead, 12 hours' notice);
  - **Open extra time** and **Block time**.
- **Scorecard:**
  - the role's interview questions, each with 1–5 stars and a note;
  - Overall Hire / Maybe / No;
  - "Could they lead this area someday?";
  - notes.

  The three roles get six starter questions each; the last one listens for a future lead.
- **The careers JSON** now also holds `interviews` (the hours and rules), `defaults` (the hiring manager and interviewers a new role starts with) and the six interview emails, with their keys in the indexes.
- **Email attachments** now go through Microsoft Graph (`apps/mailbox`), so the calendar files arrive in production.

### Changed

- **AI help on each role and each email, not a chat.**
  - In a role's **Edit** dialog and on every email: tap **Polish / Shorter / Fuller / Warmer / In my voice** (or **Just my note**), optionally add a note, and press **Improve**.
  - The answer fills the editor. Changed fields are outlined in purple, with **Undo AI changes**; nothing saves until Save.
  - Model and effort default to Settings > AI and can be picked per run.
- **AI runs in the background.** Dash polls until it's done. Heroku cuts any request off at 30 seconds, and the whole-file Ask AI took about 44 seconds, so it failed with a 503 (H12).
- **The role editor** now covers the role's application question(s) and interview questions too.

### Added

- **People → Emails:**
  - every hiring email in one list (applying, interviews, not now);
  - who it goes to and when;
  - edit the subject and message, tap a placeholder to insert it;
  - a live preview with a sample applicant;
  - AI help;
  - the sender, reply-to, alert address, review days and reply days.
- **Universal emails with role versions.** Every email has one version for all roles, and any role can have **its own version** (it starts as a copy; **Use the version for all roles** goes back). Sending picks the applied role's version when it has one. The careers JSON carries them per role (jobs[].emails; keys in indexes.email_templates).

Migration: `hiring.0006` (interviews, extra and blocked times, the booking link), `hiring.0007` (starter interview questions, only where a role has none), `hiring.0008` (AI runs, role email versions).

## [2.138.0] - 2026-10-06

User-facing theme: **The register and the inventory count never stop on a tag the system has elsewhere. Two items that shared a tag are sorted out by moving the old sale to a new item number. Orders gains an "If it all sells" view, and its numbers no longer count old-system rows that never had a recorded sale.** Initiative: `inventory_effort` Phase 5, and the owner's "no errors" rule.

### Changed

- **Register: a sold tag in hand rings up.** Two items shared that tag, and the one in hand is real.
  - Its old sale moves to a new item number (completed register lines and delivery jobs move with it; the money does not change).
  - The item keeps its tag and is added to the cart as usual.
  - Consignment and online-listed items still stop for a person.
- **Inventory count: every scan counts.**
  - A sold tag gives the warning sound and asks **It's here: keep this tag** (the same fix, done on the spot), **Not sure: PR cart**, or **Leave it**.
  - An item the system has as intake, lost or scrapped goes back on the shelf and counts, with nothing to answer.
- **PR Fix-it:** scanning a sold tag keeps it and moves the old sale, with nothing to print. **Keep this tag** is the main button on those cards; **Print as new** stays for consignment and online items.
- **Orders numbers:** the April import's old-system rows marked "scrapped" (data-quality ITM-06: no recorded sale) are left out of Priced, approved retail, retail processed and the item count, and the order is marked "Old system". Across all orders, Priced goes from $5.69M to $3.24M.
- **New flags:** more items than the manifest, no cost (placeholder orders), and the status says ordered, paid or shipped while items are checked in.

### Added

- **Orders → If it all sells** (`?view=profit&x=`). Columns:
  - Order and description, Cost, Retail, Priced, Sold, Left now.
  - Left at X%, Est. profit (Sold + Left at X% − Cost), % of cost.
- **X:** quick 100% and 50% or a custom %, with the Orders filters (date range by ordered date) and a Total line.
- **Code:** `services/duplicate_tag.py`. Migrations `inventory.0109` and `stocktake.0005` change choices only.

### Tests

- `test_counts.py` (57): a sold tag is counted and kept on the spot, a lost item goes back on the shelf, PR Fix-it moves the sale, and consignment needs a person.
- `test_cart_add_item_audit` / `test_cart_add_resale_copy`: the register rings up a sold tag and moves its sale; consignment and online items still stop.
- `test_purchase_order_financials`: old-system rows left out and the new flags.
- `profitColumns.test.ts`: the If it all sells maths.

## [2.137.0] - 2026-10-06

User-facing theme: **Fuller role pages on ecothrift.us/careers with a clear path to lead, all of hiring in one JSON file for any AI (or Ask AI in Dash with your model and effort), and a hiring manager and interviewers on every role.** Initiative: `hiring_onboarding` (Phase 1 follow-up, at the owner's request).

### Changed

- **Each role page** now has:
  - About the role;
  - What you'll do (7–8 bullets);
  - What great looks like (from the 2024 job descriptions' performance metrics);
  - What we're looking for;
  - Nice to have;
  - The physical side (lifting "with or without accommodation", step stools and ladders);
  - Room to grow.
- **The side box** names the Canfield store and who you work with (Bill, the owner, and a small team). The repeated schedule line under Apply is gone.
- **The careers page** gets a Room to grow block: each area (retail, processing, restoration) has a lead, and strong people can step up to it.
- **Google Jobs** gets the full description, plus responsibilities, qualifications and physical requirements.
- **The form** gets two optional questions: "Would you like to lead your area?" and "Have you led or trained anyone?". **People → Applicants** marks a yes with **Wants to lead**.
- **Jobs & careers page:** the role editor edits every section. The careers file and the AI brief carry them, with a length guide (about 250–300 words, no degree or years-of-experience rules for hourly roles, no invented perks).

- **Everything in one JSON for AI.** On **Jobs & careers page**:
  - **Download for AI (.json)** gives one file: instructions, the keys an AI may use (staff with id and email, departments, question types, statuses, Not now reasons, email placeholders, the never-ask list), and the current settings (careers page, screener questions, every role, the emails);
  - **Copy for AI** puts the same thing on the clipboard;
  - **Upload or paste JSON** takes the AI's answer (the whole file or just the settings; YAML still works) and lists every change before Save;
  - a value that isn't in the keys (an unknown email, a department that doesn't exist) is refused.
- **Ask AI in Dash** has **Model** and **Effort** pickers (the active models in Settings > AI; defaults from the Hiring purpose) and can download what the AI returned.
- **Each role has a hiring manager and interviewers** (staff), set in the role editor or in the JSON. The hiring manager also gets the new-application alert. A role's department goes to the new hire at **Create employee**.

Migration: `hiring.0003` (the new role fields), `hiring.0004`, `hiring.0005` (hiring manager, interviewers). The text is loaded only where a role still holds the seed text, and the lead questions are added to the saved form.

## [2.136.0] - 2026-10-06

User-facing theme: **Hiring starts in Dash. A careers page at ecothrift.us/careers takes applications from a phone in about 5 minutes, and People → Applicants tracks each one from New to Hired or Not now.** Initiative: `hiring_onboarding` Phase 1.

### Added

- **Careers page** (`/careers`, `/careers/<role>`, `/careers/apply`):
  - the owner's three roles (Retail, Processing, Restoration), the mission and "what we ask";
  - "From $15/hr, set by skill"; each role page carries Google Jobs data;
  - hidden until the owner turns it on in Dash. A preview link shows it while it is off.
- **The application, screener inside:**
  - name, phone, email, roles, availability, start date, the four yes/no must-haves, pay wanted, two short answers and a question per role;
  - resume optional (PDF, Word or a photo, shrunk on the phone);
  - an unticked text-consent box, recorded with its wording (D17);
  - bot guards: a hidden field, a minimum fill time, a rate limit, and file checks by their bytes.
- **Emails:** the owner's auto-reply to the applicant, and an alert to the owner with a link into Dash. Replies go to the owner.
- **People workspace** (key 9), **Applicants:**
  - tabs by stage with counts;
  - red and green must-have marks, a 1–5 rating, and search and role filters;
  - each applicant's answers, resume, call / text / email buttons, notes and a timeline;
  - **Add applicant** for walk-ins and emailed resumes;
  - **Not now** with a reason and a drafted email that only sends on **Send**;
  - **Create employee** makes the Dash user and employee record, then reminds about QuickBooks.
- **Jobs & careers page:**
  - edit roles and turn the page on or off;
  - one careers file (YAML or JSON) holds the page, form, roles and emails: **Copy for AI**, **Update from YAML / JSON** (lists every change before Save), **Draft with AI**, **Export YAML**.

### Changed

- `/terms` and `/privacy` name job-application texts and how applications are kept (dated October 6, 2026).
- The dev servers take `ECOTHRIFT_API_PORT` / `ECOTHRIFT_STAFF_PORT` / `ECOTHRIFT_PUBLIC_PORT`, so two coders can run side by side. Defaults unchanged.

Migration: `hiring.0001` (new tables) and `hiring.0002` (the three roles, the `HIRING_CAREERS` AI purpose).

## [2.135.0] - 2026-10-06

User-facing theme: **The inventory report: totals, who counted what, and a breakdown by any dimension (bar or pie, counted next to not found, click through to the items), plus price as % of retail in 1% steps.** Initiative: `inventory_effort` Phase 4.

### Added

- **Inventory report** (`/inventory/count/<id>/report`, the inventory's **Report** button). It replaces the old "missing" report page; the Not found page covers that list now.
- **Totals:** items counted, $ at price and retail, price as % of retail (weighted), coverage (expected items counted), not found, hours scanning, runs, scans, problems and how many are fixed.
- **Who counted:**
  - Each person's items, $ at price and retail, hours, items per hour, runs, bad runs, and problems found.
  - An item counts for whoever scanned it first. Click a name to list their items.
- **Breakdown:**
  - Group by category, subcategory, vendor (both Targets as one), order, time on the shelf, price as % of retail, price or person.
  - Measure items, $ at price or $ retail. Show counted, not found or both.
  - Bar or pie chart with a table beside it. Click a bar, slice or number to list the items, with CSV.
- **Price as % of retail:** a histogram in 1% steps, with the bucket edges marked. The buckets (under 20 / 20–29 / 30–39 / 40–49 / 50–59 / 60+) follow the real distribution of the first count, which peaks at 25%, 35% and 50%.
- **Print and CSV:** a print button (the menus are left off the page) and a CSV of counted items.
- **Endpoints:** `GET /api/stocktake/counts/<id>/summary/`, `breakdown/?by=`, `histogram/`. The item list takes `scope=counted` and `person`.

### Removed

- The old count report page (`CountReportPage`); its route now opens the new report.

### Tests

- `test_counts.py`: totals and price % of retail, people (first scan wins), breakdowns by % bucket and person, the histogram, counted items by bucket and by person, and the API with its permissions.

## [2.134.0] - 2026-10-06

User-facing theme: **Not found: every item the inventory expected and did not find, with a quick way to mark what each one really is (back stock, owner took, sold as generic, or shrink), one at a time, by selection, by filter, or a whole order, product, vendor or category at once.** Initiative: `inventory_effort` Phase 3.

### Added

- **Not found** (`/inventory/count/<id>/shrink`; the inventory's "Not found" button opens it).
  - The list is expected minus counted. An item scanned later or claimed in PR Fix-it leaves it by itself.
  - Columns: SKU, item and category, order, vendor, price, retail, time on the shelf, last counted in an earlier inventory, and its mark.
  - Server-side sort and paging: 11,852 rows load in about half a second.
  - Search (SKU, title, order) and filters: marked or not, vendor, category, time on the shelf, price band.
- **Totals:** Open, Back stock, Owner took, Sold as generic and Shrink (stolen, broken, scrap), each with its value at price. Click one to filter.
- **Marks:**
  - Tick rows and mark them, or mark everything in the current filter, with an optional note.
  - Every mark can be undone, and a bulk mark is undone in one go.
  - Nothing changes on the items until the inventory is closed (Phase 7).
- **By order / product / vendor / category:**
  - Not found against expected, % not found, $ at price and retail, still open, and what has been marked.
  - The most items not found come first.
  - Click a name to see its items, or mark a whole group's open items at once. The real top: Walmart `WLMRT-O99-8G11`, 4,332 of 12,166.
- **CSV** of the current list.
- **Model:** `ShrinkMark` (migration `stocktake.0004`). Categories come from the product standard when it has a real one. Both Target vendors group as one.

### Tests

- `test_counts.py`: the list is expected minus counted; marks move items out of Open; undo by batch and by item; only not-found items can be marked; mark by filter and by group; found later and sold meanwhile leave the list; the API, its permissions and the CSV (51 tests).


## [2.133.0] - 2026-10-06

User-facing theme: **One inventory runs over as many days as it takes (no more reset at midnight), and PR Fix-it fixes most problem items from the scan alone, printing the new tag with no click.** Initiative: `inventory_effort` Phases 1 and 2.

### Changed

- **One inventory across days:**
  - The first full count (10-05) split at midnight into a second count, because a count was one per calendar day.
  - Now an inventory stays open until a manager presses **Close inventory**, which asks first. Only one is open at a time.
  - The count screen, Sessions and the report say "inventory" and show the days it ran.
- **Expected:**
  - Expected = the items on the shelf when the inventory started, minus items that left the shelf (sold, scrapped, lost) before they were counted. Sales during a days-long inventory no longer look like shrink.
  - Stock checked in after the start is not expected; scanned, it still counts.
  - Closing keeps what it expected at that moment.
- **PR Fix-it, one scan, one answer.** Scanning a tag on To fix does the fix when it is certain, and the new tag prints by itself:
  - sold or double-counted tag → new item from the same product;
  - system says intake / lost / scrapped → back on the shelf;
  - bad tag → reprint;
  - a price the counter wrote down → set it and reprint.

  Anything else opens its card with the cursor in it.
- **No tag:** find the product. **It's ITM…** claims the oldest item of it that the inventory has not found yet, so the item leaves the potential shrink and its tag prints. Or **New** prints a new item at the last price.
- **Wrong title:** "Or pick the right product" moves the item to it and reprints.
- **Shrink** on any problem item: stolen (lost), broken or scrap (scrapped). Broken and scrap can be salvaged as a new item at a price.
- A "fixed today" count on PR Fix-it.

### Fixed

- **Print as new took up to 30 s on big loads.** A new item re-costed every item on its order, for no change, since an item's cost depends only on its own retail and its order's totals. `duplicate_item_for_resale` now skips that pass; the new item's cost is set as before.

### Added

- Migration `stocktake.0003`: `InventoryCount.closed_by`, `closed_expected_ids`; `day` is no longer unique.
- `POST /api/stocktake/fixit/scan/`, `GET /api/stocktake/fixit/products/`.
- Request kind `stocktake.merge_counts` (merge one inventory into another, with undo), for joining the 10-06 half of the first count back into 10-05 after this deploy.

### Docs

- `.ai/initiatives/inventory_effort.md` (new; seven phases from the owner's list after the first count, with production numbers), `inventory_count.md` (Version 3), index and compass.

### Tests

- `test_counts.py`:
  - a run after midnight stays in the same inventory;
  - a run left in another inventory stops;
  - a new inventory starts after close;
  - reopen is refused while another is open;
  - close keeps expected;
  - merge and undo;
  - each one-scan fix, claim, new from product, right product, shrink with and without salvage, and the endpoints (45 tests).

## [2.132.0] - 2026-10-02

User-facing theme: **Step two of retiring manifest templates: the old template columns and table are dropped from the database.** Initiative: `intake_updates` Phase 5. Nothing changes on screen.

### Removed

- Migration 0108 drops `PurchaseOrder.template_id` and its three template caches, and the `inventory_csvtemplate` table. v2.131.0 (migration 0107) had already removed them from the code, so no running code reads or writes them.

## [2.131.0] - 2026-10-02

User-facing theme: **The AI picks the Preprocessing formulas as soon as a manifest is uploaded, and manifest templates are gone.** Initiative: `intake_updates` Phase 5.

### Changed

- **Formulas on upload:** every way a manifest reaches an order (upload on the order, won → PO from Buying, the intake test reset) starts one background AI job. The upload does not wait. The job stores the formulas, the model used and the time on the order; a new upload runs it again. A failed call is retried three times; a job whose process restarted starts again on the next look at the page.
- **Model:** the job uses the model and effort set for **Preprocessing suggest** in Settings → AI.
- **Preprocessing step 1:** shows each standard field with the AI's formula, its reason and its result on the sample rows, then the raw columns and the formula preview. Any one formula can still be fixed by hand. While the AI is working the step says so and fills in by itself. If the AI fails, the step says so plainly, fills in the built-in column-name guesses and offers "Try the AI again", so Standardize is never blocked.
- **Standardize** uses the formulas on the page, else the AI's, else the built-in guesses.
- A new manifest upload also clears the formulas from the old file.

### Removed

- The template picker, the new-template name box, **Clear Formulas** and **Use AI** on step 1.
- Manifest templates in the code: the `CSVTemplate` model, its `/inventory/templates/` endpoint and admin, `PurchaseOrder.template` and its three caches, the header-signature template match, `save_template` / `save_template_as_new` / `template_id`, the prior-template hints in the AI prompt, and every front-end piece (`TemplateSelector`, `getTemplate`, the types). Migration 0107 removes them from Django and lets the old columns take NULL; the next release drops the columns and the table, so no deploy breaks the running dynos.

### Docs

- `.ai/extended/inventory-pipeline.md`: the CSV Template System section is replaced by the AI formula job.
- `.ai/initiatives/intake_updates.md`: Phase 5 record, with one real manifest per main vendor (Amazon, Target, Walmart): title, quantity and unit retail right on every sample row.

### Tests

- `test_formula_job.py`: the job starts on each upload path (order upload, upload from bytes for won → PO and the test reset, the retry endpoint), stores formulas, model and time, retries, reports a failure, yields to a newer upload, heals after a restart, and builds its prompt from headers and sample rows only.
- `test_preprocessing_redesign.py`: step 1 receives the AI's formulas; Standardize with the page's formulas and no template fields, with the AI's formulas, and with the built-in guesses after an AI failure. Template tests removed; `test_vendor_merge.py` and `test_po_manifest_meta_surface.py` updated.

## [2.130.0] - 2026-10-02

User-facing theme: **An order opens as a modal over the Orders list, the New Purchase Order form is faster (order number first, vendor guessed, sums like 412.50+38), the list shows each expected delivery, the Vendors list and each vendor's page show how the vendor performs, and the code to fold the old Target vendor into TRGET is ready for the owner's approval.** Initiative: `intake_updates` Phases 2, 3 and 6.

### Changed

- **Order modal:** clicking an order (or any order link) opens it in the standard object modal, 1,400 px wide, with a close X. `/inventory/orders/:id` opens the Orders list with that order's modal, so bookmarks and links still work, including links that open the intake timeline drawer. In the product, item and check-in modals, the order link swaps the content (Back arrow) instead of leaving the page.
- **New Purchase Order:** Order Number comes first; Vendor sits to its right and fills itself from the order number's prefix (the vendor most earlier orders with that prefix belong to, then a vendor whose code matches); it can still be picked by hand.
- **Dates:** Ordered Date and Paid Date. A paid date marks the new order paid. Expected Delivery is set on the order.
- **Retail** sits on the Description row.
- **Money boxes add sums:** Purchase Cost, Fees, Shipping and Retail take `412.50+38`; the box shows the sum when you leave it, Total Cost uses it as you type, pasting keeps the `+`, and a part that is not a number shows an error and blocks Create.
- **Create** stays on the list with a message naming the new order; **Create & Open** opens its modal; Enter means Create.
- **Orders list:** a short `EXP · Oct 8` line under the status shows the expected delivery date.
- **Vendors list:** Orders (last order date under it), Spent, Landed %, Priced %, Manifest accuracy, % sold, Recovery and Days to sell, each sortable; contact and phone moved under the name. A period choice (Last 90 days, Last 12 months, All time, by ordered date) applies to the list and the vendor page. The numbers are kept six hours and show when they were worked out, with Refresh.
- **Vendor page:** a card for every metric (the Orders page card style), then its orders in the Orders page columns; Details moved to the second tab. Missing data shows `-`, never 0; orders from the older data era are counted and named.

### Added

- `GET /api/inventory/orders/vendor-guess/?order_number=` (`services/order_vendor_guess.py`).
- `GET /api/inventory/vendors/metrics/?period=` and `/vendors/<id>/metrics/` (`services/vendor_metrics.py`), and `python manage.py warm_vendor_metrics` for a nightly Scheduler run.
- Request kind `inventory.merge_vendor` (`services/vendor_merge.py`): moves every order, manifest template and vendor product ref from `TGT` to `TRGET` (refs that clash on vendor item number are merged: times seen added, newest cost and date kept), refreshes the orders' vendor caches and search text, and deletes `TGT` only after a re-count finds nothing left. Undo puts `TGT` back with its id. Nothing runs until the owner approves it in Dash.

### Fixed

- The legacy backfill (`backfill_phase1_vendors_pos.py`) maps the old `TGT` prefix to `TRGET`, so a re-run cannot bring `TGT` back.

### Tests

- `moneySum.test.ts` (sums, spaces, `$` and commas, a bad part), `CreatePurchaseOrderDialog.test.tsx` (vendor guess, Create stays, Create & Open opens, Enter means Create, a bad part blocks Create), `expectedLine.test.ts`.
- `test_order_vendor_guess.py` (prefix rules, orders before code, inactive vendors, the endpoint, paid date on create), `test_vendor_merge.py` (every table moved, clash merge, undo, no-op, the backfill mapping, the Request preview), `test_vendor_metrics.py` (each definition on two vendors, the weighting, missing data, the period, the endpoints). Hand check: Target's last 12 months equal the Orders page summary for the same 24 orders.

## [2.129.0] - 2026-10-02

User-facing theme: **The Orders page numbers follow the owner's definitions: Cost with recovery expected, Retail from the manifest with how much was processed, Priced at the starting price, and Sold with % sold and what is left.** Initiative: `intake_updates` Phase 1.

The code went out in commit `b97cf8de` (Heroku v398) before this version bump: a failed bump step did not stop the ship script, so that commit carries v2.128.0's message. This release adds only the version, this entry and nothing else.

### Changed

- **Cost:** total cost; under it, recovery expected (Priced starting / Total cost).
- **Retail:** the total from the manifest (quantity x unit retail), with a `!` when it is more than 2% off the listing retail or there is no manifest; under it, the manifest retail of the items checked in from manifest rows (disputed ones left out) and its % of the manifest.
- **Priced:** Priced (starting), the price at check-in of every item checked in, extras included, not today's marked-down tag; under it, the approved retail of everything checked in as a % of the manifest (near 100% is normal).
- **Sold:** net sold; under it, % sold (of the starting price) and unsold left (today's price of what has not sold, shrink not counted). The 7-day line is gone.
- The summary cards above the table use the same definitions on the selected or filtered orders, and a line names how many orders have no manifest or a manifest off from the listing.
- Labels are spelled out (no more PRC / MFT / EST REC); each cell's tooltip explains both lines.
- Missing data shows `-` with the reason, never `$0`.
- The summary is about twice as fast: the second register-cart pass (for the 7-day line) is gone.

### Docs

- `.ai/initiatives/intake_updates.md` (the owner's plan, seven phases) and its record; `.ai/extended/inventory-pipeline.md` describes the numbers; also the owner's pending `floorplan_rebuild` initiative and the index.

### Tests

- `test_purchase_order_financials.py`: each definition with extras, a disputed item, a row not received, a markdown after check-in (and the check-in's own price line ignored), a lost item, missing data flags, and the summary. Hand-checked on three real orders (clean, with a dispute, with extras): every number equal to a second, simpler calculation.

## [2.128.0] - 2026-10-02

User-facing theme: **The Inventory workspace: sortable search, PR Fix-it with Quick reprice inside it, and a Run count that looks finished on a desk and on a phone.** Outside initiatives (owner requests, 2026-10-02).

### Changed

- **Menu:** the workspace is now **Inventory**: **Search**, **Run count**, then PR Fix-it under a line. Quick reprice left the menu.
- **Search:**
  - Every column header sorts all the matches (high to low first; A to Z for Product), blanks last; the sort is kept in the address bar.
  - A select-all box in the header.
  - No hint line and no "Bulk work" button: the bulk bar shows only when something is ticked or tags are printing; managers get a small "Price changes" link.
  - The product column shrinks so the number columns fit on a 1440-wide screen.
- **PR Fix-it:**
  - One scan box, in the same place on every tab (To fix, To relocate, Fixed, Quick reprice).
  - Each problem is a card: problem, item and fix side by side on a desk, stacked with thumb-size buttons on a phone. The item shows its price against retail.
  - A scanned tag that is in no cart offers "Quick reprice" for it.
- **Quick reprice** lives in PR Fix-it (`/inventory/pr-fixit?tab=reprice`): % off or $ off, presets (10 / 25 / 50%), a "never below" floor, the result card and today's total. Old links and the item's Quick reprice button land there.
- **Run count:**
  - A Count / Sessions switch: tabs on a desk, two buttons fixed to the bottom on a phone (managers and up).
  - The start screen shows today's date, counted today, sections done and what needs an answer (one compact row on a phone), and the sections as cards marked Start, Continue or Count again.
  - With no sections, a "Set up the sections first" card explains what a section is; the Super User gets one-tap starters and a box to add more.
  - The PR Fix-it links are gone from the count screens (it is in the menu).
- **Sessions:** a Delete button on every count row for the Super User (with a confirm step), a card background for the table, and a proper empty state.

### Tests

- `test_inventory_search.py`: sorting both ways with blanks last. `slotCNavLayout.test.ts`: the Inventory workspace. Checked in a browser at desk and phone sizes on a copy of production.

## [2.127.0] - 2026-10-02

User-facing theme: **Inventory search shows retail and "percent of retail", so a price is easier to set.** Outside initiatives (owner request, 2026-10-02).

### Added

- **Search rows:** a Retail column (the typical retail of the product's items), and under the shelf price and under the average sold price, that amount as a percent of retail.
- **Similar products:** the same Retail column and both percentages.
- **Items list:** a Retail column and a "% of retail" column (what a sold item sold for, or a shelf item's tag price, against its retail).

### Production data (2026-10-02)

- Request #10 closed the product review queue: 386,056 old proposals closed as superseded, 40 applied on the 11 products that had no standard. Nothing is waiting for review.

### Tests

- `test_inventory_search.py`: retail and both percentages on a search row.

## [2.126.0] - 2026-10-02

User-facing theme: **A shorter menu: Product review, Kiosk and the Floor copy of Floorplans are gone, and the old review queue can be closed in one step.** Outside initiatives (owner request, 2026-10-02).

### Changed

- **Product review** left the menu, and `/inventory/product-review` goes to Inventory search. Products get their standard at intake and from the pipeline; nothing creates review items any more.
- **Kiosk** left the menu. The `/kiosk` address still works (it is the time clock).
- **Floorplans** is in Studios only (it was also under Retail Floor).

### Added

- **Request "Close the product review queue"** (`inventory.close_review_queue`): the open proposals from the 2026-09-23 backfill are closed as superseded for every product that already carries the product standard (those products are not changed), and applied for the few that do not. Undo reopens what was closed.

### Tests

- `test_approval_kinds.py`: close, apply and undo of the review queue. `slotCNavLayout.test.ts`: the new menu layout.

## [2.125.0] - 2026-10-02

User-facing theme: **Inventory search can change prices and reprint tags in bulk, shows similar products for price research, and is faster on broad searches.** Outside initiatives (owner request, 2026-10-02); design in `.ai/extended/inventory-search.md`.

### Added

- **Bulk price change** (managers and the owner): tick products (every shelf item of each) or single items, then Change price: percent off, dollars off or a set price, with optional rounding to .99 or to the dollar. A preview shows the count and the total before and after. Only items on the shelf change; no price goes below $0.50; at most 5,000 items at once.
- **Bulk work drawer:** tag print progress, and for managers the recent price changes, each with Reprint tags and Undo. Undo puts the old price back on every item that still holds the new one and is still on the shelf.
- **Bulk tag reprint** (staff) for whatever is ticked.
- **Similar products:** a link under a product's items lists the closest products by meaning, with on shelf, price, sold, average sold and days to sell. It reads the stored vectors only; no model is loaded on the web server.
- `BulkPriceChange` (who, the rule, each item's price before and after) and a `price_change` history line per item. API under `/api/inventory/bulk-price/` and `/api/inventory/search/similar/`.

### Changed

- **Speed:** a partial index for "is anything of this product on the shelf", and one pass for the page and the count. On a copy of production a one-letter search went from about 330 ms to about 140 ms.

### Operations

- The web dyno is Standard-2X (1 GB) since 2026-10-02 (it was Standard-1X, 512 MB), at the owner's order: the embedding model takes about 200 MB per process, which the intake switch `product_standard_at_intake` will load.

### Tests

- `apps/inventory/tests/test_bulk_price.py` (the rule math, preview, apply with history, undo, managers only, staff reprint, similar products). Checked in a browser on a copy of production; printing tags in bulk was not tested there (no print server on that machine).

### Migrations

- `inventory/0106_bulk_price_change_and_shelf_index`: the new table and one small index on items. The release phase runs it.

## [2.124.1] - 2026-10-02

User-facing theme: **Housekeeping: the repo's instructions, standards list and scripts on GitHub now match the owner's PC.** No app code changes; nothing to deploy. Outside initiatives (house standards D15, D18; rows T55, T56, T57, T64 to T66).

### Changed

- **Ship and deploy rules (D18):** `.ai/protocols/ship.md` and `deploy.md` replace `ship-git.md` and `ship-heroku.md`. "Ship" = GitHub only; "deploy" = what is on GitHub goes to Heroku, with no backup step. The coder runs every command.
- **Scripts ask nothing:** `scripts/deploy/ship.bat` and `deploy.bat` replace `ship_git.bat` and `ship_heroku.bat`; prompts removed from `scripts/db/backup_prod.bat`, `printserver/distribute.bat` and the dev starter. env-sync 1.1.0 (`push --confirm <app>`).
- **Standards list:** `.ai/initiatives/standards.md` replaces `tech_target.md` (one list, every row dated); `standards-review.md` replaces `tech-target-review.md`. Production rows re-dated: the owner's rule is that everything goes to production as soon as it is done and tested.
- **Docs:** the Thrift+ decisions, legal memo and Limited Warranty text (`.ai/extended/thrift-plus-*.md`); the Helper hand-off report; the flat initiative archive; the runner archive removed from `comm/`; the four SQL tools moved to `scripts/sql/`.

### Fixed

- The main checkout was 15 commits behind `origin/main`; it is merged and current (row T55). The shared database is attached to the app (row T31, done 2026-10-02).

## [2.124.0] - 2026-10-02

User-facing theme: **Inventory search replaces Catalog: one box, one table with one row per product, results in well under a second, and one standard way to open a product, a check-in or an item.** Outside initiatives (owner request, 2026-10-02); design in `.ai/extended/inventory-search.md`.

### Added

- **Inventory search** (`/inventory/search`, in the menu where Catalog was):
  - One row per product: on shelf, price range, sold, average sold price, days to sell, last sold. Click a row for its items (SKU, status, price, condition, location, check-in, order, dates).
  - It searches the product and its new standard together: title, tag name, brand, model, category, subcategory, aliases, UPC, product number. Every word must match.
  - On the shelf only by default; "Include sold" searches everything we have had.
  - A typed or scanned SKU jumps to that item's product. A misspelling shows the closest products.
  - In the items list: click a price to change it, the printer icon reprints the tag, the plus icon adds more of the product.
- **Standard object views** (`frontend/src/components/objects/`): any product, check-in or item id is a link that opens the same modal. A link inside the modal swaps its content (with Back) instead of stacking a second one. They show the existing edit screens, so nothing the old page could do is lost.
- **Product page** (`/inventory/products/:id`) with tabs: Product, Items, Check-ins.
- `GET /api/inventory/search/` and `GET /api/inventory/search/items/` (staff only); `python manage.py rebuild_product_search`.

### Changed

- Old Catalog links (`/inventory/workbench?...`) land on Inventory search with the same item, check-in or product open. The old page is no longer reachable.

### Speed

- `Product.search_text` (one line per product) with a trigram index; numbers computed only for the 50 rows shown; items loaded only when a row is opened. Measured on a copy of production (201,000 products): 15 to 140 ms for typical searches, about 350 ms at worst.
- The line is kept current when a product or its profile is saved and by the bulk loaders. A failed refresh is logged and never fails a check-in.

### Tests

- `apps/inventory/tests/test_inventory_search.py` (the search line, word matching, the numbers, sold and merged products, the SKU jump, misspellings, the items list, staff-only access). Checked in a browser on a copy of production.

### Migrations

- `inventory/0105_product_search_text`: adds the column, fills it for every product in id ranges, then builds the index (34 seconds on a copy of production). The release phase runs it.

## [2.123.0] - 2026-10-02

User-facing theme: **The products made since the 09-24 copy get the same standard and duplicate merges as the rest of the catalog.** Nothing changes until the Requests are approved. Initiative: `data_platform` (with `product_intelligence`).

### Added

- **Round `2026-10-02b`** in `apps/inventory/data/backfill/`: the standard for 847 products made 09-24 to 10-02 (plus aliases for 78 survivors), 164 merges and 107 same / different answers. Loaded by the same Requests as the first round (`inventory.load_standard`, `inventory.merge_decided`), then `inventory.embed_standard` for the missing vectors.
- `export_standard_backfill --batches ... --after-merge ... --after-decision ...`: exports a later round (only the new products, merges and decisions). The procedure is in `.ai/extended/backfill-plan.md` § Later rounds.

### Changed

- The standardize run skips every product that already carries the standard (a profile with vector text), so a later run writes only the new ones.

## [2.122.0] - 2026-10-02

User-facing theme: **Buying's category numbers can read the new product categories instead of "Mixed lots".** It ships switched off; nothing changes until `category_from_profile` is turned on in Settings > System. Initiative: `data_platform` (data-quality row ITM-15).

### Added

- **Switch `category_from_profile`** (off): with it on, Need, recovery, the category stats and the seller factor count an item under its product standard category when that is a real one (a canon name, not Mixed lots); otherwise the old order stands (the product's own category, then the manifest row's). No data changes; turning it off puts the old numbers back at the next category stats run. On the dev copy, Mixed lots falls from 87.4% to 0.3% of sold items (107,050 to 325). Code: `apps/inventory/services/effective_category.py`, `apps/buying/services/taxonomy_bucket_sql.py`, `category_need.py`, `seller_factor.py`.
- **`push_vectors`** (run on the owner's PC): writes locally built product vectors into production, only where production's text is exactly the text that was embedded. Building 100,000 vectors on production would slow the register.

### Production data (2026-10-02, the owner's approvals)

- Request #5: the product standard loaded on 135,004 products (992,795 fields). Request #6: the duplicate merges. Vectors: 102,452 pushed from the owner's PC.

### Tests

- `apps/buying/tests/test_taxonomy_bucket_sql.py`: switch off keeps the product category; on, a real profile category wins in SQL and in Python alike; a Mixed or unknown profile category is ignored.

### Migrations

- `inventory/0104_seed_category_from_profile_switch`: adds the switch, off. The release phase runs it.

## [2.121.0] - 2026-10-02

User-facing theme: **The product standard and the duplicate merges made on the owner's PC can now be loaded into production, through Requests the owner approves.** Nothing changes until a Request is approved. Initiative: `data_platform` (with `product_intelligence`).

### Added

- **Three Requests** (Superuser > Requests), run in this order (`apps/inventory/services/standard_load.py`):
  - **Load the product standard** (`inventory.load_standard`): sets title, tag name, brand, model, category, subcategory, product specs, vector text and aliases on each product's profile. Undo puts every field back to what it held.
  - **Merge the duplicates the pipeline decided** (`inventory.merge_decided`): replays the merges in the order they were made and loads the same / different answers behind them. Every merge is reversible.
  - **Build product vectors** (`inventory.embed_standard`): builds the vector of each standardized, un-merged product from its vector text; a catch-up, since the vectors are pushed from the owner's PC.
- **The data:** `apps/inventory/data/backfill/standard-2026-10-02.jsonl.gz` (135,005 products), `merges-2026-10-02.jsonl.gz` (32,370), `decisions-2026-10-02.jsonl.gz` (74,181); 14 MB together. Written by `python manage.py export_standard_backfill`.
- **Guards:** a row is used only when the product still exists and its title is unchanged since the 2026-09-24 copy; the rest are counted in the preview and left alone. A value a person set is never replaced. Every load resumes from its cursor and can run twice.

### Changed

- A product merge now also moves open order rows (`PreprocessingRow.final_matched_product`, `ProcessingRow.matched_product`) to the survivor, so a check-in never lands on a merged-away product. Undo moves them back.

### Tests

- `apps/inventory/tests/test_standard_load.py` (load, human values kept, changed and missing products skipped, undo, resume, merges with open order rows, decisions, vectors).

## [2.120.0] - 2026-10-02

User-facing theme: **New products can be made clean from the start: the product standard is written during AI cleanup, lines are matched to products by meaning, and a new product gets its profile at check-in.** It ships switched off; nothing changes until `product_standard_at_intake` is turned on in Settings > System. Initiative: `data_platform` (with `product_intelligence`).

### Added

- **Product standard at intake** (`apps/inventory/services/intake_standard.py`), behind the switch `product_standard_at_intake` (off):
  - **Preprocessing:** after AI cleanup finishes its own batches, Spark writes the standard for each line (title, tag name, vector text, brand, model, canon category and subcategory, product specs). The same code that checked the catalog run checks every answer. It is saved on the staging row; cleanup's own prompt and pricing are untouched. 6 lines per call, up to 24 calls at once, no database connection held during a call.
  - **Matching:** a fourth tier after UPC, vendor number and exact title. A line is compared by vector to standardized products. Similarity 0.97 or more with the same category and subcategory and no hard spec conflict (size, count, storage ...) is matched automatically; 0.90 or more is offered to staff as "Similar". A merged-away product stands for the product it was merged into. Staff decisions are never changed.
  - **Check-in:** after a check-in commits, a product with no standard yet takes the line's standard as its profile and gets its vector. No model call at the desk. A value a person set is never replaced.
  - Every step is best effort: a model failure, a missing key or an error leaves cleanup, matching and check-in exactly as before.
- Owner rule in the matching: a wrong match is cheaper than a duplicate product; when in doubt, match.

### Tests

- `apps/inventory/tests/test_intake_standard.py` (11 tests: switch off, the standard pass, a model failure, matching, merged products, staff decisions, check-in).
- Local trial on 16 real lines (order 382): 16 valid standards, 14 found their product, 7 automatically.

### Migrations

- `inventory/0103_seed_intake_standard_switch`: adds the switch, off. The release phase runs it.

## [2.119.0] - 2026-10-02

User-facing theme: **Every product gets one clean standard (title, tag name, brand, category, specs) and duplicates can be merged, by a pipeline that runs on the owner's PC.** Nothing changes on the live site yet: this release ships the code and two small tables. Initiative: `data_platform` (with `product_intelligence`).

### Added

- **Product standard:** hard rules for what every product must look like (`apps/inventory/spec_rules.py`, spec-v6):
  - brand policies B1 to B6 (the consumer brand on the box; sub-lines go in the title; licenses go in the franchise spec; a printed seller name is kept and flagged; never a retailer exclusive);
  - spec rules G1 to G16 (which details make a different product, which stay on the item);
  - 16 worked examples (`standard_examples.py`);
  - taxonomy rulings TAX-47 to TAX-77 with three tie-breakers, and a new Electronics subcategory, Wearables.
- **Standardize** (`standardize_products`, `standardize_all`): Spark writes the title, tag name, vector text, brand, model, category, subcategory and product specs for each product; code checks every answer (canon names, lengths, allowed specs, one brand spelling, answers swapped between products) and saves it as a proposal tagged with the rules version.
- **Review and vet** (`review_standardized`, `vet_standardize`, `audition_standardize`): Spark re-checks the answers it was unsure of, and Sonnet 5.5 rewrites what that check flags; a vet has Gemini judge a random 200 and Sonnet confirm the flags and propose rules; an audition runs several writer models against several blind critics.
- **Dedupe** (`dedupe_products --find / --escalate / --vet / --merge`): likely duplicates are found by vector in the same category and subcategory; Spark decides; Sonnet makes the call on the less similar pairs; merges are reversible and keep the merged product's titles, models and UPCs as aliases. Owner rule: a wrong merge is cheaper than a leftover duplicate, so when in doubt, merge.
- **Product profile:** `vector_text` and `aliases`; vectors embed the vector text once a product is standardized.
- **Warehouse (local):** `sale_line_po` (register lines with no item assigned to purchase orders), `po_economics` and `item_cost` (truck cost spread over sold items by sale price, shrink buckets, a received date), `warehouse.db.connect()` (reads without locking the file), the floor-start rule for old items (the order's first sale + 5 days), categories from the product profile, a tour notebook and a README.

### Fixed

- Long local runs no longer hold a database connection per worker: workers are capped, and each closes its connection when its call ends (two runs took all 100 local connections on 2026-10-01).
- The warehouse builds into a new file and swaps it in, so an open notebook can't block a rebuild.

### Migrations

- `inventory/0101_profile_vector_text_aliases`, `inventory/0102_dedupe_decision`. Both only add; the release phase runs them.

## [2.118.0] - 2026-10-02

User-facing theme: **The public site has a Privacy Policy and Terms page, needed before Eco-Thrift's text sender can be registered.** Outside initiatives (house standard: texting, D17; `standards.md` T58).

### Added

- **`ecothrift.us/privacy` and `ecothrift.us/terms`** on the public site, linked from the footer (Company column and the bottom bar) and listed in the sitemap. The Privacy Policy says what is collected and how it is used, and that mobile numbers and text consent are not shared for marketing. The Terms page has the text messaging program: who sends, what kinds of texts, "Message and data rates may apply", STOP, HELP and START, and that consent is not a condition of purchase. No texts are sent yet and no consent is collected yet.
- The two sentences the phone carriers require are kept as constants (`frontend-public/src/data/legal.ts`); `apps/core/tests/test_public_legal_pages.py` fails if either is reworded, a route is removed, or a footer link is dropped.
- Test `apps/accounts/tests/test_expired_token.py`: an expired or invalid staff token answers 401 (never 403), so the dashboard renews it instead of signing the person out. Behaviour was already right; the test keeps it so.

## [2.117.0] - 2026-10-01

User-facing theme: **Run AI Cleanup can work up to 48 batches at once.** Outside initiatives (owner request).

### Added

- **Workers: 8, 16, 32 or 48** in Run AI Cleanup (it was 1, 2, 4 or 8; the default is now 8). With a slow model, more batches wait on the model at the same time, so a large order finishes sooner.
- **"Too many requests" is waited out.** When the AI provider limits the rate, the batch waits (8, 20, then 45 seconds) and asks again instead of failing. The progress line says so and suggests fewer workers.

### Changed

- A cleanup batch gives its database connection back while it waits on the model and takes a new one to save. 48 workers no longer mean 48 connections held on the shared database for a minute each.

## [2.116.0] - 2026-10-01

User-facing theme: **Run AI Cleanup runs on the server in the background, with an Effort choice, so slow, cheap models (Spark Contributor at low effort) work.** Outside initiatives (owner request).

### Added

- **AI cleanup as a background job.** Run AI Cleanup starts a job on the server and returns at once; the page shows its progress. No web request waits for a model any more, so a model that takes 30 to 70 seconds a batch no longer hits the 30-second limit. The page can be closed and reopened while the job runs. `GET / POST /api/inventory/orders/<id>/ai-cleanup-job/` (`services/ai_cleanup_job.py`).
- **Effort dropdown** in Run AI Cleanup (Off, Low, Medium, High, Max). It starts at the effort saved for the Inventory cleanup action in Settings > AI and is sent to the model on every batch.
- **Stop and Resume.** Stop ends the job after the batches already with the model finish and save. Resume cleans only the rows that are left.
- **Self-healing.** Every saved row is kept, so nothing is lost if the server restarts. A job whose server process was recycled or redeployed is picked up again the next time the page asks for its progress.
- A batch that fails is tried once more in the same run; rows that still fail are left for Resume and the last error is shown.

### Changed

- The cleanup job allows a model 150 seconds per batch (the page's old limit was 45 seconds, behind Heroku's 30).
- Undo cleanup while a job runs stops the job; it saves nothing after the undo.

### Fixed

- `test_ai_cleanup_batch.py`: its row helper passed two fields that no longer exist, so 19 tests had been failing on `main`. They pass again.

## [2.115.2] - 2026-10-01

User-facing theme: **Run AI Cleanup offers every active model from Settings > AI.** Outside initiatives (owner request).

### Fixed

- **Run AI Cleanup: model list.** The Model dropdown was a fixed list of two (Gemini 3.1 Flash Lite, Claude Haiku 4.5). It now lists every **active text model in Settings > AI**, so a model added or archived there appears or disappears here with no code change. The default is the model set for the Inventory cleanup action in Settings > AI, and it is always offered. A batch is refused only for a model that is not on that list.

## [2.115.1] - 2026-10-01

User-facing theme: **Order pages (receiving and the other order actions) stop overloading the shared database.** Outside initiatives (production alert from Heroku, found by the master AI).

### Fixed

- **Purchase-order stats query.** The counts behind an order's page (items by status, manifest rows, batch groups) were taken through three joins in one query, which builds items x manifest rows x batch groups rows and sorts them on disk: on a large order that ran for minutes, timed out the receiving page (H12) and used up the shared database's temporary disk space. Each count is now its own small subquery. Same fields, same numbers. On the largest local order (14,986 items, 1,633 manifest rows) the query runs in 27 ms with no temporary files.
- New test `test_purchase_order_stats_query.py`: the numbers are right, and the query may not join any of the three child tables.

## [2.115.0] - 2026-10-01

User-facing theme: **Count sessions work well on a phone, show how the sections stand, and tell each section what it held last time.** Initiative: `inventory_count`.

### Added

- **Sections: Done / In progress / Not started.** Three counters with a bar on the count's start screen, on each day in Count sessions and on the day's page. Each section also carries its own state.
- **What a section held last time.** When a section was completed on an earlier day, its count from that day is shown as the number to expect: on the section buttons ("5 counted · 6 last time"), in the scan screen's top bar, and in Count sessions (with the date).
- **Super User: delete a session, or a whole day.** For good, with its scans and problems, after a confirmation. Mark bad stays the way to keep the record but leave it out. `DELETE /api/stocktake/runs/<id>/`, `DELETE /api/stocktake/counts/<id>/`.

### Changed

- **Count sessions on a phone:** days, sections, sessions and problems are cards instead of wide tables; a session's scans open full screen; the buttons fit a thumb. Wide screens keep the tables.
- Days are listed newest day first. A past day that was never closed reads "Ended", not "Open".

## [2.114.0] - 2026-10-01

User-facing theme: **The inventory count becomes a real tool: sections, runs that add up to one count a day, problems answered in a tap, and a PR Fix-it screen for the items that come back.** Initiative: `inventory_count`.

### Added

- **Sections.** The Super User adds the parts of the floor (on the count's start screen or under Count sessions). A person picks the section they are about to scan.
- **Runs and the day's count.** Each start-to-stop in a section is a run, with who, when, how many scans and a note. Every run in one day adds up to one count; the first run of the day freezes what the system says is on the shelf.
- **Stop asks how it went:** the section is complete, not finished, or a bad run. A bad run is kept on record but left out of the totals and out of the "already scanned" check.
- **Problems, answered in seconds.** A scan that is not a clean find opens a problem with two big buttons: not one of our tags, tag not recognized, system says sold, not on the shelf in the system, already scanned (it says where, who and when). On any scan, **Problem?** reports a wrong title, bad tag, price too high or low, or wrong section. **No tag** reports an item with no tag. Unanswered problems never block scanning; a section can't be marked complete until they are answered.
- **Carts.** Problem items go into the person's PR cart ("Pat PR Cart 1"); wrong-section items go into their relocate cart with the section they belong in. "My cart is full" starts the next cart.
- **Undo.** Remove any scan (and put it back). Nothing is deleted.
- **Type to search.** Tap the scan box to type a code, or words: matching items are listed and one tap counts the item.
- **Count sessions** (`/inventory/count/days`, managers and up): every day, its sections and runs, scans per minute, notes, problems; mark a run bad or complete after the fact, review and remove single scans, close or reopen the day.
- **PR Fix-it** (`/inventory/pr-fixit`, Retail Floor menu): the items in the carts, each with its quickest fix. Sold tag: Print as new. Bad tag: Reprint. Wrong title or price: edit, then Save and print (a price in the scanner's note is filled in). No tag: find the item and print, or add it and print. Relocate: Moved. Fixed rows keep Print again and Undo.
- New tables (`stocktake` migration `0002`): sections, runs, carts, problems; scans gain their run and a removed mark.

### Changed

- The scan screen is slimmer: a thin top bar (section, scans, time, rate), a one-line scan box, the last scan with Problem? and Undo. The large "Scanner ready" box and the Type button are gone.
- The shrink report leaves out removed scans and bad runs.

### Removed

- **Start over** and the on-phone Earlier runs list. Runs are kept on the server now; a false start is stopped as a bad run. Counts from the first version are closed and listed as trial counts.

## [2.113.0] - 2026-10-01

User-facing theme: **Time an inventory count and start over in one tap, to compare scanning strategies.** Initiative: `inventory_count`.

### Added

- **Inventory count: a timer.** The header shows the time since the count started, the number of scans and scans per minute. It uses the server's clock, so a phone with the wrong time still counts right.
- **Inventory count: Start over** (managers and up). Throws the open count and its scans away and starts a new one, with the timer back at zero. `POST /api/stocktake/counts/<id>/restart/`; a closed count can't be started over.
- **Earlier runs.** The last 8 runs on that phone (scans, time, scans per minute, finished or started over) are listed under the count and on the start screen.

## [2.112.0] - 2026-10-01

User-facing theme: **A phone-first shelf inventory count for the weekly Monday count, and a floor-stock calculator for Thrift+ launch.** Outside initiatives: `inventory_count`, `thrift_plus_rewards`, `tech_target`.

### Added

- **Inventory count** (`/inventory/count`, new app `apps/stocktake`, migration `stocktake/0001`): a phone-first shelf count for a Bluetooth or USB scanner. Scans are queued on the phone and looked up in the background, with a beep for found, two beeps for a warning and a buzz plus "back up: N scans ago" for a code with no item. The count freezes what the system says is on the shelf when it starts. Managers get a shrink report (`/inventory/count/<id>/report`) with a CSV of what was not found. Initiative: `inventory_count`.
- **Thrift+ → Floor stock** (Dash, superuser): a what-if calculator for the stock already on the floor when Thrift+ starts. Sliders for how old old stock counts on launch day (or each item's real age), the floor share, the days after launch to look at, and (under More choices) the launch day, the no-reward days and the days to reach the floor. It shows items in the store, current retail, current prices, new member prices, rewards and items at the floor, by age, price and category, plus the usual choices side by side at launch, +14, +30 and +60 days. It replays the reward engine's own rules over today's on-shelf items (no pacing, so it is the most members could be offered) and changes no price or setting. When a cap on age is chosen it names the `thrift_plus_rewards_start` value that gives the same result. API: `GET /api/thriftplus/rewards/floor-plan/` and `.../floor-plan/compare/` (Manager and up). `apps/thriftplus/services/floor_plan.py`, tests in `apps/thriftplus/tests/test_floor_plan.py` (including a night-by-night match with the engine).

### Changed

- **Settings:** new optional `AWS_LOCATION` (S3 key prefix, house standard D10). Unset keeps today's behaviour (bucket root), so production is unchanged; local dev sets `ecothrift/dev`.
- **Repo standards (`tech_target`):** `.ai/` in the house shape (canonical protocols `startup`, `check_comm`, `ship-git`, `ship-heroku`, `env-sync`); `scripts/` regrouped into `dev/`, `env/` (house env-sync), `db/`, `deploy/` (`ship_git.bat`, `ship_heroku.bat`); retired numbered deploy scripts; runner test worktrees live in `C:\Coding\_worktrees` and are removed after each run.

## [2.111.0] - 2026-09-29

User-facing theme: **Truckload shipping you can trust when the city is unknown, clean date ranges, and the Analytical layer and model factory on the owner's PC.**

### Added

- **Settings → Assumptions: "Shipping estimate: typical distance (mi)".** When a lot has no B-Stock quote and its city is unknown, the shipping formula uses this distance instead of $ per pallet. It ships at 0 (off). The median of recent listings is 1,176 mi. At $100 a pallet a 21-pallet truckload was estimated at $2,100; B-Stock quoted $3,568 for one from Maryland. The auction page says "at a typical 1,176 mi (city unknown)".
- **The Analytical layer (data_platform Phase 4), local only:** `python -m warehouse.build` builds a DuckDB warehouse from the local copy of production in about 5 seconds:
  - items, POs, sale lines, misfit sales, item events, tag intervals;
  - the floor on every day since April, with the tag value on that day;
  - sell curves by category, supply by week, the floor now with each item's sell odds, and the item outcome table for modelling.

  A failed check makes it exit 1. `scripts/warehouse/nightly.ps1` pulls, then builds.
- **The model factory (Phase 5), first version, local only:** `python -m factory.run sold_30` runs the owner's method (types, null splits, uniform CDF, lasso, logistic baseline) with time folds and a final holdout, against a gradient-boosting challenger. The baseline wins (AUC 0.70). Its strongest signal: copies of the same product already on the floor slow each sale.
- `lean_test.py warehouse`: the warehouse build and its checks in one line.
- Data-quality register: SAL-14, SAL-15, ITM-14, PRD-04 and PRD-05, and the warehouse fill-ins in the imputation catalog.

### Fixed

- **Date ranges read "Oct 1 to Oct 3"** instead of using an en dash: the store-hours closure notice, the holiday-hours list in Settings, and the date-overlap message. The reply-signature cleanup still recognizes dashes.
- **Retail QA tests that depended on the real date:**
  - The Command Center tests broke on closed days (Sundays and Mondays) or after the week they were written for. They're now pinned to fixed days.
  - Three grading tests expected an A where a perfect day is now an A+, and a week average from before days with no runs counted.
  - Two flag helpers named `test_*` were collected as tests.
  - The known-failures list (`baseline.md`) now matches a folder-level run. 39 entries that pass were removed, and 14 older order-dependent failures were added (a leak after `test_miss_reason.py`, flagged for its own fix).

## [2.110.1] - 2026-09-28

User-facing theme: **The gold Retail card reads cleanly.**

### Fixed

- **Dashboard Retail card when its goal is hit:** the gold background and the gold day cells are solid, so the dark page no longer shows through and muddies the labels and grid. The "GOAL HIT" pill moved to the card's title row, so it no longer covers the ACTUAL label. Only Retail turns gold; the other department cards have no goal-hit state.

## [2.110.0] - 2026-09-28

User-facing theme: **Thrift+ at the register, signup, scanner and member money (all dark until launch), nightly data QA checks, and spot walks that no longer cap the Retail QA grade.**

### Added

- **Thrift+ at the register (thrift_plus_rewards Phase 3, dark).** Every Thrift+ step runs only when Thrift+ is live for that register: the switch is on, or the register's code is in `thrift_plus_test_registers` (empty at launch). With it off, the POS, the receipt and returns are unchanged.
  - Scan a card (`TP` + 12 digits) to attach a member to the sale; the photo shows on screen. Member price is the tag minus the reward, and 18+ products are blocked for members under 18.
  - The monthly cover ledger ($10, resets on the 1st), banked rewards (at 1.05x past the cover) and the store-credit ledger. Banked value never exceeds what was spent.
  - Member and guest receipt lines (`receipt_data.thrift_plus`); the print server prints them after its 1.9.0 rebuild, and an older print server ignores them. Re-ring the last sale as a member.
  - Member returns: 3-day window from the sale date, primary-function failures, final-sale categories (apparel and soft goods), a serial photo prompt for $100+, the reward reversed, and store credit at 95% of the pre-tax price.
  - Settings: `thrift_plus_cover_amount`, `thrift_plus_bank_bonus`, `thrift_plus_return_credit_share`, `thrift_plus_test_registers`, `thrift_plus_nonreturnable_categories`.
- **Thrift+ signup, scanner, portal and Dash (Phase 4, dark).** Signup at the register (ID check, photo, a blank card, applied to the open sale or a re-ring); the scanner app and member portal API (email or card sign-in; each item card shows the banked reward); Dash member money (cover, banked, credit, every ledger row, a manager adjustment with a reason), a Register tab (18+ products, returned items) and an Overview tab.
- **Data QA checks (data_platform Phase 3).** `/admin/qa` (also linked from Requests) runs 15 checks across items, sales, shrink, purchase orders, auctions, products and Thrift+ (register IDs ITM-05/07/08/10, SAL-04, SHR-03, PO-01/11, AUC-07/08, PRD-01, TP-01 to TP-04), keeps each run with its counts, and shows what got worse. `python manage.py run_qa` runs them from the scheduler. A fix that writes data goes through the Requests center (`qa.sold_from_cart`).
- **Morning brief:** the last QA run (what got worse, high-severity checks with rows, failed checks) is in the AI's input.
- `scripts/dev/lean_test.py`: named test suites that print only a summary and new failures.

### Changed

- **Retail QA: spot walks never cap the week grade.** Before, zero walks capped the week at C and fewer than the goal capped it at B. Now the letter comes straight from the score, including past weeks frozen under the old cap. A week with no spot walks shows the owner (superuser only) a warning on the Command Center. The setting is now "Spot walks goal per week".

### Migrations

- `pos/0033_thrift_plus_fields`, `thriftplus/0005` to `0008` (register, seeded settings, returns, member app), `qa/0001` and `qa/0002` (seeded triage action). The release phase runs them.

## [2.109.5] - 2026-09-28

User-facing theme: **Update is simple: new models, and their prices when they can be found.**

### Changed

- **Update** looks for new models. Only for the ones it just added, it quietly gets prices: the server downloads each provider's official pricing page (Anthropic, Google, OpenAI, xAI, Meta) and Claude reads the exact price off it, with no web search. Blank if a page doesn't list the model. There is no report table, and prices already in the table are never re-checked.

## [2.109.4] - 2026-09-28

User-facing theme: **A cleaner Settings → AI models table.**

### Changed

- **Prices** read as plain text with a dotted underline (and a pencil on hover). Clicking turns one into a small input; Enter saves, Escape cancels. Image models show "per image".
- **Each text model has a test icon** that opens the test chat with that model picked.
- **One Update button** replaces Add model and Check for new models. It looks for new models at each provider, then checks every active model's price.
- **"Show archived"** moved to the bottom right of the card.

## [2.109.3] - 2026-09-28

User-facing theme: **Settings → AI can look up each model's exact price.**

### Added

- **"Estimate API costs"** at the top of the models table.
  - **What it checks:** Claude, with web search, reads each provider's official pricing page for every active model's exact id and reports the input and output price per 1M tokens, with the source link.
  - **What it changes:** blank prices are filled in. A price you already set that differs is shown next to what was found, with Apply. Archived models are skipped.
  - **How it runs:** as its own process (`python manage.py check_ai_prices`); the page polls.

## [2.109.2] - 2026-09-28

User-facing theme: **Settings → AI shows what each model costs, and you can test any model with one message.**

### Added

- **Prices on each model.** The models table gets "Input $/1M" and "Output $/1M" (US dollars per million tokens), edited in place; blank means unknown.
  - Claude Opus 5.5 is filled in ($4 / $20).
  - AI cost estimates everywhere now use these prices, not the old table in settings.
  - Migration `core.0011`.
- **Test a model:** a small chat window. Pick a model, type a message and send. It shows the answer, how long it took, and the cost split into input and output.

### Fixed

- The root `package.json` was empty in the first v2.109.1 commit; it was restored before any deploy.

## [2.109.1] - 2026-09-28

User-facing theme: **The morning brief keeps writing when you leave the page, and it focuses on what matters now.**

### Fixed

- **Rewrite no longer freezes.** The brief was written inside the web worker, and the server recycles its workers every few hundred requests, which cut the writing off. It now runs as its own process. A brief whose writer stops is marked "The writer stopped. Press Rewrite." instead of sitting on "writing".

### Changed

- **The brief focuses on what matters now;** yesterday is one more day of context.
  - A day the store was closed doesn't get "$0 sales, 0 hours, routines missed".
  - The Monday brief reviews last week: sales against the week before, hours, and the routines missed most.
  - Times are in Central.
- **Links:** items can link to the page they're about (the auction, Requests, POs, routines).
- **"Exactly what the AI was given"** shows the instructions and the snapshot message, word for word.

## [2.109.0] - 2026-09-28

User-facing theme: **Routine data work waits in Superuser → Requests and is approved in production, and Thrift+ members, cards and rewards exist, behind the launch switch.**

Initiatives `data_platform` (Phases 1 and 2) and `thrift_plus_rewards` (Phases 1 and 2).

### Added

- **Superuser → Requests** (Admin, superusers only): routine data work staged in production waits here for the owner.
  - Each request shows what it will change: counts, the changes in plain words, and sample rows.
  - **Approve** applies it in the background with a progress bar and a log. **Reject** closes it. **Undo** reverses an applied one.
  - An apply cut short by a deploy or restart **resumes** from where it stopped: automatically when the page is opened, or with the Resume button.
  - `J` / `K` move through the list.
- `python manage.py stage_request <kind> --title ... --params '{...}'` stages a request, building its preview from the database it runs on. `--list` shows the kinds. Nothing is applied.
- The first kinds (`apps/inventory/approval_kinds.py`):
  - **load backfill proposals.** Staging only; profiles are untouched. The two 2026-09-23 backfills ship compressed in `apps/inventory/data/backfill/`.
  - **apply proposals to product profiles.** A value a person set always wins.
  - **add brand aliases.**
  - **merge duplicate products.** The plan is frozen when staged, so approval applies exactly what was previewed.

  Each can be undone.
- Migration `core.0008_approval_request`.
- **Morning brief** (`/brief`, superuser only; initiative `data_platform` Phase 2). Each morning an AI supervisor writes the owner a short brief from yesterday's numbers: a headline, what needs him today, the key numbers against the same weekday and the week so far, and what to watch.
  - **Built from a daily Context snapshot:**
    - sales;
    - hours, open punches and anyone near 40;
    - routines;
    - inventory flow and aging;
    - buying (Today's plan, bid now, results to record, report cards);
    - Requests waiting;
    - Thrift+.
  - **Checkable:** the brief uses only those numbers, and "The numbers behind it" shows the snapshot.
  - **Writing it:** opening the page writes the day's brief if there isn't one yet, or run `python manage.py build_daily_brief` from the Scheduler. The model is picked in Settings → AI ("AI supervisor: owner's daily brief").
  - Delivered in Dash only: no email or texts.
  - Migrations `core.0009` and `0010`.
- **Thrift+ members and cards** (initiative `thrift_plus_rewards`, Phase 1). Nothing here reaches the register or customers until the switch goes on at launch; the new app is `apps/thriftplus`.
  - **Members:** an account has a primary and at most one second adult. Adding the second needs both present and the primary's OK. The primary can remove the second, and the second can remove only themselves.
  - **Stored per person:** name, phone, photo, and a verified-18+ flag that is set only after an ID check. No ID data is kept.
  - **Revoking** a membership kills every card on it. Every change is logged.
  - **Cards:** blank cards are made in batches, each with a random 12-digit code whose last digit is a check digit, never the account id. The QR holds `TP` + the code.
  - **Card backs:** a PDF with the QR and the printed number, printed through the print server's `/print/pdf-copies` (10 cards a job; no print-server change needed).
  - **Thrift+ page** (`/thrift-plus`, superuser-only until launch):
    - Members: find by scanning a card, or by phone or name; sign up; verify ID; photos; issue or kill cards; second adult; revoke; history.
    - Card batches: make codes, print backs, download the PDF.
  - **API** under `/api/thriftplus/`. Migrations `thriftplus.0001` and `0002`; `0002` seeds the `thrift_plus_enabled` switch, off.
- **Thrift+ reward engine, running dark** (`thrift_plus_rewards` Phase 2). Every floor item carries a reward: what a member takes off the tag. Guests always pay the tag. Nothing reads it until launch.
  - **The rules:**
    - days 1 to 7, nothing;
    - from day 8 it grows by the tag ÷ 90 a day;
    - it stops where a member would pay 10% of the tag (the floor share is a setting; cost plays no part), so a reward never passes the tag and banked rewards never beat what was spent;
    - it never goes down;
    - it recomputes overnight only;
    - consignment is excluded;
    - day 90 puts the item on the exit list.
  - **Pacing:** units of one product, and products the model judges the same family, pace by sell-through. On pace the reward holds; behind pace it grows; a family's last unit climbs on its own.
  - **Logged:** every change of status comes with its reason and the pace numbers.
  - **Thrift+ → Rewards tab:** what members would pay tomorrow (totals, price bands, the biggest rewards, the exit list) and any item's reward and log by SKU.
  - **Commands for the Scheduler:**
    - `python manage.py recompute_rewards` (nightly; `--dry-run` prints tomorrow);
    - `python manage.py assign_reward_families` (vector neighbours, then one "same family?" model call per product, asked once; the model is picked in Settings → AI).
  - **Settings:** `thrift_plus_floor_share` (0.10) and `thrift_plus_rewards_start` (blank; the owner decides in October how stock already on the floor starts).
  - **Request kind** `thriftplus.reset_rewards` clears every reward state while the switch is off.
  - Migrations `thriftplus.0003` and `0004`.

### Security

- **Staff pages are staff only.** A few staff endpoints checked only that someone was signed in, and online-store customers sign in with the same kind of token. They now need an employee, manager, admin or superuser:
  - the register's sale-mode switch (it could turn on Labor Day pricing);
  - the sales dashboards, alerts and goals;
  - the AI chat proxy;
  - the print-server version check.
- **Throttles** (sign-in, password reset, holds) now read the real client address behind Heroku's router (`NUM_PROXIES = 1`), not a header the client can fake.

### Changed

- `load_profile_proposals` reads `.jsonl.gz` and streams the file a chunk at a time, through the shared `services/proposal_load.py`.
- **Likely close from similar lots is scaled to this lot's size** (R-068). Each similar lot's close as a share of its retail is applied to this lot's retail. The band is about 1.32× the median instead of 1.89×, and the auction page says when the range is scaled.

## [2.108.1] - 2026-09-25

User-facing theme: **The scanner lives only at /scan, and the reward amount has a cleaner look.**

Initiative `thrift_plus_rewards` (the `thrift_scanner` thread; front end only).

### Changed

- The reward amount ("+$15.00") is Nunito Black with a green gradient and a soft shadow, with no outlines (owner).
- Banked amounts round down to the cent, matching the register (`apps/thriftplus/services/trip.py`).

### Removed

- The old scanner addresses `/pricescanner` and `/thrift-plus/scanner` (owner). Only `/scan` remains.

## [2.108.0] - 2026-09-25

User-facing theme: **The Thrift+ scanner explains itself: tap a tile to learn what it means, a three-step walkthrough on first use, camera help for iPhone and Android, and banking shown as the better deal (5% more).**

Initiative `thrift_plus_rewards` (the `thrift_scanner` thread; front end only).

### Added

- Banked rewards are worth 5% more (owner, 09-25): the item card shows "or +$X if you bank it", the first-add prompt shows both amounts (e.g. $11.97 for later vs $11.40 off today), and the cart compares them side by side. Contract: `BANK_EXTRA_PCT`, `reward_banked`, `bank_value`, `bank_extra`, `bank_extra_pct`; `to_bank` now includes the 5%.
- Tap-to-explain popups that zoom out of what was tapped, each with a small animation: banked rewards (coins drop into the stack, +5% pops), this month's cover (the bar fills), and cart rewards (coins hop into the cart).
- First-run walkthrough: Scan, Bank, Cart, Done (once per phone; "How Thrift+ works" in the cart reopens it).
- "Camera not working?" help with iPhone and Android permission steps (it opens on the right tab for the phone) and a Try the camera again button.

### Changed

- The cart is rebuilt for readability: a big estimated total, the rewards and the bank-or-rebate choice as two cards, item rows with quantity and remove, and the scan history under it. No receipt-style monospace.
- Cleaner scanner: no "Point your camera" line (the swipe hint shows only while a card is up), no text over the camera, one "Type tag #" button with the sample tags inside it, a solid (not striped) pending part on the cover bar, and short camera error messages.

## [2.107.0] - 2026-09-25

User-facing theme: **The Thrift+ scanner now matches the owner's design, lives at /scan, asks bank-or-rebate on the first add, and signs in with email and password or a Thrift+ card.**

Initiative `thrift_plus_rewards` (the `thrift_scanner` thread; front end only).

### Added

- Bank or rebate: the first add of a trip asks "Would you like to bank your rewards?" (Yes, bank my rewards / No, instant rebate please). The receipt shows rewards to bank or rewards off the price and lets the member change it; clearing the cart asks again. The real API alerts the register (`setRewardChoice`, `cart.reward_choice`, `totals.to_bank`).
- Sign-in by email or username and password, "Forgot password?" by email, or scanning the Thrift+ card with the phone's last 4 digits as the check. No text messages.
- Art generated for the design (field header, Thrift+ wordmark, coin stack, coin, cart, glossy green button, brush stroke) in `frontend/src/assets/thriftplus/` as WebP.

### Changed

- `/scan` is the scanner's address; `/pricescanner` and `/thrift-plus/scanner` redirect to it. The dev launcher's phone URL and QR code follow.
- The scanner is laid out in the design's own units, so it keeps the design's proportions on any phone and gives up card height (not text) on short screens. Bubbly 3D reward amount with the brush stroke, sparkles and coins; the back card is the design's plain white card while the camera waits underneath.
- No truncation anywhere: labels are sized to fit, titles wrap to two lines, and item titles are cut at a whole word with no ellipsis.

## [2.106.0] - 2026-09-25

User-facing theme: **A Thrift+ price scanner mock to try on a phone: scan a real tag, see the item and what a member would earn, swipe it into a cart.**

Initiative `thrift_plus_rewards` (the `thrift_scanner` thread; front end only).

### Added

- `/pricescanner` (also `/scan`; `/thrift-plus/scanner` redirects): the customer price scanner, public, built from the owner's concept image. A mock sign-in (phone, then any 4 digits) or guest mode, banked-rewards and monthly-cover tiles, and a card stack whose bottom card is the live camera, so after a swipe the scanner is already running. Swipe right or tap Add to put an item in the cart; swipe left or tap Pass. The camera rests after 5 quiet minutes.
- Fast code reading: the phone's own `BarcodeDetector` where it exists (Android Chrome), else ZXing compiled to WebAssembly (`barcode-detector` + `zxing-wasm`, served from our build, never a CDN) on the middle of each new video frame. QR and Code 128.
- Real item pull through the existing public `GET /api/inventory/items/lookup/<sku>/`; the reward is a mock, a random 0% to 80% of the price fixed per tag. Sample tags work without a database.
- "Price feel off? Tell us.": a one-tap survey (too high with "I'd buy it at" 15/25/35% under, retail wrong, wrong info, too low, something else), a thank-you, and back to the card.
- The cart as a checkout receipt (quantities, remove, clear, rewards off the price after this month's cover) with the scan history under it (day headers, search, add from history).
- `frontend/src/api/thriftPlusMock.ts`: every call and type the scanner uses, in one module the real Thrift+ API replaces one-to-one.

### Changed

- Dev start scripts: a phone URL that stays the same and a QR code to open it (see `scripts/dev/`).

## [2.105.1] - 2026-09-25

User-facing theme: **Clean slate before Thrift+: the plan, the calendar and the runner archive are up to date.**

Outside initiatives (planning).

### Documentation

- New `.ai/calendar.md`: the day-by-day plan to the Thrift+ launch (Tue 2026-10-20; last project day Thu 10-15), with a ship milestone on each of the owner's work days (Mon–Thu).
- `buying_intelligence_v2` records the v2.105.0 deploy and the seller factors saved in production. The runner archive lists R-056 to R-058 as superseded.

## [2.105.0] - 2026-09-25

User-facing theme: **Price targets learn from what each seller's trucks really made.**

Initiative `bstock_daily_buying`.

### Added

- **Seller revenue factors.** R-062 compared the valuation with what 201 finished B-Stock trucks really sold for. Actual revenue was a median 0.70 of the prediction: about a third of items never sell, and the category rates assume they all do. Each seller differs: Wayfair 0.27, Amazon 0.60, Target 0.71, Walmart and Costco 0.77.
  - `python manage.py fit_seller_factors` measures each seller from our own POs that are 120+ days old and half or more sold, and reports.
  - `--save` stores the factors. Every truck's revenue estimate, and so its price target, is then scaled by its seller's factor, clamped between 0.2 and 1.3.
  - Nothing changes until it is saved. The auction page says when a factor is in the recovery.

### Changed

- `fit_close_model` fits a late bump only from 50 or more auctions, up from 15. R-063's 19 auctions said 1.30, where R-061's 163 said 1.00.

## [2.104.0] - 2026-09-24

User-facing theme: **The auction page says whether to bid and how much, Today's best ranks the lots worth it, and a win becomes a PO in one click.**

Initiative `bstock_daily_buying`, Phases 4 to 6, plus a design pass on the auction pages (from an advisor's mockups).

### Added

- **The auction page leads with the decision.**
  - **The top of the page:**
    - a countdown;
    - the current bid;
    - **your max bid**: set it yourself, or pick Comfortable, Model or Stretch;
    - a one-line verdict ("Bid up to $2,050. Fills the kitchen & dining gap, 2 hazards to check, cash back in about 38 days. Similar lots closed near your max, so expect a fight.") with the score.
  - **Four cards:**
    - **Need**: weeks of supply now, after this lot and the target;
    - **Hazards**: the named ones, and the checks that came back clean;
    - **Profit**: at the current bid, with a likely range, what's left at your max, and the break-even bid;
    - **Time to sell.**
  - **The side rail:**
    - the landed cost (bid, fee, freight, labor and disposal) and what comes back;
    - similar lots from the same seller that closed in the last 30 days, with a likely-close range;
    - the seller's scorecard from our own won trucks;
    - notes that save as you type.
  - **What if I win at $X?** gives the landed cost, profit and return at any bid, for the last minutes when the bidding runs past the plan. "Use the model's" puts your max back to the model's.
  - The old valuation cards and overrides sit below, under "Valuation details and overrides".
- **Manifest analysis (Phase 4).** Each manifest line is matched to a product we know, by UPC, then the same title, then a similar title (with a brand check). A matched line is valued from that product's own sales when it has at least 3; the rest use the category rate. Truck value v2 shows next to the category-only value.
  - Lines are flagged for hazards:
    - box 1 of N;
    - missing pieces;
    - likely breakage;
    - high value;
    - $0 retail;
    - quantities too big to process;
    - bulk items;
    - slow sellers;
    - already stocked.
  - The manifest has tabs (**All / Flagged / Matched / No match**) with counts, and Value, Match, Sells in, Need and Hazards columns.
  - A badge says how much of the value rides on the top 10 lines.
  - A manifest whose retail is more than 3× the listing's is treated as broken: its values are scaled back to the listing, and the card says so. One dev truck had $9.99 toys stored as $999.
  - `python manage.py analyze_manifests` backfills existing manifests.
- **Price targets (Phase 5).** Every auction gets a price target (the bid that still makes the profit factor, 2× by default, after fees, freight, labor and disposal) and a likely close: listed retail × what that seller's lots close at (Target 6.8%, Walmart 7.5%, Home Depot 2.1% and so on, from 16,863 ended auctions), and near the end the current price. `python manage.py fit_close_model` re-fits the ratios by seller and condition from our own data, and `--save` stores them.
- **Today's best** (Buying → Today's best, replaces the wish list). It lists the live lots at or under your max (or the target).
  - At the top:
    - a strip with won not paid, on order and in the building;
    - Need tiles you can click to filter;
    - ranking by Focus, Profit, Need, Speed or Ending.
  - Each lot shows its score, need, profit range, days to sell, hazards, room to your max, and why or why not, with Watch, Open and Pass.
  - "Show ones over max" adds the ones that got away.
- **Won to PO (Phase 6).** On a closed auction, **We won it** records the hammer price and creates the PO:
  - status ordered, the seller as vendor (Target, Walmart and so on), order number `BST-<lot>`;
  - the manifest attached in the column order the vendor's template expects;
  - "we won it" is recorded on the auction.

  **We lost it** records the close. Once a truck's items sell, its **report card** compares predicted with actual. Once 5 or more trucks are judged, the nightly stats adjust revenue estimates (clamped between 0.7× and 1.3×).
- **Buying nags, in the same drawer as routines** (superusers, who bid):
  - **"Bid now: ends in 12 min"** for a watched lot that ends within the hour and is still under your max. It turns red in the last 15 minutes.
  - **"Did we win it?"** for a watched lot that ended in the last week with no result recorded.

  Both count in the nag icon and on Today, and tapping one opens the auction.
- **Report cards** (Buying → Report cards): every truck won with "We won it", what we predicted, what it has sold for so far, and its sell-through and days. A truck counts toward the valuation check once it is 90 days old and half sold. The page also shows the multiplier in use and the wins and losses of the last 90 days.
- **Today's plan** on Today's best: the goal is 1 or 2 lots a day, so it names the 2 best lots that end within a day and are under their max, with each one's max, likely close and time left. It also counts what is won today, and says so once the goal is met. The morning Pull ends with an "Open Today's best" button.
- **Your shortlist** on Today's best: every watched lot still live, soonest first, with its current bid against your max (red once over it).
- **New in Admin → Assumptions:**
  - **Price target: profit factor** (2.0);
  - **Labor per item ($)** and **Disposal per pallet ($)**. Both start at $0, so nothing changes until they are set; then they count in the landed cost and in every max bid. A lot that lists pallets but no unit count gets our typical units per pallet (the median over the last 180 days), labelled "estimated from pallets".

  The likely-close model (`buying_close_model`) is set by `fit_close_model --save`.

### Changed

- The max-bid tiles count labor and disposal like the server does.
- **Manifest matching is stricter** (R-052):
  - a similar-title match needs a score of 0.7 or more;
  - when both titles name a size (32qt, 14-cup, 13"), a size must agree;
  - Target's "sets may be missing pieces" disclaimer no longer flags a line as missing pieces.
  - Hazards are tighter after checking them by hand (R-060):
    - "Box 1 of N" needs the word "of";
    - "missing pieces" needs a plain statement in the title;
    - "fragile" no longer fires on a Funko "POP! TV", a steel mug or a mounting plate.
- **The morning Pull** takes lots still under their max before lots already over it. Watched lots still come first.
- **The Auctions list has a Max column**: your max (bold), else the price target. It is green while the price is under it and red once over.
- Revenue estimates use the manifest analysis where a lot has one.

### Fixed

- **Lots in the four new categories (Appliances, Automotive, Arts & crafts, Lawn & garden) were valued at $0** since v2.100.0, because those categories have no sales of their own yet. So a Costco appliance truck never ranked. They now use the store-wide recovery rate (about 35% of retail), and the auction page says it is filled in.

## [2.103.0] - 2026-09-24

User-facing theme: **No overtime is approved, so the 40-hour week nags like a routine.**

### Added

- **Weekly hours nag** while clocked in: **amber** with an hour or less left this week ("30 min left this week · Clock out by 4:15 PM"), **red** at 40 hours ("Clock out now. No overtime is approved."). It shows on the Today clock card and in the nag drawer, and counts in the nag icon and the Today header chip (one shared count: routines, messages, hours).
- **Clocking in at the weekly limit asks first** (Today): "No overtime is approved. Talk to a manager before you clock in." with Cancel or Clock in anyway. It never blocks, because the hours can be wrong after a forgotten clock-out. The kiosk warning says the same.

- **Forgotten clock-out, fixed on Today.** A shift open 14 hours or more shows "You never clocked out" instead of a timer: pick when you left (the roster time out or store close is filled in), and the shift closes at that time with a time change request for a manager to confirm. Clock out is refused for such a shift, because closing it at "now" turned a 7-hour day into a 24-hour shift (Carrie, 09-23). The hours nag stays quiet until it is fixed. Same rules as the kiosk. New `POST /api/hr/time-entries/{id}/fix_forgotten/`; `current` returns `stale`.

### Changed

- **Hours & pay starts folded on a phone** (open on a desk). Old `/pay` links still open it.
- The limit messages no longer say to request a time change first; they say to clock out now, and point to a time change only if the hours look wrong.

## [2.102.0] - 2026-09-24

User-facing theme: **Today is the one place for your shift: routines, hours and pay, with one number and the same colours everywhere.**

Outside initiatives (routines UX, from staff feedback 2026-09-23/24).

### Changed

- **Names:** the floor tabs are **Dashboard** and **Today** everywhere (the phone tab used to say Home). The Pay and Routines tabs are gone.
- **Today holds everything for your shift:** the clock, today's routines, and **Hours & pay**. Hours & pay is one line (this week's hours and hours left) with a tag when something needs a look: near or at the weekly limit, a flagged shift, or a time change waiting. Tap it for the pay period, past periods and recent shifts, where a shift opens a time change request. "h left this week" is said once, not three times. Hours & pay starts open; on a desk it runs to the bottom of the column, level with To do today, and shows as many recent shifts as fit ("More shifts" scrolls the rest). Old `/pay` links open Today. The on-the-clock card is compact (status, timer, break and clock-out side by side), so the list gets the room.
- **Routines run inside Today.** On a desk, Start or Continue slides the shift column away and opens the phone runner to the right of the list; closing it slides back. On a phone the routine takes the screen and Back returns. Old `/routines/run/...` links (Command Center, POS register activity, notifications) land there.
- **Colour grades, one per state:** grey = later today, **amber = soft nag** (its reminder has passed), **red = hard nag or late**. To do today is split into **Do now** (red), **Due soon** (amber) and **Later today** (grey), with a "Next up" card for the first thing to do.
- **Two numbers, each with one meaning:** the Today badge counts **everything due today** and stays grey. The app-bar nag counts **everything nagging** (due soon, due now, late), takes the colour of the worst one, and hides when nothing nags. Every routine surface reads the same list (`useMyWork`).
- **Nags and nudges are one thing, in one drawer.** The nag drawer shows **Messages** first (nudges from a manager, or from the app at a hard deadline), then the same sections as Today, plus an "Open Today" button. A new message opens the drawer by itself; it replaces the full-screen "You were nudged" popup. Only the person clears a message, with **Heard** ("I'm not Bill" still signs out a shared register). A nudged routine keeps a "Nudged by Carrie 2:10 PM" note after Heard and counts as a red nag until it is done. Messages between people can use the same section later.
- Every row says one of **Due 4:00 PM / By clock-out / Due now / Late**, plus "In progress 3/9". Weekly and monthly routines due on a later day show under **Coming up**.
- **My QA is gone.** It repeated the to-do list and weekly store numbers staff could not act on. Managers keep the Command Center.
- The routines catalog is in **Admin > Routines** (superusers).

### Fixed

- A finished shared checklist (Open, Day or Close) no longer comes back as a new one to do. On 09-24 production had two Opening checklists.
- Routines tests set up the Retail department the data migrations already seed, instead of failing on a duplicate name.

## [2.101.1] - 2026-09-24

User-facing theme: **Section checks reassigned on the Command Center are for today only; owners change only in Settings.**

Outside initiatives (routines fixes reported by staff 2026-09-23).

### Fixed

- Picking someone for a section on the Command Center (or taking over someone's section check on the phone) now covers that aisle **for today only**. It used to change the section's owner for good (section "David" became Carrie's on 09-22, so David's aisle was checked twice). Picking the owner again removes today's cover. Owners change only in Settings > Routines.
- An owner's section check no longer lists an aisle someone else covers today, so nothing is counted twice.
- The Command Center shows who walks a section today and, when it's covered, "for <owner>".
- Someone with two punches in a day (a zero-length one from a shift switch) no longer shows as "Left" while clocked in.
- Data: section "David" set back to owner David Kilduff; today's check records Carrie covering it.

## [2.101.0] - 2026-09-24

User-facing theme: **The product catalog gets profiles, a review queue, meaning-based search, and reversible merges.**

Initiative: [`product_intelligence`](./.ai/initiatives/product_intelligence.md) Phase 2.

### Added

- **Inventory > Product review** (Retail Floor, Managers and Admins): AI-proposed category, subcategory and price-tag short name, with Accept, Fix or Reject. A person's answer is never overwritten by AI.
- Product profiles, brand aliases and proposals (`inventory/0097`), and a product-title trigram index built without locking (`inventory/0098`). Commands: `seed_brand_aliases`, `load_profile_proposals`, `apply_profile_proposals`. Product rows themselves are not changed.
- **Product vectors** in pgvector (`inventory/0099`; model `BAAI/bge-small-en-v1.5` through fastembed) and `/api/inventory/similar-products/` (by product or free text, with category and sold-only filters). Command: `embed_products`. On dev, a title alone places a product in the right category 90.5% of the time.
- **Reversible product merges** (`inventory/0100` `CatalogMerge`): `merge_duplicate_products` does a dry run with a plan CSV; `--apply` merges and `--undo <id>` reverses one. Nothing is deleted, and merged products become inactive.
- New Python dependencies: `pgvector`, `fastembed`.

### Changed

- `scripts/deploy/helpers/0_pull_prod_to_local.ps1` creates the `vector` and `pg_trgm` extensions before restoring production.

## [2.100.0] - 2026-09-24

User-facing theme: **Auctions explain their rank, the Pull's list has a Focus chip, and the store has 23 categories.**

Initiatives: [`bstock_daily_buying`](./.ai/initiatives/bstock_daily_buying.md) Phase 3, [`product_intelligence`](./.ai/initiatives/product_intelligence.md) Phase 1.

### Added

- **4 new categories:** Lawn & garden, Appliances, Arts & crafts, Automotive (23 in all; the web shop keeps its 19). B-Stock category codes on manifest lines now reach their category at check-in instead of all landing in Mixed lots.
- Auctions **Focus** chip: auctions ending inside the manifest-pull window (36 hours), with a lot id, not contracts, ranked by Priority. `?focus=true` on the auction and watchlist lists.
- Auctions show a one-line **why** (hover the title in the list, or under the Live auction card), for example "Need 72 (Kitchen 40%) · profit 38% · sells fast · Used fair · shipping 41% of cost".
- **Listing condition** groups (New, Like new, Used good, Used fair, Damaged) with their own revenue shrink in Admin > Assumptions. They start at 0, which means the old single shrink is used, so nothing changes until you set one.
- **Sell speed:** each category's 30-day sell-through (unsold items count against it), and **Priority: speed weight** in Admin > Assumptions. It starts at 0, which means Priority ignores speed until you set it.
- B-Stock **price history** for every live auction: the hourly sweep saves a snapshot when an auction's price or bid count changes (it used to be watched auctions only). This is the start of price targets.
- **Meta Muse Spark** as a fourth AI provider (Settings > AI; `META_API_KEY`). Its two models are in the catalog; no action uses Spark until you pick it. Heroku needs `META_API_KEY` set before an action is switched to Spark.

### Changed

- **Need target is 12 weeks** of stock (the owner's turnover goal; migration `buying/0031`). It used to be the store's own average, 43 weeks, so most categories now show a low Need until stock comes down. Change it in Admin > Assumptions.

### Documentation

- `.ai/extended/product-taxonomy.md`: the placement rulebook (23 categories, subcategories, rulings TAX-01 to TAX-46, price-tag short-name rules).

## [2.99.0] - 2026-09-23

User-facing theme: **Auction Priority weighs profit as well as Need, and Need says how much data backs it.**

Initiative: [`bstock_daily_buying`](./.ai/initiatives/bstock_daily_buying.md) Phase 2.

### Changed

- Auction **Priority** blends Need with a profit score (profit ÷ all-in cost; 99 = doubles the money), half and half by default (Admin > Assumptions **Priority: profit weight**). Auctions with no category mix keep Priority = Need, and the page says Need was filled in.
- The Inventory need panel header shows how much sales data has a real category.

## [2.98.0] - 2026-09-23

User-facing theme: **Superusers get B-Stock manifests pulled for them each morning, from the desk or a phone, and pick every AI model in one place.**

Initiatives: [`bstock_daily_buying`](./.ai/initiatives/bstock_daily_buying.md), [`ai_settings_floorplan`](./.ai/initiatives/_archived/_completed/ai_settings_floorplan.md). Also outside initiatives: the own-aisle cross-check fix and kiosk follow-ups.

### Added

- **Settings > AI** (superusers): a model catalog (add, edit, archive, unarchive, check for new models) and a model plus effort for each AI action, including the B-Stock pull's category mapping. This is now the only place per-feature models are chosen; `AI_MODEL` in the environment is just the fallback. Migration `core/0006` copies each environment's old `AI_MODEL_<PURPOSE>` values in on release.
- **Need** now means weeks of cover: what is on the shelf, in the building, and on open POs not yet processed, against what sells each week. 50 is on target (by default the store's own average), higher is short, lower is overstocked. The Inventory need panel shows each piece, and Admins can set a goal per category (More, Normal, Less, Stop) that re-scores it at once. Won trucks that are not processed yet now lower the need for what they carry.
- **Costco auctions** load: B-Stock shows Costco only to signed-in buyers, so they come in with the login you send each morning (the Pull loads them first, and the hourly refresh keeps them current while the login lasts).
- Auction detail **Fees** and **Shipping** fill in: fees are B-Stock's 5% buyer fee, and shipping is B-Stock's own freight quote to your address when B-Stock has one (it makes one when you open the listing there). Otherwise shipping comes from a formula fitted on our own 193 past orders: a truckload costs a fixed amount plus a rate per mile from the seller's city to the store, and a smaller load a fixed amount plus a rate per pallet and per pallet-mile. The tooltip gives the likely range. Distances are looked up once per new city. When the distance is not known yet it is $100 per pallet (Admin > Assumptions). `python manage.py fit_shipping_formula --save` re-fits it from newer orders. The morning pull reads the quote for each manifest it gets, and superusers get a **Get B-Stock quote** link. A line under each says where the number came from; your own number still wins. Max bid now accounts for the fee growing with the bid.
- Floorplan editor: **Build SVG with AI** (Super Admin) and **Adjust with AI** (Manager+). Both show a preview and change nothing until Apply.
- Daily **Pull B-Stock manifests** routine (superusers). Open B-Stock, tap the Send to Eco-Thrift bookmark, confirm, then Pull: the server fetches full manifests for auctions ending in the next 36 hours (watchlisted first) and values them. The routine shows progress, can Stop the pull or Disconnect the login, and works on a phone. A refused login or a B-Stock outage stops the pull without marking any auction as failed. Auction detail and the list tooltip say whether a manifest was pulled or uploaded, or why a pull failed. Window, cap, retry wait, and pause are under Admin → Assumptions.
- Sign-in page **Scan your card**: a staff card punches in or out through the same dialog as the door tablet, over the public `/api/hr/clock/*` API. It never signs anyone in to the dashboard.

### Changed

- Kiosk Exit (or Esc) leaves without the host password; `POST /api/hr/kiosk/exit/` still writes the audit row. A punch closes the dialog and leaves a short green line in the footer instead of a success screen.
- Kiosk scanner: keys under 400 ms apart are one scan, and a read too short or too long for a card says Scan again.

### Fixed

- Buying Need and Priority were stuck on April's numbers: the daily category stats job had been failing on a renamed item column (`unit_retail` → `retail`).
- The auction list's manifest retail (and P/R %) was multiplied by the number of thumbs-up votes on the auction.
- Switching between runs on the desktop Routines page could carry one run's answers into another's runner.
- A section check or cross-check whose run was deleted no longer sits in In Progress, and it cannot be started or submitted. `routines/0027_orphan_section_drafts` removes those drafts and a blank section check that duplicates one the owner still has; a called-in person's parked run stays.
- Deleting a run deletes its unfinished draft. Nobody can start, submit, or be assigned a cross-check of an aisle they own, including from Needs your attention. The runner says why a walk cannot start.
- Kiosk scanner: a scanner that paused before Enter no longer throws its own scan away.

---

## [2.97.2] - 2026-09-22

User-facing theme: **The cross-check install finishes after clearing a duplicate walk.**

Initiative: outside initiatives.

### Fixed

- `routines/0024_cross_check_section_unique` commits the duplicate cleanup before it adds the unique rule. Heroku v354 deleted the extra row and then failed with `cannot CREATE INDEX because it has pending trigger events`.

---

## [2.97.1] - 2026-09-22

User-facing theme: **The cross-check release can install when a section already has two walks today.**

Initiative: outside initiatives.

### Fixed

- `routines/0024_cross_check_section_unique` keeps one cross-check per section per day before adding the unique rule. A finished walk is kept ahead of an open one, and an assigned walk ahead of a blank one. Heroku v353 failed on section 5 for 2026-09-22 because two rows already existed.

---

## [2.97.0] - 2026-09-22

User-facing theme: **A manager can move today's cross-check to someone who is still here, and a section check only shows for the person who has it now.**

Initiative: outside initiatives.

### Added

- Command Center cross-checks: click the checker name to hand that walk to someone who is Expected, Late, or In. A row waiting on the section check shows Unblock. The checker can ask to walk first, and that ask shows up as Unblock.
- Needs your attention lists a cross-check whose checker is not scheduled, called in, already gone, or leaving before the section owner arrives. A section check with nobody on it can be covered for today without changing who owns the aisle.
- `RoutineRun.section_scoped` (`routines/0024_cross_check_section_unique`, aligned in `0026`). One cross-check per section per day. A spot walk can still share a section.

### Changed

- My Routines and Today show a section check or cross-check only to the current assignee. Clearing a call-in puts those runs back when they are still open and still unassigned.
- A cross-check cannot be submitted while it is waiting on the section check, unless a manager unblocked it.

### Fixed

- An unassigned section check or cross-check no longer appears on every section owner's list.

---

## [2.96.0] - 2026-09-21

User-facing theme: **Staff punch in and out with a card on the store tablet, hosted or at the door.**

Initiative: [`time_kiosk`](./.ai/initiatives/_archived/_completed/time_kiosk.md).

### Added

- Essentials → **Kiosk** (`/kiosk`) and the door tablet (`/clock`). A staff member scans a Code 128 card to clock in, out, or take a break. The hosted board shows who is in; the public board shows a short name and In / Out / Expected / Late only.
- Admin issues, reprints, or revokes a card from the employee drawer. The plain token is shown once. Clock-in asks about a stale punch, missed routines flagged Ask why when missed, and unheard nudges. Those reasons show on Command Center.

### Fixed

- A bad card does not sign the host out. A good scan clears the lockout counter. Two tablets cannot open two punches for one person. The shift picker keeps the 45-second timer, a tap does not hold the success screen, and a blocked door tablet shows only "Not available here".
- Dashboard week scores can store `A+`. `WeekScoreSnapshot.letter` is two characters (`routines/0023_week_score_letter`). A one-character column was rejecting the insert and returning 500 from `/api/pos/dashboard/metrics/`.

---

## [2.95.0] - 2026-09-18

User-facing theme: **Retail managers run Command Center with frozen day letters; Admin has Departments and Shifts.**

Initiative: [`retail_qa_scoring_v2`](./.ai/initiatives/_archived/_completed/retail_qa_scoring_v2.md); [`departments_admin`](./.ai/initiatives/_archived/_completed/departments_admin.md).

### Added

- Manager+ **Command Center** (`/admin/retail-qa`) and staff **My QA** (`/routines/qa`). Day and week letters use Spot / Do / Cross with renormalized weights. Settings > Retail QA edits the ladders; Preview rescores this week in memory. `AppSettingHistory` (`core/0003`) keeps who changed a key.
- Admin **Departments** directory and hub (`/admin/departments`, `/admin/departments/:slug`) and **Shifts** (`/admin/shifts`). Superuser create / rename / deactivate / delete; delete 409s when something still depends on the row. Manager+ can edit description, location, and manager.
- `python manage.py backfill_section_observations` and `refresh_checker_flags`. `scripts/deploy/env/pull_from_heroku.bat` writes gitignored `.envprod` from Heroku Config Vars.

### Changed

- Floor names match the slugs: Office, short punch names, routine titles, and the Open/Day/Close group **Checklists**.
- A past day reads frozen `QaDayExpected`. Zero expected excludes Do (same as no walk). A day with nothing expected is **Closed** (or **—** if open), never A+. Weekday flips apply today and future only.
- `GET /api/core/settings/` is an unpaginated array. Dashboard department week cells keep room for hover/focus rings.

### Fixed

- Settings → System no longer crashes when a cached settings payload is a paginated object (`(settings ?? []).map`).
- Processing check-in **edit** that adds units always creates them `on_shelf` (or salvage / the edit's dispatch). New items no longer copy `sold` / `lost` / `scrapped` from the last sibling.

### Removed

- Retail Inbox page and Routine Control Grades pane. `GET /api/routines/grades/` is gone; week scoring lives on Command Center.

---

## [2.94.0] - 2026-09-09

User-facing theme: **Cashiers can fix a sale they marked Surcharged vs CardX didn't ask, for 15 minutes, and the receipt reprints.**

Initiative: [`cardx_surcharge`](./.ai/initiatives/_archived/_completed/cardx_surcharge.md).

### Added

- Transactions **Fix card type** next to Void on completed card/split sales. Two stacked buttons: **Change to CARDX DIDN'T ASK and print receipt** and **Change to SURCHARGED and print receipt**. The current choice is tagged Current and disabled. After a successful change the receipt reprints.
- `POST /api/pos/carts/<id>/card-type/` recomputes the record-only surcharge from the stored card amount. Stamps `card_type_fixed_at` / `card_type_fixed_by` (migration `pos/0029_cart_card_type_fixed`). Employees have 15 minutes from `completed_at`; after that only a superuser (Bill Rollins). Cash and voided sales are rejected.
- Cart detail shows a muted "Card type fixed by {name} · {time}" line. The button caption counts down, then locks with "Ask Bill Rollins to change it."

---

## [2.93.0] - 2026-09-09

User-facing theme: **Card sales open one CardX window with the amount already filled in; cash receipts pulse both drawer pins in the same print job.**

Initiative: [`cardx_surcharge`](./.ai/initiatives/_archived/_completed/cardx_surcharge.md).

### Changed

- POS Terminal no longer has a **Card amount** field. Card charges the cart total. Split: cashier types cash; the card portion is `total − cash` and shown as a read-only **Card:** line. Cash that covers the total on Split is blocked (switch to Cash).
- `CardTenderDialog` is one window: TYPE THIS INTO CARDX, press YES if asked, then **CARDX DIDN'T ASK** or **SURCHARGED**. Cancel voids on CardX. Arrow keys / 1 / 2 / Esc; hint row hidden on touch-only stations. Atkinson Hyperlegible.
- Print server **1.8.0**: `drawer_pin` is `0` / `1` / `both` (default both). Kick bytes ride in the receipt RAW job. Settings → Printing has a Drawer pin select next to **Open drawer**. `/drawer/control` accepts optional `pin`.
- Terminal warns if a cash/split receipt prints but `drawer_opened` is false.

---

## [2.92.0] - 2026-09-09

User-facing theme: **Card sales record the CardX 3% credit surcharge and print it on the receipt; listing photos keep the whole picture by default.**

Initiative: [`cardx_surcharge`](./.ai/initiatives/_archived/_completed/cardx_surcharge.md); listing photo follow-up is [`listing_photos`](./.ai/initiatives/_archived/_completed/listing_photos.md).

### Added

- POS Terminal **Card** / **Split** opens a two-step card dialog: KEY INTO CARD MACHINE shows the pre-surcharge amount (press YES if CardX asks to apply the surcharge), then the cashier taps whichever total the machine approved — no surcharge (debit) or +3% (credit). "Neither" cancels so the sale can be voided on the machine. Cash never sees the prompt.
- `Cart.card_type`, `card_surcharge_rate`, `card_surcharge_amount`, `card_charged_total` (migration `pos/0028_cart_card_surcharge`). The surcharge is record-only: not in `total`, tax, `sold_for`, consignment, or drawer expected cash.
- `GET /api/pos/carts/<id>/card-preview/?payment_method=&card_amount=` returns the server-computed totals for the match buttons. Complete rejects a `card_charged_total` that does not match the server math, requires `card_type` on card/split, and rejects it on cash.
- Setting `pos.card_surcharge` (`{enabled, percent}`) with an Admin → Settings → Store editor. Disabled skips the match step and records debit.
- Transactions: **Credit / Debit** filter (`card_type`) and a card breakdown on the transaction detail. Drawer payload gains `card_sales_total` and `card_surcharge_total`; dashboard daily rows gain `card_surcharge_total`.
- Receipt payload (`buildReceiptData`) sends `card_type`, `card_amount`, `card_surcharge`, `card_charged_total`, `card_surcharge_percent`. Print server **1.7.0** prints base, 3% line, charged total, and a disclosure for credit; `Card (Debit)` only for debit. Cash/split receipts still request the drawer kick; a failed kick returns `drawer_opened: false` instead of failing the receipt.

### Changed

- Listing photo slots keep the **whole picture** by default (letterboxed on a light fill) instead of a center 4:3 cover that chopped portrait shots. Staff crops still apply when set. `backfill_listing_image_variants --regenerate` rebuilds every slot with the new default.
- Public shop grid, listing page, gallery thumbs, and hold thumbs use the `full` file; the shop fits it with `contain`.
- `resolve_slot_file` skips variants whose S3 object is missing and falls back to the next slot.

### Fixed

- Split-cash change math no longer subtracts a string from a `Decimal` on complete (`cash_tendered`, `change_given`, `card_amount` are coerced).
- `card-preview` no longer 404s when `payment_method=card` is in the query string (the cart list filter was being applied to a single-cart action).

---

## [2.91.0] - 2026-09-09

User-facing theme: **Listing photos you can frame, and Messages you can assign, resolve, and reply to without double-wrapped email.**

Initiative: [`listing_photos`](./.ai/initiatives/_archived/_completed/listing_photos.md); Messages and hold undo are outside initiatives.

### Added

- Listing Studio drop / multi-select photos with a one-screen editor: Main 1600×1200 by default; Full / Grid / Thumb chips to change a crop. Grid and thumb follow main unless you change them.
- Server slots: full (max 2048), main 1600×1200, grid 800×600, thumb 400×400. Click a studio tile or the shop listing photo to open the full image.
- Listing copy autosave so photo work does not clear unsaved title, price, or Facebook fields.
- Mark posted turns on when a Posted URL is entered, and the button looks different once posted.
- Resolve asks first. After resolve, the list stays on All (or Needs reply after Undo) so the thread does not vanish under the default filter.
- Reply can skip email: `POST …/conversations/<id>/reply/` takes `notify` (default true). The composer has **Email the customer** and **Post without email**.
- **Undo Complete** on a hold that staff marked Complete by mistake (`POST /api/webstore/reservations/<id>/undo-complete/`). Restores the prior status and stock, deletes the pickup system line and completed event, sends no email. Register-linked sales stay completed - reverse those at POS. A real release (cancel / decline / no-show) still uses **Reopen hold** with a required internal note.

### Changed

- Public shop grid uses the 800×600 crop; the listing main image uses 1600×1200; cart and hold thumbs use 400×400.
- Inquiry reply emails link to `/account/messages` when accounts are on, not `/shop`.
- `POST …/conversations/<id>/assign/` accepts `{ "clear": true }` to unassign.

### Fixed

- Assign to me now shows an owner chip and Owner column, with Unassign and a Mine filter. The API already stored `staff_owner`; the panel never displayed it.
- Staff reply emails no longer repeat `Hi …` and `- Eco-Thrift`. Seeded mailbox templates are body-only; `send_you_have_a_reply` still wraps once and strips a leftover greeting or sign-off.
- Reopen after an accidental Resolve works even if the thread was archived. Reopen clears `archived_at`. A customer reply on an archived thread brings it back to the inbox.

---

## [2.90.2] - 2026-09-08

User-facing theme: **Local shared-database name and parent-comm protocol only — no live shop or API change.**

Initiative: outside initiatives.

### Changed

- Local Django / pull-script default database name is `local_shared` (this machine’s copy of the shared Heroku DB). Production still uses `DATABASE_URL` + schema `ecothrift`.

### Documentation

- Steering docs, SQL cli examples, and notebook `config.example.py` use `local_shared`.
- Parent master comm: [`.ai/protocols/check_comm.md`](./.ai/protocols/check_comm.md) and [`.ai/comm/`](./.ai/comm/).

---

## [2.90.1] - 2026-09-07

User-facing theme: **Print-server /manage can see the current download again.**

Initiative: outside initiatives.

### Fixed

- `GET /api/core/system/print-server-version-public/` is `@permission_classes([AllowAny])`. DRF default `IsAuthenticated` was returning 401, so `/manage` showed Available: Unreachable.

### Changed

- `manage.py publish_printserver` takes `--ps-version` (not `--version`) and updates an existing row instead of failing.

### Documentation

- Print-server ship is [`.ai/protocols/ship-print-server.md`](./.ai/protocols/ship-print-server.md): skip-if-done build, S3, local + Heroku Settings, this-PC install.

---

## [2.90.0] - 2026-09-07

User-facing theme: **YOU SAVED under TOTAL** - Labor Day, Summer, and Google Review dollars in one block.

Initiative: [`pos_labor_day_summer_sale`](./.ai/initiatives/_archived/_completed/pos_labor_day_summer_sale.md).

### Added

- `CartSerializer.savings` from `apps/pos/services/sale_mode.py` `cart_savings()`: groups `sale_savings` by sale label and discount lines by `meta.reason`.
- Print server **1.6.0**: `receipt_data.savings` `{total, lines:[{label, amount}]}` prints a YOU SAVED block under TOTAL on ESC/POS, GDI text, and PNG. Header, item suffixes, policy, and Google Review coupon are unchanged.

### Changed

- Terminal, Transactions, and reprint all build receipts through `frontend/src/utils/posReceipt.ts` `buildReceiptData`, which sends `savings` plus legacy `you_saved` (now also under TOTAL on 1.6.0).

---

## [2.89.1] - 2026-09-05

User-facing theme: **Holiday hours you can scan** - one dated sentence, a two-column week, labels that stand off the values.

Initiative: [`pos_labor_day_summer_sale`](./.ai/initiatives/_archived/_completed/pos_labor_day_summer_sale.md) Phase 2 polish.

### Changed

- Holiday line is `Mon, Sep 7 (Labor Day): 9 AM to 6 PM, note.` (`holiday_sentence` in `apps/webstore/services/hours.py`, same wording in `frontend-public/src/lib/hoursLabel.ts` and Dash `storeHours.ts`). Dropped the "Holiday hours may differ…" filler.
- www `StoreHoursBlock` prints the weekly clock as day | time rows. Visit and Home store cards indent values from brand-green small-cap labels.

---

## [2.89.0] - 2026-09-05

User-facing theme: **Tell the store from Dash** - announcements and holiday hours land on www the same minute.

Initiative: [`pos_labor_day_summer_sale`](./.ai/initiatives/_archived/_completed/pos_labor_day_summer_sale.md) Phase 2.

### Added

- Dash **Announcements** (Studios): rich-text CRUD, gallery, placements (banner / Home / Visit / Shop), schedule, toggle, templates, and **Copy from…** / duplicate. `Announcement` + `AnnouncementImage` (`webstore.0018`). `GET/POST /api/webstore/announcements/`, `toggle/`, `duplicate/`, image upload/reorder. Public `GET /api/webstore/public/announcements/`.
- Settings → Store **Holiday & special hours**: dated open/closed overrides. `StoreHoursOverride` + `GET/POST /api/webstore/hours-overrides/`. Hold expiry and the public status pill honor overrides (including opening a normally closed Monday).
- www **Holiday hours** block: weekly schedule stays put; dated lines plus "Regular hours resume …" so customers see a temporary exception, not new hours. JSON-LD `specialOpeningHoursSpecification`.
- www announcement banner (dismissible), Home/Visit/Shop cards, and photo gallery. Tokens `{{holiday_hours}}`, `{{regular_hours}}`, `{{sale_end}}`, `{{store_name}}`.

### Changed

- `apps/webstore/services/hours.py` routes `is_open_day` / `close_on` / hold expiry through `effective_day()`. `GET /api/webstore/config/` hours payload adds `overrides`, `today`, `regular_label`, `resume_label`.

---

## [2.88.0] - 2026-09-05

User-facing theme: **Labor Day at the register** - 10% off runs itself, Summer is one tap, Assembly is $35.

Initiative: [`pos_labor_day_summer_sale`](./.ai/initiatives/_archived/_completed/pos_labor_day_summer_sale.md).

### Added

- POS Terminal Labor Day sale: date-driven 10% off merchandise (first Monday of September through that Saturday; 2026 = 09-07..09-12) with a header chip cashiers can toggle. `GET`/`POST /api/pos/sale-mode/`; AppSetting `pos.labor_day_sale`.
- Summer 50% off on cashier-marked cart lines via the **Summer** button (`POST /api/pos/carts/{id}/lines/{line_id}/sale/`). Floor-marked; no backend item flag. Stays 50% when Labor Day is off.
- **Assembly** button ($35): `line_kind=assembly`, `POST /api/pos/carts/{id}/add-assembly/`. Assembly and Delivery never take sale discounts.
- `POST /api/pos/carts/{id}/sync-sale/` re-applies Labor Day to eligible lines after a toggle.
- Print server 1.5.1: `1.25″ × 1.25″` square label preset on the local `/` UI, `/settings`, and dashboard Printing settings.

### Changed

- `CartLine` gains `sale_label` / `sale_percent` (`pos.0027`). `unit_price` stays list price; `line_total` applies the sale. Completing a sale writes the effective sale price to `Item.sold_for` and consignment `sale_amount`.
- Receipts print the effective unit price and a ` (10% Labor Day)` / ` (50% Summer)` suffix on sale lines.

### Fixed

- `apps/documents/flatten.py` imports `pymupdf as fitz` (new PyMuPDF module name).
- `scripts/dev/dev.ps1` no longer treats Python stderr from `migrate --check` as a terminating error.

---

## [2.87.0] - 2026-09-03

User-facing theme: **One desk for the floor** - Home, Today, Pay, and Routines share one band and the same four names as the phone.

Initiative: [`routines`](./.ai/initiatives/_archived/_completed/routines.md).

### Added

- Desk `FloorNav` (Home / Today / Pay / Routines, Settings for Manager+) on every floor page.
- Desk Pay: current period as the hero, past periods and recent shifts as duty cards, shift and status columns on the grid.

### Changed

- Home, Today, Pay, and Routines open with the same compact green band and the same nav. Content sits in a 1440 column on sage paper. Dashboard keeps its olive body under the band.
- Desk Routines keeps the phone stage, inset in the shared shell. My Routines / Catalog stays at the top of the list.

### Fixed

- A Retail day with no letter stays a dash. It is not painted as a missed scheduled day. `0008_retail_program_v2` reseeds Open / Day / Close in place and does not delete runs.

### Documentation

- Floor pages: band, column, `FloorNav`, duty card recipe. Routines desk shell is `FloorPage`.

## [2.86.0] - 2026-09-03

User-facing theme: **Today is the punch on every screen** - desk Today clocks you in, desk Pay is the ledger.

### Added

- Desk Today (`/today`): greeting, shift punch, week hours, and the day's routines in two columns.
- Desk Pay (`/pay`): this week, current and past periods with `••••`, and a recent-shifts grid. No punch.

### Changed

- Dashboard quick links and the profile menu open `/today` and `/pay` on desk and phone. The Day at a glance dialog is gone. `/hr/time-clock` and `/hr/time-history` redirect to Pay.
- Catalog demo no longer has Cancel. Pick another routine or leave the page.

### Fixed

- Staying on a catalog demo no longer freezes the phone frame (`Maximum update depth exceeded` in `RoutinePreview`).

### Documentation

- Today owns the punch. Pay is the ledger. Same names on desk and phone; desk uses the width.

## [2.85.0] - 2026-09-03

User-facing theme: **Today is the punch, Pay is the ledger** — Home / Today / Pay / Routines on the phone.

### Added

- Today on a phone clocks you in, takes a break, and clocks you out above the day’s routines. The week-limit warning is a fixed colour-only line, not a pulsing banner.
- Pay tab (`/pay`): this week, the current biweekly period, past periods, recent shifts, and Request time change. Dollars stay behind Show pay and reset when you leave the screen.

### Changed

- Phone tabs are Home / Today / Pay / Routines. `/hr/time-clock` on a phone opens Pay. Desktop Time clock and the desk Day at a glance dialog are unchanged.

### Documentation

- Phone Today owns the punch. Pay is a staff ledger over `GET /hr/time-entries/my_pay/`.

## [2.84.0] - 2026-09-03

User-facing theme: **Routines is just a list** — My routines and Catalog, no editing on the floor, and Spanish from the profile menu.

### Changed

- Staff Routines is My routines + Catalog. Add, edit, and delete stay in Admin - Routines. No filter, no "Assigned to me" eyebrow, no "This week" / "Done this week", and no "nothing blocking" placeholder.
- Language (EN / ES) lives in the profile dropdown and is remembered on the user. Day at a glance no longer has its own toggle. Phone tab labels, the Routines list, and phone chrome follow that setting.

### Documentation

- Staff lists are read/fill only; language is set from the profile menu.

## [2.83.0] - 2026-09-03

User-facing theme: **Dashboard is a phone app now** — today's sales first, one scroll, a Home / Today / Clock / Routines / More bar. Desktop is unchanged.

### Added

- Phone shell on Dashboard, Today, Time clock, and the Routines list: hamburger + title, and an in-flow Home / Today / Clock / Routines bar. Filling or demoing a routine swaps that bar for save/cancel or the demo chip.
- Purpose-built `/dashboard` phone layout: today hero, 4-week / 13-week trend, this-week list, past-week sheet, compact department cards. Day detail and week history open as bottom sheets.

### Changed

- Desktop dashboard still uses the 2-column Sales grid and department cards. Phone no longer stacks those widgets or the quick-link strip.

### Documentation

- MainLayout phone shell and Dashboard phone tree in frontend context.

## [2.82.0] - 2026-09-03

User-facing theme: **One walk for every aisle** — Daily Check, Tuesday, and Owner look the same; Owner also ticks a few Open / Day / Close checks.

Initiative: [`routines`](./.ai/initiatives/_archived/_completed/routines.md).

### Changed

- Section walks share one body: counters, optional photo, notes. No "how many items" question. No photo lock.
- Owner spot picks a random aisle that has not been walked this week. When none are left: NO SECTIONS LEFT TO CHECK. Choose another picks a different unseen aisle.
- Daily Check demo shows one real section (not two fake samples) and Choose another. The bar still says Demo.

### Documentation

- Routines: owner rotation no longer wraps; item floor removed.

## [2.81.0] - 2026-09-03

User-facing theme: **Owner is who, not a list of rooms** — the unused Subject pool box is gone.

Initiative: [`routines`](./.ai/initiatives/_archived/_completed/routines.md).

### Removed

- **Subject pool.** Authored list of areas/tills/vehicles that each run used to draw from. No routine used it. Section work still writes `RoutineRun.subject` from the floor plan. `subject_source` stays (`pool` now means a plain checklist).

### Documentation

- Routines: subject pool dropped from the model table and program writable list.

## [2.80.0] - 2026-09-03

User-facing theme: **Your day follows your punch** — Open, Day, and Close belong to the cashier shift, not to everyone in Retail.

Initiative: [`routines`](./.ai/initiatives/_archived/_completed/routines.md).

### Changed

- **Audience.** Owner is Type (person / shift / department), Share (one shared / each), then Who or All. Shift-typed routines hide when clocked out. My Day (mine, today, nags) uses the same rule; superusers no longer see every open run on their personal list.
- Program: Open / Day / Close are shift + one shared on that punch. Work cycle is the four retail punches. Person-tied work still shows when clocked out.

### Documentation

- Routines: audience replaces role ∩ department.

## [2.79.0] - 2026-09-03

User-facing theme: **Missed stays missed** — a Wednesday Open cannot be filled on Thursday, while changing the air filter still can.

Initiative: [`routines`](./.ai/initiatives/_archived/_completed/routines.md).

### Added

- **Missed if not done.** Separate expire clock from Counts as late. `expire_rule` (`never` / `end_of_day` / `end_of_week` / `after`) plus count, unit, and optional hours-start time. Past `miss_at` flips the open run to `missed`; start / submit / cover return 400. New authored routines default to never.
- Program clocks: Open expires 6 hours after 8:30am; Day, Close, owner spot, Tuesday cross-check, and my-section expire at the end of that day; Work cycle never expires.

### Documentation

- Routines: fourth instant `miss_at`, status `missed` is now written.

## [2.78.0] - 2026-09-02

User-facing theme: **Clock in, pick a shift, see the day** — seven tiles grouped Retail / Warehouse / Office, a bilingual Day at a glance, and the real 52-item Open / Day / Close lists.

Initiative: [`routines`](./.ai/initiatives/_archived/_completed/routines.md).

### Added

- **Shift on the punch.** `TimeEntry.shift` grouped Retail (Cashier Open / Day / Close, Customer Service), Warehouse (Processing, Restoration), Office (Management). Self clock-in requires it. `POST /hr/time-entries/{id}/set_shift/` changes an open punch. Serializer exposes `shift_label` and `shift_department`. Roster and Time & payroll show `Retail: Cashier - Open`. Clock-in uses quiet department tiles instead of a green button wall.
- **Language.** `User.language` (`en` / `es`). `PATCH /auth/me/` plus an EN/ES toggle. Routine chrome and content use `frontend/src/i18n/routines.ts`.
- **Day at a glance.** `GET /api/routines/today/` maps the current shift to the start-with checklist. Due today omits the other Open / Day / Close lists (an opener does not see Close). Dialog in MainLayout once per punch per device; `/today` and the account-menu **Today** item.
- Per-check verify of the last shift (`verify_prev`). Work-cycle non-shelf ticks come from Day.
- **Dashboard quick links.** Today, Time clock, Routines, and Settings as raised pills in the Sales header (desktop) or a strip above it (phone). Today (dashboard or account menu) always opens Day at a glance. Account menu otherwise unchanged.

### Changed

- Taxonomy is ordered groups with solutions and Spanish. Grades score by group. Just-do (dirty, trash, hangers) is never stored.
- `0008_retail_program_v2` reseeds Open (31-41), Day (1-30), Close (42-52) in place. Titles: Retail open / Retail day / Retail close. Day nags at clock-out.
- Due + in progress is one row: drafts on a scheduled run stay in the time bucket. In progress is on-demand drafts only.

### Documentation

- Routines, backend, frontend updated for shift, language, glance, and the new lists.

## [2.77.0] - 2026-09-02

User-facing theme: **Retail QA settles in** — Work cycle is a real walk with phone pickup, idle registers get asked, and Routine Control stops swapping the page.

Initiative: [`routines`](./.ai/initiatives/_archived/_completed/routines.md).

### Added

- **Work cycle** is its own kind (`work_cycle`): shelf check (section + taxonomy counters) or non-shelf ticks from Opening and Closing. `GET /routines/routines/:id/` sends `runner` context; start POST accepts `mode`.
- **Draft pickup.** `GET /runs/mine/` returns `drafts` and `idle_prompt_minutes`. `?draft=` resumes a submission. My Routines and the app-bar nag show **In progress**. The mine query polls every 15s and refetches on focus.
- **Terminal idle prompt.** After `retail_qa.idle_prompt_minutes` (default 5) with no cart, the register asks Shelf / Non-shelf / Not now. Answers log `WorkCyclePrompt` (`POST /api/routines/work-cycle/prompt/`). The Work cycle pill stays.
- **Dashboard and Grades activity.** Retail note lists work cycles and dismissed idle prompts. Grades gains a Work cycles band (six day tiles plus idle prompts). Work cycles do not change the letter.
- Settings > Retail QA: idle prompt minutes.

### Changed

- **Cleanup** (`routines/0006_retail_qa_cleanup`): authored leftovers deleted; program titles lose dashes; Day is a before-you-leave list; `retail.work_cycle` flips to `kind=work_cycle`.
- **Program routines are locked.** They cannot be retired. `trigger`, `assignment`, `subject_source`, `verifies`, `is_active`, and `kind` stay as seeded; only checklists may edit `definition`.
- Owner spot check re-rolls an empty section the next time materialize runs after a section exists.
- Routine Control is one persistent header. Sections and Grades sit in a centred column. `?id=` survives a view switch.
- Em and en dashes removed from `frontend/src` and `apps` Python.

### Documentation

- Routines, POS, initiative record, and the navigation map updated for work-cycle pickup and the idle prompt.

## [2.76.0] - 2026-09-02

User-facing theme: **Routines replace Quality Audit** — staff fill Open / Day / Close and section walks; the floor grades A–F.

Initiative: [`routines`](./.ai/initiatives/_archived/_completed/routines.md).

### Removed

- **Library** workspace (`/library/*`, `apps.library`) and the Quality Audit system (`QualityAudit` / `QualityAuditForm`, `/admin/quality-audit*`). Production tables `pos_qualityaudit` and `pos_qualityauditform` drop via `pos.0026_drop_quality_audit`.

### Added

- **Routines** (`/routines`, `/api/routines/`) — periodic and on-demand fill-in forms, pooled or per person, mockup-styled list, runner, superuser editor, app-bar nag, nav badge. `materialize_routines` replaces `materialize_duties`.
- **Documents API** (`/api/documents/`) — PDF-only upload, field placement, assign-to-everyone, flatten + audit page. Staff routes and the account-menu link are unwired for this ship; pages stay in the repo for a later tune.
- **Routine Control** (`/admin/routines`, Admin workspace, superuser) — every routine, retired ones too, with run history (performed, pass rate, open / overdue, last performed by, next due, who is assigned). Search, Active / Retired / All, health chips with counts (Overdue, No one assigned, Never run, Blocking), department and cadence filters, four sorts. Inspector saves Name / Schedule / Owner in place (Ctrl+S), and handles Retire (with Undo), Restore, and Delete forever. API: `GET /routines/routines/admin/`, `POST …/:id/restore/`, `DELETE …/:id/hard-delete/` (retired rows only).
- **Retail QA program** — seven seeded routines that grade the floor A-F. Opener does Opening and signs off last night's Close; the closer signs off Opening and does Closing; the Day shift logs shelf checks, non-shelf checks, and projects. Everyone walks the section they keep and logs what they had to put right; on Tuesdays they cross-check somebody else's section, photo first, with a minimum number of items inspected. The owner's daily spot check draws two random checks and one section not yet checked this week. A day is half the checklists and half the spot check when one happened; a week is the daily average and the cross-checks. Daily walks are recorded but never scored.
- **Sections** (`/api/routines/sections/`) — named areas of a department with an owner, ordered by drag, retired rather than deleted. Routine Control gained a **Sections** view with inline owner selects and a Coverage panel naming areas with no keeper and people with no area. `POST /runs/:id/cover/` hands an absent owner's walk to whoever takes it.
- **Routine Control > Grades** — the week's letter with its figures, a Mon-Sat strip of day letters, the selected day taken apart (who did Open / Day / Close, on time or late), the cross-checks with their photos and findings, a tally grid per section, today's unclaimed walks with **Cover**, and checker gaps where an owner found what the auditor did not.
- **Settings > Retail QA** — every number behind the grade: the owner spot check's weight, the daily average's weight in the week, credit for a late checklist, the A / B / C / D lines, the issue counts that step a category down, the items an audit must inspect, and how many checks a spot check draws.
- **Work cycle pill** on the POS terminal cart header, opening the on-demand `retail.work_cycle` run.
- **Clock-out guard** on the time clock — anything hard-due or due at clock-out is listed with **Do them now** and **Clock out anyway**. It warns; it never blocks.

### Changed

- **Users directory** — Employees: Dept (dropdown), Job (inline), Role, Type, and Phone save on the row; columns run identity → number → dept → job → role → type → phone → tenure → access. Customers: Notes is on the table; Phone and Notes save on the row; columns run identity → number → phone → notes → holds → account → since.
- **Essentials** is Dashboard only. Time clock and Routines live in the account menu. Digit 9 and letter L are free.
- **Routines** is a phone-first two-pane shell: My Routines / Catalog on the left, the same 9:20 phone render on the right, running the full height of the pane with no desk slab behind it. Bi-weekly trigger uses a next-due date and repeats every 14 days.
- **Routine editor** is a single form sheet (Name, Schedule, Owner, Checklist) with two-line check cards carrying hint, unit, critical, and delete. Cancel and Save sit in a green-tinted pane header. **Copy for AI** puts the routine plus who can own it (departments and people with ids), a field guide, and reply rules on the clipboard; **Update from JSON** takes back what the AI returned (pasted or uploaded, prose around it tolerated, department and people names accepted), validates it, shows what would change, and fills the form for review before Save. `/routines/routines/assignees/` now carries each person's role and department.
- **Routine lists** are two-line rows with a status tile on the left (overdue, blocking, today, in progress, passed, failed, or the routine's cadence), badges in a column, one pill verb and quiet icons on the right, and a filter box in the header. Lists and editor share one pane width so the phone never moves.
- **Routines chrome** uses brand green (`#2e7d32`) for actions, the phone header, and mode pills on the bottom bar. Colour context lives in `.ai/extended/brand.md`.
- **Deleted routines** leave the catalog, My Routines, and overdue nags. Delete is a retire (`is_active=false`); Routine Control restores or deletes for good.
- **Dashboard Retail** card is the Retail QA letter: the day's letter in each cell, the week's letter under the label, and a click that opens Grades on that day for a superuser. The overdue-routines strip is not on the Dashboard; that rollup waits for a SuperAdmin Control Center.
- **Routine nags have three levels.** *Remind at* starts the quiet one — badges and list tags. *Hard nag at* starts the app-bar alert, and can be set to **At clock-out** instead of a time, which keeps a routine off the app bar entirely and raises it on the time clock as the shift ends. *Counts as late* is separately chosen: as soon as the hard nag starts, at the end of the day (the default), or after N grace days. A 5:50pm close stays quiet all day and is not late until midnight.
- Saving a routine (and opening Routines) materializes today's run so a new checklist shows up immediately.
- Editing a routine updates open drafts, and submitting one removes it from pending lists immediately.

## [2.75.0] - 2026-08-26

User-facing theme: **Hours on the website match Settings** — saving Store hours updates the public schedule line.

Outside initiatives.

### Added

- **`GET /api/webstore/config/` `hours`** — timezone, open, close, Python `closed_weekdays`, and a generated `label` from AppSetting `online_sales.hours`.

### Changed

- **Public schedule copy** — Home, Visit, footer, checkout, holds, and account build `9 AM - 6 PM, Tuesday - Saturday · Closed Sunday & Monday` from those fields. Settings shows the same sentence as a live preview.

### Documentation

- `.ai/extended/frontend.md`, `.ai/extended/development.md`.

## [2.74.3] - 2026-08-26

User-facing theme: **Store hours save again** — dotted setting keys reach the API.

Outside initiatives.

### Fixed

- **AppSetting PATCH** — `lookup_value_regex` allows dots so `/api/core/settings/online_sales.hours/` no longer 404s.

## [2.74.2] - 2026-08-26

User-facing theme: **Hours stay on one line** — Open now and closes-at no longer stack.

Outside initiatives.

### Fixed

- **Public home hours** — inner Hours spans stay inline so **Open now, closes at 6 PM** does not wrap under a leading comma.

## [2.74.1] - 2026-08-26

User-facing theme: **Open now is green** — the public hours status actually looks open.

Outside initiatives.

### Fixed

- **Public home hours** — `.vrow .status-dot` no longer overrides the open color. The dot and **Open now** are green while the store is open.

## [2.74.0] - 2026-08-26

User-facing theme: **Rooms that stay put** — Studios, Catalog on the Floor, and one Settings house with a real permissions catalog.

Initiative: [`admin_workspace_overhaul`](.ai/initiatives/_archived/_completed/admin_workspace_overhaul.md).

### Added

- **Studios workspace** (`8` / `S`) — Label Studio, Floorplans, QA Forms, Blog Studio. Floorplans stay on Retail Floor too.
- **Settings house** — `/admin/settings?tab=` opens System, Printing, Store, Assumptions, Permissions. `/admin/assumptions` and `/admin/permissions` redirect in. Default tab is System.
- **Capability catalog** — `apps/accounts/capabilities.py`, `GET /api/auth/capabilities/`, `GET /api/accounts/capability-catalog/`. Permissions tab is a read-only matrix (Employee / Manager / Admin / Super Admin, plus Consignee and Customer).

### Changed

- **Assigned workspace digits** — Buying 1, Processing 2, Restoration 3, Floor 4, Cashier 5, Deliveries 6, Online Sales 7, Studios 8, Admin 0. Catalog moved onto Floor; the empty Inventory workspace is gone. `9` is unused.
- **StaffRoute and roles** — one `ROLE_RANK` table; `StaffRoute` requires a staff role; `IsManager` removed; `UserUpdateSerializer` no longer clears extra groups.
- **Print Settings** — assignment rows, installer strip, click-to-refresh Print Server title, manage URL is a link.
- **Public home hours** — open/closed dot sits on the same line as the status text.

### Removed

- Standalone Assumptions and Permissions pages (redirects remain).

### Documentation

- `.ai/extended/frontend.md`, `.ai/extended/auth-and-roles.md`, `.ai/extended/backend.md`, `frontend/src/navigation/README.md`.

## [2.73.0] - 2026-08-26

User-facing theme: **Receipts that fit the tape** — full-width ESC/POS, a Google Review coupon, and a POS discount that can redeem it once.

Outside initiatives.

### Added

- **Google Review discount** — POS Discount reason autofills 5% / Full ticket (max $5). Cashiers enter the Google username and stars; `GET /pos/carts/google-review-usernames/` typeaheads prior names. The same username cannot redeem again on an open or completed cart (`POST …/add-discount/` with `mode`, `percent`, `google_review_username`, `google_review_stars`).
- **Receipt coupon** — printed tape ends with a framed 5% / next-visit Google Review offer and its terms.

### Changed

- **Receipts print raw ESC/POS** — `format_receipt` → `send_raw` so the POS-80C no longer shrink-to-fits a short receipt. Storefront (name, tagline, address, phone, Tue–Sat 9–6 / Sun & Mon closed) is hardcoded on the print server (v1.5.0). Policy is final-sale plus test-before-you-buy, not used/donated.
- **POS discount dialog** — reason first; `$` / `%` both visible; apply Full ticket or per line.
- **Public hours** — ecothrift.us and the holding page are **9 AM – 6 PM, Tuesday – Saturday · Closed Sunday & Monday**. Hold-expiry `online_sales.hours` matches (`webstore.0017`).
- **Ship protocol** — no production data pull after push.

### Documentation

- `.ai/extended/pos-system.md`, `.ai/extended/print-server.md`.

## [2.72.0] - 2026-08-25

User-facing theme: **People and pay** - one Admin Users board, emailed staff password reset, and a Time & payroll table that can be read in one pass.

Outside initiatives.

### Added

- **Admin → Users** — `/admin/users` replaces Employees. Customers (Manager+) and Employees (Admin) sit as tabs with search, rich rows, stats, and detail drawers. Staff can email a password-reset link from either drawer. `/admin/customers` redirects here. Customer directory left Online Sales; Messages is now `/online-sales/messages`.
- **Staff password reset** — forgot-password emails a one-hour `MagicLinkToken` (`staff_reset_password`) to `/reset-password?token=…`. The old cache token and plaintext admin temp password are gone. Account menu has **Change password**. New: `STAFF_DASHBOARD_HOST`, `POST /api/accounts/users/{id}/send-password-reset/`, `POST /api/accounts/customers/{id}/send-password-reset-link/`.
- **Directory stats** — `GET /api/accounts/customers/stats/`, `GET /api/accounts/users/stats/`, and a customer rollup on the drawer. Reservation list annotates hold counts via an index on `Reservation.email` (`webstore.0016`).

### Changed

- **Time & payroll** — one-line period toolbar, pending left of the payroll total, no page title. By employee is Employee / # Shifts / Rate / Ind. weeks / Time / Payroll with a totals footer. Regular vs overtime is 40 h per Mon–Sun week. Pay is computed from 2-decimal hours so the printed hours match the dollars.
- **Shop-floor grids** — Messages, Holds, Listings, Retail inbox, and Users fill the page so the bottom gap matches the side margins.

### Fixed

- **Staff last sign-in** — `POST /api/auth/login/` (and magic-link consume) now stamps `last_login`. The JWT path never fired Django's login signal, so every employee read as unused.
- **Payroll rounding** — `TimeEntry.compute_total_hours` quantizes to 2 dp before pay is multiplied, matching the roster.

### Removed

- `UserListPage`, the Online Sales Customers directory, and returning a staff reset token in the forgot-password JSON body.

## [2.71.0] - 2026-08-25

User-facing theme: **TARS on the floor** — queue and grade table, a parts command center, a hold story, and a staff Requests sheet.

Initiatives: [`finalize_tars_app`](.ai/initiatives/_archived/_completed/finalize_tars_app.md), [`enhancement_requests`](.ai/initiatives/_archived/_completed/enhancement_requests.md). GitHub only — not Heroku.

### Added

- **Enhancement requests** — staff file a Restoration or Processing ask from a bottom sheet on the bench and Processing (`RequestsDrawer`). Superuser triages on `/admin/enhancement-requests` (priority, target date, status). Notes are owner-or-superuser only. API: `GET/POST /api/core/enhancement-requests/`, `PATCH …/{id}/`, `GET/POST …/{id}/notes/`, `POST …/{id}/triage/` (superuser). Migration `core.0002_enhancement_request`.
- **Parts command center** — `/restoration/parts-requests` is Live (attention strip + Requested / Approved / Ordered / Received) and History (grouped by item). Receive and inspect are two steps: Delivered only marks arrival; inspect is per-line Acceptable / Issues (`POST …/inspect/`). The Received lane is the inspect form. Uninspected received stays Live after Finish; inspect moves the order to History. Old `POST …/review/` is 410. Timeline event `parts.order_inspected`.
- **Hold story** — Place on hold is pieces, not one reason code. Buy comes from live parts orders. Time / Space / Help / Other are optional add-ons with a description. Where it sits is Holding Rack or freeform. The hold-note field is gone; the assembled story writes to the item notes ledger. Same dialog on the bench and Overview.
- **TARS floor surfaces** — Overview scoreboard + queue, grade table bench, item notes ledger, Finish / Receive / Reject, salvage outputs, purchase desk, cancel-a-parts-request. Stages 1–5 and 8. See the initiative Record.

### Changed

- **Parts Requests nav badge** — counts approvals, cancel asks, and reviews from the same live orders list the board writes. Approve, deny, or file the last waiting order and the badge (and Restoration workspace pip) clear with the board instead of waiting on a 30s poll.

### Documentation

- **AI steering overhaul** — `.ai/` is a compass again: four protocols (`load-context`, `ship`, `initiative`, `sql-schema`), `context.md` no longer retells the changelog, `.ai/reference/` kept to TARS design/canon plus the bookkeeping recon, and session start/checkpoint/close machinery is gone.

## [2.70.0] - 2026-08-11

User-facing theme: **Processing retail/price lock** — lock % between Retail and Price, editable percent badge, and row-patch persistence that matches check-in.

Outside initiatives (Processing QoL + dev starters).

### Added

- **Processing retail/price lock** — on the Processing row-detail toolbar and the shared check-in detail fields, a lock toggle sits between Retail and Price, and a clickable percent badge sits on the Price input. With the lock on, adjusting retail scales price by the held percent (price edits never move retail); clicking the badge edits the percent and updates the dollar amount. Lock + last percent persist in localStorage.

### Fixed

- **Dev starters split correctly again** — `start_dashboard.bat` / `start_mobile_dashboard.bat` start Django + staff dash only; `start_website.bat` starts Django + public www only; `start_all.bat` starts the full stack. They had all been aliases of one script that always launched both frontends.
- **Processing row retail/price lock actually persists** — `processing-row-patch` now keeps `final_price` in lockstep with `shelf_price`, and denorm no longer overwrites a patched shelf price with a stale `final_price` on item-less rows. Row-detail lock/% updates match check-in modal dynamics.

## [2.69.0] - 2026-08-07

User-facing theme: **Online Sales goes live** - Customers workspace, verified holds, Graph mail, and a hard blank-slate for Online Sales only.

Initiative: [online_sales_mvp](.ai/initiatives/online_sales_mvp.md).


### Added

- **Online Sales → Customers** — new workspace page (`/online-sales/customers`) with Directory (create/edit profiles, active/inactive filter, notes) and **Messages** (moved off Holds). Customer service actions: send magic-link sign-in, deactivate/reactivate, open messages by email, and jump into recent holds. Sidebar unread badge now sits on Customers. Old `/online-sales/holds?tab=messages`, `/online-sales/inbox`, and `/admin/customers` redirect here.
- **Holds ↔ Messages cross-links** — holds with a thread show a Messages link (unread badge or “Messages”) into `Customers?tab=messages&thread=…`; the hold drawer surfaces the same and closes before navigating. Message threads tied to a hold show a clear **Open hold** action in the list and thread pane. Reservation payloads include `conversation_id` + `has_messages`.
- **Customers / Messages badge = your next action** — sidebar and Messages tab badges count `needs_reply` threads (Eco-Thrift owes a reply), not unread mail. Row pills can still show unread; the badge means work waiting on staff. Conversation list also accepts `?unread=0|1` when a screen needs that split.
- **Customer Messages: Unread filter + soft delete** — Messages has All / Unread tabs, Mark unread on an open thread, and Delete with a confirm (“This cannot be undone”). Delete sets `customer_deleted_at` so the thread disappears from the customer inbox only — staff still see it and the DB row stays. A later staff reply clears the soft-delete so the customer sees the new message. Endpoints: `POST /api/webstore/my/conversations/<token>/unread|delete/`.
- **Customer History archive** — finished holds can be archived from History (`POST /api/webstore/my/holds/<token>/archive|unarchive/`). That only sets `customer_archived_at` (separate from staff queue archive): the hold leaves History and shows on Account as a simple title + Restore list — no detail view. Active holds cannot be archived.
- **Customer account portal tabs** — `/account` is now Account / History / Messages. Active holds show as glanceable cards (thumbnail, status, deadline, pickup code, compact progress rail); past holds live under History; Messages is a real inbox with unread badges, thread preview, and in-page read/reply (including inquiry threads with no hold). New `GET /api/webstore/my/conversations/<token>/` returns a customer-scoped thread; `my/conversations/` adds last-message preview fields; hold payloads include `listing_image` + `listing_slug`.
- **Homepage featured items** — public `/` is now product-forward: who-we-are copy on the left and a wider Featured online panel on the right (one large card at a time; ← / → when there is more than one photographed available listing). The panel header is a single line — **Featured online** left, **Full store →** right — with no subtitle or update stamp. On production public hosts, Django stamps the intro + first card into `<!--PUBLIC_SHELL-->` before the SPA boots (60s cache).
- **Live store open status** — Visit strip on the homepage computes open/closed from America/Chicago hours (Sun closed; Sat evening → Monday), as real DOM text plus a decorative status dot.
- **Archive tier for Online Sales** — finished work now ages out of the staff queues instead of piling up forever. `Reservation` and `Conversation` gain `archived_at` / `archived_by` (migration `0013_archive_online_sales`); archiving is presentation-only, so it never changes a status, releases reserved stock, sends email, or hides anything from the customer's own view. Staff archive by hand from the hold drawer or the Messages panel (terminal holds and resolved threads only), and the new daily `archive_online_sales` command does the bulk by age. Reservation and conversation lists take `archived=0|1`; omitting it returns both, so search still reaches archived rows. Released and Messages panels gained Archived toggles, and `POST /reservations/<id>/archive|unarchive/` plus the conversation equivalents back them.
- **Abandoned-hold purge, opt-in** — `archive_online_sales --purge` deletes holds abandoned before the customer ever proved their email (released, no `verified` event, no confirmed `HoldConfirmation`, no customer message, no POS cart), plus their thread when it holds only system messages. Completed sales are never eligible at any age. Plain runs only report the eligible count; `--dry-run` writes nothing. Windows live in `apps/webstore/services/retention.py` and are settings-overridable — released holds and resolved threads archive at 30 days, purge at 30 days.
- **Unread is visible where the work is** — Customers Messages counts unread customer mail, and hold rows carry an unread chip plus a highlighted row, so a customer reply no longer hides behind a tab. Reservation payloads include `unread` from the hold's own thread.

### Removed

- **Whole-database wipe commands removed** - `reset_business_data`, `reset_buying_data`, and `create_test_auctions` are gone so production data cannot be erased in one line. Online Sales blank-slate remains `purge_online_sales` (DEBUG-gated; prod needs `--force-production --yes`). `seed_categories --clear` is also gone.

- **"Saved on this device" removed from Account** — the localStorage hold/message shortcut list was internal plumbing dressed up as a customer feature. Account already lists active holds and History; those device-local links are gone from the UI.
- **`.env.example` deleted** — exactly two env files remain, `.env` (local) and `.envprod` (Heroku mirror), and neither is committed. The file had decayed into an 18-line pointer covering 18 of ~107 keys, while several docs still cited it as the authoritative variable list. `.gitignore` now also blocks `.env.*` so no stray variant can be committed. The key list lives only in the **Environment Variables** table in `.ai/extended/development.md`.
- **Debug-token bypass removed** — customer APIs no longer return the raw magic-link token in any environment, and the "Continue with debug link" buttons are gone from the public Sign-in and Hold status pages. Confirming an email always means clicking the emailed link, so local testing exercises the real path. Affected account register, magic-link request, password reset, resend verification, hold create, and hold resend-verification.
- **Homepage clutter** — removed "Three simple steps", the standalone online-store green banner, fabricated testimonials, the single-item "In store now" spotlight, the blog teaser row (the nav and footer already link it), eyebrow labels, and the redundant "Plan your visit" / "Store details" buttons. Dead CSS for those blocks (`.hero`, `.frame`, `.how`, `.revs`, `.sell`) is gone too. Address remains in the visit strip and footer only; Google reviews link sits in the visit strip.
- **Surnames and staff names in public copy** — blog bylines are now "Bill / Owner" instead of "Bill Rollins / Founder & CEO" (`blog` migration `0002_author_first_name_only` updates existing posts), and no online-sales copy names a person. Pending-verification holds now read "Ask the front desk for help with an online hold", and hold-thread replies are attributed to "Eco-Thrift" rather than a raw author kind.

### Fixed

- **Needs action and Ready today could silently go empty as holds accumulated** — both tabs fetched one page of reservations and filtered in the browser, and Ready today ordered by `expires_at` ascending, so long-dead holds took the top of page one and pushed live work off it. Both now scope by status on the server (search deliberately spans every status so an old pickup code still finds its hold).
- **Emailed sign-in links reported "invalid or expired" on the first click** — the token was single-use and the public site spent it five times per click. `consumeToken` listed `user` in its dependency array, so a successful consume set `user`, gave the callback a new identity, and re-ran the `VerifyPage` effect that depends on it; StrictMode doubled each attempt in dev. One `200`, four `400`s, and the failures are what the customer saw. Consume now dedupes by token (rejections evicted so genuine retries still work) and reads `user` through a ref to stay identity-stable, and the verify page sends you to `/account` when a replayed token fails but its session is still valid.
- **Local Graph sends failed with `No module named 'msal'`** — `venv\Scripts\activate.bat` still pointed at `D:\Coding\…` from when the venv was built on another drive, so activation prepended a directory that does not exist and `python` fell through to system Python. The three relocated paths are corrected and `scripts/dev/dev.ps1` now launches Django by absolute `venv\Scripts\python.exe` instead of trusting activation, which also stops a stale venv from silently running the wrong interpreter.
- **Site header floated mid-viewport on every public page** — `.hdr` was pinned at `top: var(--util-height)` on the assumption that the "Under construction" banner sat above it, but that banner only renders when Online Sales is *off*. With the shop enabled the header stuck 52px down while content scrolled through the gap above and behind it. The header now sticks at `top: 0` and the notice banner is no longer sticky, removing the coupling. In-page sticky panels (product gallery, checkout summary) use a `--sticky-offset` derived from the header height instead of a hardcoded `96px`.

### Changed

- **No em dashes in UI copy** - staff dashboard, public site, and customer-facing emails/API messages use plain hyphens instead of `—` / `–`.
- **Staff customer API is service-ready** — customer payloads include `is_active` / `email_verified`; create assigns the Customer group; URL pk is the user id; delete soft-deactivates; `POST …/reactivate/` and `POST …/send-sign-in-link/` cover the common CS actions. Conversation list can filter by `customer` and search linked account names/emails.
- **Listing Studio sections share a baseline** — Details pairs with Shop preview and Photos with Facebook Page in two equal-height rows, so card bottoms line up on desktop. Preview shows the cover photo (or a dashed placeholder) and clamps the description so the side panels read evenly.
- **To list: quick Remove with confirm** — Waiting items get Remove (confirm → back to on shelf via `POST /api/webstore/work-queue/<id>/remove/`). Drafts get Remove (confirm → delete draft). Neither is a silent click.
- **Listings catalog table rebuilt** — Catalog rows now show a thumbnail, title + SKU/category, status, price, qty, **Facebook** (Posted / Not posted with last listed date; Posted links out when a URL exists), and glanceable Updated. Filters add All FB / Posted / Not posted (`fb_posted=0|1` on the listings API). Debounced search.
- **Customers Messages filters stay put** — toggling Needs reply / Has hold / etc. no longer blanks the panel into a loading screen. Conversations keep the previous page on screen (`keepPreviousData`), cache for 20s, and prefetch the other filter buckets so switches feel instant.
- **Customers unread badges no longer clip** — the Messages tab count and row unread pills were sheared by Tabs/DataGrid `overflow: hidden`. Tabs allow the badge to sit above the label, and unread counts render as a compact pill with overflow visible on the leading column.
- **Holds is mobile-first on phones** — below the `md` breakpoint (same cutover as the sidebar drawer), Needs / Ready / Completed / Released switch from DataGrid to field-app style card rows (large tap targets, status + pickup code up front, whole-row open). The hold detail opens as a bottom sheet with a grab handle and safe-area padding instead of a right drawer. Tabs scroll with shorter labels, Messages stacks list → thread with a back control (no side-by-side), and filter/search controls go full width. Desktop grids and the right drawer stay as they were.
- **Hold date columns are glanceable** — Requested, Expires, Released, and Completed show Today / Tomorrow / Yesterday (or a weekday) on the first line and the clock on the second, colored by urgency: Expires turns amber for today, blue for tomorrow, and red when overdue, with a short countdown on today's deadlines. Times use the America/Chicago store calendar.
- **Hold Status hover shows the full action timeline** — reservation list rows now include a compact `timeline` (event label, who, when, optional note). Hovering the Status chip on Needs action / Ready today / Released opens a panel with every step from request through pull, ready, complete, or release — so staff can see history without opening the drawer.
- **Hold drawer actions match the floor workflow** — Actions are split into Prepare (Pull item, Mark ready, Decline) and At pickup (Complete, Extend, Cancel, No-show). Steps that are already done disappear: Pull after confirmed, Mark ready after ready, Decline once pulling has started, and No-show only once the customer was expected. Buttons are large and color-coded inside a bordered Actions card. Timeline lists every event with a staff-facing label, who did it (customer / staff name / system), and the date/time.
- **Sidebar says when a customer is waiting** — the Customers nav row carries a count of threads awaiting a staff reply, so unanswered mail is visible from any page instead of two clicks deep. Counts come from `hooks/useNavBadgeCounts.ts` keyed by nav item id, so a new badge needs no navigation changes, and the query is gated on the Online Sales workspace being visible so staff who cannot open the page never poll it. The Customers Messages tab reads the same number: the paginated `count` of threads needing a reply, not a sum of page one, which silently undercounted past 25 threads.
- **Online Sales navigation trimmed to what exists** — dropped six catalog entries (`onlineSalesQueue`, `onlineSalesInbox`, `onlineSalesMarketing`, `onlineSalesSales`, `webStore`, `webOrders`) that pointed at routes which only redirect and appeared in no sidebar group. The redirects stay in `App.tsx` so old bookmarks keep working; the catalog is once again only links the sidebar shows. The Listings tab now lives in the URL (`?tab=tolist`) like the Holds page, so refresh, bookmark, and back all land where you were. `frontend/src/navigation/README.md` had drifted — it listed workspaces that were renamed and pages that had moved — and now matches the real layout.
- **Online Sales looks like the rest of the dashboard** — the area was assembled panel by panel, so each tab invented its own status chips, date format, filter controls, and grid chrome, and every grid trailed a paragraph of grey instructions. Presentation now lives in one place (`frontend/src/pages/online-sales/presentation.tsx`): hold, thread, and listing chips with counter-facing labels (`Needs pull`, `Pulling`, `Ready`, `Awaiting email`) instead of raw snake_case, one datetime format, shared borderless grid styling, and centered empty states that read as calm rather than broken. Filters are consistent — debounced search plus `ToggleButtonGroup` buckets rather than hand-rolled button rows — money uses `formatCurrency`, guidance moved into page subtitles and one caption per tab, Completed gained a summary card, Messages gained thread search and a structured read/reply pane, and the hold drawer gained a proper toolbar header with the pickup code as its own block. Listing Studio is organised into titled cards, its readiness warnings are a list, and Mark sold / Archive / Delete moved behind an overflow menu so nothing destructive sits beside Publish.
- **Local email sends for real** — `.env` now carries the `MS_GRAPH_*` block, so dev exercises the true verification flow through the `retail@ecothrift.us` mailbox while `ONLINE_SALES_PUBLIC_BASE_URL` keeps every emailed link pointed at `localhost:5174`. Set `MS_GRAPH_ENABLED=false` for console-only output. `msal` (already in `requirements.txt`) is required in the venv.
- **`walk_online_sales_demo`** — reads the magic-link token from `MagicLinkToken` and asserts the API does *not* return it, standing in for the customer clicking the emailed link.
- **Heroku env sync** — new `--check-drift` flag reports Config Vars present on Heroku but absent from `.envprod`. The sync only ever sets keys, never unsets, so vars added directly on Heroku were invisible. First finding: `VITE_API_URL` is set in production but read by nothing.
- **Customer History says Picked up / Ended** — filters and chips no longer say "Released"; declined, cancelled, and expired holds are **Ended**. History defaults to the last 90 days plus every picked-up hold, with older ended holds behind "Show older"; Messages keeps open and unread threads and folds settled ones away after 90 days. The History tab badge counts what the list actually shows.
- **Homepage restructure** — the first band is Intro + Featured online items side by side, then Visit, then Footer, so the page reads like a storefront instead of a brochure. The intro states plainly that most stock is on the retail floor and a handful of special items are online. Visit strip is compact (map + live hours + phone + directions + pickup note + reviews) and vertically centered in the band between the intro rule and the footer on taller viewports. Blog card excerpts clamp to two lines on `/blog`. "Sell to us" is deferred until real consignment terms exist.


## [2.68.0] — 2026-08-04

User-facing theme: **Reopen a released hold** — staff can put a cancelled, declined, or expired hold back in play without asking the customer to start over, and only when the item is genuinely still available.

Initiative: [`online_sales_mvp`](.ai/initiatives/online_sales_mvp.md).

### Added

- **Reopen action** — `POST /api/webstore/reservations/<id>/reopen/` returns a released hold to Approved. Requires an internal note, re-checks that the listing is published and has enough left, and re-reserves the quantity under lock. Refuses outright on completed sales, since inventory already moved.
- **Reopen lands on Approved, not Ready** — staff must pull the item and mark Ready again, so "Ready" keeps meaning the item is physically on the shelf.
- **Customer comms** — `send_hold_reopened` email plus a system message saying the hold is active again and not to come in until Ready. The `reopened` event shows on the customer timeline as "Hold reopened"; the internal note never does.
- **Dev tooling** — `manage.py purge_online_sales` clears all Online Sales records (dry-run by default, DEBUG-gated) and leaves inventory Items intact.

### Changed

- **Hold drawer** — shows Reopen for released holds, and surfaces the server's refusal verbatim so "only 0 available" is visible instead of a generic failure.
- **Prod pull script** — `0_pull_prod_to_local.bat` now rebuilds the `pg_trgm` extension and the two trigram search indexes that `DROP SCHEMA CASCADE` removes, then runs `migrate`.

### Fixed

- **Stale test assertion** — the confirm system-message test still expected the pre-v2.67 wording ("confirmed" rather than "approved").

## [2.67.0] — 2026-08-04

User-facing theme: **Hold clarity + consolidation** — customers see a plain-language timeline (Approved → Ready → Picked up) and when to come in; staff work holds from one page with notes and required decline/cancel reasons; Online Sales nav shrinks to Listings + Holds.

Initiative: [`online_sales_mvp`](.ai/initiatives/online_sales_mvp.md).

### Added

- **Hold vocabulary** — `hold_status.customer_view` maps DB statuses to stage / customer_status / headline / next_step / can_pickup / tone; public hold payload exposes timeline (staff notes filtered out).
- **Release reasons** — `Reservation.release_reason`; decline/cancel require a reason; shown to the customer and recorded on `ReservationEvent`.
- **Staff notes** — `POST /api/webstore/reservations/<id>/notes/` appends internal `kind=note` events (never public).
- **Emails** — `send_hold_ready` on stage; `send_hold_released` on decline/cancel/expire.
- **Public UI** — Hold status banner, step tracker, ready-to-pick-up callout, terminal reasons; Account/Checkout copy aligned.
- **Staff UI** — Shared `HoldDetailDrawer` (Approve / Mark Ready / reason dialog / notes); `/online-sales/holds` with Needs action / Ready today / Completed / Messages.

### Changed

- **Staff nav** — Online Sales is two items: Listings (Catalog + To list) and Holds. Redirects: `/online-sales` and `/marketing` → listings; `/inbox` → holds; `/sales` → holds?tab=completed; legacy admin web-orders → holds.
- **System messages** — Approved / Ready copy tells customers not to come until Ready.

## [2.66.0] — 2026-08-04

User-facing theme: **Sales log detail** — completed online holds get a real event timeline, a click-through drawer, and a usable grid (currency, range/search, totals, POS link).

Initiative: [`online_sales_mvp`](.ai/initiatives/online_sales_mvp.md).

### Added

- **Webstore / ReservationEvent** — Append-only hold history (requested → verified → confirmed → staged → extended → completed / declined / expired / cancelled), written fail-soft from reservation services; backfill from existing timestamps.
- **API** — `GET /api/webstore/reservations/<id>/detail/` (reservation + events + thread); `sales-log` supports `?days=` and `?search=` (cap 500).
- **Staff UI** — Sales log range filters, search, totals strip, formatted money, POS chip, row detail drawer (timeline, notes, messages, Open in Inbox).

### Changed

- **Sales log scope note** — Still read-only and no exports; fees/contribution columns (present since v2.62) plus a contribution totals strip are intentional vs the earlier “no contribution math” gap wording.

## [2.65.0] — 2026-08-04

User-facing theme: **Verified holds + optional-password customer accounts** — a hold or question reaches staff only after the email is proven; passwords stay optional.

Initiative: [`online_sales_mvp`](.ai/initiatives/online_sales_mvp.md) (**G8 revised**).

### Added

- **Accounts** — Magic-link purposes (`sign_in`, `verify_email`, `verify_hold`, `verify_thread`, `reset_password`); `CustomerProfile.email_verified_at`; customer lookup / register / set-password / reset-password / resend-verification; `has_password` + `email_verified` on `/api/auth/me/`.
- **Holds / questions** — `pending_verification` reservation status (stock reserved, staff-hidden) and conversation state; confirm-email + resend endpoints; 30-minute auto-release; unverified inquiry purge after 24h.
- **Public site** — Email-first sign-in (password, magic link, or create account); `/verify`; hold status “Confirm your email”; Account add-password / verify-email cards.

### Changed

- **G8** — Accounts remain optional, but a **verified email is mandatory** before a hold or question reaches staff. Signed-in verified customers skip the confirm step.
- **Scheduler (manual)** — Run `expire_online_holds` **every 10 minutes** (was hourly) so 30-minute pending holds cannot sit on reserved stock for up to ~90 minutes.

## [2.64.0] — 2026-07-31

User-facing theme: **Microsoft 365 Graph mailbox (dormant)** — two-way mail for Online Sales + Admin retail inbox; ships with `MS_GRAPH_ENABLED=false`.

Initiative: [`online_sales_mvp`](.ai/initiatives/online_sales_mvp.md). Setup: [`.ai/reference/online_sales_mvp/email_setup.md`](.ai/reference/online_sales_mvp/email_setup.md).

### Added

- **Mailbox / Graph client** — New `apps/mailbox/`: MSAL client-credentials, cached token, `GraphMailClient`, `GraphEmailBackend`, `check_ms_graph`, `sync_ms_mailbox`. Settings `MS_GRAPH_*` with kill switch.
- **Mailbox / models** — `MailMessage`, `MailSyncState`, `EmailTemplate` (seeded hold/reply starters). Outbound Online Sales mail stamps `X-Eco-Thread` + `[ETO-…]` subject marker; inbound classification (header → subject → sender → general).
- **Mailbox / staff UI** — Online Sales Inbox Messages tab template picker; Admin-only **Retail inbox** (`/admin/retail-inbox`) with list/read/reply via `RichTextEditor` email variant, auto signature, server-side HTML sanitize, Refresh now.
- **Docs** — Entra app + Exchange RBAC-for-Applications scope to `retail@` only (no org-wide Graph mail grant; no SPF change).

### Changed

- **Email** — When Graph is enabled, Django `EMAIL_BACKEND` routes existing webstore/password-reset senders through M365; when disabled, console fallback (unchanged local/dev behavior).

## [2.63.0] — 2026-07-31

User-facing theme: **Listing Studio polish + shared rich-text editor** — hand-entry ready; TipTap reusable across the dashboard.

Initiative: [`online_sales_mvp`](.ai/initiatives/online_sales_mvp.md).

### Added

- **Online Sales / Listing Studio** — Photo reorder and alt text; delete listing (blocked when active holds); manual Mark sold; work-queue dedupe (`existing_listing_id`); config-driven public preview URL (`public_base_url` on `/api/webstore/config/`).
- **Shared / RichTextEditor** — TipTap extracted to `frontend/src/components/common/RichTextEditor/` with `variant="blog" | "email"` and injectable `uploadImage`. Blog Studio consumes it unchanged.

### Fixed

- **Online Sales / publish gate** — PATCH/create cannot set `status=published` or `sold`; use dedicated `publish` / `mark-sold` actions so readiness is enforced.

### Removed

- **Legacy / WebStorePage** — Dead admin page removed; routes already redirected to Online Sales listings.

## [2.62.0] — 2026-07-31

User-facing theme: **Online Sales MVP (parked)** — staff workspace live; public shop/holds gated by `ONLINE_SALES_ENABLED=false` until owner flip.

Initiative: [`online_sales_mvp`](.ai/initiatives/online_sales_mvp.md).

### Added

- **Online Sales / staff workspace** — Slot C nav: Work queue, Listings, Inbox (holds + messages + ready-for-pickup), Sales. Listing Studio create/edit/publish. Legacy `/admin/web-store` and `/admin/web-orders` redirect.
- **Online Sales / public surface** — Shop, hold status, ask-about-item, hold list, gated by `GET /api/webstore/config/` (`ONLINE_SALES_ENABLED`). Hold status by token stays reachable when the flag is off.
- **Online Sales / Messages** — `Conversation` + `Message` models; staff Inbox Messages tab; public thread on hold page; `POST /api/webstore/threads/<token>/messages/` and `/read/`.
- **Online Sales / system email** — Sign-in link, hold confirmed, you have a reply (From `Eco-Thrift <retail@ecothrift.us>`). Console backend locally; M365 Graph planned for two-way mail.
- **Online Sales / customer accounts** — Magic-link (`ONLINE_SALES_ACCOUNTS_ENABLED`), `Customer` role, `/account` My requests / My messages, guest claim by email.
- **Online Sales / ops commands** — `expire_online_holds` (confirmed/ready + 48h untriaged requests), `seed_online_sales_hours`, `seed_online_sales_demo`, `check_email_config`, `walk_online_sales_demo`.
- **Online Sales / settings** — `ONLINE_SALES_INQUIRIES_ENABLED`, `ONLINE_SALES_ACCOUNTS_ENABLED`, `ONLINE_SALES_REQUEST_TRIAGE_HOURS`, `ONLINE_SALES_PUBLIC_BASE_URL`, `ONLINE_SALES_EMAIL_*`.

### Fixed

- **Accounts / forgot-password** — Reset token no longer returned when `DEBUG=False` (was a staff account-takeover path).
- **Accounts / refresh cookie** — `secure=not DEBUG`; login and forgot-password throttles.
- **Online Sales / kill switch** — Public catalog and hold create return 410 when the flag is off.
- **Online Sales / unread** — GET hold status no longer clears `customer_unread` (explicit mark-read POST).
- **Online Sales / pickup tab** — Ready-for-pickup filter is day-scoped (`isTodaysPickupRow`).
- **Online Sales / holds** — Idempotency scoped to active + matching email; cache-backed hold/message rate limits.

### Changed

- **Public site copy** — Hold-list language; reserved badge; policy copy guard test.
- **Auth** — Staff routes reject `Customer` role.

### Documentation

- `.ai/reference/online_sales_mvp/` — overnight log, audits, email setup, staff SOP draft, demo script, self-review.
- Heroku Scheduler: hourly `expire_online_holds` (see `.ai/extended/development.md`).

## [2.61.0] — 2026-07-29

User-facing theme: **Orders summary strip + dashboard polish** — full table metrics on the PO cards, uniform department grids, QA wizard crash fix.

Initiative: [`retail_qa_submission_reliability`](.ai/initiatives/_archived/_completed/retail_qa_submission_reliability.md).

### Added

- **Inventory / Orders summary** — Seven uniform two-line KPI cards: Trucks in Transit (shipped count + cost), Items (+ pallets), Cost/EST REC, Retail/PRC, Priced/MFT, Sold/7d, Profit/ACT REC. `GET /orders/summary/` adds `in_transit_count`, `in_transit_cost`, `pallet_count`, `sold_last_week`, `priced_retail`.

### Fixed

- **POS / Quality Audit wizard** — Opening an audit no longer blanks the page (`useBlocker` requires a data router; app uses `BrowserRouter`). Leave guards stay on Exit confirm + `beforeunload`.
- **Dashboard / department grids** — Scroller shows exactly two week rows (same footprint as before); extra weeks scroll underneath and snap back to the top on leave.

### Changed

- **Dashboard / department cards** — Removed per-card status captions; fixed metrics band and grid geometry so dividers and week cells align; only font size flexes for longer values.
- **Inventory / Orders ratios** — EST REC / ACT REC use recovery bands (&lt;100 dark red → 150 → 200 dark green → 250+ bright green). MFT keeps the break-even-at-100 scale. Column hover tooltips kept only on Order # and Description.

## [2.60.0] — 2026-07-29

User-facing theme: **Retail QA reliability + dashboard deep links** — stranded audits recovered, drafts resumable, 8-week department grids, mobile dashboard overhaul.

Initiative: [`retail_qa_submission_reliability`](.ai/initiatives/_archived/_completed/retail_qa_submission_reliability.md).

### Added

- **Dashboard / Retail QA deep links** — Day cells with submitted audits open that audit (Manager+); multi-audit days offer a picker. Metrics payload adds `retail_audit_ids` and `retail.form_slug`.
- **Dashboard / 8-week department grids** — All four department cards load 8 weeks of history in a fixed-height scroll area (`GET /api/pos/dashboard/metrics/?weeks=`, default 8, clamped 2–12).
- **POS / `finalize_stranded_qa_audits`** — Management command to finalize complete draft audits (dry-run default; `--apply`, `--ids`, `--database`).

### Fixed

- **POS / Retail QA submission** — Drafts are visible and resumable on the Quality Audit hub; the wizard autosaves, persists on section jumps, pins Submit in the sticky footer, and warns before leaving a fully answered but unsubmitted audit. Untouched photo/chips checks no longer auto-answer. Week audit counter includes off-schedule days. Plus/minus grade bands so goals like `B+` are achievable.
- **Dashboard / mobile** — Department grids stay inline on phones with readable fonts and 44px touch targets; weekly sales book uses the accordion list through 900px; sales chart no longer forces horizontal overflow; department cards go 2-up until `lg`.

### Changed

- **Inventory / Orders list** — Two-line cells with named ratios: Order # adds vendor · condition (Cond column removed), Cost adds **EST REC** (priced ÷ cost), Retail adds **PRC** (priced $ vs manifested retail), Priced adds **MFT** (listing retail on priced items vs manifested retail), Profit adds **ACT REC** (sold ÷ cost, recovery banked so far), Items adds pallet count, Sold adds last-7-day revenue. The three 100%-is-break-even ratios (EST REC, MFT, ACT REC) share one color scale (&lt;75/85/90/95/100 → bright green over 100%); PRC stays neutral. Money primaries read as a progression — cost dark red, retail near-black, priced dark green, sold lighter green. Zero-value secondary lines are suppressed. Order # is abbreviated to its first and last dash-delimited segments (`TRGET-ORD-G511` → `TRGET…G511`, or first 3 / last 4 characters when undashed) with the full value on hover. `page-metrics` adds `sold_last_week` and `priced_retail`.
- **Inventory / Orders list layout** — Column widths are budgeted from worst-case content with tabular numerals; Description is the only flex column so money columns stay pinned right, and a `ResizeObserver` on the grid drops Priced → Sold → Retail → Profit → Cost only when the measured width cannot fit them (replaces viewport breakpoints, which ignored the sidebar).
- **Dev scripts** — `scripts/dev/` is three starters: `start_dashboard.bat`, `start_mobile_dashboard.bat`, `start_website.bat`. Removed `start_mobile_vite.bat`, `kill_servers.bat`, `seed_delivery_test_dataset.bat`, `reset_intake_test_env.bat`.
- **POS / QualityAudit** — `updated_at` field (migration `pos.0025`); draft DELETE allowed; list `limit` query param.

## [2.59.1] — 2026-07-28

User-facing theme: **Delivery Desk run-sync safety** — assign-day blocked when freight is loaded or en route; restore re-queues the archived stop.

Initiative: [`delivery_mobile_operations_completion`](.ai/initiatives/_archived/_completed/delivery_mobile_operations_completion.md).

### Fixed

- **POS / assign-day guard** — `POST /deliveries/{id}/assign-day/` refuses to move a delivery to another day once its stop is loaded or its run is en route (400 `ASSIGN_DAY_BLOCKED`), matching the reschedule guard; the job is no longer re-dated before the check.
- **POS / restore after archive** — Restoring an archived delivery re-queues the run stop that archive failed (`sync_job_onto_open_run(..., requeue_inactive=True)`), so it reappears on the live route instead of only looking scheduled on the Desk.

## [2.59.0] — 2026-07-28

User-facing theme: **Delivery Desk production add/adjust** — create from past sale, day-detail adjust/cancel, real route maps, change history, shared Delivery tokens.

Initiative: [`delivery_mobile_operations_completion`](.ai/initiatives/_archived/_completed/delivery_mobile_operations_completion.md) Phase 5B–5C (function-first, then unification).

### Added

- **POS / Desk Add delivery** — Mounted `AddDeliveryDialog` on Desk Total and Day detail; past-sale create via audited `POST /deliveries/` with `cart_id` / `cart_line_ids`.
- **POS / Desk adjust** — Day detail planning rows open `DeliveryDetailsModal` for notes, contact, append-address, reschedule, run-aware cancel, and manager item add/remove (`POST /deliveries/{id}/items/`, `…/items/{itemId}/remove/`).
- **POS / Desk day create + edit** — `DeskDayDialog` for date, window, crew, driver, notes, and planning disposition from Days list and Day detail.
- **POS / change history** — `GET /delivery-days/{id}/history/` and `GET /deliveries/{id}/history/` serialize `DeliveryChangeEvent` into a human-readable timeline (`DeliveryHistoryPanel`) on Desk Day detail and the details modal.
- **POS / real route map** — Routes API `encodedPolyline` persisted in `run.route_summary` and rendered as a cached server-side Static Map (`GET /delivery-days/{id}/route-map/`, `delivery_route_map.py`) on Desk live monitor, Field day preview, and the Field Routes header; the decorative MiniMap is gone.
- **POS / upload progress** — Byte-level photo upload progress (axios `onUploadProgress`) drives the run busy bar and the evidence button ring.
- **POS / shared Delivery theme** — `frontend/src/theme/deliveryTheme.ts` with phone/desktop density; Field re-exports from it.

### Changed

- **POS / assign-day + archive** — Sync onto open runs (`sync_job_onto_open_run` / `cancel_job_with_run_sync`); Desk Day detail uses card planning rows instead of a bare jobs table.
- **POS / Desk chrome** — Days, Total, and live monitor restyled onto shared Delivery tokens.
- **POS / Field step sync** — The run only auto-follows the server phase when the driver is already at the live edge; stepping back keeps position and offers a “Live: …” jump chip (`resolveUiStepSync`).
- **POS / Field stop card** — Primary action pinned outside the card scroll area; stop selection freezes while a mutation is in flight; Call shows a parsed phone extension.
- **POS / SignaturePad** — Rotation and resize letterbox existing ink instead of stretching it.

### Fixed

- **POS / stale cart tests** — `test_cart_totals`, `test_cart_add_item_audit`, and `test_cart_add_resale_copy` create Items through `Product` (the `Item.title` field is long gone); `test_dashboard_metrics` no longer future-dates audits or collides with the migration-seeded retail goal. `apps.pos` is green again (176 tests).

### Removed

- **POS / legacy driver wizard** — `DeliveryDayBoard`, `DeliveryDayCard`, `DeliveryCardPhaseActions`, their orphaned `usePOS` hooks, and 16 unused delivery API clients.

## [2.58.0] — 2026-07-28

User-facing theme: **Delivery Field polish** — hold-to-complete, off-route membership, camera-first reseal, compact Routes, device-path fixes, honest test-data scoping.

Initiative: [`delivery_mobile_operations_completion`](.ai/initiatives/_archived/_completed/delivery_mobile_operations_completion.md) Phase 4A–4C.

### Added

- **POS / camera-first seal** — Seal/Reseal opens the camera when the seal-window photo is missing; reopen truck requires a fresh seal photo (`truck_reopened_at`).
- **POS / off-route membership** — Confirmed stops can leave and re-enter the route via drag-and-drop or one-touch toggle (`excluded_unconfirmed_at`); serialize `off_route` / `off_route_reason`.
- **POS / hold-to-complete** — Press-and-hold stop completion that does not fight card swipe paging (`FieldHoldToComplete`); window-level release cancel + pending guard.
- **POS / evidence-in-buttons** — Proof, signature, and issue thumbnails live inside their capture buttons (tap thumb → viewer; rest of button retakes).
- **POS / zig-zag seed** — Scenario v6: five Omaha Today stops, one item each, intentionally suboptimal order for Optimize demos.

### Changed

- **POS / Field Routes UI** — Compact one-line expandable ETA header; footer icon row (Optimize / Maps / Add N); Undo snackbar after reorder (replaces Restore optimized order); collapsible Off-route section; compact row density.
- **POS / stop completion** — `complete_stop` stamps `delivered_at` when unset; Field no longer requires a separate “Items handed to customer” tap.
- **POS / test-data lists** — Desk/Field list queries send `include_test=1` only in Vite `DEV` builds so production never asks for QA rows.
- **POS / Routes API** — Omit past `departureTime` (INVALID_ARGUMENT); conditional optimized-waypoint field mask.
- **POS / Field safe area** — `viewport-fit=cover` + run shell `100dvh`; bottom inset only on the step rail so iPhone home indicator no longer overlaps chrome.
- **POS / Field pager taps** — Call/Text/Navigate no longer lose the first tap to a 10px swipe lock; only past the swipe dead zone suppresses the click.
- **POS / Field outbox** — Single-flight drain; also drains on focus/visibility; retake of the same file works; hold label says “Proof uploading…” when evidence is queued.
- **POS / SignaturePad** — Mid-stroke iOS toolbar resize no longer wipes ink; save guard; single-pointer drawing.
- **POS / barcode scanner** — Camera restarts after app backgrounding; Type SKU stops the camera LED.
- **POS / Call/Text** — Disabled with “No phone” when the stop has no digits; iPadOS desktop Safari uses the iOS SMS `&body=` separator.

### Removed

- **POS / Field chrome** — Unused `FieldSlideToComplete`, `FieldStageHeader`, and `FieldBottomShortcuts` (step rail + `FieldListBottomNav` own chrome).

## [2.57.0] — 2026-07-24

User-facing theme: **Delivery Phase 3** — Google Routes API optimization/ETAs, configurable unload time, Field route/evidence polish, Desk route monitor, legacy board retired.

Initiative: [`delivery_mobile_operations_completion`](.ai/initiatives/_archived/_completed/delivery_mobile_operations_completion.md).

### Added

- **POS / Routes API** — `computeRoutes` + `computeRouteMatrix` replace Directions/Distance Matrix; traffic-aware ETAs, honest `provider` / `fallback_reason`, optimized-order snapshot.
- **POS / unload setting** — `AppSetting` `delivery_service_minutes_per_stop` (default 20) on Admin → Assumptions; ETA totals = drive + unload × stops.
- **POS / Field Routes** — Depart/finish/total header, per-stop ETA + drive, always-available Optimize, late-confirm insert support.
- **POS / Field evidence** — Signature PNG + outbox, proof/issue capture + viewer/replace, iOS/Android SMS templates with ETA.
- **POS / Desk live monitor** — Route/ETA panel, pending media, exception list, completed evidence (signatures/overrides/return issues), manager Optimize.
- **POS / manager force-finish** — Available in Field Finish after return-to-store (reconcile may still be forced with reason).

### Changed

- **POS / insert preview** — One route-matrix call + cheapest-insertion math (no N+2 provider loop).
- **POS / ETA refresh** — Hold/release recalculate remaining ETAs.
- **POS / legacy board** — `/pos/deliveries/legacy` redirects to Desk/Field entry; unmounted Field stage shell removed.

## [2.56.2] — 2026-07-22

User-facing theme: **Field list bottom nav** — Days / Deliveries / Test as a fixed button bar; shared Include [TEST] across Desk and Field.

Initiative: [`delivery_mobile_operations_completion`](.ai/initiatives/_archived/_completed/delivery_mobile_operations_completion.md).

### Added

- **POS / Field list bottom bar** — Fixed Days · Deliveries · Test navigation (icons + depressed selected state), matching open-day shortcut chrome; hidden on day-detail/run shell so operational shortcuts stay sole bottom bar.

### Changed

- **POS / Include [TEST]** — One shared preference (localStorage) for Desk and Field; Field Total Deliveries respects it; Desk page switches removed in favor of the compact shared control (Field uses the bottom-bar Test action).

## [2.56.1] — 2026-07-22

User-facing theme: **Field chrome** — viewport Desk/Field, compact Days/Deliveries swap, Start Today unblocked.

Initiative: [`delivery_mobile_operations_completion`](.ai/initiatives/_archived/_completed/delivery_mobile_operations_completion.md).

### Changed

- **POS / experience routing** — Mobile → Field, desktop → Desk from viewport only; Desk/Field toggle removed.
- **POS / Field chrome** — Dropped wasteful “Delivery Field” headers; Days ↔ Deliveries is a one-tap top-strip swap.
- **POS / Start Today** — Removed stale Phase‑1 “use legacy until Phase 2” banner; Start Today is the normal Field path again.

## [2.56.0] — 2026-07-22

User-facing theme: **Delivery Phase 2** — full-day Field workflow (contact → load → truck → route → drive → return) plus Desk live monitor.

Initiative: [`delivery_mobile_operations_completion`](.ai/initiatives/_archived/_completed/delivery_mobile_operations_completion.md).

### Added

- **POS / contact truth** — Separate contact attempts (`call_placed` / `composer_opened` / `text_marked_sent`) from stop dispositions; explicit unconfirmed exclusion; legacy `/call/` remains an adapter (`pos.0023`).
- **POS / item execution** — Runtime `DeliveryRunStopItem` snapshots on run start/sync; quantity-aware scans with `client_scan_id`; audited skip/load/photo-exception; `load_item` attachments scoped by `stop_item_id`.
- **POS / workflow gates** — Phase order calls → load → truck → route → active → return; truck closeout; manager departure override; stale `route_revision` → 409; `assert_run_action` on phase/departure transitions.
- **POS / day-scoped run API** — `GET /api/pos/delivery-days/{id}/run/` with contact/load/truck/current-stop monitor aggregates (keeps `start-run/`).
- **POS / Field shell** — Mobile Start Today, sticky timer, stage router, bottom shortcuts (Unconfirmed/Route/Navigate/Current), dirty/outbox guard; stages for contact, load, truck, route, drive/deliver, return.
- **POS / Desk live monitor** — Read-only polling monitor on Desk day detail (no driver wizard).
- **Ops / active-run seed** — `seed_delivery_test_dataset --with-active-run --stage …`; `show` reports contact/load state.

### Changed

- **POS / Field cutover** — Start Today is the normal Field path; `/pos/deliveries/legacy` remains one-release deprecated escape hatch.
- **POS / loading rules** — Candidates may load while replies are pending; departure still requires confirmed/rescheduled/cancelled/excluded resolution plus item+truck evidence (or manager override).

## [2.55.0] — 2026-07-22

User-facing theme: **Delivery Phase 1** — canonical Days + Total Deliveries, separate Desk/Field shells, and production-safe dummy datasets.

Initiative: [`delivery_mobile_operations_completion`](.ai/initiatives/_archived/_completed/delivery_mobile_operations_completion.md).

### Added

- **POS / DeliveryDay domain** — In-place rename of availability → `DeliveryDay` (same table/IDs), normalized job items, stop-item snapshots, quantity-aware scans, change audit, and named `DeliveryTestDataset` ownership (`pos.0020`–`pos.0022`).
- **POS / Days + Deliveries APIs** — Paginated `GET/POST /api/pos/delivery-days/` and `/api/pos/deliveries/` with search, archive/restore, item add/remove, and audited mutations. Legacy `/delivery-availabilities/` and `/delivery-jobs/` remain as compatibility adapters.
- **POS / dummy-data loop** — `seed_delivery_test_dataset`, `show_delivery_test_dataset`, `reset_delivery_test_dataset` (dry-run default; production requires `--allow-production --confirm-dataset KEY --execute`).
- **POS / Delivery Desk + Field** — Separate inactive experiences under `/pos/deliveries/desk/*` and `/pos/deliveries/field/*` (Days + Total Deliveries). Entry redirect at `/pos/deliveries` remembers Desk/Field preference.
- **Ops / migration preflight** — `report_delivery_migration_conflicts` for duplicate dates/runs and related blockers before constraint rollout.

### Changed

- **POS / delivery correctness** — Structured cart-line lineage on board-created jobs; authoritative item quantities; manager-only proof override; completed-day start blocked; safer boolean parsing; successful photo uploads clear the IndexedDB outbox immediately.
- **POS / Deliveries navigation** — Active unified board moved to `/pos/deliveries/legacy` for QA; new Desk/Field pages do not expose Start Today (Phase 2).

## [2.54.0] — 2026-07-22

User-facing theme: **Receiving photo thumbnails, required-photo overrides, and reusable image/CSV viewers**.

Initiative: outside initiatives hotfix (Receiving media performance + manifest preview).

### Added

- **Inventory / Receiving photo variants** — Uploads store a 2048px high-res JPEG plus a 480px thumbnail (target ≤100 KB). UI loads thumbnails by default; click opens full-res in shared **`ImageViewerDialog`**. Migration `inventory.0082`; idempotent backfill `backfill_receiving_photo_thumbnails`.
- **Inventory / Receiving complete photo guard** — Complete requires BOL + truck + four sides per pallet, or one audited per-slot reason via `photo_overrides[]` (`ReceivingPhotoOverride`). Desktop/mobile use **`ReceivingCompleteDialog`**.
- **Shared file viewers** — App-wide **`ImageViewerDialog`** / **`CsvViewerDialog`**; order wrapper **`PurchaseOrderManifestDialog`** on Order detail, Preprocessing, and Processing header.
- **Inventory / manifest preview + download** — `GET …/manifest-preview/` (stored ≤10 rows) and authenticated `GET …/manifest-download/` blob stream.

### Changed

- **Inventory / Receiving + Processing floor pickers** — Shared status set + milestone sort; vendor glyph badge colors encode receiving/processing status.

## [2.53.0] — 2026-07-22

User-facing theme: **Orders profitability dashboard + Retail QA scheduled goals with gold celebration**.

Initiative: outside initiatives hotfix (Orders list redesign follow-on; Retail QA goal schedule).

### Added

- **Admin / Quality Audit history** — Hub lists **all submitted audits** (table on desktop, cards on phone); click **Review** to open a read-only walkthrough of sections + final grade. Submitted list ordered by newest `submitted_at`.
- **Dashboard / Retail QA goals + week grid** — Superusers configure required weekdays, audits per selected day, and minimum letter grade. Daily cells show last grade + count progress; a day succeeds only when **count is met and that day's last submitted grade meets the minimum**. Successful cells turn gold; once every scheduled day in the week succeeds, the full card turns gold with **“Hurray — weekly goal hit!”** (`DashboardDepartmentGoal.schedule`, migration `pos.0019`). Week score remains the **last submitted** grade by `submitted_at` — never average or highest.
- **Inventory / Orders dashboard profitability** — Top strip shows **Cost / Retail / Priced / Sold / Profit**; row selection recalculates the strip; `GET /orders/summary/?ids=` and `GET /orders/page-metrics/?ids=` return authoritative aggregates (shelf history for Priced; completed-cart net of discounts for Sold; Profit = Sold − Cost).

### Changed

- **Inventory / order pickers** — Processing + Receiving dropdowns share one card layout (vendor glyph, bold order #, description, most-relevant date as `DEL · Nov 22, 2026`). Lists sort by delivered → shipped → paid → ordered → id (nulls first); Receiving `for-receiving` uses the same sort; list API exposes `paid_date` / `shipped_date`.
- **Inventory / Orders list (`/inventory/orders`)** — Server-paginated DataGrid with Status, Order #, Description, Dates, Condition, Items, Cost/Retail/Priced/Sold/Profit; no empty leading column or vendor column; URL-backed search/filters (status buckets, condition, date type/range, item count) with active chips. Quick **90–60** (delivered 90–60 days ago), **Last 60** (ordered in last 60 days), **Select visible** (current page), and **Older orders** toggle (default hides POs with no milestone in ~6 months via `include_older=0`). Milestone sort is delivered → shipped → paid → ordered **desc with nulls first**.

## [2.52.0] — 2026-07-21

User-facing theme: **Unified Delivery Day Board** — one persistent board for the full driver day (calls → route → load → drive → return).

Initiative: outside initiatives hotfix (follow-on to [`pos_discount_and_delivery`](.ai/initiatives/_archived/_completed/pos_discount_and_delivery.md)).

### Added

- **POS / unified Delivery Day Board** — One persistent Day Board (no Board vs Driver / wizard split). Same delivery cards stay visible; stage adds inline actions (calls → route → load → drive → return → complete). Card click opens a mobile-first details modal (full-screen on phone, centered dialog on desktop). Run-only timer (not payroll). Guarded stage transitions, report-issue, audited pre-load reschedule (`rescheduled` stop), address ETA recalc, event history (`pos.0014`–`pos.0018`).
- **POS / Add delivery from board** — Manager **Add delivery** modal: pick items from a past POS sale, append inventory SKU/title, or free-text describe; contact + schedule (or schedule later). `POST /api/pos/delivery-jobs/` (no fee line required; syncs onto an open day run).

### Changed

- **POS / Google Maps route** — store return leg + Directions optimize/ETA planning for confirmed stops only (`POST /api/pos/delivery-runs/…`). After day start, route/open-map uses persisted run order; job-address preview only before start.
- **POS / delivery completion** — open-run completion must use stop complete/override (job PATCH `completed` blocked while stop incomplete).
- **POS / delivery card + details layout** — phone gets more room (stacked on mobile; wider field / desktop meta column); Day Board cards use a desktop contact column; details/Add dialogs stay full-screen on phone only.

### Fixed

- **POS / delivery item counts** — Day Board “Items N left” now follows linked sale-line quantities instead of a stale `item_count` from checkout (e.g. one washer showed as 2 left).

## [2.51.0] — 2026-07-21

User-facing theme: **POS deliveries can sell without a date** — schedule later on the Deliveries board with customer text + notes.

Initiative: outside initiatives hotfix (follow-on to [`pos_discount_and_delivery`](.ai/initiatives/_archived/_completed/pos_discount_and_delivery.md)).

### Added

- **POS / schedule later** — terminal **Schedule later (no date)** books the fee without `availability_id`; creates `DeliveryJob` with status `needs_scheduling` (`POST …/add-delivery/`, migration `pos.0013`).
- **POS / delivery notes** — notes on add/edit delivery and on the Deliveries board (`DeliveryJob.notes`).
- **POS / schedule-from-board** — Deliveries warning for unscheduled jobs; Schedule dialog assigns a date; response includes copyable `customer_schedule_message` (“Your delivery has now been scheduled for …”).
- **POS / unscheduled cashier prompt** — after schedule-later add, remind cashier: Saturdays, customer must be home, signature / drop-off rules.

### Changed

- **POS / delivery jobs list** — `needs_scheduling` jobs stay visible alongside date-filtered scheduled work.

## [2.50.0] — 2026-07-21

User-facing theme: **POS discount + delivery scheduling board.** TARS Studio remains available (initiative parked). Online Sales code retained but **disabled** for this release.

Initiatives: [`pos_discount_and_delivery`](.ai/initiatives/_archived/_completed/pos_discount_and_delivery.md) (completed). Parked: [`online_sales_workspace`](.ai/initiatives/_archived/_pending/online_sales_workspace.md); [`tars_full_instruction_wizard_guidance`](.ai/initiatives/_archived/_pending/tars_full_instruction_wizard_guidance.md).

### Added

- **POS / discount + delivery** — terminal **Discount / store credit** (cart or per-line) and **Delivery** (`$50` ≤5 mi / `$75` 5–10 mi) with name, phone, address, Apt?/Unit #, **cart-line multi-select for items**, **scheduled delivery date** (`add-discount`, `add-delivery`; `CartLine.line_kind` + `meta`). Address lookup auto-quotes distance to Eco-Thrift (`/pos/delivery/address-suggest/`) and selects the fee tier (or blocks if over 10 mi).
- **POS / deliveries board** — Cashier **Deliveries** (`/pos/deliveries`): list jobs by date; managers set **available dates** (date, times, who, 1/2-person crew) with booked delivery/item counts (`DeliveryAvailability` / `DeliveryJob`, `pos.0011`); **Open Google Maps route** for a day’s scheduled stops.
- **POS / printables** — Cashier **Printables** hub + browser-print HTML: bilingual appliance warranty/delivery policy, sell log, Saturday delivery driver log (`/pos/printables`, `frontend/public/pos/*.html`).
- **TARS / standalone Studio (available, initiative parked)** — `/restoration/tars` full-screen staff work app (new tab): one header, Inbox / one-item Bench / Pending, Item State, focused actions, Restoration log. Feature work resumes after this release.
- **TARS / durable restoration history** — `RestorationTimelineEvent` preserves attributed valuations, assessments, tests, estimates, decisions, parts, performed work, timers, holds, returns, and disposition (`inventory.0081`).
- **Restorations / valuation requests** — `POST …/request-valuation/`; `valuation_pending` badge + request list on Restorations TO.
- **Online Sales (code retained, disabled)** — Listing Studio / holds / POS guard remain in repo; `ONLINE_SALES_ENABLED` defaults **false**; staff `/online-sales/*` redirects to dashboard; public Shop/holds hidden; `POST /api/webstore/holds/` returns 410 `HOLDS_DISABLED`.

### Changed

- **TARS / incomplete grades** — bench check-in allowed when `needs_setup`; Done still blocked until all grade values are complete.
- **TARS / stop-outs** — no Stops step; unanswered stop-outs treated as clear; only explicit blocked responses interrupt commit.
- **TARS / labor + bench ownership** — one explicit technician-owned Bench item at a time; state-changing work auto-starts labor; header Pause / Resume; HR breaks/clock-out pause server-side; five idle minutes trigger Yes/No with durable idle-time correction.
- **POS / delivery items** — “What is being delivered” is a cart-line multi-select; dialog opens with **no lines selected**.

### Fixed

- **POS / terminal cart** — cart panel fills leftover viewport with a dedicated line list scrollbar; subtotal/tax/total stay pinned at the bottom; after add / qty bump / manual / resale / line edit, the affected line scrolls into view (`TerminalPage`). QA SKUs: [`.ai/reference/pos_terminal_cart_scroll/testing_skus.md`](.ai/reference/pos_terminal_cart_scroll/testing_skus.md).
- **POS / action tiles** — Pink tag, Discount, and Delivery use square action tiles (icon + label) instead of plain outlined buttons.
- **TARS / tests** — Processing check-in with incomplete grades expects `needs_setup`; grade-scale list seeds deterministically under `--keepdb`.

### Documentation

- **Online Sales parked** — contract remains in [`.ai/reference/online_sales_workspace/phase_0_contract.md`](.ai/reference/online_sales_workspace/phase_0_contract.md); initiative under `_archived/_pending/`.
- **POS / terminal cart scroll QA** — seeded `POSTEST##` items + scenarios in [`.ai/reference/pos_terminal_cart_scroll/`](.ai/reference/pos_terminal_cart_scroll/README.md); `seed_pos_terminal_test_items`.
- **TARS / standalone Studio contract** — [`.ai/reference/TARS Restoration Processing App/standalone_studio_contract.md`](.ai/reference/TARS%20Restoration%20Processing%20App/standalone_studio_contract.md); initiative parked under `_archived/_pending/`.

---

## [2.49.0] — 2026-07-13

User-facing theme: **Processing Restorations hub (TO/FROM) plus TARS guided-decision MVP; Wizard UX A+ is next.**

Initiative: [`.ai/initiatives/tars_full_instruction_wizard_guidance.md`](.ai/initiatives/tars_full_instruction_wizard_guidance.md).

### Added

- **Processing / Restorations hub** — `/inventory/restorations` replaces Restoration Returns: **TO** setup (grade scale/values + handoff after dispatch) and **FROM** desk (one loud list for Worked + Untouched with rich decision panel). Processing restoration check-in creates the job and navigates to TO setup with Back.
- **Restoration / Guided decision** — `/restoration/tars` now guides and autosaves Processing handoff review, mandatory stop-outs, condition/completeness, structured tests and unknowns, viable grade/sale-state paths, authoritative contribution-per-labor-minute comparisons, recommendation, and the selected grade/action/reason.
- **Processing / Restoration handoff** — sending an item to Restoration records explicit tested status plus optional condition evidence, unknowns, and quick-test results; the handoff remains read-only in TARS and survives split/requeue independently of Mike's mutable work session.

### Changed

- **Processing / restoration dispatch** — grade values are no longer required at check-in; incomplete jobs stay `needs_setup` until Restorations TO setup (TARS bench check-in still blocked).
- **Restoration / returns list** — includes untouched returns and desk summary fields (`from_family`, `work_verbs`, `unit_kind`, `sale_state`, `decision_reason`); mark-handled accepts untouched.
- **Nav** — Processing **Restorations** replaces **Restoration Returns**; Restoration workspace drops orphaned Queue nav (TARS Studio Inbox remains).
- **Restoration / completion guardrails** — selected decisions remain synchronized with the existing grade/parts/Done lifecycle. Ordinary missing evidence requires an identified override reason; mandatory legal/prohibited/handling/truthful-disclosure stop-outs cannot be cleared by the economic score.

### Documentation

- Initiative next gate: **Phase 1.5 Decision Wizard UX A+** (owner graded current wizard D/F); Phase 2 catalogs blocked until that pass unless reordered.

---

## [2.48.3] — 2026-07-20

User-facing theme: **Blank-retail rows get AI MSRP estimates; review can filter and fill missing prices; processing opens paid/shipped orders.**

### Added

- **Inventory / AI cleanup** — when manifest `unit_retail` is blank, the model may output `est_retail` (MSRP claim); staging `unit_retail` is filled and the leashed scaler formula still prices the row (`apps/inventory/services/ai_cleanup.py`).
- **Preprocessing review** — **Missing price** chip filter and **Set missing** bulk fill for unpriced filtered rows (`PreprocessingReviewTable`).

### Fixed

- **Inventory / undo AI cleanup** — rewind clears AI-filled staging retail back to manifest blank (and manifest-less rows tagged with `ai_status.pricing.est_retail`) before wiping `ai_status`.
- **Processing workspace** — PO picker and entry redirect include **paid** and **shipped** (staff often prep before the order is marked delivered).

---

## [2.48.2] — 2026-07-09

User-facing theme: **Replacing a Label Studio background no longer reverts to the previous image after Save.**

### Fixed

- **Label Studio / background replace** — media proxy uses `Cache-Control: no-store` and clients fetch with `?v=<s3_file_id>` so a new upload is not served from a cached response for the stable `…/media/background/` path.

---

## [2.48.1] — 2026-07-09

User-facing theme: **Label Studio backgrounds load on production; Settings shows print-server 1.4.1.**

### Fixed

- **Label Studio / media proxy** — staff `GET …/media/{background|pdf_file}/` always streams bytes through Django instead of 302 to presigned S3, so authenticated axios `arraybuffer` fetches work on `dash.ecothrift.us` (cross-origin S3 bodies were blocked). Fixes blank backgrounds and PDF print after save/reload.
- **Print server release on prod** — registered **1.4.1** in Heroku Postgres (`publish_printserver`); Settings download link was still **1.2.38** because `distribute.py` only writes the local DB.

---

## [2.48.0] — 2026-07-09

User-facing theme: **Label Studio — design, AI-assist, save, and print custom labels (PDF or template) × N.**

Initiative: [`.ai/initiatives/_archived/_completed/custom_label_studio.md`](.ai/initiatives/_archived/_completed/custom_label_studio.md).

### Added

- **Admin / Label Studio** — **`/admin/label-studio`** library (Manager+): **PDF labels** (S3 upload, print × N) and **template labels**. New backend app **`apps.labels`** (`CustomLabel`, validated `definition` JSON, uploads, staff media proxy, soft archive, **duplicate**, **restore**) at `/api/labels/`.
- **Label Studio designer (Phase 2)** — full-page **`/admin/label-studio/:id`**: drag text/QR/Code128 on an aspect-correct mono canvas, variables rail, properties panel, background upload, 5% snap; New Template creates then opens the designer. PDF edit stays a dialog.
- **Template elements** — definition schema supports `text` (optional **bold**), **`qr`** (ecc L/M/Q/H, square `w_pct`/`h_pct`), **`barcode`** (Code128, `show_text`); client renderer uses `qrcode` + `jsbarcode` at 203 DPI for preview and print.
- **AI Create for me (Phase 3)** — designer dialog: LLM proposes validated `definition` JSON (`AI_MODEL_LABEL_STRUCTURE`); xAI Grok Imagine generates a monochrome background preview (`AI_MODEL_LABEL_IMAGE` → `/v1/images/generations`); user must **Apply** / **Use as background** before Save. Endpoints: `POST …/ai/propose-structure/`, `POST …/ai/generate-background/`.
- **Variables + increment** — designer variables are **Name** + **Default** (text) or **Start / Step / Format** (increment). Element Source picks a variable by Name (preview uses default or Name). Print: text fields + per-increment start/step + Qty; when any increment exists, each copy is rasterized separately (`start + i × step`).
- **Label Studio final polish** — zero-training workflow: saved/unsaved status + leave protection; visible draft background/definition exactly matches print; starter template, selectable/layered element list, keyboard nudge, delete/AI-replace confirmations; exact print thumbnail with increment copy browsing, examples, printer health/progress/partial-failure recovery; library search, archived view + restore, PDF-create guard, and friendly errors.
- **Print server 1.4.0 / 1.4.1** — `POST /print/image-copies` and `POST /print/pdf-copies`; **1.4.1** adds payload/page/raster bounds and exact-size template rasters (`fit_to_printable=False`); **distributed** 2026-07-09 (`PrintServerRelease` current **1.4.1**).

### Changed

- **Label Studio harden (Phase 4)** — orphan `label-studio/` S3 media purge (24h grace; soft-archived labels still protect FKs); Manager+ permission coverage on AI routes; print-server physical smoke checklist in initiative / print-server extended doc.
- **Label Studio production hardening** — AI endpoint throttles; upload magic-byte checks; retryable storage cleanup + `purge_label_media` command; bounded custom print payloads/pages/rasters; exact-size template printing in print-server **1.4.1**.

---

## [2.47.2] — 2026-07-03

User-facing theme: **Performance — inventory, processing, and the dashboard stay fast through a full workday (no UI changes).**

### Changed

- **Backend / dashboard metrics** — all date filters rewritten from non-sargable `__date` casts to indexed timestamp ranges (`_day_range` helper): the every-45s metrics rebuild no longer seq-scans the all-time `Cart`, `CartLine`, `ItemHistory`, and `RestorationJob` tables; the on-shelf aggregate now runs **one** query over the wide window instead of two overlapping ones (`apps/pos/services/dashboard_metrics.py`; identical outputs, dashboard tests green).
- **Backend / indexes** — migration **`inventory.0079`**: `pg_trgm` extension + trigram GIN indexes on `Item.search_text` and `PurchaseOrder.search_text` (so `icontains` search stops scanning every row) and `Item` index `(-checked_in_at, -created_at)` matching the item list's sort; `ItemViewSet` also `select_related`s `product__category` (removes a per-row category query).
- **Backend / processing workspace** — per-request whole-PO scans page-scoped: same-product peers and collapse rollups now query only the products/masters on the returned page (identical output for those rows); `expected_retail` computed with a DB aggregate instead of hydrating every linked row.
- **Frontend / processing workspace** — workspace query cache bounded (`gcTime` 60s; each distinct search previously held a full 10k-row copy for 5 min); refresh refetches only **active** queries (was: every cached search variant in parallel); per-scan invalidations no longer force-refetch the 100-row PO picker; row-callback identities stabilized so scanner keystrokes stop re-rendering every visible row; virtualizer spacer heights moved from `sx` to `style` (Emotion was permanently accumulating a CSS rule per scroll step — the main long-tab degrader); canvas text measurement memoized; the header's 1 Hz rate tick now runs only once a session has started.
- **Frontend / Catalog workbench** — right-hand panels memoized with stable callbacks (scan-bar keystrokes no longer re-render the ~500-option category select and dirty-check serialization); table row-open handlers stabilized (memoized rows actually skip re-renders); column-resize persists to localStorage on release instead of every mousemove and cleans up window listeners on mid-drag unmount; post-check-in invalidations scoped to the mounted workbench queries and parallelized; copy-chip/scan-bar timeouts cleaned up; stable empty-array fallbacks stop effect churn during loads.

---

## [2.47.1] — 2026-07-03

User-facing theme: **Hotfix — Catalog product check-in creates real items (and prints) again.**

### Fixed

- **Inventory / product check-in** — `POST /inventory/products/:id/check-in/` returned 201 with `created_count: 0` since v2.32 split `processing_add_item` (row-only) from row check-in; **`product_check_in()`** now calls **`processing_row_check_in()`** after creating the added row so items, **`ItemCheckIn`**, and the label print preview are created (`processing_ops.py`; fix authored by a Cursor session, no automated regression test yet).

### Changed

- **Inventory / Catalog workbench** — after a successful create check-in, search updates to **`{checkin=<id>}`** and selects that check-in; UI no longer shows success when the API returns zero items (`InventoryWorkbenchPage`, **`ItemCheckInManagePanel`**).

---

## [2.47.0] — 2026-07-03

User-facing theme: **Wall cutter — a knife tool that splits a wall into two segments where you click.**

Initiative: [`.ai/initiatives/_archived/_completed/floorplan_builder.md`](.ai/initiatives/_archived/_completed/floorplan_builder.md).

### Added

- **Floorplan / cut tool** — new scissors tool in the toolbar (**C**): hovering a wall shows a dashed, grid-snapped cut line across it; clicking splits the wall into two independent segments at that point (**`cutWallAt`**). Both pieces keep the kind, thickness, rotation, flip, and group; both are selected after the cut, and the tool stays active for repeated cuts. Works only on wall-kind elements (rotation-aware — vertical walls cut along their length); locked walls and cuts that would leave a stub are ignored.

### Fixed

- **Build tooling** — root `package.json` lost a stray UTF-8 BOM (introduced by a scripted edit in v2.46.0) that broke local vitest module resolution; npm/Heroku builds were unaffected.

---

## [2.46.0] — 2026-07-03

User-facing theme: **Walls become a first-class element type — typed selection sizing with aspect lock, bulk wall thickness, wall-group palette shortcuts — plus Catalog check-in parity with processing.**

Initiative: [`.ai/initiatives/_archived/_completed/floorplan_builder.md`](.ai/initiatives/_archived/_completed/floorplan_builder.md).

### Added

- **Floorplan / selection size** — multi-select properties panel shows the combined **Width × Height** and both are typeable: entering a value scales the whole selection about its top-left, with a **link icon** toggling aspect lock (locked = proportional, unlocked = one-axis stretch). Walls keep their thickness through any of it.
- **Floorplan / wall groups in the palette** — **2 walls (L)**, **3 walls (U)**, **4 walls (room)** under Structural: frontend-defined composites that place standard 8'×6" `wall` segments pre-grouped (corners overlap, segments stay uniform 8'); each wall is individually editable after placement (**`WALL_COMPOSITES`** + **`compositeToElements`**).
- **Floorplan / bulk wall thickness** — with walls selected, a **Thickness** field applies to every selected wall at once (shows the common value, or "mixed — type to unify"); the panel header reports composition (**N walls, M elements, K other**), and image tools are scoped to non-wall elements.

### Changed

- **Floorplan / wall element class** — `FloorPlanElementKind.is_wall` (migration **`floorplan.0005`**; seeded `wall` kind flagged; Super Admin toggle in the kind dialog). For wall elements: raw height **is** the thickness — it survives rotation (a rotated wall's depth is never its length), corner-drag resize changes **length only**, group scaling uses the flag instead of the aspect-ratio guess, and the single-wall panel edits **Length / Thickness** instead of visual Width/Depth.
- **Inventory / Catalog workbench** — new check-ins start only from **Products → Check in items**, opening the create check-in panel on the Check-ins tab (no **New check-in** toolbar button). Create and duplicate flows use processing-style actions: **Cancel**, **Check in without printing**, **Check in & print** (`ItemCheckInManagePanel`, `InventoryWorkbenchPage`). Existing check-in edit keeps **Reprint** + **Save**. Standalone product check-in dialog/form (`ProductCheckInDialog`, `ProductCheckInForm`) use the same two-button print split (print toggle removed).

---

## [2.45.0] — 2026-07-03

User-facing theme: **Floorplan drafting aids — Shift-constrained moves, group scaling that respects wall depth, flip, and a print dialog built for outline printouts.**

Initiative: [`.ai/initiatives/_archived/_completed/floorplan_builder.md`](.ai/initiatives/_archived/_completed/floorplan_builder.md).

### Added

- **Floorplan / print dialog** — **Print** in the editor header opens a live preview with comprehensive toggles: black & white, element style (**images / solid fill / outline only**), element labels, zones + zone labels, freehand drawings, text labels, info blocks, grid, border weight (thin→extra heavy), plan border, inactive elements — plus a one-click **Outline preset** for printing a blank layout to sketch new configurations on. Prints landscape-fit via the browser (**`PrintDialog.tsx`**, dedicated print renderer).
- **Floorplan / flip** — toolbar Flip horizontal / Flip vertical: a single element mirrors its content (`flipH`/`flipV`, rotation-aware; captions stay readable), a multi-selection mirrors the whole arrangement about its center; freehand paths mirror point-wise (**`flipObjects`**).
- **Floorplan / group scaling** — multi-selections get corner scale handles on the combined bounds: positions and sizes scale about the opposite corner, and **wall-like thin elements (aspect ≥ 3) keep their depth** — scaling a room outline lengthens walls without fattening them (**`scaleObjects`**).

### Changed

- **Floorplan / Shift constrains** — holding **Shift** while moving locks to the dominant axis (pure left/right or up/down, no diagonals); while resizing (single or group) it changes exactly one dimension.

---

## [2.44.0] — 2026-07-02

User-facing theme: **Floorplan power tools — layout configuration tabs, JSON/YAML round-trip, lockable objects, per-item labels, rotate-in-place, and scroll-to-pan.**

Initiative: [`.ai/initiatives/_archived/_completed/floorplan_builder.md`](.ai/initiatives/_archived/_completed/floorplan_builder.md).

### Added

- **Floorplan / file round-trip** — plans export as JSON (**wrapped** `ecothrift-floorplan` document; old bare-document backups still import); **Import** on the list page creates a plan from a JSON or YAML file (name/location dialog), and the editor's Export menu gains **Load from file** to replace the current draft. New **`planFile.ts`** — tolerant parsing (missing ids generated, collections defaulted) + standard schema migration; server validation still gates saves.
- **Floorplan / configuration tabs** — compact tabs in the canvas's bottom-right corner switch between layout **configurations** stored in one plan (`configStore` + `settings.configs`, active config stays in the top-level collections for back-compat); **+** duplicates the current layout into a new tab, double-click renames, × deletes (never the last). Each switch/edit is undoable.
- **Floorplan / rotate each in place** — multi-select **Shift+R** (or the second rotate button) rotates every selected object 90° about its own center, unlike R which rotates the selection as one rigid unit (**`rotateObjectsEachInPlace`**).
- **Floorplan / per-item labels** — `element.labelHidden`: single-element "Show label" switch + bulk Hide/Show labels on multi-select; hidden labels stay hidden even when plan labels are on.
- **Floorplan / locked (inert) objects** — Lock button makes the selection ignore all pointer interaction (clicks pass through, marquee skips them) while rendering normally; a toolbar lock chip with a count opens a popover listing locked objects with per-object **Unlock** (selects it) and **Unlock all**.

### Changed

- **Floorplan / mouse wheel** — scrolling pans (vertical; Shift or trackpad for horizontal); **Ctrl/Cmd + wheel** (and trackpad pinch) zooms at the cursor. Zoom buttons and +/- keys unchanged.

---

## [2.43.1] — 2026-07-02

User-facing theme: **Hotfix — saving the system retail QA form works again.**

### Fixed

- **Admin / QA form editor** — saving a **system** form returned 400: the editor always sent `slug` and the backend rejects any system-form PATCH containing it. Updates now omit `slug` when it is locked or unchanged (`QualityAuditFormEditorPage.handleSave`).

---

## [2.43.0] — 2026-07-02

User-facing theme: **QA Forms get a clean list-first admin page and a JSON/YAML round-trip — export a form, redesign it (or hand it to an AI), and import it back.**

Initiative: [`.ai/initiatives/_archived/_completed/retail_quality_audit.md`](.ai/initiatives/_archived/_completed/retail_quality_audit.md).

### Added

- **Admin / QA form export + import** — every form exports as **JSON or YAML** (list row menu, or the editor header for the current draft); **Import** on the list page parses either format, generates any missing section/check ids, previews sections/checks, and creates a new form or (on slug match) updates the existing one; the editor's **Load from file** replaces the current draft for review before saving. New **`qaFormFile.ts`** helpers (`js-yaml`); server-side `validate_definition` still gates every save.

### Changed

- **Admin / QA Forms page** — **`/admin/quality-audit/forms`** is now a clean list page (**`QualityAuditFormListPage`**): form rows with status chips, section/check counts, Edit / Export / Delete actions, and New form + Import up top. The editor no longer renders a blank form under the list — it opens only via **Edit** or **New form**.
- **Admin / QA form editor** — decluttered: sections are collapsible accordions (title + check count + reorder/delete in the header, one open at a time), the 15-button control picker is a compact dropdown, and Save/Cancel/Delete live in a sticky action bar.
- **Floorplan / delete guard** — deleting a floorplan now requires typing its name to arm the Delete button (`FloorplanListPage` type-to-confirm dialog).

---

## [2.42.0] — 2026-07-02

User-facing theme: **Floorplan bulk image editing — select all, set or reset images across a whole selection, and unused images clean themselves up.**

Initiative: [`.ai/initiatives/_archived/_completed/floorplan_builder.md`](.ai/initiatives/_archived/_completed/floorplan_builder.md) (Session 1 continued).

### Added

- **Floorplan / select all** — **Ctrl+A** selects every object on the plan.
- **Floorplan / bulk image tools** — with multiple elements selected, the properties panel sets one image across all of them (pick from library or **Choose from file…** upload), clears them to solid color, or **Reset to kind defaults** — each element re-adopts its kind's *current* default image, so re-running it after a kind default changes updates every instance to the newest image.
- **Floorplan / single-element reset** — per-element **Reset to kind default** image action; upload buttons relabeled **Choose from file…** everywhere (instance panel + kind dialog).

### Changed

- **Floorplan / orphan image cleanup** — server-side sweep (**`apps/floorplan/services.purge_orphan_assets`**) hard-deletes image assets no active plan element or element kind references, with a 24h grace window for fresh uploads; runs after plan content saves, kind create/edit/delete, and asset delete (an unreferenced asset now deletes outright instead of lingering soft-deleted). Asset pickers refresh automatically after saves.

---

## [2.41.0] — 2026-07-02

User-facing theme: **Floorplan editor precision — align/distribute tools, arrow-key nudging, exact footprints, correct rotated resize, and absolute grid snapping.**

Initiative: [`.ai/initiatives/_archived/_completed/floorplan_builder.md`](.ai/initiatives/_archived/_completed/floorplan_builder.md) (Session 1 continued).

### Added

- **Floorplan / align + distribute** — with 2+ objects selected the toolbar offers align left / horizontal-center / right / top / vertical-center / bottom; with 3+, distribute horizontally/vertically with equal gaps (outer objects stay put). Pure helpers **`alignObjects`** / **`distributeObjects`** work on visual (rotation-aware) bounds; unit tested.
- **Floorplan / arrow-key nudge** — arrow keys move the selection **1"** per press (**Shift** = 1'); each press is one undo step.

### Fixed

- **Floorplan / element footprints** — borders now draw fully **inside** the element (`stroke` inset by half its width), so an element never renders larger than its stated W×H.
- **Floorplan / rotated elements** — resize handles sit on the **visual** (rotated) corners and resize math runs in on-floor space (**`rawRectFromVisual`**); the properties panel shows and edits the visual X/Y/Width/Depth (a rotated 48×144 gondola reads 144 wide × 48 deep).
- **Floorplan / snapping is absolute** — dragging snaps the moved object's position to the grid itself, not the drag delta: an object at 1' 8" with 1' snap lands on 2', not 2' 8". Other selected objects keep their relative offsets.

---

## [2.40.1] — 2026-07-02

User-facing theme: **Infrastructure — Heroku stack upgraded to heroku-24; builds use Node 22.**

### Changed

- **Ops / Heroku stack** — app moved from deprecated **heroku-22** (EOL 2027-04) to **heroku-24** (`heroku stack:set`; takes effect with this deploy).
- **Ops / build toolchain** — root `package.json` `engines` bumped **Node 18.x → 22.x**, npm **9.x → 10.x**; clears the Vite 7 "requires Node 20.19+" build warning. No app code changes.

---

## [2.40.0] — 2026-07-02

User-facing theme: **Floorplan element types live in the database — Super Admins create and edit palette entries (size, color, image, shape) from inside the editor.**

Initiative: [`.ai/initiatives/_archived/_completed/floorplan_builder.md`](.ai/initiatives/_archived/_completed/floorplan_builder.md); plan: [`apps/floorplan/PLAN_element_kinds.md`](apps/floorplan/PLAN_element_kinds.md).

### Added

- **Floorplan / element kind catalog** — **`FloorPlanElementKind`** model (migrations **`0003`–`0004`**, 19 built-ins seeded from the legacy hardcoded palette); **`GET/POST/PATCH/DELETE /api/floorplan/element-kinds/`** (staff read, Super Admin write); system kinds editable but not deletable, `kind` slug immutable; auto slug from label.
- **Floorplan / shape control** — per-kind footprint **`shape`** (`rect` | `circle`) and **`corner_radius`** (inches); rectangles now render **sharp** by default (replaces the hardcoded `rx=1.5`); `column`/`rackRound` seeded as circles so existing plans render unchanged; placement ghost matches shape.
- **Floorplan / in-editor kind management** (Super Admin) — **New element type** button + per-row edit in the palette sidebar (**`ElementKindDialog`**): name, category (free text w/ autocomplete), default size, fill color, shape/radius, resizable, optional default image (pick or upload); custom kinds removable with confirm.

### Changed

- **Floorplan / palette** — editor palette, legend, and canvas resolve kinds from the DB catalog (**`useFloorPlanElementKinds`**, `kindIndex` threading); static `palette.ts` array retained only as a loading placeholder mirroring the seed; kinds with a **`default_image`** place with the image preset.
- **Floorplan / element images** — images stretch to fill the element footprint on resize (**`preserveAspectRatio="none"`**) instead of letterboxing, so one image serves any W×H.

### Removed

- **Floorplan / legacy "Custom" palette section** — raw uploaded assets are no longer a placeable palette category; create an element kind with a default image instead (per-instance image assignment in the properties panel is unchanged).

---

## [2.39.0] — 2026-07-02

User-facing theme: **Floorplan builder ships in Floor Ops; TARS restoration hardening lands; Add Order shows all active vendors.**

Initiatives: [`.ai/initiatives/_archived/_pending/tars_restoration_workspace.md`](.ai/initiatives/_archived/_pending/tars_restoration_workspace.md) (Session 4 hardening).

### Added

- **Floor Ops / floorplan builder** — new `apps/floorplan` app with `FloorPlan` + `FloorPlanAsset` models (migrations `0001`–`0002`); **`GET/POST/PATCH/DELETE /api/floorplan/plans/`** with optimistic locking (`revision` / HTTP 409); **`GET/POST/DELETE /api/floorplan/assets/`** for sanitized SVG/PNG/JPEG uploads (data URIs, ≤512 KB).
- **Floor Ops / editor** — lazy-loaded routes **`/floor-ops/floorplans`** (list) and **`/floor-ops/floorplans/:id/edit`** (SVG canvas editor): palette placement, zones/paths/labels, grid/snap popover, copy/paste/duplicate, grouping, rigid group rotation, upright labels, custom image assets on elements, JSON/PNG export.
- **Floor Ops / nav** — **Floorplans** entry under Floor Ops workspace.

### Changed

- **Restoration / API** — `final_grade` on bench Done validated against the job's grade scale; omitted `spent_parts_cost` defaults to actual ordered-parts cost; `mark-handled` guarded to returns-eligible jobs + new `unmark-handled`; scan-create returns 400 for validation errors (404 only for unknown SKU); queue transitions row-locked (`select_for_update`); job-list serializer reuses prefetch (N+1 removed); race-safe job backfill (`get_or_create`).
- **Restoration / cleanup** — dead `executing` stage removed (migration `0078`, + partial index for the Returns list); dead `useRestorationJobs` hook and unused exports removed; stage lists follow pagination (no silent 200-row cap); shared `tarsMoney` util replaces five divergent money parsers; new tests cover requeue reset, mark-handled guard, multi-site orders, malformed `work_session`, and grade validation.

### Fixed

- **Inventory / Add Order** — **`CreatePurchaseOrderDialog`** vendor dropdown now lists all active vendors (`useVendors({ is_active: true, page_size: 200 })`) instead of a hardcoded seven-name whitelist; newly created vendors appear immediately after save.
- **Restoration / send dialog** — `useGradeScales` record memoized; **`ProcessingSendToRestorationDialog`** no longer re-render-loops and wipes typed grade values while open.
- **Restoration / requeue** — scanning a `done`/`returned` item back into the queue now fully resets the job lifecycle (disposition, final grade, timer, `work_session`, handled flags) instead of resurrecting stale state.
- **Restoration / work_session** — server-side validation (dict shape, `actions` list-of-dicts, 100KB cap); dashboard `_count_tars_actions` fully defensive (malformed sessions can no longer 500 `/api/pos/dashboard/`); parts upsert parses qty/price safely and truncates strings to column widths.
- **Restoration / bench drafts** — grade direction cards merge onto the local draft (no longer clobber unsaved bench edits); failed debounced saves re-mark the draft dirty instead of silently reverting on next refetch; Hold flushes the draft like Done/Move-back.
- **Restoration / queue edits** — debounced job patches keyed per job and merged (scale + grade edits within 400ms no longer drop); flush on unmount/job switch; patch responses update the live `restoration-queue-jobs` cache (bulk **Clear values** now visibly clears).
- **Restoration / cache invalidation** — completing or returning a job invalidates the **Restoration Returns** list; return/split invalidate the TARS bench list; parts upsert refreshes bench jobs.
- **Restoration / parts orders** — recording an order on a multi-site request requires `site_id`/`line_ids` (no more cross-supplier blanket ordering); skipped lines excluded from order/receive updates; submit only from draft; order dialog confirms before discarding a dirty draft on backdrop close; tax/amount fields no longer blank at ≥ $1,000.
- **Restoration / crashes + validation** — null `eval_snapshot` no longer crashes Parts Requests; negative money rejected/clamped everywhere (grade values, approve dialog, Returns set-price); split dialog allows exact full coverage and shows inline errors; timer start/pause/adjust surface errors instead of failing silently.
- **Dashboard / restoration metrics** — done counts keyed by `dispositioned_at` (marking an old job handled no longer counts it as done today).

---

## [2.38.0] — 2026-06-29

User-facing theme: **Managers run mobile floor QAs from configurable forms; Super Admins edit checklists; the dashboard Retail QA card shows the latest letter grade.**

Initiative: [`.ai/initiatives/_archived/_completed/retail_quality_audit.md`](.ai/initiatives/_archived/_completed/retail_quality_audit.md)

### Added

- **Admin / Quality Audit hub** — **`/admin/quality-audit`**: start cards for each active form; latest submitted grade badge; Super Admin **Manage forms** entry.
- **Admin / QA wizard** — **`/admin/quality-audit/run/:formSlug/:auditId`**: mobile-first shell (gradient hero, live grade ring, section chip rail, sticky footer); 5 sections × 25 checks driven by form definition; summary with projected grade, section bars, fail list, submit confirm.
- **Admin / QA form editor** (Super Admin) — **`/admin/quality-audit/forms`**: CRUD for **`QualityAuditForm`**; section/check builder with 15 control kinds (yes/no, thumbs, rating, emoji, severity, slider, chips, counter, zone, photo, confidence, toggle, priority, comment, letter grade); system retail form locked (slug + dashboard binding); **`QA Forms`** nav item.
- **Backend / QA models + API** — **`QualityAuditForm`** + **`QualityAudit`** (migrations **`0008`–`0009`**); seeded retail system form (`feeds_dashboard=True`); **`GET/POST/PATCH/DELETE /api/pos/quality-audit-forms/`** (Super Admin write, Manager+ read) + **`GET/POST/PATCH /api/pos/quality-audits/`** + **`…/submit/`**; definition validation + server-side **`derive_result`** per control kind.
- **Dashboard / Retail QA card** — Latest submitted audit on a **`feeds_dashboard`** form **`overall_grade`**; cache invalidates on submit.

### Changed

- **Dashboard / weekly labels** — Week totals under week date in sales book (`WeeklySalesRow`) and department card grids (`DepartmentCardGrid`, week detail dialog); compact date range helper **`compactWeekDateRange`**.

### Fixed

- **Dashboard / processing grid** — **`processing_by_day`** now spans last week through today (Mon–Sun department grid); last week showed **`0`** because aggregate used Sunday week start only.

---

## [2.37.0] — 2026-06-29

User-facing theme: **Dashboard is fully usable on phone — natural scroll, touch-first weekly sales, expandable department detail, and today's sales at a glance in the header.**

### Added

- **Dashboard / mobile weekly book** — **`WeeklySalesWeekList`**: This Week day list + accordion for past weeks; tap a day opens revenue + items detail via shared **`SalesDayDetailContent`**.
- **Dashboard / mobile department detail** — **`DepartmentWeekDetailDialog`**: full-width 2-week grid from **View week detail** on compact cards.
- **Dashboard / layout helper** — **`useDashboardLayout`** (`isMobile` / `isCompact`) + responsive gutter `sx` for section padding.

### Changed

- **Dashboard / page shell** — **`DashboardPage`**: mobile flex scroll (no `height: 0` squash); chart + weekly book min-heights for reliable Recharts; **Today's Sales** pill on the Sales section header (mobile only).
- **Dashboard / sales chart** — **`SalesOverviewSection`**: stacked header + horizontal stat scroll on compact; taller chart on xs; every-2nd Monday X ticks; shorter goal label on phone.
- **Dashboard / department cards** — **`DepartmentMetricCards`**: `xs:12 sm:6 md:3`; inline micro-grid hidden on compact; goal/actual stack vertically on xs in **`DepartmentStatCard`**.
- **Dashboard / chrome** — **`MainLayout`**: reduced dashboard padding on xs; AppBar user name hidden on xs; **`SectionHeader`** mobile hint copy for Departments.

---

## [2.36.0] — 2026-06-29

User-facing theme: **TARS restoration closes the full lifecycle — bench Disposition returns items to Processing with achieved grade, parts flow parks/resumes cleanly, and Processing gets a dedicated Restoration Returns list.**

Initiative: [`.ai/initiatives/_archived/_pending/tars_restoration_workspace.md`](.ai/initiatives/_archived/_pending/tars_restoration_workspace.md)

### Added

- **Restoration / bench disposition** — `complete_restoration_job` moves items by destination (`processing`, `back_storage`, `salvage`, `online_sales`), writes `ItemHistory`, stamps `restoration_return_grade`/`scale` on check-in snapshot, and refreshes processing denorm; `'processing'` added to `DISPATCH_VALUES`.
- **Restoration / returns API** — Migration `0077`: `RestorationJob.processing_handled_at` + `processing_handled_by`; `GET …/restoration-jobs/returns/` lists unhandled processing returns; `POST …/{id}/mark-handled/` clears them.
- **Restoration / parts received signal** — `receive_parts_request` sets `work_session.pending.partsReceived` when the linked job is pending.
- **Inventory / Restoration Returns page** — `/inventory/restoration-returns` table (SKU, product, achieved grade, returned date) with inline **Print tag**, **Set price**, **Mark handled**; nav item under Processing.
- **POS / dashboard** — `_restoration_metrics` ships `active_jobs`, `awaiting_parts`, `returns_pending` with `ready: true`; Restoration card headline binds to active count with returns sub-stat.

### Changed

- **Restoration / TARS bench** — Request parts auto-holds item to Pending; Disposition enabled from Pending; green **Parts received — ready to finish** banner when parts arrive.
- **Restoration / cleanup** — Removed dead hold-update branch, unused `focusSection` nav state, orphan `executing` rail label, and unused `useSendRestorationJob` / `usePatchRestorationJobGrade` hooks.

---

## [2.35.0] — 2026-06-26

User-facing theme: **TARS bench MVP — simplified work session, grade-scoped parts requests with full order detail and per-part actual costs.**

Initiative: [`.ai/initiatives/_archived/_pending/tars_restoration_workspace.md`](.ai/initiatives/_archived/_pending/tars_restoration_workspace.md)

### Added

- **Restoration / TARS MVP** — Redesigned `work_session` JSON (top-level `parts`, `orders`, `gradePlans`, `benchRows`); **`TarsWorkBenchTable`** free-form action log; **`TarsGradeEvalDialog`** (hours + orders per grade); grade-scoped **Request parts** from eval modal, parts drawer, and hold dialog; **`POST …/restoration-parts-requests/{id}/receive/`** for tech mark-received.
- **Restoration / parts requests manager** — Open/Received tabs; **Approve** dialog with vendor-website picker, per-line actual cost vs estimate (mismatch chips), and full parts list (qty, URL, domain); order cards show `supplier_url` and order lines; **Open in TARS** jumps to workbench for the job.
- **Restoration / orders** — Migration `0076`: `RestorationPartsOrder.supplier_url`; `record-order` accepts `supplier_url` + per-line `unit_cost`; shared **`tarsUrl.ts`** (`urlDomain`, `absoluteUrl`) fixes bare-domain part links resolving against `/restoration/tars`.

### Changed

- **Restoration / TARS bench** — Eval cards: body opens eval dialog, bottom bar chooses grade; profit math removed, timer kept; hold dialog drops expected-resume, adds optional parts request; done dialog trimmed to grade/time/destination/notes.
- **Restoration / parts order dialog** — Inline **Add part**; aligned Shipping/Fees/Tax layout; URL field shows domain + Edit; wider price column.
- **Restoration / queue** — Seed + active DB grade scales always valid (`get_active_scales`); scale change resets grade values and surfaces patch errors.
- **POS / dashboard** — Weekly sales row and dashboard formatters extended for restoration/buying rollups (`WeeklySalesRow.tsx`, `dashboard_metrics.py`).

### Removed

- **Restoration / legacy action panels** — Deleted verb-specific panels (`TarsTest/Assemble/Repair/SalvageActionPanel`, `TarsActionLogPanel`, `tarsWorkDefaults.ts`).

### Fixed

- **Restoration / part links** — URLs without `https://` no longer open as `localhost/restoration/tars` + path (`absoluteUrl` on parts list, order dialog, parts-request page).

---

## [2.34.1] — 2026-06-26

User-facing theme: **Single TARS route at `/restoration/tars` — legacy tars-2 duplicate removed.**

Initiative: [`.ai/initiatives/_archived/_pending/tars_restoration_workspace.md`](.ai/initiatives/_archived/_pending/tars_restoration_workspace.md)

### Changed

- **Restoration / TARS routing** — Live bench workstation is now **`/restoration/tars`** (drawer item list + parts list); **`/restoration/tars-2`** redirects for old bookmarks; duplicate **TARS 2** nav item removed.
- **Restoration / TARS workstation** — **`TarsWorkstation`** is drawer-only; split inline-rail layout and resize handle removed.

### Removed

- **Restoration / legacy UI** — Deleted **`Tars2Page`**, **`ProcurementGroupDialog`**; repair-action orders use **`TarsPartsOrderDialog`** (same as parts drawer).

---

## [2.34.0] — 2026-06-26

User-facing theme: **Restoration bench goes live on TARS 2, dashboard metrics ship with goals, and parts-list orders get full CRUD with order-specific qty.**

Initiatives: [`.ai/initiatives/_archived/_pending/tars_restoration_workspace.md`](.ai/initiatives/_archived/_pending/tars_restoration_workspace.md); [`.ai/initiatives/_archived/_completed/hr_time_clock_mvp.md`](.ai/initiatives/_archived/_completed/hr_time_clock_mvp.md) (payroll polish)

### Added

- **Restoration / queue live data** — **`RestorationJob`** model (migrations `0068`–`0074`, one batch per **`ItemCheckIn`**); Processing check-in with **`dispatch=restoration`** persists grade scale/values and creates a **`queued`** job; **`GET/PATCH/POST /api/inventory/restoration-jobs/`**, **`POST …/{id}/send/`**, **`POST …/{id}/return-to-processing/`**; **`/restoration/queue`** wired to React Query (manual SKU scan, edit grades, send to bench-ready **`sent`** stage, or return to Processing with TARS-completed/untouched disposition).
- **Restoration / TARS 2 bench** — **`/restoration/tars-2`** full-width workstation with live bench API (`PATCH …/work-session/`, scan-to-bench, pending/hold/done flows); persisted **`work_session`** JSON on **`RestorationJob`** (migrations `0071`–`0073`); grade scales API (`GET/PATCH /api/inventory/grade-scales/`); parts requests scaffold (`RestorationPartsRequestViewSet`).
- **Restoration / parts list orders** — Parts drawer **Parts** + **Orders** tabs; per-order shipping/tax/fees; renamable orders; **`TarsPartsOrderDialog`** with drawer-style editable lines; **`partQtyOverrides`** on orders so order qty can differ from the parts-list master qty while description/URL/price stay synced.
- **POS / dashboard metrics** — **`GET /api/pos/dashboard/metrics/`** with sales run-rate, department cards, buying/processing/restoration rollups; **`DashboardSalesGoal`** + **`DashboardDepartmentGoal`** models (migrations `0005`–`0006`); editable goals in UI (`frontend/src/components/dashboard/`); 45s server cache + client **`sessionStorage`** placeholder for sub-second reloads; DB indexes on **`Cart`** and **`ItemHistory`** (migrations `0007`, `0075`).
- **Inventory / item label printed tracking** — `Item.label_printed_at` (backfilled for existing items); `POST /api/inventory/items/mark-labels-printed/` bulk marker after local print success; **Printed** column on workbench Items tab and Processing Prior Check-ins (`printedCount/qty`); Print vs Reprint affordances when labels already printed.
- **Restoration / TARS workspace (legacy mock route)** — `/restoration/tars`: **Check-In & Evaluate** (scan-in, live evaluation, perform path), **TARS** (active evaluation summary + Test/Assemble/Repair/Salvage queues). Client mock retained on legacy route while TARS 2 uses live data.

### Changed

- **Restoration / Send to Restoration** — **`/restoration/queue`** reads live **`RestorationJob`** rows instead of client mock seed data; **`TarsMockProvider`** scoped to **`/restoration/tars`** only.
- **Restoration / TARS 2 UX** — Debounced local **`work_session`** draft (`useWorkSessionDraft`) eliminates input lag on bench text fields; bench cache patch avoids full refetch on every keystroke.
- **Inventory / Processing — restoration check-in** — **`restoration_scale`** + **`restoration_grade_values`** validated server-side when dispatch is Restoration (`ProcessingSendToRestorationDialog` payload).
- **Inventory / Processing — edit check-in dialog** — `ProductSummaryCard` shows Product #, Title, Brand, Model only (no nested stat cards); edit mode surfaces **4 check-in-scoped item stat cards** (# Items, On Shelf, Sold, Printed) clickable to workbench with filters; modal spacing tightened (`ProcessingCheckInEditStats.tsx`, `ProcessingCheckInDialog.tsx`).
- **Inventory / Processing — check-in forms** — Status removed as a check-in input (status is automatic); `CheckInDetailFieldsSection.status` prop is opt-in; removed from Processing check-in dialog, workbench manage panel create/edit/duplicate paths.
- **Restoration / TARS mock UX** — Workspace pages renamed to **Send to Restoration**, **Check-In & Evaluate** (default), **TARS**; active evaluation summary above verb queues.
- **Dashboard** — **`DashboardPage`** rebuilt with department metric cards, weekly sales list, and sales overview section; metrics load from live API instead of static placeholders.
- **HR / Time & payroll — roster tab** — Columns reordered (Date, Employee, Start, Stop, Break, Hours, **Week hours**, Pay); **Week hours** shows full Mon–Sun partition sum per employee with red overtime format (`40.00 (+X.XX overtime)`); removed payroll running-total column (`apps/hr/services/roster.py`, `TimePayrollPage.tsx`).
- **HR / Time & payroll — by employee** — **This week** column (`hours_this_week` on `GET …/payroll/`); **This payroll** shows per-calendar-week OT breakdown; KPI **This week** uses current-week roster fetch.
- **HR / time entries** — `TimeEntry.save` syncs `date` from `clock_in`; **`validate_shift_duration`** rejects shifts over **16h** after breaks.

### Fixed

- **HR / roster display** — Start/Stop show date when clock timestamp spans a different day than the row date (`fmtClockCell` on `TimePayrollPage.tsx`).

### Documentation

- **AI protocols** — **`code.9.Push`** and **`review.0.Bump` Part 2E**: every GitHub push requires semver release + dated **`CHANGELOG`** section.

---

## [2.33.1] — 2026-06-23

User-facing theme: **Time clock “My recent shifts” shows only the logged-in employee’s entries.**

Initiative: [`.ai/initiatives/_archived/_completed/hr_time_clock_mvp.md`](.ai/initiatives/_archived/_completed/hr_time_clock_mvp.md)

### Fixed

- **HR / time clock** — **My recent shifts** on `TimeClockPage` no longer lists all staff for managers/admins; `GET …/time-entries/` list and `summary` default to the current user (`apps/hr/views.py`; frontend passes `employee` + `useTimeEntries` `enabled` guard).

---

## [2.33.0] — 2026-06-23

User-facing theme: **HR Time Clock MVP — clock in/out, breaks, overtime warnings, consolidated Time & payroll, and Employees admin with pay rates.**

Initiative: [`.ai/initiatives/_archived/_completed/hr_time_clock_mvp.md`](.ai/initiatives/_archived/_completed/hr_time_clock_mvp.md)

### Added

- **HR / time clock rebuild** — Essentials nav **Time clock**: clock in/out, **Take a break** / **End break**, weekly hours ring, **red overtime banner** at 40h/week (warn only — clock-in never blocked).
- **Admin / Time & payroll** — Super Admin consolidated page (`/admin/time-payroll`): calendar **From/To**, period quick select, split week/period/month buttons, roster tab (employee/hours filters, pay $, row + bulk soft-delete), by-employee payroll summary, change requests tab (approve + **reject**, bulk actions).
- **HR / payroll API** — `GET …/time-entries/roster/`, `payroll/`, `payroll_periods/` with running weekly/payroll totals and `pay_rate × hours`; manager CRUD on time entries; `bulk_delete` soft-delete.
- **HR / modification requests** — employees submit changes on completed shifts; Super Admin edit, approve, or **reject** (`reject` + `bulk_reject`); soft-delete + `bulk_delete`.
- **HR / break tracking** — migration `0003`: `TimeEntry.on_break`, `break_started_at`; `start_break` / `end_break` API actions.
- **HR / soft delete** — migration `0004`: `deleted_at`/`deleted_by` on `TimeEntry` and `TimeEntryModificationRequest`; `manage.py purge_soft_deleted_hr` (30-day hard purge).
- **Admin / Employees** — **Users** renamed to **Employees** in nav; add/edit includes status, contact, role, position, employment type, **pay rate** (`UserCreateSerializer` + `employee_profile` PATCH).

### Changed

- **Navigation** — Essentials **Time clock**; Admin **Employees**, **Time & payroll** (superuser); legacy HR routes redirect.
- **HR / modification review** — Super Admin approve applies edits to shift; **reject** marks denied without changing the time entry.

### Removed

- **HR legacy pages deleted** — `TimeHistoryPage`, `EmployeeListPage`, `EmployeeDetailPage`, `SickLeavePage`, old `PayrollHoursPage`, `TimeModificationRequestsPage`; routes redirect to Time clock or Time & payroll.

---

## [2.32.0] — 2026-06-16

User-facing theme: **Processing workspace unmanifested lines, faster queue resume, and tighter check-in UX.**

### Added

- **Inventory / unmanifested processing lines** — `POST …/processing-add-item/` creates pending `row_kind='added'` queue rows (title/brand/model only); check-in follows attach-product-then-check-in like manifest rows; manifest audit rollups exclude added lines.
- **Inventory / delete unmanifested lines** — `POST …/processing-delete-added-row/` removes empty added rows; queue trash icon on added rows only; blocked when check-ins exist.
- **Inventory / processing queue filters** — independent multi-chip OR filters (`open`, `partial`, `done`, `disputes`, `unmanifested`) via `segments` query param.
- **Inventory / processing workspace resume** — sessionStorage restores queue search + open row detail per PO when navigating away and back.
- **Inventory / processing quick recall** — scan-bar search history (10, per order) and horizontal **Recent** row chips (last 10 opened/checked-in rows); client-only, no extra API calls.
- **Inventory / processing refresh** — **Refresh page** on row detail refetches workspace stats, row detail, and product editor caches without browser reload.
- **Inventory / Google search shortcuts** — product editor, add-line dialog, attached product cards, and row details link to Google from title/brand/model/tags.

### Changed

- **Inventory / set-part check-in pricing** — check-in prefill and `processing-row-check-in` default item price/retail scale by product link ratio (`manifestUnits / checkIns`) from row bookmark values.
- **Inventory / added-row detail UX** — removed standalone **Check in…** under Row Details; staff attach or create a product first, then check in from the product card (same as manifest rows).
- **Inventory / Add unmanifested line dialog** — simplified to title (required), model, brand; no immediate item creation or auto-print.

### Fixed

- **Inventory / processing validation** — tests for added-row create/check-in/delete, multi-segment OR filter, set/part price scaling, and manifest audit isolation for unmanifested lines.

---

User-facing theme: **Processing workspace product-linked check-ins and a cleaner prior check-ins workflow.**

### Added

- **Inventory / processing workspace product links** — migration `0066_processingrow_product_links` adds durable product linkage for processing rows/check-ins so staff can attach, remap, and carry product identity through row detail and prior check-in flows.
- **Inventory / prior check-ins table** — new measured column layout (`checkedInHistoryColumnLayout.ts`), flat row history, Product editor links from ID/Brand/Title/Model/Category cells, and inline condition/dispatch/price edits for prior check-in batches.
- **Inventory / processing accounting helpers** — manifest accounting utilities and tests keep split/collapse/check-in quantities aligned in the active processing workspace.

### Changed

- **Inventory / detailed check-in** — simplified product/item workflow, reuse of attached product options, and product draft validation for processing row check-ins.
- **Inventory / processing queue** — tightened column sizing, queue cell labels, filter helpers, and prior-history display; dispatch labels now use proper option capitalization such as **Back storage** and **On shelf / floor**.
- **Inventory / product drawer** — Product management integrates better with processing-row context and row product drafts.

### Fixed

- **Inventory / prior check-ins** — removed Status from the prior check-ins table so staff cannot manually change item status from history rows; Sold remains a POS-controlled status and `processing-patch` rejects manual `status: "sold"`.
- **Inventory / processing validation** — split, collapse, identity, and status-patch tests cover the revised product/check-in behavior.

---

## [2.30.0] — 2026-06-15

User-facing theme: **Inventory Catalog — one search-first page for products, check-ins, and items with in-place edit/create.**

### Added

- **Inventory / Catalog** — staff page at `/inventory/workbench` (nav **Catalog**): shared scan-bar search, Products / Check-ins / Items tabs, split detail panels, URL state (`tab`, `q`, `selected`), and relationship navigation between records. See initiative [`product_item_crud_and_processing`](.ai/initiatives/product_item_crud_and_processing.md).
- **Inventory / ItemCheckIn catalog API** — `GET /api/inventory/item-check-ins/` with searchable catalog serializer, filters (`product`, `item_check_in`, `search`), and dedicated pagination count (no Item list cache bleed); [`test_item_check_in_catalog.py`](apps/inventory/tests/test_item_check_in_catalog.py).
- **Inventory / rich search** — `{product=…; checkin=…; item=…}` filter syntax, URL builders ([`richInventorySearch.ts`](frontend/src/utils/richInventorySearch.ts)), and search history per catalog.
- **Inventory / migrations `0063`–`0065`** — `Item.check_in` FK normalization, drop `ItemCheckIn.item_ids`, index cleanup; see [12_check_in_normalization](.ai/reference/product_item_field_audit/12_check_in_normalization.md).
- **Inventory / catalog UX** — three-way save dialog on price change (print / no print / cancel), `ConfirmDialog` replaces system confirms, copyable ID chips, column-width reset in table toolbar.

### Changed

- **Inventory / catalog consolidation** — replaces separate **Manage Products** / **Manage Items** pages; legacy `/inventory/manage-products` and `/inventory/manage-items` redirect into Catalog with query preserved.
- **Navigation** — Inventory workspace third link labeled **Catalog** ([`navItemCatalog.ts`](frontend/src/navigation/navItemCatalog.ts)).
- **Inventory / money fields** — Retail and Price accept decimal `.` while typing (`sanitizeDecimalPaste`); blur still normalizes to two decimals.

### Fixed

- **Inventory / Catalog tabs** — free tab switching without selection bounce; stat-card clicks filter in place without forced tab changes.
- **Inventory / pagination** — ItemCheckIn list total count no longer reuses Item catalog cache ([`ecothrift/pagination.py`](ecothrift/pagination.py)).

---

## [2.29.0] — 2026-06-15

User-facing theme: **Product and Item catalog CRUD pages, canonical category reset, and product-first check-in from Manage Products.**

### Added

- **Inventory / Manage Products & Manage Items** — staff catalog pages at `/inventory/manage-products` and `/inventory/manage-items` with virtualized tables, scan-bar search, and CRUD drawers (`ProductManageDrawer`, `ItemManageDrawer`); Product modal adds AI suggest, stat cards (# Orders / # Items / On shelf / # Sold with tooltips), and **Check in items** for saved products.
- **Inventory / product-first check-in** — `POST /api/inventory/products/{id}/check-in/` locks catalog identity and creates on-shelf Items via `processing_add_item`; `GET /api/inventory/products/check-in-orders/` lists misfit default + manual check-in POs; `ProductCheckInDialog` with quantity, PO select, item fields, and print; post-check-in navigation to Manage Items with `ids` + `product` filters. See initiative [`product_item_crud_and_processing`](.ai/initiatives/product_item_crud_and_processing.md).
- **Inventory / product suggest** — `POST /api/inventory/products/suggest/` for AI-assisted Product CRUD copy (structured JSON).
- **Inventory / migrations `0061`–`0062`** — product identity cleanup (`0061`); canonical 19-category `Product.category` FK, drop `Product.description` and preprocessing/manifest description columns (`0062`); `canonical_categories.py` helper.
- **Inventory / item catalog filters** — `GET /api/inventory/items/?ids=1,2,3` exact batch filter; default ordering `-checked_in_at`, `-created_at`.
- **Inventory / tests** — [`test_product_check_in.py`](apps/inventory/tests/test_product_check_in.py), [`test_product_suggest.py`](apps/inventory/tests/test_product_suggest.py); `processing_add_item` now records `ProcessingCheckInBatch` for added-row check-ins.

### Changed

- **Inventory / category unification** — single flat `Category` table (19 `TAXONOMY_V1` names); `Product.category` FK replaces string/`category_ref`; Item category derived from product; preprocessing finalize and AI cleanup use canonical category names only.
- **Inventory / Manage Items entry** — **New item** opens Product create (not standalone item drawer); after product create, Manage Products opens with search prefilled to the new product number/title (`productManageCatalogSearchTerm`).
- **Inventory / detailed check-in dialog redesign + true batch editing (owner spec)** — dialog is **Product · Item · buttons**; prior check-in row click **edits** the batch via `POST …/processing-check-in-batch/{id}/update/`; AI suggest auto-applies with per-field **AI ⇄ original** toggles.
- **Inventory / check-in performance** — slim PO fetch for processing mutations (~20s → ~0.2s on large POs); `_bulk_create_checked_in_items` + batch `POST /print/labels` on the print server.
- **Inventory / Prior check-ins table** — inline condition/dispatch edit; Print/Delete only; Expected treated as estimate (over-check-in allowed).
- **Navigation** — Slot C catalog entries for manage-products / manage-items ([`navItemCatalog.ts`](frontend/src/navigation/navItemCatalog.ts)).

### Documentation

- **Product/Item field audit** — planning pack updated through category-unification reset ([`11_category_unification_description_removal_plan.md`](.ai/reference/product_item_field_audit/11_category_unification_description_removal_plan.md)).

---

## [2.28.0] — 2026-06-12

### Changed

- **AI / universal LLM router** — every AI call site now routes through [`apps/core/services/llm_router.py`](apps/core/services/llm_router.py): model resolved per purpose from `.env` (`AI_MODEL_<PURPOSE>`), provider inferred from the model id (`grok-*` → xAI, `gemini-*` → Google, else Anthropic), API key resolved per provider with a clear `LLMConfigError` when missing. Gemini now works for **all** features (previously cleanup-only); chat proxy, suggest item/finalization/formulas, legacy cleanup, buying services (category AI, key mapping, manifest template, title estimate), classifier, and benchmark commands migrated off direct Anthropic SDK use. `llm_chat.py` consolidated into the router; usage logging now covers xAI/Gemini calls. Router tests: [`apps/core/tests/test_llm_router.py`](apps/core/tests/test_llm_router.py).
- **Deploy / env sync** — single entry point `scripts\deploy\env\sync_to_heroku.bat` pushes the repo-root `.envprod` (prod mirror) to Heroku Config Vars: fixed Windows Heroku CLI resolution (`heroku.cmd` vs unix shim), added a prod-sanity guard (refuses dev `DEBUG`/`ALLOWED_HOSTS`/`ENVIRONMENT` values), corrected dry-run secret masking, removed duplicate legacy sync scripts; `.env` / `.envprod` restructured (env-specific top, shared section below).

### Documentation / steering

- **Initiative — preprocessing AI cleanup review** — Session 1 analysis ([`preprocessing_ai_cleanup_review.md`](.ai/initiatives/_archived/_completed/preprocessing_ai_cleanup_review.md)): Step 2 is **offline CSV only** in UI; legacy **`ai-cleanup-rows`** has no Step 2 UI and writes **`ManifestRow`**; Heroku ~30s vs **`ensure_manifest_products_and_items`** per batch; **`apply-cleanup-csv`** all-rows atomic POST risk. Benchmarks on PO 323 (744 rows): Haiku batch 5/10/25; Grok local ~37s @ 16×20. Fable handoff: [`workspace/ai-cleanup-grok/FABLE_REVIEW_offline_vs_webui_ai_cleanup.md`](workspace/ai-cleanup-grok/FABLE_REVIEW_offline_vs_webui_ai_cleanup.md). Synced `.ai/context.md`, `inventory-pipeline.md`, `frontend.md`, `backend.md`.

### Fixed

- **Dev tooling — `test_ai_cleanup`** — fixed stale `vendor_name` / manifest field refs so Anthropic batch benchmarks run on current models.

### Added

- **Inventory / singles & sets — row transforms (P9)** — Item Processor rows can now be reshaped for merchandising (owner spec 2026-06-12; see [`intake_processing_improvements.md`](.ai/initiatives/intake_processing_improvements.md)): **Break apart** (N units × X subitems — 10 cases of 500 plates → 5,000 plates) and **Make set** (K sets of S units with ONE tag per set — candle boxes for churches) via `POST …/processing-break-apart-row/` / `…/processing-make-set-row/` (`product_mode` keep/existing/new). Whole-row transforms rewrite expected quantity in place; partial transforms create a **sub row** (`ProcessingRow.split_parent`/`split_seq`, displayed `#12.1`) sharing the frozen manifest line; every op is recorded in `ProcessingRow.transforms` and `Item.unit_count` stamps physical units per tag (set check-ins report real units; migration `0060_processingrow_split_transforms_item_unit_count`). **Restart row** (`POST …/processing-restart-row/`, two-step confirm) is the coarse v1 undo: deletes the family's Items/batches/sub rows, restores the root from its first-transform snapshot, and deletes transform-created Products only when unreferenced — blocked when items are sold or in POS carts. Per-row Item attribution is family-aware (siblings sharing a manifest line never cross-count: denorm, detail, mixed-product guard, shelf-price push); split rows and collapse groups are mutually exclusive. 18 backend tests ([`test_processing_transforms.py`](apps/inventory/tests/test_processing_transforms.py)); full inventory suite 299 green; frontend tsc + 85 tests green.
- **Inventory / unified item creation** — `ProcessingRow.row_kind` (`manifest` | `added`) links no-manifest items via `item_ids`; `POST …/processing-add-item/` creates Product+Item+added queue row; check-in supports `product_mode` keep/edit/existing/new and quantity overage; added rows appear in the processing table with an **Added** badge (replaces separate unmanifested list).
- **Inventory / Item Processor phases 1–6** — row detail shows expected/checked-in/remaining/overage, checked-in unit table with open-item links, Google search assist, and row-defaults inline edit (`PATCH …/processing-row-patch/`); in-workspace **Add unmanifested item** (PO-scoped, no fake `ManifestRow`); search blob now includes Product number/UPC and checked-in Item SKUs with exact SKU scan open; workspace exposes order **rollups** and **unmanifested_items**; **Create Processing Data** hidden for manifest-linked new-flow orders (`intake_migration` flags).
- **Inventory / intake redesign** — began the north-star intake flow: standardize now creates stable **`ManifestRow`** audit/spine rows and links **`PreprocessingRow.manifest_row_id`**; finalize creates **`ProcessingRow`** bookmarks without deleting ManifestRows or real Items; Item Processor has a new row-level check-in endpoint that creates/matches **`Product`** and creates real **`Item`** rows only when physically checked in.
- **Inventory / Add Item** — standalone Add Item now routes category/model/UPC through Product-first matching/creation while keeping `Item` as the physical unit; `retail_value` maps to `Item.unit_retail`.
- **Inventory / Add Item AI** — AI Suggest now returns suggested **retail/MSRP**, optional **search tags**, and a **Google item** query/link; durable tags save conservatively to `Product.specifications.search_tags`, and row-level check-in can reuse the same tag contract from `ProcessingRow.search_tags`.
- **Inventory / ops** — added `classify_intake_redesign_orders` dry-run command to classify orders into migration safety cohorts before any cleanup.
- **Inventory / Item Processor — detailed check-in** — `ProcessingCheckInDialog` rebuilt: header quantity stepper, product modes (new/prior/existing/keep/edit), user-triggered AI suggest/apply, compact title/brand/model, emphasized identifiers/tags/notes, hover full-value tooltips.
- **Inventory / Item Processor — row defaults UX** — manifest toolbar pills for identifiers, tags, and notes with larger type; title/brand/model compact; hover tooltips on truncated values.
- **Inventory / product matching backend (P1)** — staging rows gain `match_candidates` (scored suggestions: UPC → `VendorProductRef` → exact title/brand), `final_matched_product` (decided match; null = believed new), and `match_source` (auto/staff; staff never auto-overridden); `apply-cleanup-csv` auto-generates candidates and UPC-exact hits auto-select; `preprocessing-review` GET/PATCH exposes and accepts match decisions; finalize copies the decided match to `ProcessingRow.matched_product`, and workspace denorm refresh now **preserves** ProcessingRow's own match instead of overwriting from `ManifestRow`. Design: `.ai/reference/product_identity/product_identity_design.md`.
- **Inventory / Final Decisions UI (P2)** — Step 3 renamed **Final Decisions** with product match column (`PreprocessingMatchCell`: candidate chips, inline catalog search, Confirm/New product/Same-as-row); `POST …/regenerate-match-candidates/`; review GET adds `matched_product_detail` + `same_product_row_numbers`; bulk pricing toolbar uses anchored AI scaling (Adjust % / Target total) and **% of retail** mode (skips rows with no base — never writes `$0.00`); workspace row detail prefers `ProcessingRow.matched_product` over legacy manifest match.
- **Inventory / workspace identity precedence (P3)** — `coalesce_processing_row_identity` drives product-wins display on workspace list + row detail when `ProcessingRow.matched_product` is set; list hydrates minimal nested `product`; detail adds read-only **`manifestEvidence`** (vendor claim); check-in dialog defaults to **`keep`** when row has a decided product; **`search_string`** keeps raw row tokens plus product augment (G1); denorm rebuilds `products_by_id` after legacy manifest backfill so product tokens land in the same pass.
- **Inventory / split / N-products (P4)** — `ProcessingRow.distinct_product_count` denorm + list **`distinctProductCount`**; queue/detail **N products** chip when ≥2; quick check-in blocked on mixed rows (backend 400 + UI tooltip); checked-in history grouped by product; **`POST …/processing-check-in-batch/{id}/remap-product/`** remaps batch Items atomically; denorm recomputes primary **`matched_product`** to most-units product when dispositioned items exist.
- **Inventory / collapse / check in together (P5)** — workspace list **`sameProductRowNumbers`** peer hints; **Group by product** queue toggle; multi-select + **`CheckInTogetherDialog`**; **`POST …/processing-check-in-together/`** checks in ≥2 same-`matched_product_id` rows atomically (shared condition/price/dispatch; per-row qty; Items keep own **`manifest_row_id`**; no manifest merge writes).
- **Inventory / manifest match deprecation (P6)** — **`POST …/processing-assign-shared-product/`** sets **`ProcessingRow.matched_product_id`** only (no manifest/Item mutation) when multi-selected rows need aligned hints before **Check in together**; **`processing_merge_rows`** / **`MergeModal`** removed; **`POST match-products`** returns **410 Gone**; denorm + row detail no longer fall back to **`ManifestRow.matched_product`**; **`ensure_manifest_products_and_items`** / check-in queue bootstrap sync ProcessingRow hints only.
- **Inventory / check-in & add-item overhaul (P8)** — speed-to-check-in pass per owner spec (buttons over dropdowns; ≤2 clicks + Print on the normal path): **Detailed check-in dialog** replaces its three dropdowns (product action, condition, dispatch) with always-visible **segmented buttons** (`SegmentedButtons`) and shows an **"affects X items across Y orders"** warning when editing a shared product (new `GET /api/inventory/products/{id}/usage/` + `useProductUsage`; fetched only when "Edit linked" is picked — nothing loads on dialog open). **Quick check-in** on a row with no decided product/prior batch now asks explicitly via `QuickCheckInProductPrompt` (New product from row / Existing catalog product / Detailed) instead of silently creating one. **Row detail** moves Row defaults to the **top** of the body (expanded; collapsible) so staff see what they're dealing with before checking in. **Add Item is ONE model everywhere:** the workspace "Add unmanifested item" dialog now hosts the Items-page `ItemForm` (AI suggest, taxonomy category, validation) via `submitOverride` into the existing processing-add-item pipeline (workspace patch + label print + open detail, no refetch), `ItemForm` create is **quantity-aware** (1–500 identical units, one label each), and **`POST /api/inventory/items/` accepts `quantity`** — when the PO is workspace-enabled it routes through `processing_add_item` so units land in the queue as a first-class Added row (response gains `created_count` + `created_items`). 8 new backend tests ([`test_item_create_unified.py`](apps/inventory/tests/test_item_create_unified.py)). **Perf:** `useProductSearch` debounced (250ms, keep-previous results) so product search is one request per pause instead of per keystroke; locked-PO `ItemForm` hosts skip the PO list/detail fetches.
- **Inventory / collapse rows (P7)** — multi-selected same-product manifest rows can now **collapse into one queue row**: `ProcessingRow.collapse_master` self-FK (migration `0059`; presentation + check-in distribution only — manifest untouched), **`POST …/processing-collapse-rows/`** (`product_mode` keep/existing/new — existing/new delegate to assign-shared-product) and **`POST …/processing-uncollapse-rows/`**. The master (lowest row number) shows **combined** qty (`collapsedGroup` rollup in workspace payloads); members are hidden by default (**Show collapsed rows** filter toggle reveals them indented `↳`); check-ins on the master **fill earlier rows first** (5/3/7 + check-in 10 → 5+3+2; overage lands on the last row; `check_in_batch_ids` lists every batch) and members reject direct check-in. Queue bulk bar gains **Collapse rows** / **Uncollapse**; mixed-product selections route through the shared-product dialog in collapse mode (pick existing or **New product from row #N**, one step). **Group-coherent everywhere (owner bug report — detail "Expected" showed only the first row):** the master's **`queue_status` is denorm'd from GROUP totals** (fill-in-order fills the master first, so its own-items status would read `checked_in` and `hide_checked_in`/segment filters would drop a half-checked group from the queue — including when a later check-in touches members only); the master's **row detail** carries `collapsedGroup` plus **every member's items and check-in batches** with a group-level status; the client computes all qty displays/caps from one **`effectiveRowQty`** helper (detail header tiles, quick check-in cap + "Left after", detailed-dialog pills/title — 5/3/7 shows **Expected 15**); a **"⊟ Rows 1, 2, 3 as one"** chip marks group detail; opening a **member** row (e.g. SKU scan) redirects to its master; bulk **Check in together** / **Assign shared product** exclude collapse-involved rows (uncollapse first); the **queue table's Qty cell and qty sort** also use the combined group numbers (the cell rendered raw row fields and missed the first fix). 15 backend tests incl. the owner's 5/3/7→10 example ([`test_processing_collapse_groups.py`](apps/inventory/tests/test_processing_collapse_groups.py)).
- **Inventory / check-in — 500-unit cap removed (owner ruling)** — quantity is no longer silently clamped to 500 anywhere (quick check-in, detailed dialog, check-in together, add-item, `POST /items`): staff can check in thousands at once. Above **100 units** a confirmation interrupts ("You are about to check in X items"), and when labels will print the staffer must type the exact phrase **`PRINT <qty>`** to start the run (`LargeCheckInConfirmDialog` + `largeCheckIn.ts` helpers, unit-tested). The only hard limit left is a **10,000 per-action fat-finger backstop** (`MAX_CHECK_IN_QUANTITY`) that returns an explicit 400 — never a silent clamp (501-unit check-in and 10,001 rejection covered by tests).
- **Inventory / Step 2 web AI cleanup** — staff can click **Run AI Cleanup** again: new **`POST …/ai-cleanup-batch/`** (≤25 staging row ids → one Anthropic call with a 25s client timeout → `PreprocessingRow.ai_*` merge + `final_*` snapshot via shared **`services/ai_cleanup.py`**; `ai_cleanup_generation` guard discards stale saves), **`GET …/ai-cleanup-status/`** now returns **`uncleaned_row_ids`** + `generation` for partition/resume, and fast idempotent **`POST …/ai-cleanup-complete/`** owns match candidates + `ai_cleaned_at`/`preprocess_status`. New **`WebAiCleanupPanel`** runs a browser worker pool (`utils/aiCleanupPool.ts`: batch **10**, concurrency default **4** / cap 8, per-batch retry ×2 with backoff, pause/resume, progress + rows/s + ETA); offline CSV moves under a Step 2 **Advanced** disclosure. Architecture: Fable verdict (initiative [`preprocessing_ai_cleanup_review`](.ai/initiatives/_archived/_completed/preprocessing_ai_cleanup_review.md)).
- **Inventory / chunked offline apply** — **`POST …/apply-cleanup-csv/`** accepts **`partial: true`** (staging only): per-chunk validation + atomic apply without the all-rows coverage gate; toolbar **Run Cleanup** now posts **50 rows per chunk** then calls `ai-cleanup-complete`, so one bad row fails its chunk of 50 — not a 744-row PO — and large applies can't hit the Heroku ~30s router cut. Full (non-partial) apply still enforces exact coverage.
- **Dev tooling / intake regression loop** — `scripts/dev/reset_intake_test_env.bat` + `manage.py reset_intake_test_po` (`services/intake_test_reset.py`): prod-schema pull → migrate → purge PO WLMRT-OJU-3V74 pipeline artifacts → restore post-CSV-upload for repeatable end-to-end intake testing. Manifest resolves storage → rebuild from `PreprocessingRow.raw_row` → validated workspace fixture (cleanup-export-format and row-count-mismatch fixtures rejected); dev-only guard; tests use in-memory storage and an isolated fixture cache. See `.ai/extended/development.md`.

### Changed

- **Ops / Heroku web dyno** — gunicorn moved to threaded workers (**`--worker-class gthread --workers 2 --threads 8`**): AI-cleanup batch requests are ~95% network wait, so threads give ~16 concurrent request slots and the browser pool can't starve POS/staff traffic on the 2-worker dyno.
- **Inventory / Final Decisions — pricing-first toolbar + compact table** — helper text removed; bulk pricing is now four one-click ops (**= AI**, **= Ideal**, **−5%**, **+5%**) plus a single **Target $** field (Scale-AI/%-of-retail mode toggle removed); **all bulk ops apply to the current filter** (no filter = whole order) with a targeted-row-count chip and **Clear filters**; new **Set condition… / Reset to AI condition** bulk control; rows are single-line (description moved into the title hover), with **AI/Std layer values on hover** for title/brand/model/condition; **Ideal (Δ%)** is its own column; units display with thousands separators; **Refresh matches** renamed **Re-match products** with an explanatory tooltip. Follow-up pass: price fields **prefill the AI price** when no final price is set, are wide enough for `$x,xxx.xx` (number spinners hidden), and **Target order total $** now scales every row's **current** price across the **whole order** (ignores filters; Set embedded in the field; Enter applies) with **cent-residual distribution** so the achieved total lands exactly on target (`exactTargetPrices`, unit-tested); toolbar restructured (full-width search row + grouped Price/Target/Cond. ops row; **Re-match products** and **Reset to AI** buttons removed — candidate generation still auto-runs once on first entry); empty search results keep the toolbar + show an inline Clear filters; header shows **order number only** in the selector with **Vendor + Load description** facts beside it (Processing-header style); match popover now separates **Remove match** (back to undecided — `match_source: ''` unset supported by the review PATCH) from **New product** (staff decision); **Step 3 load slimmed**: whole-order totals sweep runs once per order at `page_size=500` (server cap raised from 100) instead of re-sweeping on every keystroke/match click, the cleanup-ids sweep is gated to Step 2, and bulk prefetch merges instead of clobbering the totals map (also fixes stats/Target $ reflecting the filtered subset instead of the whole order). (Owner Step 3 feedback passes, 2026-06-10.)
- **Inventory / legacy `ai-cleanup-rows`** — returns **410 Gone** on staging-active orders (it created Products/Items pre-check-in and wrote `ManifestRow` listing fields — both forbidden by the product-identity design); still works for legacy non-staging orders; full removal after soak. Frontend `aiCleanupRows` / `useAICleanupRows` (already caller-less) deleted.
- **Inventory / reports** — category and retail reporting paths now derive category from Product/ManifestRow and use `Item.unit_retail`, avoiding stale `Item.category` / `Item.retail_value` assumptions.
- **Inventory / workspace list + detail (P3)** — queue and row detail **title/brand/category/UPC** now show coalesced product-wins identity when matched (bookmark/manifest wording may differ); row-default pills display the same coalesced values while **`PATCH …/processing-row-patch/`** still writes bookmark columns only.
- **Inventory / check-in (P3)** — `POST …/processing-row-check-in/` no longer writes **`ManifestRow.matched_product`**; match resolution uses prior batch product → **`ProcessingRow.matched_product`** only (manifest read fallback removed from resolution).
- **Inventory / check-in (P4)** — mixed-product rows (≥2 distinct checked-in products) reject implicit quick check-in; staff must use Detailed check-in with explicit **`product_mode`** + **`product_id`** (or **`new`**).
- **Inventory / Item Processor** — Create Processing Data is now presented as a legacy compatibility build for bookmark-only orders; new linked ProcessingRows can check in directly from row detail.
- **Inventory / Item Processor — quick check-in** — always posts `POST …/processing-row-check-in/`; reuses latest batch **`product_id`** when the row has at most one product; disabled when mixed.
- **Inventory / Item Processor — queue (P5)** — checkbox multi-select, same-product peer chips, **Group by product** filter toggle, and bulk **Check in together** (replaces legacy merge CTA on same-product selection).
- **Inventory / manifest match fields (P6)** — deprecated **`ManifestRow.matched_product`**, **`match_status`**, **`match_candidates`**, **`ai_match_decision`** (help_text + docs); staff identity flows use **`PreprocessingRow.final_matched_product`** / **`ProcessingRow.matched_product`** only; legacy **`match-products`** POST disabled.

- **Inventory / Final Decisions — virtualized client-side table (Processing-queue strategy)** — one whole-order load (2 requests at 500/page, minimal fields now incl. scalar `ai_*`/`standard_*` for tooltips + AI-condition reset) feeds a `@tanstack/react-virtual` table: instant client-side search, no pagination, no double scroll, memoized rows. Candidate matching is **never** triggered from this page (generated once at AI-cleanup completion; auto-regen effect + `regenerateMatchCandidates` frontend surface removed). New clickable **AI** and **Ideal (Δ%)** reference columns on the right — click either to apply that price to the row (AI = row-specific model estimate; Ideal = retail-ratio formula). Saves no longer trigger a refetch (client merge + PATCH summary). Follow-up: processing-style fixed-viewport layout (table body is the only scroller), 3-state column sorting on all data columns, zebra striping, rows compacted to 34px, condition column/select widened.

- **Inventory / assign shared product — new product mode** — `POST …/processing-assign-shared-product/` accepts **`product_mode: new`**: creates a catalog Product seeded from the first selected row's bookmark fields (or payload overrides) and assigns it to all selected rows — the owner-approved pre-check-in Product creation for the "same item, no catalog product yet" case. Dialog gains **"New product from row #N"**. Queue **Qty** column widened (no more ellipsis).

### Fixed

- **Inventory / web AI cleanup — model echoed `ideal_price` instead of pricing** — the batch payload included each row's `ideal_price` and the prompt said to use it as "pricing context"; on PO 323 the model copied it verbatim on **744/744 rows**, so AI prices were never independent estimates. `ideal_price`/`base_cost` are no longer sent; raw responses now logged (INFO size / DEBUG body). Superseded same day by **leashed scaler pricing** (owner design): the model outputs only `retail_suspect` (×10/×100 typo flag — flagged rows get NO price, just a `RETAIL_SUSPECT` soft flag) plus two bounded judgment scalers (`m_resale` 0.05–1.10: real resale fraction of claimed retail; `m_saleability` 0.05–1.00: thrift-channel fit for industrial/parts/warranty/hygiene goods); the server computes `price = unit_retail × m_resale × m_saleability × qty_mult × condition_mult` from deterministic tables and records the full multiplier breakdown in `ai_status.pricing` for audit. Quantity now sent to the model; gold examples teach LEGO-near-retail, industrial parts, inflated-luxury, and retail-typo cases. **Provider switch:** web cleanup now defaults to **`grok-4.3`** (xAI, OpenAI-compatible `api.x.ai/v1`; provider inferred from model id — `grok-*` → xAI, else Anthropic; `XAI_API_KEY` env with dev fallback to the workspace harness key file); batch size raised to **25 rows/request** (server cap 60) since grok-4.3's 1M context handles it; per-request `model` override still works for Claude models.
- **Inventory / stale-state bug sweep (same class as the finalize-rewind guard)** — (1) **Cancel cleanup** cleared only `ai_*`, leaving the `final_*` snapshot, match candidates/decisions, and the order's "cleaned" flags intact — Final Decisions kept showing cleaned data on a supposedly un-cleaned order; it now does the full layer clear (ai_* + final_* + match fields) and resets `ai_cleaned_at`/`preprocess_status`, mirroring the timeline undo. (2) **`ai_cleanup_generation` was not bumped** by the "Before AI cleanup"/"Before finalize" timeline undos or by finalize itself — with the new web batch pool, an in-flight batch could save straight through an undo or overwrite Final Decisions edits after finalize; all three now bump the generation so in-flight batches discard. (3) **Re-uploading a manifest** deleted all staging rows but left `standardized_at`/`ai_cleaned_at`/`preprocess_status` untouched (order claimed "cleaned" with zero staging) and was allowed on finalized orders; upload now 409s when finalized and resets the flow flags otherwise. Regression tests for all three; flaky `BucketFieldEditor` test stabilized (`userEvent` delay removed).
- **Inventory / product matching — 97s → 0.3s on large POs** — `generate_match_candidates_for_order` ran a per-miss `iexact` fallback query for every unmatched UPC and title; on a 744-row PO against the 185k-product backfill catalog that was ~1,500 sequential un-indexed scans (~97s), re-triggered on every Final Decisions visit by the auto-regen effect. Replaced with one `Lower()`-annotated `IN` query per tier (3 scans total, ~0.3s); case-insensitive semantics preserved and covered by the existing 21 matching tests.
- **Inventory / intake undo (manifest spine)** — `intake_undo` no longer treats new-flow **`ManifestRow`** spine rows as legacy blockers: **Before standardize** undo deletes spine rows and clears staging layers while keeping the uploaded CSV; **Before AI cleanup** and **Before finalize (bookmarks)** undo work with spine rows present; blocks remain for processing bookmarks and existing Items ([`intake_undo.py`](apps/inventory/services/intake_undo.py)).
- **Inventory / intake undo — "Before finalize" rewind unblocked for new-flow orders** — the guard blocked whenever bookmarks were manifest-linked, but since the redesign finalize *always* links bookmarks at creation, so the rewind was impossible on every new-flow order. Now blocks only on real downstream facts (Items or **check-in batches**); the rewind also **preserves all Final Decisions edits** (prices, matches, listing fields — `final_*` is written pre-finalize now, so nulling it was stale behavior) and deletes only the `ProcessingRow` bookmarks. Linked-bookmark and batch-blocker test coverage added.
- **Inventory / ensure_manifest + legacy queue (P6 audit)** — `ensure_manifest_products_and_items`, `_build_check_in_queue_from_manifest`, `sync_manifest_row_outputs_to_items`, and `create-items` batch groups now prefer **`ProcessingRow.matched_product`** over legacy **`ManifestRow.matched_product`** when both exist; manifest match FK is never overwritten.
- **Inventory / P6 holistic review** — assign shared product now rejects rows with checked-in units of a different product (denorm would have silently reverted the hint); manual-review sync no longer re-points Items to a single product (protects P4 split rows; identity re-points go through check-in modes / batch remap); legacy chunk build no longer wipes a bookmark's decided match when creating its `ManifestRow` (one-way bootstrap only).
- **Inventory / Add Item** — fixed item detail white-screen after creating an item and fixed AI Suggest 500s caused by nonexistent `Item.category` queries.
- **Inventory / Item Processor — quick check-in** — fixed "Item already dispositioned" when a prior checked-in item was auto-selected (workspace called `processing-print-and-check-in` on an already checked-in unit).
- **Inventory / Item Processor — queue table** — fixed stray sort-icon dot before the **Brand** column header.
- **Inventory / Item Processor — row defaults (Rule 1)** — row-default edits (`PATCH …/processing-row-patch/`) no longer mirror onto the linked **`ManifestRow`** (title/brand/retail/condition/identifiers/…); the manifest stays the frozen vendor claim, so the **Vendor claim** evidence block shows what the vendor actually said. Regression test added; validation-matrix tests that asserted the old sync flipped to assert manifest-frozen. (Fable audit F1 — [`fable_product_matching_audit.md`](.ai/reference/product_identity/fable_product_matching_audit.md).)

### Removed

- **Inventory / dead frontend hooks** — `useClearManifestRows` / `useClearPricing` (+ `clearManifestRows` / `clearPricing` API fns and response types) deleted: legacy "Undo Step" hooks with no callers, superseded by the intake timeline undo. Backend endpoints retained as admin utilities.
- **Inventory / legacy match flow dead code (Fable audit F2)** — deleted the unreachable `POST …/undo-product-matching/` endpoint (cleared only deprecated `ManifestRow` match columns; no page called it) and the unmounted legacy panels **`ProductMatchingPanel`**, **`MatchReviewPanel`**, **`FinalizePanel`**, plus the orphaned frontend surface: `matchProducts` / `getMatchResults` / `reviewMatches` / `undoProductMatching` API fns (the latter three pointed at endpoints that no longer exist or return 410), `useMatchProducts` / `useMatchResults` / `useReviewMatches` / `useUndoProductMatching` hooks, their payload/response interfaces, `MatchStatus` / `AIMatchDecision` / `MatchCandidate` types, unread `ManifestRow` match fields on the TS interface, and orphaned `matchResults` query-key invalidations.

---

## [2.27.2] — 2026-06-01

User-facing theme: **Blog polish** — tighten the blog landing copy and keep draft URLs from showing `untitled-post` after a title change.

### Changed

- **Frontend / public blog** — `/blog` hero copy now reads **Founder Notes**, **The Eco-Thrift Journal**, and the shorter transparency-focused description; SEO description matches the visible page copy.

### Fixed

- **Frontend / Blog Studio** — draft/scheduled post URL previews now use the current title-derived slug until first publish, and autosave continues sending `slug: ''` for unpublished posts so the backend regenerates from the title instead of retaining `untitled-post`.

---

## [2.27.1] — 2026-06-01

User-facing theme: **Blog Studio polish** — rename series in the Publish panel and align studio chrome with Bold Modern sage accents.

### Added

- **Frontend / Blog Studio** — inline **series rename** next to the Series dropdown (saves on blur or Enter via `PATCH /api/blog/series/<id>/`); create-series still uses the existing prompt.

### Changed

- **Frontend / Blog Studio** — studio chrome accents (mark, kicker, slug, toolbar active state, links, blockquotes, focus rings, primary publish button) now use the sage **Bold Modern** blog accent instead of clay.

---

## [2.27.0] — 2026-06-01

User-facing theme: **Blog Studio** — a Super Admin-only writing room in the staff dashboard, plus a database-backed public blog so posts can be drafted, scheduled, and published without a code change. Begins initiative [`blog_studio.md`](.ai/initiatives/_archived/_completed/blog_studio.md).

### Added

- **Backend / blog** — new app **`apps.blog`** (`/api/blog/`): models `BlogSeries`, `BlogPost`, `BlogPostRevision`, and `BlogImage` (backed by `core.S3File`). A single **`BlogPost.objects.live()`** manager (published, or scheduled with a past time) is the one visibility source shared by the public list, detail, Home, and sitemap, so **scheduling works at request time with no worker/cron**. Slugs auto-generate from the title and **lock once a post is first published** (protects live URLs). `body_html` is **sanitized server-side at save time with `bleach`** (explicit tag/attribute allow-list) before it is ever rendered with `dangerouslySetInnerHTML`; TipTap `body_json` stays the editable source of truth and `body_text` is derived for word/read counts. Public `AllowAny` read endpoints (live list, detail-by-slug, active series) + a host-agnostic **image proxy** (`images/<id>/`, keeps S3 private). Each staff save snapshots a **revision**.
- **Backend / auth** — new permission **`IsSuperAdmin`** (Django `is_superuser`) and `is_superuser` now exposed (read-only) on `GET /api/auth/me/`, gating owner-only tooling.
- **Backend / seeding** — `python manage.py seed_initial_blog_posts` (idempotent) imports the three founder posts (`navigating-growth`, `turns-two`, `our-vision`) under an **Early days** series, uploading their hero art to storage.
- **Frontend / staff** — **Blog Studio** at a standalone full-screen route **`/blog-studio`** (outside `MainLayout`; `ProtectedRoute` + new `SuperAdminRoute`), **lazy-loaded so the net-new TipTap editor ships as its own chunk and never enters the main staff bundle**. A superuser-only **`Blog studio`** item sits at the bottom of the Admin workspace and **opens in a new window** (`openInNewWindow`; `superuserOnly` nav filtering). The three-pane studio (Library · writing desk · Publish cabinet) follows the refined Blog Studio layout with the **Bold Modern** typography group (DM Serif Display + DM Sans): WYSIWYG TipTap editor with formatting toolbar + inline image upload, debounced **autosave** (slug tracks the title until first publish), hero image replace, excerpt, series **create/continue**, native date+time **scheduling**, social/SEO preview, and **publish / schedule / save draft / duplicate / archive** actions.
- **Frontend / staff authoring tools** — Blog Studio now has reader preview, rich paste cleanup, selection-aware word/character counts, shortcut hints, callouts, tables, safe no-iframe link cards with removable selected-card controls, image alignment/size controls, code/pull-quote/drop-cap/columns blocks, and portal-safe color/highlight swatches.
- **Frontend / public blog** — the blog is now **database-backed**: `frontend-public` fetches via `fetchBlogPosts` / `fetchBlogPost` / `fetchBlogSeries`; `BlogPage`, `BlogPostPage`, `HomePage` ("Notes from Bill"), and `PostCard` read the API with loading/empty states. Post bodies render the sanitized `body_html` with extended `.abody` article CSS (h2/h3, blockquote, lists, links, images), and SEO/JSON-LD use API data.

### Changed

- **Backend / sitemap** — `/sitemap.xml` blog URLs are now generated from `BlogPost.objects.live()` (the hardcoded `_SITEMAP_BLOG_SLUGS` list is gone).
- **Backend / redirects** — `apps.core.middleware.rewrite_legacy_path` maps the known legacy Shopify blog article handles (e.g. `…/what-we-have-accomplished-so-far` → `/blog/navigating-growth`) to their new slugs instead of the generic `/blog` list.
- **Frontend / public** — static `BlogPost`/`POSTS` content removed from `frontend-public/src/data/content.ts` (now DB-backed).
- **Frontend / blog typography** — public blog list/article rendering and Blog Studio preview/editor styling now use the **Bold Modern** group (DM Serif Display + DM Sans, sage accent/drop cap, soft green highlight wash), updating old published blog posts through CSS without rewriting their stored HTML.
- **Dependencies** — added `bleach` (Python, server-side HTML sanitization) and TipTap packages to the staff app (`@tiptap/react`, `@tiptap/pm`, `@tiptap/starter-kit`, `extension-link`, `extension-image`, `extension-placeholder`, `extension-underline`, `extension-table`, `extension-table-row`, `extension-table-header`, `extension-table-cell`).

### Fixed

- **Frontend / Blog Studio** — color/highlight picker chips now render inside MUI popovers (portal-safe swatches), and selected link cards no longer navigate in edit mode before the owner can remove them.

### Deploy

- After deploy, run **`python manage.py seed_initial_blog_posts` once on production** to import the three existing posts (idempotent; skips slugs that already exist). Until then the public blog will be empty.

### Documentation

- **`public_website`** initiative parked in [`.ai/initiatives/_archived/_pending/public_website.md`](.ai/initiatives/_archived/_pending/public_website.md) (Session 7 closed; no active initiative on index). Resume notes: deploy, prod `seed_shop_categories`, Helcim + email.

---

## [2.26.0] — 2026-05-30

User-facing theme: **Public website — Phases 0–4** (hostname split + marketing site + curated catalog + in-store-pickup checkout + launch hardening). The public domains (`ecothrift.us`, `www.ecothrift.us`) now serve the new public Eco-Thrift storefront — marketing pages, a live hand-curated **Shop** (browse, product detail, cart), and **online checkout** (in-store pickup at Canfield) with staff order management — instead of the staff dashboard login; the staff dashboard stays on `dash.ecothrift.us`. Launch hardening includes SEO metadata, a sitemap, redirects from old Shopify URLs, and code-split loading. (Card charging is stubbed pending a payment processor; orders are placed end-to-end and payment is arranged by staff.)

### Added

- **Backend / public site** — `apps.core.middleware.PublicSiteMiddleware` host-based routing: serves the public site on the public hosts (the built public SPA when present, else a Django-rendered holding page at `apps/core/templates/public/holding.html`), enforces a canonical host with a **301 redirect** (`www` → apex), and passes `/api/`, `/static/`, `/assets/`, `/media/`, `/db-admin/` through untouched. New settings **`PUBLIC_SITE_HOSTS`** / **`PUBLIC_SITE_CANONICAL_HOST`** (production defaults to apex + www; empty in local dev so the dashboard is unaffected). Begins initiative [`public_website.md`](.ai/initiatives/public_website.md).
- **Frontend / public site** — new **`frontend-public/`** Vite + React + TypeScript app (separate build from the staff dashboard, so shoppers never download the staff bundle). Marketing pages built from real store copy: **Home, Blog list + post**, **Visit, Sell**, and a branded **404**, with the storefront design system (Spectral/Manrope, brand greens), shared header/category-subnav/footer, and per-page titles + meta description for SEO. Built assets are served at `/static/site/*`; the SPA `index.html` is served on the public hosts via `PublicSiteMiddleware`.
- **Backend / web catalog** — new app **`apps.webstore`** (`/api/webstore/`): models `WebListing` + `WebListingImage` for a hand-curated catalog (optional links to `inventory.Category` / `inventory.Item`; condition, price, compare-at, stock, draft/published/archived, featured). Public `AllowAny` API — catalog list (category/search/sort/featured/on-sale/available filters), detail-by-slug, category counts — plus an **image proxy** (`images/<id>/`) that keeps S3 private (302 → short-lived presigned URL, streams in local dev). Staff `IsStaff` CRUD via `WebListingViewSet` with multipart photo upload / reorder / delete.
- **Frontend / staff** — new **Web store** admin area (Admin workspace, `storefront` icon, `/admin/web-store`, Manager/Admin): DataGrid list + create/edit dialog (category, condition, price/compare-at, stock, status, featured, SKU, description) with inline photo upload and delete.
- **Frontend / public shop** — the Shop is now a live catalog: category sidebar with counts, sort + search, sale/sold-out badges, product **detail** pages (`/shop/:slug`) with image gallery and quantity, and a persistent **client-side cart** (drawer + header button, `localStorage`).
- **Backend / orders + checkout** — `apps.webstore` gains `Order` + `OrderLine` (auto `ETW#####` numbers; statuses pending/paid/fulfilled/cancelled; payment provider/status/reference; pickup/ship + address; money snapshot). Public `AllowAny` **`POST checkout/`** validates the cart, **atomically reserves stock** (409 on oversell), computes flat-rate shipping + Nebraska sales tax, creates the order, and runs a **provider-agnostic payment layer** (`payments.py`) — a `manual` stub records the order awaiting payment now, with a `Helcim` provider ready to wire by config (no Stripe). **`GET order-status/<number>/`** for public lookup. Best-effort **order-confirmation email** (console backend by default). Staff `IsStaff` `OrderViewSet` (list/retrieve, editable payment status/reference + staff note) with a `set-status` action that **restocks** on cancel. New settings `WEBSTORE_PAYMENT_PROVIDER`, `WEBSTORE_SALES_TAX_RATE`, `WEBSTORE_SHIP_FLAT`, `WEBSTORE_ORDER_NOTIFY_EMAIL`, `EMAIL_BACKEND`, `DEFAULT_FROM_EMAIL`.
- **Frontend / public checkout** — new **`/checkout`** (contact, in-store pickup summary, order summary) and **`/order/:number`** confirmation (status, totals, fulfillment, emailed-to). The cart drawer's primary action is now **Checkout** (replacing reserve-by-email).
- **Frontend / staff** — new **Web orders** admin area (Admin workspace, `receiptLong` icon, `/admin/web-orders`, Manager/Admin): DataGrid (order/date/customer/status/payment/fulfillment/total with filters + search) and a detail dialog with line items, totals, customer/shipping info, status action buttons (mark paid / fulfilled / cancel), and editable payment status/reference + internal staff note.
- **Public site / SEO + launch hardening** — per-route metadata via a new `useSeo` hook (title, description, **canonical** URL, **Open Graph** + **Twitter** cards, `robots`) with **JSON-LD** structured data (Store/LocalBusiness on Home + Visit, Product on listing pages); **`/sitemap.xml`** (marketing pages + blog posts + every published listing) and **`/robots.txt`** served on the public host; **301 redirects from old Shopify URLs** (`/products`, `/collections`, `/blogs`, `/pages/*`, `/cart`, `/account`) merged with the canonical-host redirect so legacy links resolve in one hop; an SVG **favicon** + `theme-color`; and **route code-splitting** (smaller initial download). Checkout, order, and 404 pages are `noindex`. Optional privacy-friendly **Plausible analytics**, off unless `VITE_PLAUSIBLE_DOMAIN` is set at build.

### Changed

- **Build / deploy** — root `heroku-postbuild` now also installs and builds `frontend-public/` (`STATICFILES_DIRS` collects it under `STATIC_ROOT/site`); `.gitignore` ignores `frontend-public/{node_modules,dist,.vite}`.
- **Public site / store facts** — retail location updated to **Eco-Thrift — Canfield** (8425 W Center Rd, Omaha NE 68124; Mon–Sat 9–6, closed Sun; (402) 881-9861); removed the closed **8072 H St** warehouse block from Visit + holding page.
- **Public site / shop categories** — storefront taxonomy aligned to **`TAXONOMY_V1_CATEGORY_NAMES`** (19 categories); `apps/webstore/shop_categories.py` + `manage.py seed_shop_categories`; legacy Shopify `/collections/*` 301s map to taxonomy slugs.
- **Public site / checkout UX** — pickup-only on the storefront (removed ship option and nationwide-shipping copy); **Sell** page is a “coming this summer” placeholder; prominent sticky **under construction** banner; high-res header/footer logos; embedded **Google Maps** on Visit; three founder blog posts with photos; dev **`start_servers.bat`** also runs public Vite on **:5174**.
- **Public site / pre-deploy polish** — removed global category **subnav** (shop categories only on `/shop` sidebar — fixes horizontal scroll); removed outdated **daily markdown / 5%** pricing copy sitewide; **Get directions** uses the Google **place pin** (`retailMapsDirectionsUrl`, not street-address search); Visit address block uses stacked labels; dropped “Near S 84th…” line; holding page aligned (see [`public_website.md`](.ai/initiatives/public_website.md) Session 7).

### Documentation

- Initiative **[`public_website.md`](.ai/initiatives/public_website.md)** (Phases 0–4 code-complete); steering in **`.ai/context.md`**, **`.ai/extended/frontend.md`**.

---

## [2.25.0] — 2026-05-30

User-facing theme: **Staff nav workspace sidebar** — lifecycle workspaces replace the accordion nav; shared links stay in the workspace you clicked from; unused staff pages trimmed.

### Added

- **Frontend / staff nav** — **Slot C workspace sidebar** (252px): pinned Essentials (Dashboard, Employees) + lifecycle workspaces **Buying → Processing → Restoration → Floor → Cashier → Admin**; **Alt+1..6** shortcuts; workspace persistence (`ecothrift.navC.workspace.v1`). Shared module: `frontend/src/navigation/`. Bake-off switcher and Classic/Composer/Slot B variants removed. See archived initiative [`staff_nav_redesign.md`](.ai/initiatives/_archived/_completed/staff_nav_redesign.md).
- **Frontend / restoration** — TARS placeholder at `/restoration/tars` (Test, Assemble, Repair, Salvage workflows coming later).

### Changed

- **Frontend / staff nav** — Sticky workspace: sidebar clicks pass `navFromSidebar` and keep `selectedWorkspaceId`; external URL entry (bookmark, refresh, address bar) resolves the **lowest lifecycle #** workspace via `resolveWorkspaceForRoute` in `slotCNavLayout.ts` (e.g. `/inventory/items` → Floor, not Cashier).
- **Frontend / staff nav** — Hidden from sidebar: HR Time Clock, Time History, Sick Leave; staff Consignment block (routes remain). Removed Inventory Admin subgroup from nav.

### Removed

- **Frontend / routes** — Deleted pages/routes: `/inventory/admin/categories`, `/inventory/legacy` (+ orders, admin redirect), `/inventory/processing-legacy`, `/inventory/products`, `/inventory/templates`, `/pricing` (public SKU lookup). **`ProcessingPage`**, **`ProcessingSettingsModal`**, legacy hub pages, product list, templates splash, public lookup page files deleted. Backend product/template/lookup APIs unchanged.

### Fixed

- **Frontend / staff nav** — Cashier → Search items no longer auto-switches workspace to Floor when both workspaces list the same catalog link.

### Documentation

- **Initiatives** — Archived **[`staff_nav_redesign.md`](.ai/initiatives/_archived/_completed/staff_nav_redesign.md)**; active **[`web_ui_cleanup.md`](.ai/initiatives/web_ui_cleanup.md)**. Steering in **`.ai/context.md`**, **`.ai/extended/frontend.md`**, **`frontend/src/navigation/README.md`**.

### Tests

- **`frontend`**: **`npm run build`**.

---

## [2.24.2] — 2026-05-19

User-facing theme: **Order hot-path fix** — opening and editing purchase orders stays fast on large POs; production no longer wedges when debounced field saves run.

### Fixed

- **Inventory / PO hot path** — `GET` retrieve, `detail-surface`, and `PATCH` use a single-row PO queryset (no multi-`Count` annotations on items). `PATCH` returns the same lean shape as detail-surface.
- **Inventory / processing stats** — New `GET …/orders/{id}/processing-stats/` runs one grouped count on items plus batch-group aggregates; removed live `processing_stats` from default retrieve.
- **Inventory / Order Detail** — Debounced PATCHes are serialized (one in-flight per tab) to avoid exhausting Gunicorn workers.
- **Buying / category stats** — Taxonomy bucket SQL uses `product.category` and `manifest_row.category` (dropped `item.category` column).

### Changed

- **Inventory** — Composite index on `Item (purchase_order, status)` for grouped status counts.
- **Frontend** — Processing and Receiving pages use detail-surface + processing-stats instead of heavy retrieve.

### Tests

- **`python -m pytest apps/inventory/tests/test_po_manifest_meta_surface.py apps/buying/tests/test_taxonomy_bucket_sql.py apps/buying/tests/test_phase5_category_need.py -q --tb=short`** — **16 passed**.
- **`frontend`**: **`npm run build`**.

---

## [2.24.1] — 2026-05-18

User-facing theme: **Processing gate hotfix** — staff can run **Orders → upload manifest → Preprocessing → Processing** while **Receiving** and **Disputes** remain independent until trained.

### Fixed

- **Inventory / Processing data build** — `build-processing-data`, chunk polling, and clear-processing-data normalize Django validation errors into structured API responses instead of leaking 500s.
- **Inventory / Processing gate** — Processing now requires finalized preprocessing only; it no longer requires `receiving_status='done'`. This keeps Receiving operationally independent for now while allowing staff to create processing data, print, check in, merge, and dispute from Processing.

### Tests

- **`python -m pytest apps/inventory/tests/test_preprocessing_redesign.py apps/inventory/tests/test_processing_validation_matrix.py apps/inventory/tests/test_receiving_api.py -q --tb=short`** — **98 passed**.
- **`frontend`**: **`npm run build`**.

---

## [2.24.0] — 2026-05-18

User-facing theme: **Inbound intake stabilization** — purchase orders can move more safely through **Orders → Preprocessing → Receiving → Processing handoff → Disputes / repair**, with schema rails, repair tooling, dashboard fallbacks, and frontend guardrails for business-hours release.

### Added

- **Inventory / intake schema wave** — Migrations **`0045_purchase_order_manifest_meta`** … **`0051_rename_inventory_d_purchas_2f1e4c_idx_inventory_d_purchas_c3911a_idx_and_more`** add purchase-order manifest metadata, preprocessing/receiving/processing/dispute status rails, timestamp rollups, **`Dispute`** persistence, and processing track compatibility. **`0047`** removes the legacy **`PreprocessingOrder`** intermediary.
- **Inventory / intake services** — Added deterministic intake repair / verification (**`repair_intake_pipeline_pos`**, **`intake_po_repair`**), intake gates, undo/reset helpers, manifest metadata/remove helpers, and dispute rollups for operational recovery.
- **Frontend / order detail** — Added the intake timeline drawer for order lifecycle visibility and undo/purge previews.

### Changed

- **Inventory / Orders dashboard** — Dashboard/list vendor filtering now falls back across **`vendor_name_cache`** and **`vendor__name`** so stale-empty cache rows still appear.
- **Inventory / Receiving and Processing** — Receiving statuses/timestamps, pallet counts, processing track fields, and legacy-processing flags are aligned for the rebuilt intake path.
- **Inventory / Preprocessing** — Preprocessing rows link directly to **`PurchaseOrder`** after **`0047`**, with final snapshot/backfill behavior documented for the rebuild wave.

### Fixed

- **Inventory / rollout repair** — Rollout PO identity mapping for ids **316–319** is canonicalized across migration expectations, repair verification, and tests: **`316=AMZ0N-OQL-CCP4`**, **`317=C5TC0-OM1-A8R3`**, **`318=TRGET-O4U-QP68`**, **`319=TRGET-O2R-1K40`**.
- **Inventory / Item Processor** — **`processing_dispute`** now commits item mutation, denorm refresh, and dispute row creation in one atomic unit so downstream failures roll back disputed item status.
- **Frontend / Orders** — Debounced order-detail PATCHes no longer silently discard pending edits when the detail cache is absent; failed PATCHes restore the pending snapshot.
- **Frontend / Receiving** — Desktop receiving renders a clear missing-order-detail fallback instead of crashing on an unsafe **`po.data!`** access.

### Operations

- **Deploy / verification** — Rehearsed **`python manage.py migrate`**, **`repair_intake_pipeline_pos --verify`**, targeted inventory pytest matrix (**121 passed**), and **`frontend npm run build`** before release.
- **Reference docs** — Intake recon SQL, order API SQL references, deep-dive reports, and Session 15 steering updates are captured under **`.ai/reference/order_processing_pipeline_rebuild/`** and **`.ai/reference/deep_dive/latest/`**.

---

## [2.23.0] — 2026-05-06

User-facing theme: **Item Processor workspace search** — substring search spans listing fields plus flattened **`identifiers`**, **`specifications`**, **`tracking`**, **`taxonomy`**, and **`search_tags`** via a persisted lowercased **`ProcessingRow.search_string`**; **`POST …/manual-review/`** mirrors edited manifest lines onto linked bookmarks so renamed titles stay findable.

### Added

- **Inventory / Item Processor** — **`ProcessingRow.search_string`** (migration **`0043_processingrow_search_string`**) rebuilt on every ORM **`save()`** (`update_fields` automatically includes **`search_string`**) plus explicit **`bulk_update`** paths; **`manage.py rebuild_processing_search_string`** (`--purchase-order-id`, `--dry-run`, `--batch-size`; excludes **`complete`**/**`cancelled`** POs by default).
- **Inventory / Item Processor (API)** — Workspace list rows expose **`searchString`** (from **`search_string`**); **`POST …/manual-review/`** updates linked **`ProcessingRow`** searchable fields after manifest saves (**`mirror_manifest_rows_into_processing_bookmarks`**).
- **Frontend / Item Processor** — **`processingWorkspaceSearchBlob`** reads API **`searchString`** (canonical blob); legacy **`buildProcessingSearchBlob`** retained for tests only — [`processingWorkspaceFilters.ts`](frontend/src/pages/inventory/processing/processingWorkspaceFilters.ts); [`inventory.types.ts`](frontend/src/types/inventory.types.ts).

### Changed

- **Inventory / Item Processor** — **`processing-workspace`** **`search`** param matches **`search_string__contains`** (tokens lowercased); pure-digit / **`rowNNN`** tokens still resolve **`row_number`** exactly — [`processing_workspace.py`](apps/inventory/services/processing_workspace.py).

### Documentation

- **`.ai/extended/development.md`** — optional periodic **`rebuild_processing_search_string`** note for bulk/SQL bypass safety net.

### Tests

- **`python manage.py test apps.inventory.tests.test_processing_validation_matrix apps.inventory.tests.test_preprocessing_redesign --noinput`** — **82 tests OK**.
- **`frontend`**: **`npx vitest run`** — **`processingWorkspaceFilters.test.ts`** (14).

### Build

- **`frontend`**: **`npm run build`**.

---

## [2.22.1] — 2026-05-02

User-facing theme: **Item Processor timeout hotfix** — row detail and purchase order loads avoid heavy manifest prefetch storms.

### Fixed

- **Inventory / Item Processor** — **`GET …/processing-row-detail/`** uses the slim **`PurchaseOrderViewSet`** queryset path by including **`processing_row_detail`** in slim actions (**no** annotate-stats + prefetch of all manifest rows on **`get_object`**).
- **Inventory** — **`GET /api/inventory/orders/{id}/`** retrieval no longer runs **`prefetch_related('manifest_rows')`** while keeping **`processing_stats`** and manifest row count annotations.
- **Frontend / Item Processor** — Removed **`onPointerEnter`** hover prefetch from **`ProcessingQueueTable`** (**no** **`processing-row-detail`** requests while moving the mouse across rows).
- **Frontend / Item Processor** — **`useProcessingRowDetail`** uses **`retry: false`** and **`refetchOnWindowFocus: false`** so failed detail loads do not loop.

### Tests

- **`python manage.py test apps.inventory.tests.test_processing_validation_matrix apps.inventory.tests.test_preprocessing_redesign --noinput`** — **79 tests OK**.

### Build

- **`frontend`**: **`npm run build`**.

---

## [2.22.0] — 2026-05-02

User-facing theme: **Item Processor row identity** — workspace selection and bulk flows use **`processing_row_id` / `processing_row_ids`** consistently; the server maps to manifest lines and items; unlinked bookmarks get a clear **`processing_data_required`** error.

### Added

- **Inventory / Item Processor** — **`processing_rows`** dispute scope and **`processing_row_ids`** (or **`ids`**) for bulk dispute; **`processing_row_id`** for print-multiple; **`processing_row_ids`** for merge and bulk disposition (**`POST …/processing-dispute/`**, **`processing-print-multiple/`**, **`processing-merge-rows/`**, **`processing-bulk-disposition/`**) — [`apps/inventory/processing_ops.py`](apps/inventory/processing_ops.py); [`apps/inventory/views.py`](apps/inventory/views.py). Legacy **`manifest_row_*`** fields remain accepted during transition; if both forms are sent they must agree or the request is rejected.
- **Inventory** — **`ProcessingDataBuild`** model and migration **`0042_processing_data_build`** for resumable chunked processing-data creation ([`apps/inventory/models.py`](apps/inventory/models.py); [`apps/inventory/migrations/0042_processing_data_build.py`](apps/inventory/migrations/0042_processing_data_build.py)).

### Changed

- **Inventory / Item Processor** — Merge mutations refresh **`ProcessingRow`** denorm only for manifest lines involved in the merge (not every row on the PO) ([`apps/inventory/processing_ops.py`](apps/inventory/processing_ops.py)).
- **Inventory / Item Processor (frontend)** — Modals and bulk bar send row-first payloads; bulk actions are disabled when selection includes rows with no linked manifest line, with on-bar copy ([`ProcessingWorkspacePage.tsx`](frontend/src/pages/inventory/processing/ProcessingWorkspacePage.tsx); [`ProcessingBulkActionBar.tsx`](frontend/src/pages/inventory/processing/ProcessingBulkActionBar.tsx); modal files under [`frontend/src/pages/inventory/processing/modals/`](frontend/src/pages/inventory/processing/modals/)). **`BulkDispositionModal`** uses **`pendingItemCount`** when **`items`** is empty on workspace list rows ([`BulkDispositionModal.tsx`](frontend/src/pages/inventory/processing/modals/BulkDispositionModal.tsx)).

### Fixed

- **Frontend** — Restored **`processingBulkDisposition`** export in [`inventory.api.ts`](frontend/src/api/inventory.api.ts) (Vite import error with **`useProcessingWorkspace.ts`**).

### Tests

- **`python manage.py test apps.inventory.tests.test_preprocessing_redesign apps.inventory.tests.test_processing_validation_matrix --noinput`** — extended row-first coverage; **77 tests OK** ([`test_processing_validation_matrix.py`](apps/inventory/tests/test_processing_validation_matrix.py)).

---

## [2.21.1] — 2026-05-02

User-facing theme: **Processing data hotfix** — large finalized POs can enter Item Processor without the heavy product-matching build path timing out on Heroku.

### Fixed

- **Inventory / Item Processor** — **`POST /api/inventory/orders/{id}/build-processing-data/`** now uses a fast minimal build from **`ProcessingRow`** bookmarks: bulk creates **`ManifestRow`** + **`Item`** rows, pre-generates SKUs, sets item search text before **`bulk_create`**, preserves the existing response shape, and defers Product matching / Product rollups / BatchGroup creation so large POs avoid router timeouts ([`apps/inventory/services/processing_finalize.py`](apps/inventory/services/processing_finalize.py); [`apps/inventory/tests/test_preprocessing_redesign.py`](apps/inventory/tests/test_preprocessing_redesign.py)).
- **Inventory / Item Processor workspace** — Removed the full-PO duplicate UPC JSON scan from **`processing-workspace`** list and mutation patch payloads; duplicate hints are intentionally blank during this hotfix so large PO pages and patches stay bounded by visible/touched rows ([`apps/inventory/services/processing_workspace.py`](apps/inventory/services/processing_workspace.py); [`apps/inventory/tests/test_processing_validation_matrix.py`](apps/inventory/tests/test_processing_validation_matrix.py)).

### Tests

- **`python manage.py test apps.inventory.tests.test_preprocessing_redesign apps.inventory.tests.test_processing_validation_matrix --noinput`** — **66 tests OK**.

---

## [2.28.0] — 2026-06-10

User-facing theme: **Intake overhaul** — product identity through the whole pipeline (candidates → Final Decisions → product-wins display → split/collapse at check-in, with the manifest frozen as vendor evidence) plus Step 2 **Run AI Cleanup** returns as a resumable in-app batch pool, with offline Grok CSV as a chunk-applied fallback. Fulfills initiatives [`intake_processing_improvements`](.ai/initiatives/intake_processing_improvements.md) (Sessions 3–9, P1–P6 + audit) and [`preprocessing_ai_cleanup_review`](.ai/initiatives/_archived/_completed/preprocessing_ai_cleanup_review.md) (Sessions 1–2).

**Deploy notes:** migrations 0053–0058 (all additive) run via the release phase; the Procfile change (`gunicorn --worker-class gthread --workers 2 --threads 8`) takes effect on this deploy and is required for the cleanup pool's concurrency; requires `ANTHROPIC_API_KEY` (already set for the AI proxy).

### Added (bake-off history)

- **Frontend / staff nav** — Multi-variant sidebar bake-off: shared `frontend/src/navigation/` module (`navItemCatalog`, hooks, registry); **Classic** (extracted baseline) and **Composer** (workflow-grouped, auto-collapse, 248px) variants; Admin-only **Nav Variant** switcher (`ecothrift.navVariant` in `localStorage`); Slot B/C placeholders for additional designs. See archived initiative [`staff_nav_redesign.md`](.ai/initiatives/_archived/_completed/staff_nav_redesign.md).
- **Frontend / staff nav (Slot B "quick-nav")** — Filter-first sidebar variant (256px): header-less pinned rows (Dashboard, Employees), **single-open accordion** (Inbound, Catalog, Point of sale, Buying) with the active route's section auto-opening (`ecothrift.navB.openSection.v1`), Administration pinned to the bottom, and a **Ctrl/Cmd+K jump-to filter** (arrow/enter/escape keyboard nav) as the fast path. Adds reusable `navResolve.ts` (`resolveNavItem`/`resolveNavGroups`) and a `slotB` `NavItemRow` style (neutral-pill active, no left rail).
- **Frontend / staff nav (Slot C "workspace")** — Workspace-first sidebar variant (252px): persistent Essentials (Dashboard, Employees), compact domain selector (Inbound, Catalog, Store, Buying, Admin), exactly one active workspace panel, manual workspace persistence (`ecothrift.navC.workspace.v1`), and **Alt+1..5** switching for visible workspaces. Adds `slotCNavLayout.ts` and a `slotC` `NavItemRow` style (compact active pill with right-side green marker).

### Changed

- **Visual authority:** **[`final_review_visual_rebuild_directive.md`](.ai/reference/final_review_visual_rebuild_directive.md)** is mockup ground truth for Pass 1; **[`fix_this.md`](.ai/reference/fix_this.md)** is the short pointer. **[`consult_design_final_review.md`](.ai/reference/consult_design_final_review.md)** and **[`final_review_ui_rebuild_plan.md`](.ai/reference/final_review_ui_rebuild_plan.md)** stay useful for behavior notes; where they **disagree on visuals**, the **directive** wins for the first pass.
- **Pass 1 (directive):** Stepper labels (**Manual Review** / **Finalize and Open Processing**), six summary stats, toolbar **Save Changes** tied to the active filter, dense table columns without horizontal scroll, bulk pricing on **filtered rows** (not a row-selection gate). **No** `@tanstack/react-virtual` in Pass 1. Count-based indicators **hidden at zero** and variance **tolerance bands** per **[`.ai/extended/ux-spec.md`](.ai/extended/ux-spec.md)**.
- **Later / Pass 2 (broader plan):** Explicit row selection for bulk, single `deriveFinalReviewIssues` source of truth, remove blur/interval auto-save in favor of **Save Changes** + `useBlocker`, keyboard cheatsheet, virtualization — see **`final_review_ui_rebuild_plan.md`** (banner: directive precedes conflicting items). Checklist and review gate (section 8 in that doc): **`final_review_visual_pass_plan.md`**.

**Out of scope for this rebuild:** Step 1 Standardize Manifest and Step 2 AI Cleanup panels unchanged; API contract, `PreprocessingRow` model, and serializers unchanged.

### Added

- **Core / LLM** — **`apps/core/services/llm_chat.py`**: single-turn **`llm_chat_completion_text`** routes to Anthropic or xAI Grok from **`AI_PROVIDER`** (`auto` / `anthropic` / `xai`) and model id (`grok*` → xAI when **`auto`**). Dependency **`openai`** ([`requirements.txt`](requirements.txt)).
- **Tests** — **`test_preprocessing_redesign`** covers dict **`ai_status`**, bad CSV cell → **`{}`**, review **`PATCH`** clears **`ai_status`**, **`GET`** includes **`ai_status`**, **`batch_flag`**-only preserve ([`apps/inventory/tests/test_preprocessing_redesign.py`](apps/inventory/tests/test_preprocessing_redesign.py)).

### Changed
- **Inventory / Preprocessing finalize** — **`ensure_manifest_products_and_items`** defers per-item **`PurchaseOrder.recompute_item_costs`** during bulk item sync (**`Item.save(..., defer_po_cost_recompute=True)`**), runs a **single** PO-wide recompute at the end, **`ManifestRow`** link fields via **`bulk_update`**, batched **`Product`** aggregate/count updates, prefetch **`batch_groups`** on finalize's batch-detection loop, and in-request Product lookup caches (UPC / vendor ref / exact match) to reduce Heroku request timeouts on large manifests ([`apps/inventory/models.py`](apps/inventory/models.py); [`apps/inventory/views.py`](apps/inventory/views.py)).
- **Inventory / Preprocessing staging** — **`PreprocessingRow`** is three-layer (**`standard_*`**, **`ai_*`**, **`final_*`**, **`ai_title`** / **`final_title`**); **`final_*`** stay **`NULL`** until finalize; re-standardize after confirm clears **`ai_*`** and resets **`final_*`** on staging; **`GET …/download-cleanup-csv/`** reads **`standard_*`** only; narrow cleanup apply writes **`ai_*`**; preprocessing review search **`OR`**s text across standard/AI/final tiers (title uses **`ai_title`** / **`final_title`**); **`ManifestRow`** drops **`ai_suggested_*`** (canonical **`title`** / **`brand`** / **`model`** after finalize). Offline Grok CSV wire remains unprefixed; Django maps import/export ([`apps/inventory/models.py`](apps/inventory/models.py); migration **`0036_preprocessing_three_layer`**; [`apps/inventory/views.py`](apps/inventory/views.py); [`apps/inventory/serializers.py`](apps/inventory/serializers.py)).
- **Inventory / Preprocessing** — **`POST /api/inventory/orders/{id}/suggest-formulas/`** uses **`llm_chat_completion_text`** instead of Anthropic-only SDK calls; missing credentials return **`LLMConfigError`** as HTTP 503 ([`apps/inventory/views.py`](apps/inventory/views.py)).
- **Settings** — **`XAI_API_KEY`** (alias **`GROK_API_KEY`**), **`XAI_API_BASE`**, **`AI_PROVIDER`**; **`_normalize_anthropic_model_id`** passes through Grok model ids ([`ecothrift/settings.py`](ecothrift/settings.py)).
- **Manifest mapping** — **`MANIFEST_SOURCE_ALIASES`** adds **`title`** and **`condition`** synonyms; vendor item column label notes cleanup CSV **`sku`** ([`apps/inventory/views.py`](apps/inventory/views.py)).
- **Tests** — **`test_default_column_mappings_maps_lean_cleanup_csv_headers`** covers **`download-cleanup-csv`** headers → standard targets ([`apps/inventory/tests/test_preprocessing_redesign.py`](apps/inventory/tests/test_preprocessing_redesign.py)).
- **Inventory / Preprocessing** — **`GET /api/inventory/orders/{id}/download-cleanup-csv/`** exports a pre-AI CSV: **`row_id`**, **`row_number`**, **`quantity`**, **`unit_retail`**, **`base_cost`** (**`PurchaseOrder.compute_item_cost`**), **`ideal_price`** (2× **`base_cost`**), then **`description`**, **`brand`**, **`model`**, **`condition`**, **`notes`**, **`identifiers_json`**, **`taxonomy_json`**, **`specifications_json`**, **`tracking_json`**, **`search_tags_json`**. Omit **`title`**, flat **`category`** / **`sku`** / **`upc`**, and staging pricing columns (use JSON cells + **`unit_retail`**). **`POST …/apply-cleanup-csv/`** / **`upload-cleanup-csv`**: **wide** staging rows accept optional **`ai_status`** JSON (stored on **`PreprocessingRow`**; migration **`0038_preprocessingrow_ai_status`**) and use **`block_on_quality=False`** so most quality checks surface in **`soft_warnings`** instead of **`400`** ([`apps/inventory/views.py`](apps/inventory/views.py); [`cleanup_csv_validate.py`](apps/inventory/cleanup_csv_validate.py)). **Narrow** seven-column apply unchanged.
- **Inventory / Preprocessing — Step 2 (client)** — Parses optional trailing **`ai_status`** on Grok **`.cleaned.csv`** (12 or **13** columns); JSON **`rows`** payloads pass object or string **`ai_status`**; after **Run Cleanup**, server **`soft_warnings`** list is visible and dismissible ([`cleanupCsv.ts`](frontend/src/components/inventory/preprocessing/cleanupCsv.ts); [`RowProcessingPanel.tsx`](frontend/src/components/inventory/RowProcessingPanel.tsx); [`PreprocessingPage.tsx`](frontend/src/pages/inventory/PreprocessingPage.tsx)).
- **Inventory / Preprocessing — apply path** — Malformed or empty per-row **`ai_status`** from CSV/JSON normalizes to **`{}`** before save ([`apps/inventory/views.py`](apps/inventory/views.py)).
- **Inventory / Preprocessing — Final Review** — **`PreprocessingReviewTable`** shows per-row **`ai_status`** state/issue chips; **`PATCH …/preprocessing-review/`** clears **`ai_status`** when staff change listing or price fields (**not** **`batch_flag`** or **`pricing_notes`** alone); client **`mergeReviewPatches`** mirrors that clear for optimistic UI ([`PreprocessingReviewTable.tsx`](frontend/src/components/inventory/PreprocessingReviewTable.tsx); [`PreprocessingPage.tsx`](frontend/src/pages/inventory/PreprocessingPage.tsx); [`apps/inventory/views.py`](apps/inventory/views.py)).
- **Inventory / routing (frontend)** — **`/inventory/processing`** → **`ProcessingEntryRedirect`**; **`/inventory/processing/:id`** → **`ProcessingWorkspacePage`**; legacy **`/inventory/processing-legacy`** → **`ProcessingPage`**. **Order detail** and **Preprocessing** handoff navigate to **`/inventory/processing/{id}`** ([`App.tsx`](frontend/src/App.tsx); [`OrderDetailPage.tsx`](frontend/src/pages/inventory/OrderDetailPage.tsx); [`PreprocessingPage.tsx`](frontend/src/pages/inventory/PreprocessingPage.tsx)).
- **Inventory / Item Processor** — **`ProcessingRow.shelf_price`** is the **workspace** single source for list + merged detail **`price`** (**`final_price`** fallback only when **`shelf_price`** is unset); **`refresh_processing_rows_denorm`** no longer copies **`Item.price`** onto **`shelf_price`** for manifest-linked bookmarks (**bookmark-only / no-Items rows** still seed from **`final_price`**/**`proposed_price`**). **`processing-print-and-check-in`**, **`processing-print-multiple`**, **`processing-bulk-disposition`**, and **`PATCH …/processing-patch/`** set **`shelf_price`** + **`final_price`** on the bookmark before **`Item.price`** ([`processing_workspace.py`](apps/inventory/services/processing_workspace.py) **`push_shelf_price_to_bookmark`**, [`processing_ops.py`](apps/inventory/processing_ops.py)). **`ProcessingActiveCard`** initializes shelf **`price`** from **`row.price`**. Migration **`0044_rename_processingrow_list_unit_price_shelf_price`** renames **`list_unit_price`** → **`shelf_price`** and updates field help text.

### Documentation

- **AI steering / audits (`review.0` / `review.1` / `review.9`)** — Realigned **`.ai/`** tree (initiative = plan; version/changelog at repo root only); **[`.ai/reference/deep_dive/latest/`](.ai/reference/deep_dive/latest/)** refreshed post-**`v2.24.1`**.
- **Docs / reference** — **[`.ai/reference/cleanup_csv_contract.md`](.ai/reference/cleanup_csv_contract.md)** summarizes **`apply-cleanup-csv`** / **`upload-cleanup-csv`**: wide vs narrow rows, optional **`ai_status`**, staging-wide **relaxed** validation (quality **`HARD_*`** folded into **`soft_warnings`**), validation **`rule`** ids, and **`rejected_rows`** / **`soft_warnings`** response shape. **Historical:** a committed Jupyter tree under **`workspace/notebooks/ai-cleanup/`** was removed from the repo (**2026-05**); use **`workspace/ai-cleanup-grok/data/upload-pipeline-handoff.md`** (gitignored unless whitelisted) plus the contract doc for CSV semantics.
- **Inventory pipeline (extended)** — [`.ai/extended/inventory-pipeline.md`](.ai/extended/inventory-pipeline.md): Item Processor workspace (**`processing-workspace`** API, **`ProcessingWorkspacePage`**, legacy grid route); optional adjunct **`workspace/ai-cleanup-grok/helpers/clean-grok.mjs`** for offline xAI cleanup (strict JSON Schema enums, **`.cleaned.csv`** + **`ai_status`**, optional **`--batch-api`**).
- **Environment template** — xAI Grok (**`XAI_API_KEY`** / **`GROK_API_KEY`**, **`AI_PROVIDER`**, **`XAI_API_BASE`**) aligned with Django settings ([`.env.example`](.env.example); [`.ai/extended/development.md`](.ai/extended/development.md)).
- **AI steering** — Preprocessing: Step 2 **`apply-cleanup-csv`** → staging **`ai_*`** / **`ai_title`** / optional **`ai_status`** (13-col client + **`soft_warnings`**); Step 3 **Final Review** — **`ai_status`** chips + clear-on-edit (`preprocessing-review`, **`finalize-preprocessing`**); Step 3 **mockup visual rebuild** (**[`fix_this.md`](.ai/reference/fix_this.md)** et al.) **pending** — **`order_processing_pipeline_rebuild`** ([`.ai/initiatives/order_processing_pipeline_rebuild.md`](.ai/initiatives/order_processing_pipeline_rebuild.md)).
- **Steering / process** — **`review.0.Bump`** (**2026-05-02** housekeeping): committed **`.ai/reference/`** Final Review pointers (**`fix_this.md`**, **`final_review_*`**, **`processing_data_lifecycle.md`**) so **`[Unreleased]`** links resolve; **`frontend/package.json`** **`0.0.0`** unchanged (**Part 2A**).
- **Steering / process** — **`review.0.Bump`** (**2026-05-01** release): semver **`v2.21.0`** (**.version** + root **`package.json`**); **`CHANGELOG [2.21.0]`** + **`extended/`** steering sync for paginated Item Processor (**no swap**).
- **Steering / protocol** — **`review.9.Deep.md`**: preprocessing-through–Final Review trace (models, views, `cleanup_csv_validate`, Grok adjunct, FE) for full audits; output under **`.ai/reference/deep_dive/latest/`** including GitHub / Heroku / prod DB gap (commit vs push vs `release:` migrate).
- **Reference** — **[`.ai/reference/fix_this.md`](.ai/reference/fix_this.md)** (pointer to Final Review visual rebuild spec); **[`.ai/reference/preprocessing_page_review.md`](.ai/reference/preprocessing_page_review.md)** (API-aligned review checklist); **`consult_design_final_review.md`** (Final Review UX spec); **[`.ai/reference/final_review_ui_rebuild_plan.md`](.ai/reference/final_review_ui_rebuild_plan.md)** (implementation plan, amended 2026-05-02); **[`.ai/reference/final_review_visual_rebuild_directive.md`](.ai/reference/final_review_visual_rebuild_directive.md)** (mockup ground truth, visual pass); **[`.ai/reference/final_review_visual_pass_plan.md`](.ai/reference/final_review_visual_pass_plan.md)** (execution plan for visual pass; includes review gate section 8).
- **Initiative** — **[`order_processing_pipeline_rebuild.md`](.ai/initiatives/order_processing_pipeline_rebuild.md)** preprocessing rollup links **`apps/inventory/cleanup_csv_validate.py`** (`validate_cleanup_row_values`, **`rule`** / **`rejected_rows`**).
- **Dev hygiene** — [`.gitignore`](.gitignore): **`frontend/.vite/`**, **`.pytest_cache/`**; **`scripts/deploy/2_push_github.bat`** uses **`git add .`** — **`.ai/reference/files.zip`**, **`Processor Mockups/`**, **`deep_dive/_runs/`** stay ignored.

---

## [2.21.0] — 2026-05-01

User-facing theme: **Item Processor workspace** stabilized with **`ProcessingRow`** bookmarks, **lazy row detail**, and **paginated workspace lists** (**25 rows** default slice).

### Added

- **Inventory / Item Processor (data model)** — **`ProcessingRow`** model and migrations **`0040_processing_row_bookmarks`** / **`0041_processing_row_canonical_denorm`** — per-PO queue bookmarks with denormalized **`queue_*`** / **`list_*`** fields, optional **`manifest_row`** / **`matched_product`** links, **`item_ids`** snapshot for lazy detail ([`apps/inventory/models.py`](apps/inventory/models.py); [`apps/inventory/migrations/0040_processing_row_bookmarks.py`](apps/inventory/migrations/0040_processing_row_bookmarks.py); [`apps/inventory/migrations/0041_processing_row_canonical_denorm.py`](apps/inventory/migrations/0041_processing_row_canonical_denorm.py)).
- **Inventory / Item Processor (API)** — **`GET /api/inventory/orders/{id}/processing-row-detail/`** — full row (**manifest**, **product**, **items**) by **`processing_row_id`** without building the entire PO-wide graph per click ([`apps/inventory/views.py`](apps/inventory/views.py); [`apps/inventory/services/processing_workspace.py`](apps/inventory/services/processing_workspace.py)).

### Changed

- **Inventory / Item Processor (workspace list)** — **`GET …/processing-workspace/`** serves a slim **`rows`** slice from **`ProcessingRow.values()`**; query params **`limit`** (default **25**), **`offset`**, **`segment`**, **`product_id`**, **`search`**, **`hide_checked_in`**; **`row_count_filtered`**, **`row_count_total_po`**, aggregated **`manifest_qty_dispositioned_total`**, **`order.total_manifest_qty`**, prefetch for active-row duplicate hint ([`processing_workspace.py`](apps/inventory/services/processing_workspace.py); [`inventory.api.ts`](frontend/src/api/inventory.api.ts)).
- **Inventory / Item Processor (frontend)** — **`ProcessingWorkspacePage`** infinite scroll / paging via **`useProcessingWorkspace`** (**`flattenRows`**, client merge of paginated **`rows`**); processing mutations consume **`workspace_patch`** for React Query merges; **`PreprocessingPage`** finalize handoff aligns with **`/inventory/processing/{id}`** ([`ProcessingWorkspacePage.tsx`](frontend/src/pages/inventory/processing/ProcessingWorkspacePage.tsx); [`useProcessingWorkspace.ts`](frontend/src/hooks/useProcessingWorkspace.ts); [`inventory.api.ts`](frontend/src/api/inventory.api.ts); [`PreprocessingPage.tsx`](frontend/src/pages/inventory/PreprocessingPage.tsx)).
- **Inventory / Item Processor (pricing UX)** — Read-only **Manifest pricing audit** accordion (**`manual-review`**) and **`ProcessingActiveCard`** manifest **unit retail** / over-MSRP warning unchanged in scope ([`ManualReviewPanel.tsx`](frontend/src/components/inventory/ManualReviewPanel.tsx); [`ProcessingWorkspacePage.tsx`](frontend/src/pages/inventory/processing/ProcessingWorkspacePage.tsx); [`ProcessingActiveCard.tsx`](frontend/src/pages/inventory/processing/ProcessingActiveCard.tsx)).

### Removed

- **Inventory / Item Processor** — **`POST …/processing-swap/`** and **`SwapModal`** UI — cut from shipping scope for stability (**`ItemSwapAudit`** remains in DB for any historical rows) ([`apps/inventory/views.py`](apps/inventory/views.py); [`apps/inventory/processing_ops.py`](apps/inventory/processing_ops.py)).

### Fixed

- **Inventory / Item Processor** — Row detail avoids per-request full-PO duplicate-UPC scan; list-row duplicate hint preserved on merge ([`processing_workspace.py`](apps/inventory/services/processing_workspace.py)).

### Tests

- **`apps/inventory/tests/test_processing_validation_matrix.py`** — **V-02**, **V-26–V-31**, **V-35**, **V-42** against workspace + ops ([`processing_workspace.py`](apps/inventory/services/processing_workspace.py); [`processing_ops.py`](apps/inventory/processing_ops.py)).

### Documentation

- **`.ai/`** — **`review.0.Bump`** sync for **`v2.21.0`**: **`CHANGELOG.md`**, **`context.md`**, **`initiatives/_index.md`**, **`order_processing_pipeline_rebuild.md`**, **`consultant_context.md`**, **`extended/frontend.md`**, **`extended/inventory-pipeline.md`**, **`extended/backend.md`** (**2026-05-01**).

---

## [2.20.0] — 2026-04-29

User-facing theme: **Inventory inbound** — purchase order dashboard + preprocessing + **Receiving** entry from sidebar and orders table (tiered **`for-receiving`** ordering).

### Added

- **Inventory / Orders** — **Create Purchase Order** dialog (**Ctrl/Cmd+N** from list or detail): dashboard vendors only, tier-one fields plus collapsible details/costs, keyboard/tab UX; successful create navigates to the new order detail ([`CreatePurchaseOrderDialog.tsx`](frontend/src/components/inventory/CreatePurchaseOrderDialog.tsx); [`OrderListPage.tsx`](frontend/src/pages/inventory/OrderListPage.tsx); [`OrderDetailPage.tsx`](frontend/src/pages/inventory/OrderDetailPage.tsx)).
- **Inventory / Orders** — **Purchase Orders dashboard** refresh: denormalized **`vendor_name_cache`**, **`vendor_code_cache`**, **`search_text`** on **`PurchaseOrder`**; **`GET /api/inventory/orders/summary/`** KPI aggregates matching list filters; redesigned **`OrderListPage`** (KPI cards, debounced search, status segments, lightweight rows, **Receive** truck to `/inventory/receiving/:id` when status eligible) ([`apps/inventory/models.py`](apps/inventory/models.py); [`apps/inventory/views.py`](apps/inventory/views.py); [`frontend/src/pages/inventory/OrderListPage.tsx`](frontend/src/pages/inventory/OrderListPage.tsx)).
- **Inventory / Orders** — Purchase order detail **Raw Manifest**: upload or replace CSV via existing `POST /api/inventory/orders/{id}/upload-manifest/`; unlocks **Preprocessing** when saved ([`OrderDetailPage.tsx`](frontend/src/pages/inventory/OrderDetailPage.tsx); [`inventory.api.ts`](frontend/src/api/inventory.api.ts)).
- **Inventory / Preprocessing** — New 3-step flow: **Standardize Manifest → AI Cleanup → Final Review** (stepper labels). Standardization always previews, creates deterministic Product links and early `Item` records; AI cleanup has preprocessing model add/verify/default controls; Final Review provides searchable staging editing, pricing summaries, and individual/bulk ideal-price adjustments before **`finalize-preprocessing`**.
- **Inventory / Receiving** — **`GET /api/inventory/orders/for-receiving/`** orders purchase orders by **expected_delivery** tiers (today/future ascending, overdue descending, null **`expected_delivery`** by **`ordered_date`** descending); tests in **`test_for_receiving_orders_by_expected_delivery_tiers`** ([`apps/inventory/views.py`](apps/inventory/views.py); [`apps/inventory/tests/test_receiving_api.py`](apps/inventory/tests/test_receiving_api.py)).

### Changed

- **Inventory / Orders** — **Order detail** redesigned as a workspace panel (2×2 **Lifecycle / Costs / Details / Manifest**), header financial strip, debounced inline **PATCH** edits, lifecycle-derived **status** when PO is ordered→delivered, **Escape** to list when no focused control, bottom bar **Preprocessing / Processing / Delete** ([`OrderDetailPage.tsx`](frontend/src/pages/inventory/OrderDetailPage.tsx); [`InlineEditableValue.tsx`](frontend/src/components/inventory/orderDetail/InlineEditableValue.tsx)). **`POST …/upload-manifest/`** stores raw file + **10-row** `manifest_preview` sample only (drops preprocessing staging side effects; **`process-manifest`** seeds staging on demand); **`POST …/remove-manifest/`** clears file + preview ([`apps/inventory/views.py`](apps/inventory/views.py)).
- **Inventory / routing** — **`/inventory/receiving`** (`ReceivingEntryRedirect`) loads the next eligible PO from **`GET /api/inventory/orders/for-receiving/`** (**`page_size=1`**) or falls back to **`/inventory/orders`**; **`/inventory/receiving/:id`** is **`ReceivingOrderPage`**; list page **`ReceivingListPage`** removed. Back controls on receiving use **`/inventory/orders`** ([`ReceivingEntryRedirect.tsx`](frontend/src/pages/inventory/ReceivingEntryRedirect.tsx); [`App.tsx`](frontend/src/App.tsx)).
- **Inventory / routing** — **Orders** sidebar link targets **`/inventory/orders`** (dashboard); legacy hub lives at **`/inventory/legacy`** with **`/inventory/legacy/orders`** for legacy workflows; **`/inventory/inbound?view=orders`** redirects to **`/inventory/orders`**; **`/inventory/admin/legacy`** redirects to **`/inventory/legacy`** ([`App.tsx`](frontend/src/App.tsx); [`Sidebar.tsx`](frontend/src/components/layout/Sidebar.tsx)).
- **Inventory / Orders** — **`GET /api/inventory/orders/`** and **`GET /api/inventory/orders/summary/`** only include purchase orders whose cached vendor display name is one of **Walmart**, **Target**, **Costco**, **Essendant**, **Wayfair**, **Home Depot**, **Amazon** ([`apps/inventory/constants.py`](apps/inventory/constants.py); [`apps/inventory/views.py`](apps/inventory/views.py)). Other vendors remain reachable via order detail and non-list APIs.
- **Inventory / API** — `upload-manifest` returns structured `code` on common errors (**`missing_file`**, **`decode_error`**, **`empty_csv`**, **`storage_error`**, **`save_error`**); writes new **`S3File`** + PO link before deleting prior storage object; **`process-manifest`** row replace uses **`transaction.atomic()`** ([`apps/inventory/views.py`](apps/inventory/views.py)).
- **Inventory / Preprocessing** — Product Matching is no longer staff-facing; exact deterministic product reuse happens during Product/Item preparation, and `create-items` now opens processing for existing early Items without duplicating them.

### Documentation

- **Workspace (gitignored)** — Adjunct preprocessing manifest experimentation: **`workspace/ai-cleanup-grok/`** (Grok **`helpers/clean-grok.mjs`** runner + prompts; **`prompts/amazon-examples.json`** few-shot regeneration via **`helpers/build-amazon-examples.mjs`** — **not tracked** unless `.gitignore` whitelists explicitly). Steering: [.ai/initiatives/order_processing_pipeline_rebuild.md](.ai/initiatives/order_processing_pipeline_rebuild.md) Sessions 2–5 (**2026-04-29**).
- **`.ai/`** — **`review_bump`** sync for **`v2.20.0`**: **`context.md`**, **`initiatives/_index.md`**, **`order_processing_pipeline_rebuild.md`**, **`consultant_context.md`**, **`extended/frontend.md`**, **`extended/inventory-pipeline.md`** (**2026-04-29**).

## [2.19.1] — 2026-04-21

User-facing theme: **Buying auction detail** — **valuation overrides** (fees, shipping, shrinkage, profit goal, pre-/post-shrink revenue) save **reliably**; invalid manifest-mapping refreshes no longer clobber in-flight **PATCH** responses; **invalid decimal input** returns **400** with a clear `detail` instead of **500**. Inline **Costs & revenue** fields **select all on focus** for replace-on-type.

### Fixed

- **Buying / React Query** — `useBuyingValuationInputsMutation` cancels in-flight detail queries, applies **`setQueryData`** before a **predicate** `invalidateQueries` (list/summary and other `buying/auctions/*` keys **excluding** the current detail) so a stale **GET** cannot overwrite a successful **PATCH** ([`useBuyingValuationInputsMutation.ts`](frontend/src/hooks/useBuyingValuationInputsMutation.ts)). Errors from **`PATCH …/valuation-inputs/`** show a **notistack** message via **`onError`**.

- **Buying / detail / manifest** — Debounced `map_fast_cat_batch` progress only invalidates **`manifest_rows`** and **auction summary**; it no longer invalidates the auction **detail** or full **list** on every tick, avoiding races with staff editing valuation inputs ([`AuctionDetailPage.tsx`](frontend/src/pages/buying/AuctionDetailPage.tsx)). Final `refetchQueries` after mapping workers still refresh the detail.

- **Buying / API** — `PATCH /api/buying/auctions/{id}/valuation-inputs/` normalizes string decimals (`strip`, leading `$`, commas), tolerates pastes like **`$12.34`**, and returns **400** `{"detail": "<field> must be a decimal number."}` on invalid input instead of an uncaught **InvalidOperation** ([`api_views.py`](apps/buying/api_views.py) `valuation_inputs`).

### Changed

- **Buying / `AuctionValuationCard`** — While the valuation mutation is **pending**, readouts prefer **local** state where applicable so the UI does not flash stale server values; **Fees / Shipping / Revenue** (empty local still shows table **estimated**). **`ValuationInlineField`** text inputs **`select()` on focus** (fees, shipping, shrinkage, profit, pre-shrink revenue, after-shrink revenue) ([`AuctionValuationCard.tsx`](frontend/src/components/buying/AuctionValuationCard.tsx)).

### Documentation

- **`.ai/`** — `context.md`, `consultant_context.md`, `extended/frontend.md`, `extended/backend.md` — v2.19.1 notes.

## [2.19.0] — 2026-04-21

User-facing theme: **Buying auction thumbs are per-user** — list and detail show **`my_thumbs_up`** (you voted) and **`thumbs_up_count`** (distinct staff voters). Legacy **`buying_auction.thumbs_up`** removed; votes remain in **`AuctionThumbsVote`**.

### Changed

- **Buying / API** — Auction list & detail JSON: **`thumbs_up`** replaced by **`my_thumbs_up`**; **`thumbs_up_count`** unchanged. **`POST`/`DELETE /api/buying/auctions/{id}/thumbs-up/`** response body uses **`my_thumbs_up`** instead of **`thumbs_up`**. List & watchlist **`ordering`** allow **`thumbs_up_count`** (replacing model field **`thumbs_up`**). Query filter **`thumbs_up`** (current user has a vote) unchanged — [`apps/buying/filters.py`](apps/buying/filters.py), [`apps/buying/serializers.py`](apps/buying/serializers.py), [`apps/buying/api_views.py`](apps/buying/api_views.py).
- **Buying / React** — Grid and mobile use **`my_thumbs_up`** for highlight; default list ordering **`-watchlist_sort,-thumbs_up_count,-priority,-need_score`**; **`normalizeBuyingListOrdering`** maps legacy **`thumbs_up`** sort tokens — [`frontend/src/utils/buyingAuctionList.ts`](frontend/src/utils/buyingAuctionList.ts), [`frontend/src/pages/buying/AuctionListDesktop.tsx`](frontend/src/pages/buying/AuctionListDesktop.tsx).

### Removed

- **Buying / schema** — Field **`Auction.thumbs_up`**; migration [`0020_remove_auction_thumbs_up`](apps/buying/migrations/0020_remove_auction_thumbs_up.py). Raw sweep upsert no longer inserts **`thumbs_up`** — [`apps/buying/services/sweep_upsert.py`](apps/buying/services/sweep_upsert.py).

### Fixed

- **Buying / auction list** — Thumbs icon filled only when the **logged-in** staff user voted; count reflects **all** voters (eliminates serializer fallback to a global flag).

### Documentation

- **`.ai/`** — `context.md`, `consultant_context.md`, `extended/backend.md`, `extended/bstock.md`, `extended/frontend.md` — thumbs API and schema.

## [2.18.2] — 2026-04-17

User-facing theme: **Buying UX polish** — snappier **active auctions** list (optimistic cache, no full-list refetch on toggles, archive **2s** cancel window), **auction detail** clarity (max-bid gauge **0 → break-even**, shared tooltips, category mix **Units**), and **filters / layout** refinements (two-column filter grid, pagination with results, category-need **ABA** rhythm). UI patterns: **`.ai/extended/ux-spec.md`**.

### Added

- **Buying / valuation** — Category mix table: **Units** column and footer total from `category_distribution` / `manifest_row_count` (`AuctionValuationCard`).
- **Buying / detail** — Max bid at each target: gauge scale **0 → break-even**; compact chart labels **Tgt / Mod / BE**; shared max-bid tooltip on bid tiles and gauge (`AuctionSecondaryCard`).

### Changed

- **Buying / auction list** — React Query trusts optimistic list cache: no `invalidateQueries` on thumbs/watch/archive bulk actions; `refetchOnMount: false` and `staleTime` on list hooks; single-row archive **2s grace** with cancel and row removal before POST (`useBuyingArchiveGrace`, `buyingOptimisticCache`); neighbor page prefetch; pagination controls moved to results header; **ABA** section rhythm for category need; search/filters **two-column** layout (Clear / All / Clear per row); desktop row render polish (`AuctionListPage`, `AuctionListDesktop`).

### Fixed

- **Buying / auction list** — Non-admin thumbs cell **stopPropagation** so row click does not navigate to detail.

## [2.18.1] — 2026-04-17

User-facing theme: **Managers see Settings** — canonical roles from Django groups (`/api/auth/me/`), rank-based sidebar visibility, **`/admin/settings`** on **`ManagerRoute`**. Fixes login **500** from redundant `source='roles'` on **`UserSerializer`**.

### Fixed

- **Auth / API** — **`UserSerializer.roles`** no longer uses redundant DRF `source` (restores **`POST /api/auth/login/`**).
- **Staff / Settings** — Managers get **Settings** in the nav and can open the page; **`GET /api/auth/me/`** includes **`roles`** and stable **`role`** when group names differ in casing or whitespace.

---

## [2.18.0] — 2026-04-17

User-facing theme: **Buying manifests are CSV-only** — anonymous order-process pulls, related REST actions, and server commands are removed. **Auction list** gains **Top category %**, **P/R %**, a richer **category** hover (full retail-weighted mix + source), **expand-all** on the detail column, and **tighter, vertically centered** grid rows.

### Added

- **Buying / auction list (desktop)** — **`Top category %`** (first word of lead category + rounded share), **`P/R %`** (current price ÷ list retail, integer %), **Category** column with hover showing **From Manifest** or **AI Estimate** and the full mix sorted by % desc; **expand** column header expands or collapses **all rows on the page**; cells and headers use compact padding with **vertical centering**.
- **Buying / auction list (mobile)** — Same category + price/retail line treatment where applicable.
- **Utilities** — [`frontend/src/utils/buyingCategoryList.ts`](frontend/src/utils/buyingCategoryList.ts), [`AuctionCategoryListBlock`](frontend/src/components/buying/AuctionCategoryListBlock.tsx).

### Fixed

- **Buying / React Query** — After **`DELETE …/manifest/`**, invalidate **`['buying','auctions']`** and **`['buying','auctions','summary']`** so list **`has_manifest`** and counts refresh without a full reload ([`AuctionDetailPage.tsx`](frontend/src/pages/buying/AuctionDetailPage.tsx)).

### Removed

- **Buying / manifests (breaking for automation using these endpoints or commands)** — Staff REST: `pull_manifest`, `manifest_pull_progress`, `manifest_queue`, `pull_manifests_budget`, `manifest_pull_log`. Management commands: `pull_manifests`, `pull_manifests_nightly`, `pull_manifests_budget`, `benchmark_manifest_pull`. Services: `manifest_api_pipeline` and related order-process client code. **Ingestion is CSV upload only** (`POST …/upload_manifest/`, `DELETE …/manifest/`). **Ops:** remove any Heroku Scheduler job that ran `pull_manifests_nightly`.

### Documentation

- **`.ai/extended/`** — `bstock.md`, `backend.md`, `development.md`; bookmarklet no longer references `pull_manifests`.

---

## [2.17.1] — 2026-04-17

User-facing theme: **Manifest retail invariant fixed** — **`ManifestRow.retail_value`** is now **canonically per-unit MSRP** across ingest (CSV upload; `normalize_manifest_row` still normalizes legacy stored API-shaped `raw_data` when present), aggregates (auction list, valuation, manifest mix, detail card), and tests. Extended retail = **`SUM(Coalesce(quantity, 1) × retail_value)`** at query time, never stored. Resolves auctions where multi-qty rows showed inflated **Manifest retail** (e.g. listing **102 units / $7,129** displayed **$15,012**).

### Fixed

- **Buying / aggregates qty-weighted** — [`valuation._manifest_retail_sum`](apps/buying/services/valuation.py), [`valuation.compute_and_save_manifest_distribution`](apps/buying/services/valuation.py), [`api_views.annotate_auction_list_extras`](apps/buying/api_views.py) (`_manifest_retail_sum` annotation), and [`serializers.AuctionDetailSerializer.get_manifest_extended_retail_total`](apps/buying/serializers.py) now use **`SUM(Coalesce(quantity, 1) × retail_value)`**. Auction `estimated_revenue` and the **Manifest retail** detail card field move in lockstep; no model migration.
- **Buying / CSV ingest** — [`manifest_template.standardize_row`](apps/buying/services/manifest_template.py) divides extended-retail columns by **`quantity`** when only `extended_retail` is mapped, logs a warning if both `retail_value` (unit) and `extended_retail` disagree by **>2%**, and warns when an extended value is stored as-is because qty is missing.
- **Buying / API ingest** — [`normalize.normalize_manifest_row`](apps/buying/services/normalize.py) keeps `unitRetail` preferred and now divides `extRetail` by `quantity` when only `extRetail` is present.
- **Buying / category-need** — Distribution bars no longer clip at **20%**. **`bar_scale_max`** is now **`max(max(shelf_pct, sold_pct) across categories, 20%)`** so the tallest bar fills the column while small distributions keep a 20% reference (**`apps/buying/services/category_need.py`**).

### Added

- **`apps/buying/management/commands/diagnose_manifest_retail.py`** — Read-only audit: per-auction `total_units`, `sum_retail`, `sum_ext`, `auction.total_retail_value`, ratio, and a flag (`UNIT_OK` / `EXTENDED_LIKELY` / `AMBIGUOUS` / `NO_LISTING`). Supports `--auction <id>`, `--database`, `--limit`, `--only`.
- **`apps/buying/management/commands/normalize_stored_manifest_retail.py`** — Per-auction backfill (gated by `--auction`): for rows with `quantity ≥ 2`, divides stored `retail_value` by `quantity`. Default-safe `--dry-run`; runs `recompute_auction_full` after writes (skip with `--skip-recompute`).

### Tests

- [`apps/buying/tests/test_normalize_manifest.py`](apps/buying/tests/test_normalize_manifest.py): API extRetail-only row with `qty=3, ext=$90` → `retail_value = $30`; `unitRetail` preferred over `extRetail` when both present; extRetail-only with no qty stored as-is.
- [`apps/buying/tests/test_manifest_upload.py`](apps/buying/tests/test_manifest_upload.py) `StandardizeRowRetailValueTests`: same matrix for CSV templates.
- [`apps/buying/tests/test_valuation.py`](apps/buying/tests/test_valuation.py) `ManifestDistributionTests.test_manifest_distribution_qty_weighted` and `test_manifest_retail_sum_qty_weighted`.

### Documentation

- **Inventory / `PurchaseOrder.retail_value`** — Some backfills store listing total incorrectly (e.g. **~100×** low vs **`notes`** JSON **`ext_retail`**). **`compute_item_cost`** divides by **`PO.retail_value × (1 − est_shrink)`**; a bad listing total inflates **`Item.cost`** and distorts **`CategoryStats`** good-data **`recovery_cost_amount`**, **`avg_cost`**, **`profit_margin`**, and panel **`n`** until corrected. Compare **`ecothrift.inventory_purchaseorder.retail_value`** to **`(regexp_replace(notes, '^[^{]*', ''))::jsonb ->> 'ext_retail'`** when **`notes`** contains **`BACKFILL:`** + JSON; fix **`retail_value`**, then **`python manage.py recompute_all_item_costs`** (optional **`--database production`**) and **`python manage.py compute_daily_category_stats`**.

### Operations (post-deploy — production)

- `python manage.py migrate` (no model changes; safety check).
- `python manage.py diagnose_manifest_retail --database production` — review flagged auctions; compare `sum_ext` vs `auction.total_retail_value`.
- For each affected auction (case by case):
  - **Re-upload** — CSV via the UI (the new `standardize_row` divides extended by qty), OR
  - **In-place fix** — `python manage.py normalize_stored_manifest_retail --auction <id> --dry-run` first, then drop `--dry-run`.
- `python manage.py compute_daily_category_stats --database production` — refresh **`CategoryStats`** + **`category_need_panel`** cache once any backfill completes.

---

## [2.17.0] — 2026-04-16

User-facing theme: **Good-data cohort for recovery and profitability** — **`CategoryStats.recovery_rate`** and dollar amounts now require **sold** rows where **`sold_for`**, **`retail_value`**, and **`cost`** are each between **0.01 and 9999** (all-time). **`avg_sold_price`** / **`avg_retail`** / **`avg_cost`** are means over that same cohort; **`recovery_cost_amount`** and **`good_data_sample_size`** are stored. Category-need API renames **`profit_per_item`** → **`avg_profit`**, **`profit_sales_ratio`** → **`profit_margin`** (dollar-weighted); drops **`return_on_cost`**. Auction list **category need** table: **Avg $** column → **Margin** (%); detail card adds a **Profitability** section (avg retail / sale / profit, recovery, margin, **n**).

### Changed

- **Buying / `CategoryStats`** — Migration **`0019_categorystats_good_data_cohort`**: **`recovery_cost_amount`**, **`good_data_sample_size`**; **`recovery_rate`** / **`avg_*`** help_text. SQL **`_profitability_aggregates()`** replaces **`_recovery_dollars`** + windowed **`_want_avg_rows`**.
- **Buying / category-need** — [`category_need.py`](apps/buying/services/category_need.py): payload fields above.
- **Frontend** — [`buying.types.ts`](frontend/src/types/buying.types.ts), [`CategoryNeedBars.tsx`](frontend/src/components/buying/CategoryNeedBars.tsx), [`CategoryNeedDetail.tsx`](frontend/src/components/buying/CategoryNeedDetail.tsx).

### Documentation

- **`.ai/`** — context, consultant, **`extended/backend.md`**, **`extended/frontend.md`** — good-data cohort and UI column list.

### Operations (post-deploy — production)

- After **`migrate`**, run **`python manage.py compute_daily_category_stats`** (or wait for the daily scheduler) so **`CategoryStats`** and **`category_need_panel`** cache reflect the stricter cohort before staff rely on recovery/margin. **`estimated_revenue`** may shift vs **v2.16.0** for categories where many sold rows lack cost in range.
- Still run once after deploy when shipping **v2.16.0+** cost work: **`python manage.py recompute_all_item_costs`** — see **[2.16.0]** Operations.

---

## [2.16.0] — 2026-04-16

User-facing theme: **Recovery rate replaces sell-through on CategoryStats** — daily SQL now stores **`recovery_rate`** = `SUM(sold_for) / SUM(retail_value)` (all-time qualifying sold rows per taxonomy bucket) and dollar numerators; auction **`estimated_revenue`** uses this ratio in the mix × retail formula. Category need API and UI rename **Thru** → **Recovery**; valuation mix table color bands adjusted for typical thrift recovery (green ≥35%, amber ≥20%).

### Changed

- **Buying / `CategoryStats`** — Migrations **`0017_categorystats_recovery_rename`**, **`0018_alter_categorystats_recovery_rate`**: `sell_through_rate` → **`recovery_rate`**, `sell_through_numerator` / `sell_through_denominator` → **`recovery_sold_amount`** / **`recovery_retail_amount`**. Legacy **`PricingRule.sell_through_rate`** unchanged (CSV seed only).
- **Buying / SQL** — [`category_stats_sql`](apps/buying/services/category_stats_sql.py): `_recovery_dollars()` replaces unit shelf/sold ratio.
- **Buying / valuation** — [`valuation.py`](apps/buying/services/valuation.py): `_recovery_rate_for_category`.
- **Buying / category-need API** — [`category_need.py`](apps/buying/services/category_need.py): `recovery_pct`, `recovery_rate` in row payload.
- **Frontend** — [`buying.types.ts`](frontend/src/types/buying.types.ts), [`CategoryNeedBars.tsx`](frontend/src/components/buying/CategoryNeedBars.tsx), [`CategoryNeedDetail.tsx`](frontend/src/components/buying/CategoryNeedDetail.tsx), [`AuctionValuationCard.tsx`](frontend/src/components/buying/AuctionValuationCard.tsx).

### Documentation

- **`.ai/extended/backend.md`**, **`.ai/extended/ux-spec.md`**, **`.ai/context.md`**, **`.ai/consultant_context.md`**, **`.ai/extended/frontend.md`**, **workspace** `buying-auctions-list-ux/CONTEXT.md` — recovery semantics and UI labels; root **`package.json`** `"version"` aligned with **`.version`** (review_bump).

### Operations (post-deploy — production)

- After **`migrate`** on Heroku (or any host), run **once**: `python manage.py recompute_all_item_costs` — backfills **`Item.cost`** from **`PurchaseOrder.compute_item_cost`** (listing retail × shrink × `total_cost` allocation) for every PO that has items. Idempotent if data already matches; use whenever deploy ships or data fixes require cost realignment. See **`apps/inventory/management/commands/recompute_all_item_costs.py`**.

---

## [2.15.4] — 2026-04-16

User-facing theme: **AI steering and repository hygiene** — consolidate `.ai/` docs, archive initiative files, remove obsolete scripts and env-template clutter; fix `2_push_github.bat` so `git commit -F` uses the full `commit_message.txt` and the batch file parses under `cmd.exe`.

### Documentation

- **Workspace** — Cleared **`workspace/data/`** (generated CSV/JSON; **`.gitkeep`** only). Removed notebook **`README.md`** files; Jupyter setup consolidated in **`.ai/extended/development.md`**. Pruned notebook temp artifacts (**`.csv`**, **`.pkl`**, caches, empty **`bstock-intelligence/`**). Dropped **`workspace/testing/`** gitignore exceptions (folder unused). Updated cross-links in **`README`**, **`databases.md`**, initiatives, **`CHANGELOG`** history where cited.

- **AI steering** — Added [`.ai/protocols/review.0.Bump.md`](.ai/protocols/review.0.Bump.md): docs-audit checklist (steering + extended TOC), semver bump matrix, `CHANGELOG` update rules, drift-check shell snippets; Part 5 documents **`commit_message.txt`** + **`2_push_github.bat`**. Cross-links from `.ai/context.md`, **`README`** AI steering table, and `startup` / `session_checkpoint` / `session_close` protocol relationship tables.
- **Consultant handoff** — Removed **`.ai/protocols/consult_retire_charlie.md`** and **`.ai/protocols/consult_retire_scout.md`**. Advisor bundle procedure is only [`.ai/extended/consultant_handoff.md`](.ai/extended/consultant_handoff.md) (**`workspace/to_consultant/files-update/`**).
- **Personas** — Removed **`.ai/personas/`** (Scout / Christina role prompts). Updated [`.ai/context.md`](.ai/context.md), [`.ai/extended/consultant_handoff.md`](.ai/extended/consultant_handoff.md), and [`.ai/protocols/code.1.Bearing.md`](.ai/protocols/code.1.Bearing.md) so docs do not reference those paths.
- **Workspace hygiene** — Removed **`workspace/notes/`** ignore whitelist for a non-existent tracked script; **`scripts/data/build_sell_through_rates.py`** reads **`workspace/data/historical_keys_mapped.csv`**. Session drop **`workspace/4-16-26 Collection/`** and temp **`workspace/file_cleanup.md`** deleted from disk when present.

- **Env templates** — Removed **`template.env`** and **`extract-env-vars.bat`** from repo root; use **`.env.example`** as the committed template (copy to **`.env`** locally).

- **Initiatives index** — [`.ai/initiatives/_index.md`](.ai/initiatives/_index.md) **Active initiatives** table cleared (no rows); initiative markdown may live under **`_archived/_completed/`** (e.g. buying / UI polish) with session history preserved.

- **AI steering (review_bump)** — Extended TOC parity (**`context.md`** ↔ **`consultant_context.md`**); **`<!-- Last updated -->`** on line 1 of every **`.ai/extended/*.md`** (including **`consultant_handoff.md`**).

### Changed

- **Deploy** — [`scripts/deploy/2_push_github.bat`](scripts/deploy/2_push_github.bat): `git commit -F` on the full [`commit_message.txt`](scripts/deploy/commit_message.txt); validate first line only; reset to `---` on success when not `--called`; avoid `(` in `set /p` prompt and unparenthesized `::` comments that broke **`cmd.exe`**.

---

## [2.15.3] — 2026-04-16

User-facing theme: **AI title category estimate yield and sweep ergonomics** — restored high save rate from **`estimate_batch`** by removing the redundant **`title_echo`** check (rows already match via **`auction_id`**); padded the cached system block past the Haiku **2048**-token minimum so repeated batches can use **`cache_read`** pricing; **`estimate_auction_categories --missing-both`** for robust backfills.

### Changed

- **Buying / AI title category estimate** — **`ai_title_category_estimate.estimate_batch`**: no **`title_echo`** field or verification; system prompt adds edge-case and worked-example sections. **`python manage.py estimate_auction_categories`**: **`--missing-both`** (open/closing, no AI mix and no manifest mix), default **500** cap when used (**`--limit`** overrides).

---

## [2.15.2] — 2026-04-16

User-facing theme: **Retail-weighted category mix and need score** — manifest **`manifest_category_distribution`** is built from **retail value** share per **`fast_cat_value`** (fallback to row counts when all retail is null/zero). While fast-cat mapping is partial, the **Mixed lots & uncategorized** bucket is **redistributed** using existing **`ai_category_estimates`** (same weights used for **`need_score`** SUMPRODUCT). Discovery sweep **no longer caps** AI title estimates at 25 auctions per run; auctions that **already have** **`ai_category_estimates`** are skipped to avoid repeat API calls.

### Changed

- **Buying / valuation** — **`compute_and_save_manifest_distribution`**: retail-weighted percentages; count-weight fallback; **`_mix_for_auction`**: blend Mixed lots with AI when both exist; **`run_ai_estimate_for_swept_auctions`**: no per-sweep cap; skip when AI estimates already present. **`recompute_auction_full`**: when **`has_manifest`**, refreshes manifest distribution from **`ManifestRow`** before recomputing revenue and **`need_score`** (so **`python manage.py recompute_buying_valuations`** backfills retail-weighted mixes for open/closing auctions).
- **Buying / AI title category estimate** — **`ai_title_category_estimate.estimate_batch`**: taxonomy + rules + JSON schema moved into the **cached system block** (Haiku `cache_control=ephemeral`); per-vendor **`_few_shot_block`** now drops rows where **`Mixed lots & uncategorized` ≥ 80%** (treated as incomplete **`fast_cat`** mapping, not a real distribution) and returns an empty block (no literal "no examples" string) when the vendor has none so the user message stays lean.

---

## [2.15.1] — 2026-04-16

User-facing theme: **Manifest pipeline optimizations** — 7 targeted changes to the B-Stock manifest download and post-processing path. Dev timing infrastructure (`manifest_dev_timelog`) for benchmarking pull speed. Benchmark baseline: **~38 s / 1010 rows / ~26 rows/s** via SOCKS5. B-Stock page-size hard cap confirmed at **10 items/page** (ignores `limit` above 10).

### Changed

- **Buying / scraper** — `_fetch_manifest_paginated` now uses a **lazy singleton `requests.Session`** (`_manifest_http_session()`) for TLS connection reuse across paginated manifest GETs (Opt 1). Each page no longer creates a fresh TCP+TLS handshake to `order-process.bstock.com`.
- **Buying / pipeline** — **`CategoryStats`** preloaded **once** before the auction loop in `run_manifest_pull` and passed via `stats=` to `recompute_auction_valuation`, eliminating repeated full-table loads (Opt 2). **`_has_manifest_rows`** `Exists` annotation added to `manifest_pull_queue_queryset` — per-auction `.exists()` DB call removed (Opt 3). **`bulk_create(batch_size=500)`** on `ManifestRow` inserts (Opt 6). **1-deep `ThreadPoolExecutor` prefetch** — fetches next auction's manifest (HTTP) while processing current auction's DB writes; controlled by `MANIFEST_PULL_PREFETCH` setting and `--no-prefetch` flag (Opt 5).
- **Buying / commands** — `pull_manifests_budget` and `pull_manifests_nightly` default `--delay` lowered from **3.0 s** to **1.0 s** (Opt 4).

### Added

- **Dev timing** — `apps/buying/services/manifest_dev_timelog.py`: writes per-pull JSONL to `workspace/…/B-Manifest API/.timelogs/` and appends to `time_summary.md` when `ENVIRONMENT=development`. Version string `MANIFEST_API_PULL_VERSION` bumped per code change.
- **Benchmark command** — `python manage.py benchmark_manifest_pull`: warm-up + AI mapping, N baseline runs, per-auction timing against the dev timelog. Flags `--auction-id`, `--baseline-runs`, `--skip-warmup`.
- **Probe script** — `workspace/…/B-Manifest API/probe_manifest_speed.py`: standalone HTTP timing comparison (shared session vs bare requests) for page-size ceiling validation. **Use with caution** — default args make ~600 API calls; always pass `--limits <single_value>`.

### Removed

- **Buying — staff category-want vote:** **`CategoryWantVote`** model and **`GET`/`POST` `/api/buying/category-want/`**; frontend **`useBuyingCategoryWant`** hook and API helpers; **`apps/buying/services/want_vote.py`** and **`get_want_vote_decay_per_day()`**; **`seed_pricing_rules`** no longer seeds **`buying_want_vote_decay_per_day`**. **Category need** detail card redesigned (raw need-score inputs, **sold-items window since** date). Migration **`0016_remove_categorywantvote`**.

---

## [2.15.0] — 2026-04-15

User-facing theme: **Auction detail UX v3** — restructure the page around the user's decision process instead of data categories. Urgency strip, decision summary, bid reference card, multi-tick gauge, costs input/output split, sell-through color coding, condition chips, compact manifest view. Driven by external UX consultant critique (49/100 → comprehensive overhaul). See **`.ai/extended/ux-spec.md`** for the design spec.

### Added

- **AuctionUrgencyStrip** — full-width `Paper` banner above the analysis grid: hero countdown (h4, pulsing animation under 1h), current price (h5), bid count with "No competition" signal, status chip. Background tints by urgency tier. Replaces the time/price/bids/status section of the old `AuctionEndDetailsCard`.
- **AuctionDecisionSummary** — synthesized deal-assessment banner with left color border (green/amber/red). Margin ratio text ("Current price is X% of breakeven"), inline chips for risk flags (low sell-through categories, low inventory demand) and opportunity signals (no competition + wide margin). Auto-hides when insufficient data.
- **AuctionBiddingCard** — new grid cell (1,2) for static bid-reference data: priority (editable), need score (color-coded), buy now, starting price (moved from AuctionDetailsInfoCard), est. profit (green/red), profitability ratio (green/amber/red thresholds).
- **UX design spec** — `.ai/extended/ux-spec.md`: full specification capturing design philosophy, component specs, color system, typography rules, interaction patterns, and implementation status. Applies project-wide.

### Changed

- **ValuationMaxBidCard** — replaced thin progress bar with a **multi-tick gauge** (10px track, tick marks at breakeven/moderate/target, current price dot marker, labeled positions). Tile boxes now have **color-differentiated left borders** (error.light / warning.light / success.light). Margin text shows computed ratio instead of "Strong margin" chip.
- **ValuationCostsCard** — restructured into **Inputs** (tinted `action.hover` background) and **Calculated** (default background) sections with a `Divider`. Inputs section groups: current price, fees, shipping, shrinkage, profit goal, revenue pre-shrink. Calculated section shows: total cost, expected revenue, **est. profit** (new, color-coded), **margin %** (new, derived).
- **AuctionDetailsInfoCard** — **condition** renders as a color-coded `Chip` (New/Like New → success, Used Good → primary, Used Fair → warning, Salvage → error). **Avg retail per item** shown next to lot size. **Starting price** removed (moved to AuctionBiddingCard).
- **ValuationCategoryTableCard** — **sell-through column** color-coded: >= 75% green, 50-75% amber, < 50% red.
- **AuctionDetailPage** — manifest card: when manifest loaded, shows **compact metadata** (row count, categorized, template, manifest retail) + single-line "Replace manifest" / "Remove" zone instead of a large drag area. Urgency strip + decision summary inserted above the 6-cell grid. Cell 1,2 swapped to `AuctionBiddingCard`.

### Removed

- **AuctionEndDetailsCard** — replaced by `AuctionUrgencyStrip` (real-time data) + `AuctionBiddingCard` (static reference).

---

## [2.14.1] — 2026-04-15

User-facing theme: **SOCKS5 proxy hardened for all B-Stock HTTP** — PIA `socks5://` (local DNS) as default; optional resolved-IP override; step-based diagnostic script; dev audit logging.

### Changed

- **Buying / scraper** — **All** `*.bstock.com` requests (not just search) route through SOCKS5 when `BUYING_SOCKS5_PROXY_ENABLED=True` via `_request_json`. New `BUYING_SOCKS5_PROXY_IP` (optional resolved IP override) and `BUYING_SOCKS5_LOCAL_DNS` (default recommendation **`True`** for PIA — `socks5://` local DNS; `socks5h://` remote DNS fails with PIA 0x04). `BUYING_SOCKS5_DEV_AUDIT` logs redacted proxy URLs and periodic egress IP probes to `logs/bstock_api.log`.
- **`.env.example`** — `BUYING_SOCKS5_LOCAL_DNS` documented with `True` as recommended default for PIA; `BUYING_SOCKS5_PROXY_IP` added.
- **`ecothrift/settings.py`** — reads `BUYING_SOCKS5_PROXY_IP` (optional).

### Added

- **Diagnostic** — `workspace/tests/socks5_egress_probe.py` rewritten as 6-step Grok-informed diagnostic: resolve proxy hostname, direct egress, `socks5://` + hostname, `socks5://` + IP, `socks5h://` + hostname, optional B-Stock search (`--bstock`). Clear PASS/FAIL per step; scraper-config verdict at bottom.
- **Extended docs** — `.ai/extended/vpn-socks5.md`: full reference for PIA SOCKS5 setup, `.env` keys, `socks5://` vs `socks5h://`, known PIA behavior, diagnostic usage, IP rotation.

---

## [2.14.0] — 2026-04-15

User-facing theme: **Simpler buying NEED scores + inventory item cost** — ratio-based **1–99** category need (daily SQL), auction **`need_score`** / auto **`priority`** as weighted mix of those scores; **PO `est_shrink`** drives **`Item.cost`** from listing retail and total cost (no legacy nightly vendor→PO→sold-only pipeline).

### Added

- **Buying / category need** — `CategoryStats.need_score_1to99` (1–99, min–max across taxonomy buckets from sold vs shelf ratios); auction `need_score` / auto `priority` are the manifest/AI **SUMPRODUCT** of those scores (no profit/time blend). **`compute_daily_category_stats`** drives SQL + open-auction full recompute.
- **Inventory / item cost** — `PurchaseOrder.est_shrink` (default **0.15**); `item_cost = (item.retail / (PO.retail × (1 − est_shrink))) × PO.total_cost` on intake and when `est_shrink` / PO cost / listing retail change. Management command **`recompute_all_item_costs`** for one-shot backfill.
- **Documentation** — **`.ai/context.md`**, **`.ai/consultant_context.md`**, **`.ai/extended/backend.md`**, **`.ai/extended/development.md`**, **`.ai/extended/bstock.md`** updated for the new behavior; deploy scripts use **`recompute_all_item_costs`** instead of **`recompute_cost_pipeline`**.

### Removed

- **Inventory — legacy cost pipeline** — `compute_vendor_metrics`, `compute_po_cost_analysis`, **`compute_item_cost`** (management command), **`recompute_cost_pipeline`**, and related `Vendor` / `PurchaseOrder` analytics fields (`shrinkage_rate`, `misfit_rate`, `avg_sell_through`, `avg_fulfillment`, `shrink_retail_est`, `mistracked_retail`, `misfit_sales_amt`). Nightly scheduler must **not** run the deleted wrapper; use **`recompute_all_item_costs`** only when backfilling costs after deploy.

---

## [2.13.1] — 2026-04-15

User-facing theme: **Buying desktop auction list — snappy interactions + inline row detail** ([`.ai/initiatives/_archived/_completed/ui_ux_polish.md`](.ai/initiatives/_archived/_completed/ui_ux_polish.md), Session 5 follow-up) — stable DataGrid columns, optimistic watch row patch, microtask-friendly query cancel.

### Changed

- **Frontend / buying — desktop list** — `AuctionListDesktop` (**`/buying/auctions`**, `md+`): expand/collapse **chevron** column moved to the **last** column (right of **Time left**); **inline detail** strip under the expanded row via DataGrid **`slots.row`** + **`getRowHeight`** (compact pipe-separated metrics; **Shift+click** row still toggles); theme trims perceived lag — **`MuiIconButton`** / **`MuiCheckbox`**: `disableRipple` + **`transition: none`**; bulk column sort affordance without opacity **transition**; header **`Tooltip`** **`enterDelay={200}`**.
- **Frontend / buying — performance** — Column definitions are **referentially stable**: frequently changing state (**`watchlistIds`**, **`rows`**, selection, sort model, expand id) held in a **`MutableRefObject`** read inside **`renderCell` / `renderHeader`** so optimistic toggles **do not** rebuild all **`GridColDef`** closures and **do not** force a full-grid re-render; **`TimeRemainingCell`** runs its own 1 s interval when under the live countdown threshold (parent **`countdownTick`** no longer invalidates columns every second); custom **row** slot reads expand state from the same ref (stable **`slots.row`**).
- **Frontend / mutations** — **`useBuyingWatchlistToggleMutation`**: optimistic **`patchAllBuyingAuctionLists`** sets **`watchlist_sort`** on the toggled auction so the grid row reference updates with star state; **`void queryClient.cancelQueries`** (non-blocking) instead of **`await`** — same for **`useBuyingThumbsUpMutation`** and **`archiveMutation`** in **`AuctionListPage`**.

---

## [2.13.0] — 2026-04-15

User-facing theme: **Fast auction sweep** + **optional SOCKS5 for search** ([`.ai/initiatives/_archived/_completed/bstock_auction_intelligence.md`](.ai/initiatives/_archived/_completed/bstock_auction_intelligence.md)) — parallel B-Stock search, raw SQL upsert, richer sweep API, single-request Refresh UX.

### Added

- **Buying / sweep** — Parallel **POST** `search.bstock.com` pagination per marketplace (`ThreadPoolExecutor`), default **`limit=200`**, configurable **`BUYING_REQUEST_DELAY_SECONDS`** (default **0**). Raw PostgreSQL **`INSERT … ON CONFLICT`** upsert ([`sweep_upsert`](apps/buying/services/sweep_upsert.py)) preserving **`first_seen_at`** and staff fields; shared **[`listing_mapping`](apps/buying/services/listing_mapping.py)** for listing JSON → auction fields.
- **API** — `POST /api/buying/sweep/` response extensions: **`total_seconds`**, **`total_listings`**, **`by_marketplace`** (per-MP HTTP timing, insert/update/skip/db error counts), **`inserted`**, **`updated`** (alongside **`upserted`**).
- **Frontend** — **Refresh auctions**: one **`POST`** for all active marketplaces (no per-MP loop); loading copy **“Sweeping all marketplaces…”**; [`BuyingSweepResponse`](frontend/src/types/buying.types.ts) types extended.
- **Ops / proxy** — Optional **SOCKS5** for search only (`socks5h`), env **`BUYING_SOCKS5_*`**, **`PySocks`**; URL-encoded credentials in **[`scraper._socks_proxies_for_search`](apps/buying/services/scraper.py)**. **[`workspace/sweep_fast.py`](workspace/sweep_fast.py)** documented as ops-only fallback (no Django).

### Changed

- **`sweep_auctions`** default **`--page-limit`** **200** (was 20).
- **`.env.example`** — buying delay, sweep workers, SOCKS placeholders (Bill: copy to local **`.env`** as needed; not committed).

### Added (dev tooling / workspace — folded in with v2.13.0 release)

- **Dev tooling** — **`scripts/dev/daily_scheduled_tasks.bat`** runs **`compute_daily_category_stats`**, **`scheduled_sweep`**, and **`watch_auctions`** for local parity with Heroku scheduled buying work; optional **`SKIP_BSTOCK=1`** for offline stats-only. Documented in **`.ai/extended/development.md`** and **`.ai/context.md`**.
- **Workspace (consultant):** B-Stock API research — [`.ai/reference/bstock_api_research.md`](.ai/reference/bstock_api_research.md) and probe script [`workspace/test_bstock_endpoints.py`](workspace/test_bstock_endpoints.py) (anonymous + optional JWT; samples under `workspace/data/bstock_api_samples/`).
- **Workspace:** [`workspace/sweep_fast.py`](workspace/sweep_fast.py) — standalone sweep (parallel GET search, `psycopg2` upsert, `workspace/logs/`).
- **Steering:** [`.ai/extended/consultant_handoff.md`](.ai/extended/consultant_handoff.md); [`.ai/reference/handoff_prompt.md`](.ai/reference/handoff_prompt.md); [`.ai/reference/status_board.md`](.ai/reference/status_board.md) (consultant status board template).

### Documentation

- **Consultant handoff bundle** — **`workspace/to_consultant/files-update/`** is **flat** (no subfolders). Canonical procedure: [`.ai/extended/consultant_handoff.md`](.ai/extended/consultant_handoff.md).
- **`.ai/consultant_context.md`**, **`.ai/extended/bstock.md`:** B-Stock search **GET or POST**, **max `limit` 200**; auction/manifest anonymous behavior cross-linked to **`bstock_api_research.md`**; **`_apply_auction_list_visibility`** (live default; **Completed** = last 24h ended).
- **`.ai/extended/backend.md`:** Django DB cache TTLs (**`item_stats_global`**, **`category_need_panel`**, **`item_list_total_count`**); **`suggest_item`** / **`ai_cleanup_rows`** → **`AI_MODEL_FAST`**; category retry + fallback.
- **`.ai/personas/Scout.md`**, **`.ai/personas/Christina.md`:** **Ask / Plan / Agent** rules; **present_files** for consultant `.md` prompts and `.txt` command scripts.

---

## [2.12.1] — 2026-04-14

User-facing theme: **Auction list & detail polish** (Phase 3A, [`.ai/initiatives/_archived/_completed/ui_ux_polish.md`](.ai/initiatives/_archived/_completed/ui_ux_polish.md)) — staff buying UI and buying API filters for active-auctions workflow, manifest truth from uploads, and detail recompute without B-Stock tokens.

### Changed

- **Auction list** — Column reorder (Watch, Thumbs, read-only Priority, raw Need, Vendor, Title, Price, Retail, Cost/retail %, time left); **`estimated_revenue`** / **`profitability_ratio`** removed from list; **manifest** Yes/No from **`ManifestRow`** (uploaded CSV), not B-Stock flag; **`q`** search (AND across title + marketplace); **Completed** chip + **`completed`** param (last-24h ended vs live default). **`_apply_auction_list_visibility`** for live vs completed.
- **Auction detail** — Manifest grid columns (**Ext Retail**, **% of Manifest**); action row under title (Watch → Update → B-Stock); **`POST …/recompute_valuation/`** for local recompute.

---

## [2.12.0] — 2026-04-13

User-facing theme: **Memory/performance**, **buying category need**, **inventory & POS UX** (Phase 1–2), and **faster item list** — ops tuning, caches, lean APIs, enter-to-commit search, Add Item taxonomy, AI fast defaults, plus **cached total count** for unfiltered item lists.

### Added

- **Inventory / POS — Phase 2 polish** ([`.ai/initiatives/_archived/_completed/ui_ux_polish.md`](.ai/initiatives/_archived/_completed/ui_ux_polish.md)) — Item list (`ItemListPanel`) and POS **transactions** receipt search commit on **Enter** / **Search** (draft text does not refetch lists). **Orders list API** — `PurchaseOrderListSerializer` with **`has_manifest`**; list queryset skips heavy PO stats annotations; no `processing_stats` or nested `manifest_file` on list. **Add Item** — category **taxonomy `Autocomplete`**, **retail (MSRP)** + validation, brand default **Generic**; **`PurchaseOrderListRow`** type for list responses. **AI** — `suggest_item` and `ai_cleanup_rows` default **`AI_MODEL_FAST`**; suggest-item includes canonical category list, **one retry** if category invalid, fallback to **Mixed lots & uncategorized**.
- **Item list API — cached total count** — For **unfiltered** list requests (no `q`, `search`, status/condition/source, filterset fields, or `updated_after`), DRF pagination **`count`** uses **`cache.get_or_set('item_list_total_count', …, 300)`** so large-table **`COUNT(*)`** is not repeated every request (`ItemListPagination` + `CachedTotalCountPaginator`). Filtered lists still run a normal count.
- **Heroku memory ops** — [`docs/operations/heroku-memory.md`](docs/operations/heroku-memory.md): `log-runtime-metrics`, tail web dyno, rollback note (pairs Procfile/Gunicorn + cache deploy).
- **Consignment agreements** — `SearchFilter` on list API so Add Item agreement autocomplete can search by number / consignee fields.

### Changed

- **Pagination** — DRF `max_page_size` **200** (was 1000); **Gunicorn** explicit `--workers 2`, `--max-requests` + jitter (Procfile).
- **Cache** — Django **database** cache backend (`django_cache_table`; tests use LocMem); **TTL-only** cache for item **global** stats block and **category-need** API response (no signal invalidation).
- **Purchase orders (list)** — Annotated item/batch counts for `processing_stats`; **list** no longer prefetches all `manifest_rows` / `batch_groups` (detail still prefetches manifest rows).
- **Item stats API** — `_item_stats_payload` uses a **single aggregate** query where applicable.
- **Buying / category need** — Metric windowing: all-time financials and `sell_through_pct` denominator; 90-day **`sold_count`** / **`sold_pct`** unchanged semantically; [`CategoryNeedBars`](frontend/src/components/buying/CategoryNeedBars.tsx) layered bars (see [`.ai/initiatives/_archived/_completed/ui_ux_polish.md`](.ai/initiatives/_archived/_completed/ui_ux_polish.md)).
- **Frontend lists** — **Server-side** DataGrid pagination for orders, items (`ItemListPanel`), POS transactions; **`useItemsAllPages`** for Processing page when a PO has many items; item list **`q`** and POS receipt filter use **committed** search (Enter/Search/Clear), not live-typing refetch.
- **Add Item form** — Purchase order and agreement pickers: **async** search (small page size) instead of loading hundreds of rows.

---

## [2.11.1] — 2026-04-12

User-facing theme: **Production deployment patch** — backfill data live on Heroku, cost pipeline and inventory ID generation hardened for remote DB.

### Added

- **Optional `DATABASES['production']`** — configure via **`PROD_DATABASE_*`** (see **`ecothrift/settings.py`**). Inventory management commands accept **`--database default|production`** and **`--no-input`** for scripted runs (e.g. **`scripts/deploy/run_production_backfill.bat`**).

### Changed

- **`Product.generate_product_number`** / **`Item.generate_sku`** — when saving with **`using=`**, sequence queries target that database (avoids **`PRD-*` / `ITM*` collisions** when backfilling to a non-default alias).
- **`backfill_phase2_products_manifests`** — **`IntegrityError`** around product saves; **bulk_create** with **`ignore_conflicts`** and smaller batches for remote; **`ManifestRow`** / **`Item`** **`bulk_create`** use **`.using(db)`** (not invalid **`using=`** kwarg).
- **`backfill_phase5_categories`** **`--map-v1`** — progress logging + **`stdout.flush()`**; batch size **500** on **`production`**; **`.only()`** on item querysets to reduce payload over the wire.
- **`classify_v2_iterate`**, **`classify_v2_status`**, **`classify_v2_validate`** — **`--database`** / **`--no-input`** ( **`command_db`** pattern).

### Fixed

- **Data migrations:** PO retail/cost corrections (**WAL135287**, **TGT126675**, **WFR10979**, **CST423585**, **AMZ24714**); **retag category inheritance** for **`RETAGGED_FROM_DB2:`** notes.
- **Pink-tag loads** — **`compute_item_cost`** uses alternate allocation when PO fulfillment rate is below **0.15**.
- **Production hygiene:** legacy **HISTORICAL** rows removed; **`Item.retail_value`** populated; **cost pipeline** (**vendor metrics**, **PO analysis**, **item cost**) run on production.

---

## [2.11.0] — 2026-04-11

User-facing theme: **Acquisition cost pipeline hardened** — vendor merge, shrink vs misfit decomposition, nightly recompute on Heroku.

### Added

- **`Vendor.misfit_rate`** — Estimated share of PO retail gap from untracked/misfit sales (marketplace vendors only); **`shrinkage_rate`** now means **true** shrink after that share is removed. **`compute_vendor_metrics`** uses global decomposition (orphan POS lines vs missing retail) for codes `AMZ`, `CST`, `ESS`, `HMD`, `TRGET`, `WAL`, `WFR`; other vendors keep legacy composite shrinkage with `misfit_rate` null.
- **Data migration** [`0018_merge_tgt_into_trget`](apps/inventory/migrations/0018_merge_tgt_into_trget.py) — Reassigns `PurchaseOrder`, `CSVTemplate`, and `VendorProductRef` from duplicate Target vendor **TGT** to canonical **TRGET**; **`TGT`** row retained with **`is_active=False`**.

### Changed

- **v2.10.0 cleanup (themes in this release notes bundle):** SKU / product number sequencing fix, retag scaffolding removal, historical transaction HT filter, AI cleanup cancel race, vendor prefix investigation.
- **`Item.retail_value`** field (populated from legacy DBs via **`populate_item_retail_value`**); **`Item.cost`** repurposed as **allocated acquisition cost** (was incorrectly used for retail in older flows).
- **Cost pipeline:** **`compute_vendor_metrics`**, **`compute_po_cost_analysis`**, **`compute_item_cost`**, wrapper **`recompute_cost_pipeline`**; Heroku Scheduler runs **`python manage.py recompute_cost_pipeline`** nightly.

---

## [2.10.0] — 2026-04-11

User-facing theme: **Buying dashboards and category need reflect ~3 years of real historical inventory and sales** after the V1/V2 backfill and taxonomy pipeline (local database where the backfill was run).

### Added

- **Data backfill — Phase 5 (V2 classification + pricing):** [`backfill_phase5_categories`](apps/inventory/management/commands/backfill_phase5_categories.py) — V1 `--map-v1`; V2 CSV export/import; conservative **`--preclassify-v2`**; **[`classify_v2_iterate`](apps/inventory/management/commands/classify_v2_iterate.py)** (`--sample`, `--apply`, `--status`, `--apply-manual`) for iterative regex rules + manual `product_id` overrides; **`PricingRule`** recomputation from sold BACKFILL items. See [`.ai/initiatives/data_backfill_initiative.md`](.ai/initiatives/data_backfill_initiative.md) Session 6.
- **Phase 5 (continued):** All **19** `PricingRule` categories with data-backed sell-through; `recompute_buying_valuations` over backfilled auctions.
- **Phase 6 (verification):** Category-need API and admin counts verified against loaded data; release gate `manage.py check` + `tsc --noEmit`.

### Added (Phases 0–4, same release)

- **Data backfill (Phase 4):** [`backfill_phase4_sales`](apps/inventory/management/commands/backfill_phase4_sales.py) — load V1/V2 `cart` / `cart_line` and V2 `pos_cart` / `pos_cart_line` into V3 **`Cart`** / **`CartLine`**; `WorkLocation` "Eco-Thrift Main", Register **`BACKFILL`**, system user `backfill@system.local`, one **`Drawer`** per Chicago sale date; payment aggregation; V2 cashier map via legacy `core_user.email`; update BACKFILL **`Item`** `sold_at` / `sold_for` / `status=sold` from lines; flags `--clean`, `--reset-item-sales`, `--delete-historical-transactions`, `--dry-run`, `--limit`, `--skip-v1` / `--skip-v2`, `--skip-item-updates`. See [`.ai/initiatives/data_backfill_initiative.md`](.ai/initiatives/data_backfill_initiative.md) Session 5.
- **Data backfill (Phase 3):** [`backfill_phase3_items`](apps/inventory/management/commands/backfill_phase3_items.py) — load V1/V2 historical `Item` rows from **`ecothrift_v1`** / **`ecothrift_v2`** (`psycopg2`); lookup maps from Phase 1–2 `Product` / `PurchaseOrder`; `bulk_create` with precomputed `search_text`; idempotent `BACKFILL:v1:{code}` / `BACKFILL:v2:{id}` notes; Misfit PO fallbacks; V2 numeric `ITM…` SKUs prefixed `V2-`; `--dry-run`, `--limit`, `--skip-v1` / `--skip-v2`. See [`.ai/initiatives/data_backfill_initiative.md`](.ai/initiatives/data_backfill_initiative.md) Session 4.
- **Data backfill (Phase 2):** [`backfill_phase2_products_manifests`](apps/inventory/management/commands/backfill_phase2_products_manifests.py) — load V1/V2 `Product` and `ManifestRow` from **`ecothrift_v1`** / **`ecothrift_v2`**; products via `save()` for `PRD-*`; manifest rows `bulk_create`; PO linkage; `category` + `specifications` legacy fields; idempotent on `BACKFILL:` tags. See [`.ai/initiatives/data_backfill_initiative.md`](.ai/initiatives/data_backfill_initiative.md) Session 3.
- **Data backfill (Phase 1):** [`backfill_phase1_vendors_pos`](apps/inventory/management/commands/backfill_phase1_vendors_pos.py) — load V1/V2 vendors and purchase orders from legacy PostgreSQL databases **`ecothrift_v1`** / **`ecothrift_v2`** (raw `psycopg2`, same `DATABASE_*` as V3); idempotent `get_or_create`; inline description metadata as JSON on the last line of `notes` (after optional legacy V2 plain-text lines). See [`.ai/initiatives/data_backfill_initiative.md`](.ai/initiatives/data_backfill_initiative.md) Session 2.
- **Data backfill (Phase 0):** [`setup_misfit_backfill_pos`](apps/inventory/management/commands/setup_misfit_backfill_pos.py) — vendor **MIS** (“The Island of Misfit Items”) and placeholder POs **MISFIT-V1-2024** / **MISFIT-V2-2025** for orphan items. [`.ai/initiatives/data_backfill_initiative.md`](.ai/initiatives/data_backfill_initiative.md) — removed ~146.9k `HISTORICAL:db1:`/`HISTORICAL:db2:` `inventory_item` rows; preserved 9,009 real V3 items; `pos_cart` / `pos_cartline` counts unchanged.

### Changed

- **POS reporting:** [`historical_revenue`](apps/pos/views.py) excludes carts on register **`BACKFILL`** from db3 aggregates while **`HistoricalTransaction`** rows exist for db1/db2 (avoids double-counting legacy totals vs `import_historical_transactions`). After deleting db1/db2 historical rows or loading only via Phase 4, totals reflect Carts.
- **Data backfill initiative (Phase 0 close / consultant pass):** Production deployment strategy (export CSVs + `import_backfill`); Phase 1–5 text corrections (inline PO enrichment, verify `PurchaseOrder` mappings before code, product dedup evaluation, backfilled items never `on_shelf`, taxonomy label count unverified). [`.ai/initiatives/data_backfill_initiative.md`](.ai/initiatives/data_backfill_initiative.md). Added [`workspace/scripts/convert_pickles_to_csv.py`](workspace/scripts/convert_pickles_to_csv.py) — pickle→CSV using `pickle/manifest.json` (run in notebook venv if `read_pickle` fails).
- **AI steering / protocols:** Replaced **`review.0.Bump.md`** with **`session.9.Close.md`**; rewrote **`code.0.Startup.md`** (session entry step) and **`code.1.Bearing.md`** (progress vs written session). Generalized consultant bundle workflow (today: **`extended/consultant_handoff.md`**). [`.ai/initiatives/_index.md`](.ai/initiatives/_index.md) uses **Phase** + **Notes** columns; session detail lives in initiative files only. [`.ai/context.md`](.ai/context.md) **Working** section is short capability pointers (detail in **`.ai/extended/`**). Cross-links updated (README, lifecycle protocols, CHANGELOG history where cited). Django admin vs React **`/admin/*`** and retag history serializer guardrails moved to [`.ai/extended/frontend.md`](.ai/extended/frontend.md) and [`.ai/extended/retag-operations.md`](.ai/extended/retag-operations.md).
- **Initiative archiving:** [docs_restructure](.ai/initiatives/_archived/_completed/docs_restructure.md) archived as **completed**; [historical_sell_through_analysis](.ai/initiatives/_archived/_pending/historical_sell_through_analysis.md) moved to **pending** (initial rates seeded manually v2.8.0; data-backed refinement deferred). Session history seeded in initiative files.
- **AI steering / protocols (follow-up):** Added [`.ai/protocols/session.1.Checkpoint.md`](.ai/protocols/session.1.Checkpoint.md) for **mid-session** pulses (session updates, **`[Unreleased]`**, light extended-doc sync). **`code.0.Startup.md`** now includes **framing questions** (success, intent, time, owner, out-of-scope, ship expectation) and points to checkpoints vs **`session_close`**. **`README`**, **`context`**, **`get_bearing`**, **`session_close`** cross-links updated.

### Fixed

- **Data backfill (Phase 3):** [`backfill_phase3_items`](apps/inventory/management/commands/backfill_phase3_items.py) — V1 `SELECT` no longer `JOIN`s `product` on `code` when multiple legacy `product` rows share a code (use `LATERAL … LIMIT 1`); avoids duplicate result rows and bogus `skipped_exists`. Dry-run reports **`would_create`** instead of inflating **`created`**; **`bulk_create`** errors are logged and re-raised. [`.ai/initiatives/data_backfill_initiative.md`](.ai/initiatives/data_backfill_initiative.md) Session 4 close.

### Initiative

- [`.ai/initiatives/data_backfill_initiative.md`](.ai/initiatives/data_backfill_initiative.md) — Phases **0–6** complete on loaded DB (**v2.10.0**); production CSV export / `import_backfill` deployment still deferred.

---

## [2.9.0] — 2026-04-09

### Added

- **Buying — Phase 5 (React UI):** [`.ai/initiatives/_archived/_completed/bstock_auction_intelligence.md`](.ai/initiatives/_archived/_completed/bstock_auction_intelligence.md) — **Auction list** (`/buying/auctions`): valuation **DataGrid** columns — **Profitability** / **Need** pills, **Est. revenue**, **Retail** (manifest vs listing tooltip), **Priority** with Admin **steppers**, **Thumbs up** toggle (Admin), **Time left** with color bands; default server sort **`-priority,end_time`**. **Filter chips** (server-side **`AuctionFilter`** / **`WatchlistAuctionFilter`**): **Profitable**, **Needed**, **Thumbs up**, **Watched**, **Has manifest** — multi-select with Ctrl/⌘ (plain click isolates / clears per row semantics); **marketplace** chips: **All** first, Ctrl/⌘ multi-vendor; layout: **Filters** + **Clear all**, then marketplace row, then filter row; mobile-scaled chips. **Category need panel** (desktop **`md+`**): **Min** / **Window** / **Full** sizing, bar charts, category detail, staff **want vote** slider (debounced). **Auction detail:** **AuctionValuationCard** (full computation breakdown, revenue/fees/shipping/shrinkage/profit-target/priority overrides, **max bid** line), **AiManifestComparisonStrip** when both AI and manifest mix exist. **Watchlist** row tint on main list (≤**100** watchlist IDs for tint query). **Mobile** list: scaled chips, time formatting, infinite scroll. **React Query:** `placeholderData: keepPreviousData` on auction + watchlist list queries so **server pagination** stays stable when the page param changes. **API:** **`GET /api/buying/category-need/`** category rows include **`sell_through_rate`**; list params **`profitable`**, **`needed`**; **`GET /api/buying/watchlist/`** accepts **`marketplace`**, **`status`**, **`has_manifest`**, **`profitable`**, **`needed`**, **`thumbs_up`** (watchlist filter parity with main list). **Backend:** `WatchlistAuctionFilter` extended for **`profitable`**, **`needed`**, **`thumbs_up`**; manifest-based **`has_manifest`** filtering aligned with list queryset.

### Fixed

- **Buying:** Pagination **snap-back** on alternate “next page” clicks (grid saw **`rowCount: 0`** while the next page was loading); **has_manifest** filter uses manifest-row existence consistently; **category distribution** mix math; want-vote slider **debouncing**.

### Changed

- **Buying — B-Stock JWT calls:** Token-backed **HTTP from the REST API** is **disabled** (`501` / `token_backed_bstock_disabled` on **`pull_manifest`**, **`poll`**, etc.) — **CSV upload** and soft-touch sweep remain; ban-risk mitigation (see [`apps/buying/api_views.py`](apps/buying/api_views.py)). **Management commands** may still be run manually where applicable.

### Notes (documentation)

- **Parking lot** entries in the initiative file (data backfill, **Groq** cost idea, **`ai_key_mapping.py`** → **`AI_MODEL_FAST`** one-liner, **`ai_key_mapping.py`** model-discussion follow-up). **AI steering:** tooltips on multi-select chips are one short platform-aware line (**`multiSelectChipTooltip`**).

### Initiative

- [`.ai/initiatives/_archived/_completed/bstock_auction_intelligence.md`](.ai/initiatives/_archived/_completed/bstock_auction_intelligence.md) — Phase **5** **React UI** shipped (**v2.9.0**); **Phase 6** (outcomes) next.

---

## [2.8.0] — 2026-04-09

### Added

- **Buying — Phase 5 (auction valuation):** **`PricingRule`** (flat **`sell_through_rate`** per taxonomy_v1 category — **19** categories; **no** vendor × category matrix; model shape unchanged) and **`CategoryWantVote`** (staff **`value`** 1–10 per category, **`voted_at`**). **`Auction`** valuation fields: **`ai_category_estimates`**, **`manifest_category_distribution`**, **`estimated_revenue`**, **`revenue_override`**, **`fees_override`**, **`shipping_override`**, **`estimated_fees`**, **`estimated_shipping`**, **`estimated_total_cost`**, **`profitability_ratio`**, **`need_score`**, **`shrinkage_override`**, **`profit_target_override`**, **`priority`**, **`priority_override`**, **`thumbs_up`**. **`Marketplace`** defaults: **`default_fee_rate`**, **`default_shipping_rate`**. Migrations **`0009_phase5_auction_valuation`**, **`0010_auction_fee_shipping_overrides`**.
- **Valuation engine:** **`apps/buying/services/valuation.py`** — **`recompute_auction_valuation`**, **`recompute_all_open_auctions`**, **`compute_and_save_manifest_distribution`**, **`get_valuation_source`**, **`run_ai_estimate_for_swept_auctions`**; retail base from manifest sum or **`total_retail_value`**; **`estimated_revenue`** stored **pre-shrinkage**; **`profitability_ratio`** uses **effective revenue after shrinkage** vs **`estimated_total_cost`**; **`revenue_override`** / **`fees_override`** / **`shipping_override`** semantics per initiative (**`coalesce`** for revenue; fee/shipping overrides **USD** only when set).
- **AI title category estimation:** **`apps/buying/services/ai_title_category_estimate.py`** — **`estimate_batch`** with **`AI_MODEL_FAST`**, few-shot from marketplace, batch rows keyed by **`auction_id`** (historical **`title_echo`** check removed in v2.15.3).
- **Category need / want:** **`GET /api/buying/category-need/`**; **`GET`/`POST /api/buying/category-want/`** with **`effective_value`** (step decay toward **5** per **`buying_want_vote_decay_per_day`**). **`apps/buying/services/category_need.py`**, **`want_vote.py`**, **`buying_settings.py`**.
- **Staff controls & serializers:** **`POST`/`DELETE /api/buying/auctions/{id}/thumbs-up/`** (Admin); **`PATCH /api/buying/auctions/{id}/valuation-inputs/`** (Admin) — **recompute** on change. **`AuctionFilter`** **`thumbs_up`**; list **`ordering`** includes **`priority`**, **`estimated_revenue`**, **`profitability_ratio`**, **`need_score`**; list/detail serializers expose **`valuation_source`**, **`has_revenue_override`**, **`effective_revenue_after_shrink`**, etc.
- **Seeds & management commands:** **`python manage.py seed_pricing_rules`** (CSV + **`AppSetting`** keys); **`python manage.py seed_marketplace_pricing_defaults`**; **`python manage.py estimate_auction_categories`**; **`python manage.py recompute_buying_valuations`**.
- **Manifest upload hooks:** **`manifest_upload`** computes **`manifest_category_distribution`** and triggers valuation **recompute** when mapping completes (**`upload_manifest`**, **`map_fast_cat_batch`** when queue clears, **`DELETE …/manifest/`**); **`pipeline`** sweep runs limited AI estimate batch + **`recompute_all_open_auctions`**.
- **Tests:** **`apps/buying/tests/test_valuation.py`**, **`apps/buying/tests/test_phase5_category_need.py`**.
- **Documentation & AI steering:** New protocol [`.ai/protocols/code.1.Bearing.md`](.ai/protocols/code.1.Bearing.md); consultant bundle procedure now [`.ai/extended/consultant_handoff.md`](.ai/extended/consultant_handoff.md); personas [`.ai/personas/Scout.md`](.ai/personas/Scout.md), [`.ai/personas/Christina.md`](.ai/personas/Christina.md); updates to **`.ai/context.md`**, **`.ai/extended/backend.md`**, **`.ai/extended/bstock.md`**, **`.ai/extended/frontend.md`**, **`.ai/consultant_context.md`**, **`.ai/initiatives/_index.md`**, **`bstock_auction_intelligence.md`**.

### Initiative

- [`.ai/initiatives/_archived/_completed/bstock_auction_intelligence.md`](.ai/initiatives/_archived/_completed/bstock_auction_intelligence.md) — Phase **5** backend/API shipped; **next:** Phase **5** React valuation columns (optional) or **Phase 6** outcomes.

---

## [2.7.1] — 2026-04-09

### Added

- **Historical sell-through — consultant PO export:** `python workspace/notes/to_consultant/extract_po_descriptions.py` reads Purchase Orders from local **V1** (`ecothrift_v1`), **V2** (`ecothrift_v2`), and **V3** when `public.inventory_purchaseorder` exists; writes **`workspace/notes/to_consultant/purchase_orders_all_details.csv`** (full PO-level rows, same columns as **`workspace/data/po_descriptions_all.csv`**), plus category distribution / sell-through join outputs and **`po_description_analysis.md`**. Requires root **`.env`** `DATABASE_*`; V3 yields zero rows until inventory migrations / correct DB. Script is tracked in git (see **`.gitignore`** whitelist under **`workspace/notes/to_consultant/`**).

### Changed

- **`.gitignore`:** Whitelist **`workspace/notes/to_consultant/extract_po_descriptions.py`** so the consultant extract is versioned; generated CSV/Markdown under that folder remain ignored.

### Initiative

- [`.ai/initiatives/_archived/_pending/historical_sell_through_analysis.md`](.ai/initiatives/_archived/_pending/historical_sell_through_analysis.md) — tooling toward Phase **3** (sales join); consultant deliverable path documented.

**Note (2026-04-16):** The **`workspace/notes/to_consultant/`** layout and **`.gitignore`** whitelist in the bullets above matched **v2.7.1** at release; later cleanup moved consultant procedures to **`extended/consultant_handoff.md`** and dropped **`workspace/notes/`** tracking. CSV outputs are **`workspace/data/`**.

---

## [2.7.0] — 2026-04-08

### Added

- **Buying — Phase 4.1B (AI template creation, AI key mapping, upload progress):** Unknown CSV headers → Claude proposes **`column_map`** and **`category_fields`**; new or matched **`ManifestTemplate`** saved with **`is_reviewed=True`**; upload continues in one flow. **`POST /api/buying/auctions/{id}/map_fast_cat_batch/`** processes up to **10** unmapped **`fast_cat_key`** values per request; persists **`CategoryMapping`** with **`rule_origin='ai'`** and updates **`ManifestRow.fast_cat_value`**. **`POST …/upload_manifest/`** Stage **1** (template + rows, synchronous) returns **`unmapped_key_count`** and **`total_batches`**. **`DELETE /api/buying/auctions/{id}/manifest/`** deletes manifest rows only (**`ManifestTemplate`** and **`CategoryMapping`** retained). **`fast_cat_key`** values containing **`__no_key__`** (no category fields on the row) are excluded from AI batches and from unmapped counts. See initiative.
- **AI usage logging:** Append-only **`workspace/logs/ai_usage.jsonl`** with **input** / **output** / **cache_creation** / **cache_read** token fields, **Decimal** cost from **`AI_PRICING`** in **`ecothrift/settings.py`**; **`log_ai_usage`** and **`log_ai_usage_from_response`** in **`apps/core/services/ai_usage_log.py`**; retrofitted across AI call sites (chat proxy, inventory AI, buying **`category_ai`**, management commands, 4.1B services). **`scripts/ai/summarize_ai_usage.py`** and **`scripts/ai/summarize_ai_usage.bat`** — totals, by source, by marketplace, by date, last **10** calls, cache stats, interactive clear.
- **Frontend — Buying:** **`ManifestUploadProgress`** and Stage **2** driver (**four** concurrent **`map_fast_cat_batch`** workers); progress bar, running estimated cost, latest mapping label, cancel; **debounced** React Query invalidation (~**1** s) for live **Manifest Rows** and category mix; **Remove manifest** inside manifest card with confirmation; drop/replace controls hidden while **`mapping`**; two-column layout aligned with flex (**`flex: 1`** manifest content card). **`frontend/src/components/buying/ManifestUploadProgress.tsx`**, **`AuctionDetailPage`**.

### Changed

- **Settings / pricing:** **`AI_MODEL`**, **`AI_MODEL_FAST`** (from **`.env`** with defaults in **`ecothrift/settings.py`**); **`AI_PRICING`** per-model rates (Sonnet, Opus, Haiku — input, output, cache write, cache read per million tokens); **`BUYING_CATEGORY_AI_MODEL`** unified as alias to **`AI_MODEL`**. Prompt caching via **`cache_control: {"type": "ephemeral"}`** on system content blocks. **`.env.example`** updated.

### Notes (documented, non-blocking)

- **`DELETE manifest`:** TODO on wrong-marketplace CSV leaving stale AI **`CategoryMapping`** prefixes after row removal — future admin tooling or **`purge_ai_mappings`** option ([`apps/buying/api_views.py`](apps/buying/api_views.py)).
- **Cache hit rate ~0** on fast-cat key batches: prompts under Sonnet **2048**-token minimum cache threshold; no action required.

### Initiative

- [`.ai/initiatives/_archived/_completed/bstock_auction_intelligence.md`](.ai/initiatives/_archived/_completed/bstock_auction_intelligence.md) — Phase **4.1B** shipped; **next: Phase 5** (auction valuation).

---

## [2.6.1] — 2026-04-10

### Added

- **Buying — Phase 4.1A (manifest templates, `fast_cat_key`, static seed):** `ManifestTemplate` model; **`POST /api/buying/auctions/{id}/upload_manifest/`** (multipart CSV); template detection + **`python manage.py seed_fast_cat_mappings`** (343 vendor `fast_cat_key` → taxonomy_v1 rows, fully inlined — no workspace file dependency). See initiative.

### Changed

- **Buying — auction list UI:** All DataGrid columns sortable (including marketplace, title, condition, status, manifest); **Total retail** shows whole dollars with **manifest sum vs listing sweep** via API fields **`total_retail_display`** / **`retail_source`** (tooltip); **Manifest** column shows row count when present; marketplace chip UX: single-click isolates one vendor, **Ctrl/⌘+click** multi-select, helper copy + info tooltip; React Query **refetchOnMount** for auction list and summary so returning from detail shows fresh manifest flags.
- **Buying — auction detail UI:** Two-column layout (metadata card | manifest card); **Open on B-Stock** link lives under manifest drop zone; **Has manifest** badge driven by row count; category mix bar shows **all** canonical categories (no rolled-up “Other”); manifest table **search** + **fast category** filter (server-side **`search`** / **`category`** on **`GET …/manifest_rows/`**).
- **Buying — API:** List queryset annotates manifest retail sum and **`retail_sort`** for ordering; auction detail **`category_distribution`** returns full category list; successful CSV upload sets **`Auction.has_manifest`**.

### Initiative

- [`.ai/initiatives/_archived/_completed/bstock_auction_intelligence.md`](.ai/initiatives/_archived/_completed/bstock_auction_intelligence.md) — Phase **4.1A** manifest upload + fast-cat seed shipped; Phase **5** (valuation) still next.

---

## [2.6.0] — 2026-04-10

### Added

- **Buying — Phase 3 (watchlist polling, snapshots, price history):** **`python manage.py watch_auctions`**; **`GET /api/buying/auctions/{id}/snapshots/`**; **`POST /api/buying/auctions/{id}/poll/`**; auction detail price chart (Recharts) / table on small screens; **`AuctionSnapshot`** time series.

- **Buying — Phase 4 (fast categorization):** **`CategoryMapping`** model; **`ManifestRow.canonical_category`** / **`category_confidence`**; **`apps/buying/taxonomy_v1.py`**; **`seed_category_mappings`**, **`categorize_manifests`** (tier 1 + 3; **`--ai`** / **`--ai-limit`** for Claude tier 2); **`categorize_manifest_rows`** after manifest pull; API **`category_distribution`**; auction detail **category bar** + **chips**.

### Fixed

- **Buying — manifest retail:** **`normalize.py`** converts B-Stock minor-unit integers to dollars where applicable (**`_manifest_retail_to_dollars`**); **`renormalize_manifest_rows`** reapplies to existing rows.

### Changed

- **Initiative** [`.ai/initiatives/_archived/_completed/bstock_auction_intelligence.md`](.ai/initiatives/_archived/_completed/bstock_auction_intelligence.md): Phases **3–4** acceptance complete; **Phase 7** removed from phased plan; **Operational notes** (soft-touch vs invasive sweep, manual manifest path, ban mitigation); **Open questions** updated (ban risk, retrospective deferred). **Consultant:** [`.ai/consultant_context.md`](.ai/consultant_context.md) aligned.

### Initiative

- [`.ai/initiatives/_archived/_completed/bstock_auction_intelligence.md`](.ai/initiatives/_archived/_completed/bstock_auction_intelligence.md) — **Phases 3–4 complete.** **Next: Phase 5** (auction valuation).

---

## [2.5.0] — 2026-04-08

### Added

- **Buying — Phase 2 close-out (2B auction detail, 2C watchlist page, manifest normalization):** Staff React routes **`/buying/auctions/:id`** (`AuctionDetailPage`) and **`/buying/watchlist`** (`WatchlistPage`); sidebar **Buying** links **Auctions** + **Watchlist**. Detail: metadata, pull manifest, star watchlist toggle, manifest **DataGrid** (server pagination, 50/page) or mobile cards + load more. **Watchlist:** **`GET /api/buying/watchlist/`** (auction list shape + nested **`watchlist_entry`**, filters **`priority`** / **`watchlist_status`**, ordering **`end_time`**, **`current_price`**, **`total_retail_value`**, **`added_at`**; default **`end_time`** ascending); remove via existing **`DELETE /api/buying/auctions/:id/watchlist/`** with list invalidation. **Manifest normalization:** **`apps/buying/services/normalize.py`** maps B-Stock order-process JSON (nested **`attributes`**, **`attributes.ids`**, **`uniqueIds`**, **`categories`**, **`itemCondition`**, etc.); optional unmapped-key warnings; **`python manage.py renormalize_manifest_rows`** (no JWT). Unit tests: **`apps/buying/tests/test_normalize_manifest.py`**.

### Changed

- **Phase 2A** (auction list UI) shipped in **v2.4.1**; this minor release completes **Phase 2** under [`.ai/initiatives/_archived/_completed/bstock_auction_intelligence.md`](.ai/initiatives/_archived/_completed/bstock_auction_intelligence.md).

### Initiative

- [`.ai/initiatives/_archived/_completed/bstock_auction_intelligence.md`](.ai/initiatives/_archived/_completed/bstock_auction_intelligence.md) — **Phase 2 (2A–2C) complete.** Next: **Phase 3** (watchlist polling, **`AuctionSnapshot`**, price history).

---

## [2.4.1] — 2026-04-08

### Added

- **Buying — auction list API (staff):** **`GET /api/buying/auctions/`** (paginated, filters, ordering), **`GET /api/buying/auctions/:id/`**, **`GET /api/buying/marketplaces/`**, **`GET /api/buying/auctions/summary/`** (global `last_refreshed_at` + per-marketplace counts), **`POST /api/buying/sweep/`** (runs `pipeline.run_discovery`). **`AuctionFilter`:** `marketplace` accepts comma-separated slugs (`__in`). Contract listings (`listingType` **CONTRACT**) excluded from default list queryset; detail by id still allowed. Model fields **`listing_type`**, **`total_retail_value`** (from B-Stock search `listingType` / `retailPrice`); migration **`0004_auction_listing_type_total_retail`**.

### Changed

- **Frontend — Buying:** Staff routes **`/buying/auctions`** — DataGrid (desktop) + card list with infinite scroll (below **`md`**); marketplace chips as toggle filters with **All** reset (tap last-only chip resets all); global summary counts; last-refreshed label; sequential **Refresh auctions** per marketplace with progress text, spinner, snackbar (partial failures listed); **Load more (N remaining)** on mobile. Shared helpers **`frontend/src/utils/buyingAuctionList.ts`**; split **`AuctionListDesktop`**, **`AuctionListMobile`**, **`AuctionMarketplaceChips`**; **`useBuyingAuctionsInfinite`**. Removed unused **`useBuyingSweep`** hook (sweep calls **`postBuyingSweep`** directly).

### Initiative

- [`.ai/initiatives/_archived/_completed/bstock_auction_intelligence.md`](.ai/initiatives/_archived/_completed/bstock_auction_intelligence.md) — Phase 2A auction list shipped; Phase 2B detail / manifests / watchlist next.

---

## [2.4.0] — 2026-04-07

### Added

- **Buying / B-Stock (Phase 1 complete):** Django app **`apps/buying/`** with models, services (**`scraper`**, **`pipeline`**, **`normalize`**), management commands **`sweep_auctions`**, **`pull_manifests`**, **`bstock_token`**; **`POST /api/buying/token/`** (DEBUG or localhost) writes **`workspace/.bstock_token`**; rejects JWE cookie tokens (`eyJhbGciOiJSU0EtT0FF`). **`scripts/refresh_bstock.bat`**. Bookmarklet and docs: **`apps/buying/bookmarklet/bstock_elt_bookmarklet.md`**. Notebook workbench: **`.ai/extended/development.md (Jupyter)`**. Initiative: [`.ai/initiatives/_archived/_completed/bstock_auction_intelligence.md`](.ai/initiatives/_archived/_completed/bstock_auction_intelligence.md).

### Changed

- **Buying / B-Stock scraper:** Microservice URLs (`search.bstock.com`, `auction.bstock.com`, `listing.bstock.com`, `order-process.bstock.com`, `shipment.bstock.com`). Settings: **`BSTOCK_AUTH_TOKEN`**, **`BUYING_REQUEST_DELAY_SECONDS`**, **`BSTOCK_MAX_RETRIES`**, **`BSTOCK_SEARCH_MAX_PAGES`**. **`DEBUG`** CORS adds **`https://bstock.com`** / **`https://www.bstock.com`** for bookmarklet **`fetch`**. **`get_manifest`**: **`limit`** capped at **1000** per request; paginates with **`offset`** until **`total`** rows. Search listing mapping: **`categories`**, **`winningBidAmount`**, **`numberOfBids`**, **`auctionUrl`**, **`has_manifest`** when **`lotId`** is set; **`merge_auction_state_into_fields`** fills **`startPrice`**, **`buyNow.price`**, **`winningBidAmount`**; money helper treats integers **>= 10000** as cents.

- **Docs / env:** **`.env.example`**, **`.ai/extended/backend.md`**, **`.ai/extended/development.md`**, **`.ai/context.md`**, **`README.md`**, **`.ai/extended/development.md`** (Jupyter), **`.ai/initiatives/_index.md`** (B-Stock row).

### Baseline (release verification)

- **`python manage.py sweep_auctions`:** **97** listing rows upserted across **6** active marketplaces (full pagination run).
- **`python manage.py pull_manifests`:** ran; **0** new manifest rows written in this run (existing rows already present for eligible auctions).
- **Postgres snapshot after sweep:** **98** `Auction` rows, **67,276** `ManifestRow` rows (cumulative across this and prior sessions).

---

## [2.3.0] — 2026-04-07

### Added

- **Buying / B-Stock (Phase 1):** New Django app **`apps/buying/`** for auction intelligence: models `Marketplace`, `Auction`, `AuctionSnapshot`, `ManifestRow`, `WatchlistEntry`, `Bid`, `Outcome`; server-side services **`discover_auctions`**, **`get_auction_detail`**, **`get_manifest`** (manifest URL optional until DevTools capture); **`python manage.py sweep_auctions`** and **`python manage.py pull_manifests`**; Postgres-backed persistence; Django admin registration. Configuration via **`BSTOCK_*`** and **`BUYING_REQUEST_DELAY_SECONDS`** in `.env` (see **`.env.example`**). Explicit **`requests`** dependency in **`requirements.txt`**. Notebook workbench: **`.ai/extended/development.md (Jupyter)`**. Initiative: [`.ai/initiatives/_archived/_completed/bstock_auction_intelligence.md`](.ai/initiatives/_archived/_completed/bstock_auction_intelligence.md).

---

## [2.2.10] — 2026-04-07

### Changed

- **Category research — single-database exports:** **`export_category_bins`** uses Django’s **`default`** connection only. Bins 1–2 run schema-qualified SQL against **`public.*`** (V2-era inventory/POS); Bin 3 uses **`ecothrift.*`**. Removed optional **`DATABASES['legacy']`** / **`CATEGORY_LEGACY_DATABASE_NAME`** from settings — one Postgres database can hold both schemas. SQL script headers and **`workspace/testing/Category Research/`** docs updated accordingly. Initiative (now archived): [`.ai/initiatives/_archived/_completed/category_sales_inventory_and_taxonomy.md`](.ai/initiatives/_archived/_completed/category_sales_inventory_and_taxonomy.md).

---

## [2.2.9] — 2026-04-06

### Added

- **POS — unscannable (pink tag) line:** **`POST /api/pos/carts/{id}/add-manual-line/`** adds a cart line **without** an inventory item (`item` null): `description` (required), optional `unit_price` (default **0.50**), optional `quantity` (default 1). Rejects non-open carts. No `ItemScanHistory` row. Terminal: **Unscannable item** button, dialog (defaults **Pink Tag Item** / **0.50**), description field selected on open, **OK** / Enter submits; cart lines show a **Pink tag** chip when `item` is null. Tests: `apps/pos/tests/test_cart_manual_line.py`. Initiative: [`.ai/initiatives/_archived/_completed/pos_unscannable_manual_line.md`](.ai/initiatives/_archived/_completed/pos_unscannable_manual_line.md).

---

## [2.2.8] — 2026-04-06

### Added

- **POS — sold SKU and resale copy:** Scanning a sold unit returns structured errors (`ITEM_ALREADY_SOLD`, `sku`, `title`). **`ItemScanHistory`** extended with `outcome`, optional `cart` and `created_by`; blocked scans log `pos_blocked_sold`. **`POST /api/pos/carts/{id}/add-resale-copy/`** atomically duplicates a sold item for resale ([`apps/inventory/services/resale_duplicate.py`](apps/inventory/services/resale_duplicate.py)) and adds a line with **`resale_source_sku`** / **`resale_source_item_id`** for staff reporting. Terminal: modal (**Cancel** vs **Create copy and add to cart**). Transactions detail (`/pos/transactions`) shows a staff-only resale caption; printed receipts use normal line **description** only (no internal provenance on the customer copy). Tests: `apps/pos/tests/test_cart_add_item_audit.py`, `test_cart_add_resale_copy.py`. Initiative: [`.ai/initiatives/pos_sold_item_scan_ux_and_audit_trail.md`](.ai/initiatives/pos_sold_item_scan_ux_and_audit_trail.md).

### Deployment

- **Migrations:** apply `inventory` (ItemScanHistory) and `pos` (CartLine resale columns): `python manage.py migrate`.

---

## [2.2.7] — 2026-04-06

### Fixed

- **POS — cart totals:** `Cart.recalculate()` now sums line totals from the database instead of `cart.lines.all()`, which could reuse a stale `prefetch_related` cache after `add-item` or line edits so header/footer totals lagged line rows. Regression tests: `apps/pos/tests/test_cart_totals.py`. Initiative: [`.ai/initiatives/pos_cart_total_stale_prefetch_bug.md`](.ai/initiatives/pos_cart_total_stale_prefetch_bug.md). For local runs without a PostgreSQL test database, use `python manage.py test apps.pos.tests --settings=ecothrift.test_settings` (SQLite in-memory via [`ecothrift/test_settings.py`](ecothrift/test_settings.py)).

- **Routing — Django admin vs React `/admin/*`:** Django **`contrib.admin`** moved from **`/admin/`** to **`/db-admin/`** so hard refresh and direct URLs to in-app pages (e.g. **`/admin/settings`**, **`/admin/users`**) load the React SPA instead of Django’s admin login. Production SPA fallback no longer excludes **`admin/`**; Vite dev proxy targets **`/db-admin`** only. Exact **`/admin`** / **`/admin/`** redirects to **`/db-admin/`** for bookmarks to the old Django admin root. Superusers who used Django Admin at **`/admin/`** should open **`/db-admin/`**. Initiative (archived completed): [`.ai/initiatives/_archived/_completed/django_admin_legacy_navigation.md`](.ai/initiatives/_archived/_completed/django_admin_legacy_navigation.md).

---

## [2.2.6] — 2026-03-31

### Changed

- **Inventory — Retag:** After a successful multi-unit tag (**Labels / qty** > 1), the qty control resets to **1** for the next scan. **Outside initiative** — UX polish (`RetagPage.tsx`).

---

## [2.2.5] — 2026-03-31

### Added

- **Inventory — Retag:** **Labels / qty** (1–50) on **`/inventory/retag`** creates that many new DB3 items (unique SKUs, one `RetagLog` per unit) per scan or manual confirm. **`POST /api/inventory/retag/v2/create/`** accepts optional **`quantity`** (default 1) and returns **`created`** (per-item `new_sku` + `print_payload`). The browser prints each label with the existing local print server **`POST /print/label`** only, staggered **200 ms** between jobs (no new print-server routes).

---

## [2.2.4] — 2026-03-28

### Fixed

- **Layout — sidebar:** Prevent horizontal scrollbars in the left nav: drawer paper and scroll region use **`overflow-x: hidden`**; nav list is full-width with **`minWidth: 0`**; long labels **ellipsis**; section chevrons and icons **`flexShrink: 0`**. **Outside initiative** — UI polish only (`MainLayout.tsx`, `Sidebar.tsx`).

---

## [2.2.3] — 2026-03-28

### Added

- **Inventory — Item detail:** After **Save**, if **price**, **title**, or **brand** changed, a **non-blocking warning banner** (fade + auto-dismiss) recommends **reprinting the label**, with a **Reprint label** action. Initiative closure: [`.ai/initiatives/_archived/_completed/e2e_retag_quick_reprice_fixes.md`](.ai/initiatives/_archived/_completed/e2e_retag_quick_reprice_fixes.md).

### Changed

- **Inventory — Quick Reprice:** **Default 10%** off current price; radio/helper copy updated; **Discount Settings** remains **above** the scan row. **“This Session”** still titled that way; list + totals persist **this browser · local calendar day** (`localStorage`, new list after **local midnight**). Subtle caption under the card explains scope.

---

## [2.2.2] — 2026-03-27

### Added

- **Steering:** Initiative **archiving** requires **explicit user approval** (documented in [`.ai/initiatives/_index.md`](.ai/initiatives/_index.md), [`_archived/ARCHIVE.md`](.ai/initiatives/_archived/ARCHIVE.md), [`.ai/protocols/code.0.Startup.md`](.ai/protocols/code.0.Startup.md), [`.ai/protocols/session.9.Close.md`](.ai/protocols/session.9.Close.md), [`.ai/context.md`](.ai/context.md)). Initiative [`e2e_retag_quick_reprice_fixes.md`](.ai/initiatives/e2e_retag_quick_reprice_fixes.md) **restored** to the active index with expanded scope *(now archived as [completed](.ai/initiatives/_archived/_completed/e2e_retag_quick_reprice_fixes.md)).*
- **Inventory — Quick reprice (sold units):** **`POST /api/inventory/items/:id/duplicate-for-resale/`** (staff) creates a new **on-shelf** item from a **sold** row; **`POST /api/inventory/items/:id/mark-on-shelf/`** (Manager/Admin) when no completed POS sale exists. **Quick Reprice** dialog: **Create unsold copy & reprice**, **Mark on shelf again**, **Cancel**.
- **Inventory — Quick reprice UX:** **This Session** card with **expand/collapse** (chevron) listing all repriced items with links to **`/inventory/items/:id`**. **`?sku=`** query prefill when opening Quick Reprice from item detail.
- **Inventory — Item detail:** **Print tag** and **Reprice** (deep-link to Quick Reprice with `?sku=`). Initiative: [`e2e_retag_quick_reprice_fixes.md`](.ai/initiatives/_archived/_completed/e2e_retag_quick_reprice_fixes.md).

### Fixed

- **Inventory — Quick reprice:** Item list ignored `?sku=` (DRF search uses `search`, not `sku`). Added exact **`sku`** to `ItemViewSet` filterset fields so scans resolve the correct row. **Quick Reprice** uses the shared API client, normalizes SKU, shows **status**, blocks non-sellable statuses; **`POST .../quick-reprice/`** rejects disallowed statuses with HTTP 400.
- **Inventory — Retag history:** History fetch failures show an error alert; summary tiles distinguish **all-time totals** vs **tags this visit** vs **this session only** (server log count).

### Changed

- **Initiatives layout:** Replaced `.ai/plans/` with `.ai/initiatives/` (main `_index`, `_archived/` buckets). Updated `.ai/context.md`, protocols, extended docs, notebook links.
- **Documentation layout:** Setup in `.ai/extended/development.md`; removed standalone `docs/` tree from prior layout; E2E checklist under `workspace/testing/`.

---

## [2.2.1] — 2026-03-25

### Added
- **Print server Windows installer:** `cleanup_legacy_prior()` in `printserver/installer/setup.py` removes legacy V2 stack (Startup `Eco-Thrift Print Server.vbs`, `C:\DashPrintServer` / `C:\PrintServer` when `print_server.py` + `venv\` exist) and frees port 8888 before installing V3; same cleanup runs at start of uninstall. Optional IT batch: `printserver/installer/uninstall_legacy_prior.bat`.
- **Print server** bumped to **1.0.7** (`printserver/config.py`, `CHANGELOG`) for the installer change.

### Changed
- **AI / steering docs:** `.ai/extended/print-server.md`, `.ai/plans/print_server_v3_testing_and_migration.md`, `.ai/reference/PrintServer (V2)/LEGACY_UNINSTALL.md` aligned with in-installer migration (no standalone `scripts/printserver_uninstall_all`); `.ai/context.md` and `README.md` updated.
- **`docs/development.md`:** Print server notes and layout table; this repo’s `docs/` tree may only contain this file plus any other paths you keep locally.

---

## [2.2.0] — 2026-03-25

### Added
- **B-Stock notebook scraper package:** `workspace/notebooks/Scraper/` with `BStockScraper` (`get_auctions`, `update`, `save_to_disk`), HTTP client + config loader, optional Playwright module (`python -m Scraper.browser`), experimental `refresh_token` helper, `examples/bstock_quickstart.ipynb`, CLI `python -m Scraper` when run from `workspace/notebooks`. Secrets in gitignored `Scraper/bstock_config_local.py` (template: `Scraper/config.example.py`).

### Changed
- **Notebooks docs:** `workspace/notebooks/` layout + `docs/development.md` updated for `Scraper/` layout; `.ai/plans/bstock_scraper.md` and plans index refreshed.

### Removed
- Flat B-Stock scripts at `workspace/notebooks/` root (`bstock_scraper.py`, `bstock_scraper_browser.py`, `bstock_refresh_token.py`, `bstock_config.example.py`) — replaced by the `Scraper` package.

---

## [2.1.0] — 2026-03-24

### Added
- **Purchase order reset safety:** `GET /api/inventory/orders/:id/delete-preview/` and `POST /api/inventory/orders/:id/purge-delete/` (order-number confirmation).
- **Preprocessing preview search:** Server-side search over full raw manifest and full standardized output (top-100 preview window per endpoint).
- **Project / AI layout (BEST-spec alignment):** Repo root `.version` and `CHANGELOG.md`; `.ai/protocols/` (`code.0.Startup.md`, `session.9.Close.md`, `code.1.Bearing.md`); `.ai/plans/_index.md` and `plans/archive/`; `.ai/reference/`; committed `scripts/dev/` (`start_servers.bat`, `kill_servers.bat`) and `scripts/deploy/commit_message.txt`.
- **Root spec:** `2.EcoThrift.project_build_spec.md` describing layout, versioning, and protocols.
- **Multi-DB Jupyter:** Tracked `workspace/notebooks/` (selective gitignore): `config.example.py`, `db_explorer.ipynb` — SQLAlchemy + pandas helpers, pickles dir ignored; optional `requirements-notebooks.txt` (includes former ML deps).
- **`.ai/extended/databases.md`:** DB1 / DB2 / DB3 overview; credentials stay out of repo; points to `docs/Database Audits/`.

### Changed
- **App version API:** `GET /api/core/system/version/` reads repo root `.version` only; response still includes `build_date` / `description` as null/empty (reserved).
- **Dependencies:** Merged `requirements-ml.txt` into `requirements-notebooks.txt`; updated `train_price_model`, `categorizer`, `docs/retag/after_retag.md`, and related docs.
- **Notebooks:** `db_explorer.ipynb` resolves notebook dir when Jupyter cwd is repo root; optional `NOTEBOOK_DIR` env; `config_local.py` (gitignored) can load `DATABASE_*` from project `.env`.
- **Preprocessing UI:** Multi-open 3-step accordion (upload → raw sample → standardize); taller default viewports for raw/standardized tables; Inventory and POS sidebar sections collapsible like HR.
- **Docs:** `README.md`, `docs/architecture.md`, `docs/development.md`, `docs/api-reference.md`, `.ai/context.md` updated for new paths and versioning.

### Removed
- `.ai/version.json` and `.ai/changelog.md` (superseded by root `.version` + `CHANGELOG.md`).
- `.ai/procedures/` (replaced by `.ai/protocols/` with merged content).
- `.ai/extended/TOC.md` (extended docs indexed by filename).
- `requirements-ml.txt` (merged into `requirements-notebooks.txt`).

---

## [2.0.0] — 2026-03-04

### Added
- **Retag v2 — DB2→DB3 Migration System**: Full on-site retag workflow. `TempLegacyItem` model (staging table of active DB2 items, populated by `import_db2_staging`). `RetagLog` model (per-event log for retag day). Three `retag_v2_*` API endpoints (`lookup`, `create`, `history`). `RetagPage.tsx` at `/inventory/retag`. Supports 4 price strategies (keep current / % of current / AI estimate / % of retail), auto-print on scan, non-blocking "already retagged" snackbar warnings, always creates a new DB3 item per scan. Paginated history panel with summary tiles (total tagged, sum retail, sum price), search, and session filter. **Both `TempLegacyItem` and `RetagLog` are temporary scaffolding — drop after retag day.**
- **Pricing Model Foundation**: Management commands scaffolded: `import_historical_sold` (~145K sold items from DB1+DB2 for ML training data), `import_historical_transactions` (~68K transactions into `HistoricalTransaction` for multi-generation revenue reporting), `train_price_model` (gradient-boosted price estimator, output to `workspace/models/price_model.joblib`), `backfill_categories` (retroactive category classifier). Ready to run after retag day.
- **`very_good` condition**: Added `('very_good', 'Very Good')` to `CONDITION_CHOICES` on `Item`, `ManifestRow`, and `BatchGroup` models (migration `0010_add_very_good_condition`).
- **Database audits**: Full schema and row-count audits in `docs/Database Audits/` for DB1 (`ecothrift_v1` archive), DB2 local snapshot (`ecothrift_v2`), DB3 / Django dev (`ecothrift_v3`).
- **Retag day ops docs**: `docs/retag/before_retag.md` (prep checklist, data clearing, end-to-end test plan, price strategy guide) and `docs/retag/after_retag.md` (cleanup, historical import, model training, deployment checklist).

---

## [1.9.1] — 2026-02-26

### Fixed
- **POS `CartFilter` `status=open` fallthrough**: `filter_status` only handled `all`, `completed`, `voided` — `open` fell through returning all carts (including voided ones), causing voided carts to be restored on mount. Added `open` to the handled values.
- **Prefetch cache staleness after cart mutations**: `CartViewSet` uses `prefetch_related('lines')` which caches lines on the object. After `add_item` and `manage_line` mutations the serializer read stale prefetch cache, returning data one step behind. Fixed by re-fetching cart via `self.get_queryset().get(pk=cart.pk)` after `recalculate()`.
- **Cart restore stale React Query cache on navigation**: `useCarts` React Query hook served stale cached data instantly on `TerminalPage` remount, restoring an outdated cart before the fresh network response arrived. Replaced with direct `getCarts()` API call in a `useEffect` that always makes a fresh network request.
- **Duplicate CartLines on repeated item scan**: `add_item` was creating a new `CartLine` every time the same SKU was scanned. Now increments `quantity` on the existing line instead.

### Added
- **Inline cart line editing**: Edit icon per line opens in-place `TextField`s for `quantity`, `description`, and `unit_price`. Backend `manage_line` action serves both `PATCH` (update) and `DELETE` (remove) on `lines/{line_id}/`.
- **Void Sale button**: Red "Void" button + `ConfirmDialog` on terminal. Calls `POST /pos/carts/{id}/void/`. Voided carts visible in Transactions by default (status filter defaults to `all`).
- **Drawer reopen**: `POST /pos/drawers/{id}/reopen/` (Manager+) reopens a closed drawer. UI button on closed-drawer cards in `DrawerListPage`.
- **Terminal state machine**: `TerminalState` union + `deriveTerminalState()` drives full-page UI branching (unconfigured / loading / no_drawer / drawer_open_other / ready+active_sale / drawer_closed / manager_mode).
- **Lazy cart creation**: Cart is created on first item scan rather than on an explicit "Start Sale" button. Sale interface shown immediately when drawer is open/ready.

---

## [1.9.0] — 2026-02-25

### Added
- **Processing Page Overhaul** (`ProcessingPage.tsx`): full "Command Center + Side Drawer" redesign
- `useLocalPrintStatus` hook: polls `/health` every 30s, exposes `online`/`version`/`printersAvailable`; persistent green/gray status chip in PageHeader
- Print server graceful degradation: check-in succeeds even when print server offline; warning snackbar + reprint recovery on Checked In tab
- Staggered batch label printing via `Promise.allSettled` with 200ms stagger and inline "Printing X/Y labels..." progress alert
- **MUI Autocomplete order selector** with search, status chips, and per-order progress indicators replacing basic dropdown
- **Circular progress ring** (% complete) + stats chips (on-shelf, pending, batches) in order context bar
- **Always-visible SKU scanner input** with F2 hotkey focus; Enter searches items by SKU and auto-opens side drawer
- **Three-tab queue** (Batches / Items / Checked In) with badge counts; tab selection persists across interactions
- **Right-side MUI Drawer** (`ProcessingDrawer.tsx`) replaces center dialog; shows form + collapsible source data context (product, brand, cost, batch info)
- **Checked In tab**: DataGrid of completed items sorted by check-in time with per-row reprint button
- **Bulk check-in**: checkbox column on Items tab, floating "Bulk Check-In" dialog with shared condition/location/price/cost overrides; calls existing `check-in-items` endpoint; prints staggered labels
- **Detach confirmation popover**: replaces immediate action; shows warning before detaching item from batch
- **Keyboard shortcuts**: F2 (scanner focus), Ctrl+Enter (check-in), Escape (close drawer), Ctrl+P (reprint), N (next item)
- **Auto-advance**: after check-in automatically opens next pending item; toggle switch in stats bar (default ON)
- **Sticky defaults**: condition + location persist in `localStorage` under `processing_sticky_defaults`; pre-fill empty fields on open
- **Copy from Last**: button in drawer copies condition/location/notes from most recently checked-in item
- **Session stats bar** (`ProcessingStatsBar.tsx`): elapsed time, items/hour rate, ETA, session item count, auto-advance toggle
- **Back to Preprocessing** navigation button in PageHeader when an order is selected
- `useItems` and `useBatchGroups` hooks accept `enabled` parameter to prevent fetching all items when no order selected

### Changed
- `queueNotBuilt` logic broadened: triggers for both `delivered` and `processing` status with zero items (was `delivered` only)
- Items query limit raised from 500 to 1000 for large orders
- Replaced local `formatCurrency` in ProcessingPage with shared `formatCurrency` from `utils/format.ts`
- DataGrid density set to `compact` across all three tabs for higher information density

---

## [1.8.0] — 2026-02-25

### Added
- **Local Print Server** (`printserver/`): standalone FastAPI server on `127.0.0.1:8888` for label, receipt, and cash drawer printing via Windows GDI/ESC-POS
- Built-in browser UI at `/` (printer assignment dropdowns, test buttons) and `/manage` (status, auto-start toggle with Enabled/Disabled label, version check, changelog, uninstall)
- Windows self-contained installer (`ecothrift-printserver-setup.exe`) with Tkinter GUI, registry auto-start, port-kill on reinstall
- `distribute.bat` / `distribute.py`: builds both exes, uploads setup exe to S3, registers release in Django DB using management commands — no credentials required
- Django `publish_printserver` management command for credential-less release registration
- Public (no-auth) `print-server-version-public` endpoint for version checks from the print server management page
- Admin SettingsPage redesigned: printer assignment dropdowns, test label/receipt/drawer buttons, Client Download section, Online chip links to `/manage`
- Server-side update-check proxy (`/manage/check-update`) to avoid browser CORS restrictions
- `CORS_ALLOWED_ORIGINS` updated to include `127.0.0.1:8888`

---

## [1.7.0] — 2026-02-21

### Added
- **Preprocessing Undo System**: Every preprocessing step has a working undo with cascade confirmation. `deriveCompletedStep()` is the single source of truth for step completion state. Backend endpoints: `undo-product-matching` (Step 3), `clear-pricing` (Step 4). `cancel-ai-cleanup` updated to cascade and also clear Step 3 matching fields.
- **6-State Step 1 Button Logic**: Standardize step derives state (clear/partial/ready/done/edited/edited_partial) from formula state and standardization status. Two separate button rows: primary actions (Standardize/Re-standardize/Undo) and formula-level actions (Clear Formulas/Cancel Edits/Use AI). Tracks formulas at standardization time via ref for edit detection.
- **Complete Preprocessing in Breadcrumbs**: "Complete Preprocessing" button rendered inline at end of breadcrumb chip row (visible when Step 4 active, all rows priced, not yet finalized).
- **Shared Formatting Utilities**: `formatCurrencyWhole` (commas, no decimals), `formatCurrency` (commas, 2 decimals), `formatNumber` (locale-formatted counts) in `frontend/src/utils/format.ts`. Applied across OrderListPage, OrderDetailPage, FinalizePanel.
- **Auto-Build Check-In Queue on Deliver**: `deliver` endpoint automatically creates Items + BatchGroups when manifest rows exist and no items exist. Eliminates manual "Build Check-In Queue" step for the standard flow. `create-items` endpoint preserved for edge cases (manifest processed after delivery).
- **Section Dividers**: `<Divider>` components between major sections in all 4 preprocessing step panels for visual clarity.

### Changed
- **Breadcrumb Navigation**: Removed all "Continue to..." / "Next Step" / "Confirm Products" navigation buttons from Steps 1-3. Navigation is exclusively via breadcrumb chips with 4 visual states (selected/done/ready/notReady with pulse animation). Accept All in Step 3 now also confirms/submits decisions.
- **OrderDetailPage**: All 4 action buttons (Back/Preprocessing/Processing/Delete) merged into PageHeader row. Separate "Go To" card removed.
- **OrderListPage**: Actions column moved to first position with 'Actions' header.
- **Step 2 Buttons**: Renamed (Run Cleanup, Pause Cleanup, Restart Cleanup, Cancel Cleanup, Clear Cleanup). Removed Re-run when done — only Clear shown.
- **Step 3 Accept All**: Only visible when undecided matched rows exist; shows count.
- **Step 4 renamed**: "Review & Finalize" → "Pricing" throughout.
- **Preview Empty State**: Changed from "Click Preview Standardization" to "Preview will appear when formulas are applied."
- **ConfigurablePageSizePagination**: Custom DRF pagination class allows client to specify `page_size`.

### Fixed
- Processing page "No rows" issue: broadened `queueNotBuilt` logic to always render queue sections when an order is selected.
- `deliver` endpoint now auto-creates items from manifest rows, preventing "Build Check-In Queue" friction.

---

## [1.6.0] — 2026-02-18

### Added
- **AI Integration Foundation** (`apps/ai/`): New Django app with `ChatProxyView` (POST `/api/ai/chat/`) and `ModelListView` (GET `/api/ai/models/`) proxying Anthropic Claude API. Models: `claude-sonnet-4-6`, `claude-haiku-4-5`.
- **Expression-Based Formula Engine** (`apps/inventory/formula_engine.py`): Full expression parser supporting `[COLUMN]` refs, functions (`UPPER`, `LOWER`, `TITLE`, `TRIM`, `REPLACE`, `CONCAT`, `LEFT`, `RIGHT`), `+` concatenation, and quoted string literals. Used by `normalize_row()` alongside legacy source+transforms path.
- **AI-Assisted Row Cleanup**: `POST /api/inventory/orders/:id/ai-cleanup-rows/` sends manifest rows to Claude in batches for title/brand/model/specs cleanup. Supports `batch_size` and `offset` for frontend-driven batch processing.
- **AI Cleanup Status & Cancel**: `GET ai-cleanup-status/` returns progress counts; `POST cancel-ai-cleanup/` clears all AI-generated fields.
- **Concurrent Batch Processing**: Frontend worker pool pattern — configurable batch size (5/10/25/50 rows) and concurrency (1/4/8/16 threads). Up to 16 simultaneous API requests for faster processing.
- **Expandable Row Detail Panels**: Cleanup table rows are expandable with chevron toggle. Expanded view shows side-by-side "Original Manifest Data" vs "AI Suggestions" cards with change highlighting, specifications key-value grid, and AI reasoning quote block. Multiple rows expandable simultaneously.
- **Standalone Preprocessing Page**: Moved from `/inventory/orders/:id/preprocess` to `/inventory/preprocessing/:id` with its own sidebar navigation entry. localStorage persistence of last preprocessed order ID. Legacy route redirects for backward compatibility.
- **Product Matching Engine**: Fuzzy scoring (UPC exact, VendorRef exact, text similarity) + AI batch decisions. New fields on `ManifestRow`: `match_candidates`, `ai_match_decision`, `ai_reasoning`, `ai_suggested_title/brand/model`. Endpoints: `match-products`, `review-matches`, `match-results`.
- **ManifestRow Extended Fields**: `title`, `condition`, `batch_flag`, `search_tags`, `specifications` (JSONField), plus all AI suggestion and match fields. Two new migrations applied.
- Frontend API layer: `ai.api.ts`, `useAI.ts` hooks, `ModelSelector` component, cleanup/status/cancel API functions and React Query hooks.
- `StandardManifestBuilder` reworked for expression text input with syntax highlighting and autocomplete.
- `RowProcessingPanel` with flat form layout: AI cleanup controls, rows table, product matching section, review decisions section.
- `FinalizePanel` with merged pricing controls.

### Changed
- Preprocessing stepper: 4 steps (Standardize Manifest → AI Cleanup → Product Matching → Review & Finalize)
- Manifest upload removed from preprocessing page (stays on Order page)
- `useStandardManifest` hook reworked to use `formulas: Record<string, string>` instead of rules-based state
- `MANIFEST_TARGET_FIELDS` and `MANIFEST_STANDARD_COLUMNS` updated with new fields
- Default batch size changed to 5 rows; default concurrency set to 16 threads

### Fixed
- Infinite re-render loop in `PreprocessingPage.tsx`: `useEffect` dependency on full `order` object replaced with scalar values (`orderVendorCode`, `orderPreviewTemplateName`); `rawManifestParams` useMemo dependency changed from object ref to boolean; `matchSummary` prop memoized with `useMemo`
- Step 4 (Review & Finalize) freeze: template name and step-derived effects guarded to prevent update-depth loop; FinalizePanel table paginated (50 rows/page) to avoid rendering 400+ rows and blocking main thread
- `anthropic` library lazy-imported in `apps/ai/views.py` to prevent `ModuleNotFoundError` at Django startup
- Outdated Claude model IDs replaced: `claude-sonnet-4-5-20250514` → `claude-sonnet-4-6`, `claude-haiku-3-5-20241022` → `claude-haiku-4-5`
- `cancel_ai_cleanup` corrected from `specifications=dict` to `specifications={}`

---

## [1.5.0] — 2026-02-17

### Added
- `PreprocessingPage` at `/inventory/orders/:id/preprocess`: dedicated 3-step stepper wizard (Upload Manifest → Standardize Manifest → Set Prices) extracted from `OrderDetailPage`
- Route added in `App.tsx` for the new preprocessing page
- "Clear All" button in the pricing step to wipe all proposed prices and auto-save
- Warning `Alert` on Step 3 when any manifest rows are missing `retail_value`
- Auto-save on every pricing action (Apply to All, Clear All, individual field blur) with inline saving indicator

### Changed
- `OrderDetailPage` simplified: full preprocessing accordion block removed (~260 lines), replaced with a single "Open Preprocessing" CTA card
- Step 3 pricing UI redesigned: removed mode toggle, all price inputs always editable, no explicit Save Prices button
- `retail_value` mapping is now enforced as required at standardization — `handleStandardizeManifest` blocks with a warning snackbar if unmapped

### Fixed
- Infinite render loop in `PreprocessingPage`: `manualPrices` `useEffect` now uses stable `rowsKey` dependency (row IDs joined as string) instead of `manifestRows ?? []` which created a new array reference every render

---

## [1.4.0] - 2026-02-16

### Added
- New Standard Manifest preprocessing contract with `preview-standardize` and `process-manifest` support for function chains per standard column
- Pre-arrival manifest pricing support on `ManifestRow` (`proposed_price`, `final_price`, `pricing_stage`, `pricing_notes`)
- New pricing endpoint `POST /api/inventory/orders/:id/update-manifest-pricing/` for bulk manifest-row pricing updates
- New check-in endpoints:
  - `POST /api/inventory/orders/:id/check-in-items/` (bulk order check-in)
  - `POST /api/inventory/items/:id/check-in/` (single-item check-in)
  - `POST /api/inventory/batch-groups/:id/check-in/` (batch check-in)
- New check-in tracking fields on items: `checked_in_at`, `checked_in_by`
- New reusable frontend Standard Manifest modules:
  - `useStandardManifest` hook
  - `StandardManifestBuilder` component
  - `StandardManifestPreview` component

### Changed
- Replaced old order preprocessing UI with a cleaner Standard Manifest workflow and primary action **Standardize Manifest**
- Replaced prior processing page with a unified processing workspace centered on:
  - set fields,
  - check in,
  - print tags
- `create-items` now acts as a check-in queue builder and enforces post-delivery creation

### Fixed
- Removed old row-expression preprocessing/filtering flow that caused clunky UX and replaced it with explicit standard-column mapping
- Reduced processing-step/button sprawl by consolidating actions into a single arrival workflow

---

## [1.3.0] - 2026-02-16

### Added
- M3 inventory processing implementation finalized: all units are created as `Item` rows with optional `BatchGroup` acceleration for high-quantity rows
- Full manifest preprocessing flow on order detail page: raw row selection, row-expression selection (`1-50,75`), source-to-target column mapping, and per-field transforms
- Transform support in manifest normalization: `trim`, `title_case`, `upper`, `lower`, `remove_special_chars`, and `replace`
- Header-signature-based template workflow: load prior formulas by manifest header signature and save updated mappings for future uploads
- New inventory endpoint `GET /api/inventory/orders/:id/manifest-rows/` for full CSV row retrieval during preprocessing
- New M3 inventory APIs and UI integrations for product matching, batch group processing, item detachment, item history, and category CRUD

### Changed
- `process-manifest` now parses the full uploaded manifest file (not only preview rows) when explicit `rows` payload is not provided
- Processing page redesigned around M3 queues: Batch Queue + Individual Queue + Detached/Exception items
- Order detail manifest workflow now aligns to M3 sequence: preprocess -> process rows -> match products -> create items+batches -> mark complete
- Inventory and project documentation updated to make M3 the authoritative processing model

### Fixed
- Corrected manifest processing bug where only 20 preview rows were normalized instead of the full uploaded file

---

## [1.2.0] - 2026-02-13

### Added
- Purchase Order 6-step status workflow: ordered → paid → shipped → delivered → processing → complete
- Status action buttons: Mark Paid, Mark Shipped, Mark Delivered with dedicated UX modals
- Status undo buttons: Undo Paid, Undo Shipped, Undo Delivered to revert status changes
- "Shipped" modal with dual modes (Mark Shipped / Edit Shipped) including date pickers for shipped_date and expected_delivery
- Cost breakdown: purchase_cost + shipping_cost + fees = total_cost (auto-computed in model save)
- New PO fields: paid_date, shipped_date, retail_value, condition (dropdown), description, order_number (editable)
- Auto-generated order numbers (PO-XXXXX) with option to provide custom values
- CSV manifest upload persists to S3 with S3File record and manifest_preview JSON field
- S3File download URL via presigned URL property
- Manifest file info bar on detail page with filename, size, upload date, and Download button
- Ordered date editable on both create and edit forms
- Order list view enhanced with Description, Condition, Items, Retail Value columns

### Changed
- PO status choices renamed: `in_transit` → `shipped`, added `paid`
- Edit Order dialog reorganized: Order # + Date → Details → Costs → Notes (consistent across create/edit/detail)
- Create Order dialog now includes all fields matching edit dialog (# Items, condition, retail value, description)
- Upload manifest endpoint now returns full order detail instead of transient preview
- useUploadManifest hook invalidates specific order query for immediate UI refresh

---

## [1.1.0] - 2026-02-13

### Added
- Multi-role user model: User can simultaneously hold Employee, Customer, and Consignee profiles via Django Groups
- User `roles` property returning all assigned group names
- Employee termination workflow: termination type (10 industry-standard types), date, notes, status badge with tooltip
- Consignee account management: create from existing or new user, profile editing, soft-delete
- Consignee detail page with account settings and nested agreements (drop-offs)
- Customer management: full CRUD with auto-generated customer numbers (CUS-XXX)
- POS customer association: scan customer ID (CUS-XXX) at terminal to link customer to cart
- Admin password reset: generates temporary password for any user
- Forgot password flow: request reset token, enter new password (email delivery stubbed)
- Time entry modification requests: employee submit, manager approve/deny
- Phone number formatting utility (formatPhone, maskPhoneInput, stripPhone) applied across all UI
- Reusable ConfirmDialog component for destructive actions
- StatusBadge tooltip support for contextual information on hover
- Item detail page for viewing/editing individual inventory items
- ForgotPasswordPage with multi-step form
- ConsigneeDetailPage with profile editing and agreement management

### Changed
- AccountsPage rewritten to list consignee people (accounts) instead of agreements
- Agreement creation now defaults commission rate from consignee profile, start date to today, terms to standard template
- ConsigneeAccountViewSet uses user ID for lookups (not profile ID)
- DataGrid action columns vertically centered across all pages
- Date input fields use shrunk labels to prevent overlap
- Add Consignee dialog uses ToggleButtonGroup instead of confusing toggle switch

### Fixed
- EmployeeDetailPage crash: departments.map TypeError from paginated API response
- ConsigneeDetailPage 404: ID mismatch between frontend (user ID) and backend (profile ID)

---

## [1.0.0] - 2026-02-13

### Added
- Django 5.2 backend with 6 apps: accounts, core, hr, inventory, pos, consignment
- Custom User model with email-only authentication
- JWT auth with httpOnly cookie refresh tokens and in-memory access tokens
- Role-based access: Admin, Manager, Employee, Consignee (Django Groups)
- React 19 + TypeScript frontend with Vite, MUI v7, TanStack React Query
- 24 page components across dashboard, HR, inventory, POS, consignment, admin, and consignee portal
- Time clock with automatic clock-in (empty body POST)
- Sick leave accrual system (1 hour per 30 hours worked, 56-hour annual cap)
- Inventory pipeline: vendors, purchase orders, CSV manifest processing, item creation
- POS terminal with SKU scanning, cart management, cash/card/split payments
- Cash management: drawer open/close/handoff, cash drops, supplemental drawer, bank transactions
- Denomination breakdown tracking (JSON fields) across all cash operations
- Consignment system: agreements, item tracking, payout generation
- Consignee portal: self-service items, payouts, summary dashboard
- Dashboard with today's revenue, weekly chart, 4-week comparison table, alerts
- Public item lookup by SKU (no auth required)
- Local print server integration service (FastAPI at localhost:8888)
- Seed data management command (groups, admin user, registers, settings)
- Heroku deployment config (Procfile, WhiteNoise, gunicorn)
- Project documentation in docs/
- Developer workspace with bat scripts and Jupyter notebook
