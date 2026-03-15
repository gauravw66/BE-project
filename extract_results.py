import os
import pandas as pd
from qiskit_ibm_runtime import QiskitRuntimeService
from dotenv import load_dotenv

# 1. Load your IBM Quantum credentials from the .env file
load_dotenv()
token = os.getenv('IBM_QUANTUM_TOKEN')
instance = 'crn:v1:bluemix:public:quantum-computing:us-east:a/4db96f4271484ebdbc91c70e2683ad28:9476f50e-2eaa-4236-a956-1a3323b6ca1f::'

if not token:
    print("Error: IBM_QUANTUM_TOKEN not found in .env. Please make sure you entered it in the app sidebar.")
    exit()

print("Connecting to IBM Quantum and fetching job results...")
try:
    service = QiskitRuntimeService(channel='ibm_quantum_platform', token=token, instance=instance)
    job = service.job('d6rb7s7r88ds73ddavi0')
    job_result = job.result()
except Exception as e:
    print(f"Error connecting to IBM Quantum: {e}")
    exit()

# 2. Process all 300 PUBs into a structured list
all_data = []

print("Processing 300 PUB results...")
# Mapping: 0-99 BB84, 100-199 B92, 200-299 E91
for idx in range(300):
    alg = "BB84" if idx < 100 else ("B92" if idx < 200 else "E91")
    try:
        # Get data for the PUB
        data_dict = job_result[idx].data
        # Standardize register name (usually 'c', but fallback to first available)
        reg_name = 'c' if hasattr(data_dict, 'c') else list(data_dict.__dict__.keys())[0]
        counts = getattr(data_dict, reg_name).get_counts()
        
        total = sum(counts.values())
        
        if alg == "E91":
            # E91 has 2 bits: '00', '01', '10', '11'
            c00 = counts.get('00', 0)
            c11 = counts.get('11', 0)
            c01 = counts.get('01', 0)
            c10 = counts.get('10', 0)
            
            # Correlation is where bits match (00 or 11)
            corr = c00 + c11
            
            all_data.append({
                "Trial Index": idx,
                "Algorithm": alg,
                "Outcome 0/00": c00,
                "Outcome 1/11": c11,
                "Outcome 01": c01,
                "Outcome 10": c10,
                "Total Shots": total,
                "Correlation Ratio (Matches/Total)": corr / total if total > 0 else 0
            })
        else:
            # BB84 and B92 have 1 bit: '0', '1'
            zeros = counts.get('0', 0)
            ones = counts.get('1', 0)
            
            all_data.append({
                "Trial Index": idx,
                "Algorithm": alg,
                "Outcome 0/00": zeros,
                "Outcome 1/11": ones,
                "Outcome 01": "-",
                "Outcome 10": "-",
                "Total Shots": total,
                "Correlation Ratio (Matches/Total)": ones / total if total > 0 else 0
            })
            
    except Exception as e:
        print(f"Warning: Could not process index {idx}: {e}")

# 3. Export to Excel
if all_data:
    df = pd.DataFrame(all_data)
    # Rename for clarity in Research Paper
    df.rename(columns={"Correlation Ratio (Matches/Total)": "Efficiency/Correlation Ratio"}, inplace=True)
    output_file = "quantum_research_results.xlsx"
    df.to_excel(output_file, index=False)
    print(f"\nSuccess! Results exported to: {output_file}")
    print("Columns explained:")
    print("- Outcome 0/00: Count of result '0' (BB84/B92) or '00' (E91)")
    print("- Outcome 1/11: Count of result '1' (BB84/B92) or '11' (E91)")
    print("- Efficiency/Correlation Ratio: Ratio of successful outcomes or correlated bits.")
else:
    print("No data extracted. Check your job status.")