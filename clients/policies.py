"""Retry delay begins after an unsuccessful operation, not at SYN transmission."""
FIXED = {"f250": .25,"f500": .5,"f1":1.,"f2":2.}
POLICIES = [*FIXED,"step","exp","cap","jitter","adaptive"]

def delay(policy, failures, rng):
    if policy in FIXED:
        return FIXED[policy]
    if policy == "step":
        return 2 if failures == 1 else 6
    if policy == "adaptive":
        limit = min(2., .25 * 2**min(3,failures-1))
        return rng.uniform(limit/2, limit)
    exp = 2.**min(failures-1,20)
    if policy == "exp":
        return exp
    if policy == "cap":
        return min(4.,exp)
    if policy == "jitter":
        return rng.uniform(0,min(4.,exp))
    raise ValueError(policy)
