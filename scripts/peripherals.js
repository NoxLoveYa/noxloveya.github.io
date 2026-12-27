import * as THREE from 'three';
import { mouseContact } from './lighting.js';

const reduced = matchMedia('(prefers-reduced-motion: reduce)');

// The 60HE's keys, by KeyboardEvent.code, with their width in units. Codes name
// the physical key, so the right cap moves whatever the visitor's layout is.
const unit = .01905;
const pitch = .01895;
const rows = [
  'Escape Digit1 Digit2 Digit3 Digit4 Digit5 Digit6 Digit7 Digit8 Digit9 Digit0 Minus Equal Backspace:2',
  'Tab:1.5 KeyQ KeyW KeyE KeyR KeyT KeyY KeyU KeyI KeyO KeyP BracketLeft BracketRight Backslash:1.5',
  'CapsLock:1.75 KeyA KeyS KeyD KeyF KeyG KeyH KeyJ KeyK KeyL Semicolon Quote Enter:2.25',
  'ShiftLeft:2.25 KeyZ KeyX KeyC KeyV KeyB KeyN KeyM Comma Period Slash ShiftRight:2.75',
  'ControlLeft:1.25 MetaLeft:1.25 AltLeft:1.25 Space:6.25 AltRight:1.25 MetaRight:1.25 ControlRight:1.25 Fn:1.25',
].map((row, r) => {
  let right = -7.5 * unit;
  return row.split(' ').map(key => {
    const [code, width = 1] = key.split(':');
    right += width * unit;
    return { code, right, x: right - width * unit / 2, z: -.0375 + r * pitch, half: (width - 1) * unit / 2 };
  });
});
const keys = new Map(rows.flat().map(key => [key.code, key]));
function keyAt(x, z) {
  const row = rows[THREE.MathUtils.clamp(Math.floor((z + .04675) / pitch), 0, 4)];
  return row.find(key => x < key.right) || row.at(-1);
}

// Reaction strength per material: flat, and scaled by its own light map, which
// is dark under the middle of a cap and bright in the gaps.
const finishes = {
  M_KeyCaps: [.4, 1.2],
  M_KeyInk: [6, 0],
  M_KeyGlow: [1.3, 0],
  M_KeyLiner: [.2, 1.1],
};
const slots = 16;
const reach = .15;
const shared = `
  uniform int ledCount;
  uniform vec4 ledKeys[${slots}];  // x, z, half length, glow
  uniform vec2 ledWaves[${slots}]; // wave radius, travel
  varying vec2 ledAt;
`;
const reaction = `
  uniform vec2 ledGain;
  vec4 reaction() {
    vec4 sum = vec4(0.);
    for (int i = 0; i < ledCount; i++) {
      vec4 key = ledKeys[i];
      vec2 p = ledAt - key.xy;
      p.x -= clamp(p.x, -key.z, key.z);
      float d = length(p);
      float age = ledWaves[i].x / ${reach};
      float edge = (d - ledWaves[i].x) / .0115;
      float wave = (1. - age) * (1. - age) * exp(-edge * edge);
      float core = key.w * exp(-d * d / .00012);
      vec3 pink = vec3(1., .03, .47);
      sum += core * vec4(pink, 1.) + wave * vec4(mix(pink, vec3(0., .68, 1.), min(1., 3.2 * age)), 1.);
    }
    return sum / max(1., sum.a);
  }
`;

function lightKeys(keyboard) {
  const lights = {
    ledCount: { value: 0 },
    ledKeys: { value: Array.from({ length: slots }, () => new THREE.Vector4()) },
    ledWaves: { value: Array.from({ length: slots }, () => new THREE.Vector2()) },
  };
  for (const { geometry, material } of keyboard.children) {
    const gain = finishes[material.name];
    if (!gain) continue;
    // Each vertex takes the light of its key's LED. The tray and the strip
    // around the case have no key and are lit by position.
    const { position } = geometry.attributes;
    const travels = /Caps|Ink/.test(material.name) ? 1 : 0;
    const led = new Float32Array(position.count * 3);
    for (let i = 0; i < position.count; i++) {
      const x = position.getX(i);
      const z = position.getZ(i);
      const strip = Math.abs(x) > .141 || Math.abs(z) > .0445;
      const loose = material.name === 'M_KeyLiner' || material.name === 'M_KeyGlow' && strip;
      const at = loose ? { x, z } : keyAt(x, z);
      led.set([at.x, at.z, travels], i * 3);
    }
    geometry.setAttribute('led', new THREE.BufferAttribute(led, 3));

    material.onBeforeCompile = shader => {
      Object.assign(shader.uniforms, lights, { ledGain: { value: new THREE.Vector2(...gain) } });
      // Full 4 mm travel, square to the sloped plate.
      shader.vertexShader = `attribute vec3 led;\n${shared}` + shader.vertexShader.replace(
        '#include <begin_vertex>',
        `#include <begin_vertex>
         ledAt = led.xy;
         for (int i = 0; i < ledCount; i++) {
           if (distance(led.xy, ledKeys[i].xy) < .001) transformed -= led.z * ledWaves[i].y * vec3(0., .00398, .00042);
         }`
      );
      shader.fragmentShader = shared + reaction + shader.fragmentShader.replace(
        '#include <emissivemap_fragment>',
        `#include <emissivemap_fragment>
         vec4 led = reaction();
         totalEmissiveRadiance = totalEmissiveRadiance * (1. - led.a)
           + led.rgb * (ledGain.x + ledGain.y * totalEmissiveRadiance.b);`
      );
    };
  }
  return lights;
}

