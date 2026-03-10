"""
Module: Privacy Amplification (Hashing)
Goal: Shrink the key to eliminate any partial information Eve might have gained.
"""
# ...initial code and imports...

def privacy_amplify(key, suspected_leakage):
    """
    Apply privacy amplification using SHA-256 hashing.
    Compress key to remove suspected leakage and return a bit string.
    """
    import hashlib
    # Calculate new key length in bits
    # Assuming the input key is a bit string
    new_length = max(0, len(key) - suspected_leakage)
    if new_length == 0:
        return ""
        
    # Hash the key
    hashed = hashlib.sha256(key.encode()).digest()
    
    # Convert hash to bit string
    bit_string = "".join(f"{b:08b}" for b in hashed)
    
    # Truncate to the new length
    final_key = bit_string[:new_length]
    return final_key
