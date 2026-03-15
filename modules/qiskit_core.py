import numpy as np
import os
from dotenv import load_dotenv
from qiskit import QuantumCircuit, transpile
from qiskit.providers.basic_provider import BasicProvider
from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager

# Load environment variables from .env
load_dotenv()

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

def simulate_bb84_round(backend=None):
    """
    Simulate one round of BB84 protocol using Qiskit.
    Alice sends 0 or 1 in Z or X basis.
    Bob measures in Z or X basis.
    """
    alice_bit = np.random.randint(0, 2)
    alice_basis = np.random.choice(['Z', 'X'])
    bob_basis = np.random.choice(['Z', 'X'])

    qc = simulate_alice(alice_bit, alice_basis)
    qc = simulate_bob(qc, bob_basis)

    if backend is None:
        provider = BasicProvider()
        sim_backend = provider.get_backend('basic_simulator')
        tqc = transpile(qc, sim_backend)
        result = sim_backend.run(tqc, shots=1).result()
        measured_bit = int(list(result.get_counts().keys())[0])
    else:
        pm = generate_preset_pass_manager(optimization_level=1, backend=backend)
        isa_circuit = pm.run(qc)
        sampler = SamplerV2(mode=backend)
        job = sampler.run([isa_circuit])
        result = job.result()
        pub_result = result[0]
        counts = pub_result.data.c.get_counts()
        measured_bit = int(list(counts.keys())[0])

    return {
        'alice_bit': alice_bit,
        'alice_basis': alice_basis,
        'bob_basis': bob_basis,
        'measured_bit': measured_bit,
        'match': (alice_basis == bob_basis)
    }

def simulate_b92_round(backend=None, service=None):
    """
    Simulate one round of B92 protocol.
    Alice sends |0> or |+>.
    Bob measures in {|+>, |1>} bases (X or Z).
    """
    alice_bit = np.random.randint(0, 2)
    bob_basis = np.random.choice(['Z', 'X'])
    
    qc = QuantumCircuit(1, 1)
    if alice_bit == 1: # Alice sends |+>
        qc.h(0)
    # Alice sends |0> if bit == 0 (default state)

    if bob_basis == 'Z': # Bob measures in {|0>, |1>}
        qc.measure(0, 0)
    else: # Bob measures in {|+>, |->}
        qc.h(0)
        qc.measure(0, 0)
        
    if backend is None:
        provider = BasicProvider()
        sim_backend = provider.get_backend('basic_simulator')
        tqc = transpile(qc, sim_backend)
        result = sim_backend.run(tqc, shots=1).result()
        measured_bit = int(list(result.get_counts().keys())[0])
    else:
        # Cloud Backend logic
        pm = generate_preset_pass_manager(optimization_level=1, backend=backend)
        isa_circuit = pm.run(qc)
        sampler = SamplerV2(mode=backend)
        job = sampler.run([isa_circuit])
        result = job.result()
        pub_result = result[0]
        # In SamplerV2, results are accessed via data.c (classic reg)
        counts = pub_result.data.c.get_counts()
        measured_bit = int(list(counts.keys())[0])

    # In B92, Bob only gets a definitive result if he measures:
    # 1 if basis was Z (meaning Alice must have sent |+>, so bit 1)
    # 1 if basis was X (meaning Alice must have sent |0>, so bit 0)
    definitive = (measured_bit == 1)
    return {
        'alice_bit': alice_bit,
        'bob_basis': bob_basis,
        'measured_bit': measured_bit,
        'definitive': definitive
    }

