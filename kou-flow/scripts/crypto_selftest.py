"""離線合成回歸範例。只驗算模型，不連線或讀取真實帳本。"""
from itertools import permutations, product
from fractions import Fraction as F

def check(name, actual, expected):
    if actual != expected:
        raise AssertionError((name, actual, expected))
    print("PASS", name, actual)

def replay():
    # Enumerate every read/commit interleaving for two distinct intents.
    # Existing exposure 6, shared cap 10, each requests 3 in synthetic units.
    def run(schedule, atomic):
        used, seen = 6, {}
        for worker, op in schedule:
            if op == 'r':
                seen[worker] = used
            elif (used if atomic else seen[worker]) + 3 <= 10:
                used += 3
        return used

    events = list(product('AB','rc'))
    schedules = [s for s in permutations(events)
                 if all(s.index((w,'r')) < s.index((w,'c')) for w in 'AB')]
    check('schedules / stale breaches / atomic breaches',
          (len(schedules), *(sum(run(s,a)>10 for s in schedules) for a in [False,True])),
          (6,4,0))

    # Disconnect after cumulative fill 4/10. A snapshot shows 7, late events
    # include repeats. The snapshot is not a new fill. Resolve fees by fill ID.
    ledger = {}
    for key, qty, fee in [('a',4,4),('a',4,4),('b',3,3),('b',3,3)]:
        ledger.setdefault(key,(qty,fee))
    filled, fees = map(sum,zip(*ledger.values()))
    snapshot = 7
    check('recovered qty / fee ticks / unknown remainder',
          (filled,fees,10-snapshot),(7,7,3))
    # Both HTTP 409 cases. Assume failed cancellation leaves old remainder live
    # (one possible state), successful new leg leaves 10 live. No new fills yet.
    def live(cancel_ok, new_ok):
        return (0 if cancel_ok else 10-filled) + (10 if new_ok else 0)
    check('409 possible open qty by leg outcome',(live(True,False),live(False,True)),(0,13))

    # Change-only, sampled book. Same observations do not identify the path.
    paths = [(100,100,100),(100,108,100)]
    check('identical endpoints / distinct peaks',
          (len({p[::2] for p in paths}),list(map(max,paths))),(1,[100,108]))
    now, heartbeat, last_quote, ttl = 20,20,10,5
    check('heartbeat fresh / quote within synthetic TTL',
          (now-heartbeat<=ttl, now-last_quote<=ttl),(True,False))

    # One immutable event occurs at 1 but is only available at 4.
    def available(t, field):
        return sum(v for *times,v in [(0,0,2),(1,4,9)] if times[field]<=t)
    check('event-only vs as-of at 3 / as-of at 4',
          (available(3,0),available(3,1),available(4,1)),(11,2,11))

    # One unchanged supply pool, no replenishment. Compare parent and two children.
    def cost(parts,reset):
        depth = [100,100,104,104]
        remaining = depth[:]
        total = 0
        for qty in parts:
            if reset:
                remaining = depth[:]
            if qty>len(remaining):
                raise ValueError('insufficient depth')
            total += sum(remaining[:qty])
            remaining = remaining[qty:]
        return total
    check('parent / split reset / split shared',
          (cost([4],False),cost([2,2],True),cost([2,2],False)),(408,400,408))

    # Exhaustive null model. Independent fair +/-1 results for 4 candidates.
    # Reuse validation to choose best; compare with untouched independent outcomes.
    rows = list(product((-1,1),repeat=4))
    pairs = [(max(v),test[v.index(max(v))]) for v,test in product(rows,repeat=2)]
    check('selected validation mean / untouched mean',
          tuple(F(sum(col),len(pairs)) for col in zip(*pairs)),(F(7,8),F(0)))


def expect(actual, expected):
    # 避免 -O 移除檢查。
    if actual != expected:
        raise AssertionError(f"{actual!r} != {expected!r}")


