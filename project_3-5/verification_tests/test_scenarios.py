"""ЛР2: последовательности переходов Property и отклика на вакансию.

Property: [создание] -> доступен -> скрыт -> доступен -> продан;
Заявка: активная вакансия -> валидная отправка -> сохранённый отклик.
"""
from datetime import date

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.urls import reverse

from core.models import Property, Sale
from core.vacancy_application import VacancyApplication

pytestmark = pytest.mark.django_db


def test_property_lifecycle_create_hide_reactivate_buy(new_client, make_user, make_employee, category, make_buyer):
    # Arrange: сотрудник, покупатель и категория.
    agent = make_employee()
    buyer = make_buyer()
    new_client.force_login(agent.user)
    create_url = reverse('property_create')
    initial = {
        'title': 'Жизненный цикл', 'price': '130000.00',
        'description': 'Описание тестируемой недвижимости', 'characteristics': 'Три комнаты',
        'category': category.pk, 'is_active': 'on',
    }
    # Act: создание => ACTIVE.
    assert new_client.post(create_url, initial).status_code == 302
    prop = Property.objects.get(title='Жизненный цикл')
    assert prop.is_active and not Sale.objects.filter(property=prop).exists()

    # Act: soft delete => HIDDEN.
    assert new_client.post(reverse('property_delete', args=[prop.pk])).status_code == 302
    prop.refresh_from_db()
    assert not prop.is_active and not Sale.objects.filter(property=prop).exists()

    # Act: редактирование с восстановлением => ACTIVE.
    assert new_client.post(reverse('property_update', args=[prop.pk]), initial).status_code == 302
    prop.refresh_from_db()
    assert prop.is_active

    # Act: покупка авторизованным клиентом => SOLD.
    new_client.force_login(buyer.user)
    assert new_client.post(reverse('property_buy', args=[prop.pk]), {'confirm': 'on'}).status_code == 302
    prop.refresh_from_db()
    assert not prop.is_active
    assert Sale.objects.filter(property=prop, buyer=buyer, employee=agent).count() == 1

    # Assert: повторный HTTP POST на покупку НЕ порождает вторую продажу.
    assert new_client.post(reverse('property_buy', args=[prop.pk]), {'confirm': 'on'}).status_code == 404
    assert Sale.objects.filter(property=prop).count() == 1


def test_hidden_property_not_buyable_even_by_client(new_client, make_employee, make_property, make_buyer):
    agent = make_employee()
    buyer = make_buyer()
    prop = make_property()
    prop.agents.add(agent)
    new_client.force_login(agent.user)
    new_client.post(reverse('property_delete', args=[prop.pk]))
    new_client.force_login(buyer.user)
    response = new_client.post(reverse('property_buy', args=[prop.pk]), {'confirm': 'on'})
    assert response.status_code == 404
    assert Sale.objects.count() == 0


def test_application_lifecycle_form_validation_then_persistence(new_client, make_vacancy, application_data):
    vacancy = make_vacancy()
    url = reverse('vacancy_apply', args=[vacancy.pk])
    # Arrange/Act: форма доступна, но невалидный POST не создаёт отклик.
    assert new_client.get(url).status_code == 200
    invalid = dict(application_data, consent='')
    response = new_client.post(url, invalid)
    assert response.status_code == 200
    assert VacancyApplication.objects.count() == 0

    # Act/Assert: исправление данных -> переход к сохранённому отклику.
    response = new_client.post(url, application_data)
    assert response.status_code == 302
    assert VacancyApplication.objects.filter(vacancy=vacancy, email=application_data['email'], consent=True).count() == 1


def test_application_inactive_vacancy_cannot_progress(new_client, make_vacancy, application_data):
    vacancy = make_vacancy(is_active=False)
    assert new_client.post(reverse('vacancy_apply', args=[vacancy.pk]), application_data).status_code == 404
    assert not VacancyApplication.objects.exists()


def test_regression_duplicate_sale_must_be_forbidden_at_model_boundary(sale_data):
    prop, buyer, agent = sale_data
    data = {'property': prop, 'buyer': buyer, 'employee': agent,
            'amount': prop.price, 'sale_date': date(2026, 1, 1), 'contract_date': date(2026, 1, 1)}
    Sale.objects.create(**data)
    # Ожидаемое целевое требование: повторная запись должна быть отвергнута.
    with pytest.raises(ValidationError):
        Sale.objects.create(**data)
    with pytest.raises(IntegrityError), transaction.atomic():
        Sale.objects.bulk_create([Sale(**data)])
    assert Sale.objects.filter(property=prop).count() == 1


def test_regression_purchase_must_roll_back_sale_when_property_save_fails(new_client, make_buyer, make_employee, make_property, monkeypatch):
    buyer, agent, prop = make_buyer(), make_employee(), make_property()
    prop.agents.add(agent)
    new_client.force_login(buyer.user)
    real_save = Property.save

    def failing_save(instance, *args, **kwargs):
        if instance.pk == prop.pk and instance.is_active is False:
            raise RuntimeError('simulated write failure')
        return real_save(instance, *args, **kwargs)

    monkeypatch.setattr(Property, 'save', failing_save)
    with pytest.raises(RuntimeError, match='simulated write failure'):
        new_client.post(reverse('property_buy', args=[prop.pk]), {'confirm': 'on'})
    assert not Sale.objects.filter(property=prop).exists(), 'Половина операции сохранилась в БД'
    prop.refresh_from_db()
    assert prop.is_active


def test_regression_sold_object_cannot_be_reactivated_without_sale_resolution(new_client, make_user, sale_data):
    prop, buyer, agent = sale_data
    sale = Sale.objects.create(property=prop, buyer=buyer, employee=agent, amount=prop.price,
                               sale_date=date(2026, 1, 1), contract_date=date(2026, 1, 1))
    prop.is_active = False
    prop.save()
    admin = make_user(superuser=True)
    new_client.force_login(admin)
    new_client.post(reverse('property_update', args=[prop.pk]), {
        'title': prop.title, 'price': str(prop.price), 'description': prop.description,
        'characteristics': prop.characteristics, 'category': prop.category_id, 'is_active': 'on',
    })
    prop.refresh_from_db()
    assert Sale.objects.filter(pk=sale.pk).exists()
    assert not prop.is_active, 'Проданный объект вернулся в доступное состояние'


def test_regression_purchase_must_log_success_without_personal_data(
    new_client, make_buyer, make_employee, make_property, django_capture_on_commit_callbacks,
):
    from unittest.mock import patch
    buyer, agent, prop = make_buyer(), make_employee(), make_property()
    prop.agents.add(agent)
    new_client.force_login(buyer.user)
    # Записываем только ID объектов, не ФИО/email/телефоны соискателей.
    with patch('core.views.logger.info') as logged, django_capture_on_commit_callbacks(execute=True):
        assert new_client.post(reverse('property_buy', args=[prop.pk]), {'confirm': 'on'}).status_code == 302
    sale = Sale.objects.get(property=prop)
    logged.assert_called_once_with('purchase_success sale_id=%s property_id=%s', sale.pk, prop.pk)
