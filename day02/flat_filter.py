"""Remove straight stretches of stream lines that cross filled flats (Fill Sinks artefacts).
A vertex is 'flat' if it lies in a window of WIN vertices (>= MIN_LEN m long) whose vertices
all stay within TOL m of the window's chord. Natural D8 channels rarely do that."""
import numpy as np

def flat_mask(xy, win=40, tol=26.0, min_len=1000.0):
    n = len(xy); flag = np.zeros(n, bool)
    if n < win:                                   # short segment: test it as a whole
        if n < 12: return flag
        a, b = xy[0], xy[-1]; d = b - a; L = np.hypot(*d)
        if L >= 350:
            dev = np.abs(d[0] * (xy[:, 1] - a[1]) - d[1] * (xy[:, 0] - a[0])) / L
            if dev.max() < tol * 0.6: flag[:] = True
        return flag | run_mask(xy)
    for s in range(0, n - win + 1, 3):
        p = xy[s:s + win]; a, b = p[0], p[-1]
        d = b - a; L = np.hypot(*d)
        if L < min_len: continue
        dev = np.abs(d[0] * (p[:, 1] - a[1]) - d[1] * (p[:, 0] - a[0])) / L
        if dev.max() < tol: flag[s:s + win] = True
    return flag | run_mask(xy)

def run_mask(xy, min_run=15):
    """Flag runs of >= min_run identical D8 steps (perfectly straight flow across a flat)."""
    n = len(xy); flag = np.zeros(n, bool)
    if n < min_run + 1: return flag
    st = np.round(np.diff(xy, axis=0), 1)
    start = 0
    for k in range(1, len(st) + 1):
        if k == len(st) or not np.array_equal(st[k], st[start]):
            if k - start >= min_run: flag[start:k + 1] = True
            start = k
    return flag

def split_unflagged(xy, flag):
    """Return the pieces of the line made of unflagged vertices (keeping one vertex overlap)."""
    pieces, cur = [], []
    for i, f in enumerate(flag):
        if not f: cur.append(i)
        else:
            if cur: cur.append(i); pieces.append(cur); cur = []
    if cur: pieces.append(cur)
    min_piece = 10 if flag.any() else 2        # drop short leftovers between removed flat runs
    return [xy[p] for p in pieces if len(p) >= min_piece]
