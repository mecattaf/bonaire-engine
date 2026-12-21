# SPDX-License-Identifier: GPL-3.0-only
"""Retrospective thermal measurements. No device I/O, governor or lease handling."""
import csv
from dataclasses import dataclass
import hashlib
from itertools import groupby
import json
from pathlib import Path
import statistics
import sys

ARCHIVE = Path(__file__).resolve().parents[1] / 'qualification/evidence/2026-12-04/live-linux-9b'
ARCHIVE_SHA256 = '392b5378e7ad5ae997c0af26cdc7bb5798335d0087c7c6a2bd53dce26a936928'
NS = 10**9
COLUMNS = ('monotonic_ns ps4_c k10_c governor_level mem_available_bytes '
           'gtt_used_bytes vram_used_bytes dying_cgroups fan_setpoint_c').split()


@dataclass(frozen=True)
class Sample:
    line: int
    ns: int
    ps4: float
    k10: float
    level: int
    vram: int

    @property
    def hot(self):
        return max(self.ps4, self.k10)


def read_trace(lines):
    reader = csv.DictReader(lines)
    if reader.fieldnames != COLUMNS:
        raise ValueError('unexpected governor columns')
    rows = []
    for line in reader:
        if None in line or None in line.values() or reader.line_num != len(rows)+2:
            raise ValueError('incomplete or ambiguous input')
        counters = [line[k] for k in (COLUMNS[0], *COLUMNS[3:8])]
        if not all(x.isdecimal() for x in counters):
            raise ValueError('invalid integer telemetry')
        row = Sample(reader.line_num, int(line['monotonic_ns']), float(line['ps4_c']),
                     float(line['k10_c']), int(line['governor_level']), int(line['vram_used_bytes']))
        if (row.ns <= (rows[-1].ns if rows else 0) or not 0 < row.ps4 <= 125 or
                not 0 < row.k10 <= 125 or row.level > 4 or float(line['fan_setpoint_c']) != 80):
            raise ValueError(f'unsupported timestamp, sensors, level or target on line {row.line}')
        rows.append(row)
    if len(rows) < 3:
        raise ValueError('insufficient trace')
    return rows


def span(a, b):
    return (b.ns-a.ns)/NS


def report_row(sample):
    return dict(line=sample.line, monotonic_ns=sample.ns, ps4_c=sample.ps4, k10_c=sample.k10,
                level=sample.level) if sample else None


def cadence(a, b):
    return .5 <= span(a, b) <= 1.5


def forecast(a, b):
    # One-sample horizon. Entirely causal. Missing cadence gives no prediction.
    if not cadence(a, b):
        return None
    rise = b.hot-a.hot
    return 80 <= b.hot < 82 and rise >= 1 and b.hot+rise >= 82


def backtest(rows):
    # Evaluate each alert against exactly the next observation. Require a common
    # three-sample history so the two-alert comparator has the same denominator.
    results = {name: dict(hits=[], false_alerts=[], misses=[])
               for name in ('at_81', 'projected', 'twice', 'projected_level_zero')}
    eligible = 0
    for i in range(2, len(rows)-1):
        a, b, now, after = rows[i-2:i+2]
        if (now.hot >= 82 or not cadence(a, b) or not cadence(b, now)
                or not cadence(now, after)):
            continue
        eligible += 1
        fast = forecast(b, now)
        for name, warning in [('at_81', now.hot >= 81), ('projected', fast),
                              ('twice', fast and forecast(a, b)),
                              ('projected_level_zero', fast and now.level == 0)]:
            if warning:
                results[name]['hits' if after.hot >= 82 else 'false_alerts'].append(now.line)
            elif after.hot >= 82:
                results[name]['misses'].append(after.line)
    return dict(eligible_samples=eligible, rules=results)


def warm_alerts(rows):
    # At most one alert per uninterrupted observed level-zero warm run.
    # 45 s is a research comparator only. The governor's own rule remains 60 s.
    start = alert = previous = None
    results = []
    for row in rows:
        contiguous = previous and cadence(previous, row)
        warm = row.level == 0 and row.hot >= 77
        if not contiguous or not warm:
            if alert and contiguous:
                alert['next_boundary'] = report_row(row)
                alert['lead_s'] = (row.ns-alert['warning']['monotonic_ns'])/NS
            start = alert = None
        if warm:
            if start is None:
                start = row
            if alert is None and span(start,row) >= 45:
                alert = dict(start=report_row(start), warning=report_row(row),
                             prior_warm_s=span(start,row), next_boundary=None, lead_s=None)
                results.append(alert)
        previous = row
    return results


