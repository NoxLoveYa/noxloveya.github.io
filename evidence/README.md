# Browser checks

These are captures of the static site served from the repository root on Windows. The browser tests use the exported room and the normal site scripts. No Blender render is involved.

## What to look for

1. [Room](browser/room.jpg) → [desk](browser/desk.jpg). The desk button and the monitors in the room take you to the same place. The left monitor holds six links. The right monitor changes the illustration, summary, engineering detail, stack and source. Lampkey and Fluid Fabric also have demos. The black parts of the screens are `#000`; the light on the wall and desk changes with the selection.
2. [Phone](browser/phone.jpg) → [index](browser/phone-index.jpg) → [project](browser/phone-project.jpg) · [320 × 568](browser/small-phone.jpg). The camera pans between portrait panels. The offscreen panel is inert. On a small landscape screen it follows one landscape panel. [Text view](browser/text.jpg) uses the same content without perspective.
3. [About](browser/about.jpg) · [WebGL disabled](browser/no-webgl.jpg). Email and GitHub are available before the room finishes loading. About includes the address in selectable text. The original still serves as the loading and fallback image, including its original screen artwork. With JavaScript disabled, the page offers email and a GitHub repository link.
4. [Mouse left](browser/pointer-left.jpg) · [mouse right](browser/pointer-right.jpg) · [keyboard at rest](browser/keys-rest.jpg) · [W, A, S, D and Space held](browser/keys-held.jpg). The overhead view also links to WALLHACK and oo6. The keyboard uses physical key codes, so a different keyboard layout may produce a different character. The 60HE has no dedicated arrows or function row. The browser and OS can intercept shortcuts.
5. [PC](browser/installed.jpg) → [card](browser/gpu.jpg) · [fans](browser/gpu-fans.jpg) · [top](browser/gpu-edge.jpg) · [back](browser/gpu-back.jpg) · [ports](browser/gpu-ports.jpg) · [zoom](browser/gpu-zoom.jpg) · [phone](browser/phone-gpu.jpg). The inspector shares the installed card’s geometry and materials. The camera, background and lights change. [Previous card at the same angle](browser/gpu-before.jpg).

The right screen after selecting [Minecraft Weapons](browser/minecraft-weapons.jpg), [Procon Bridge](browser/esp32-procon-bridge.jpg), [FihSpot](browser/fihspot.jpg), [Fluid Fabric](browser/fluid-fabric.jpg) and [Machine Queue](browser/machine-queue.jpg).

The [Gaming Trio comparison](gpu.md) covers MSI's photos, the exporter repair, the [lit shield](browser/gpu-shield.jpg) and the [phone backplate](browser/phone-back.jpg). The replacement added 1,593,548 bytes to the room file. Against `a00a71f`, the other 125 nodes kept their hierarchy, transforms and geometry. The original Star Yume image is byte-identical.

## Measured results

One run per route, headless Chromium 159 on Windows with software WebGL over loopback, at 1440 × 900. Readiness is the time the test first observed the settled room or the requested text project. These figures do not predict download time on a public connection.

| Route | First contentful paint | Observed ready | Resource bodies | Room file included |
|---|---:|---:|---:|---:|
| [Room](browser/motion.json) | 128 ms | 2,452 ms | 16,328,542 bytes | 15,115,336 bytes |
| [Direct text project](browser/fallback.json) | 84 ms | 104 ms | 283,962 bytes | 0 bytes |

Entering the desk took 1,393 ms from just before the click to the settled view. One pointer move produced 16 draws at a median interval of 43.5 ms. The following 400 ms at rest produced no draws. The pointer region matched a full redraw within the threshold described below.

In a separate [throttled phone run](browser/connection.json), Chromium simulated 10 Mbps down, 2 Mbps up and 80 ms latency. The [loading view](browser/phone-loading.jpg) first painted at 380 ms. The test entered the desk, switched to Text view and opened FihSpot at 2.15 s while the model was downloading. It then returned to the desk, where FihSpot was ready at 14.88 s. Both times include the test's own actions. The model accounts for 93% of the room route's resource bytes. For a link that avoids that download entirely, use `#read/fihspot`.

The [desktop test](browser/desktop.json) sampled lossless screenshot pixels inside the displays with Lampkey selected. Pure black accounted for 73.7% of the left sample and 70.8% of the right. Switching to Minecraft Weapons changed the mean wall colour above the right screen from RGB (28, 40, 46) to (33, 43, 31). The desk below shifted from (30, 22, 32) to (38, 24, 22).

