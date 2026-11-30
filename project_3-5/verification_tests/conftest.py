"""Изолированные фабрики тестовых данных для ЛР2, без demo-БД и старых тестов."""
from datetime import date
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.test import Client

from core.models import Buyer, Category, Employee, Property, Vacancy

User = get_user_model()


@pytest.fixture
def category(db):
    return Category.objects.create(name='Тестовая категория', description='Категория для тестирования')


@pytest.fixture
def second_category(db):
    return Category.objects.create(name='Вторая категория', description='Для фильтра')


@pytest.fixture
def make_property(db, category):
    counter = 0

    def factory(**overrides):
        nonlocal counter
        counter += 1
        data = dict(
            title=f'Объект {counter}', price=Decimal('120000.00'),
            description='Подробное описание тестового объекта',
            characteristics='100 м², 3 комнаты', category=category, is_active=True,
        )
        data.update(overrides)
        return Property.objects.create(**data)

    return factory


@pytest.fixture
def make_user(db):
    counter = 0

    def factory(role='client', superuser=False, **overrides):
        nonlocal counter
        counter += 1
        username = overrides.pop('username', f'vpo_user_{counter}')
        email = overrides.pop('email', f'vpo_{counter}@example.org')
        if superuser:
            user = User.objects.create_superuser(username=username, email=email, password='TestStrongPass123!')
        else:
            user = User.objects.create_user(username=username, email=email, password='TestStrongPass123!')
        profile = user.profile  # Создан сигналом post_save.
        profile.role = role
        profile.birth_date = date(1990, 1, 1)
        profile.phone = f'+375 (29) {100+counter:03d}-44-55'
        profile.timezone = 'Europe/Minsk'
        profile.save()
        for attr, value in overrides.items():
            setattr(user, attr, value)
        if overrides:
            user.save()
        return user

    return factory


@pytest.fixture
def make_employee(make_user):
    counter = 0

    def factory():
        nonlocal counter
        counter += 1
        user = make_user(role='employee')
        employee = Employee.objects.create(
            user=user, full_name=f'Агент {counter}',
            phone=f'+375 (33) {500+counter:03d}-44-55',
            email=user.email, birth_date=date(1985, 1, 1), hire_date=date(2020, 1, 1),
        )
        return employee

    return factory


@pytest.fixture
def make_buyer(make_user):
    def factory(user=None):
        user = user or make_user()
        buyer = Buyer.objects.create(
            user=user, full_name=user.username, email=user.email,
            phone=user.profile.phone, birth_date=date(1990, 1, 1),
        )
        return buyer

    return factory


@pytest.fixture
def make_vacancy(db):
    counter = 0

    def factory(**overrides):
        nonlocal counter
        counter += 1
        data = dict(title=f'Вакансия {counter}', description='Описание вакансии для кандидатов', is_active=True)
        data.update(overrides)
        return Vacancy.objects.create(**data)

    return factory


@pytest.fixture
def new_client():
    """Новый клиент Django, отдельный от прочих тестов и их сессий."""
    return Client()


@pytest.fixture
def application_data():
    return dict(
        full_name='Иван Петров', email='candidate@example.org',
        phone='+375 (29) 123-45-67',
        cover_letter='Опыт работы с клиентами и базами данных.', consent='on',
    )


@pytest.fixture
def sale_data(make_property, make_buyer, make_employee):
    """Три связанные сущности для тестов реальных операций ORM."""
    return make_property(), make_buyer(), make_employee()
