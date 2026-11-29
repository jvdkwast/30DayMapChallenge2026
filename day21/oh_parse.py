import re

DAYS = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]
WD = r"(?:Mo|Tu|We|Th|Fr|Sa|Su|PH|SH)(?:\[[^\]]*\])?(?:\s*-\s*(?:Mo|Tu|We|Th|Fr|Sa|Su)(?:\[[^\]]*\])?)?"
SEL = re.compile(rf"^\s*({WD}(?:\s*,\s*{WD})*)(?=\s|$|:)")
MONTHS = re.compile(r"^\s*(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec|\d{4}|week|easter)\b", re.I)
TIME = re.compile(r"\d{1,2}:\d{2}")


def _days(selector):
    """-> (set of weekday indices, True if Sunday is only some Sundays e.g. Su[1])"""
    days, partial = set(), False
    for tok in re.findall(WD, selector):
        if tok.startswith(("PH", "SH")):
            continue
        m = re.match(r"(Mo|Tu|We|Th|Fr|Sa|Su)(\[[^\]]*\])?(?:\s*-\s*(Mo|Tu|We|Th|Fr|Sa|Su)(\[[^\]]*\])?)?", tok)
        if not m:
            continue
        a, ra, b = DAYS.index(m.group(1)), m.group(2), m.group(3)
        if b is None:
            if ra and a == 6:
                partial = True
            else:
                days.add(a)
        else:
            e = DAYS.index(b)
            i = a
            while True:
                days.add(i)
                if i == e:
                    break
                i = (i + 1) % 7
    return days, partial


def sunday_status(oh):
    """'open' (every Sunday), 'some' (some Sundays, e.g. koopzondag Su[1] or Dec Su),
    'closed', or None when the value can't be read."""
    if not oh:
        return None
    oh = re.sub(r'"[^"]*"', "", oh).strip()           # drop comments
    if not oh:
        return None
    if oh.replace(" ", "") in ("24/7",):
        return "open"
    state = [None] * 7
    some = False
    rules = []
    for part in re.split(r";|\|\|", oh):
        rules += re.split(r"(?<=\d)\s*,\s*(?=(?:Mo|Tu|We|Th|Fr|Sa|Su|PH)\b)", part)
    parsed_any = False
    for r in rules:
        r = r.strip()
        if not r:
            continue
        closed = bool(re.search(r"\b(off|closed)\b", r, re.I))
        if MONTHS.match(r):                       # seasonal / date exception
            if re.search(r"\bSu\b", r) and not closed:
                some = True
            parsed_any = True
            continue
        m = SEL.match(r)
        if m:
            days, partial = _days(m.group(1))
            rest = r[m.end():]
        elif TIME.match(r) or r.startswith("24/7"):
            days, partial, rest = set(range(7)), False, r
        else:
            continue
        opened = (not closed) and (bool(TIME.search(rest)) or "24/7" in rest or rest.strip() == "")
        if partial and opened:
            some = True
        if not days:
            parsed_any = parsed_any or partial
            continue
        parsed_any = True
        for d in days:
            state[d] = "open" if opened else "closed"
    if not parsed_any:
        return None
    if state[6] == "open":
        return "open"
    return "some" if some else "closed"


if __name__ == "__main__":
    tests = {
        "Mo-Sa 09:00-18:00": "closed",
        "Mo-Fr 09:00-18:00; Sa 09:00-17:00; Su 12:00-17:00": "open",
        "Mo-Su 08:00-22:00": "open",
        "24/7": "open",
        "Mo-Sa 08:00-20:00; Su off": "closed",
        "Mo-Sa 09:00-18:00; Su[1] 12:00-17:00": "some",
        "Mo-Sa 09:00-18:00; Dec Su 12:00-17:00": "some",
        "Tu-Fr 10:00-18:00, Sa 10:00-17:00": "closed",
        "Mo 13:00-18:00, Tu-Sa 09:30-18:00, Su 12:00-17:00": "open",
        "08:00-20:00": "open",
        "Fr-Mo 10:00-17:00": "open",
        "Mo-Fr 09:00-17:30; Sa 10:00-17:00; Su,PH off": "closed",
        "Mo-Sa 09:00-18:00; Su 12:00-17:00 \"koopzondag\"": "open",
        "by appointment": None,
        "Mo-Fr 08:00-12:00,13:00-17:00": "closed",
        "Mo-Su 09:00-21:00; Su off": "closed",
        "Su[1,-1] 12:00-17:00; Mo-Sa 09:00-18:00": "some",
    }
    bad = 0
    for k, v in tests.items():
        got = sunday_status(k)
        if got != v:
            bad += 1
            print("FAIL", k, "->", got, "expected", v)
    print("failures:", bad, "of", len(tests))
