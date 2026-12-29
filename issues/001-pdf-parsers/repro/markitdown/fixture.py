from pathlib import Path
import sys
from reportlab.pdfgen.canvas import Canvas


def generate(path):
    c = Canvas(str(path), pagesize=(612, 792), invariant=1)
    c.setTitle("Field notes on storage latency")
    for i in range(1, 13):
        c.setFont("Helvetica-Bold", 16)
        c.drawString(36, 748, f"{i}. Storage latency / regional observations")
        if i <= 4:
            blocks = []
            for j, x in enumerate((36, 321)):
                c.setFont("Helvetica-Bold", 12)
                c.drawString(x, 712, ["Methods and sampling", "Findings and limitations"][j])
                y, side = 690, ("trial", "reference")[j]
                for n, factor in enumerate(("cache size", "queue depth", "link speed", "disk load", "batch size",
                                            "read ratio", "block size", "retry rate", "worker count")):
                    lines = [f"Group {i}-{j}-{n}. The {side} site served {120+i*n} requests.",
                             "The sampling window includes network queue time.",
                             f"Observed overhead reached {3*i+j+n}.25 ms during peak load.",
                             f"We varied {factor} while holding demand constant.",
                             f"The {side} logs include all retry attempts."]
                    if n in range(j * 2, 8 + j * 2, 2):
                        lines.append("Idle periods were excluded from the final estimate.")
                    blocks.append((n, x, y, lines))
                    y -= len(lines) * 12 + 6
            c.setFont("Times-Roman", 10)
            for n, x, y, lines in (blocks if i <= 2 else sorted(blocks)):
                for k, line in enumerate(lines):
                    c.drawString(x, y - 12*k, line)
        elif i <= 9:
            for k in range(7):
                c.line(36 + k * 90, 716, 36 + k * 90, 104)
            for n in range(52):
                c.line(36, 716 - n * 12, 576, 716 - n * 12)
            for n in range(51):
                c.setFont("Helvetica" if n else "Helvetica-Bold", 8)
                for k, v in enumerate(
                    ["Site", "Revenue", "Cost", "Margin", "Orders", "P95 (ms)"]
                    if n == 0
                    else [f"R{i}-{n:02d}", 1000 * i + n, 300 + n, 1000 * i - 300, n * 41, round(n * i / 7, 2)]
                ):
                    c.drawString(40 + k * 90, 707 - 12 * n, str(v))
        else:
            for j in range(4):
                y = 705 - j * 155
                c.setFont("Helvetica-Bold", 13)
                c.drawString(36, y, f"{i}.{j + 1} Queue analysis")
                c.setFont("Helvetica-Bold", 11)
                c.drawString(42, y - 21, f"{i}.{j + 1}.1 Thresholds and retries")
                c.setFont("Courier", 10)
                code = ["def sample(rows):", "    for x in rows:", f"        if 0 <= x < {i*100+j}:",
                        "            yield (x ** 2) % 31", "print(sum(sample([3, 9, 27])))"]
                for n, t in enumerate(code):
                    c.drawString(54, y - 40 - n * 14, t)
                c.setFont("Helvetica", 11)
                c.drawString(42, y - 120, "Tolerance ±2.5%   /   4 × 8 workers   /   15°C   /   R&D   /   $125.60")
        c.setFont("Helvetica", 9)
        c.drawString(36, 28, f"RunTheRepo    /    Offline benchmark fixture                                            Page {i} of 12")
        c.showPage()
    c.save()


if __name__ == "__main__":
    generate(Path(sys.argv[1] if len(sys.argv) > 1 else "report.pdf"))
