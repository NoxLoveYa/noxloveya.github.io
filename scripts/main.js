import { intro, projects, email } from '../projects.js';

const $ = selector => document.querySelector(selector);
const root = document.documentElement;
const pageTitle = document.title;
const back = $('#back');
const poster = $('#poster');
const canvas = $('#scene');
const [status, progress] = $('#status').children;
const displays = $('#displays');
const pins = $('#points');
const library = $('#library');
const work = $('#work');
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
$('#about .contact').firstChild.textContent = email;
for (const link of document.querySelectorAll('a[href^="mailto:"]')) link.href = `mailto:${email}`;
const choices = projects.map(project => {
  const item = document.createElement('li');
  const link = document.createElement('a');
  link.innerHTML = '<img alt=""><strong></strong><span></span><svg aria-hidden="true"><use href="#arrow"/></svg>';
  link.querySelector('img').src = `./assets/work/${project.id}.webp`;
  link.querySelector('strong').textContent = project.title;
  link.querySelector('span').textContent = project.category;
  item.append(link);
  $('#library ol').append(item);
  return link;
});

let viewer, page, lastHash, detail;
let selected = 0;
let returnTo = 'room';
const projectPath = index => `#${page === 'read' ? 'read/' : ''}${projects[index].id}`;
const step = dir => (selected + projects.length + dir) % projects.length;
const narrow = matchMedia('(max-width: 760px)');
function layout() {
  const single = page === 'desk' ? root.hasAttribute('data-single') : narrow.matches;
  library.inert = single && detail;
  work.inert = single && !detail;
  const reading = page === 'read';
  const list = single && detail;
  const goBack = page === 'about' || page === 'hardware' ? returnTo : 'room';
  back.href = list ? (reading ? '#read' : '#desk') : `#${goBack}`;
  $('#back span').textContent = list ? 'Projects' : goBack === 'room' ? 'Room' : goBack.startsWith('read') ? 'Projects' : 'Desk';
  if (page === 'read') {
    library.hidden = library.inert;
    work.hidden = work.inert;
  } else {
    library.hidden = work.hidden = false;
  }
}
narrow.addEventListener('change', layout);

// Until the first camera move finishes the browser cannot focus a hidden
// screen. Leave focus alone if the visitor moved to the header in the meantime.
displays.addEventListener('mounted', () => {
  if (document.activeElement === document.body || document.activeElement === $('#work-link')) {
    $(detail ? '#project-title' : '#library h2').focus({ preventScroll: true });
  }
});

function showProject() {
  const current = projects[selected];
  choices.forEach((choice, i) => {
    choice.href = projectPath(i);
    if (i === selected) choice.setAttribute('aria-current', 'true');
    else choice.removeAttribute('aria-current');
  });
  $('#project-title').textContent = current.title;
  $('#art').src = choices[selected].querySelector('img').src;
  $('#stack').textContent = current.stack;
  $('.summary').textContent = current.summary;
  $('.detail').textContent = current.detail;
  $('#repo').href = current.repo;
  $('#demo').hidden = !current.demo;
  $('#demo').href = current.demo || '';
  $('#next').href = projectPath(step(1));
  $('#announcement').textContent = `${current.title}. ${current.summary}`;
  work.scrollTop = 0;
}

function showHardware(hash) {
  const pc = hash === 'pc', gpu = hash === 'gpu';
  $('#angles').hidden = !gpu;
  $('#card-link').hidden = !pc;
  $('#hardware [href="#desk"]').hidden = pc;
  $('#hardware h2').textContent = gpu ? 'Gaming Trio' : pc ? 'Inside the PC' : 'On my desk';
  $('#hardware p').textContent = gpu ? 'MSI GeForce RTX 5080 Gaming Trio. Drag to turn it over or zoom in for a closer look.' : pc
    ? 'MSI GeForce RTX 5080 Gaming Trio in a Lian Li O11 Vision.'
    : 'Try typing on your keyboard or moving your pointer. Watch the Wooting 60HE and Superstrike respond.';
  $('#inspect').href = pc ? '#keys' : '#pc';
  $('#inspect').textContent = pc ? 'Keyboard & mouse →' : 'Inside the PC →';
}

function showRoomView() {
  $('footer').hidden = page === 'read' || !viewer;
  viewer?.show(page === 'hardware' ? lastHash : page, selected, detail);
}

