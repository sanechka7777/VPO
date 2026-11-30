"""ЛР4: безопасность нового и старого API, без реальных атак на публичные сети."""
import json
from datetime import date

import pytest
from django.test import override_settings
from django.urls import reverse

from core.models import Sale

pytestmark = pytest.mark.django_db


def login_token(client, user):
    result = client.post(reverse('vpo_api_login'),
                         data=json.dumps({'username': user.username, 'password': 'TestStrongPass123!'}),
                         content_type='application/json')
    assert result.status_code == 200
    return result.json()['token']


def test_token_bears_no_password_and_invalid_after_password_change(new_client, make_user):
    user = make_user()
    token = login_token(new_client, user)
    assert 'TestStrongPass123!' not in token
    user.set_password('CompletelyNewPassword2026!')
    user.save()
    assert new_client.get(reverse('vpo_api_sales'), HTTP_AUTHORIZATION='Bearer ' + token).status_code == 401


def test_expired_signed_token_rejected(new_client, make_user, monkeypatch):
    from core import api_vpo
    user = make_user()
    token = login_token(new_client, user)
    monkeypatch.setattr(api_vpo, 'TOKEN_SECONDS', -1)
    assert new_client.get(reverse('vpo_api_sales'), HTTP_AUTHORIZATION='Bearer ' + token).status_code == 401


def test_unauthenticated_access_is_denied(new_client):
    assert new_client.get(reverse('dashboard')).status_code == 302
    assert new_client.get(reverse('api_sales')).status_code == 401
    assert new_client.get(reverse('vpo_api_sales')).status_code == 401


def test_idor_html_sale_detail_forbidden(new_client, make_employee, make_buyer, make_property):
    owner, other, buyer, prop = make_employee(), make_employee(), make_buyer(), make_property()
    sale = Sale.objects.create(property=prop, buyer=buyer, employee=owner,
                               amount=prop.price, sale_date=date(2026, 1, 1), contract_date=date(2026, 1, 1))
    new_client.force_login(other.user)
    assert new_client.get(reverse('sale_update', args=[sale.pk])).status_code == 404


def test_production_error_does_not_return_stack_or_sql(new_client):
    with override_settings(DEBUG=False):
        response = new_client.get('/api/v1/properties/999999999/')
        assert response.status_code == 404
        text = response.content.decode('utf-8', errors='replace')
        assert 'Traceback' not in text and 'SELECT ' not in text and '/mnt/' not in text
        assert response['Content-Type'].startswith('application/json')


def test_purchase_api_emits_audit_event(new_client, make_buyer, make_employee, make_property, caplog):
    buyer, agent, prop = make_buyer(), make_employee(), make_property()
    prop.agents.add(agent)
    token = login_token(new_client, buyer.user)
    with caplog.at_level('INFO', logger='core.api_vpo'):
        response = new_client.post(reverse('vpo_api_purchase', args=[prop.pk]),
                                   data='{"confirm":true}', content_type='application/json',
                                   HTTP_AUTHORIZATION='Bearer ' + token)
    assert response.status_code == 201
    events = [r.message for r in caplog.records if 'api_purchase_success' in r.message]
    assert len(events) == 1
    assert str(prop.pk) in events[0]
    assert buyer.user.email not in events[0] and buyer.full_name not in events[0]
