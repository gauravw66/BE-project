import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.providers.basic_provider import BasicProvider

def simulate_alice(bit, basis):
    """Simulate Alice's preparation of a qubit."""
    qc = QuantumCircuit(1, 1)
    if bit == 1:
        qc.x(0)
    if basis == 'X':
        qc.h(0)
    return qc

def simulate_bob(qc, basis):
    """Simulate Bob's measurement of a qubit."""
    if basis == 'X':
        qc.h(0)
    qc.measure(0, 0)
    return qc

def analyze_results(trials=100):
    """Analyze results over multiple trials to compare ideal outcomes."""
    provider = BasicProvider()
    backend = provider.get_backend('basic_simulator')
    results = []
    
    for _ in range(trials):
        bit = np.random.randint(0, 2)
        alice_basis = np.random.choice(['Z', 'X'])
        bob_basis = np.random.choice(['Z', 'X'])
        
        qc = simulate_alice(bit, alice_basis)
        qc = simulate_bob(qc, bob_basis)
        
        # Transpile and run
        tqc = transpile(qc, backend)
        job = backend.run(tqc, shots=1)
        result = job.result()
        counts = result.get_counts()
        
        # In Qiskit, counts is a dict like {'0': 1} or {'1': 1}
        measured_bit = int(list(counts.keys())[0])
        
        results.append({
            'bit': bit, 
            'alice_basis': alice_basis, 
            'bob_basis': bob_basis, 
            'measured_bit': measured_bit
        })
    
    return results

def run_on_hardware(api_token, backend_name='ibm_fez', trials=5, instance=None):
    """
    Template function to run QKD circuits on real IBM Quantum hardware.
    """
    from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2
    from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager
    
    # 1. Authenticate with IBM Quantum
    # To save your credentials locally, use: QiskitRuntimeService.save_account(channel="ibm_quantum_platform", token=api_token)
    service = QiskitRuntimeService(channel="ibm_quantum_platform", token=api_token, instance=instance)
    
    # 2. Select the backend
    backend = service.backend(backend_name)
    
    results = []
    pm = generate_preset_pass_manager(optimization_level=1, backend=backend)
    sampler = SamplerV2(mode=backend)
    
    print(f"Submitting {trials} trials to {backend_name}...")
    jobs = []
    
    # Loop 1: Rapid Submission
    for i in range(trials):
        bit = np.random.randint(0, 2)
        alice_basis = np.random.choice(['Z', 'X'])
        bob_basis = np.random.choice(['Z', 'X'])
        
        qc = simulate_alice(bit, alice_basis)
        qc = simulate_bob(qc, bob_basis)
        
        # Transpile for the specific hardware
        isa_circuit = pm.run(qc)
        
        # Run the circuit (asynchronous submission)
        job = sampler.run([isa_circuit])
        print(f"Trial {i+1}: Submitted. JobID: {job.job_id()}")
        
        jobs.append({
            'job': job,
            'bit': bit,
            'alice_basis': alice_basis,
            'bob_basis': bob_basis
        })

    print("\nAll jobs submitted successfully! You can safely close the terminal now if you wish.")
    print("The results will be available at https://quantum.ibm.com/jobs")
    print("Waiting for results locally...\n")

    # Loop 2: Result Retrieval
    for i, item in enumerate(jobs):
        job = item['job']
        job_result = job.result()
        
        # Retrieve counts
        pub_result = job_result[0]
        if hasattr(pub_result.data, 'c'):
            counts = pub_result.data.c.get_counts()
        elif hasattr(pub_result.data, 'meas'):
            counts = pub_result.data.meas.get_counts()
        else:
            reg_name = list(pub_result.data.__dict__.keys())[0]
            counts = getattr(pub_result.data, reg_name).get_counts()
        
        measured_bit = int(list(counts.keys())[0])
        
        results.append({
            'bit': item['bit'], 
            'alice_basis': item['alice_basis'], 
            'bob_basis': item['bob_basis'], 
            'measured_bit': measured_bit,
            'job_id': job.job_id()
        })
        print(f"Trial {i+1}: Finished. Measured: {measured_bit}")
            
    return results
