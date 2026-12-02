# Верификация требований homeFULL — ЛР № 1, п. 3

**Метод:** анализ качества формулировок → определение проверяемого оракула → сопоставление с существующими обработчиками/формами/моделями → независимые тесты ЛР2. Сверка с исходниками выявляет реализацию; автоматические тесты дают воспроизводимые доказательства. Для ручных действий в браузере и нагрузочных измерений оставлен честный статус `NOT RUN`.

**Обозначения:** `PASS` — указанная автоматическая проверка прошла; `FAIL` — подтверждённое нарушение целевого требования (тест помечен `XFAIL`, привязан к ISSUE); `PARTIAL` — часть проверок успешна, часть нарушена; `NOT RUN` — ожидает ЛР4/5. **XFAIL не считается успешным подтверждением требования.** Автоматические тесты выполнялись на отдельной тестовой SQLite; реальную браузерную демонстрацию сайта пользователь проводит на своём localhost.

## 1. Бизнес-требования

| ID | Способ проверки / оракул | Результат |
| --- | --- | --- |
| BR-01 | Сценарий создания → скрытия → восстановления; `test_property_lifecycle_create_hide_reactivate_buy` | PASS |
| BR-02 | Интеграция ORM; `test_purchase_creates_linked_sale_and_deactivates_object` | PASS |
| BR-03 | POST + проверка БД; `test_guest_can_submit_application` | PASS |
| BR-04 | Проверка прав; `test_client_dashboard_shows_only_own_purchases`, `test_sales_api_scopes_results_to_current_buyer` | PASS |

## 2. Пользовательские требования

| ID | Способ проверки / оракул | Результат |
| --- | --- | --- |
| UR-01 | `test_catalog_displays_only_active_property` | PASS |
| UR-02 | `test_registration_creates_client_profile_and_buyer`, `test_login_and_logout_use_django_session` | PASS |
| UR-03 | `test_employee_can_create_and_auto_assign_property`, `test_property_delete_is_soft_delete_not_physical` | PASS |
| UR-04 | `test_purchase_creates_linked_sale_and_deactivates_object`, `test_client_dashboard_shows_only_own_purchases` | PASS |
| UR-05 | `test_staff_sales_list_filters_other_agents`, `test_admin_can_create_update_and_delete_sale` | PASS |
| UR-06 | `test_guest_can_submit_application` | PASS |
| UR-07 | `test_authenticated_applicant_linked_to_user` | PASS |
| UR-08 | `test_statistics_view_for_agent_generates_charts_only_for_own_data` | PASS |
| UR-09 | `test_review_submission_is_moderated` | PASS |

## 3. Функциональные требования

| ID | Способ проверки / оракул | Результат |
| --- | --- | --- |
| FR-01 | `test_registration_creates_client_profile_and_buyer`, `test_registration_duplicate_email_rejected`, `test_age_exactly_eighteen_boundary` | PASS |
| FR-02 | `test_login_and_logout_use_django_session`, `test_login_rejects_wrong_password` | PASS |
| FR-03 | `test_dashboard_redirects_anonymous`, `test_client_dashboard_shows_only_own_purchases` | PASS |
| FR-04 | `test_client_cannot_manage_property`, `test_employee_cannot_edit_unassigned_property` | PASS |
| FR-05 | `test_catalog_displays_only_active_property` | PASS |
| FR-06 | `test_catalog_category_filter`, `test_catalog_filters_by_price`, `test_catalog_search_and_sort` | PASS |
| FR-07 | `test_property_detail_shows_sold_object_without_purchase`, `test_property_detail_404_for_absent_id` | PASS |
| FR-08 | `test_employee_can_create_and_auto_assign_property` | PASS |
| FR-09 | `test_employee_can_update_assigned_property` | PASS |
| FR-10 | `test_property_delete_is_soft_delete_not_physical` | PASS |
| FR-11 | `test_property_lifecycle_create_hide_reactivate_buy` | PASS |
| FR-12 | `test_employee_cannot_buy`, `test_purchase_requires_confirmation`, `test_purchase_blocked_when_object_inactive` | PASS |
| FR-13 | `test_purchase_creates_linked_sale_and_deactivates_object` | PASS |
| FR-14 | `test_regression_duplicate_sale_must_be_forbidden_at_model_boundary` | FAIL ISSUE-001 |
| FR-15 | `test_regression_purchase_must_roll_back_sale_when_property_save_fails` | FAIL ISSUE-002 |
| FR-16 | `test_regression_sold_object_cannot_be_reactivated_without_sale_resolution` | FAIL ISSUE-004 |
| FR-17 | `test_staff_sales_list_filters_other_agents`, `test_superuser_can_view_all_sales`, `test_client_dashboard_shows_only_own_purchases` | PASS |
| FR-18 | `test_admin_can_create_update_and_delete_sale`, `test_staff_cannot_edit_or_delete_other_agents_sale` | PASS |
| FR-19 | `test_sales_api_requires_authentication`, `test_sales_api_scopes_results_to_current_buyer`, `test_sales_api_does_not_allow_post` | PASS |
| FR-20 | `test_cart_add_and_remove_use_session`, `test_cart_adjust_quantity`, `test_cart_view_normalizes_untrusted_quantities` | PASS |
| FR-21 | `test_demo_payment_displays_or_empties_cart_without_real_sale` | PASS |
| FR-22 | `test_vacancy_list_contains_active_only`, `test_vacancy_list_search` | PARTIAL ISSUE-003 |
| FR-23 | `test_vacancy_form_visible_for_guest` | PASS |
| FR-24 | `test_guest_can_submit_application` | PASS |
| FR-25 | `test_authenticated_applicant_linked_to_user`, `test_form_prefills_authenticated_user` | PASS |
| FR-26 | `test_invalid_application_does_not_create_db_record`, `test_max_length_cover_letter_accepted` | PASS |
| FR-27 | `test_inactive_vacancy_cannot_receive_application`, `test_nonexistent_vacancy_returns_404`, `test_vacancy_application_rejects_put_and_delete` | PASS |
| FR-28 | `test_review_submission_is_moderated` | PASS |
| FR-29 | `test_statistics_view_for_agent_generates_charts_only_for_own_data`, `test_charts_create_two_real_png_in_temporary_dir` | PASS |
| FR-30 | `test_openweather_http_failure_returns_fallback`, `test_agify_429_returns_fallback`, `test_cat_fact_http_failure_is_handled` | PASS |
| FR-31 | `test_profile_settings_updates_timezone_and_session`, `test_timezone_accepts_real_iana_names` | PASS |