def simulate_e91_round(backend=None, service=None):
    """
    Simulate one round of E91 protocol (Entanglement-based).
    Uses perfect EPR pairs and measurements in randomly chosen bases.
    """
    # Let's use Z and X for simplicity in sifting.
    alice_basis = np.random.choice(['Z', 'X'])
    bob_basis = np.random.choice(['Z', 'X'])
    
    qc = QuantumCircuit(2, 2)
    qc.h(0)
    qc.cx(0, 1) # Entangle -> |00> + |11> (Phi+ state)
    
    if alice_basis == 'X':
        qc.h(0)
    qc.measure(0, 0)
    
    if bob_basis == 'X':
        qc.h(1)
    qc.measure(1, 1)
    
    if backend is None:
        provider = BasicProvider()
        sim_backend = provider.get_backend('basic_simulator')
        tqc = transpile(qc, sim_backend)
        result = sim_backend.run(tqc, shots=1).result()
        counts_dict = result.get_counts()
    else:
        pm = generate_preset_pass_manager(optimization_level=1, backend=backend)
        isa_circuit = pm.run(qc)
        sampler = SamplerV2(mode=backend)
        job = sampler.run([isa_circuit])
        result = job.result()
        pub_result = result[0]
        counts_dict = pub_result.data.c.get_counts()
    
    counts_key = list(counts_dict.keys())[0] # "00", "11", etc.
    
    # Qiskit bit order: counts_key[0] is bit 1, counts_key[1] is bit 0
    alice_res = int(counts_key[1])
    bob_res = int(counts_key[0])
    
    return {
        'alice_basis': alice_basis,
        'bob_basis': bob_basis,
        'alice_res': alice_res,
        'bob_res': bob_res,
        'match': (alice_basis == bob_basis)
    }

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

def get_available_backends(api_token=None, instance=None):
    """Fetch available backends from IBM Quantum Cloud."""
    token = api_token or os.getenv('IBM_QUANTUM_TOKEN')
    hub_instance = instance or os.getenv('IBM_QUANTUM_INSTANCE')
    if not token:
        return []
    try:
        service = QiskitRuntimeService(channel="ibm_quantum_platform", token=token, instance=hub_instance)
        backends = service.backends()
        return [b.name for b in backends]
    except Exception as e:
        print(f"Error fetching backends: {e}")
        return []

def run_on_cloud(qc, backend_name, api_token=None, instance=None):
    """Run a single quantum circuit on IBM Quantum Cloud."""
    token = api_token or os.getenv('IBM_QUANTUM_TOKEN')
    hub_instance = instance or os.getenv('IBM_QUANTUM_INSTANCE')
    if not token:
        raise ValueError("IBM Quantum Token not found.")
    
    service = QiskitRuntimeService(channel="ibm_quantum_platform", token=token, instance=hub_instance)
    backend = service.backend(backend_name)
    
    # Transpile for the specific hardware
    pm = generate_preset_pass_manager(optimization_level=1, backend=backend)
    isa_circuit = pm.run(qc)
    
    sampler = SamplerV2(mode=backend)
    job = sampler.run([isa_circuit])
    return job

def run_batch_on_cloud(circuits, backend_name, api_token=None, instance=None):
    """Run a batch of quantum circuits on IBM Quantum Cloud."""
    token = api_token or os.getenv('IBM_QUANTUM_TOKEN')
    hub_instance = instance or os.getenv('IBM_QUANTUM_INSTANCE')
    if not token:
        raise ValueError("IBM Quantum Token not found.")
    
    service = QiskitRuntimeService(channel="ibm_quantum_platform", token=token, instance=hub_instance)
    backend = service.backend(backend_name)
    
    pm = generate_preset_pass_manager(optimization_level=1, backend=backend)
    isa_circuits = [pm.run(qc) for qc in circuits]
    
    sampler = SamplerV2(mode=backend)
    job = sampler.run(isa_circuits)
    return job

def prepare_bb84_circuit(bit, alice_basis, bob_basis):
    qc = simulate_alice(bit, alice_basis)
    qc = simulate_bob(qc, bob_basis)
    return qc

def prepare_b92_circuit(alice_bit, bob_basis):
    qc = QuantumCircuit(1, 1)
    if alice_bit == 1: # Alice sends |+>
        qc.h(0)
    if bob_basis == 'Z':
        qc.measure(0, 0)
    else:
        qc.h(0)
        qc.measure(0, 0)
    return qc

def prepare_e91_circuit(alice_basis, bob_basis):
    qc = QuantumCircuit(2, 2)
    qc.h(0)
    qc.cx(0, 1)
    if alice_basis == 'X':
        qc.h(0)
    qc.measure(0, 0)
    if bob_basis == 'X':
        qc.h(1)
    qc.measure(1, 1)
    return qc
