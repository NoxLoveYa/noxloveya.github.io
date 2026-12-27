import * as THREE from 'three';
import { GLTFLoader } from '../vendor/three/loaders/GLTFLoader.js';
import { lightRoom } from './lighting.js';

// Coordinates in the Y-up export, in metres. Shot: target, heading and
// elevation in degrees, camera distance and width at the focal plane.
const overview = [0, .9, 0, 40, 27, 10.85, 5.94];
const shots = {
  room: overview,
  projects: overview,
  about: overview,
  desk: [-.965, .946, -1.22, 17, 31, 1.32, 1.96],
  lampkey: [-1.15, .77, -1.1, -8, 54, .58, .48],
  'opencode-gui': [-1.22, 1.03, -1.37, 17, 12, 1.12, 1.5],
  'fluid-fabric': [-.66, .64, .83, 47, 33, 2.4, 2.7],
  glyph: [-1.77, 1.123, .44, 71, 15, .85, .68],
  'blender-dev-agents': [1.64, .86, 1.03, -72, 44, 1.28, 1.45],
  'machine-queue': [-.05, .749, -1.37, -33, 16, 1.11, .89],
  'cycles-deflicker': [-1.79, 1.19, 1.18, 110, 27, .85, .85],
  'native-ui-kit': [-.65, .77, -1.18, 25, 55, .44, .34],
};

