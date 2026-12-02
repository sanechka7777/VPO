# ЛР5 — регрессионный контроль после добавления API ЛР4

**Причина:** новый файл `core/api_vpo.py` — рабочий код внутри `core`, поэтому покрытие из прежнего `labs/lab2/COVERAGE.md` ЛР2 (**88,35% до API**) уже не описывает текущий набор исходников. В `labs/lab2/COVERAGE.md` сохранены исходные измерения ЛР2. Таблица сохраняет измерения до исправления ISSUE-001–005.

| Прогон | Команда | Результат | Coverage текущего `core` |
|---|---|---|---:|
| Только сохранённые тесты ЛР2 | `python -m pytest` | **161 PASS, 5 XFAIL** | **76,90%** (source+branch) |
| Только новые API/security-тесты ЛР4 | `python -m pytest -c pytest-lr4.ini labs/lab4/api_tests -v` | **20 PASS** | частичное, не подходит для отдельной оценки порога ЛР2 |
| Совместное покрытие независимых прогонов | ЛР2 → ЛР4 с `--cov-append` | **181 PASS, 5 XFAIL** в двух независимых наборах | **87,65%** (source+branch) |

Чтобы воспроизвести совместный процент, после установки зависимостей и в корне проекта выполнить **поочерёдно**:

```powershell
python -m pytest
python -m pytest -c pytest-lr4.ini labs/lab4/api_tests -v --cov=core --cov-append --cov-config=.coveragerc --cov-report=term
```

**Почему не запускать одним pytest:** каталог `labs/lab2/verification_tests` содержит `conftest.py`; отдельные каталоги ЛР4 импортируют её фикстуры как pytest plugin. При включении их одновременно pytest может зарегистрировать одну и ту же `conftest` дважды. Последовательные прогоны обеспечивают корректные независимые результаты и, при необходимости, объединённое измерение `coverage` через `--cov-append`.

**Порог 70% ЛР2 по-прежнему пройден (76,90%).** Пять XFAIL в этой таблице относятся к историческому прогону. Итоговый ретест приведён ниже. Протоколы первоначальных отдельных прогонов: [ЛР2](../../prufs/lr3/lr2-regression.xml) и [API ЛР4](../../prufs/lr4/api-pytest.xml) и [объединённое покрытие](../../prufs/lr5/combined-coverage.txt).

## После исправлений

ЛР2 — 166 PASS, 0 XFAIL, 76,87% строк и ветвей. Инструментальные сценарии — 16 PASS. API — 20 PASS. [ЛР2](../../prufs/lr3/verification-final.xml) · [ЛР3](../../prufs/lr3/instrumented-fixed.xml) · [API ЛР4](../../prufs/lr4/api-fixed.xml).

## Контроль после переноса

Набор ЛР2 выполнил 166 проверок. Покрытие core со строками и ветвями — 76,74% при пороге 70%. Исторические результаты выше получены в предыдущих сериях.

[JUnit](../../prufs/lr5/after-reorganization-regression.xml) · [Протокол coverage](../../prufs/lr2/after-reorganization-coverage.txt) · [HTML coverage](../../prufs/lr2/htmlcov/index.html)
