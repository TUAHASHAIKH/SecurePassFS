"""
Block allocation and bitmap management for SecurePassFS
"""

import math
from typing import Optional


class BlockBitmap:
    """
    Manages block allocation using a bitmap
    
    Each bit represents one data block:
    - 0 = free
    - 1 = allocated
    """
    
    def __init__(self, total_blocks: int, block_size: int):
        """
        Initialize block bitmap
        
        Args:
            total_blocks: Total number of data blocks
            block_size: Size of each block in bytes
        """
        self.total_blocks = total_blocks
        self.block_size = block_size
        
        # Calculate bitmap size in bytes
        self.bitmap_size = math.ceil(total_blocks / 8)
        
        # Calculate how many blocks are needed to store the bitmap
        self.bitmap_blocks = math.ceil(self.bitmap_size / block_size)
        
        # Initialize bitmap (all blocks free)
        self.bitmap = bytearray(self.bitmap_size)
        
        # Track free blocks for quick allocation
        self.free_blocks = total_blocks
        self.next_free_hint = 0  # Hint for next-fit allocation
    
    def is_allocated(self, block_num: int) -> bool:
        """Check if a block is allocated"""
        if block_num >= self.total_blocks:
            raise ValueError(f"Block number {block_num} out of range")
        
        byte_index = block_num // 8
        bit_offset = block_num % 8
        
        return bool(self.bitmap[byte_index] & (1 << bit_offset))
    
    def allocate_block(self, block_num: Optional[int] = None) -> Optional[int]:
        """
        Allocate a specific block or find a free one
        
        Args:
            block_num: Specific block to allocate, or None for first available
        
        Returns:
            Block number if successful, None if no free blocks
        """
        if block_num is not None:
            # Allocate specific block
            if self.is_allocated(block_num):
                return None
            self._set_bit(block_num, True)
            self.free_blocks -= 1
            return block_num
        
        # Find first free block (first-fit strategy)
        return self._find_and_allocate_free_block()
    
    def _find_and_allocate_free_block(self) -> Optional[int]:
        """Find and allocate first free block using next-fit strategy"""
        if self.free_blocks == 0:
            return None
        
        # Start from hint position for better performance
        start_block = self.next_free_hint
        
        for offset in range(self.total_blocks):
            block_num = (start_block + offset) % self.total_blocks
            if not self.is_allocated(block_num):
                self._set_bit(block_num, True)
                self.free_blocks -= 1
                self.next_free_hint = (block_num + 1) % self.total_blocks
                return block_num
        
        return None
    
    def free_block(self, block_num: int):
        """Free an allocated block"""
        if block_num >= self.total_blocks:
            raise ValueError(f"Block number {block_num} out of range")
        
        if not self.is_allocated(block_num):
            # Already free, nothing to do
            return
        
        self._set_bit(block_num, False)
        self.free_blocks += 1
        
        # Update hint to freed block for better locality
        if block_num < self.next_free_hint:
            self.next_free_hint = block_num
    
    def _set_bit(self, block_num: int, value: bool):
        """Set or clear a bit in the bitmap"""
        byte_index = block_num // 8
        bit_offset = block_num % 8
        
        if value:
            # Set bit (allocate)
            self.bitmap[byte_index] |= 1 << bit_offset
        else:
            # Clear bit (free)
            self.bitmap[byte_index] &= ~(1 << bit_offset)
    
    def get_free_count(self) -> int:
        """Get number of free blocks"""
        return self.free_blocks
    
    def get_used_count(self) -> int:
        """Get number of used blocks"""
        return self.total_blocks - self.free_blocks
    
    def serialize(self) -> bytes:
        """Serialize bitmap to bytes"""
        return bytes(self.bitmap)
    
    @classmethod
    def deserialize(cls, data: bytes, total_blocks: int, block_size: int) -> "BlockBitmap":
        """Deserialize bitmap from bytes"""
        bitmap = cls(total_blocks, block_size)
        bitmap.bitmap = bytearray(data[: bitmap.bitmap_size])
        
        # Recalculate free blocks count
        bitmap.free_blocks = 0
        for block_num in range(total_blocks):
            if not bitmap.is_allocated(block_num):
                bitmap.free_blocks += 1
        
        return bitmap
    
    def __repr__(self) -> str:
        return (
            f"BlockBitmap(total={self.total_blocks}, "
            f"free={self.free_blocks}, used={self.get_used_count()})"
        )
