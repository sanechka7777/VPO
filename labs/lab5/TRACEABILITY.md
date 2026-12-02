# ЛР5 — матрица трассируемости всех требований и лабораторных

**Исходные данные:** неизменённый `labs/lab1/SRS.md` ЛР1 (4 BR, 9 UR, 31 FR, 7 NFR), `labs/lab1/VERIFICATION.md`, `labs/lab1/ISSUES.md`, автотесты ЛР2, новые API/UI тесты ЛР4 и 62 функциональных кейса ЛР3. Полная машиночитаемая матрица — `TRACEABILITY.csv`; список проверенных/предполагаемых связей каждого `def test_*` — `TEST_LINKS.csv`.

Матрица различает покрытие разработанными кейсами, фактическое исполнение и покрытие кода. Проектирование ЛР3 охватывает 31/31 FR. По итогам браузерных и инструментальных прогонов проверены 31/31 FR. Регрессия ЛР2 дала 76,87% покрытия кода с учётом ветвей.

## 1. Обобщённая таблица

| ID | Тип/приоритет | Связанные FR или TC | Автоматизированные проверки | Открытые проблемы / статус |
|---|---|---|---|---|
| BR-01 | Высокий | FR-04,FR-05,FR-08,FR-09,FR-10,FR-11 | test_property_lifecycle_create_hide_reactivate_buy | Связь BR/UR→FR;  |
| BR-02 | Высокий | FR-12,FR-13,FR-14,FR-15,FR-16,FR-17,FR-18 | test_purchase_creates_linked_sale_and_deactivates_object | Связь BR/UR→FR;  |
| BR-03 | Высокий | FR-22,FR-23,FR-24,FR-25,FR-26,FR-27 | test_guest_can_submit_application | Связь BR/UR→FR;  |
| BR-04 | Высокий | FR-03,FR-17,FR-19 | test_client_dashboard_shows_only_own_purchases, test_sales_api_scopes_results_to_current_buyer | Связь BR/UR→FR;  |
| FR-01 | Высокий | TC-001,TC-002 | test_age_exactly_eighteen_boundary, test_age_validation_uses_date_threshold (+8) | TESTS LINKED |
| FR-02 | Высокий | TC-003,TC-004 | test_login_and_logout_use_django_session, test_login_and_role_dashboard (+4) | TESTS LINKED |
| FR-03 | Средний | TC-005,TC-006 | test_admin_dashboard_access, test_client_dashboard_shows_only_own_purchases (+1) | TESTS LINKED |
| FR-04 | Высокий | TC-007,TC-008 | test_anonymous_cannot_create_property, test_client_cannot_manage_property (+4) | TESTS LINKED |
| FR-05 | Высокий | TC-009,TC-010 | test_catalog_displays_only_active_property, test_properties_public_and_detail | TESTS LINKED |
| FR-06 | Средний | TC-011,TC-012 | test_catalog_category_filter, test_catalog_filters_by_price (+4) | TESTS LINKED |
| FR-07 | Средний | TC-013,TC-014 | test_local_navigation_has_no_404, test_property_detail_404_for_absent_id (+1) | TESTS LINKED |
| FR-08 | Высокий | TC-015,TC-016 | test_employee_can_create_and_auto_assign_property, test_properties_create_permission_and_validation (+4) | TESTS LINKED |
| FR-09 | Высокий | TC-017,TC-018 | test_employee_can_update_assigned_property, test_property_patch_idor_and_delete | TESTS LINKED |
| FR-10 | Высокий | TC-019,TC-020 | test_property_delete_is_soft_delete_not_physical | TESTS LINKED |
| FR-11 | Средний | TC-021,TC-022 | test_property_lifecycle_create_hide_reactivate_buy | TESTS LINKED |
| FR-12 | Высокий | TC-023,TC-024 | test_anonymous_cannot_buy, test_employee_cannot_buy (+4) | TESTS LINKED |
| FR-13 | Высокий | TC-025,TC-026 | test_purchase_and_repeated_purchase, test_purchase_creates_linked_sale_and_deactivates_object | TESTS LINKED |
| FR-14 | Высокий | TC-027,TC-028 | test_regression_duplicate_sale_must_be_forbidden_at_model_boundary, test_repeat_purchase_request_does_not_make_second_sale | ISSUE-001 |
| FR-15 | Высокий | TC-029,TC-030 | test_regression_purchase_must_roll_back_sale_when_property_save_fails | ISSUE-002 |
| FR-16 | Высокий | TC-031,TC-032 | test_property_lifecycle_create_hide_reactivate_buy, test_regression_sold_object_cannot_be_reactivated_without_sale_resolution (+1) | ISSUE-004 |
| FR-17 | Высокий | TC-033,TC-034 | test_client_dashboard_shows_only_own_purchases, test_sales_idor_separates_client_records (+3) | TESTS LINKED |
| FR-18 | Высокий | TC-035,TC-036 | test_admin_can_create_update_and_delete_sale, test_sale_amount_zero_rejected_by_model (+2) | TESTS LINKED |
| FR-19 | Высокий | TC-037,TC-038 | test_old_session_api_keeps_its_contract, test_sales_api_does_not_allow_post (+4) | TESTS LINKED |
| FR-20 | Средний | TC-039,TC-040 | test_cart_add_and_remove_use_session, test_cart_add_is_post_only (+4) | TESTS LINKED |
| FR-21 | Низкий | TC-041,TC-042 | test_demo_payment_displays_or_empties_cart_without_real_sale | TESTS LINKED |
| FR-22 | Высокий | TC-043,TC-044 | test_vacancy_list_contains_active_only, test_vacancy_list_search | ISSUE-003 |
| FR-23 | Высокий | TC-045,TC-046 | test_vacancy_form_accepts_minimum_fields, test_vacancy_form_rejects_invalid_inputs (+1) | TESTS LINKED |
| FR-24 | Высокий | TC-047,TC-048 | test_apply_guest_and_validation, test_guest_can_submit_application (+5) | TESTS LINKED |
| FR-25 | Высокий | TC-049,TC-050 | test_apply_logged_in_does_not_trust_submitted_user_id, test_authenticated_applicant_linked_to_user (+2) | TESTS LINKED |
| FR-26 | Высокий | TC-051,TC-052 | test_application_length_constraints_enforced, test_application_lifecycle_form_validation_then_persistence (+3) | TESTS LINKED |
| FR-27 | Высокий | TC-053,TC-054 | test_application_inactive_vacancy_cannot_progress, test_apply_closed_vacancy_and_unsupported_method (+3) | TESTS LINKED |
| FR-28 | Низкий | TC-055,TC-056 | test_review_submission_is_moderated | TESTS LINKED |
| FR-29 | Средний | TC-057,TC-058 | test_age_algorithm_uses_last_birthday, test_chart_suffix_strips_unsafe_path (+8) | TESTS LINKED |
| FR-30 | Низкий | TC-059,TC-060 | test_agify_429_returns_fallback, test_agify_http_success_and_cache_reuses_result (+12) | TESTS LINKED |
| FR-31 | Низкий | TC-061,TC-062 | test_calendar_contains_title_and_days, test_profile_settings_updates_timezone_and_session (+7) | TESTS LINKED |
| NFR-01 | Высокий | — | test_client_cannot_manage_property, test_expired_signed_token_rejected (+6) | TESTS LINKED |
| NFR-02 | Высокий | — | test_invalid_application_does_not_create_db_record, test_purchase_requires_confirmation (+1) | TESTS LINKED |
| NFR-03 | Высокий | — | — | ЛР2 после правок: 76,87% покрытия, порог 70% |
| NFR-04 | Средний | — | — | Locust: PASS при 20 пользователях |
| NFR-05 | Средний | — | test_responsive_no_horizontal_overflow | Playwright: Edge, Firefox, установленный Chrome, Opera; ручной Chrome — по отдельному отчёту |
| NFR-06 | Средний | — | test_agify_429_returns_fallback, test_openweather_http_failure_returns_fallback | TESTS LINKED |
| NFR-07 | Высокий | — | test_purchase_api_emits_audit_event, test_regression_purchase_must_log_success_without_personal_data | HTML и API PASS; ISSUE-005 закрыт |
| UR-01 | Гость | FR-05,FR-06,FR-07 | test_catalog_displays_only_active_property | Связь BR/UR→FR;  |
| UR-02 | Посетитель | FR-01,FR-02 | test_login_and_logout_use_django_session, test_registration_creates_client_profile_and_buyer | Связь BR/UR→FR;  |
| UR-03 | Сотрудник | FR-04,FR-08,FR-09,FR-10,FR-11 | test_employee_can_create_and_auto_assign_property, test_property_delete_is_soft_delete_not_physical | Связь BR/UR→FR;  |
| UR-04 | Клиент | FR-12,FR-13,FR-17 | test_client_dashboard_shows_only_own_purchases, test_purchase_creates_linked_sale_and_deactivates_object | Связь BR/UR→FR;  |
| UR-05 | Сотрудник/администратор | FR-17,FR-18,FR-19 | test_admin_can_create_update_and_delete_sale, test_staff_sales_list_filters_other_agents | Связь BR/UR→FR;  |
| UR-06 | Соискатель-гость | FR-22,FR-23,FR-24,FR-26,FR-27 | test_guest_can_submit_application | Связь BR/UR→FR;  |
| UR-07 | Соискатель с учётной записью | FR-23,FR-25,FR-26 | test_authenticated_applicant_linked_to_user | Связь BR/UR→FR;  |
| UR-08 | Сотрудник | FR-29 | test_statistics_view_for_agent_generates_charts_only_for_own_data | Связь BR/UR→FR;  |
| UR-09 | Клиент | FR-28 | test_review_submission_is_moderated | Связь BR/UR→FR;  |