def analyze(rows):
    spacings = [span(a,b) for a,b in zip(rows, rows[1:])]
    gaps = [b.line for a,b in zip(rows, rows[1:]) if not cadence(a,b)]
    events = []
    # Gaps break a sampled run. Never interpolate telemetry across a pause.
    for i, row in enumerate(rows):
        if row.hot < 82:
            continue
        if not i or rows[i-1].hot < 82 or not cadence(rows[i-1], row):
            previous = rows[i-1] if i and cadence(rows[i-1], row) else None
            events.append(dict(first=report_row(row), previous=report_row(previous),
                               last=report_row(row), peak=report_row(row),
                               step_c_per_s=(round((row.hot-previous.hot)/span(previous, row), 4)
                                             if previous else None),
                               previous_gap_s=span(previous, row) if previous else None))
        event = events[-1]
        event['last'] = report_row(row)
        if row.hot > max(event['peak']['ps4_c'], event['peak']['k10_c']):
            event['peak'] = report_row(row)
        event['sampled_span_s'] = (row.ns-event['first']['monotonic_ns'])/NS
    levels = []
    for level, group in groupby(rows, key=lambda x:x.level):
        segment = list(group)
        levels.append(dict(level=level, first=segment[0].line, last=segment[-1].line,
                           samples=len(segment), sampled_span_s=span(segment[0], segment[-1])))
    return dict(samples=len(rows), span_s=span(rows[0], rows[-1]), median_interval_s=statistics.median(spacings),
                minimum_interval_s=min(spacings), maximum_interval_s=max(spacings), gaps_at=gaps,
                levels=levels, first=report_row(rows[0]), last=report_row(rows[-1]),
                max_abs_sensor_delta_c=max(abs(x.ps4-x.k10) for x in rows),
                first_at_85=report_row(next((r for r in rows if r.hot >= 85), None)),
                at_or_above_82=events, forecast=backtest(rows), warm_alerts=warm_alerts(rows))


def archive_rows():
    raw = (ARCHIVE/'governor-complete.csv').read_bytes()
    if hashlib.sha256(raw).hexdigest() != ARCHIVE_SHA256:
        raise ValueError('unexpected archival trace')
    return read_trace(raw.decode('ascii').splitlines())


def archive_summary(rows):
    result = analyze(rows)
    windows = []
    # Only for the pinned 9B run. The control stores an 896 MiB weight prefix in VRAM.
    # No per-step absolute timestamps were captured. Never label individual samples
    # "prefill" or "decode" from GPU allocation alone.
    groups = [list(g) for present, g in groupby(rows, key=lambda x:x.vram >= 896*2**20) if present]
    for name, group in zip(('first', 'generation', '4k'), groups, strict=True):
        folder = ARCHIVE/f'takeover-20261204-qwen9b-{name}'
        run = json.loads((folder/'run.json').read_text())
        steps = [json.loads(x) for x in (folder/'steps.jsonl').read_text().splitlines()]
        committed = sum(s['phase'] == 'prefill-scalar' and s['status'] == 0 for s in steps)
        first, last = group[0], group[-1]
        peak = max(group, key=lambda x:x.hot)
        middle = next(row for row in group if span(first, row) >= 60)
        # Compare roughly two samples of elapsed time using the actual timestamps.
        slopes = [(b.hot-a.hot)/span(a, b) for a, b in zip(group, group[2:])]
        windows.append(dict(receipt=name, first=report_row(first), last=report_row(last),
                            peak=report_row(peak), sampled_span_s=span(first,last),
                            first_60s_net_c_per_min=round((middle.hot-first.hot)*60/span(first, middle), 4),
                            max_two_interval_c_per_s=round(max(slopes), 4),
                            load_s=run['load_ns']/NS, prefill_s=run['prefill_ns']/NS,
                            decode_s=run['decode_ns']/NS, committed_prompt_positions=committed,
                            output_tokens=run['output_tokens'], status=run['status']))
    alarm = next(r for r in rows if r.hot >= 85)
    after = rows[alarm.line-2:]
    recovery = {}
    for c in (82, 80, 78, 77, 72):
        at = next((r for r in after if r.hot < c), None)
        recovery[str(c)] = span(alarm, at) if at else None
    warm = next(r for r in rows if r.level == 1)
    first_hot = next(r for r in rows if r.hot >= 82)
    last_hot = result['at_or_above_82'][-1]['first']
    result.update(scope='CUH-1003A December 4 Qwen3.5 9B retrospective only',
                  trace_sha256=ARCHIVE_SHA256, vram_windows=windows,
                  first_level_one_to_82_s=span(warm, first_hot),
                  final_82_to_85_s=(alarm.ns-last_hot['monotonic_ns'])/NS,
                  after_85=dict(sampled_span_s=span(alarm, rows[-1]), first_below_s=recovery,
                                minimum_hot_c=min(x.hot for x in after),
                                last_60s_median_c=statistics.median(
                                    r.hot for r in after if span(r, rows[-1]) <= 60)))
    return result

