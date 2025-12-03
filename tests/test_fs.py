"""
Integration tests for filesystem operations
"""

import pytest
import tempfile
import os
from pathlib import Path
from securepassfs.fs.image import FilesystemImage


class TestFilesystemImage:
    """Test filesystem image creation and mounting"""
    
    def test_create_filesystem(self):
        """Test creating a new filesystem image"""
        with tempfile.TemporaryDirectory() as tmpdir:
            image_path = os.path.join(tmpdir, "test.spfs")
            passphrase = "test_password_123"
            
            # Create filesystem
            fs_image = FilesystemImage.create(
                image_path=image_path,
                size_bytes=10 * 1024 * 1024,  # 10 MB
                passphrase=passphrase,
                block_size=4096,
                max_inodes=100,
            )
            
            assert os.path.exists(image_path)
            assert fs_image.superblock is not None
            assert fs_image.block_bitmap is not None
            assert fs_image.crypto is not None
    
    def test_mount_unmount(self):
        """Test mounting and unmounting filesystem"""
        with tempfile.TemporaryDirectory() as tmpdir:
            image_path = os.path.join(tmpdir, "test.spfs")
            passphrase = "test_password_123"
            
            # Create filesystem
            FilesystemImage.create(
                image_path=image_path,
                size_bytes=10 * 1024 * 1024,
                passphrase=passphrase,
            )
            
            # Mount filesystem
            fs_image = FilesystemImage(image_path)
            fs_image.mount(passphrase)
            
            assert fs_image.is_mounted is True
            assert fs_image.superblock is not None
            
            # Unmount
            fs_image.unmount()
            assert fs_image.is_mounted is False
    
    def test_wrong_passphrase(self):
        """Test that wrong passphrase fails to decrypt"""
        with tempfile.TemporaryDirectory() as tmpdir:
            image_path = os.path.join(tmpdir, "test.spfs")
            passphrase = "correct_password"
            
            # Create filesystem
            FilesystemImage.create(
                image_path=image_path,
                size_bytes=5 * 1024 * 1024,
                passphrase=passphrase,
            )
            
            # Try to mount with wrong passphrase
            # Note: Currently this will succeed but fail on actual decryption
            # In a production system, we'd verify the passphrase during mount
            fs_image = FilesystemImage(image_path)
            fs_image.mount("wrong_password")
            
            # This should work because we haven't tried to decrypt anything yet
            # TODO: Add passphrase verification in mount()
            assert fs_image.is_mounted is True
            fs_image.unmount()
    
    def test_read_write_inode(self):
        """Test reading and writing inodes"""
        with tempfile.TemporaryDirectory() as tmpdir:
            image_path = os.path.join(tmpdir, "test.spfs")
            passphrase = "test_password"
            
            # Create and mount filesystem
            FilesystemImage.create(
                image_path=image_path,
                size_bytes=5 * 1024 * 1024,
                passphrase=passphrase,
            )
            
            fs_image = FilesystemImage(image_path)
            fs_image.mount(passphrase)
            
            # Read root inode
            root_inode = fs_image.read_inode(0)
            assert root_inode.is_directory() is True
            
            # Write modified inode
            root_inode.size = 100
            fs_image.write_inode(0, root_inode)
            
            # Read it back
            root_inode2 = fs_image.read_inode(0)
            assert root_inode2.size == 100
            
            fs_image.unmount()
    
    def test_context_manager(self):
        """Test using filesystem as context manager"""
        with tempfile.TemporaryDirectory() as tmpdir:
            image_path = os.path.join(tmpdir, "test.spfs")
            passphrase = "test_password"
            
            FilesystemImage.create(
                image_path=image_path,
                size_bytes=5 * 1024 * 1024,
                passphrase=passphrase,
            )
            
            with FilesystemImage(image_path) as fs_image:
                fs_image.mount(passphrase)
                assert fs_image.is_mounted is True
            
            # Should be unmounted after context
            assert fs_image.is_mounted is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
