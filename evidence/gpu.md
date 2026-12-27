# The graphics card model

Rebuilt on 27 December 2026 from published photos and data sheets. The card is the MSI GeForce RTX 5080 16G GAMING TRIO OC, black version.

![Model study using the first version of the inspection lights](gpu/views.jpg)

Both pictures in `evidence/gpu/` are drawn from the shipped `assets/room.glb` with a small NumPy rasteriser. They are not browser screenshots. Nothing was rendered in Blender.

## Sources

| What | Where | Used for |
|---|---|---|
| Data sheet, RTX 5080 16G GAMING TRIO OC | [storage-asset.msi.com](https://storage-asset.msi.com/datasheet/vga/in/GeForce-RTX-5080-16G-GAMING-TRIO-OC.pdf) | 338 x 140 x 50 mm, ports, one 16-pin socket, Dual BIOS, metal backplate, seven-blade fans |
| Five product photos | [MSI store, Italy](https://it-store.msi.com/products/geforce-rtx-5080-16g-gaming-trio) | Every visible shape, mark and light |
| Card database | [TechPowerUp](https://www.techpowerup.com/gpu-specs/msi-rtx-5080-gaming-trio-oc.b11978) | Model check |
| Review photos, RTX 5070 Ti GAMING TRIO OC+ | [TechPowerUp](https://www.techpowerup.com/review/msi-geforce-rtx-5070-ti-gaming-trio-oc/4.html) | Ports, bracket, hub dragon, side marks |
| Owner's comment | [PCPartPicker](https://pcpartpicker.com/product/3Ftkcf/) | The backplate dragon looks silver in person, so its colours are toned down |

The store photos are `https://it-store.msi.com/cdn/shop/files/1024_<id>.png`:

| Photo | id | View |
|---|---|---|
| 0 | `fad0d7bd-27a2-4a76-aeeb-8311ab5264f8` | Fans, three-quarter, with the box |
| 1 | `291231ee-7977-4a25-a5c6-dcba8b415f2f` | Backplate, straight on |
| 2 | `d1d512b7-2824-45b4-9094-ebac6b31ef98` | Lit edge and end |
| 3 | `47d51291-9418-4c5f-8503-5bb566654646` | Fans, straight on |
| 4 | `219eb951-ca62-4034-a8b2-1389ee614377` | Backplate, three-quarter |

Three limits on these sources:

- `msi.com` refused the request (403), so the data sheet and photos come from MSI's file server and its Italian store. The store page leaves "OC" out of the name but gives the same dimensions.
- TechPowerUp's page for the RTX 5080 version did not exist (404). The 5070 Ti card looks identical in the photos and MSI lists the same length, but it is a different product. The ports and bracket, the hub dragon and the side marks rely on it.
- KitGuru's page for this name shows a SUPRIM card. It was not used.

## How it was measured

- The straight-on photos were scaled to the data sheet's size: about 2.5 pixels per millimetre for the fan side, 2.6 for the backplate.
- The fan blades were read from the photo, unwrapped around each hub. The fins sit 1.73 mm apart, as measured.
- Logos and lettering were traced to outlines. No photo pixel is in the model or its textures.
- The model was then drawn through the camera of two photos that were not used for the main layout. The points used to solve those cameras land within 1.5 pixels RMS on photo 0 (worst 2.5) and 3.6 pixels RMS on photo 4 (worst 10.1). That is roughly 1 mm and 1.5 mm on the card.

The photo comparison sheets contain MSI's pictures, so they stay out of this repository. They are in `E:\project\room\references\gpu\`.

| | Real card | Model |
|---|---|---|
| Length, bracket face to end | 338 mm | 338 mm |
| Height, with the PCIe fingers | 140 mm | 139.6 mm |
| Thickness | 50 mm | 50 mm, 50.6 with screw heads |
| Bounds with the bracket's mounting tab | not published | 341.6 x 151.9 x 50.5 mm |

## What is modelled

- Fan side: three seven-blade fans with outer rings, light and white hub badges, four grey corner covers, two smoked covers with three claw lights each.
- Lit edge: dragon and msi marks, three lit marks, GEFORCE RTX plate, open fins, finned heat pipes, 16-pin socket.
- Backplate: brushed and satin halves, GEFORCE RTX, open grille with the dragon, BIOS switch with its labels, seven screws.
- End: lit shield badge and three screws. Bracket: three DisplayPort, one HDMI, cut-out grille, slanted slots above it.

![Inside the case, before and after](gpu/in-case-before-after.jpg)

## The exporter fault

`scripts/export_web.py` in the room project changed the card on every export. It:

1. replaced the card's light texture with an invented wave, `T_Aurora_E`;
2. removed the lit shield, `M_GlowShield`;
3. deleted the claw bars from the backplate;
4. refused to export if the card's own texture or shield was still present.

All four are gone. The exporter now stops if either card texture is missing. What it does to the rest of the room is unchanged.

Checked on the shipped file:

- The card's mesh, UVs and materials are the same in the source room and the web file. `T_Gpu_BC` and `T_GpuEdge_E` are the same bytes as the PNG files.
- Running the repaired web exporter again on `E:\project\room\models\Room_Assembled.glb` produced the same SHA-256 as `assets/room.glb`. All 14 changed or new source files matched the local integration repository. The saved `blender/room_before-agent_20261227-061447.blend` matched its original Git version byte for byte.
- Against the previous `room.glb`, all 126 nodes keep their place and parent. The other nodes keep every vertex, normal, UV and index byte. That includes the keyboard, keys, mouse, pad, monitors and the rest of the PC.
- 29 images and 73 materials are unchanged. `T_Aurora_E` left, two card textures and five card materials came in, and `M_GpuEdge` changed.

| `assets/room.glb` | Before | After |
|---|---|---|
| Bytes | 13,521,788 | 15,115,336 |
| Triangles in unique meshes | 151,563 | 173,049 |
| Triangles counting every instance | 166,971 | 188,457 |
| Graphics card triangles | 2,544 | 24,030 |
| Images | 30 | 31 |
| SHA-256 | `A08DD4BB...` | `C0B03BAB5337D7D591F5FF81EED3A1591F021A3D991F650F38F390F4C0CB40CB` |

The mesh has no open edges and no zero-area faces. In the case it touches only the slot frame, where the steel bracket and one of its screws sit up to 2.5 mm into the frame. The old card did the same.

## Integration

The website loads the new card as part of `assets/room.glb`. The close-up reuses the installed mesh and material instances. The inspector uses neutral light to bring out the silver shroud, while the case keeps its violet light.

- Node: `GPU_RTX5080_Gaming_Trio`, still a child of `PC_Case_O11_Vision`, with the same position, rotation and pivot. The `#gpu` view and the `/^(PC_|GPU_|AIO_)/` hotspot find it as before.
- Materials that `lighting.js` treats by name: `M_GpuEdge` (lights, no tone mapping), `M_GpuBlackPlate`, `M_GpuBlackFan`, `M_BlackPlastic`, `M_BlackCard` (dark-finish lift). Keep these names.
- `M_GpuFins` skips nearly edge-on fragments. The other card materials are `M_GpuShroud`, `M_GpuDragon`, `M_GreyMetal` and `M_Steel`. The card draws in 10 calls.

Run `python evidence/compare_room.py` in the website repository to compare the exported geometry, hierarchy, poses and embedded images with `a00a71f`.

To rebuild, from `E:\project\room`:

```
py -3.12 -I scripts/make_gpu_textures.py textures
blender -b blender/room.blend --python-exit-code 1 -P scripts/swap_gpu.py
blender -b blender/room.blend --python-exit-code 1 -P scripts/export_models.py
py -3.12 scripts/export_web.py models/Room_Assembled.glb room-web.glb
```

## Where to look

Metres. "Room" is the position in the web room. "Card" is the position in the `#gpu` view, where the card is centred on zero. Heading and elevation are the fourth and fifth numbers of a shot in `room.js`.

| Part | Room | Card | View it from (heading, elevation) |
|---|---|---|---|
| Left, middle and right fan hubs | x -.080, y .644, z -1.538 / -1.431 / -1.324 | x -.105 / .002 / .110, y .011, z .024 | 0, 0 (Fans) |
| Claw lights, top | -.132, .644, -1.387 | .046, .063, .024 | 0, 0 |
| Claw lights, bottom | -.028, .644, -1.475 | -.042, -.041, .024 | 0, 0 |
| Dragon and msi on the edge | -.145, .651, -1.487 | -.054, .076, .017 | 0, 90 (Top edge) |
| Lit marks on the edge | -.145, .652, -1.371 | .062, .076, .016 | 0, 90 |
| GEFORCE RTX on the edge | -.145, .685, -1.337 | .096, .076, -.017 | 0, 90 |
| 16-pin socket | -.141, .686, -1.418 | .015, .072, -.018 | 0, 110 |
| BIOS switch | -.138, .690, -1.446 | -.012, .069, -.022 | 0, 150 |
| Backplate dragon | -.083, .693, -1.345 | .088, .014, -.025 | 0, 180 (Backplate) |
| GEFORCE RTX on the backplate | -.118, .693, -1.533 | -.100, .049, -.025 | 0, 180 |
| Shield badge | -.118, .669, -1.264 | .170, .049, -.001 | 66, 14 |
| DisplayPort and HDMI | -.064, .684, -1.601 | -.168, -.005, -.016 | -90, 0 (Ports) |
| PCIe fingers | -.009, .688, -1.512 | -.079, -.060, -.020 | 0, 180 |

## Browser comparison

1. Compare the [old card](browser/gpu-before.jpg) with the [new card](browser/gpu.jpg) at the same angle. The [front](browser/gpu-fans.jpg) now follows the curved blades, alternating badges and two groups of three light bars in MSI's photo 3. The bars retain the blue-to-pink gradient. A [drag toward the end](browser/gpu-shield.jpg) reveals the dragon inside the lit shield.
2. The [backplate](browser/gpu-back.jpg) lines up with photo 1: contacts at the top, lettering at lower left, dragon over the right grille. Thin lines from nearly edge-on heatsink fins initially crossed solid surfaces on Chromium. Skipping those grazing faces cleared the centre badge and the [phone backplate](browser/phone-back.jpg). The narrow gaps can still shimmer in motion.
3. [Ports](browser/gpu-ports.jpg) shows three DisplayPort openings and one HDMI. The simplified bracket and sockets have less relief than the reference.
4. [Inside the PC](browser/installed.jpg), the shield, three bars and lettering are visible through the glass. Compare the exposed fins and logo placement with the [top edge](browser/gpu-edge.jpg) and [phone view](browser/phone-edge.jpg).

## Limits

- The NumPy studies predate the final browser lighting adjustments. The comparisons above use the browser captures. No pixel error was measured between the two renderers.
- The bracket end is simpler than the real one: its corner covers slope less than half as much, and only the main shapes behind the bracket are there.
- The DisplayPort symbol is reduced to a D shape. Paint grain and the brushed texture between the fans are left out.
- The marks on the hubs and the light bars are flat print and light. The real covers glow through smoked plastic, with some light between the bars.
- The holographic foil is a fixed colour gradient. It does not change with the viewing angle.
- The lights are fixed at the blue and violet of MSI's photos. The real card's lighting can be changed.
- MSI, its dragon and shield, and GeForce RTX are trademarks of their owners. They appear because they are printed on the real card.
- The still pictures in `E:\project\room\renders` show the old card.
