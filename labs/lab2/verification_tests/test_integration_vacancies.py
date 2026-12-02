"""ЛР2: полная проверка отклика на вакансию на уровне формы, URL, ORM и ролей."""
import pytest
from django.urls import reverse

from core.vacancy_application import VacancyApplication, VacancyApplicationForm

pytestmark = pytest.mark.django_db


def test_vacancy_list_contains_active_only(new_client, make_vacancy):
    active = make_vacancy(title='Менеджер', is_active=True)
    make_vacancy(title='Закрытый набор', is_active=False)
    response = new_client.get(reverse('vacancies'))
    assert response.status_code == 200
    assert list(response.context['vacancies']) == [active]


def test_vacancy_list_search(new_client, make_vacancy):
    chosen = make_vacancy(title='Тестировщик')
    make_vacancy(title='Агент')
    response = new_client.get(reverse('vacancies'), {'q': 'тести'})
    assert list(response.context['vacancies']) == [chosen]


def test_vacancy_form_visible_for_guest(new_client, make_vacancy):
    vacancy = make_vacancy()
    response = new_client.get(reverse('vacancy_apply', args=[vacancy.pk]))
    assert response.status_code == 200
    assert isinstance(response.context['form'], VacancyApplicationForm)
    assert response.context['vacancy'].pk == vacancy.pk


def test_guest_can_submit_application(new_client, make_vacancy, application_data):
    vacancy = make_vacancy()
    response = new_client.post(reverse('vacancy_apply', args=[vacancy.pk]), application_data)
    application = VacancyApplication.objects.get(vacancy=vacancy)
    assert response.status_code == 302
    assert response['Location'] == reverse('vacancies')
    assert application.full_name == application_data['full_name']
    assert application.user is None
    assert application.consent is True


def test_authenticated_applicant_linked_to_user(new_client, make_user, make_vacancy, application_data):
    user = make_user()
    vacancy = make_vacancy()
    new_client.force_login(user)
    response = new_client.post(reverse('vacancy_apply', args=[vacancy.pk]), application_data)
    application = VacancyApplication.objects.get(vacancy=vacancy)
    assert response.status_code == 302
    assert application.user_id == user.pk
    assert application.email == application_data['email']


def test_form_prefills_authenticated_user(new_client, make_user, make_vacancy):
    user = make_user(first_name='Анна', last_name='Тестовая')
    vacancy = make_vacancy()
    new_client.force_login(user)
    response = new_client.get(reverse('vacancy_apply', args=[vacancy.pk]))
    assert response.context['form'].initial['full_name'] == 'Анна Тестовая'
    assert response.context['form'].initial['email'] == user.email


@pytest.mark.parametrize('patch', [
    {'email': 'wrong'}, {'full_name': ''}, {'cover_letter': ''},
    {'cover_letter': 'x' * 2001}, {'consent': ''},
])
def test_invalid_application_does_not_create_db_record(new_client, make_vacancy, application_data, patch):
    vacancy = make_vacancy()
    data = dict(application_data)
    data.update(patch)
    response = new_client.post(reverse('vacancy_apply', args=[vacancy.pk]), data)
    assert response.status_code == 200
    assert response.context['form'].errors
    assert VacancyApplication.objects.filter(vacancy=vacancy).count() == 0


def test_max_length_cover_letter_accepted(new_client, make_vacancy, application_data):
    vacancy = make_vacancy()
    data = dict(application_data, cover_letter='A' * 2000)
    response = new_client.post(reverse('vacancy_apply', args=[vacancy.pk]), data)
    assert response.status_code == 302
    assert VacancyApplication.objects.get().cover_letter == 'A' * 2000


@pytest.mark.parametrize('method', ['get', 'post'])
def test_inactive_vacancy_cannot_receive_application(new_client, make_vacancy, application_data, method):
    vacancy = make_vacancy(is_active=False)
    url = reverse('vacancy_apply', args=[vacancy.pk])
    response = getattr(new_client, method)(url, application_data) if method == 'post' else new_client.get(url)
    assert response.status_code == 404
    assert VacancyApplication.objects.count() == 0


def test_nonexistent_vacancy_returns_404(new_client, application_data):
    response = new_client.post(reverse('vacancy_apply', args=[999999]), application_data)
    assert response.status_code == 404
    assert VacancyApplication.objects.count() == 0


def test_vacancy_application_rejects_put_and_delete(new_client, make_vacancy):
    vacancy = make_vacancy()
    url = reverse('vacancy_apply', args=[vacancy.pk])
    assert new_client.put(url).status_code == 405
    assert new_client.delete(url).status_code == 405


def test_two_application_submissions_create_two_records_as_currently_implemented(new_client, make_vacancy, application_data):
    """Фактическое поведение: запрета дублирования отклика в проекте НЕТ."""
    vacancy = make_vacancy()
    url = reverse('vacancy_apply', args=[vacancy.pk])
    assert new_client.post(url, application_data).status_code == 302
    assert new_client.post(url, application_data).status_code == 302
    assert VacancyApplication.objects.filter(vacancy=vacancy).count() == 2


def test_vacancy_application_str_represents_candidate_and_position(make_vacancy):
    vacancy = make_vacancy(title='Дизайнер')
    app = VacancyApplication(vacancy=vacancy, full_name='Тест Кандидат', email='a@example.org',
                             cover_letter='Письмо', consent=True)
    assert 'Тест Кандидат' in str(app)
    assert 'Дизайнер' in str(app)


def test_guest_cannot_spoof_user_or_vacancy_foreign_keys(new_client, make_user, make_vacancy, application_data):
    owner = make_user()
    requested_vacancy = make_vacancy(title='Моя вакансия')
    another_vacancy = make_vacancy(title='Чужая вакансия')
    data = dict(application_data, user=str(owner.pk), vacancy=str(another_vacancy.pk))
    response = new_client.post(reverse('vacancy_apply', args=[requested_vacancy.pk]), data)
    created = VacancyApplication.objects.get()
    assert response.status_code == 302
    assert created.user is None
    assert created.vacancy_id == requested_vacancy.pk


def test_logged_in_applicant_cannot_spoof_identity(new_client, make_user, make_vacancy, application_data):
    active_user = make_user()
    another_user = make_user()
    vacancy = make_vacancy()
    new_client.force_login(active_user)
    data = dict(application_data, user=str(another_user.pk))
    response = new_client.post(reverse('vacancy_apply', args=[vacancy.pk]), data)
    assert response.status_code == 302
    assert VacancyApplication.objects.get().user_id == active_user.pk


@pytest.mark.parametrize('patch,field', [
    ({'full_name': 'И' * 121}, 'full_name'),
    ({'phone': '1' * 41}, 'phone'),
])
def test_application_length_constraints_enforced(new_client, make_vacancy, application_data, patch, field):
    vacancy = make_vacancy()
    data = dict(application_data, **patch)
    response = new_client.post(reverse('vacancy_apply', args=[vacancy.pk]), data)
    assert response.status_code == 200
    assert field in response.context['form'].errors
    assert not VacancyApplication.objects.exists()


def test_submitted_application_has_creation_timestamp(new_client, make_vacancy, application_data):
    from django.utils import timezone
    before = timezone.now()
    vacancy = make_vacancy()
    new_client.post(reverse('vacancy_apply', args=[vacancy.pk]), application_data)
    created = VacancyApplication.objects.get()
    assert before <= created.created_at <= timezone.now()
