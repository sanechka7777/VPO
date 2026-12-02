"""ЛР2: проверка связок Django views/forms/ORM, включая роли и покупку."""
from datetime import date
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from core.models import Buyer, Property, Sale

pytestmark = pytest.mark.django_db


def test_catalog_displays_only_active_property(new_client, make_property):
    visible = make_property(title='Видимая квартира')
    make_property(title='Скрытая квартира', is_active=False)
    response = new_client.get(reverse('catalog'))
    assert response.status_code == 200
    assert list(response.context['properties']) == [visible]


def test_catalog_category_filter(new_client, make_property, second_category):
    selected = make_property(title='Коттедж', category=second_category)
    make_property(title='Квартира')
    response = new_client.get(reverse('catalog'), {'category': second_category.pk})
    assert list(response.context['properties']) == [selected]


@pytest.mark.parametrize('min_price,max_price,expected_titles', [
    ('100000', '130000', {'Квартира'}),
    ('160000', '', {'Дом'}),
    ('', '120000', {'Квартира'}),
    ('500000', '', set()),
])
def test_catalog_filters_by_price(new_client, make_property, min_price, max_price, expected_titles):
    make_property(title='Квартира', price=Decimal('120000'))
    make_property(title='Дом', price=Decimal('180000'))
    response = new_client.get(reverse('catalog'), {'price_min': min_price, 'price_max': max_price})
    assert {x.title for x in response.context['properties']} == expected_titles


def test_catalog_search_and_sort(new_client, make_property):
    make_property(title='Альфа дом', price=Decimal('200000'))
    make_property(title='Бета дом', price=Decimal('100000'))
    make_property(title='Гамма гараж')
    response = new_client.get(reverse('catalog'), {'q': 'дом', 'sort': 'price'})
    assert [p.title for p in response.context['properties']] == ['Бета дом', 'Альфа дом']


def test_catalog_ignores_disallowed_sort_expression(new_client, make_property):
    make_property(title='Альфа')
    response = new_client.get(reverse('catalog'), {'sort': '__class__'})
    assert response.status_code == 200


def test_property_detail_shows_sold_object_without_purchase(new_client, make_property, make_buyer, make_employee):
    prop = make_property(is_active=False)
    Sale.objects.create(property=prop, buyer=make_buyer(), employee=make_employee(),
                        sale_date=date(2026, 1, 1), contract_date=date(2026, 1, 1), amount=prop.price)
    response = new_client.get(reverse('property_detail', args=[prop.pk]))
    assert response.status_code == 200
    assert response.context['has_sale'] is True
    assert not response.context['can_buy']


def test_property_detail_404_for_absent_id(new_client):
    assert new_client.get(reverse('property_detail', args=[999999])).status_code == 404


def test_anonymous_cannot_create_property(new_client):
    response = new_client.get(reverse('property_create'))
    assert response.status_code == 302
    assert '/login/' in response['Location']


def test_client_cannot_manage_property(new_client, make_user, make_property):
    client = make_user()
    prop = make_property()
    new_client.force_login(client)
    for name, args in [('property_create', []), ('property_update', [prop.pk]), ('property_delete', [prop.pk])]:
        assert new_client.get(reverse(name, args=args)).status_code == 403


def test_employee_can_create_and_auto_assign_property(new_client, make_employee, category):
    agent = make_employee()
    new_client.force_login(agent.user)
    response = new_client.post(reverse('property_create'), {
        'title': 'Новая квартира', 'price': '250000.00',
        'description': 'Описание новой недвижимости', 'characteristics': 'Две спальни',
        'category': category.pk, 'is_active': 'on',
    })
    assert response.status_code == 302
    saved = Property.objects.get(title='Новая квартира')
    assert agent in saved.agents.all()


