# test_modules.py
"""
Run and print results from all QKD modules.
"""
from modules.qiskit_core import analyze_results
from modules.algorithm_comparison import compare_protocols
from modules.distance_fiber_attenuation import simulate_attenuation
from modules.cascade_protocol import cascade_error_correction
from modules.decoy_state_analysis import analyze_decoy_states
from modules.privacy_amplification import privacy_amplify

print("--- Qiskit Core Simulation ---")
results = analyze_results(trials=10)
print(results)

print("\n--- Algorithm Comparison ---")
protocols = compare_protocols(trials=100)
print(protocols)

print("\n--- Distance & Fiber Attenuation ---")
atten = simulate_attenuation(50)  # Example: 50 km
print(atten)

print("\n--- Cascade Protocol ---")
corrected = cascade_error_correction("1010101010")
print(corrected)

print("\n--- Decoy State Analysis ---")
decoy = analyze_decoy_states()
print(decoy)

print("\n--- Privacy Amplification ---")
amplified = privacy_amplify("1010101010", 2)
print(amplified)
