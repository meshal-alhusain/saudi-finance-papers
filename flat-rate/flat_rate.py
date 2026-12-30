"""Cost of flat-rate instalment financing. Self-check and tables: python flat_rate.py"""
import csv
from scipy.optimize import brentq


def payment(principal, flat, n):
    return principal * (1 + flat * n / 12) / n


def monthly_rate(principal, flat, n, fee=0.0):
    """Internal monthly rate when `fee` is deducted from the amount received."""
    if principal <= 0 or n < 1 or flat < 0 or not 0 <= fee < principal:
        raise ValueError("need principal > 0, n >= 1, flat >= 0, 0 <= fee < principal")
    m, received = payment(principal, flat, n), principal - fee
    if m * n <= received * (1 + 1e-12):
        return 0.0
    return brentq(lambda i: m * (1 - (1 + i) ** -n) / i - received, 1e-9, 10, xtol=1e-14)


def nominal(*a, **k):
    return 12 * monthly_rate(*a, **k)


def effective(*a, **k):
    return (1 + monthly_rate(*a, **k)) ** 12 - 1


def simple_rule(flat, n):
    """Pencil estimate of the nominal rate: interest over average balance."""
    return 2 * n * flat / (n + 1)


def fee_cap(principal, share, maximum):
    return min(principal * share, maximum)


def check():
    # Independent check: amortise the balance month by month and finish at zero.
    for flat in (.01, .03, .08):
        for n in (6, 24, 60, 120):
            for fee in (0, 500):
                i, b = monthly_rate(1e5, flat, n, fee), 1e5 - fee
                for _ in range(n):
                    b = b * (1 + i) - payment(1e5, flat, n)
                assert abs(b) < 1e-3, (flat, n, fee, b)
    assert round(nominal(1e5, .03, 60) * 100, 2) == 5.64
    assert round(nominal(1e5, .03, 60, 1000) * 100, 2) == 6.06


if __name__ == "__main__":
    check()
    terms, flats = (6, 12, 24, 36, 48, 60, 84, 120, 240, 300), (.01, .02, .03, .04, .05, .06, .08)
    with open("rates.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow("flat months nominal effective simple_rule".split())
        for r in flats:
            for n in terms:
                w.writerow([r, n, *(round(x, 6) for x in (nominal(1, r, n), effective(1, r, n), simple_rule(r, n)))])
    for name, fn in (("nominal", nominal), ("effective", effective)):
        print(name, *[f"{n:>6}" for n in terms])
        for r in flats:
            print(f"{r:.0%}     ", *[f"{fn(1, r, n)*100:6.2f}" for n in terms])
    print("term where nominal/flat peaks:")
    for r in flats:
        n = max(range(2, 361), key=lambda n: nominal(1, r, n))
        print(f"{r:.0%} n={n} ratio={nominal(1, r, n)/r:.3f}")
    print("fees at 3% flat: size, months, no fee, 0.5%/2500, 1%/5000 (effective %)")
    for p in (5e3, 2e4, 1e5, 5e5, 1e6):
        for n in (12, 60):
            print(int(p), n, *[f"{effective(p, .03, n, x)*100:.2f}" for x in (0, fee_cap(p, .005, 2500), fee_cap(p, .01, 5000))])
    # Same cost, different quotes: which flat rate gives a 6% effective cost?
    print("flat quote for a 6% effective cost:", *[f"{n}m={brentq(lambda r: effective(1, r, n)-.06, .001, .2)*100:.2f}%" for n in terms])
    errs = [(simple_rule(r, n) - nominal(1, r, n)) * 100 for r in flats for n in terms if n <= 60 and r <= .05]
    print("simple rule error, flat<=5%, n<=60: max", round(max(errs), 2), "min", round(min(errs), 2))
