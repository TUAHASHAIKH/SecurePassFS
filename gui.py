#!/usr/bin/env python3
"""Launch SecurePassFS GUI application."""

if __name__ == "__main__":
    import sys
    import os
    
    # Add project root to path
    project_root = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, project_root)
    
    from securepassfs.gui.main_window import run_gui
    run_gui()
