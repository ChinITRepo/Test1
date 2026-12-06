# Mini RTS

A browser-based real-time strategy game inspired by classic 1990s RTS titles. Play offline on desktop or mobile, or install it as a progressive web app (PWA).

**Current upstream release:** v5.97. Online multiplayer is not implemented in this baseline.

## Play
- Campaign: three Legion missions; Ashen campaign planned.
- Skirmish: fight the computer on authored or seeded random maps.
- Sandbox: unlimited funds and full map visibility.
- Spectate: watch AI versus AI at 1×, 2× or 4× speed.
- Continue: resume a locally saved unfinished game.

Choose a faction, deploy a headquarters, gather ore, build an army and capture or destroy enemy headquarters. Drag to pan, pinch or scroll to zoom, tap to select and issue orders.

See the [full gameplay reference](docs/gameplay.md) for units, buildings, terrain, controls and campaign details.

## Run locally

Requires Python 3 (or any static HTTP server). From the repository root:

```sh
python3 -m http.server 8080
```

Open http://localhost:8080. Use localhost or HTTPS for service-worker support. No build step or package installation is required.

## Repository

| Path | Purpose |
| --- | --- |
| index.html | Application shell and controls |
| src/ui/game.css | UI and responsive styles |
| game.js | Existing simulation, AI, rendering and input |
| patchnotes.js | In-game release history |
| sw.js | Offline cache and update lifecycle |
| manifest.webmanifest, icons/ | PWA metadata and icons |
| docs/ | Gameplay and engineering documentation |

## Development

Read [architecture and contribution guide](docs/architecture.md) before changing simulation or campaign code. Keep changes focused and test desktop, mobile and offline operation. Do not change balance as part of a structural refactor.

## Releases

[Changelog](CHANGELOG.md) is generated from the existing in-game release history. Keep historical entries intact; document unreleased changes separately.
