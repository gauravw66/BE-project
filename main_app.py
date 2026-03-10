import streamlit as st

st.set_page_config(page_title="QKD Project Homepage", layout="wide")
st.title("Quantum Key Distribution Project — Interactive Modules")

st.markdown("""
Welcome to the QKD Project Simulator! Select a module below to explore quantum key distribution protocols, physical effects, and security enhancements.
""")

modules = [
    "Classical BB84 Simulator",
    "Qiskit Core (Quantum Backend Integration)",
    "Algorithm Comparison (BB84, B92, E91)",
    "Distance & Fiber Attenuation",
    "Cascade Protocol (Error Correction)",
    "Decoy State Analysis (Hardware Security)",
    "Privacy Amplification (Hashing)"
]

selected = st.sidebar.radio("Choose a QKD module:", modules)

if selected == "Classical BB84 Simulator":
    st.markdown("**Calculation Formula:**")
    st.latex(r"\text{QBER} = \frac{\text{Number of errors}}{\text{Sample size}}")
    st.latex(r"\text{Binary entropy: } h(q) = -q \log_2 q - (1-q) \log_2 (1-q)")
    st.header("Classical BB84 Simulator")
    st.write("Simulate classical BB84 protocol with randomization and noise.")
    import numpy as np
    import hashlib
    import math
    import pandas as pd
    import matplotlib.pyplot as plt
    from typing import Tuple
    from math import erf, sqrt
    from bb84_streammlit import run_bb84_round, binary_entropy
    with st.sidebar:
        st.header("Simulation inputs")
        n_qubits = st.number_input("Number of qubits to simulate", min_value=10, value=400, step=10, key="bb84_n_qubits")
        p_noise = st.slider("Channel noise probability (p_noise)", min_value=0.0, max_value=0.30, value=0.02, step=0.01, format="%.2f", key="bb84_p_noise")
        want_eve = st.radio("Simulate an eavesdropper (Eve)?", ("No", "Yes"), key="bb84_want_eve")
        if want_eve == "Yes":
            eve_percent = st.slider("Eve interception percentage (0-100)", min_value=0, max_value=100, value=25, step=1, key="bb84_eve_percent")
            p_eve = eve_percent / 100.0
        else:
            p_eve = 0.0
        qber_threshold = st.slider("QBER detection threshold", min_value=0.0, max_value=0.50, value=0.11, step=0.01, format="%.2f", key="bb84_qber_threshold")
        sample_size = st.number_input("Sample size for QBER estimation", min_value=0, value=50, step=1, key="bb84_sample_size")
        st.markdown("---")
        run_flag = st.button("Run simulation", key="bb84_run_flag")
    if run_flag:
        result = run_bb84_round(
            number_of_qubits=int(n_qubits),
            p_noise=float(p_noise),
            p_eve=float(p_eve),
            sample_size=int(sample_size),
            qber_threshold=float(qber_threshold)
        )
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total qubits sent", result["n_qubits"])
        with col2:
            st.metric("Bits after sifting", result["n_sifted"])
        with col3:
            st.metric("Private bits (after sampling)", result["n_final"],
                      delta=f"sample size = {result['sample_size']}, errors = {result['errors']}")
        with col4:
            if result["detection"]:
                st.markdown("<span style='color: red; font-weight: bold;'>⚠️ EAVESDROPPING SUSPECTED</span>", unsafe_allow_html=True)
            else:
                st.markdown("<span style='color: green; font-weight: bold;'>✅ No eavesdropping detected</span>", unsafe_allow_html=True)
        st.markdown("---")
        left, right = st.columns([2, 3])
        with left:
            st.subheader("QBER & sampling diagnostics")
            st.write(f"**Sample size (s):** {result['sample_size']}")
            st.write(f"**Errors in sample (k):** {result['errors']}")
            st.write(f"**Measured QBER (k/s):** {result['qber_sample']:.4f}")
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
            q = result['qber_sample']
            n_final = result['n_final']
            hq = binary_entropy(q)
            approx_max_key = max(0, int(n_final * (1 - hq)))
            if approx_max_key <= 0:
                st.error("At this QBER, theoretical key rate is ≈ 0 → no secure key possible without better channel/less Eve.")
        with right:
            st.subheader("Visual: Measured vs Expected QBER (with 95% CI and threshold)")
            fig, ax = plt.subplots(figsize=(6, 3.5))
            measured = result['qber_sample']
            expected = result['expected_qber']
            s = result['sample_size']
            threshold = qber_threshold
            if s > 0:
                se = result['std_err']
                ci = 1.96 * se
            else:
                se = 0
                ci = 0
            ax.errorbar([0], [measured], yerr=[ci], fmt='o', 
                        label='Measured QBER (95% CI)', capsize=6, markersize=8, color='tab:blue')
            ax.scatter([1], [expected], marker='x', s=100, color='tab:orange', label='Expected QBER (model)')
            ax.axhline(y=threshold, color='red', linestyle='--', linewidth=2, label=f'Threshold = {threshold:.2f}')
            ax.set_xlim(-0.5, 1.5)
            ax.set_xticks([0, 1])
            ax.set_xticklabels(['Measured', 'Expected'])
            ax.set_ylabel('QBER')
            ax.set_ylim(0, max(0.5, measured + ci + 0.05, expected + 0.05, threshold + 0.05))
            ax.legend()
            ax.grid(alpha=0.25)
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
        with st.expander("Show raw final bit arrays (Alice/Bob)"):
            st.write("Alice final bits (private):")
            st.code(result["alice_final_bits"].tolist())
            st.write("Bob final bits after EC (corrected):")
            st.code(result["bob_final_bits_corrected"].tolist())
        st.success("Simulation completed. Adjust parameters and re-run as needed.")
    else:
        st.info("Set parameters on the left and click **Run simulation** to start.")
