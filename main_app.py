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

st.sidebar.markdown("---")
st.sidebar.subheader("IBM Quantum Cloud Settings")
ibm_token = st.sidebar.text_input("IBM Quantum API Token", type="password", help="Get your token from https://quantum.ibm.com/")
ibm_instance = st.sidebar.text_input("IBM Quantum Instance (Optional)", placeholder="hub/group/project", help="Format: hub/group/project")

if ibm_token:
    from modules.qiskit_core import get_available_backends
    with st.sidebar.status("Fetching backends..."):
        backends = get_available_backends(ibm_token, ibm_instance)
    if backends:
        selected_backend = st.sidebar.selectbox("Select Cloud Backend", backends)
        st.sidebar.success(f"Connected to {selected_backend}")
    else:
        st.sidebar.error("Invalid credentials or no backends available.")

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
    st.write("Simulate quantum state preparation and measurement using Qiskit. Compare ideal simulator results with actual quantum hardware execution.")
    
    from modules.qiskit_core import analyze_results, run_on_cloud
    trials = st.number_input("Number of trials (Local Simulator)", min_value=10, value=100, step=10)
    
    col1, col2 = st.columns(2)
    with col1:
        run_local = st.button("Run Local Simulation")
    with col2:
        # Only enable cloud run if token and backend are provided
        cloud_enabled = ibm_token != "" and 'selected_backend' in locals()
        run_cloud = st.button("Run on IBM Quantum Cloud", disabled=not cloud_enabled)

    if run_local:
        results = analyze_results(trials=int(trials))
        import pandas as pd
        df = pd.DataFrame(results)
        st.dataframe(df)
        st.write("**Summary:**")
        st.write(f"Total trials: {len(df)}")
        st.write(f"Basis match rate: {df[df['alice_basis']==df['bob_basis']].shape[0]/len(df):.2f}")
        st.success("Local Qiskit simulation completed.")

    if run_cloud:
        # Example: Run a single randomized QKD trial on cloud
        import numpy as np
        from modules.qiskit_core import simulate_alice, simulate_bob
        
        bit = np.random.randint(0, 2)
        alice_basis = np.random.choice(['Z', 'X'])
        bob_basis = np.random.choice(['Z', 'X'])
        
        qc = simulate_alice(bit, alice_basis)
        qc = simulate_bob(qc, bob_basis)
        
        with st.status(f"Submitting job to {selected_backend}..."):
            try:
                job = run_on_cloud(qc, selected_backend, ibm_token)
                st.write(f"Job ID: `{job.job_id()}`")
                st.info("Job submitted to IBM Quantum. You can track its progress at [IBM Quantum Platform](https://quantum.ibm.com/jobs)")
            except Exception as e:
                st.error(f"Error submitting job: {e}")
elif selected == "Algorithm Comparison (BB84, B92, E91)":
    st.markdown("**Calculation Formulas:**")
    st.latex(r"\text{BB84 sifting efficiency: } \frac{\text{Basis matches}}{\text{Total trials}} \approx 0.5")
    st.latex(r"\text{B92 sifting efficiency: } \frac{\text{Definitive counts}}{\text{Total trials}} \approx 0.25")
    st.latex(r"\text{E91 sifting efficiency: } \frac{\text{Basis matches}}{\text{Total trials}} \approx 0.5 \text{ (Simplified)} ")
    st.header("Algorithm Comparison — BB84, B92, E91")
    st.write("Benchmark protocol efficiency using Qiskit quantum circuit simulations.")
    
    from modules.algorithm_comparison import compare_protocols, prepare_study_circuits, analyze_batch_results
    from modules.qiskit_core import run_batch_on_cloud
    
    trials = st.number_input("Number of trials (Quantum Simulations)", min_value=1, value=100, step=10, key="alg_trials")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        run_local = st.button("Run Local Comparison", key="alg_run_local")
    with col2:
        cloud_enabled = ibm_token != "" and 'selected_backend' in locals()
        run_cloud = st.button("Run on IBM Hardware", disabled=not cloud_enabled, key="alg_run_cloud")
    with col3:
        run_study = st.button("🔬 Research Study (100 Trials/Alg)", disabled=not cloud_enabled, help="Runs a batch of 300 circuits as a single research-grade job.")

    if run_local or run_cloud or run_study:
        backend = selected_backend if (run_cloud or run_study) else None
        backend_name = selected_backend if (run_cloud or run_study) else "Local Simulator"
        
        with st.status(f"Running {'Research Study' if run_study else 'Simulations'} on {backend_name}..."):
            import pandas as pd
            import matplotlib.pyplot as plt
            import numpy as np

            if run_study:
                st.write("Preparing 300 circuits (100 per protocol)...")
                circuits, metadata = prepare_study_circuits(trials=100)
                try:
                    job = run_batch_on_cloud(circuits, selected_backend, ibm_token, ibm_instance)
                    st.write(f"Batch Job ID: `{job.job_id()}`")
                    st.info("Waiting for hardware results... (This may take a few minutes)")
                    job_result = job.result()
                    results = analyze_batch_results(job_result, metadata)
                except Exception as e:
                    st.error(f"Batch execution failed: {e}")
                    st.stop()
            else:
                results = compare_protocols(trials=int(trials), backend=backend)
            
            bb84_rate = results['BB84']
            b92_rate = results['B92']
            e91_rate = results['E91']

            # Create results dataframe
            df = pd.DataFrame([
                {"Protocol": "BB84", "Sifted Key Rate": bb84_rate, "Mechanism": "Basis Matching (1/2)"},
                {"Protocol": "B92", "Sifted Key Rate": b92_rate, "Mechanism": "Definitive result (1/4)"},
                {"Protocol": "E91", "Sifted Key Rate": e91_rate, "Mechanism": "Entanglement Matching (1/2)"}
            ])

            st.subheader("Comparison Results")
            st.dataframe(df.style.format({"Sifted Key Rate": "{:.2f}"}))

            # Visualization
            fig, ax = plt.subplots(figsize=(8, 4))
            bars = ax.bar(df["Protocol"], df["Sifted Key Rate"], color=["#1f77b4", "#ff7f0e", "#2ca02c"])
            ax.set_ylabel("Sifted Key Rate (Efficiency)")
            ax.set_title("QKD Protocol Efficiency Comparison")
            ax.set_ylim(0, 1.0)
            
            # Add labels on top of bars
            for bar in bars:
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2., height + 0.02,
                        f'{height:.2f}', ha='center', va='bottom')

            st.pyplot(fig)

            st.markdown("---")
            st.subheader("Technical Summary")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.info("**BB84** uses 4 states and 2 bases. Alice and Bob randomly pick bases, matching ~50% of the time.")
            with col2:
                st.info("**B92** uses 2 non-orthogonal states. Bob chooses a basis to 'veto' the other state, yielding ~25% efficiency.")
            with col3:
                st.info("**E91** uses entangled EPR pairs. Measurements in matching bases yield correlated results (~50% efficiency).")
            
            st.success("Quantum simulations completed successfully.")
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