// Connected parts of a mesh, as a triangle list and bounds for each. Vertices
// split for shading still join their neighbours.
function parts({ index, attributes: { position } }) {
  const root = Array.from({ length: position.count }, (_, i) => i);
  const find = i => {
    while (root[i] !== i) i = root[i] = root[root[i]];
    return i;
  };
  const seen = new Map();
  for (let i = 0; i < position.count; i++) {
    const at = [position.getX(i), position.getY(i), position.getZ(i)].map(v => Math.round(v * 1e6)).join();
    if (seen.has(at)) root[i] = seen.get(at);
    else seen.set(at, i);
  }
  for (let i = 0; i < index.count; i += 3) {
    const a = find(index.getX(i));
    root[find(index.getX(i + 1))] = a;
    root[find(index.getX(i + 2))] = a;
  }
  const found = new Map();
  const point = new THREE.Vector3();
  for (let i = 0; i < index.count; i++) {
    const vertex = index.getX(i);
    const id = find(vertex);
    if (!found.has(id)) found.set(id, { triangles: [], bounds: new THREE.Box3() });
    const part = found.get(id);
    part.triangles.push(vertex);
    part.bounds.expandByPoint(point.fromBufferAttribute(position, vertex));
  }
  return [...found.values()];
}

// Put the left and right buttons on hinges at their rear edge. Each takes its
// dark lining along, which is only .3 mm below it.
function hingeButtons(mouse) {
  const hinges = [1, -1].map(side => {
    const hinge = new THREE.Group();
    hinge.position.set(0, .039, .0093);
    return { side, hinge };
  });
  for (const mesh of mouse.children.filter(({ material }) => /Panel|Recess/.test(material.name))) {
    const { geometry, material } = mesh;
    const rest = [];
    for (const { triangles, bounds } of parts(geometry)) {
      const { min, max } = bounds;
      const button = min.z > .008 && max.y - min.y > .02
        && hinges.find(({ side }) => side > 0 ? min.x > -.001 : max.x < .001);
      if (!button) {
        for (const vertex of triangles) rest.push(vertex);
        continue;
      }
      const part = new THREE.BufferGeometry();
      for (const [name, attribute] of Object.entries(geometry.attributes)) part.setAttribute(name, attribute);
      part.setIndex(triangles);
      const moved = new THREE.Mesh(part, material);
      moved.position.copy(button.hinge.position).negate();
      moved.receiveShadow = mesh.receiveShadow;
      moved.userData = mesh.userData;
      button.hinge.add(moved);
    }
    geometry.setIndex(rest);
  }
  mouse.add(...hinges.map(({ hinge }) => hinge));
  return hinges.map(({ hinge }) => ({ hinge, down: false, until: 0, travel: 0 }));
}

// A quick tap can start and end between two frames, so hold it long enough to see.
function hold(item, down) {
  if (down && !item.down) item.until = performance.now() + 70;
  item.down = down;
}
function ease(value, to, rate, dt) {
  const next = to + (value - to) * Math.exp(-rate * dt);
  return Math.abs(next - to) < .004 ? to : next;
}
// Critically damped: the mouse trails the pointer and settles without overshoot.
function follow(axis, to, dt) {
  const rate = 17;
  const offset = axis.at - to;
  const pull = axis.speed + rate * offset;
  const decay = Math.exp(-rate * dt);
  axis.at = to + (offset + pull * dt) * decay;
  axis.speed = (axis.speed - rate * pull * dt) * decay;
  if (Math.abs(axis.at - to) > .00002 || Math.abs(axis.speed) > .0004) return true;
  axis.at = to;
  axis.speed = 0;
  return false;
}

