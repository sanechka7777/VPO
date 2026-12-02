"""Независимые API-проверки ЛР4: токены, HTTP-контракт, роли и IDOR."""
import json
from datetime import date
from decimal import Decimal

import pytest
from django.urls import reverse

from core.models import Sale
from core.vacancy_application import VacancyApplication

pytestmark = pytest.mark.django_db


def post(client, url, data, token=None):
    options = {'content_type': 'application/json'}
    if token:
        options['HTTP_AUTHORIZATION'] = 'Bearer ' + token
    return client.post(url, data=json.dumps(data), **options)


def login(client, user):
    result = post(client, reverse('vpo_api_login'),
                  {'username': user.username, 'password': 'TestStrongPass123!'})
    assert result.status_code == 200, result.content
    return result.json()['token']


def test_login_token_expires_by_signature(new_client, make_user):
    user = make_user()
    token = login(new_client, user)
    assert new_client.get(reverse('vpo_api_sales'), HTTP_AUTHORIZATION='Bearer ' + token).status_code == 200
    assert new_client.get(reverse('vpo_api_sales'), HTTP_AUTHORIZATION='Bearer invalid').status_code == 401
    assert new_client.get(reverse('vpo_api_sales')).status_code == 401


def test_login_wrong_credentials_and_bad_content_type(new_client, make_user):
    make_user(username='alice')
    assert post(new_client, reverse('vpo_api_login'), {'username': 'alice', 'password': 'no'}).status_code == 401
    assert new_client.post(reverse('vpo_api_login'), {'username': 'alice'}).status_code == 415
    assert new_client.post(reverse('vpo_api_login'), data='{"', content_type='application/json').status_code == 400


def test_register_creates_client_and_then_logs_in(new_client):
    body = {'username': 'vpo_api_new', 'email': 'apinew@example.org',
            'password1': 'TestStrongPass123!', 'password2': 'TestStrongPass123!',
            'phone': '+375 (29) 800-11-22', 'birth_date': '1995-05-05', 'timezone': 'Europe/Minsk'}
    result = post(new_client, reverse('vpo_api_register'), body)
    assert result.status_code == 201, result.content
    result = post(new_client, reverse('vpo_api_login'),
                  {'username': body['username'], 'password': body['password1']})
    assert result.status_code == 200
    assert result.json()['role'] == 'client'


def test_register_invalid_email_no_record(new_client):
    result = post(new_client, reverse('vpo_api_register'), {'username': 'x', 'email': 'not-email'})
    assert result.status_code == 400
    assert 'fields' in result.json()


def test_properties_public_and_detail(new_client, make_property):
    public = make_property(title='ЛР4 объект')
    make_property(title='ЛР4 скрыт', is_active=False)
    result = new_client.get(reverse('vpo_api_properties'))
    assert result.status_code == 200
    assert [x['id'] for x in result.json()['properties']] == [public.pk]
    assert new_client.get(reverse('vpo_api_property', args=[public.pk])).json()['property']['title'] == public.title
    assert new_client.get(reverse('vpo_api_property', args=[999999])).status_code == 404


def test_properties_create_permission_and_validation(new_client, make_user, make_employee, category):
    url = reverse('vpo_api_properties')
    payload = {'title': 'API квартира', 'description': 'Описание квартиры', 'characteristics': '100 м2',
               'price': '120000', 'category': category.pk, 'is_active': True}
    assert post(new_client, url, payload).status_code == 401
    client = make_user()
    assert post(new_client, url, payload, login(new_client, client)).status_code == 403
    agent = make_employee()
    agent_token = login(new_client, agent.user)
    assert post(new_client, url, dict(payload, price='-3'), agent_token).status_code == 400
    result = post(new_client, url, payload, agent_token)
    assert result.status_code == 201, result.content
    assert result.json()['property']['title'] == 'API квартира'


