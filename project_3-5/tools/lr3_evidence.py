"""Обновляет инструментальные результаты ЛР3 по фактическим протоколам pytest."""
import argparse
import csv
import re
from collections import Counter
from html import escape
from pathlib import Path
from xml.etree import ElementTree

from playwright.sync_api import sync_playwright

SOURCES = {
    'TC-001': ('test_registration_creates_client_profile_and_buyer',),
    'TC-002': ('test_registration_duplicate_email_rejected', 'test_registration_duplicate_phone_rejected'),
    'TC-005': ('test_client_dashboard_shows_only_own_purchases',),
    'TC-006': ('test_tc006_dashboard_guest_and_other_buyer',),
    'TC-008': ('test_client_cannot_manage_property', 'test_employee_cannot_edit_unassigned_property'),
    'TC-011': ('test_tc011_combined_filters',),
    'TC-018': ('test_employee_cannot_edit_unassigned_property',),
    'TC-020': ('test_tc020_guest_cannot_hide_property',),
    'TC-022': ('test_regression_sold_object_cannot_be_reactivated_without_sale_resolution',),
    'TC-027': ('test_tc027_single_sale',),
    'TC-028': ('test_regression_duplicate_sale_must_be_forbidden_at_model_boundary',),
    'TC-029': ('test_regression_purchase_must_roll_back_sale_when_property_save_fails',),
    'TC-030': ('test_regression_purchase_must_roll_back_sale_when_property_save_fails',),
    'TC-031': ('test_property_detail_shows_sold_object_without_purchase',),
    'TC-032': ('test_regression_sold_object_cannot_be_reactivated_without_sale_resolution',),
    'TC-033': ('test_client_dashboard_shows_only_own_purchases', 'test_sales_api_scopes_results_to_current_buyer'),
    'TC-034': ('test_staff_cannot_edit_or_delete_other_agents_sale', 'test_tc034_employee_api_lists_only_assigned_sales'),
    'TC-035': ('test_admin_can_create_update_and_delete_sale',),
    'TC-036': ('test_staff_cannot_edit_or_delete_other_agents_sale',),
    'TC-037': ('test_sales_api_scopes_results_to_current_buyer',),
    'TC-038': ('test_sales_api_requires_authentication', 'test_sales_api_does_not_allow_post'),
    'TC-039': ('test_tc039_cart_lifecycle',),
    'TC-040': ('test_tc040_invalid_cart_action',),
    'TC-041': ('test_demo_payment[card-302]',),
    'TC-042': ('test_demo_payment[unknown-200]',),
    'TC-050': ('test_logged_in_applicant_cannot_spoof_identity',),
    'TC-053': ('test_vacancy_form_visible_for_guest', 'test_guest_can_submit_application'),
    'TC-054': ('test_inactive_vacancy_cannot_receive_application', 'test_tc054_missing_vacancy_get',
               'test_nonexistent_vacancy_returns_404', 'test_vacancy_application_rejects_put_and_delete'),
    'TC-055': ('test_review_submission_is_moderated',),
    'TC-056': ('test_tc056_guest_review',),
    'TC-057': ('test_tc057_own_sales_and_charts',),
    'TC-058': ('test_tc058_guest_statistics',),
    'TC-059': ('test_tc059_external_widgets',),
    'TC-060': ('test_tc060_external_fallback',),
    'TC-061': ('test_profile_settings_updates_timezone_and_session',),
    'TC-062': ('test_tc062_invalid_timezone',),
}
OBSERVATIONS = {
    'TC-001': 'Регистрация вернула 302. Созданы Buyer и пользователь с профилем client.',
    'TC-002': 'Форма отклонила повторные email и телефон в двух отдельных проверках.',
    'TC-005': 'В кабинете только покупка текущего клиента.',
    'TC-006': 'Гость перенаправлен на вход; у второго покупателя чужой сделки нет.',
    'TC-008': 'Клиент и незакреплённый сотрудник получили 403 на форму редактирования.',
    'TC-011': 'В выдаче остались объекты выбранной категории с ценами 250 и 150 в порядке убывания.',
    'TC-018': 'Незакреплённому сотруднику возвращён 403 на форму чужого объекта.',
    'TC-020': 'POST гостя перенаправлен на вход; объект активен.',
    'TC-027': 'В БД ровно одна Sale, связанная с выбранным Property.',
    'TC-031': 'Карточка проданного объекта открылась, покупка недоступна.',
    'TC-033': 'В кабинете и в JSON присутствуют только собственные покупки.',
    'TC-034': 'Чужая сделка недоступна для редактирования и отсутствует в JSON-списке сотрудника.',
    'TC-035': 'Администратор создал, изменил и удалил сделку; проверено состояние БД.',
    'TC-036': 'Формы изменения и удаления сделки другого сотрудника вернули 404.',
    'TC-037': 'С сессией клиента API вернул 200 и только его покупки.',
    'TC-038': 'GET без сессии вернул 401; POST с сессией вернул 405.',
    'TC-039': 'Количество изменилось 1 → 2 → 1; после удаления позиции нет.',
    'TC-040': 'GET добавления вернул 405; неизвестное действие не изменило корзину.',
    'TC-041': 'Корзина очищена, получено подтверждение учебной оплаты; Sale отсутствует.',
    'TC-042': 'Сообщение просит выбрать способ оплаты; корзина сохранилась.',
    'TC-050': 'Отклик связан с текущим пользователем.',
    'TC-053': 'Форма активной вакансии доступна; валидный POST сохранил заявку.',
    'TC-054': 'Недоступные вакансии вернули 404; PUT и DELETE на активной вернули 405.',
    'TC-055': 'Отзыв сохранён с is_approved=False.',
    'TC-056': 'Гость перенаправлен на вход; отзыв в БД отсутствует.',
    'TC-057': 'В отчёте одна собственная сделка; созданы и включены в HTML два PNG.',
    'TC-058': 'Гостю отказано в доступе к статистике.',
    'TC-059': 'В HTML отобразились тестовые данные погоды, возраста и факта.',
    'TC-060': 'При 503, 429 и тайм-ауте страница вернула 200; подставлены резервные значения.',
    'TC-061': 'Europe/Amsterdam сохранён в профиле и сессии.',
    'TC-062': 'Невалидная зона вызвала ошибку формы; профиль и сессия не приняли её.',

    'TC-022': 'Редактирование вернуло проданный объект в активное состояние. ISSUE-004.',
    'TC-028': 'Повторная запись Sale не отклонена ожидаемым ограничением. ISSUE-001.',
    'TC-029': 'После исключения осталась частичная сделка. ISSUE-002.',
    'TC-030': 'Проверка обнаружила сохранённую Sale после ошибки обновления объекта. ISSUE-002.',
    'TC-032': 'Объект с существующей Sale вновь стал активным. ISSUE-004.',
}


