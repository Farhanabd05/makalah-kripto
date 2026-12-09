import argparse
import hashlib
import json
import secrets
from dataclasses import dataclass, field

from rsw import create_puzzle, solve_puzzle

V_A_2048 = 1_179_434


@dataclass
class Swap:
    owner: str
    side: str
    amount: int
    limit: int
    salt: str = field(default_factory=lambda: secrets.token_hex(32))


class Pool:
    def __init__(self, price=100):
        self.price = price
        self.balance = {}

    def execute(self, sw: Swap) -> bool:
        if sw.side == "buy":
            if self.price > sw.limit:
                return False
            cost = sum(range(self.price, self.price + sw.amount))
            self.price += sw.amount
            self.balance[sw.owner] = self.balance.get(sw.owner, 0) - cost
        else:
            if self.price - 1 < sw.limit:
                return False
            gain = sum(range(self.price - sw.amount, self.price))
            self.price -= sw.amount
            self.balance[sw.owner] = self.balance.get(sw.owner, 0) + gain
        return True


def commitment(sw: Swap) -> str:
    return hashlib.sha256(json.dumps(sw.__dict__, sort_keys=True).encode()).hexdigest()


def execute_block(pool: Pool, commits: list[str], reveals: dict[str, Swap]) -> list[str]:
    log = []
    for c in commits:
        sw = reveals.get(c)
        if sw is None:
            log.append("belum dibuka")
        elif commitment(sw) != c:
            log.append("ditolak: hash")
        elif pool.execute(sw):
            log.append("ok")
        else:
            log.append("batal: harga")
    return log


def run_case(T: int, f: int, slot_s: float, delay_slots: int, v_a: float = V_A_2048):
    victim = Swap("korban", "buy", 6, 106)
    pool = Pool()
    solve_time = T / (v_a * f)
    window = delay_slots * slot_s
    commits, reveals = [], {}

    if solve_time <= window:
        k = victim.limit - pool.price
        front = Swap("penyerang", "buy", k, pool.price)
        back = Swap("penyerang", "sell", k, 0)
        order = [front, victim, back]
    else:
        order = [victim]

    for sw in order:
        c = commitment(sw)
        commits.append(c)
        reveals[c] = sw

    log = execute_block(pool, commits, reveals)
    baseline = -sum(range(100, 100 + victim.amount))
    return {
        "T": T, "f": f, "slot_s": slot_s, "delay_slots": delay_slots,
        "solve_s": round(solve_time, 2), "window_s": window,
        "sandwich": solve_time <= window,
        "attacker_profit": pool.balance.get("penyerang", 0),
        "victim_loss": baseline - pool.balance.get("korban", 0),
        "log": log,
    }


def demo_end_to_end():
    victim = Swap("korban", "buy", 6, 106)
    msg = json.dumps(victim.__dict__, sort_keys=True).encode()
    c = commitment(victim)
    pz = create_puzzle(msg, T=50_000, bits=2048)
    opened = Swap(**json.loads(solve_puzzle(pz)))
    pool = Pool()
    print("demo jujur      :", execute_block(pool, [c], {c: opened}))
    fake = Swap("korban", "buy", 1, 999)
    print("demo pembuka curang:", execute_block(Pool(), [c], {c: fake}))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()
    if args.demo:
        demo_end_to_end()
        return
    slot, f = 12, 2
    t_min = int(slot * V_A_2048 * f)
    print("| T | delay (slot) | waktu buka penyerang (s) | jendela (s) | sandwich | untung penyerang | rugi korban |")
    print("|---|---|---|---|---|---|---|")
    for mult in [0.5, 1.0, 1.1, 2.0, 3.1]:
        for delay in [1, 2, 3]:
            r = run_case(int(t_min * mult), f, slot, delay)
            print(f"| {mult}x T_min | {delay} | {r['solve_s']} | {r['window_s']} | {r['sandwich']} | {r['attacker_profit']} | {r['victim_loss']} |")

if __name__ == "__main__":
    main()
