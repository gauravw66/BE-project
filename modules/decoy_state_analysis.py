import numpy as np

def analyze_decoy_states(trials=1000, signal_mu=0.5, decoy_v=0.1):
    """
    Analyze decoy states to detect PNS attacks.
    Alice sends signal pulses (mu) and decoy pulses (v).
    Detects if detection rates deviate significantly from expected statistics.
    """
    # Expected detection rates (simplified model)
    # Signal: P_click_signal = 1 - exp(-mu)
    # Decoy: P_click_decoy = 1 - exp(-v)
    
    # Simulate Eve's attack: Eve steals photons from multi-photon pulses.
    # This reduces detection rates of signal pulses more than decoy pulses (statistically).
    eve_present = np.random.random() < 0.3
    
    # Simulate detection counts
    signal_detections = 0
    decoy_detections = 0
    
    for _ in range(trials):
        # Alice sends signal
        if np.random.random() < (1 - np.exp(-signal_mu)):
            if not (eve_present and np.random.random() < 0.2): # Eve steals 20%
                signal_detections += 1
        
        # Alice sends decoy
        if np.random.random() < (1 - np.exp(-decoy_v)):
            if not (eve_present and np.random.random() < 0.1): # Eve steals less from weaker decoys
                decoy_detections += 1
                
    # Calculate yield
    yield_signal = signal_detections / trials
    yield_decoy = decoy_detections / trials
    
    # Heuristic detection: if the ratio of yields deviates too much
    # ratio = yield_decoy / yield_signal
    # For mu=0.5, v=0.1, expected ratio ~ (1-exp(-0.1))/(1-exp(-0.5)) ~ 0.095/0.393 ~ 0.24
    expected_ratio = (1 - np.exp(-decoy_v)) / (1 - np.exp(-signal_mu))
    observed_ratio = yield_decoy / yield_signal if yield_signal > 0 else 0
    
    # If Eve is present, she changes the multi-photon statistics
    # This is a very simplified model for demonstration
    decoy_detected = abs(observed_ratio - expected_ratio) > 0.05
    
    return {
        'trials': trials,
        'signal_yield': yield_signal,
        'decoy_yield': yield_decoy,
        'observed_ratio': observed_ratio,
        'expected_ratio': expected_ratio,
        'decoy_detected': decoy_detected,
        'eve_present': eve_present
    }
