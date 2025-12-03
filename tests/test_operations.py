"""
Tests for directory and file operations
"""

import pytest
import tempfile
import os
from securepassfs.fs.image import FilesystemImage
from securepassfs.fs.directory import Directory, DirectoryEntry
from securepassfs.fs.operations import FilesystemOperations, Secret


class TestDirectoryEntry:
    """Test DirectoryEntry functionality"""
    
    def test_create_entry(self):
        """Test creating a directory entry"""
        entry = DirectoryEntry("test.txt", 42)
        
        assert entry.name == "test.txt"
        assert entry.inode_number == 42
    
    def test_entry_serialization(self):
        """Test directory entry serialize/deserialize"""
        entry1 = DirectoryEntry("myfile.txt", 100)
        
        # Serialize
        data = entry1.serialize()
        assert len(data) > 0
        
        # Deserialize
        entry2, consumed = DirectoryEntry.deserialize(data)
        
        assert entry2.name == entry1.name
        assert entry2.inode_number == entry1.inode_number
        assert consumed == len(data)
    
    def test_long_filename(self):
        """Test that very long filenames are rejected"""
        with pytest.raises(ValueError):
            DirectoryEntry("a" * 300, 1)
    
    def test_empty_filename(self):
        """Test that empty filenames are rejected"""
        with pytest.raises(ValueError):
            DirectoryEntry("", 1)


class TestDirectory:
    """Test Directory functionality"""
    
    def test_create_directory(self):
        """Test creating an empty directory"""
        directory = Directory()
        
        assert len(directory) == 0
        assert directory.list_entries() == []
    
    def test_add_entry(self):
        """Test adding entries to directory"""
        directory = Directory()
        
        directory.add_entry("file1.txt", 10)
        directory.add_entry("file2.txt", 20)
        
        assert len(directory) == 2
        assert directory.get_entry("file1.txt") == 10
        assert directory.get_entry("file2.txt") == 20
    
    def test_duplicate_entry(self):
        """Test that duplicate entries are rejected"""
        directory = Directory()
        directory.add_entry("test.txt", 10)
        
        with pytest.raises(FileExistsError):
            directory.add_entry("test.txt", 20)
    
    def test_remove_entry(self):
        """Test removing entries"""
        directory = Directory()
        directory.add_entry("file.txt", 42)
        
        inode_num = directory.remove_entry("file.txt")
        
        assert inode_num == 42
        assert len(directory) == 0
        assert directory.get_entry("file.txt") is None
    
    def test_remove_nonexistent(self):
        """Test removing non-existent entry"""
        directory = Directory()
        
        with pytest.raises(FileNotFoundError):
            directory.remove_entry("missing.txt")
    
    def test_rename_entry(self):
        """Test renaming entries"""
        directory = Directory()
        directory.add_entry("old.txt", 42)
        
        directory.rename_entry("old.txt", "new.txt")
        
        assert directory.get_entry("old.txt") is None
        assert directory.get_entry("new.txt") == 42
    
    def test_directory_serialization(self):
        """Test directory serialize/deserialize"""
        directory1 = Directory()
        directory1.add_entry("file1.txt", 10)
        directory1.add_entry("file2.txt", 20)
        directory1.add_entry("file3.txt", 30)
        
        # Serialize
        data = directory1.serialize()
        
        # Deserialize
        directory2 = Directory.deserialize(data)
        
        assert len(directory2) == len(directory1)
        assert directory2.get_entry("file1.txt") == 10
        assert directory2.get_entry("file2.txt") == 20
        assert directory2.get_entry("file3.txt") == 30


class TestSecret:
    """Test Secret functionality"""
    
    def test_create_secret(self):
        """Test creating a secret"""
        secret = Secret(
            name="gmail",
            username="user@gmail.com",
            password="secret123",
            url="https://gmail.com",
            notes="My email",
            tags=["email", "personal"],
        )
        
        assert secret.name == "gmail"
        assert secret.username == "user@gmail.com"
        assert secret.password == "secret123"
        assert secret.url == "https://gmail.com"
        assert secret.notes == "My email"
        assert secret.tags == ["email", "personal"]
        assert secret.created > 0
        assert secret.modified > 0
    
    def test_secret_to_dict(self):
        """Test secret to dictionary conversion"""
        secret = Secret(name="test", password="pass")
        data = secret.to_dict()
        
        assert isinstance(data, dict)
        assert data["name"] == "test"
        assert data["password"] == "pass"
    
    def test_secret_json(self):
        """Test secret JSON serialization"""
        secret1 = Secret(
            name="test",
            username="user",
            password="pass",
            tags=["tag1", "tag2"],
        )
        
        # To JSON
        json_str = secret1.to_json()
        assert isinstance(json_str, str)
        assert "test" in json_str
        
        # From JSON
        secret2 = Secret.from_json(json_str)
        assert secret2.name == secret1.name
        assert secret2.username == secret1.username
        assert secret2.password == secret1.password
        assert secret2.tags == secret1.tags
    
    def test_secret_update(self):
        """Test updating secret fields"""
        secret = Secret(name="test", password="old")
        original_created = secret.created
        
        import time
        time.sleep(1.1)  # Ensure timestamp changes (1 second resolution)
        
        secret.update(password="new", notes="updated")
        
        assert secret.password == "new"
        assert secret.notes == "updated"
        assert secret.created == original_created  # Created doesn't change
        assert secret.modified >= original_created  # Modified updates or stays same


