import csv
import statistics

LAPTOP_CSV = "results/bench_laptop_mulmod.csv"
VPS_CSV = "results/bench_vps.csv"
VPS_MULMOD_FROM = "2026-12-07T08:08"

SLOTS = [12, 6]
FACTORS = [1, 2, 5, 10]


def medians(path, since=""):
    rates = {}
    with open(path) as f:
        for row in csv.DictReader(f):
            if row["timestamp"] >= since:
                rates.setdefault(int(row["bits"]), []).append(float(row["squarings_per_sec"]))
    return {bits: statistics.median(v) for bits, v in rates.items()}


def main():
    attacker = medians(VPS_CSV, VPS_MULMOD_FROM)
    honest = medians(LAPTOP_CSV)
    rows = []
    for slot in SLOTS:
        for bits in sorted(attacker):
            for f in FACTORS:
                T = int(slot * attacker[bits] * f)
                rows.append({"slot_s": slot, "bits": bits, "factor": f, "T": T,
                             "wait_laptop_s": round(T / honest[bits], 1)})
    with open("results/analysis_T.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

    print("| Slot | Modulus | Faktor | T | Tunggu di laptop (s) |")
    print("|---|---|---|---|---|")
    for r in rows:
        print(f"| {r['slot_s']} s | {r['bits']} | {r['factor']}x | {r['T']:,} | {r['wait_laptop_s']} |")


if __name__ == "__main__":
    main()
