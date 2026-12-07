import os
from dataclasses import dataclass

import gmpy2
from gmpy2 import mpz
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import secrets

@dataclass
class Puzzle:
    N: mpz
    a: mpz
    T: int
    CK: mpz
    nonce: bytes
    ciphertext: bytes

def random_prime(bit_len: int) -> int:
    while True:
        candidate = secrets.randbits(bit_len)
        candidate |= (1 << (bit_len - 1)) | 1
        if gmpy2.is_prime(candidate):
            return gmpy2.mpz(candidate)
        
def generate_modulus(bits: int):
    p_bits = bits // 2
    q_bits = bits - p_bits

    while True:
        p = random_prime(p_bits)
        q = random_prime(q_bits)
        if p != q:
            N = p * q
            if N.bit_length() == bits:
                return N, p, q

def sequential_squaring(a: mpz, T: int, N: mpz) -> mpz:
    a = gmpy2.mpz(a)
    for i in range(T):
        a = a * a % N
    return a

def trapdoor_b(a: mpz, T: int, p: mpz, q: mpz) -> mpz:
    phi_n = gmpy2.mpz((p - 1) * (q - 1))
    k = gmpy2.powmod(2, T, phi_n)
    b = gmpy2.powmod(a, k, p * q)
    return b


def create_puzzle(message: bytes, T: int, bits: int) -> Puzzle:
    N, p, q = generate_modulus(bits)
    a = secrets.randbelow(N - 2) + 2
    K = secrets.token_bytes(32)
    b = trapdoor_b(a, T, p, q)
    int_k = int.from_bytes(K, "big")
    CK = gmpy2.mpz((int_k + b) % N)
    nonce, ciphertext = aes_encrypt(K, message)
    return Puzzle(N, a, T, CK, nonce, ciphertext)

def solve_puzzle(pz: Puzzle) -> bytes:
    b = sequential_squaring(pz.a, pz.T, pz.N)
    K = (pz.CK - b) % pz.N
    K = int(K).to_bytes(32, "big")
    return aes_decrypt(K, pz.nonce, pz.ciphertext)

def aes_encrypt(key: bytes, message: bytes):
    nonce = os.urandom(12)
    return nonce, AESGCM(key).encrypt(nonce, message, None)


def aes_decrypt(key: bytes, nonce: bytes, ciphertext: bytes) -> bytes:
    return AESGCM(key).decrypt(nonce, ciphertext, None)
