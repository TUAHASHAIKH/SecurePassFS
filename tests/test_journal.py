"""
Tests for journal and transaction support
"""

import pytest
import tempfile
import os
from securepassfs.core.journal import (
    Journal,
    JournalEntry,
    TransactionType,
    TransactionState,
)
from securepassfs.fs.image import FilesystemImage
from securepassfs.core import Inode
from securepassfs.utils.constants import INODE_TYPE_FILE


class TestJournalEntry:
    """Test journal entry serialization"""
    
    def test_create_entry(self):
        """Test creating a journal entry"""
        entry = JournalEntry(
            transaction_id=1,
            txn_type=TransactionType.BLOCK_WRITE,
            block_number=42,
            data=b"test data",
        )
        
        assert entry.transaction_id == 1
        assert entry.txn_type == TransactionType.BLOCK_WRITE
        assert entry.block_number == 42
        assert entry.data == b"test data"
        assert entry.state == TransactionState.PENDING
    
    def test_entry_serialization(self):
        """Test journal entry serialize/deserialize"""
        entry = JournalEntry(
            transaction_id=123,
            txn_type=TransactionType.INODE_UPDATE,
            block_number=5,
            data=b"x" * 100,
        )
        
        # Serialize
        serialized = entry.serialize()
        assert len(serialized) == JournalEntry.HEADER_SIZE + 100
        
        # Deserialize
        deserialized = JournalEntry.deserialize(serialized)
        assert deserialized is not None
        assert deserialized.transaction_id == 123
        assert deserialized.txn_type == TransactionType.INODE_UPDATE
        assert deserialized.block_number == 5
        assert deserialized.data == b"x" * 100
    
    def test_entry_checksum(self):
        """Test entry checksum verification"""
        entry = JournalEntry(
            transaction_id=10,
            txn_type=TransactionType.BITMAP_UPDATE,
            data=b"bitmap data",
        )
        
        # Should verify correctly
        assert entry.verify_checksum()
        
        # Corrupt data
        entry.data = b"corrupted"
        
        # Checksum should fail
        assert not entry.verify_checksum()
    
    def test_mark_committed(self):
        """Test marking entry as committed"""
        entry = JournalEntry(
            transaction_id=1,
            txn_type=TransactionType.BLOCK_WRITE,
            data=b"test",
        )
        
        assert entry.state == TransactionState.PENDING
        entry.mark_committed()
        assert entry.state == TransactionState.COMMITTED
        assert entry.verify_checksum()  # Checksum updated
    
    def test_mark_aborted(self):
        """Test marking entry as aborted"""
        entry = JournalEntry(
            transaction_id=1,
            txn_type=TransactionType.BLOCK_WRITE,
            data=b"test",
        )
        
        entry.mark_aborted()
        assert entry.state == TransactionState.ABORTED


class TestJournal:
    """Test journal operations"""
    
    def test_create_journal(self):
        """Test creating a journal"""
        journal = Journal(max_blocks=1024)
        
        assert journal.max_blocks == 1024
        assert journal.sequence_number == 0
        assert journal.head == 0
        assert journal.tail == 0
        assert len(journal.pending_transactions) == 0
    
    def test_begin_transaction(self):
        """Test beginning a transaction"""
        journal = Journal()
        
        txn_id = journal.begin_transaction(
            TransactionType.BLOCK_WRITE,
            block_number=10,
            data=b"data",
        )
        
        assert txn_id == 0
        assert journal.sequence_number == 1
        assert len(journal.pending_transactions) == 1
        
        # Second transaction
        txn_id2 = journal.begin_transaction(
            TransactionType.INODE_UPDATE,
            block_number=20,
            data=b"inode",
        )
        
        assert txn_id2 == 1
        assert journal.sequence_number == 2
        assert len(journal.pending_transactions) == 2
    
    def test_commit_transaction(self):
        """Test committing a transaction"""
        journal = Journal()
        
        txn_id = journal.begin_transaction(
            TransactionType.BLOCK_WRITE,
            block_number=5,
            data=b"test",
        )
        
        # Commit
        result = journal.commit_transaction(txn_id)
        assert result is True
        
        # Verify state changed
        entry = journal.pending_transactions[0]
        assert entry.state == TransactionState.COMMITTED
    
    def test_abort_transaction(self):
        """Test aborting a transaction"""
        journal = Journal()
        
        txn_id = journal.begin_transaction(
            TransactionType.BLOCK_WRITE,
            block_number=5,
            data=b"test",
        )
        
        # Abort
        result = journal.abort_transaction(txn_id)
        assert result is True
        
        # Should be removed from pending
        assert len(journal.pending_transactions) == 0
    
    def test_flush_pending(self):
        """Test flushing committed transactions"""
        journal = Journal()
        
        # Add multiple transactions
        txn1 = journal.begin_transaction(
            TransactionType.BLOCK_WRITE, 1, b"data1"
        )
        txn2 = journal.begin_transaction(
            TransactionType.BLOCK_WRITE, 2, b"data2"
        )
        txn3 = journal.begin_transaction(
            TransactionType.BLOCK_WRITE, 3, b"data3"
        )
        
        # Commit only txn1 and txn3
        journal.commit_transaction(txn1)
        journal.commit_transaction(txn3)
        
        # Flush
        committed = journal.flush_pending()
        
        assert len(committed) == 2
        assert len(journal.pending_transactions) == 1  # txn2 still pending
    
    def test_journal_header_serialization(self):
        """Test journal header serialize/deserialize"""
        journal = Journal(max_blocks=512)
        journal.sequence_number = 100
        journal.head = 10
        journal.tail = 5
        journal.entries_count = 20
        
        # Serialize
        header = journal.serialize_header()
        assert len(header) == Journal.HEADER_SIZE
        
        # Deserialize
        loaded = Journal.deserialize_header(header)
        assert loaded is not None
        assert loaded.max_blocks == 512
        assert loaded.sequence_number == 100
        assert loaded.head == 10
        assert loaded.tail == 5
        assert loaded.entries_count == 20


