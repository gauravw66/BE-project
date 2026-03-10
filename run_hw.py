import os
from dotenv import load_dotenv
from modules.qiskit_core import run_on_hardware

# Load environment variables from .env file
load_dotenv()

token = os.getenv("IBM_QUANTUM_TOKEN")
backend = os.getenv("IBM_BACKEND_NAME", "ibm_fez")
instance = os.getenv("IBM_INSTANCE")

if not token:
    print("Error: IBM_QUANTUM_TOKEN not found in .env file.")
    exit(1)

print(f"Starting QKD run on real hardware: {backend}")
if instance:
    print(f"Using instance: {instance}")

try:
    results = run_on_hardware(api_token=token, backend_name=backend, trials=5, instance=instance)
    
    print("\n--- [SUCCESS] Hardware Run Results ---")
    for r in results:
        print(f"Trial: Bit={r['bit']}, Alice_Basis={r['alice_basis']}, Bob_Basis={r['bob_basis']}, Measured={r['measured_bit']}, JobID={r['job_id']}")
except Exception as e:
    print(f"\n--- [ERROR] Hardware run failed ---")
    import traceback
    traceback.print_exc()
