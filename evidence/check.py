"""Run from the repository root; see README.md for browser dependencies."""
import argparse
import io
import json
import statistics
import subprocess
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def shot(name):
    page.screenshot(path=out / f'{name}.jpg', quality=94)


def region(x, y, width, height):
    data = page.screenshot(clip=dict(x=x, y=y, width=width, height=height))
    return Image.open(io.BytesIO(data)).convert('RGB')


def difference(a, b):
    # Ignore subpixel antialiasing noise along the edge of a cropped redraw.
    return ImageChops.difference(a, b).convert('L').point(lambda p: 255 if p > 14 else 0).getbbox()


def settled(route):
    page.wait_for_function("""route => location.hash === '#' + route &&
        document.querySelector('#scene[data-settled]') &&
        (route === 'desk' ? displays.hasAttribute('data-mounted') && !library.inert && !document.documentElement.hasAttribute('data-detail')
          : route === 'about' ? !about.hidden
          : ['keys','pc','gpu'].includes(route) ? document.querySelector('#hardware h2').textContent ===
             ({keys:'On my desk',pc:'Inside the PC',gpu:'Gaming Trio'})[route]
          : displays.hasAttribute('data-mounted') && !work.inert &&
             library.querySelector('[aria-current]').hash === location.hash)""", arg=route)
    page.evaluate('document.fonts.ready')


def check_links():
    assert page.locator('h1').text_content() == 'Ewan' and 'Ewan' in page.title()
    assert page.locator('#about h2').text_content() == 'About Ewan'
    assert page.locator('#about .contact').inner_text().strip() == 'ewan.rondeau@gmail.com'
    assert page.locator('a[href="mailto:ewan.rondeau@gmail.com"]').count() == 3
    assert page.locator('a[href="https://github.com/NoxLoveYa"]').count() == 2
    assert page.locator('#pad-credit a').evaluate_all('links => links.map(a=>a.hostname)') == [
        'wallhack.com', 'oo6-oroku.tumblr.com']


def audit(name):
    if not args.axe:
        return
    if not page.evaluate('!!window.axe'):
        page.add_script_tag(path=args.axe)
    issues = page.evaluate('''async () => (await axe.run()).violations.map(v =>
        [v.id,v.nodes.map(n => n.target)])''')
    results.setdefault('axe', {})[name] = issues
    assert not issues, issues


def loads():
    return page.evaluate('''() => ({
        firstContentfulPaintMs: Math.round(performance.getEntriesByName('first-contentful-paint')[0]?.startTime),
        observedReadyMs: Math.round(performance.now()),
        resourceBytes: performance.getEntriesByType('resource').reduce((n,r)=>n+r.encodedBodySize,0),
        roomBytes: performance.getEntriesByType('resource').find(r=>r.name.endsWith('room.glb'))?.encodedBodySize || 0
    })''')


def check_screen(selector):
    bounds = page.locator(selector).evaluate('''s => {
        const {left,top,right,bottom}=s.getBoundingClientRect();
        return [Math.round(left),Math.round(top),Math.round(right),Math.round(bottom),
                s.scrollHeight-s.clientHeight,s.scrollWidth-s.clientWidth];
    }''')
    assert bounds[0] >= 0 and bounds[1] >= 0 and bounds[2] <= page.viewport_size['width']
    assert bounds[3] <= page.viewport_size['height'] and bounds[4:] == [0, 0], bounds
    return bounds[:4]


def measure_displays(name):
    # Sample lossless browser pixels before encoding the evidence JPEGs.
    frame = region(0, 0, 1440, 900)
    if name == 'lampkey':
        fractions = []
        for box in [(90, 200, 660, 480), (775, 200, 1340, 480)]:
            sample = frame.crop(box)
            black = sum(n for n, rgb in sample.getcolors(sample.width * sample.height) if rgb == (0, 0, 0))
            fractions.append(round(black / (sample.width * sample.height), 3))
        assert min(fractions) > .5, fractions
        results['blackFractions'] = fractions
    for surface, box in [('wall', (830, 110, 993, 172)), ('desk', (900, 590, 1100, 640))]:
        rgb = ImageStat.Stat(frame.crop(box)).mean
        readings = results.setdefault(surface + 'RGB', {})
        readings[name] = [round(channel, 1) for channel in rgb]
        if name == 'minecraft-weapons':
            assert readings['lampkey'][2] - rgb[2] > 5 and rgb[0] > readings['lampkey'][0]


