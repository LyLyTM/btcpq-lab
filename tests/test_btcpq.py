import sys, unittest
from fractions import Fraction
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from btcpq.core import *

SYMMETRIC = ["resist_joint_curve", "resist_any_single", "survive_loss_P",
             "survive_loss_Q", "survive_loss_curves", "survive_loss_A",
             "owner_full"]

class LeafCensus(unittest.TestCase):
    def test_census_sizes(self):
        self.assertEqual(len(all_leaves(("A", "B", "P"))), 7)
        self.assertEqual(len(all_leaves(("A", "B", "P", "Q"))), 15)
        self.assertEqual(sum(1 for _ in census_policies(("A", "B", "P"))), 128)

    def test_three_atom_impossibility(self):
        # resist joint curve break == NOT survive loss of sole PQ
        n = count_satisfying(("A", "B", "P"),
                             ["resist_joint_curve", "survive_loss_P"])
        self.assertEqual(n, 0)
        for _, props in census_policies(("A", "B", "P")):
            self.assertEqual(props["resist_joint_curve"],
                             not props["survive_loss_P"])

    def test_second_pq_credential_opens_door(self):
        n = count_satisfying(("A", "B", "P", "Q"),
                             ["resist_joint_curve", "survive_loss_P"])
        self.assertEqual(n, 3840)

    def test_full_symmetry_still_impossible(self):
        # survive loss of curves == NOT resist joint PQ break
        self.assertEqual(count_satisfying(("A", "B", "P", "Q"),
                                          SYMMETRIC + ["resist_joint_pq"]), 0)

    def test_symmetric_minus_joint_pq(self):
        total, min_leaves, examples = minimal_solutions(
            ("A", "B", "P", "Q"), SYMMETRIC)
        self.assertEqual(total, 392)
        self.assertEqual(min_leaves, 3)
        self.assertTrue(any(
            {frozenset(x) for x in pol} ==
            {frozenset("AP"), frozenset("AQ"), frozenset("PQ")}
            for pol in examples))

    def test_antichain_solutions_exist(self):
        sols = [pol for pol, props in census_policies(("A", "B", "P", "Q"))
                if all(props[k] for k in SYMMETRIC) and is_antichain(pol)]
        self.assertEqual(len(sols), 16)
        self.assertEqual(min(len(s) for s in sols), 3)

    def test_named_capabilities(self):
        m = capability_matrix()
        self.assertTrue(m["hybrid OR {A}|{P}"]["attacker: A disclosed"])
        self.assertFalse(m["hybrid AND {A,P}"]["attacker: both curves broken"])
        self.assertFalse(m["hybrid AND {A,P}"]["owner: lost P (has A,B,Q)"])
        self.assertTrue(m["shared curve key {B}|{P}"]["attacker: B disclosed"])
        self.assertFalse(m["two-curve OR PQ {A,B}|{P}"]["attacker: B disclosed"])
        self.assertTrue(m["two-curve OR PQ {A,B}|{P}"]
                        ["attacker: both curves broken"])
        good = m["one curve + one PQ, or both PQ"]
        self.assertFalse(good["attacker: both curves broken"])
        self.assertTrue(good["owner: lost P (has A,B,Q)"])
        self.assertFalse(good["owner: lost P, no Q (has A,B)"])

    def test_sunset_strands(self):
        stranded = sum(
            1 for pol, _ in census_policies(("A", "B", "P"))
            if sunset_spendable(pol, {"A", "B"}, True)
            and not sunset_spendable(pol, {"A", "B"}, False))
        self.assertEqual(stranded, 112)   # 128 - 2**4 policies w/o curve leaf
        pq = [frozenset({"P"})]
        self.assertTrue(sunset_spendable(pq, {"P"}, False))

