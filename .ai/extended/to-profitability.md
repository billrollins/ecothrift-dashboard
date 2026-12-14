<!-- Last updated: 2026-12-14 (first draft by the #280 sub; Mainline ships it) -->
# To Profitability

The canon for Dash Updates row #280, a long-running sub Bill ordered on 2026-12-09: review and planning, project
creation and staff management. No app code. A Dash change it wants goes to Mainline and becomes its own row and sub.

## What it owns

| Job | Where | Rule |
|---|---|---|
| Where the store stands against the January 2027 line | Dash weekly net item sales and Thrift+ revenue, Mon to Sun (the line number) | The KEEP and OUT lines are Mainline's working numbers, not accepted by Bill. Keep-or-close is Mainline's to recommend and Bill's to decide. |
| Department projects | Home > Store tab > department cards > Projects (`apps/projects`) | No design is implemented without a meeting and Bill's approval: a "Meeting: Bill approves ..." task goes before every build, move, print or train step. Rows go to production only on Bill's yes to the exact list; Mainline runs the load (`apps.projects.services.save`). |
| Staff management | `/people/checkins`, `/people/schedule` (the one Schedule page), the morning WhatsApp ABCs | The ABCs are a message only, in the shape Bill posted. Judgments about named staff stay out of Dash rows, commits and the Q&A log. |

## How it works

- Production is read through Mainline: a read-only script in `workspace/p280/`, Mainline runs it and sends the output back.
- Every question to Bill and his answer is a row in `reference/owner-qa-log.md`.
- Answers to Bill: TLDR, bullets and big numbers, about 100 words, one question. Charts go in one local HTML file (light).
- Business facts it respects: no markdowns (price drops only through ThriftBucks); buying at about 20% of retail landed,
  about $20k a week as a target; stock is being built on purpose; "slow sellers" are never cut without data and Bill's say.

## Counting rules learned (use these, they cost a correction to find)

- **Sales = net item sales**, the Dash number (`apps/pos/services/sales_numbers.py`). Since Thrift+ launched (2026-10-16)
  a register line's `line_total` is higher than net item sales, by 5% to 23% a week in November, because ThriftBucks collected
  are not item sales. Per line use `line_total + thrift_savings - meta.thrift_plus.collected`; summed by week it matches
  Dash within about 1%.
- **A truck's age** runs from the first check-in of any of its items (`checked_in_at`, else `listed_at`, else `created_at`;
  V3 items only). "New truck" = its first 21 days. Dash "sold" status is not used; the register line is the sale.
- **Open days changed:** closed Sunday all year so far; closed Monday from 2026-06-22 to 2026-10-26; Mondays back 11-02.
  Compare weeks across that change with care.
- A 7-day total jumps the day a big day enters and drops exactly 7 days later. Split "one or two big days" from "a better
  week" before reading any spike.

## Finding 1 (2026-12-14): why sales spike and fall back

Bill's question: "Why do i have so many Spikes in Sales? Its never for a while always a flash in a pan?"
Page with the charts: `workspace/p280/sales-spikes.html` (built by `workspace/p280/gen_html.py`). Data: local copy of
production to 12-01, production read 12-14 for the days after.

- **Seven spikes since May: four are trucks, three are one or two day events.**
  - Trucks: May 11 to 30 (Target bikes and e-scooters), Jun 22 to 27 (Walmart general merchandise), Jul 13 to Aug 1
    (Walmart furniture and toys, two outdoor trucks, washers and dryers), Oct 30 to Nov 7 (Amazon baby gear, Wayfair furniture).
  - Events: Labor Day Monday Sep 7 (open on a normally closed day, 10% off all week), Sep 25 to 26 (cause not in Dash),
    Black Friday Nov 27 to 28.
- **Why a truck spike ends:** new stock sells fastest at once. Of the price value put on the floor May to September
  (46,801 items), 16% sold in 7 days, 23% in 14, 33% in 30, 44% in 60: about 6 times faster in week 1 than in the second month.
  Draw trucks (bikes, baby gear, furniture) burst for 1 to 3 weeks and fade; volume trucks (toys, general merchandise) sell flat.
