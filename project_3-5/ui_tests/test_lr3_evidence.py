"""Браузерное выполнение выбранных сценариев из журнала ЛР3."""
import re
from datetime import date

import pytest
from playwright.sync_api import expect

from core.models import Property, Sale
from core.vacancy_application import VacancyApplication
from .pages import CatalogPage, LoginPage, VacanciesPage

pytestmark = pytest.mark.django_db(transaction=True)


def test_tc010_hidden_property(page, live_server, make_property):
    make_property(title='ЛР3 видимый объект')
    make_property(title='ЛР3 скрытый объект', is_active=False)
    CatalogPage(page, live_server.url).open()
    expect(page.get_by_text('ЛР3 видимый объект', exact=True)).to_be_visible()
    expect(page.get_by_text('ЛР3 скрытый объект', exact=True)).to_have_count(0)


def test_tc043_active_vacancies(page, live_server, make_vacancy):
    make_vacancy(title='ЛР3 Тестировщик')
    make_vacancy(title='ЛР3 Закрытая вакансия', is_active=False)
    VacanciesPage(page, live_server.url).open()
    expect(page.get_by_text('ЛР3 Тестировщик', exact=True)).to_be_visible()
    expect(page.get_by_text('ЛР3 Закрытая вакансия', exact=True)).to_have_count(0)


def test_tc045_application_fields(page, live_server, make_vacancy):
    vacancy = make_vacancy()
    response = page.goto(f'{live_server.url}/vacancies/{vacancy.pk}/apply/', wait_until='domcontentloaded')
    assert response.status == 200
    for name in ('full_name', 'email', 'phone', 'cover_letter', 'consent'):
        expect(page.locator(f'[name="{name}"]')).to_be_visible()
    assert page.locator('[name="phone"]').get_attribute('required') is None
    expect(page.locator('[name="consent"]')).not_to_be_checked()


def test_tc009_active_catalog_only(page, live_server, make_property):
    make_property(title='ЛР3 доступный объект')
    make_property(title='ЛР3 недоступный объект', is_active=False)
    CatalogPage(page, live_server.url).open()
    expect(page.locator('.property-card')).to_have_count(1)
    expect(page.locator('.property-card')).to_contain_text('ЛР3 доступный объект')


def test_tc012_catalog_handles_invalid_sort_and_price(page, live_server, make_property):
    make_property()
    response = page.goto(live_server.url + '/catalog/?sort=unknown&price_min=-1')
    assert response.status == 200
    expect(page.get_by_role('heading', name='Каталог недвижимости')).to_be_visible()


def test_tc044_cyrillic_search(page, live_server, make_vacancy):
    make_vacancy(title='Тестировщик')
    make_vacancy(title='Менеджер', is_active=False)
    vacancies = VacanciesPage(page, live_server.url)
    vacancies.open()
    page.locator('[name="q"]').fill('тести')
    page.get_by_role('button', name='Найти').click()
    expect(page.get_by_role('heading', name='Тестировщик', exact=True)).to_be_visible(timeout=2000)


def test_tc046_closed_vacancy_form_unavailable(page, live_server, make_vacancy):
    vacancy = make_vacancy(is_active=False)
    response = page.goto(f'{live_server.url}/vacancies/{vacancy.pk}/apply/')
    assert response.status == 404
    expect(page.locator('form.vacancy-application__form')).to_have_count(0)


def test_tc048_application_requires_consent(page, live_server, make_vacancy):
    vacancy = make_vacancy()
    vacancies = VacanciesPage(page, live_server.url)
    vacancies.open()
    vacancies.apply_for(vacancy.title)
    vacancies.submit_application('Ирина Петрова', 'irina@example.org', 'Тестовый отклик', consent=False)
    expect(page).to_have_url(f'{live_server.url}/vacancies/{vacancy.pk}/apply/')
    assert page.locator('[name="consent"]').evaluate('(field) => field.validity.valueMissing')
    assert not VacancyApplication.objects.filter(vacancy=vacancy).exists()


def test_tc003_login_and_logout(page, live_server, make_user, monkeypatch):
    monkeypatch.setattr('core.views.fetch_home_widgets_parallel', lambda **kwargs: {})
    user = make_user()
    LoginPage(page, live_server.url).login(user.username, 'TestStrongPass123!')
    expect(page).to_have_url(live_server.url + '/dashboard/')
    with page.expect_response(lambda item: item.request.method == 'POST' and item.url.endswith('/logout/')) as response:
        page.locator('form[action="/logout/"] button').click()
    assert response.value.status == 302
    page.goto(live_server.url + '/dashboard/')
    expect(page).to_have_url(re.compile(r'/login/\?next=/dashboard/$'))


def test_tc004_wrong_password(page, live_server, make_user):
    user = make_user()
    LoginPage(page, live_server.url).login(user.username, 'invalid-demo-password')
    expect(page).to_have_url(live_server.url + '/login/')
    expect(page.locator('form .errorlist')).to_be_visible()
    assert not any(cookie['name'] == 'sessionid' for cookie in page.context.cookies())


