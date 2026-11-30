"""Проверяет обычный масштаб Edge и мобильную эмуляцию на localhost."""
import argparse
from base64 import b64decode
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--edge', required=True)
    parser.add_argument('--base-url', required=True)
    args = parser.parse_args()
    base = args.base_url.rstrip('/')
    if urlsplit(base).hostname not in {'127.0.0.1', 'localhost'}:
        parser.error('Проверка рассчитана на localhost')
    output = Path('evidence/lr4/viewports')
    output.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as playwright, TemporaryDirectory(dir='.') as profile:
        browser = playwright.chromium.launch_persistent_context(
            profile, executable_path=args.edge, headless=True, viewport={'width': 1280, 'height': 900},
        )
        settings = browser.new_page()
        settings.goto('edge://settings/appearance')
        api = 'typeof chrome.settingsPrivate?.setDefaultZoom === "function"'
        settings.wait_for_function(api, timeout=10000)
        page = browser.new_page()
        page.route('**/*', lambda route: route.continue_() if route.request.url.startswith(base + '/') else route.abort())
        page.goto(base + '/catalog/', wait_until='load')
        normal_ratio = page.evaluate('devicePixelRatio')
        normal_width = page.evaluate('innerWidth')
        settings.evaluate('chrome.settingsPrivate.setDefaultZoom(2)')
        page.wait_for_function('(baseline) => Math.abs(devicePixelRatio / baseline - 2) < 0.05', arg=normal_ratio)
        zoomed_width = page.evaluate('innerWidth')
        assert abs(normal_width / zoomed_width - 2) < 0.05

        paths = {'catalog': '/catalog/', 'properties': '/properties/', 'vacancies': '/vacancies/'}
        page.goto(base + paths['vacancies'], wait_until='load')
        paths['application'] = page.get_by_role('link', name='Откликнуться').first.get_attribute('href')
        measurements = {}
        cdp = browser.new_cdp_session(page)
        for name, path in paths.items():
            page.goto(base + path, wait_until='load')
            expect(page.locator('main')).to_be_visible()
            dimensions = page.evaluate('({viewport: innerWidth, document: document.documentElement.scrollWidth})')
            assert dimensions['document'] <= dimensions['viewport'], (name, dimensions)
            if name == 'application':
                expect(page.locator('[name=full_name]')).to_be_editable()
                expect(page.get_by_role('button', name='Отправить отклик')).to_be_enabled()
            image = cdp.send('Page.captureScreenshot', {'format': 'png', 'fromSurface': True})
            (output / f'edge-zoom-200-{name}.png').write_bytes(b64decode(image['data']))
            measurements['zoom-' + name] = dimensions
        browser.close()

        browser = playwright.chromium.launch(executable_path=args.edge, headless=True)
        for width in (375, 768):
            context = browser.new_context(viewport={'width': width, 'height': 812},
                                          has_touch=True, is_mobile=True, device_scale_factor=2)
            page = context.new_page()
            page.route('**/*', lambda route: route.continue_() if route.request.url.startswith(base + '/') else route.abort())
            for name, path in paths.items():
                page.goto(base + path, wait_until='load')
                expect(page.locator('main')).to_be_visible()
                dimensions = page.evaluate('''({
                    viewport: innerWidth, document: document.documentElement.scrollWidth,
                    touch: navigator.maxTouchPoints
                })''')
                assert dimensions['viewport'] == width and dimensions['touch'] > 0, dimensions
                assert dimensions['document'] <= width, (name, dimensions)
                if name == 'application':
                    expect(page.locator('[name=full_name]')).to_be_editable()
                    expect(page.get_by_role('button', name='Отправить отклик')).to_be_enabled()
                page.screenshot(path=output / f'edge-mobile-{width}-{name}.png', full_page=True)
                measurements[f'mobile-{width}-{name}'] = dimensions
            context.close()
        version = browser.version
        browser.close()

    report = {'edge': version, 'zoom_ratio': 2, 'width_100': normal_width, 'width_200': zoomed_width,
              'measurements': measurements}
    (output / 'measurements.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
