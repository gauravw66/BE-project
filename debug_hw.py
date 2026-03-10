import os
from dotenv import load_dotenv
from qiskit_ibm_runtime import QiskitRuntimeService

load_dotenv()
token = os.getenv("IBM_QUANTUM_TOKEN")

print(f"DEBUG: Token starts with {token[:10]}")

# Test Case 1: Quantum Platform (Standard)
print("\n--- Test 1: ibm_quantum_platform (No instance) ---")
try:
    service = QiskitRuntimeService(channel="ibm_quantum_platform", token=token)
    print("SUCCESS: Connected to ibm_quantum_platform")
    print(f"Backends: {[b.name for b in service.backends()]}")
except Exception as e:
    print(f"FAIL: {e}")

# Test Case 2: Quantum Platform (Specific instance)
print("\n--- Test 2: ibm_quantum_platform (ibm-q/open/main) ---")
try:
    service = QiskitRuntimeService(channel="ibm_quantum_platform", token=token, instance="ibm-q/open/main")
    print("SUCCESS: Connected to ibm_quantum_platform via ibm-q/open/main")
    print(f"Backends: {[b.name for b in service.backends()]}")
except Exception as e:
    print(f"FAIL: {e}")

# Test Case 3: IBM Cloud (No instance)
print("\n--- Test 3: ibm_cloud (No instance - triggers search) ---")
try:
    service = QiskitRuntimeService(channel="ibm_cloud", token=token)
    print("SUCCESS: Connected to ibm_cloud")
    print(f"Backends: {[b.name for b in service.backends()]}")
except Exception as e:
    print(f"FAIL: {e}")
