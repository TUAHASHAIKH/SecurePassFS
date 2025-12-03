"""
Command-line interface for SecurePassFS
"""

import click
import getpass
import pyperclip
import time
import json
import threading
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.prompt import Confirm
from datetime import datetime
from ..fs.image import FilesystemImage
from ..fs.operations import FilesystemOperations, Secret
from ..utils.security import PasswordGenerator

console = Console()


def parse_size(size_str: str) -> int:
    """
    Parse size string (e.g., '10M', '1G') to bytes
    
    Args:
        size_str: Size string with suffix (K, M, G)
    
    Returns:
        Size in bytes
    """
    size_str = size_str.upper().strip()
    
    multipliers = {
        'K': 1024,
        'M': 1024 * 1024,
        'G': 1024 * 1024 * 1024,
    }
    
    if size_str[-1] in multipliers:
        return int(size_str[:-1]) * multipliers[size_str[-1]]
    else:
        return int(size_str)


@click.group()
@click.version_option(version="0.1.0")
def cli():
    """
    SecurePassFS - An Encrypted Filesystem-based Password Wallet
    
    A secure filesystem designed for storing credentials and secrets.
    """
    pass


@cli.command()
@click.argument('image_path', type=click.Path())
@click.option('--size', '-s', default='10M', help='Filesystem size (e.g., 10M, 1G)')
@click.option('--block-size', '-b', default=4096, help='Block size in bytes')
@click.option('--max-inodes', '-i', default=1024, help='Maximum number of files')
def init(image_path: str, size: str, block_size: int, max_inodes: int):
    """
    Create a new SecurePassFS image
    
    Example:
        securepassfs init mypasswords.spfs --size 10M
    """
    try:
        # Parse size
        size_bytes = parse_size(size)
        
        if size_bytes < 1024 * 1024:  # Minimum 1MB
            console.print("[red]Error:[/red] Filesystem size must be at least 1MB")
            return
        
        # Get passphrase
        console.print("[bold]Creating new SecurePassFS image[/bold]")
        passphrase = getpass.getpass("Enter passphrase: ")
        passphrase_confirm = getpass.getpass("Confirm passphrase: ")
        
        if passphrase != passphrase_confirm:
            console.print("[red]Error:[/red] Passphrases do not match")
            return
        
        if len(passphrase) < 8:
            console.print("[red]Error:[/red] Passphrase must be at least 8 characters")
            return
        
        # Create filesystem
        console.print(f"\n[cyan]Creating filesystem:[/cyan] {image_path}")
        console.print(f"  Size: {size} ({size_bytes:,} bytes)")
        console.print(f"  Block size: {block_size} bytes")
        console.print(f"  Max inodes: {max_inodes}")
        
        with console.status("[bold green]Initializing filesystem..."):
            fs_image = FilesystemImage.create(
                image_path=image_path,
                size_bytes=size_bytes,
                passphrase=passphrase,
                block_size=block_size,
                max_inodes=max_inodes,
            )
        
        console.print(f"\n[green]✓[/green] Filesystem created successfully!")
        console.print(f"  Image: {image_path}")
        console.print(f"  Data blocks: {fs_image.superblock.total_blocks}")
        
    except Exception as e:
        console.print(f"[red]Error:[/red] {str(e)}")
        raise


@cli.command()
@click.argument('image_path', type=click.Path(exists=True))
def info(image_path: str):
    """
    Display information about a SecurePassFS image
    
    Example:
        securepassfs info mypasswords.spfs
    """
    try:
        passphrase = getpass.getpass("Enter passphrase: ")
        
        fs_image = FilesystemImage(image_path)
        fs_image.mount(passphrase)
        
        sb = fs_image.superblock
        
        # Create info table
        table = Table(title="SecurePassFS Image Information", show_header=False)
        table.add_column("Property", style="cyan")
        table.add_column("Value", style="white")
        
        table.add_row("Image Path", image_path)
        table.add_row("Version", str(sb.version))
        table.add_row("Block Size", f"{sb.block_size} bytes")
        table.add_row("Total Blocks", f"{sb.total_blocks:,}")
        table.add_row("Total Inodes", f"{sb.total_inodes:,}")
        table.add_row("Free Blocks", f"{fs_image.block_bitmap.get_free_count():,}")
        table.add_row("Used Blocks", f"{fs_image.block_bitmap.get_used_count():,}")
        table.add_row("Mount Count", str(sb.mount_count))
        
        # Journal information
        if fs_image.journal:
            table.add_row("Journal Blocks", f"{fs_image.journal.max_blocks:,}")
            table.add_row("Journal Sequence", f"{fs_image.journal.sequence_number:,}")
            pending = len(fs_image.journal.get_uncommitted_transactions())
            if pending > 0:
                table.add_row("Pending Transactions", f"{pending}", style="yellow")
        
        from datetime import datetime
        table.add_row("Created", datetime.fromtimestamp(sb.creation_time).strftime("%Y-%m-%d %H:%M:%S"))
        if sb.last_mount_time > 0:
            table.add_row("Last Mount", datetime.fromtimestamp(sb.last_mount_time).strftime("%Y-%m-%d %H:%M:%S"))
        
        console.print(table)
        
        fs_image.unmount()
        
    except Exception as e:
        console.print(f"[red]Error:[/red] {str(e)}")