- **What swings:** sales from trucks in their first 3 weeks run $1.5k to $10.1k a week. Older stock ran $6k to $8k a week
  in August, $5k to $7k in October, $9k to $11k in November.
- **Best 6 weeks against worst 6** (Jul 6 to Nov 23): 422 sales at $46 against 265 at $35; new trucks $8.2k against $2.8k;
  older stock $10.8k against $6.5k; $100+ items put out in two weeks $17.6k against $5.5k. A draw truck brings more
  people, and they buy older stock too (likely, not proven).
- **Putting out a lot is not enough:** Oct 5 to 19 put out $32k to $36k a week of toys and décor and sold $9k to $11k.
  The four weeks with under $10k of stock put out all sold below the 4-week average.
- **Events lift their own days only:** Labor Day week $15.2k, the week before $9.2k, the week after $9.0k.
- **Not always a flash:** Jul 13 to Aug 1 was three weeks at $17k to $18k. Lows are rising: $7.3k (June), $8.8k (August),
  $9.2k (October), $11.5k (November). Weeks with no spike now: $11.5k to $14.1k.
- **The data cannot tell:** why Sep 25 to 26 was busy; whether the Facebook posts of Oct 23 to Nov 4 brought people in
  (same days as the two draw trucks; posts made outside Social Studio are not in Dash); how much of November is the season.
  Thrift+ launched Oct 16 and the two weeks after were ordinary ($9k to $11k).

**What would hold sales up (offered to Bill, nothing decided):** a wanted truck reaching the floor every week, and draw
trucks spaced out instead of two at once and then none. Not tried on purpose yet, so it is a plan to test, not a result.

## Finding 2 (2026-12-14): why single days pop

Bill's follow-up: "no more like WHY did some of these days pop off... WHY". Method: each big day against the middle of the four same weekdays before it (big days left out); then which trucks, which items, how many sales, which hours. Scripts: `workspace/p280/popdays.py`, `popdays2.py`, `summer.py`, `monthturn.py`; page `workspace/p280/big-days.html`.

| Day | Sales (normal) | Sales count (normal) | Cause |
|---|---|---|---|
| Fri Sep 25 | $5,007 ($2,264) | 107 (52) | Not in Dash. Twice the customers from the first hour, ordinary stock, biggest item $316, no truck. 28 half-price summer items ($546). |
| Sat Sep 26 | $5,663 ($3,079) | 127 (84) | Three small Target lots put out 2 to 3 days before ($1.2k). |
| Sat Oct 3 | $4,722 ($3,079) | 110 (84) | Skin-care pallets ($971, 134 items) and a Target home truck on day 1. |
| Fri Oct 30, Sat Oct 31 | $5,862, $5,919 ($2,435, $3,226) | 90, 109 (62, 82) | Baby gear truck on day 3 and 4: $2,836 and $2,414 of the day. Sales over $100: 19 against 6. |
| Thu Nov 5 | $6,086 ($1,457) | 88 (44) | Wayfair furniture $1,501 and baby gear $1,136; a Wayfair post went out Nov 4. |
| Sat Nov 7 | $6,652 ($3,226) | 143 (82) | Wayfair $1,894 (an $827 sofa), toys truck $1,477. |
| Sat Nov 21 | $3,999 ($3,262) | 145 (86) | Walmart general truck on day 5: 251 items for $1,095; average sale $28 against $38. |
| Fri Nov 27, Sat Nov 28 | $11,851, $6,611 | 225, 139 (74, 86) | Black Friday; most of the extra is older stock. |
| Sat Dec 12 | $4,953 ($3,330 the Saturday before) | 159 (120) | Walmart home and garden truck (PO 461) on day 9: $1,711 from 90 items, against $235 on Dec 5. Biggest ordinary Saturday crowd on the calendar, small baskets (average $31, 5 sales over $100, no item over $100). Holiday share cannot be separated. |

