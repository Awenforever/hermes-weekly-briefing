# Changelog

## 5.3.8 - 2026-12-24

- Fix false-positive dependency update checks that made `runtime-install --yes` exit 2 even after building a healthy runtime. `_install_runtime()` now activates a fresh stage when it is complete, internally consistent and passes the render smoke test; PyPI's newest advertised release is advisory only. When the installer-resolved versions already match a healthy existing runtime, the runtime is left untouched and the command exits 0 with `runtime_updated: false`; when the resolver delivers newer packages, the runtime is swapped as before.
- Fix `update_available` comparisons to require a strictly newer version instead of string inequality, and normalize `npm view <package> version --json` output (which can be a JSON list) in `_npm_latest()`. A native Agently CLI whose installed version equals the current release no longer reports `update_available: true` or adds a spurious `dependencies-update` advisory to `doctor` / `dependencies-status`.
- Add `tests/test_dependency_update_checks.py` (10 tests): npm version normalization, Agently equal/newer/older release decisions, renderer equal/newer/older decisions, healthy stage activation despite an advertised newer release, no-op when the existing runtime already matches resolved versions, and replacement when the resolver truly has newer versions.
- Verified by isolated regression on official `v1.0.8-desktop` and `v1.1.0-desktop` images (clean data and pre-existing runtime): `runtime-install --yes` exits 0, second run is idempotent (`runtime_updated: false`), render smoke passes; `doctor` no longer reports the native Agently CLI 1.0.19 as updatable while a genuinely newer PyPI `reportlab` (5.2.0 vs installed 5.1.3) is still reported as an advisory. Offline 2026-W51 snapshot rerender still succeeds.
- Compatibility declaration unchanged from 5.3.7: Hermes `>=0.21.3,<1.2`. Production remains on v5.3.6 until a separately authorized deployment window.

## 5.3.7 - 2026-12-24

- Declare Hermes compatibility `>=0.21.3,<1.2` after validating the v5.3.6 plugin tree on the official `nousresearch/hermes-agent:v1.1.0-desktop` image (RepoDigest `sha256:c234f5a10c9d99f66b17183dc464346e05b96a2b484d1b30a1cf5e1cda9cd1c8`; Hermes Agent v1.1.0, upstream 064c0c9d). No runtime code changes were required.
- Verified on v1.1.0: `hermes plugins validate` passes (the pre-existing private-core import warning for `agent.auxiliary_client.call_llm` remains); `hermes plugins doctor hermes-weekly-briefing` reports OK for runtime discovery, manifest parsing, import and registration once the declaration includes 1.1.0; `hermes weekly-briefing status` returns `ok: true`; `hermes weekly-briefing doctor` reports analysis ready, renderer complete/integrity ok, and Agently CLI 1.0.19 installed/authenticated/compatible with workspace `hermes` (the remaining advisories are dependency update notices only).
- Verified the Hermes v1.1.0 cron subprocess contract still runs no-agent cron scripts with `HOME=$HERMES_HOME/home`, `HERMES_HOME` set and PATH prefixed with `/opt/hermes/libexec` and `/opt/hermes/bin` (bare `hermes` resolves to `/opt/hermes/libexec/hermes`). Inside that scrubbed environment the plugin's `_agently_env()` bridges HOME back to the profile home, `agently-cli auth status` reports `logged_in: true` / `token_status: valid`, and `hermes weekly-briefing status` succeeds; the v5.3.6 cron-HOME fix therefore continues to apply on v1.1.0.
- Verified offline rerender of the 2026-W51 snapshot on v1.1.0 with the bundled Python 3.14: `{"ok": true, "week": "2026-W51", "quality": true, "email": "prepared"}`; `report.pdf` is 56,211 bytes and `email_body.md` starts with `# 2026-W51 学术研究周报`.
- Repository unit suite: 89 tests pass on v1.1.0 (86 existing tests for Agently env, analysis engine, delivery confirmation, discovery sources, report renderer and schedule; 3 new release-metadata tests).
- Known non-blocking notes: the analysis engine keeps its public-symbol imports of `agent.auxiliary_client.call_llm` and `extract_content_or_reasoning` (both are present and signature-compatible in v1.1.0; upstream release notes state old internal plugin imports keep working through v1.2). On v1.1.0, `runtime-install --yes` finds the bundled `uv-0.13.5-linux-x64`, builds the isolated stage and passes the render smoke test, but currently exits 2 because the dependency update check sees a newer PyPI `reportlab` than the version uv resolves/installs; this pre-existing dependency-update issue is independent of the Hermes 1.1 API.
- Production remains on v5.3.6 until deployed separately.

