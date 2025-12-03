"""Custom widgets for SecurePassFS GUI."""
import customtkinter as ctk
from typing import List, Callable, Optional
from securepassfs.fs.operations import Secret


class PasswordListView(ctk.CTkScrollableFrame):
    """Scrollable list view for passwords."""
    
    def __init__(self, parent, on_select: Callable = None, on_double_click: Callable = None):
        super().__init__(parent)
        
        self.on_select = on_select
        self.on_double_click = on_double_click
        
        self.secrets = []
        self.filtered_secrets = []
        self.selected_name = None
        self.item_frames = {}
        
    def load_secrets(self, secret_names: List[str]):
        """Load secrets into the list."""
        self.secrets = sorted(secret_names)
        self.filtered_secrets = self.secrets.copy()
        self._render()
    
    def filter_secrets(self, query: str):
        """Filter secrets by search query."""
        if not query:
            self.filtered_secrets = self.secrets.copy()
        else:
            self.filtered_secrets = [s for s in self.secrets if query in s.lower()]
        self._render()
    
    def clear(self):
        """Clear all secrets."""
        self.secrets = []
        self.filtered_secrets = []
        self.selected_name = None
        self._render()
    
    def _render(self):
        """Render the list."""
        # Clear existing
        for widget in self.winfo_children():
            widget.destroy()
        self.item_frames.clear()
        
        # Render items
        for name in self.filtered_secrets:
            item_frame = ctk.CTkFrame(
                self, 
                height=50,
                fg_color="gray20",
                corner_radius=5
            )
            item_frame.pack(fill="x", padx=5, pady=2)
            item_frame.pack_propagate(False)
            
            # Icon
            icon_label = ctk.CTkLabel(
                item_frame,
                text="🔑",
                font=("Arial", 20),
                width=40
            )
            icon_label.pack(side="left", padx=10)
            
            # Name
            name_label = ctk.CTkLabel(
                item_frame,
                text=name,
                font=("Arial", 14),
                anchor="w"
            )
            name_label.pack(side="left", fill="x", expand=True, padx=5)
            
            # Bind click events
            for widget in [item_frame, icon_label, name_label]:
                widget.bind("<Button-1>", lambda e, n=name: self._on_click(n))
                widget.bind("<Double-Button-1>", lambda e, n=name: self._on_double_click(n))
            
            self.item_frames[name] = item_frame
            
            # Highlight if selected
            if name == self.selected_name:
                item_frame.configure(fg_color="gray30")
    
    def _on_click(self, name: str):
        """Handle item click."""
        self.selected_name = name
        self._render()
        
        if self.on_select:
            self.on_select(name)
    
    def _on_double_click(self, name: str):
        """Handle item double-click."""
        if self.on_double_click:
            self.on_double_click(name)


