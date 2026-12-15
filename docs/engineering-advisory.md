# Independent engineering advisory

Status: proposals for owner review, not approved implementation instructions.
Reviewed upstream: Deadwork1/Test1@914575de4be0228d7a5849e241446b132207c327 (v6.14 development), 14 December 2026.
Owner: Deadwork1 decides gameplay, balance, presentation and release timing. This branch changes documentation only.

## Review register

| ID | Priority | Evidence | State |
|---|---|---|---|
| ENG-001 | Medium | Paused match can reload on service-worker controller change | Static logic defect; open |
| ENG-002 | Medium | Release assets can mix in network-first cache | Static architectural risk; open |
| ENG-003 | Medium | Global keyboard handling and cancelled box gestures | Static logic findings; open |
| ENG-004 | Medium | Outlying squads can compete with other AI assignments | Static hypothesis; open |
| ENG-005 | Medium | Repeated entity scans and frame-dependent simulation | Static evidence; profile before optimization |
| ENG-006 | High dependency | Multiplayer protocol is not wired into gameplay | Confirmed architectural gap |
| ENG-006a | Foundation | Formation-preserving command boundary and match-local IDs | Static integration constraint; proposed |
| ENG-007 | Proposal | Shared input actions, controllers and device profiles | Owner-led QoL proposal |
| ENG-008 | High (008a) | Settings, save diagnostics and malformed metadata startup failure | Static defect plus QoL proposal; open |
| ENG-009 | Medium | Bridge artillery regression test does not assert crossing coverage | Static test coverage gap; open |

All references below are to the reviewed upstream revision; re-check against the active branch before acting. No runtime tests or benchmarks were run by this review.

## ENG-001 — Preserve active paused games during updates

