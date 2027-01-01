import numpy as np


def matched_winners(loss):
    """Minimum among separate XYZ only, using unrounded expected losses."""
    loss = np.asarray(loss)
    if loss.shape != (3, 6) or not np.isfinite(loss).all():
        raise ValueError("Invalid matched scores")
    return tuple("".join(m for m, x in zip("XYZ", row) if abs(x-row.min()) < 1e-12)
                 for row in loss[:, 3:])


def aggregate(x, g):
    count = np.zeros((max(g)+1, x.shape[1]))
    sums = np.zeros((*count.shape, x.shape[2]))
    if not np.all(np.isfinite(x) == np.isfinite(x[:, :, :1])):
        raise ValueError("unpaired")
    np.add.at(sums, g, np.nan_to_num(x))
    np.add.at(count, g, np.isfinite(x[:, :, 0]))
    return sums, count


def weights(rho, prevalence=.1, penalty=5, incorrect=.5):
    return np.array([1-prevalence, (1-prevalence)*rho,
                     prevalence*penalty*incorrect, prevalence*penalty*(1-incorrect)])


def leave_out(sums, count, w):
    # Train on remaining sources, then standardize held-out losses across questions.
    den = count.sum(0)-count
    if np.any(den <= 0):
        raise ValueError("stratum absent from training")
    train = w @ ((sums.sum(0)-sums)/den[:, :, None])
    best = np.isclose(train, train.min(1, keepdims=True), atol=1e-12, rtol=0)
    mix = best/best.sum(1, keepdims=True)
    cv = w @ (np.einsum("gi,gki->k", mix, sums)/count.sum(0))
    return mix.sum(0), cv


def envelope(rates, upper=5):
    intercept = weights(0) @ rates
    slope = (weights(1)-weights(0)) @ rates
    cuts = {0., float(upper)}
    for i, a in enumerate(slope):
        for j, b in enumerate(slope[:i]):
            if abs(a-b) > 1e-12:
                r = (intercept[j]-intercept[i])/(a-b)
                if 0 < r < upper:
                    cuts.add(float(r))
    result = []
    for l, h in zip(sorted(cuts), sorted(cuts)[1:]):
        y = intercept+slope*(l+h)/2
        winners = tuple(np.flatnonzero(abs(y-y.min()) < 1e-12).tolist())
        if result and result[-1][1] == winners:
            continue
        result.append((round(l, 6), winners))
    return result
