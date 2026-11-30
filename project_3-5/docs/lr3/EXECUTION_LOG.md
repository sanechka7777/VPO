# ЛР3 Журнал выполнения

Ретест 24.11.2026, локальная SQLite. 26 браузерных кейсов в Edge, 36 инструментальных в pytest и Django Client.

[Основной браузерный ретест](../../evidence/lr3/browser-fixed.xml) · [Контроль TC-048](../../evidence/lr3/browser-consent-fixed.xml) · [ЛР2 после исправлений](../../evidence/lr3/verification-final.xml) · [Инструментальный ретест](../../evidence/lr3/instrumented-fixed.xml)

| TC | FR | Статус | Фактический результат | Доказательство |
|---|---|---|---|---|
| TC-001 | FR-01 | PASS | Регистрация вернула 302. Созданы Buyer и пользователь с профилем client. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-001.png) |
| TC-002 | FR-01 | PASS | Форма отклонила повторные email и телефон в двух отдельных проверках. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-002.png) |
| TC-003 | FR-02 | PASS | Вход привёл в кабинет. POST выхода вернул 302. Повторный вход в кабинет перенаправлен на форму входа. | [Страница PNG](../../evidence/lr3/retest/test_tc003_login_and_logout.png) |
| TC-004 | FR-02 | PASS | Отображена ошибка входа, cookie авторизованной сессии отсутствует. | [Страница PNG](../../evidence/lr3/retest/test_tc004_wrong_password.png) |
| TC-005 | FR-03 | PASS | В кабинете только покупка текущего клиента. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-005.png) |
| TC-006 | FR-03 | PASS | Гость перенаправлен на вход; у второго покупателя чужой сделки нет. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-006.png) |
| TC-007 | FR-04 | PASS | Сотрудник открывает форму закреплённого объекта, HTTP 200. | [Страница PNG](../../evidence/lr3/retest/test_tc007_assigned_employee_can_open_edit.png) |
| TC-008 | FR-04 | PASS | Клиент и незакреплённый сотрудник получили 403 на форму редактирования. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-008.png) |
| TC-009 | FR-05 | PASS | В каталоге отображена одна активная карточка. | [Страница PNG](../../evidence/lr3/retest/test_tc009_active_catalog_only.png) |
| TC-010 | FR-05 | PASS | Активная карточка видна. Скрытая в каталоге отсутствует. | [Страница PNG](../../evidence/lr3/retest/test_tc010_hidden_property.png) |
| TC-011 | FR-06 | PASS | В выдаче остались объекты выбранной категории с ценами 250 и 150 в порядке убывания. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-011.png) |
| TC-012 | FR-06 | PASS | Каталог с неизвестной сортировкой и отрицательной ценой ответил 200. | [Страница PNG](../../evidence/lr3/retest/test_tc012_catalog_handles_invalid_sort_and_price.png) |
| TC-013 | FR-07 | PASS | В карточке отображены цена, характеристики и категория. | [Страница PNG](../../evidence/lr3/retest/test_tc013_property_detail_fields.png) |
| TC-014 | FR-07 | PASS | Неизвестный объект вернул 404. Проданный объект доступен для просмотра без кнопки покупки. | [Страница PNG](../../evidence/lr3/retest/test_tc014_missing_and_sold_properties.png) |
| TC-015 | FR-08 | PASS | Новый объект создан. Сотрудник назначен его агентом. | [Страница PNG](../../evidence/lr3/retest/test_tc015_create_property_assigns_employee.png) |
| TC-016 | FR-08 | PASS | Браузер отметил цену меньше минимальной, запись не появилась. | [Страница PNG](../../evidence/lr3/retest/test_tc016_reject_invalid_property_price.png) |
| TC-017 | FR-09 | PASS | Новое название видно в карточке и сохранено в БД. | [Страница PNG](../../evidence/lr3/retest/test_tc017_rename_property.png) |
| TC-018 | FR-09 | PASS | Незакреплённому сотруднику возвращён 403 на форму чужого объекта. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-018.png) |
| TC-019 | FR-10 | PASS | Запись осталась в БД, доступность переключилась в False. | [Страница PNG](../../evidence/lr3/retest/test_tc019_property_soft_delete.png) |
| TC-020 | FR-10 | PASS | POST гостя перенаправлен на вход; объект активен. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-020.png) |
| TC-021 | FR-11 | PASS | После восстановления объект снова отображается в каталоге. | [Страница PNG](../../evidence/lr3/retest/test_tc021_restore_unsold_hidden_property.png) |
| TC-022 | FR-11 | PASS | Форма отклонила активацию. Проданный объект остался неактивным. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-022.png) |
| TC-023 | FR-12 | PASS | С подтверждением продажа оформлена, произошёл переход в кабинет. | [Страница PNG](../../evidence/lr3/retest/test_tc023_confirm_purchase_redirects.png) |
| TC-024 | FR-12 | PASS | Форма без подтверждения не привела к созданию Sale. | [Страница PNG](../../evidence/lr3/retest/test_tc024_purchase_without_confirmation.png) |
| TC-025 | FR-13 | PASS | Правильные покупатель, агент и цена сохранены. Объект неактивен. | [Страница PNG](../../evidence/lr3/retest/test_tc025_purchase_creates_linked_sale.png) |
| TC-026 | FR-13 | PASS | Повторное открытие формы вернуло 404. Вторая Sale отсутствует. | [Страница PNG](../../evidence/lr3/retest/test_tc026_repeat_purchase_refused.png) |
| TC-027 | FR-14 | PASS | В БД ровно одна Sale, связанная с выбранным Property. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-027.png) |
| TC-028 | FR-14 | PASS | Обычная запись отклонена валидацией, массовая вставка — ограничением БД. Осталась одна Sale. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-028.png) |
| TC-029 | FR-15 | PASS | После сбоя операция откатилась: Sale отсутствует, объект активен. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-029.png) |
| TC-030 | FR-15 | PASS | После ошибки записи объект остался активным; частичной сделки в БД нет. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-030.png) |
| TC-031 | FR-16 | PASS | Карточка проданного объекта открылась, покупка недоступна. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-031.png) |
| TC-032 | FR-16 | PASS | Связанная Sale сохранена, проданный объект остался неактивным. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-032.png) |
| TC-033 | FR-17 | PASS | В кабинете и в JSON присутствуют только собственные покупки. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-033.png) |
| TC-034 | FR-17 | PASS | Чужая сделка недоступна для редактирования и отсутствует в JSON-списке сотрудника. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-034.png) |
| TC-035 | FR-18 | PASS | Администратор создал, изменил и удалил сделку; проверено состояние БД. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-035.png) |
| TC-036 | FR-18 | PASS | Формы изменения и удаления сделки другого сотрудника вернули 404. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-036.png) |
| TC-037 | FR-19 | PASS | С сессией клиента API вернул 200 и только его покупки. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-037.png) |
| TC-038 | FR-19 | PASS | GET без сессии вернул 401; POST с сессией вернул 405. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-038.png) |
| TC-039 | FR-20 | PASS | Количество изменилось 1 → 2 → 1; после удаления позиции нет. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-039.png) |
| TC-040 | FR-20 | PASS | GET добавления вернул 405; неизвестное действие не изменило корзину. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-040.png) |
| TC-041 | FR-21 | PASS | Корзина очищена, получено подтверждение учебной оплаты; Sale отсутствует. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-041.png) |
| TC-042 | FR-21 | PASS | Сообщение просит выбрать способ оплаты; корзина сохранилась. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-042.png) |
| TC-043 | FR-22 | PASS | Видна активная вакансия, закрытая в списке отсутствует. | [Страница PNG](../../evidence/lr3/retest/test_tc043_active_vacancies.png) |
| TC-044 | FR-22 | PASS | По запросу «тести» найдена вакансия «Тестировщик». ISSUE-003 исправлен. | [Страница PNG](../../evidence/lr3/retest/test_tc044_cyrillic_search.png) |
| TC-045 | FR-23 | PASS | Ответ 200, все пять полей доступны. Телефон необязателен. | [Страница PNG](../../evidence/lr3/retest/test_tc045_application_fields.png) |
| TC-046 | FR-23 | PASS | Ответ 404 для закрытой вакансии, форма отсутствует. | [Страница PNG](../../evidence/lr3/retest/test_tc046_closed_vacancy_form_unavailable.png) |
| TC-047 | FR-24 | PASS | POST вернул 302, отклик сохранён с user=NULL. | [Страница PNG](../../evidence/lr3/retest/test_tc047_guest_application.png) |
| TC-048 | FR-24 | PASS | Поле согласия заблокировало отправку, запись в БД отсутствует. | [Страница PNG](../../evidence/lr3/retest/test_tc048_application_requires_consent.png) |
| TC-049 | FR-25 | PASS | Имя и email предзаполнены. Заявка связана с текущим пользователем. | [Страница PNG](../../evidence/lr3/retest/test_tc049_authenticated_application.png) |
| TC-050 | FR-25 | PASS | Отклик связан с текущим пользователем. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-050.png) |
| TC-051 | FR-26 | PASS | Запись сохранена с письмом ровно из 2000 символов. | [Страница PNG](../../evidence/lr3/retest/test_tc051_application_letter_at_limit.png) |
| TC-052 | FR-26 | PASS | Невалидный email остановил отправку. Запись в БД отсутствует. | [Страница PNG](../../evidence/lr3/retest/test_tc052_invalid_application_email.png) |
| TC-053 | FR-27 | PASS | Форма активной вакансии доступна; валидный POST сохранил заявку. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-053.png) |
| TC-054 | FR-27 | PASS | Недоступные вакансии вернули 404; PUT и DELETE на активной вернули 405. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-054.png) |
| TC-055 | FR-28 | PASS | Отзыв сохранён с is_approved=False. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-055.png) |
| TC-056 | FR-28 | PASS | Гость перенаправлен на вход; отзыв в БД отсутствует. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-056.png) |
| TC-057 | FR-29 | PASS | В отчёте одна собственная сделка; созданы и включены в HTML два PNG. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-057.png) |
| TC-058 | FR-29 | PASS | Гостю отказано в доступе к статистике. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-058.png) |
| TC-059 | FR-30 | PASS | В HTML отобразились тестовые данные погоды, возраста и факта. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-059.png) |
| TC-060 | FR-30 | PASS | При 503, 429 и тайм-ауте страница вернула 200; подставлены резервные значения. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-060.png) |
| TC-061 | FR-31 | PASS | Europe/Amsterdam сохранён в профиле и сессии. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-061.png) |
| TC-062 | FR-31 | PASS | Невалидная зона вызвала ошибку формы; профиль и сессия не приняли её. | [Протокол PNG](../../evidence/lr3/instrumented-retest/TC-062.png) |

**Итого: 62 PASS из 62.** Исполнение и успешность составили 100%. Все 31 FR имеют результат.

До исправлений было 56 PASS и 6 FAIL. История сохранена в первоначальных протоколах pytest и в [журнале дефектов](../../ISSUES.md). При повторной проверке TC-048 прошёл в изолированном рестарте после тайм-аута клика в общем браузерном прогоне.
