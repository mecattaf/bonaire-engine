# SPDX-License-Identifier: GPL-3.0-only
"""Read-only, bounded observer for the original PS4 Linux NFSv3 root."""
import json
import re
import sys
import time


def require(ok, why):
    if not ok:
        raise ValueError(why)


def single(values, label):
    values = list(values)
    require(len(values) == 1, 'missing or ambiguous ' + label)
    return values[0]


def numbers(fields, minimum):
    require(len(fields) >= minimum and all(x.isdecimal() for x in fields),
            'short or invalid counter row')
    return list(map(int, fields))


def proc(path):
    with open('/proc/' + path, encoding='ascii', errors='surrogateescape') as f:
        return f.read().splitlines()


def nfs(read):
    # Match the root itself. Never substitute another mount on the same NAS.
    info = single((line for line in read('self/mountinfo') if line.split()[4] == '/'),
                  'mountinfo root')
    left, right = info.split(' - ', 1)
    fs, source, options = right.split()
    require(fs == 'nfs', 'expected NFSv3 root')

    def size(opts):
        parts = opts.split(',')
        require({'vers=3', 'proto=tcp', 'hard'} <= set(parts), 'unexpected NFS options')
        rsize = single((x[6:] for x in parts if x.startswith('rsize=')), 'rsize')
        require(rsize.isdecimal() and 0 < int(rsize) <= 1048576, 'invalid rsize')
        return int(rsize)

    rsize = size(options)
    sections = []
    active = False
    for line in read('self/mountstats'):
        if line.startswith('device '):
            active = line.split()[1:7] == [source, 'mounted', 'on', '/', 'with', 'fstype']
            if active:
                require(line.split()[7] == 'nfs', 'inconsistent root type')
                sections.append([])
        elif active and line.strip():
            sections[-1].append(line.strip())
    lines = single(sections, 'mountstats root')
    opts = single((x[5:].strip() for x in lines if x.startswith('opts:')), 'mountstats options')
    require(size(opts) == rsize, 'inconsistent rsize')
    raw = single((x.split()[1:] for x in lines if x.startswith('bytes:')), 'NFS byte counters')
    server_bytes = numbers(raw, 8)[4]
    require(any('p/v: 100003/3 ' in line for line in lines), 'missing NFSv3 RPC statistics')
    start = single((i for i, x in enumerate(lines) if x == 'per-op statistics'), 'RPC table')
    ops = {}
    for line in lines[start+1:]:
        name, fields = line.split(':', 1)
        require(name not in ops, 'duplicate RPC operation')
        ops[name] = numbers(fields.split(), 9)
    # Linux 6.15 NFS3PROC_NULL through NFS3PROC_COMMIT, including metadata calls.
    require(len(ops) == 22 and {'READ', 'NULL', 'COMMIT'} <= ops.keys(), 'incomplete RPC table')
    reads, trans, timeouts, _, replies, queue, rtt, execute, errors = ops['READ'][:9]
    require(trans >= reads, 'invalid READ transmissions')
    counters = dict(nfs_calls=sum(op[0] for op in ops.values()), nfs_server_read_bytes=server_bytes,
                    nfs_read_ops=reads, nfs_read_extra_transmissions=trans-reads,
                    nfs_read_timeouts=timeouts, nfs_read_reply_bytes=replies,
                    nfs_read_queue_ms=queue, nfs_read_rtt_ms=rtt, nfs_read_execute_ms=execute,
                    nfs_read_errors=errors)
    return (int(left.split()[0]), source, rsize), counters


