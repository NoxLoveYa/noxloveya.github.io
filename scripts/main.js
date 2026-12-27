import { intro, projects } from '../projects.js';

const $ = selector => document.querySelector(selector);
const root = document.documentElement;
const pageTitle = document.title;
const index = $('#index ol');
const back = $('#back');
const poster = $('#poster');
const canvas = $('#scene');
const status = $('#status');
let viewer;

const clock = new Intl.DateTimeFormat('en-GB', {
  timeZone: 'Europe/Paris', hour: '2-digit', minute: '2-digit',
});
let clockTimer;
function tellTime() {
  clearTimeout(clockTimer);
  if (document.hidden) return;
  const local = clock.format(new Date());
  const [hour, minute] = local.split(':').map(Number);
  $('time').textContent = local;
  $('#hour').setAttribute('transform', `rotate(${hour * 30 + minute / 2} 12 12)`);
  $('#minute').setAttribute('transform', `rotate(${minute * 6} 12 12)`);
  clockTimer = setTimeout(tellTime, 60000 - Date.now() % 60000);
}
tellTime();
document.addEventListener('visibilitychange', tellTime);

$('#about p').textContent = intro;
for (const project of projects) {
  const item = document.createElement('li');
  const link = document.createElement('a');
  link.href = `#${project.id}`;
  link.innerHTML = '<strong></strong><span></span><svg aria-hidden="true"><use href="#arrow"/></svg>';
  link.querySelector('strong').textContent = project.title;
  link.querySelector('span').textContent = project.category;
  item.append(link);
  index.append(item);
}

function showProject(project) {
  const next = projects[(projects.indexOf(project) + 1) % projects.length];
  $('#project h2').textContent = project.title;
  $('.category').textContent = project.category;
  $('.summary').textContent = project.summary;
  $('.detail').textContent = project.detail;
  $('#repo').href = project.repo;
  $('#demo').hidden = !project.demo;
  $('#demo').href = project.demo || '';
  $('#next').href = `#${next.id}`;
  $('#next span').textContent = `Next: ${next.title}`;
}

let page;
let returnTo = 'room';
let lastProject;
function navigate() {
  const id = location.hash.slice(1);
  const project = projects.find(p => p.id === id);
  const previous = page;
  page = project ? 'project' : ['projects', 'about', 'desk'].includes(id) ? id : 'room';
  if (page === 'desk' && root.hasAttribute('data-static')) page = 'projects';
  if (previous === 'room' || previous === 'desk') returnTo = previous;
  if (page === 'desk' || !viewer) returnTo = 'room';

  root.dataset.page = page;
  $('#intro').hidden = page !== 'room';
  $('#panel').hidden = ['room', 'desk'].includes(page);
  $('#index').hidden = page !== 'projects';
  $('#about').hidden = page !== 'about';
  $('#project').hidden = !project;
  const creditHost = project?.id === 'native-ui-kit' ? $('#project') : $('#about');
  creditHost.append($('#pad-credit'));
  if (project) {
    showProject(project);
    lastProject = project.id;
  }
  back.hidden = page === 'room';
  back.href = `#${returnTo}`;
  $('#back span').textContent = returnTo === 'desk' ? 'Desk' : 'Room';
  for (const link of document.querySelectorAll('nav a')) {
    if (link.hash === `#${page}`) link.setAttribute('aria-current', 'page');
    else link.removeAttribute('aria-current');
  }
  const heading = $('#panel > :not([hidden]) h2');
  document.title = page === 'room' ? pageTitle : `${heading?.textContent || 'Desk'} — Nox`;
  $('#panel').scrollTop = 0;
  viewer?.show(project?.id || page);
  if (previous === 'project' && page === 'projects') {
    const active = index.querySelector(`a[href="#${lastProject}"]`);
    active.focus({ preventScroll: true });
    active.scrollIntoView({ block: 'nearest' });
  } else if (previous) {
    const focus = heading || (page === 'desk' ? back : $(`nav a[href="#${previous}"]`)) || (viewer ? canvas : $('#browse'));
    focus.focus({ preventScroll: true });
  }
}

window.addEventListener('hashchange', navigate);
window.addEventListener('keydown', event => {
  if (event.key === 'Escape') {
    if (page !== 'room') back.click();
    else viewer?.reset();
  }
});
navigate();

if (matchMedia('(pointer: coarse)').matches) {
  $('#zoom-hint').textContent = 'Pinch to zoom';
  $('#click-hint').textContent = 'Tap an object for a project';
}
poster.addEventListener('error', () => { poster.hidden = true; });
if (poster.complete && !poster.naturalWidth) poster.hidden = true;

// On browsers without WebGL the square overview is still a project map.
// Positions are percentages of #frame, not of the browser window.
const stillMap = {
  lampkey: [47.3, 40.7],
  'opencode-gui': [45.2, 34.6],
  'machine-queue': [60, 44.8],
  'fluid-fabric': [38.7, 58.2],
  glyph: [25, 40.4],
  'blender-dev-agents': [60.7, 68.2],
  'cycles-deflicker': [14.8, 41.5],
};
function useStaticView() {
  if (root.hasAttribute('data-static')) return;
  viewer?.dispose();
  viewer = null;
  root.removeAttribute('data-live');
  root.dataset.static = '';
  $('#browse').hidden = false;
  $('#desk').hidden = canvas.hidden = $('footer').hidden = true;
  poster.hidden = poster.complete && !poster.naturalWidth;
  status.textContent = '';
  for (const { id, title } of projects) {
    if (!stillMap[id]) continue;
    const [x, y] = stillMap[id];
    const link = document.createElement('a');
    link.href = `#${id}`;
    link.className = 'point';
    link.setAttribute('aria-label', title);
    link.style.left = `${x}%`;
    link.style.top = `${y}%`;
    $('#frame').append(link);
  }
  if (page === 'desk' || returnTo === 'desk') navigate();
}

async function loadRoom() {
  const gl = canvas.getContext('webgl2', { alpha: true, antialias: true });
  if (!gl) return useStaticView();
  canvas.addEventListener('webglcontextlost', useStaticView, { once: true });
  status.textContent = 'Loading room…';
  const { createRoom } = await import('./room.js');
  const room = await createRoom(canvas, gl, projects, percent => {
    if (!gl.isContextLost()) status.textContent = `Loading room… ${percent}%`;
  });
  if (gl.isContextLost()) return room.dispose();
  viewer = room;
  root.dataset.live = '';
  viewer.show(page === 'project' ? location.hash.slice(1) : page);
  status.textContent = '';
  poster.hidden = $('#browse').hidden = true;
  canvas.hidden = $('footer').hidden = $('#desk').hidden = false;
}
loadRoom().catch(error => {
  console.warn('Using the still room view.', error);
  useStaticView();
});
