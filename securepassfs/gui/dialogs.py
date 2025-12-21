"""Dialog windows for SecurePassFS GUI."""
import customtkinter as ctk
from tkinter import filedialog, messagebox
from typing import Optional, Tuple
import os

from securepassfs.fs.operations import Secret
from securepassfs.utils.security import PasswordGenerator


class CreateVaultDialog(ctk.CTkToplevel):
    """Dialog for creating a new vault."""
    
    def __init__(self, parent):
        super().__init__(parent)
        
        self.result = None
        
        # Configure dialog
        self.title("Create New Vault")
        self.geometry("500x450")
        self.resizable(False, False)
        
        # Center on parent
        self.transient(parent)
        
        # Build UI
        self._create_widgets()
        
        # Grab focus after window is visible
        self.after(10, lambda: self.grab_set())
        
        # Wait for dialog
        self.wait_window()
    
    def _create_widgets(self):
        """Create dialog widgets."""
        main_frame = ctk.CTkFrame(self)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Title
        title = ctk.CTkLabel(main_frame, text="Create New Vault", font=("Arial", 18, "bold"))
        title.pack(pady=(0, 20))
        
        # Location
        location_label = ctk.CTkLabel(main_frame, text="Vault Location:", anchor="w")
        location_label.pack(fill="x", pady=(10, 5))
        
        location_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        location_frame.pack(fill="x")
        
        self.location_entry = ctk.CTkEntry(location_frame, placeholder_text="Choose location...")
        self.location_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        browse_btn = ctk.CTkButton(location_frame, text="Browse", width=80, command=self._browse)
        browse_btn.pack(side="right")
        
        # Size
        size_label = ctk.CTkLabel(main_frame, text="Vault Size (MB):", anchor="w")
        size_label.pack(fill="x", pady=(10, 5))
        
        self.size_entry = ctk.CTkEntry(main_frame, placeholder_text="e.g., 10")
        self.size_entry.pack(fill="x")
        self.size_entry.insert(0, "10")
        
        # Passphrase
        pass_label = ctk.CTkLabel(main_frame, text="Passphrase:", anchor="w")
        pass_label.pack(fill="x", pady=(10, 5))
        
        self.pass_entry = ctk.CTkEntry(main_frame, show="*", placeholder_text="Enter passphrase")
        self.pass_entry.pack(fill="x")
        
        # Confirm passphrase
        confirm_label = ctk.CTkLabel(main_frame, text="Confirm Passphrase:", anchor="w")
        confirm_label.pack(fill="x", pady=(10, 5))
        
        self.confirm_entry = ctk.CTkEntry(main_frame, show="*", placeholder_text="Re-enter passphrase")
        self.confirm_entry.pack(fill="x")
        
        # Buttons
        button_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        button_frame.pack(pady=(20, 0))
        
        create_btn = ctk.CTkButton(button_frame, text="Create", width=100, command=self._create)
        create_btn.pack(side="left", padx=5)
        
        cancel_btn = ctk.CTkButton(button_frame, text="Cancel", width=100, command=self.destroy, fg_color="gray")
        cancel_btn.pack(side="left", padx=5)
    
    def _browse(self):
        """Browse for vault location."""
        filename = filedialog.asksaveasfilename(
            title="Save Vault As",
            defaultextension=".spfs",
            filetypes=[("SecurePassFS Vault", "*.spfs"), ("All Files", "*.*")]
        )
        if filename:
            self.location_entry.delete(0, "end")
            self.location_entry.insert(0, filename)
    
    def _create(self):
        """Create the vault."""
        location = self.location_entry.get()
        size_str = self.size_entry.get()
        passphrase = self.pass_entry.get()
        confirm = self.confirm_entry.get()
        
        # Validate
        if not location:
            messagebox.showerror("Error", "Please choose a location")
            return
        
        if not size_str:
            messagebox.showerror("Error", "Please enter vault size")
            return
        
        try:
            size_mb = int(size_str)
            if size_mb < 1 or size_mb > 1024:
                raise ValueError()
        except ValueError:
            messagebox.showerror("Error", "Size must be between 1-1024 MB")
            return
        
        if not passphrase:
            messagebox.showerror("Error", "Please enter a passphrase")
            return
        
        if passphrase != confirm:
            messagebox.showerror("Error", "Passphrases do not match")
            return
        
        if len(passphrase) < 8:
            messagebox.showerror("Error", "Passphrase must be at least 8 characters")
            return
        
        # Return result
        size_bytes = size_mb * 1024 * 1024
        self.result = (location, size_bytes, passphrase)
        self.destroy()


