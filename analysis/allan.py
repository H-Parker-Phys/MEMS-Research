"""Overlapping Allan deviation that copes with missing samples.

Average the signal over windows of length tau, and ask how much one window's average differs from the
next one's:
    sigma^2(tau) = 1/2 <(mean of window k+1  -  mean of window k)^2>
White noise averages away (slope -1/2 on a log-log plot), a random walk grows (slope +1/2), and the flat
part in between is the best bias stability the sensor can give.

  python analysis/allan.py      runs the sanity checks at the bottom
"""
import numpy as np


def adev(y, rate_hz, taus_s, min_filled=0.9):
    """y: evenly spaced samples, NaN where missing (1-D, or N x channels).
    Returns tau, sigma, and the number of independent window pairs (for error bars).
    A window counts only if at least min_filled of its samples are present."""
    y = np.asarray(y, float)
    y = y[:, None] if y.ndim == 1 else y
    good = np.isfinite(y).all(axis=1)
    y = y - y[good].mean(0)                       # first remove the mean (gravity, zero offset), ...
    y = np.where(good[:, None], y, 0.0)           # ... then fill gaps with zero, so a gap adds nothing
    total = np.vstack([np.zeros(y.shape[1]), np.cumsum(y, axis=0)])
    count = np.r_[0, np.cumsum(good)]
    tau, sigma, pairs = [], [], []
    for m in np.unique(np.round(np.asarray(taus_s) * rate_hz).astype(int)):
        if m < 1 or 2 * m > len(y):
            continue
        n = count[m:] - count[:-m]
        mean = (total[m:] - total[:-m]) / np.maximum(n, 1)[:, None]
        full = n >= min_filled * m
        use = full[m:] & full[:-m]
        if not use.any():
            continue
        d = (mean[m:] - mean[:-m])[use]
        tau.append(m / rate_hz)
        sigma.append(np.sqrt(0.5 * np.mean(d ** 2, axis=0)))
        pairs.append(max(use.sum() / m, 1))
    return np.array(tau), np.array(sigma), np.array(pairs)


def check():
    # 1. The published 1000-point test set (NIST SP 1065, section 12.4).
    x, y = 1234567890, []
    for _ in range(1000):
        y.append(x / 2147483647)
        x = 16807 * x % 2147483647
    _, s, _ = adev(y, 1.0, [1, 10, 100])
    want = np.array([2.922319e-1, 9.159953e-2, 3.241343e-2])
    print("NIST test set    got", s[:, 0], " published", want)
    assert np.allclose(s[:, 0], want, rtol=1e-5)

    # 2. White noise of density N must give N / sqrt(tau); 3. a random walk K must give K sqrt(tau / 3).
    rng, rate, n = np.random.default_rng(1), 200.0, 4_000_000
    N, K = 0.005, 0.002
    white = N * np.sqrt(rate) * rng.standard_normal(n)
    walk = np.cumsum(K / np.sqrt(rate) * rng.standard_normal(n))
    taus = np.array([0.1, 1, 10, 100])
    _, s, p = adev(white, rate, taus)
    print("white noise      got/expected", (s[:, 0] / (N / np.sqrt(taus))).round(3))
    assert np.allclose(s[:, 0], N / np.sqrt(taus), rtol=0.1)
    _, s, _ = adev(walk, rate, taus)
    print("random walk      got/expected", (s[:, 0] / (K * np.sqrt(taus / 3))).round(3))
    assert np.allclose(s[:, 0], K * np.sqrt(taus / 3), rtol=0.15)

    # 4. Gaps like the real ones (0.1 % of samples missing, up to 7 s at a time) must not change the answer.
    # The constant 1e6 stands for gravity in ug: filling gaps before removing the mean would show up here.
    holes = white + walk + 1e6
    _, s0, _ = adev(holes, rate, taus)
    for a in rng.integers(0, n - 1400, 6):
        holes[a:a + rng.integers(60, 1400)] = np.nan
    _, s1, _ = adev(holes, rate, taus)
    print("with gaps        ratio to no gaps", (s1[:, 0] / s0[:, 0]).round(4), f"({np.isnan(holes).mean():.2%} missing)")
    assert np.allclose(s1, s0, rtol=0.02)
    print("all checks passed")


if __name__ == "__main__":
    check()