@cli.command()
@click.argument('image_path', type=click.Path(exists=True))
def list(image_path: str):
    """
    List all entries in the filesystem
    
    Example:
        securepassfs list mypasswords.spfs
    """
    try:
        passphrase = getpass.getpass("Enter passphrase: ")
        
        fs_image = FilesystemImage(image_path)
        fs_image.mount(passphrase)
        
        fs_ops = FilesystemOperations(fs_image)
        secrets = fs_ops.list_secrets()
        
        if not secrets:
            console.print("[yellow]No secrets stored yet.[/yellow]")
        else:
            table = Table(title="Stored Secrets")
            table.add_column("Name", style="cyan")
            table.add_column("Count", style="green")
            
            for name in secrets:
                table.add_row(name, "")
            
            table.add_row("", f"{len(secrets)} total", style="bold")
            console.print(table)
        
        fs_image.unmount()
        
    except Exception as e:
        console.print(f"[red]Error:[/red] {str(e)}")


@cli.command()
@click.argument('image_path', type=click.Path(exists=True))
@click.option('--name', '-n', required=True, help='Secret name (identifier)')
@click.option('--username', '-u', help='Username/email')
@click.option('--password', '-p', help='Password (will prompt if not provided)')
@click.option('--url', help='Website URL')
@click.option('--notes', help='Additional notes')
@click.option('--tags', help='Comma-separated tags')
def add(image_path: str, name: str, username: str, password: str, url: str, notes: str, tags: str):
    """
    Add a new secret to the filesystem
    
    Example:
        securepassfs add mypasswords.spfs -n gmail -u user@gmail.com
    """
    try:
        passphrase = getpass.getpass("Enter filesystem passphrase: ")
        
        fs_image = FilesystemImage(image_path)
        fs_image.mount(passphrase)
        
        # Get password if not provided
        if not password:
            password = getpass.getpass(f"Enter password for '{name}': ")
            password_confirm = getpass.getpass("Confirm password: ")
            
            if password != password_confirm:
                console.print("[red]Error:[/red] Passwords do not match")
                fs_image.unmount()
                return
        
        # Parse tags
        tag_list = [t.strip() for t in tags.split(',')] if tags else []
        
        # Create secret
        secret = Secret(
            name=name,
            username=username or "",
            password=password,
            url=url or "",
            notes=notes or "",
            tags=tag_list,
        )
        
        # Add to filesystem
        fs_ops = FilesystemOperations(fs_image)
        
        with console.status(f"[bold green]Adding secret '{name}'..."):
            fs_ops.add_secret(name, secret)
        
        console.print(f"[green]✓[/green] Secret '{name}' added successfully!")
        
        fs_image.unmount()
        
    except FileExistsError:
        console.print(f"[red]Error:[/red] Secret '{name}' already exists")
    except Exception as e:
        console.print(f"[red]Error:[/red] {str(e)}")
        raise


