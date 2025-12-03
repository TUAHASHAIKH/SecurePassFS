"""
Journal implementation for SecurePassFS

Provides write-ahead logging for crash recovery and atomic operations.
Transactions are logged to a circular buffer before being committed.
"""

import struct
import time
from typing import List, Optional, Tuple
from enum import IntEnum
from ..utils.constants import DEFAULT_BLOCK_SIZE


class TransactionType(IntEnum):
    """Types of journaled transactions"""
    INODE_UPDATE = 1      # Update inode metadata
    BLOCK_WRITE = 2       # Write data to block
    BITMAP_UPDATE = 3     # Update block bitmap
    DIRECTORY_UPDATE = 4  # Update directory entries


class TransactionState(IntEnum):
    """Transaction states"""
    PENDING = 0    # Transaction started but not committed
    COMMITTED = 1  # Transaction committed successfully
    ABORTED = 2    # Transaction rolled back


class JournalEntry:
    """
    Single journal entry for a transaction
    
    Layout (64 bytes header + data):
    - Transaction ID (8 bytes): Unique transaction identifier
    - Type (4 bytes): Transaction type (INODE_UPDATE, BLOCK_WRITE, etc.)
    - State (4 bytes): PENDING, COMMITTED, or ABORTED
    - Timestamp (8 bytes): Unix timestamp
    - Block number (4 bytes): Target block for operation
    - Data size (4 bytes): Size of data payload
    - Checksum (4 bytes): CRC32 of entry
    - Reserved (28 bytes): For future use
    - Data (variable): Transaction payload
    
    Total header: 64 bytes
    """
    
    HEADER_SIZE = 64
    FORMAT = "<QIIQIII28s"  # 64 bytes total
    
    def __init__(
        self,
        transaction_id: int,
        txn_type: TransactionType,
        state: TransactionState = TransactionState.PENDING,
        block_number: int = 0,
        data: bytes = b"",
    ):
        self.transaction_id = transaction_id
        self.txn_type = txn_type
        self.state = state
        self.timestamp = int(time.time())
        self.block_number = block_number
        self.data = data
        self.checksum = self._calculate_checksum()
    
    def _calculate_checksum(self) -> int:
        """Calculate CRC32 checksum of entry data"""
        import zlib
        data_to_hash = struct.pack(
            "<QIIQI",
            self.transaction_id,
            self.txn_type,
            self.state,
            self.timestamp,
            self.block_number,
        ) + self.data
        return zlib.crc32(data_to_hash) & 0xFFFFFFFF
    
    def verify_checksum(self) -> bool:
        """Verify entry integrity"""
        expected = self._calculate_checksum()
        return self.checksum == expected
    
    def mark_committed(self):
        """Mark transaction as committed"""
        self.state = TransactionState.COMMITTED
        self.checksum = self._calculate_checksum()
    
    def mark_aborted(self):
        """Mark transaction as aborted"""
        self.state = TransactionState.ABORTED
        self.checksum = self._calculate_checksum()
    
    def serialize(self) -> bytes:
        """Serialize entry to bytes"""
        header = struct.pack(
            self.FORMAT,
            self.transaction_id,
            self.txn_type,
            self.state,
            self.timestamp,
            self.block_number,
            len(self.data),
            self.checksum,
            b"\x00" * 28,  # Reserved
        )
        return header + self.data
    
    @classmethod
    def deserialize(cls, data: bytes) -> Optional["JournalEntry"]:
        """Deserialize entry from bytes"""
        if len(data) < cls.HEADER_SIZE:
            return None
        
        unpacked = struct.unpack(cls.FORMAT, data[: cls.HEADER_SIZE])
        
        transaction_id = unpacked[0]
        txn_type = unpacked[1]
        state = unpacked[2]
        timestamp = unpacked[3]
        block_number = unpacked[4]
        data_size = unpacked[5]
        checksum = unpacked[6]
        
        # Extract payload
        payload_start = cls.HEADER_SIZE
        payload_end = payload_start + data_size
        
        if len(data) < payload_end:
            return None
        
        payload = data[payload_start:payload_end]
        
        # Create entry
        entry = cls(
            transaction_id=transaction_id,
            txn_type=TransactionType(txn_type),
            state=TransactionState(state),
            block_number=block_number,
            data=payload,
        )
        entry.timestamp = timestamp
        entry.checksum = checksum
        
        return entry if entry.verify_checksum() else None