def chart(rows):
    results = archive_summary(rows)
    blue, orange, ink = '#1156ab', '#bc4915', '#193147'
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="620" viewBox="0 0 1080 620">',
           '<title>Recorded PS4 temperatures during one Qwen3.5 9B GPU session</title>',
           '<desc>The hotter reading rose through 82 degrees three times. On the final climb '
           'it reached 85 degrees, then stayed above 77 throughout the observation.</desc>',
           '<rect width="1080" height="620" fill="#ffffff"/>',
           '<g font-family="DejaVu Sans, sans-serif">']
    def label(x, y, text, size=14, anchor='start', color=ink, bold=False):
        weight = 700 if bold else 400
        svg.append(f'<text x="{x:.2f}" y="{y:.2f}" fill="{color}" font-size="{size}" '
                   f'font-weight="{weight}" text-anchor="{anchor}">{text}</text>')

    def line(x1, y1, x2, y2, color):
        svg.append(f'<path d="M{x1:.2f} {y1:.2f} L{x2:.2f} {y2:.2f}" stroke="{color}" fill="none"/>')

    def series(data, x, y, dots=False):
        for name, color in [('ps4', blue), ('k10', orange)]:
            points = [(x(r), y(getattr(r, name))) for r in data]
            path = ' '.join(f'{a:.1f},{b:.1f}' for a, b in points)
            svg.append(f'<polyline points="{path}" stroke="{color}" stroke-width="1.75" '
                       'stroke-linejoin="round" fill="none"/>')
            if dots:
                for a, b in points:
                    svg.append(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="3" fill="{color}"/>')

    label(32, 38, 'Three rises to 82 °C or above on one PS4', 24, bold=True)
    label(32, 64, 'CUH-1003A  ·  Qwen3.5 9B GPU control  ·  December 4, 2026')
    label(826, 38, 'ps4_fan', 16, color=blue, bold=True)
    label(936, 38, 'k10temp', 16, color=orange, bold=True)
    left, right = 82, 1030
    def x(row):
        return left+(right-left)*span(rows[0], row)/span(rows[0], rows[-1])

    def y(c):
        return 298-10*(c-68)

    for w, title in zip(results['vram_windows'], ('8 tokens', '256 tokens', '4K attempt'), strict=True):
        a, b = [x(rows[w[k]['line']-2]) for k in ('first', 'last')]
        svg.append(f'<rect x="{a:.2f}" y="104" width="{b-a:.2f}" height="194" fill="#eaf0f6"/>')
        label((a+b)/2, 98, title, 13, 'middle', bold=True)
    for c in (69, 72, 77, 80, 82, 85):
        line(left, y(c), right, y(c), '#c1cdd7')
        label(left-9, y(c)+4, f'{c} °C', 13, 'end')
    for s in range(0, 1575, 180):
        label(left+(right-left)*s/span(rows[0],rows[-1]), 319, f'{s//60}', 13, 'middle')
    label(1030, 319, 'min', 13, 'end')
    series(rows, x, y)
    warning = rows[results['warm_alerts'][0]['warning']['line']-2]
    line(x(warning), y(warning.hot)+5, x(warning), y(71), '#5e6974')
    label(x(warning), y(69), '45 s warm', 12, 'middle', bold=True)
    label(82, 349, 'Shading marks the 9B model’s VRAM footprint. Time starts at the first governor sample.')
    label(32, 391, 'Final rise and stop', 20, bold=True)
    label(1030, 390, 'Seconds relative to first 85 °C sample', 14, 'end')
    stop = next(r for r in rows if r.hot >= 85)

    def xs(s):
        return left+(right-left)*(s+24)/40

    def ys(c):
        return 559-20*(c-79)

    for c in (79, 80, 81, 82, 83, 84, 85):
        line(left, ys(c), right, ys(c), '#cad6e0')
        label(left-9, ys(c)+4, f'{c} °C', 13, 'end')
    for s in range(-24,17,4):
        label(xs(s), 586, f'{s:+}' if s else '0', 13, 'middle')
    start = results['at_or_above_82'][-1]['first']
    for seconds, title in (((start['monotonic_ns']-stop.ns)/NS, 'Reached 82 °C or above'),
                           (0, 'Level 3 stop')):
        line(xs(seconds), 425, xs(seconds), 563, '#5e6974')
        label(xs(seconds), 420, title, 13, 'middle', bold=True)
    series([r for r in rows if -24 <= span(stop,r) <= 16], lambda r:xs(span(stop,r)), ys, True)
    return '\n'.join([*svg, '</g>', '</svg>'])

def main(args):
    if not args:
        result = archive_summary(archive_rows())
    elif args == ['--svg']:
        print(chart(archive_rows()))
        return
    elif len(args) == 1 and not args[0].startswith('-'):
        with Path(args[0]).open(encoding='ascii', newline='') as f:
            result = analyze(read_trace(f))
    else:
        raise SystemExit('usage: loyal_thermal.py [governor.csv | --svg]')
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    main(sys.argv[1:])