class UtxoEconomics(unittest.TestCase):
    def test_population_calibration(self):
        cnt, val = population_totals()
        self.assertEqual(cnt, 10000)
        self.assertEqual(Fraction(2900, cnt), Fraction(29, 100))
        self.assertLess(Fraction(546 * 2900, val), Fraction(1, 1000))

    def test_self_fund(self):
        c, v = self_fund_share(rate=Fraction(1, 2))
        self.assertEqual(c, Fraction(49, 100))
        self.assertGreater(v, Fraction(99, 100))
        c1, _ = self_fund_share(rate=Fraction(1))
        self.assertEqual(c1, Fraction(35, 100))
        c5, v5 = self_fund_share(rate=Fraction(5))
        self.assertEqual(c5, Fraction(23, 100))
        self.assertGreater(v5, Fraction(99, 100))

    def test_consolidation_cliff(self):
        self.assertEqual(consolidation_min_inputs(Fraction(1, 2)), 2)
        self.assertEqual(consolidation_min_inputs(Fraction(2)), 2)
        self.assertEqual(consolidation_net(2, Fraction(2)), 550)
        self.assertEqual(consolidation_min_inputs(Fraction(4)), 7)
        self.assertEqual(consolidation_min_inputs(Fraction(49, 10)), 68)
        self.assertEqual(consolidation_min_inputs(Fraction(5)), 811)
        self.assertEqual(consolidation_min_inputs(Fraction(5009, 1000)), 42710)
        self.assertIsNone(consolidation_min_inputs(Fraction(546, 109)))
        self.assertIsNone(consolidation_min_inputs(Fraction(6)))

    def test_knapsack_optima(self):
        self.assertEqual(knapsack(ITEM_TYPES, 10000, "value"),
                         (1822500, 1822500, 92, 9976))
        self.assertEqual(knapsack(ITEM_TYPES, 50000, "value")[1], 9162500)
        self.assertEqual(knapsack(ITEM_TYPES, 200000, "value")[1], 24255000)
        score, val, cnt, _ = knapsack(ITEM_TYPES, 50000, "count")
        self.assertEqual((score, cnt), (877, 877))

    def test_greedy_gaps(self):
        for budget in (10000, 50000, 200000):
            opt = knapsack(ITEM_TYPES, budget, "value")[1]
            dens = greedy_select(ITEM_TYPES, budget,
                                 GREEDY_KEYS["value density"])[0]
            self.assertEqual(dens, opt)          # density greedy is optimal here
            largest = greedy_select(ITEM_TYPES, budget,
                                    GREEDY_KEYS["largest value first"])[0]
            self.assertLess(largest, opt // 2)   # whale-first wastes vbytes

    def test_replay_order_matters(self):
        asc = [Fraction(1, 2) + Fraction(i, 2) for i in range(30)]
        a = replay_fees(asc, 20000, "largest")
        d = replay_fees(asc[::-1], 20000, "largest")
        self.assertEqual(a["moved_count"], 2013)
        self.assertEqual(d["moved_count"], 3602)   # same fees, reversed
        self.assertLess(a["fees"], d["fees"] / 4)  # but far cheaper
        s = replay_fees(asc, 20000, "smallest")
        self.assertEqual(s["moved_count"], 3602)

    def test_replay_dormancy_and_willingness_ceiling(self):
        asc = [Fraction(1, 2) + Fraction(i, 2) for i in range(30)]
        r = replay_fees(asc, 100000, "smallest")
        self.assertEqual(r["moved_count"], 5755)
        # 8200 active, yet willingness (fee <= 10% of value) caps count
        self.assertLess(r["moved_count"], 8200)
        flat = replay_fees([Fraction(2)] * 30, 100000, "largest")
        self.assertEqual(flat["moved_count"], 4018)

    def test_replay_tiny_budget_starves_small(self):
        asc = [Fraction(1, 2) + Fraction(i, 2) for i in range(30)]
        big = replay_fees(asc, 5000, "largest")
        small = replay_fees(asc, 5000, "smallest")
        self.assertEqual(big["moved_count"], small["moved_count"])
        self.assertGreater(big["moved_value"], 50 * small["moved_value"])

if __name__ == "__main__":
    unittest.main()
