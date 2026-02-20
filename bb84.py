# """
# Interactive BB84 Quantum Key Distribution Simulation (pure Python, numpy)
# ---------------------------------------------------------------------------
# Features:
# - Takes user inputs from terminal
# - Lets user choose whether to include an eavesdropper (Eve)
# - Detects eavesdropping via QBER estimation
# - Shows whether bits sent and received match
# - Demonstrates simple error correction and privacy amplification
# """

# import numpy as np
# import hashlib
# from typing import Tuple

# np.random.seed(42)  # set for repeatability


# # ---------------- Core Simulation Functions ---------------- #

# def prepare_alice(n_qubits: int) -> Tuple[np.ndarray, np.ndarray]:
#     """Return (alice_bits, alice_bases) as arrays of 0/1."""
#     bits = np.random.randint(0, 2, size=n_qubits)
#     bases = np.random.randint(0, 2, size=n_qubits)
#     return bits, bases


# def measure_with_basis(sent_bit: int, sent_basis: int, measure_basis: int) -> int:
#     """Simulate quantum measurement (polarization mapping)."""
#     if sent_basis == measure_basis:
#         return int(sent_bit)
#     else:
#         return int(np.random.randint(0, 2))


# def apply_channel_noise(bits: np.ndarray, p_flip: float) -> np.ndarray:
#     """Apply bit-flip noise with probability p_flip."""
#     flips = np.random.rand(bits.size) < p_flip
#     return np.bitwise_xor(bits.astype(int), flips.astype(int))


# def eve_intercept_resend(alice_bits, alice_bases, p_eve) -> Tuple[np.ndarray, np.ndarray]:
#     """Eve intercept-resend attack simulation."""
#     n = alice_bits.size
#     bits_after = alice_bits.copy()
#     bases_after = alice_bases.copy()
#     act = (np.random.rand(n) < p_eve)
#     if not np.any(act):
#         return bits_after, bases_after
#     eve_bases = np.random.randint(0, 2, size=n)
#     for i in np.where(act)[0]:
#         measured = measure_with_basis(alice_bits[i], alice_bases[i], eve_bases[i])
#         bits_after[i] = measured
#         bases_after[i] = eve_bases[i]
#     return bits_after, bases_after


# def sift_keys(alice_bits, alice_bases, bob_bits, bob_bases):
#     """Return sifted keys and indices where bases matched."""
#     match = alice_bases == bob_bases
#     return alice_bits[match], bob_bits[match], np.where(match)[0]


# def sample_qber(alice_sifted, bob_sifted, sample_size) -> Tuple[float, np.ndarray]:
#     """Estimate QBER using a public sample."""
#     n = alice_sifted.size
#     sample_size = min(sample_size, n)
#     if sample_size == 0:
#         return 0.0, np.array([], dtype=int)
#     idx = np.random.choice(n, size=sample_size, replace=False)
#     errors = np.sum(alice_sifted[idx] != bob_sifted[idx])
#     qber = errors / sample_size
#     return qber, idx


# def simple_error_correction(alice_key, bob_key, block_size=4):
#     """Toy error correction (block parity)."""
#     assert alice_key.size == bob_key.size
#     corrected_bob = bob_key.copy()
#     n = alice_key.size
#     for start in range(0, n, block_size):
#         end = min(start + block_size, n)
#         a_block = alice_key[start:end]
#         b_block = corrected_bob[start:end]
#         if a_block.sum() % 2 != b_block.sum() % 2:
#             for i in range(start, end):
#                 trial = corrected_bob.copy()
#                 trial[i] = 1 - trial[i]
#                 if np.sum(trial[start:end] != a_block) < np.sum(b_block != a_block):
#                     corrected_bob[i] = trial[i]
#                     break
#     return corrected_bob


# def privacy_amplify(key_bits, out_len_bits=128) -> str:
#     """Hash-based privacy amplification."""
#     m = hashlib.sha256()
#     m.update(key_bits.tobytes())
#     digest = m.digest()
#     n_bytes = (out_len_bits + 7) // 8
#     return digest[:n_bytes].hex()


