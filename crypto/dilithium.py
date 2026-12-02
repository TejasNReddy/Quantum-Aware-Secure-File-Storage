import hmac
from utils.hash import sha3_256

def generate_keys():
    public_key = sha3_256(b"PUB")
    private_key = sha3_256(b"PRIV")
    return public_key, private_key

def sign(message, private_key):
    return hmac.new(private_key, message, digestmod="sha3_256").digest()

def verify(message, signature, public_key):
    expected = hmac.new(public_key, message, digestmod="sha3_256").digest()
    return hmac.compare_digest(signature, expected)
