# ЛР4 — проверки безопасности, результаты и риски

## 1. Выполненные автоматические проверки

**Среда:** тестовая SQLite через pytest-django, без публичного хостинга. [Протокол JUnit](../../evidence/lr4/api-fixed.xml). Защита сообщений проверена на 404 указанного API при DEBUG=False. Локальный DEBUG=True может выводить диагностику для неизвестных маршрутов Django. Команда: `python -m pytest -c pytest-lr4.ini api_tests -v`. **Результат: 20 PASS, 0 FAIL**.

| Угроза/контроль | Прямой тест/доказательство | Результат |
|---|---|---|
| Доступ в кабинет без входа | `test_unauthenticated_access_is_denied` | PASS: 302 |
| Старый `/api/sales/` без cookie | `test_old_session_api_keeps_its_contract` | PASS: 401 |
| Новый `/api/v1/sales/` без bearer | `test_login_token_expires_by_signature` | PASS: 401 |
| Недействительный подписанный bearer | `test_login_token_expires_by_signature` | PASS: 401 |
| HTML: контроль доступа на редактирование продажи | `test_idor_html_sale_detail_forbidden` | PASS: 404 |
| Новый API: IDOR на редактирование/скрытие чужого Property | `test_property_patch_idor_and_delete` | PASS: 403 |
| Новый API: клиент видит только свои продажи | `test_sales_idor_separates_client_records` | PASS: чужая Sale отсутствует |
| Отклик: подмена `user_id` в JSON | `test_apply_logged_in_does_not_trust_submitted_user_id` | PASS: сохранён аутентифицированный User |
| Ошибка 404 не раскрывает stack/SQL при `DEBUG=False` | `test_production_error_does_not_return_stack_or_sql` | PASS: JSON 404 без Traceback |
| Токен устаревает, смена пароля его отзывает | `test_expired_signed_token_rejected`, `test_token_bears_no_password_and_invalid_after_password_change` | PASS |
| API покупка фиксирует audit INFO без PII | `test_purchase_api_emits_audit_event` | PASS: `api_purchase_success` с ID |

Повтор 02.12.2026 с конфигурацией pytest-lr4.ini — 20 PASS. [Протокол повтора](../../evidence/lr4/api-confirmation.xml).

## 2. Исправления и область проверки

- ISSUE-001–005 закрыты. Уникальность обеспечивает ограничение БД, HTML-покупка атомарна и передаёт в журнал ID успешной операции после фиксации транзакции. Повторные проверки подтверждены отдельными JUnit.
- **Не проверено:** rate-limiting против перебора логинов, TLS/прокси/production, защита инфраструктуры и настоящие секреты. Учебные токены подписаны Django и имеют TTL; нет отдельного серверного списка отзыва токенов. Не использовать этот API как production без отдельного security review.

## 3. Проверки вручную (в браузере, обязателен реальный результат)

| Проверка | Способ | Статус |
|---|---|---|
| Попытка открывать `/sales/` гостем | Войти через прямой URL в режиме инкогнито | NOT RUN |
| Клиент вводит чужой ID в `/sales/{id}/edit/` | URL IDOR на отдельной тестовой БД | NOT RUN |
| DevTools Console/Network не показывает stack/SQL | Ошибочный URL/отправка формы в DEBUG=False на безопасной копии БД | NOT RUN |
| Проверить файл `logs/realty.log` после операций старого UI и нового API | Сверить записи о покупке двух каналов и данные в сообщениях | PASS для проверенных событий |

В случае новых проблем добавить отдельный BUG в `docs/lr3/BUG_REPORTS.md`, не дублировать открытые `ISSUES.md`.

## Ручная сверка журнала 02.12.2026

В файле logs/realty.log просмотрены записи тестовых покупок. После покупки из коллекции Newman запись от 02:55:48 содержит api_purchase_success, sale_id=6, property_id=11, user_id=2. После браузерной покупки запись от 02:57:36 содержит purchase_success, sale_id=2 и property_id=13. Покупки шли в разных тестовых SQLite. В этих двух сообщениях есть метка времени и внутренние ID. Имён, телефонов, адресов, паролей и токенов в них нет. Результат ограничен этими событиями.

[Повтор коллекции Newman](../../evidence/lr4/postman-confirmation.txt) · [Браузерный JUnit](../../evidence/lr4/chrome-desktop.xml)
