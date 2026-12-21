"""Select physical time intervals in saved streams."""


def _window(t, start, end):
    lo = t[0] if start is None else float(start)
    hi = t[-1] if end is None else float(end)
    if not t[0] <= lo < hi <= t[-1]:
        raise ValueError("Choose an increasing interval within the saved physical times")
    return (t >= lo) & (t <= hi)
