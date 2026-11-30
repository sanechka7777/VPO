"""ЛР2: модульное тестирование функций, форм и алгоритмов без сети."""
from datetime import date, datetime, timezone as dt_timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
from django.core.exceptions import ValidationError
from django.test import RequestFactory

from core import external_api, statistics, timezone_utils, validators, views
from core.forms import PurchaseConfirmForm
from core.vacancy_application import VacancyApplicationForm


@pytest.mark.parametrize('phone', [
    '+375 (29) 123-45-67', '+375 (33) 000-00-00',
    '+375 (44) 999-99-99', '+375 (25) 555-12-34',
])
def test_phone_accepts_supported_mobile_codes(phone):
    # Arrange: корректный номер. Act + Assert: валидатор не бросает исключение.
    assert validators.validate_belarus_phone(phone) is None


@pytest.mark.parametrize('phone', [
    '', '123456789', '+375 29 123-45-67', '+375 (17) 123-45-67',
    '+375 (29) 123-4567', '+375 (29) 123-45-6a', '  +375 (29) 123-45-67',
])
def test_phone_rejects_invalid_input(phone):
    with pytest.raises(ValidationError):
        validators.validate_belarus_phone(phone)


@pytest.mark.parametrize('birthday,valid', [
    (date(2000, 1, 1), True),
    (date(2010, 12, 31), False),
    (date(2020, 1, 1), False),
    (None, True),
])
def test_age_validation_uses_date_threshold(birthday, valid):
    # Arrange: замороженное системное время.
    fixed = datetime(2026, 11, 15, tzinfo=dt_timezone.utc)
    with patch('core.validators.timezone.now', return_value=fixed):
        # Act/Assert
        if valid:
            validators.validate_age_18_plus(birthday)
        else:
            with pytest.raises(ValidationError):
                validators.validate_age_18_plus(birthday)


@pytest.mark.parametrize('birthday,valid', [
    (date(2008, 11, 15), True), (date(2008, 11, 16), False),
    (date(2008, 11, 14), True),
])
def test_age_exactly_eighteen_boundary(birthday, valid):
    with patch('core.validators.timezone.now', return_value=datetime(2026, 11, 15, tzinfo=dt_timezone.utc)):
        if valid:
            validators.validate_age_18_plus(birthday)
        else:
            with pytest.raises(ValidationError):
                validators.validate_age_18_plus(birthday)


@pytest.mark.parametrize('value', ['UTC', 'Europe/Minsk', 'Europe/Amsterdam'])
def test_timezone_accepts_real_iana_names(value):
    assert timezone_utils.valid_timezone_name(value)


@pytest.mark.parametrize('value', ['Mars/Olympus', '', None, 'Europe/not-a-place'])
def test_timezone_rejects_invalid_names(value):
    assert not timezone_utils.valid_timezone_name(value)


def test_timezone_falls_back_for_invalid_value(settings):
    settings.DEFAULT_USER_TIMEZONE = 'Europe/Minsk'
    assert timezone_utils.safe_zoneinfo('invalid').key == 'Europe/Minsk'


def test_timezone_header_used_for_guest(rf):
    request = rf.get('/', HTTP_X_TIMEZONE='Europe/Amsterdam')
    request.user = SimpleNamespace(is_authenticated=False)
    request.session = {}
    assert timezone_utils.get_user_timezone_name(request) == 'Europe/Amsterdam'


def test_timezone_session_has_priority_over_header(rf):
    request = rf.get('/', HTTP_X_TIMEZONE='Europe/Amsterdam')
    request.user = SimpleNamespace(is_authenticated=False)
    request.session = {'user_timezone': 'UTC'}
    assert timezone_utils.get_user_timezone_name(request) == 'UTC'


def test_timezone_converts_known_timestamp():
    source = datetime(2026, 1, 15, 12, 0, tzinfo=dt_timezone.utc)
    result = timezone_utils.to_user_local(source, 'Europe/Minsk')
    assert result.hour == 15


def test_timezone_format_for_none():
    assert timezone_utils.format_dd_mm_yyyy(None) == '—'


def test_calendar_contains_title_and_days():
    rendered = timezone_utils.text_calendar(2026, 11, 'Europe/Minsk')
    assert '11/2026' in rendered and '30' in rendered