function navigate() {
  const hash = location.hash.slice(1);
  const id = hash.replace(/^read\//, '');
  const index = projects.findIndex(p => p.id === id);
  const previous = page;
  const hardware = ['keys', 'pc', 'gpu'].includes(hash);
  const staticView = root.hasAttribute('data-static');
  const desk = index >= 0 || ['desk', 'projects'].includes(hash);
  page = hash === 'read' || hash.startsWith('read/') || (staticView && (desk || hardware)) ? 'read'
    : desk ? 'desk' : hardware ? 'hardware' : hash === 'about' ? 'about' : 'room';
  detail = index >= 0;
  if (detail) selected = index;
  if (previous && ['room', 'desk', 'read'].includes(previous)) returnTo = lastHash || 'room';
  lastHash = hash;
  root.dataset.page = page;
  root.toggleAttribute('data-detail', detail);
  const reading = page === 'read';
  const seated = page === 'desk';
  const browsing = reading || seated;
  $('#intro').hidden = page !== 'room';
  $('#viewer').inert = reading;
  canvas.tabIndex = browsing ? -1 : 0;
  canvas.setAttribute('aria-label', hash === 'gpu' ? 'Rotate the MSI RTX 5080 Gaming Trio' : 'Explore the room');
  pins.hidden = page !== 'room';
  displays.hidden = !browsing;
  $('#panel').hidden = !['hardware', 'about'].includes(page);
  $('#about').hidden = page !== 'about';
  $('#hardware').hidden = page !== 'hardware';
  $('#desk-tools').hidden = !seated;
  $('.tools').hidden = seated;
  $('.hints').hidden = page !== 'room';
  (page === 'hardware' && hash === 'keys' ? $('#hardware') : $('#about')).append($('#pad-credit'));
  if (page === 'hardware') showHardware(hash);
  if (browsing) showProject();
  const fromText = page === 'about' && returnTo.startsWith('read');
  const alternate = seated || staticView || page === 'room';
  $('#work-link').href = alternate ? `#read${detail ? '/' + id : ''}`
    : (reading && detail || fromText && returnTo.startsWith('read/')) ? `#${projects[selected].id}` : '#desk';
  $('#work-link').hidden = (reading || fromText) && staticView;
  $('#work-link span').textContent = seated ? 'Text view' : reading || fromText ? 'Desk' : 'Projects';
  back.hidden = page === 'room';
  const heading = $('#panel > :not([hidden]) h2');
  document.title = page === 'room' ? pageTitle : page === 'about' ? heading.textContent
    : `${detail ? projects[selected].title : heading?.textContent || 'Projects'} — Ewan`;
  if (previous !== page || hardware || reading && detail) displays.scrollTop = $('#panel').scrollTop = 0;
  showRoomView();
  layout();
  if (browsing && (previous !== page || library.inert || work.inert || reading)) {
    const focus = detail ? $('#project-title') : previous === page ? choices[selected] : $('#library h2');
    focus.focus({ preventScroll: true });
    if (reading && !detail && previous === page) choices[selected].scrollIntoView({ block: 'nearest' });
  } else if ((previous !== page || hardware) && previous) {
    (heading || (staticView ? $('#browse') : $('#desk'))).focus({ preventScroll: true });
  }
}

window.addEventListener('hashchange', navigate);
window.addEventListener('keydown', event => {
  if (event.ctrlKey || event.altKey || event.metaKey || event.defaultPrevented) return;
  if (event.key === 'Escape') {
    if (page !== 'room') back.click();
    else viewer?.reset();
    return;
  }
  if (page !== 'desk' || !['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(event.key)) return;
  event.preventDefault();
  const next = step(['ArrowDown', 'ArrowRight'].includes(event.key) ? 1 : -1);
  if (work.inert) {
    selected = next;
    showProject();
    choices[next].focus();
  } else {
    location.hash = projectPath(next);
    if (!library.inert) choices[next].focus({ preventScroll: true });
  }
});
navigate();

if (matchMedia('(pointer: coarse)').matches) $('#zoom-hint').textContent = 'Pinch to zoom';
poster.addEventListener('error', () => { poster.hidden = true; });
if (poster.complete && !poster.naturalWidth) poster.hidden = true;
function useStaticView() {
  if (root.hasAttribute('data-static')) return;
  viewer?.dispose();
  viewer = null;
  root.removeAttribute('data-live');
  root.removeAttribute('data-portrait');
  root.removeAttribute('data-single');
  root.dataset.static = '';
  $('#desk').hidden = canvas.hidden = true;
  $('#browse').className = 'action';
  $('#browse').firstChild.textContent = 'Browse projects';
  poster.hidden = poster.complete && !poster.naturalWidth;
  status.textContent = progress.textContent = '';
  navigate();
}

async function loadRoom() {
  // Keep the room in the back buffer while just the peripherals change.
  const gl = canvas.getContext('webgl2', { alpha: true, antialias: true, preserveDrawingBuffer: true });
  if (!gl) return useStaticView();
  canvas.addEventListener('webglcontextlost', useStaticView, { once: true });
  status.textContent = 'Loading room…';
  const { createRoom } = await import('./room.js');
  let downloaded = 0;
  const room = await createRoom(canvas, gl, projects, percent => {
    if (gl.isContextLost() || percent === downloaded) return;
    downloaded = percent;
    // Keep individual percentages out of the live region's announcements.
    progress.textContent = percent === 100 ? '' : ` ${percent}%`;
    if (percent === 100) status.textContent = 'Preparing room…';
  }, layout);
  if (gl.isContextLost()) return room.dispose();
  viewer = room;
  root.dataset.live = '';
  poster.hidden = true;
  canvas.hidden = false;
  status.textContent = progress.textContent = '';
  // The download can finish while someone is reading a project or tabbing
  // through links. Mount the scene without replaying the route or moving focus.
  showRoomView();
}
// A direct text link needs neither Three.js nor the room download.
function start() {
  if (page === 'read' || (page === 'about' && returnTo.startsWith('read'))) return;
  window.removeEventListener('hashchange', start);
  loadRoom().catch(error => {
    console.warn('Using the still room view.', error);
    useStaticView();
  });
}
window.addEventListener('hashchange', start);
start();
