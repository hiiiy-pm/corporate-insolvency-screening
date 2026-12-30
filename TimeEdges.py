"""Independent timing run for the cost baselines. Redirect stdout to a new file.

    python -B TimeEdges.py > NewEdgeTimes.txt

Run on a lightly loaded host if possible. Raw machine measurements differ.
The reference archive EdgeTimes.txt is not overwritten. Standard library only.
"""
from pathlib import Path
from statistics import median
from time import perf_counter_ns
import gc
import json
import platform
import sys
import tracemalloc

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent / 'Evidence' / 'Limits'))
from EdgeBench import METHODS, RATES, inputs, prepare, price, sharp, scan, exact


def timed(fun, repeats=1):
    t0 = perf_counter_ns()
    for _ in range(repeats):
        fun()
    return (perf_counter_ns()-t0)/repeats


def peak(fun):
    """Maximum simultaneous traced Python allocations above the input."""
    gc.collect()
    tracemalloc.start()
    try:
        fun()
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def rows_for(data, mode, rates):
    rows = []
    for row in data:
        _, _, D, _, b, support = row
        n = support[0][1]-D
        if mode == 'binding' and n == 0:
            continue
        for r in rates:
            p, s = price(r)
            # Middle of the binding range, or highest additional approval cap.
            limit = (n-1)//2 if mode == 'binding' else support[-1][0]
            rows.append((row, mode, p, s, limit))
    return rows


def build_all(rows, method):
    # Only one prepared screen-price pair is live at a time.
    for row, mode, p, s, _ in rows:
        prepare(row, mode, p, s, method)


def cold(rows, method):
    # Setup and one answer per screen and price, then discard the structure.
    for row, mode, p, s, limit in rows:
        prepare(row, mode, p, s, method).query(limit)


def sweep(rows, method):
    # Stream to a common consumer without accumulating returned pairs.
    for row, mode, p, s, _ in rows:
        for _answer in prepare(row, mode, p, s, method).stream():
            pass


def iterate_set(rows, method):
    for row, mode, p, s, limit in rows:
        yield prepare(row, mode, p, s, method), limit


def validate(rows):
    n = 0
    for row, mode, p, s, limit in rows:
        table = prepare(row, mode, p, s, 'Table')
        expected = list(table.stream())
        for method in METHODS[:-1]:
            solver = prepare(row, mode, p, s, method)
            assert solver.query(limit) == table.query(limit)
            assert list(solver.stream()) == expected
        n += len(expected)
    return n


def warm(items):
    for solver, limit in items:
        solver.query(limit)


def schedule(choices):
    # Eight runs. For four methods each occupies each position twice.
    for reverse in (False, True):
        for i in range(4):
            j = i % len(choices)
            order = choices[j:]+choices[:j]
            yield order[::-1] if reverse else order


def summary(raw):
    return {k: {'median':median(v), 'raw':v} for k,v in raw.items()}


def empirical(rows, name, singles):
    # Rebuild for every screen and price. No data parsing in the timed calls.
    n = validate(rows)
    funcs = {'sweep':sweep}
    if singles:
        funcs.update(setup=build_all, cold=cold)
    raw = {k:{m:[] for m in METHODS} for k in (list(funcs)+(['warm'] if singles else []))}
    for order in schedule(METHODS):
        for m in order:
            for k, f in funcs.items():
                raw[k][m].append(timed(lambda: f(rows,m))/1e6)
            if singles:
                items = list(iterate_set(rows,m))
                raw['warm'][m].append(timed(lambda: warm(items), 16)/1e6)
                del items
    output = dict(name=name, screen_prices=len(rows), sweep_answers=n,
                  times_ms={k:summary(v) for k,v in raw.items()})
    if singles:
        output['peak_traced_bytes'] = {
            k:{m:peak(lambda: f(rows,m)) for m in METHODS}
            for k,f in funcs.items()
        }
    return output


def generated():
    # Matched edge only. For long scans a single call per trial suffices.
    for order in (5,7,9,10,12,15,20,25):
        for family in ('Fibonacci','Linear'):
            p,s,edge = sharp(order,family)
            funcs = dict(Euclid=lambda:exact(edge,p,s), Scan=lambda:scan(edge,0,p,s))
            assert funcs['Euclid']()[0] == funcs['Scan']()[0]
            raw = {k:[] for k in funcs}
            repeats = {'Euclid':200, 'Scan':max(1,3000//s)}
            for trial in schedule(tuple(funcs)):
                for k in trial:
                    raw[k].append(timed(funcs[k], repeats[k])/1000)
            yield dict(family=family,order=order,s=s,width=edge[1], repeats=repeats,
                       times_us=summary(raw),peak_traced_bytes={k:peak(f) for k,f in funcs.items()})


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled.')
    data = list(inputs())
    # Query time excludes reading the file, acquisition, forecasts and lists.
    result = dict(interpreter=sys.version,platform=platform.platform(),
                  cpu=platform.processor(),garbage_collection=gc.isenabled(),
                  runs=8,order=list(schedule(METHODS)),warm_repeats=16,
                  input='Recorded support pairs; compression included in setup',
                  empirical=[],synthetic=list(generated()))
    for mode in ('binding','ceiling'):
        for rates, group in ((RATES[:2],'main'),(RATES[2:],'stress')):
            result['empirical'].append(empirical(rows_for(data,mode,rates),mode+'_'+group,group=='main'))
    print(json.dumps(result, indent=2))

