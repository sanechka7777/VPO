"""ЛР2: дополнительные модули, команды БД, графики и UI-взаимодействия без браузера."""
from datetime import date
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.core.management import call_command
from django.urls import reverse

from core import statistics
from core.charts import _safe_suffix, chart_sales_by_category, chart_sales_timeline
from core.models import Category, Property, Review, Sale, Vacancy

pytestmark = pytest.mark.django_db


def test_seed_data_populates_demo_domain_without_demo_accounts():
    from django.contrib.auth.models import User
    call_command('seed_data', with_demo_users=False, with_demo_admin=False, verbosity=0)
    assert Category.objects.count() >= 10
    assert Property.objects.count() >= 10
    assert Vacancy.objects.filter(is_active=True).count() >= 1
    assert User.objects.count() == 0


def test_seed_data_with_users_populates_linked_sales():
    from core.models import Buyer, Employee
    call_command('seed_data', with_demo_users=True, with_demo_admin=False, verbosity=0)
    assert Buyer.objects.count() >= 10
    assert Employee.objects.count() >= 1
    assert Sale.objects.count() >= 1


def test_seed_data_run_twice_does_not_duplicate_categories():
    call_command('seed_data', with_demo_users=False, with_demo_admin=False, verbosity=0)
    first = Category.objects.count()
    call_command('seed_data', with_demo_users=False, with_demo_admin=False, verbosity=0)
    assert Category.objects.count() == first


def test_wait_for_db_accepts_available_database():
    call_command('wait_for_db', retries=1, delay=0)


def test_stats_category_uses_related_objects(make_property, second_category):
    make_property(title='Alpha1')
    make_property(title='Alpha2')
    make_property(title='Beta', category=second_category)
    result = statistics.popular_category_by_count(Property.objects.all())
    assert result['category__name'] == 'Тестовая категория'
    assert result['cnt'] == 2


def test_stats_profit_counts_sale_amount_not_listing_price(make_property, second_category, make_buyer, make_employee):
    buyer, agent = make_buyer(), make_employee()
    p1 = make_property(title='Alpha')
    p2 = make_property(title='Beta', category=second_category)
    for prop, amount in [(p1, Decimal('9000')), (p2, Decimal('30000'))]:
        Sale.objects.create(property=prop, buyer=buyer, employee=agent, amount=amount,
                            sale_date=date(2026, 3, 3), contract_date=date(2026, 3, 3))
    result = statistics.profitable_category(Sale.objects.all())
    assert result['property__category__name'] == second_category.name
    assert result['total'] == Decimal('30000')


def test_stats_no_data_fallback(make_property):
    assert statistics.popular_category_by_count(Property.objects.none())['cnt'] == 0
    assert statistics.profitable_category(Sale.objects.none())['total'] == 0


def test_age_algorithm_uses_last_birthday():
    assert statistics.calculate_age(date(2000, 12, 10), today=date(2026, 1, 5)) == 25
    assert statistics.calculate_age(date(2000, 1, 5), today=date(2026, 1, 5)) == 26
    assert statistics.calculate_age(None) is None


def test_chart_suffix_strips_unsafe_path():
    assert '/' not in _safe_suffix('../outside')
    assert _safe_suffix('') == 'all'


def test_charts_create_two_real_png_in_temporary_dir(tmp_path, settings, sale_data):
    prop, buyer, agent = sale_data
    Sale.objects.create(property=prop, buyer=buyer, employee=agent,
                        sale_date=date(2026, 3, 3), contract_date=date(2026, 3, 3), amount=prop.price)
    settings.MEDIA_ROOT = tmp_path
    first = chart_sales_by_category(Sale.objects.all(), suffix='verification')
    second = chart_sales_timeline(Sale.objects.all(), suffix='verification')
    assert (tmp_path / 'charts' / first.rsplit('/', 1)[-1]).is_file()
    assert (tmp_path / 'charts' / second.rsplit('/', 1)[-1]).is_file()