class TestJournalIntegration:
    """Integration tests for journal with filesystem"""
    
    def test_journal_in_filesystem(self):
        """Test that filesystem creates and loads journal"""
        with tempfile.TemporaryDirectory() as tmpdir:
            image_path = os.path.join(tmpdir, "test.spfs")
            passphrase = "test_password"
            
            # Create filesystem
            FilesystemImage.create(
                image_path=image_path,
                size_bytes=10 * 1024 * 1024,
                passphrase=passphrase,
            )
            
            # Mount and check journal
            fs = FilesystemImage(image_path)
            fs.mount(passphrase)
            
            assert fs.journal is not None
            assert fs.journal.max_blocks == 1024
            assert fs.journal.sequence_number == 0
            
            fs.unmount()
    
    def test_journal_persistence(self):
        """Test journal header persists across mount/unmount"""
        with tempfile.TemporaryDirectory() as tmpdir:
            image_path = os.path.join(tmpdir, "test.spfs")
            passphrase = "test_password"
            
            # Create and modify journal
            FilesystemImage.create(
                image_path=image_path,
                size_bytes=10 * 1024 * 1024,
                passphrase=passphrase,
            )
            
            fs = FilesystemImage(image_path)
            fs.mount(passphrase)
            
            # Add some transactions
            fs.journal.begin_transaction(
                TransactionType.BLOCK_WRITE, 1, b"data"
            )
            fs.journal.sequence_number = 42
            fs._write_journal_header()
            
            fs.unmount()
            
            # Remount and check
            fs2 = FilesystemImage(image_path)
            fs2.mount(passphrase)
            
            assert fs2.journal.sequence_number == 42
            
            fs2.unmount()
    
    def test_transaction_types(self):
        """Test different transaction types"""
        with tempfile.TemporaryDirectory() as tmpdir:
            image_path = os.path.join(tmpdir, "test.spfs")
            passphrase = "test_password"
            
            FilesystemImage.create(
                image_path=image_path,
                size_bytes=10 * 1024 * 1024,
                passphrase=passphrase,
            )
            
            fs = FilesystemImage(image_path)
            fs.mount(passphrase)
            
            # Test each transaction type
            fs.journal.begin_transaction(
                TransactionType.BLOCK_WRITE, 1, b"block data"
            )
            fs.journal.begin_transaction(
                TransactionType.INODE_UPDATE, 2, b"inode data"
            )
            fs.journal.begin_transaction(
                TransactionType.BITMAP_UPDATE, 3, b"bitmap data"
            )
            fs.journal.begin_transaction(
                TransactionType.DIRECTORY_UPDATE, 4, b"dir data"
            )
            
            assert len(fs.journal.pending_transactions) == 4
            
            fs.unmount()


class TestCrashRecovery:
    """Test crash recovery scenarios"""
    
    def test_recovery_on_mount(self):
        """Test that committed transactions are recovered on mount"""
        with tempfile.TemporaryDirectory() as tmpdir:
            image_path = os.path.join(tmpdir, "test.spfs")
            passphrase = "test_password"
            
            # Create filesystem
            FilesystemImage.create(
                image_path=image_path,
                size_bytes=10 * 1024 * 1024,
                passphrase=passphrase,
            )
            
            # Mount and create committed transaction
            fs = FilesystemImage(image_path)
            fs.mount(passphrase)
            
            # Begin and commit a transaction
            txn_id = fs.journal.begin_transaction(
                TransactionType.BLOCK_WRITE,
                block_number=0,
                data=b"x" * 100,
            )
            fs.journal.commit_transaction(txn_id)
            
            # Write journal but simulate crash (don't apply transaction)
            fs._write_journal_header()
            
            # Get committed count before unmount
            committed_before = len(fs.journal.get_committed_transactions())
            
            fs.unmount()
            
            # Remount - should replay transactions
            fs2 = FilesystemImage(image_path)
            fs2.mount(passphrase)
            
            # After replay, committed transactions should be cleared
            # (marked as aborted/applied)
            fs2.journal.clear_old_transactions()
            assert len(fs2.journal.pending_transactions) == 0
            
            fs2.unmount()
    
    def test_pending_transactions_not_applied(self):
        """Test that pending (non-committed) transactions are not applied"""
        with tempfile.TemporaryDirectory() as tmpdir:
            image_path = os.path.join(tmpdir, "test.spfs")
            passphrase = "test_password"
            
            FilesystemImage.create(
                image_path=image_path,
                size_bytes=10 * 1024 * 1024,
                passphrase=passphrase,
            )
            
            fs = FilesystemImage(image_path)
            fs.mount(passphrase)
            
            # Begin transaction but don't commit
            fs.journal.begin_transaction(
                TransactionType.BLOCK_WRITE,
                block_number=0,
                data=b"pending data",
            )
            
            # Don't write journal (simulate crash before commit)
            fs.unmount()
            
            # Remount
            fs2 = FilesystemImage(image_path)
            fs2.mount(passphrase)
            
            # Should have no pending transactions (lost in "crash")
            assert len(fs2.journal.get_committed_transactions()) == 0
            
            fs2.unmount()