def shortfall(side, qty, price, end):
    # 正值代表較差。零費用，線性單位。未成交的機會成本只供比較。
    decision, arrival, intended = 100, 101, 10
    cash = side * qty * price
    delay = side * qty * (arrival - decision)
    execution = side * qty * (price - arrival)
    missed = side * (intended - qty) * (end - decision)
    total = delay + execution + missed
    expect(total, side * intended * (end - decision) - (side * qty * end - cash))
    return cash, delay, execution, missed, total


def learning():
    # 列為資料版本，欄為策略版本。兩者同換的差額不能全歸給策略。
    (a, b), (c, d) = [[3, 6], [5, 10]]
    expect((d - a, b - a, d - c, (d - c) - (b - a)), (7, 3, 5, 2))
    print("PASS 1: joint +7, strategy +3/+5, interaction +2")

    # 同一批事件按識別碼對齊後，邊際分布相同仍可能每筆都錯。
    offline = dict(enumerate([0, 1, 0, 1]))
    online = {k: 1 - v for k, v in offline.items()}
    expect(sorted(offline.values()), sorted(online.values()))
    expect(sum(online[k] != v for k, v in offline.items()), 4)
    print("PASS 2: equal histograms, mismatches 4/4")

    # 依序為成交現金支出、延遲、執行、未成交機會成本、總短缺。
    for end, partial in [(105, (202, 2, 0, 40, 42)), (99, (202, 2, 0, -8, -6))]:
        for qty, price, expected in [(2, 101, partial), (10, 102, (1020, 10, 10, 0, 20))]:
            for side in (1, -1):
                expect(shortfall(side, qty, price, end), tuple(side * x for x in expected))
    print("PASS 3: partial/full at 105 = 42/20, at 99 = -6/20, reverse signs verified")

    # 兩組成本都上升，樣本占比變化卻讓總平均下降。
    old, new = [1] + [9] * 9, [2] * 9 + [10]
    mean = lambda xs: F(sum(xs), len(xs))
    expect((mean(old), mean(new)), (F("8.2"), F("2.8")))
    expect((mean([old[0], old[-1]]), mean([new[0], new[-1]])), (5, 6))
    print("PASS 4: pooled 8.2 -> 2.8, equal weights 5 -> 6")


def restart():
    # 合成同向數量，非槓桿、保證金或跨商品的通用公式。
    events = [('P','A'),('P','B'),('P','A'),('Q','A')]
    check('parent-only lost children',len(set(p for p,_ in events)),2)
    check('distinct child keys',list(dict.fromkeys(events)),[('P','A'),('P','B'),('Q','A')])

    # 重啟時權威快照已含成交，後續重播為同一子單的累計成交量。
    def recover(position, submitted, cumulative, reports):
        pending = submitted - cumulative
        for status, total in reports:
            if total < cumulative:
                continue  # 此合成案例無更正交易，只含過時通知
            if total > submitted:
                raise ValueError('invalid cumulative fill')
            position += total - cumulative
            cumulative = total
            if status == 'canceled':
                pending = 0
                break
            pending = submitted - cumulative
        return position, pending

    replayed = [('unknown',2),('partial',1),('partial',2),('cancel_requested',2)]
    pos,held = recover(8,4,2,replayed)
    check('restart, stale replay, cancel pending',(pos,held,pos+held+1<=10),(8,2,False))
    check('negative controls: double count / lost reservation',(pos+4,pos+1<=10),(12,True))
    check('confirmed cancel',recover(8,4,2,replayed+[('canceled',2)]),(8,0))
    check('late fill then cancel',recover(8,4,2,replayed+[('partial',3),('canceled',3)]),(9,0))
    # 同一父意圖的 A 撤銷未確認，C 已掛。兩單可能同時有效。
    position,a = recover(4,4,1,[('unknown',1)])
    b,c = 3,3
    worst = position+a+b+c
    check('replacement overlap / omit A would pass / correct admission',
          (worst, position+b+c+1<=12, worst+1<=12), (13,True,False))


if __name__ == "__main__":
    replay()
    learning()
    restart()