elif selected == "Qiskit Core (Quantum Backend Integration)":
    st.markdown("**Calculation Formula:**")
    st.latex(r"\text{Quantum state preparation: } |\psi\rangle = H X |0\rangle ")
    st.latex(r"\text{Measurement: } \text{Apply } H \text{ if basis=X, then measure}")
    st.header("Qiskit Core — Quantum Backend Integration")
    st.write("Simulate quantum state preparation and measurement using Qiskit. Compare ideal simulator results with hardware noise.")
    from modules.qiskit_core import analyze_results
    trials = st.number_input("Number of trials", min_value=10, value=100, step=10)
    run_flag = st.button("Run Qiskit Simulation")
    if run_flag:
        results = analyze_results(trials=int(trials))
        import pandas as pd
        df = pd.DataFrame(results)
        st.dataframe(df)
        st.write("**Summary:**")
        st.write(f"Total trials: {len(df)}")
        st.write(f"Basis match rate: {df[df['alice_basis']==df['bob_basis']].shape[0]/len(df):.2f}")
        st.success("Qiskit simulation completed.")
elif selected == "Algorithm Comparison (BB84, B92, E91)":
    st.markdown("**Calculation Formulas:**")
    st.latex(r"\text{BB84 sifting efficiency: } \frac{\text{Basis matches}}{\text{Total trials}} \approx 0.5")
    st.latex(r"\text{B92 sifting efficiency: } \approx 0.25")
    st.latex(r"\text{E91 sifting efficiency: } \approx 0.33")
    st.header("Algorithm Comparison — BB84, B92, E91")
    st.write("Benchmark protocol efficiency. Compare sifted key rates and detailed statistics across protocols.")
    from modules.algorithm_comparison import simulate_bb84, simulate_b92, simulate_e91
    trials = st.number_input("Number of trials", min_value=10, value=100, step=10, key="alg_trials")
    bb84_basis_prob = st.slider("BB84: Probability of X basis", min_value=0.0, max_value=1.0, value=0.5, step=0.01, key="bb84_basis_prob")
    b92_state_prob = st.slider("B92: Probability of + state", min_value=0.0, max_value=1.0, value=0.5, step=0.01, key="b92_state_prob")
    e91_noise = st.slider("E91: Noise level", min_value=0.0, max_value=0.2, value=0.05, step=0.01, key="e91_noise")
    run_flag = st.button("Run Protocol Comparison", key="alg_run_flag")
    if run_flag:
        import numpy as np
        alice_bases = np.random.choice(['Z', 'X'], trials, p=[1-bb84_basis_prob, bb84_basis_prob])
        bob_bases = np.random.choice(['Z', 'X'], trials, p=[1-bb84_basis_prob, bb84_basis_prob])
        sifted_count = np.sum(alice_bases == bob_bases)
        bb84_rate = sifted_count / trials
        bb84_details = {
            'Total trials': trials,
            'Basis match count': sifted_count,
            'Sifted key rate': bb84_rate,
            'Basis distribution': dict(zip(['Z','X'], [np.sum(alice_bases=='Z'), np.sum(alice_bases=='X')]))
        }
        sifted_count_b92 = 0
        for _ in range(trials):
            if np.random.random() < b92_state_prob * 0.5:
                sifted_count_b92 += 1
        b92_rate = sifted_count_b92 / trials
        b92_details = {
            'Total trials': trials,
            'Definitive result count': sifted_count_b92,
            'Sifted key rate': b92_rate,
            'State probability': b92_state_prob
        }
        e91_rate = 0.33 + (np.random.random() - 0.5) * 0.05 - e91_noise
        e91_details = {
            'Total trials': trials,
            'Sifted key rate': max(0, e91_rate),
            'Noise level': e91_noise
        }
        import pandas as pd
        df = pd.DataFrame([
            ["BB84", bb84_details['Sifted key rate'], bb84_details['Basis match count'], bb84_details['Basis distribution']],
            ["B92", b92_details['Sifted key rate'], b92_details['Definitive result count'], {'+': int(trials*b92_state_prob), 'other': trials-int(trials*b92_state_prob)}],
            ["E91", e91_details['Sifted key rate'], None, {'noise': e91_noise}]
        ], columns=["Protocol", "Sifted Key Rate", "Match/Result Count", "Extra Details"])
        st.dataframe(df)
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots()
        ax.bar(df["Protocol"], df["Sifted Key Rate"], color=["tab:blue", "tab:orange", "tab:green"])
        ax.set_ylabel("Sifted Key Rate")
        ax.set_title("Protocol Efficiency Comparison")
        st.pyplot(fig)
        st.markdown("---")
        st.subheader("Detailed Statistics")
        st.write("**BB84 Details:**", bb84_details)
        st.write("**B92 Details:**", b92_details)
        st.write("**E91 Details:**", e91_details)
        st.success("Protocol comparison completed.")