def desktop():
    page.goto(url)
    page.wait_for_selector('#scene[data-settled]')
    check_links()
    shot('room')
    audit('room')
    pins = page.locator('.point:visible')
    results['hotspots'] = pins.evaluate_all('ps=>ps.map(p=>p.dataset.id)')
    assert set(results['hotspots']) == {'desk', 'keys', 'pc', 'about', 'lampkey', 'fluid-fabric', 'machine-queue'}
    # Verify activation in the rendered page, stopping before opening a mail
    # application or navigating to another site.
    page.evaluate("""() => {
        window.activated = [];
        document.addEventListener('click', event => {
            const link = event.target.closest('a');
            if (link && !event.defaultPrevented && /^(mailto|https):/.test(link.href)) {
                event.preventDefault();
                activated.push(link.href);
            }
        });
    }""")
    page.click('.commission')
    page.click('nav .contact')
    page.click('nav a[href^="https"]')
    assert page.evaluate('activated') == ['mailto:ewan.rondeau@gmail.com'] * 2 + ['https://github.com/NoxLoveYa']
    page.locator('.point[data-id="desk"]').hover()
    assert page.locator('#tooltip').inner_text() == 'Sit at my desk'
    page.click('.point[data-id="desk"]')
    settled('desk')
    page.mouse.move(8, 8)
    shot('desk')
    audit('desk')
    results['screens'] = [check_screen('#library'), check_screen('#work')]
    rows = page.locator('#library li a')
    assert rows.count() == 6
    for row in rows.all():
        project = row.get_attribute('href')[1:]
        row.click()
        settled(project)
        assert page.locator('#project-title').inner_text() == row.locator('strong').inner_text()
        assert row.get_attribute('aria-current') == 'true'
        check_screen('#work')
        if project in ['lampkey', 'minecraft-weapons']:
            measure_displays(project)
        repo = page.locator('#repo').get_attribute('href')
        assert repo.lower() == f'https://github.com/noxloveya/{project}'
        page.click('#repo')
        assert page.evaluate('activated.at(-1)') == repo
        live = page.is_visible('#demo')
        assert live == (project in ['lampkey', 'fluid-fabric'])
        if live:
            assert page.locator('#demo').get_attribute('href') == f'https://noxloveya.github.io/{project}/'
            page.click('#demo')
            assert page.evaluate('activated.at(-1)') == f'https://noxloveya.github.io/{project}/'
        if project != 'lampkey':
            page.mouse.move(8, 8)
            page.locator('#work').screenshot(path=out / f'{project}.jpg', quality=94)
        results.setdefault('projects', {})[project] = repo
    page.click('#next')
    settled('lampkey')
    page.keyboard.press('ArrowDown')
    settled('minecraft-weapons')
    page.keyboard.press('ArrowDown')
    settled('esp32-procon-bridge')
    page.click('#work-link')
    page.wait_for_url('**/#read/esp32-procon-bridge')
    page.wait_for_selector('html[data-page="read"] #work')
    shot('text')
    audit('text')
    page.click('nav [href="#about"]')
    settled('about')
    shot('about')
    audit('about')
    assert page.get_attribute('#work-link', 'href') == '#esp32-procon-bridge'
    page.locator('#about .contact').focus()
    page.keyboard.press('Enter')
    assert page.evaluate('activated.at(-1)') == 'mailto:ewan.rondeau@gmail.com'
    results['activated'] = page.evaluate('activated')
    page.keyboard.press('Escape')
    page.wait_for_url('**/#read/esp32-procon-bridge')
    page.wait_for_selector('html[data-page="read"] #work')
    page.click('#work-link')
    settled('esp32-procon-bridge')
    page.mouse.click(711, 732)
    settled('keys')
    assert page.locator('#hardware #pad-credit').is_visible()
    page.keyboard.press('Escape')
    settled('esp32-procon-bridge')
    page.click('#desk-tools [href="#pc"]')
    settled('pc')
    shot('installed')
    page.click('#card-link')
    settled('gpu')
    audit('gpu')
    shot('gpu')
    initial = region(560, 140, 790, 560)
    page.mouse.move(1190, 450)
    page.mouse.down()
    page.mouse.move(973, 415, steps=4)
    page.mouse.up()
    settled('gpu')
    assert difference(initial, region(560, 140, 790, 560))
    shot('gpu-shield')
    for angle in ['fans', 'edge', 'back', 'ports']:
        page.click(f'[data-angle="{angle}"]')
        settled('gpu')
        shot(f'gpu-{angle}')
    page.click('[data-control="reset"]')
    settled('gpu')
    page.click('[data-control="in"]')
    settled('gpu')
    shot('gpu-zoom')
    assert difference(initial, region(560, 140, 790, 560))
    page.click('[data-control="reset"]')
    settled('gpu')
    assert not difference(initial, region(560, 140, 790, 560))
    page.keyboard.press('Escape')
    settled('esp32-procon-bridge')
    page.keyboard.press('Escape')
    page.wait_for_selector('html[data-page="room"] #scene[data-settled]')
    assert page.evaluate('document.activeElement === desk')
    page.keyboard.press('Enter')
    settled('desk')
    page.keyboard.press('Tab')
    assert page.evaluate("document.activeElement === library.querySelector('a')")
    page.keyboard.press('Enter')
    settled('lampkey')
    results['keyboard'] = 'Escape to room, Enter at desk, Tab to first project, Enter to select'
    results['navigation'] = 'hotspot, six rows, Next, arrows, text, About, Escape, PC, GPU drag/zoom/reset, Escape'


