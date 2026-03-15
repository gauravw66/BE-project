import sys
import os

# Add the current directory to sys.path to import modules
sys.path.append(os.getcwd())

import numpy as np
from modules.algorithm_comparison import simulate_bb84, simulate_b92, simulate_e91

def test_protocols():
    trials = 50
    print(f"Running tests with {trials} trials...")
    
    try:
        bb84_rate = simulate_bb84(trials)
        print(f"BB84 Sifted Rate: {bb84_rate:.2f} (Expected ~0.5)")
        
        b92_rate = simulate_b92(trials)
        print(f"B92 Sifted Rate: {b92_rate:.2f} (Expected ~0.25)")
        
        e91_rate = simulate_e91(trials)
        print(f"E91 Sifted Rate: {e91_rate:.2f} (Expected ~0.5)")
        
        print("\nAll simulations executed successfully!")
        
    except Exception as e:
        print(f"\nError during simulation: {e}")
        sys.exit(1)

if __name__ == "__main__":
    test_protocols()