@cli.command()
@click.argument('image_path', type=click.Path(exists=True))
@click.option('--name', '-n', required=True, help='Secret name to retrieve')
@click.option('--clip', '-c', is_flag=True, help='Copy password to clipboard')
@click.option('--show-password', '-s', is_flag=True, help='Show password in terminal')
def get(image_path: str, name: str, clip: bool, show_password: bool):
    """
    Retrieve a secret from the filesystem
    
    Example:
        securepassfs get mypasswords.spfs -n gmail -c
    """
    try:
        passphrase = getpass.getpass("Enter passphrase: ")
        
        fs_image = FilesystemImage(image_path)
        fs_image.mount(passphrase)
        
        fs_ops = FilesystemOperations(fs_image)
        secret = fs_ops.get_secret(name)
        
        # Display secret info
        table = Table(title=f"Secret: {name}", show_header=False)
        table.add_column("Field", style="cyan")
        table.add_column("Value", style="white")
        
        if secret.username:
            table.add_row("Username", secret.username)
        
        if show_password:
            table.add_row("Password", secret.password)
        else:
            table.add_row("Password", "••••••••" if secret.password else "")
        
        if secret.url:
            table.add_row("URL", secret.url)
        
        if secret.notes:
            table.add_row("Notes", secret.notes)
        
        if secret.tags:
            table.add_row("Tags", ", ".join(secret.tags))
        
        table.add_row("Created", datetime.fromtimestamp(secret.created).strftime("%Y-%m-%d %H:%M:%S"))
        table.add_row("Modified", datetime.fromtimestamp(secret.modified).strftime("%Y-%m-%d %H:%M:%S"))
        
        console.print(table)
        
        # Copy to clipboard
        if clip and secret.password:
            try:
                pyperclip.copy(secret.password)
                console.print("\n[green]✓[/green] Password copied to clipboard!")
                console.print("[yellow]Note:[/yellow] Clipboard will auto-clear in 30 seconds...")
                
                # Schedule clipboard clear (in background)
                import threading
                def clear_clipboard():
                    time.sleep(30)
                    try:
                        if pyperclip.paste() == secret.password:
                            pyperclip.copy("")
                    except:
                        pass
                
                thread = threading.Thread(target=clear_clipboard, daemon=True)
                thread.start()
                
            except Exception as e:
                console.print(f"[yellow]Warning:[/yellow] Could not copy to clipboard: {e}")
        
        fs_image.unmount()
        
    except FileNotFoundError:
        console.print(f"[red]Error:[/red] Secret '{name}' not found")
    except Exception as e:
        console.print(f"[red]Error:[/red] {str(e)}")


@cli.command()
@click.argument('image_path', type=click.Path(exists=True))
@click.option('--name', '-n', required=True, help='Secret name to delete')
@click.option('--force', '-f', is_flag=True, help='Skip confirmation prompt')
def delete(image_path: str, name: str, force: bool):
    """
    Delete a secret from the filesystem
    
    Example:
        securepassfs delete mypasswords.spfs -n old-account
    """
    try:
        passphrase = getpass.getpass("Enter passphrase: ")
        
        fs_image = FilesystemImage(image_path)
        fs_image.mount(passphrase)
        
        # Confirm deletion
        if not force:
            if not Confirm.ask(f"[yellow]Delete secret '{name}'?[/yellow]"):
                console.print("Cancelled.")
                fs_image.unmount()
                return
        
        fs_ops = FilesystemOperations(fs_image)
        
        with console.status(f"[bold red]Deleting secret '{name}'..."):
            fs_ops.delete_secret(name)
        
        console.print(f"[green]✓[/green] Secret '{name}' deleted successfully!")
        
        fs_image.unmount()
        
    except FileNotFoundError:
        console.print(f"[red]Error:[/red] Secret '{name}' not found")
    except Exception as e:
        console.print(f"[red]Error:[/red] {str(e)}")


@cli.command()
@click.argument('image_path', type=click.Path(exists=True))
@click.option('--name', '-n', required=True, help='Secret name to securely delete')
@click.option('--passes', '-p', default=3, help='Number of overwrite passes (default: 3)')
@click.option('--force', '-f', is_flag=True, help='Skip confirmation prompt')
def secure_delete(image_path: str, name: str, passes: int, force: bool):
    """
    Securely delete a secret with block overwriting
    
    Overwrites data blocks multiple times before deletion to prevent recovery.
    
    Example:
        securepassfs secure-delete mypasswords.spfs -n old-password --passes 7
    """
    try:
        passphrase = getpass.getpass("Enter passphrase: ")
        
        fs_image = FilesystemImage(image_path)
        fs_image.mount(passphrase)
        
        # Confirm deletion
        if not force:
            console.print(f"[yellow]Warning:[/yellow] This will overwrite '{name}' {passes} times before deletion.")
            if not Confirm.ask(f"[yellow]Securely delete secret '{name}'?[/yellow]"):
                console.print("Cancelled.")
                fs_image.unmount()
                return
        
        fs_ops = FilesystemOperations(fs_image)
        
        with console.status(f"[bold red]Securely deleting '{name}' ({passes} passes)..."):
            fs_ops.secure_delete_secret(name, passes)
        
        console.print(f"[green]✓[/green] Secret '{name}' securely deleted ({passes} passes)!")
        
        fs_image.unmount()
        
    except FileNotFoundError:
        console.print(f"[red]Error:[/red] Secret '{name}' not found")
    except Exception as e:
        console.print(f"[red]Error:[/red] {str(e)}")


