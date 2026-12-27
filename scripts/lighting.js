import * as THREE from 'three';

// The mouse on its pad: world x and z, then the direction of its nose.
// peripherals.js moves it.
export const mouseContact = { value: new THREE.Vector4(-.65, -1.18, -.276, -.961) };

// Broad occlusion under the furniture, in addition to the key's shadow map.
// World space keeps the contacts fixed when the camera or the cutaway changes.
const contact = `
  varying vec3 roomPosition;
  uniform vec4 mouse;
  float shade(vec2 p, vec2 extent, float blur) {
    return 1.0 - smoothstep(0.0, blur, length(max(abs(p) - extent, 0.0)));
  }
  vec2 fromMouse(vec2 p) {
    p -= mouse.xy;
    return vec2(p.x * mouse.w - p.y * mouse.z, dot(p, mouse.zw));
  }
  float contact(vec3 p) {
    float ao = 1.0;
    if (p.y < .06) {
      ao -= .79 * shade(p.xz - vec2(-.68, .88), vec2(.91, .66), .32);
      ao -= .68 * shade(p.xz - vec2(-1.09, -1.32), vec2(.67, .27), .54);
      ao -= .69 * shade(p.xz - vec2(-.05, -1.37), vec2(.14, .22), .18);
      ao -= .58 * shade(p.xz - vec2(1.62, .98), vec2(.23, .47), .33);
      ao -= .62 * shade(p.xz - vec2(1.03, .99), vec2(.06), .42);
      ao -= .62 * shade(p.xz - vec2(-1.31, -.35), vec2(.08), .45);
    }
    if (p.x < -1.93 || p.z < -1.63) {
      ao *= .48 + .52 * smoothstep(.0, 1.24, p.y);
      ao *= .7 + .3 * smoothstep(.0, .4, length(p.xz - vec2(-1.95, -1.65)));
    }
    if (p.z < -1.63) {
      ao *= 1.0 - .46 * shade(p.xy - vec2(-1.48, 1.85), vec2(.35, .39), .29);
      ao *= 1.0 - .48 * shade(p.xy - vec2(-1.08, .73), vec2(.76, .12), .45);
    }
    if (p.x < -1.93) {
      ao *= 1.0 - .55 * shade(p.zy - vec2(.85, .58), vec2(.72, .43), .32);
    }
    if (p.y > .48 && p.y < .61) {
      ao *= 1.0 - .68 * shade(p.xz - vec2(-1.34, .87), vec2(.23, .6), .28);
      ao *= 1.0 - .68 * shade(p.xz - vec2(-.1, .87), vec2(.21, .64), .13);
    }
    if (abs(p.y - 1.0245) < .02 && p.x < -1.64) {
      ao *= 1.0 - .84 * shade(p.xz - vec2(-1.8, .33), vec2(.058, .126), .041);
      ao *= 1.0 - .77 * shade(p.xz - vec2(-1.8, .59), vec2(.03), .052);
      ao *= 1.0 - .71 * shade(p.xz - vec2(-1.8, 1.18), vec2(.058), .057);
      ao *= 1.0 - .73 * shade(p.xz - vec2(-1.8, 1.45), vec2(.065), .045);
    }
    if (abs(p.y - .75) < .02) {
      ao *= 1.0 - .84 * shade(p.xz - vec2(1.76, .97), vec2(.105, .26), .065);
      ao *= 1.0 - .62 * shade(p.xz - vec2(1.57, 1.03), vec2(.102, .16), .045);
      ao *= 1.0 - .87 * shade(p.xz - vec2(-1.16, -1.105), vec2(.141, .054), .034);
      ao *= 1.0 - .7 * shade(fromMouse(p.xz), vec2(.022, .046), .029);
      // The key's shadow of the mouse, which the baked shadow map can't follow.
      ao *= 1.0 - .36 * shade(fromMouse(p.xz + vec2(.0128, .01)), vec2(.024, .052), .022);
    }
    return max(.13, ao);
  }
`;

function ground(material) {
  material.onBeforeCompile = shader => {
    shader.uniforms.mouse = mouseContact;
    shader.vertexShader = 'varying vec3 roomPosition;\n' + shader.vertexShader.replace(
      '#include <project_vertex>',
      '#include <project_vertex>\nroomPosition = (modelMatrix * vec4(transformed, 1.)).xyz;'
    );
    shader.fragmentShader = contact + shader.fragmentShader.replace(
      '#include <opaque_fragment>',
      `outgoingLight *= contact(roomPosition);
       // LED spill belongs on the desk, even from a low viewing angle.
       if (abs(roomPosition.y - .7505) < .002) {
         vec2 key = roomPosition.xz - vec2(-1.16, -1.105);
         float spill = shade(key, vec2(.135, .05), .095);
         vec3 led = mix(vec3(.39, .03, 1.), vec3(.05, .43, 1.), smoothstep(-.12, .09, key.x));
         outgoingLight += .065 * led * spill * spill;
       }
       #include <opaque_fragment>`
    );
  };
}

function halo(color, size) {
  const glow = new THREE.Mesh(new THREE.PlaneGeometry(size, size), new THREE.ShaderMaterial({
    uniforms: { tint: { value: new THREE.Color(color) } },
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `
      varying vec2 v;
      void main() {
        v = uv - .5;
        vec4 pt = modelViewMatrix * vec4(0.,0.,0.,1.);
        pt.xy += position.xy;
        pt.z += .11;
        gl_Position = projectionMatrix * pt;
      }`,
    fragmentShader: `
      uniform vec3 tint;
      varying vec2 v;
      void main() {
        float s = max(0., 1. - 2. * length(v));
        gl_FragColor = vec4(tint, .46 * s*s*s);
      }`,
  }));
  glow.renderOrder = 2;
  return glow;
}

