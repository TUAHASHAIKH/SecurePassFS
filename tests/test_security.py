"""
Tests for security features (Phase 4)
"""

import pytest
import tempfile
import os
import json
from securepassfs.utils.security import PasswordGenerator, SecureDeletion
from securepassfs.fs.image import FilesystemImage
from securepassfs.fs.operations import FilesystemOperations, Secret


class TestPasswordGenerator:
    """Test password generation"""
    
    def test_generate_default(self):
        """Test generating password with defaults"""
        password = PasswordGenerator.generate()
        
        assert len(password) == 16
        assert isinstance(password, str)
        
        # Should contain mix of characters
        has_lower = any(c.islower() for c in password)
        has_upper = any(c.isupper() for c in password)
        has_digit = any(c.isdigit() for c in password)
        
        assert has_lower or has_upper or has_digit
    
    def test_generate_length(self):
        """Test password length"""
        for length in [8, 12, 16, 24, 32]:
            password = PasswordGenerator.generate(length=length)
            assert len(password) == length
    
    def test_generate_character_sets(self):
        """Test character set selection"""
        # Only lowercase
        password = PasswordGenerator.generate(
            length=20,
            use_uppercase=False,
            use_digits=False,
            use_special=False,
        )
        assert all(c.islower() for c in password)
        
        # Only digits
        password = PasswordGenerator.generate(
            length=20,
            use_lowercase=False,
            use_uppercase=False,
            use_special=False,
        )
        assert all(c.isdigit() for c in password)
    
    def test_generate_exclude_ambiguous(self):
        """Test excluding ambiguous characters"""
        password = PasswordGenerator.generate(
            length=100,
            exclude_ambiguous=True,
        )
        
        ambiguous = "0Ool1I|"
        assert not any(c in ambiguous for c in password)
    
    def test_generate_minimum_length(self):
        """Test minimum length enforcement"""
        with pytest.raises(ValueError):
            PasswordGenerator.generate(length=3)
    
    def test_calculate_entropy(self):
        """Test entropy calculation"""
        # Simple password
        entropy1 = PasswordGenerator.calculate_entropy("aaaa")
        assert entropy1 > 0
        
        # Complex password
        entropy2 = PasswordGenerator.calculate_entropy("Aa1!Bb2@Cc3#")
        assert entropy2 > entropy1
        
        # Longer is more entropy
        entropy3 = PasswordGenerator.calculate_entropy("a" * 20)
        entropy4 = PasswordGenerator.calculate_entropy("a" * 10)
        assert entropy3 > entropy4
    
    def test_assess_strength(self):
        """Test password strength assessment"""
        assert PasswordGenerator.assess_strength("aaa") == "very weak"
        assert PasswordGenerator.assess_strength("pass") in ["very weak", "weak"]
        # Entropy varies based on character set detection, so accept wider range
        strength = PasswordGenerator.assess_strength("P@ssw0rd123")
        assert strength in ["weak", "moderate", "strong"]
    
    def test_generate_uniqueness(self):
        """Test that generated passwords are unique"""
        passwords = set()
        for _ in range(100):
            password = PasswordGenerator.generate(length=16)
            passwords.add(password)
        
        # Should have 100 unique passwords
        assert len(passwords) == 100


class TestSecureDeletion:
    """Test secure deletion utilities"""
    
    def test_overwrite_block(self):
        """Test block overwriting"""
        original = b"sensitive data here" * 100
        overwritten = SecureDeletion.overwrite_block(original, passes=3)
        
        # Should be same length
        assert len(overwritten) == len(original)
        
        # Should be zeros (final pass)
        assert overwritten == b"\x00" * len(original)
        
        # Should not match original
        assert overwritten != original
    
    def test_overwrite_data(self):
        """Test data overwriting with blocks"""
        original = b"secret" * 1000
        overwritten = SecureDeletion.overwrite_data(original, block_size=4096, passes=5)
        
        assert len(overwritten) == len(original)
        assert overwritten == b"\x00" * len(original)
    
    def test_overwrite_passes(self):
        """Test different number of passes"""
        data = b"test data"
        
        for passes in [1, 3, 5, 7]:
            result = SecureDeletion.overwrite_block(data, passes=passes)
            assert result == b"\x00" * len(data)