def test_charts_empty_data_are_rendered(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    assert chart_sales_by_category(Sale.objects.none()).endswith('.png')
    assert chart_sales_timeline(Sale.objects.none()).endswith('.png')


def test_news_faq_contacts_about_pages_render_without_records(new_client):
    for url_name in ['about', 'news', 'faq', 'contacts', 'privacy', 'promos', 'reviews', 'property_list']:
        response = new_client.get(reverse(url_name))
        assert response.status_code == 200, url_name


def test_review_submission_is_moderated(new_client, make_user):
    user = make_user()
    new_client.force_login(user)
    response = new_client.post(reverse('review_add'), {'rating': 5, 'text': 'Очень хорошо, удобно.'})
    review = Review.objects.get()
    assert response.status_code == 302
    assert review.author_name == user.username
    assert not review.is_approved


def test_review_create_requires_login(new_client):
    assert new_client.get(reverse('review_add')).status_code == 302


def test_profile_settings_updates_timezone_and_session(new_client, make_user):
    user = make_user()
    new_client.force_login(user)
    response = new_client.post(reverse('profile_settings'), {
        'phone': user.profile.phone, 'birth_date': '1990-01-01', 'timezone': 'Europe/Amsterdam',
    })
    user.profile.refresh_from_db()
    assert response.status_code == 302
    assert user.profile.timezone == 'Europe/Amsterdam'
    assert new_client.session['user_timezone'] == 'Europe/Amsterdam'


def test_admin_dashboard_access(new_client, make_user):
    user = make_user(superuser=True)
    new_client.force_login(user)
    response = new_client.get(reverse('dashboard'))
    assert response.status_code == 200
    assert response.context['role_label'] == 'Администратор'


def test_statistics_view_for_agent_generates_charts_only_for_own_data(new_client, make_employee, tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    employee = make_employee()
    new_client.force_login(employee.user)
    response = new_client.get(reverse('statistics'))
    assert response.status_code == 200
    assert response.context['stats']['count'] == 0


def test_demo_external_api_page_uses_mocked_services(new_client):
    with patch('core.views.fetch_weather', return_value={'temp': 11}) as w, \
         patch('core.views.fetch_age_by_name', return_value={'age': 30}), \
         patch('core.views.fetch_cat_fact', return_value={'fact': 'mock'}):
        response = new_client.get(reverse('api_demo'), {'city': 'Brest', 'name': 'Anna'})
    assert response.status_code == 200
    w.assert_called_once_with('Brest')


def test_home_uses_mocked_parallel_widgets(new_client):
    with patch('core.views.fetch_home_widgets_parallel', return_value={}) as widgets:
        response = new_client.get(reverse('home'))
    assert response.status_code == 200
    assert widgets.called


def test_home_head_does_not_call_external_services(new_client):
    with patch('core.views.fetch_home_widgets_parallel') as widgets:
        response = new_client.head(reverse('home'))
    assert response.status_code == 200
    widgets.assert_not_called()


def test_cart_view_drops_inactive_properties(new_client, make_property):
    prop = make_property()
    new_client.post(reverse('cart_add', args=[prop.pk]))
    prop.is_active = False
    prop.save()
    response = new_client.get(reverse('cart'))
    assert response.status_code == 200
    assert response.context['rows'] == []
    assert new_client.session['property_cart'] == {}


def test_cart_view_normalizes_untrusted_quantities(new_client, make_property):
    prop = make_property()
    session = new_client.session
    session['property_cart'] = {str(prop.pk): 'not-an-int'}
    session.save()
    assert new_client.get(reverse('cart')).context['count'] == 1
    session = new_client.session
    session['property_cart'] = {str(prop.pk): 1000}
    session.save()
    assert new_client.get(reverse('cart')).context['count'] == 99


def test_news_and_faq_search_are_safe_against_bad_sort(new_client):
    assert new_client.get(reverse('faq'), {'sort': 'nonexistent'}).status_code == 200
    assert new_client.get(reverse('news'), {'sort': '__dict__'}).status_code == 200


def test_unauthorized_sale_api_and_password_pages_are_isolated(new_client):
    assert new_client.get(reverse('api_sales')).status_code == 401
    assert new_client.get(reverse('dashboard')).status_code == 302