def load_results(paths):
    records = {}
    for path in paths:
        for test in ElementTree.parse(path).findall('.//testcase'):
            outcome = next((node for node in test if node.tag in ('failure', 'skipped', 'error')), None)
            status = 'PASS' if outcome is None else outcome.tag.upper()
            reason = '' if outcome is None else outcome.get('message', '')
            if outcome is not None and outcome.get('type') == 'pytest.xfail':
                status = 'XFAIL'
            records[test.get('name')] = (status, reason, path.name)
    return records


def screenshot(page, case, results):
    title = f"{case['id']} {case['name']}"
    entries = ''.join(
        f'<li><strong>{escape(outcome)}</strong> {escape(name)} <i>{escape(source)}</i>'
        f'<div>{escape(reason)}</div></li>'
        for name, (outcome, reason, source) in results
    )
    heading = escape(title)
    page.set_content(f'''<!doctype html><meta charset="utf-8"><style>
        body {{ font: 18px Segoe UI, sans-serif; margin: 48px; color: #202523; }}
        h1 {{ font-size: 30px; }} h2 {{ font-size: 21px; }} li {{ margin-bottom: 14px; overflow-wrap: anywhere; }}
        i {{ display: block; color: #555; font-size: 15px; }}
        </style><h1>{heading}</h1><p>homeFULL · ЛР3 · Протокол инструментальной проверки, SQLite</p>
        <h2>{escape(case['fr'])} · {escape(case['status'])}</h2>
        <p>Ожидание: {escape(case['expected'])}</p><p>Результат: {escape(case['actual'])}</p>
        <ul>{entries}</ul>''')
    page.screenshot(path=case['evidence'], full_page=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--edge', required=True)
    parser.add_argument('--fixed', action='store_true')
    args = parser.parse_args()
    folder = Path('evidence/lr3')
    output = folder / ('instrumented-retest' if args.fixed else 'instrumented')
    output.mkdir(exist_ok=True)
    protocol_names = ('verification-final.xml', 'instrumented-fixed.xml') if args.fixed else (
        'verification-recheck.xml', 'instrumented.xml',
    )
    records = load_results(folder / name for name in protocol_names)
    browser_records = load_results((
        folder / 'browser-fixed.xml', folder / 'browser-consent-fixed.xml',
    )) if args.fixed else {}
    browser_by_case = {'TC-' + name[7:10]: (name, value[0]) for name, value in browser_records.items()}
    fixed_observations = {
        'TC-022': 'Форма отклонила активацию. Проданный объект остался неактивным.',
        'TC-028': 'Обычная запись отклонена валидацией, массовая вставка — ограничением БД. Осталась одна Sale.',
        'TC-029': 'После сбоя операция откатилась: Sale отсутствует, объект активен.',
        'TC-030': 'После ошибки записи объект остался активным; частичной сделки в БД нет.',
        'TC-032': 'Связанная Sale сохранена, проданный объект остался неактивным.',
    }
    csv_path = Path('docs/lr3/TEST_CASES.csv')
    with csv_path.open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        fields, cases = reader.fieldnames, list(reader)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.edge, headless=True)
        page = browser.new_page(viewport={'width': 1150, 'height': 740})
        for case in cases:
            key = case['id']
            if key not in SOURCES:
                if args.fixed:
                    name, status = browser_by_case[key]
                    artifact = folder / 'retest' / f'{name}.png'
                    if status != 'PASS' or not artifact.is_file():
                        raise ValueError(f'Повтор {key} не подтверждён')
                    case.update(status='PASS', evidence=artifact.as_posix(), run='24.11.2026 Edge (повтор)')
                    if key == 'TC-044':
                        case['actual'] = 'По запросу «тести» найдена вакансия «Тестировщик». ISSUE-003 исправлен.'
                continue
            checks = []
            for selector in SOURCES[key]:
                matches = [(name, row) for name, row in records.items()
                           if name == selector or name.startswith(selector + '[')]
                if not matches:
                    raise ValueError(f'Нет результата для {key}: {selector}')
                checks.extend(matches)
            statuses = {row[0] for _, row in checks}
            if statuses not in ({'PASS'}, {'XFAIL'}) or (args.fixed and statuses != {'PASS'}):
                raise ValueError(f'{key}: неожиданные результаты {statuses}')
            if statuses == {'XFAIL'} and key not in {'TC-022', 'TC-028', 'TC-029', 'TC-030', 'TC-032'}:
                raise ValueError(f'{key}: обнаружено непредусмотренное отклонение')
            case.update(status='FAIL' if statuses == {'XFAIL'} else 'PASS',
                        actual=fixed_observations.get(key, OBSERVATIONS[key]) if args.fixed else OBSERVATIONS[key],
                        evidence=(output / f'{key}.png').as_posix(), run='24.11.2026 Django Client / pytest')
            screenshot(page, case, checks)
        browser.close()

    with csv_path.open('w', encoding='utf-8-sig', newline='') as handle:
        writer = csv.DictWriter(handle, fields)
        writer.writeheader()
        writer.writerows(cases)
    md_path = csv_path.with_suffix('.md')
    content = md_path.read_text(encoding='utf-8')
    start, detail = content.split('## Детальные тест-кейсы', 1)
    for case in cases:
        key = case['id']
        if key not in SOURCES and not args.fixed:
            continue
        start = re.sub(rf'(^\| {key} .*\| )(?:NOT_RUN|PASS|FAIL)( \|)$',
                       lambda match: match[1] + case['status'] + match[2], start, flags=re.M)
        pattern = rf'(^### {key} —[^\n]*\n(?:(?!^### ).)*?^- \*\*Фактический результат:\*\*)[^\n]*'
        result = f" {case['actual']} **Статус:** `{case['status']}`. **Доказательство:** [PNG](../../{case['evidence']})."
        detail = re.sub(pattern, lambda match: match[1] + result, detail, flags=re.M | re.S)
    md_path.write_text(start + '## Детальные тест-кейсы' + detail, encoding='utf-8')
    print(Counter(case['status'] for case in cases))


if __name__ == '__main__':
    main()