## 2. Измерения покрытия требований

- **FR с разработанными ручными TC:** 31/31 = 100.0%.
- **Фактическое исполнение** — 31/31 FR, 62/62 кейса, 62 PASS после исправлений; в первом прогоне 56 PASS и 6 FAIL.
- **NFR-04:** первый прогон при 20 пользователях: p95 64 мс, 0% HTTP 5xx. Повтор: p95 96 мс, 0% HTTP 5xx. На 80 в первом прогоне был превышен порог, в повторе он не достигнут.
- **NFR-05:** Основные прогоны подтверждены JUnit. Повтор Opera — 23 PASS. Результаты замеров ширины и ручного Chrome приведены в [матрице ЛР4](../lab4/COMPATIBILITY.md).
- **NFR-07:** аудит HTML и JSON-покупки подтверждён после исправления ISSUE-005.

Прямые кейсы ЛР3 есть у 31/51 требований всех типов (60,78%). У всех 4 BR и 9 UR связь косвенная, через FR. У NFR-01–07 используются отдельные проверки доступа, ввода, coverage, нагрузки, совместимости, отказов интеграций и аудита. Для NFR-05 отдельно указаны инструментальные измерения и ручной результат из отчёта автора. Все 62 кейса ЛР3 привязаны к требованиям.