def mobile():
    page.goto(url)
    page.wait_for_selector('#scene[data-settled]')
    shot('phone')
    audit('phone')
    # A reduced-motion jump can hide interpolation errors during a pan.
    page.emulate_media(reduced_motion='no-preference')
    page.tap('#desk')
    settled('desk')
    shot('phone-index')
    results['index'] = check_screen('#library')
    audit('index')
    for i, row in enumerate(page.locator('#library li a').all()):
        project = row.get_attribute('href')[1:]
        if i == 0:
            page.evaluate("""() => {
                window.pan = [];
                function record() {
                    pan.push(Math.round(work.getBoundingClientRect().left));
                    if (!work.inert && scene.hasAttribute('data-settled')) return;
                    requestAnimationFrame(record);
                }
                record();
            }""")
        row.tap()
        settled(project)
        results[project] = check_screen('#work')
        if i == 0:
            pan = page.evaluate('pan')
            assert min(pan) >= 0 and 390 < max(pan) < 510 and any(45 < x < 370 for x in pan), pan
            results['animatedPanX'] = pan
        assert page.evaluate('library.inert && !work.inert')
        if i == 2:
            shot('phone-project')
            audit('project')
        page.tap('#back')
        settled('desk')
        check_screen('#library')
        if i == 0:
            page.emulate_media(reduced_motion='reduce')
        assert page.evaluate('!library.inert && work.inert')
    for w, h in [(320, 568), (844, 390), (768, 1024), (1280, 720)]:
        page.set_viewport_size(dict(width=w, height=h))
        page.wait_for_timeout(200)
        page.tap('#library li:nth-child(2) a')
        settled('minecraft-weapons')
        results[f'{w}x{h}'] = check_screen('#work')
        if w == 320:
            shot('small-phone')
        if w != 1280:
            page.tap('#back')
            settled('desk')
    page.set_viewport_size(dict(width=390, height=844))
    page.wait_for_selector('html[data-portrait]')
    page.tap('#back')
    settled('desk')
    page.tap('#desk-tools [href="#pc"]')
    settled('pc')
    page.tap('#card-link')
    settled('gpu')
    shot('phone-gpu')
    for angle in ['edge', 'back']:
        page.tap(f'[data-angle="{angle}"]')
        settled('gpu')
        shot(f'phone-{angle}')
    cdp = page.context.new_cdp_session(page)

    def touch(action, *xs):
        points = [dict(x=x, y=210, id=i+1) for i, x in enumerate(xs)]
        cdp.send('Input.dispatchTouchEvent', dict(type='touch' + action, touchPoints=points))

    page.tap('[data-angle="fans"]')
    settled('gpu')
    front = region(0, 100, 390, 260)
    touch('Start', 145, 245)
    touch('Move', 130, 260)
    touch('End')
    settled('gpu')
    assert difference(front, region(0, 100, 390, 260))
    assert page.evaluate('visualViewport.scale === 1')
    shot('phone-pinch')
    page.tap('[data-angle="fans"]')
    settled('gpu')
    assert not difference(front, region(0, 100, 390, 260))
    touch('Start', 300)
    touch('Move', 230)
    touch('Move', 165)
    # Finish the drag at rest. Chromium suppresses a tap immediately after
    # a fling when all the synthetic move/up events share a single frame.
    page.wait_for_timeout(160)
    touch('End')
    settled('gpu')
    assert difference(front, region(0, 100, 390, 260))
    shot('phone-turn')
    results['cardGestures'] = 'two-finger zoom, Fans reset, single-finger rotation'
    cdp.detach()
    page.tap('nav [href="#about"]')
    settled('about')
    page.set_viewport_size(dict(width=320, height=568))
    page.locator('#pad-credit a').last.scroll_into_view_if_needed()
    assert page.evaluate('panel.scrollTop > 0')
    page.tap('#work-link')
    settled('desk')
    page.tap('#work-link')
    page.wait_for_selector('html[data-page="read"] #library')
    page.tap('#library li:last-child a')
    page.wait_for_selector('html[data-page="read"] #repo[href*="machine-queue"]')
    page.locator('#next').scroll_into_view_if_needed()
    page.tap('#next')
    page.wait_for_selector('#demo[href*="lampkey"]')
    assert page.evaluate('!displays.scrollTop')
    results['smallPhoneScroll'] = 'About credits, last project, Next, scroll reset'


