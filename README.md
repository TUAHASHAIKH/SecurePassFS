# SecurePassFS: An Encrypted Filesystem-based Password Wallet

A secure, encrypted filesystem designed specifically for storing credentials and secrets with OS-level protections.

## Project Status

**Phase 1**: ✅ Core Infrastructure (COMPLETE)
- Superblock, Inode, Block Bitmap
- XSalsa20-Poly1305 encryption + Argon2id KDF
- Filesystem image creation/mounting
- CLI: `init`, `info` commands
- 18/18 tests passing

**Phase 2**: ✅ File Operations (COMPLETE)
- Directory entry management ✅
- Secret storage (add/get/list/delete) ✅
- Enhanced CLI commands ✅
- 20/20 operations tests passing ✅
- **Bug fixed**: Block retrieval now correctly handles block 0

**Phase 3**: ✅ Journaling & Recovery (COMPLETE)
- Write-ahead logging with transaction support ✅
- Journal entry serialization with CRC32 checksums ✅
- Crash recovery via journal replay on mount ✅
- Transaction commit/rollback/abort ✅
- 16/16 journal tests passing ✅

**Phase 4**: ✅ Advanced Security (COMPLETE)
- Secure deletion with multi-pass block overwriting ✅
- Cryptographic password generator with entropy calculation ✅
- Encrypted export/import for secret backup ✅
- Password strength assessment ✅
- 16/16 security tests passing ✅

**Future Enhancements**: 📋 (Optional)
- Filesystem rekeying (change passphrase)
- Auto-lock after timeout
- Two-factor authentication
- Browser extension integration

## Features

- **Encrypted Filesystem**: Purpose-built encrypted filesystem image format
- **Strong Cryptography**: XSalsa20-Poly1305 authenticated encryption with Argon2id key derivation
- **Simple CLI**: Easy-to-use command-line interface
- **OS Concepts**: Demonstrates inodes, block allocation, and encryption

## Project Structure

```
securepassfs/
├── core/              # Core filesystem implementation
│   ├── superblock.py  # Superblock structure
│   ├── inode.py       # Inode implementation
│   ├── block.py       # Block management
│   ├── journal.py     # Journaling system
│   └── crypto.py      # Encryption/decryption
├── fs/                # Filesystem operations
│   ├── image.py       # Image file management
│   ├── operations.py  # File operations (CRUD)
│   └── directory.py   # Directory management
├── cli/               # Command-line interface
│   └── main.py        # CLI entry point
├── tests/             # Test suite
│   ├── test_core.py
│   ├── test_fs.py
│   └── test_security.py
└── utils/             # Utilities
    ├── secure_memory.py
    └── constants.py
```

## Installation

```bash
# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate  # On Linux/Mac
# venv\Scripts\activate  # On Windows

# Install SecurePassFS
pip install -e .
```

## Quick Start

```bash
# Create a new encrypted filesystem image
securepassfs init mypasswords.spfs --size 10M

# Add a new secret
securepassfs add mypasswords.spfs --name "gmail" --username "user@gmail.com" --password "secret123"

# List all secrets
securepassfs list mypasswords.spfs

# Retrieve a secret
securepassfs get mypasswords.spfs --name "gmail"

# Delete a secret
securepassfs delete mypasswords.spfs --name "gmail"
```

## Security Model

- **Threat Model**: Protects against attackers with disk image access but no passphrase
- **Encryption**: XChaCha20-Poly1305 for authenticated encryption
- **Key Derivation**: Argon2id with configurable parameters
- **Secure Deletion**: Block overwriting + cryptographic rekeying

## Development Timeline

See [QUICKSTART.md](QUICKSTART.md) for the full development plan.

## License

MIT License - Educational Project