- **Tested, not proven: time of month.** Jun to Nov 2026, days from the 25th to the 7th averaged 15% to 25% over their normal weekday (medians 1.19 and 1.04 against 0.89 and 0.91 mid-month). 2025 shows nothing (medians 0.97 to 1.02). This year's draw trucks landed at month turns, so the two cannot be separated yet.
- **Ruled out for Sep 25 to 26:** a batch of price changes; a discount other than the half-price summer items.
- **Dash cannot tell:** why the crowd came on Sep 25 (posts are recorded only from Oct 23; no ad or weather record). Bill, asked 12-14: "Don't remember". It stays cause unknown.
- December days come from production (`workspace/p280/prod_q2.py`, output `prod_q2_out.txt`, run by Mainline 12-14). Dec 4, 5 and 11 are ordinary days carried by the Walmart general truck (PO 428).

## The January 2027 line (Mainline's working numbers, NOT accepted by Bill)

Never present these as Bill's. Source: Mainline, 2026-12-14; the non-payroll costs came from Rollins - Mainline, unchecked.

- **Formula:** monthly profit is about 56% x sales less fixed costs. Weekly line = fixed costs / 0.56 / 4.345
  (365.25 / 7 / 12 weeks a month; Mainline, 12-14, after a rounding drift between 4.33 and 4.38 was found).
- **Fixed costs:** about $45,100 a month at the 20K payroll plan. Since 12-11: office rent of $1,500 a month comes off
  IF it is paid to Eco-Thrift (open with Bill), and payroll is about $20.5k a month (554.83 h a run, $15.26 from
  2027-01-01, 10% employer taxes). Fixed about $44,100.
- **Lines used:** KEEP about $18.1k a week at $44,100 (about $18.5k at $45,100): the profit line. OUT about $14.6k:
  from Rollins, shifted (his $15.0k cash line less $0.4k: rent -$0.6k, payroll +$0.2k); Mainline does not hold its base
  formula. Quote lines to the nearest $0.1k with "about": the fixed-cost figure itself is unchecked.
