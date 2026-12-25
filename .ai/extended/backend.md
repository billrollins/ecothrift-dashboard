<!-- Last updated: 2026-12-25 (Dash #320: the Auctions page and the daily buying round; Retail: Needs attention and AI choose) -->

# Eco-Thrift Dashboard — Backend Context

## Project Structure

Django project with apps under `apps/`:

| App | Purpose |
|-----|---------|
| `apps.accounts` | Users, auth, profiles (Employee, Consignee, Customer) |
| `apps.core` | Shared models: WorkLocation, AppSetting, S3File, PrintServerRelease, EnhancementRequest, AiModel, AiTier, AiAction |
| `apps.hr` | HR: Departments, time entries, pay numbers, shifts |
| `apps.inventory` | Vendors, purchase orders, products, items, processing, formula engine |
| `apps.ai` | Claude API proxy: chat endpoint, model list |
| `apps.pos` | Registers, drawers, carts, receipts, cash management |
| `apps.consignment` | Consignment agreements, items, payouts |
| `apps.buying` | B-Stock auction intelligence: marketplaces, auctions, manifests, watchlist, bids, outcomes; `CategoryMapping`, **`ManifestTemplate`** (CSV header signature + column map); services **`ai_manifest_template`**, **`ai_key_mapping`**, **`manifest_upload`**; management commands `sweep_auctions`, `renormalize_manifest_rows`, `seed_category_mappings`, `seed_manifest_templates`, `seed_fast_cat_mappings`, `categorize_manifests`, `watch_auctions`; **`POST /api/buying/auctions/{id}/upload_manifest/`** (multipart CSV); **`POST …/map_fast_cat_batch/`**; **`DELETE …/manifest/`**; dev-only `POST /api/buying/token/` for JWT ingest; **manifest pull** (superuser): `BStockToken`, `ManifestPullJob`, `ManifestPullLog`, services **`bstock_token_store`**, **`manifest_pull`**, command **`pull_shortlist_manifests`**, **`GET/POST/DELETE /api/buying/bstock-login/`**, **`GET/POST/DELETE /api/buying/manifest-pulls/`** (see [`bstock.md`](bstock.md) → Manifests) |
| `apps.webstore` | Public storefront + Online Sales staff APIs; announcements + holiday hours overrides |
| `apps.mailbox` | Microsoft Graph mail |
| `apps.blog` | Blog Studio |
| `apps.floorplan` | Floorplan builder |
| `apps.labels` | Custom Label Studio |
| `apps.keys` | Keys, key rings and their check-out log; AI key read and photo search (see [`keys.md`](keys.md)) |
| `apps.routines` | Periodic / on-demand fill-in forms, Sections, Retail QA Command Center (`/api/routines/qa/`) |
| `apps.documents` | PDF upload, field placement, assignment, flattened signed PDFs |
| `apps.retail` | Retail > Needs attention and Quick reprice > AI choose: what sat 30 days at one Price, and the pick for it (THE BINS or a New Price) |

Root URL prefixes: `api/auth/`, `api/accounts/`, `api/core/`, `api/hr/`, `api/inventory/`, `api/ai/`, `api/pos/`, `api/consignment/`, `api/buying/`, `api/webstore/`, `api/mailbox/`, `api/blog/`, `api/floorplan/`, `api/labels/`, `api/routines/`, `api/documents/`, `api/retail/`.

**Webstore hours + announcements (v2.89.0 / v2.89.1):** Weekly clock stays AppSetting `online_sales.hours`. Dated exceptions are `StoreHoursOverride`; `apps/webstore/services/hours.py` `effective_day()` wins for hold expiry and `GET /api/webstore/config/` (`overrides`, `today`, `regular_label`, `resume_label`). `holiday_sentence()` is `Mon, Sep 7 (Labor Day): 9 AM to 6 PM, note.` Staff: `AnnouncementViewSet` + `StoreHoursOverrideViewSet` (`IsManagerOrAdmin`). Public: `GET /api/webstore/public/announcements/`, `GET /api/webstore/public/announcement-images/<id>/`. Tokens `{{holiday_hours}}` `{{regular_hours}}` `{{sale_end}}` `{{store_name}}` resolve in the public payload.

**Online Sales conversations:** `POST /api/webstore/conversations/<id>/reply/` takes `notify` (default true) to skip the customer email. `POST …/assign/` takes `{ "clear": true }` to unassign. Reopen and a customer reply both clear `archived_at`. Serializers include `staff_owner_name`. Seeded mailbox templates are body-only; `send_you_have_a_reply` wraps greeting and sign-off once.

**Listing photos:** `WebListingImage.s3_file` is the full JPEG (max 2048px edge, any aspect). Named crops are `WebListingImageVariant` slots: **main** 1600×1200 4:3, **grid** 800×600 4:3, **thumb** 400×400 1:1. Each variant crop is `{x,y,w,h,derived}`. Defaults letterbox the whole picture into the slot (`derived` true). A staff frame (`derived` false) fills that slot. Reframes of main re-derive grid/thumb only when `derived` is true. Public catalog / detail / hold `image.url` is the full file. `POST /api/webstore/listings/<id>/images/` accepts multipart `file` + optional `crops` JSON `{main?, grid?, thumb?}`. `PATCH …/images/<image_id>/` accepts `alt` and/or `crops`. `GET /api/webstore/images/<id>/` is full; `GET …/images/<id>/<slot>/` is main/grid/thumb (fallback thumb→main→full, grid→main→full). `…/display/` aliases main. Public list `image.url` is grid; detail `images[].url` is main and `urls` has all four; hold `listing_image.url` is thumb. `python manage.py backfill_listing_image_variants` (`--listing`, `--regenerate`, `--dry-run`).

**Photo originals and edits (2026-10-28):** each photo keeps `original` (the upload, upright, max 4096px) and `edits` `{rotate, crop (percent of the turned photo), brightness, contrast}`; the full JPEG and slots are built from the two (`listing_photos.apply_edits`), so the editor reopens a photo from its original. Upload with `edits` (crops then in percent of the edited photo); `PATCH …/images/<id>/` with `edits` (+ `crops`: all hand frames) rebuilds it; `GET …/listings/<id>/images/<image_id>/original/` is staff only. Staff image URLs carry `?v=<file id>` so an edit shows at once.

**Hold reverse:** `POST /api/webstore/reservations/<id>/undo-complete/` undoes a staff Complete misclick (no email, erase pickup trail). Register-linked completes are refused. Released holds still use `POST …/reopen/` with a required internal note.

---

## Settings Highlights

- **Database**: PostgreSQL (`local_shared` default)
- **Auth**: `AUTH_USER_MODEL = 'accounts.User'`
- **REST Framework**:
  - `DEFAULT_AUTHENTICATION_CLASSES`: `JWTAuthentication`
  - `DEFAULT_PERMISSION_CLASSES`: `IsAuthenticated`
  - `DEFAULT_PAGINATION_CLASS`: `PageNumberPagination`, `PAGE_SIZE = 50`
  - `DEFAULT_FILTER_BACKENDS`: `DjangoFilterBackend`, `SearchFilter`, `OrderingFilter`
- **SimpleJWT**:
  - `ACCESS_TOKEN_LIFETIME`: 30 minutes
  - `REFRESH_TOKEN_LIFETIME`: 7 days
  - `ROTATE_REFRESH_TOKENS`: True
  - `BLACKLIST_AFTER_ROTATION`: True
- **Timezone**: `America/Chicago`, `USE_TZ = True`
- **CORS**: `localhost:5173`, `CORS_ALLOW_CREDENTIALS = True`
- **Static**: WhiteNoise, optional S3 for media
- **Optional `DATABASES['production']`:** When **`PROD_DATABASE_NAME`** (and related **`PROD_DATABASE_*`**) are set in the environment, **`ecothrift/settings.py`** registers alias **`production`** (same search path as V3). Used by **inventory** management commands that accept **`--database default|production`** and **`--no-input`** (skips interactive production confirmation) — see **`apps/inventory/management/command_db.py`**, **`recompute_all_item_costs`**, **`backfill_phase*_*`**, **`populate_item_retail_value`**, **`classify_v2_*`**. Legacy **`psycopg`** (psycopg 3) reads for V1/V2 still use the **`default`** connection unless a command documents otherwise.
- **`Product` / `Item` ID generation:** **`Product.generate_product_number`** and **`Item.generate_sku`** accept optional **`using=`** so **`save(using='production')`** sequences against the target DB (avoids collisions when the default DB differs from the write alias).

### Metrics, scheduled jobs, and caching

#### Metrics glossary (authoritative paths)

| Metric / output | Source | Notes |
|-----------------|--------|--------|
| **Category need (1–99 per taxonomy row)** | `CategoryStats` populated by **`compute_daily_category_stats`** → SQL in **`apps/buying/services/category_stats_sql.py`**; panel rows via **`build_category_need_rows()`** in **`apps/buying/services/category_need.py`**. | **`need_score_1to99`** on `CategoryStats` is **Need v2** (2026-09-23, `need_from_cover`):
- **Supply:** shelf (`on_shelf`) + in the building (`intake` / `processing` items) + on order (lines on open POs ordered within `buying_pipeline_max_age_days` (120) with no item yet; PO line codes such as `TOYS` map through `CategoryMapping` majority, `category_code_to_taxonomy`).
- **Cover:** supply ÷ weekly sales.
- **Target:** `buying_target_cover_weeks`, where 0 (the default) means the store's own average cover, × the category goal (`buying_category_goals`: more ×1.5, less ×0.5, stop = Need 1).
- **Need:** 100 × (1 − cover / target / 2), clamped to 1–99, so 50 = on target. `PATCH /api/buying/category-need/goal/` (Admin) re-scores from the stored inputs and re-values live auctions.

Shelf/sold bar mix + **N-day** sold cohort for **want** counts; **recovery** / **avg sale–retail–cost** / **margin** use **all-time good-data** sold rows (**v2.17.0**: sale, retail, cost each **0.01–9999**). |
| **Auction `need_score` / auto `priority`** | **`apps/buying/services/valuation.py`** — **`_auction_need_from_mix()`** (weighted SUMPRODUCT of per-category **`need_score_1to99`**, clamped **1–99**). | Staff may set **`priority_override`** on **`Auction`**. |
| **`Item.cost`** | **`PurchaseOrder.est_shrink`** + listing **`Item.retail_value`** / PO retail totals — see **Item acquisition cost**; updates on PO save and on **Item** retail/PO FK change; **`recompute_all_item_costs`** for backfill only. | Not computed by daily buying batch. |
| **Profitability / fees / shipping** | **`valuation._fees_shipping_total_cost()`** + overrides on **`Auction`**; **`PricingRule`** sell-through where applicable. | |
| **Category distribution (auction)** | Manifest **`fast_cat_value`** counts or AI estimates — manifest upload, **`map_fast_cat_batch`**, delete manifest, sweep paths. | Feeds valuation mix. |
| **Shelf (“have”) / 90d sold (“want”)** | **`category_stats_sql`** aggregates from inventory + sold history (window from **`get_pricing_need_window_days()`**). | Drives need gap / bars. |
| **`ManifestRow.retail_value`** | **Per-unit MSRP** (canonical, **v2.17.1**). Set at ingest by **`apps/buying/services/normalize.py`** (API; prefers `unitRetail`, divides `extRetail / quantity` when only ext is present) and **`apps/buying/services/manifest_template.py`** **`standardize_row`** (CSV; divides `extended_retail / quantity` when only ext is mapped, warns on >2% disagreement). | **Extended retail** is **`SUM(Coalesce(quantity, 1) × retail_value)`** at query time — never stored. Computed by **`valuation._manifest_retail_sum`**, **`valuation.compute_and_save_manifest_distribution`** (per-bucket), **`api_views.annotate_auction_list_extras`** (`_manifest_retail_sum` annotation), and **`serializers.AuctionDetailSerializer.get_manifest_extended_retail_total`** (detail card). Audit with **`python manage.py diagnose_manifest_retail`**; backfill with **`python manage.py normalize_stored_manifest_retail --auction <id> --dry-run`**. |

#### Scheduled jobs (buying / inventory ops)

Heroku Scheduler (minimum) and local parity: **`.ai/extended/development.md`** — **Heroku Scheduler (buying)** table. Local batch: **`scripts/dev/daily_scheduled_tasks.bat`** runs the same commands in order; **`SKIP_BSTOCK=1`** runs only **`compute_daily_category_stats`**.

| Cadence | Command | What it refreshes |
|---------|---------|-------------------|
| **Daily** (~03:00 UTC on Heroku) | `python manage.py compute_daily_category_stats` | Upserts **`CategoryStats`** (incl. **`need_score_1to99`**); **`cache.delete('category_need_panel')`**; unless **`--skip-recompute-open`**, full **`recompute_auction_full`** for non-archived **open/closing** auctions with future **`end_time`**. |
| **Hourly** | `python manage.py scheduled_sweep` | Discovery (**`pipeline.run_discovery`**), optional AI estimate for swept IDs, **`recompute_active_auctions_lightweight`**. Last, and even when the search failed: the **daily buying round** (`services/daily_buying.py`, Dash #320): once a day from 6 AM Central the orders, preprocessing, manifests and lots, the other hours only the lots; `--skip-daily` leaves it out. |
| **Third step (local bat / optional Heroku)** | `python manage.py watch_auctions` | Watchlist poll — snapshots + lightweight valuation per **`WatchlistEntry`** intervals. Documented in **development.md** as not necessarily the same Heroku clock as the table’s two rows. |
| **On-demand only** | `python manage.py recompute_all_item_costs` | Backfill **`Item.cost`** after **`est_shrink`** / data fixes — **not** daily. |

#### Django DB cache — keys, TTL, invalidation

- **Backend:** Django **database** cache (`django_cache_table` in production; tests use LocMem). **No** signal-based invalidation for inventory/item list keys — entries expire by TTL. **Exception:** **`category_need_panel`** is also **deleted** when **`compute_daily_category_stats`** runs successfully (`apps/buying/management/commands/compute_daily_category_stats.py`).

| Key | TTL (s) | Set by | Invalidation |
|-----|---------|--------|--------------|
| **`category_need_panel`** | **600** | **`GET /api/buying/category-need/`** — `cache.get_or_set` in **`apps/buying/api_views.py`**. | **Explicit `cache.delete`** in **`compute_daily_category_stats`**; otherwise TTL expiry. |
| **`item_stats_global`** | **300** | **`GET /api/inventory/items/item_stats/`** — **`apps/inventory/views.py`**. | TTL-only. |
| **`item_list_total_count`** | **300** | Unfiltered **`GET /api/inventory/items/`** pagination **`count`** — **`ecothrift/pagination.py`** (`ItemListPagination`). | TTL-only. |

### AI defaults (inventory — Bill decision, Phase 2)

- **`POST …/suggest_item/`** and **`POST …/ai_cleanup_rows/`** use the model chosen for `SUGGEST_ITEM` / `INVENTORY_CLEANUP` in **Settings > AI** (was `AI_MODEL_FAST` in `.env`). Per-request - **not** stored in the Django DB cache keys table above.
- **`suggest_item`** includes the **canonical taxonomy_v1 category list** in the prompt; on an **invalid** category from the model, the server **retries once** with a stricter instruction; if still invalid, category falls back to **`Mixed lots & uncategorized`** (`apps/inventory/views.py`).

---

## App Models

### accounts

| Model | Key Fields |
|-------|------------|
| **User** | email (unique), first_name, last_name, phone, is_active, is_staff, **language** (`en`/`es`, default `en`), date_joined, updated_at; `role` property (first group), `roles` property (all groups as list) |
| **EmployeeProfile** | user (1:1), employee_number, department (FK hr.Department), position, employment_type (full_time, part_time, seasonal, **as_needed**), pay_rate, **on_payroll** (#121: off = family who are not paid; left out of the payroll sheet, the pay numbers and CSV, the Owner page labor cost and payroll deduction; the roster keeps their shifts with pay 0 and `on_payroll: false`; helper `apps/hr/services/payroll_people.py`), hire_date, termination_date, **termination_type** (choices: voluntary_resignation, job_abandonment, retirement, layoff, etc.), **termination_notes**, work_location (FK core.WorkLocation) |
| **ConsigneeProfile** | user (1:1), consignee_number, commission_rate, payout_method, status (active/paused/closed), join_date |
| ~~**CustomerProfile**~~ | **Deprecated (T62, 2026-10-20): nothing reads or writes it.** A customer is a non-staff `User` in the `Customer` group (the website login) plus its Thrift+ `Person` (`Person.user`). Email confirmed = `Person.email_verified_at`; notes = `Account.notes`; member number = the member code; since = `Account.created_at`. Rows were carried by `thriftplus.0026_carry_customer_profiles`; a later release drops the model and table. |

`GET`/`PATCH /api/auth/me/` — `PATCH` accepts `{ language: 'en' | 'es' }`.

### core

| Model | Key Fields |
|-------|------------|
| **WorkLocation** | name, address, phone, timezone (default America/Chicago), is_active |
| **AppSetting** | key, value (JSON), description, updated_by |
| **S3File** | key, filename, size, content_type, uploaded_by |
| **PrintServerRelease** | version, s3_file (FK S3File), release_notes, is_current |
| **EnhancementRequest** | Staff ask (`area` restoration/processing, `body`, `submitted_by`). Superuser triage: `status` (open/planned/done/declined), `priority`, `target_date`, `reviewed_by` / `reviewed_at`. Migration `0002_enhancement_request`. |
| **EnhancementRequestNote** | Flat comment on a request (`body`, `author`). Owner or superuser only. |
| **AppError** | Error alerts (`core.0012`): a server 500 (`source` server, from Django's `got_request_exception`) or a screen crash (`source` screen, from Dash's error screen). `message`, `detail` (traceback tail or stacks), `path`, `method`, `user`, `version`, `seen`. |
| **ApprovalRequest** | Superuser → Requests (`core.0008`): `kind`, `title`, `summary`, `params`, `preview` (counts, changes, sample), `status` (pending/approved/running/applied/failed/rejected/undone), decision, heartbeat, `progress` (done, total, cursor), `log`, `result`, `error`, undo. See **Approval requests** below. |

**Enhancement API:** `EnhancementRequestViewSet` at `/api/core/enhancement-requests/` (staff). Create/list for all staff. `PATCH` and `POST …/notes/` require the submitter or a superuser. `POST …/triage/` is superuser-only.

**Error alerts** (critic review 2026-10-21, point 8): `services/app_errors.py`. `GET /api/core/errors/[?limit=10]` (superuser) gives `open_count` (not yet seen), `last_24h`, `last_7d` and `latest` (newest first: source, message, path, user, version, created_at). `POST /api/core/errors/seen/` (superuser) marks all seen. `POST /api/core/errors/report/` (anyone, 30/hour) takes a screen crash. Recording never raises. The Owner page shows the count.

**Approval requests** (data_platform Phase 1; the owner's rule that production data work is approved in production):
- **Service:** `services/approval_requests.py` holds a `Kind` registry (preview, apply, undo) with `stage`, `approve`, `reject`, `run`, `resume`, `resume_stalled` and `undo`.
- **Apply:** runs in a daemon thread after commit, in chunks, through `Progress` (heartbeat, done/total, a resumable cursor, log). An apply must be idempotent. After 5 minutes with no heartbeat a run is stale, and listing the page restarts it.
- **Kinds** live in each app's `approval_kinds.py`, imported in `AppConfig.ready`. Inventory has `load_profile_proposals`, `apply_profile_proposals`, `seed_brand_aliases` and `merge_duplicates`. Supplies has `load_lists` (supply lists from a data file in `apps/supplies/data/`).
- **API:** `GET /api/core/requests/[?status=a,b]` and `POST …/{id}/approve|reject|undo|resume/` (superuser).
- **Command:** `stage_request <kind> --title --params JSON [--list]`, run in production (`heroku run`) so the preview uses production data.

### hr

| Model | Key Fields |
|-------|------------|
| **Department** | name, slug (unique, set on create only), icon (`cart\|box\|tool\|home\|tag\|truck\|none`), sort_order, location (FK core.WorkLocation), manager (FK User), is_active, **start_workspace** ("Starts in", #86: the front end's menu workspace id the department's people open on, blank = the house default; carries `db_default`; it reaches the menu as `employee.department_start_workspace` in the sign-in and `/api/auth/me/` payloads). Directory at `/admin/departments`. Writes: Manager+ description/location/manager/start_workspace; Superuser create/rename/deactivate/delete/reorder. |
| **TimeEntry** | employee (FK User), date, clock_in, clock_out, **shift** (`retail_open` / `retail_day` / `retail_close` / `retail_cs` under Retail, `processing` / `restoration` under Warehouse, `office` under Office; blank on manager payroll rows), break_minutes, **on_break**, **break_started_at**, total_hours, status (pending/approved/flagged), approved_by, **deleted_at**, **deleted_by** — default manager excludes soft-deleted. Serializer: `shift_label` (position) and `shift_department`. Roster `shift_label` is `Retail: Retail Open`. |
| **SickLeaveBalance**, **SickLeaveRequest** | Deprecated 2026-10-21: no sick leave at Eco-Thrift. No accrual, endpoints or screens; tables kept until a later release drops them. |
| **PayPeriodClose** | date_from (unique, a pay period's Monday), date_to, is_closed, closed_by/at, reopened_by/at. A closed period's entries can't be added, edited, approved or deleted (`TimeEntry.save` → `pay_periods.assert_open_for_entry`, 400 `PERIOD_CLOSED`) until the owner reopens it. |
| **TimeEntryChange** | entry (FK, kept with SET_NULL on purge), action (`added` / `edited` / `deleted` / `approved` / `request_applied` / `forgotten_fixed`), actor, at, before/after JSON, note. Every change after the punch (`services/time_changes.py`); read only in Django admin. |
| **TimeEntryModificationRequest** | time_entry (FK TimeEntry), employee (FK User), requested_clock_in/out, requested_break_minutes, reason, status (pending/approved/denied), reviewed_by, review_note, **deleted_at**, **deleted_by** |

**Pay (owner 2026-10-21, `services/pay_periods.py`):** overtime = hours past 40 in a Mon-Sun week, paid at **1.5x** (the profile's overtime allowance only sets when the red flag shows). `GET /api/hr/pay-periods/numbers/?date_from=` (superuser; `&download=csv` for a file): per person regular hours, overtime hours, rate, overtime rate, gross for the pay period holding that day, for QuickBooks Online (payroll is run there). Finished shifts only; open shifts are flagged. People off payroll (`EmployeeProfile.on_payroll`, #121) are left out. `POST /api/hr/pay-periods/close/` and `reopen/` `{date_from}` (superuser); a period with someone clocked in can't close. `my_pay` `total_pay` includes overtime at 1.5 and returns `overtime_hours`.

**Own time (owner 2026-10-21):** nobody changes their own time entries through the API (`time_changes.refuse_own`, 403): update, delete, approve, bulk approve/delete. Staff self-create is a punch now (supplied clock_in/clock_out/status/break are dropped); a typed `break_minutes` at clock-out only counts from a manager clocking out someone else. They ask with a time change request. The owner (superuser) may change their own. `GET …/time-entries/{id}/history/` (Manager+) lists the trail.

**HR API (MVP):** `TimeEntryViewSet` — clock in/out (self clock-in requires `shift`), `POST …/set_shift/` on an open punch, `start_break`/`end_break`, `weekly_status`, **`GET …/my_pay/`** (signed-in employee’s own biweekly periods: hours, shift count, `total_pay`; no `pay_rate`, no `?employee=`), `roster` (includes `shift` / `shift_label` with department prefix), `payroll`, `payroll_periods`, manager `bulk_delete` (soft); **`GET …/time-entries/` list** and **`summary`** default to the **current user** (managers may pass `?employee=`; detail/approve actions unchanged). **`GET …/roster/`** — shift rows with **`weekly_cumulative_hours`** = full-week partition sum (Mon–Sun per employee; same on every row in that week). **`GET …/payroll/`** — by-employee totals plus **`hours_this_week`** (completed shifts in current calendar week). **`TimeEntry.save`** sets **`date`** from **`clock_in`**; **`validate_shift_duration`** (max **16h** worked after breaks) on clock-out. `TimeEntryModificationRequestViewSet` — Super Admin `approve`, **`reject`**, `bulk_approve`, **`bulk_reject`**, `bulk_delete` (soft); an approved request is applied to its entry and recorded (`request_applied`). **`purge_soft_deleted_hr`** management command hard-deletes after 30 days.

| **ScheduledShift** | One person's shift on one day (owner 2026-10-21): employee, date, department, start_time, end_time, note, created_by. Retail is fixed; other departments flex (their times are the plan). Fixed departments: AppSetting `hr.fixed_schedule_departments` (slugs, default `["retail-operations"]`). |
| **CallIn** | A call-in or a no-call no-show: employee, shift_date, scheduled_shift (optional), shift_text (as it was), kind (`called_in` / `no_show`), called_at (now for a call-in, empty for a no-show), reason, recorded_by. Counted per person over 30 and 90 days. |

**Schedule API** (`schedule_views.py`, `services/schedule.py`; Manager+ unless noted): `GET /api/hr/schedule/week/?start=` (people, the week's shifts and call-ins, hours, call-in counts), `schedule/shifts/` (create, PATCH, DELETE), `POST schedule/copy-week/ {from, to}` and `schedule/fill-usual/ {start}` (from `ShiftAssignment`; neither touches a day a person already has), `POST schedule/clear-week/ {start}` (Dash Updates #74: removes the week's shifts; call-ins, requests and clock times stay; the page asks to type *clear*), `call-ins/` (list `?employee=&days=`, create, delete), and `GET schedule/my-week/` (any staff: their own shifts this week and next).


**Wi-Fi time clock pilot**: retired 2026-11-13 (Bill: it missed 64% of hours; phones drop off Wi-Fi when idle). Code, data and the why are in `.ai/reference/reports/2026-11-13-wifi-clock-pilot-retired.md` and the off-site archive it names. Nothing of it is left in the app.

### inventory

| Model | Key Fields |
|-------|------------|
| **Vendor** | name, code (unique), vendor_type (liquidation/retail/direct/other), is_active. Legacy duplicate **TGT** merged into **TRGET** (migration `0018_merge_tgt_into_trget`); **TGT** row kept with `is_active=False`. |
| **Category** | name, slug, parent (self-FK), spec_template (JSON) |
| **PurchaseOrder** | vendor, order_number, status (ordered→paid→shipped→delivered→processing→complete), ordered_date, paid/shipped/delivered dates, purchase/shipping/fees, **total_cost** (sum of components), **retail_value** (B-Stock listing total — do not overwrite with sum of line retails), **est_shrink** (new POs: **`get_default_po_est_shrink()`** from **`AppSetting`** `po_default_est_shrink`, else model default **0.15**), manifest (FK core.S3File), manifest_preview (JSON); raw CSV upload/replace from staff UI — **Order detail** → Raw Manifest (`POST /api/inventory/orders/{id}/upload-manifest/`) |
| **CSVTemplate** | vendor, name, header_signature, column_mappings (JSON), is_default |
| **ManifestRow** | purchase_order, row_number, quantity, description, title, brand, model, category, condition, **unit_retail**, proposed_price, final_price, pricing_stage, pricing_notes, batch_flag, identifiers / taxonomy / tracking (JSON), search_tags, specifications (JSON), matched_product, match_status, match_candidates (JSON), ai_match_decision, ai_reasoning, notes — **canonical listing fields** after preprocessing finalize (**no** separate **`ai_suggested_*`** columns) |
| **ProcessingRow** | **Queue bookmark / list projection** for Item Processor: **`purchase_order`**, **`row_number`**, optional **`manifest_row`** + **`matched_product`** (lazy detail + denorm); optional **`preprocessing_row`** FK (audit trail); mirrored listing + pricing columns; **`shelf_price`** — workspace **`price`** (**list_unit_price** rename migration **`0044`**); **`search_string`** (**v2.23.0**, migration **`0043`**) lowercased denormalized workspace search blob; **`queue_*`** aggregates for paginated **`processing-workspace`** — migrations **`0040`** / **`0041`** |
| **PreprocessingOrder** / **PreprocessingRow** | Staging before finalize: **`standard_*`**, **`ai_*`**, **`final_*`**, **`ai_title`** / **`final_title`**, **`ai_status`** (JSON — Grok validation/recovery metadata); CSV cleanup apply writes **`ai_*`** + **`ai_status`**; **`finalize-preprocessing`** coalesces then rebuilds **`ManifestRow`** |
| **Product** | product_number, title, brand, model, category, category_ref (FK Category), specifications (JSON), default_price, upc |
| **VendorProductRef** | vendor, product, vendor_item_number, vendor_description, last_unit_cost, times_seen, last_seen_date |
| **BatchGroup** | batch_number, product, purchase_order, manifest_row, total_qty, status, unit_price, **unit_cost** (legacy name — stores **manifest/vendor retail per unit**, not acquisition cost; rename to `unit_retail` planned), condition, location, processed_by/at |
| **Item** | sku (unique), product (FK), purchase_order (FK), manifest_row (FK), batch_group (FK), **check_in** (FK `ItemCheckIn`, SET_NULL), processing_tier, title, price, **retail_value** (vendor/manifest MSRP-style retail), **cost** (allocated from PO: `(item.retail / (PO.retail × (1 − PO.est_shrink))) × PO.total_cost` when PO has listing retail and total_cost; read-only on API), source, status, condition, location, listed_at, checked_in_at/by, sold_at |
| **ItemCheckIn** | Sole check-in event (renamed from `ProcessingCheckInBatch` in **`0063`**). Membership is **`Item.check_in`** only; `item_ids` JSON dropped in **`0064`**. Nullable `processing_row` / `manifest_row` (SET_NULL). Origin: `processing` \| `product_ad_hoc` \| `manual`. API: `item_check_in_id`, `?item_check_in=`, `…/item-check-ins/{id}/…`. Workspace: `itemCheckIns` with nested `items`. Raising quantity on update adds ``on_shelf`` units only (does not copy sold/lost/scrapped from the last sibling). |
| **RestorationJob** | One per ItemCheckIn (PROTECT). Stages `queued → sent → bench → pending → done` + `returned`. `scale` / `grade_values`, `intended_destination`, `timer_mode` (`look`/`work`), `look_seconds` / `work_seconds`, `starting_grade`, `value_added` (stamped at Done). See [`.ai/extended/restoration.md`](restoration.md). |
| **RestorationPart** | Job parts list: description, url, qty, unit_price, `category` (parts/supplies/ffe). |
| **RestorationPartsOrder** | Named order targeting a grade. Status draft → requested → approved → purchased → received (or denied/cancelled). `review_state` (`ok` / `needs_review` / `reviewed`), `review_note`. Receive sets `needs_review`; inspect (`POST …/inspect/`) sets `reviewed` and writes `parts.order_inspected`. |
| **RestorationPartsOrderLine** | Bought line: qty, unit_cost, `inspect_verdict` (`acceptable` / `issues` / blank), `inspect_note`. Migrations `0095` / `0096`. |
| **ProcessingBatch** | purchase_order, status, total_rows, processed_count, items_created |
| **ItemHistory** | item, event_type, old_value, new_value, note, created_by, created_at |
| **ItemNote** | Append-only item-scoped ledger (`note_trail`). `body`, `surface` (`check_in` / `handoff` / `queue` / `action` / `hold` / `send_back` / `reject` / `finish` / `output` / `processing_return` / `manual`), `source_key` (supersede chain), soft `restoration_job_id` (integer — split/combine delete jobs), `check_in` SET_NULL, author, `occurred_at`, status `active`/`revised`/`voided`, `supersedes` PROTECT. Service: `apps/inventory/services/item_notes.py`. **Append** writes a row; empty body is a no-op. **Revise** (manual, author's own) marks the old row `revised` and appends a successor. **Void** (manual, author's own) voids in place and keeps the body. System surfaces are written only by the form that owns them (`record_surface_note_for_job`). Scalar fields stay authoritative for the current value. `Item.notes` is the printed-tag note, not this ledger. |
| **ItemScanHistory** | item, scanned_at, ip_address, source (public_lookup/pos_terminal) |

### pos

| Model | Key Fields |
|-------|------------|
| **Register** | location (FK core.WorkLocation), name, code, starting_cash, starting_breakdown |
| **Drawer** | register, date, status (open/closed), current_cashier, opened_by, opening_count, closing_count, cash_sales_total, variance |
| **DrawerHandoff** | drawer, outgoing_cashier, incoming_cashier, counted_at, count, variance |
| **CashDrop** | drawer, amount, total, dropped_by |
| **SupplementalDrawer** | location (1:1 WorkLocation), current_balance, current_total |
| **SupplementalTransaction** | supplemental, transaction_type (draw/return/audit_adjustment), amount, related_drawer |
| **BankTransaction** | location, transaction_type (deposit/change_pickup), amount, status |
| **Cart** | drawer, cashier, customer, status (open/completed/voided), subtotal, tax_rate, tax_amount, total, payment_method |
| **CartLine** | cart, item (FK inventory.Item), description, quantity, unit_price, line_total |
| **Receipt** | cart (1:1), receipt_number, printed, emailed |
| **RevenueGoal** | location, date, goal_amount |

### consignment

| Model | Key Fields |
|-------|------------|
| **ConsignmentAgreement** | consignee (FK User), agreement_number, commission_rate, status (active/paused/closed), start_date, end_date |
| **ConsignmentItem** | agreement, item (1:1 FK inventory.Item), asking_price, listed_price, status (pending_intake→sold), received_at, listed_at, sold_at, store_commission, consignee_earnings |
| **ConsignmentPayout** | consignee, payout_number, period_start/end, items_sold, total_sales, total_commission, payout_amount, status (pending/paid), payment_method |

### projects (`/api/projects/`, #268, 2026-12-08)

Department projects for the Store tab cards. Departments are the four card keys (buying, processing, restoration, retail), not `hr.Department` (HR has no Buying). The owner (superuser) adds, edits and deletes directly; anyone else's add, edit or delete becomes a `ProjectRequest` the owner approves (it applies) or denies; anyone on the team ticks a task done (Bill: "staff tick tasks directly"). No time tracking. Waiting requests show on the owner's bell and Owner page "Needs you".

| Model | Key Fields |
|-------|------------|
| **Project** | name, description, department, person (FK User, optional), target_date, priority (high/normal/low, the owner sets it), done_at, created_by |
| **ProjectTask** | project, text, position, done_at, done_by |
| **ProjectRequest** | action (add/edit/delete), project (SET_NULL), department, title, proposed (JSON project + tasks), before (JSON, set on approve or for a delete), note, status (pending/approved/denied/withdrawn), requested_by, decided_by, decided_at, reply |

### Retail: Needs attention and AI choose (`/api/retail/`, 2026-12-24)

Rulebook P12. An item needs attention when its ThriftBucks are at 10% (`ItemReward` capped) on the Price it has now. Nothing is stored for it (`services/attention.py` `flagged()`), so a New Price, a sale or THE BINS takes it off at once. The list has one row per product and Price; the item card carries `attention` (days, ThriftBucks) or null.

| Model | Key Fields |
|-------|------------|
| **Pick** | product + price (unique), action (bins/price), new_price (also on a bins pick; null when no lower Price is possible), why, source (ai/rule), model, facts (JSON), picked_on |

- **The pick** (`services/choose.py`): the AI (purpose `RETAIL_CHOOSE`, tier fast) reads plain facts, 25 products a question. Its answer is held to `bounds` (half to 75% of the Price, house rounding) and to what THE BINS may take. No answer: the plain `rule`. Never in the facts: condition and cost. A pick lasts 45 days; one for THE BINS ends when fewer than 5 units are left.
- **When:** at the end of `recompute_rewards` (`nightly`: up to 4,000 rows or 10 minutes for the AI, the rule for the rest, so every row has one), or the moment an item with none is scanned (8 seconds, then the rule). By hand: `python manage.py retail_picks [--limit N] [--seconds N] [--rule-only] [--dry-run]`; `--dry-run` prints 40 and saves nothing.
- **Doing it** (`services/moves.py`): a New Price goes on every unit of the product on the shelf at that Price (identical units cannot be told apart), with a `price_change` line "Needs attention: New Price" or "AI choose: New Price" and `rewards.reset_many` (a few queries for any number of units). THE BINS only through `apps/pos/services/bins.py`, when all of them fit. At most 2,000 units a call. The product's row is locked first, so two people take turns. Undo and Switch put back only what still is as it was left. A New Price from here stands 30 days: until then an AI choose scan prints its label again.
- **Endpoints** (staff; the shapes and codes are `frontend/src/api/retail.api.ts`): `GET attention/`, `GET attention/count/` (kept 3 minutes), `POST attention/act/`, `POST attention/undo/`, `POST choose/`, `POST choose/switch/`.
- `POST /api/inventory/items/<id>/quick-reprice/` starts the ThriftBucks over at once for every discount type and answers `thriftbucks_before` and `thriftbucks`.

---

## App Relationships

```
User (accounts)
  ├── EmployeeProfile → hr.Department, core.WorkLocation
  ├── ConsigneeProfile
  └── (customer: thriftplus.Person.user, 1:1; CustomerProfile is retired)

core.WorkLocation
  ├── hr.Department
  ├── pos.Register
  ├── pos.SupplementalDrawer (1:1)
  └── pos.BankTransaction, pos.RevenueGoal

inventory.PurchaseOrder → inventory.Vendor, core.S3File
inventory.ManifestRow → inventory.PurchaseOrder
inventory.ProcessingRow → inventory.PurchaseOrder, optional FKs to **`ManifestRow`**, **`PreprocessingRow`** (audit), **`Product`** (`matched_product`), self (`collapse_master` P7; `split_parent` P9 sub rows — `Item.unit_count` carries units-per-tag)
inventory.Product → inventory.Category (optional)
inventory.VendorProductRef → inventory.Vendor, inventory.Product
inventory.BatchGroup → inventory.Product, inventory.PurchaseOrder, inventory.ManifestRow
inventory.Item → inventory.Product, inventory.PurchaseOrder, inventory.ManifestRow, inventory.BatchGroup
inventory.ProcessingBatch → inventory.PurchaseOrder
inventory.ItemHistory, inventory.ItemNote, inventory.ItemScanHistory → inventory.Item

pos.Drawer → pos.Register, User
pos.Cart → pos.Drawer, User, inventory.Item (via CartLine)
pos.Receipt → pos.Cart

consignment.ConsignmentAgreement → User (consignee)
consignment.ConsignmentItem → ConsignmentAgreement, inventory.Item (1:1)
consignment.ConsignmentPayout → User (consignee)
```

---

## Key Patterns

### ViewSets + DRF Routers

- Each app uses `DefaultRouter` and `router.register()` for CRUD endpoints.
- Example: `api/pos/drawers/`, `api/pos/drawers/<id>/`, etc.

### Custom Endpoints

- **`@action(detail=True, methods=['patch'])`** on ViewSets for sub-resource updates (e.g. `users/<id>/employee_profile/`).
- **Function-based views** for non-CRUD endpoints (e.g. `dashboard/metrics/`, `my/items/`, `my/payouts/`, `my/summary/`).

### Permission Classes

- Default: `IsAuthenticated`.
- Custom: `IsAdmin`, `IsManagerOrAdmin`, `IsEmployee`, `IsConsignee`, `IsStaff` (alias of `IsEmployee`), `IsCustomer`, `IsSuperAdmin`. Catalog: `apps/accounts/capabilities.py`.
- Applied per ViewSet or view via `permission_classes`.

### Timestamps

- All `created_at` / `updated_at` use `auto_now_add` / `auto_now`; stored in `America/Chicago` (USE_TZ=True).

---

## Item acquisition cost (inventory)

- **Formula (per line):** `Item.cost = (Item.retail_value / (PO.retail_value × (1 − PO.est_shrink))) × PO.total_cost`, where **`PO.retail_value`** is the **B-Stock listing** total.
- **Default `est_shrink` for new POs:** **`AppSetting`** key **`po_default_est_shrink`** (JSON number, typically **0.15**), seeded by **`setup_initial_data`**. Staff edit under **Admin → Assumptions** (`/admin/assumptions`). Changing this **does not** rewrite existing POs; **REST `POST /api/inventory/orders/`** uses **`get_default_po_est_shrink()`** in **`PurchaseOrderViewSet.perform_create`**. For **`PurchaseOrder.objects.create(...)`** in scripts/shell, pass **`est_shrink=`** explicitly or **`est_shrink=get_default_po_est_shrink()`** — the model field default alone stays **0.15** and does not read **`AppSetting`**.
- **Buying valuation (separate from PO shrink):** **`AppSetting`** **`pricing_shrinkage_factor`** — shrink on estimated auction revenue (**`get_global_shrinkage()`** in **`apps/buying/services/valuation.py`**); same typical default **0.15** as PO shrink but a different role. **`pricing_need_window_days`** — sold-items lookback for category need (**`buying_settings.get_pricing_need_window_days()`**). Both are editable on **Admin → Assumptions** and seeded by **`setup_initial_data`** / **`seed_pricing_rules`**.
- **When costs update (Django only — no Postgres triggers, no Heroku job):** Changing **`PurchaseOrder`** fields that affect **`total_cost`**, **`retail_value`**, or **`est_shrink`** runs **`recompute_item_costs()`** for that PO. Changing **`Item.retail_value`** or **`Item.purchase_order`** runs **`recompute_item_costs()`** for the affected PO(s). **`Item.cost`** is read-only on the item API.
- **Backfill command:** `python manage.py recompute_all_item_costs` (optional **`--database production`**) — **on-demand only** after bulk SQL, imports, or DB repair when rows may be stale. **Not** a scheduled task.
- **Data-quality check:** Some imports set **`PO.retail_value`** too low (e.g. cents treated as dollars) while **`notes`** embeds JSON with **`ext_retail`** at the true listing total. If **`total_cost / retail_value`** is implausibly high (near or above **1** for a truckload), compare to **`ext_retail`** (parse **`notes`** after the first `{`). Correct **`PurchaseOrder.retail_value`**, then **`recompute_all_item_costs`**; run **`compute_daily_category_stats`** so **`CategoryStats`** cost-based fields (**v2.17.0**) match. Raw SQL updates bypass **`PurchaseOrder.save()`** — **must** recompute item costs afterward.

---

## Inventory Backend Updates (Post-1.4.0 UX Pass)

- Added guarded order reset workflow on `PurchaseOrderViewSet`:
  - `GET /api/inventory/orders/:id/delete-preview/`
  - `POST /api/inventory/orders/:id/purge-delete/` (requires `confirm_order_number`)
- Purge flow deletes order-owned artifacts in reverse operational sequence:
  1) `ItemHistory`, 2) `ItemScanHistory`, 3) `Item`,
  4) `BatchGroup`, 5) `ProcessingBatch`, 6) `ManifestRow`,
  7) manifest `S3File` (only if not referenced by another order), 8) `PurchaseOrder`.
