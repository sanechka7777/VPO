"""ЛР4: локальные Chromium E2E, каждый тест с изолированной БД."""
import pytest
import re
from playwright.sync_api import expect

from core.vacancy_application import VacancyApplication
from .pages import CatalogPage, LoginPage, VacanciesPage

pytestmark = pytest.mark.django_db(transaction=True)


def test_catalog_search(page, live_server, make_property):
    make_property(title='E2E отдельный дом')
    make_property(title='E2E квартира')
    catalog = CatalogPage(page, live_server.url)
    catalog.open()
    catalog.search('отдельный')
    expect(page.locator('.property-card')).to_have_count(1)
    expect(page.locator('.property-card')).to_contain_text('E2E отдельный дом')


def test_vacancy_application_guest(page, live_server, make_vacancy):
    make_vacancy(title='E2E тестировщик')
    vacancies = VacanciesPage(page, live_server.url)
    vacancies.open()
    vacancies.apply_for('E2E тестировщик')
    vacancies.submit_application('Ирина Петрова', 'irina@example.org', 'Есть опыт тестирования')
    expect(page).to_have_url(live_server.url + '/vacancies/')
    assert VacancyApplication.objects.filter(email='irina@example.org', user__isnull=True).count() == 1


def test_vacancy_consent_required(page, live_server, make_vacancy):
    make_vacancy(title='E2E агент по недвижимости')
    vacancies = VacanciesPage(page, live_server.url)
    vacancies.open()
    vacancies.apply_for('E2E агент по недвижимости')
    vacancies.submit_application('Ирина Петрова', 'irina@example.org', 'Сопроводительное письмо', consent=False)
    expect(page.locator('input[name="consent"]')).not_to_be_checked()
    expect(page).to_have_url(re.compile(r'/apply/$'))
    assert VacancyApplication.objects.count() == 0


def test_login_and_role_dashboard(page, live_server, make_user):
    user = make_user()
    LoginPage(page, live_server.url).login(user.username, 'TestStrongPass123!')
    expect(page).to_have_url(live_server.url + '/dashboard/')
    expect(page.get_by_role('heading', name='Личный кабинет — Клиент', exact=True)).to_be_visible()


@pytest.mark.parametrize('width', [375, 768, 1280])
@pytest.mark.parametrize('path', ['/catalog/', '/properties/', '/vacancies/', '/vacancy-form/'],
                         ids=['catalog', 'properties', 'vacancies', 'vacancy-form'])
def test_responsive_no_horizontal_overflow(page, live_server, make_property, make_vacancy, width, path):
    make_property(title='E2E длинное название недвижимости ' + 'А' * 70)
    vacancy = make_vacancy(title='E2E тестировщик')
    if path == '/vacancy-form/':
        path = f'/vacancies/{vacancy.pk}/apply/'
    page.set_viewport_size({'width': width, 'height': 900})
    # Перед измерением ждём загрузку таблиц стилей.
    page.goto(live_server.url + path, wait_until='load')
    document_width = page.evaluate('document.documentElement.scrollWidth')
    viewport_width = page.evaluate('window.innerWidth')
    assert document_width <= viewport_width, f'{path}: width={width}, scrollWidth={document_width}'


def test_local_navigation_has_no_404(page, live_server, make_property):
    prop = make_property(title='E2E квартира')
    broken = []
    script_errors = []
    page.on('pageerror', lambda error: script_errors.append(str(error)))
    page.on('response', lambda response: broken.append(response.url) if response.status >= 400
            and response.url.startswith(live_server.url) else None)
    page.goto(live_server.url + '/catalog/')
    page.get_by_role('link', name='E2E квартира').click()
    expect(page).to_have_url(live_server.url + f'/properties/{prop.pk}/')
    assert broken == [], broken
    assert script_errors == [], script_errors


def test_catalog_large_list_and_grid(page, live_server, make_property):
    make_property(title='А')
    long_title = 'Длинный заголовок ' + 'Я' * 90
    make_property(title=long_title)
    for number in range(28):
        make_property(title=f'Объект для каталога {number + 1}')
    page.goto(live_server.url + '/catalog/', wait_until='load')
    cards = page.locator('.property-card')
    expect(cards).to_have_count(30)
    expect(page.get_by_role('link', name='А', exact=True)).to_be_visible()
    expect(page.get_by_role('link', name=long_title, exact=True)).to_be_visible()
    assert page.locator('.property-grid').evaluate(
        '(grid) => [...grid.querySelectorAll("li")].every(item => item.scrollWidth <= item.clientWidth)'
    )


def test_catalog_empty_search(page, live_server, make_property):
    make_property(title='Городская квартира')
    catalog = CatalogPage(page, live_server.url)
    catalog.open()
    catalog.search('несуществующее название')
    expect(page.locator('.property-card')).to_have_count(0)
    expect(page.get_by_text('Нет объектов', exact=False).first).to_be_visible()


def test_vacancies_empty_and_large_list(page, live_server, make_vacancy):
    vacancies = VacanciesPage(page, live_server.url)
    vacancies.open()
    expect(page.get_by_text('Нет вакансий.')).to_be_visible()
    for number in range(20):
        make_vacancy(title=f'Тестовая вакансия {number + 1}', salary_from=2000, description='Описание ' * 35)
    page.reload(wait_until='load')
    expect(page.get_by_role('link', name='Откликнуться')).to_have_count(20)
    expect(page.locator('.vacancy-list__salary').first).to_be_visible()


def test_logo_favicon_and_navigation_hover(page, live_server, monkeypatch):
    monkeypatch.setattr('core.views.fetch_home_widgets_parallel', lambda **kwargs: {})
    page.goto(live_server.url + '/catalog/', wait_until='load')
    icon = page.locator('link[rel="icon"]').get_attribute('href')
    assert page.request.get(live_server.url + icon).status == 200
    navigation_link = page.locator('#primary-navigation').get_by_role('link', name='Вакансии')
    navigation_link.hover()
    expect(navigation_link).not_to_have_css('transform', 'none')
    page.get_by_role('link', name='Логотип агентства недвижимости homeFULL').click()
    expect(page).to_have_url(live_server.url + '/')


def test_application_label_and_keyboard_focus(page, live_server, make_vacancy):
    vacancy = make_vacancy()
    page.goto(f'{live_server.url}/vacancies/{vacancy.pk}/apply/', wait_until='load')
    full_name = page.locator('[name="full_name"]')
    field_id = full_name.get_attribute('id')
    page.locator(f'label[for="{field_id}"]').click()
    expect(full_name).to_be_focused()
    full_name.press('Tab')
    expect(page.locator('[name="email"]')).to_be_focused()
    expect(page.get_by_role('checkbox')).to_be_visible()
    expect(page.get_by_role('button', name='Отправить отклик')).to_be_enabled()


def test_property_detail_layout_and_image(page, live_server, make_property):
    prop = make_property(title='Дом ' + 'Д' * 90)
    page.set_viewport_size({'width': 375, 'height': 850})
    response = page.goto(live_server.url + f'/properties/{prop.pk}/', wait_until='load')
    assert response.status == 200
    heading = page.get_by_role('heading', name=prop.title, exact=True)
    expect(heading).to_be_visible()
    image = page.locator('article.property-detail img').first
    image.scroll_into_view_if_needed()
    expect(image).to_be_visible()
    assert image.evaluate('(image) => image.complete && image.naturalWidth > 0')
    assert heading.evaluate('(heading) => heading.scrollWidth <= heading.clientWidth')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
