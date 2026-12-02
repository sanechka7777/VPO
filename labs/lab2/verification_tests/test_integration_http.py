"""ЛР2: HTTP-интеграция внешних сервисов с заглушкой ТРАНСПОРТА requests.

Не подменяем fetch_* и requests.get: настоящая логика формирует HTTP-запрос,
а заглушка подменяет requests.adapters.HTTPAdapter.send — границу сетевого I/O.
Поэтому нет реальных запросов в интернет, тесты детерминированны.
"""
import json

import pytest
import requests
from django.core.cache import cache

from core.external_api import fetch_age_by_name, fetch_cat_fact, fetch_weather


@pytest.fixture
def stub_http(monkeypatch):
    """Программируемый HTTP transport: возвращает реальные объекты Response."""
    replies = []
    seen = []

    def send(adapter, request, **kwargs):
        seen.append((request.method, request.url, kwargs))
        if not replies:
            raise AssertionError('HTTP-запрос без настроенного ответа: ' + request.url)
        status, payload = replies.pop(0)
        result = requests.Response()
        result.status_code = status
        result.url = request.url
        result.request = request
        result._content = json.dumps(payload).encode('utf-8')
        result.headers['Content-Type'] = 'application/json'
        return result

    monkeypatch.setattr(requests.adapters.HTTPAdapter, 'send', send)
    cache.clear()
    return replies, seen


def test_openweather_success_uses_request_query_timeout_and_json(stub_http, settings):
    replies, seen = stub_http
    settings.OPENWEATHER_API_KEY = 'test-only-key'
    replies.append((200, {'name': 'Minsk', 'main': {'temp': 12.45}, 'weather': [{'description': 'ясно'}]}))
    result = fetch_weather('Minsk')
    assert result == {'city': 'Minsk', 'temp': 12.4, 'description': 'ясно'}
    assert seen[0][0] == 'GET'
    assert 'api.openweathermap.org' in seen[0][1]
    assert 'appid=test-only-key' in seen[0][1]
    assert seen[0][2]['timeout'] == 4


def test_openweather_http_failure_returns_fallback(stub_http, settings):
    replies, seen = stub_http
    settings.OPENWEATHER_API_KEY = 'test-only-key'
    replies.append((503, {'message': 'unavailable'}))
    result = fetch_weather('Minsk')
    assert result['description'] == 'API недоступен'
    assert 'error' in result
    assert len(seen) == 1


def test_openweather_without_key_uses_demo_without_http(stub_http, settings):
    replies, seen = stub_http
    settings.OPENWEATHER_API_KEY = ''
    assert 'Демо' in fetch_weather('Minsk')['description']
    assert seen == []


def test_agify_http_success_and_cache_reuses_result(stub_http):
    replies, seen = stub_http
    replies.append((200, {'name': 'Anna', 'age': 32, 'count': 800}))
    first = fetch_age_by_name('Anna')
    second = fetch_age_by_name('Anna')
    assert first == second
    assert first['age'] == 32 and first['source'] == 'agify'
    assert 'name=Anna' in seen[0][1]
    assert seen[0][2]['timeout'] == 5
    assert len(seen) == 1


def test_agify_429_returns_fallback(stub_http):
    replies, seen = stub_http
    replies.append((429, {'message': 'too many requests'}))
    result = fetch_age_by_name('Alex')
    assert result['source'] == 'fallback'
    assert '429' in result['error']


def test_cat_fact_success_returns_json(stub_http):
    replies, seen = stub_http
    replies.append((200, {'fact': 'Cats sleep.'}))
    assert fetch_cat_fact() == {'fact': 'Cats sleep.'}
    assert seen[0][1].startswith('https://catfact.ninja/fact')


def test_cat_fact_http_failure_is_handled(stub_http):
    replies, seen = stub_http
    replies.append((500, {'error': 'temporary'}))
    result = fetch_cat_fact()
    assert result['fact'] == 'API недоступен'
    assert 'error' in result
