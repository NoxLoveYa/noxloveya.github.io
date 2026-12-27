# Where the text in `projects.js` comes from

Checked on 27 December 2026 against Ewan's public GitHub: 60 public repositories listed, 20 of them cloned and searched, plus the profile README and public pull requests. This review used public records.

## Intro and email

| Claim | Source | Status |
|---|---|---|
| Rivrs Studio, final year at ETNA, France | [Profile README](https://github.com/NoxLoveYa/NoxLoveYa) | Stated by Ewan in public |
| `ewan.rondeau@gmail.com` | `mailto:` link under "find me" in the same README | Verified there |
| About ten years of programming, started from curiosity about game internals | The brief for this site | Not visible on GitHub: the account dates from 30 April 2021, the oldest public repository of its own from 13 November 2022 |

The intro separates personal work from Rivrs Studio. It leaves out details of Ewan's role at Rivrs because the profile doesn't give them.

The final link check returned HTTP 200 for the GitHub profile, all six repositories, both demos, WALLHACK's Star Yume campaign and oo6's portfolio. The page titles matched their destinations. The raw profile README still listed the same `mailto:` address.

## The six

| ID | Covers | Commits | Latest commit read | Release |
|---|---|---|---|---|
| `lampkey` | Desktop, keyboard hardware | 665 | `39726f1`, 25 Dec 2026 | v1.2.0 |
| `minecraft-weapons` | Game development | 181 | `e4e4f84`, 30 Oct 2026 | v0.1.0-r82 |
| `esp32-procon-bridge` | Hardware, firmware | 45 | `17d265b`, 2 Dec 2026 | v0.5.1 |
| `fihspot` | Full-stack | 66 | `dd89ce7`, 14 Dec 2026 | none |
| `fluid-fabric` | Graphics, simulation | 398 | `60b9c4a`, 24 Dec 2026 | live demo |
| `machine-queue` | Developer tools | 292 | `a8639c0`, 24 Dec 2026 | none found |

### Lampkey

- Tinted switches: [docs/SWITCHES.md](https://github.com/NoxLoveYa/lampkey/blob/main/docs/SWITCHES.md) explains that turquoise housings absorb red, so white comes out cyan. Correction works per switch and per key.
- Lights without the editor: [docs/ARCHITECTURE.md](https://github.com/NoxLoveYa/lampkey/blob/main/docs/ARCHITECTURE.md) has a tray process and a separate editor process.
- Demo: https://noxloveya.github.io/lampkey/ loads and runs the app's own effects code in the browser.
- Limits: Wooting keyboards on Windows only. The 5 MB idle figure in the docs is a target, so it is not used. The switch list ships without measured values, so a user calibrates by eye.
- Visuals: [layers screen](https://github.com/NoxLoveYa/lampkey/blob/main/mockup/shots/build/lighting-layers-dark.png), [profiles screen](https://github.com/NoxLoveYa/lampkey/blob/main/mockup/shots/build/profiles-dark.png), [share image](https://noxloveya.github.io/lampkey/share.jpg).

### Minecraft Weapons

- Travel time, drop and the half-second rewind: [Bullets.java](https://github.com/NoxLoveYa/Minecraft-Weapons/blob/main/src/main/java/com/noxloveya/mcweapons/combat/Bullets.java). `MAX_REWIND_TICKS` is 10, which is 0.5 s.
- Role: [docs/PLAN.md](https://github.com/NoxLoveYa/Minecraft-Weapons/blob/main/docs/PLAN.md) says AI agents plan, write the code and make the Blockbench models, while the owner decides, reviews and playtests. The plan uses another nickname for that person. The site credits the agents and avoids assigning the other role to Ewan without confirmation.
- Limits: early version, no licence. Sounds are recordings credited in the repository, so do not present them as Ewan's.
- Visuals: [Glock model](https://github.com/NoxLoveYa/Minecraft-Weapons/blob/main/blockbench/glock17.bbmodel), [M4A1 model](https://github.com/NoxLoveYa/Minecraft-Weapons/blob/main/blockbench/m4a1.bbmodel), [Mosin-Nagant model](https://github.com/NoxLoveYa/Minecraft-Weapons/blob/main/blockbench/mosin_nagant.bbmodel), [ACOG scope](https://github.com/NoxLoveYa/Minecraft-Weapons/blob/main/src/main/resources/assets/mcweapons/textures/gui/scope/acog.png). There are no screenshots in the repository.

### Procon Bridge

- Works on a real Switch 2, gyro included: [docs/PARITY.md](https://github.com/NoxLoveYa/esp32-procon-bridge/blob/main/docs/PARITY.md), test H14, was done in a game: no drift, and a 90 degree turn gives about 90 degrees.
- Dropped after 5 seconds: [CHANGELOG.md](https://github.com/NoxLoveYa/esp32-procon-bridge/blob/main/CHANGELOG.md). The Switch 2 opens two Bluetooth channels back to back and the ESP32's stack refused the second. The firmware now accepts both.
- Conflict: the [README](https://github.com/NoxLoveYa/esp32-procon-bridge#readme) still says the chain has not been verified on a real Switch 2. The later test records say it has. The text follows the tests and keeps the README's "experimental".
- Limits: a PC must stay connected to the board by USB. Delay from button to screen was never measured, so no latency claim is made.
- Visuals: [diagram in the README](https://github.com/NoxLoveYa/esp32-procon-bridge#how-it-works), [controller drawing used by the app](https://github.com/NoxLoveYa/esp32-procon-bridge/blob/main/app/src/components/PadDiagram.tsx), [app icon](https://github.com/NoxLoveYa/esp32-procon-bridge/blob/main/app/src-tauri/icons/source.svg). The board is a classic ESP32-WROOM-32 dev board.

### FihSpot

- Unmarked ponds and the app, API and database: [README](https://github.com/NoxLoveYa/FihSpot#readme).
- 5 km, thin rivers and cached tiles: [waterScan.ts](https://github.com/NoxLoveYa/FihSpot/blob/main/client/src/lib/waterScan.ts) and [waterAnalysis.ts](https://github.com/NoxLoveYa/FihSpot/blob/main/client/src/lib/waterAnalysis.ts). It finds water by its colour on Google's map tiles, so it cannot tell whether a pond has fish or is open to the public.
- `demo` is null: `fihspot.com` now shows a different project, a browser game titled "Soak Squad".
- Limits: no licence and no screenshots in the repository.
- Visuals: [app icon](https://github.com/NoxLoveYa/FihSpot/blob/main/client/public/pwa-512x512.png), [map page source](https://github.com/NoxLoveYa/FihSpot/blob/main/client/src/pages/MapPage.tsx). The scan draws water as `#68bfd9` on a dark map.

### Fluid Fabric

- Soaking, staining and weight: [docs/STATUS.md](https://github.com/NoxLoveYa/fluid-fabric/blob/main/docs/STATUS.md), item S5, and [docs/SIMULATION.md](https://github.com/NoxLoveYa/fluid-fabric/blob/main/docs/SIMULATION.md).
- Dragon, fishnet, ink, cutting and model import: [README](https://github.com/NoxLoveYa/fluid-fabric#readme).
- Demo: https://noxloveya.github.io/fluid-fabric/ was loaded with WebGPU in headless Chromium on Windows, without errors.
- Limits: best with WebGPU; other browsers get a smaller simulation on the CPU. The project says it is not tested on phones, Firefox or Safari.
- Visuals: [six looks, dragon in fishnet first](https://github.com/NoxLoveYa/fluid-fabric/blob/main/docs/pictures/objects.jpg), [preset pictures](https://github.com/NoxLoveYa/fluid-fabric/tree/main/src/ui/library/pictures).

### Machine Queue

- Free machine, uncommitted edits, live logs over SSH: [README](https://github.com/NoxLoveYa/machine-queue#readme).
- Limits: controlled from Windows; workers run Windows or macOS and need OpenSSH and git. Version 0.2.0.
- Visuals: none in the repository. A terminal running `mq job -- <command>` is the honest picture. The options are in [docs/scheduler/cli.md](https://github.com/NoxLoveYa/machine-queue/blob/main/docs/scheduler/cli.md).

## AI help

The [profile README](https://github.com/NoxLoveYa/NoxLoveYa) is open about working with AI agents. Only Minecraft Weapons documents who did what, so only that text spells it out. For the other five, commits come from Ewan's accounts (Lampkey also has six from the GitHub Actions bot), which does not show how the code was written. The text therefore never says "alone", "from scratch" or "by hand".

## Left out

- [Voxel-Engine](https://github.com/NoxLoveYa/Voxel-Engine) (C++ ray tracing, seven commits) and [3DFpsGodot](https://github.com/NoxLoveYa/3DFpsGodot) (a first Godot shooter from June 2023) show game work too, but are much less finished than Minecraft Weapons.
- [Glyph](https://github.com/NoxLoveYa/glyph), [cycles-deflicker](https://github.com/NoxLoveYa/cycles-deflicker), [blender-dev-agents](https://github.com/NoxLoveYa/blender-dev-agents), [native-ui-kit](https://github.com/NoxLoveYa/native-ui-kit) and [opencode-gui](https://github.com/NoxLoveYa/opencode-gui) were on the earlier list. They overlap with the six, and opencode-gui is a fork.
- Repositories about cheats or exploits were left out on purpose.
- A [merged fix in Horizon](https://github.com/horizon-rust/horizon/pull/17495) is good evidence of open source work, but is not a project.
