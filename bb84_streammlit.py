import streamlit as st
import numpy as np
import hashlib
import math
import pandas as pd
import matplotlib.pyplot as plt
from typing import Tuple
from math import erf, sqrt

# ---------------- core functions ---------------- #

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


def norm_cdf(z):
    return 0.5 * (1 + erf(z / sqrt(2)))


def binary_entropy(q: float) -> float:
    if q <= 0 or q >= 1:
        return 0.0 if q == 0 else 1.0
    return -q * math.log2(q) - (1 - q) * math.log2(1 - q)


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

    expected_qber = p_noise + (p_eve * 0.25)
    std_err = math.sqrt(qber * (1 - qber) / sample_size) if sample_size > 0 else 0
    z = (qber - expected_qber) / std_err if std_err > 0 else 0
    p_one_sided = 1 - norm_cdf(z)

    detection = qber > qber_threshold
    detection_msg = "EAVESDROPPING SUSPECTED" if detection else "No eavesdropping detected"

    bob_corrected = simple_error_correction(alice_final, bob_final)
    bits_match = np.array_equal(alice_final, bob_corrected)
    mismatches_after_ec = np.sum(alice_final != bob_corrected)
    final_key_hash = privacy_amplify(alice_final)

    return {
        "n_qubits": number_of_qubits,
        "n_sifted": alice_sifted.size,
        "n_final": alice_final.size,
        "qber_sample": qber,
        "errors": errors,
        "sample_size": sample_size,
        "expected_qber": expected_qber,
        "std_err": std_err,
        "z_score": z,
        "p_one_sided": p_one_sided,
        "detection": detection,
        "detection_msg": detection_msg,
        "bits_match": bits_match,
        "mismatches_after_ec": int(mismatches_after_ec),
        "final_key_hash": final_key_hash,
        "alice_final_bits": alice_final,
        "bob_final_bits_corrected": bob_corrected
    }


# ---------------- Streamlit UI ---------------- #

st.set_page_config(page_title="BB84 Simulator", layout="wide")
st.title("BB84 Quantum Key Distribution — Interactive Simulator")

with st.sidebar:
    st.header("Simulation inputs")
    n_qubits = st.number_input("Number of qubits to simulate", min_value=10, value=400, step=10)
    p_noise = st.slider("Channel noise probability (p_noise)", min_value=0.0, max_value=0.30, value=0.02, step=0.01, format="%.2f")
    want_eve = st.radio("Simulate an eavesdropper (Eve)?", ("No", "Yes"))
    if want_eve == "Yes":
        eve_percent = st.slider("Eve interception percentage (0-100)", min_value=0, max_value=100, value=25, step=1)
        p_eve = eve_percent / 100.0
    else:
        p_eve = 0.0
    qber_threshold = st.slider("QBER detection threshold", min_value=0.0, max_value=0.50, value=0.11, step=0.01, format="%.2f")
    sample_size = st.number_input("Sample size for QBER estimation", min_value=0, value=50, step=1)
    st.markdown("---")
    run_flag = st.button("Run simulation")