## 5.3.6 - 2026-12-21

- Fix Agently credentials disappearing under Hermes v1.0.x cron scripts. Hermes runs cron children with `HOME=$HERMES_HOME/home`, but Agently stores its keychain under `$HOME/.local/share/agently-cli`; the profile-owned store lives in `$HERMES_HOME/.local/share/agently-cli` (used by the interactive shell and the email-watchdog keepalive). Both `plugin_cli._agently_env()` (doctor/mail-status/mail-login) and the weekly runner's `agently_cli_env()` (send/confirm) now point `HOME` at `$HERMES_HOME` when that store exists, and both discover `$HERMES_HOME/.local/bin/agently-cli` even when PATH omits it. Ambient HOME is left untouched when the profile has no Agently store, so user-level logins keep working.
- No change to the compatibility declaration (`>=0.21.3,<1.1`) or delivery behaviour.

## 5.3.5 - 2026-12-16

- Find the segmented `uv` bundled by Hermes 1.0.x under `tools/uv-<version>/` (via `HERMES_RUNTIME_DIR` or the tools directory next to the active venv) when `uv` is not on PATH. A stock v1.0.4 image has no pip in its venv and does not put uv on PATH, so 5.3.4 reported “Neither pip nor uv is available” from `runtime-install --yes` even though Hermes shipped uv.
- Verified on the stock v1.0.4 container: `runtime-install --yes` builds the Python 3.14 plugin runtime, the render smoke test passes, and the W51 snapshot rebuilds (Markdown / HTML / PDF / email body) under the new runtime.
- No change to compatibility declaration: Hermes `>=0.21.3,<1.1`.

## 5.3.4 - 2026-12-16

- Declare Hermes compatibility `>=0.21.3,<1.1` after testing the same plugin tree against the current production 0.21.3 image, the v0.22.5 upgrade target and upstream stable v1.0.4.
- Verified on v1.0.4: `hermes plugins validate`, `hermes plugins doctor` (runtime discovery, manifest parsing, import and registration), the `hermes weekly-briefing` command registration and the repository unit suite (80 tests) pass. No plugin source changes were needed for v1.0.4.
- Known non-blocking warning (pre-existing): `hermes plugins validate` flags the direct `agent.auxiliary_client.call_llm` import as a private-core import; installation is not blocked and the API signature is unchanged in v1.0.4.
- 5.3.3 stays the previous release (Hermes 0.21.x, including the weekly email Markdown heading fix from W51).

## 5.3.3 - 2026-12-15

- Add a top-level Markdown heading to weekly email letters so Agently's Markdown body validation accepts the message; the PDF attachment and analysis are unchanged.
- Cover the heading in the weekly email brief tests.

## 5.3.1 - 2026-10-09

- Replace in-place PDF dependency upgrades with a clean staged install and atomic runtime swap, preventing stale `dist-info` records from surviving across WeasyPrint or ReportLab upgrades.
- Detect duplicate distribution metadata and imported-version/metadata mismatches independently of registry availability, so readiness cannot alternate between true and false when PyPI is unreachable.
- Run the real Weekly Briefing PDF renderer against the staged runtime before activation; installation or validation failure leaves the previous runtime untouched and removes the failed staging directory.

## 5.3.0 - 2026-10-09

