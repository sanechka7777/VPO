"""ЛР4: реальный браузер через pytest-django live_server на localhost."""
import os
import shutil
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

# Playwright sync запускает loop в текущем потоке: тестовая SQLite изолирована; UI-тесты только последовательные.
os.environ.setdefault('DJANGO_ALLOW_ASYNC_UNSAFE', 'true')

pytest_plugins = ('labs.lab2.verification_tests.conftest',)


@pytest.fixture(scope='session')
def browser():
    with sync_playwright() as playwright:
        name = os.getenv('VPO_BROWSER', 'chromium')
        if name not in ('chromium', 'firefox', 'webkit'):
            raise ValueError('VPO_BROWSER must be chromium, firefox, or webkit')
        options = {'headless': os.getenv('VPO_UI_HEADED') != '1'}
        if name == 'chromium':
            executable = os.getenv('VPO_CHROMIUM_PATH') or shutil.which('chromium')
            if executable:
                options['executable_path'] = executable
            options['args'] = ['--no-sandbox']
        instance = getattr(playwright, name).launch(**options)
        yield instance
        instance.close()


@pytest.fixture
def page(browser, request, live_server):
    context = browser.new_context(viewport={'width': 1280, 'height': 900}, locale='ru-RU')
    # Внешние ресурсы исключены из локального браузерного прогона.
    context.route('**/*', lambda route: route.continue_()
                  if route.request.url.startswith(live_server.url + '/') else route.abort())
    page = context.new_page()
    page.set_default_timeout(8000)
    yield page
    report = getattr(request.node, 'rep_call', None)
    try:
        evidence_dir = os.getenv('VPO_UI_EVIDENCE')
        if report is not None and (report.failed or (report.passed and evidence_dir)):
            directory = Path(evidence_dir or 'prufs/lr4') / 'failures' if report.failed else Path(evidence_dir)
            directory.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(directory / f'{request.node.name}.png'), full_page=True, timeout=15000)
    finally:
        context.close()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    setattr(item, 'rep_' + outcome.get_result().when, outcome.get_result())
