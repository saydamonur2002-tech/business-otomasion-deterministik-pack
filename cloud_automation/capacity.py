"""Pure, deterministic capacity-ratio functions, separate from execution adapters."""
from decimal import Decimal, localcontext, ROUND_HALF_EVEN


def ratio_str(n, d, scale=6):
    if not d:
        return None
    with localcontext() as ctx:
        ctx.prec = 50
        result = Decimal(n) / Decimal(d)
        return format(result.quantize(Decimal(10) ** -scale, rounding=ROUND_HALF_EVEN), 'f')


def reference_curve(rows):
    peak = rows[-1]
    return [dict(r,
        percent_of_measured_max_throughput=ratio_str(100*r['ssj_ops_s'], peak['ssj_ops_s'], 4),
        percent_of_measured_max_power=ratio_str(100*r['power_w'], peak['power_w'], 4),
        joules_per_ssj_op=ratio_str(r['power_w'],r['ssj_ops_s'],9),
        joules_per_60s=r['power_w']*60,
    ) for r in rows]


def plan(server, demand):
    """Independent resource envelope; null means unknown, never automatic approval.
    All rates must be measured, not inferred from SPEC throughput. Planning only.
    The reported network line is treated as a single link; GB is decimal conservatively.
    """
    capacities = {
        'cpu_core_ms_s': server['physical_cores']*1000,
        'memory_bytes': server['memory_reported_gb']*10**9,
        'network_mbit_s': server['network_reported_mbit_s'],
        'disk_bytes': server['disk_reported_gb']*10**9,
    }
    if not isinstance(demand, dict) or set(demand) - set(capacities):
        raise ValueError('unknown resource')
    ratios = {}
    missing = []
    over = []
    for k,v in capacities.items():
        a = demand.get(k)
        if a is None:
            missing.append(k)
        elif type(a) is not int or a < 0:
            raise ValueError('non-negative integer demand required')
        elif a > v:
            over.append(k)
        ratios[k] = ratio_str(100*a,v,4) if a is not None else None
    return {'capacity': capacities, 'percent_of_nominal_capacity': ratios, 'missing': missing,
            'over_nominal': over, 'decision': 'EXCEEDS_NOMINAL' if over else 'UNKNOWN' if missing else 'WITHIN_NOMINAL_ONLY',
            'production_authorization': False}