# def run_bb84_round(number_of_qubits=200, p_noise=0.01, p_eve=0.0, sample_size=50, qber_threshold=0.11):
#     """Main BB84 simulation round."""
#     # Alice prepares qubits
#     alice_bits, alice_bases = prepare_alice(number_of_qubits)

#     # Eve possibly intercepts
#     after_bits, after_bases = eve_intercept_resend(alice_bits, alice_bases, p_eve)

#     # Channel noise
#     transmitted_bits = apply_channel_noise(after_bits, p_noise)

#     # Bob measures
#     bob_bases = np.random.randint(0, 2, size=number_of_qubits)
#     bob_bits = np.array([measure_with_basis(int(transmitted_bits[i]), int(after_bases[i]), int(bob_bases[i]))
#                          for i in range(number_of_qubits)])

#     # Key sifting
#     alice_sifted, bob_sifted, matched_idx = sift_keys(alice_bits, alice_bases, bob_bits, bob_bases)

#     # QBER estimation
#     qber, sampled_idx = sample_qber(alice_sifted, bob_sifted, sample_size)
#     keep_mask = np.ones(alice_sifted.size, dtype=bool)
#     keep_mask[sampled_idx] = False
#     alice_final = alice_sifted[keep_mask]
#     bob_final = bob_sifted[keep_mask]

#     # Detection check
#     detection = qber > qber_threshold
#     detection_msg = "⚠  EAVESDROPPING SUSPECTED!" if detection else "✅  No eavesdropping detected."

#     # Error correction
#     bob_corrected = simple_error_correction(alice_final, bob_final)

#     # Compare final bits
#     bits_match = np.array_equal(alice_final, bob_corrected)
#     mismatches_after_ec = np.sum(alice_final != bob_corrected)

#     # Privacy amplification
#     final_key_hash = privacy_amplify(alice_final, out_len_bits=128)

#     return {
#         "n_qubits": number_of_qubits,
#         "n_sifted": alice_sifted.size,
#         "n_final_before_ec": alice_final.size,
#         "qber_sample": qber,
#         "qber_threshold": qber_threshold,
#         "detection_msg": detection_msg,
#         "bits_match": bits_match,
#         "mismatches_after_ec": int(mismatches_after_ec),
#         "final_key_hash": final_key_hash,
#         "alice_final_bits": alice_final,
#         "bob_final_bits_corrected": bob_corrected,
#     }


# # ---------------- Terminal Interaction ---------------- #

# if __name__ == "__main__":
#     print("\n=== BB84 Quantum Key Distribution Simulation ===")

#     # User inputs
#     n_qubits = int(input("Enter number of qubits to simulate (e.g., 400): ") or "400")
#     p_noise = float(input("Enter channel noise probability (0.0 - 0.1 typical): ") or "0.02")

#     # Ask for eavesdropper
#     want_eve = input("Do you want to simulate an eavesdropper? (y/n): ").strip().lower()
#     if want_eve == 'y':
#         eve_percent = float(input("Enter eavesdropper interception percentage (0-100): ") or "0")
#         p_eve = eve_percent / 100.0
#     else:
#         p_eve = 0.0

#     qber_threshold = float(input("Enter QBER detection threshold (default 0.11): ") or "0.11")
#     sample_size = int(input("Enter sample size for QBER estimation (e.g., 50): ") or "50")

#     # Run simulation
#     result = run_bb84_round(
#         number_of_qubits=n_qubits,
#         p_noise=p_noise,
#         p_eve=p_eve,
#         sample_size=sample_size,
#         qber_threshold=qber_threshold
#     )

#     # Display results
#     print("\n=== Simulation Results ===")
#     print(f"Total qubits sent: {result['n_qubits']}")
#     print(f"Bits kept after sifting: {result['n_sifted']}")
#     print(f"Bits after sampling: {result['n_final_before_ec']}")
#     print(f"QBER (sample): {result['qber_sample']:.4f}")
#     print(result['detection_msg'])
#     print(f"Bits matched after error correction: {'✅ YES' if result['bits_match'] else '❌ NO'}")
#     print(f"Mismatched bits (after EC): {result['mismatches_after_ec']}")
#     print(f"Final Shared Key (hash): {result['final_key_hash']}")
#     print("==============================================\n")