class OpenVaultDialog(ctk.CTkToplevel):
    """Dialog for opening an existing vault."""
    
    def __init__(self, parent):
        super().__init__(parent)
        
        self.result = None
        
        # Configure dialog
        self.title("Open Vault")
        self.geometry("500x300")
        self.resizable(False, False)
        
        # Center on parent
        self.transient(parent)
        
        # Build UI
        self._create_widgets()
        
        # Grab focus after window is visible
        self.after(10, lambda: self.grab_set())
        
        # Wait for dialog
        self.wait_window()
    
    def _create_widgets(self):
        """Create dialog widgets."""
        main_frame = ctk.CTkFrame(self)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Title
        title = ctk.CTkLabel(main_frame, text="Open Vault", font=("Arial", 18, "bold"))
        title.pack(pady=(0, 20))
        
        # Vault file
        file_label = ctk.CTkLabel(main_frame, text="Vault File:", anchor="w")
        file_label.pack(fill="x", pady=(10, 5))
        
        file_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        file_frame.pack(fill="x")
        
        self.file_entry = ctk.CTkEntry(file_frame, placeholder_text="Choose vault file...")
        self.file_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        browse_btn = ctk.CTkButton(file_frame, text="Browse", width=80, command=self._browse)
        browse_btn.pack(side="right")
        
        # Passphrase
        pass_label = ctk.CTkLabel(main_frame, text="Passphrase:", anchor="w")
        pass_label.pack(fill="x", pady=(10, 5))
        
        self.pass_entry = ctk.CTkEntry(main_frame, show="*", placeholder_text="Enter passphrase")
        self.pass_entry.pack(fill="x")
        self.pass_entry.bind("<Return>", lambda e: self._open())
        
        # Buttons
        button_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        button_frame.pack(pady=(20, 0))
        
        open_btn = ctk.CTkButton(button_frame, text="Open", width=100, command=self._open)
        open_btn.pack(side="left", padx=5)
        
        cancel_btn = ctk.CTkButton(button_frame, text="Cancel", width=100, command=self.destroy, fg_color="gray")
        cancel_btn.pack(side="left", padx=5)
    
    def _browse(self):
        """Browse for vault file."""
        filename = filedialog.askopenfilename(
            title="Open Vault",
            filetypes=[("SecurePassFS Vault", "*.spfs"), ("All Files", "*.*")]
        )
        if filename:
            self.file_entry.delete(0, "end")
            self.file_entry.insert(0, filename)
    
    def _open(self):
        """Open the vault."""
        filepath = self.file_entry.get()
        passphrase = self.pass_entry.get()
        
        # Validate
        if not filepath:
            messagebox.showerror("Error", "Please choose a vault file")
            return
        
        if not os.path.exists(filepath):
            messagebox.showerror("Error", "Vault file does not exist")
            return
        
        if not passphrase:
            messagebox.showerror("Error", "Please enter passphrase")
            return
        
        # Return result
        self.result = (filepath, passphrase)
        self.destroy()


