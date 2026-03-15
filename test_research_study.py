import numpy as np
from modules.algorithm_comparison import prepare_study_circuits, analyze_batch_results
from qiskit import QuantumCircuit

class MockPubResult:
    def __init__(self, counts):
        self.data = type('Data', (), {'c': type('C', (), {'get_counts': lambda: counts})})

def test_research_study_logic():
    print("Testing Research Study Logic...")
    trials = 30
    circuits, metadata = prepare_study_circuits(trials=trials)
    
    assert len(circuits) == trials * 3
    assert len(metadata) == trials * 3
    print(f"Successfully prepared {len(circuits)} circuits.")

    # Mock job results
    # For BB84/E91, lets mock matches
    # For B92, lets mock 25% definitive
    mock_job_result = []
    for meta in metadata:
        if meta['alg'] == 'BB84' or meta['alg'] == 'E91':
            # Force match
            mock_job_result.append(MockPubResult({'0': 1}))
        else:
            # B92 definitive result (measured 1) or not (measured 0)
            res = '1' if np.random.random() < 0.25 else '0'
            mock_job_result.append(MockPubResult({res: 1}))

    results = analyze_batch_results(mock_job_result, metadata)
    print("\nBatch Analysis Results:")
    for alg, rate in results.items():
        print(f"{alg}: {rate:.2f}")

    # Realistic ranges for sifting efficiency
    assert 0.3 <= results['BB84'] <= 0.7 
    assert 0.1 <= results['B92'] <= 0.4
    assert 0.3 <= results['E91'] <= 0.7
    print("\nVerification successful!")

if __name__ == "__main__":
    test_research_study_logic()
