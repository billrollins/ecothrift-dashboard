<!-- Last updated: 2026-12-10 (#283 web memory: one worker retires at a time; floor 5 minutes / 100 requests) -->
# Heroku memory (web dyno)

The web dyno is Standard-2X (1 GB): the gunicorn master plus 2 workers x 8 threads (`Procfile`). Runtime metrics are on: every ~20 s the log carries `source=web.1 ... sample#memory_total= ... memory_rss= ... memory_swap=`, and `Error R14` when over the limit. Over the limit, rss stays near 950 MB and the rest goes to swap: no errors, only slow pages. Read it with `heroku logs -n 1500 -a ecothrift-dashboard` (about 15 minutes).

## What grew it (Dash row #283, 2026-12-10)

- **The product-embedding model (fastembed / ONNX, `product_vectors._model`)** loads inside each web worker on first use (a check-in that gives a product its standard, product suggest once loaded, the light box, match candidates, prep steps Match products): about 125 MB per worker, kept for the worker's life. In production a check-in was followed by +202 MB in one reading (12-10, 12:21 PM).
- **ONNX's own memory pool kept its largest batch forever.** On a PC, one 800-line embed at batch 256 took a process from 214 to 1,166 MB for good; with the pool off, 228 MB.
- Since #283: pool off (`enable_cpu_mem_arena=False`), batches of 32 (`EMBED_BATCH`), 4 ONNX threads (`ONNX_THREADS`), one copy per process (prep steps share it; a lock stops two cold threads loading two), still loaded on first use, not at boot.
- Ordinary pages are small: a full-truck processing workspace (1,620 lines, 492 KB) peaks at about 4 MB of Python objects; 24 of them on 8 threads left a process about 30 MB bigger (the allocator keeps freed memory per thread; see the glibc section below).
- The light box's in-process caches are capped (3,000 line vectors, about 12 KB each; other trucks' lines dropped after 20 s).
- `--max-requests 2000` does recycle gthread workers (gunicorn 26 counts each HTTP/1 request), but at about 22 requests a minute per worker that is every 90 minutes or so.

## glibc keeps freed memory (measured on a one-off dyno, 12-10)

Windows hands freed memory back; Linux (glibc) keeps it in per-thread arenas, so PC tests could not see this. Same slug (python 3.14, glibc 2.43, onnxruntime 1.32, fastembed 0.7.4), one process, RSS:

- Model load: +213 MB (to 301). 8 threads x 40 titles at once: **559 MB, kept for good**, in 31 arenas with only **153 MB in use**.
- Same with `MALLOC_ARENA_MAX=2`: 462 MB after the bursts, **185 MB after `malloc_trim(0)`**.
- The old settings (ONNX pool on) ended at about 515 MB with 420 MB really in use: trim did nothing there. So the pool fix plus a trim is what wins.
- Second run: the limit + a trim after every embed call stayed **flat at 239 MB** through 451 calls (2.2 ms a trim, longest 26 ms). A trim with no limit: 525 MB, so the limit is required.
- Optimization level BASIC saves about 40 MB but runs 40% slower per batch: kept at ALL.

What runs since #283's second release:
- `Procfile` web line starts `MALLOC_ARENA_MAX=2` (only the web process; a shipped line, not a Heroku config var).
- `apps/core/memory_trim.trim()`: `malloc_trim(0)` through libc, Linux only, never raises. Called after the model loads (outside the load lock) and after every embed call, and by `gunicorn.conf.py` after a request at most every 30 s per worker (the request threads have the same arena problem). On Windows it does nothing.

## Whole-truck embeds and the 30-second router limit

An 800-line embed takes about 22 to 29 s on the 16-thread dev PC (old settings: 28 s); a dyno is slower. Inside a web request: prep steps **Match products** (`POST /api/prep-steps/orders/<id>/rule/`) and **Regenerate match candidates** (`generate_match_candidates_for_order` from the preprocessing view). In background threads: light box warm-up and tries, AI cleanup completion.

## Guards

- **Worker cap:** `gunicorn.conf.py` (gunicorn reads it by itself; the Procfile flags still set workers, threads and timeouts). After a request, a worker whose resident memory (`/proc/self/statm`) is over `WEB_WORKER_MAX_MB` (default 470: 2 x 470 + the master stays under 1,024 MB) is trimmed once more; if still over, it finishes its requests and is replaced; the other worker serves meanwhile. Floor: never before it has lived `WEB_WORKER_MIN_MINUTES` (5; 10 until 12-10) and served `WEB_WORKER_MIN_REQUESTS` (100; was 200), so a heavy request cannot start a loop of replacements (each one reloads the matching model on the next check-in). Log line: `worker_recycle pid=... rss_mb=... limit_mb=... requests=... minutes=...`. Many an hour = the limit is too low or something still grows.
- **Why the floor is 5 minutes / 100 requests** (12-10 live): a fresh worker is ~262 MB after its first page (every app's views load) and ~420 MB once the matching model is in, under the 470 cap, so it cannot retire at once and no loop starts. Measured: one worker (pid 273) was 422 MB 38 s after it started and 474 MB when the 10-minute floor let it go, about 5.5 MB a minute, so that floor held it about a minute past the cap. Not measured, and the reason for the change: a worker that grows faster (7 MB a minute, or one 40 MB step) would be at 490 to 530 MB by minute 10, and two such young workers would pass the dyno's 1,024 MB. With the 5-minute floor each retires when it passes the cap, one at a time: ~480 + ~487 (the 60 s gap) + master 50 - ~65 counted twice = ~952 MB.
- **One at a time** (12-10, after v2.370.1 swapped workers 3.5 minutes apart and their replacements loaded the model in step): a retiring worker holds an flock on `/tmp/ecothrift-web-retire.lock` until it exits (the kernel drops it), and a retirement may only begin `WEB_WORKER_RETIRE_GAP_SECONDS` (60: the 30 s graceful wait + a boot + margin) after the last one began, so one worker is always accepting. The waiting worker keeps serving and logs at most every 30 s: `worker_recycle_wait pid= rss_mb= limit_mb= reason=busy|gap seconds_since_last=`. Past `WEB_WORKER_CEILING_MB` (560) it retires anyway (`reason=ceiling`): about 490 for the retiring one + 560 - ~65 MB that statm counts twice (shared pages, from the 12-10 live readings) = ~985 MB of 1,024. `worker_recycle` lines now end `reason=cap` or `reason=ceiling`. No fcntl or no /tmp: the cap works alone, as before.
- **Model load line:** every worker logs `embedding_model_loaded pid= before= after= grew= seconds= arena_max=` once, when it first loads the matching model, measured after the trim (no switch). `arena_max=2` proves the Procfile limit reached the worker; `unset` means it did not. On v2.368.1 (no trim, no limit) the first check-in on each worker grew the dyno by +291 and +204 MB (12-10, 1:10 and 1:14 PM): far more than the +123 MB a PC shows.
- **Memory probe:** AppSetting `core.memory_probe` = "on" (read every 30 s per worker; no restart). Each request that leaves its worker 5 MB or more bigger logs one line: `memory_probe grew=+23.4MB now=612MB pid=9 inflight=2 ms=1534 status=200 GET /api/inventory/orders/N/processing-workspace/` (numbers in the path replaced, no query string). `inflight` above 1: part of the growth may be another thread's request. Turn it off when done. Where /proc is missing (Windows) it does nothing and reads no setting.
