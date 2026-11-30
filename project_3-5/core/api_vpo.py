"""ЛР4: локальный JSON API с короткоживущими подписанными bearer-токенами.

Не заменяет старый сессионный GET /api/sales/ и не использует JWT/DRF.
"""
import json
import logging
import secrets

from django.contrib.auth import authenticate, get_user_model
from django.core import signing
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from core.forms import PropertyForm, RegisterForm
from core.models import Buyer, Employee, Property, Sale, UserProfile, Vacancy
from core.vacancy_application import VacancyApplicationForm

logger = logging.getLogger(__name__)
SIGNING_SALT = 'homefull-vpo-api-v1'
TOKEN_SECONDS = 3600
MAX_JSON_BYTES = 65536


def _error(message, status=400, **extra):
    return JsonResponse({'error': message, **extra}, status=status)


def _read_json(request):
    if request.content_type != 'application/json':
        return None, _error('Content-Type must be application/json', 415)
    if len(request.body) > MAX_JSON_BYTES:
        return None, _error('JSON payload is too large', 413)
    try:
        data = json.loads(request.body.decode('utf-8'))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None, _error('Malformed JSON', 400)
    if not isinstance(data, dict):
        return None, _error('Expected JSON object', 400)
    return data, None


def _authenticated_user(request):
    header = request.headers.get('Authorization', '')
    if not header.startswith('Bearer '):
        return None
    token = header[7:].strip()
    if not token or len(token) > 4000:
        return None
    try:
        payload = signing.loads(token, salt=SIGNING_SALT, max_age=TOKEN_SECONDS)
        user = get_user_model().objects.get(pk=payload['uid'], is_active=True)
        if secrets.compare_digest(payload.get('auth_hash', ''), user.get_session_auth_hash()):
            return user
    except (signing.BadSignature, signing.SignatureExpired, KeyError, TypeError,
            ValueError, get_user_model().DoesNotExist):
        pass
    return None


def _require_user(request):
    user = _authenticated_user(request)
    return user, None if user else _error('Bearer token required or expired', 401)


def _staff(user):
    return user.is_superuser or (
        getattr(getattr(user, 'profile', None), 'role', None) == 'employee'
        and hasattr(user, 'employee')
    )


def _client(user):
    return getattr(getattr(user, 'profile', None), 'role', None) == 'client' and not user.is_superuser


def _can_edit(user, prop):
    return user.is_superuser or (_staff(user) and prop.agents.filter(user=user).exists())


def _property_json(prop):
    sold = Sale.objects.filter(property_id=prop.pk).exists()
    return {
        'id': prop.pk, 'title': prop.title, 'price': str(prop.price),
        'description': prop.description, 'characteristics': prop.characteristics,
        'category_id': prop.category_id, 'is_active': prop.is_active,
        'is_sold': sold, 'can_purchase': prop.is_active and not sold,
    }


@csrf_exempt
def api_login(request):
    if request.method != 'POST':
        return _error('Method not allowed', 405)
    data, err = _read_json(request)
    if err:
        return err
    user = authenticate(request, username=data.get('username', ''), password=data.get('password', ''))
    if user is None:
        logger.warning('api_login_failed')
        return _error('Invalid credentials', 401)
    payload = {'uid': user.pk, 'auth_hash': user.get_session_auth_hash()}
    token = signing.dumps(payload, salt=SIGNING_SALT, compress=True)
    logger.info('api_login_success user_id=%s', user.pk)
    response = JsonResponse({'token': token, 'token_type': 'Bearer', 'expires_in': TOKEN_SECONDS,
                             'user_id': user.pk, 'role': 'admin' if user.is_superuser else user.profile.role})
    response['Cache-Control'] = 'no-store'
    return response


@csrf_exempt
def api_register(request):
    if request.method != 'POST':
        return _error('Method not allowed', 405)
    data, err = _read_json(request)
    if err:
        return err
    form = RegisterForm(data)
    if not form.is_valid():
        return _error('Validation failed', 400, fields=form.errors.get_json_data())
    with transaction.atomic():
        user = form.save()
        UserProfile.objects.update_or_create(user=user, defaults={
            'birth_date': form.cleaned_data['birth_date'],
            'phone': form.cleaned_data['phone'], 'role': 'client',
            'timezone': form.cleaned_data['timezone'],
        })
        Buyer.objects.create(user=user, full_name=user.username, email=user.email,
                             phone=form.cleaned_data['phone'], birth_date=form.cleaned_data['birth_date'])
    logger.info('api_register_success user_id=%s', user.pk)
    return JsonResponse({'id': user.pk, 'username': user.username, 'role': 'client'}, status=201)


@csrf_exempt
def api_properties(request):
    if request.method == 'GET':
        items = Property.objects.select_related('category').filter(is_active=True).order_by('id')
        q = request.GET.get('q', '').strip()[:150]
        if q:
            items = items.filter(title__icontains=q)
        return JsonResponse({'properties': [_property_json(p) for p in items[:100]]})
    if request.method != 'POST':
        return _error('Method not allowed', 405)
    user, err = _require_user(request)
    if err:
        return err
    if not _staff(user):
        return _error('Forbidden', 403)
    data, err = _read_json(request)
    if err:
        return err
    form = PropertyForm(data, user=user)
    if not form.is_valid():
        return _error('Validation failed', 400, fields=form.errors.get_json_data())
    with transaction.atomic():
        prop = form.save()
        if not user.is_superuser:
            prop.agents.add(user.employee)
    logger.info('api_property_created property_id=%s user_id=%s', prop.pk, user.pk)
    return JsonResponse({'property': _property_json(prop)}, status=201)