def test_property_patch_idor_and_delete(new_client, make_employee, make_property):
    owner, stranger = make_employee(), make_employee()
    prop = make_property()
    prop.agents.add(owner)
    token = login(new_client, stranger.user)
    url = reverse('vpo_api_property', args=[prop.pk])
    assert new_client.generic('PATCH', url, json.dumps({'title': 'Hacked'}),
                              content_type='application/json', HTTP_AUTHORIZATION='Bearer ' + token).status_code == 403
    assert new_client.delete(url, HTTP_AUTHORIZATION='Bearer ' + token).status_code == 403
    token = login(new_client, owner.user)
    assert new_client.generic('PATCH', url, json.dumps({'title': 'Отредактирован'}),
                              content_type='application/json', HTTP_AUTHORIZATION='Bearer ' + token).status_code == 200
    result = new_client.delete(url, HTTP_AUTHORIZATION='Bearer ' + token)
    assert result.status_code == 200
    assert result.json()['property']['is_active'] is False


def test_purchase_and_repeated_purchase(new_client, make_buyer, make_employee, make_property):
    buyer, agent, prop = make_buyer(), make_employee(), make_property()
    prop.agents.add(agent)
    url = reverse('vpo_api_purchase', args=[prop.pk])
    token = login(new_client, buyer.user)
    assert post(new_client, url, {'confirm': False}, token).status_code == 400
    assert post(new_client, url, {'confirm': True}, 'bad-token').status_code == 401
    result = post(new_client, url, {'confirm': True}, token)
    assert result.status_code == 201, result.content
    assert result.json()['status'] == 'sold'
    assert Sale.objects.filter(property=prop).count() == 1
    assert post(new_client, url, {'confirm': True}, token).status_code == 409


def test_sold_object_cannot_be_reactivated_via_new_api(new_client, make_user, make_buyer, make_employee, make_property):
    admin = make_user(superuser=True)
    buyer, agent, prop = make_buyer(), make_employee(), make_property(is_active=False)
    Sale.objects.create(property=prop, buyer=buyer, employee=agent, sale_date=date(2026, 3, 3),
                        contract_date=date(2026, 3, 3), amount=Decimal('120000'))
    token = login(new_client, admin)
    url = reverse('vpo_api_property', args=[prop.pk])
    result = new_client.generic('PATCH', url, json.dumps({'is_active': True}),
                                content_type='application/json', HTTP_AUTHORIZATION='Bearer ' + token)
    assert result.status_code == 409


def test_sales_idor_separates_client_records(new_client, make_buyer, make_employee, make_property):
    b1, b2, agent = make_buyer(), make_buyer(), make_employee()
    p1, p2 = make_property(), make_property()
    for b, p in ((b1, p1), (b2, p2)):
        Sale.objects.create(buyer=b, employee=agent, property=p, amount=p.price,
                            sale_date=date(2026, 3, 3), contract_date=date(2026, 3, 3))
    t1 = login(new_client, b1.user)
    sales = new_client.get(reverse('vpo_api_sales'), HTTP_AUTHORIZATION='Bearer ' + t1).json()['sales']
    assert [s['property_id'] for s in sales] == [p1.pk]


def test_apply_guest_and_validation(new_client, make_vacancy, application_data):
    vacancy = make_vacancy()
    url = reverse('vpo_api_apply', args=[vacancy.pk])
    invalid = dict(application_data, consent=False)
    assert post(new_client, url, invalid).status_code == 400
    assert VacancyApplication.objects.count() == 0
    valid = dict(application_data, consent=True)
    response = post(new_client, url, valid)
    assert response.status_code == 201, response.content
    assert VacancyApplication.objects.get().user is None


def test_apply_logged_in_does_not_trust_submitted_user_id(new_client, make_user, make_vacancy, application_data):
    user = make_user()
    other = make_user()
    token = login(new_client, user)
    vacancy = make_vacancy()
    response = post(new_client, reverse('vpo_api_apply', args=[vacancy.pk]),
                    dict(application_data, consent=True, user_id=other.pk), token)
    assert response.status_code == 201
    assert VacancyApplication.objects.get().user_id == user.pk


def test_apply_closed_vacancy_and_unsupported_method(new_client, make_vacancy, application_data):
    closed = make_vacancy(is_active=False)
    url = reverse('vpo_api_apply', args=[closed.pk])
    assert post(new_client, url, dict(application_data, consent=True)).status_code == 404
    assert new_client.get(url).status_code == 405


def test_old_session_api_keeps_its_contract(new_client, make_buyer):
    buyer = make_buyer()
    assert new_client.get(reverse('api_sales')).status_code == 401
    new_client.force_login(buyer.user)
    assert new_client.get(reverse('api_sales')).status_code == 200
    assert new_client.get(reverse('vpo_api_sales')).status_code == 401