"""
BB84 Quantum Key Distribution Simulation (patched)
--------------------------------------------------
Now prints intermediate QBER calculation details:
- Sample size (s)
- Errors in sample (k)
- QBER (k/s)
- Expected QBER from model (noise + Eve)
- Standard error, z-score, and p-value
"""

import numpy as np
import hashlib
import math
from typing import Tuple
from math import erf, sqrt, exp, pi


# ---------- Core Functions ---------- #

np.random.seed(42)

def prepare_alice(n_qubits: int) -> Tuple[np.ndarray, np.ndarray]:
    bits = np.random.randint(0, 2, size=n_qubits)
    bases = np.random.randint(0, 2, size=n_qubits)
    return bits, bases

def measure_with_basis(sent_bit: int, sent_basis: int, measure_basis: int) -> int:
    return int(sent_bit) if sent_basis == measure_basis else int(np.random.randint(0, 2))

def apply_channel_noise(bits: np.ndarray, p_flip: float) -> np.ndarray:
    flips = np.random.rand(bits.size) < p_flip
    return np.bitwise_xor(bits.astype(int), flips.astype(int))

def eve_intercept_resend(alice_bits, alice_bases, p_eve) -> Tuple[np.ndarray, np.ndarray]:
    n = alice_bits.size
    bits_after, bases_after = alice_bits.copy(), alice_bases.copy()
    act = np.random.rand(n) < p_eve
    if not np.any(act):
        return bits_after, bases_after
    eve_bases = np.random.randint(0, 2, size=n)
    for i in np.where(act)[0]:
        measured = measure_with_basis(alice_bits[i], alice_bases[i], eve_bases[i])
        bits_after[i], bases_after[i] = measured, eve_bases[i]
    return bits_after, bases_after

def sift_keys(alice_bits, alice_bases, bob_bits, bob_bases):
    match = alice_bases == bob_bases
    return alice_bits[match], bob_bits[match], np.where(match)[0]

def sample_qber(alice_sifted, bob_sifted, sample_size):
    n = alice_sifted.size
    sample_size = min(sample_size, n)
    if sample_size == 0:
        return 0.0, 0, np.array([], dtype=int)
    idx = np.random.choice(n, size=sample_size, replace=False)
    errors = np.sum(alice_sifted[idx] != bob_sifted[idx])
    qber = errors / sample_size
    return qber, errors, idx

def simple_error_correction(alice_key, bob_key, block_size=4):
    corrected_bob = bob_key.copy()
    for start in range(0, len(alice_key), block_size):
        end = min(start + block_size, len(alice_key))
        a_block, b_block = alice_key[start:end], corrected_bob[start:end]
        if a_block.sum() % 2 != b_block.sum() % 2:
            for i in range(start, end):
                trial = corrected_bob.copy()
                trial[i] = 1 - trial[i]
                if np.sum(trial[start:end] != a_block) < np.sum(b_block != a_block):
                    corrected_bob[i] = trial[i]
                    break
    return corrected_bob

