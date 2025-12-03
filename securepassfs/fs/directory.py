"""
Directory entry management for SecurePassFS

Handles storing and retrieving directory entries (name -> inode mappings).
"""

import struct
from typing import List, Dict, Optional, Tuple
from ..core import Inode
from ..utils.constants import (
    INODE_TYPE_DIRECTORY,
    MAX_FILENAME_LENGTH,
    DIRENT_HEADER_SIZE,
)


class DirectoryEntry:
    """
    A single directory entry mapping a name to an inode number
    
    Format:
    - Inode number (4 bytes)
    - Name length (1 byte)
    - Name (variable length)
    """
    
    def __init__(self, name: str, inode_number: int):
        """
        Create a directory entry
        
        Args:
            name: Entry name (filename)
            inode_number: Inode number this entry points to
        """
        if len(name) > MAX_FILENAME_LENGTH:
            raise ValueError(f"Filename too long: {len(name)} > {MAX_FILENAME_LENGTH}")
        
        if len(name) == 0:
            raise ValueError("Filename cannot be empty")
        
        self.name = name
        self.inode_number = inode_number
    
    def serialize(self) -> bytes:
        """Serialize directory entry to bytes"""
        name_bytes = self.name.encode('utf-8')
        name_len = len(name_bytes)
        
        return struct.pack(
            f"<IB{name_len}s",
            self.inode_number,
            name_len,
            name_bytes,
        )
    
    @classmethod
    def deserialize(cls, data: bytes, offset: int = 0) -> Tuple["DirectoryEntry", int]:
        """
        Deserialize directory entry from bytes
        
        Args:
            data: Byte data containing directory entry
            offset: Offset to start reading from
        
        Returns:
            Tuple of (DirectoryEntry, bytes_consumed)
        """
        if len(data) - offset < DIRENT_HEADER_SIZE:
            raise ValueError("Not enough data for directory entry header")
        
        # Read header (inode number + name length)
        inode_number, name_len = struct.unpack("<IB", data[offset:offset + DIRENT_HEADER_SIZE])
        
        # Read name
        name_start = offset + DIRENT_HEADER_SIZE
        name_end = name_start + name_len
        
        if len(data) < name_end:
            raise ValueError("Not enough data for directory entry name")
        
        name_bytes = data[name_start:name_end]
        name = name_bytes.decode('utf-8')
        
        entry = cls(name, inode_number)
        bytes_consumed = DIRENT_HEADER_SIZE + name_len
        
        return entry, bytes_consumed
    
    def __repr__(self) -> str:
        return f"DirEntry(name='{self.name}', inode={self.inode_number})"


class Directory:
    """
    Manages directory entries for a directory inode
    """
    
    def __init__(self):
        self.entries: Dict[str, int] = {}  # name -> inode_number
    
    def add_entry(self, name: str, inode_number: int):
        """Add a directory entry"""
        if name in self.entries:
            raise FileExistsError(f"Entry '{name}' already exists")
        
        self.entries[name] = inode_number
    
    def remove_entry(self, name: str) -> int:
        """Remove a directory entry, returns inode number"""
        if name not in self.entries:
            raise FileNotFoundError(f"Entry '{name}' not found")
        
        return self.entries.pop(name)
    
    def get_entry(self, name: str) -> Optional[int]:
        """Get inode number for a name"""
        return self.entries.get(name)
    
    def find_entry(self, name: str) -> Optional["DirectoryEntry"]:
        """Find a directory entry by name"""
        inode_num = self.entries.get(name)
        if inode_num is None:
            return None
        return DirectoryEntry(name, inode_num)
    
    def list_entries(self) -> List[str]:
        """List all entry names"""
        return sorted(self.entries.keys())
    
    def rename_entry(self, old_name: str, new_name: str):
        """Rename an entry"""
        if old_name not in self.entries:
            raise FileNotFoundError(f"Entry '{old_name}' not found")
        
        if new_name in self.entries:
            raise FileExistsError(f"Entry '{new_name}' already exists")
        
        self.entries[new_name] = self.entries.pop(old_name)
    
    def serialize(self) -> bytes:
        """Serialize all directory entries to bytes"""
        data = b""
        
        for name, inode_num in sorted(self.entries.items()):
            entry = DirectoryEntry(name, inode_num)
            data += entry.serialize()
        
        return data
    
    @classmethod
    def deserialize(cls, data: bytes) -> "Directory":
        """Deserialize directory from bytes"""
        directory = cls()
        offset = 0
        
        while offset < len(data):
            # Check if we have enough data for another entry
            if len(data) - offset < DIRENT_HEADER_SIZE:
                break
            
            # Check for padding (all zeros)
            if data[offset:offset + DIRENT_HEADER_SIZE] == b'\x00' * DIRENT_HEADER_SIZE:
                break
            
            try:
                entry, consumed = DirectoryEntry.deserialize(data, offset)
                directory.entries[entry.name] = entry.inode_number
                offset += consumed
            except (ValueError, struct.error):
                # End of valid entries
                break
        
        return directory
    
    def __len__(self) -> int:
        return len(self.entries)
    
    def __repr__(self) -> str:
        return f"Directory(entries={len(self.entries)})"