Evidence: [index.html L179–191](https://github.com/Deadwork1/Test1/blob/914575de4be0228d7a5849e241446b132207c327/index.html#L179-L191). The controllerchange handler uses game.paused as a reason to reload; an active game can be paused or have settings open.
Proposed minimal fix: define active match using actual lifecycle state (game.started && !game.over, with any existing menu/spectator semantics checked); defer reload for a paused or running match and retain the update toast. Do not change autosave or release policy unnecessarily.
Acceptance: first visit, main menu, running match, paused match, settings opened from pause, completed match, and update activation while offline. Preserve the save and UI state. Extend tools/tests/test_sw.py.

## ENG-002 — Release-consistent offline assets

Evidence: [sw.js L7–21](https://github.com/Deadwork1/Test1/blob/914575de4be0228d7a5849e241446b132207c327/sw.js#L7-L21). Network-first writes into the active release cache, while installation/activation replace caches. This creates a possible mixed-version asset window; not reproduced.
Proposal: stage a complete release with explicit versioned asset identities or a validated manifest; keep the previous complete release usable until a safe activation point. Retain offline behavior and only manage this game's caches. Avoid a large service-worker rewrite without first reproducing partial-deployment and reconnect scenarios.
Acceptance: partial deployment, failed precache, simultaneous old/new tabs, offline launch and old saves. No mismatched JS/CSS or interrupted match.

## ENG-003 — Input contexts and gesture cancellation

Evidence: [game.js L7885–7939](https://github.com/Deadwork1/Test1/blob/914575de4be0228d7a5849e241446b132207c327/game.js#L7885-L7939). endPointer can commit box selection even when cancelled; global keydown filters form controls but not all menu/dialog contexts.
Proposal: separate cancellation from completion, and gate gameplay actions to active gameplay context; clear held actions on blur, modal transition and visibility loss. Preserve menu keyboard navigation and current touch behavior.
Acceptance: pointercancel while box-selecting does not select; pinch, orientation, focus loss, pause/settings and keyboard navigation do not issue gameplay actions; existing A/B/arrow and double-tap behavior still works. Extend test_v611.py and layout tests.

## ENG-004 — Outlying defensive squad lifecycle

Evidence: [game.js L4640–4661](https://github.com/Deadwork1/Test1/blob/914575de4be0228d7a5849e241446b132207c327/game.js#L4640-L4661) and [L4327–4360](https://github.com/Deadwork1/Test1/blob/914575de4be0228d7a5849e241446b132207c327/game.js#L4327-L4360). Squad IDs are tracked, but unit orders and roles can be reassigned by other AI paths. Attack-move orders are not excluded by the new squad selection predicate. Confirm behavior before changing it.
Proposal: explicit squad assignment/reservation and release on target resolution, death, capture, expiry or higher-priority defense; respect owner-selected squad size and balance. Clean stale squad records when buildings disappear.
Acceptance: simultaneous outlying threats, hidden target/attackmove, wave due, core HQ threat, capture/destroy, save/continue and no available units. Do not change AI balance as part of a technical correction.

## ENG-005 — Performance foundations

Evidence: [game.js L1567–1573](https://github.com/Deadwork1/Test1/blob/914575de4be0228d7a5849e241446b132207c327/game.js#L1567-L1573) (HQ and ID array searches), [L4643–4660](https://github.com/Deadwork1/Test1/blob/914575de4be0228d7a5849e241446b132207c327/game.js#L4643-L4660) (nested scans), [L9410–9419](https://github.com/Deadwork1/Test1/blob/914575de4be0228d7a5849e241446b132207c327/game.js#L9410-L9419) (frame-dependent simulation).
Proposal: instrument simulation, AI, pathfinding, render and HUD separately; report p50/p95 frame and tick time and entity counts at 1x/4x on representative phones and desktops. Start with local per-pass HQ/entity queries; only introduce durable indexes if lifecycle invalidation (spawn, destroy, capture, restore, new game) is proven. Preserve stable iteration order. Separate structural changes from gameplay changes.
Acceptance: same gameplay results on fixtures, indexed queries equivalent to reference searches, bounded frame time on larger maps, no stale IDs after restore. No measured regression claimed.

### ENG-005a — Cached-route corner checks inherit the previous path query's team (medium, static defect)

14 December 2026, upstream `914575de4be0228d7a5849e241446b132207c327`. [game.js L760–770](https://github.com/Deadwork1/Test1/blob/914575de4be0228d7a5849e241446b132207c327/game.js#L760-L770) makes gate passability depend on global P.team; [lineClear L795–823](https://github.com/Deadwork1/Test1/blob/914575de4be0228d7a5849e241446b132207c327/game.js#L795-L823) uses that same team for building clearance and tile passability. [findPath L830–838](https://github.com/Deadwork1/Test1/blob/914575de4be0228d7a5849e241446b132207c327/game.js#L830-L838) sets P.team but does not restore it. [navigate L900–929](https://github.com/Deadwork1/Test1/blob/914575de4be0228d7a5849e241446b132207c327/game.js#L900-L929) reuses cached routes and calls lineClear when skipping a waypoint without setting P.team to e.team. AI entrance searches also set P.team to 1 (L3612–3619). Shortcut decisions can therefore inherit the wrong faction, treating friendly gates as closed or enemy gates as open. Actual movement has separate team-aware collision checks (L1585 onward), so this is not evidence of a gate bypass; potential effects are detours, invalid shortcuts, stalls or replanning. No runtime reproduction or performance measurement.

Minimal fix: explicitly scope the team and non-breakable clearance policy to the navigating unit during the cached waypoint check, restoring previous context in finally. Prefer an explicit query context in a later focused refactor. Preserve P.block semantics for entrance discovery and avoid leaking temporary query state.

Acceptance: create a gate-and-wall fixture with two teams and cached multi-waypoint routes; interleave opposite-team findPath calls before navigate with identical unit, position and route. Assert shortcut decisions independent of call order, friendly gate passability, enemy gate blocking for ordinary shortcuts, unchanged wall-breaking behavior. Repeat with spectator side swaps and AI entrance searches, infantry and vehicles; run existing wall/gate/pathfinding and campaign regressions. No gameplay change or optimization before profiling.


## ENG-006 — Multiplayer sequencing

Existing foundation: [multiplayer/README.md](https://github.com/Deadwork1/Test1/blob/914575de4be0228d7a5849e241446b132207c327/multiplayer/README.md), [protocol.js](https://github.com/Deadwork1/Test1/blob/914575de4be0228d7a5849e241446b132207c327/multiplayer/protocol.js). Move/attack/stop envelope validation only; no live transport. Reuse the documented integration sequence, not a parallel implementation.
1. Extract shared command dispatcher while preserving existing local play. Check actual unit ID representation; map other actions incrementally.
2. Establish fixed simulation ticks and separate gameplay from visual RNG. A fully deterministic lockstep model is optional if authoritative state snapshots are used; choose based on performance and threat model.
3. Introduce authenticated authoritative sessions, server-derived team/ownership, legal targets, visibility, tick/sequence windows and rate limits.
4. Add WebSocket transport, lobby, reconnect/resync and visibility-filtered state; keep offline single-player independent. Expose multiplayer UI only once functional.
Acceptance: two independent browser clients can finish a match, illegal commands rejected, reconnect correct, no hidden state disclosure, campaign and offline skirmish unchanged. Do not introduce backend costs or dependencies without owner review.

### ENG-006a — Preserve formation semantics at the command boundary (foundation, verified static integration constraint)

15 December 2026, upstream [2529c91](https://github.com/Deadwork1/Test1/commit/2529c916fca32f43fe8af0bd943b742331d03e42). The open ID question in multiplayer/README.md can be resolved: [game.js L1512–1514](https://github.com/Deadwork1/Test1/blob/2529c916fca32f43fe8af0bd943b742331d03e42/game.js#L1512-L1514) allocates numeric match-local IDs using game.nextId++ (initial value 1 at L1272; ore also consumes IDs at L1304–1321); byId uses strict equality (L1572). Do not introduce a second entity-ID scheme for the initial dispatcher. Match/session identity must be separate.

The existing [protocol validator L6–16](https://github.com/Deadwork1/Test1/blob/2529c916fca32f43fe8af0bd943b742331d03e42/multiplayer/protocol.js#L6-L16) accepts at most 256 unit IDs per command. [Army selection L8310–8314](https://github.com/Deadwork1/Test1/blob/2529c916fca32f43fe8af0bd943b742331d03e42/game.js#L8310-L8314) selects combat units without such a limit; [groupMove L8154–8180](https://github.com/Deadwork1/Test1/blob/2529c916fca32f43fe8af0bd943b742331d03e42/game.js#L8154-L8180) computes a single centroid, sorted lateral order, shared formation dimensions and per-unit destinations. Simply truncating or dispatching independent 256-unit chunks would change formations and possibly overlap destinations. This is not a currently reachable multiplayer defect: the protocol is not wired to gameplay, and an actual >256-unit match has not been measured.

First modularisation slice: isolate formation planning as a pure function taking resolved unit records and destination, returning per-unit orders; keep order assignment, extractor outOfOre reset, and visual marker emission in an adapter. Preserve the existing stable ordering for equal lateral projections (input order currently matters). Then introduce a move command dispatcher with explicit actor/team, living-unit and command eligibility validation; local adapter supplies existing selected IDs in order, authoritative remote adapter resolves and validates IDs in match scope. Keep repair, capture, boarding, medbay, harvest and burn in the existing tap-routing branches (L8022–8152), not flattened into generic move/attack. Treat the wire cap as a negotiated transport constraint; if larger formations are supported, accept a bounded atomic batch and plan once, or choose a documented game limit with owner approval. Never silently truncate, or permit unbounded client allocations.

Acceptance: compare original and extracted per-unit order fields/marker count for mixed infantry, vehicles, artillery, engineers and extractors, zero-distance destination and tied lateral projections; preserve selection order and extractor reset. Add a synthetic 257-unit case to check explicit rejection or atomic planning without affecting current local play. Check unknown, dead, ore and foreign-team IDs rejected by the dispatcher; match-local IDs cannot be replayed in another match. Run existing selection, move, campaign and save regressions before/after. No code changed or tests executed by this review.


## ENG-007 — Controls and device support

Proposal: map keyboard, pointer/touch and Gamepad API input into named actions (camera pan/zoom, select, confirm, cancel, command, menu navigation). Add context-aware dispatch, controller hotplug/disconnect, dead zones, edge-triggered buttons, adjustable camera speed and persistent remapping. Preserve existing controls; introduce controller support incrementally and test real devices. Avoid guessing mappings for nonstandard gamepads.
Acceptance: keyboard, mouse, touch, supported gamepad; hotplug/disconnect and background/resume; no stuck inputs; portrait/landscape, safe areas, 360px phones and desktop. Controller menus usable without mouse if enabled.

## ENG-008 — Settings and recovery

Evidence: [src/ui/settings.js](https://github.com/Deadwork1/Test1/blob/914575de4be0228d7a5849e241446b132207c327/src/ui/settings.js), [game.js L9482–9528](https://github.com/Deadwork1/Test1/blob/914575de4be0228d7a5849e241446b132207c327/game.js#L9482-L9528). Existing settings work; unreadable save JSON is retained but loadSave returns null, so the normal save UI cannot expose it.
Proposal: group controls/graphics/accessibility/gameplay only when useful; use validated backward-compatible settings, respect OS reduced motion, retain optional audio. Offer explicit raw save export/recovery and distinguish missing, unreadable and incompatible saves. Never delete or overwrite unreadable saves as part of recovery without confirmation.
Acceptance: old preferences and saves, storage disabled/quota, malformed save, keyboard/controller menu navigation, reset settings without touching saves, accessibility semantics.

### ENG-008a — Malformed save metadata can prevent application startup (high severity, static defect)

New evidence at the same upstream revision, 14 December 2026: [game.js L9491–9496](https://github.com/Deadwork1/Test1/blob/914575de4be0228d7a5849e241446b132207c327/game.js#L9491-L9496) accepts any parsed object with a truthy game field, then saveLabel unconditionally indexes d.mapChoice[0] for a non-campaign, non-random save. [showScreen L9379–9380](https://github.com/Deadwork1/Test1/blob/914575de4be0228d7a5849e241446b132207c327/game.js#L9379-L9380) invokes showContinue, which calls saveLabel outside the restore exception handler ([L9525–9542](https://github.com/Deadwork1/Test1/blob/914575de4be0228d7a5849e241446b132207c327/game.js#L9525-L9542)). Therefore a malformed but valid JSON envelope can throw before the first animation frame and gameLoaded marker. The [load-error fallback](https://github.com/Deadwork1/Test1/blob/914575de4be0228d7a5849e241446b132207c327/index.html#L164-L175) incorrectly suggests a map/device problem and does not remove the offending save. This is distinct from failure inside restoreGame.

Reproduction candidate in an isolated browser profile: on the skirmish/main-menu configuration, set localStorage mini-rts-save to JSON.stringify({game:{time:65}}), then reload. Expected from source: TypeError in saveLabel, startup incomplete. No browser reproduction performed. Existing [test_save_recovery.py](https://github.com/Deadwork1/Test1/blob/914575de4be0228d7a5849e241446b132207c327/tools/tests/test_save_recovery.py) covers invalid JSON and a structurally damaged game with complete label metadata, not missing mapChoice.

Minimal fix: classify the save envelope before presenting Continue, validate map/mission identifiers against known choices, and make label formatting total (never throw; use a generic damaged-save label). Keep raw bytes available for export and explicit recovery/deletion. Do not automatically clear the save; reject unknown map or campaign identifiers before setting resume storage/reloading to avoid repeated invalid resume attempts. A failed restore must not block a new session.

Acceptance: add cases for missing/null/empty/non-string mapChoice, unknown campaign/map, malformed JSON, valid older save without optional fields, and broken inner state. Assert gameLoaded true, responsive menus, no uncaught page error or reload loop, raw invalid data retained, and a valid old save resumes. Verify both initial startup and Settings. No gameplay or save-format redesign required.

## ENG-009 — Bridge-defense regression assertion is weaker than its stated intent (medium, test coverage)

15 December 2026: main and development are now both [2529c91](https://github.com/Deadwork1/Test1/commit/2529c916fca32f43fe8af0bd943b742331d03e42), v6.14. The two commits since the previous development checkpoint change only tools/tests/test_v614.py. The owner/agent reports 14 checks passing on three runs; not independently executed. The relaxed rocket distance (225, previously 200) accommodates the existing post tolerance of 40 and is reasonable. The artillery observation window increased from 12 to 20 simulated seconds. [test_v614.py L46–60](https://github.com/Deadwork1/Test1/blob/2529c916fca32f43fe8af0bd943b742331d03e42/tools/tests/test_v614.py#L46-L60) places a tank at y=1300 with destination y=1600; the bridge spans y=1352–1560. The test logs firstAt but asserts only positive damage attributed to any artillery over the entire window, not whether the tank crossed the bridge or the posted artillery hit it during the crossing. This is a coverage gap, not evidence of a gameplay regression.

Proposal: retain reasonable timing tolerance; record actual bridge entry/exit, target progress, and hits attributable to the designated post units during the crossing (or define explicitly whether approach/exit coverage is acceptable). Add a focused negative control: artillery fires only after exit, tank stalls before bridge, or unrelated artillery damages tank; these must not satisfy a strict crossing-coverage assertion. For reliable reproduction isolate the fixture, capture a test-only seed or controlled RNG and report it on failure; avoid changing gameplay RNG or balancing as part of test repair. Preserve the existing campaign smoke test and run the focused fixture repeatedly. No runtime tests performed by this review.

## How to use this advisory

- Read AGENTS.md and CLAUDE.md first. Existing project rules and Deadwork1's instructions govern all implementation.
- Revalidate one relevant finding against current code. If already fixed, record commit and close it; if invalid, record the reason. Do not duplicate independent work.
- Treat suggestions as candidates, not mandates. Fix only within the owner's authorized task, with focused baseline/after tests. Keep behavior and refactoring separate.
- Report evidence, exact file/function, proposed minimal fix, acceptance test, and actual test outcomes. Do not claim tests passed without running them.
- No game changes, release bump, PR, merge, external action or deployment is authorized by this advisory.