@csrf_exempt
def api_property(request, pk):
    if request.method == 'GET':
        prop = Property.objects.filter(pk=pk).first()
        if prop is None:
            return _error('Property not found', 404)
        return JsonResponse({'property': _property_json(prop)})
    if request.method not in ('PATCH', 'DELETE'):
        return _error('Method not allowed', 405)
    user, err = _require_user(request)
    if err:
        return err
    prop = Property.objects.filter(pk=pk).first()
    if prop is None:
        return _error('Property not found', 404)
    if not _can_edit(user, prop):
        return _error('Forbidden', 403)
    if request.method == 'DELETE':
        prop.is_active = False
        prop.save()
        logger.info('api_property_hidden property_id=%s user_id=%s', prop.pk, user.pk)
        return JsonResponse({'property': _property_json(prop)})
    data, err = _read_json(request)
    if err:
        return err
    if not isinstance(data.get('is_active', prop.is_active), bool):
        return _error('is_active must be boolean', 400)
    if data.get('is_active') is True and Sale.objects.filter(property=prop).exists():
        return _error('Sold property cannot be reactivated', 409)
    initial = {field: getattr(prop, field) for field in ('title', 'price', 'description', 'characteristics')}
    initial['category'] = prop.category_id
    initial['is_active'] = prop.is_active
    initial.update(data)
    if user.is_superuser:
        initial['agents'] = list(prop.agents.values_list('pk', flat=True))
    initial['owners'] = list(prop.owners.values_list('pk', flat=True))
    form = PropertyForm(initial, instance=prop, user=user)
    if not form.is_valid():
        return _error('Validation failed', 400, fields=form.errors.get_json_data())
    prop = form.save()
    logger.info('api_property_updated property_id=%s user_id=%s', prop.pk, user.pk)
    return JsonResponse({'property': _property_json(prop)})


@csrf_exempt
def api_purchase(request, pk):
    if request.method != 'POST':
        return _error('Method not allowed', 405)
    user, err = _require_user(request)
    if err:
        return err
    if not _client(user):
        return _error('Only client can buy', 403)
    data, err = _read_json(request)
    if err:
        return err
    if data.get('confirm') is not True:
        return _error('confirm=true required', 400)
    try:
        with transaction.atomic():
            prop = Property.objects.select_for_update().filter(pk=pk).first()
            if prop is None:
                return _error('Property not found', 404)
            if not prop.is_active or Sale.objects.filter(property=prop).exists():
                return _error('Property unavailable', 409)
            agent = prop.agents.first() or Employee.objects.first()
            if agent is None:
                return _error('No employee for transaction', 409)
            profile = user.profile
            buyer, _ = Buyer.objects.get_or_create(user=user, defaults={
                'full_name': user.get_full_name() or user.username, 'email': user.email,
                'phone': profile.phone, 'birth_date': profile.birth_date,
            })
            today = timezone.localdate()
            sale = Sale.objects.create(property=prop, buyer=buyer, employee=agent,
                                       sale_date=today, contract_date=today, amount=prop.price)
            prop.is_active = False
            prop.save()
    except IntegrityError:
        logger.exception('api_purchase_conflict property_id=%s', pk)
        return _error('Conflict while purchasing', 409)
    logger.info('api_purchase_success sale_id=%s property_id=%s user_id=%s', sale.pk, pk, user.pk)
    return JsonResponse({'sale_id': sale.pk, 'property_id': pk, 'status': 'sold'}, status=201)


@csrf_exempt
def api_sales(request):
    if request.method != 'GET':
        return _error('Method not allowed', 405)
    user, err = _require_user(request)
    if err:
        return err
    if user.is_superuser:
        queryset = Sale.objects.all()
    elif _staff(user):
        queryset = Sale.objects.filter(employee=user.employee)
    elif _client(user):
        queryset = Sale.objects.filter(buyer__user=user)
    else:
        return _error('Forbidden', 403)
    sales = [{'id': s.pk, 'property_id': s.property_id, 'amount': str(s.amount),
              'date': s.sale_date.isoformat()} for s in queryset.order_by('pk')[:100]]
    return JsonResponse({'sales': sales})


@csrf_exempt
def api_vacancies(request):
    if request.method != 'GET':
        return _error('Method not allowed', 405)
    items = Vacancy.objects.filter(is_active=True).order_by('pk')[:100]
    return JsonResponse({'vacancies': [{'id': v.pk, 'title': v.title,
                                        'description': v.description} for v in items]})


@csrf_exempt
def api_apply(request, pk):
    if request.method != 'POST':
        return _error('Method not allowed', 405)
    vacancy = Vacancy.objects.filter(pk=pk, is_active=True).first()
    if vacancy is None:
        return _error('Vacancy not found or inactive', 404)
    data, err = _read_json(request)
    if err:
        return err
    form = VacancyApplicationForm(data)
    if not form.is_valid():
        return _error('Validation failed', 400, fields=form.errors.get_json_data())
    # Если bearer присутствует, недействительный токен запрещает подмену личности.
    header = request.headers.get('Authorization', '')
    user = _authenticated_user(request) if header else None
    if header and not user:
        return _error('Bearer token invalid or expired', 401)
    application = form.save(commit=False)
    application.vacancy = vacancy
    application.user = user
    application.save()
    logger.info('api_vacancy_application_created id=%s vacancy_id=%s', application.pk, pk)
    return JsonResponse({'id': application.pk, 'vacancy_id': pk, 'created': True}, status=201)