## 4. Нефункциональные требования

| ID | Способ проверки / оракул | Результат |
| --- | --- | --- |
| NFR-01 | Интеграционные тесты доступа; `test_client_cannot_manage_property`, `test_staff_cannot_edit_or_delete_other_agents_sale`, `test_sales_api_requires_authentication` | PASS |
| NFR-02 | ORM + HTTP; `test_invalid_application_does_not_create_db_record`, `test_purchase_requires_confirmation` | PASS |
| NFR-03 | pytest-cov, `labs/lab2/COVERAGE.md`: 88.35% | PASS |
| NFR-04 | Locust/JMeter; в ЛР1–2 не измерялось | NOT RUN: ЛР5 |
| NFR-05 | Ручные UI-прогоны в 3 браузерах; в ЛР1–2 не измерялось | NOT RUN: ЛР4 |
| NFR-06 | HTTPAdapter-заглушки + `test_openweather_http_failure_returns_fallback`, `test_agify_429_returns_fallback` | PASS |
| NFR-07 | Подмена logger.info + `test_regression_purchase_must_log_success_without_personal_data` | FAIL ISSUE-005 |

## 5. Проверка качества формулировок и изменения после анализа

- Слова «удобно», «быстро», «безопасно», «надёжно» без метрик не использованы как самодостаточные критерии. Например, «быстрый каталог» заменён на NFR-04 с p95, длительностью и составом нагрузки; «корректно работает в браузерах» — на NFR-05 с браузерами, ширинами и признаком отсутствия горизонтальной прокрутки.
- «Покупка завершена» декомпозирована на **FR-12** (права/подтверждение), **FR-13** (сохранение данных), **FR-14** (уникальность), **FR-15** (атомарность), **FR-16** (нельзя повторно выставить на продажу).
- «Отклик на вакансию работает» декомпозирован на **FR-22–FR-27**: список/поиск, доступность формы, гость, авторизованный соискатель, валидация и согласие, закрытая вакансия. Отсутствие статуса отклика не выдаётся за жизненный цикл модерации.
- «Оплата» ограничена техническим сценарием **учебной страницы** FR-21: фактический шлюз оплаты в проекте отсутствует и не выдуман.
- **Недостатки:** ISSUE-001 (FR-14), ISSUE-002 (FR-15), ISSUE-003 (FR-22), ISSUE-004 (FR-16), ISSUE-005 (NFR-07). Визуальные и нагрузочные проверки помечены «NOT RUN»; они **не** подтверждены автотестами Django.

## 6. Сводка по результатам

| Группа | Всего | PASS | FAIL | PARTIAL | NOT RUN |
|---|---:|---:|---:|---:|---:|
| BR | 4 | 4 | 0 | 0 | 0 |
| UR | 9 | 9 | 0 | 0 | 0 |
| FR | 31 | 27 | 3 | 1 | 0 |
| NFR | 7 | 4 | 1 | 0 | 2 |

**Важно:** PASS в таблице — результат выполнения конкретного теста на исследуемой версии исходников. Наличие `PASS` у BR/UR отражает проверенный основной поток, а не полный охват всех возможных сценариев и интерфейса. Наличие частичных и непрошедших требований — ожидаемый результат честной верификации существующего ПО.

Для актуальных результатов после исправлений см. [ретест ЛР2](../lab5/REGRESSION.md) и [журнал дефектов](ISSUES.md). Таблица выше сохраняет первоначальный срез ЛР1.