def privacy_amplify(key_bits, out_len_bits=128) -> str:
    m = hashlib.sha256()
    m.update(key_bits.tobytes())
    digest = m.digest()
    return digest[:(out_len_bits + 7) // 8].hex()

# Approx normal CDF (for p-value calc)
def norm_cdf(z):
    return 0.5 * (1 + erf(z / sqrt(2)))


# ---------- Main Simulation ---------- #

def run_bb84_round(number_of_qubits=200, p_noise=0.01, p_eve=0.0, sample_size=50, qber_threshold=0.11):
    alice_bits, alice_bases = prepare_alice(number_of_qubits)
    after_bits, after_bases = eve_intercept_resend(alice_bits, alice_bases, p_eve)
    transmitted_bits = apply_channel_noise(after_bits, p_noise)
    bob_bases = np.random.randint(0, 2, size=number_of_qubits)
    bob_bits = np.array([measure_with_basis(int(transmitted_bits[i]), int(after_bases[i]), int(bob_bases[i]))
                         for i in range(number_of_qubits)])

    alice_sifted, bob_sifted, _ = sift_keys(alice_bits, alice_bases, bob_bits, bob_bases)

    qber, errors, sampled_idx = sample_qber(alice_sifted, bob_sifted, sample_size)
    keep_mask = np.ones(alice_sifted.size, dtype=bool)
    keep_mask[sampled_idx] = False
    alice_final, bob_final = alice_sifted[keep_mask], bob_sifted[keep_mask]

    # --- Intermediate QBER Stats ---
    expected_qber = p_noise + (p_eve * 0.25)
    std_err = math.sqrt(qber * (1 - qber) / sample_size) if sample_size > 0 else 0
    z = (qber - expected_qber) / std_err if std_err > 0 else 0
    p_one_sided = 1 - norm_cdf(z)

    print("\n--- QBER Calculation Details ---")
    print(f"Sample size (s): {sample_size}")
    print(f"Errors in sample (k): {errors}")
    print(f"Measured QBER (k/s): {qber:.4f}")
    print(f"Expected QBER (model): {expected_qber:.4f}")
    print(f"Standard error (σ): {std_err:.4f}")
    print(f"z-score: {z:.2f}")
    print(f"One-sided p-value: {p_one_sided:.4f}")
    print("--------------------------------")

    detection = qber > qber_threshold
    detection_msg = "⚠️  EAVESDROPPING SUSPECTED!" if detection else "✅  No eavesdropping detected."

    bob_corrected = simple_error_correction(alice_final, bob_final)
    bits_match = np.array_equal(alice_final, bob_corrected)
    mismatches_after_ec = np.sum(alice_final != bob_corrected)
    final_key_hash = privacy_amplify(alice_final)

    return {
        "n_qubits": number_of_qubits,
        "n_sifted": alice_sifted.size,
        "n_final": alice_final.size,
        "qber_sample": qber,
        "detection_msg": detection_msg,
        "bits_match": bits_match,
        "mismatches_after_ec": int(mismatches_after_ec),
        "final_key_hash": final_key_hash
    }


# ---------- Terminal Interaction ---------- #

if __name__ == "__main__":
    print("\n=== BB84 Quantum Key Distribution Simulation ===")
    n_qubits = int(input("Enter number of qubits to simulate (e.g., 400): ") or "400")
    p_noise = float(input("Enter channel noise probability (0.0 - 0.1 typical): ") or "0.02")
    want_eve = input("Do you want to simulate an eavesdropper? (y/n): ").strip().lower()
    if want_eve == 'y':
        eve_percent = float(input("Enter eavesdropper interception percentage (0-100): ") or "25")
        p_eve = eve_percent / 100.0
    else:
        p_eve = 0.0

    qber_threshold = float(input("Enter QBER detection threshold (default 0.11): ") or "0.11")
    sample_size = int(input("Enter sample size for QBER estimation (e.g., 50): ") or "50")

    result = run_bb84_round(
        number_of_qubits=n_qubits,
        p_noise=p_noise,
        p_eve=p_eve,
        sample_size=sample_size,
        qber_threshold=qber_threshold
    )

    print("\n=== Simulation Results ===")
    print(f"Total qubits sent: {result['n_qubits']}")
    print(f"Bits kept after sifting: {result['n_sifted']}")
    print(f"Bits after sampling: {result['n_final']}")
    print(f"QBER (sample): {result['qber_sample']:.4f}")
    print(result['detection_msg'])
    print(f"Bits matched after error correction: {'✅ YES' if result['bits_match'] else '❌ NO'}")
    print(f"Mismatched bits (after EC): {result['mismatches_after_ec']}")
    print(f"Final Shared Key (hash): {result['final_key_hash']}")
    print("==============================================\n")