- Add a dependency lifecycle that compares installed Agently/PDF components with current npm/PyPI stable releases on every guided install or plugin upgrade.
- Update Agently explicitly from npm `latest`, then verify the real send, confirmation-token and OAuth-login command contracts while preserving an existing authenticated workspace.
- Remove artificial upper-version caps from the plugin-owned WeasyPrint and ReportLab runtime, update both to current releases, and require post-update import/render compatibility instead of silently pinning old majors.
- Add `dependencies-status` and `dependencies-update --yes`; known outdated or incompatible dependencies now block readiness with an actionable diagnostic, while an unreachable registry remains an honest unknown rather than a false claim.

## 5.2.0 - 2026-10-09

- Restore model-authored, per-issue salutations and Hermes sign-offs without hardcoding a particular user's identity; configured base names are retained and decorated, while unconfigured installs receive safe Hermes-authored identities.
- Persist the generated letter identity in each immutable report snapshot so rerenders are reproducible.
- Add non-blocking Agently device-login commands that return a clickable authorization URL to terminals and Hermes message channels, with an optional adapter-neutral `MEDIA:` QR artifact.
- Keep authentication ownership explicit: Weekly Briefing creates the authorization artifact, while Hermes platform adapters deliver it.

## 5.1.2 - 2026-10-09

- Route historical snapshot rerenders through the same explicit, legacy and
  default letter-identity resolver as normal weekly generation.

## 5.1.1 - 2026-10-09

- Keep salutation and Hermes sign-off customization in onboarding while making
  fresh installations immediately usable with `你好` and `Hermes` defaults.
- Preserve explicit legacy `user.display_name` and `style.signature` values
  during upgrades instead of replacing them with public defaults.

## 5.1.0 - 2026-10-09

- Split delivery into a concise, reader-facing `email_body.md` and the full
  attached `report.pdf`; never send `report.md` as the email body.
- Build the letter from model-owned editorial rationale and grounded paper
  analysis, with a short reading order and an explicit pointer to the PDF.
- Require an explicitly configured recipient salutation and Hermes sign-off on
  new installs, and guide existing installs to fill both before scheduling.
- Apply the same letter/PDF boundary when rebuilding a report from a snapshot.

## 5.0.1 - 2026-10-07

- Retry transient semantic-selection failures as bounded whole operations while
  preserving the configured Hermes primary-to-fallback model route.
- Never amplify a systemic provider or transport outage into one immediate
  request per candidate; per-paper isolation is reserved for a successful but
  incomplete model response.
- Preserve redacted failure diagnostics and retry provenance so a failed run
  identifies the real route, validation or transport problem without exposing
  credentials.

## 5.0.0 - 2026-10-07

- Move topical relevance and final portfolio selection from lexical Boolean
  gates to a two-stage Hermes model review: per-candidate semantic evaluation,
  followed by global comparative selection and model-ordered reserves.
- Treat keywords and concept groups as research-profile and retrieval evidence
  by default; preserve Boolean admission only as an explicit `strict` mode.
- Keep deterministic rejection for objective integrity, date, deduplication,
  evidence and explicit-exclusion boundaries.
- Fail the weekly run when both primary and fallback model routing cannot make
  a valid selection instead of silently publishing a mechanical keyword list.
- Add an auditable semantic-selection receipt with profile, evaluations,
  portfolio rationale, model provenance and isolated candidate failures.
- Keep the report cover to six reader-facing selection metrics so audit-only
  counters cannot spill into a near-empty second page; normalize lightweight
  Markdown residue in repository abstracts before direct HTML/PDF display.
- Keep each semantic selection-reason card atomic across PDF page boundaries.

## 4.9.0 - 2026-10-05

- Treat missing abstracts and incomplete per-paper analysis as quarantined
  candidate failures, with evidence-based reserve selection instead of aborting
  the complete briefing.
- Fall back from batch analysis to isolated per-paper analysis so one malformed
  record cannot discard healthy papers.
- Commit cross-week dedup history only after confirmed email delivery; dry-runs
  and failed runs no longer consume unseen papers.
- Render each run in an attempt directory and publish successful artifacts with
  the manifest last, preserving the last known-good weekly report.
- Add machine-readable quarantine and analysis-isolation receipts.

## 4.8.0 - 2026-10-04

- adds deterministic Boolean relevance policies with AND-across-concept groups,
  OR-within-synonyms, minimum-any, NOT exclusions, and configurable fields;