def network(read, interface):
    device = single((line.split(':', 1)[1] for line in read('net/dev')
                     if line.partition(':')[0].strip() == interface), 'interface')
    dev = numbers(device.split(), 16)
    net = dict(rx_bytes=dev[0], rx_packets=dev[1], rx_errors=dev[2], rx_dropped=dev[3],
               tx_bytes=dev[8], tx_packets=dev[9], tx_errors=dev[10], tx_dropped=dev[11])
    # Column order need not match the line order in softnet_stat.
    header, *rows = read('interrupts')
    cols = header.split()
    require(cols and len(set(cols)) == len(cols) and
            all(re.fullmatch(r'CPU[0-9]+', c) for c in cols), 'invalid IRQ CPU columns')
    irq = single((x.split() for x in rows if x.split()[-1:] == [interface]), 'interface IRQ')
    require(irq[0].endswith(':') and irq[0][:-1].isdecimal(), 'invalid IRQ number')
    header, *rows = read('softirqs')
    require(header.split() == cols, 'softirq CPU mismatch')
    rx = single((x.split()[1:] for x in rows if x.lstrip().startswith('NET_RX:')), 'NET_RX')
    require(len(rx) == len(cols), 'invalid NET_RX CPU count')
    cpus = {int(c[3:]): dict(irq_count=i, net_rx=r)
            for c, i, r in zip(cols, numbers(irq[1:1+len(cols)], len(cols)),
                               numbers(rx, len(cols)), strict=True)}
    net['irq_count'] = sum(cpu['irq_count'] for cpu in cpus.values())
    for line in read('net/softnet_stat'):
        fields = line.split()
        require(len(fields) >= 13 and all(re.fullmatch('[a-fA-F0-9]{8}', f) for f in fields),
                'invalid softnet_stat row')
        cpu = cpus[int(fields[12], 16)]
        require('processed' not in cpu, 'duplicate softnet CPU')
        cpu.update(processed=int(fields[0], 16), dropped=int(fields[1], 16),
                   time_squeeze=int(fields[2], 16))
    for line in read('stat'):
        if re.match(r'^cpu[0-9]+ ', line):
            fields = line.split()
            cpu = cpus[int(fields[0][3:])]
            require('ticks' not in cpu, 'duplicate CPU ticks')
            ticks = numbers(fields[1:], 8)
            cpu.update(ticks=sum(ticks[:8]), softirq_ticks=ticks[6])
    require(all('processed' in cpu and 'ticks' in cpu for cpu in cpus.values()),
            'incomplete CPU counters')
    return int(irq[0][:-1]), net, cpus


def snapshot(interface, read=proc):
    start = time.monotonic_ns()
    boot = single(read('sys/kernel/random/boot_id'), 'boot ID')
    require(re.fullmatch('[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}', boot), 'invalid boot ID')
    available = single((x.split() for x in read('meminfo') if x.startswith('MemAvailable:')),
                       'MemAvailable')
    require(available[1].isdecimal() and available[2:] == ['kB'], 'invalid MemAvailable')
    vm = dict(x.split() for x in read('vmstat'))
    irq, counters, cpus = network(read, interface)
    mount, rpc = nfs(read)
    counters.update(rpc)
    for name in ('pgmajfault', 'pswpin', 'pswpout', 'oom_kill'):
        counters[name] = numbers([vm[name]], 1)[0]
    now = time.monotonic_ns()
    fields = dict(boot_id=boot, interface=interface, irq=irq, nfs_mount_id=mount[0],
                  nfs_rsize=mount[2], mem_available_kib=int(available[1]),
                  monotonic_ns=now, collection_ns=now-start)
    # Source may contain a private host or export name. Never print it.
    identity = boot, interface, irq, mount, tuple(cpus)
    return identity, fields, counters, cpus


def difference(old, new):
    delta = {k: v-old[k] for k, v in new.items()}
    for key, value in delta.items():
        require(value >= 0, 'counter decreased or wrapped: ' + key)
    return delta


def report(seq, previous, current):
    identity, fields, counters, cpus = current
    row = dict(schema='pups-probe-v1', kind='baseline' if seq == 0 else 'interval', seq=seq, **fields)
    if previous is None:
        return dict(row, **counters, cpus=cpus)
    prior_id, prior_fields, prior_counts, prior_cpus = previous
    require(identity == prior_id, 'boot, interface, IRQ, mount or CPU set changed')
    row['elapsed_ns'] = fields['monotonic_ns'] - prior_fields['monotonic_ns']
    require(row['elapsed_ns'] > 0, 'nonmonotonic time')
    row.update(difference(prior_counts, counters))
    row['cpus'] = {}
    for i, cpu in cpus.items():
        d = difference(prior_cpus[i], cpu)
        # iowait can decrease, or an interval can have no observed scheduler ticks.
        d['softirq_pct'] = (round(100*d['softirq_ticks']/d['ticks'], 2)
                            if 0 < d['ticks'] and d['softirq_ticks'] <= d['ticks'] else None)
        row['cpus'][i] = d
    return row


def main(args):
    if (len(args) != 2 or not re.fullmatch('[a-zA-Z0-9_.-]{1,15}', args[0])
            or not re.fullmatch('[1-9][0-9]{0,3}', args[1]) or int(args[1]) > 3600):
        print('usage: observe.py INTERFACE INTERVALS(1..3600)', file=sys.stderr)
        return 2
    previous = None
    try:
        for i in range(int(args[1])+1):
            if i:
                time.sleep(1)
            current = snapshot(args[0])
            print(json.dumps(report(i, previous, current), separators=(',', ':')), flush=True)
            previous = current
    except (OSError, ValueError, KeyError, IndexError) as error:
        print('observer stopped:', error, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
