import * as THREE from 'three';

// Some software compositors accept matrix3d, then discard perspective when
// painting and hit-testing. Probe an edge whose projected length halves.
function supportsProjection() {
  const probe = document.createElement('div');
  probe.style.cssText = `position:fixed;visibility:hidden;width:100px;height:1px;
    transform-origin:0 0;transform:matrix3d(1,0,0,.01,0,1,0,0,0,0,1,0,0,0,0,1)`;
  document.body.append(probe);
  const ok = Math.abs(probe.getBoundingClientRect().width - 50) < 1;
  probe.remove();
  return ok;
}

// The active glass is 596 × 335 mm, inset 7 mm from the bezel. The scene
// exports each stand and its housing as one mesh, in stand-local metres.
function monitor(model, name, element) {
  const stand = model.getObjectByName(name);
  const glass = stand.children.find(m => m.material?.name.startsWith('M_Screen'));
  const webcam = stand.children.find(m => m.name === 'Webcam');
  const landscape = stand.position.clone();
  const bezel = stand.children.filter(m => m.isMesh).map(mesh => {
    const { position, normal } = mesh.geometry.attributes;
    return { position, normal, rest: position.clone(), normals: normal.clone() };
  });
  const preview = document.createElement('canvas');
  const texture = new THREE.CanvasTexture(preview);
  texture.colorSpace = THREE.SRGBColorSpace;
  glass.material = new THREE.MeshBasicMaterial({ map: texture, toneMapped: false });
  glass.receiveShadow = glass.castShadow = false;
  const surface = new THREE.Matrix4();
  const matrix = new THREE.Matrix4();
  const center = new THREE.Vector3();
  let vertical;
  function orient(portrait) {
    if (vertical === portrait) return;
    if (vertical !== undefined) texture.dispose(); // WebGL texture dimensions are immutable.
    vertical = portrait;
    stand.position.copy(landscape);
    if (portrait) {
      // Bring the narrower panels together and clear the shelf behind them.
      stand.position.x += name === 'Monitor_Left' ? .145 : -.145;
      stand.position.z += .105;
    }
    for (const { position, normal, rest, normals } of bezel) {
      for (let i = 0; i < rest.count; i++) {
        const x = rest.getX(i), y = rest.getY(i), z = rest.getZ(i);
        if (y < .1 || z < -.031) continue; // Foot and rear support
        position.setXYZ(i, portrait ? .2955 - y : x, portrait ? .38 + x : y, z);
        normal.setXYZ(i, portrait ? -normals.getY(i) : normals.getX(i),
          portrait ? normals.getX(i) : normals.getY(i), normals.getZ(i));
      }
      position.needsUpdate = normal.needsUpdate = true;
    }
    if (webcam) webcam.position.y = portrait ? .691 : .471;
    const w = portrait ? .335 : .596, h = portrait ? .596 : .335;
    const y = portrait ? .38 : .2955;
    stand.updateWorldMatrix(true, true);
    center.set(0, y, .0125).applyMatrix4(stand.matrixWorld);
    surface.makeScale(w / (portrait ? 720 : 1280), -h / (portrait ? 1280 : 720), 1);
    surface.setPosition(-w / 2, y + h / 2, .0125);
    surface.premultiply(stand.matrixWorld);
    const { position, uv } = glass.geometry.attributes;
    for (let i = 0; i < position.count; i++) {
      uv.setXY(i, .5 + position.getX(i) / w, .5 + (position.getY(i) - y) / h);
    }
    uv.needsUpdate = true;
  }
  function project(view, perspective) {
    // Keep homogeneous W for browser hit-testing, selection and focus on
    // the oblique glass. The browser handles rasterization at native DPR.
    matrix.multiplyMatrices(view, surface);
    const e = matrix.elements;
    if (!perspective) {
      // Linearize the projection at the panel centre. With the long lens the
      // corners fall within the bezel even without a perspective divide.
      const x = element.offsetWidth / 2, y = element.offsetHeight / 2;
      const w = e[15] + x * e[3] + y * e[7];
      for (const i of [0, 1]) {
        const c = (e[i + 12] + x * e[i] + y * e[i + 4]) / w;
        e[i] = (e[i] - c * e[3]) / w;
        e[i + 4] = (e[i + 4] - c * e[7]) / w;
        e[i + 12] = c - x * e[i] - y * e[i + 4];
      }
      element.style.transform = `matrix(${e[0]},${e[1]},${e[4]},${e[5]},${e[12]},${e[13]})`;
      return;
    }
    matrix.multiplyScalar(1 / e[15]);
    e[2] = e[6] = e[14] = 0;
    e[8] = e[9] = e[11] = 0;
    e[10] = 1;
    e[15] = 1;
    element.style.transform = `matrix3d(${e.join(',')})`;
  }
  function paint(projects, index, covers) {
    // Small emissive version for distant, occluded or orbiting views.
    preview.width = vertical ? 360 : 640;
    preview.height = vertical ? 640 : 360;
    const ctx = preview.getContext('2d');
    ctx.fillStyle = '#010103';
    ctx.fillRect(0, 0, preview.width, preview.height);
    const current = projects[index];
    if (element.id === 'library') {
      ctx.font = 'bold 33px sans-serif';
      ctx.fillStyle = '#fff';
      ctx.fillText('Selected work', 28, 46);
      projects.forEach((p, i) => {
        const y = (vertical ? 95 : 48) * i + 72;
        if (i === index) {
          ctx.fillStyle = '#55241c';
          ctx.fillRect(12, y - 10, preview.width - 24, 46);
        }
        if (covers[i].naturalWidth) ctx.drawImage(covers[i], 19, y - 6, 55, 33);
        ctx.font = 'bold 23px sans-serif';
        ctx.fillStyle = '#eee';
        ctx.fillText(p.title, 80, y + 20);
      });
    } else {
      const art = covers[index];
      if (art.naturalWidth) ctx.drawImage(art, vertical ? 0 : 340, 0, 300, 149);
      const y = vertical ? 240 : 79;
      ctx.fillStyle = '#fff';
      ctx.font = 'bold 44px sans-serif';
      ctx.fillText(current.title, 24, y);
      ctx.font = '24px sans-serif';
      ctx.fillStyle = '#ffb090';
      ctx.fillText(current.stack, 24, y + 42);
      ctx.fillStyle = '#ddd';
      ctx.font = 'bold 20px sans-serif';
      let line = '', top = y + 105;
      for (const word of current.summary.split(' ')) {
        if (ctx.measureText(line + word).width > preview.width - 48) {
          ctx.fillText(line, 24, top);
          line = '';
          top += 26;
        }
        line += word + ' ';
      }
      ctx.fillText(line, 24, top);
      ctx.fillStyle = '#ff9c73';
      ctx.fillRect(24, preview.height - 65, 155, 44);
      ctx.fillStyle = '#190d0a';
      ctx.fillText('Source code', 40, preview.height - 36);
    }
    texture.needsUpdate = true;
  }
  return { orient, center, project, paint, texture };
}

