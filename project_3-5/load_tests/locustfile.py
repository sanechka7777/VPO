"""ЛР5: воспроизводимый профиль чтения (70% каталог, 20% объекты, 10% вакансии)."""
import json
import os
from pathlib import Path
from threading import Lock

from locust import HttpUser, between, events, task

_stats_lock = Lock()
_statuses = {'all': 0, '5xx': 0, '4xx': 0, 'unknown': 0}


@events.request.add_listener
def record_http_status(request_type, name, response_time, response_length, response=None, **kwargs):
    # Считаем HTTP 5xx отдельно от прочих ошибок для точной проверки NFR-04.
    code = getattr(response, 'status_code', None)
    with _stats_lock:
        _statuses['all'] += 1
        if code is None:
            _statuses['unknown'] += 1
        elif code >= 500:
            _statuses['5xx'] += 1
        elif 400 <= code < 500:
            _statuses['4xx'] += 1


@events.test_stop.add_listener
def save_http_status_counts(environment, **kwargs):
    target = os.getenv('VPO_STATUS_COUNTS_JSON')
    if target:
        path = Path(target)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(_statuses, ensure_ascii=False, indent=2), encoding='utf-8')



class RealtyVisitor(HttpUser):
    wait_time = between(1, 3)

    @task(7)
    def catalog(self):
        with self.client.get('/catalog/', name='GET /catalog/', catch_response=True,
                             timeout=15) as response:
            if response.status_code != 200:
                response.failure(f'Expected 200, got {response.status_code}')

    @task(2)
    def properties(self):
        with self.client.get('/properties/', name='GET /properties/', catch_response=True,
                             timeout=15) as response:
            if response.status_code != 200:
                response.failure(f'Expected 200, got {response.status_code}')

    @task(1)
    def vacancies(self):
        with self.client.get('/vacancies/', name='GET /vacancies/', catch_response=True,
                             timeout=15) as response:
            if response.status_code != 200:
                response.failure(f'Expected 200, got {response.status_code}')
