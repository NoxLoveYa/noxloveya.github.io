import * as THREE from 'three';
import { GLTFLoader } from '../vendor/three/loaders/GLTFLoader.js';
import { lightRoom } from './lighting.js';
import { createDisplays } from './displays.js';
import { peripherals } from './peripherals.js';

// Coordinates in the Y-up export, in metres. Shot: target, heading and
// elevation in degrees, camera distance and width at the focal plane.
const overview = [0, .9, 0, 40, 27, 10.85, 5.94];
const shots = {
  room: overview,
  about: overview,
  keys: [-.902, .764, -1.15, 2, 60, .85, 1.02],
  pc: [-.062, .717, -1.394, -65, 10, .72, .62],
  gpu: [0, 0, 0, 17, 18, .66, .441],
};

const objects = [
  // id, nodes (including descendants), marker location
  ['desk', /^(Monitor|Webcam|Microphone)/, [-1.54, 1.07, -1.32]],
  ['keys', /^(Keyboard|Mouse)/, [-.65, .8, -1.18]],
  ['pc', /^(PC_|GPU_|AIO_)/, [-.095, .815, -1.117]],
  ['fluid-fabric', /^(Bed_Base|Blanket|Mattress|Pillow|Rug)/, [-.14, .665, .85]],
  ['about', /^(Book_|Vase_|Pen_|Folder_|Box_Cork)/, [-1.72, 1.17, .39]],
  ['machine-queue', /^(Desk_Second|Laptop_|OfficeChair_Second|Crate_|Backpack)/, [1.57, .78, 1.03]],
  ['lampkey', /^(Bedside_|Desk_Fan|Candle|Lantern|Globe_Lamp)/, [-1.74, 1.36, 1.18]],
  ['desk', /^(Desk_Main|OfficeChair_Main|CornerShelf|BoxShelf)/],
];
const cutaways = {
  north: /^(Wall_North|Skirting_North|Door_|Light_Switch|CornerShelf|BoxShelf)/,
  west: /^(Wall_West|Skirting_West)/,
  south: /^(Wall_South|Skirting_South|Window_|Curtain|Radiator)/,
  east: /^(Wall_East|Skirting_East|Closet_|Wardrobe_)/,
};
const clamp = THREE.MathUtils.clamp;
const rad = Math.PI / 180;
const reduced = matchMedia('(prefers-reduced-motion: reduce)');

