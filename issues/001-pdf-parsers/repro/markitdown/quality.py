"""Shared standard-library scoring for the host and offline replay."""
import html
import re
from collections import Counter


def normalize(text):
    text = re.sub(r"</?(?:table|thead|tbody|tr|th|td|p|div|br|li)\b[^>]*>", " ", text, flags=re.I)
    text = re.sub(r"</?(?:b|em|strong|i|span|code|sub|sup|u)\b[^>]*>", "", text, flags=re.I)
    text = re.sub(r"\*\*|__|`+", "", html.unescape(text))
    return " ".join(re.sub(r"\\([&<>%_$])", r"\1", text).replace("|", " ").split())


def order_split(text):
    labels = re.findall(r"\bGroup \d+-\d+-\d+\.", normalize(text))
    counts, adjacent = Counter(labels), set(zip(labels, labels[1:]))
    def matches(page):
        wanted = [f"Group {page}-{j}-{n}." for j in range(2) for n in range(9)]
        return sum(counts[a] == counts[b] == 1 and (a, b) in adjacent for a, b in zip(wanted, wanted[1:]))
    return tuple((matches(i) + matches(i+1), 34) for i in (1, 3))


def score(text):
    flat = normalize(text)
    anchors, rows = Counter(), {}
    for i in range(1, 5):
        for j, side in enumerate(("trial", "reference")):
            for n, factor in enumerate(("cache size", "queue depth", "link speed", "disk load", "batch size",
                                        "read ratio", "block size", "retry rate", "worker count")):
                anchors.update([f"Group {i}-{j}-{n}.", f"The {side} site served {120+i*n} requests.",
                                "The sampling window includes network queue time.",
                                f"Observed overhead reached {3*i+j+n}.25 ms during peak load.",
                                f"We varied {factor} while holding demand constant.",
                                f"The {side} logs include all retry attempts."])
    for i in range(5, 10):
        for n in range(1, 51):
            key = f"R{i}-{n:02d}"
            rows[key] = f"{key} {1000*i+n} {300+n} {1000*i-300} {n*41} {round(n*i/7, 2)}"
    for i in range(10, 13):
        for j in range(4):
            anchors.update([f"{i}.{j+1}.1 Thresholds and retries", f"if 0 <= x < {i*100+j}:",
                            "Tolerance ±2.5% / 4 × 8 workers / 15°C / R&D / $125.60"])
    keys = Counter(re.findall(r"\bR[5-9]-\d{2}\b", flat))
    recall = sum(min(count, flat.count(anchor)) for anchor, count in anchors.items())
    tokens = flat.split()
    table = sum(keys[k] == 1 and " ".join(tokens[n:n+6]) == rows[k]
                for n, k in enumerate(tokens) if k in rows)
    split = order_split(text)
    dims = {"recall": (recall + len(keys.keys() & rows.keys()), sum(anchors.values()) + len(rows)),
            "order": tuple(map(sum, zip(*split))), "table": (table, len(rows))}
    passed, total = map(sum, zip(*dims.values()))
    return dict(pass_rate=passed / total, checks_passed=passed, checks_total=total, dimensions=dims,
                breakdown=dict(zip(("column", "interleaved"), split)))
