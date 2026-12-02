import os
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305

def generate_key():
    return os.urandom(32)

def encrypt(data: bytes, key: bytes):
    nonce = os.urandom(12)
    cipher = ChaCha20Poly1305(key)
    ciphertext = cipher.encrypt(nonce, data, None)
    return nonce, ciphertext

def decrypt(nonce: bytes, ciphertext: bytes, key: bytes):
    cipher = ChaCha20Poly1305(key)
    return cipher.decrypt(nonce, ciphertext, None)