def test_employee_cannot_edit_unassigned_property(new_client, make_employee, make_property):
    agent = make_employee()
    prop = make_property()
    new_client.force_login(agent.user)
    assert new_client.get(reverse('property_update', args=[prop.pk])).status_code == 403
    assert new_client.get(reverse('property_delete', args=[prop.pk])).status_code == 403


def test_employee_can_update_assigned_property(new_client, make_employee, make_property):
    agent = make_employee()
    prop = make_property()
    prop.agents.add(agent)
    new_client.force_login(agent.user)
    response = new_client.post(reverse('property_update', args=[prop.pk]), {
        'title': 'Новая версия', 'price': '120001.00',
        'description': 'Подробное описание новой версии', 'characteristics': '70 метров',
        'category': prop.category.pk, 'is_active': 'on',
    })
    prop.refresh_from_db()
    assert response.status_code == 302
    assert prop.title == 'Новая версия'


def test_property_delete_is_soft_delete_not_physical(new_client, make_employee, make_property):
    agent = make_employee()
    prop = make_property()
    prop.agents.add(agent)
    new_client.force_login(agent.user)
    assert new_client.get(reverse('property_delete', args=[prop.pk])).status_code == 200
    response = new_client.post(reverse('property_delete', args=[prop.pk]))
    prop.refresh_from_db()
    assert response.status_code == 302
    assert not prop.is_active
    assert Property.objects.filter(pk=prop.pk).exists()


def test_anonymous_cannot_buy(new_client, make_property):
    prop = make_property()
    response = new_client.get(reverse('property_buy', args=[prop.pk]))
    assert response.status_code == 302 and '/login/' in response['Location']


def test_employee_cannot_buy(new_client, make_employee, make_property):
    agent = make_employee()
    prop = make_property()
    new_client.force_login(agent.user)
    assert new_client.get(reverse('property_buy', args=[prop.pk])).status_code == 403


def test_purchase_requires_confirmation(new_client, make_buyer, make_employee, make_property):
    buyer = make_buyer()
    agent = make_employee()
    prop = make_property()
    prop.agents.add(agent)
    new_client.force_login(buyer.user)
    response = new_client.post(reverse('property_buy', args=[prop.pk]), {'confirm': ''})
    assert response.status_code == 200
    assert not Sale.objects.filter(property=prop).exists()
    prop.refresh_from_db()
    assert prop.is_active


def test_purchase_creates_linked_sale_and_deactivates_object(new_client, make_buyer, make_employee, make_property):
    buyer = make_buyer()
    agent = make_employee()
    prop = make_property()
    prop.agents.add(agent)
    new_client.force_login(buyer.user)
    response = new_client.post(reverse('property_buy', args=[prop.pk]), {'confirm': 'on'})
    sale = Sale.objects.get(property=prop)
    prop.refresh_from_db()
    assert response.status_code == 302
    assert sale.buyer_id == buyer.pk
    assert sale.employee_id == agent.pk
    assert sale.amount == prop.price
    assert not prop.is_active


def test_purchase_blocked_when_object_inactive(new_client, make_buyer, make_employee, make_property):
    buyer = make_buyer()
    agent = make_employee()
    prop = make_property(is_active=False)
    prop.agents.add(agent)
    new_client.force_login(buyer.user)
    assert new_client.post(reverse('property_buy', args=[prop.pk]), {'confirm': 'on'}).status_code == 404
    assert not Sale.objects.filter(property=prop).exists()


def test_repeat_purchase_request_does_not_make_second_sale(new_client, make_buyer, make_employee, make_property):
    buyer = make_buyer()
    agent = make_employee()
    prop = make_property()
    prop.agents.add(agent)
    new_client.force_login(buyer.user)
    url = reverse('property_buy', args=[prop.pk])
    first = new_client.post(url, {'confirm': 'on'})
    second = new_client.post(url, {'confirm': 'on'})
    assert first.status_code == 302
    assert second.status_code == 404
    assert Sale.objects.filter(property=prop).count() == 1