elif selected == "Distance & Fiber Attenuation":
    st.markdown("**Calculation Formula:**")
    st.latex(r"P_{\text{received}} = P_{\text{sent}} \times 10^{-\alpha L / 10}")
    st.latex(r"\text{QBER rises as signal drops: noise floor + signal loss}")
    st.header("Distance & Fiber Attenuation")
    st.write("Simulate fiber optic attenuation and its impact on QBER. Adjust physical parameters for deeper analysis.")
    from modules.distance_fiber_attenuation import simulate_attenuation
    max_distance = st.number_input("Max fiber distance (km)", min_value=1, value=100, step=1, key="dfa_max_distance")
    attenuation_coeff = st.slider("Attenuation coefficient (α, dB/km)", min_value=0.1, max_value=0.5, value=0.2, step=0.01, key="dfa_alpha")
    initial_power = st.number_input("Initial signal power (P_sent, arbitrary units)", min_value=0.1, value=1.0, step=0.1, key="dfa_p_sent")
    noise_floor = st.slider("Noise floor (QBER background)", min_value=0.0, max_value=0.5, value=0.01, step=0.01, key="dfa_noise_floor")
    run_flag = st.button("Run Attenuation Simulation", key="dfa_run_flag")
    if run_flag:
        distances = list(range(1, int(max_distance)+1))
        results = []
        for d in distances:
            attenuation_db = attenuation_coeff * d
            signal_ratio = 10 ** (-attenuation_db / 10)
            p_received = initial_power * signal_ratio
            intrinsic_qber = noise_floor
            noise_qber = 0.5 * (1 - signal_ratio)
            qber = min(0.5, intrinsic_qber + noise_qber * 0.1)
            results.append({
                'distance_km': d,
                'attenuation_db': attenuation_db,
                'signal_ratio': signal_ratio,
                'P_received': p_received,
                'qber': qber,
                'intrinsic_qber': intrinsic_qber,
                'noise_qber': noise_qber
            })
        import pandas as pd
        df = pd.DataFrame(results)
        st.dataframe(df)
        import matplotlib.pyplot as plt
        fig, ax1 = plt.subplots()
        ax1.plot(df["distance_km"], df["signal_ratio"], label="Signal Ratio", color="tab:blue")
        ax1.plot(df["distance_km"], df["P_received"], label="Received Power", color="tab:green")
        ax2 = ax1.twinx()
        ax2.plot(df["distance_km"], df["qber"], label="QBER", color="tab:red")
        ax1.set_xlabel("Distance (km)")
        ax1.set_ylabel("Signal Ratio / Power", color="tab:blue")
        ax2.set_ylabel("QBER", color="tab:red")
        ax1.set_title("Fiber Attenuation & QBER vs. Distance")
        ax1.legend(loc="upper left")
        ax2.legend(loc="upper right")
        st.pyplot(fig)
        st.markdown("---")
        st.subheader("Detailed Statistics")
        st.write("**Attenuation coefficient (α):**", attenuation_coeff)
        st.write("**Initial signal power (P_sent):**", initial_power)
        st.write("**Noise floor:**", noise_floor)
        st.write("**QBER breakdown:**")
        st.write(df[["distance_km", "intrinsic_qber", "noise_qber", "qber"]])
        st.success("Attenuation simulation completed.")
