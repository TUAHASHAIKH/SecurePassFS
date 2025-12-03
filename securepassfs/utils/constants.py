"""
Constants and configuration for SecurePassFS
"""

# Filesystem metadata
MAGIC_NUMBER = b"SPFS"  # SecurePassFS magic
VERSION = 1
DEFAULT_BLOCK_SIZE = 4096  # 4KB blocks

# Limits
MAX_FILENAME_LENGTH = 255
MAX_INODES = 65536  # Max number of files/directories
MAX_BLOCKS = 1048576  # Max data blocks (4GB at 4KB blocks)
DIRECT_BLOCKS = 12  # Direct block pointers per inode
INDIRECT_BLOCKS = 1  # Single indirect block pointer

# Inode types
INODE_TYPE_FILE = 1
INODE_TYPE_DIRECTORY = 2

# Encryption
NONCE_SIZE = 24  # XChaCha20-Poly1305 nonce size (192 bits)
TAG_SIZE = 16  # Poly1305 authentication tag size (128 bits)
SALT_SIZE = 32  # Argon2 salt size (256 bits)
KEY_SIZE = 32  # Encryption key size (256 bits)

# Argon2id parameters (adjust based on available memory)
ARGON2_TIME_COST = 3  # Number of iterations
ARGON2_MEMORY_COST = 65536  # Memory in KB (64MB)
ARGON2_PARALLELISM = 4  # Number of parallel threads

# Journal
JOURNAL_BLOCK_COUNT = 1024  # Blocks reserved for journal
JOURNAL_MAGIC = b"JRNL"
TRANSACTION_MAGIC = b"TXNS"

# Superblock offsets (in blocks)
SUPERBLOCK_BLOCK = 0
INODE_TABLE_START_BLOCK = 1
# Block bitmap and journal offsets calculated dynamically based on inode count

# Directory entry structure
DIRENT_INODE_SIZE = 4  # 32-bit inode number
DIRENT_NAME_LEN_SIZE = 1  # 8-bit name length
DIRENT_HEADER_SIZE = DIRENT_INODE_SIZE + DIRENT_NAME_LEN_SIZE

# Secure deletion modes
SECURE_DELETE_OVERWRITE = "overwrite"
SECURE_DELETE_REKEY = "rekey"
SECURE_DELETE_NONE = "none"

# Timestamps
TIMESTAMP_SIZE = 8  # 64-bit Unix timestamp

# Status flags
FLAG_ENCRYPTED = 0x01
FLAG_COMPRESSED = 0x02  # Reserved for future use
FLAG_DELETED = 0x04  # Soft delete flag