class SecretDetailPanel(ctk.CTkFrame):
    """Panel to display secret details."""
    
    def __init__(self, parent, on_edit: Callable = None, on_delete: Callable = None, 
                 on_secure_delete: Callable = None):
        super().__init__(parent)
        
        self.on_edit = on_edit
        self.on_delete = on_delete
        self.on_secure_delete = on_secure_delete
        
        self.current_secret: Optional[Secret] = None
        
        # Build UI
        self._create_widgets()
        self.clear()
    
    def _create_widgets(self):
        """Create panel widgets."""
        # Header
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.pack(fill="x", padx=20, pady=(20, 10))
        
        self.title_label = ctk.CTkLabel(
            header_frame,
            text="",
            font=("Arial", 20, "bold"),
            anchor="w"
        )
        self.title_label.pack(side="left", fill="x", expand=True)
        
        # Action buttons
        button_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        button_frame.pack(side="right")
        
        self.edit_btn = ctk.CTkButton(
            button_frame,
            text="Edit",
            width=80,
            command=self._on_edit_click
        )
        self.edit_btn.pack(side="left", padx=2)
        
        self.delete_btn = ctk.CTkButton(
            button_frame,
            text="Delete",
            width=80,
            fg_color="red",
            hover_color="darkred",
            command=self._on_delete_click
        )
        self.delete_btn.pack(side="left", padx=2)
        
        self.secure_delete_btn = ctk.CTkButton(
            button_frame,
            text="Secure Delete",
            width=120,
            fg_color="darkred",
            hover_color="red4",
            command=self._on_secure_delete_click
        )
        self.secure_delete_btn.pack(side="left", padx=2)
        
        # Details container
        self.details_frame = ctk.CTkScrollableFrame(self)
        self.details_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Fields
        self._create_field("Username", "username")
        self._create_field("Password", "password", is_password=True)
        self._create_field("URL", "url")
        self._create_field("Notes", "notes", multiline=True)
    
    def _create_field(self, label: str, field_name: str, is_password: bool = False, 
                     multiline: bool = False):
        """Create a detail field."""
        field_frame = ctk.CTkFrame(self.details_frame, fg_color="transparent")
        field_frame.pack(fill="x", pady=10)
        
        # Label
        label_widget = ctk.CTkLabel(
            field_frame,
            text=f"{label}:",
            font=("Arial", 12, "bold"),
            anchor="w"
        )
        label_widget.pack(fill="x")
        
        # Value container
        value_container = ctk.CTkFrame(field_frame, fg_color="gray20", corner_radius=5)
        value_container.pack(fill="both", expand=multiline, pady=5)
        
        if multiline:
            value_widget = ctk.CTkTextbox(
                value_container,
                height=100,
                fg_color="gray20",
                wrap="word",
                activate_scrollbars=True
            )
            value_widget.pack(fill="both", expand=True, padx=10, pady=10)
        else:
            inner_frame = ctk.CTkFrame(value_container, fg_color="transparent")
            inner_frame.pack(fill="x", padx=10, pady=10)
            
            if is_password:
                value_widget = ctk.CTkEntry(
                    inner_frame,
                    fg_color="gray20",
                    border_width=0,
                    show="*"
                )
            else:
                value_widget = ctk.CTkEntry(
                    inner_frame,
                    fg_color="gray20",
                    border_width=0
                )
            
            value_widget.pack(side="left", fill="x", expand=True)
            value_widget.configure(state="readonly")
            
            # Copy button
            copy_btn = ctk.CTkButton(
                inner_frame,
                text="📋 Copy",
                width=80,
                command=lambda: self._copy_field(value_widget, is_password)
            )
            copy_btn.pack(side="right", padx=(10, 0))
            
            # Show/hide button for password
            if is_password:
                self.show_pass_btn = ctk.CTkButton(
                    inner_frame,
                    text="👁 Show",
                    width=80,
                    command=lambda: self._toggle_password(value_widget)
                )
                self.show_pass_btn.pack(side="right", padx=5)
        
        # Store reference
        setattr(self, f"{field_name}_widget", value_widget)
    
    def show_secret(self, secret: Secret):
        """Display a secret."""
        self.current_secret = secret
        
        # Update title
        self.title_label.configure(text=secret.name)
        
        # Update fields
        self._set_field_value(self.username_widget, secret.username)
        self._set_field_value(self.password_widget, secret.password)
        self._set_field_value(self.url_widget, secret.url or "")
        
        if secret.notes:
            self.notes_widget.configure(state="normal")
            self.notes_widget.delete("1.0", "end")
            self.notes_widget.insert("1.0", secret.notes)
            self.notes_widget.configure(state="disabled")
        else:
            self.notes_widget.configure(state="normal")
            self.notes_widget.delete("1.0", "end")
            self.notes_widget.configure(state="disabled")
        
        # Enable buttons
        self.edit_btn.configure(state="normal")
        self.delete_btn.configure(state="normal")
        self.secure_delete_btn.configure(state="normal")
        
        # Reset password visibility
        self.password_widget.configure(show="*")
        self.show_pass_btn.configure(text="👁 Show")
    
    def clear(self):
        """Clear the panel."""
        self.current_secret = None
        self.title_label.configure(text="Select a secret")
        
        self._set_field_value(self.username_widget, "")
        self._set_field_value(self.password_widget, "")
        self._set_field_value(self.url_widget, "")
        
        self.notes_widget.configure(state="normal")
        self.notes_widget.delete("1.0", "end")
        self.notes_widget.configure(state="disabled")
        
        # Disable buttons
        self.edit_btn.configure(state="disabled")
        self.delete_btn.configure(state="disabled")
        self.secure_delete_btn.configure(state="disabled")
    
    def _set_field_value(self, widget, value: str):
        """Set field value."""
        widget.configure(state="normal")
        widget.delete(0, "end")
        widget.insert(0, value)
        widget.configure(state="readonly")
    
    def _copy_field(self, widget, is_password: bool):
        """Copy field value to clipboard."""
        value = widget.get()
        if value:
            self.clipboard_clear()
            self.clipboard_append(value)
            
            # Show notification
            field_name = "Password" if is_password else "Value"
            self.title_label.configure(text=f"{self.current_secret.name} - {field_name} copied!")
            self.after(2000, lambda: self.title_label.configure(text=self.current_secret.name))
    
    def _toggle_password(self, widget):
        """Toggle password visibility."""
        if widget.cget("show") == "*":
            widget.configure(show="")
            self.show_pass_btn.configure(text="👁 Hide")
        else:
            widget.configure(show="*")
            self.show_pass_btn.configure(text="👁 Show")
    
    def _on_edit_click(self):
        """Handle edit button click."""
        if self.current_secret and self.on_edit:
            self.on_edit(self.current_secret)
    
    def _on_delete_click(self):
        """Handle delete button click."""
        if self.current_secret and self.on_delete:
            self.on_delete(self.current_secret)
    
    def _on_secure_delete_click(self):
        """Handle secure delete button click."""
        if self.current_secret and self.on_secure_delete:
            self.on_secure_delete(self.current_secret)
