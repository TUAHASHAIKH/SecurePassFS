"""
Filesystem image management

Handles creation, opening, and manipulation of SecurePassFS image files.
"""

import os
import math
from typing import Optional, List
from ..core import Superblock, Inode, BlockBitmap, CryptoManager
from ..core.journal import Journal, JournalEntry, TransactionType, TransactionState
from ..utils.constants import (
    DEFAULT_BLOCK_SIZE,
    INODE_TYPE_DIRECTORY,
    SUPERBLOCK_BLOCK,
    INODE_TABLE_START_BLOCK,
)


class FilesystemImage:
    """
    Manages the SecurePassFS image file
    """
    
    def __init__(self, image_path: str):
        """
        Initialize filesystem image handler
        
        Args:
            image_path: Path to the filesystem image file
        """
        self.image_path = image_path
        self.file_handle: Optional[object] = None
        self.superblock: Optional[Superblock] = None
        self.block_bitmap: Optional[BlockBitmap] = None
        self.crypto: Optional[CryptoManager] = None
        self.journal: Optional[Journal] = None
        self.is_mounted = False
    
    @classmethod
    def create(
        cls,
        image_path: str,
        size_bytes: int,
        passphrase: str,
        block_size: int = DEFAULT_BLOCK_SIZE,
        max_inodes: int = 1024,
    ) -> "FilesystemImage":
        """
        Create a new SecurePassFS image
        
        Args:
            image_path: Path for the new image file
            size_bytes: Total size of the filesystem in bytes
            passphrase: User's passphrase for encryption
            block_size: Size of each block (default 4096)
            max_inodes: Maximum number of files/directories
        
        Returns:
            FilesystemImage instance
        """
        if os.path.exists(image_path):
            raise FileExistsError(f"Image file already exists: {image_path}")
        
        # Calculate filesystem layout
        total_blocks = size_bytes // block_size
        
        # Calculate space needed for inode table
        inode_table_size = max_inodes * Inode.INODE_SIZE
        inode_table_blocks = math.ceil(inode_table_size / block_size)
        
        # Calculate space needed for block bitmap
        # (each block needs 1 bit in the bitmap)
        bitmap_size = math.ceil(total_blocks / 8)
        bitmap_blocks = math.ceil(bitmap_size / block_size)
        
        # Layout calculation:
        # Block 0: Superblock
        # Blocks 1 to (1 + inode_table_blocks - 1): Inode table
        # Next bitmap_blocks: Block bitmap
        # Next journal_block_count: Journal
        # Remaining: Data blocks
        
        from ..utils.constants import JOURNAL_BLOCK_COUNT
        
        inode_table_start = INODE_TABLE_START_BLOCK
        block_bitmap_start = inode_table_start + inode_table_blocks
        journal_start = block_bitmap_start + bitmap_blocks
        data_blocks_start = journal_start + JOURNAL_BLOCK_COUNT
        
        # Calculate available data blocks
        data_blocks_count = total_blocks - data_blocks_start
        
        if data_blocks_count <= 0:
            raise ValueError("Image size too small for filesystem structures")
        
        # Create superblock
        superblock = Superblock(
            block_size=block_size,
            total_blocks=data_blocks_count,
            total_inodes=max_inodes,
            root_inode=0,  # Root directory is inode 0
            inode_table_start=inode_table_start,
            block_bitmap_start=block_bitmap_start,
            journal_start=journal_start,
        )
        
        # Derive master key from passphrase
        master_key = CryptoManager.derive_key_from_passphrase(
            passphrase, superblock.encryption_salt
        )
        
        # Create password verifier
        # Encrypt a known value to verify password on mount
        crypto = CryptoManager(master_key)
        verification_data = b"SECUREPASSFS_VALID"
        nonce = CryptoManager.generate_nonce()
        encrypted_verifier = crypto.encrypt_block(verification_data, nonce)
        # Pad to 64 bytes for struct packing
        superblock.password_verifier = encrypted_verifier.ljust(64, b"\x00")
        
        # Create block bitmap
        block_bitmap = BlockBitmap(data_blocks_count, block_size)
        
        # Create root directory inode
        root_inode = Inode(inode_type=INODE_TYPE_DIRECTORY, size=0)
        
        # Write filesystem to disk
        with open(image_path, "wb") as f:
            # Write superblock (block 0)
            superblock_data = superblock.serialize()
            f.write(superblock_data.ljust(block_size, b"\x00"))
            
            # Write inode table
            f.seek(inode_table_start * block_size)
            # Write root inode
            f.write(root_inode.serialize())
            # Fill rest of inode table with zeros
            remaining_inode_space = (inode_table_blocks * block_size) - Inode.INODE_SIZE
            f.write(b"\x00" * remaining_inode_space)
            
            # Write block bitmap
            f.seek(block_bitmap_start * block_size)
            bitmap_data = block_bitmap.serialize()
            f.write(bitmap_data.ljust(bitmap_blocks * block_size, b"\x00"))
            
            # Initialize journal area (all zeros for now)
            f.seek(journal_start * block_size)
            f.write(b"\x00" * (JOURNAL_BLOCK_COUNT * block_size))
            
            # Ensure file is the correct size
            f.seek(size_bytes - 1)
            f.write(b"\x00")
        
        # Create and return FilesystemImage instance
        fs_image = cls(image_path)
        fs_image.superblock = superblock
        fs_image.block_bitmap = block_bitmap
        fs_image.crypto = CryptoManager(master_key)
        fs_image.journal = Journal(max_blocks=JOURNAL_BLOCK_COUNT)
        
        # Write empty journal header
        with open(image_path, "r+b") as f:
            f.seek(journal_start * block_size)
            f.write(fs_image.journal.serialize_header().ljust(block_size, b"\x00"))
        
        return fs_image
    
    def mount(self, passphrase: str):
        """
        Mount the filesystem image
        
        Args:
            passphrase: User's passphrase for decryption
        """
        if self.is_mounted:
            raise RuntimeError("Filesystem already mounted")
        
        if not os.path.exists(self.image_path):
            raise FileNotFoundError(f"Image file not found: {self.image_path}")
        
        # Open image file
        self.file_handle = open(self.image_path, "r+b")
        
        # Read and validate superblock
        self.file_handle.seek(0)
        superblock_data = self.file_handle.read(Superblock.SUPERBLOCK_SIZE)
        self.superblock = Superblock.deserialize(superblock_data)
        
        if not self.superblock.validate():
            raise ValueError("Invalid or corrupted superblock")
        
        # Derive master key from passphrase
        master_key = CryptoManager.derive_key_from_passphrase(
            passphrase, self.superblock.encryption_salt
        )
        self.crypto = CryptoManager(master_key)
        
        # Verify password by decrypting the password verifier
        if self.superblock.password_verifier != b"\x00" * 64:  # Check if verifier exists
            try:
                # Remove padding before decrypting
                encrypted_data = self.superblock.password_verifier.rstrip(b"\x00")
                decrypted = self.crypto.decrypt_block(encrypted_data)
                if decrypted != b"SECUREPASSFS_VALID":
                    raise ValueError("Incorrect passphrase")
            except ValueError:
                # Re-raise ValueError as-is
                raise
            except Exception as e:
                # Decryption failed (likely wrong password)
                raise ValueError("Incorrect passphrase") from e
        
        # Read block bitmap
        self.file_handle.seek(self.superblock.block_bitmap_start * self.superblock.block_size)
        bitmap_size = math.ceil(self.superblock.total_blocks / 8)
        bitmap_data = self.file_handle.read(bitmap_size)
        self.block_bitmap = BlockBitmap.deserialize(
            bitmap_data,
            self.superblock.total_blocks,
            self.superblock.block_size,
        )
        
        # Read journal header
        self.file_handle.seek(self.superblock.journal_start * self.superblock.block_size)
        journal_header = self.file_handle.read(Journal.HEADER_SIZE)
        self.journal = Journal.deserialize_header(journal_header)
        
        if not self.journal:
            # Journal corrupted or not initialized, create new one
            from ..utils.constants import JOURNAL_BLOCK_COUNT
            self.journal = Journal(max_blocks=JOURNAL_BLOCK_COUNT)
        else:
            # Replay uncommitted transactions
            self._replay_journal()
        
        # Update mount info
        self.superblock.update_mount_info()
        self._write_superblock()
        
        self.is_mounted = True
    
    def unmount(self):
        """Unmount the filesystem"""
        if not self.is_mounted:
            return
        
        # Flush any pending writes
        self._write_superblock()
        self._write_bitmap()
        
        if self.file_handle:
            self.file_handle.close()
            self.file_handle = None
        
        self.is_mounted = False
        
        # Zero out crypto keys
        if self.crypto:
            del self.crypto
            self.crypto = None
    
    def _write_superblock(self):
        """Write superblock to disk"""
        if not self.file_handle or not self.superblock:
            raise RuntimeError("Filesystem not mounted")
        
        self.file_handle.seek(SUPERBLOCK_BLOCK * self.superblock.block_size)
        superblock_data = self.superblock.serialize()
        self.file_handle.write(superblock_data.ljust(self.superblock.block_size, b"\x00"))
        self.file_handle.flush()
    
    def _write_bitmap(self):
        """Write block bitmap to disk"""
        if not self.file_handle or not self.superblock or not self.block_bitmap:
            raise RuntimeError("Filesystem not mounted")
        
        self.file_handle.seek(self.superblock.block_bitmap_start * self.superblock.block_size)
        bitmap_data = self.block_bitmap.serialize()
        self.file_handle.write(bitmap_data)
        self.file_handle.flush()
    
    def read_inode(self, inode_number: int) -> Inode:
        """Read an inode from disk"""
        if not self.is_mounted:
            raise RuntimeError("Filesystem not mounted")
        
        if inode_number >= self.superblock.total_inodes:
            raise ValueError(f"Inode number {inode_number} out of range")
        
        offset = (
            self.superblock.inode_table_start * self.superblock.block_size
            + inode_number * Inode.INODE_SIZE
        )
        
        self.file_handle.seek(offset)
        inode_data = self.file_handle.read(Inode.INODE_SIZE)
        
        return Inode.deserialize(inode_data)
    
    def write_inode(self, inode_number: int, inode: Inode):
        """Write an inode to disk"""
        if not self.is_mounted:
            raise RuntimeError("Filesystem not mounted")
        
        if inode_number >= self.superblock.total_inodes:
            raise ValueError(f"Inode number {inode_number} out of range")
        
        offset = (
            self.superblock.inode_table_start * self.superblock.block_size
            + inode_number * Inode.INODE_SIZE
        )
        
        self.file_handle.seek(offset)
        self.file_handle.write(inode.serialize())
        self.file_handle.flush()
    
    def read_block(self, block_number: int) -> bytes:
        """Read a data block from disk"""
        if not self.is_mounted:
            raise RuntimeError("Filesystem not mounted")
        
        if block_number >= self.superblock.total_blocks:
            raise ValueError(f"Block number {block_number} out of range")
        
        # Calculate offset (data blocks start after filesystem structures)
        from ..utils.constants import JOURNAL_BLOCK_COUNT
        inode_table_blocks = math.ceil(
            (self.superblock.total_inodes * Inode.INODE_SIZE) / self.superblock.block_size
        )
        bitmap_blocks = math.ceil(
            math.ceil(self.superblock.total_blocks / 8) / self.superblock.block_size
        )
        
        data_start = (
            SUPERBLOCK_BLOCK + 1 +  # After superblock
            inode_table_blocks +     # After inode table
            bitmap_blocks +           # After bitmap
            JOURNAL_BLOCK_COUNT       # After journal
        )
        
        offset = (data_start + block_number) * self.superblock.block_size
        
        self.file_handle.seek(offset)
        return self.file_handle.read(self.superblock.block_size)
    
    def write_block(self, block_number: int, data: bytes):
        """Write a data block to disk"""
        if not self.is_mounted:
            raise RuntimeError("Filesystem not mounted")
        
        if block_number >= self.superblock.total_blocks:
            raise ValueError(f"Block number {block_number} out of range")
        
        # Calculate offset
        from ..utils.constants import JOURNAL_BLOCK_COUNT
        inode_table_blocks = math.ceil(
            (self.superblock.total_inodes * Inode.INODE_SIZE) / self.superblock.block_size
        )
        bitmap_blocks = math.ceil(
            math.ceil(self.superblock.total_blocks / 8) / self.superblock.block_size
        )
        
        data_start = (
            SUPERBLOCK_BLOCK + 1 +
            inode_table_blocks +
            bitmap_blocks +
            JOURNAL_BLOCK_COUNT
        )
        
        offset = (data_start + block_number) * self.superblock.block_size
        
        self.file_handle.seek(offset)
        # Pad data to block size if needed
        padded_data = data.ljust(self.superblock.block_size, b"\x00")
        self.file_handle.write(padded_data[: self.superblock.block_size])
        self.file_handle.flush()
    
    def _write_journal_header(self):
        """Write journal header to disk"""
        if not self.file_handle or not self.superblock or not self.journal:
            raise RuntimeError("Filesystem not mounted")
        
        self.file_handle.seek(self.superblock.journal_start * self.superblock.block_size)
        journal_header = self.journal.serialize_header()
        self.file_handle.write(journal_header.ljust(self.superblock.block_size, b"\x00"))
        self.file_handle.flush()
    
    def _replay_journal(self):
        """
        Replay committed journal transactions on mount (crash recovery)
        
        Reads all committed transactions from journal and applies them to filesystem.
        This ensures atomicity and crash recovery.
        """
        if not self.journal:
            return
        
        # Read committed transactions from journal area
        committed = self.journal.get_committed_transactions()
        
        for entry in committed:
            try:
                if entry.txn_type == TransactionType.BLOCK_WRITE:
                    # Replay block write
                    self.write_block(entry.block_number, entry.data)
                
                elif entry.txn_type == TransactionType.INODE_UPDATE:
                    # Replay inode update
                    inode = Inode.deserialize(entry.data)
                    self.write_inode(entry.block_number, inode)  # block_number used as inode_number
                
                elif entry.txn_type == TransactionType.BITMAP_UPDATE:
                    # Replay bitmap update (deserialize and write)
                    self.block_bitmap = BlockBitmap.deserialize(
                        entry.data,
                        self.superblock.total_blocks,
                        self.superblock.block_size,
                    )
                    self._write_bitmap()
                
                # Mark as applied (remove from pending)
                entry.mark_aborted()  # Using aborted state to mark as "applied and can be cleaned"
            
            except Exception as e:
                # Log error but continue with other transactions
                print(f"Warning: Failed to replay transaction {entry.transaction_id}: {e}")
        
        # Clear processed transactions
        self.journal.clear_old_transactions()
        self._write_journal_header()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.unmount()