class AddSecretDialog(ctk.CTkToplevel):
    """Dialog for adding/editing a secret."""
    
    def __init__(self, parent, mode="add", secret: Optional[Secret] = None):
        super().__init__(parent)
        
        self.result = None
        self.mode = mode
        
        # Configure dialog
        title_text = "Edit Secret" if mode == "edit" else "Add Secret"
        self.title(title_text)
        self.geometry("500x550")
        self.resizable(False, False)
        
        # Center on parent
        self.transient(parent)
        
        # Build UI
        self._create_widgets(secret)
        
        # Grab focus after window is visible
        self.after(10, lambda: self.grab_set())
        
        # Wait for dialog
        self.wait_window()
    
    def _create_widgets(self, secret: Optional[Secret]):
        """Create dialog widgets."""
        main_frame = ctk.CTkFrame(self)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Title
        title_text = "Edit Secret" if self.mode == "edit" else "Add New Secret"
        title = ctk.CTkLabel(main_frame, text=title_text, font=("Arial", 18, "bold"))
        title.pack(pady=(0, 20))
        
        # Name
        name_label = ctk.CTkLabel(main_frame, text="Name:", anchor="w")
        name_label.pack(fill="x", pady=(10, 5))
        
        self.name_entry = ctk.CTkEntry(main_frame, placeholder_text="e.g., GitHub")
        self.name_entry.pack(fill="x")
        
        # Username
        user_label = ctk.CTkLabel(main_frame, text="Username:", anchor="w")
        user_label.pack(fill="x", pady=(10, 5))
        
        self.user_entry = ctk.CTkEntry(main_frame, placeholder_text="e.g., john@example.com")
        self.user_entry.pack(fill="x")
        
        # Password
        pass_label = ctk.CTkLabel(main_frame, text="Password:", anchor="w")
        pass_label.pack(fill="x", pady=(10, 5))
        
        pass_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        pass_frame.pack(fill="x")
        
        self.pass_entry = ctk.CTkEntry(pass_frame, show="*", placeholder_text="Enter password")
        self.pass_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        gen_btn = ctk.CTkButton(pass_frame, text="Generate", width=80, command=self._generate_password)
        gen_btn.pack(side="right")
        
        # URL
        url_label = ctk.CTkLabel(main_frame, text="URL (optional):", anchor="w")
        url_label.pack(fill="x", pady=(10, 5))
        
        self.url_entry = ctk.CTkEntry(main_frame, placeholder_text="e.g., https://github.com")
        self.url_entry.pack(fill="x")
        
        # Notes
        notes_label = ctk.CTkLabel(main_frame, text="Notes (optional):", anchor="w")
        notes_label.pack(fill="x", pady=(10, 5))
        
        self.notes_text = ctk.CTkTextbox(main_frame, height=80)
        self.notes_text.pack(fill="x")
        
        # Fill data if editing
        if secret:
            self.name_entry.insert(0, secret.name)
            self.user_entry.insert(0, secret.username)
            self.pass_entry.insert(0, secret.password)
            if secret.url:
                self.url_entry.insert(0, secret.url)
            if secret.notes:
                self.notes_text.insert("1.0", secret.notes)
        
        # Buttons
        button_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        button_frame.pack(pady=(20, 0))
        
        save_text = "Update" if self.mode == "edit" else "Add"
        save_btn = ctk.CTkButton(button_frame, text=save_text, width=100, command=self._save)
        save_btn.pack(side="left", padx=5)
        
        cancel_btn = ctk.CTkButton(button_frame, text="Cancel", width=100, command=self.destroy, fg_color="gray")
        cancel_btn.pack(side="left", padx=5)
    
    def _generate_password(self):
        """Generate a password."""
        pwd = PasswordGenerator.generate(length=20)
        self.pass_entry.delete(0, "end")
        self.pass_entry.insert(0, pwd)
    
    def _save(self):
        """Save the secret."""
        name = self.name_entry.get()
        username = self.user_entry.get()
        password = self.pass_entry.get()
        url = self.url_entry.get()
        notes = self.notes_text.get("1.0", "end-1c")
        
        # Validate
        if not name:
            messagebox.showerror("Error", "Name is required")
            return
        
        if not username:
            messagebox.showerror("Error", "Username is required")
            return
        
        if not password:
            messagebox.showerror("Error", "Password is required")
            return
        
        # Return result
        self.result = (name, username, password, url or None, notes or None)
        self.destroy()