export async function createRoom(canvas, context, projects, progress, onLayout) {
  const viewer = canvas.parentElement;
  const frame = document.querySelector('#frame');
  const tip = document.querySelector('#tooltip');
  const points = document.querySelector('#points');
  const keysLink = document.querySelector('#desk-tools [href="#keys"]');
  const { scene: model } = await new GLTFLoader().loadAsync('./assets/room.glb', e => {
    if (e.total) progress(Math.round(e.loaded / e.total * 100));
  });
  const renderer = new THREE.WebGLRenderer({ canvas, context, alpha: true, antialias: true });
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(32, 1, .012, 36);
  scene.add(model);
  const setShelfLight = lightRoom(scene, model, renderer);
  const events = new AbortController();
  const displays = createDisplays(model, projects, onLayout, redraw, events.signal);
  const devices = peripherals(model, invalidate, events.signal);
  const desktop = model.getObjectByName('Desk_Main');
  const card = model.getObjectByName('GPU_RTX5080_Gaming_Trio').clone();
  // Inspect the exact installed part, centred on its physical bounds.
  const studio = new THREE.Scene();
  card.rotation.set(-Math.PI / 2, 0, 0);
  card.position.set(0, 0, 0);
  card.position.sub(new THREE.Box3().setFromObject(card).getCenter(new THREE.Vector3()));
  const rim = new THREE.DirectionalLight(0xffe6d5, 2.8);
  rim.position.set(2, 3, -1);
  const softbox = new THREE.DirectionalLight(0xfafaff, 3.45);
  softbox.position.set(-1, 1.25, 3);
  const fill = new THREE.DirectionalLight(0xd8e4ff, 3.5);
  fill.position.set(-2, .5, -3);
  studio.add(card, rim, softbox, fill, new THREE.HemisphereLight(0xf1edff, 0xaaaaff, 1.15));
  const sides = {};
  for (const [side, pattern] of Object.entries(cutaways)) {
    sides[side] = model.children.filter(node => pattern.test(node.name));
  }
  // Record the most specific named ancestor, not the name of a primitive.
  model.traverse(mesh => {
    if (!mesh.isMesh) return;
    for (let node = mesh; node !== model; node = node.parent) {
      const match = objects.find(([, pattern]) => pattern.test(node.name));
      if (match) {
        mesh.userData.destination = match[0];
        break;
      }
    }
  });

  const labels = new Map(projects.map(p => [p.id, p.title]));
  labels.set('desk', 'Sit at my desk');
  labels.set('keys', 'Keyboard & mouse');
  labels.set('pc', 'Inside the PC');
  labels.set('about', 'About Ewan');
  const pins = objects.filter(([id, , at]) => at && labels.has(id)).map(([id, , at]) => {
    const button = document.createElement('button');
    button.className = 'point';
    button.type = 'button';
    button.dataset.id = id;
    button.setAttribute('aria-label', labels.get(id));
    button.addEventListener('focus', () => highlight(id));
    button.addEventListener('blur', () => highlight(null));
    button.addEventListener('click', event => {
      if (!event.detail) location.hash = id;
    });
    points.append(button);
    return { id, button, anchor: new THREE.Vector3(...at) };
  });

  const ray = new THREE.Raycaster();
  const pointer = new THREE.Vector2();
  const hits = [];
  function pick(x, y) {
    pointer.set(2 * x / width - 1, 1 - 2 * y / height);
    ray.setFromCamera(pointer, camera);
    return ray.intersectObjects(hits, false)[0]?.object.userData.destination;
  }

  function highlight(id, x, y) {
    canvas.style.cursor = id ? 'pointer' : '';
    // At the desk the destination is already labelled in the footer. A
    // tooltip following the pointer would cover the moving mouse itself.
    keysLink.classList.toggle('over', destination === 'desk' && id === 'keys');
    tip.hidden = !id || destination === 'desk';
    for (const pin of pins) {
      pin.button.classList.toggle('over', pin.id === id);
      if (pin.id === id && !pin.button.hidden) {
        x = pin.x;
        y = pin.y;
      }
    }
    if (tip.hidden) return;
    tip.textContent = labels.get(id);
    const edge = tip.offsetWidth / 2 + 8;
    tip.style.left = `${clamp(x, edge, width - edge)}px`;
    tip.style.top = `${clamp(y < 68 ? y + 60 : y - 22, 44, height - 90)}px`;
  }

  let width, height, destination, pose, animation, request, selected, detail;
  let interactive, box, onScreen, pinEdge;
  const target = new THREE.Vector3();
  const projected = new THREE.Vector3();
  function positionPins() {
    const placed = [];
    for (const pin of pins) {
      const { id, button } = pin;
      button.hidden = true;
      if (!interactive || animation) continue;
      projected.copy(pin.anchor).project(camera);
      const x = pin.x = (projected.x + 1) * width / 2;
      const y = pin.y = (1 - projected.y) * height / 2;
      if (projected.z > 1 || projected.z < -1 || x < pinEdge || x > width - 20 || y < 72 || y > height - 90) continue;
      if (placed.some(p => Math.hypot(p.x - x, p.y - y) < 47)) continue;
      if (pick(x, y) !== id) continue;
      placed.push(pin);
      button.hidden = false;
      button.style.transform = `translate(${x}px, ${y}px)`;
    }
  }

  // A stationary camera needs only the strip of desk containing the Wooting,
  // mouse and moving contact shadow. Project all eight corners after a move.
  const keyboard = new THREE.Box3(new THREE.Vector3(-1.32, .744, -1.176), new THREE.Vector3(-.996, .812, -1.03));
  const mouse = new THREE.Box3(new THREE.Vector3(-.89, .744, -1.34), new THREE.Vector3(-.50, .812, -1.006));
  const clip = new THREE.Box3();
  const vp = new THREE.Matrix4();
  const crop = new THREE.PerspectiveCamera();
  let dirty = true;
  function redraw() {
    dirty = true;
    invalidate();
  }
  function draw(changed) {
    const desk = destination === 'desk' || destination === 'keys';
    if (desk && !animation && !dirty) {
      if (!changed.keyboard && !changed.mouse) return;
      clip.makeEmpty();
      if (changed.keyboard) clip.union(keyboard);
      if (changed.mouse) clip.union(mouse);
      clip.applyMatrix4(vp);
      if (clip.max.x < -1 || clip.min.x > 1 || clip.max.y < -1 || clip.min.y > 1) return;
      const w = canvas.width, h = canvas.height;
      const left = Math.max(0, Math.floor((1 + clip.min.x) * w / 2));
      const bottom = Math.max(0, Math.floor((1 + clip.min.y) * h / 2));
      const cw = Math.min(w, Math.ceil((1 + clip.max.x) * w / 2)) - left;
      const ch = Math.min(h, Math.ceil((1 + clip.max.y) * h / 2)) - bottom;
      if (cw <= 0 || ch <= 0) return;
      // Narrow the frustum as well as the scissor so unrelated geometry can
      // be culled. Use the same projection as the full frame at every pixel.
      crop.copy(camera);
      crop.setViewOffset(width, height, camera.view.offsetX + left * width / w,
        camera.view.offsetY + (h - bottom - ch) * height / h, cw * width / w, ch * height / h);
      renderer.setViewport(left, bottom, cw, ch);
      renderer.setScissor(left, bottom, cw, ch);
      renderer.setScissorTest(true);
      renderer.render(scene, crop);
      renderer.setScissorTest(false);
      renderer.setViewport(0, 0, w, h);
      return;
    }
    dirty = !!animation;
    const [x, y, z, az, el, distance, span, cx, cy, size] = pose;
    target.set(x, y, z);
    camera.position.setFromSphericalCoords(distance, (90 - el) * rad, az * rad).add(target);
    // Keep rolling over the top of the card so its backplate reads upright.
    // lookAt would flip the view as soon as the elevation crosses 90°.
    if (destination === 'gpu') camera.rotation.set(-el * rad, az * rad, pose[10] * rad, 'YXZ');
    else camera.lookAt(target);
    camera.aspect = width / height;
    camera.fov = 2 * Math.atan(span * height / (2 * size * distance)) / rad;
    camera.setViewOffset(width, height, width / 2 - cx, height / 2 - cy, width, height);
    camera.updateMatrixWorld();

    const { x: east, z: south } = camera.position;
    const visible = { north: south > -1.65, south: south < 1.65, west: east > -1.95, east: east < 1.35 };
    // The PC sits below the desk. Cut the desktop away only once the
    // camera is close enough for it to obstruct the inside of the case.
    const hideDesk = x > -.54 && distance < 1.6 && y < .98 && destination !== 'gpu';
    let cutChanged = !hits.length || desktop.visible === hideDesk;
    desktop.visible = !hideDesk;
    for (const [side, nodes] of Object.entries(sides)) {
      for (const node of nodes) {
        if (node.visible !== visible[side]) cutChanged = true;
        node.visible = visible[side];
      }
    }
    setShelfLight(visible.north, selected);
    if (cutChanged) {
      renderer.shadowMap.needsUpdate = true;
      hits.length = 0;
      model.traverseVisible(node => {
        if (node.isMesh && (destination !== 'desk' || node.userData.destination === 'keys')) hits.push(node);
      });
    }
    displays.draw(camera, width, height, !!animation, span, desktop.visible);
    renderer.render(destination === 'gpu' ? studio : scene, camera);
    if (desk && !animation) vp.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    canvas.toggleAttribute('data-settled', !animation);
    positionPins();
  }

  function tick(now) {
    request = null;
    if (document.hidden || !onScreen) return;
    const changed = devices.tick(now);
    if (animation) {
      const { from, to, start, duration, rise } = animation;
      const t = clamp((now - start) / duration, 0, 1);
      const u = t * t * (3 - 2 * t);
      pose = to.map((v, i) => THREE.MathUtils.lerp(from[i], v, u));
      // Interpolate dolly distance and frame width on a log scale, so the
      // last few centimetres of a trip don't rush past. Lift over furniture
      // on trips from one close-up to another.
      const arch = Math.sin(Math.PI * u) * rise;
      const distance = from[5] * (to[5] / from[5]) ** u;
      // Both monitors have the same camera distance. Dividing by a tiny
      // rounding difference here could pan a full screen past the target.
      const travel = Math.abs(to[5] - from[5]) < 1e-6 ? u : (distance - from[5]) / (to[5] - from[5]);
      for (let i = 0; i < 3; i++) pose[i] = THREE.MathUtils.lerp(from[i], to[i], travel);
      pose[1] += arch;
      pose[5] = distance + arch;
      pose[6] = from[6] * (to[6] / from[6]) ** u + arch;
      if (t === 1) {
        pose = to;
        animation = null;
      } else invalidate();
    }
    // Keep motion cheap even on a software WebGL adapter. Both DOM displays
    // retain their native resolution; the room resolves in full at rest.
    const pixels = animation ? 540000 : 2700000;
    const ratio = Math.min(Math.max(1.25, window.devicePixelRatio), 2, Math.sqrt(pixels / (width * height)));
    const w = Math.round(width * ratio), h = Math.round(height * ratio);
    if (canvas.width !== w || canvas.height !== h) renderer.setSize(w, h, false);
    if (!animation) viewer.classList.remove('returning');
    draw(changed);
  }
  function invalidate() {
    if (request == null && onScreen && !document.hidden) request = requestAnimationFrame(tick);
  }
  function move(to, duration) {
    dirty = true;
    highlight(null);
    canvas.removeAttribute('data-settled');
    if (onScreen && pose?.[9] > 0 && duration && !reduced.matches && to.some((v, i) => v !== pose[i])) {
      to[3] += Math.round((pose[3] - to[3]) / 360) * 360;
      if (destination === 'gpu') to[4] += Math.round((pose[4] - to[4]) / 360) * 360;
      const travel = Math.hypot(pose[0] - to[0], pose[2] - to[2]);
      const rise = Math.max(pose[5], to[5]) < 3 && travel > 1 ? .11 : 0;
      animation = { from: pose, to, start: performance.now(), duration, rise };
      invalidate();
    } else {
      animation = null;
      pose = to;
      invalidate();
    }
  }
  function measure() {
    width = viewer.clientWidth;
    height = viewer.clientHeight;
    onScreen = getComputedStyle(viewer).visibility !== 'hidden';
    const intro = document.querySelector('#intro');
    pinEdge = getComputedStyle(intro).textAlign === 'center' ? 20 : intro.getBoundingClientRect().right + 20;
    const rect = frame.getBoundingClientRect();
    box = [rect.x + rect.width / 2, rect.y + rect.height / 2, rect.width];
    displays.layout(width, height, destination, selected, detail);
  }
  function goal() {
    if (destination === 'desk') return displays.shot(width, height);
    if (destination === 'gpu') return [...shots.gpu, ...box, 0]; // camera roll in degrees
    return [...(shots[destination] || overview), ...box];
  }
  function show(id, index, open) {
    const previous = destination;
    destination = id;
    selected = index;
    detail = open;
    interactive = id === 'room';
    devices.setActive(id === 'desk' || id === 'keys', id === 'desk');
    measure();
    if (id !== previous) {
      hits.length = 0;
      renderer.shadowMap.needsUpdate = true;
    }
    viewer.classList.remove('zoomed');
    move(goal(), id === 'gpu' || previous === 'gpu' || previous === 'read' ? 0 : id === previous ? 410 : 880);
    viewer.classList.toggle('returning', !!animation && id === 'room' && previous !== 'about');
  }
  function reset() {
    viewer.classList.remove('zoomed');
    move(goal(), 580);
  }
  function resize() {
    measure();
    move(destination === 'desk' || animation || !pose ? goal() : [...pose.slice(0, 7), ...box, ...pose.slice(10)]);
  }

  function adjust(dx, dy, scale, duration) {
    const base = goal();
    const to = animation?.duration <= 250 ? [...animation.to] : [...pose];
    if (animation?.duration > 250) return;
    const wide = shots[destination] === overview;
    const spin = destination === 'gpu';
    // Keep drag directions relative to the visitor when looking down the
    // length of the card with its I/O bracket horizontal.
    if (spin && to[10] === -90) [dx, dy] = [-dy, dx];
    const az = to[3] - dx;
    const center = base[3] + 360 * Math.round((az - base[3]) / 360);
    to[3] = wide || spin ? az : clamp(az, center - 32, center + 32);
    to[4] = spin ? to[4] + dy
      : clamp(to[4] + dy, wide ? 10 : Math.max(6, base[4] - 15), wide ? 69 : Math.min(78, base[4] + 19));
    to[6] = clamp(to[6] * scale, base[6] * .38, base[6] * 1.28);
    viewer.classList.toggle('zoomed', wide && (to[6] < base[6] * .94 || to[4] > 41));
    move(to, duration);
  }

  const options = { signal: events.signal };
  const contacts = new Map();
  const spread = () => {
    const [a, b] = contacts.values();
    return Math.hypot(a.x - b.x, a.y - b.y);
  };
  let start, dragged, deskPress;
  viewer.addEventListener('pointerdown', e => {
    if (destination === 'desk') {
      deskPress = !animation && e.isPrimary && e.button === 0 && pick(e.clientX, e.clientY) === 'keys'
        ? { id: e.pointerId, x: e.clientX, y: e.clientY } : null;
      return;
    }
    if (e.button !== 0 || contacts.size === 2) return;
    viewer.setPointerCapture(e.pointerId);
    start = { x: e.clientX, y: e.clientY, id: e.target.dataset.id };
    dragged = contacts.size > 0;
    contacts.set(e.pointerId, start);
    highlight(null);
  }, options);
  viewer.addEventListener('pointermove', e => {
    const x = e.clientX;
    const y = e.clientY;
    const prev = contacts.get(e.pointerId);
    if (!prev) {
      if ((interactive || destination === 'desk') && !animation && e.pointerType !== 'touch') {
        const id = e.target.dataset.id || pick(x, y);
        highlight(destination === 'desk' ? (id === 'keys' ? id : null) : id, x, y);
      }
      return;
    }
    if (Math.hypot(start.x - x, start.y - y) > 5) dragged = true;
    if (!dragged) return;
    viewer.classList.add('dragging');
    const pinch = contacts.size === 2;
    const before = pinch && spread();
    contacts.set(e.pointerId, { x, y });
    if (pinch) adjust(0, 0, Math.max(before, 2) / Math.max(spread(), 2));
    else adjust((x - prev.x) * 220 / box[2], (y - prev.y) * 110 / box[2], 1);
  }, options);
  viewer.addEventListener('pointerup', e => {
    if (destination === 'desk' && deskPress?.id === e.pointerId && !animation &&
        Math.hypot(deskPress.x - e.clientX, deskPress.y - e.clientY) <= 6) {
      location.hash = 'keys';
    }
    deskPress = null;
    if (!contacts.delete(e.pointerId)) return;
    if (!contacts.size) viewer.classList.remove('dragging');
    if (dragged || !interactive || animation || Math.hypot(start.x - e.clientX, start.y - e.clientY) > 5) return;
    const id = start.id || pick(e.clientX, e.clientY);
    if (id && id !== destination) location.hash = id;
  }, options);
  viewer.addEventListener('lostpointercapture', e => {
    deskPress = null;
    contacts.delete(e.pointerId);
    if (!contacts.size) viewer.classList.remove('dragging');
  }, options);
  viewer.addEventListener('pointerleave', () => highlight(null), options);
  viewer.addEventListener('wheel', e => {
    if (e.ctrlKey || e.metaKey || destination === 'desk') return;
    e.preventDefault();
    const delta = e.deltaY * (e.deltaMode ? 16 : 1);
    adjust(0, 0, Math.exp(clamp(delta * .0016, -.25, .25)), 150);
  }, { ...options, passive: false });
  canvas.addEventListener('keydown', e => {
    if (e.ctrlKey || e.metaKey || e.altKey || destination === 'desk') return;
    const steps = {
      ArrowLeft: [-12, 0, 1], ArrowRight: [12, 0, 1],
      ArrowUp: [0, 7, 1], ArrowDown: [0, -7, 1],
      '+': [0, 0, .8], '=': [0, 0, .8], '-': [0, 0, 1.25],
    };
    if (e.key === 'Home') reset();
    else if (Object.hasOwn(steps, e.key)) adjust(...steps[e.key], 200);
    else return;
    e.preventDefault();
  }, options);
  for (const button of document.querySelectorAll('[data-control]')) {
    button.addEventListener('click', () => {
      if (button.dataset.control === 'reset') reset();
      else adjust(0, 0, button.dataset.control === 'in' ? .8 : 1.25, 220);
    }, options);
  }
  const angles = { fans: [0, 0], edge: [0, 90], back: [0, 180], ports: [-90, 0] };
  for (const button of document.querySelectorAll('[data-angle]')) {
    button.addEventListener('click', () => {
      const to = goal();
      [to[3], to[4]] = angles[button.dataset.angle];
      if (button.dataset.angle === 'ports') {
        to[6] = .25;
        to[10] = -90;
      }
      move(to, 460);
    }, options);
  }
  window.addEventListener('resize', resize, options);
  document.addEventListener('visibilitychange', redraw, options);
  function dispose() {
    events.abort();
    cancelAnimationFrame(request);
    viewer.classList.remove('zoomed', 'dragging', 'returning');
    points.replaceChildren();
    tip.hidden = true;
    displays.dispose();
    renderer.dispose();
  }
  return { show, reset, dispose };
}
