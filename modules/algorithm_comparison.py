import numpy as np
from modules.qiskit_core import (
    simulate_bb84_round, simulate_b92_round, simulate_e91_round,
    prepare_bb84_circuit, prepare_b92_circuit, prepare_e91_circuit
)

def prepare_study_circuits(trials=100):
    """Prepare a batch of circuits for a comparative study."""
    circuits = []
    metadata = []
    
    # BB84
    for _ in range(trials):
        bit = np.random.randint(0, 2)
        alice_basis = np.random.choice(['Z', 'X'])
        bob_basis = np.random.choice(['Z', 'X'])
        circuits.append(prepare_bb84_circuit(bit, alice_basis, bob_basis))
        metadata.append({'alg': 'BB84', 'bit': bit, 'alice_basis': alice_basis, 'bob_basis': bob_basis})
        
    # B92
    for _ in range(trials):
        bit = np.random.randint(0, 2)
        bob_basis = np.random.choice(['Z', 'X'])
        circuits.append(prepare_b92_circuit(bit, bob_basis))
        metadata.append({'alg': 'B92', 'alice_bit': bit, 'bob_basis': bob_basis})
        
    # E91
    for _ in range(trials):
        alice_basis = np.random.choice(['Z', 'X'])
        bob_basis = np.random.choice(['Z', 'X'])
        circuits.append(prepare_e91_circuit(alice_basis, bob_basis))
        metadata.append({'alg': 'E91', 'alice_basis': alice_basis, 'bob_basis': bob_basis})
        
    return circuits, metadata

def analyze_batch_results(job_result, metadata):
    """Analyze results from a batch job."""
    bb84_matches = 0
    b92_definitives = 0
    e91_matches = 0
    trials_per_alg = len(metadata) // 3
    
    for i, meta in enumerate(metadata):
        pub_result = job_result[i]
        counts = pub_result.data.c.get_counts()
        measured_bit = int(list(counts.keys())[0])
        
        if meta['alg'] == 'BB84':
            if meta['alice_basis'] == meta['bob_basis']:
                bb84_matches += 1
        elif meta['alg'] == 'B92':
            if measured_bit == 1:
                b92_definitives += 1
        elif meta['alg'] == 'E91':
            if meta['alice_basis'] == meta['bob_basis']:
                e91_matches += 1
                
    return {
        'BB84': bb84_matches / trials_per_alg,
        'B92': b92_definitives / trials_per_alg,
        'E91': e91_matches / trials_per_alg
    }

def simulate_bb84(trials=100, backend=None):
    """
    Simulate BB84 protocol using Qiskit.
    Efficiency: ~50% (basis matching).
    """
    match_count = 0
    for _ in range(trials):
        res = simulate_bb84_round(backend=backend)
        if res['match']:
            match_count += 1
    return match_count / trials

def simulate_b92(trials=100, backend=None):
    """
    Simulate B92 protocol using Qiskit.
    Efficiency: ~25% (Bob only detects when he chooses the 'wrong' basis for Alice's state).
    """
    definitive_count = 0
    for _ in range(trials):
        res = simulate_b92_round(backend=backend)
        if res['definitive']:
            definitive_count += 1
    return definitive_count / trials

def simulate_e91(trials=100, backend=None):
    """
    Simulate E91 protocol using Qiskit.
    Efficiency: ~50% sifting for key generation if using Z/X bases.
    """
    match_count = 0
    for _ in range(trials):
        res = simulate_e91_round(backend=backend)
        if res['match']:
            match_count += 1
    return match_count / trials

def compare_protocols(trials=100, backend=None):
    """Compare BB84, B92, and E91 protocols and return their sifted key rates."""
    return {
        'BB84': simulate_bb84(trials, backend=backend),
        'B92': simulate_b92(trials, backend=backend),
        'E91': simulate_e91(trials, backend=backend)
    }