class PasswordGeneratorDialog(ctk.CTkToplevel):
    """Dialog for generating passwords."""
    
    def __init__(self, parent):
        super().__init__(parent)
        
        self.result = None
        
        # Configure dialog
        self.title("Password Generator")
        self.geometry("500x550")
        self.resizable(False, False)
        
        # Center on parent
        self.transient(parent)
        
        # Build UI
        self._create_widgets()
        
        # Generate initial password
        self._generate()
        
        # Grab focus after window is visible
        self.after(10, lambda: self.grab_set())
        
        # Wait for dialog
        self.wait_window()
    
    def _create_widgets(self):
        """Create dialog widgets."""
        main_frame = ctk.CTkFrame(self)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Title
        title = ctk.CTkLabel(main_frame, text="Password Generator", font=("Arial", 18, "bold"))
        title.pack(pady=(0, 20))
        
        # Generated password
        pass_frame = ctk.CTkFrame(main_frame)
        pass_frame.pack(fill="x", pady=10)
        
        self.password_entry = ctk.CTkEntry(
            pass_frame, 
            font=("Courier", 16),
            height=40
        )
        self.password_entry.pack(fill="x", padx=10, pady=10)
        
        # Strength indicator
        self.strength_label = ctk.CTkLabel(pass_frame, text="", font=("Arial", 12))
        self.strength_label.pack(pady=(0, 10))
        
        # Length slider
        length_label = ctk.CTkLabel(main_frame, text="Password Length:", anchor="w")
        length_label.pack(fill="x", pady=(10, 5))
        
        self.length_var = ctk.IntVar(value=20)
        self.length_slider = ctk.CTkSlider(
            main_frame, 
            from_=8, 
            to=64,
            number_of_steps=56,
            variable=self.length_var,
            command=lambda v: self.length_value.configure(text=str(int(v)))
        )
        self.length_slider.pack(fill="x")
        
        self.length_value = ctk.CTkLabel(main_frame, text="20")
        self.length_value.pack()
        
        # Character sets
        charset_label = ctk.CTkLabel(main_frame, text="Character Sets:", anchor="w")
        charset_label.pack(fill="x", pady=(10, 5))
        
        self.lowercase_var = ctk.BooleanVar(value=True)
        self.uppercase_var = ctk.BooleanVar(value=True)
        self.digits_var = ctk.BooleanVar(value=True)
        self.special_var = ctk.BooleanVar(value=True)
        self.exclude_ambiguous_var = ctk.BooleanVar(value=False)
        
        charset_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        charset_frame.pack(fill="x")
        
        ctk.CTkCheckBox(charset_frame, text="Lowercase (a-z)", variable=self.lowercase_var).pack(anchor="w")
        ctk.CTkCheckBox(charset_frame, text="Uppercase (A-Z)", variable=self.uppercase_var).pack(anchor="w")
        ctk.CTkCheckBox(charset_frame, text="Digits (0-9)", variable=self.digits_var).pack(anchor="w")
        ctk.CTkCheckBox(charset_frame, text="Special (!@#$...)", variable=self.special_var).pack(anchor="w")
        ctk.CTkCheckBox(charset_frame, text="Exclude Ambiguous (0OIl1)", variable=self.exclude_ambiguous_var).pack(anchor="w")
        
        # Buttons
        button_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        button_frame.pack(pady=(20, 0))
        
        gen_btn = ctk.CTkButton(button_frame, text="Generate", width=100, command=self._generate)
        gen_btn.pack(side="left", padx=5)
        
        copy_btn = ctk.CTkButton(button_frame, text="Copy & Close", width=120, command=self._copy_and_close)
        copy_btn.pack(side="left", padx=5)
        
        cancel_btn = ctk.CTkButton(button_frame, text="Close", width=80, command=self.destroy, fg_color="gray")
        cancel_btn.pack(side="left", padx=5)
    
    def _generate(self):
        """Generate a new password."""
        length = int(self.length_var.get())
        
        # Build charset
        charset_options = {
            'use_lowercase': self.lowercase_var.get(),
            'use_uppercase': self.uppercase_var.get(),
            'use_digits': self.digits_var.get(),
            'use_special': self.special_var.get(),
            'exclude_ambiguous': self.exclude_ambiguous_var.get()
        }
        
        # Validate at least one charset
        if not any([charset_options['use_lowercase'], charset_options['use_uppercase'], 
                   charset_options['use_digits'], charset_options['use_special']]):
            messagebox.showerror("Error", "Please select at least one character set")
            return
        
        # Generate
        password = PasswordGenerator.generate(length, **charset_options)
        entropy = PasswordGenerator.calculate_entropy(password)
        strength = PasswordGenerator.assess_strength(password)
        
        # Update UI
        self.password_entry.delete(0, "end")
        self.password_entry.insert(0, password)
        
        # Color-code strength
        colors = {
            'very weak': 'red',
            'weak': 'orange',
            'moderate': 'yellow',
            'strong': 'lightgreen',
            'very strong': 'green'
        }
        color = colors.get(strength, 'white')
        
        self.strength_label.configure(
            text=f"Strength: {strength.upper()} ({entropy:.1f} bits entropy)",
            text_color=color
        )
    
    def _copy_and_close(self):
        """Copy password to clipboard and close."""
        password = self.password_entry.get()
        if password:
            self.clipboard_clear()
            self.clipboard_append(password)
            self.result = password
            self.destroy()


