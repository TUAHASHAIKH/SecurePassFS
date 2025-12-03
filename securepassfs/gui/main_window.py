"""Main window for SecurePassFS GUI."""
import customtkinter as ctk
from tkinter import filedialog, messagebox
import os
from pathlib import Path
from typing import Optional
import threading

from securepassfs.fs.image import FilesystemImage
from securepassfs.fs.operations import FilesystemOperations, Secret
from securepassfs.utils.security import PasswordGenerator

from .dialogs import (
    CreateVaultDialog, 
    OpenVaultDialog, 
    AddSecretDialog,
    PasswordGeneratorDialog,
    ExportDialog,
    ImportDialog
)
from .widgets import PasswordListView, SecretDetailPanel


class MainWindow(ctk.CTk):
    """Main application window."""
    
    def __init__(self):
        super().__init__()
        
        # Configure window
        self.title("SecurePassFS - Password Manager")
        self.geometry("1200x700")
        
        # Set theme
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        # State
        self.fs: Optional[FilesystemImage] = None
        self.ops: Optional[FilesystemOperations] = None
        self.current_vault_path: Optional[str] = None
        self.auto_lock_timer: Optional[threading.Timer] = None
        self.lock_timeout = 300  # 5 minutes
        
        # Build UI
        self._create_menu()
        self._create_toolbar()
        self._create_main_layout()
        self._create_statusbar()
        
        # Show welcome screen
        self._show_welcome()
        
        # Bind events
        self.protocol("WM_DELETE_WINDOW", self._on_closing)
        self.bind("<Control-n>", lambda e: self._create_vault())
        self.bind("<Control-o>", lambda e: self._open_vault())
        self.bind("<Control-l>", lambda e: self._lock_vault())
        self.bind("<Control-q>", lambda e: self._on_closing())
        
    def _create_menu(self):
        """Create menu bar."""
        # CustomTkinter doesn't have native menu, use toolbar buttons instead
        pass
    
    def _create_toolbar(self):
        """Create top toolbar."""
        self.toolbar = ctk.CTkFrame(self, height=50, corner_radius=0)
        self.toolbar.pack(fill="x", padx=0, pady=0)
        self.toolbar.pack_propagate(False)
        
        # Left side buttons
        left_frame = ctk.CTkFrame(self.toolbar, fg_color="transparent")
        left_frame.pack(side="left", padx=10, pady=5)
        
        self.btn_new_vault = ctk.CTkButton(
            left_frame, text="New Vault", width=100,
            command=self._create_vault
        )
        self.btn_new_vault.pack(side="left", padx=5)
        
        self.btn_open_vault = ctk.CTkButton(
            left_frame, text="Open Vault", width=100,
            command=self._open_vault
        )
        self.btn_open_vault.pack(side="left", padx=5)
        
        self.btn_lock_vault = ctk.CTkButton(
            left_frame, text="Lock", width=80,
            command=self._lock_vault, state="disabled"
        )
        self.btn_lock_vault.pack(side="left", padx=5)
        
        # Separator
        separator = ctk.CTkFrame(left_frame, width=2, height=30, fg_color="gray30")
        separator.pack(side="left", padx=10)
        
        # Action buttons
        self.btn_add = ctk.CTkButton(
            left_frame, text="+ Add Secret", width=100,
            command=self._add_secret, state="disabled"
        )
        self.btn_add.pack(side="left", padx=5)
        
        self.btn_generate = ctk.CTkButton(
            left_frame, text="🔑 Generate", width=100,
            command=self._generate_password, state="disabled"
        )
        self.btn_generate.pack(side="left", padx=5)
        
        # Right side buttons
        right_frame = ctk.CTkFrame(self.toolbar, fg_color="transparent")
        right_frame.pack(side="right", padx=10, pady=5)
        
        self.btn_export = ctk.CTkButton(
            right_frame, text="Export", width=80,
            command=self._export_vault, state="disabled"
        )
        self.btn_export.pack(side="left", padx=5)
        
        self.btn_import = ctk.CTkButton(
            right_frame, text="Import", width=80,
            command=self._import_vault, state="disabled"
        )
        self.btn_import.pack(side="left", padx=5)
        
    def _create_main_layout(self):
        """Create main content area."""
        # Main container
        self.main_container = ctk.CTkFrame(self, corner_radius=0)
        self.main_container.pack(fill="both", expand=True, padx=0, pady=0)
        
        # Left panel - Password list
        self.left_panel = ctk.CTkFrame(self.main_container, width=400)
        self.left_panel.pack(side="left", fill="both", expand=False, padx=5, pady=5)
        self.left_panel.pack_propagate(False)
        
        # Search bar
        search_frame = ctk.CTkFrame(self.left_panel, fg_color="transparent")
        search_frame.pack(fill="x", padx=5, pady=5)
        
        self.search_entry = ctk.CTkEntry(
            search_frame, placeholder_text="🔍 Search secrets...",
            height=35
        )
        self.search_entry.pack(fill="x")
        self.search_entry.bind("<KeyRelease>", self._on_search)
        
        # Password list
        self.password_list = PasswordListView(
            self.left_panel, 
            on_select=self._on_secret_selected,
            on_double_click=self._on_secret_double_click
        )
        self.password_list.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Right panel - Secret details
        self.right_panel = ctk.CTkFrame(self.main_container)
        self.right_panel.pack(side="right", fill="both", expand=True, padx=5, pady=5)
        
        self.detail_panel = SecretDetailPanel(
            self.right_panel,
            on_edit=self._edit_secret,
            on_delete=self._delete_secret,
            on_secure_delete=self._secure_delete_secret
        )
        self.detail_panel.pack(fill="both", expand=True)
        
    def _create_statusbar(self):
        """Create bottom status bar."""
        self.statusbar = ctk.CTkFrame(self, height=30, corner_radius=0)
        self.statusbar.pack(fill="x", side="bottom")
        self.statusbar.pack_propagate(False)
        
        self.status_label = ctk.CTkLabel(
            self.statusbar, text="No vault loaded",
            anchor="w"
        )
        self.status_label.pack(side="left", padx=10)
        
        self.vault_name_label = ctk.CTkLabel(
            self.statusbar, text="",
            anchor="e"
        )
        self.vault_name_label.pack(side="right", padx=10)
        
    def _show_welcome(self):
        """Show welcome screen when no vault is loaded."""
        welcome_frame = ctk.CTkFrame(self.right_panel)
        welcome_frame.pack(fill="both", expand=True)
        
        welcome_label = ctk.CTkLabel(
            welcome_frame,
            text="Welcome to SecurePassFS\n\n"
                 "Create a new vault or open an existing one to get started.",
            font=("Arial", 16),
            justify="center"
        )
        welcome_label.pack(expand=True)
        
    def _create_vault(self):
        """Create a new vault."""
        dialog = CreateVaultDialog(self)
        if dialog.result:
            path, size, passphrase = dialog.result
            try:
                # Create filesystem
                FilesystemImage.create(path, size, passphrase)
                self._update_status(f"Created vault: {path}")
                
                # Open it
                self._open_vault_internal(path, passphrase)
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to create vault: {e}")
    
    def _open_vault(self):
        """Open an existing vault."""
        dialog = OpenVaultDialog(self)
        if dialog.result:
            path, passphrase = dialog.result
            self._open_vault_internal(path, passphrase)
    
    def _open_vault_internal(self, path: str, passphrase: str):
        """Internal method to open and mount a vault."""
        try:
            # Close existing vault
            if self.fs:
                self.fs.unmount()
            
            # Clear UI before opening new vault
            self.password_list.clear()
            self.detail_panel.clear()
            
            # Open new vault
            self.fs = FilesystemImage(path)
            self.fs.mount(passphrase)
            self.ops = FilesystemOperations(self.fs)
            self.current_vault_path = path
            
            # Update UI
            self._enable_vault_controls()
            self._load_secrets()
            self._update_status(f"Vault unlocked: {Path(path).name}")
            self.vault_name_label.configure(text=Path(path).name)
            
            # Start auto-lock timer
            self._reset_auto_lock()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open vault: {e}")
    
    def _lock_vault(self):
        """Lock the current vault."""
        if self.fs:
            self.fs.unmount()
            self.fs = None
            self.ops = None
            
            # Update UI
            self._disable_vault_controls()
            self.password_list.clear()
            self.detail_panel.clear()
            self._update_status("Vault locked")
            
            # Cancel auto-lock timer
            if self.auto_lock_timer:
                self.auto_lock_timer.cancel()
    
    def _enable_vault_controls(self):
        """Enable controls when vault is open."""
        self.btn_lock_vault.configure(state="normal")
        self.btn_add.configure(state="normal")
        self.btn_generate.configure(state="normal")
        self.btn_export.configure(state="normal")
        self.btn_import.configure(state="normal")
        self.search_entry.configure(state="normal")
    
    def _disable_vault_controls(self):
        """Disable controls when vault is closed."""
        self.btn_lock_vault.configure(state="disabled")
        self.btn_add.configure(state="disabled")
        self.btn_generate.configure(state="disabled")
        self.btn_export.configure(state="disabled")
        self.btn_import.configure(state="disabled")
        self.search_entry.configure(state="disabled")
    
    def _load_secrets(self):
        """Load all secrets from vault."""
        if not self.ops:
            return
        
        try:
            secrets = self.ops.list_secrets()
            self.password_list.load_secrets(secrets)
            self._update_status(f"Loaded {len(secrets)} secrets")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load secrets: {e}")
    
    def _on_search(self, event):
        """Handle search input."""
        query = self.search_entry.get().lower()
        self.password_list.filter_secrets(query)
    
    def _on_secret_selected(self, name: str):
        """Handle secret selection."""
        if not self.ops:
            return
        
        try:
            secret = self.ops.get_secret(name)
            self.detail_panel.show_secret(secret)
            self._reset_auto_lock()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load secret: {e}")
    
    def _on_secret_double_click(self, name: str):
        """Handle secret double-click (copy password)."""
        if not self.ops:
            return
        
        try:
            secret = self.ops.get_secret(name)
            self.clipboard_clear()
            self.clipboard_append(secret.password)
            self._update_status(f"Copied password for '{name}' to clipboard")
            self._reset_auto_lock()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to copy password: {e}")
    
    def _add_secret(self):
        """Add a new secret."""
        if not self.ops:
            return
        
        dialog = AddSecretDialog(self, mode="add")
        if dialog.result:
            name, username, password, url, notes = dialog.result
            try:
                secret = Secret(name, username, password, url, notes)
                self.ops.add_secret(name, secret)
                self._load_secrets()
                self._update_status(f"Added secret: {name}")
                self._reset_auto_lock()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to add secret: {e}")
    
    def _edit_secret(self, secret: Secret):
        """Edit an existing secret."""
        if not self.ops:
            return
        
        dialog = AddSecretDialog(self, mode="edit", secret=secret)
        if dialog.result:
            name, username, password, url, notes = dialog.result
            try:
                # Delete old and add new (update)
                self.ops.delete_secret(secret.name)
                new_secret = Secret(name, username, password, url, notes)
                self.ops.add_secret(name, new_secret)
                self._load_secrets()
                self.detail_panel.show_secret(new_secret)
                self._update_status(f"Updated secret: {name}")
                self._reset_auto_lock()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to update secret: {e}")
    
    def _delete_secret(self, secret: Secret):
        """Delete a secret."""
        if not self.ops:
            return
        
        result = messagebox.askyesno(
            "Confirm Delete",
            f"Are you sure you want to delete '{secret.name}'?"
        )
        if result:
            try:
                self.ops.delete_secret(secret.name)
                self._load_secrets()
                self.detail_panel.clear()
                self._update_status(f"Deleted secret: {secret.name}")
                self._reset_auto_lock()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to delete secret: {e}")
    
    def _secure_delete_secret(self, secret: Secret):
        """Securely delete a secret."""
        if not self.ops:
            return
        
        result = messagebox.askyesno(
            "Confirm Secure Delete",
            f"Securely delete '{secret.name}' with 3-pass overwrite?\n"
            "This cannot be undone."
        )
        if result:
            try:
                self.ops.secure_delete_secret(secret.name, passes=3)
                self._load_secrets()
                self.detail_panel.clear()
                self._update_status(f"Securely deleted: {secret.name}")
                self._reset_auto_lock()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to secure delete: {e}")
    
    def _generate_password(self):
        """Open password generator dialog."""
        dialog = PasswordGeneratorDialog(self)
        if dialog.result:
            # Password was generated and copied
            self._update_status("Password generated and copied to clipboard")
    
    def _export_vault(self):
        """Export vault to encrypted backup."""
        if not self.ops:
            return
        
        dialog = ExportDialog(self)
        if dialog.result:
            output_path, export_passphrase = dialog.result
            try:
                import json
                export_data = self.ops.export_secrets(export_passphrase)
                with open(output_path, 'w') as f:
                    json.dump(export_data, f, indent=2)
                self._update_status(f"Exported to: {output_path}")
                messagebox.showinfo("Success", f"Vault exported to:\n{output_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export: {e}")
    
    def _import_vault(self):
        """Import secrets from encrypted backup."""
        if not self.ops:
            return
        
        dialog = ImportDialog(self)
        if dialog.result:
            import_path, import_passphrase, overwrite = dialog.result
            try:
                import json
                with open(import_path, 'r') as f:
                    import_data = json.load(f)
                
                count = self.ops.import_secrets(import_data, import_passphrase, overwrite)
                self._load_secrets()
                self._update_status(f"Imported {count} secrets")
                messagebox.showinfo("Success", f"Imported {count} secrets")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to import: {e}")
    
    def _reset_auto_lock(self):
        """Reset auto-lock timer."""
        if self.auto_lock_timer:
            self.auto_lock_timer.cancel()
        
        if self.fs and self.lock_timeout > 0:
            self.auto_lock_timer = threading.Timer(self.lock_timeout, self._auto_lock)
            self.auto_lock_timer.daemon = True
            self.auto_lock_timer.start()
    
    def _auto_lock(self):
        """Auto-lock the vault after timeout."""
        self.after(0, lambda: (
            self._lock_vault(),
            messagebox.showinfo("Auto-Lock", "Vault locked due to inactivity")
        ))
    
    def _update_status(self, message: str):
        """Update status bar message."""
        self.status_label.configure(text=message)
    
    def _on_closing(self):
        """Handle window close."""
        if self.fs:
            result = messagebox.askyesno(
                "Confirm Exit",
                "Vault is still unlocked. Lock and exit?"
            )
            if result:
                self._lock_vault()
                self.destroy()
        else:
            self.destroy()


def run_gui():
    """Run the GUI application."""
    app = MainWindow()
    app.mainloop()
