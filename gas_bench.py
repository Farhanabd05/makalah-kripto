import csv
import json
import os
import secrets
import subprocess
import time

from rsw import create_puzzle

FOUNDRY = os.path.expanduser("~/.foundry/bin")
RPC = "http://127.0.0.1:8545"
KEY0 = "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"
KEY1 = "0x59c6995e998f97a5a0044966f0945389dc9e86dae88c7a8412f4603b6b78690d"
ADDR1 = "0x70997970C51812dc3A010C7d01b50e0d17dc79C8"


def sh(*args, check=True):
    r = subprocess.run(args, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(r.stderr.strip())
    return r


def cast(*args, check=True):
    return sh(f"{FOUNDRY}/cast", *args, check=check)


def send(addr, sig, *params, key=KEY0):
    r = cast("send", addr, sig, *params, "--rpc-url", RPC, "--private-key", key, "--json", check=False)
    if r.returncode != 0:
        if "revert" not in (r.stderr + r.stdout).lower():
            raise RuntimeError((r.stderr + r.stdout).strip())
        return None
    return int(json.loads(r.stdout)["gasUsed"], 16)


def word(x: int) -> bytes:
    return x.to_bytes(32, "big")


def swap_plain(is_buy, amount, limit, salt: bytes) -> bytes:
    return word(int(is_buy)) + word(amount) + word(limit) + salt


def keccak(b: bytes) -> str:
    return cast("keccak", "0x" + b.hex()).stdout.strip()


def puzzle_bytes(plain: bytes, bits: int) -> bytes:
    pz = create_puzzle(plain, T=1_000, bits=bits)
    n = bits // 8
    return (int(pz.N).to_bytes(n, "big") + int(pz.a).to_bytes(n, "big") + word(pz.T)
            + int(pz.CK).to_bytes(n, "big") + pz.nonce + pz.ciphertext)


def commit_and_reveal(addr, is_buy, amount, limit, bits, key):
    salt = secrets.token_bytes(32)
    plain = swap_plain(is_buy, amount, limit, salt)
    puz = puzzle_bytes(plain, bits)
    g_commit = send(addr, "commit(bytes32,bytes)", keccak(plain), "0x" + puz.hex(), key=key)
    return salt, len(puz), g_commit


def main():
    os.chdir("contracts")
    sh(f"{FOUNDRY}/forge", "build")
    anvil = subprocess.Popen([f"{FOUNDRY}/anvil", "--silent"])
    time.sleep(2)
    try:
        def deploy():
            r = sh(f"{FOUNDRY}/forge", "create", "src/CommitRevealAMM.sol:CommitRevealAMM",
                   "--rpc-url", RPC, "--private-key", KEY0, "--broadcast", "--json")
            return json.loads(r.stdout)["deployedTo"]

        rows = []
        for bits in (1024, 2048, 3072):
            addr = deploy()
            salt, size, g_c = commit_and_reveal(addr, True, 6, 106, bits, KEY0)
            g_fake = send(addr, "reveal(bool,uint256,uint256,bytes32)", "true", "1", "999", "0x" + secrets.token_hex(32))
            g_r = send(addr, "reveal(bool,uint256,uint256,bytes32)", "true", "6", "106", "0x" + salt.hex())
            rows.append({"bits": bits, "puzzle_bytes": size, "commit_gas": g_c, "reveal_gas": g_r,
                         "fake_reveal": "revert" if g_fake is None else f"diterima ({g_fake})"})

        addr = deploy()
        plan = [(True, 6, 100, KEY1), (True, 6, 106, KEY0), (False, 6, 0, KEY1)]
        salts = [commit_and_reveal(addr, b, a, l, 2048, k)[0] for b, a, l, k in plan]
        for (b, a, l, _), s in zip(plan, salts):
            send(addr, "reveal(bool,uint256,uint256,bytes32)", str(b).lower(), str(a), str(l), "0x" + s.hex())
        profit = cast("call", addr, "balance(address)(int256)", ADDR1, "--rpc-url", RPC).stdout.strip()
        price = cast("call", addr, "price()(uint256)", "--rpc-url", RPC).stdout.strip()
    finally:
        anvil.terminate()

    os.chdir("..")
    with open("results/gas.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print("| Modulus | Ukuran puzzle (byte) | Gas commit | Gas reveal | Reveal palsu |")
    print("|---|---|---|---|---|")
    for r in rows:
        print(f"| {r['bits']} | {r['puzzle_bytes']} | {r['commit_gas']:,} | {r['reveal_gas']:,} | {r['fake_reveal']} |")
    print(f"\nUrutan beli-korban-jual: saldo penyerang {profit}, harga akhir {price} (harapan: 36, 106)")


if __name__ == "__main__":
    main()