def connection():
    # Mobile visitor opens a project before the 3D download completes.
    cdp = page.context.new_cdp_session(page)

    def accessible_names():
        # Chromium excludes inert content from its accessibility tree even
        # when Playwright's DOM-based aria_snapshot includes the other panel.
        return {n['name']['value'] for n in cdp.send('Accessibility.getFullAXTree')['nodes']
                if not n['ignored'] and n['role']['value'] in ('heading', 'link')}

    cdp.send('Network.enable')
    limits = dict(offline=False, latency=80, downloadThroughput=1_250_000, uploadThroughput=250_000)
    cdp.send('Network.emulateNetworkConditions', limits)
    results['network'] = limits
    page.set_default_timeout(35000)
    page.goto(url, wait_until='domcontentloaded')
    page.wait_for_selector('#status span:not(:empty)')
    page.evaluate('document.fonts.ready')
    for width in [320, 366, 375, 390, 412, 471]:
        page.set_viewport_size(dict(width=width, height=667))
        gap = page.evaluate('''() => document.querySelector("nav").getBoundingClientRect().left
                                  - document.querySelector(".local").getBoundingClientRect().right''')
        results.setdefault('headerGapPx', {})[width] = round(gap, 1)
        assert gap >= 10, (width, gap)
    page.set_viewport_size(dict(width=375, height=667))
    page.wait_for_selector('#status [aria-hidden]:not(:empty)')
    shot('phone-loading')
    check_links()
    page.tap('#desk')
    page.tap('#work-link[href="#read"]')
    page.tap('#library li:nth-child(4) a')
    page.wait_for_selector('#repo[href*="FihSpot"]')
    results['whileLoading'] = loads()
    assert not page.locator('html[data-live]').count() and page.is_visible('nav .contact')
    assert {'FihSpot', 'Source code'} <= accessible_names()
    page.tap('#work-link[href="#fihspot"]')
    settled('fihspot')
    results['deskReady'] = loads()
    assert results['deskReady']['roomBytes'] == Path('assets/room.glb').stat().st_size
    assert page.evaluate('library.inert && !work.inert && document.activeElement.id === "project-title"')
    accessible = accessible_names()
    assert 'FihSpot' in accessible and 'Source code' in accessible and 'Selected work' not in accessible
    page.keyboard.press('Tab')
    assert page.evaluate('document.activeElement === repo')
    page.keyboard.press('Escape')
    settled('desk')
    accessible = accessible_names()
    assert 'Selected work' in accessible and 'Source code' not in accessible
    assert page.evaluate("document.activeElement.hash === '#fihspot'")
    results['focus'] = 'FihSpot heading, Tab to Source code; inactive list absent from accessibility tree'
    cdp.detach()