## 3. Проверки, которым пока не назначено явное требование

Перечислены определения `def test_*`, а не параметризованные запуски. Связи `HEURISTIC (review)` в `TEST_LINKS.csv` предложены по названию и **требуют проверки по смыслу теста**; это не гарантированная матрица test→requirement. Для действительно лишнего теста можно (а) явно сформулировать отсутствующее FR/NFR, (б) документировать как инфраструктурную проверку или (в) признать избыточность — **не удалять исходные тесты ЛР2 без обоснования**.

- `labs/lab2/verification_tests/test_integration_extra.py::test_news_faq_contacts_about_pages_render_without_records` — пока UNMAPPED.
- `labs/lab2/verification_tests/test_integration_extra.py::test_news_and_faq_search_are_safe_against_bad_sort` — пока UNMAPPED.

В CSV 197 определений автотестов, из них 10 отмечены UNMAPPED. Помимо двух перечисленных выше это служебные проверки трёх вариантов seed_data, ожидания БД и имени файла графика, а также историческое поведение повторных откликов, строковое представление и время создания отклика. Для этих проверок в SRS нет самостоятельного критерия. Производственные сценарии покупки связаны с FR-12–16, служебные проверки сохранены.

## 4. Требования с большим количеством дефектов

- **Кластер продажи Property/Sale:** FR-14 (ISSUE-001), FR-15 (ISSUE-002), FR-16 (ISSUE-004): **3 подтверждённых дефекта**, наиболее высокий риск, поскольку затрагивает целостность и денежные операции. Исправлены и перепроверены.
- **Поиск вакансий:** FR-22 (ISSUE-003) — 1 подтверждённый и исправленный дефект SQLite.
- **Аудит продаж:** NFR-07 (ISSUE-005) — 1 дефект HTML-покупки, закрыт после проверки лога после commit.

## 5. Источники и дальнейшая актуализация

- Столбец `LR3_Executed` фиксирует PASS и FAIL по журналу ЛР3. NFR проверяются собственными методами.
- Для детального анализа связей открыть `TRACEABILITY.csv` в VS Code/Excel, а `TEST_LINKS.csv` сверить с кодом каждого теста.

Для Edge дополнительно подтверждены 200% масштаб и мобильная эмуляция на 375/768 px.