def test_sales_api_requires_authentication(new_client):
    response = new_client.get(reverse('api_sales'))
    assert response.status_code == 401
    assert response.json()['error'] == 'auth required'


def test_sales_api_scopes_results_to_current_buyer(new_client, make_buyer, make_employee, make_property):
    b1 = make_buyer()
    b2 = make_buyer()
    agent = make_employee()
    p1, p2 = make_property(), make_property()
    for buyer, prop in [(b1, p1), (b2, p2)]:
        Sale.objects.create(property=prop, buyer=buyer, employee=agent,
                            amount=prop.price, contract_date=date(2026, 1, 1), sale_date=date(2026, 1, 1))
    new_client.force_login(b1.user)
    response = new_client.get(reverse('api_sales'))
    assert response.status_code == 200
    assert [s['property__title'] for s in response.json()['sales']] == [p1.title]


def test_sales_api_does_not_allow_post(new_client, make_buyer):
    new_client.force_login(make_buyer().user)
    assert new_client.post(reverse('api_sales')).status_code == 405


def test_sales_list_restricted_to_staff(new_client, make_user):
    new_client.force_login(make_user())
    assert new_client.get(reverse('sale_list')).status_code == 403


def test_staff_sales_list_filters_other_agents(new_client, make_buyer, make_employee, make_property):
    agent = make_employee()
    other = make_employee()
    buyer = make_buyer()
    p1, p2 = make_property(), make_property()
    Sale.objects.create(property=p1, buyer=buyer, employee=agent, amount=p1.price,
                        sale_date=date(2026, 2, 2), contract_date=date(2026, 2, 2))
    Sale.objects.create(property=p2, buyer=buyer, employee=other, amount=p2.price,
                        sale_date=date(2026, 2, 2), contract_date=date(2026, 2, 2))
    new_client.force_login(agent.user)
    response = new_client.get(reverse('sale_list'))
    assert list(response.context['sales'].values_list('property_id', flat=True)) == [p1.pk]


def test_staff_cannot_edit_or_delete_other_agents_sale(new_client, make_buyer, make_employee, make_property):
    agent, other = make_employee(), make_employee()
    prop = make_property()
    sale = Sale.objects.create(property=prop, buyer=make_buyer(), employee=other, amount=prop.price,
                               sale_date=date(2026, 2, 2), contract_date=date(2026, 2, 2))
    new_client.force_login(agent.user)
    assert new_client.get(reverse('sale_update', args=[sale.pk])).status_code == 404
    assert new_client.get(reverse('sale_delete', args=[sale.pk])).status_code == 404


def test_superuser_can_view_all_sales(new_client, make_user, make_buyer, make_employee, make_property):
    admin = make_user(superuser=True)
    prop = make_property()
    Sale.objects.create(property=prop, buyer=make_buyer(), employee=make_employee(), amount=prop.price,
                        sale_date=date(2026, 3, 3), contract_date=date(2026, 3, 3))
    new_client.force_login(admin)
    assert new_client.get(reverse('sale_list')).context['sales'].count() == 1


def test_sale_invalid_dates_rejected_by_model(sale_data):
    prop, buyer, agent = sale_data
    with pytest.raises(ValidationError):
        Sale.objects.create(property=prop, buyer=buyer, employee=agent, amount=prop.price,
                            sale_date=date(2026, 1, 1), contract_date=date(2026, 2, 1))


def test_property_negative_price_rejected_by_model(make_property):
    with pytest.raises(ValidationError):
        make_property(price=Decimal('-0.01'))


def test_sale_amount_zero_rejected_by_model(sale_data):
    prop, buyer, agent = sale_data
    with pytest.raises(ValidationError):
        Sale.objects.create(property=prop, buyer=buyer, employee=agent, amount=Decimal('0'),
                            sale_date=date(2026, 1, 1), contract_date=date(2026, 1, 1))


