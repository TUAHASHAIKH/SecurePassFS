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

**Phase 5**: ✅ Graphical User Interface (COMPLETE)
- Modern dark-themed GUI with CustomTkinter ✅
- Password list with search/filter ✅
- Secret detail panel with copy-to-clipboard ✅
- Password generator dialog with strength indicator ✅
- Export/import dialogs ✅
- Auto-lock after 5 minutes inactivity ✅

**Future Enhancements**: 📋 (Optional)
- System tray integration
- Filesystem rekeying (change passphrase)
- Two-factor authentication
- Browser extension integration

## Features

- **Encrypted Filesystem**: Purpose-built encrypted filesystem image format
- **Strong Cryptography**: XSalsa20-Poly1305 authenticated encryption with Argon2id key derivation
- **Modern GUI**: Beautiful dark-themed graphical interface with CustomTkinter
- **Simple CLI**: Easy-to-use command-line interface
- **Password Generator**: Cryptographically strong password generation with entropy analysis
- **Secure Deletion**: Multi-pass block overwriting for unrecoverable deletion
- **Backup/Restore**: Encrypted export and import functionality
- **Auto-Lock**: Automatic vault locking after inactivity
- **OS Concepts**: Demonstrates inodes, block allocation, journaling, and encryption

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
├── gui/               # Graphical user interface
│   ├── main_window.py # Main application window
│   ├── dialogs.py     # Dialog windows
│   └── widgets.py     # Custom widgets
├── cli/               # Command-line interface
│   └── main.py        # CLI entry point
├── tests/             # Test suite
│   ├── test_core.py
│   ├── test_fs.py
│   └── test_security.py
└── utils/             # Utilities
    ├── security.py    # Password generator & secure deletion
    └── constants.py
```

## Installation

```bash
# Clone repository
git clone https://github.com/TUAHASHAIKH/SecurePassFS.git
cd SecurePassFS

# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate  # On Linux/Mac
# venv\Scripts\activate  # On Windows

# Install dependencies
pip install -r requirements.txt

# Linux only: Install tkinter for GUI
sudo apt-get install python3-tk
```

## Quick Start

### GUI Mode (Recommended)

```bash
# Activate virtual environment first
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate  # Windows

# Launch GUI
python3 gui.py
```

**Features:**
- Create/open vaults with dialog windows
- Search and filter secrets
- Copy passwords to clipboard with one click
- Generate strong passwords with visual strength indicator
- Export/import encrypted backups
- Auto-lock after 5 minutes of inactivity

### CLI Mode

```bash
# Create a new encrypted vault
python3 -m securepassfs.cli.main init myvault.spfs --size 10

# Add a secret
python3 -m securepassfs.cli.main add myvault.spfs

# List all secrets
python3 -m securepassfs.cli.main list myvault.spfs

# Get a secret
python3 -m securepassfs.cli.main get myvault.spfs github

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