def test_tc047_guest_application(page, live_server, make_vacancy):
    vacancy = make_vacancy()
    vacancies = VacanciesPage(page, live_server.url)
    vacancies.open()
    vacancies.apply_for(vacancy.title)
    with page.expect_response(lambda item: item.request.method == 'POST' and item.url.endswith('/apply/')) as response:
        vacancies.submit_application('Ирина Петрова', 'irina@example.org', 'Есть опыт тестирования')
    assert response.value.status == 302
    expect(page).to_have_url(live_server.url + '/vacancies/')
    assert VacancyApplication.objects.filter(vacancy=vacancy, user__isnull=True).count() == 1


def test_tc049_authenticated_application(page, live_server, make_vacancy, make_user):
    user = make_user()
    vacancy = make_vacancy()
    LoginPage(page, live_server.url).login(user.username, 'TestStrongPass123!')
    vacancies = VacanciesPage(page, live_server.url)
    vacancies.open()
    vacancies.apply_for(vacancy.title)
    expect(page.locator('[name="email"]')).to_have_value(user.email)
    expect(page.locator('[name="full_name"]')).not_to_have_value('')
    vacancies.submit_application('Ирина Петрова', user.email, 'Есть опыт тестирования')
    expect(page).to_have_url(live_server.url + '/vacancies/')
    assert VacancyApplication.objects.filter(vacancy=vacancy, user=user).count() == 1


def test_tc051_application_letter_at_limit(page, live_server, make_vacancy):
    vacancy = make_vacancy()
    vacancies = VacanciesPage(page, live_server.url)
    vacancies.open()
    vacancies.apply_for(vacancy.title)
    letter = 'А' * 2000
    vacancies.submit_application('Ирина Петрова', 'irina@example.org', letter)
    expect(page).to_have_url(live_server.url + '/vacancies/')
    assert VacancyApplication.objects.get(vacancy=vacancy).cover_letter == letter


def test_tc052_invalid_application_email(page, live_server, make_vacancy):
    vacancy = make_vacancy()
    vacancies = VacanciesPage(page, live_server.url)
    vacancies.open()
    vacancies.apply_for(vacancy.title)
    vacancies.submit_application('Ирина Петрова', 'invalid-demo-email', 'Есть опыт тестирования')
    expect(page).to_have_url(f'{live_server.url}/vacancies/{vacancy.pk}/apply/')
    assert page.locator('[name="email"]').evaluate('(field) => field.validity.typeMismatch')
    assert not VacancyApplication.objects.filter(vacancy=vacancy).exists()


def test_tc007_assigned_employee_can_open_edit(page, live_server, make_employee, make_property):
    employee, prop = make_employee(), make_property()
    prop.agents.add(employee)
    LoginPage(page, live_server.url).login(employee.user.username, 'TestStrongPass123!')
    response = page.goto(f'{live_server.url}/properties/{prop.pk}/edit/')
    assert response.status == 200
    expect(page.locator('[name="title"]')).to_have_value(prop.title)


def test_tc013_property_detail_fields(page, live_server, make_property):
    prop = make_property()
    page.goto(f'{live_server.url}/properties/{prop.pk}/')
    expect(page.get_by_role('heading', name=prop.title)).to_be_visible()
    info = page.locator('article.property-detail dl')
    for value in ('120000,00 BYN', prop.characteristics, prop.category.name):
        expect(info).to_contain_text(value)


def test_tc014_missing_and_sold_properties(page, live_server, make_property, make_buyer, make_employee):
    prop, buyer, employee = make_property(is_active=False), make_buyer(), make_employee()
    Sale.objects.create(property=prop, buyer=buyer, employee=employee, amount=prop.price,
                        sale_date=date(2026, 1, 1), contract_date=date(2026, 1, 1))
    LoginPage(page, live_server.url).login(buyer.user.username, 'TestStrongPass123!')
    assert page.goto(live_server.url + '/properties/999999999/').status == 404
    assert page.goto(f'{live_server.url}/properties/{prop.pk}/').status == 200
    expect(page.get_by_text('Объект продан или недоступен.', exact=False)).to_be_visible()
    expect(page.locator(f'a[href="/properties/{prop.pk}/buy/"]')).to_have_count(0)


def test_tc015_create_property_assigns_employee(page, live_server, make_employee, category):
    employee = make_employee()
    LoginPage(page, live_server.url).login(employee.user.username, 'TestStrongPass123!')
    page.goto(live_server.url + '/properties/create/')
    title = 'ЛР3 новый тестовый объект'
    page.locator('[name="title"]').fill(title)
    page.locator('[name="price"]').fill('120000.00')
    page.locator('textarea[name="description"]').fill('Подробное тестовое описание')
    page.locator('[name="characteristics"]').fill('55 м²')
    page.locator('[name="category"]').select_option(str(category.pk))
    page.locator('#main-content form button[type="submit"]').click()
    expect(page).to_have_url(live_server.url + '/properties/')
    assert Property.objects.get(title=title).agents.filter(pk=employee.pk).exists()