def fallback():
    page.goto(url + '#read/fihspot')
    page.wait_for_selector('#repo[href*="FihSpot"]')
    results['directText'] = loads()
    assert not page.evaluate("performance.getEntriesByType('resource').some(r=>/three|room.glb/.test(r.name))")
    pending = []
    page.route('**/room.glb', lambda route: pending.append(route))
    with page.expect_request('**/room.glb'):
        page.click('#work-link')
    page.click('#work-link[href="#read/fihspot"]')
    page.click('#library li:nth-child(3) a')
    page.wait_for_selector('#repo[href*="esp32-procon-bridge"]')
    page.focus('#repo')
    pending[0].continue_()
    page.wait_for_selector('html[data-live]')
    assert page.evaluate('document.activeElement === repo && location.hash === "#read/esp32-procon-bridge"')
    results['lateModel'] = 'kept Procon Bridge and source link focus'
    page.unroute('**/room.glb')
    page.route('**/room.glb', lambda r: r.fulfill(body='invalid model'))
    page.goto(url + '?corrupt-model#lampkey')
    page.wait_for_selector('html[data-static][data-page="read"] #demo[href*="lampkey"]')
    results['modelError'] = 'direct Lampkey route retained in text mode'
    page.unroute('**/room.glb')
    page.add_init_script("""const context=HTMLCanvasElement.prototype.getContext;
        HTMLCanvasElement.prototype.getContext=function(t,...a){return t==='webgl2'?null:context.call(this,t,...a)}""")
    page.goto(url + '?no-gl')
    page.wait_for_selector('html[data-static]')
    assert page.is_visible('#poster') and not page.is_visible('#desk')
    check_links()
    shot('no-webgl')
    audit('fallback')
    page.click('#browse')
    page.click('#library li:nth-child(5) a')
    page.wait_for_selector('#demo[href*="fluid-fabric"]')
    assert page.url.endswith('#read/fluid-fabric')
    assert page.is_visible('#demo')
    page.goto(url + 'projects.html')
    page.wait_for_selector('html[data-static][data-page="read"]')
    results['noWebGL'] = 'poster, contact, list, Fluid Fabric demo link and legacy redirect'
    page.set_viewport_size(dict(width=320, height=568))
    page.route('**/room.webp', lambda r: r.fulfill(body='bad image'))
    page.goto(url + '?no-poster')
    page.wait_for_selector('html[data-static] #poster[hidden]', state='attached')
    assert page.evaluate("""() => document.querySelector('#intro p').getBoundingClientRect().bottom
                                 < browse.getBoundingClientRect().top""")
    page.click('#browse')
    page.wait_for_selector('html[data-page="read"] #library')
    results['noPoster'] = '320px: text and Browse projects remain separate and usable'
    page_nojs = browser.new_page(java_script_enabled=False)
    page_nojs.goto(url)
    assert page_nojs.is_visible('noscript a') and page_nojs.is_visible('nav .contact')
    page_nojs.close()
    results['noJS'] = 'GitHub repository list and email visible'


