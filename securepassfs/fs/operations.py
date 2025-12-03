"""
High-level filesystem operations for SecurePassFS

Provides file and secret management operations.
"""

import json
import time
from typing import Optional, Dict, Any, List
from ..core import Inode, CryptoManager
from ..utils.constants import INODE_TYPE_FILE, INODE_TYPE_DIRECTORY
from ..utils.security import SecureDeletion
from .directory import Directory


class Secret:
    """
    Represents a stored secret (password entry)
    """
    
    def __init__(
        self,
        name: str,
        username: str = "",
        password: str = "",
        url: str = "",
        notes: str = "",
        tags: Optional[List[str]] = None,
        created: Optional[int] = None,
        modified: Optional[int] = None,
    ):
        self.name = name
        self.username = username
        self.password = password
        self.url = url
        self.notes = notes
        self.tags = tags or []
        self.created = created or int(time.time())
        self.modified = modified or int(time.time())
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert secret to dictionary"""
        return {
            "name": self.name,
            "username": self.username,
            "password": self.password,
            "url": self.url,
            "notes": self.notes,
            "tags": self.tags,
            "created": self.created,
            "modified": self.modified,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Secret":
        """Create secret from dictionary"""
        return cls(
            name=data.get("name", ""),
            username=data.get("username", ""),
            password=data.get("password", ""),
            url=data.get("url", ""),
            notes=data.get("notes", ""),
            tags=data.get("tags", []),
            created=data.get("created"),
            modified=data.get("modified"),
        )
    
    def to_json(self) -> str:
        """Serialize secret to JSON"""
        return json.dumps(self.to_dict(), indent=2)
    
    @classmethod
    def from_json(cls, json_str: str) -> "Secret":
        """Deserialize secret from JSON"""
        return cls.from_dict(json.loads(json_str))
    
    def update(self, **kwargs):
        """Update secret fields"""
        for key, value in kwargs.items():
            if hasattr(self, key) and key not in ['name', 'created']:
                setattr(self, key, value)
        self.modified = int(time.time())


class FilesystemOperations:
    """
    High-level filesystem operations
    """
    
    def __init__(self, fs_image):
        """
        Initialize filesystem operations
        
        Args:
            fs_image: FilesystemImage instance (must be mounted)
        """
        self.fs_image = fs_image
        
        if not fs_image.is_mounted:
            raise RuntimeError("Filesystem must be mounted")
    
    def _allocate_inode(self) -> Optional[int]:
        """Find and return a free inode number"""
        for i in range(self.fs_image.superblock.total_inodes):
            inode = self.fs_image.read_inode(i)
            # Check if inode is unused (all zeros in size and type)
            if inode.inode_type == 0 and inode.size == 0:
                return i
        return None
    
    def _read_directory(self, inode_number: int) -> Directory:
        """Read directory entries from a directory inode"""
        inode = self.fs_image.read_inode(inode_number)
        
        if not inode.is_directory():
            raise ValueError(f"Inode {inode_number} is not a directory")
        
        if inode.size == 0 or inode.block_count == 0:
            # Empty directory
            return Directory()
        
        # Read directory data blocks  
        data = self._read_file_data(inode)
        
        # The encrypted data includes nonce (24 bytes) + ciphertext + MAC (16 bytes)
        # Total encrypted size is stored separately from plaintext size
        # We need to strip padding - find the actual encrypted message
        # NaCl format: nonce (24) + ciphertext
        from ..utils.constants import NONCE_SIZE, TAG_SIZE
        
        # Encrypted size = nonce + plaintext + tag
        encrypted_size = NONCE_SIZE + inode.size + TAG_SIZE
        data = data[:encrypted_size]
        
        # Decrypt data
        plaintext = self.fs_image.crypto.decrypt_block(data)
        
        # Deserialize directory
        return Directory.deserialize(plaintext)
    
    def _write_directory(self, inode_number: int, directory: Directory):
        """Write directory entries to a directory inode"""
        inode = self.fs_image.read_inode(inode_number)
        
        if not inode.is_directory():
            raise ValueError(f"Inode {inode_number} is not a directory")
        
        # Serialize directory
        plaintext = directory.serialize()
        
        # Encrypt data
        encrypted = self.fs_image.crypto.encrypt_block(plaintext, inode.nonce)
        
        # Write to blocks
        self._write_file_data(inode, encrypted)
        
        # Update inode
        inode.size = len(plaintext)
        inode.update_modification_time()
        self.fs_image.write_inode(inode_number, inode)
    
    def _read_file_data(self, inode: Inode) -> bytes:
        """Read all data from a file inode (returns encrypted data with nonce)"""
        if inode.size == 0 or inode.block_count == 0:
            return b""
        
        data = b""
        
        for block_num in inode.get_blocks():
            # Use new read_block method
            block_data = self.fs_image.read_block(block_num)
            data += block_data
        
        # Return all data (encrypted data)
        # The decrypt function will handle extracting the actual plaintext
        return data
    
    def _write_file_data(self, inode: Inode, data: bytes):
        """Write data to file blocks with journaling"""
        block_size = self.fs_image.superblock.block_size
        blocks_needed = (len(data) + block_size - 1) // block_size
        
        # Free existing blocks
        for block_num in inode.get_blocks():
            self.fs_image.block_bitmap.free_block(block_num)
        
        # Clear block pointers (in-place to preserve reference)
        for i in range(len(inode.direct_blocks)):
            inode.direct_blocks[i] = 0
        inode.block_count = 0
        
        # Allocate new blocks and write data
        for i in range(blocks_needed):
            block_num = self.fs_image.block_bitmap.allocate_block()
            if block_num is None:
                raise IOError("No free blocks available")
            
            inode.add_block(block_num)
            
            # Write block data
            chunk_start = i * block_size
            chunk_end = min(chunk_start + block_size, len(data))
            chunk = data[chunk_start:chunk_end]
            
            # Use new write_block method (handles offset calculation)
            self.fs_image.write_block(block_num, chunk)
        
        # Update bitmap on disk
        self.fs_image._write_bitmap()
    
    def create_file(self, parent_inode: int, name: str, data: bytes = b"") -> int:
        """
        Create a new file in a directory
        
        Args:
            parent_inode: Parent directory inode number
            name: File name
            data: Initial file data (will be encrypted)
        
        Returns:
            New file's inode number
        """
        # Allocate inode
        inode_num = self._allocate_inode()
        if inode_num is None:
            raise IOError("No free inodes available")
        
        # Create file inode
        file_inode = Inode(inode_type=INODE_TYPE_FILE, size=0)
        
        # Encrypt and write data
        if data:
            encrypted = self.fs_image.crypto.encrypt_block(data, file_inode.nonce)
            self._write_file_data(file_inode, encrypted)
            file_inode.size = len(data)
            file_inode.update_modification_time()
        
        self.fs_image.write_inode(inode_num, file_inode)
        
        # Add to parent directory
        directory = self._read_directory(parent_inode)
        directory.add_entry(name, inode_num)
        self._write_directory(parent_inode, directory)
        
        return inode_num
    
    def read_file(self, parent_inode: int, name: str) -> bytes:
        """Read file data"""
        # Find file in directory
        directory = self._read_directory(parent_inode)
        inode_num = directory.get_entry(name)
        
        if inode_num is None:
            raise FileNotFoundError(f"File '{name}' not found")
        
        # Read inode
        inode = self.fs_image.read_inode(inode_num)
        
        if not inode.is_file():
            raise ValueError(f"'{name}' is not a file")
        
        if inode.size == 0:
            return b""
        
        # Read encrypted data
        encrypted = self._read_file_data(inode)
        
        if len(encrypted) == 0:
            # No data written yet (edge case)
            return b""
        
        # Strip padding - encrypted format is nonce + ciphertext + tag
        from ..utils.constants import NONCE_SIZE, TAG_SIZE
        encrypted_size = NONCE_SIZE + inode.size + TAG_SIZE
        encrypted = encrypted[:encrypted_size]
        
        # Decrypt
        plaintext = self.fs_image.crypto.decrypt_block(encrypted)
        
        # Update access time
        inode.update_access_time()
        self.fs_image.write_inode(inode_num, inode)
        
        return plaintext[:inode.size]
    
    def delete_file(self, parent_inode: int, name: str):
        """Delete a file"""
        # Find file in directory
        directory = self._read_directory(parent_inode)
        inode_num = directory.remove_entry(name)
        
        # Read and free file blocks
        inode = self.fs_image.read_inode(inode_num)
        
        for block_num in inode.get_blocks():
            self.fs_image.block_bitmap.free_block(block_num)
        
        # Zero out inode
        empty_inode = Inode(inode_type=0, size=0)
        self.fs_image.write_inode(inode_num, empty_inode)
        
        # Update directory
        self._write_directory(parent_inode, directory)
        
        # Write bitmap
        self.fs_image._write_bitmap()
    
    def list_directory(self, inode_number: int) -> List[str]:
        """List all entries in a directory"""
        directory = self._read_directory(inode_number)
        return directory.list_entries()
    
    # Secret-specific operations
    
    def add_secret(self, name: str, secret: Secret) -> int:
        """Add a secret to the root directory"""
        secret_data = secret.to_json().encode('utf-8')
        return self.create_file(0, name, secret_data)  # Root is inode 0
    
    def get_secret(self, name: str) -> Secret:
        """Retrieve a secret from the root directory"""
        secret_data = self.read_file(0, name)
        return Secret.from_json(secret_data.decode('utf-8'))
    
    def delete_secret(self, name: str):
        """Delete a secret from the root directory"""
        self.delete_file(0, name)
    
    def list_secrets(self) -> List[str]:
        """List all secrets in the root directory"""
        return self.list_directory(0)
    
    # Security operations
    
    def secure_delete_file(self, parent_inode: int, name: str, passes: int = 3):
        """
        Securely delete a file with block overwriting
        
        Args:
            parent_inode: Parent directory inode number
            name: File name
            passes: Number of overwrite passes (default 3)
        """
        # Find file in directory
        directory = self._read_directory(parent_inode)
        entry = directory.find_entry(name)
        if not entry:
            raise FileNotFoundError(f"File not found: {name}")
        
        inode_num = entry.inode_number
        inode = self.fs_image.read_inode(inode_num)
        
        # Overwrite each block with random data multiple times
        block_size = self.fs_image.superblock.block_size
        for block_num in inode.get_blocks():
            # Read current data
            block_data = self.fs_image.read_block(block_num)
            
            # Overwrite with random data (multiple passes)
            overwritten = SecureDeletion.overwrite_block(block_data, passes)
            
            # Write overwritten data back
            self.fs_image.write_block(block_num, overwritten)
            
            # Free the block
            self.fs_image.block_bitmap.free_block(block_num)
        
        # Zero out inode
        empty_inode = Inode(inode_type=0, size=0)
        self.fs_image.write_inode(inode_num, empty_inode)
        
        # Remove from directory
        directory.remove_entry(name)
        self._write_directory(parent_inode, directory)
        
        # Update bitmap
        self.fs_image._write_bitmap()
    
    def secure_delete_secret(self, name: str, passes: int = 3):
        """
        Securely delete a secret with block overwriting
        
        Args:
            name: Secret name
            passes: Number of overwrite passes
        """
        self.secure_delete_file(0, name, passes)
    
    def export_secrets(self, passphrase: str) -> Dict[str, Any]:
        """
        Export all secrets as encrypted JSON
        
        Args:
            passphrase: Passphrase for export encryption
            
        Returns:
            Dictionary with encrypted secrets
        """
        secrets_list = []
        
        for name in self.list_secrets():
            try:
                secret = self.get_secret(name)
                secrets_list.append(secret.to_dict())
            except Exception:
                continue  # Skip corrupted secrets
        
        # Create export data
        export_data = {
            "version": 1,
            "exported_at": int(time.time()),
            "secret_count": len(secrets_list),
            "secrets": secrets_list,
        }
        
        # Encrypt export with provided passphrase
        export_json = json.dumps(export_data, indent=2).encode('utf-8')
        
        # Derive key from export passphrase
        import os
        salt = os.urandom(32)
        export_key = CryptoManager.derive_key_from_passphrase(passphrase, salt)
        export_crypto = CryptoManager(export_key)
        
        # Generate nonce for export encryption
        nonce = os.urandom(24)
        encrypted = export_crypto.encrypt_block(export_json, nonce)
        
        return {
            "version": 1,
            "salt": salt.hex(),
            "nonce": nonce.hex(),
            "data": encrypted.hex(),
        }
    
    def import_secrets(self, export_data: Dict[str, Any], passphrase: str, overwrite: bool = False):
        """
        Import secrets from encrypted export
        
        Args:
            export_data: Exported data dictionary
            passphrase: Passphrase to decrypt export
            overwrite: Whether to overwrite existing secrets
            
        Returns:
            Number of secrets imported
        """
        # Validate export format
        if export_data.get("version") != 1:
            raise ValueError("Unsupported export version")
        
        # Decrypt export data
        salt = bytes.fromhex(export_data["salt"])
        nonce = bytes.fromhex(export_data["nonce"])
        encrypted = bytes.fromhex(export_data["data"])
        
        import_key = CryptoManager.derive_key_from_passphrase(passphrase, salt)
        import_crypto = CryptoManager(import_key)
        
        try:
            decrypted = import_crypto.decrypt_block(encrypted, nonce)
        except Exception:
            raise ValueError("Invalid passphrase or corrupted export")
        
        # Parse secrets
        import_json = json.loads(decrypted.decode('utf-8'))
        secrets_list = import_json["secrets"]
        
        imported_count = 0
        existing_secrets = set(self.list_secrets())
        
        for secret_dict in secrets_list:
            name = secret_dict["name"]
            
            # Skip if exists and not overwriting
            if name in existing_secrets and not overwrite:
                continue
            
            # Delete existing if overwriting
            if name in existing_secrets and overwrite:
                self.delete_secret(name)
            
            # Import secret
            secret = Secret.from_dict(secret_dict)
            self.add_secret(name, secret)
            imported_count += 1
        
        return imported_count
