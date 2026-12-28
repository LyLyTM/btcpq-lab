"""Exact toy models for Bitcoin post-quantum migration conditions.

Two independent models, standard library only, exact arithmetic
(Fraction / int) everywhere:

1. Leaf-policy census.  Credentials are atoms: A and B are two curve
   keys, P is the sole post-quantum credential, Q an optional second
   PQ / recovery credential.  A policy is a set of leaves; a leaf is a
   non-empty set of credentials that must all sign.  Whoever knows a
   superset of some leaf can spend.  We census every policy over
   {A,B,P} (2**7 = 128) and over {A,B,P,Q} (2**15 = 32768).

2. UTXO migration economics on a synthetic population calibrated to
   two numbers from the motivating abstract (29% of outputs are
   exactly 546 satoshis; 18% dormancy): self-funding a later PQ
   spend, dust consolidation thresholds, exact knapsack selection
   under a vbyte budget, and a day-by-day fee replay where the order
   of the fee series matters.
"""
from fractions import Fraction
from itertools import combinations

DUST = 546
MIGRATE_VB = 109          # vbytes per migrated input (abstract)
PQ_SPEND_VB = 2136        # vbytes of a later PQ spend (abstract)
DORMANCY = Fraction(18, 100)

# ---------------------------------------------------------------- leaves

def all_leaves(atoms):
    return [frozenset(c) for r in range(1, len(atoms) + 1)
            for c in combinations(atoms, r)]

def can_spend(policy, known):
    """True iff some leaf is a subset of the known credentials."""
    known = frozenset(known)
    return any(leaf <= known for leaf in policy)

def policy_properties(policy, atoms):
    """Security / continued-access properties of one policy."""
    atoms = frozenset(atoms)
    props = {
        # attacker who breaks both curves still cannot spend
        "resist_joint_curve": not can_spend(policy, {"A", "B"}),
        # attacker who breaks both PQ credentials still cannot spend
        "resist_joint_pq": not can_spend(policy, {"P", "Q"} & atoms),
        "resist_any_single": all(not can_spend(policy, {x}) for x in atoms),
        # owner who lost the sole PQ credential can still spend
        "survive_loss_P": can_spend(policy, atoms - {"P"}),
        "survive_loss_Q": can_spend(policy, atoms - {"Q"}),
        # owner who lost both curve keys can still spend
        "survive_loss_curves": can_spend(policy, atoms - {"A", "B"}),
        "survive_loss_A": can_spend(policy, atoms - {"A"}),
        "owner_full": can_spend(policy, atoms),
    }
    return props

def census_policies(atoms):
    """Yield (policy, properties) for every policy over `atoms`."""
    leaves = all_leaves(atoms)
    for mask in range(1 << len(leaves)):
        policy = [leaves[i] for i in range(len(leaves)) if mask >> i & 1]
        yield policy, policy_properties(policy, atoms)

def count_satisfying(atoms, required):
    return sum(1 for _, props in census_policies(atoms)
               if all(props[k] for k in required))

def minimal_solutions(atoms, required):
    """Solutions with the fewest leaves: (count_total, min_leaves, examples)."""
    sols = [pol for pol, props in census_policies(atoms)
            if all(props[k] for k in required)]
    if not sols:
        return 0, None, []
    m = min(len(s) for s in sols)
    return len(sols), m, [s for s in sols if len(s) == m]

def is_antichain(policy):
    """No leaf contains another (no redundant leaf)."""
    return all(not (a < b) for a in policy for b in policy if a is not b)

NAMED_POLICIES = {
    "curve-only {A}": [{"A"}],
    "PQ-only {P}": [{"P"}],
    "hybrid OR {A}|{P}": [{"A"}, {"P"}],
    "hybrid AND {A,P}": [{"A", "P"}],
    "two-curve OR PQ {A,B}|{P}": [{"A", "B"}, {"P"}],
    "shared curve key {B}|{P}": [{"B"}, {"P"}],
    "curve+PQ {A,P}|{B,P}": [{"A", "P"}, {"B", "P"}],
    "one curve + one PQ, or both PQ": [
        {"A", "P"}, {"A", "Q"}, {"B", "P"}, {"B", "Q"}, {"P", "Q"}],
}

SCENARIOS = {
    "attacker: A disclosed": {"A"},
    "attacker: B disclosed": {"B"},
    "attacker: both curves broken": {"A", "B"},
    "attacker: P broken": {"P"},
    "owner: lost P (has A,B,Q)": {"A", "B", "Q"},
    "owner: lost P, no Q (has A,B)": {"A", "B"},
    "owner: lost curves (has P,Q)": {"P", "Q"},
    "owner: full set": {"A", "B", "P", "Q"},
}

def capability_matrix():
    return {name: {scen: can_spend([frozenset(l) for l in pol], known)
                   for scen, known in SCENARIOS.items()}
            for name, pol in NAMED_POLICIES.items()}

def sunset_spendable(policy, known, curve_leaves_valid):
    """After a curve sunset, leaves mentioning a curve key stop working."""
    known = frozenset(known)
    for leaf in policy:
        if leaf <= known and (curve_leaves_valid or not (leaf & {"A", "B"})):
            return True
    return False