class ExportDialog(ctk.CTkToplevel):
    """Dialog for exporting vault."""
    
    def __init__(self, parent):
        super().__init__(parent)
        
        self.result = None
        
        # Configure dialog
        self.title("Export Vault")
        self.geometry("500x350")
        self.resizable(False, False)
        
        # Center on parent
        self.transient(parent)
        
        # Build UI
        self._create_widgets()
        
        # Grab focus after window is visible
        self.after(10, lambda: self.grab_set())
        
        # Wait for dialog
        self.wait_window()
    
    def _create_widgets(self):
        """Create dialog widgets."""
        main_frame = ctk.CTkFrame(self)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Title
        title = ctk.CTkLabel(main_frame, text="Export Vault", font=("Arial", 18, "bold"))
        title.pack(pady=(0, 20))
        
        # Output file
        file_label = ctk.CTkLabel(main_frame, text="Export To:", anchor="w")
        file_label.pack(fill="x", pady=(10, 5))
        
        file_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        file_frame.pack(fill="x")
        
        self.file_entry = ctk.CTkEntry(file_frame, placeholder_text="Choose export location...")
        self.file_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        browse_btn = ctk.CTkButton(file_frame, text="Browse", width=80, command=self._browse)
        browse_btn.pack(side="right")
        
        # Export passphrase
        pass_label = ctk.CTkLabel(main_frame, text="Export Passphrase:", anchor="w")
        pass_label.pack(fill="x", pady=(10, 5))
        
        self.pass_entry = ctk.CTkEntry(main_frame, show="*", placeholder_text="Enter passphrase for export")
        self.pass_entry.pack(fill="x")
        
        # Info
        info = ctk.CTkLabel(
            main_frame, 
            text="The export will be encrypted with this passphrase.\n"
                 "Keep it safe - you'll need it to import later.",
            font=("Arial", 10),
            text_color="gray"
        )
        info.pack(pady=10)
        
        # Buttons
        button_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        button_frame.pack(pady=(20, 0))
        
        export_btn = ctk.CTkButton(button_frame, text="Export", width=100, command=self._export)
        export_btn.pack(side="left", padx=5)
        
        cancel_btn = ctk.CTkButton(button_frame, text="Cancel", width=100, command=self.destroy, fg_color="gray")
        cancel_btn.pack(side="left", padx=5)
    
    def _browse(self):
        """Browse for export location."""
        filename = filedialog.asksaveasfilename(
            title="Export To",
            defaultextension=".json",
            filetypes=[("JSON Files", "*.json"), ("All Files", "*.*")]
        )
        if filename:
            self.file_entry.delete(0, "end")
            self.file_entry.insert(0, filename)
    
    def _export(self):
        """Perform export."""
        filepath = self.file_entry.get()
        passphrase = self.pass_entry.get()
        
        # Validate
        if not filepath:
            messagebox.showerror("Error", "Please choose export location")
            return
        
        if not passphrase:
            messagebox.showerror("Error", "Please enter export passphrase")
            return
        
        # Return result
        self.result = (filepath, passphrase)
        self.destroy()