export function peripherals(model, invalidate, signal) {
  const lights = lightKeys(model.getObjectByName('Keyboard_Wooting_60HE'));
  const lit = new Map(); // keys that are down, glowing or sending out a wave
  let active = false;
  let last = null;

  const mouse = model.getObjectByName('Mouse_Superstrike');
  // The room's shadow map is baked at rest. lighting.js draws the shadow that moves.
  mouse.traverse(part => { part.castShadow = false; });
  const buttons = hingeButtons(mouse);
  const home = mouse.position.clone();
  const padCenter = model.getObjectByName('Mousepad_Star_Yume').position.x;
  let restX = home.x;
  const heading = 2 * Math.atan2(mouse.quaternion.y, mouse.quaternion.w);
  const desk = mouse.parent.getWorldPosition(new THREE.Vector3());
  const pointer = { x: 0, y: 0 };
  const across = { at: 0, speed: 0 };
  const along = { at: 0, speed: 0 };
  function placeMouse() {
    // The hand swings about the forearm: sideways moves also turn the mouse.
    const arm = .36;
    const turn = Math.asin(across.at / arm);
    const yaw = heading - turn;
    mouse.position.set(restX + across.at, home.y, home.z + along.at + arm * (1 - Math.cos(turn)));
    mouse.rotation.set(0, yaw, 0);
    mouseContact.value.set(desk.x + mouse.position.x, desk.z + mouse.position.z, Math.sin(yaw), Math.cos(yaw));
  }
  placeMouse();

  function strike(code) {
    const key = keys.get(code);
    if (!key) return;
    let state = lit.get(code);
    if (!state) {
      if (lit.size === slots) {
        const oldest = [...lit].find(([, { down }]) => !down);
        if (!oldest) return;
        lit.delete(oldest[0]);
      }
      state = { key, down: false, until: 0, travel: 0, glow: 0 };
      lit.set(code, state);
    }
    state.wave = 0;
    hold(state, true);
    invalidate();
  }
  function lift(code) {
    const state = lit.get(code);
    if (!state) return;
    hold(state, false);
    invalidate();
  }
  function release() {
    for (const code of lit.keys()) lift(code);
    for (const button of buttons) hold(button, false);
    invalidate();
  }

  function onKey(e) {
    if (!active || e.repeat) return;
    const { code } = e;
    const down = e.type === 'keydown';
    // macOS sends one event per Caps Lock toggle, never a pair.
    if (code === 'CapsLock' && /Mac/.test(navigator.platform)) {
      strike(code);
      lift(code);
      return;
    }
    // Windows reports AltGr as left Ctrl and right Alt.
    if (down && e.key === 'AltGraph') lift('ControlLeft');
    if (down) strike(code);
    // macOS drops the keyup of anything released while Command is held.
    else if (code.startsWith('Meta')) release();
    else lift(code);
  }
  function onPointer(e) {
    if (!e.isPrimary) return;
    pointer.x = THREE.MathUtils.clamp(2 * e.clientX / innerWidth - 1, -1, 1);
    pointer.y = THREE.MathUtils.clamp(2 * e.clientY / innerHeight - 1, -1, 1);
    if (!active) return;
    buttons.forEach((button, i) => hold(button, Boolean(e.buttons & 1 << i)));
    invalidate();
  }
  const options = { signal, passive: true };
  for (const type of ['keydown', 'keyup']) window.addEventListener(type, onKey, options);
  for (const type of ['pointermove', 'pointerdown', 'pointerup', 'pointercancel']) {
    window.addEventListener(type, onPointer, options);
  }
  window.addEventListener('blur', release, options);
  reduced.addEventListener('change', () => invalidate(), options);

  function tick(now) {
    const dt = last == null ? 1 / 60 : THREE.MathUtils.clamp((now - last) / 1000, 0, .05);
    const calm = reduced.matches;
    let moving = false;

    let keyboardChanged = false;
    let count = 0;
    for (const [code, state] of lit) {
      if (state.travel !== 1 || state.glow !== 1 || state.wave < reach || !state.down) keyboardChanged = true;
      const pressed = state.down || now < state.until;
      const to = pressed ? 1 : 0;
      state.travel = calm ? to : ease(state.travel, to, pressed ? 60 : 30, dt);
      state.glow = ease(state.glow, to, pressed ? 45 : 5.5, dt);
      state.wave = calm ? reach : Math.min(reach, state.wave + .34 * dt);
      if (state.travel !== to || state.glow !== to || state.wave < reach || pressed && !state.down) moving = true;
      else if (!pressed) {
        lit.delete(code);
        continue;
      }
      const { x, z, half } = state.key;
      lights.ledKeys.value[count].set(x, z, half, state.glow);
      lights.ledWaves.value[count++].set(state.wave, state.travel);
    }
    lights.ledCount.value = count;

    const x = across.at, z = along.at;
    let mouseChanged = false;
    for (const button of buttons) {
      const pressed = button.down || now < button.until;
      const to = pressed ? 1 : 0;
      if (to !== button.travel) mouseChanged = true;
      button.travel = calm ? to : ease(button.travel, to, pressed ? 70 : 32, dt);
      button.hinge.rotation.x = .025 * button.travel;
      if (button.travel !== to || pressed && !button.down) moving = true;
    }

    // About 13 by 10 cm of the pad, centred on the resting place.
    const tracking = active && !calm;
    if (calm) across.at = along.at = across.speed = along.speed = 0;
    const slides = [
      follow(across, tracking ? .065 * pointer.x : 0, dt),
      follow(along, tracking ? .048 * pointer.y : 0, dt),
    ];
    placeMouse();
    if (slides.includes(true)) moving = true;

    last = moving ? now : null;
    if (moving) invalidate();
    return { keyboard: keyboardChanged, mouse: mouseChanged || x !== across.at || z !== along.at };
  }

  function setActive(on, seated) {
    // Keep a rightward sweep in the desk shot. The overhead view has space
    // for the original resting place, clear of the face on the pad.
    restX = seated ? padCenter : home.x;
    if (on === active) return;
    active = on;
    if (on) invalidate();
    else release();
  }

  return { tick, setActive };
}