- pushes required concept combinations into discovery queries and revalidates
  every candidate after retrieval;
- requires strict concepts to co-occur in one semantic segment and rejects
  oversized, repetitive, code-like, or agent-directed repository payloads
  before any model call;
- adds official API adapters for Europe PMC, CORE, HAL, Zenodo, and DataCite;
- expands guided source selection and adds the official OpenAlex key link.

## 4.7.2 - 2026-10-03

- Treat an empty `timezone: ''` configuration value as absent so Docker's
  standard `TZ` fallback is reached instead of returning an empty timezone.

## 4.7.1 - 2026-10-03

- Recognize the standard container `TZ` value when no Hermes-specific timezone
  is present, while keeping an actually missing timezone as a setup blocker.

## 4.7.0 - 2026-10-03

- Removed developer research topics and examples from the public setup surface.
- Retired unverifiable automatic profile weighting.
- Added explicit, channel-independent feedback commands with an append-only audit trail.
- Made new installations inherit the Hermes profile timezone instead of using an author-specific default.
- Clarified that email is an output channel, not a feedback-ingestion mechanism.
- Require PDF dependencies to exist in the plugin-owned persistent runtime instead of treating packages found in the replaceable Hermes core environment as an isolated installation.
- Keep setup unresolved when no Hermes profile timezone can be inherited, preventing device-local timezone drift.

## 4.6.8 - 2026-09-29

- Make the published configuration template inherit Hermes model routing and
  leave both primary and fallback model selection to the user's Hermes setup.

## 4.6.7 - 2026-09-29

- Decode captured Hermes, Agently, and renderer output explicitly as UTF-8 with
  replacement diagnostics. Windows no longer crashes while reading cron output
  that contains localized or non-ASCII text.

## 4.6.6 - 2026-09-28

- Pass the single, validated Agently CLI path from the plugin entry point into
  the report subprocess. This prevents execution from disagreeing with doctor
  and setup on environments whose global command shims are not in `PATH`.

## 4.6.5 - 2026-09-28

- Discover npm in user-scoped WinGet Node installations where Windows exposes
  `node.exe` as an alias but omits `npm.cmd` from `PATH`.
- Discover Agently command shims beside npm and in the standard Windows roaming
  npm command directory, so a successful installation is immediately usable.

## 4.6.4 - 2026-09-28

- Use Hermes' verified CA bundle when embedded Windows Python has no system CA file, restoring HTTPS academic-source discovery without weakening TLS checks.
- Make renderer diagnostics tolerate optional WeasyPrint native-library banners and correctly recognize the ReportLab fallback in the isolated plugin runtime.

## 4.6.3 - 2026-09-28

- Pin isolated PDF packages to Hermes' active Python interpreter and segregate them by Python ABI and operating system, preventing cross-version native-wheel mismatches.

## 4.6.2 - 2026-09-28

- Keep PDF renderer packages in the plugin's persistent data directory instead of Hermes' core virtual environment, so a normal Hermes upgrade cannot remove them.
- Run and diagnose rendering with that plugin-owned runtime on Linux, Windows, WSL2, and Docker.
- Stop declaring renderer packages as core plugin dependencies; `runtime-install` is the sole owner of the isolated renderer runtime.

## 4.6.1 - 2026-09-28

- Locate the Hermes profile-managed `uv` executable during PDF runtime setup, including native Windows `uv.exe`, so a standard Hermes installation does not incorrectly report that no package manager is available.

## 4.6.0 - 2026-09-28

- Expand first-class discovery to OpenAlex, Semantic Scholar, Crossref, arXiv,
  DBLP and OpenReview, with optional credential-backed Scopus and Google Scholar
  through SerpApi.
- Merge duplicate papers across indexes while retaining provenance and the richest
  available metadata.
- Prefer source breadth only among similarly strong candidates, avoiding both
  single-index domination and low-quality source quotas.
- Derive queries and relevance gates entirely from onboarding configuration;
  public installs no longer inherit the maintainer's production research topic.
- Add live source diagnostics and clear credential guidance without storing keys.