# Run and display
if run_flag:
    result = run_bb84_round(
        number_of_qubits=int(n_qubits),
        p_noise=float(p_noise),
        p_eve=float(p_eve),
        sample_size=int(sample_size),
        qber_threshold=float(qber_threshold)
    )

    # Top summary metrics (colored)
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total qubits sent", result["n_qubits"])
    with col2:
        st.metric("Bits after sifting", result["n_sifted"])
    with col3:
        st.metric("Private bits (after sampling)", result["n_final"],
                  delta=f"sample size = {result['sample_size']}, errors = {result['errors']}")
    with col4:
        # colored detection badge
        if result["detection"]:
            st.markdown("<span style='color: red; font-weight: bold;'>⚠️ EAVESDROPPING SUSPECTED</span>", unsafe_allow_html=True)
        else:
            st.markdown("<span style='color: green; font-weight: bold;'>✅ No eavesdropping detected</span>", unsafe_allow_html=True)

    st.markdown("---")

    # Two-column detailed results
    left, right = st.columns([2, 3])

    with left:
        st.subheader("QBER & sampling diagnostics")
        st.write(f"**Sample size (s):** {result['sample_size']}")
        st.write(f"**Errors in sample (k):** {result['errors']}")
        st.write(f"**Measured QBER (k/s):** {result['qber_sample']:.4f}")

        # 95% CI for measured QBER (Wilson not used; use normal approx if sample >= 30)
        s = result['sample_size']
        q = result['qber_sample']
        if s > 0:
            se = result['std_err']
            ci_low = max(0.0, q - 1.96 * se)
            ci_high = min(1.0, q + 1.96 * se)
            st.write(f"**95% CI (approx):** [{ci_low:.3f}, {ci_high:.3f}]")
        else:
            st.write("**95% CI (approx):** N/A (sample size 0)")

        st.write(f"**Expected QBER (model):** {result['expected_qber']:.4f}")
        # st.write(f"**Std error:** {result['std_err']:.4f}")
        # st.write(f"**z-score (vs model):** {result['z_score']:.2f}")
        # st.write(f"**One-sided p-value:** {result['p_one_sided']:.4f}")

        # Quick recommendation
        st.markdown("**Recommendation:**")
        if result['n_final'] == 0:
            st.warning("All sifted bits were used for sampling — no secret key material remains. Reduce sample size or increase qubits.")
        elif result['qber_sample'] > qber_threshold:
            st.info("Measured QBER exceeds threshold. Consider aborting key usage or investigating channel/Eve.")
        else:
            st.success("Measured QBER below threshold. Proceed with EC and PA as planned.")

        st.markdown("---")
        st.subheader("Error Correction & Key")
        st.write(f"Bits matched after EC: **{'YES' if result['bits_match'] else 'NO'}**")
        st.write(f"Mismatched bits after EC: **{result['mismatches_after_ec']}**")
        st.write(f"Final shared key (hash): `{result['final_key_hash']}`")

        # Conservative key-length estimate using binary entropy bound (no EC leak subtracted)
        q = result['qber_sample']
        n_final = result['n_final']
        hq = binary_entropy(q)
        approx_max_key = max(0, int(n_final * (1 - hq)))
        # st.write(f"Binary-entropy bound (approx): h(q)={hq:.3f} bits → max key ≤ {approx_max_key} bits (approx, before EC leak).")
        if approx_max_key <= 0:
            st.error("At this QBER, theoretical key rate is ≈ 0 → no secure key possible without better channel/less Eve.")

    with right:
        # --- Visual: Measured vs Expected QBER (with 95% CI + Threshold Line) ---
        st.subheader("Visual: Measured vs Expected QBER (with 95% CI and threshold)")

        fig, ax = plt.subplots(figsize=(6, 3.5))
        measured = result['qber_sample']
        expected = result['expected_qber']
        s = result['sample_size']
        threshold = qber_threshold

        # Confidence interval (95%)
        if s > 0:
            se = result['std_err']
            ci = 1.96 * se
        else:
            se = 0
            ci = 0

        # Plot measured QBER with error bars
        ax.errorbar([0], [measured], yerr=[ci], fmt='o', 
                    label='Measured QBER (95% CI)', capsize=6, markersize=8, color='tab:blue')

        # Plot expected QBER (model prediction)
        ax.scatter([1], [expected], marker='x', s=100, color='tab:orange', label='Expected QBER (model)')

        # Add threshold line
        ax.axhline(y=threshold, color='red', linestyle='--', linewidth=2, label=f'Threshold = {threshold:.2f}')

        # Labels and limits
        ax.set_xlim(-0.5, 1.5)
        ax.set_xticks([0, 1])
        ax.set_xticklabels(['Measured', 'Expected'])
        ax.set_ylabel('QBER')
        ax.set_ylim(0, max(0.5, measured + ci + 0.05, expected + 0.05, threshold + 0.05))
        ax.legend()
        ax.grid(alpha=0.25)

        # Display in Streamlit
        st.pyplot(fig)


        st.markdown("---")
        st.subheader("Run data (download)")
        df_run = pd.DataFrame({
            "metric": ["n_qubits", "n_sifted", "sample_size", "errors", "qber_sample", "expected_qber", "std_err", "z_score", "p_one_sided", "n_final"],
            "value": [result['n_qubits'], result['n_sifted'], result['sample_size'], result['errors'], result['qber_sample'], result['expected_qber'], result['std_err'], result['z_score'], result['p_one_sided'], result['n_final']]
        })
        st.dataframe(df_run)

        csv = df_run.to_csv(index=False).encode('utf-8')
        st.download_button(label="Download run summary (CSV)", data=csv, file_name="bb84_run_summary.csv", mime="text/csv")

    # collapsible debug: raw bits
    with st.expander("Show raw final bit arrays (Alice/Bob)"):
        st.write("Alice final bits (private):")
        st.code(result["alice_final_bits"].tolist())
        st.write("Bob final bits after EC (corrected):")
        st.code(result["bob_final_bits_corrected"].tolist())

    st.success("Simulation completed. Adjust parameters and re-run as needed.")
else:
    st.info("Set parameters on the left and click **Run simulation** to start.")
