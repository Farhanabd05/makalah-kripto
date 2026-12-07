import argparse
import csv
import os
import platform
import socket
import statistics
import sys
import time
from datetime import datetime, timezone

import gmpy2

import rsw

FIELDS = ["timestamp", "host", "cpu", "gmp", "bits", "T", "rep",
          "seconds", "squarings_per_sec", "load1_before", "load1_after"]


def cpu_model() -> str:
    try:
        with open("/proc/cpuinfo") as f:
            for line in f:
                if line.startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or "unknown"


def cmd_bench(args):
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    new_file = not os.path.exists(args.out)
    host, cpu, gmp = socket.gethostname(), cpu_model(), gmpy2.mp_version()
    with open(args.out, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            w.writeheader()
        for bits in args.bits:
            N, _, _ = rsw.generate_modulus(bits)
            a = gmpy2.mpz(2)
            rates = []
            for rep in range(1, args.reps + 1):
                load_before = os.getloadavg()[0]
                t0 = time.perf_counter()
                rsw.sequential_squaring(a, args.T, N)
                dt = time.perf_counter() - t0
                load_after = os.getloadavg()[0]
                rate = args.T / dt
                rates.append(rate)
                w.writerow({
                    "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "host": host, "cpu": cpu, "gmp": gmp, "bits": bits, "T": args.T,
                    "rep": rep, "seconds": f"{dt:.6f}", "squarings_per_sec": f"{rate:.0f}",
                    "load1_before": f"{load_before:.2f}", "load1_after": f"{load_after:.2f}",
                })
                f.flush()
                print(f"{bits} bit  rep {rep}/{args.reps}  {dt:.3f} s  {rate:,.0f} sq/s  "
                      f"load {load_before:.2f}->{load_after:.2f}")
            print(f"{bits} bit  median {statistics.median(rates):,.0f} sq/s\n")
    print(f"hasil ditambahkan ke {args.out}")


def cmd_demo(args):
    msg = args.message.encode()
    t0 = time.perf_counter()
    pz = rsw.create_puzzle(msg, args.T, args.bits)
    t1 = time.perf_counter()
    out = rsw.solve_puzzle(pz)
    t2 = time.perf_counter()
    print(f"T={args.T}  bits={args.bits}")
    print(f"buat puzzle : {t1 - t0:.3f} s")
    print(f"buka puzzle : {t2 - t1:.3f} s")
    print(f"pesan kembali: {out.decode()}")
    if out != msg:
        sys.exit("GAGAL: pesan hasil buka tidak sama dengan pesan asli")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("bench", help="ukur squaring per detik")
    b.add_argument("--bits", type=int, nargs="+", default=[1024, 2048, 3072])
    b.add_argument("--T", type=int, default=1_000_000, help="squaring per pengulangan")
    b.add_argument("--reps", type=int, default=5)
    b.add_argument("--out", default="results/bench.csv")
    b.set_defaults(func=cmd_bench)

    d = sub.add_parser("demo", help="buat lalu buka satu puzzle")
    d.add_argument("--message", default='{"swap":"ETH->X","amount":1,"max_price":106}')
    d.add_argument("--T", type=int, default=100_000)
    d.add_argument("--bits", type=int, default=2048)
    d.set_defaults(func=cmd_demo)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