@pytest.mark.parametrize('data,expected', [
    ({'method': 'card'}, 302), ({'method': 'cash'}, 302),
    ({'method': 'transfer'}, 302), ({'method': 'fake'}, 200),
])
def test_demo_payment_displays_or_empties_cart_without_real_sale(new_client, make_property, data, expected):
    prop = make_property()
    new_client.post(reverse('cart_add', args=[prop.pk]))
    response = new_client.post(reverse('payment'), data)
    assert response.status_code == expected
    assert Sale.objects.count() == 0  # Намеренно учебная оплата; НЕ покупка.
    if expected == 302:
        assert new_client.session['property_cart'] == {}
    else:
        assert str(prop.pk) in new_client.session['property_cart']


def test_cart_add_is_post_only(new_client, make_property):
    prop = make_property()
    assert new_client.get(reverse('cart_add', args=[prop.pk])).status_code == 405


def test_cart_add_and_remove_use_session(new_client, make_property):
    prop = make_property()
    new_client.post(reverse('cart_add', args=[prop.pk]))
    assert new_client.session['property_cart'][str(prop.pk)] == 1
    new_client.post(reverse('cart_remove', args=[prop.pk]))
    assert str(prop.pk) not in new_client.session['property_cart']


@pytest.mark.parametrize('action,expected', [('plus', 2), ('minus', 0)])
def test_cart_adjust_quantity(new_client, make_property, action, expected):
    prop = make_property()
    new_client.post(reverse('cart_add', args=[prop.pk]))
    new_client.post(reverse('cart_change', args=[prop.pk, action]))
    assert new_client.session['property_cart'].get(str(prop.pk), 0) == expected


def test_cart_rejects_external_redirect(new_client, make_property):
    prop = make_property()
    response = new_client.post(reverse('cart_add', args=[prop.pk]), {'next': 'https://attacker.example/'})
    assert response.status_code == 302
    assert response['Location'] == reverse('cart')


def test_registration_creates_client_profile_and_buyer(new_client):
    response = new_client.post(reverse('register'), {
        'username': 'new_vpo_client', 'email': 'fresh@example.org',
        'password1': 'UniquePassword2026!', 'password2': 'UniquePassword2026!',
        'phone': '+375 (29) 444-55-66', 'birth_date': '1995-05-05',
        'timezone': 'Europe/Minsk',
    })
    assert response.status_code == 302, getattr(response.context, 'errors', None)
    buyer = Buyer.objects.get(user__username='new_vpo_client')
    assert buyer.user.profile.role == 'client'
    assert buyer.user.is_authenticated


def test_registration_duplicate_email_rejected(new_client, make_user):
    make_user(email='existing@example.org')
    response = new_client.post(reverse('register'), {
        'username': 'new_unique_client', 'email': 'existing@example.org',
        'password1': 'UniquePassword2026!', 'password2': 'UniquePassword2026!',
        'phone': '+375 (29) 444-55-66', 'birth_date': '1995-05-05', 'timezone': 'Europe/Minsk',
    })
    assert response.status_code == 200
    assert 'email' in response.context['form'].errors
    assert Buyer.objects.count() == 0


def test_dashboard_redirects_anonymous(new_client):
    assert new_client.get(reverse('dashboard')).status_code == 302


def test_client_dashboard_shows_only_own_purchases(new_client, make_buyer, make_employee, make_property):
    buyer = make_buyer()
    other = make_buyer()
    agent = make_employee()
    prop, prop2 = make_property(), make_property()
    Sale.objects.create(property=prop, buyer=buyer, employee=agent, amount=prop.price,
                        sale_date=date(2026, 1, 1), contract_date=date(2026, 1, 1))
    Sale.objects.create(property=prop2, buyer=other, employee=agent, amount=prop2.price,
                        sale_date=date(2026, 1, 1), contract_date=date(2026, 1, 1))
    new_client.force_login(buyer.user)
    response = new_client.get(reverse('dashboard'))
    assert response.status_code == 200
    assert list(response.context['purchases'].values_list('property_id', flat=True)) == [prop.pk]