class Journal:
    """
    Write-ahead journal for crash recovery
    
    The journal is a circular buffer of transaction entries.
    Transactions are written to the journal before being applied
    to the filesystem, ensuring atomicity and crash recovery.
    
    Layout:
    - Header (64 bytes): Journal metadata
    - Entries: Circular buffer of JournalEntry objects
    
    Journal area: 1024 blocks reserved (4MB with 4KB blocks)
    """
    
    HEADER_SIZE = 64
    HEADER_FORMAT = "<4sIQQQII24s"  # 64 bytes total
    MAGIC = b"JRNL"
    
    def __init__(self, max_blocks: int = 1024):
        """
        Initialize journal
        
        Args:
            max_blocks: Maximum number of blocks for journal area
        """
        self.max_blocks = max_blocks
        self.max_entries = (max_blocks * DEFAULT_BLOCK_SIZE) // JournalEntry.HEADER_SIZE
        
        # Journal state
        self.sequence_number = 0  # Next transaction ID
        self.head = 0  # Write position in circular buffer
        self.tail = 0  # Read position in circular buffer
        self.entries_count = 0  # Number of active entries
        
        # Transaction tracking
        self.pending_transactions: List[JournalEntry] = []
    
    def begin_transaction(self, txn_type: TransactionType, block_number: int, data: bytes) -> int:
        """
        Begin a new transaction
        
        Args:
            txn_type: Type of transaction
            block_number: Target block number
            data: Transaction payload
            
        Returns:
            Transaction ID
        """
        txn_id = self.sequence_number
        self.sequence_number += 1
        
        entry = JournalEntry(
            transaction_id=txn_id,
            txn_type=txn_type,
            block_number=block_number,
            data=data,
        )
        
        self.pending_transactions.append(entry)
        return txn_id
    
    def commit_transaction(self, txn_id: int) -> bool:
        """
        Commit a pending transaction
        
        Args:
            txn_id: Transaction ID to commit
            
        Returns:
            True if committed, False if not found
        """
        for entry in self.pending_transactions:
            if entry.transaction_id == txn_id:
                entry.mark_committed()
                return True
        return False
    
    def abort_transaction(self, txn_id: int) -> bool:
        """
        Abort a pending transaction
        
        Args:
            txn_id: Transaction ID to abort
            
        Returns:
            True if aborted, False if not found
        """
        for entry in self.pending_transactions:
            if entry.transaction_id == txn_id:
                entry.mark_aborted()
                self.pending_transactions.remove(entry)
                return True
        return False
    
    def flush_pending(self) -> List[JournalEntry]:
        """
        Get all pending transactions to write to disk
        
        Returns:
            List of pending journal entries
        """
        committed = [e for e in self.pending_transactions if e.state == TransactionState.COMMITTED]
        self.pending_transactions = [e for e in self.pending_transactions if e.state == TransactionState.PENDING]
        return committed
    
    def get_uncommitted_transactions(self) -> List[JournalEntry]:
        """
        Get all uncommitted transactions (for recovery)
        
        Returns:
            List of PENDING journal entries
        """
        return [e for e in self.pending_transactions if e.state == TransactionState.PENDING]
    
    def get_committed_transactions(self) -> List[JournalEntry]:
        """
        Get all committed but not yet applied transactions
        
        Returns:
            List of COMMITTED journal entries
        """
        return [e for e in self.pending_transactions if e.state == TransactionState.COMMITTED]
    
    def clear_old_transactions(self):
        """Remove aborted and applied transactions"""
        self.pending_transactions = [
            e for e in self.pending_transactions 
            if e.state in (TransactionState.PENDING, TransactionState.COMMITTED)
        ]
    
    def serialize_header(self) -> bytes:
        """Serialize journal header"""
        return struct.pack(
            self.HEADER_FORMAT,
            self.MAGIC,
            1,  # Version
            self.sequence_number,
            self.head,
            self.tail,
            self.entries_count,
            self.max_blocks,
            b"\x00" * 24,  # Reserved
        )
    
    @classmethod
    def deserialize_header(cls, data: bytes) -> Optional["Journal"]:
        """Deserialize journal header"""
        if len(data) < cls.HEADER_SIZE:
            return None
        
        unpacked = struct.unpack(cls.HEADER_FORMAT, data[: cls.HEADER_SIZE])
        
        magic = unpacked[0]
        if magic != cls.MAGIC:
            return None
        
        version = unpacked[1]
        if version != 1:
            return None
        
        journal = cls(max_blocks=unpacked[6])
        journal.sequence_number = unpacked[2]
        journal.head = unpacked[3]
        journal.tail = unpacked[4]
        journal.entries_count = unpacked[5]
        
        return journal
    
    def __repr__(self) -> str:
        return (
            f"<Journal seq={self.sequence_number} "
            f"pending={len(self.pending_transactions)} "
            f"head={self.head} tail={self.tail}>"
        )
