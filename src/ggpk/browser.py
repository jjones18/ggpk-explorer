"""
Interactive GGPK Browser

Provides a terminal-based interface for exploring the GGPK archive.
"""

from typing import Optional, List
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.tree import Tree
from rich.prompt import Prompt

from .records import DirectoryRecord, FileRecord
from .reader import GGPKReader


def format_size(size_bytes: int) -> str:
    """Format bytes into human-readable size."""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"


class GGPKBrowser:
    """Interactive browser for GGPK contents."""
    
    def __init__(self, reader: GGPKReader):
        self.reader = reader
        self.console = Console()
        self.current_dir: Optional[DirectoryRecord] = None
        
    def run(self):
        """Start the interactive browser."""
        if self.reader.root_directory is None:
            self.console.print("[yellow]Building directory tree...[/yellow]")
            self.reader.build_tree()
            
        self.current_dir = self.reader.root_directory
        
        self.console.print(Panel(
            "[bold cyan]GGPK Explorer[/bold cyan]\n"
            "Commands: ls, cd <dir>, info <file>, tree, find <pattern>, back, exit",
            title="Welcome"
        ))
        
        while True:
            try:
                path_display = self.current_dir.full_path if self.current_dir else "/"
                command = Prompt.ask(f"\n[bold blue]{path_display}[/bold blue]")
                
                if not self._handle_command(command):
                    break
                    
            except KeyboardInterrupt:
                self.console.print("\n[yellow]Use 'exit' to quit[/yellow]")
            except Exception as e:
                self.console.print(f"[red]Error: {e}[/red]")
    
    def _handle_command(self, command: str) -> bool:
        """Handle a browser command. Returns False to exit."""
        parts = command.strip().split(maxsplit=1)
        if not parts:
            return True
            
        cmd = parts[0].lower()
        arg = parts[1] if len(parts) > 1 else ""
        
        if cmd in ('exit', 'quit', 'q'):
            return False
        elif cmd == 'ls':
            self._cmd_ls(arg)
        elif cmd == 'cd':
            self._cmd_cd(arg)
        elif cmd == 'back':
            self._cmd_back()
        elif cmd == 'info':
            self._cmd_info(arg)
        elif cmd == 'tree':
            self._cmd_tree(int(arg) if arg.isdigit() else 2)
        elif cmd == 'find':
            self._cmd_find(arg)
        elif cmd == 'extract':
            self._cmd_extract(arg)
        elif cmd == 'help':
            self._cmd_help()
        else:
            self.console.print(f"[red]Unknown command: {cmd}[/red]")
            
        return True
    
    def _cmd_ls(self, pattern: str = ""):
        """List contents of current directory."""
        if not self.current_dir:
            return
            
        table = Table(title=f"Contents of {self.current_dir.full_path}")
        table.add_column("Type", style="cyan", width=6)
        table.add_column("Name", style="green")
        table.add_column("Size", justify="right", style="yellow")
        
        # Directories first
        for d in sorted(self.current_dir.children, key=lambda x: x.name.lower()):
            if pattern and pattern.lower() not in d.name.lower():
                continue
            table.add_row("[DIR]", d.name, "")
            
        # Then files
        for f in sorted(self.current_dir.files, key=lambda x: x.name.lower()):
            if pattern and pattern.lower() not in f.name.lower():
                continue
            table.add_row("[FILE]", f.name, format_size(f.data_length))
            
        self.console.print(table)
        self.console.print(
            f"\n[dim]{len(self.current_dir.children)} directories, "
            f"{len(self.current_dir.files)} files[/dim]"
        )
    
    def _cmd_cd(self, dirname: str):
        """Change to a subdirectory."""
        if not dirname or not self.current_dir:
            return
            
        if dirname == "..":
            self._cmd_back()
            return
            
        for child in self.current_dir.children:
            if child.name.lower() == dirname.lower():
                self.current_dir = child
                return
                
        self.console.print(f"[red]Directory not found: {dirname}[/red]")
    
    def _cmd_back(self):
        """Go to parent directory."""
        if self.current_dir and self.current_dir.parent:
            self.current_dir = self.current_dir.parent
        else:
            self.console.print("[yellow]Already at root[/yellow]")
    
    def _cmd_info(self, filename: str):
        """Show detailed info about a file."""
        if not filename or not self.current_dir:
            return
            
        for f in self.current_dir.files:
            if f.name.lower() == filename.lower():
                table = Table(title=f"File Info: {f.name}")
                table.add_column("Property", style="cyan")
                table.add_column("Value", style="green")
                
                table.add_row("Full Path", f.full_path)
                table.add_row("Size", format_size(f.data_length))
                table.add_row("Size (bytes)", f"{f.data_length:,}")
                table.add_row("Extension", f.extension or "(none)")
                table.add_row("Name Hash", f"0x{f.name_hash:08X}")
                table.add_row("Data Offset", f"0x{f.data_start:X}")
                table.add_row("Record Offset", f"0x{f.offset:X}")
                
                self.console.print(table)
                return
                
        self.console.print(f"[red]File not found: {filename}[/red]")
    
    def _cmd_tree(self, depth: int = 2):
        """Show directory tree."""
        if not self.current_dir:
            return
            
        tree = Tree(f"[bold]{self.current_dir.name or '/'}[/bold]")
        self._build_tree(tree, self.current_dir, depth, 0)
        self.console.print(tree)
    
    def _build_tree(self, tree: Tree, directory: DirectoryRecord, max_depth: int, current_depth: int):
        """Recursively build tree display."""
        if current_depth >= max_depth:
            if directory.children:
                tree.add("[dim]...[/dim]")
            return
            
        for child in sorted(directory.children, key=lambda x: x.name.lower())[:20]:
            branch = tree.add(f"[cyan]{child.name}/[/cyan]")
            self._build_tree(branch, child, max_depth, current_depth + 1)
            
        if len(directory.children) > 20:
            tree.add(f"[dim]... and {len(directory.children) - 20} more directories[/dim]")
            
        file_count = len(directory.files)
        if file_count > 0:
            tree.add(f"[dim]{file_count} files[/dim]")
    
    def _cmd_find(self, pattern: str):
        """Find files matching pattern."""
        if not pattern:
            self.console.print("[red]Usage: find <pattern>[/red]")
            return
            
        pattern_lower = pattern.lower()
        matches: List[FileRecord] = []
        
        for f in self.reader.iter_all_files(self.current_dir):
            if pattern_lower in f.name.lower():
                matches.append(f)
                if len(matches) >= 100:
                    break
        
        if not matches:
            self.console.print(f"[yellow]No files matching '{pattern}'[/yellow]")
            return
            
        table = Table(title=f"Files matching '{pattern}'")
        table.add_column("Path", style="green")
        table.add_column("Size", justify="right", style="yellow")
        
        for f in matches:
            table.add_row(f.full_path, format_size(f.data_length))
            
        self.console.print(table)
        
        if len(matches) == 100:
            self.console.print("[dim]Showing first 100 matches...[/dim]")
    
    def _cmd_extract(self, filename: str):
        """Extract a file to current working directory."""
        if not filename or not self.current_dir:
            return
            
        for f in self.current_dir.files:
            if f.name.lower() == filename.lower():
                output_path = f.name
                self.reader.extract_file(f, output_path)
                self.console.print(f"[green]Extracted: {output_path} ({format_size(f.data_length)})[/green]")
                return
                
        self.console.print(f"[red]File not found: {filename}[/red]")
    
    def _cmd_help(self):
        """Show help."""
        help_text = """
[bold]Available Commands:[/bold]

  [cyan]ls [pattern][/cyan]     - List contents (optionally filter by pattern)
  [cyan]cd <dir>[/cyan]         - Change to directory
  [cyan]back[/cyan]             - Go to parent directory
  [cyan]info <file>[/cyan]      - Show file details
  [cyan]tree [depth][/cyan]     - Show directory tree (default depth: 2)
  [cyan]find <pattern>[/cyan]   - Search for files by name
  [cyan]extract <file>[/cyan]   - Extract file to current directory
  [cyan]help[/cyan]             - Show this help
  [cyan]exit[/cyan]             - Exit browser
"""
        self.console.print(Panel(help_text, title="Help"))