@pytest.mark.parametrize('value,expected', [
    (None, None), ('120.00', Decimal('120.00')),
    ('garbage', None), ('-120', None),
])
def test_decimal_get_parser(value, expected):
    params = {} if value is None else {'price_min': value}
    request = RequestFactory().get('/catalog/', params)
    with patch('core.views.messages.error') as alert:
        actual = views._parse_decimal_param(request, 'price_min')
    assert actual == expected
    assert alert.called == (value in ('garbage', '-120'))


def test_profile_check_anonymous_returns_none():
    assert views._user_profile(SimpleNamespace(is_authenticated=False)) is None


def test_client_role_detection_with_stubbed_dependencies():
    user = SimpleNamespace(is_authenticated=True, profile=SimpleNamespace(role='client'))
    assert views._is_client(user)
    assert not views._is_employee(user)


def test_property_access_superuser_is_allowed():
    user = SimpleNamespace(is_authenticated=True, is_superuser=True)
    assert views._can_manage_property(user, Mock())


def test_purchase_confirmation_requires_checked_checkbox():
    assert not PurchaseConfirmForm({'confirm': ''}).is_valid()
    assert PurchaseConfirmForm({'confirm': 'on'}).is_valid()


@pytest.mark.parametrize('overrides,field', [
    ({'email': 'broken-mail'}, 'email'),
    ({'full_name': ''}, 'full_name'),
    ({'cover_letter': ''}, 'cover_letter'),
    ({'cover_letter': 'x' * 2001}, 'cover_letter'),
    ({'consent': ''}, 'consent'),
])
def test_vacancy_form_rejects_invalid_inputs(overrides, field):
    data = dict(full_name='Кандидат', email='candidate@example.org', phone='', cover_letter='Опыта достаточно', consent='on')
    data.update(overrides)
    form = VacancyApplicationForm(data)
    assert not form.is_valid()
    assert field in form.errors


def test_vacancy_form_accepts_minimum_fields():
    form = VacancyApplicationForm({
        'full_name': 'Кандидат', 'email': 'a@example.org',
        'phone': '', 'cover_letter': 'Готов работать', 'consent': 'on',
    })
    assert form.is_valid(), form.errors


@pytest.mark.parametrize('values,expected', [
    ([], {'mean': 0, 'median': 0, 'mode': 0, 'total': 0, 'count': 0}),
    ([100, 100, 200], {'mean': 133.33, 'median': 100, 'mode': 100, 'total': 400, 'count': 3}),
    ([200], {'mean': 200, 'median': 200, 'mode': 200, 'total': 200, 'count': 1}),
])
def test_sale_statistics_pure_data(values, expected):
    data = [SimpleNamespace(amount=Decimal(str(x))) for x in values]
    assert statistics.sale_amount_stats(data) == expected


def test_client_age_statistics_without_buyers():
    assert statistics.client_age_stats([]) == {'mean': 0, 'median': 0, 'count': 0}


def test_external_api_fallback_is_deterministic():
    first = external_api._fallback_age_by_name('Unknown')
    second = external_api._fallback_age_by_name('Unknown')
    assert first == second
    assert 25 <= first['age'] <= 59
    assert first['source'] == 'fallback'


def test_parallel_widgets_uses_mocked_dependency_functions():
    with patch('core.parallel_utils.fetch_weather', return_value={'temp': 14}) as weather, \
         patch('core.parallel_utils.fetch_cat_fact', return_value={'fact': 'test'}), \
         patch('core.parallel_utils.fetch_age_by_name', return_value={'age': 30}):
        result = __import__('core.parallel_utils', fromlist=['fetch_home_widgets_parallel']).fetch_home_widgets_parallel('Minsk', 'Anna')
    weather.assert_called_once_with('Minsk')
    assert result['weather']['temp'] == 14
    assert result['agify']['age'] == 30
    assert result['cat_fact']['fact'] == 'test'


def test_parallel_widgets_handles_mocked_service_failure():
    with patch('core.parallel_utils.fetch_weather', side_effect=RuntimeError('network down')), \
         patch('core.parallel_utils.fetch_cat_fact', return_value={'fact': 'ok'}), \
         patch('core.parallel_utils.fetch_age_by_name', return_value={'age': 20}):
        result = __import__('core.parallel_utils', fromlist=['fetch_home_widgets_parallel']).fetch_home_widgets_parallel('Minsk', 'Anna')
    assert 'network down' in result['weather']['error']


def test_cached_service_loader_invoked_once():
    from django.core.cache import cache
    cache.clear()
    loader = Mock(return_value={'value': 5})
    assert external_api._cached('unit:test', loader) == {'value': 5}
    assert external_api._cached('unit:test', loader) == {'value': 5}
    loader.assert_called_once()
