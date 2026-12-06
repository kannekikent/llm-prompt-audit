"""Audit paired LLM experiments and produce a reproducible report."""
import argparse
import csv
import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

CONDITIONS = ('baseline', 'step_by_step')

def read_jsonl(path):
    with path.open(encoding='utf-8-sig') as file:
        return [json.loads(line) for line in file if line.strip()]

def score(answer, expected):
    numbers = re.findall(r'(?<![\w.])-?\d+(?:\.\d+)?', answer.replace(',', ''))
    return bool(numbers) and float(numbers[-1]) == float(expected)

def audit(cases, responses, traces):
    cases_by_id = {r['case_id']: r for r in cases}
    traces_by_id = {r['trace_id']: r for r in traces}
    if len(cases_by_id) != len(cases) or len(traces_by_id) != len(traces):
        raise ValueError('Duplicate case or trace identifier')
    if len(responses) != len(traces):
        raise ValueError('Each observation must have one trace')
    pairs = defaultdict(dict)
    ids = set()
    for row in responses:
        oid, cid, cond = row['observation_id'], row['case_id'], row['condition']
        if oid in ids or cid not in cases_by_id or cond not in CONDITIONS:
            raise ValueError(f'Invalid observation {oid}')
        ids.add(oid)
        case, trace = cases_by_id[cid], traces_by_id.get(row['trace_id'])
        if not trace or trace['observation_id'] != oid or trace['model_id'] != row['model_id']:
            raise ValueError(f'Trace mismatch: {oid}')
        if any(row[k] != case[k] for k in ('question', 'expected', 'category')):
            raise ValueError(f'Case mismatch: {oid}')
        for field in ('prompt', 'answer'):
            digest = hashlib.sha256(row[field].encode('utf-8')).hexdigest()
            if trace.get(field + '_sha256') != digest:
                raise ValueError(f'{field} hash mismatch: {oid}')
        if cond in pairs[cid]:
            raise ValueError(f'Duplicate condition for {cid}')
        pairs[cid][cond] = {'correct': score(row['answer'], row['expected']),
                            'truncated': trace.get('finish_reason') == 'length'}
    if set(pairs) != set(cases_by_id) or any(set(v) != set(CONDITIONS) for v in pairs.values()):
        raise ValueError('Cases must have exactly one response per condition')
    rows = []
    for cid in sorted(pairs):
        a, b = (pairs[cid][c] for c in CONDITIONS)
        rows.append({'case_id': cid, 'category': cases_by_id[cid]['category'],
                     'baseline': int(a['correct']), 'step_by_step': int(b['correct']),
                     'step_truncated': int(b['truncated'])})
    return rows

def summary(rows):
    if not rows:
        raise ValueError('No paired cases')
    result = {}
    for category in ['all'] + sorted({r['category'] for r in rows}):
        subset = [r for r in rows if category == 'all' or r['category'] == category]
        n = len(subset)
        counts = Counter((r['baseline'], r['step_by_step']) for r in subset)
        delta = sum(r['step_by_step'] - r['baseline'] for r in subset) / n
        # Normal approximation for the paired mean difference; descriptive, not causal proof.
        variance = sum(((r['step_by_step'] - r['baseline']) - delta) ** 2 for r in subset) / (n - 1) if n > 1 else 0
        margin = 1.96 * math.sqrt(variance / n)
        result[category] = {'pairs': n, 'baseline_correct': sum(r['baseline'] for r in subset),
          'step_correct': sum(r['step_by_step'] for r in subset),
          'improved': counts[(0, 1)], 'worsened': counts[(1, 0)],
          'both_correct': counts[(1, 1)], 'both_wrong': counts[(0, 0)],
          'delta': delta, 'delta_ci95': [delta - margin, delta + margin],
          'truncated': sum(r['step_truncated'] for r in subset)}
    return result

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data', type=Path, default=Path('data'))
    p.add_argument('--out', type=Path, default=Path('output'))
    args = p.parse_args()
    rows = audit(*(read_jsonl(args.data / name) for name in ('cases.jsonl', 'responses.jsonl', 'traces.jsonl')))
    stats = summary(rows)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out/'summary.json').write_text(json.dumps(stats, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    with (args.out/'pairs.csv').open('w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    lines = ['# Отчёт о парном сравнении', '', '| Категория | Пар | Прямой ответ | Пошаговый | Изменение, п.п. | 95% ДИ, п.п. | Улучшилось | Ухудшилось |', '|---|---:|---:|---:|---:|---:|---:|---:|']
    for name, s in stats.items():
        lo, hi = s['delta_ci95']
        lines.append(f"| {name} | {s['pairs']} | {s['baseline_correct']}/{s['pairs']} | {s['step_correct']}/{s['pairs']} | {s['delta']*100:.1f} | [{lo*100:.1f}; {hi*100:.1f}] | {s['improved']} | {s['worsened']} |")
    lines += ['', 'ДИ — нормальная аппроксимация для среднего парных разностей; малые выборки требуют осторожности.', 'Автоматическая оценка сравнивает последнее число ответа с эталоном; усечения и промежуточные числа могут влиять на результат.', f"Оборвано пошаговых ответов: {stats['all']['truncated']}."]
    (args.out/'report.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    print(f"Проверено {len(rows)} пар; отчёт: {args.out / 'report.md'}")

if __name__ == '__main__':
    main()