@cli.command()
@click.option('--length', '-l', default=16, help='Password length (default: 16)')
@click.option('--no-uppercase', is_flag=True, help='Exclude uppercase letters')
@click.option('--no-lowercase', is_flag=True, help='Exclude lowercase letters')
@click.option('--no-digits', is_flag=True, help='Exclude digits')
@click.option('--no-special', is_flag=True, help='Exclude special characters')
@click.option('--exclude-ambiguous', is_flag=True, help='Exclude ambiguous characters (0,O,l,1,I)')
@click.option('--count', '-c', default=1, help='Number of passwords to generate')
def generate_password(length: int, no_uppercase: bool, no_lowercase: bool, 
                     no_digits: bool, no_special: bool, exclude_ambiguous: bool, count: int):
    """
    Generate cryptographically secure random passwords
    
    Example:
        securepassfs generate-password --length 20 --count 5
        securepassfs generate-password -l 32 --no-special --exclude-ambiguous
    """
    try:
        if length < 4:
            console.print("[red]Error:[/red] Password length must be at least 4")
            return
        
        for i in range(count):
            password = PasswordGenerator.generate(
                length=length,
                use_uppercase=not no_uppercase,
                use_lowercase=not no_lowercase,
                use_digits=not no_digits,
                use_special=not no_special,
                exclude_ambiguous=exclude_ambiguous,
            )
            
            entropy = PasswordGenerator.calculate_entropy(password)
            strength = PasswordGenerator.assess_strength(password)
            
            # Color based on strength
            strength_colors = {
                "very weak": "red",
                "weak": "yellow",
                "moderate": "blue",
                "strong": "green",
                "very strong": "bright_green",
            }
            color = strength_colors.get(strength, "white")
            
            if count > 1:
                console.print(f"\n[bold]Password {i+1}:[/bold]")
            
            console.print(f"  {password}")
            console.print(f"  Strength: [{color}]{strength}[/{color}] ({entropy:.1f} bits entropy)")
            
            # Copy first password to clipboard
            if i == 0:
                try:
                    pyperclip.copy(password)
                    console.print(f"  [dim]✓ Copied to clipboard[/dim]")
                except:
                    pass
        
    except ValueError as e:
        console.print(f"[red]Error:[/red] {str(e)}")
    except Exception as e:
        console.print(f"[red]Error:[/red] {str(e)}")


@cli.command()
@click.argument('image_path', type=click.Path(exists=True))
@click.argument('output_file', type=click.Path())
@click.option('--export-passphrase', prompt=True, hide_input=True, 
              confirmation_prompt=True, help='Passphrase for export encryption')
def export(image_path: str, output_file: str, export_passphrase: str):
    """
    Export all secrets to encrypted JSON file
    
    Example:
        securepassfs export mypasswords.spfs backup.json
    """
    try:
        passphrase = getpass.getpass("Enter filesystem passphrase: ")
        
        fs_image = FilesystemImage(image_path)
        fs_image.mount(passphrase)
        
        fs_ops = FilesystemOperations(fs_image)
        
        with console.status("[bold green]Exporting secrets..."):
            export_data = fs_ops.export_secrets(export_passphrase)
        
        # Write to file
        with open(output_file, 'w') as f:
            json.dump(export_data, f, indent=2)
        
        console.print(f"[green]✓[/green] Exported {export_data['secret_count'] if 'secret_count' in str(export_data) else '?'} secrets to {output_file}")
        console.print(f"[yellow]Note:[/yellow] Keep this file secure - it contains encrypted secrets")
        
        fs_image.unmount()
        
    except Exception as e:
        console.print(f"[red]Error:[/red] {str(e)}")


@cli.command("import")
@click.argument('image_path', type=click.Path(exists=True))
@click.argument('input_file', type=click.Path(exists=True))
@click.option('--export-passphrase', prompt=True, hide_input=True, 
              help='Passphrase used for export encryption')
@click.option('--overwrite', is_flag=True, help='Overwrite existing secrets')
def import_secrets(image_path: str, input_file: str, export_passphrase: str, overwrite: bool):
    """
    Import secrets from encrypted JSON file
    
    Example:
        securepassfs import mypasswords.spfs backup.json
        securepassfs import mypasswords.spfs backup.json --overwrite
    """
    try:
        passphrase = getpass.getpass("Enter filesystem passphrase: ")
        
        # Read export file
        with open(input_file, 'r') as f:
            export_data = json.load(f)
        
        fs_image = FilesystemImage(image_path)
        fs_image.mount(passphrase)
        
        fs_ops = FilesystemOperations(fs_image)
        
        with console.status("[bold green]Importing secrets..."):
            imported_count = fs_ops.import_secrets(export_data, export_passphrase, overwrite)
        
        console.print(f"[green]✓[/green] Imported {imported_count} secrets successfully!")
        if not overwrite:
            console.print(f"[dim]Note: Existing secrets were skipped. Use --overwrite to replace them.[/dim]")
        
        fs_image.unmount()
        
    except ValueError as e:
        console.print(f"[red]Error:[/red] {str(e)}")
    except Exception as e:
        console.print(f"[red]Error:[/red] {str(e)}")


if __name__ == "__main__":
    cli()
    cli()