- Shared catalog entities are intentionally retained during purge:
  - `Product`
  - `VendorProductRef`
  - `CSVTemplate`
- Enhanced preprocessing preview endpoints for full-dataset search + capped preview result windows:
  - `GET /api/inventory/orders/:id/manifest-rows/?search=...&limit=100`
    - searches full raw manifest rows server-side,
    - returns top N rows and `row_count_filtered`.
  - `POST /api/inventory/orders/:id/preview-standardize/` with `search_term`
    - filters full normalized row set server-side,
    - returns top preview rows with filtered count metadata.

---

## AI App (`apps/ai/`) — Added v1.6.0

- **`GET /api/ai/models/`** — Returns curated list of available Claude models (`claude-sonnet-4-6`, `claude-haiku-4-5`)
- **`POST /api/ai/chat/`** — Proxies to Anthropic Claude API. Accepts `model`, `system`, `messages`, `max_tokens`.
- `anthropic` library is lazy-imported to prevent startup crash if not installed.
- `ANTHROPIC_API_KEY` loaded from Django settings / `.env`.

## AI settings (Settings > AI) and floorplan AI

- **Tables (Dash #195, 2026-11-20):** `core.AiModel` (catalog: slug, label, provider anthropic/openai/xai/google/meta, modality text/image, status, source; prices per 1M (text) or `image_price` per picture (image) with `price_source` aa/triage/typed/list and a `price_flag` + `flag_input`/`flag_output` when a Refresh found other prices; Artificial Analysis `aa_slug`, `aa_intelligence` (text: Intelligence Index; image: AA text-to-image arena ELO; the page calls both Perf), `aa_task_cost` (AA's cost per task of its Intelligence Index: USD for one test question, thinking included; AA's spend, not ours), `aa_speed`). `core.AiTier` (Fast, Standard, Best, Image: one model and one effort each; no model = `AI_MODEL`). `core.AiAction` (one row per AI job: `workspace`, `page`, `label` = the function, `description`, `tier`, optional own `model` and `effort` ('' = the tier's), the review's `suggested_tier` / `suggested_reason`). Migration `core/0018_ai_tiers` kept every action on the model and effort it ran on; new rows `PRODUCT_STANDARDIZE` (intake standardize), `HIRING_REPLY`, `AI_TIER_REVIEW`. **A new AI job adds its AiAction row with workspace, page, label, description and tier**, and logs `log_purpose`.
- **Resolution** (`apps/core/ai_config.py`): `ai_model(purpose, override)` = override, then the action's own active model, then its tier's active model, then the fallback (`LABEL_IMAGE`: `grok-imagine-image-quality`; everything else: `AI_MODEL`). `ai_effort(purpose)` = the action's own effort, else the tier's. `resolve(purpose)` says which (`model_from` action/tier/env). Archiving a model clears the tiers and actions on it (the page asks for a new tier pick). `best_text_models()` = the best active text model per provider (the Best tier's model for its provider, else the highest AA index, else the priciest): the AI panel (#196) takes its models from it. Every DB read falls back to env on any exception (SimpleTestCase, migrate, import time).
- **Router** (`apps/core/services/llm_router.py`): providers anthropic, openai (since #195: `gpt-*`, `o<digit>*`, `chatgpt-*`; since #325 the Responses API, `/v1/responses`, for every call: on chat completions the gpt-6 models refuse tools, because they always think), xai, google, meta. `resolve_provider` prefers the catalog provider over the id prefix (forced `AI_PROVIDER` still wins). `effort_payload` maps effort: anthropic `output_config.effort` (low/medium/high/max), xai `reasoning_effort` and openai `reasoning.effort` (max -> xhigh), gemini-3* `thinkingConfig.thinkingLevel` (max -> high). "Off" sends nothing, except to models that cannot stop thinking (`ALWAYS_THINKS_PREFIXES`: gpt-6, muse-ember), which get low: left at their own default they use up the answer limit. Gemini tools go as `parametersJsonSchema` (plain JSON Schema), not `parameters`. Thinking tokens count as output in the usage log (xAI reasoning tokens and Gemini `thoughtsTokenCount` are added; OpenAI and Anthropic already include them). A call with no `log_purpose` is logged under its source's purpose (`ai_actions.SOURCE_PURPOSE`). `model_quirks` is applied before every call: models that reject sampling params (Opus 4.7+, Opus 5.x, Sonnet 5, Haiku 5, Fable, Mythos, OpenAI gpt-5 and later) never get `temperature`; models that reject forced tool choice (Opus 5.5, Sonnet 5.5, Fable and Mythos 5.1 and 5.2) get `tool_choice: auto` plus a system line asking for the tool. Backstop: on a 400/422 naming tool_choice, temperature, or effort, retry without that one param (max 3 retries). **Failures (#325):** the router logs every failed call in `AIUsage` itself (a caller logging the same exception adds no second row); `services/ai_health.py` `failing_jobs()` lists each job whose last 3 or more calls on its current model all failed, for the Owner page's Needs you ("AI jobs failing"); `plain_failure(exc)` says in staff words whether trying again can help. Code that names the cheap model itself uses `ai_config.VOLUME_MODEL` (Muse Ember 1.1), never a literal id.
- **Refresh** (`services/ai_refresh.py`, `POST ai/models/refresh/`, seconds): in parallel, each provider's list-models API (new slugs added active; dated snapshots of a listed alias and non-chat OpenAI models left out; active models a provider no longer lists reported as gone), Artificial Analysis (`ARTIFICIAL_ANALYSIS_API_KEY`, free key; `GET https://artificialanalysis.ai/api/v2/language/models/free`, header `x-api-key`, 4 pages = 4 of the 100 free requests a day per Refresh; without the key the page says "no AA data"), and a triage of three cheap models (one per provider) asked for prices, waited for (up to 8 s) only when AA leaves a model with no price or differs from a saved one; else a Refresh takes about 3 s. Merge: AA price, else a price two of three triage models agree on (within 2%). A blank price is filled; a matching one confirmed; a different one is never overwritten: it waits as a flag (`accept-price` / `dismiss-price`). AA and the triage disagreeing is flagged too. Saves are logged in `AppSettingHistory` `ai_model_prices`. Last summary: AppSetting `ai_refresh`. (The old Opus web price check, `check_ai_prices`, is gone.)
- **Images** (`services/image_router.py`, Dash #195): `generate_image(model_id, prompt, aspect=...)` calls xAI (`/images/generations`, `aspect_ratio`), OpenAI (gpt-image / dall-e-3, `/images/generations`, `size` from the aspect) or Google (Nano Banana via `generateContent` asking for an IMAGE answer; Imagen via `predict`) and logs the call at the model's `image_price` ($0.07 while blank). Label Studio's background image uses it. Refresh lists image models from all three (Google: `-image`, `nano-banana`, `imagen`; OpenAI: `gpt-image*`, `chatgpt-image*`, `dall-e-3`), corrects a model the provider says is the other type (and takes it off tiers and actions of the wrong type), takes xAI's own per-image price (`image_price` / 1e10 USD), and AA's text-to-image ELO (`/api/v2/media/text-to-image/models/free`). OpenAI and Google publish no per-image price in their APIs: `ai_refresh.IMAGE_PAGE_PRICES` holds the prices read from their pricing pages on 2026-11-20 (OpenAI at medium quality 1024x1024, which `generate_image` requests; Google at 1K) and fills only a blank price; a typed price wins. A blank name is filled from AA's name. `release_date`: AA's release date, else the provider list's own date (OpenAI and xAI `created`, Anthropic `created_at`; Google lists none). A Contributor-plan model (`muse-spark-*-contributor`) gets AA's Perf, keeps its own price, and its AA cost per task is scaled to that price.
- **Try** (`POST ai/models/<id>/test/` text, 25 s; `POST ai/models/<id>/test-image/` image, 27 s): the page sends one request per picked model side by side, each inside Heroku's 30 s, and shows every answer or picture with time and cost.
- **Actions list** (`services/ai_actions.py`, `GET ai/actions/`): sidebar workspace order (`WORKSPACE_ORDER`), then page, then function; per action what it runs on, runs in the last 30 days, cost per run (average tokens per run from `AIUsage`, thinking included, at today's price of the model it runs on now), per-tier cost per run, 30-day spend. **AI tier review** (`POST ai/actions/review/`, a thread, state in AppSetting `ai_tier_review`): the `AI_TIER_REVIEW` model gets every text action (what it does, runs, tokens, cost per run on each tier) and the tier map (prices, AA scores) and proposes Fast/Standard/Best; proposals that differ wait on the action; a new tier or `dismiss-suggestion` clears them.
- **Settings API** (`/api/core/`, Super Admin): `ai/models/` GET/POST/PATCH, `ai/models/<id>/archive|unarchive|accept-price|dismiss-price|test|test-image/`, `ai/models/refresh/` GET/POST; `ai/tiers/` GET, `ai/tiers/<key>/` PATCH; `ai/actions/` GET, `ai/actions/<PURPOSE>/` PATCH (tier, model, effort), `ai/actions/<PURPOSE>/dismiss-suggestion/`, `ai/actions/review/` GET/POST; `ai/actions/<PURPOSE>/choices/` GET (Manager+, used by the floorplan dialogs).
- **Floorplan AI** (`apps/floorplan/ai.py`): `POST /api/floorplan/element-kinds/generate-svg/` (Super Admin) returns a sanitized SVG data URI; `POST /api/floorplan/plans/<id>/ai-adjust/` (Manager+) returns proposed active layers + a diff summary from JSON ops, validated against active kinds and assets. Both save nothing, use `llm_complete` directly with `temperature=None`, one attempt, 25 s timeout (Heroku 30 s router).

## Inventory AI Endpoints — Added v1.6.0

### Legacy in-app cleanup — `ai-cleanup-rows` (API only; Step 2 UI removed)

- **`POST /api/inventory/orders/:id/ai-cleanup-rows/`** — Anthropic batches over **`ManifestRow`** (not **`PreprocessingRow.ai_*`**). Accepts `model`, `batch_size`, `offset`, `mode`. Returns `{ rows_processed, rows_saved, total_rows, offset, has_more, timing, … }`. **Hot-path cost:** **`ensure_manifest_products_and_items(order)`** runs before each batch (full PO scan). Anthropic **`timeout=90`**; Heroku router ~**30s**. **`ai_cleanup_generation`** guard discards stale saves after undo/cancel.
- **`GET /api/inventory/orders/:id/ai-cleanup-status/`** — `{ total_rows, cleaned_rows, remaining_rows }` (non-empty **`ai_reasoning`**).
- **`POST /api/inventory/orders/:id/cancel-ai-cleanup/`** — Clears AI fields on staging or manifest rows; increments **`ai_cleanup_generation`**.

**Benchmark (dev, PO 323, Haiku, API-only via `test_ai_cleanup`):** batch 5 ~7s, batch 10 ~13.5s, batch 25 ~20s avg API per batch. Initiative: [`preprocessing_ai_cleanup_review.md`](../initiatives/_archived/preprocessing_ai_cleanup_review.md).

### Other inventory AI (unchanged)

- **`POST /api/inventory/orders/:id/suggest-formulas/`** — AI suggests expression formulas for standard fields given manifest headers and sample data; implemented via **`apps.core.services.llm_chat.llm_chat_completion_text`** (Anthropic Claude or xAI Grok per **`AI_PROVIDER`** / model id — same env keys as Django **`ecothrift/settings.py`**).
- **`POST /api/inventory/orders/:id/match-products/`** — **410 Gone** (P6); use Final Decisions / assign shared product instead.
- **`POST /api/inventory/orders/:id/review-matches/`** — Legacy match review (if still wired).
- **`GET /api/inventory/orders/:id/match-results/`** — Legacy match results.

### Preprocessing offline cleanup CSV — shipped Step 2 UI

Contract detail: [`.ai/extended/inventory-pipeline.md`](inventory-pipeline.md) § AI Row Cleanup. Initiative review: [`preprocessing_ai_cleanup_review.md`](../initiatives/_archived/preprocessing_ai_cleanup_review.md).

- **`GET /api/inventory/orders/:id/download-cleanup-csv/`** — Pre-AI export: **`row_id`**, **`row_number`**, **`quantity`**, **`unit_retail`**, **`base_cost`**, **`ideal_price`**, then **`description`**, **`brand`**, **`model`**, **`condition`**, **`notes`**, **`identifiers_json`**, **`taxonomy_json`**, **`specifications_json`**, **`tracking_json`**, **`search_tags_json`**; **`base_cost`** / **`ideal_price`** per unit as in preprocessing-status totals.
- **`POST /api/inventory/orders/:id/upload-cleanup-csv/`** — Multipart **`file`**: **wide** staging CSV (Grok/Excel columns per **`cleanup_csv_contract.md`**, including optional **`ai_status`**) or **narrow** header **`row_id`, `ai_title`, `ai_brand`, `ai_model`, `category`, `condition`, `proposed_price`** only; validates and updates staging **`PreprocessingRow`** or legacy **`ManifestRow`** by **`row_id`** (exact row coverage required).
- **`POST /api/inventory/orders/:id/apply-cleanup-csv/`** — Same merge semantics as upload; JSON **`{ "rows": [ ... ] }`** with wide or narrow keys per row (SPA **`apply-cleanup-csv`** path).

## Expression Formula Engine (`apps/inventory/formula_engine.py`) — Added v1.6.0

- Tokenizer + recursive descent parser + AST evaluator
- Column refs: `[COLUMN_NAME]`, Functions: `UPPER()`, `LOWER()`, `TITLE()`, `TRIM()`, `REPLACE()`, `CONCAT()`, `LEFT()`, `RIGHT()`
- String concatenation with `+`, quoted string literals
- `evaluate_formula(formula_str, row_dict) -> str` public entry point
- `normalize_row()` in views.py checks for `formula` key (new path) vs `source` + `transforms` (legacy path)

## Buying / B-Stock (`apps/buying/`) — Added v2.3.0

- **Auctions page and daily round (Dash #320, 2026-12-25):** models **`LotReview`** (one per lot: the priced lines, totals, sells-for, the similar closed lots) and **`BuyingRun`** (one per round: trigger, steps, heartbeat); `Auction.next_bid`. Services `lot_review`, `likely_close`, `live_lots`, `price_now`, `manifest_drop`, `daily_buying`. API: `GET live-lots/`, `GET`/`POST live-lots/<id>/`, `POST manifest-drop/`, `GET`/`POST daily/` (POST = superuser). Command `daily_buying [--due]`. Rules, numbers and limits: [`bstock.md`](bstock.md) § The Auctions page and the daily buying round.
- **Models:** `Marketplace`, `Auction`, **`AuctionThumbsVote`** (staff **one row per user per auction**), `AuctionSnapshot`, `ManifestRow`, `WatchlistEntry`, `Bid`, `Outcome`, **`CategoryMapping`** (global `source_key` → taxonomy_v1 canonical name; origins `seeded` / `ai` / `manual`). **`ManifestTemplate`** (per marketplace **header signature** + **`column_map`** / **`category_fields`**, **`is_reviewed`**). **`ManifestRow`** adds **`canonical_category`**, **`category_confidence`** (`direct` / `ai_mapped` / **`fast_cat`** / `fallback`), **`manifest_template`** FK, **`fast_cat_key`** / **`fast_cat_value`**. **`fast_cat`** is set when **`fast_cat_value`** is resolved from **`CategoryMapping`** on CSV upload (**Phase 4.1A**); tier-1/3 canonical categorization is separate (**`categorize_manifest_rows`** after CSV ingest, or **`categorize_manifests`** command). **`PricingRule`**: one row per taxonomy_v1 category, **`sell_through_rate`** (legacy CSV seed; **not** used by live valuation). **`CategoryStats`**: **`recovery_rate`** (0–1, `SUM(sold_for)/SUM(retail_value)` per bucket; **v2.17.0** qualifying rows require **`sold_for`**, **`retail_value`**, **`cost`** each **0.01–9999**), **`recovery_sold_amount`** / **`recovery_retail_amount`** / **`recovery_cost_amount`**, **`good_data_sample_size`**, **`avg_sold_price`** / **`avg_retail`** / **`avg_cost`** (means on that cohort) — **live valuation** reads **`CategoryStats`** only. Staff category want-vote (**`CategoryWantVote`**) removed **2026-04**. **`Auction` (Phase 5):** **`ai_category_estimates`**, **`manifest_category_distribution`**, **`estimated_revenue`**, **`revenue_override`**, **`fees_override`**, **`shipping_override`** (nullable USD overrides; else estimated from marketplace rates × **`current_price`**), **`estimated_fees`**, **`estimated_shipping`**, **`estimated_total_cost`**, **`profitability_ratio`**, **`need_score`**, **`shrinkage_override`**, **`profit_target_override`**, **`priority`**, **`priority_override`** (**v2.19.0** — legacy boolean **`thumbs_up`** column removed; migration **`0020_remove_auction_thumbs_up`**). **`Marketplace`:** **`default_fee_rate`**, **`default_shipping_rate`** (fractions of purchase price).
- **Phase 5 (v2.8.0) — valuation design:** **`estimated_revenue`** = category mix × retail base × **`CategoryStats.recovery_rate`** per category (**no** vendor × category matrix). **`estimated_revenue`** is **pre-shrinkage**; **`revenue_override`** (USD) replaces that dollar amount for effective margin math when set (**`coalesce`**); **`profitability_ratio`** uses **effective revenue after shrinkage**. **`fees_override`** / **`shipping_override`** are **USD** only when set (no percentage mode on overrides). **Mix:** **`manifest_category_distribution`** (retail share per **`fast_cat_value`**, with row-count fallback if retail is all null/zero) takes precedence over **`ai_category_estimates`**; while mapping is partial, the **Mixed lots & uncategorized** slice is **blended** with AI title estimates. **`run_ai_estimate_for_swept_auctions`** is uncapped and skips auctions that already have AI estimates.
- **Taxonomy:** `apps/buying/taxonomy_v1.py` — `TAXONOMY_V1_CATEGORY_NAMES` (19 names; sync with `workspace/notebooks/category-research/taxonomy_v1.example.json`).
- **Commands:** `python manage.py sweep_auctions` (POST `search.bstock.com/v1/all-listings/listings` — same API as GET; max **`limit` 200**), `python manage.py renormalize_manifest_rows` (re-apply `normalize_manifest_row` to stored `ManifestRow.raw_data` — no live B-Stock; optional `--auction-id`, `--marketplace`, `--limit`, `--dry-run`), **`python manage.py seed_category_mappings`** (loads rules from `workspace/notebooks/category-research/cr/taxonomy_estimate.py`; refuses when `DEBUG` is False unless `--force`), **`python manage.py seed_manifest_templates`** (four Phase 4.1A reviewed templates: Target 17-col, Walmart 13-col, Amazon 16-col, Amazon 17-col; refuses when `DEBUG` is False unless `--force`), **`python manage.py seed_fast_cat_mappings`** (343 consultant-reviewed **`fast_cat_key`** → **`canonical_category`** rows inlined in the command — **Target beauty-heavy**, **Walmart** general merch, **Amazon** mixed; not exhaustive for every vendor category path), **`python manage.py categorize_manifests`** (tier 1 + tier 3; **`--ai`** for Claude tier 2 with **`--ai-limit`** default 10), `python manage.py watch_auctions` (anonymous by default: batch `GET auction.bstock.com/v1/auctions` with comma-separated `listingId`; writes `AuctionSnapshot`, updates `Auction`, sets `WatchlistEntry.last_polled_at`; flags `--dry-run`, `--auction-id`, `--force`). **`python manage.py seed_pricing_rules`** — loads **`PricingRule`** from `workspace/data/sell_through_by_category.csv` and ensures **`AppSetting`** keys: **`pricing_shrinkage_factor`**, **`pricing_profit_factor`**, **`pricing_need_window_days`**. **`python manage.py seed_marketplace_pricing_defaults`** — sets **`Marketplace.default_fee_rate`** / **`default_shipping_rate`** from optional CSV `workspace/data/marketplace_pricing_defaults.csv` (`slug`, `default_fee_rate`, `default_shipping_rate`) or built-in placeholders for known slugs. **`python manage.py estimate_auction_categories`** — runs **`estimate_batch`** for given auction PKs (Claude fast); **`--missing-both`** selects open/closing auctions with neither **`ai_category_estimates`** nor **`manifest_category_distribution`** (default cap **500** unless **`--limit`**). **`python manage.py recompute_buying_valuations`** — recomputes all open/closing auctions (run after **`seed_pricing_rules`** or data changes; seed command does not auto-recompute). **Heroku Scheduler:** run `watch_auctions` on a cadence **longer** than worst-case runtime (e.g. every 10+ minutes); it needs no JWT. **`pull_shortlist_manifests`** (every 10 minutes) resumes manifest pull jobs whose runner died and prunes old auto-pulled rows; it never starts a pull (see [`bstock.md`](bstock.md) → Manifests).
- **Services:** `apps.buying.services.scraper`, `normalize` (maps nested B-Stock `attributes`, `attributes.ids`, `uniqueIds`, `categories`, `itemCondition`, etc. to `ManifestRow` columns), `pipeline`, **`categorize_manifest`** (tier 1 + 3), **`category_ai`** (optional Claude tier 2; `ANTHROPIC_API_KEY`, `BUYING_CATEGORY_AI_MODEL` → `AI_MODEL`), **`ai_manifest_template`** (Claude template proposal), **`ai_key_mapping`** (Claude batch `fast_cat_key` → taxonomy_v1), **`manifest_upload`**, **`buying_settings`** (read **`pricing_need_window_days`**), **`category_need`** (`taxonomy_bucket_for_item`, **`build_category_need_rows`** for inventory aggregates), **`valuation`** (**`recompute_auction_valuation`** refreshes manifest mix when **`has_manifest`**, **`recompute_all_open_auctions`**, **`compute_and_save_manifest_distribution`** retail-weighted, **`get_valuation_source`**, **`run_ai_estimate_for_swept_auctions`** uncapped / skip existing AI), **`ai_title_category_estimate`** (**`estimate_batch`**, `AI_MODEL_FAST` few-shot; cached system block with taxonomy + rules + JSON schema sized above Haiku **2048**-token cache minimum; per-vendor few-shot drops rows where **`Mixed lots & uncategorized` ≥ 80%** and skips entirely when vendor has no clean examples; output rows keyed by **`auction_id`** only — **`title_echo`** removed)
- **Core AI logging (T37, 2026-10-21):** `apps/core/services/ai_usage_log.py` writes one `AIUsage` row per AI call (source, purpose, model, tokens, cost, user, ms, context). The router logs every successful call itself (no `log_source` needed); failures are logged by the callers that catch them. Who: the JWT login of the request (`set_request_user` in `IdleStampJWTAuthentication`, cleared by `AIUsageActorMiddleware`), else `context['job']` (the `manage.py` command, or `background` for a thread). Prices: Settings > AI, then `AI_PRICING`; an image passes `cost_usd`. The old `workspace/logs/ai_usage.jsonl` is gone.
- **Owner page** (`/owner`, superuser, 2026-10-21): `apps/core/services/owner_page.py` behind `GET /api/core/owner/scorecard/`, `needs-you/`, `ai-spend/?range=today|week|month`. Needs you counts Requests, time changes, people over their hours, late and waiting returns, offers, check-ins due, worse data checks, unseen site errors (`app_errors`, with the latest listed on the page), and the Thrift+ watchdogs (`thriftplus/services/watchdog.py`: the nightly ThriftBucks run not finished in 26 hours, member sales with no ThriftBucks record; TP-05, TP-06). Scorecard targets: AppSetting `owner.scorecard_targets` (default buying 40-50% of processed, processed 120% of sales). It replaced the morning brief (`ContextSnapshot`, `DailyBrief`, `build_daily_brief`, removed in `core.0013`).
- **Manifest pull (bstock_daily_buying, 2026-09-22):** **`BStockToken`** (the owner's handed-over B-Stock JWT, newest row only, never serialized), **`ManifestPullJob`** (status queued / running / done / failed / stopped, **`runner`** ownership token, **`heartbeat_at`**, **`auction_ids`** fixed at first run, **`results`**), **`ManifestPullLog`** (one row per attempt). **`Auction.manifest_source`** (`auto` / `manual` / `''`), **`manifest_pull_attempted_at`**, **`manifest_pull_error`**, **`manifest_pull_blocked`** (never retried); the new non-null columns carry **`db_default`** because **`sweep_upsert`** inserts with raw SQL. Services **`bstock_token_store`** (validate, locked swap, usable-time status), **`manifest_pull`** (shortlist, per-auction row-locked claim, save, mapping + valuation, jobs, stop, prune). Command **`pull_shortlist_manifests`** (Scheduler every 10 min: resume dead jobs, prune; never starts a pull). API (superuser): **`/api/buying/bstock-login/`** GET status, POST `{token}`, DELETE disconnect; **`/api/buying/manifest-pulls/`** GET `?job=`, POST start/resume, DELETE stop. Detail serializer adds **`manifest_pull_eligible`**. Full flow: [`bstock.md`](bstock.md) → Manifests.
- **Settings:** token order for authenticated calls is the **`BStockToken`** row, then `workspace/.bstock_token` (from `python manage.py bstock_token`), then `BSTOCK_AUTH_TOKEN`; AppSettings **`buying_manifest_pull_window_hours`** / **`_max_per_run`** / **`_retry_hours`** / **`_page_delay_ms`** (Admin → Assumptions); `BUYING_REQUEST_DELAY_SECONDS`, `BSTOCK_MAX_RETRIES`, `BSTOCK_SEARCH_MAX_PAGES`; **`AI_MODEL`** (fallback only; per-feature models in Settings > AI), **`AI_PRICING`** (see `ecothrift/settings.py` and the **Environment Variables** table in [`development.md`](development.md)). Bookmarklet: `apps/buying/bookmarklet/bstock_elt_bookmarklet.md`
- **Sweep / search debug (no Django):** `python workspace/test_bstock_api.py` — POST `search.bstock.com/v1/all-listings/listings` with the same JSON body and browser-like headers as `apps.buying.services.scraper.discover_auctions` (default Target `storeFrontId`). Use to see HTTP status, extracted listing count, and sample titles without app code or JWT.
- **Dev:** `POST /api/buying/token/` saves JWT to `workspace/.bstock_token` (DEBUG or localhost only)
- **API (staff):** `GET/POST` sweep (after discovery: optional AI title estimates for swept auctions without a manifest mix or existing AI estimates + **`recompute_all_open_auctions`** summary fields); `GET` auctions (list; ordering includes **`priority`**, **`estimated_revenue`**, **`profitability_ratio`**, **`need_score`**, **`thumbs_up_count`** (distinct voter count — **v2.19.0**); filters **`thumbs_up`** (query: current user has a vote), **`profitable`** (boolean → **`profitability_ratio` ≥ 1.5**), **`needed`** (boolean → **`need_score` > 0), **`has_manifest`**, marketplace/status); list/detail JSON **`my_thumbs_up`**, **`thumbs_up_count`**; `GET` auctions/summary/, marketplaces/; `GET` auctions/{id}/ (`category_distribution`, optional `manifest_template_name`; valuation fields incl. **`valuation_source`**, **`has_revenue_override`**, **`effective_revenue_after_shrink`**); **`POST`/`DELETE` auctions/{id}/thumbs-up/** (Admin; response **`my_thumbs_up`**, **`thumbs_up_count`**); **`PATCH` auctions/{id}/valuation-inputs/** (Admin: fee/shipping/revenue/shrinkage/profit/priority overrides; recomputes — **v2.19.1** string decimals normalized **`$`**, **`,`**; **400** if parse fails) — **`AuctionDetailViewSet.valuation_inputs`**, **`recompute_auction_valuation`**. `GET` manifest_rows/ (query: `search`, `category`; fields include `canonical_category`, `category_confidence`, `fast_cat_key`, `fast_cat_value`); `GET` auctions/{id}/snapshots/ (200/page); **`POST` auctions/{id}/upload_manifest/** (multipart **`file`**, **v2.7.0+**): Stage **1** — rows + template; response includes **`unmapped_key_count`**, **`total_batches`** when applicable; may run **Claude** template proposal for unknown headers; sets **`fast_cat_key`** / **`fast_cat_value`** from **`CategoryMapping`** where keys exist (**does not** invoke **`categorize_manifest_rows`**). **`POST` auctions/{id}/map_fast_cat_batch/** (body `{}` — **v2.7.0+**): one batch of up to **10** unmapped keys; **`CategoryMapping`** **`rule_origin='ai'`**. **`DELETE` auctions/{id}/manifest/** (**v2.7.0+**): deletes **`ManifestRow`** only; templates + **`CategoryMapping`** retained. **HTTP 400** if headers unknown (**`code=unknown_template`**, stub template created for admin) or template exists but **`is_reviewed=False`** (**`template_not_reviewed`**). `POST` poll/; `POST`/`DELETE` auctions/{id}/watchlist/; `GET` watchlist/ (collection; filters **`marketplace`**, **`status`**, **`has_manifest`**, watchlist **`priority`** / **`watchlist_status`**). **`GET` /api/buying/category-need/** — **`need_window_days`**, **`categories`** (19 rows: shelf/sold counts and %, **`avg_profit`** / **`profit_margin`** / **`good_data_sample_size`**, need gap, **`recovery_rate`** / **`recovery_pct`**, **`bar_scale_max`**; sorted by need gap).
- **Verification (Phase 5):** After migrate + optional **`seed_pricing_rules`** / **`seed_marketplace_pricing_defaults`**, **`GET /api/buying/category-need/`** should return **`need_window_days`** and **19** **`categories`**. Spot-check shelf/sold counts vs `inventory_item` for one taxonomy name. Upload a manifest or run **`estimate_auction_categories`** then **`GET /api/buying/auctions/{id}/`** — expect **`valuation_source`**, **`estimated_revenue`**, **`priority`**, etc.
- **UI:** Django admin at `/db-admin/`; staff React under `/buying/*` (see `frontend.md`)