class ImportDialog(ctk.CTkToplevel):
    """Dialog for importing vault."""
    
    def __init__(self, parent):
        super().__init__(parent)
        
        self.result = None
        
        # Configure dialog
        self.title("Import Vault")
        self.geometry("500x350")
        self.resizable(False, False)
        
        # Center on parent
        self.transient(parent)
        
        # Build UI
        self._create_widgets()
        
        # Grab focus after window is visible
        self.after(10, lambda: self.grab_set())
        
        # Wait for dialog
        self.wait_window()
    
    def _create_widgets(self):
        """Create dialog widgets."""
        main_frame = ctk.CTkFrame(self)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Title
        title = ctk.CTkLabel(main_frame, text="Import Vault", font=("Arial", 18, "bold"))
        title.pack(pady=(0, 20))
        
        # Import file
        file_label = ctk.CTkLabel(main_frame, text="Import From:", anchor="w")
        file_label.pack(fill="x", pady=(10, 5))
        
        file_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        file_frame.pack(fill="x")
        
        self.file_entry = ctk.CTkEntry(file_frame, placeholder_text="Choose import file...")
        self.file_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        browse_btn = ctk.CTkButton(file_frame, text="Browse", width=80, command=self._browse)
        browse_btn.pack(side="right")
        
        # Import passphrase
        pass_label = ctk.CTkLabel(main_frame, text="Import Passphrase:", anchor="w")
        pass_label.pack(fill="x", pady=(10, 5))
        
        self.pass_entry = ctk.CTkEntry(main_frame, show="*", placeholder_text="Enter export passphrase")
        self.pass_entry.pack(fill="x")
        
        # Overwrite option
        self.overwrite_var = ctk.BooleanVar(value=False)
        self.overwrite_check = ctk.CTkCheckBox(
            main_frame, 
            text="Overwrite existing secrets",
            variable=self.overwrite_var
        )
        self.overwrite_check.pack(pady=10)
        
        # Buttons
        button_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        button_frame.pack(pady=(20, 0))
        
        import_btn = ctk.CTkButton(button_frame, text="Import", width=100, command=self._import)
        import_btn.pack(side="left", padx=5)
        
        cancel_btn = ctk.CTkButton(button_frame, text="Cancel", width=100, command=self.destroy, fg_color="gray")
        cancel_btn.pack(side="left", padx=5)
    
    def _browse(self):
        """Browse for import file."""
        filename = filedialog.askopenfilename(
            title="Import From",
            filetypes=[("JSON Files", "*.json"), ("All Files", "*.*")]
        )
        if filename:
            self.file_entry.delete(0, "end")
            self.file_entry.insert(0, filename)
    
    def _import(self):
        """Perform import."""
        filepath = self.file_entry.get()
        passphrase = self.pass_entry.get()
        overwrite = self.overwrite_var.get()
        
        # Validate
        if not filepath:
            messagebox.showerror("Error", "Please choose import file")
            return
        
        if not os.path.exists(filepath):
            messagebox.showerror("Error", "Import file does not exist")
            return
        
        if not passphrase:
            messagebox.showerror("Error", "Please enter import passphrase")
            return
        
        # Return result
        self.result = (filepath, passphrase, overwrite)
        self.destroy()
