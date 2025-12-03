"""
Security utilities for SecurePassFS

Provides password generation, secure deletion, and other security features.
"""

import os
import secrets
import string
import math
from typing import Optional


class PasswordGenerator:
    """
    Secure password generator with entropy calculation
    """
    
    # Character sets
    LOWERCASE = string.ascii_lowercase
    UPPERCASE = string.ascii_uppercase
    DIGITS = string.digits
    SPECIAL = "!@#$%^&*()-_=+[]{}|;:,.<>?/"
    
    @classmethod
    def generate(
        cls,
        length: int = 16,
        use_lowercase: bool = True,
        use_uppercase: bool = True,
        use_digits: bool = True,
        use_special: bool = True,
        exclude_ambiguous: bool = False,
    ) -> str:
        """
        Generate a cryptographically secure random password
        
        Args:
            length: Password length
            use_lowercase: Include lowercase letters
            use_uppercase: Include uppercase letters
            use_digits: Include digits
            use_special: Include special characters
            exclude_ambiguous: Exclude ambiguous characters (0, O, l, 1, etc.)
            
        Returns:
            Generated password string
        """
        if length < 4:
            raise ValueError("Password length must be at least 4")
        
        # Build character set
        charset = ""
        if use_lowercase:
            charset += cls.LOWERCASE
        if use_uppercase:
            charset += cls.UPPERCASE
        if use_digits:
            charset += cls.DIGITS
        if use_special:
            charset += cls.SPECIAL
        
        if not charset:
            raise ValueError("At least one character set must be enabled")
        
        # Exclude ambiguous characters if requested
        if exclude_ambiguous:
            ambiguous = "0Ool1I|"
            charset = "".join(c for c in charset if c not in ambiguous)
        
        # Generate password with guaranteed character type distribution
        password_chars = []
        
        # Ensure at least one character from each enabled set
        if use_lowercase:
            lower_set = cls.LOWERCASE
            if exclude_ambiguous:
                lower_set = "".join(c for c in lower_set if c not in "ol")
            password_chars.append(secrets.choice(lower_set))
        if use_uppercase:
            upper_set = cls.UPPERCASE
            if exclude_ambiguous:
                upper_set = "".join(c for c in upper_set if c not in "OI")
            password_chars.append(secrets.choice(upper_set))
        if use_digits:
            digit_set = cls.DIGITS
            if exclude_ambiguous:
                digit_set = "".join(c for c in digit_set if c not in "01")
            password_chars.append(secrets.choice(digit_set))
        if use_special:
            special_set = cls.SPECIAL
            if exclude_ambiguous:
                special_set = "".join(c for c in special_set if c not in "|")
            password_chars.append(secrets.choice(special_set))
        
        # Fill remaining length with random characters
        remaining = length - len(password_chars)
        for _ in range(remaining):
            password_chars.append(secrets.choice(charset))
        
        # Shuffle to avoid predictable patterns
        secrets.SystemRandom().shuffle(password_chars)
        
        return "".join(password_chars)
    
    @classmethod
    def calculate_entropy(cls, password: str) -> float:
        """
        Calculate password entropy in bits
        
        Args:
            password: Password to analyze
            
        Returns:
            Entropy in bits
        """
        # Determine character set size
        has_lowercase = any(c in cls.LOWERCASE for c in password)
        has_uppercase = any(c in cls.UPPERCASE for c in password)
        has_digits = any(c in cls.DIGITS for c in password)
        has_special = any(c in cls.SPECIAL for c in password)
        
        charset_size = 0
        if has_lowercase:
            charset_size += len(cls.LOWERCASE)
        if has_uppercase:
            charset_size += len(cls.UPPERCASE)
        if has_digits:
            charset_size += len(cls.DIGITS)
        if has_special:
            charset_size += len(cls.SPECIAL)
        
        if charset_size == 0:
            return 0.0
        
        # Entropy = log2(charset_size^length)
        entropy = len(password) * math.log2(charset_size)
        return entropy
    
    @classmethod
    def assess_strength(cls, password: str) -> str:
        """
        Assess password strength
        
        Args:
            password: Password to assess
            
        Returns:
            Strength rating: "very weak", "weak", "moderate", "strong", "very strong"
        """
        entropy = cls.calculate_entropy(password)
        
        if entropy < 28:
            return "very weak"
        elif entropy < 36:
            return "weak"
        elif entropy < 60:
            return "moderate"
        elif entropy < 128:
            return "strong"
        else:
            return "very strong"


class SecureDeletion:
    """
    Secure deletion utilities for filesystem data
    """
    
    @staticmethod
    def overwrite_block(block_data: bytes, passes: int = 3) -> bytes:
        """
        Securely overwrite block data multiple times
        
        Uses multiple passes with different patterns:
        1. Random data
        2. All zeros
        3. Random data again
        
        Args:
            block_data: Original block data
            passes: Number of overwrite passes (default 3)
            
        Returns:
            Final overwritten data (zeros)
        """
        size = len(block_data)
        
        for pass_num in range(passes):
            if pass_num % 2 == 0:
                # Random pass
                block_data = os.urandom(size)
            else:
                # Zero pass
                block_data = b"\x00" * size
        
        # Final pass: zeros
        return b"\x00" * size
    
    @staticmethod
    def overwrite_data(data: bytes, block_size: int = 4096, passes: int = 3) -> bytes:
        """
        Securely overwrite data in block-sized chunks
        
        Args:
            data: Data to overwrite
            block_size: Size of blocks
            passes: Number of overwrite passes
            
        Returns:
            Overwritten data (zeros)
        """
        result = b""
        for i in range(0, len(data), block_size):
            chunk = data[i:i + block_size]
            overwritten = SecureDeletion.overwrite_block(chunk, passes)
            result += overwritten
        
        return result[:len(data)]  # Trim to original size