elif selected == "Cascade Protocol (Error Correction)":
    st.markdown("**Calculation Formula:**")
    st.latex(r"\text{Parity: } \text{Parity}(\text{block}) = \sum \text{bits} \bmod 2")
    st.latex(r"\text{Binary search for error position in block}")
    st.header("Cascade Protocol — Error Correction")
    st.write("Fix bit flips over a public channel using Cascade protocol. Adjust block size, passes, and shuffling.")
    from modules.cascade_protocol import cascade_error_correction, get_parity
    sifted_key = st.text_input("Enter sifted key (bit string)", value="1010101010", key="cascade_sifted_key")
    error_rate = st.slider("Simulated error rate", min_value=0.0, max_value=0.5, value=0.1, step=0.01, key="cascade_error_rate")
    block_size = st.number_input("Block size (bits)", min_value=1, value=4, step=1, key="cascade_block_size")
    passes = st.number_input("Number of passes", min_value=1, value=1, step=1, key="cascade_passes")
    shuffle = st.checkbox("Shuffle bits between passes (interleaving)", value=False, key="cascade_shuffle")
    run_flag = st.button("Run Cascade Error Correction", key="cascade_run_flag")
    import numpy as np
    def cascade_protocol_custom(key, error_rate, block_size, passes, shuffle):
        alice = np.array([int(b) for b in key])
        bob = alice.copy()
        for i in range(len(bob)):
            if np.random.random() < error_rate:
                bob[i] = 1 - bob[i]
        correction_steps = []
        for p in range(passes):
            if shuffle and p > 0:
                np.random.shuffle(bob)
            for start in range(0, len(alice), block_size):
                end = min(start + block_size, len(alice))
                a_block, b_block = alice[start:end], bob[start:end]
                if get_parity(a_block) != get_parity(b_block):
                    low, high = start, end
                    while low < high:
                        mid = (low + high) // 2
                        if get_parity(alice[low:mid+1]) != get_parity(bob[low:mid+1]):
                            high = mid
                        else:
                            low = mid + 1
                    if low < len(bob):
                        bob[low] = 1 - bob[low]
                        correction_steps.append({'pass': p+1, 'block': (start, end), 'error_pos': low})
        corrected = ''.join(map(str, bob))
        return corrected, correction_steps, bob
    if run_flag:
        corrected, steps, bob_arr = cascade_protocol_custom(sifted_key, error_rate, block_size, passes, shuffle)
        st.write(f"Corrected key: `{corrected}`")
        efficiency = (sum([a==b for a,b in zip(sifted_key, corrected)]) / len(sifted_key)) if len(sifted_key)>0 else 0
        st.write(f"Correction efficiency: {efficiency:.2f}")
        st.write("Correction steps:")
        st.write(steps)
        st.write("Final error positions:")
        st.write([i for i,(a,b) in enumerate(zip(sifted_key, corrected)) if a!=b])
        st.success("Cascade error correction completed.")