const objects = [
  // id, nodes (including descendants), marker location
  ['lampkey', /^Keyboard/, [-1.16, .792, -1.1]],
  ['opencode-gui', /^(Monitor|Webcam|Microphone)/, [-1.54, 1.07, -1.32]],
  ['native-ui-kit', /^Mouse/, [-.65, .8, -1.18]],
  ['machine-queue', /^PC_/, [-.095, .815, -1.117]],
  ['fluid-fabric', /^(Bed_Base|Blanket|Mattress|Pillow|Rug)/, [-.14, .665, .85]],
  ['glyph', /^(Book_|Vase_|Pen_|Folder_|Box_Cork)/, [-1.72, 1.17, .39]],
  ['blender-dev-agents', /^(Desk_Second|Laptop_|OfficeChair_Second|Crate_|Backpack)/, [1.57, .78, 1.03]],
  ['cycles-deflicker', /^(Bedside_|Desk_Fan|Candle|Lantern|Globe_Lamp)/, [-1.74, 1.36, 1.18]],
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

export async function createRoom(canvas, context, projects, progress) {
  const viewer = canvas.parentElement;
  const frame = document.querySelector('#frame');
  const tip = document.querySelector('#tooltip');
  const points = document.querySelector('#points');
  const { scene: model } = await new GLTFLoader().loadAsync('./assets/room.glb', e => {
    if (e.total) progress(Math.round(e.loaded / e.total * 100));
  });
  const renderer = new THREE.WebGLRenderer({ canvas, context, alpha: true, antialias: true });
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(32, 1, .012, 36);
  scene.add(model);
  const setShelfLight = lightRoom(scene, model, renderer);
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
  labels.set('desk', 'Explore desk');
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
    tip.hidden = !id;
    for (const pin of pins) {
      pin.button.classList.toggle('over', pin.id === id);
      if (pin.id === id && !pin.button.hidden) {
        x = pin.x;
        y = pin.y;
      }
    }
    if (!id) return;
    tip.textContent = labels.get(id);
    const edge = tip.offsetWidth / 2 + 8;
    tip.style.left = `${clamp(x, edge, width - edge)}px`;
    tip.style.top = `${y < 68 ? y + 60 : y - 22}px`;
  }

  let width, height, destination, pose, animation, request;
  let interactive, box, onScreen, pinEdge;
  const target = new THREE.Vector3();
  const projected = new THREE.Vector3();
  function positionPins() {
    const placed = [];
    for (const pin of pins) {
      const { id, button } = pin;
      button.hidden = true;
      if (!interactive || animation) continue;
      if (destination === 'room' && id === 'native-ui-kit' && pose[6] > 4) continue;
      projected.copy(pin.anchor).project(camera);
      const x = pin.x = (projected.x + 1) * width / 2;
      const y = pin.y = (1 - projected.y) * height / 2;
      if (projected.z > 1 || projected.z < -1 || x < pinEdge || x > width - 20 || y < 72 || y > height - 90) continue;
      if (placed.some(p => Math.hypot(p.x - x, p.y - y) < 47)) continue;
      if (destination === 'desk' && !['lampkey', 'opencode-gui', 'machine-queue', 'native-ui-kit'].includes(id)) continue;
      if (pick(x, y) !== id) continue;
      placed.push(pin);
      button.hidden = false;
      button.style.transform = `translate(${x}px, ${y}px)`;
    }
  }

  function draw() {
    const [x, y, z, az, el, distance, span, cx, cy, size] = pose;
    target.set(x, y, z);
    camera.position.setFromSphericalCoords(distance, (90 - el) * rad, az * rad).add(target);
    camera.lookAt(target);
    camera.aspect = width / height;
    camera.fov = 2 * Math.atan(span * height / (2 * size * distance)) / rad;
    camera.setViewOffset(width, height, width / 2 - cx, height / 2 - cy, width, height);
    camera.updateMatrixWorld();

    const { x: east, z: south } = camera.position;
    const visible = { north: south > -1.65, south: south < 1.65, west: east > -1.95, east: east < 1.35 };
    let cutChanged = !hits.length;
    for (const [side, nodes] of Object.entries(sides)) {
      for (const node of nodes) {
        if (node.visible !== visible[side]) cutChanged = true;
        node.visible = visible[side];
      }
    }
    setShelfLight(visible.north);
    if (cutChanged) {
      renderer.shadowMap.needsUpdate = true;
      hits.length = 0;
      model.traverseVisible(node => { if (node.isMesh) hits.push(node); });
    }
    renderer.render(scene, camera);
    positionPins();
  }

  function tick(now) {
    request = null;
    if (document.hidden || !onScreen) return;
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
      const travel = to[5] === from[5] ? u : (distance - from[5]) / (to[5] - from[5]);
      for (let i = 0; i < 3; i++) pose[i] = THREE.MathUtils.lerp(from[i], to[i], travel);
      pose[1] += arch;
      pose[5] = distance + arch;
      pose[6] = from[6] * (to[6] / from[6]) ** u + arch;
      if (t === 1) animation = null;
      else invalidate();
    }
    draw();
  }
  function invalidate() {
    if (request == null && onScreen && !document.hidden) request = requestAnimationFrame(tick);
  }
  function move(to, duration) {
    highlight(null);
    // The full-screen phone index hides the viewer and has no camera frame.
    // Open its selected project directly rather than zooming from a zero-sized shot.
    if (onScreen && pose?.[9] > 0 && duration && !reduced.matches && to.some((v, i) => v !== pose[i])) {
      to[3] += Math.round((pose[3] - to[3]) / 360) * 360;
      const travel = Math.hypot(pose[0] - to[0], pose[2] - to[2]);
      const rise = Math.max(pose[5], to[5]) < 3 && travel > 1 ? .75 : 0;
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
    const ratio = Math.min(Math.max(1.25, window.devicePixelRatio), 2, Math.sqrt(2700000 / (width * height)));
    const w = Math.round(width * ratio), h = Math.round(height * ratio);
    if (canvas.width !== w || canvas.height !== h) renderer.setSize(w, h, false);
    const rect = frame.getBoundingClientRect();
    box = [rect.x + rect.width / 2, rect.y + rect.height / 2, rect.width];
  }
  function goal() {
    return [...(shots[destination] || overview), ...box];
  }
  function show(id) {
    destination = id;
    interactive = id === 'room' || id === 'desk';
    measure();
    viewer.classList.remove('zoomed');
    move(goal(), 940);
  }
  function reset() {
    viewer.classList.remove('zoomed');
    move(goal(), 580);
  }
  function resize() {
    measure();
    move(animation || !pose ? goal() : [...pose.slice(0, 7), ...box]);
  }

  function adjust(dx, dy, scale, duration) {
    const base = goal();
    const to = animation?.duration <= 250 ? [...animation.to] : [...pose];
    if (animation?.duration > 250) return;
    const wide = shots[destination] === overview;
    const az = to[3] - dx;
    const center = base[3] + 360 * Math.round((az - base[3]) / 360);
    to[3] = wide ? az : clamp(az, center - 32, center + 32);
    to[4] = clamp(to[4] + dy, wide ? 10 : Math.max(6, base[4] - 15), wide ? 69 : Math.min(78, base[4] + 19));
    to[6] = clamp(to[6] * scale, base[6] * .38, base[6] * 1.28);
    viewer.classList.toggle('zoomed', wide && (to[6] < base[6] * .94 || to[4] > 41));
    move(to, duration);
  }

  const events = new AbortController();
  const options = { signal: events.signal };
  const contacts = new Map();
  const spread = () => {
    const [a, b] = contacts.values();
    return Math.hypot(a.x - b.x, a.y - b.y);
  };
  let start, dragged;
  viewer.addEventListener('pointerdown', e => {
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
      if (interactive && !animation && e.pointerType !== 'touch') {
        const id = e.target.dataset.id || pick(x, y);
        highlight(id === destination ? null : id, x, y);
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
    if (!contacts.delete(e.pointerId)) return;
    if (!contacts.size) viewer.classList.remove('dragging');
    if (dragged || !interactive || animation || Math.hypot(start.x - e.clientX, start.y - e.clientY) > 5) return;
    const id = start.id || pick(e.clientX, e.clientY);
    if (id && id !== destination) location.hash = id;
  }, options);
  viewer.addEventListener('lostpointercapture', e => {
    contacts.delete(e.pointerId);
    if (!contacts.size) viewer.classList.remove('dragging');
  }, options);
  viewer.addEventListener('pointerleave', () => highlight(null), options);
  viewer.addEventListener('wheel', e => {
    if (e.ctrlKey || e.metaKey) return;
    e.preventDefault();
    const delta = e.deltaY * (e.deltaMode ? 16 : 1);
    adjust(0, 0, Math.exp(clamp(delta * .0016, -.25, .25)), 150);
  }, { ...options, passive: false });
  canvas.addEventListener('keydown', e => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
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
  window.addEventListener('resize', resize, options);
  document.addEventListener('visibilitychange', invalidate, options);
  function dispose() {
    events.abort();
    cancelAnimationFrame(request);
    viewer.classList.remove('zoomed', 'dragging');
    points.replaceChildren();
    tip.hidden = true;
    renderer.dispose();
  }
  return { show, reset, dispose };
}