def test_login_and_logout_use_django_session(new_client, make_user):
    user = make_user()
    # Arrange: пользователь создан, клиент не авторизован.
    assert '_auth_user_id' not in new_client.session
    # Act: реальный LoginView без force_login.
    response = new_client.post(reverse('login'), {'username': user.username, 'password': 'TestStrongPass123!'})
    assert response.status_code == 302
    assert new_client.session['_auth_user_id'] == str(user.pk)
    # Act: LogoutView Django 5 выполняется по POST.
    result = new_client.post(reverse('logout'))
    assert result.status_code == 302
    assert '_auth_user_id' not in new_client.session


def test_login_rejects_wrong_password(new_client, make_user):
    user = make_user()
    response = new_client.post(reverse('login'), {'username': user.username, 'password': 'wrong-password'})
    assert response.status_code == 200
    assert '_auth_user_id' not in new_client.session


def test_admin_can_create_update_and_delete_sale(new_client, make_user, sale_data):
    prop, buyer, agent = sale_data
    admin = make_user(superuser=True)
    new_client.force_login(admin)
    payload = {
        'property': prop.pk, 'buyer': buyer.pk, 'employee': agent.pk,
        'amount': '120000.00', 'sale_date': '2026-01-20', 'contract_date': '2026-01-20',
    }
    created = new_client.post(reverse('sale_create'), payload)
    assert created.status_code == 302
    sale = Sale.objects.get(property=prop)
    prop.refresh_from_db()
    assert not prop.is_active
    payload['amount'] = '130000.00'
    updated = new_client.post(reverse('sale_update', args=[sale.pk]), payload)
    assert updated.status_code == 302
    sale.refresh_from_db()
    assert sale.amount == Decimal('130000.00')
    assert new_client.get(reverse('sale_delete', args=[sale.pk])).status_code == 200
    deleted = new_client.post(reverse('sale_delete', args=[sale.pk]))
    assert deleted.status_code == 302
    assert not Sale.objects.filter(pk=sale.pk).exists()
    prop.refresh_from_db()
    assert not prop.is_active  # Восстановление отдельное действие, не часть удаления Sale.


def test_superuser_can_see_every_sale_in_api(new_client, make_user, sale_data):
    prop, buyer, agent = sale_data
    Sale.objects.create(property=prop, buyer=buyer, employee=agent,
                        sale_date=date(2026, 1, 1), contract_date=date(2026, 1, 1), amount=prop.price)
    new_client.force_login(make_user(superuser=True))
    response = new_client.get(reverse('api_sales'))
    assert response.status_code == 200
    assert len(response.json()['sales']) == 1


def test_registration_duplicate_phone_rejected(new_client, make_user):
    existing = make_user()
    response = new_client.post(reverse('register'), {
        'username': 'another_unique_account', 'email': 'new_phone_check@example.org',
        'password1': 'UniquePassword2026!', 'password2': 'UniquePassword2026!',
        'phone': existing.profile.phone, 'birth_date': '1995-05-05', 'timezone': 'Europe/Minsk',
    })
    assert response.status_code == 200
    assert 'phone' in response.context['form'].errors
    assert not Buyer.objects.filter(email='new_phone_check@example.org').exists()


def test_registration_rejects_underage_user(new_client):
    response = new_client.post(reverse('register'), {
        'username': 'young_candidate', 'email': 'young@example.org',
        'password1': 'UniquePassword2026!', 'password2': 'UniquePassword2026!',
        'phone': '+375 (29) 222-33-44', 'birth_date': '2020-01-01', 'timezone': 'Europe/Minsk',
    })
    assert response.status_code == 200
    assert 'birth_date' in response.context['form'].errors
    assert not Buyer.objects.filter(email='young@example.org').exists()