elif selected == "Decoy State Analysis (Hardware Security)":
    st.markdown("**Calculation Formula:**")
    st.latex(r"P_{\text{click}} = 1 - e^{-\mu}")
    st.latex(r"\text{Decoy detection: } \text{Observed ratio} = \frac{\text{Yield}_{\text{decoy}}}{\text{Yield}_{\text{signal}}}")
    st.header("Decoy State Analysis — Hardware Security")
    st.write("Analyze decoy pulses to detect PNS attacks.")
    from modules.decoy_state_analysis import analyze_decoy_states
    trials = st.number_input("Number of trials", min_value=100, value=1000, step=100, key="decoy_trials")
    signal_mu = st.slider("Signal pulse intensity (mu)", min_value=0.1, max_value=1.0, value=0.5, step=0.01)
    decoy_v = st.slider("Decoy pulse intensity (v)", min_value=0.01, max_value=0.5, value=0.1, step=0.01)
    run_flag = st.button("Run Decoy State Analysis")
    if run_flag:
        result = analyze_decoy_states(trials=int(trials), signal_mu=signal_mu, decoy_v=decoy_v)
        st.write(result)
        st.write(f"Observed ratio: {result['observed_ratio']:.3f}")
        st.write(f"Expected ratio: {result['expected_ratio']:.3f}")
        if result.get('decoy_detected', False):
            st.error("Decoy state anomaly detected — possible PNS attack!")
        else:
            st.success("No decoy state anomaly detected.")
elif selected == "Privacy Amplification (Hashing)":
    st.markdown("**Calculation Formula:**")
    st.latex(r"\text{Final key length} = \text{Initial key length} - \text{Suspected leakage}")
    st.latex(r"\text{Hash: SHA-256}(\text{key}) \rightarrow \text{compressed key}")
    st.header("Privacy Amplification — Hashing")
    st.write("Shrink the key to eliminate partial information Eve might have gained.")
    from modules.privacy_amplification import privacy_amplify
    key = st.text_input("Enter key (bit string)", value="1010101010101010")
    suspected_leakage = st.number_input("Suspected leakage (bits)", min_value=0, value=4, step=1)
    run_flag = st.button("Run Privacy Amplification")
    if run_flag:
        final_key = privacy_amplify(key, suspected_leakage)
        st.write(f"Final key: `{final_key}`")
        compression = (len(final_key)/len(key)) if len(key)>0 else 0
        st.write(f"Compression rate: {compression:.2f}")
        st.success("Privacy amplification completed.")
