# Changelog

All notable changes to this project are documented here. Format loosely
follows [Keep a Changelog](https://keepachangelog.com/).

## [1.1.2]

### Added
- **NanoGPT and Eden AI translation engines.** Both need your own API key;
  see the Engine Setup docs. Contributed by
  [@Manuel5cc](https://github.com/Manuel5cc).

### Fixed
- **Scheduled runs no longer stop on a video with an unknown audio
  language.** One such file in Bazarr's wanted list aborted every
  scheduled run before it started. Thanks to
  [@Manuel5cc](https://github.com/Manuel5cc) for the report.
- **One item Bazarr can't serve no longer aborts the whole poll.**

### Security
- **Updated the web framework (Starlette 1.11.2, FastAPI 0.168.4)** to pick up
  the fixes for CVE-2026-48710 and later Starlette advisories.
- Thanks to [@Base804759](https://github.com/Base804759) for reporting it.

## [1.1.1]

### Security
- **Tightened access control and API key handling. Updating is recommended
  for everyone.** After updating, regenerate the tokens on the MCP Server
  and External Translate pages and update the clients that use them. If your
  instance was reachable by anyone you don't trust, also change your Bazarr
  API key.
- Thanks to [@Avgett](https://github.com/Avgett) for noticing and reporting
  the issue.

### Changed
- **Changing or resetting your password now signs out other sessions.**
  Everyone has to log in again once after this update.
- **The built-in API reference pages are no longer served.**
- **Changing a server URL now means entering its API key again** — applies
  to the Bazarr connection and to llama.cpp engines.
- **The login page now tells you how to recover a lost login after a failed
  attempt** — a "Forgot your username or password?" line pointing at
  `subtitlarr --reset-admin` (and where the container console is on
  Unraid), shown from the second rejected login so a single typo doesn't
  trigger it, instead of leaving a locked-out user to find it in the docs.

## [1.1.0]

### Changed
- **Translation prompt refined** (thanks to Manuel5cc, PR #3): dual-speaker
  dash cues are now translated fully into the target language, idioms and
  set phrases use functional equivalents instead of calques, and
  hesitations/discourse markers are rendered naturally or dropped. The
  Spain Spanish variant now forbids mixing in Latin American forms and
  keeps one register per character, while still matching the source's
  register (formal or period dialogue stays formal).

### Added
- **An optional "Extra instructions" field per engine instance** (Engines
  page), appended to the end of the translation prompt for that engine
  only. Lets a capable cloud engine take extra style rules (period
  register, a glossary, naming conventions) while small local models keep
  the short default prompt — empty means the prompt is unchanged. It
  refines style only; the index/format rules still apply. Capped at 2000
  characters. The Compare Engines page has a per-side override pre-filled
  from the saved value (empty it to compare with vs. without), and the docs
  now explain temperature, extra instructions, and why to run several
  comparisons rather than trusting a single one.
- **An "Account" page**, reachable from a new User menu at the bottom of
  the sidebar (replacing the old bare Log out button — the menu now pops
  up "Account" and "Log out" together). Lets you change the admin
  username (free text — a plain name or an email, whatever you'll
  remember) and/or password after initial setup, not just during the
  forced first-login change.
- **A `subtitlarr --reset-admin` console command**, run via `docker exec
  -it <container> subtitlarr --reset-admin`, for recovering from a
  lockout (forgotten password, or a mistyped username saved from the new
  Account page) — resets the admin username/password back to the
  `admin`/`admin` defaults and flags the account to force a password
  change on next login, without needing the running app to still be
  reachable.
- **`subtitlarr_set_schedule_config` (MCP) now covers every schedule
  setting**, not just the translate-job basics — `clear_rate_limits_
  before_scheduled_run`, `queue_uploads_enabled`, and all five
  independent crons (sync wanted/missing, pull pending subtitles,
  language check, push queued uploads, database backup) can now be
  changed through the MCP the same way they can from Settings, with a
  docstring warning about what a bad value can break (e.g. emptying
  `backup_cron` disables your only recovery path for a destructive
  mistake).
- **A new `subtitlarr_reset_schedule_config` MCP tool** resets some or
  all schedule settings back to this deployment's defaults (whatever
  `.env`/compose sets, or Subtitlarr's own built-in fallback if unset) —
  the safe way to undo a bad `subtitlarr_set_schedule_config` call.
  Backed by a new `POST /api/config/schedule/reset` endpoint.

### Fixed
- **The Dashboard's "No language check engine configured" banner
  flashing on and off** even with a check engine actually picked —
  several routes (`/api/language-check/settings`, `/api/jobs`,
  `/api/jobs/disclaimer-backfill/pending-count`,
  `/api/jobs/close-stale-runs`, `/api/jobs/clear-engine-rate-limits`,
  `/api/jobs/clear-database`, the stale-audit job-event bookkeeping, and
  every route in `app/api/auth.py`) read or wrote the shared database
  connection without holding the app's threading lock around it, a
  pre-existing gap that went unnoticed until this release's app-wide
  login made concurrent requests (session/CSRF checks on every call)
  common enough to trigger it — confirmed live as the Dashboard's
  10-second polling occasionally reading back a stale/incorrect
  `instance_id: null` and flashing the banner. All call sites now match
  the locking pattern already used everywhere else.
- **A job stuck showing "running" forever in the Jobs history after a
  server restart killed it mid-run** — `close_stale_open_runs()` (run
  automatically on every startup, and via "Fix broken runs"/
  `POST /api/jobs/close-stale-runs`) only ever swept the `run_history`
  table (translation batches), leaving `job_events` rows (disclaimer
  backfill, language check, push uploads, sync, backup, stale audit) with
  `finished_at IS NULL` untouched with no cleanup path at all. A new
  `close_stale_job_events()` closes those out the same way (marked
  `failed` with an explanatory error, since there's no per-item log to
  backfill real result counts from) and runs alongside the existing
  run-history sweep both at startup and from the same "Fix broken runs"
  button/endpoint, which now also reports `closed_job_events` in its
  response.

## [1.0.0]

### Added
- **A new "External Translate" sidebar page** shows the external-translate
  bearer token (with a regenerate action), the same pattern the MCP Server
  page already uses — previously the only way to get the token at all was
  calling `GET /api/external-translate/status` directly with no UI, so
  nobody configuring a third-party integration (e.g. a "Translate with
  Subtitlarr" Bazarr webhook) had a real way to obtain it. The docs/README
  were also corrected to point at this page as where you get the token
  from, instead of describing that GET endpoint as the intended way for a
  caller to fetch it.
- **A standalone translate endpoint** (`POST /api/external-translate`) lets
  any third-party caller — Bazarr or otherwise — submit subtitle content
  directly for translation, with no Bazarr wanted-list item behind it at
  all. Accepts either raw `.srt` text (`srt_content`) or Bazarr's own
  already-parsed cue JSON (`cues`, the exact shape `GET
  /api/subtitles/contents` returns — lets Bazarr hand over what it already
  has without re-serializing to a flat file first), converts either input
  to the same internal representation, and reuses the existing chunking/
  engine-cascade-translation/reassembly/disclaimer pipeline
  (`engine.translator._translate_batches`) — the same one every normal
  Bazarr-sourced run already goes through, including its hardened
  response-parsing and fallback logic. A full file can take minutes, so
  this returns a `job_id` immediately instead of blocking; poll `GET
  /api/external-translate/{job_id}` for status/result. Backed by a new
  `external_translate_jobs` table, deliberately separate from
  `run_history`/`item_run_log` since those are both keyed to a Bazarr
  `items.id` this input never has. Auth is its own separate bearer token —
  not the MCP server's token (scoped for run-control/engine-cascade tools
  this surface doesn't need) and not Bazarr's own API key (that's Bazarr's
  outbound credential to itself, not something Subtitlarr issues, so it
  can't authenticate an incoming caller here). Also logs a `job_events` row
  (`external_translate`, `triggered_by='api'`) per attempt, so it shows up
  on the History page's Jobs tab with a pass/fail status and a short
  result/error summary.
- **The same external-translate capability, exposed to the MCP server** as
  `subtitlarr_submit_external_translate`/
  `subtitlarr_get_external_translate_job`, for an assistant that wants
  Subtitlarr's own configured engine cascade to do the translating rather
  than translating the content itself (contrast with the existing
  manual-translation tools). Documented in a new "External translate API"
  section on the docs site and in the README.
- **`source_language`/`target_language` on the external-translate
  endpoint/MCP tools are normalized to their bare language subtag**
  (`"es-ES"`, `"pt_BR"`, `"EN"` all become `"es"`, `"pt"`, `"en"`) instead
  of passed straight through — everything downstream (`language_name`,
  the disclaimer-translation lookup, `language_variants`) is keyed on
  bare codes only, matching the bare-code convention Bazarr itself uses
  (even Bazarr's own non-standard codes like `"pb"` are flat, never
  hyphenated).
- **A real login, for the first time this app has ever had one.** Every
  page and every meaningful API route previously had zero authentication
  — reachable by anyone who could reach the port, including the
  endpoints that showed the MCP/external-translate bearer tokens
  themselves. Adds a single-admin account (bcrypt-hashed password,
  seeded `admin`/`admin` on first boot and forced to change before the
  app is otherwise usable), a signed session cookie, per-IP login rate
  limiting, a timing-safe credential check (a wrong username and a wrong
  password for the real one take the same time), and session-fixation
  defense (a fresh session is issued on every successful login). Session
  lasts until logout or an app restart — no expiry timer, matching how
  the *arr tools default.
- **Every `/api/*.py` router that does something meaningful now requires
  either that session or the existing MCP bearer token** — a browser's
  own page JS and existing MCP tool calls both keep working unchanged.
  The external-translate router keeps its own separate token,
  deliberately not merged into this, since it's meant to stay a narrower
  credential than the rest of the API. Confirmed by two dedicated
  regression tests that this doesn't touch MCP at all: the ~42 MCP tools
  call `app/api/*.py` functions directly in-process, never over real
  HTTP, so none of them pass through this new dependency — one test
  calls a real MCP tool with zero session/bearer present anywhere and
  confirms it still works, the other stress-tests several of the
  newly-authenticated routers concurrently to catch a deadlock, not just
  an exception.
- **CSRF protection** on every mutating, session-authenticated request —
  validates `Origin` (falling back to `Referer`) against the request's
  own `Host` header dynamically, never a fixed configured hostname,
  since this app is commonly reached via a Tailscale IP or a MagicDNS
  hostname that differs per device. A bearer-token request is exempt
  from this check entirely, since an `Authorization` header can't be
  auto-attached cross-site the way a cookie can.
- **A short-lived, single-use, item-scoped upload token** for
  `POST /api/queue/{item_id}/manual-translation` — the one route that
  still had no auth at all after everything above, since it's meant to
  be called by a plain script (per `subtitlarr_submit_manual_translation`'s
  own docstring) that has no good reason to hold the standing MCP token.
  Minted by `GET .../manual-translation/source` (what the MCP tool
  actually calls), valid one hour, and consumed atomically on first
  successful submission — so even if this token ends up echoed into an
  AI assistant's tool-call transcript, it's worthless outside that one
  submission, unlike a standing bearer token would be.

### Fixed
- **A real, pre-existing concurrency bug**, found while building the
  above: most route handlers never held `state.db_lock` around the
  shared `sqlite3.Connection`, invisible until the new per-request auth
  dependency made concurrent DB access from Starlette's worker
  threadpool far more frequent — confirmed live as
  `sqlite3.InterfaceError: bad parameter or other API misuse` under real
  browser traffic. Fixed across roughly a dozen files, verified with
  real multi-threaded stress tests, not just single-threaded unit tests,
  since a race or a deadlock doesn't necessarily show up in one.
- **A CI-flaky integration test** (`test_run_item_force_query_param_reaches_run_single_item`)
  asserted on a value only set by a fire-and-forget background task,
  immediately after the triggering request returned — the endpoint
  responds as soon as the task is *scheduled* via
  `state.spawn_background_task`, not once it has actually *run*, so the
  assertion raced the task's own event loop. Now synchronizes on a
  `threading.Event` set from inside the task instead of relying on
  request-completion timing.

## [0.13.0]

### Added
- **An MCP server** lets Claude Code or another MCP-aware assistant
  connect (e.g. from a desktop, to an instance running on a NAS) to
  check status and drive translations directly instead of clicking
  around the UI. Mounted directly on this app at `/mcp` — same host
  and port as the web UI, nothing extra to expose or map (an earlier
  separate-process design was reverted after it turned out an Unraid
  container's port mappings can't be added to an existing install
  automatically). Secured with a bearer token shown on a new "MCP
  Server" sidebar page (auto-generated on first use, regeneratable),
  along with a ready-to-copy Claude Code connection command. 40 tools
  cover: its own documentation (so the assistant answers "how do I
  configure X" from the real current docs, not a guess), dashboard/
  queue/job/history status (both live and durable event logs),
  manual translation (fetch an item's source text and submit a
  translation done by the connecting assistant itself), run control
  (start/cancel/filtered/by-id/single-item/Bazarr refresh), sync jobs
  (media/subtitle sync, push uploads, language check and its engine
  setting, stale audit, closing stuck runs, clearing rate limits),
  engine-cascade listing and reordering (never credential writes —
  adding/editing an instance's API key stays UI-only), the
  schedule/age-threshold cutoff, and language rules (read-only).
  Includes a hard safety rule enforced in the tool descriptions: a `failed` item
  whose error is content-blocked, quota-exhausted, or a dead
  credential is never resubmitted to the same engine (risking that
  provider's abuse enforcement against the account) — those items are
  meant to be classified and, when appropriate, translated by the
  connecting assistant itself via the existing manual-translation
  endpoints. See `plans/mcp-server.md` and the
  [docs site](https://gerardumbert.github.io/Subtitlarr/docs.html#mcp-server).
- **Items a cloud provider's safety filter blocks outright** (e.g.
  period-accurate slurs or violence in serious historical drama) **can
  now be translated by hand and submitted through a new manual
  translation path**, instead of endlessly retrying the same content
  against the same engine. Two new endpoints expose the source
  dialogue in the same format a real provider is prompted with, then
  accept a translation back and run it through the same reassembly,
  integrity-check, disclaimer, and upload pipeline any provider's
  output goes through. No LLM call happens server-side; the item's
  engine/model are honestly recorded as "manual" and whatever model
  name did the work.
- **A `dev` Docker image tag** now builds from `dev-vX.Y.Z` tag pushes,
  separate from `latest` and versioned tags — lets a test deployment
  track in-progress work without disturbing what everyone else's
  Docker installs pull.
- **The AI disclaimer line now names which model produced the
  translation** — e.g. "... Espereu errors ocasionals.
  [gemini-3.5-flash-lite]" — appended in English after the (possibly
  translated) sentence, not woven into any of the 187 translated
  templates. Lets you spot-check which model a file came from directly
  in the subtitle, without cross-referencing the Queue's Model column
  — useful for judging whether a weaker fallback model's output is
  worth a re-run without reading every translation.
- **A new Jobs page action backfills that same model tag onto
  already-translated subtitles** — "Backfill model tags" edits the
  existing disclaimer line and re-uploads it to Bazarr for every
  completed item whose model is known. Manual/opt-in only, never runs
  on a schedule, since it's a real write per item, not a read.

### Changed
- **`subtitlarr_get_manual_translation_source`'s docstring now guides
  parallel chunk translation for large items** — confirmed live that
  splitting a 1640-cue movie into 4 chunks translated by parallel
  workers finished in ~100 seconds total versus several minutes
  sequential, with no shared context needed between chunks. Also
  documents a real, twice-reproduced failure mode: concatenating
  separately-written chunk files without ensuring a blank-line
  separator at each boundary silently merges the last line of one
  chunk with the next chunk's first index, dropping that boundary cue.
  The guidance now tells the calling assistant to join chunks with an
  explicit blank line and check index parity specifically at chunk
  boundaries, not just the overall count. This lives in the tool
  description itself (not a skill file) so it reaches any MCP client
  connecting to this server, not just sessions with this repo checked
  out.
- **The MCP Server page's connection command now uses `claude mcp add
  --scope user`** instead of the default `local` scope, so it's
  registered once for every project directory instead of silently only
  showing up in whichever single folder the command happened to be run
  from. The page also now clearly separates the Claude Code quick-add
  command from a plain `mcpServers` JSON block for any other MCP client
  (Claude Desktop, Cursor, etc.), instead of implying MCP support while
  only actually showing Claude Code-specific instructions.
- **The system prompt sent to translation providers no longer describes
  the content as "licensed film and television content"** — it now
  states plainly that this is a private, non-commercial translation of
  a subtitle file the requester already owns a personal copy of, for
  their own viewing, not redistribution or a commercial product. The
  old framing didn't help and may have made some providers' safety
  filters more cautious rather than less; the new framing better
  matches what's actually true of the request.

### Fixed
- **`subtitlarr_classify_failure` lumped dead credentials and quota
  errors in with genuine content-safety blocks**, both labeled
  `non_retryable` — so a rotated API key still couldn't be retried
  without overriding the tool's own guardrail, even though a dead-key
  401 carries none of the "never resubmit, risks provider abuse
  enforcement" reasoning that applies to an actual content-filter
  refusal. Split into three verdicts: `content_blocked` (the only one
  that still hard-blocks retry), `credential_or_infra` (dead key/quota/
  5xx — retryable once a human confirms the underlying cause no longer
  applies), and `retryable`.
- **`subtitlarr_submit_manual_translation` had no way to submit a
  translation without pasting the full text into the tool call** —
  since the calling assistant already generated that text once, the
  tool-call argument made it reproduce the entire thing as literal
  output a second time, which reliably stalled on anything
  movie-length (confirmed live: 1461 cues reproduced correctly via a
  plain scripted HTTP POST to the existing REST endpoint, but
  repeatedly failed to complete as an inline MCP tool-call argument).
  A file-path parameter was tried first but doesn't actually work here
  — this MCP server and the calling assistant don't share a
  filesystem when Subtitlarr runs on a NAS, so a local path is
  meaningless to the remote process. The real fix is procedural: the
  tool's own description now tells the calling model to always use the
  plain REST endpoint (`POST /api/queue/{item_id}/manual-translation`,
  same host/port as the MCP connection minus `/mcp`) from a script
  instead, for every submission regardless of size — a script reads
  the file and builds the request body directly, so the content never
  passes through the model's generated output more than once.
- **The MCP server rejected every connection from a client not on
  localhost** (`421 Invalid Host header`) — its DNS-rebinding
  protection defaulted to allowing only `localhost`/`127.0.0.1`, which
  broke the normal case of connecting from another machine on the LAN
  to an instance running on a NAS. That protection guards against a
  browser tab reaching a local service via DNS rebinding; it's
  redundant here since every request already needs the bearer token,
  and there's no fixed IP to allowlist since it varies per install.
  Disabled rather than reworked into a guess.
- **The NVIDIA engine no longer defaults new instances to
  `deepseek-ai/deepseek-v4-flash`** — that model is dead. A new
  instance now starts with an empty model field instead of silently
  pointing at a model that will never work; the model must be set to
  whatever's currently listed on build.nvidia.com.

## [0.12.0]

### Added
- **Items marked done because Bazarr already had a subtitle there are
  now flagged and surfaced on the Queue page** as an "external" badge,
  instead of looking identical to a real Subtitlarr translation.
  Subtitlarr never translates or verifies these — it only skips
  because a file already exists in that slot — and that file can be
  wrong (e.g. a mislabeled or wrong-language subtitle Bazarr's own
  search downloaded). The badge reflects whether the periodic
  language check has looked at it yet, and a new "translate anyway"
  action lets you deliberately overwrite it with a real Subtitlarr
  translation when needed.
- **The Dashboard now warns when no language check engine is
  configured**, linking straight to the Jobs page to pick one.
  Without it, completed translations — including the
  externally-sourced ones above — are never actually verified to be
  in the right language.
- **A 'failed' item is now automatically requeued once Bazarr no
  longer reports it as missing that subtitle** — e.g. Bazarr found
  and downloaded one on its own, or it was placed there manually.
  Previously a failed item was permanently exempt from the sync's
  purge (to protect it from being silently deleted and lost) but
  nothing ever un-stuck it once the underlying problem resolved
  itself outside Subtitlarr, so it just sat showing "failed" forever.
  Only items whose specific key actually drops out of Bazarr's
  current wanted list are touched, never a blanket reset of every
  failed item on every poll — the requeued item still goes through
  a real translate pass, which verifies the subtitle actually exists
  before marking it done.

### Fixed
- **The "external" badge showed "unchecked" for an item the language
  check had already flagged as wrong-language**, contradicting the
  Error column sitting right next to it. `language_check_status` gets
  reset back to 'unchecked' the moment a mismatch is acted on (by
  design — that verdict was about the discarded translation, not
  whatever comes next), so it's not a reliable signal for "was this
  ever checked." The badge now also recognizes the durable
  `error_message` a mismatch leaves behind and shows "wrong language"
  instead.
- **The language check engine picker (Jobs page) couldn't be set back
  to disabled once an engine was chosen** — the "pick an engine…"
  placeholder was a disabled option, unselectable the moment a real
  engine was picked, with no way back to "off" through the UI.
  Replaced with a real, always-selectable "Never check (disabled)"
  option.
- **The Queue page's Duration column showed wildly inflated times
  (hours to days) for failed items**, even ones that failed in
  seconds and were never retried. The duration calculation relied on
  `last_updated`, which is refreshed on every Bazarr library sync for
  every item still on Bazarr's wanted list — including untouched
  failed ones — so a failed item left alone across a sync would show
  "duration" as the time since the *sync*, not the time since it
  actually failed. A new `status_changed_at` timestamp is now stamped
  only when an item's status genuinely changes, and the Queue page
  uses that instead. Also fixes the same class of bug for items
  marked done instantly because Bazarr already had a real subtitle
  for them (previously computed against a stale, unrelated timestamp
  from that item's last real translation attempt). Existing failed
  items keep showing their old (incorrect) duration until re-run,
  since the true failure time was never recorded separately before
  this fix — going forward, all new failures and instant-done items
  report accurately.

## [0.11.20]

### Added
- **Each app page now links to its most relevant section of the docs
  site** (Jobs, Translation Engines, Language Rules, Bazarr Connection,
  History, Settings), opening in a new tab.
- **Docs gained a note on repeatedly re-running content-blocked
  batches** against the same cloud engine key — that's usually a
  genuine content filter hit, not a transient error, and repeatedly
  re-submitting it risks the provider's own abuse enforcement against
  the account behind the key.

## [0.11.19]

### Added
- **Telemetry pings are now visible on the Jobs/History page** as a
  "Usage telemetry" entry (done/failed/skipped), same as every other
  scheduled job. Previously a successful ping left no trace anywhere —
  only a warning log line on failure — so there was no way to tell
  "it worked" apart from "the cron never fired." Settings also gained
  a "Send test ping now" button to confirm telemetry reaches GA4
  without waiting for the daily schedule.

### Fixed
- **Hardened log output to never include request credentials**, even
  incidentally via a third-party library's own request logging.

## [0.11.18]

### Added
- **Anonymous usage telemetry, on by default and toggleable from
  Settings.** Sends a daily ping (random install ID, app version, OS,
  configured translation engine types, current queue size, and
  completed/failed/run counts SINCE the last successful ping) to help
  gauge overall adoption — never Bazarr URL/API keys, engine
  names/hosts, file paths, or subtitle content. Counts are sent as
  deltas rather than lifetime totals so summing every ping in GA4
  gives a correct global total instead of double-counting each
  instance's history on every fire. Silently disabled entirely if no
  GA4 credentials are configured on the deployment, so a from-source
  build without them sends nothing regardless of the toggle. Restoring
  a database backup (or moving the DB file to new hardware) keeps the
  same install identity and counters, since that's the same instance
  continuing, not a new one.

## [0.11.17]

### Added
- **Sidebar version number now links to the source repository**, and the
  README gained a License section pointing at `LICENSE`. AGPL-3.0
  requires prominently offering users of a running instance a way to
  get the corresponding source — the app previously had no such link
  anywhere in its UI.

## [0.11.16]

### Fixed
- **Docker image was missing OCI metadata labels**, so registries/CA
  showed "Last Update: Unknown" for the published image instead of the
  actual build date. The release workflow now generates standard
  `org.opencontainers.image.*` labels (created/version/revision/source)
  via `docker/metadata-action`, and the Dockerfile carries static
  title/description/source/license labels.

## [0.11.15]

### Added
- **Optional cooldown-clearing before each scheduled run.** New "Clear
  engine rate limits before each scheduled run" checkbox on the Settings
  page (on by default). With a daily cron, an engine's 24h rate-limit/
  auth cooldown can outlive the gap to the next scheduled run if the
  cron fires before the cooldown's exact trip time — previously this
  silently starved that engine (or the whole cascade) on every following
  run until someone noticed and cleared it by hand from the Jobs page.

## [0.11.14]

### Added
- **Unraid Community Applications submission.** Added `LICENSE`
  (AGPL-3.0), `ca_profile.xml`, and a finished `unraid/subtitlarr.xml`
  template so Subtitlarr can be submitted to the Unraid CA store.
- Compare page: a per-side "thinking" control (Off/Low/Medium/High) for
  Ollama and llama.cpp engine instances, letting you test different
  reasoning-effort settings without changing the real saved engine
  config. Defaults to off everywhere, matching existing behavior — a
  model's hidden reasoning pass can otherwise exhaust the generation
  budget before the actual translation gets written.

## [0.11.13]

### Fixed
- **The scheduled/age-gated translation run could go silently empty for
  days.** Every Bazarr poll (`sync_media`, which also runs at the start of
  every translate run) deleted and reinserted every not-yet-translated
  item, including ones Bazarr still currently wanted — resetting
  `first_seen_wanted` to "now" on each poll. Since that timestamp anchors
  the age-gate clock and nothing else advances it, an item could never
  accumulate enough age to cross an `age_threshold_days` > 0 gate; the
  scheduled run's queue was silently empty every single day. Purging is
  now scoped to only the items Bazarr's current wanted list no longer
  reports — a still-wanted pending item keeps its original
  `first_seen_wanted` across every poll.

### Changed
- Jobs/History page: the "Jobs" tab now also shows scheduled translation
  runs (merged in from the existing run history, not a new duplicate
  record), so it's visible alongside Sync/Pull/Push/Language check/Backup
  instead of only appearing on the separate "Runs" tab.

## [0.11.12]

### Fixed
- Queue page: clicking a column header to sort (e.g. "Updated") stuck
  around after switching tabs, so it silently applied to every other
  tab too — including Queued and No source, which are supposed to stay
  alphabetical. Switching tabs now resets to that tab's own default sort.

## [0.11.11]

### Changed
- Queue page: the Pending upload, Done, and Failed tabs now default to
  showing the most recently updated items first, instead of alphabetical
  by title. Other tabs (All, Queued, Translating, No source) keep the
  existing stable alphabetical order, since those rows shouldn't reshuffle
  while an item is actively queued or running.

## [0.11.10]

### Fixed
- Source-language selection could pick a lower-priority language over a
  higher-priority one just because the higher-priority language only had
  a hearing-impaired (HI) track available. E.g. with priority list
  `[en, es, it, ca]`, an item with only `en.hi.srt`/`es.hi.srt` but a
  non-HI `it.srt` was translated from Italian instead of English — HI was
  being treated as disqualifying across the whole priority list instead
  of only as a tiebreaker within a single language.

## [0.11.9]

### Added
- Anthropic (Claude) as a translation engine — a real, instantiable
  provider (previously a stub), reached via the Messages API. Add an
  Anthropic Console API key on the Translation Engine page, separate
  from any claude.ai subscription.
- A guard against repeated auth failures: 3 consecutive 401/403
  responses from the same engine instance now disable it for 24h
  (tracked separately from the existing rate-limit cooldown, since a
  bad/revoked key never self-resolves the way a rate limit does) and
  fall back to the next cascade entry immediately, without a
  same-instance retry. Applies to Gemini, NVIDIA, OpenRouter, Groq, and
  Anthropic.
- Docs: a callout recommending a Google account dedicated to this app,
  not your main personal one, for getting a Gemini API key — automated
  translation traffic can occasionally trip Google's abuse/ToS review,
  and a flagged account's fallout shouldn't extend to your primary
  Gmail/Drive.

### Changed
- Compare Engines: when both sides share the same engine instance, the
  diff headers and downloaded filenames now show the temperature so the
  two results stay distinguishable.
- Raised the local (Ollama/llama.cpp) watchdog timeout from 300s to
  600s, and the outer request timeout from 600s to 1200s, so the
  watchdog still has room to catch a stuck request and retry before the
  whole attempt times out.

### Fixed
- A "Run all N matching" / filtered bulk run silently did nothing —
  with no error anywhere — once the day's completions already exceeded
  `daily_translation_limit`. The API returned a false `started: true`
  before the cap check (which only lived inside the background task)
  ever ran, so the click looked successful but translated zero items.
  Run-filtered and run-now/scheduled now check the cap up front and
  refuse honestly with a real reason, the same way an already-active
  run is refused.
- A single bad Bazarr response for ONE item in a filtered/bulk run
  could silently kill the ENTIRE run with no error logged anywhere —
  confirmed live: a 5-item batch processed zero items because one
  item's Bazarr detail call threw, and that exception escaped before
  the run's own error handling even started. A failing item is now
  marked `failed` with a real reason and the rest of the batch
  continues unaffected.
- Every fire-and-forget background task (translation runs, Bazarr
  syncs, backups, language checks, model pulls) now logs an uncaught
  exception immediately instead of relying on asyncio's default
  handler, which only ever reported it as a bare, easy-to-miss "Task
  exception was never retrieved" warning outside the app's own logging
  — and only whenever the Task object happened to be garbage collected.

## [0.11.8]

### Added
- Language Rules: a "Target language allowlist" — restrict which of
  Bazarr's wanted languages Subtitlarr will actually create a
  translation job for. Lets a Bazarr profile keep wanting a language
  purely as a fallback translation source (e.g. English) without
  Subtitlarr ever translating into it. Picked from Bazarr's own known
  languages, same searchable list Compare Engines already uses, so
  non-standard codes (e.g. "pb" for Brazilian Portuguese) show their
  real name instead of requiring a guessed code.

### Fixed
- Compare Engines required picking two different engine instances,
  blocking the case of comparing the same engine against itself under
  different temperature/insults overrides — a real use case the page's
  own per-side override fields already supported.

## [0.11.7]

### Fixed
- Items with status `failed` (e.g. an engine hitting its rate/quota
  limit, or any other translation failure) were silently wiped from the
  Queue by the next scheduled `sync_media` poll, since Bazarr never
  re-reports a failed item as newly "missing". They now survive until
  actually retranslated, the same protection already given to
  language-check/stale-audit resets.

## [0.11.6]

### Added
- Compare Engines: a "Download .srt" button on each side that produced
  a translation, regardless of whether the other side succeeded.

### Fixed
- Compare Engines showed "Both sides need a successful translation to
  compare" and discarded the result even when one side DID succeed —
  now shows that side's translated cues instead, noting there's
  nothing to diff it against.

## [0.11.5]

### Fixed
- Engine config hints that pointed to a docs/dashboard URL (e.g. "Get a
  free key at aistudio.google.com/apikey") rendered as plain text
  instead of a clickable link.

## [0.11.4]

### Fixed
- The Docs page's sidebar was highlighting the wrong section while
  scrolling past some subsections.
- The site nav wasn't centered in the header and could overflow on the
  Docs page on mobile.
- The mobile hamburger menu didn't sit flush right and wasn't aligned
  with the GitHub button.
- The `sync_media`, `sync_subs`, and `language_check` scheduled jobs
  never actually ran on their own — only on-demand via the Jobs page.
  Each was wired up with a lambda that just returns a coroutine
  (`lambda: cron_sync_media(runner)`) so it could be pre-bound with the
  run controller; APScheduler decides whether to await a job based on
  whether the callable itself is a coroutine function, and a lambda
  never qualifies, so it ran the lambda synchronously, got back an
  unawaited coroutine, and discarded it without ever entering the job
  body. `push_uploads` and `backup` take no arguments and were passed
  directly, so they were unaffected and ran on schedule as normal — the
  fix wires the other three through `functools.partial` instead, which
  APScheduler correctly recognizes and awaits like a native coroutine
  function.

## [0.11.3]

### Added
- New **Docs** page on the website — a full reference covering every
  setting, the recommended way to translate a large library, how the
  engine cascade and fallback behavior work, and troubleshooting.
- A "What this doesn't do" section on the README, clarifying that
  Subtitlarr doesn't download missing subtitles, doesn't fix
  out-of-sync timing, and doesn't come with any bundled AI access —
  you bring your own engine.
- A "Recommended workflow" guide for getting a whole library translated
  efficiently, including a note about enabling Bazarr's embedded-subtitle
  extraction first.
- Screenshots on the Features page for the Compare Engines tool.

### Changed
- Recommended Ollama model updated to `translategemma:12b`.
- The website is now readable and usable on mobile — the navigation
  menu, page layout, and images all work properly on small screens.
- Refreshed all screenshots on the Features page to match the current app.

### Fixed
- The website's header no longer scrolls away when it shouldn't, and
  the Docs page's sidebar stays in place while scrolling.
- Page content and images on the website could occasionally fail to
  appear.

## [0.11.2]

### Fixed
- The UI could still lock up on 0.11.1 during a *sustained* streak of
  identical run-event toasts — not just an occasional burst. Confirmed
  live: a cascade with no active non-Gemini fallback (e.g. Ollama
  present but fenced off past a separator, or otherwise unavailable)
  makes every content-blocked item in a run fail immediately with no
  bisection/retry, one after another, ~1-2s apart, for as long as the
  streak lasts — each failure still spawned a brand-new toast element
  even with 0.11.1's cleanup fix, so a long streak (dozens of episodes)
  meant continuous DOM work for the whole run. Toasts now collapse: an
  identical message repeating within 4s updates the existing toast's
  count ("×12") instead of creating a new one, and a distinct new
  message arriving faster than every 500ms is dropped rather than
  queued (the same status is always visible live on the Queue/
  Dashboard/History pages regardless).

## [0.11.1]

### Fixed
- The UI could still freeze solid (tab fully unresponsive) even after
  0.11.0's server-side fix, on a long-running session with several
  bursts of run events (batch retries/fallbacks/content-block
  recoveries) — confirmed live via NAS server logs showing every
  request answered in milliseconds throughout, ruling out the server,
  while the browser tab itself was locked. Root cause: a toast evicted
  from view before its own fade-in animation frame had run never
  received the CSS class its removal depended on, so the
  `transitionend` event it was waiting for to actually delete the DOM
  node never fired — the toast was invisible but never cleaned up.
  Frequent event bursts (common with Gemini content-block bisection
  and cascade fallbacks) accumulated enough orphaned nodes and
  listeners over time to eventually lock up the tab. Toasts are now
  removed on a fixed timer instead of waiting on a transition event
  that isn't guaranteed to fire.

## [0.11.0]

### Changed
- The Dashboard's "Translation engine" card now shows a large, prominent
  callout for items sitting in "pending upload" instead of a small muted
  text link — translated items waiting on a push to Bazarr were easy to
  miss before.

### Fixed
- The Dashboard's "Translatable" stat linked to the Queue page with no
  status filter (showing every item, not just translatable ones) instead
  of `status=pending`.
- The "N cooling down" count on the Dashboard's engine card divided by
  the raw instance count, including separators and disabled instances —
  overstating the denominator and making the fraction misleading.
- The cascade separator row on the Translation Engines page rendered as
  an oversized box with the label floating in a large empty area instead
  of a compact divider.
- The UI (Queue, Dashboard, History, Jobs — any page left open) would
  freeze/hang and requests would time out, worsening the longer the app
  ran. Root cause: every DB-backed API route was declared `async def`,
  so FastAPI ran it directly on the single-threaded event loop instead
  of a worker thread — each blocking SQLite call stalled the entire
  server for its duration, including every other open tab's poll
  request. With 5-6 pages independently polling every 2-5 seconds, this
  was enough to make the app feel unresponsive within minutes. Fixed by
  allowing the shared SQLite connection to be used across threads
  (guarded by a single lock held only around each individual query,
  never across an `await`) and converting the actual polling routes
  (queue/dashboard/history list & stats endpoints, and a handful of
  other pure-DB routes) to synchronous handlers, which FastAPI runs in
  a worker thread instead of the event loop.

## [0.10.5]

### Fixed
- `push_uploads_cron` was never installed on app startup — only the
  Settings page's save handler registered it, in-memory only, so any
  restart after saving silently dropped the job and queued uploads
  stopped being pushed on schedule.

## [0.10.4]

### Added
- A new cron for "Push queued uploads" (`push_uploads_cron`, default
  5:15 AM) — previously the only way to send translations sitting in
  "pending upload" to Bazarr was a manual click on the Jobs page, so
  turning on "Queue uploads" without remembering to push left work
  stuck indefinitely. Scheduled after the language check so a
  mismatched item is caught before its subtitle ever reaches Bazarr.
- The Jobs page's Language check card now shows its cron schedule and
  next run time, matching the other scheduled jobs — previously it had
  no visible schedule at all, even though the cron field already
  existed under the hood.
- The Dashboard's engine card now shows the actual active engine
  (name + model), how many configured engines are currently cooling
  down out of the total, and a link to any items queued for upload —
  replacing a stale "configure it elsewhere" placeholder left over
  from before multi-instance cascades existed.

### Changed
- `language_check_cron` now defaults to a real schedule (5:00 AM,
  after the nightly translation run) instead of being unset/manual-only.

### Fixed
- The History page's Events tab (and its live-toast polling, which
  fires every 2 seconds on any open page) read the ENTIRE server log
  file on every request — confirmed live: with the log grown to
  several megabytes, this made the tab intermittently hang. Both now
  only scan a bounded recent window of the file instead of the whole
  thing, regardless of how large the log grows.

## [0.10.3]

### Fixed
- A rate limit (429) hitting the SAME Gemini instance mid-bisection (see
  0.10.2's content-block handling) propagated uncaught and failed the
  whole item outright, discarding everything bisection had already
  recovered — confirmed live: a real item hit this after several
  rapid-fire bisection retries against one instance tripped its rate
  limit partway through. The bisection retry loop now treats a rate
  limit the same way it treats a content block: falls back through the
  same budget/floor logic instead of letting the item fail.

## [0.10.2]

### Added
- Gemini content-policy blocks (`PROHIBITED_CONTENT`/`SAFETY`) on a
  translation batch no longer fall the whole batch back to a weaker
  engine — the blocked batch is now bisected and retried against the
  SAME Gemini instance, isolating just the offending cues instead of
  handing a large chunk of otherwise-fine dialogue to a fallback engine.
  Only the smallest isolated chunk that still blocks falls back, and it
  now skips straight past any other configured Gemini instances (which
  would just trip the same filter again) to the first non-Gemini engine
  in the cascade. A per-item budget caps how many extra requests this
  can spend, so a heavily-flagged movie can't consume a
  disproportionate share of the daily Gemini quota — once exhausted,
  remaining blocked content falls back wholesale instead of continuing
  to bisect. Fallback content is also now re-chunked to the receiving
  engine's own configured batch size, instead of being sent at
  whatever size the original (usually larger) Gemini batch was.

### Fixed
- Run-event toast notifications (batch retry/fallback/failure messages)
  had no width cap or line-wrapping, so a long message rendered as one
  unbroken full-width line, and a burst of events (e.g. many batches
  failing in quick succession) stacked an unbounded number of these
  across the screen. Toasts now wrap within a fixed max width and are
  capped at 4 visible at once, with the oldest dismissed first.

## [0.10.1]

### Fixed
- The Engines page's drag handle still didn't work on phones even after
  0.10.0's Pointer Events rewrite — its actual touch target was only
  about 17px (a 15px glyph plus 2px padding), well under the ~44px
  minimum a fingertip can reliably hit, so most real-phone taps missed
  the handle and landed on the card's own expand-on-click area instead,
  never reaching the drag logic at all. Enlarged the handle's hit area
  with padding (offset by a matching negative margin so its visual
  position and the card's layout are unchanged).

## [0.10.0]

### Changed
- Rewrote the Engines page's cascade-reorder drag from native HTML5
  drag-and-drop to Pointer Events — the old approach is mouse-only with
  no touch equivalent at all, confirmed live as the reason dragging
  didn't work in the mobile PWA. The dragged card now tracks the
  pointer/finger directly and other cards animate out of the way live
  as it crosses their slot, instead of only reordering on drop.

## [0.9.13]

### Fixed
- The language check's sample-line filter used a character-count minimum
  (8 chars), which let short name/honorific lines like "(Kitagawa
  Marin) Gojo-kun?" through as "substantial" even though they carry
  almost no real language signal — confirmed live: "My Dress-Up
  Darling" 1x10 (ES and IT) both got flagged as Japanese despite being
  genuinely, fully translated, because their samples were mostly
  character names. Switched to a word-count minimum (4 words), biasing
  sampling toward real sentences over names/places.
- A completed item whose translated file had no real dialogue to sample
  (only the AI-disclaimer cue, itself excluded from sampling) — e.g.
  "Paperman", a 1-cue file — stayed 'unchecked' forever and got
  re-selected on every future language-check sweep with nothing to show
  for it. Such items are now auto-marked 'ok' instead, since there's no
  content left that could ever be wrong-language.

## [0.9.12]

### Changed
- Un-hid the "Pull model" button on the Engines page (hidden in 0.9.11)
  — it already had a "type a custom model name instead" toggle next to
  the dropdown for pulling a model not yet installed; it just wasn't
  obvious enough at a glance.

## [0.9.11]

### Fixed
- Restoring a backup taken on an older release left the live database on
  that old schema until the next restart, since nothing re-applied
  migrations — the very next call to a function touching a column added
  since would crash. Migrations are now re-applied immediately after
  every restore.
- Backup filenames could collide at second resolution — restore's own
  safety-snapshot-before-restoring step guaranteed a same-second
  collision on every restore that followed shortly after a backup,
  silently overwriting the very file about to be restored from before
  it was ever read. Bumped to millisecond resolution.

### Changed
- Hid the "Pull model" button on the Engines page for now — the
  model-name field's "type a custom model name instead" toggle wasn't
  discoverable. Pull a model directly on the Ollama host in the
  meantime.

## [0.9.10]

### Fixed
- Language-check and stale-audit resets could get silently deleted by
  the very next Bazarr poll — confirmed live: three flagged items
  vanished entirely, gone from the Queue AND from a fresh Bazarr pull.
  Both resets set an item back to pending so the next run retries it,
  but the routine "purge unsynced items" cleanup treats any pending item
  as safe to wipe, and Bazarr never re-reports a reset item as missing
  (the flagged-wrong or pre-existing file is still sitting in that slot).
  Reset items are now exempted from that purge until they actually
  complete again.

## [0.9.9]

### Fixed
- The 0.9.8 same-language guard checked existence only, not content, so
  it broke every language-check mismatch reset outright — a reset item
  went back to pending to get retranslated, but Bazarr still had the
  just-flagged-WRONG file in that slot, and the guard saw that file,
  concluded "already there," and silently marked the item done again
  without ever fixing it. Confirmed live: flagged items vanished from
  the Queue instead of reappearing as pending. Now checks the existing
  file's content for the Subtitlarr disclaimer before skipping — only a
  genuinely untouched file skips translation.

## [0.9.8]

### Added
- **Stale translation audit** (Jobs page) — checks every "done" item
  against Bazarr's CURRENT subtitle list (one cheap call per item, no
  LLM involved) and resets any with no real subtitle actually present
  for their target language back to pending. Confirmed live: 156 of 869
  done items on a real backup were stale — marked translated with no
  real subtitle on Bazarr for that language — while genuine gaps were
  correctly left untouched.

### Fixed
- Translation now checks immediately before starting whether Bazarr
  already has a real subtitle in the target language, and skips
  straight to done without spending an LLM call or uploading anything
  if so. Root-caused via the language check and a real NAS backup:
  confirmed items were ending up marked "done" with target_language set
  to a language Bazarr's wanted-list had misreported as missing at some
  earlier poll, even though Bazarr already had the real file the whole
  time (Stargate SG-1, Marshals, Fullmetal Alchemist, and others).
- Fixed CI failing on every push since the last release — the test
  suite's fake translation-provider stand-ins were missing the `ask()`
  method added alongside the Compare Engines tool, so every test that
  instantiated one failed outright.

## [0.9.7]

### Added
- **Daily automatic database backups** — snapshots the whole SQLite
  database to `/data/backups/` on a daily cron (on by default), keeping
  the last 20 and pruning older ones automatically. Uses sqlite3's own
  online backup API rather than a raw file copy, so it's safe to run
  concurrently with a live translation run or any other job. The only
  recovery path for a destructive mistake (clear-database has no undo)
  or a bad migration. Also runnable on demand from Settings.
- **Restore from a backup snapshot** — the Settings page now lists every
  available snapshot and can restore any of them into the live database
  in place (same backup API, run in reverse), with no app restart needed
  for the data itself. A safety snapshot of the pre-restore state is
  taken automatically first, so a restore is always itself undoable.
  Blocked while any job is active.

### Fixed
- The language check could hang forever if an entire batch skipped (no
  usable sample text, or the model's response omitted that line) — since
  a skipped item's status never changes, the same batch got re-selected
  and re-fetched every iteration with zero progress. Confirmed live: a
  NAS run repeatedly re-fetched the same 25 Bazarr subtitles thousands of
  times (2600+ skipped, 0 checked) with no exit. The sweep now stops as
  soon as one batch makes no progress at all, not only when a batch comes
  back smaller than requested.
- The sidebar's version label was hardcoded and had gone stale across
  several releases (still read v0.9.2) — corrected, and will be kept in
  sync with every future release going forward.

## [0.9.6]

### Added
- **Language check**: a batched audit of already-completed translations'
  ACTUAL output language against their target language — catches a
  well-formed, correctly-indexed translation that's simply still in the
  wrong language (confirmed live: gemini-3.5-flash-lite echoing English
  back for a Catalan target), which the existing structural checks can't
  detect. One LLM call covers many items per sweep (a short dialogue
  sample per item, not the whole file) against a dedicated, independently
  configurable check engine, to avoid burning a separate request per item
  against a large backlog. Triggered manually from the Jobs page (now
  sweeps the ENTIRE unchecked backlog per click instead of stopping after
  one batch of 25) or on its own optional cron (Settings page, blank by
  default). Blocked while a translation run is active, since the check's
  own engine call could otherwise compete with a live run for the same
  instance's rate-limit window.
- A confirmed mismatch resets the item to `pending` for retranslation
  (discarding any locally-queued file first) and logs a permanent record
  to a new **Language Mismatches** tab on the History page — showing
  show/movie, episode, expected vs. detected language, and whether the
  wrong-language file had already been pushed to Bazarr — so that trail
  isn't lost once the item is retranslated and its own status resets.

### Fixed
- The language check's sampling could false-positive on two unrelated,
  structural parts of a file that were never real dialogue in the first
  place: fansub-style staff-credits rolls (multiple cues sharing the
  exact same timestamp, e.g. "Translation Consultant" / "Visual
  Typesettings") and opening-song lyrics left in romanized Japanese by
  design (a karaoke convention, not a translation failure). Both cluster
  at the very start/end of an episode, so the sample is now taken from
  the middle third of the file's cues instead of scanning from the top —
  verified against real flagged episodes ("One Outs", "Big Windup!")
  that no longer false-positive after the fix.
- A weak local model was found to occasionally echo the literal
  `<translated text>` placeholder from the system prompt's own format
  description back as part of its output, prefixing otherwise-correct
  translated lines with that literal string instead of substituting real
  content — the same class of bug as the earlier `<index>` tag leak, now
  stripped the same way during reassembly.

## [0.9.5]

### Added
- New **Compare Engines** tool (linked from the Engines page footer) —
  translates the same source subtitle with two engine instances (or one
  engine against an uploaded reference translation) and shows a git-style
  side-by-side diff, per-side timing/query-count/avg-seconds-per-cue
  stats, and a hover tooltip on each row showing what the original source
  line said. Source can be picked from Bazarr's FULL episode/movie
  library (not just Subtitlarr's own narrower "wanted" queue) or uploaded
  directly as a raw `.srt`. Runs sequentially or in parallel (with a
  warning if both engines share the same base URL), and never touches the
  real queue, `items`/`item_run_log`, or Bazarr uploads — output is
  cached under its own scratch subfolder, cleared on restart like the
  existing prefetch cache. Per-side overrides for the Catalan
  "Vegeta insults" toggle and temperature, independent of each instance's
  saved config, so the tool can actually show what either setting
  changes.
- **Temperature is now a configurable per-engine-instance setting**
  (0.0–2.0, default 0.2) across all six providers — previously unset
  entirely, silently defaulting to whatever each API's own default is
  (typically ~1.0, tuned for general chat/creative use, not literal
  format-strict subtitle translation). Validated both client-side (hard
  clamp on blur) and server-side (a request outside the range Gemini's
  own API documents — confirmed live: it rejects >2.0 with "temperature
  must be in the range [0.0, 2.0]" — is rejected with a clear 422 before
  ever reaching a provider).

### Changed
- Strengthened the system prompt's anti-merge instruction: models were
  observed occasionally combining two consecutive cues that read as one
  continuous sentence into a single output block despite the existing
  "do not merge" wording — the instruction now explicitly names this
  exact temptation and requires one output block per input index, always.

## [0.9.4]

### Added
- The two Bazarr sync jobs (wanted-list sync, source prefetch) and the
  upload push now have durable history — a new `job_events` table records
  every start/finish, cron-fired or manually triggered from the Jobs
  page, with status and a short result summary. Previously these had no
  persisted record at all; only an ephemeral in-memory status shown live
  on the Jobs page while running, gone the moment it finished or the page
  was reloaded. Surfaced as a new "Jobs" tab on the History page
  (`GET /api/history/jobs`), alongside the existing Runs/Events/Stats
  tabs. Translation runs are unaffected — they already had a durable
  record via `run_history`/`item_run_log`.
- The Engines page's llama.cpp instances now get a model picker, same as
  Ollama's — `GET /api/config/engines/llamacpp/models` reads the
  server's `/v1/models` and offers it as a dropdown on the Model field
  (falls back to free text if the list is empty/unreachable, or via the
  "type a custom model name instead" link). For a plain single-model
  `llama-server` this will only ever show the one loaded model; a
  multi-model router/proxy in front (e.g. llama-swap) shows everything
  it aggregates.

### Changed
- Default cron schedule for the three daily jobs is now staggered so
  wanted-list sync and source prefetch both land before the translation
  run starts, instead of all three firing around 9:40am independent of
  each other: `sync_media_cron` 3:00am, `sync_subs_cron` 3:05am,
  `schedule_cron` (translation run) 3:10am.

### Fixed
- Dashboard's "Wanted" stat tile was labeled "Wanted (Bazarr)", implying
  it matches Bazarr's own Wanted count exactly — it doesn't. Subtitlarr
  counts one row per (item, missing target language) pair, while
  Bazarr's Wanted screen counts one row per episode/movie regardless of
  how many languages are missing, so the two numbers diverge (roughly by
  a factor of however many target languages you configure). Relabeled to
  "Wanted (language-pairs)" so it's not read as directly comparable.
- A translation that failed alignment/integrity checks (e.g. "only
  recovered N/M cues") showed no detail anywhere in the UI — the raw LLM
  response that caused the failure was already being logged to the
  server log file, but never reached `error_detail`, the field the
  Queue/History "click for full error" modal reads.
  `TranslationAlignmentError` now carries that raw response through to
  the same place every other provider error's detail already shows up.
- `llamacpp_provider.py` only caught `httpx.TimeoutException`/
  `ConnectError` as retryable — a dropped connection mid-response
  (`httpx.ReadError`, seen live against a remote instance) propagated as
  a raw, unhandled exception with an empty message, showing as a blank
  failure with no explanation. Now caught alongside the others as a
  retryable `ProviderRateLimitedError`, with a fallback to the
  exception's class name whenever `str(exc)` itself is empty (which
  `httpcore` errors like this commonly are).

## [0.9.3]

### Added
- Subtitlarr is now installable as a PWA — `manifest.json`, `theme-color`/
  `apple-touch-icon` tags, and a service worker (`app/static/js/sw.js`)
  wired into `base.html`. The service worker is intentionally a bare
  passthrough (installability only, no caching): every page already busts
  its own JS/CSS on each server restart via `asset_version`, and the
  dashboard's actual data (queue, stats) is meaningless without a live
  connection anyway, so caching would only risk serving stale assets or a
  frozen queue view. Also added the `apple-mobile-web-app-capable`/
  `-title`/`-status-bar-style` and `mobile-web-app-capable` meta tags
  (missing these is why "Add to Home Screen" opens inside Safari's
  browser chrome instead of standalone), and rasterized `icon.svg` into
  real 192×192/512×512 PNGs (`app/static/icons/`) with both `any` and
  `maskable` purpose entries in the manifest — an SVG-only icon is a
  known flaky spot for some Chrome/Android install-criteria checks.

### Fixed
- **Wanted/translatable/no-source stats could drift permanently out of
  sync with Bazarr and never recover.** Every poll only ever upserted
  items and flipped resolved ones to `done` — nothing ever deleted a
  stale row, so `wanted` was really "every item ever seen," not "every
  item Bazarr currently wants." A transient spike (e.g. toggling
  Bazarr's "treat bundled subtitles as downloaded" setting) permanently
  inflated the count with no way back short of a full "Clear database."
  Each poll now purges every item that isn't `done`/
  `translated_pending_upload` before re-syncing, so wanted/translatable/
  no-source are rebuilt fresh from Bazarr's current wanted list on every
  sync; only the translated total persists across polls.

- The running web app itself had no favicon — `docs/assets/icon.svg` (the
  public site's icon) was never wired into `app/templates/base.html`.
  Copied to `app/static/icon.svg` and linked so the app's own browser tab
  now shows it too.

## [0.9.2]

### Fixed
- **Bulk-running the Queue page's "Pending upload" filter did nothing** —
  `translated_pending_upload` (an item that finished translating but
  hasn't been pushed to Bazarr yet) was missing from the set of re-
  runnable statuses, even though the Queue page's own "Pending upload"
  status filter is a real, selectable option and treats that status the
  same as "Done" everywhere else. Filtering to it and clicking "Run all N
  matching" silently returned zero items instead of re-running them.

## [0.9.1]

### Added
- The AI-translation disclaimer cue prepended to every subtitle is now
  itself translated into the target language instead of always being in
  English — e.g. a Spanish subtitle gets a Spanish disclaimer, not an
  English one at the top of a Spanish file. Covers all ~187 languages
  Bazarr recognizes (`app/subtitles/disclaimer_translations.json`,
  generated once via Gemini, committed as a static file — no extra AI
  call at translation time). The template fills in the actual source/
  target language names (e.g. "Subtitlarr used AI to translate this from
  English into Spanish..."); falls back to the English template for any
  language code not in the file.

## [0.9.0]

### Fixed
- **Queued-upload subtitle files were stored in the container's ephemeral
  temp filesystem, not the persistent `/data` volume** — a container
  restart while items sat as "translated_pending_upload" (the whole point
  of `queue_uploads_enabled`, letting a run finish and defer the Bazarr
  push/disk-wake to later) silently wiped every queued translation.
  "Push queued uploads" then failed for all of them, since the DB still
  thought they were queued but the actual translated content was gone.
  The queue directory now lives at `/data/upload-queue`, alongside the
  SQLite DB, and survives restarts.
- A push against an item whose queued file is genuinely missing (e.g.
  ones queued before this fix) is unrecoverable by retrying — the
  translated text is gone. Those items are now reset to `pending` instead
  of being left permanently stuck in `translated_pending_upload`, so the
  next translation run regenerates them. The Jobs page's push-result line
  now reports this as "reset N for re-translation" instead of lumping it
  into "failed".

## [0.8.8]

### Added
- Language names used in LLM translation prompts now prefer Bazarr's own
  `GET /api/system/languages` list — fetched at startup and again whenever
  the Bazarr connection is saved, best-effort. This correctly covers
  Bazarr-specific non-standard codes (e.g. `pb` for Brazilian Portuguese,
  `ea` for Latin American Spanish) that ISO 639-1 doesn't define, without
  hardcoding guesses at those codes' meanings. Falls back to the bare
  uppercased code, same as any unrecognized code, until a Bazarr
  connection has been configured and reached at least once.

## [0.8.7]

### Added
- **Mobile/narrow-viewport layout**, across most pages — confirmed live
  on a real phone via DevTools:
  - Dashboard's stat-card grid, page header, Current-run title/Stop-
    button row, and Rate/Failed/ETA row now wrap or drop to fewer
    columns at real phone widths instead of squeezing 4 cards or a
    fixed-width row into ~375-430px.
  - Mobile's responsive `.stats`/`.shell`/`main`/`.grid-2` overrides
    were living in `base.css`, which loads BEFORE `components.css` in
    `base.html` — with equal selector specificity, the later-loading
    stylesheet always wins regardless of which file's media query
    actually matched, so `components.css`'s unconditional 4-column
    `.stats` rule silently beat every mobile override at every width.
    Moved into `components.css` instead, alongside the sidebar's
    existing same-reasoning fix.
  - `.shell`'s `min-height: 100vh` (needed on desktop) left a large
    empty gap between the mobile top bar and page content on short
    pages — confirmed via DevTools that `main`'s own box was stretched
    far taller than its content, a side effect of CSS Grid's default
    row-stretch behavior once `.shell` collapses to a single column.
  - The mobile top bar is now `position: sticky` (was `static` —
    scrolled away with the page).
  - Any table wrapped in `.table-scroll` (Queue, History, Events) now
    actually scrolls horizontally instead of squeezing every column to
    fit and wrapping cell text mid-word — `table` needed `width:
    max-content`, not `width: 100%`/`min-width: 100%`, since
    `table-layout: auto` still shrinks columns to fit a percentage-based
    width before ever considering real overflow.
  - Engines page: each cascade row's name/badges/status/expand-arrow no
    longer squeeze onto one unbreakable line — badges wrap as whole
    units (previously wrapped mid-word, e.g. "recommend/ed"), and the
    drag handle sits at a predictable position by the instance name
    instead of centering against the row's full (and inconsistent)
    wrapped height.
  - History's collapsed run cards: a long dynamically-built engine-
    summary badge (e.g. "Gemini Main gemini-3.1-flash-lite (+1 via
    Gemini Secondary gemini-3.1-flash-lite)") overflowed underneath the
    files/ok/failed stats instead of wrapping, visually overlapping
    them — now wraps normally, and the stats block drops to its own row
    below the title when there isn't room for both on one line.

## [0.8.6]

### Changed
- **Stopping a run now interrupts an item mid-translation, not just
  between items.** Previously, clicking Stop only took effect once the
  currently in-flight item finished ALL of its batches — a large
  multi-batch item could keep running for minutes after Stop was
  clicked. `_translate_batches()` now takes a `cancel_check` callable,
  polled before every batch (sequential engines) or before every window
  of batches (concurrent engines — a window already in flight via
  `asyncio.gather()` can't be interrupted mid-window, only between
  them). A new `RunCancelledError` marks the interrupted item as
  `failed` with a clear "cancelled" message — a partial translation is
  never uploaded.

### Fixed
- **`.srt`-only source subtitle filtering**: `app/subtitles/srt_io.py`'s
  parser only understands `.srt` structure, but `build_source_map()`
  previously accepted any subtitle path Bazarr returned regardless of
  extension. Confirmed live: Bazarr's own `/api/subtitles/contents`
  endpoint 500'd trying to serve an `.ass` file's content. Non-`.srt`
  source candidates (`.ass`, `.ssa`, `.vtt`, `.sub`, etc.) are now
  filtered out before ever being attempted as a translation source,
  falling back to another available language's `.srt` track if one
  exists instead of failing the item outright.

## [0.8.5]

### Fixed
- **Queue page**: the Language column (`EN → ES`) had no `white-space:
  nowrap`, so once the row's available width got squeezed by the Error
  column's own wrap fix (0.8.4), the arrow/target-language span could
  end up wrapped onto its own line. New `.lang-cell` class keeps the
  whole language pair on one line.

### Added
- A public docs/landing site under `docs/` (index, install, engine
  setup, features with real screenshots, and an auto-generated
  changelog page via `docs/assets/build_changelog.py`), plus a
  `docs-pages.yml` GitHub Actions workflow to deploy it to GitHub Pages
  on every push touching `docs/`. Not yet live — GitHub Pages requires
  the repo to be public first, and Pages itself has no private option
  on the Free plan, so this stays dormant until that's a deliberate
  choice.

## [0.8.4]

### Added
- **Regional language variants**, replacing the old single European-Spanish
  toggle: Spanish (Spain / Mexican / Argentine / generic Latin American),
  Portuguese (Portugal / Brazil), English (American / British), French
  (France / Québécois / Belgian / Swiss), and Chinese (Simplified/Mainland
  / Traditional/Taiwan-HK) each get their own dropdown on the Language
  Rules page, defaulting to that language's own "home" standard except
  English (defaults to American, the more commonly expected target).
  `app/providers/prompts.py`'s `LANGUAGE_VARIANTS`/
  `DEFAULT_LANGUAGE_VARIANTS` registry replaces the old
  `european_spanish` bool everywhere it was threaded through (every
  provider's `translate()`, the whole translator.py cascade/retry chain,
  `/api/config/languages`) — persisted as a single `language_variants`
  dict (`{"es": "es-MX", ...}`) instead of one boolean.
- Unraid template (`unraid/subtitlarr.xml`) `ExtraParams` now defaults to
  `--memory=2g --memory-swap=2g --restart=unless-stopped --log-opt
  max-size=10m --log-opt max-file=3` — a sensible memory ceiling (with
  swap disabled beyond it) and bounded Docker log file growth for a
  long-running background service, instead of shipping with no limits at
  all.

### Fixed
- **History and Queue pages**: a long, space-free error message (e.g. a
  URL-ish string) had nowhere to wrap under `.error-cell`'s inherited
  `white-space: nowrap` with no scroll room, so the browser fell back to
  wrapping it one character per line. Capped with `max-width` +
  `overflow-wrap: break-word` instead.
- **History page**: the expanded run table's `re-run`/`events` action
  columns had the same one-character-per-line wrap once the Error
  column's fix above made more of the table's width contended — fixed
  with `white-space: nowrap` on `.row-action`.
- **History page**: a stray bottom border rendered under the Runs-tab sort
  chips and the Events-tab filter row, left over from `.queue-toolbar`'s
  border-to-table-below styling being reused in a context with no table
  directly beneath it in the same panel.
- **Jobs, Settings, Language Rules, Bazarr Connection pages**: all four
  used `.engine-card`, a class with no background of its own (originally
  meant only as a row inside the Engines page's `.engine-cascade`
  container) — this rendered as a visibly different, unstyled background
  compared to every other page's `.panel`-based cards. Converted to
  `.panel` + a new `.panel-body` class (plain padding, no background,
  unlike `.engine-config`'s inset-expansion look). Language Rules'
  Regional Variants section also gained proper `.field`/`select` styling
  (previously a bare unstyled `<select>`) and now renders as its own
  separate card rather than crammed into the same box as source-language
  priority.
- `.engine-config` (the Engines page's per-instance config-reveal panel)
  changed from a solid `--surface-2` fill to a `--surface-2`-colored
  outline instead.

## [0.8.3]

### Changed
- **Default internal container port changed from 8000 to 7777**, and the
  Unraid template's host-side default now matches it exactly (`7777:7777`
  instead of `7777:8000`). Root cause: Unraid's built-in Tailscale
  integration auto-configures `tailscale serve` to proxy to the
  **host-mapped** port number, not the container's actual internal port —
  a `7777:8000` mapping (custom LAN port, default internal port) left
  Serve pointed at `localhost:7777` inside the container, where nothing
  was listening, so the Tailscale hostname URL silently failed while
  direct `:8000` access still worked. Keeping host and container ports
  identical is what makes Unraid's Tailscale hook target the right port
  automatically, matching how other Unraid-common images (e.g. Immich)
  keep host/container ports matched for exactly this reason.
- `.env.example`'s `PORT` value, `docker-compose.yml`'s port mapping, and
  `app/config.py`'s `port` default all updated to `7777` to match.

## [0.8.2]

### Fixed
- **Container failed to start on Unraid** (`sqlite3.OperationalError: unable
  to open database file`, plus "Could not open /data/subtitlarr.log for
  writing"): the image ran as a fixed non-root uid (1000) baked in at build
  time, but a bind-mounted host `/data` folder's actual ownership comes
  from the HOST, not the image — Unraid's default `nobody:users` (99:100,
  or often root-owned freshly-created appdata folders) didn't match, so
  the container had no write access to its own data directory at all.
  Fixed with a `PUID`/`PGID` entrypoint (`docker-entrypoint.sh`), the same
  pattern LinuxServer.io images use: the container now starts as root,
  `chown`s `/data` to the requested `PUID:PGID` (defaults `1000:1000`,
  Unraid template defaults `99:100`), then drops to that user via `gosu`
  before ever running the app — the app process itself is still never
  root. `docker-compose.yml` and `.env.example` also gained `PUID`/`PGID`.

### Changed
- Unraid template (`unraid/subtitlarr.xml`) trimmed down to only the two
  fields that genuinely can't be set from the web UI — **WebUI Port** and
  **Data** path (plus the new PUID/PGID) — since every other setting
  (Bazarr connection, scheduling, limits, log level) is fully editable
  from the Settings/Bazarr Connection pages after first start and was
  just duplicating the UI in the container form, with real risk of
  drifting out of sync with the app's actual defaults (as the sync-cron
  fields already had).
- Unraid template's default WebUI port changed to `7777` (host-side
  mapping only — the app always listens on `8000` inside the container).
- Bazarr Base URL/API Key are no longer marked required in the Unraid
  form — they can be set from the Bazarr Connection page after first
  start instead, same as every other setting.

## [0.8.1]

### Added
- **Per-item model tracking**: every `TranslationProvider` now exposes its
  real `model` string (e.g. `gemini-3.5-flash-lite`), separate from the
  instance's display `name`. Threaded through the whole translate/retry/
  cascade chain and persisted as `items.model_used` /
  `item_run_log.model_used` (new migration `0009_add_model_used.sql`) —
  distinct from `engine_used` (the instance name), since two instances can
  share a model, or the same instance name can be repointed at a different
  model over time.
- **Model filter + column on the Queue page**: on the **Done** and
  **Pending upload** tabs specifically (where the existing Error column is
  always empty), the column is replaced with **Model**, and a row of
  filter chips (populated from `GET /api/queue/models`, the distinct
  `model_used` values actually seen) lets you isolate everything a
  specific model translated — e.g. everything that fell back to a weaker
  model — and bulk re-run just those via the existing "Run all N
  matching" action, now with a `model` param wired through
  `GET/POST /api/queue`, `/matching-count`, and `/run-filtered`. The Error
  column and its click-to-expand full-error modal are unchanged on every
  other tab.
- `README.md`: **Recommended cascade** section documents stacking 2
  Gemini models × 2 Google accounts for 2000 requests/day, plus a
  quality-first alternative that skips the weaker fallback model. New
  `docs/api-keys-setup.md` walks through getting Gemini/NVIDIA keys and
  the exact per-engine batch token budgets confirmed to work
  (`gemini-3.5-flash-lite`/`gemini-3.1-flash-lite`: 4000, NVIDIA
  DeepSeek V4 Flash: 700, Ollama `gemma3:4b`: 400), including a table
  mirroring the actual Translation Engine page cascade order.
- `.github/workflows/ci.yml` (pytest on push/PR) and
  `docker-release.yml` (build + push to GHCR on `vX.Y.Z` tags, matching
  the existing tag convention) — the project now has CI and an automated
  Docker release pipeline for the first time.

### Changed
- README, `.env.example`, `docker-compose.yml`, and the Unraid template
  (`unraid/subtitlarr.xml`) rewritten to drop the old `ACTIVE_ENGINE`/
  `FALLBACK_ENGINE`/per-provider-type env vars removed in 0.8.0's cascade
  rewrite (they'd gone stale, still describing the pre-cascade setup) and
  point at the Translation Engine page and the real published
  `ghcr.io/gerardumbert/subtitlarr` image instead of a placeholder
  username.

### Removed
- `plans/` and `TODO.md` are no longer tracked in git (internal working
  docs with no value to someone pulling the published image) — gitignored
  going forward, still present locally.

## [0.8.0]

### Added
- **Multiple engine instances with an ordered fallback cascade**, replacing
  the old single `active_engine`/`fallback_engine` model. Any number of
  independently-configured, individually-named instances (e.g. two
  separate Gemini API keys) can now be added, reordered by drag-and-drop
  on the Engines page, and enabled/disabled — a translation tries each
  enabled instance top-to-bottom until one succeeds. A **separator** row
  can be inserted anywhere in the list to stop the cascade at that point
  (e.g. "no fallback at all" = a separator right under the first
  instance); everything below a separator is excluded from the fallback
  walk regardless of its own enabled state.
- **Automatic 24h rate-limit cooldown per instance**: 3 consecutive
  `ProviderRateLimitedError`s (429s, timeouts, transient 5xx) against the
  same instance mark it rate-limited for 24 hours, and the cascade
  builder skips it without a live round-trip. A successful manual "Test
  connection" clears the cooldown early. Deliberately NOT a usage/quota
  meter — no RPD/TPM counters, no per-provider reset-timezone tracking,
  just a blunt "this looked dead, leave it alone for a while" signal (see
  `plans/multiple-engine-instances-cascade.md` for why the original
  usage-tracking design was dropped in favor of this simpler mechanism).
- New `app/db/engine_instances_repo.py` (CRUD + cascade-building +
  rate-limit-cooldown queries) and `app/api/engine_instances.py`
  (`GET/POST /api/config/engine-instances`, `PUT`/`DELETE .../{id}`,
  `POST .../reorder`, `POST .../{id}/test`) — replaces the old
  `active_engine`/`fallback_engine` Settings fields and the per-provider-
  type config fields (`gemini_api_key`, `nvidia_batch_token_budget`,
  etc.), which are all removed. `app/providers/registry.py`'s `_build()`
  is now `build_provider(provider_type, config_dict, instance_name=...)`,
  reading from an instance's own `config_json` instead of global
  `Settings` fields; `TranslationProvider.name` is now a per-instance
  display name (settable at construction) distinct from the fixed
  `provider_type` used for concurrency/behavior decisions.
- `app/engine/translator.py`'s three near-identical retry/fallback
  `except` blocks (rate-limited, content-blocked, unreliable-response)
  are now one shared `_try_cascade()` helper that walks an ordered
  `cascade: list[TranslationProvider]` instead of a fixed `active_provider`/
  `fallback_provider` pair — same retry-once-then-fallback behavior,
  generalized to any number of fallback instances.
- The Engines page is now a **reorderable list of instance cards**
  (drag-and-drop, browser-native `draggable`) instead of one radio button
  per provider type — each card shows a rate-limit status badge, and an
  "+ Add engine" menu creates a new instance of any provider type (or a
  separator) at the end of the cascade.
- **The engine cascade is now rebuilt fresh for every item in a run**,
  not once at run start — confirmed live this was necessary: after an
  instance tripped its rate-limit cooldown mid-run, every subsequent
  item was still trying it first and paying for a guaranteed-to-fail
  request plus the retry wait before falling back, because the cascade
  snapshot taken at the start of the run never noticed the trip.
- **Stop button** for an in-progress run (Dashboard's Current Run panel)
  — stops after the in-flight item finishes (never mid-item), leaving
  remaining items untouched (`pending`/`queued`, not marked failed)
  rather than requiring a full server restart to interrupt a run.
- **Ollama's reload-on-failure (force-unload + retry once) now covers
  any server-responded-but-stuck/errored failure** — a watchdog timeout,
  an httpx-level timeout, or a 5xx response — not just watchdog timeouts
  as before. A `ConnectError` (Ollama unreachable) still skips reload
  and fails immediately, since there's no loaded model state to clear if
  the process was never reached in the first place. llama.cpp
  intentionally has no equivalent (no reload/restart endpoint exists).
- **"Clear all rate limits" job** (Jobs page, manual-only, no cron) —
  immediately un-flags every engine instance currently in its 24h
  rate-limit cooldown. For when a trip turns out to be a false positive
  rather than genuine exhaustion (see the burst-debounce fix below) or
  the underlying issue's already fixed, without waiting per-instance for
  a Test Connection or the full 24h.
- **Gemini 429 responses now log their full response body**, not just
  the bare status code — needed to actually diagnose a live session
  where the account's AI Studio dashboard showed RPM/TPM/RPD headroom
  while the API kept returning real 429s (most likely the dashboard's
  "last hour" view scoping to requests within that hour rather than
  cumulative usage against the daily cap, not a bug in this app —
  investigation deferred to a fresh-quota test).

### Fixed
- **Engines page**: dragging a card no longer hijacked text selection
  inside its input fields (the whole card was `draggable`; now only its
  ⠿ handle is), the "+ Add engine" dropdown menu was invisible (clipped
  by its parent's `overflow: hidden`), and a card dragged without moving
  stayed stuck at reduced opacity.
- **A healthy engine could trip its 24h rate-limit cooldown from a single
  burst, not sustained exhaustion.** Confirmed live: a Gemini account
  with plenty of RPM/TPM/RPD headroom (per its own AI Studio dashboard)
  still got flagged, because several batches fired concurrently
  (`concurrent_batch_window`) all 429'd within milliseconds of each
  other on a short burst limit distinct from the rolling per-minute
  average, and each one independently counted as its own strike —
  turning one burst event into 3 "consecutive" failures. Failures within
  5 seconds of each other (`BURST_DEBOUNCE_SECONDS`) now collapse into a
  single strike; only failures spaced further apart advance the counter.
  New `engine_instances.last_failure_at` column tracks this
  independently of `updated_at`, which is also touched by unrelated
  writes (a name/config edit) that must never be mistaken for a recent
  failure.

### Removed
- `active_engine`/`fallback_engine` and all per-provider-type Settings
  fields (`ollama_base_url`, `gemini_api_key`, `nvidia_batch_token_budget`,
  etc.) — engine configuration lives entirely in the `engine_instances`
  DB table now. No migration path from the old settings was written
  (pre-release software, no installs to preserve) — a fresh install
  starts with an empty engine list and instances are added through the
  Engines page.

## [0.7.0]

### Added
- **Clickable column-header sorting** on Queue (Title/Language/Status/
  Updated) and History's Runs (sort chips for Started/Duration/Files/
  Failed) and Events (Time/Item/Engine/Type) tables — server-side and
  paginated, not a client-side re-sort of whatever page happens to be
  loaded. Column/direction are validated against a per-table allowlist
  before ever reaching SQL.
- **Optional API key for llama.cpp** (Engines page, blank by default):
  llama.cpp's own server has no built-in auth, but a remote instance
  sitting behind a reverse proxy/gateway can enforce its own — confirmed
  live with a friend's llama.cpp instance exposed over a Tailscale
  Funnel, gated by a bearer token in front of it. Sent as
  `Authorization: Bearer <key>` on every request when set; left blank,
  no Authorization header is sent at all, matching llama.cpp's default
  unauthenticated behavior. (An equivalent feature was first built and
  then reverted for Ollama earlier in this same work, after the actual
  remote instance turned out to be llama.cpp, not Ollama.)
- **History page now has three tabs: Runs, Events, Stats.** Runs is the
  existing run-by-run breakdown (now with a "re-run" button — see below).
  Events is a searchable feed of individual translator log lines
  (per-batch send/response, rate-limit retries, content-block fallbacks,
  Ollama watchdog restarts, item failures), filterable by item id, event
  type, or engine, with a "view events" link from each run's expanded
  item row so a specific item's whole request history can be inspected.
  Stats shows items per target language, queue status totals, per-engine
  fail ratio, per-engine p50/p90 response time, and fallback counts
  (e.g. "gemini → ollama: 4"), with a 7-day/30-day/all-time range filter.
- **New `app/engine/log_events.py`** parses the app's own log file into
  structured events via a small pattern table (one regex per known log
  message shape) rather than free-text search — the same "map of known
  values" approach already used for provider error explanations.
  **New `app/engine/stats.py`** computes the Stats tab's aggregates:
  item/status counts from the DB, response-time percentiles and fallback
  counts from the parsed log (`item_run_log` only ever stores one
  terminal timestamp per attempt, not individual call durations or which
  engine a fallback landed on).
- **A real rotating log file** (`RotatingFileHandler`, 5MB × 3 backups,
  alongside the SQLite DB in the same persistent volume). Previously the
  app only logged to stdout — in this dev session a log file existed
  purely as a side effect of how the server happened to be launched
  (`nohup ... > file.log`), which would not exist at all under a normal
  Docker/Unraid deployment where stdout goes to `docker logs`. The
  Events tab needs a real, persistent, bounded file in every deployment.
- **"Re-run" button on the History page's expanded run view**, mirroring
  the Queue page's per-item run action — History was previously
  read-only, so a failed item found while reviewing a past run couldn't
  be retried without navigating away to the Queue page and re-finding it
  there.
- **Collapsible sidebar.** A toggle button collapses the nav down to an
  icon rail (plain Unicode glyphs — no icon library added) and persists
  the collapsed/expanded state in `localStorage`, restored before first
  paint so there's no flash of the wrong layout on reload. Icons use
  distinct glyphs per page (Jobs: ▶, Settings: ⚙, etc. — an early pass
  had these backwards).

### Fixed
- **Repetition-loop failures never triggered fallback.** A degenerate
  response (10+ consecutive cues with identical translated content) is
  caught by `reassemble()` AFTER `translate()` already returned
  successfully — so it fell entirely outside the
  `ProviderRateLimitedError`/`ProviderContentBlockedError` fallback
  handling, which only wraps the `translate()` call itself. Confirmed
  live: several items failed outright on Gemini repetition loops with
  Ollama configured as fallback but never attempted. Now retries once
  against the fallback provider (keyed by engine name, so it can't bounce
  back to the provider that just produced the bad output).
- **`rate_per_min`/ETA on the current-run panel was a whole-run
  cumulative average**, not a current rate — a single slow item early in
  a long run (a 300s watchdog timeout, a content-block-then-fallback
  chain) permanently dragged the displayed rate down for the rest of the
  run even after throughput fully recovered. Now uses a rolling window
  of the last 20 completions.
- **Stats tab showed test-fixture "engines" (`echo`, `fake`,
  `fake-failing`) alongside real ones, with nonsense response-time
  percentiles.** Root cause: `app.main`'s import-time `configure_logging()`
  wrote to the SAME log file (`data/subtitlarr.log`) that both the live
  server and every local `pytest` run share, so every test run's fake
  translate() calls were appended into production's own event log.
  `configure_logging()` now detects pytest (`PYTEST_CURRENT_TEST`/
  `PYTEST_VERSION` env vars) and skips the file handler entirely in that
  case. Also hardened `stats.py`'s duration calculation to only count
  "response" events for items that ultimately succeeded (`item_run_log`
  status `done`) — a fast reply that was later rejected (content-blocked,
  alignment failure) isn't a representative "this engine answers in Xs"
  data point. The pre-existing polluted log was rotated out to a backup
  file so the Events/Stats views start clean.
- **Models softened profanity instead of translating it directly** —
  confirmed live comparing the same source against llamacpp and ollama:
  a repeated "fuck" translated to euphemistic "besaría" (would kiss)
  instead of the real Spanish equivalent. The system prompt now
  explicitly instructs faithful, uncensored translation of profanity and
  vulgar language, matching the source's intensity rather than
  substituting a milder alternative. When Catalan's Vegeta-insults addon
  is also active, its instruction to adapt rather than translate
  literally now explicitly overrides this rule, instead of the two
  competing silently based on prompt ordering alone.
- **Main content area didn't adapt to narrower viewports.** `main` had a
  fixed `width: 1180px` (not `max-width`) inside a bare `1fr` grid track
  — a bare `1fr` track's implicit min-width is `auto`, not 0, so the
  column couldn't shrink below that fixed width regardless of available
  space. Combined with `body { overflow-x: hidden }`, content just
  clipped instead of reflowing or scrolling. Fixed via `max-width` +
  `minmax(0, 1fr)` grid tracks, plus defensive `overflow-wrap: anywhere`
  on text containers.
- **Sidebar stretched taller than the viewport on long pages**, scrolling
  away with the page instead of staying pinned — it had no height
  constraint of its own, so it filled `.shell`'s grid row instead of the
  actual screen. Fixed with `position: sticky; top: 0; height: 100vh`
  (with a mobile-breakpoint override, since below 980px the sidebar
  becomes a horizontal top bar instead of a side column).
- **Events tab toolbar was misaligned, and its engine filter required an
  exact match.** Added `align-items: center` to the wrapping toolbar;
  engine filtering is now a case-insensitive substring match against
  both the primary and fallback engine, not an exact match.

## [0.6.0]

### Added
- **llama.cpp translation engine** (Engines page): a new LOCAL provider
  option alongside Ollama, reached via llama.cpp's own built-in HTTP
  server (github.com/ggml-org/llama.cpp) — a separate local runtime from
  Ollama, not another name for it. OpenAI-compatible request format like
  the cloud providers, but treated operationally like Ollama: no API key,
  no rate limits, no windowed concurrency, its own watchdog-timeout-and-
  retry pattern. No web UI and no model-switching endpoint — the server
  is started with one fixed model already loaded via its own CLI flags,
  so there's no model field or pull button on this page.
- **"European Spanish, not Latin American" toggle** (Language Rules page,
  **enabled by default**): the bare "Spanish (es)" language code is
  ambiguous between European (Castilian/Peninsular) and Latin American
  Spanish, and a real translation confirmed live defaulted to Latin
  American colloquial phrasing ("¿Qué anduvo Missy ahora?") with no way
  to have requested otherwise. Threaded through every provider's
  `translate()` and read live per-item from Language Rules' saved config,
  same pattern as the existing Catalan Vegeta-insults toggle — but
  opt-out instead of opt-in.
- **Click-to-expand full error detail** on the Queue and History pages:
  a failed item's error cell is now clickable, opening a modal with the
  complete underlying error (e.g. a provider's full raw JSON response),
  not just the short summary already shown in the table. New
  `error_detail` column on both `items` and `item_run_log`
  (`ProviderError.raw_detail`), separate from the short human-readable
  `error_message` so a long raw response never bloats the table itself.
- **Content-policy blocks now trigger automatic fallback.** A new
  `ProviderContentBlockedError` (Gemini's `PROHIBITED_CONTENT`/`SAFETY`
  block reasons, mapped to human-readable explanations instead of an
  opaque `KeyError`) is fallback-eligible — unlike a generic
  `ProviderError`, which the runner never retried or fell back on at
  all. Confirmed live: a real batch failed outright on Gemini with a
  fallback engine configured but never even attempted, since content
  blocks weren't a recognized retryable/fallback case. No same-provider
  retry step (pointless — the content won't stop tripping the same
  filter), goes straight to the fallback provider if one is configured.
- **Explicit "sending" log line before every translate() call.** Both
  httpx's own request logging and the existing completion-timing log
  only fire AFTER a response comes back, so there was no way to confirm
  "is this request actually in flight" from the log alone — confirmed
  live, a real stuck-looking request required inspecting live TCP
  connections (`Get-NetTCPConnection`) to confirm it had genuinely
  reached the provider's servers. The new line fires immediately before
  the call, with the batch index/total and character count.
- Temporary read-only `/api/debug` endpoints for inspecting a Bazarr
  episode's raw subtitle detail (embedded tracks, external file paths)
  and any subtitle's actual parsed content, without needing to hand the
  Bazarr API key to whoever's debugging — added to investigate a real
  incident (see Fixed) and left in as a standing diagnostic tool.

### Fixed
- **Root-caused a real source-language contamination incident**: several
  "Georgie & Mandy's First Marriage" episodes had only an Italian
  (fansub) external subtitle file in Bazarr, with a genuine English
  track existing only as an EMBEDDED (baked-in) stream — Bazarr's
  "treat embedded subtitles as downloaded" setting suppressed the
  missing-subtitle nag but never materialized the track as an external
  file `build_source_map()` could see, so the source-language picker
  correctly (per its own logic) fell back to the contaminated Italian
  file. Not a Subtitlarr bug — confirmed via the new debug endpoints
  that Bazarr's API already reports embedded tracks with `path: null`
  distinctly from real external files; the fix was extracting the
  embedded track in Bazarr itself. Of 19 already-uploaded episodes
  checked directly against Bazarr's live content, only 1 (still
  un-pushed, `translated_pending_upload`) was actually affected.
- **Gemini model default was pointing at a model with ZERO free-tier
  quota.** `gemini-2.0-flash` showed 0 RPM / 0 TPM / 0 RPD on a real
  account's AI Studio rate-limit dashboard — every request 429'd
  instantly, which looks identical to a batch-size/rate-limit problem
  but is actually "this model isn't available to you at all." Switched
  default to `gemini-3.5-flash-lite` (confirmed live: 15 RPM / 250K TPM
  / 500 RPD, the best free-tier numbers of any text-output model at time
  of writing) and raised `gemini_batch_token_budget` back up (250K TPM
  gives enormous headroom vs. Groq's confirmed 6000 TPM cap) and
  `gemini_concurrent_batch_window` to 3.
- **Groq's real constraint is a 6000 TPM cap, not just its documented
  RPM/RPD numbers** — confirmed live via Groq's own 429/413 error body
  naming the exact limit. The default `groq_batch_token_budget` (4000
  dialogue tokens, ~9200 total with prompt/response overhead) already
  exceeded it on the FIRST request. Lowered to 1800 and
  `groq_concurrent_batch_window` to 1 (a TPM cap is a single rolling
  budget shared across concurrent requests, so concurrency made hitting
  it MORE likely, not less).
- **Gemini's API key was leaking into plaintext logs** via the
  `?key=...` query-string auth method — every request URL, including
  the full key, ended up verbatim in httpx/uvicorn's access logs.
  Switched to the `x-goog-api-key` header, which Google's REST API
  accepts as an equivalent alternative specifically to avoid this.
- **Failed item_run_log rows never recorded which engine was used**,
  because `engine_used` was only ever set on the SUCCESS path — a run
  that failed outright showed `"primary_engine": null` on the History
  page instead of naming the engine that actually failed. Now set from
  `active_provider.name` on both failure paths.
- OpenRouter/NVIDIA/Groq/Gemini's per-engine batch-token-budget and
  concurrency settings are now selected via a single lookup table in
  `runner.py` instead of a growing if/elif chain, so a newly added cloud
  provider can no longer silently inherit Ollama's small GPU-safe
  default by omission (the exact gap that caused the Groq/Gemini batch-
  size bugs above).

## [0.5.0]

### Added
- **Groq translation engine** (Engines page): a new provider option
  alongside Ollama/Gemini/NVIDIA/OpenRouter, reached via Groq's
  OpenAI-compatible `/openai/v1/chat/completions` endpoint
  (`app.providers.groq_provider`). Defaults to `llama-3.1-8b-instant`
  (confirmed to handle Catalan translation, and Groq's most generous
  documented free-tier limits: 30 requests/minute, 14,400/day — far
  looser than OpenRouter's free-tier 20 RPM / 50-per-day). Gets the same
  windowed-concurrency batching and its own batch-token-budget setting as
  NVIDIA/OpenRouter (`groq_batch_token_budget`/`groq_concurrent_batch_window`,
  both default 4000/4). Groq serves a fixed lineup on its own LPU
  hardware (Llama, GPT-OSS, Qwen, etc. — no Gemma or DeepSeek).
- **Gemini engine upgraded to the same reliability pattern as NVIDIA/
  OpenRouter/Groq**: previously had no shared rate-limit cooldown gate, no
  connection-error retry handling, and no per-engine batch-token-budget/
  concurrency settings (silently inherited Ollama's small GPU-safe
  default and ran strictly sequential batches). Now has its own
  `gemini_batch_token_budget`/`gemini_concurrent_batch_window` settings
  and a shared 429 cooldown (`GeminiProvider._rate_limited_until`) so a
  rate limit on one call makes every other in-flight batch/item wait at
  the same gate, instead of each one independently hitting its own 429.
- **OpenRouter translation engine** (Engines page): a new provider option
  alongside Ollama/Gemini/NVIDIA, reached via OpenRouter's OpenAI-
  compatible `/chat/completions` endpoint (`app.providers.openrouter_provider`).
  Defaults to the free-tier `google/gemma-4-26b-a4b-it:free` model so a
  fresh install needs no spend to try it. Gets the same NVIDIA-style
  windowed-concurrency batching (`openrouter_concurrent_batch_window`,
  default 4) and its own batch-token-budget setting
  (`openrouter_batch_token_budget`, default 4000 — kept high since free
  models are capped at 50 requests/DAY in addition to 20/minute, so
  request count matters far more here than for NVIDIA). A 429 from the
  per-minute cap is retried automatically like any other provider; a 429
  from the daily cap raises a distinct, non-retryable
  `OpenRouterDailyLimitError` instead, so the runner fails that item
  immediately rather than looping retries against a quota that won't
  reset until the next day.
- **Catalan "Vegeta-style" insult translation** (Language Rules page): an
  optional toggle that, when translating into Catalan, adapts insults and
  profanity into the proud, colorful, non-literal style of Vegeta's
  Catalan dub (TV3's Bola de Drac Z) instead of a literal translation.
  Confirmed live that DeepSeek V4 Flash already recognizes this specific
  cultural reference and produces natural, in-character adaptations from
  a style description alone — no hardcoded phrase list needed. The prompt
  explicitly requires matching the ORIGINAL insult's intensity/context
  (a mild jab gets a milder Vegeta-style line, a harsh insult gets a more
  severe one), not an arbitrary pick from the style. Only affects insult/
  profanity lines — the rest of the translation stays normal and accurate.
  New `app.providers.prompts.CATALAN_VEGETA_INSULTS_ADDON`, threaded
  through every provider's `translate()` and read live per-item from
  Language Rules' saved config (not locked in at run start).

### Fixed
- **Live toast notifications no longer replay the entire historical event
  backlog on every page load.** `run_events.py`'s in-memory buffer
  (up to 500 events, survives across page loads for the life of the
  server process) was always polled starting from event id 0, so opening
  Dashboard/Queue would immediately fire a toast for every retry/failure
  from old runs, not just new ones. The frontend (`run-events.js`) now
  calls a new `GET /api/run/events/latest_id` endpoint to seek to the
  current tip before starting to poll, so only events emitted after the
  page opened produce a toast.
- **OpenRouter items no longer silently ran with Ollama's small,
  GPU-safe batch-token-budget and no concurrency**, even after the
  OpenRouter engine was added — `runner.py`'s per-engine batch-budget
  selection only special-cased `"nvidia"`, and `translator.py`'s
  windowed-concurrency path was hardcoded to NVIDIA only. Both are now
  generalized (`_CONCURRENT_PROVIDERS` in `translator.py`) so OpenRouter
  gets its own configured batch size and concurrent-batch window, same as
  NVIDIA.
- **"Push queued uploads" no longer blocked while a translation run is
  active** — it only touches items that already finished translating and
  are sitting in the upload queue, which a live run never writes to
  mid-progress, so the guard was unnecessarily conservative.
- **Removed the dead "Managed languages" field** from Language Rules — it
  was saved but never actually read anywhere in the translation pipeline;
  target languages always come directly from whatever Bazarr itself
  reports as missing, not from Subtitlarr's own config.
- **Source language priority now defaults to `[\"en\"]`** on a fresh
  install instead of an empty list.
- **Items held as "pending upload" now show a real duration** on the
  Queue page instead of "—" — `completed_at` is stamped when translation
  actually finishes, not deferred until the later "push queued uploads"
  action, and pushing to Bazarr no longer overwrites that original
  timestamp with the (much later) push time.
- Jobs page: "Sync wanted / missing" and "Pull pending subtitles" now show
  their own cron expression and next scheduled run, same as "Translate
  next batch" already did — previously only the main translation job
  surfaced this even though both sync jobs got independent crons in 0.4.0.
- Settings page's translation-schedule card was still titled "Schedule"
  after Jobs renamed its counterpart to "Translate next batch" — renamed
  to match.
- **Queue page's "Hide items with no source subtitle" now defaults to
  checked** — was unchecked by default, so a fresh page load showed every
  untranslatable item until toggled manually. The filter's URL-round-trip
  is now explicit both ways (`exclude_no_source=1`/`0`), since silently
  omitting the param when unchecked would have let a reload re-apply the
  new default over a deliberate uncheck.
- **`docker-compose.yml`**: `OLLAMA_BASE_URL` was hardcoded to the bundled
  `ollama` service, silently ignoring the env var if set — now respects
  `${OLLAMA_BASE_URL}` like every other setting, defaulting to the bundled
  container only when unset. Also dropped `depends_on: [ollama]` — Ollama
  isn't a hard dependency (Gemini/NVIDIA need no local model server at
  all), so requiring it to be defined/running was wrong whenever a
  cloud engine is active.
- **`app.bazarr.client.get_subtitle_contents()` now raises a clear
  `BazarrError`** (including a snippet of the actual response body)
  instead of crashing on a bare `JSONDecodeError` when Bazarr returns a
  200 OK with a non-JSON body — seen live (empty body for one real
  source file; a separate live report also saw an HTML page returned
  instead of JSON, still under investigation).

## [0.4.0]

### Added
- **Optional deferred-upload queue**: a new "Queue uploads instead of
  pushing immediately" setting caches a successful translation's output
  locally (`translated_pending_upload` status, new scratch dir
  `subtitlarr-upload-queue/`) instead of uploading to Bazarr right away —
  a new "Push queued uploads" job on the Jobs page then sends everything
  queued to Bazarr in one batch. Lets a whole translation run finish
  without waking a sleeping NAS (Bazarr's own handling of the upload is
  what wakes it), batching that wake-up into one deliberate push instead
  of once per item. New `app/engine/upload_queue.py`,
  `POST /api/jobs/push-uploads`, migration 0004 (widens `items.status`).
- **Independent daily crons for the two Bazarr sync jobs**: "Sync
  wanted/missing" and "Pull pending subtitles" can now run on their own
  schedule (default `40 9 * * *` for both), separate from the main
  translation cron — configurable per-job from Settings, or left blank to
  stay manual-only via the Jobs page as before. `CronScheduler` now
  supports multiple independently-managed named jobs instead of a single
  hardcoded one.
- **Startup cleanup for stale open runs**: `run_history` rows left with
  `finished_at IS NULL` by a process killed mid-batch are now closed out
  automatically at startup (mirrors the existing stuck-item recovery),
  with counts backfilled from `item_run_log`. Non-destructive — unlike
  "Clear database," the run and its item history are kept, just marked
  finished. Also exposed as an on-demand `POST /api/jobs/close-stale-runs`.
- Jobs page action names now describe what they actually do: "Translate
  next batch" (was "Scheduled job" — now also shows the configured daily
  limit), "Sync wanted / missing from Bazarr" (was "Sync media"), "Pull
  pending subtitles (sources) from Bazarr" (was "Sync subtitles").

### Fixed
- **Responsive layout was broken below 980px**: the sidebar used to
  vanish entirely (`display:none`) with no way to reach other pages: it's
  now a collapsible top bar with a working hamburger toggle. Also fixed a
  CSS grid-track sizing bug that let wide table content force the whole
  page to scroll horizontally instead of just the table itself, and a
  grid-stretch bug that made the collapsed sidebar visually balloon to
  match the page's full height on tall pages.
- **Docker base image switched from `python:3.12-alpine` to
  `python:3.12-slim`**: pydantic-core's Rust-based wheels don't reliably
  cover musl/Alpine, which was causing real build failures. Also updated
  `docker-compose.yml` and `.env.example`, which had drifted out of sync
  with several engine/scheduling settings added since they were last
  touched (NVIDIA engine, daily limit, pause-between-items, queue-uploads,
  sync crons).

### Added (deployment)
- **Unraid Community Applications template** (`unraid/subtitlarr.xml`)
  documenting every environment variable as a proper UI field, plus
  README guidance on building/pushing your own image and picking a Docker
  network type that can reach Bazarr/Ollama.

## [0.3.0]

### Added
- **New History page** (`/history`): every past translation run, newest
  first, as an expandable card showing total files/succeeded/failed and
  total elapsed time, tagged with the engine used (and a "+1 via gemini"
  style note if a run's items used more than one engine, e.g. via
  fallback). Expanding a run shows each individual item's status, engine,
  per-item elapsed time, and error message. The Queue page is now
  Queue-only (the "& History" framing didn't match what it actually
  showed — a live/current-state table, not grouped past runs) and links
  to the new page. New `GET /api/history`, `GET /api/history/{id}/items`,
  `repository.list_run_history()`, `repository.get_run_items()`.
- **Granular timing logs for NVIDIA translation steps**: source
  read+parse, `chunk_cues()`, each individual batch's `translate()` call,
  and each concurrent window's total time are now logged — added to
  actually pin down a real, reproducible 60-135s gap observed live
  between LLM requests that had no corresponding explanation in the
  existing httpx-only request logging (which only logs AFTER a call
  completes, so a slow DNS/TLS/connection-setup phase before the request
  is even sent was completely invisible). Root cause not yet identified;
  this instrumentation is the next step toward finding it.
- **NVIDIA batches now translate concurrently** (window of 4 at a time),
  instead of one at a time like every other engine. NVIDIA-only —
  deliberately NOT applied to Ollama (local GPU contention would mean no
  real speedup, and it fights the watchdog/timeout logic built around one
  request at a time) or Gemini. Correctness is guaranteed two ways: each
  cue carries its own real subtitle index baked into the LLM prompt, and
  `reassemble()` maps translated content back onto the original cue list
  by matching that index rather than by response order; and
  `asyncio.gather()` itself always returns results in the same order as
  its inputs regardless of which one resolves first. A batch that hits a
  429 inside a concurrent window falls back to the fallback engine
  independently, same as the existing sequential per-batch behavior — no
  new coordination needed, since NVIDIA's rate limit responds near-
  instantly rather than after a long wait.
- **Jobs page: "Sync media" and "Sync subtitles" actions**: two new
  on-demand jobs alongside the existing "Run now" — "Sync media" refreshes
  Bazarr's wanted-list metadata only (no subtitle content, no
  translation); "Sync subtitles" resolves source language and pre-fetches
  subtitle content into the local scratch cache for every pending item
  (see the caching feature below), without starting any translation. Lets
  the cache be warmed ahead of time, decoupled from actually running a
  translation.
- **Page loading states**: every page now shows a brief loading spinner
  while its initial data fetch is in flight, instead of rendering
  default/empty content first and having the real data visibly pop in a
  moment later.
- **Pre-fetch source subtitles once per run, cached locally**: every run
  (scheduled, manual full, filtered, single-item) fetches all its items'
  source subtitle content from Bazarr in one concurrent burst up front,
  caching it in a shared scratch directory in the container's own
  ephemeral temp directory (`tempfile.gettempdir()/subtitlarr-scratch` —
  never the persistent `/data` volume, and no extra Docker mount needed),
  instead of hitting Bazarr (and therefore the NAS's disk) once per item
  spread out over the whole run. Only the actual subtitle CONTENT read is
  cached — polling and source-language resolution stay lightweight calls
  against Bazarr's own database and don't touch the NAS's disk either way;
  uploading a finished translation always writes through immediately, not
  deferred. `translate_item()` reads from the cache when available and
  transparently falls back to a live Bazarr fetch otherwise (e.g. a
  prefetch that failed for one item). A successful item's cached file is
  deleted right after upload; a FAILED item's cache is deliberately left
  in place — and unlike an earlier version of this feature (which used a
  per-run_id scratch subfolder, silently orphaning a failed item's cache
  the moment the run that fetched it ended), the shared flat directory
  means a LATER run's prefetch will actually find and reuse that leftover
  file instead of re-fetching it. The Queue page shows a "cached" badge
  next to any item whose source is currently sitting in the local cache.
- **NVIDIA provider**: a new cloud engine option using NVIDIA's free-tier
  NIM API (`build.nvidia.com`), defaulting to DeepSeek V4 Flash. Up to 40
  requests/minute on the free tier. Must be a real instructable chat model —
  NVIDIA's dedicated Riva Translate model was tried first and dropped: it
  has no instructable system prompt and proved unreliable at any real batch
  size (confirmed live testing: it merges/drops joined subtitle lines
  instead of translating them individually, even in small 5-line batches).
  The NVIDIA provider reuses the exact same numbered-index prompt scheme
  and outer batching as Ollama/Gemini, with no special-case chunking logic
  of its own. Has its own `nvidia_batch_token_budget` setting, separate
  from Ollama's — sharing one budget between them would have meant
  NVIDIA's cloud model silently inheriting Ollama's small GPU-safe
  default. Request timeout raised from 120s to 600s (matching Ollama's)
  after confirming live that a large single-request batch can legitimately
  take several minutes to generate — the shorter timeout was cutting off
  requests that were still working, not actually stuck.

  The default batch size went through several rounds tuning down live:
  12000 tokens failed on an unusually large episode (1481 cues in one
  ~29,500-char request) — a real 504 from NVIDIA's own servers on one
  attempt, a degenerate repeated-output failure on another. Cut to 6000,
  which still hit the same repeated-output failure — including on a
  NORMAL-sized batch, not just the oversized one — so it isn't purely a
  "batch too large" problem. Cut further to 2000 as a precaution while
  the actual root cause is investigated (blocked by a separate logging
  bug: the raw failing LLM response isn't reaching server.log — see
  `plans/` for the open investigation).
- **Queue page "Current batch" filter**: while a run is active, a chip
  next to the status filters shows every item in that run (including ones
  still queued and not yet started) and filters the table down to just
  them when clicked.
- **Queue page filters/page/search now survive a reload**: they're synced
  to the URL query string, so refreshing the page (or sharing/bookmarking
  the link) lands back on the same tab/filters/page instead of always
  resetting to defaults.
- **"Hide items with no source subtitle" toggle** on the Queue page: a
  standalone checkbox, independent of (and stacks with) the status/type/
  search filters, so skipped_no_source noise can be hidden from any view
  without needing its own separate tab.
- **Repetition-loop detection** in the LLM response parser: if the same
  non-trivial translated line repeats across 10+ consecutive cues, the
  response is now rejected outright rather than silently accepted — a
  live run got stuck repeating one line across 53 consecutive cues, which
  the old logic would have counted as "recovered" and could have uploaded
  as valid content.
- **Context window is now a dropdown** of standard power-of-2 values (4k
  through 256k) instead of a free-number input, matching the convention
  used by Ollama's own UI. A previously-saved non-standard value is still
  shown correctly if present.
- **Bulk "Run all N matching" now honors an explicit status filter**:
  filtering the Queue page to "Failed" (or "Done") and clicking the bulk-run
  button now actually retries those items, instead of always showing 0
  matching — an explicit status filter is trusted as an intent to act on
  it, not silently overridden by the passive pending/queued-only default
  used when no filter is set.
- `CHANGELOG.md` (this file).

### Fixed
- **Repetition-loop detection false-positive on genuinely repeated source
  content**: a real subtitle rip (Bakuon!!) had 50 consecutive identical
  cues ("Seat height / Weight" — a HUD/spec-overlay quirk), which DeepSeek
  translated correctly and identically every time; the repetition guard
  rejected this as a hallucination loop even though the translation was
  accurate. Now only flags a repeated translation as degenerate when the
  ORIGINAL source cues underneath it were NOT already identically
  repeated — a real hallucination loop (distinct source, repeated
  translation) is still caught exactly as before.
- **"Run all N matching" on the 'All' status tab skipped failed items**:
  a live case showed 2 failed + 1 pending items together in a filtered
  view, but the bulk-run button only picked up the 1 pending one. The
  passive (no explicit status filter) default now includes `failed`
  alongside `pending`/`queued` — `done` items are still excluded from
  this default to avoid silently re-translating everything already
  finished on a bare "run all" click.
- **Configure pages (Engine/Bazarr/Languages/Settings) were visibly
  narrower than Queue/Dashboard**: the settings card used a fixed 480px
  width left over from before the page-width fix; now fills the same
  content width as the rest of the app.
- **Response truncation on verbose/dense subtitle content** (e.g. anime
  cues with duplicated original-language text, heavy `<I>` formatting):
  raised the default context window headroom so a batch that fits the
  token budget doesn't get cut off mid-response before finishing.

## [0.2.0]

### Added
- **Jobs page** (`/jobs`): shows the cron expression, age threshold, and next
  scheduled run; a manual "Run now" button that fires the same age-gated job
  the cron runs; and a confirm-gated "Clear database" action that wipes
  queue/run history without touching any saved settings.
- **Bulk "Run all N matching" on the Queue page**: filter by status/type/
  search, then translate everything in that filtered set in one click.
  Respects the normal daily cap and age gate.
- **Daily translation limit** and **pause between items** settings — caps
  how many items a full-queue/scheduled run will translate per day (default
  100, 0 = unlimited), and adds a configurable rest between items (default
  30s) so a long run doesn't peg the GPU non-stop for hours.
- **Batch size override** (Engine settings): the per-batch dialogue token
  budget normally auto-scales with the context window, but can now be
  pinned to a fixed value — needed because small models can lose reliable
  output formatting on large batches well before running out of raw
  context.
- **Ollama watchdog**: if a single translation request runs longer than 300s
  with no response, the model is force-unloaded (`keep_alive: 0`) and the
  request retried exactly once before giving up.
- **Eager source-language preview**: the poller now resolves and stores each
  pending item's likely source language at poll time, so the Queue UI shows
  a real language instead of "?" before any translation has been attempted.
- **Fresh source-language resolution on re-run**: clicking run/re-run on an
  item now re-checks Bazarr for the current source language immediately,
  rather than trusting a possibly-stale cached value.
- **Toast notifications** for run/re-run actions ("Translating from X to
  Y…", "Translation run started…").
- **Per-attempt settings snapshot**: `item_run_log` now records exactly
  which engine, context window, and batch size were in effect for each
  translation attempt, so past results can be diagnosed without
  reconstructing timestamps against server restarts.
- `AGENTS.md` / `CLAUDE.md`: onboarding notes for an AI agent running the
  project locally outside Docker.

### Fixed
- **Cue-recovery failures on the LLM response parser**, found via several
  live translation runs:
  - Literal `\n` escape sequences in place of real line breaks (a response
    could come back entirely as `"616\nHola.\n\n617\n..."` instead of real
    newlines), which broke the header-line parser outright.
  - Mixed header formats within a single response — some cues as `"N\ntext"`,
    others as `"N. text"` with content on the same line as the index — where
    only the first format was recognized, silently dropping the rest.
- **Batch size regression**: an auto-scaling formula for per-batch token
  budget (tied to context window size) produced batches large enough that
  the model's output formatting became unreliable, causing very low cue-
  recovery rates on some items. Fixed by allowing a manual override and
  documenting the tradeoff (fits-in-context ≠ can-format-reliably).
- **Wrong database file**: the app's `DB_PATH` default resolves to an
  absolute path outside the repo; a real database had silently been living
  there instead of the intended local dev path, causing confusing state
  mismatches during testing. `.env` now pins `DB_PATH` explicitly.
- **Page width inconsistency**: several pages used `max-width` (shrink-to-
  fit) instead of a fixed `width`, causing visible layout jitter across
  pages and screen sizes.

## [0.1.0]

Initial version: poll Bazarr's wanted-subtitle list, translate existing-
language subtitles into missing languages via Ollama or Gemini, reassemble
onto original timing, and upload back to Bazarr — entirely through Bazarr's
REST API, with manual, scheduled, and per-item trigger modes.
