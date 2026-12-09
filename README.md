# Kalibrasi Time-Lock Puzzle RSW terhadap Durasi Slot Ethereum

Repositori ini berisi kode dan data untuk makalah IF4020 Kriptografi "Kalibrasi *Time-Lock Puzzle* RSW terhadap Durasi Slot Ethereum untuk Mitigasi *Sandwich Attack* pada *Decentralized Exchange*".

## Kebutuhan

- Linux atau WSL2
- Python 3.11 atau lebih baru
- [Foundry](https://getfoundry.sh) di `~/.foundry/bin`, hanya untuk `gas_bench.py`

## Instalasi

```bash
git clone https://github.com/Farhanabd05/makalah-kripto.git
cd makalah-kripto
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Pasang Foundry jika ingin menjalankan uji gas.

```bash
curl -L https://foundry.paradigm.xyz | bash
~/.foundry/bin/foundryup
```

## Cara Menjalankan

Buat dan buka satu puzzle:

```bash
python cli.py demo --T 100000 --bits 2048
```

Ukur kecepatan squaring. Hasilnya ditambahkan ke `results/bench.csv`.

```bash
python cli.py bench --bits 1024 2048 3072 --T 1000000 --reps 5
```

Hitung T minimum dan waktu tunggu terlama. Hasilnya ditulis ke `results/analysis_T.csv`.

```bash
python analyze.py
```

Jalankan simulasi commit-reveal:

```bash
python sim.py
```

Ukur gas `commit` dan `reveal` di anvil. Port 8545 harus kosong. Hasilnya ditulis ke `results/gas.csv`.

```bash
python gas_bench.py
```

Kunci privat di `gas_bench.py` adalah akun bawaan anvil. Kunci ini publik dan hanya berlaku di jaringan lokal.

## Struktur

| Berkas | Isi |
|---|---|
| `rsw.py` | Modulus, squaring berurutan, trapdoor, pembuatan dan pembukaan puzzle |
| `cli.py` | Perintah `bench` dan `demo` |
| `analyze.py` | T minimum dan waktu tunggu terlama |
| `sim.py` | Simulasi AMM linear dan commit-reveal |
| `gas_bench.py` | Pengukuran gas di anvil |
| `contracts/src/CommitRevealAMM.sol` | Kontrak commit-reveal dengan AMM linear |
| `results/` | Data pengukuran |

## Data

| Berkas | Isi |
|---|---|
| `bench.csv` | Laptop, `powmod` |
| `bench_laptop_mulmod.csv` | Laptop, `x * x % N` |
| `bench_vps.csv` | VPS. Baris sebelum 2026-12-07T08:08 memakai `powmod`, sisanya `x * x % N` |
| `analysis_T.csv` | Keluaran `analyze.py` |
| `gas.csv` | Keluaran `gas_bench.py` |

## Batasan

Kontrak belum menolak puzzle yang rusak atau tidak cocok dengan commitment-nya. Commitment juga belum terikat ke alamat kontrak dan chain. AMM memakai harga linear dengan saldo internal.
