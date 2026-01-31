"""
Password hashing utilities using bcrypt.

Security considerations:
- Uses bcrypt with a cost factor of 12
- Constant-time comparison to prevent timing attacks
- Suitable for both user passwords and agent tokens
"""

import bcrypt

# Configuration
BCRYPT_ROUNDS = 12


def hash_password(password: str) -> str:
    """
    Hash a password using bcrypt.
    
    Args:
        password: The plaintext password to hash.
        
    Returns:
        The bcrypt hash of the password.
    """
    password_bytes = password.encode('utf-8')
    salt = bcrypt.gensalt(rounds=BCRYPT_ROUNDS)
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode('utf-8')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a password against a hash.
    
    Uses constant-time comparison to prevent timing attacks.
    
    Args:
        plain_password: The plaintext password to verify.
        hashed_password: The bcrypt hash to verify against.
        
    Returns:
        True if the password matches, False otherwise.
    """
    password_bytes = plain_password.encode('utf-8')
    hashed_bytes = hashed_password.encode('utf-8')
    try:
        return bcrypt.checkpw(password_bytes, hashed_bytes)
    except ValueError:
        return False


def hash_token(token: str) -> str:
    """
    Hash an agent token using bcrypt.
    
    This is essentially the same as password hashing but
    semantically distinct for clarity.
    
    Args:
        token: The plaintext token to hash.
        
    Returns:
        The bcrypt hash of the token.
    """
    return hash_password(token)


def verify_token(plain_token: str, hashed_token: str) -> bool:
    """
    Verify an agent token against a hash.
    
    Args:
        plain_token: The plaintext token to verify.
        hashed_token: The bcrypt hash to verify against.
        
    Returns:
        True if the token matches, False otherwise.
    """
    return verify_password(plain_token, hashed_token)
