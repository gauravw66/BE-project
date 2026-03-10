import numpy as np

def get_parity(bits):
    """Calculate the parity of a list of bits."""
    return sum(bits) % 2

def cascade_error_correction(sifted_key, error_rate=0.1):
    """
    Perform error correction using a simplified Cascade-like protocol.
    Works on bit strings.
    """
    if isinstance(sifted_key, str):
        key = [int(b) for b in sifted_key]
    else:
        key = list(sifted_key)
    
    # Simulate errors if not already present
    # In a real scenario, Alice and Bob's keys would already differ.
    # Here, we assume 'key' is Alice's key, and we "correct" Bob's version (simulated).
    bob_key = [b ^ (1 if np.random.random() < error_rate else 0) for b in key]
    
    # Cascade Pass 1: Block parity
    block_size = max(1, int(0.73 / error_rate)) if error_rate > 0 else len(key)
    corrected_key = list(bob_key)
    
    for i in range(0, len(key), block_size):
        block_alice = key[i:i+block_size]
        block_bob = corrected_key[i:i+block_size]
        
        if get_parity(block_alice) != get_parity(block_bob):
            # Binary search to find the error in this block
            low = i
            high = min(i + block_size, len(key))
            while low < high:
                mid = (low + high) // 2
                if get_parity(key[low:mid+1]) != get_parity(corrected_key[low:mid+1]):
                    high = mid
                else:
                    low = mid + 1
            # Flip the bit at 'low' (or 'high')
            if low < len(corrected_key):
                corrected_key[low] = 1 - corrected_key[low]
    
    return "".join(map(str, corrected_key))
