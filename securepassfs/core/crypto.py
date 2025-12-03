"""
Cryptographic operations for SecurePassFS

Handles key derivation, encryption, and decryption.
"""

import os
from typing import Tuple
from argon2 import PasswordHasher
from argon2.low_level import hash_secret_raw, Type
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
try:
    from nacl.secret import SecretBox
    from nacl.utils import random as nacl_random
    USE_NACL = True
except ImportError:
    USE_NACL = False
from ..utils.constants import (
    ARGON2_TIME_COST,
    ARGON2_MEMORY_COST,
    ARGON2_PARALLELISM,
    KEY_SIZE,
    NONCE_SIZE,
    TAG_SIZE,
)


class CryptoManager:
    """
    Manages all cryptographic operations for SecurePassFS
    """
    
    def __init__(self, master_key: bytes):
        """
        Initialize crypto manager with master key
        
        Args:
            master_key: 32-byte master encryption key
        """
        if len(master_key) != KEY_SIZE:
            raise ValueError(f"Master key must be {KEY_SIZE} bytes")
        
        self.master_key = master_key
        # Use NaCl's SecretBox (XSalsa20-Poly1305) for 24-byte nonce support
        if USE_NACL:
            self.cipher = SecretBox(master_key)
        else:
            raise RuntimeError("PyNaCl not available")
    
    @staticmethod
    def derive_key_from_passphrase(passphrase: str, salt: bytes) -> bytes:
        """
        Derive a master key from passphrase using Argon2id
        
        Args:
            passphrase: User's passphrase
            salt: Random salt for key derivation
        
        Returns:
            32-byte derived key
        """
        if len(salt) < 16:
            raise ValueError("Salt must be at least 16 bytes")
        
        # Use Argon2id for key derivation
        key = hash_secret_raw(
            secret=passphrase.encode("utf-8"),
            salt=salt,
            time_cost=ARGON2_TIME_COST,
            memory_cost=ARGON2_MEMORY_COST,
            parallelism=ARGON2_PARALLELISM,
            hash_len=KEY_SIZE,
            type=Type.ID,  # Argon2id
        )
        
        return key
    
    def encrypt_block(self, plaintext: bytes, nonce: bytes) -> bytes:
        """
        Encrypt a data block with authenticated encryption
        
        Args:
            plaintext: Data to encrypt
            nonce: 24-byte nonce (must be unique per encryption)
        
        Returns:
            Nonce + ciphertext with authentication tag appended
        """
        if len(nonce) != NONCE_SIZE:
            raise ValueError(f"Nonce must be {NONCE_SIZE} bytes")
        
        # XSalsa20-Poly1305 encryption via NaCl
        # NaCl's encrypt() returns: nonce + ciphertext
        from nacl.utils import EncryptedMessage
        ciphertext = self.cipher.encrypt(plaintext, nonce)
        
        # Return just the ciphertext part (nonce is already prepended by NaCl)
        return bytes(ciphertext)
    
    def decrypt_block(self, ciphertext: bytes, nonce: bytes = None) -> bytes:
        """
        Decrypt and verify a data block
        
        Args:
            ciphertext: Nonce + encrypted data with authentication tag (from encrypt_block)
            nonce: Not used (nonce is extracted from ciphertext)
        
        Returns:
            Decrypted plaintext
        
        Raises:
            nacl.exceptions.CryptoError: If authentication fails
        """
        # XSalsa20-Poly1305 decryption via NaCl
        # NaCl's decrypt() expects nonce + ciphertext
        plaintext = self.cipher.decrypt(ciphertext)
        
        return bytes(plaintext)
    
    def derive_per_inode_key(self, inode_nonce: bytes) -> bytes:
        """
        Derive a per-inode key from master key and inode nonce
        This provides cryptographic isolation between files
        
        Args:
            inode_nonce: Unique nonce for this inode
        
        Returns:
            32-byte derived key
        """
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.kdf.hkdf import HKDF
        
        # Use HKDF to derive per-inode key
        hkdf = HKDF(
            algorithm=hashes.SHA256(),
            length=KEY_SIZE,
            salt=None,
            info=b"securepassfs-inode-key",
        )
        
        derived_key = hkdf.derive(self.master_key + inode_nonce)
        return derived_key
    
    @staticmethod
    def generate_nonce() -> bytes:
        """Generate a random nonce"""
        return os.urandom(NONCE_SIZE)
    
    @staticmethod
    def generate_salt() -> bytes:
        """Generate a random salt for key derivation"""
        return os.urandom(32)
    
    def __del__(self):
        """Zero out master key on deletion"""
        if hasattr(self, "master_key"):
            # Attempt to zero the key in memory
            # Note: Python's garbage collector may make this ineffective
            self.master_key = b"\x00" * KEY_SIZE


def secure_compare(a: bytes, b: bytes) -> bool:
    """
    Constant-time comparison to prevent timing attacks
    
    Args:
        a: First byte string
        b: Second byte string
    
    Returns:
        True if equal, False otherwise
    """
    from hmac import compare_digest
    return compare_digest(a, b)
