"""Отчёт ЛР5 строится по завершённым прогонам Locust."""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import median


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as handle:
        yield from csv.DictReader(handle)


def summary(folder, label):
    total = next(row for row in rows(folder / f'{label}_stats.csv') if row['Name'] == 'Aggregated')
    count = int(total['Request Count'])
    if not count:
        raise ValueError(f'{label}: отсутствуют запросы')
    statuses = json.loads((folder / f'{label}_status_codes.json').read_text(encoding='utf-8'))
    missing = statuses['all'] - count
    # Периодический CSV может не содержать последний успешный запрос.
    incomplete_tail = missing == 1 and not any(statuses[key] for key in ('4xx', '5xx', 'unknown'))
    if missing and not incomplete_tail:
        raise ValueError(f'{label}: количество запросов в CSV и JSON различается')
    return (
        count, 100 * int(total['Failure Count']) / count, 100 * statuses['5xx'] / count,
        float(total['Requests/s']), float(total['95%']), missing,
    )


def stress_windows(path):
    windows = defaultdict(list)
    for row in rows(path):
        if row['Name'] != 'Aggregated':
            continue
        users = int(row['User Count'])
        if users in (1, 20, 40, 60, 80) and row['95%'] not in ('', 'N/A'):
            windows[users].append((float(row['95%']), float(row['Requests/s']), float(row['Failures/s'])))
    missing = {1, 20, 40, 60, 80} - windows.keys()
    if missing:
        raise ValueError(f'Недостаточно измерений на этапах stress/recovery: {sorted(missing)}')
    # Конец этапа уменьшает влияние переходного периода на скользящие метрики.
    return {users: tuple(median(column) for column in zip(*readings[-5:]))
            for users, readings in windows.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--results-dir', required=True, type=Path)
    parser.add_argument('--report', type=Path, default=Path('labs/lab5/LOAD_RESULTS.md'))
    parser.add_argument('--chart', type=Path, default=Path('labs/lab5/response_vs_users.png'))
    args = parser.parse_args()
    measurements = {label: summary(args.results_dir, label) for label in ('baseline', 'load', 'stress')}
    windows = stress_windows(args.results_dir / 'stress_stats_history.csv')

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    levels = [1, 20, 40, 60, 80]
    response = [measurements['baseline'][4]] + [windows[users][0] for users in levels[1:]]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(levels, response, 'o-', label='Baseline и уровни stress')
    ax.scatter([1], [windows[1][0]], marker='x', s=90, label='Recovery')
    ax.axhline(2000, linestyle='--', color='gray', label='Порог p95 из NFR-04')
    ax.set(xlabel='Одновременные пользователи', ylabel='p95, мс', xticks=levels,
           title='Время ответа homeFULL на localhost')
    ax.grid(alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(args.chart, dpi=150)
    plt.close(fig)

    report = [
        '# ЛР5 Результаты Locust', '',
        '| Прогон | Пользователи | Запросы | Все ошибки, % | HTTP 5xx, % | RPS | p95, мс | NFR-04 |',
        '|---|---|---:|---:|---:|---:|---:|---|',
    ]
    for label, (count, errors, http_errors, rps, p95, missing) in measurements.items():
        users = {'baseline': '1', 'load': '20', 'stress': '20→40→60→80→1'}[label]
        verdict = ('PASS' if p95 <= 2000 and http_errors < 1 else 'FAIL') if label == 'load' else '—'
        report.append(f'| {label} | {users} | {count} | {errors:.2f} | {http_errors:.2f} | {rps:.2f} | {p95:g} | {verdict} |')

    for label, (count, _, _, _, _, missing) in measurements.items():
        if missing:
            report += ['', f'{label}: итоговый счётчик принял {count + missing} запросов, '
                       f'периодический CSV содержит {count}. RPS и p95 в таблице взяты из CSV. '
                       'В итоговом счётчике HTTP 4xx, 5xx и неизвестных ответов нет.']
    report += [
        '', f'![Время ответа при разных уровнях нагрузки]({args.chart.name})', '',
        'В таблице ниже приведены медианы последних пяти скользящих наблюдений Locust '
        'для каждого количества пользователей. Они характеризуют конец этапа.',
        '', '| Этап | Пользователи | p95, мс | RPS | Ошибки/с |',
        '|---|---:|---:|---:|---:|',
    ]
    for users in (20, 40, 60, 80, 1):
        p95, rps, failures = windows[users]
        report.append(f"| {'Recovery' if users == 1 else 'Stress'} | {users} | {p95:g} | {rps:.2f} | {failures:.2f} |")

    threshold = next((users for users in levels[1:] if windows[users][0] > 2000), None)
    observation = f'p95 впервые превысил 2000 мс на уровне {threshold}.' if threshold else 'p95 до 80 пользователей включительно оставался в пределах 2000 мс.'
    report += [
        '', observation,
        f'На двух последних ступенях p95 изменился с {windows[60][0]:g} до {windows[80][0]:g} мс, '
        f'а RPS — с {windows[60][1]:.2f} до {windows[80][1]:.2f}.',
        ('Рост задержки с превышением порога показывает деградацию стенда.'
         if threshold else 'Стресс увеличил задержку. Порог деградации по p95 в этой серии не достигнут.'),
        f"После снижения нагрузки p95 составил {windows[1][0]:g} мс при базовом "
        f"p95 {measurements['baseline'][4]:g} мс. Это сравнение учитывает разные окна агрегации.",
        'Узкое место не локализовано. Гипотезы для проверки профилированием — общий CPU генератора '
        'и Django, работа шаблонов и запросов SQLite.',
        'Baseline в таблице измерен по полному прогону, recovery — по скользящим метрикам конца этапа.',
        'Генератор и Django запущены на одном компьютере. Результаты относятся к этому локальному стенду.',
    ]
    metadata = args.results_dir / 'environment.md'
    if metadata.is_file():
        report += ['', metadata.read_text(encoding='utf-8').strip()]
    args.report.write_text('\n'.join(report) + '\n', encoding='utf-8')
    print(args.report, args.chart, sep='\n')


if __name__ == '__main__':
    main()