def test_tc016_reject_invalid_property_price(page, live_server, make_employee, category):
    employee = make_employee()
    LoginPage(page, live_server.url).login(employee.user.username, 'TestStrongPass123!')
    page.goto(live_server.url + '/properties/create/')
    page.locator('[name="title"]').fill('ЛР3 объект с неверной ценой')
    price = page.locator('[name="price"]')
    price.fill('-1')
    page.locator('textarea[name="description"]').fill('Подробное тестовое описание')
    page.locator('[name="characteristics"]').fill('55 м²')
    page.locator('[name="category"]').select_option(str(category.pk))
    page.locator('#main-content form button[type="submit"]').click()
    assert price.evaluate('(field) => field.validity.rangeUnderflow')
    assert not Property.objects.exists()


def test_tc017_rename_property(page, live_server, make_property, make_employee):
    employee, prop = make_employee(), make_property()
    prop.agents.add(employee)
    LoginPage(page, live_server.url).login(employee.user.username, 'TestStrongPass123!')
    page.goto(f'{live_server.url}/properties/{prop.pk}/edit/')
    new_title = 'ЛР3 изменённый объект'
    page.locator('[name="title"]').fill(new_title)
    page.locator('#main-content form button[type="submit"]').click()
    page.goto(f'{live_server.url}/properties/{prop.pk}/')
    expect(page.get_by_role('heading', name=new_title)).to_be_visible()
    prop.refresh_from_db()
    assert prop.title == new_title


def test_tc019_property_soft_delete(page, live_server, make_property, make_employee):
    employee, prop = make_employee(), make_property()
    prop.agents.add(employee)
    LoginPage(page, live_server.url).login(employee.user.username, 'TestStrongPass123!')
    page.goto(f'{live_server.url}/properties/{prop.pk}/delete/')
    page.get_by_role('button', name='Да, удалить').click()
    expect(page).to_have_url(live_server.url + '/properties/')
    prop.refresh_from_db()
    assert not prop.is_active


def test_tc021_restore_unsold_hidden_property(page, live_server, make_property, make_employee):
    employee, prop = make_employee(), make_property(is_active=False)
    prop.agents.add(employee)
    LoginPage(page, live_server.url).login(employee.user.username, 'TestStrongPass123!')
    page.goto(f'{live_server.url}/properties/{prop.pk}/edit/')
    page.locator('[name="is_active"]').check()
    page.locator('#main-content form button[type="submit"]').click()
    CatalogPage(page, live_server.url).open()
    expect(page.get_by_role('link', name=prop.title, exact=True)).to_be_visible()


@pytest.fixture
def purchase_context(page, live_server, make_property, make_employee, make_buyer):
    prop, employee, buyer = make_property(), make_employee(), make_buyer()
    prop.agents.add(employee)
    LoginPage(page, live_server.url).login(buyer.user.username, 'TestStrongPass123!')
    url = f'{live_server.url}/properties/{prop.pk}/buy/'
    page.goto(url)
    return prop, employee, buyer, url


def test_tc023_confirm_purchase_redirects(page, live_server, purchase_context):
    prop, _, _, _ = purchase_context
    page.locator('[name="confirm"]').check()
    page.get_by_role('button', name='Купить', exact=True).click()
    expect(page).to_have_url(live_server.url + '/dashboard/')
    assert Sale.objects.filter(property=prop).exists()


def test_tc024_purchase_without_confirmation(page, purchase_context):
    prop, _, _, url = purchase_context
    checkbox = page.locator('[name="confirm"]')
    page.get_by_role('button', name='Купить', exact=True).click()
    expect(page).to_have_url(url)
    assert checkbox.evaluate('(field) => field.validity.valueMissing') or page.locator('form .errorlist').is_visible()
    assert not Sale.objects.filter(property=prop).exists()


def test_tc025_purchase_creates_linked_sale(page, live_server, purchase_context):
    prop, employee, buyer, _ = purchase_context
    page.locator('[name="confirm"]').check()
    page.get_by_role('button', name='Купить', exact=True).click()
    expect(page).to_have_url(live_server.url + '/dashboard/')
    sale = Sale.objects.get(property=prop)
    prop.refresh_from_db()
    assert (sale.buyer_id, sale.employee_id, sale.amount) == (buyer.pk, employee.pk, prop.price)
    assert not prop.is_active


def test_tc026_repeat_purchase_refused(page, live_server, purchase_context):
    prop, _, _, url = purchase_context
    page.locator('[name="confirm"]').check()
    page.get_by_role('button', name='Купить', exact=True).click()
    expect(page).to_have_url(live_server.url + '/dashboard/')
    assert page.goto(url).status == 404
    assert Sale.objects.filter(property=prop).count() == 1
