"""
Inode implementation for SecurePassFS

Inodes store metadata about files and directories.
"""

import struct
import time
import os
from typing import List, Optional
from ..utils.constants import (
    INODE_TYPE_FILE,
    INODE_TYPE_DIRECTORY,
    DIRECT_BLOCKS,
    INDIRECT_BLOCKS,
    NONCE_SIZE,
    FLAG_ENCRYPTED,
)


class Inode:
    """
    Inode structure for files and directories
    
    Layout:
    - Type (1 byte): file or directory
    - Flags (1 byte): encrypted, compressed, etc.
    - Size (8 bytes): file size in bytes
    - Block count (4 bytes): number of blocks allocated
    - Direct block pointers (12 * 4 = 48 bytes)
    - Indirect block pointer (4 bytes)
    - Creation time (8 bytes)
    - Modification time (8 bytes)
    - Access time (8 bytes)
    - Nonce for encryption (24 bytes)
    - Reserved (16 bytes)
    
    Total: 130 bytes per inode (1+1+8+4+48+4+8+8+8+24+16)
    """
    
    INODE_SIZE = 130
    # B B Q I (12*I) I Q Q Q 24s 16s
    FORMAT = f"<BBQI{DIRECT_BLOCKS}IIQQ Q24s16s"
    
    def __init__(
        self,
        inode_type: int = INODE_TYPE_FILE,
        size: int = 0,
        nonce: Optional[bytes] = None,
    ):
        self.inode_type = inode_type
        self.flags = FLAG_ENCRYPTED  # All data is encrypted by default
        self.size = size
        self.block_count = 0
        self.direct_blocks: List[int] = [0] * DIRECT_BLOCKS
        self.indirect_block = 0
        
        current_time = int(time.time())
        self.creation_time = current_time
        self.modification_time = current_time
        self.access_time = current_time
        
        self.nonce = nonce or self._generate_nonce()
        self.reserved = b"\x00" * 16
    
    @staticmethod
    def _generate_nonce() -> bytes:
        """Generate a random nonce for encryption"""
        return os.urandom(NONCE_SIZE)
    
    def is_file(self) -> bool:
        """Check if this inode represents a file"""
        return self.inode_type == INODE_TYPE_FILE
    
    def is_directory(self) -> bool:
        """Check if this inode represents a directory"""
        return self.inode_type == INODE_TYPE_DIRECTORY
    
    def add_block(self, block_number: int) -> bool:
        """
        Add a block pointer to this inode
        Returns True if successful, False if no space
        """
        # Try to add to direct blocks first
        for i in range(DIRECT_BLOCKS):
            if self.direct_blocks[i] == 0:
                self.direct_blocks[i] = block_number
                self.block_count += 1
                return True
        
        # TODO: Implement indirect block handling
        # For now, we only support direct blocks
        return False
    
    def get_blocks(self) -> List[int]:
        """Get all block numbers allocated to this inode"""
        # Return blocks based on block_count, not filtering by zero
        # (block 0 is a valid block number)
        blocks = self.direct_blocks[: self.block_count]
        # TODO: Add indirect block handling
        return blocks
    
    def update_modification_time(self):
        """Update modification and access times"""
        current_time = int(time.time())
        self.modification_time = current_time
        self.access_time = current_time
    
    def update_access_time(self):
        """Update only access time"""
        self.access_time = int(time.time())
    
    def serialize(self) -> bytes:
        """Serialize inode to bytes"""
        return struct.pack(
            self.FORMAT,
            self.inode_type,
            self.flags,
            self.size,
            self.block_count,
            *self.direct_blocks,
            self.indirect_block,
            self.creation_time,
            self.modification_time,
            self.access_time,
            self.nonce,
            self.reserved,
        )
    
    @classmethod
    def deserialize(cls, data: bytes) -> "Inode":
        """Deserialize inode from bytes"""
        if len(data) < cls.INODE_SIZE:
            raise ValueError(f"Invalid inode size: {len(data)}")
        
        unpacked = struct.unpack(cls.FORMAT, data[: cls.INODE_SIZE])
        
        inode = cls()
        inode.inode_type = unpacked[0]
        inode.flags = unpacked[1]
        inode.size = unpacked[2]
        inode.block_count = unpacked[3]
        inode.direct_blocks = list(unpacked[4 : 4 + DIRECT_BLOCKS])
        inode.indirect_block = unpacked[4 + DIRECT_BLOCKS]
        inode.creation_time = unpacked[5 + DIRECT_BLOCKS]
        inode.modification_time = unpacked[6 + DIRECT_BLOCKS]
        inode.access_time = unpacked[7 + DIRECT_BLOCKS]
        inode.nonce = unpacked[8 + DIRECT_BLOCKS]
        inode.reserved = unpacked[9 + DIRECT_BLOCKS]
        
        return inode
    
    def __repr__(self) -> str:
        type_str = "FILE" if self.is_file() else "DIR"
        return (
            f"Inode(type={type_str}, size={self.size}, "
            f"blocks={self.block_count}, direct={self.get_blocks()})"
        )