export function createDisplays(model, projects, onLayout, invalidate, signal) {
  const perspective = supportsProjection();
  const root = document.documentElement;
  const host = document.querySelector('#displays');
  const screens = ['library', 'work'].map((id, i) =>
    monitor(model, i ? 'Monitor_Right' : 'Monitor_Left', document.getElementById(id)));
  const view = new THREE.Matrix4();
  const chair = model.getObjectByName('OfficeChair_Main');
  const mic = model.getObjectByName('Microphone_BoomArm');
  const covers = [...host.querySelectorAll('li img')];
  let single, portrait, seated, active = 0, project = 0;
  let paintKey;
  for (const img of covers) {
    if (!img.complete) img.addEventListener('load', () => {
      for (const screen of screens) screen.paint(projects, project, covers);
      invalidate();
    }, { signal, once: true });
  }
  function layout(width, height, destination, selected, detail) {
    seated = destination === 'desk';
    chair.visible = !(seated || destination === 'keys');
    mic.rotation.y = seated || destination === 'keys' ? 1.4 : 0;
    single = width < 1110 || height < 650;
    portrait = seated && single && width < height * .9;
    active = detail ? 1 : 0;
    project = selected;
    root.toggleAttribute('data-single', single);
    root.toggleAttribute('data-portrait', portrait);
    onLayout();
    const key = `${portrait}:${project}`;
    if (paintKey !== key) {
      for (const screen of screens) {
        screen.orient(portrait);
        screen.paint(projects, project, covers);
      }
      paintKey = key;
    }
    if (!seated) host.removeAttribute('data-mounted');
  }
  function shot(width, height) {
    if (!single) {
      return [-1.214, 1.046, -1.405, 10.4, 10, perspective ? 1.32 : 22, perspective ? 1.49 : 1.39,
        width / 2, height * .39, Math.min(width, height * 1.69)];
    }
    const at = screens[active].center;
    const size = portrait ? Math.min(width * .91, (height - 112) * .54)
      : Math.min(width * .92, (height - (height <= 460 ? 64 : 152)) * 1.7);
    return [at.x, at.y, at.z, active ? -5 : 26, perspective ? portrait ? 2 : 5 : 0, .94,
      portrait ? .335 : .596, width / 2, height * (height <= 460 ? .55 : portrait ? .49 : .465), size];
  }
  function draw(camera, width, height, moving, span, deskVisible) {
    if (!seated) return;
    view.set(width / 2, 0, 0, width / 2, 0, -height / 2, 0, height / 2,
      0, 0, 1, 0, 0, 0, 0, 1).multiply(camera.projectionMatrix).multiply(camera.matrixWorldInverse);
    for (const screen of screens) screen.project(view, perspective);
    // Replace the small previews once the glass is clear of the shelves,
    // before the final approach makes the difference in type size visible.
    host.toggleAttribute('data-approach', deskVisible && perspective && moving && camera.position.z > -.77
      && camera.position.x < -.45 && span < (single ? .88 : 2.45));
    if (!moving && !host.hasAttribute('data-mounted')) {
      host.setAttribute('data-mounted', '');
      host.dispatchEvent(new Event('mounted'));
    }
  }
  return { layout, shot, draw, dispose: () => screens.forEach(s => s.texture.dispose()) };
}
