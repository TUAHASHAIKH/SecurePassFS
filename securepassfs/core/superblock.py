"""
Superblock implementation for SecurePassFS

The superblock contains metadata about the filesystem layout and configuration.
"""

import struct
import time
from typing import Optional
from ..utils.constants import (
    MAGIC_NUMBER,
    VERSION,
    DEFAULT_BLOCK_SIZE,
    SALT_SIZE,
    JOURNAL_BLOCK_COUNT,
)


class Superblock:
    """
    Superblock structure for SecurePassFS
    
    Layout:
    - Magic number (4 bytes)
    - Version (4 bytes)
    - Block size (4 bytes)
    - Total blocks (8 bytes)
    - Total inodes (4 bytes)
    - Root inode index (4 bytes)
    - Inode table start block (4 bytes)
    - Block bitmap start block (4 bytes)
    - Journal start block (4 bytes)
    - Journal block count (4 bytes)
    - Creation timestamp (8 bytes)
    - Last mount timestamp (8 bytes)
    - Mount count (4 bytes)
    - Encryption salt (32 bytes)
    - Password verifier (64 bytes: encrypted verification data with nonce and MAC)
    - Reserved (0 bytes for future use)
    """
    
    # Calculate actual struct size
    # 4 + 4 + 4 + 8 + 4 + 4 + 4 + 4 + 4 + 4 + 8 + 8 + 4 + 32 + 64 = 160 bytes
    SUPERBLOCK_SIZE = 160  # Total size in bytes
    FORMAT = "<4sIIQIIIIIIQQI32s64s"  # Struct format string (no spaces)
    
    def __init__(
        self,
        block_size: int = DEFAULT_BLOCK_SIZE,
        total_blocks: int = 0,
        total_inodes: int = 0,
        root_inode: int = 0,
        inode_table_start: int = 1,
        block_bitmap_start: int = 0,
        journal_start: int = 0,
        encryption_salt: Optional[bytes] = None,
        password_verifier: Optional[bytes] = None,
    ):
        self.magic = MAGIC_NUMBER
        self.version = VERSION
        self.block_size = block_size
        self.total_blocks = total_blocks
        self.total_inodes = total_inodes
        self.root_inode = root_inode
        self.inode_table_start = inode_table_start
        self.block_bitmap_start = block_bitmap_start
        self.journal_start = journal_start
        self.journal_block_count = JOURNAL_BLOCK_COUNT
        self.creation_time = int(time.time())
        self.last_mount_time = 0
        self.mount_count = 0
        self.encryption_salt = encryption_salt or self._generate_salt()
        self.password_verifier = password_verifier or b"\x00" * 64
    
    @staticmethod
    def _generate_salt() -> bytes:
        """Generate a random salt for key derivation"""
        import os
        return os.urandom(SALT_SIZE)
    
    def serialize(self) -> bytes:
        """Serialize superblock to bytes"""
        return struct.pack(
            self.FORMAT,
            self.magic,
            self.version,
            self.block_size,
            self.total_blocks,
            self.total_inodes,
            self.root_inode,
            self.inode_table_start,
            self.block_bitmap_start,
            self.journal_start,
            self.journal_block_count,
            self.creation_time,
            self.last_mount_time,
            self.mount_count,
            self.encryption_salt,
            self.password_verifier,
        )
    
    @classmethod
    def deserialize(cls, data: bytes) -> "Superblock":
        """Deserialize superblock from bytes"""
        if len(data) < cls.SUPERBLOCK_SIZE:
            raise ValueError(f"Invalid superblock size: {len(data)}")
        
        unpacked = struct.unpack(cls.FORMAT, data[: cls.SUPERBLOCK_SIZE])
        
        sb = cls()
        sb.magic = unpacked[0]
        sb.version = unpacked[1]
        sb.block_size = unpacked[2]
        sb.total_blocks = unpacked[3]
        sb.total_inodes = unpacked[4]
        sb.root_inode = unpacked[5]
        sb.inode_table_start = unpacked[6]
        sb.block_bitmap_start = unpacked[7]
        sb.journal_start = unpacked[8]
        sb.journal_block_count = unpacked[9]
        sb.creation_time = unpacked[10]
        sb.last_mount_time = unpacked[11]
        sb.mount_count = unpacked[12]
        sb.encryption_salt = unpacked[13]
        sb.password_verifier = unpacked[14]
        
        return sb
    
    def validate(self) -> bool:
        """Validate superblock integrity"""
        if self.magic != MAGIC_NUMBER:
            return False
        if self.version != VERSION:
            return False
        if self.block_size not in [512, 1024, 2048, 4096, 8192]:
            return False
        if self.total_blocks == 0 or self.total_inodes == 0:
            return False
        return True
    
    def update_mount_info(self):
        """Update mount timestamp and count"""
        self.last_mount_time = int(time.time())
        self.mount_count += 1
    
    def __repr__(self) -> str:
        return (
            f"Superblock(magic={self.magic}, version={self.version}, "
            f"block_size={self.block_size}, total_blocks={self.total_blocks}, "
            f"total_inodes={self.total_inodes})"
        )