export function lightRoom(scene, model, renderer) {
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.04;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.shadowMap.autoUpdate = false;
  renderer.shadowMap.needsUpdate = true;
  const key = new THREE.DirectionalLight(0xffbb7b, 1.24);
  key.position.set(3.2, 5, 2.5);
  key.castShadow = true;
  key.shadow.mapSize.setScalar(1536);
  Object.assign(key.shadow.camera, { near: .2, far: 12, left: -3, right: 3, top: 3.6, bottom: -3 });
  key.shadow.bias = -.00025;
  key.shadow.normalBias = .006;
  key.shadow.radius = 4;
  scene.add(key, new THREE.HemisphereLight(0xffe6da, 0xffa06b, .7));

  const tuned = new Set();
  model.traverse(mesh => {
    if (!mesh.isMesh) return;
    const m = mesh.material;
    mesh.receiveShadow = !m.transparent;
    mesh.castShadow = !m.transparent && !/Wall|WhiteShell|OakFloor/.test(m.name);
    if (tuned.has(m)) return;
    tuned.add(m);
    if (/OakFloor|Rug|WallGrey|WallTeal|SheetGreen|WoodOak|BlackCard|BlackMetal|DeskTop|PadYume/.test(m.name)) ground(m);
    if (m.transparent) m.depthWrite = false;
    if (m.metalness > .55) m.metalness *= .49;
    // Keep dark finishes distinct even in the unlit parts of the PC and chairs.
    if (/BlackMetal|AluBlack|BlackPlastic|DeskTop|DeskFrame/.test(m.name)) m.color.multiplyScalar(2.6);
    if (/Black|ChairMesh|CaseMesh|RadFins|DeskTop|DeskFrame|KeyCase/.test(m.name)) {
      m.emissive.set(0x17141c);
      m.emissiveIntensity = .76;
    }
    if (m.name === 'M_WallTeal') m.color.multiplyScalar(1.34);
    if (m.name === 'M_GlassTint') m.color.set(0x685d85);
    if (m.name === 'M_Mirror') {
      m.color.set(0x637581);
      m.roughness = .28;
    }
    if (m.name === 'M_KeyCaps') m.color.multiplyScalar(.52);
    // Soften the point-source reflection over the print in the top-down shot.
    if (m.name === 'M_PadYume') m.roughness = .33;
    // At grazing angles a fin's side can be narrower than a single MSAA
    // sample. Its extrapolated depth can cut lines across the fan in front.
    if (m.name === 'M_GpuFins') {
      m.onBeforeCompile = shader => {
        shader.fragmentShader = shader.fragmentShader.replace('#include <normal_fragment_begin>',
          `#include <normal_fragment_begin>
           if (abs(dot(normal, normalize(vViewPosition))) < .125) discard;`);
      };
    }
    if (/Screen|FanSL|KeyGlow|KeyCaps|KeyLiner|GlowRGB|GpuEdge/.test(m.name)) {
      m.toneMapped = false;
      m.emissiveIntensity *= /Screen/.test(m.name) ? .78 : 1.22;
      if (m.emissiveMap) m.emissiveMap.anisotropy = 4;
    }
    if (m.name === 'M_GlowOrange') m.emissiveIntensity = 2.4;
  });

  function practical(x, y, z, color, intensity, distance, glow = 0) {
    const light = new THREE.PointLight(color, intensity, distance);
    light.position.set(x, y, z);
    if (glow) light.add(halo(color, glow));
    scene.add(light);
    return light;
  }
  const globe = practical(-1.67, 1.43, -1.11, 0xff854e, .79, 1.85, 1.36);
  const bedside = practical(-1.8, 1.27, 1.18, 0xffb069, .39, 1.6, 1.1);
  bedside.children[0].position.y = .092;
  // Two low-intensity pools of reflected OLED light. Keep the surrounding
  // materials in the ACES pass, and the displays themselves in sRGB.
  practical(-1.46, 1.02, -1.18, 0xffc5b7, .105, .78);
  const screen = practical(-.91, 1.01, -1.25, 0xa2bdff, .18, 1.12);
  const colours = [0x9baeff, 0xffc690, 0x80eaff, 0x84e7bf, 0xc499ff, 0xfeb49a];
  practical(-.14, .87, -1.28, 0x985aff, .18, .94);
  practical(1.65, 1.07, 1.49, 0xffbf78, .35, 1.18, .84);

  // Soft footprint of the plinth on the transparent stage.
  const shadow = new THREE.Mesh(new THREE.PlaneGeometry(7, 7), new THREE.ShaderMaterial({
    depthWrite: false, transparent: true,
    vertexShader: `
      varying vec2 p;
      void main() {
        p = position.xy;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.);
      }`,
    fragmentShader: `
      varying vec2 p;
      void main() {
        float d = length(max(abs(p) - vec2(2.03, 1.73), 0.));
        gl_FragColor = vec4(.04,.018,.012,.82 * exp(-4.5 * d));
      }`,
  }));
  shadow.rotation.x = -Math.PI / 2;
  shadow.position.y = -.145;
  scene.add(shadow);
  // Keep the shader light count fixed across cutaways.
  const brightness = globe.intensity;
  return (north, project) => {
    screen.color.setHex(colours[project] ?? colours[0]);
    globe.intensity = north ? brightness : 0;
    globe.children[0].visible = north;
  };
}
