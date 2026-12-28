import sys, time
from fractions import Fraction
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from btcpq.core import *

def pct(fr): return f"{float(fr)*100:.2f}%"
t0 = time.time()

print("== 1. Leaf-policy census: the impossibility identity ==")
for atoms in [("A", "B", "P"), ("A", "B", "P", "Q")]:
    total = 2 ** len(all_leaves(atoms))
    both = count_satisfying(atoms, ["resist_joint_curve", "survive_loss_P"])
    print(f"atoms={''.join(atoms)} policies={total} "
          f"resist-joint-curve AND survive-loss-P: {both} ({pct(Fraction(both,total))})")

print("\n== 2. Symmetric requirements over {A,B,P,Q} ==")
sym = ["resist_joint_curve", "resist_any_single", "survive_loss_P",
       "survive_loss_Q", "survive_loss_curves", "survive_loss_A", "owner_full"]
total, min_leaves, examples = minimal_solutions(("A", "B", "P", "Q"), sym)
print(f"solutions={total} min_leaves={min_leaves} "
      f"example={[ ''.join(sorted(l)) for l in examples[0]]}")
print(f"+ resist_joint_pq: {count_satisfying(('A','B','P','Q'), sym + ['resist_joint_pq'])}")

print("\n== 3. Named policies x scenarios (can spend?) ==")
m = capability_matrix()
scens = list(SCENARIOS)
print("policy".ljust(34), " ".join(s.split(':')[1].strip()[:12].ljust(12) for s in scens))
for name, row in m.items():
    print(name.ljust(34), " ".join(("YES" if row[s] else "-").ljust(12) for s in scens))

print("\n== 4. Curve sunset strands owners who lost P ==")
stranded = sum(1 for pol, _ in census_policies(("A", "B", "P"))
               if sunset_spendable(pol, {"A", "B"}, True)
               and not sunset_spendable(pol, {"A", "B"}, False))
print(f"stranded policies: {stranded}/128 (all that were spendable via curve leaves)")

print("\n== 5. Synthetic UTXO population ==")
cnt, tot_val = population_totals()
for v, c in POPULATION:
    print(f"value={v:>9} count={c:>5} count%={pct(Fraction(c,cnt))} value%={pct(Fraction(v*c,tot_val))}")

print("\n== 6. Self-funding a later 2136-vB PQ spend ==")
for rate in [Fraction(1, 4), Fraction(1, 2), Fraction(1), Fraction(2), Fraction(5)]:
    c, v = self_fund_share(rate=rate)
    print(f"rate={float(rate):>5} sat/vB fee={float(2136*rate):>8.0f} "
          f"outputs={pct(c)} value={pct(v)}")

print("\n== 7. Dust consolidation cliff (546-sat inputs, 109 vB each) ==")
for rate in [Fraction(1, 2), 1, 2, 3, 4, Fraction(49, 10), 5,
             Fraction(5009, 1000), Fraction(546, 109), 6]:
    k = consolidation_min_inputs(rate)
    print(f"rate={float(rate):.4f} min_inputs={k}")

print("\n== 8. Exact knapsack vs greedy under a vbyte budget ==")
for budget in [10000, 50000, 200000]:
    opt = knapsack(ITEM_TYPES, budget, "value")
    cnt_opt = knapsack(ITEM_TYPES, budget, "count")
    print(f"budget={budget} value-opt={opt[1]} ({opt[2]} outputs) "
          f"count-opt={cnt_opt[2]} outputs ({cnt_opt[1]} sats)")
    for name, key in GREEDY_KEYS.items():
        val, c, used = greedy_select(ITEM_TYPES, budget, key)
        print(f"  {name:<24} value={val:>9} count={c:>5} used={used}")

print("\n== 9. Fee replay: order of the same 30 fee days ==")
asc = [Fraction(1, 2) + Fraction(i, 2) for i in range(30)]
for name, rates in [("ascending", asc), ("descending", asc[::-1]),
                    ("flat 2", [Fraction(2)] * 30)]:
    for strat in ["largest", "smallest"]:
        for daily in [5000, 20000, 100000]:
            r = replay_fees(rates, daily, strat)
            print(f"{name:<11} {strat:<9} daily_vb={daily:>6} "
                  f"moved={r['moved_count']:>5} ({pct(Fraction(r['moved_count'],10000))}) "
                  f"value={pct(Fraction(r['moved_value'], tot_val))} "
                  f"fees={float(r['fees']):>10.0f} last_day={r['last_day']}")

print("\n== 10. Willingness threshold sensitivity (ascending, smallest-first) ==")
for willing in [Fraction(1, 100), Fraction(1, 20), Fraction(1, 10),
                Fraction(1, 4), Fraction(1)]:
    r = replay_fees(asc, 20000, "smallest", willing=willing)
    print(f"willing<={pct(willing)} moved={r['moved_count']} "
          f"value={pct(Fraction(r['moved_value'], tot_val))} fees={float(r['fees']):.0f}")

print(f"\n({time.time()-t0:.1f}s)")
