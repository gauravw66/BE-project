"""
Module: Distance & Fiber Attenuation
Goal: Simulate physical limitations of fiber optic communication.
"""
# ...initial code and imports...

def simulate_attenuation(distance_km):
    """
    Simulate signal attenuation and QBER over fiber distance.
    Standard fiber attenuation: 0.2 dB/km
    Includes a basic noise floor for QBER.
    """
    attenuation_db = 0.2 * distance_km
    signal_ratio = 10 ** (-attenuation_db / 10)
    
    # QBER rises as signal drops; more realistic model with noise floor
    # e_0 is the error rate of background noise, typically 0.5 for random noise
    # e_det is the intrinsic error of the detectors
    intrinsic_qber = 0.01
    noise_qber = 0.5 * (1 - signal_ratio)
    qber = min(0.5, intrinsic_qber + noise_qber * 0.1) 
    
    return {
        'distance_km': distance_km,
        'attenuation_db': attenuation_db,
        'signal_ratio': signal_ratio,
        'qber': qber
    }
