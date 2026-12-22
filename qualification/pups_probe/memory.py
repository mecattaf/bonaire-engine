# SPDX-License-Identifier: GPL-3.0-only
"""Standalone bounded Linux VM observer. See MEMORY.md for namespace and timing limits."""
import errno
import json
import os
import re
import sys
import time


EVENTS = (
    'pgfault pgmajfault pswpin pswpout oom_kill workingset_refault_anon workingset_refault_file '
    'pgscan_kswapd pgscan_direct pgscan_direct_throttle pgsteal_kswapd pgsteal_direct '
    'pgscan_anon pgscan_file pgsteal_anon pgsteal_file allocstall_dma allocstall_dma32 '
    'allocstall_normal allocstall_high allocstall_movable compact_stall compact_fail compact_success '
    'thp_fault_alloc thp_fault_fallback thp_fault_fallback_charge thp_collapse_alloc '
    'thp_collapse_alloc_failed thp_split_page thp_split_pmd thp_deferred_split_page'
).split()
SYSTEM = 'MemAvailable Cached SwapCached SwapFree Dirty Writeback Shmem AnonPages AnonHugePages'.split()
ROLLUP = 'Rss Pss Pss_Anon Pss_File Pss_Shmem Anonymous AnonHugePages Swap'.split()


def require(ok, why):
    if not ok:
        raise ValueError(why)


def proc(path):
    with open('/proc/' + path, encoding='ascii', errors='surrogateescape') as f:
        return f.read()


def namespace(pid):
    return os.stat(f'/proc/{pid}/ns/pid').st_ino


def counters(text, names, kib=False):
    """Only parse named fields. Never expose a mapping address or unknown value."""
    result = dict.fromkeys(names)
    require(bool(text.strip()), 'empty procfs file')
    for line in text.splitlines():
        fields = line.split()
        if not fields:
            continue
        name = fields[0].removesuffix(':') if kib else fields[0]
        if name not in result:
            continue
        require(result[name] is None and len(fields) >= 2 and fields[1].isdecimal()
                and fields[0] == name + (':' if kib else '')
                and fields[2:] == (['kB'] if kib else []), 'invalid or duplicate field ' + name)
        result[name] = int(fields[1])
    return result


def stat(text, pid):
    # The comm field can contain spaces, closing parentheses and newlines.
    prefix, delimiter, suffix = text.rpartition(') ')
    fields = suffix.split()
    require(delimiter and prefix.startswith(f'{pid} (') and len(fields) >= 22
            and len(fields[0]) == 1 and fields[0] not in 'ZXx', 'invalid or exited process')

    def number(field):
        value = fields[field - 3]
        require(value.isdecimal(), 'invalid process stat field')
        return int(value)

    counts = dict(minflt=number(10), majflt=number(12), utime_ticks=number(14), stime_ticks=number(15))
    gauges = dict(vsize_bytes=number(23), rss_pages=number(24))
    return number(22), counts, gauges


def process(target, read, ns):
    pid, start, inode = target
    require(ns('self') == inode == ns(pid), 'PID namespace mismatch')
    first, _, _ = stat(read(f'{pid}/stat'), pid)
    require(first == start, 'process start mismatch')
    try:
        values = counters(read(f'{pid}/smaps_rollup'), ROLLUP, kib=True)
        require(values['Rss'] is not None, 'incomplete rollup')
        status = 'read'
    except OSError as error:
        if error.errno in (errno.EPERM, errno.EACCES):
            status = 'denied'
        elif error.errno == errno.ENOENT:
            status = 'missing'
        else:
            raise
        values = dict.fromkeys(ROLLUP)
    # ENOENT can also mean the process disappeared. Reject the entire interval then.
    end, counts, gauges = stat(read(f'{pid}/stat'), pid)
    require(first == end and ns(pid) == inode, 'process changed during collection')
    return dict(pid=pid, start_ticks=start, pidns_inode=inode, stat=counts, **gauges,
                smaps_rollup=status, rollup_kib=values)


def snapshot(target=None, read=proc, ns=namespace):
    begin = time.monotonic_ns()
    boot = read('sys/kernel/random/boot_id').strip()
    require(re.fullmatch('[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}', boot), 'invalid boot ID')
    mem = counters(read('meminfo'), SYSTEM, kib=True)
    require(mem['MemAvailable'] is not None, 'missing MemAvailable')
    events = counters(read('vmstat'), EVENTS)
    observed = process(target, read, ns) if target is not None else None
    now = time.monotonic_ns()
    require(now >= begin, 'nonmonotonic collection')
    return dict(boot_id=boot, monotonic_ns=now, collection_ns=now-begin,
                page_bytes=os.sysconf('SC_PAGE_SIZE'), ticks_per_second=os.sysconf('SC_CLK_TCK'),
                meminfo_kib=mem, events=events, process=observed)


def difference(old, new, signed=False):
    require(old.keys() == new.keys(), 'different counter sets')
    delta = {}
    for key, value in new.items():
        d = None if old[key] is None or value is None else value - old[key]
        require(signed or d is None or d >= 0, 'counter decreased or wrapped: ' + key)
        delta[key] = d
    return delta


def report(seq, previous, current):
    row = dict(schema='pups-memory-v1', kind='baseline' if seq == 0 else 'interval', seq=seq, **current)
    require((seq == 0) == (previous is None), 'missing baseline')
    if previous is None:
        return row
    require(all(previous[k] == current[k] for k in ('boot_id', 'page_bytes', 'ticks_per_second')),
            'system changed')
    row['elapsed_ns'] = current['monotonic_ns'] - previous['monotonic_ns']
    require(row['elapsed_ns'] > 0 and row['collection_ns'] <= row['elapsed_ns'], 'overlapping samples')
    row['events'] = difference(previous['events'], current['events'])
    row['meminfo_change_kib'] = difference(previous['meminfo_kib'], current['meminfo_kib'], signed=True)
    p, q = previous['process'], current['process']
    require((p is None) == (q is None), 'process selection changed')
    if q is not None:
        require(all(p[k] == q[k] for k in ('pid', 'start_ticks', 'pidns_inode')), 'process changed')
        row['process'] = dict(q, stat=difference(p['stat'], q['stat']),
                              rollup_change_kib=difference(p['rollup_kib'], q['rollup_kib'], signed=True))
    return row


def main(args):
    if not (len(args) in (1, 2, 4) and re.fullmatch('[1-9][0-9]{0,3}', args[0])
            and int(args[0]) <= 3600 and (len(args) != 2 or args[1] == 'self')
            and (len(args) != 4 or (re.fullmatch('[1-9][0-9]{0,6}', args[1])
                                    and all(re.fullmatch('[0-9]{1,20}', x) for x in args[2:])))):
        print('usage: memory.py INTERVALS(1..3600) [self | PID START_TICKS PIDNS_INODE]', file=sys.stderr)
        return 2
    previous = None
    try:
        target = None
        if len(args) == 2:
            pid = os.getpid()
            target = pid, stat(proc('self/stat'), pid)[0], namespace('self')
        if len(args) == 4:
            target = tuple(map(int, args[1:]))
        for i in range(int(args[0])+1):
            if i:
                time.sleep(1)
            current = snapshot(target)
            print(json.dumps(report(i, previous, current), separators=(',', ':')), flush=True)
            previous = current
    except (OSError, ValueError) as error:
        print('memory observer stopped:', error, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