def motion():
    page.add_init_script("""window.framesDrawn=[];
        const proto=WebGL2RenderingContext.prototype, clear=proto.clear;
        proto.clear=function(...args){
            if (!this.getParameter(this.FRAMEBUFFER_BINDING)) framesDrawn.push(performance.now());
            return clear.apply(this,args);
        };""")
    page.goto(url)
    page.wait_for_selector('#scene[data-settled]')
    results['room'] = loads()
    start = page.evaluate('performance.now()')
    page.click('#desk')
    settled('desk')
    results['sitMs'] = round(page.evaluate('performance.now()') - start)
    assert page.evaluate("document.activeElement === library.querySelector('h2')")
    page.wait_for_timeout(950)
    page.evaluate('framesDrawn.length=0')
    page.mouse.move(1438, 895)
    page.wait_for_timeout(1400)
    frames = page.evaluate('framesDrawn')
    assert len(frames) > 2
    results['mouseFrames'] = len(frames)
    results['medianMouseIntervalMs'] = round(statistics.median(b-a for a, b in zip(frames, frames[1:])), 1)
    page.wait_for_timeout(400)
    results['idleDraws400ms'] = page.evaluate('framesDrawn.length') - len(frames)
    assert results['idleDraws400ms'] == 0
    shot('pointer-right')
    before = region(920, 580, 520, 310)
    page.mouse.move(2, 8)
    page.wait_for_timeout(1050)
    shot('pointer-left')
    left = region(920, 580, 520, 310)
    results['mouseDelta'] = difference(before, left)
    assert results['mouseDelta'] and results['mouseDelta'][2] < 520
    page.evaluate("window.dispatchEvent(new Event('resize'))")
    page.wait_for_selector('#scene[data-settled]')
    assert not difference(left, region(920, 580, 520, 310))
    results['fullRedraw'] = 'matches pointer crop'
    page.emulate_media(reduced_motion='reduce')
    page.click('#desk-tools [href="#keys"]')
    settled('keys')
    page.wait_for_timeout(260)
    audit('peripherals')
    shot('keys-rest')
    rest = region(990, 330, 300, 235)
    page.mouse.move(1300, 500)
    page.wait_for_timeout(175)
    assert not difference(rest, region(990, 330, 300, 235))
    for button in ['left', 'right']:
        page.mouse.down(button=button)
        page.wait_for_timeout(160)
        results[button] = difference(rest, region(990, 330, 300, 235))
        assert results[button]
        page.mouse.up(button=button)
        page.wait_for_timeout(160)
        assert not difference(rest, region(990, 330, 300, 235))
    assert results['left'][0] < results['right'][0]
    original = region(535, 410, 340, 170)
    for key in ['a', 'l', 'Space']:
        page.keyboard.down(key)
        page.wait_for_timeout(240)
        delta = difference(original, region(535, 410, 340, 170))
        assert delta, key
        results[key] = delta
        page.keyboard.up(key)
        page.wait_for_timeout(1250)
        assert not difference(original, region(535, 410, 340, 170))
    assert results['a'][2] < results['l'][0] and results['Space'][1] > results['a'][1]
    for key in ['w', 'a', 's', 'd', 'Space']:
        page.keyboard.down(key)
    page.wait_for_timeout(260)
    shot('keys-held')
    page.evaluate("window.dispatchEvent(new Event('blur'))")
    page.wait_for_timeout(1250)
    assert not difference(original, region(535, 410, 340, 170))
    results['blur'] = 'all five released'
    page.evaluate("scene.getContext('webgl2').getExtension('WEBGL_lose_context').loseContext()")
    page.wait_for_selector('html[data-static][data-page="read"]')
    results['lostContext'] = 'recovered to project list'


parser = argparse.ArgumentParser()
parser.add_argument('case', choices=['desktop', 'mobile', 'motion', 'fallback', 'connection', 'firefox', 'webkit'])
parser.add_argument('--axe')
args = parser.parse_args()
out = Path(__file__).parent / 'browser'
out.mkdir(exist_ok=True)
errors = []
phone = args.case in ('mobile', 'connection')
with ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server, sync_playwright() as pw:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}/'
    if args.case in ('firefox', 'webkit'):
        try:
            log = subprocess.check_output(['node', Path(__file__).with_name('cross.cjs'), args.case, url], text=True)
            (out / f'{args.case}.json').write_text(json.dumps(json.loads(log), indent=2) + '\n', encoding='utf8')
            print(log)
        finally:
            server.shutdown()
        raise SystemExit
    browser = pw.chromium.launch(headless=True, args=['--enable-unsafe-swiftshader'])
    results = {'chromium': browser.version}
    page = browser.new_page(viewport=dict(width=390, height=844) if phone else dict(width=1440, height=900),
                            has_touch=phone, is_mobile=phone,
                            reduced_motion='no-preference' if args.case == 'motion' else 'reduce')
    page.set_default_timeout(10000)
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.on('response', lambda r: errors.append(r.url) if r.status >= 400 else None)
    page.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
    try:
        globals()[args.case]()
        results['errors'] = errors
        assert not errors, errors
        (out / f'{args.case}.json').write_text(json.dumps(results, indent=2) + '\n', encoding='utf8')
    finally:
        print(results, errors)
        browser.close()
        server.shutdown()