All seven browser runs finished without recorded page, console or HTTP errors. Axe-core reported zero violations in ten Chromium states: room, desk, text, About, GPU, peripherals, phone landing, mobile index, mobile detail and fallback.

## Coverage

- [Desktop](browser/desktop.json): hover and enter through the desk hotspot, select every project, use Next and arrows, switch views, return with Escape, click the physical keyboard and inspect the PC. The test activates the email, GitHub, source and demo links and intercepts the outbound clicks to check the destination. It sends no email. See [project sources](history.md) for the separate external review.
- [Touch](browser/mobile.json): tap and return through all six entries, change orientation, resize from 320 × 568 through 1280 × 720, check visible screen bounds and content overflow, scroll About and the text view. The first pan uses normal motion, then the remaining selections use reduced motion. The card responds to a [two-finger pinch](browser/phone-pinch.jpg) and a [one-finger turn](browser/phone-turn.jpg).
- [Connection and focus](browser/connection.json): inspect Chromium's accessibility tree in both phone views, check that only the active panel is exposed, Tab to Source code and press Escape to return focus to FihSpot in the list. At 375 px the Projects icon used to touch the clock. Hiding that icon on compact screens leaves a 21 px gap at this width. Progress percentages remain visible but are excluded from live announcements.
- [Fallback](browser/fallback.json): start at `#read/fihspot` without requesting Three.js or the room, hold the download while switching back to text and focusing another project's source link, corrupt a model download, disable WebGL, follow `projects.html`, and turn off JavaScript. [Motion](browser/motion.json) also forces WebGL context loss while inspecting the peripherals.
- [Motion](browser/motion.json): compare pixels for mouse movement, separate left and right clicks, A, L and Space, release and loss of focus. Compare the cropped update against a full redraw, ignoring luminance differences of 14/255 or less. Reduced motion keeps the pointer model still and skips camera flights and key waves.
- [Firefox](browser/firefox.json): [desktop](browser/firefox-1366.jpg) and [portrait](browser/firefox-390.jpg). [WebKit](browser/webkit.json): [desktop](browser/webkit-1366.jpg) and [portrait](browser/webkit-390.jpg). Select FihSpot, resize, go back and open Lampkey. This WebKit build flattened CSS perspective, so the site used the longer camera lens and affine transform. Firefox and Chromium used the perspective transform.

## Iterations

The microphone originally covered the right display. It now swings aside. The initial phone view left about 140 pixels per screen. At 390 × 844 the active screen now spans 358 pixels. Sampling a normal-speed pan exposed a rounding error that could carry the camera past both monitors. The test records the incoming monitor’s left edge during that move.

The initial software-rendered pointer updates took roughly 210–225 ms between draws. At rest the camera now narrows its rendering region to the keyboard, mouse and contact shadows as needed. While the camera moves, the room uses a lower pixel budget. The browser draws the interactive text independently of that budget.

## Reproduce

Run from the repository root. Chromium checks use Python Playwright 1.65.2, its matching Chromium, and Pillow 13.0.0. Supply a local copy of axe-core 4.11.0 for the accessibility assertions; omitting `--axe` skips those checks. Firefox and WebKit use Node with `playwright-core` 1.66.1 and its matching browser binaries. The separate driver versions match the available browser installations. Test dependencies are unnecessary for hosting.

```sh
python evidence/check.py desktop --axe path/to/axe.min.js
python evidence/check.py mobile --axe path/to/axe.min.js
python evidence/check.py connection
python evidence/check.py fallback --axe path/to/axe.min.js
python evidence/check.py motion --axe path/to/axe.min.js
python evidence/check.py firefox
python evidence/check.py webkit
python evidence/compare_room.py
```

Each `check.py` command opens an ephemeral loopback server and overwrites that case’s captures in `browser/`. The comparison script reads the baseline room from local Git history. The project illustrations can be regenerated with `python evidence/art/make_art.py` using Pillow and NumPy.

Measurements are from headless browsers on loopback. `observedReadyMs` includes waiting for the selector; `resourceBytes` sums encoded resource bodies and excludes the HTML document. `medianMouseIntervalMs` measures the time between WebGL clears during one mouse movement. It does not measure input latency or monitor refresh. Phone sizes and touch input are emulated. Physical mobile GPUs, Safari on iOS, slow cellular connections, screen readers and email delivery remain untested. Automated accessibility scans cannot establish conformance.
