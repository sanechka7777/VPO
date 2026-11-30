"""Инструментальные кейсы ЛР3 с изолированной SQLite."""
from datetime import date
from decimal import Decimal

import pytest
import requests
from django.contrib.messages import get_messages
from django.core.cache import cache
from django.urls import reverse

from core.models import Property, Review, Sale

pytestmark = pytest.mark.django_db


def test_tc011_combined_filters(new_client, make_property, category, second_category):
    high = make_property(price=Decimal('250'))
    low = make_property(price=Decimal('150'))
    make_property(price=Decimal('50'))
    make_property(category=second_category, price=Decimal('300'))
    response = new_client.get(reverse('catalog'), {'category': category.pk, 'price_min': 100, 'sort': '-price'})
    assert response.status_code == 200
    assert list(response.context['properties']) == [high, low]


def test_tc020_guest_cannot_hide_property(new_client, make_property):
    prop = make_property()
    response = new_client.post(reverse('property_delete', args=[prop.pk]))
    assert response.status_code == 302
    assert response['Location'].startswith(reverse('login'))
    assert Property.objects.get(pk=prop.pk).is_active


def test_tc027_single_sale(sale_data):
    prop, buyer, agent = sale_data
    sale = Sale.objects.create(property=prop, buyer=buyer, employee=agent, amount=prop.price,
                               sale_date=date(2026, 1, 1), contract_date=date(2026, 1, 1))
    assert list(Sale.objects.filter(property=prop)) == [sale]


def test_tc039_cart_lifecycle(new_client, make_property):
    prop = make_property()
    key = str(prop.pk)
    assert new_client.post(reverse('cart_add', args=[prop.pk])).status_code == 302
    assert new_client.session['property_cart'][key] == 1
    for action, qty in [('plus', 2), ('minus', 1)]:
        assert new_client.post(reverse('cart_change', args=[prop.pk, action])).status_code == 302
        assert new_client.session['property_cart'][key] == qty
    assert new_client.post(reverse('cart_remove', args=[prop.pk])).status_code == 302
    assert key not in new_client.session['property_cart']


def test_tc040_invalid_cart_action(new_client, make_property):
    prop = make_property()
    new_client.post(reverse('cart_add', args=[prop.pk]))
    before = dict(new_client.session['property_cart'])
    assert new_client.get(reverse('cart_add', args=[prop.pk])).status_code == 405
    new_client.post(reverse('cart_change', args=[prop.pk, 'unknown']))
    assert new_client.session['property_cart'] == before


@pytest.mark.parametrize('method,status', [('card', 302), ('unknown', 200)])
def test_demo_payment(new_client, make_property, method, status):
    prop = make_property()
    new_client.post(reverse('cart_add', args=[prop.pk]))
    response = new_client.post(reverse('payment'), {'method': method})
    assert response.status_code == status
    messages = [str(message) for message in get_messages(response.wsgi_request)]
    if method == 'card':
        assert any('подтверждена' in message for message in messages)
        assert not new_client.session['property_cart']
    else:
        assert 'Выберите способ оплаты.' in messages
        assert new_client.session['property_cart'] == {str(prop.pk): 1}
    assert not Sale.objects.exists()


def test_tc056_guest_review(new_client):
    response = new_client.get(reverse('review_add'))
    assert response.status_code == 302
    assert response['Location'].startswith(reverse('login'))
    assert not Review.objects.exists()


def test_tc058_guest_statistics(new_client):
    assert new_client.get(reverse('statistics')).status_code in (302, 403)


def test_tc059_external_widgets(new_client, monkeypatch):
    monkeypatch.setattr('core.views.fetch_weather', lambda city: {'city': city, 'temp': 12, 'description': 'Ясно'})
    monkeypatch.setattr('core.views.fetch_age_by_name', lambda name: {'name': name, 'age': 32})
    monkeypatch.setattr('core.views.fetch_cat_fact', lambda: {'fact': 'Демонстрационный факт'})
    response = new_client.get(reverse('api_demo'), {'city': 'Minsk', 'name': 'Anna'})
    assert response.status_code == 200
    for value in ('Ясно', '32', 'Демонстрационный факт'):
        assert value in response.content.decode()