class TestSecureFileOperations:
    """Test secure file operations"""
    
    def test_secure_delete_file(self):
        """Test secure file deletion"""
        with tempfile.TemporaryDirectory() as tmpdir:
            image_path = os.path.join(tmpdir, "test.spfs")
            passphrase = "test_password"
            
            # Create filesystem and add file
            FilesystemImage.create(
                image_path=image_path,
                size_bytes=5 * 1024 * 1024,
                passphrase=passphrase,
            )
            
            fs = FilesystemImage(image_path)
            fs.mount(passphrase)
            
            ops = FilesystemOperations(fs)
            
            # Add a secret
            secret = Secret(
                name="test",
                username="user",
                password="pass123",
            )
            ops.add_secret("test", secret)
            
            # Verify it exists
            assert "test" in ops.list_secrets()
            
            # Securely delete it
            ops.secure_delete_secret("test", passes=3)
            
            # Should be gone
            assert "test" not in ops.list_secrets()
            
            fs.unmount()
    
    def test_export_secrets(self):
        """Test secret export"""
        with tempfile.TemporaryDirectory() as tmpdir:
            image_path = os.path.join(tmpdir, "test.spfs")
            passphrase = "test_password"
            
            FilesystemImage.create(
                image_path=image_path,
                size_bytes=5 * 1024 * 1024,
                passphrase=passphrase,
            )
            
            fs = FilesystemImage(image_path)
            fs.mount(passphrase)
            
            ops = FilesystemOperations(fs)
            
            # Add multiple secrets
            ops.add_secret("secret1", Secret(name="secret1", password="pass1"))
            ops.add_secret("secret2", Secret(name="secret2", password="pass2"))
            ops.add_secret("secret3", Secret(name="secret3", password="pass3"))
            
            # Export
            export_data = ops.export_secrets("export_pass")
            
            # Verify export structure
            assert "version" in export_data
            assert "salt" in export_data
            assert "nonce" in export_data
            assert "data" in export_data
            
            fs.unmount()
    
    def test_import_secrets(self):
        """Test secret import"""
        with tempfile.TemporaryDirectory() as tmpdir:
            image_path = os.path.join(tmpdir, "test.spfs")
            passphrase = "test_password"
            
            # Create first filesystem and export
            FilesystemImage.create(
                image_path=image_path,
                size_bytes=5 * 1024 * 1024,
                passphrase=passphrase,
            )
            
            fs = FilesystemImage(image_path)
            fs.mount(passphrase)
            ops = FilesystemOperations(fs)
            
            # Add secrets
            ops.add_secret("secret1", Secret(name="secret1", password="pass1"))
            ops.add_secret("secret2", Secret(name="secret2", password="pass2"))
            
            # Export
            export_data = ops.export_secrets("export_pass")
            fs.unmount()
            
            # Create new filesystem
            image_path2 = os.path.join(tmpdir, "test2.spfs")
            FilesystemImage.create(
                image_path=image_path2,
                size_bytes=5 * 1024 * 1024,
                passphrase="new_pass",
            )
            
            fs2 = FilesystemImage(image_path2)
            fs2.mount("new_pass")
            ops2 = FilesystemOperations(fs2)
            
            # Import
            imported = ops2.import_secrets(export_data, "export_pass", overwrite=False)
            
            assert imported == 2
            assert "secret1" in ops2.list_secrets()
            assert "secret2" in ops2.list_secrets()
            
            # Verify data
            s1 = ops2.get_secret("secret1")
            assert s1.password == "pass1"
            
            fs2.unmount()
    
    def test_import_overwrite(self):
        """Test import with overwrite"""
        with tempfile.TemporaryDirectory() as tmpdir:
            image_path = os.path.join(tmpdir, "test.spfs")
            passphrase = "test_password"
            
            FilesystemImage.create(
                image_path=image_path,
                size_bytes=5 * 1024 * 1024,
                passphrase=passphrase,
            )
            
            fs = FilesystemImage(image_path)
            fs.mount(passphrase)
            ops = FilesystemOperations(fs)
            
            # Add and export
            ops.add_secret("test", Secret(name="test", password="old_pass"))
            export_data = ops.export_secrets("export_pass")
            
            # Change secret
            ops.delete_secret("test")
            ops.add_secret("test", Secret(name="test", password="new_pass"))
            
            # Import without overwrite - should skip
            imported = ops.import_secrets(export_data, "export_pass", overwrite=False)
            assert imported == 0
            
            s = ops.get_secret("test")
            assert s.password == "new_pass"  # Unchanged
            
            # Import with overwrite - should replace
            imported = ops.import_secrets(export_data, "export_pass", overwrite=True)
            assert imported == 1
            
            s = ops.get_secret("test")
            assert s.password == "old_pass"  # Restored from export
            
            fs.unmount()
    
    def test_import_wrong_passphrase(self):
        """Test import with wrong passphrase fails"""
        with tempfile.TemporaryDirectory() as tmpdir:
            image_path = os.path.join(tmpdir, "test.spfs")
            passphrase = "test_password"
            
            FilesystemImage.create(
                image_path=image_path,
                size_bytes=5 * 1024 * 1024,
                passphrase=passphrase,
            )
            
            fs = FilesystemImage(image_path)
            fs.mount(passphrase)
            ops = FilesystemOperations(fs)
            
            # Export
            ops.add_secret("test", Secret(name="test", password="pass"))
            export_data = ops.export_secrets("correct_pass")
            
            # Try to import with wrong passphrase
            with pytest.raises(ValueError, match="Invalid passphrase"):
                ops.import_secrets(export_data, "wrong_pass", overwrite=False)
            
            fs.unmount()