- **Judged on (Mainline's ruling, 12-14): the line number = net item sales + 1.79 x Thrift+ revenue**, Mon to Sun, the
  weeks of Jan 4, 11 and 18, 2027. Why: profit is about 0.56 x net + 1.00 x Thrift+ revenue less fixed costs, so $1 of
  Thrift+ revenue does the work of $1 / 0.56 of sales. It is its own column beside plain net item sales: it never
  replaces the Dash figure and is never called "sales". New lots over about $5k are called out beforehand. KEEP is
  fairer judged February to mid-March.
- **Re-test the margin monthly** (see Thrift+ revenue below). If margin on net item sales settles near 52%, the margin
  in the formula is lowered (the lines go up); the Thrift+ rate stays.
- **Withdrawn, never quote:** "two thirds will not sell in six months", "14% dead", "11.0k a week without events",
  "Thrift+ shows no extra sales".

### Where the store stands (read 2026-12-14; `workspace/p280/line.py`, `tplus2.py`)

Mainline's working line, not accepted by Bill. KEEP about $18.1k, OUT about $14.6k.

| Week (Mon) | Net item sales (Dash) | Thrift+ revenue | Line number | Against the lines | Event week: ordinary-sales equivalent |
|---|---|---|---|---|---|
| Oct 26 | $15,970 | $36 | $16,034 | between | |
| Nov 2 | $21,161 | $372 | $21,825 | over KEEP (baby gear and Wayfair trucks) | |
| Nov 9 | $11,512 | $305 | $12,057 | under OUT | |
| Nov 16 | $12,946 | $467 | $13,780 | under OUT | |
| Nov 23 | $23,623 | $1,073 | $25,539 | over KEEP (Black Friday) | about $19.0k at 40.5% margin: still over KEEP, by about $0.9k |
| Nov 30 | $12,010 | $1,570 | $14,814 | just over OUT | |
| Dec 7 | $14,058 | $1,663 | $17,028 | over OUT, about $1.1k under KEEP | |

- **Ordinary-sales equivalent** (event weeks only) = net item sales x that week's margin on item cost / 0.56, plus
  1.79 x Thrift+ revenue. Labor Day week (Sep 7): $15,238 net at 46.4% is about $12.6k, under OUT.
- The four weeks with no spike (Nov 9, Nov 16, Nov 30, Dec 7) average **$12.6k net, $14.4k on the line number**: about
  $0.2k under OUT and $3.7k under KEEP. The two latest are the two highest, as Thrift+ revenue grew.
- Only spike weeks cleared KEEP. A best week's new trucks sell about $5k more than a dull week's (Finding 1), more than
  the $3.7k gap to KEEP: a plan to test, not a result.
- December is the holiday season; none of these weeks is his normal.

### Thrift+ revenue: what it is (read 12-14; Mainline ruled the same day: counted at 1.79)

- **It is income, not money owed.** Rulebook F4, T6 and C1; code `apps/pos/services/sales_numbers.py`. Two parts:
  the half of the ThriftBucks not given on an instant redemption (cash paid that day above the item's booked price), and
  kept ThriftBucks that expired unused after 30 days (the customer paid full price a month earlier). Less 80% of the
  instant part when that item is returned. What IS owed sits elsewhere: kept ThriftBucks not yet spent or expired
  ("ThriftBucks owed") and Thrift+ credit.
- **Why it matters for the line:** before the launch a $100 item was $100 of sales. Now the same item is booked at
  $100 less the ThriftBucks it collected, whichever way the member takes them. Net item sales lost that amount for good;
  only Thrift+ revenue brings the unused part back.
- **Size:** $0.3k to $0.5k a week to mid-November (instant only). Expiries began 11-16 (31 days after launch):
  $131, then $449 a week. Production total: $1,570 (week of Nov 30) and $1,663 (Dec 7). Members kept $1.7k to $2.6k of
  new ThriftBucks a week in November and spent $0.5k to $0.9k, so expiries should run about $1k to $2k a week (a forecast).
- **Margin check on item cost** (`Item.cost` is an estimate; items with a cost are 90% of net): margin on net item sales
  was 55.7% for Sep 1 to Oct 10 and 56.0% for Nov 2 to 21 (60.2%, 55.9%, 51.8% by week, falling as ThriftBucks grow;
  three weeks is too few to call a trend). So 56% still fits net item sales, and Thrift+ revenue has no cost of goods:
  $1 of it is worth $1 / 0.56 = $1.79 of net item sales toward the line. Redo this check monthly.
- **What the $1.79 rule does to six weeks** (net, then with Thrift+ revenue at $1.79): Nov 2 $21.2k / $21.8k; Nov 9
  $11.5k / $12.1k; Nov 16 $12.9k / $13.8k; Nov 23 $23.6k / $25.5k; Nov 30 $12.0k / **$14.8k** (crosses OUT); Dec 7 $14.1k /
  **$17.0k** (crosses OUT, about $1.1k under KEEP). At $1 for $1 ("earned") the last two are $13.6k and $15.7k.
- **Event weeks are thinner than they look:** margin on item cost was 40.5% in Black Friday week and 46.4% in Labor Day
  week. Black Friday's $23.6k of net item sales carried the gross profit of about $17.1k of ordinary sales; with that
  week's Thrift+ revenue at 1.79 the equivalent is about $19.0k.

## Open

- Bill: who owns the five Retail projects (ids 1 to 5)?
- Parked by Bill 12-14 ("Not now"): a weekly "what reaches the floor" plan as a project. The four moves offered, none tried on purpose: space the draw trucks one a week; start each for Friday and Saturday; post every truck the day it starts (Dash records posts since Oct 23, so it can be measured); keep small lots for gap weeks. Do not re-offer unless he brings it up or the data changes.
- Mainline: the math behind the KEEP and OUT lines; a fresh production pull into the local database.
- Next: where the store stands against the January line, week by week; check-ins and the schedule against the payroll plan.
