# Architecture and contribution guide

## Current architecture

The browser loads classic scripts in order. game.js owns global simulation state and initialization; many functions share that state. Do not move arbitrary sections into ES modules without auditing initialization and dependencies.

## Incremental target

- src/core/: clock, random number streams, command dispatcher and state contracts
- src/simulation/: economy, combat, movement, construction, fog
- src/ai/: opponent strategy and tactics
- src/maps/: authored maps, seeded generation and validation
- src/render/: canvas, camera, sprites and effects
- src/ui/: menus, HUD, input and styles
- src/persistence/: versioned saves and migration
- multiplayer/: transport, lobby and authoritative server
- docs/: player and developer reference

Only src/ui/game.css is extracted in this PR. Other paths are targets, not existing implementations.

## Migration rules

1. Establish baseline tests and record representative campaign and skirmish outcomes.
2. Extract pure functions first, preserving public behaviour and script order.
3. Separate simulation from DOM and canvas; introduce fixed ticks and independent RNG streams.
4. Route local player and AI orders through a shared dispatcher.
5. Add authoritative multiplayer separately; validate ownership and visibility server-side.
6. Evaluate Godot only after portable simulation contracts exist. Browser/PWA parity is a release requirement.

## Release checklist

- Verify all script and asset URLs, including service-worker precache.
- Test fresh install, upgrade, offline launch and saved-game restore.
- Test portrait and landscape, mouse and touch, campaign and skirmish.
- Preserve original patch history. Add release notes only for verified changes.
- Keep PRs independently reviewable; never merge untested structural changes.

## Known limitations

The existing simulation is coupled to frame timing and browser state. Multiplayer is not available in this baseline. No browser regression run was performed for this extraction.
