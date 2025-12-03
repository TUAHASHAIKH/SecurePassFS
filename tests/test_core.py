"""
Unit tests for core data structures
"""

import pytest
from securepassfs.core import Superblock, Inode, BlockBitmap, CryptoManager
from securepassfs.utils.constants import (
    MAGIC_NUMBER,
    VERSION,
    INODE_TYPE_FILE,
    INODE_TYPE_DIRECTORY,
)


class TestSuperblock:
    """Test Superblock serialization and validation"""
    
    def test_create_superblock(self):
        """Test superblock creation"""
        sb = Superblock(
            block_size=4096,
            total_blocks=1000,
            total_inodes=100,
        )
        
        assert sb.magic == MAGIC_NUMBER
        assert sb.version == VERSION
        assert sb.block_size == 4096
        assert sb.total_blocks == 1000
        assert sb.total_inodes == 100
    
    def test_superblock_serialization(self):
        """Test superblock serialize/deserialize"""
        sb1 = Superblock(
            block_size=4096,
            total_blocks=1000,
            total_inodes=100,
        )
        
        # Serialize
        data = sb1.serialize()
        assert len(data) == Superblock.SUPERBLOCK_SIZE
        
        # Deserialize
        sb2 = Superblock.deserialize(data)
        
        assert sb2.magic == sb1.magic
        assert sb2.version == sb1.version
        assert sb2.block_size == sb1.block_size
        assert sb2.total_blocks == sb1.total_blocks
        assert sb2.total_inodes == sb1.total_inodes
    
    def test_superblock_validation(self):
        """Test superblock validation"""
        sb = Superblock(
            block_size=4096,
            total_blocks=1000,
            total_inodes=100,
        )
        
        assert sb.validate() is True
        
        # Invalid magic number
        sb.magic = b"XXXX"
        assert sb.validate() is False


class TestInode:
    """Test Inode functionality"""
    
    def test_create_inode(self):
        """Test inode creation"""
        inode = Inode(inode_type=INODE_TYPE_FILE, size=1024)
        
        assert inode.is_file() is True
        assert inode.is_directory() is False
        assert inode.size == 1024
        assert len(inode.nonce) == 24
    
    def test_inode_serialization(self):
        """Test inode serialize/deserialize"""
        inode1 = Inode(inode_type=INODE_TYPE_DIRECTORY, size=0)
        inode1.add_block(42)
        inode1.add_block(100)
        
        # Serialize
        data = inode1.serialize()
        assert len(data) == Inode.INODE_SIZE
        
        # Deserialize
        inode2 = Inode.deserialize(data)
        
        assert inode2.inode_type == inode1.inode_type
        assert inode2.size == inode1.size
        assert inode2.block_count == inode1.block_count
        assert inode2.get_blocks() == inode1.get_blocks()
    
    def test_add_blocks(self):
        """Test adding blocks to inode"""
        inode = Inode()
        
        assert inode.add_block(10) is True
        assert inode.add_block(20) is True
        assert inode.block_count == 2
        assert inode.get_blocks() == [10, 20]


class TestBlockBitmap:
    """Test BlockBitmap allocation"""
    
    def test_create_bitmap(self):
        """Test bitmap creation"""
        bitmap = BlockBitmap(total_blocks=1000, block_size=4096)
        
        assert bitmap.total_blocks == 1000
        assert bitmap.get_free_count() == 1000
        assert bitmap.get_used_count() == 0
    
    def test_allocate_block(self):
        """Test block allocation"""
        bitmap = BlockBitmap(total_blocks=100, block_size=4096)
        
        # Allocate specific block
        block = bitmap.allocate_block(10)
        assert block == 10
        assert bitmap.is_allocated(10) is True
        assert bitmap.get_free_count() == 99
        
        # Allocate first available
        block = bitmap.allocate_block()
        assert block is not None
        assert bitmap.is_allocated(block) is True
    
    def test_free_block(self):
        """Test block freeing"""
        bitmap = BlockBitmap(total_blocks=100, block_size=4096)
        
        block = bitmap.allocate_block(50)
        assert bitmap.is_allocated(50) is True
        
        bitmap.free_block(50)
        assert bitmap.is_allocated(50) is False
        assert bitmap.get_free_count() == 100
    
    def test_bitmap_serialization(self):
        """Test bitmap serialize/deserialize"""
        bitmap1 = BlockBitmap(total_blocks=100, block_size=4096)
        bitmap1.allocate_block(10)
        bitmap1.allocate_block(20)
        bitmap1.allocate_block(30)
        
        # Serialize
        data = bitmap1.serialize()
        
        # Deserialize
        bitmap2 = BlockBitmap.deserialize(data, total_blocks=100, block_size=4096)
        
        assert bitmap2.get_free_count() == bitmap1.get_free_count()
        assert bitmap2.is_allocated(10) is True
        assert bitmap2.is_allocated(20) is True
        assert bitmap2.is_allocated(30) is True


class TestCryptoManager:
    """Test cryptographic operations"""
    
    def test_key_derivation(self):
        """Test key derivation from passphrase"""
        passphrase = "test_password_123"
        salt = CryptoManager.generate_salt()
        
        key1 = CryptoManager.derive_key_from_passphrase(passphrase, salt)
        key2 = CryptoManager.derive_key_from_passphrase(passphrase, salt)
        
        # Same passphrase and salt should produce same key
        assert key1 == key2
        assert len(key1) == 32
        
        # Different salt should produce different key
        salt2 = CryptoManager.generate_salt()
        key3 = CryptoManager.derive_key_from_passphrase(passphrase, salt2)
        assert key1 != key3
    
    def test_encryption_decryption(self):
        """Test encrypt/decrypt operations"""
        master_key = CryptoManager.generate_salt()  # Random 32 bytes
        crypto = CryptoManager(master_key)
        
        plaintext = b"This is a secret message!"
        nonce = CryptoManager.generate_nonce()
        
        # Encrypt
        ciphertext = crypto.encrypt_block(plaintext, nonce)
        assert ciphertext != plaintext
        assert len(ciphertext) > len(plaintext)  # Includes auth tag
        
        # Decrypt
        decrypted = crypto.decrypt_block(ciphertext, nonce)
        assert decrypted == plaintext
    
    def test_authentication_failure(self):
        """Test that tampered ciphertext fails authentication"""
        master_key = CryptoManager.generate_salt()
        crypto = CryptoManager(master_key)
        
        plaintext = b"Secret data"
        nonce = CryptoManager.generate_nonce()
        
        ciphertext = crypto.encrypt_block(plaintext, nonce)
        
        # Tamper with ciphertext
        tampered = bytearray(ciphertext)
        tampered[0] ^= 0xFF  # Flip bits
        
        # Decryption should fail
        from nacl.exceptions import CryptoError
        with pytest.raises(CryptoError):
            crypto.decrypt_block(bytes(tampered), nonce)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