# ---------------------------------------------------------------- UTXOs

# Synthetic population: (value_sats, count).  29% exactly 546 sats and
# a long right tail, matching the two calibration numbers we use.
POPULATION = [(546, 2900), (800, 1200), (1200, 1000), (2500, 1400),
              (6000, 1200), (20000, 1000), (100000, 700),
              (1000000, 400), (10000000, 200)]

def population_totals(pop=POPULATION):
    return (sum(c for _, c in pop), sum(v * c for v, c in pop))

def self_fund_share(vb=PQ_SPEND_VB, rate=Fraction(1, 2), pop=POPULATION,
                    keep_dust=True):
    """Share of outputs (and of value) that can pay a `vb`-vbyte spend
    at `rate` sat/vB and still leave a non-dust output."""
    fee = vb * rate
    need = fee + (DUST if keep_dust else 0)
    cnt = sum(c for v, c in pop if v >= need)
    val = sum(v * c for v, c in pop if v >= need)
    tot_c, tot_v = population_totals(pop)
    return Fraction(cnt, tot_c), Fraction(val, tot_v)

def consolidation_min_inputs(rate, value=DUST, input_vb=MIGRATE_VB,
                             overhead_vb=53):
    """Smallest k so k dust inputs consolidated into one output leave
    >= DUST after fees, or None if the per-input margin is <= 0 and
    overhead can never be amortised.  Tx size = overhead + k*input_vb
    (53 = 10 vB header/version + 43 vB output, toy numbers)."""
    margin = value - rate * input_vb          # per input, exact
    if margin <= 0:
        return None
    # k*value - rate*(overhead + k*input_vb) >= DUST
    # k*margin >= DUST + rate*overhead
    need = Fraction(DUST) + rate * overhead_vb
    k = -(-need // margin)                     # ceil for Fractions
    return int(k)

def consolidation_net(k, rate, value=DUST, input_vb=MIGRATE_VB,
                      overhead_vb=53):
    return k * value - rate * (overhead_vb + k * input_vb)

# Exact bounded knapsack: items are (value, vbytes, count) types.
ITEM_TYPES = [(546, 148, 1500), (546, 68, 1400), (800, 109, 1200),
              (2500, 57, 1400), (20000, 109, 1000), (100000, 2136, 100)]

def knapsack(types, budget_vb, objective="value"):
    """Exact optimum by DP over vbytes with binary splitting.
    Returns (score, total_value, total_count, vbytes_used)."""
    dp = {0: (0, 0, 0)}
    for value, vb, count in types:
        k = 1
        while count > 0:
            take = min(k, count)
            count -= take
            k *= 2
            w = vb * take
            gain = value * take if objective == "value" else take
            for used, (score, val, cnt) in list(dp.items()):
                nu = used + w
                if nu <= budget_vb:
                    cand = (score + gain, val + value * take, cnt + take)
                    if nu not in dp or cand > dp[nu]:
                        dp[nu] = cand
    used = max(dp, key=lambda u: dp[u])
    score, val, cnt = dp[used]
    return score, val, cnt, used

def greedy_select(types, budget_vb, key):
    cap, val, cnt = budget_vb, 0, 0
    for value, vb, count in sorted(types, key=key):
        take = min(count, cap // vb)
        cap -= take * vb
        val += take * value
        cnt += take
    return val, cnt, budget_vb - cap

GREEDY_KEYS = {
    "value density": lambda t: -Fraction(t[0], t[1]),
    "largest value first": lambda t: -t[0],
    "smallest vbytes first": lambda t: t[1],
    "smallest value first": lambda t: t[0],
}

def replay_fees(rates, daily_vb, strategy="largest",
                willing=Fraction(1, 10), dormancy=DORMANCY,
                pop=POPULATION):
    """Day-by-day migration replay.  Each day up to `daily_vb` vbytes
    of migration inputs (109 vB each) may move; an active output moves
    only if the fee leaves a non-dust output and is at most `willing`
    of its value.  Dormant outputs (floor per bucket) never move.
    Returns dict with moved count/value, fees paid, last moving day."""
    pool = []
    for value, count in pop:
        pool += [value] * (count - int(count * dormancy))
    pool.sort(reverse=(strategy == "largest"))
    moved_c = moved_v = 0
    fees = Fraction(0)
    last_day = 0
    for day, rate in enumerate(rates, start=1):
        cap = daily_vb
        fee = MIGRATE_VB * rate
        rest, moved_today = [], 0
        for v in pool:
            if cap >= MIGRATE_VB and v - fee >= DUST and fee <= willing * v:
                cap -= MIGRATE_VB
                moved_c += 1
                moved_v += v
                fees += fee
                moved_today += 1
            else:
                rest.append(v)
        pool = rest
        if moved_today:
            last_day = day
    return {"moved_count": moved_c, "moved_value": moved_v,
            "fees": fees, "last_day": last_day, "remaining": len(pool)}