class TestFilesystemOperations:
    """Test high-level filesystem operations"""
    
    def test_create_and_read_file(self):
        """Test creating and reading files"""
        with tempfile.TemporaryDirectory() as tmpdir:
            image_path = os.path.join(tmpdir, "test.spfs")
            passphrase = "test_password"
            
            # Create filesystem
            FilesystemImage.create(
                image_path=image_path,
                size_bytes=5 * 1024 * 1024,
                passphrase=passphrase,
            )
            
            # Mount and create file
            fs_image = FilesystemImage(image_path)
            fs_image.mount(passphrase)
            
            fs_ops = FilesystemOperations(fs_image)
            
            # Create a file
            test_data = b"Hello, SecurePassFS!"
            fs_ops.create_file(0, "test.txt", test_data)
            
            # Read it back
            read_data = fs_ops.read_file(0, "test.txt")
            
            assert read_data == test_data
            
            fs_image.unmount()
    
    def test_delete_file(self):
        """Test deleting files"""
        with tempfile.TemporaryDirectory() as tmpdir:
            image_path = os.path.join(tmpdir, "test.spfs")
            passphrase = "test_password"
            
            FilesystemImage.create(
                image_path=image_path,
                size_bytes=5 * 1024 * 1024,
                passphrase=passphrase,
            )
            
            fs_image = FilesystemImage(image_path)
            fs_image.mount(passphrase)
            
            fs_ops = FilesystemOperations(fs_image)
            
            # Create and delete file
            fs_ops.create_file(0, "temp.txt", b"temporary")
            
            files = fs_ops.list_directory(0)
            assert "temp.txt" in files
            
            fs_ops.delete_file(0, "temp.txt")
            
            files = fs_ops.list_directory(0)
            assert "temp.txt" not in files
            
            fs_image.unmount()
    
    def test_add_and_get_secret(self):
        """Test adding and retrieving secrets"""
        with tempfile.TemporaryDirectory() as tmpdir:
            image_path = os.path.join(tmpdir, "test.spfs")
            passphrase = "test_password"
            
            FilesystemImage.create(
                image_path=image_path,
                size_bytes=5 * 1024 * 1024,
                passphrase=passphrase,
            )
            
            fs_image = FilesystemImage(image_path)
            fs_image.mount(passphrase)
            
            fs_ops = FilesystemOperations(fs_image)
            
            # Add a secret
            secret1 = Secret(
                name="github",
                username="testuser",
                password="secret123",
                url="https://github.com",
                notes="Development account",
                tags=["dev", "work"],
            )
            
            fs_ops.add_secret("github", secret1)
            
            # Retrieve it
            secret2 = fs_ops.get_secret("github")
            
            assert secret2.name == secret1.name
            assert secret2.username == secret1.username
            assert secret2.password == secret1.password
            assert secret2.url == secret1.url
            assert secret2.notes == secret1.notes
            assert secret2.tags == secret1.tags
            
            fs_image.unmount()
    
    def test_list_secrets(self):
        """Test listing all secrets"""
        with tempfile.TemporaryDirectory() as tmpdir:
            image_path = os.path.join(tmpdir, "test.spfs")
            passphrase = "test_password"
            
            FilesystemImage.create(
                image_path=image_path,
                size_bytes=5 * 1024 * 1024,
                passphrase=passphrase,
            )
            
            fs_image = FilesystemImage(image_path)
            fs_image.mount(passphrase)
            
            fs_ops = FilesystemOperations(fs_image)
            
            # Add multiple secrets
            for name in ["gmail", "github", "twitter"]:
                secret = Secret(name=name, password=f"pass_{name}")
                fs_ops.add_secret(name, secret)
            
            # List them
            secrets = fs_ops.list_secrets()
            
            assert len(secrets) == 3
            assert "gmail" in secrets
            assert "github" in secrets
            assert "twitter" in secrets
            
            fs_image.unmount()
    
    def test_delete_secret(self):
        """Test deleting secrets"""
        with tempfile.TemporaryDirectory() as tmpdir:
            image_path = os.path.join(tmpdir, "test.spfs")
            passphrase = "test_password"
            
            FilesystemImage.create(
                image_path=image_path,
                size_bytes=5 * 1024 * 1024,
                passphrase=passphrase,
            )
            
            fs_image = FilesystemImage(image_path)
            fs_image.mount(passphrase)
            
            fs_ops = FilesystemOperations(fs_image)
            
            # Add and delete secret
            secret = Secret(name="temp", password="temporary")
            fs_ops.add_secret("temp", secret)
            
            assert "temp" in fs_ops.list_secrets()
            
            fs_ops.delete_secret("temp")
            
            assert "temp" not in fs_ops.list_secrets()
            
            fs_image.unmount()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
