# SecurePassFS - Quick Start Guide

**A secure, encrypted filesystem-based password manager with XSalsa20-Poly1305 encryption, Argon2id key derivation, and a modern GUI.**

---

## Table of Contents

1. [Installation](#installation)
2. [GUI Application](#gui-application)
3. [CLI Commands](#cli-commands)
4. [Usage Examples](#usage-examples)
5. [Architecture Overview](#architecture-overview)
6. [Security Considerations](#security-considerations)
7. [Development](#development)
8. [Troubleshooting](#troubleshooting)

---

## Installation

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- 10+ MB free disk space

### Step 1: Clone or Download the Project

```bash
cd /path/to/securepassfs
```

### Step 2: Create Virtual Environment

```bash
# Create virtual environment
python3 -m venv venv

# Activate it (Linux/Mac)
source venv/bin/activate

# Or on Windows
venv\Scripts\activate
```

**Why virtual environment?** Keeps dependencies isolated from your system Python installation.

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Install Tkinter (Linux Only - For GUI)

```bash
sudo apt-get install python3-tk
```

**Note**: On Windows and macOS, tkinter is usually included with Python.

---

## GUI Application

### Launching the GUI

```bash
# Make sure virtual environment is activated
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate  # Windows

# Launch GUI
python3 gui.py
```

### GUI Features Overview

The SecurePassFS GUI provides a modern, dark-themed interface for managing your password vault:

#### Main Window Components

1. **Toolbar** (Top)
   - **New Vault**: Create a new encrypted vault
   - **Open Vault**: Open an existing vault
   - **Lock**: Manually lock the current vault
   - **+ Add Secret**: Add a new password entry
   - **🔑 Generate**: Open password generator
   - **Export/Import**: Backup and restore operations

2. **Password List** (Left Panel)
   - Scrollable list of all secrets
   - Search bar for filtering
   - Click to select, double-click to copy password

3. **Detail Panel** (Right)
   - View secret details
   - Copy username/password/URL with one click
   - Show/hide password toggle
   - Edit, Delete, or Secure Delete buttons

4. **Status Bar** (Bottom)
   - Current vault status
   - Vault filename

#### Vault Operations

**Creating a New Vault:**
1. Click "New Vault" button
2. Choose location and filename (.spfs extension)
3. Set vault size (e.g., 10 MB)
4. Enter and confirm passphrase (min 8 characters)
5. Click "Create"

**Opening a Vault:**
1. Click "Open Vault" button
2. Browse to vault file (.spfs)
3. Enter passphrase
4. Click "Open"

**Locking a Vault:**
- Click "Lock" button, or
- Close the application, or
- Wait 5 minutes (auto-lock)

#### Managing Secrets

**Adding a Secret:**
1. Click "+ Add Secret"
2. Fill in details:
   - Name (required): e.g., "GitHub"
   - Username (required): e.g., "user@example.com"
   - Password (required): Enter manually or click "Generate"
   - URL (optional): e.g., "https://github.com"
   - Notes (optional): Additional information
3. Click "Add"

**Viewing a Secret:**
1. Click on secret name in list
2. Details appear in right panel
3. Click "👁 Show" to reveal password
4. Click "📋 Copy" buttons to copy fields

**Editing a Secret:**
1. Select secret in list
2. Click "Edit" button
3. Modify fields as needed
4. Click "Update"

**Deleting a Secret:**
- **Standard Delete**: Click "Delete" → Confirm
- **Secure Delete**: Click "Secure Delete" → Confirm (3-pass overwrite)

**Quick Copy:**
- Double-click any secret name to instantly copy password to clipboard

#### Password Generator

1. Click "🔑 Generate" button
2. Adjust settings:
   - **Length slider**: 8-64 characters
   - **Character sets**: Lowercase, Uppercase, Digits, Special
   - **Exclude ambiguous**: Remove 0, O, I, l, 1
3. Click "Generate" to create new password
4. View strength indicator (color-coded)
5. Click "Copy & Close" to use password

**Strength Levels:**
- 🔴 Very Weak (< 40 bits)
- 🟠 Weak (40-60 bits)
- 🟡 Moderate (60-80 bits)
- 🟢 Strong (80-100 bits)
- 🟢 Very Strong (100+ bits)

#### Backup & Restore

**Export Vault:**
1. Click "Export" button
2. Choose save location (.json file)
3. Enter export passphrase (can be different from vault passphrase)
4. Click "Export"
5. Store backup safely

**Import Vault:**
1. Click "Import" button
2. Browse to backup file (.json)
3. Enter export passphrase
4. Check "Overwrite existing secrets" if desired
5. Click "Import"

#### Keyboard Shortcuts

- `Ctrl+N`: New vault
- `Ctrl+O`: Open vault
- `Ctrl+L`: Lock vault
- `Ctrl+Q`: Quit application

#### Security Features

- **Auto-Lock**: Vault automatically locks after 5 minutes of inactivity
- **Clipboard Security**: Passwords copied to clipboard (manual clearing recommended)
- **No Password Display**: Passwords hidden by default (must click Show)
- **Secure Window**: No screenshots in password fields (depends on OS)

---

## CLI Commands
# Install SecurePassFS in development mode
pip install -e .

# Verify installation
python -m securepassfs.cli.main --help
```

### Step 4: Run Tests (Optional)

```bash
# Install test dependencies
pip install pytest pytest-cov

# Run all tests
pytest tests/ -v

# Should see: 38 passed
```

---

## Getting Started

### Create Your First Password Vault

```bash
# Create a 10MB encrypted filesystem
echo -e "mypassword\nmypassword" | python -m securepassfs.cli.main init passwords.spfs

# Or interactively (prompts for passphrase)
python -m securepassfs.cli.main init passwords.spfs
```

**What happens?**
- Creates a `passwords.spfs` file (10MB by default)
- Derives encryption key from your passphrase using Argon2id (64MB memory, 3 iterations)
- Initializes filesystem structure: superblock, inode table, block bitmap, journal area
- All data is encrypted with XSalsa20-Poly1305 authenticated encryption

### View Filesystem Information

```bash
echo "mypassword" | python -m securepassfs.cli.main info passwords.spfs
```

**Output shows:**
- Filesystem version and magic number
- Total size, block size (4096 bytes), and block counts
- Free vs used blocks
- Number of inodes (max 1024 files)
- Creation and last mount timestamps

### Add Your First Secret

```bash
echo "mypassword" | python -m securepassfs.cli.main add passwords.spfs \
    --name github \
    --username john.doe \
    --password "MySecretPass123!" \
    --url https://github.com \
    --notes "My GitHub account"
```

**What's stored?**
- Secret name (`github`)
- Username, password, URL, custom notes
- Creation and modification timestamps
- All encrypted with your passphrase

### Retrieve a Secret

```bash
echo "mypassword" | python -m securepassfs.cli.main get passwords.spfs --name github
```

**Output displays:**
```
          Secret: github          
┌──────────┬─────────────────────┐
│ Username │ john.doe            │
│ Password │ ••••••••            │  <- Hidden by default
│ URL      │ https://github.com  │
│ Notes    │ My GitHub account   │
│ Created  │ 2025-12-03 11:42:17 │
│ Modified │ 2025-12-03 11:42:17 │
└──────────┴─────────────────────┘
```

**Clipboard feature:** Password is automatically copied to clipboard and cleared after 30 seconds!

### List All Secrets

```bash
echo "mypassword" | python -m securepassfs.cli.main list passwords.spfs
```

Shows all stored secret names alphabetically sorted.

### Delete a Secret

```bash
echo -e "mypassword\ny" | python -m securepassfs.cli.main delete passwords.spfs --name github

# Or interactively
python -m securepassfs.cli.main delete passwords.spfs --name github
# (prompts for passphrase, then confirmation)
```

**Security note:** Current implementation marks blocks as free but doesn't overwrite data. Secure deletion with cryptographic rekeying is planned for Phase 4.

---

## Command Reference

### `init` - Create New Filesystem

**Syntax:**
```bash
python -m securepassfs.cli.main init IMAGE_PATH [OPTIONS]
```

**Arguments:**
- `IMAGE_PATH`: Path to the filesystem image file (e.g., `passwords.spfs`)

**Options:**
- `-s, --size TEXT`: Filesystem size (default: `10M`)
  - Examples: `10M`, `100M`, `1G`, `5242880` (bytes)
- `-b, --block-size INTEGER`: Block size in bytes (default: `4096`)
  - Must be power of 2: 512, 1024, 2048, 4096, 8192
- `-i, --max-inodes INTEGER`: Maximum files/directories (default: `1024`)

**Examples:**
```bash
# Default 10MB filesystem
python -m securepassfs.cli.main init vault.spfs

# Large 1GB vault with 2048 inodes
python -m securepassfs.cli.main init vault.spfs --size 1G --max-inodes 2048

# Small 5MB vault with 2KB blocks
python -m securepassfs.cli.main init vault.spfs --size 5M --block-size 2048
```

**Passphrase requirements:**
- Minimum 8 characters (recommended 16+)
- Case-sensitive
- No character restrictions
- Stored as Argon2id hash (never stored in plaintext)

---

### `info` - View Filesystem Details

**Syntax:**
```bash
python -m securepassfs.cli.main info IMAGE_PATH
```

**Arguments:**
- `IMAGE_PATH`: Path to existing `.spfs` file

**Example output:**
```
SecurePassFS Info: passwords.spfs
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Magic:         0x53504653 (SPFS)
Version:       1.0
Size:          10 MB (10,485,760 bytes)
Block size:    4096 bytes
Total blocks:  2560
Free blocks:   2558
Used blocks:   2
Inodes:        3 / 1024 used
Created:       2025-12-03 10:30:15
Last mount:    2025-12-03 11:42:01
```

**What it tells you:**
- **Magic**: Filesystem signature (always `SPFS`)
- **Version**: Format version (currently 1.0)
- **Size**: Total image file size
- **Blocks**: Allocation units (4KB each by default)
- **Inodes**: Files/directories (3 used = root dir + 2 secrets)

---

### `add` - Store a New Secret

**Syntax:**
```bash
python -m securepassfs.cli.main add IMAGE_PATH [OPTIONS]
```

**Required:**
- `IMAGE_PATH`: Path to `.spfs` file
- `-n, --name TEXT`: Unique secret name (identifier)

**Optional fields:**
- `-u, --username TEXT`: Account username/email
- `-p, --password TEXT`: Account password
- `--url TEXT`: Website/service URL
- `--notes TEXT`: Additional notes

**Examples:**

```bash
# Complete secret
echo "pass" | python -m securepassfs.cli.main add vault.spfs \
    -n gmail \
    -u user@gmail.com \
    -p "MyGmailPass!" \
    --url https://mail.google.com \
    --notes "Personal email account"

# Minimal secret (just name and password)
echo "pass" | python -m securepassfs.cli.main add vault.spfs \
    -n wifi-password \
    -p "MyHomeWifi123"

# Interactive (prompts for missing fields)
python -m securepassfs.cli.main add vault.spfs -n aws
# Enter filesystem passphrase: ****
# ✓ Secret 'aws' added successfully!
```

**Behavior:**
- Creates encrypted JSON file in filesystem
- Overwrites if secret name already exists
- Updates modification timestamp
- Allocates blocks as needed (1 block per ~4KB of data)

---

### `get` - Retrieve a Secret

**Syntax:**
```bash
python -m securepassfs.cli.main get IMAGE_PATH --name SECRET_NAME [OPTIONS]
```

**Arguments:**
- `IMAGE_PATH`: Path to `.spfs` file
- `-n, --name TEXT`: Secret name to retrieve (required)

**Options:**
- `-c, --clipboard`: Copy password to clipboard (default: enabled)
- `--show-password`: Display password in plain text (default: hidden)

**Examples:**

```bash
# Standard retrieval (password hidden, copied to clipboard)
echo "pass" | python -m securepassfs.cli.main get vault.spfs --name github

# Show password in terminal
echo "pass" | python -m securepassfs.cli.main get vault.spfs --name github --show-password

# Disable clipboard copy
echo "pass" | python -m securepassfs.cli.main get vault.spfs --name github --no-clipboard
```

**Clipboard behavior:**
- Password automatically copied (if pyperclip available)
- Auto-cleared after 30 seconds for security
- Terminal shows countdown timer
- Works on Linux (xclip), macOS (pbcopy), Windows (clip)

**Error handling:**
- Wrong passphrase: "Authentication failed"
- Secret not found: "Secret 'xyz' not found"
- Corrupted data: "Failed to decrypt"

---

### `list` - Show All Secrets

**Syntax:**
```bash
python -m securepassfs.cli.main list IMAGE_PATH
```

**Arguments:**
- `IMAGE_PATH`: Path to `.spfs` file

**Example:**
```bash
echo "pass" | python -m securepassfs.cli.main list vault.spfs
```

**Output:**
```
   Stored Secrets   
┏━━━━━━━━━━┳━━━━━━━━━┓
┃ Name     ┃ Count   ┃
┡━━━━━━━━━━╇━━━━━━━━━┩
│ aws      │         │
│ github   │         │
│ gmail    │         │
│ wifi     │         │
│          │ 4 total │
└──────────┴─────────┘
```

**Features:**
- Alphabetically sorted
- Shows total count
- Only displays secret names (not contents)
- Fast operation (reads directory only, not files)

---

### `delete` - Remove a Secret

**Syntax:**
```bash
python -m securepassfs.cli.main delete IMAGE_PATH --name SECRET_NAME
```

**Arguments:**
- `IMAGE_PATH`: Path to `.spfs` file
- `-n, --name TEXT`: Secret name to delete (required)

**Examples:**

```bash
# Interactive deletion (prompts for confirmation)
python -m securepassfs.cli.main delete vault.spfs --name old-account
# Enter passphrase: ****
# Delete secret 'old-account'? [y/n]: y
# ✓ Secret 'old-account' deleted successfully!

# Non-interactive (pipe 'y' for automation)
echo -e "pass\ny" | python -m securepassfs.cli.main delete vault.spfs --name temp
```

**What happens:**
1. Reads directory entries
2. Removes specified entry
3. Frees allocated blocks (marks as available)
4. Updates directory
5. Updates modification timestamp

**Note:** Regular delete marks blocks as free. For secure deletion with overwriting, use `secure-delete` command (Phase 4).

---

### `secure-delete` - Securely Delete with Overwriting

**Syntax:**
```bash
python -m securepassfs.cli.main secure-delete IMAGE_PATH --name SECRET_NAME [OPTIONS]
```

**Arguments:**
- `IMAGE_PATH`: Path to `.spfs` file
- `-n, --name TEXT`: Secret name to delete (required)

**Options:**
- `-p, --passes INTEGER`: Number of overwrite passes (default: 3)
- `-f, --force`: Skip confirmation prompt

**Examples:**

```bash
# Secure delete with default 3 passes
python -m securepassfs.cli.main secure-delete vault.spfs --name old-password
# Enter passphrase: ****
# Warning: This will overwrite 'old-password' 3 times before deletion.
# Securely delete secret 'old-password'? [y/n]: y
# ✓ Secret 'old-password' securely deleted (3 passes)!

# Use 7 passes for extra security
python -m securepassfs.cli.main secure-delete vault.spfs --name sensitive --passes 7

# Non-interactive
echo -e "pass\ny" | python -m securepassfs.cli.main secure-delete vault.spfs --name temp
```

**How it works:**
1. Reads all data blocks used by the secret
2. Overwrites each block multiple times:
   - Pass 1: Random data
   - Pass 2: All zeros
   - Pass 3: Random data again
   - ... (repeat for N passes)
3. Final pass: All zeros
4. Frees the blocks
5. Removes directory entry

**Security note:** Makes forensic recovery significantly harder compared to regular deletion.

---

### `generate-password` - Generate Secure Passwords

**Syntax:**
```bash
python -m securepassfs.cli.main generate-password [OPTIONS]
```

**Options:**
- `-l, --length INTEGER`: Password length (default: 16)
- `--no-uppercase`: Exclude uppercase letters
- `--no-lowercase`: Exclude lowercase letters
- `--no-digits`: Exclude digits
- `--no-special`: Exclude special characters
- `--exclude-ambiguous`: Exclude ambiguous chars (0,O,l,1,I,|)
- `-c, --count INTEGER`: Number of passwords to generate (default: 1)

**Examples:**

```bash
# Generate default 16-character password
python -m securepassfs.cli.main generate-password
# Password:
#   aB3!xY9@mN7$pQ2&
#   Strength: strong (103.6 bits entropy)
#   ✓ Copied to clipboard

# Generate 5 passwords of length 24
python -m securepassfs.cli.main generate-password --length 24 --count 5

# Generate password without special characters
python -m securepassfs.cli.main generate-password -l 20 --no-special

# Generate easy-to-read password (no ambiguous characters)
python -m securepassfs.cli.main generate-password -l 16 --exclude-ambiguous

# Generate PIN (digits only)
python -m securepassfs.cli.main generate-password -l 8 --no-lowercase --no-uppercase --no-special
# Password:
#   85729143
#   Strength: weak (26.6 bits entropy)
```

**Features:**
- Cryptographically secure random generation (`secrets` module)
- Entropy calculation (log2(charset^length))
- Strength assessment (very weak / weak / moderate / strong / very strong)
- Auto-copy first password to clipboard
- Character set customization

---

### `export` - Export Secrets to Encrypted Backup

**Syntax:**
```bash
python -m securepassfs.cli.main export IMAGE_PATH OUTPUT_FILE [OPTIONS]
```

**Arguments:**
- `IMAGE_PATH`: Path to `.spfs` file
- `OUTPUT_FILE`: Path to output JSON file

**Options:**
- `--export-passphrase`: Passphrase for export encryption (prompted if not provided)

**Examples:**

```bash
# Export all secrets
python -m securepassfs.cli.main export vault.spfs backup.json
# Enter filesystem passphrase: ****
# Export passphrase: ************
# Confirm: ************
# ✓ Exported 15 secrets to backup.json
# Note: Keep this file secure - it contains encrypted secrets

# Automated export
echo -e "filesystem_pass\nexport_pass\nexport_pass" | \
  python -m securepassfs.cli.main export vault.spfs backup_$(date +%F).json
```

**Export format:**
```json
{
  "version": 1,
  "salt": "hex-encoded-salt",
  "nonce": "hex-encoded-nonce",
  "data": "hex-encoded-encrypted-data"
}
```

**Security:**
- Export file is encrypted with separate passphrase (can differ from filesystem passphrase)
- Uses XSalsa20-Poly1305 authenticated encryption
- Argon2id key derivation
- Safe to store in cloud/external backup

---

### `import` - Import Secrets from Backup

**Syntax:**
```bash
python -m securepassfs.cli.main import IMAGE_PATH INPUT_FILE [OPTIONS]
```

**Arguments:**
- `IMAGE_PATH`: Path to `.spfs` file
- `INPUT_FILE`: Path to export JSON file

**Options:**
- `--export-passphrase`: Passphrase used for export (prompted if not provided)
- `--overwrite`: Overwrite existing secrets with same names

**Examples:**

```bash
# Import secrets (skip existing)
python -m securepassfs.cli.main import vault.spfs backup.json
# Enter filesystem passphrase: ****
# Export passphrase: ************
# ✓ Imported 12 secrets successfully!
# Note: Existing secrets were skipped. Use --overwrite to replace them.

# Import and overwrite existing
python -m securepassfs.cli.main import vault.spfs backup.json --overwrite
# ✓ Imported 15 secrets successfully!

# Restore to new filesystem
echo -e "new_fs_pass\nnew_fs_pass" | python -m securepassfs.cli.main init restored.spfs
echo -e "new_fs_pass\nexport_pass" | python -m securepassfs.cli.main import restored.spfs backup.json
```

**Behavior:**
- By default, skips secrets that already exist (safe mode)
- With `--overwrite`: replaces existing secrets
- Validates export passphrase before importing
- Reports number of secrets imported

**Error handling:**
- Wrong export passphrase: "Invalid passphrase or corrupted export"
- Corrupted export file: "Unsupported export version"

---

## Usage Examples

### Complete Workflow

```bash
# 1. Create filesystem
python -m securepassfs.cli.main init work.spfs --size 50M
# Enter passphrase: ************
# Confirm passphrase: ************
# ✓ Filesystem created successfully!

# 2. Add work credentials
echo "mypass" | python -m securepassfs.cli.main add work.spfs \
    -n "company-vpn" \
    -u john.doe \
    -p "VpnP@ss2024!" \
    --notes "Office VPN - renew annually"

echo "mypass" | python -m securepassfs.cli.main add work.spfs \
    -n "gitlab" \
    -u john.doe@company.com \
    -p "Git!Pass99" \
    --url https://gitlab.company.com

echo "mypass" | python -m securepassfs.cli.main add work.spfs \
    -n "aws-console" \
    -u john.doe+work \
    -p "AwS$ecure2024" \
    --url https://console.aws.amazon.com \
    --notes "Root account - MFA enabled"

# 3. List all secrets
echo "mypass" | python -m securepassfs.cli.main list work.spfs
# Shows: aws-console, company-vpn, gitlab (3 total)

# 4. Retrieve specific secret
echo "mypass" | python -m securepassfs.cli.main get work.spfs --name gitlab
# Password copied to clipboard!

# 5. Check filesystem usage
echo "mypass" | python -m securepassfs.cli.main info work.spfs
# Shows: 5 / 12288 blocks used, 4 / 1024 inodes used

# 6. Delete old credential
echo -e "mypass\ny" | python -m securepassfs.cli.main delete work.spfs --name company-vpn
# ✓ Secret deleted!
```

### Managing Multiple Vaults

```bash
# Separate vaults for different purposes
python -m securepassfs.cli.main init personal.spfs --size 20M
python -m securepassfs.cli.main init work.spfs --size 50M
python -m securepassfs.cli.main init crypto.spfs --size 10M

# Use different passphrases for each!
# personal.spfs: Personal accounts (social, email, banking)
# work.spfs: Work credentials (VPN, GitLab, AWS)
# crypto.spfs: Cryptocurrency wallets/seeds
```

### Automation Scripts

```bash
#!/bin/bash
# backup-passwords.sh - Automated password backup

VAULT="passwords.spfs"
PASSPHRASE="your-secure-passphrase"
BACKUP_DIR="$HOME/backups/passwords"

# Create backup directory
mkdir -p "$BACKUP_DIR"

# Copy vault with timestamp
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
cp "$VAULT" "$BACKUP_DIR/passwords_$TIMESTAMP.spfs"

# Keep only last 7 backups
cd "$BACKUP_DIR"
ls -t passwords_*.spfs | tail -n +8 | xargs rm -f

echo "Backup created: passwords_$TIMESTAMP.spfs"
```

---

## Architecture Overview

### Filesystem Layout

```
┌─────────────────────────────────────────────────┐
│ Superblock (160 bytes)                          │
│ - Magic: 0x53504653 ("SPFS")                    │
│ - Version, sizes, block counts                  │
│ - Creation/mount timestamps                     │
│ - Salt for key derivation                       │
├─────────────────────────────────────────────────┤
│ Inode Table (130 bytes × 1024 inodes)           │
│ - Type (file/directory)                         │
│ - Size, block count                             │
│ - Direct block pointers (12)                    │
│ - Indirect block pointer (1)                    │
│ - Timestamps (created, modified, accessed)      │
│ - 24-byte nonce for encryption                  │
├─────────────────────────────────────────────────┤
│ Block Bitmap (1 bit per block)                  │
│ - Tracks free/allocated blocks                  │
│ - Fast first-fit allocation                     │
├─────────────────────────────────────────────────┤
│ Journal Area (1024 blocks reserved)             │
│ - Write-ahead logging (Phase 3)                 │
│ - Transaction commit/rollback                   │
├─────────────────────────────────────────────────┤
│ Data Blocks (4096 bytes each)                   │
│ - Encrypted file contents                       │
│ - Directory entries                             │
│ - Secret JSON data                              │
│ - All authenticated with Poly1305 MAC           │
└─────────────────────────────────────────────────┘
```

### Encryption Flow

```
User Passphrase
      ↓
Argon2id KDF (64MB memory, 3 iterations, 4 threads)
      ↓
32-byte Master Key
      ↓
XSalsa20-Poly1305 Authenticated Encryption
      ↓
├─ Superblock data (after salt)
├─ Inode metadata
├─ Directory entries
└─ File contents (secrets)
```

**Key points:**
- Each inode has unique 24-byte nonce
- Nonce never reused (regenerated on write)
- Poly1305 MAC prevents tampering
- No plaintext data on disk (except magic number)

### Secret Storage Format

Secrets stored as encrypted JSON files:

```json
{
  "name": "github",
  "username": "john.doe",
  "password": "MySecretPass123!",
  "url": "https://github.com",
  "notes": "My GitHub account",
  "created": "2025-12-03T11:42:17Z",
  "modified": "2025-12-03T11:42:17Z"
}
```

**Storage process:**
1. Serialize secret to JSON
2. Encrypt with inode's unique nonce
3. Split into 4KB blocks
4. Allocate blocks via bitmap
5. Write encrypted blocks to disk
6. Update inode pointers

### Directory Structure

```
/ (root inode 0)
  secrets/
    ├── github.secret
    ├── gmail.secret
    ├── aws.secret
    └── ...
```

**Directory entries:**
- Name (max 255 bytes UTF-8)
- Inode number (4 bytes)
- Serialized and encrypted like files

---

## Security Considerations

### ✅ What SecurePassFS Protects Against

1. **Disk access without passphrase**
   - All data encrypted at rest
   - Strong key derivation (Argon2id)
   
2. **Data tampering**
   - Poly1305 MAC authentication
   - Detects modified ciphertext

3. **Brute force attacks**
   - Argon2id is memory-hard (64MB per attempt)
   - Slows down GPU-based cracking

4. **Rainbow table attacks**
   - Random salt per filesystem
   - Unique nonce per encryption

### ⚠️ Limitations & Threats

1. **No protection if passphrase compromised**
   - Solution: Use strong passphrase (16+ chars, random)
   
2. **No memory protection**
   - Python doesn't offer secure memory zeroing
   - Secrets may linger in RAM/swap
   
3. **No secure deletion yet**
   - Deleted data blocks not overwritten (Phase 4)
   - Old data recoverable with forensic tools

4. **No rate limiting**
   - Attacker can attempt many passphrases
   - Mitigation: Argon2id is slow (~0.5s per attempt)

5. **No multi-factor authentication**
   - Single passphrase is only protection
   - Planned for Phase 5

### Best Practices

```bash
# ✅ DO: Use strong passphrases
# Good: "correct-horse-battery-staple-2024-secure"
# Bad: "password123"

# ✅ DO: Keep backups encrypted
cp passwords.spfs ~/backups/passwords_$(date +%F).spfs
chmod 600 ~/backups/passwords_*.spfs

# ✅ DO: Use different passphrases for different vaults
# personal.spfs: passphrase-A
# work.spfs: passphrase-B

# ❌ DON'T: Store passphrase in scripts
# Bad: echo "mypassword" | python -m securepassfs...
# Use interactive prompts or secure key management

# ❌ DON'T: Share filesystem images
# Even if "I'll change the passphrase later"
# Old data still encrypted with old key

# ✅ DO: Verify integrity
echo "pass" | python -m securepassfs.cli.main info vault.spfs
# Should succeed - if authentication fails, image corrupted
```

---

## Development

### Project Structure

```
securepassfs/
├── core/                     # Core filesystem primitives
│   ├── __init__.py
│   ├── superblock.py         # Filesystem metadata (160 bytes)
│   ├── inode.py              # File/dir metadata (130 bytes)
│   ├── block.py              # Block bitmap allocation
│   ├── crypto.py             # Encryption/KDF
│   └── journal.py            # Journaling (Phase 3)
│
├── fs/                       # Filesystem operations
│   ├── __init__.py
│   ├── image.py              # Image create/mount/unmount
│   ├── directory.py          # Directory entry management
│   └── operations.py         # File CRUD operations
│
├── cli/                      # Command-line interface
│   ├── __init__.py
│   └── main.py               # Click-based CLI
│
├── utils/                    # Utilities
│   ├── __init__.py
│   ├── constants.py          # Global constants
│   └── secure_memory.py      # Memory zeroing (planned)
│
└── tests/                    # Test suite
    ├── __init__.py
    ├── test_core.py          # Unit tests for core/
    ├── test_fs.py            # Unit tests for fs/
    └── test_operations.py    # Integration tests
```

### Running Tests

```bash
# All tests
pytest tests/ -v

# Specific test file
pytest tests/test_operations.py -v

# Specific test class
pytest tests/test_operations.py::TestFilesystemOperations -v

# Specific test
pytest tests/test_operations.py::TestFilesystemOperations::test_add_and_get_secret -v

# With coverage report
pytest tests/ --cov=securepassfs --cov-report=html
open htmlcov/index.html
```

**Current test status:** 70/70 passing (100%)
- 13 core tests (superblock, inode, bitmap, crypto)
- 5 filesystem tests (image creation, mount/unmount)
- 16 journal tests (transactions, crash recovery)
- 20 operations tests (directories, secrets, file I/O)
- 16 security tests (password generation, secure deletion, export/import)

### Code Style

```bash
# Format code (if you have black installed)
pip install black
black securepassfs/ tests/

# Type checking (if you have mypy)
pip install mypy
mypy securepassfs/

# Linting (if you have pylint)
pip install pylint
pylint securepassfs/
```

### Adding a New Feature

1. **Write tests first** (TDD approach)
2. **Implement in core/fs layer**
3. **Add CLI command**
4. **Update documentation**
5. **Run full test suite**

Example - adding password generation:

```python
# 1. tests/test_operations.py
def test_generate_password():
    password = generate_secure_password(length=16, special_chars=True)
    assert len(password) == 16
    assert any(c in "!@#$%^&*" for c in password)

# 2. securepassfs/utils/password_gen.py
import secrets, string

def generate_secure_password(length=16, special_chars=True):
    alphabet = string.ascii_letters + string.digits
    if special_chars:
        alphabet += "!@#$%^&*"
    return ''.join(secrets.choice(alphabet) for _ in range(length))

# 3. securepassfs/cli/main.py
@cli.command()
@click.option('--length', default=16)
def generate(length):
    """Generate a secure random password"""
    from ..utils.password_gen import generate_secure_password
    pwd = generate_secure_password(length)
    click.echo(f"Generated: {pwd}")
    pyperclip.copy(pwd)

# 4. Update QUICKSTART.md
# 5. pytest tests/ -v
```

---

## Troubleshooting

### "ModuleNotFoundError: No module named 'securepassfs'"

**Cause:** Package not installed or virtual environment not activated.

**Solution:**
```bash
source venv/bin/activate
pip install -e .
```

---

### "error: externally-managed-environment"

**Cause:** System Python is protected (Debian/Ubuntu).

**Solution:** Use virtual environment (see Installation)

---

### "Authentication failed" when opening vault

**Cause:** Wrong passphrase or corrupted image.

**Solution:**
1. Verify passphrase (case-sensitive!)
2. Check file integrity: `ls -lh vault.spfs`
3. Try backup if available
4. If unrecoverable, data is lost (encryption works!)

---

### "RuntimeWarning: securepassfs.cli.main found in sys.modules"

**Cause:** Python module execution quirk (harmless).

**Solution:** Ignore warning or use entry point (future):
```bash
# Will work after setup.py entry_points configured
securepassfs add vault.spfs -n test
```

---

### Clipboard not working

**Cause:** Missing clipboard tool.

**Solution:**
```bash
# Linux
sudo apt install xclip  # or xsel

# macOS - should work out of box (pbcopy)

# Windows - should work out of box (clip)

# Or disable clipboard
python -m securepassfs.cli.main get vault.spfs --name test --no-clipboard
```

---

### Tests failing with "struct.error"

**Cause:** Struct format size mismatch (should be fixed).

**Check:**
```python
# Superblock should be 160 bytes
# Inode should be 130 bytes
```

**Solution:** Report as bug if persists.

---

### "No space left" when adding secret

**Cause:** Filesystem full.

**Check:**
```bash
echo "pass" | python -m securepassfs.cli.main info vault.spfs
# Look at: Free blocks: 0 / 2560
```

**Solution:**
1. Delete unused secrets
2. Create larger filesystem
3. Or increase size (not currently supported - would need resize tool)

---

## Current Implementation Status

### ✅ Phase 1: Core Infrastructure (COMPLETE)
- Superblock with filesystem metadata
- Inode table (file/directory metadata)
- Block bitmap (free/allocated tracking)
- XSalsa20-Poly1305 authenticated encryption
- Argon2id key derivation function
- Filesystem image creation and management
- CLI: `init`, `info` commands
- **Tests:** 18/18 passing

### ✅ Phase 2: File Operations (COMPLETE)
- Directory entry serialization/deserialization
- Directory management (add, remove, rename, list)
- Secret class with JSON serialization
- File create/read/write/delete operations
- CLI: `add`, `get`, `list`, `delete` commands
- Rich terminal output formatting
- Clipboard integration with auto-clear
- **Tests:** 20/20 passing
- **Bug fixed**: Block retrieval now handles block 0 correctly

### ✅ Phase 3: Journaling & Recovery (COMPLETE)
- Write-ahead logging for crash recovery ✅
- Transaction begin/commit/rollback ✅
- Automatic journal replay on mount ✅
- Atomic multi-block updates ✅
- **Tests:** 16/16 passing

### ✅ Phase 4: Advanced Security (COMPLETE)
- Secure deletion with block overwriting (3-7 passes) ✅
- Password generator with configurable options ✅
- Encrypted backup export/import ✅
- Password strength assessment ✅
- CLI: `secure-delete`, `generate-password`, `export`, `import` ✅
- **Tests:** 16/16 passing

### 🎉 Project Status: FEATURE COMPLETE

All core features implemented and tested!

**Total:** 70/70 tests passing (100%)

**Future Enhancements** (Optional):
- Filesystem rekeying (change passphrase without re-encrypting)
- Auto-lock after timeout
- Browser extension integration
- Mobile app support
- Hardware security key integration

---

## Next Steps

**For Users:**
1. Create your first vault: `python -m securepassfs.cli.main init myvault.spfs`
2. Generate strong passwords: `python -m securepassfs.cli.main generate-password -l 20`
3. Add important credentials with generated passwords
4. Set up automated encrypted backups with `export`
5. Practice disaster recovery (restore from backup with `import`)

**For Developers:**
1. Read architecture overview in this guide
2. Explore tests: `pytest tests/ -v`
3. Add custom features (e.g., password history, tags, search)
4. Contribute improvements!

---

## License

MIT License - Educational Project

**Disclaimer:** This is an educational implementation. For production password management, use established tools like Bitwarden, 1Password, or KeePassXC.