def test_tc060_external_fallback(new_client, settings, monkeypatch):
    settings.OPENWEATHER_API_KEY = 'test-only-key'
    events = iter([503, 429, requests.Timeout('test timeout')])

    def send(adapter, request, **kwargs):
        result = next(events)
        if isinstance(result, Exception):
            raise result
        response = requests.Response()
        response.status_code = result
        response.url = request.url
        response._content = b'{}'
        return response

    monkeypatch.setattr(requests.adapters.HTTPAdapter, 'send', send)
    cache.clear()
    try:
        response = new_client.get(reverse('api_demo'))
        assert response.status_code == 200
        assert 'error' in response.context['weather']
        assert response.context['agify']['source'] == 'fallback'
        assert 'error' in response.context['cat_fact']
    finally:
        cache.clear()


def test_tc062_invalid_timezone(new_client, make_user):
    user = make_user()
    before = user.profile.timezone
    new_client.force_login(user)
    response = new_client.post(reverse('profile_settings'), {
        'phone': user.profile.phone, 'birth_date': '1990-01-01', 'timezone': 'Nowhere/Invalid',
    })
    assert response.status_code == 200
    assert 'timezone' in response.context['form'].errors
    user.profile.refresh_from_db()
    assert user.profile.timezone == before
    assert new_client.session.get('user_timezone') != 'Nowhere/Invalid'


def test_tc006_dashboard_guest_and_other_buyer(new_client, make_property, make_buyer, make_employee):
    prop, owner, other, employee = make_property(), make_buyer(), make_buyer(), make_employee()
    Sale.objects.create(property=prop, buyer=owner, employee=employee, amount=prop.price,
                        sale_date=date(2026, 1, 1), contract_date=date(2026, 1, 1))
    response = new_client.get(reverse('dashboard'))
    assert response.status_code == 302
    assert response['Location'].startswith(reverse('login'))
    new_client.force_login(other.user)
    response = new_client.get(reverse('dashboard'))
    assert response.status_code == 200
    assert not response.context['purchases'].exists()


def test_tc054_missing_vacancy_get(new_client):
    assert new_client.get(reverse('vacancy_apply', args=[999999])).status_code == 404


def test_tc057_own_sales_and_charts(new_client, make_property, make_buyer, make_employee, tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    employee, other, buyer = make_employee(), make_employee(), make_buyer()
    for agent, amount in [(employee, Decimal('40000')), (other, Decimal('90000'))]:
        Sale.objects.create(property=make_property(), buyer=buyer, employee=agent, amount=amount,
                            sale_date=date(2026, 1, 1), contract_date=date(2026, 1, 1))
    new_client.force_login(employee.user)
    response = new_client.get(reverse('statistics'))
    assert response.status_code == 200
    assert response.context['stats']['count'] == 1
    for key in ('chart_category', 'chart_timeline'):
        url = response.context[key]
        file = tmp_path / url.removeprefix(settings.MEDIA_URL)
        assert file.read_bytes().startswith(b'\x89PNG\r\n\x1a\n')
        assert url in response.content.decode()


def test_tc034_employee_api_lists_only_assigned_sales(new_client, make_property, make_buyer, make_employee):
    employee, other, buyer = make_employee(), make_employee(), make_buyer()
    assigned = None
    for agent in (employee, other):
        sale = Sale.objects.create(property=make_property(), buyer=buyer, employee=agent,
                                   amount=Decimal('40000'), sale_date=date(2026, 1, 1),
                                   contract_date=date(2026, 1, 1))
        if agent == employee:
            assigned = sale.pk
    new_client.force_login(employee.user)
    response = new_client.get(reverse('api_sales'))
    assert response.status_code == 200
    assert [sale['id'] for sale in response.json()['sales']] == [assigned]
