"""
GGPK Explorer - CLI Entry Point

A tool for exploring Path of Exile's Content.ggpk archive.
"""

import sys
import os

# Ensure src is in path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import click
from pathlib import Path
from rich.console import Console

from ggpk import GGPKReader
from ggpk.browser import GGPKBrowser
from analysis import GGPKAnalyzer


console = Console()


@click.group()
@click.version_option(version="1.0.0")
def cli():
    """GGPK Explorer - Explore Path of Exile's game archive."""
    pass


@cli.command()
@click.argument('ggpk_path', type=click.Path(exists=True))
def analyze(ggpk_path: str):
    """
    Analyze GGPK contents and show statistics.
    
    Shows breakdown of file types, sizes, and identifies
    the largest files and directories in the archive.
    """
    console.print(f"[bold]Analyzing:[/bold] {ggpk_path}")
    console.print(f"[dim]File size: {Path(ggpk_path).stat().st_size / (1024**3):.2f} GB[/dim]")
    console.print()
    
    try:
        with GGPKReader(ggpk_path) as reader:
            analyzer = GGPKAnalyzer(reader)
            result = analyzer.analyze()
            analyzer.print_report(result)
            
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        raise click.Abort()


@cli.command()
@click.argument('ggpk_path', type=click.Path(exists=True))
def browse(ggpk_path: str):
    """
    Interactively browse GGPK contents.
    
    Provides a terminal-based file browser for navigating
    the archive structure, viewing file info, and extracting files.
    """
    console.print(f"[bold]Opening:[/bold] {ggpk_path}")
    
    try:
        with GGPKReader(ggpk_path) as reader:
            browser = GGPKBrowser(reader)
            browser.run()
            
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        raise click.Abort()


@cli.command()
@click.argument('ggpk_path', type=click.Path(exists=True))
@click.option('--output', '-o', default='ggpk_files.csv', help='Output CSV file path')
@click.option('--extension', '-e', default=None, help='Filter by extension (e.g., dds)')
@click.option('--min-size', '-s', default=0, help='Minimum file size in bytes')
def export(ggpk_path: str, output: str, extension: str, min_size: int):
    """
    Export file listing to CSV.
    
    Creates a CSV file containing all files in the archive
    with their paths, sizes, and extensions.
    """
    console.print(f"[bold]Exporting from:[/bold] {ggpk_path}")
    
    if extension:
        console.print(f"[dim]Filtering by extension: .{extension}[/dim]")
    if min_size:
        console.print(f"[dim]Minimum size: {min_size} bytes[/dim]")
    
    try:
        with GGPKReader(ggpk_path) as reader:
            analyzer = GGPKAnalyzer(reader)
            analyzer.export_file_list(output, extension, min_size)
            
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        raise click.Abort()


@cli.command()
@click.argument('ggpk_path', type=click.Path(exists=True))
@click.argument('internal_path')
@click.option('--output', '-o', default=None, help='Output file path')
def extract(ggpk_path: str, internal_path: str, output: str):
    """
    Extract a single file from the archive.
    
    Example: extract Content.ggpk "Art/Textures/example.dds"
    """
    console.print(f"[bold]Extracting:[/bold] {internal_path}")
    
    try:
        with GGPKReader(ggpk_path) as reader:
            reader.build_tree(show_progress=False)
            
            file = reader.find_file(internal_path)
            if file is None:
                console.print(f"[red]File not found: {internal_path}[/red]")
                raise click.Abort()
            
            output_path = output or file.name
            reader.extract_file(file, output_path)
            
            console.print(f"[green]Extracted to: {output_path}[/green]")
            
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        raise click.Abort()


@cli.command()
@click.argument('ggpk_path', type=click.Path(exists=True))
@click.argument('search_path')
def ls(ggpk_path: str, search_path: str):
    """
    List contents of a directory in the archive.
    
    Example: ls Content.ggpk "Art/Textures"
    """
    try:
        with GGPKReader(ggpk_path) as reader:
            reader.build_tree(show_progress=False)
            
            directory = reader.find_directory(search_path)
            if directory is None:
                console.print(f"[red]Directory not found: {search_path}[/red]")
                raise click.Abort()
            
            console.print(f"[bold]{directory.full_path}/[/bold]")
            console.print()
            
            # Directories
            for d in sorted(directory.children, key=lambda x: x.name.lower()):
                console.print(f"  [cyan]{d.name}/[/cyan]")
            
            # Files
            for f in sorted(directory.files, key=lambda x: x.name.lower()):
                size = f.data_length
                if size > 1024*1024:
                    size_str = f"{size/1024/1024:.1f} MB"
                elif size > 1024:
                    size_str = f"{size/1024:.1f} KB"
                else:
                    size_str = f"{size} B"
                console.print(f"  {f.name:<50} [dim]{size_str:>10}[/dim]")
                
            console.print()
            console.print(f"[dim]{len(directory.children)} directories, {len(directory.files)} files[/dim]")
            
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        raise click.Abort()


if __name__ == '__main__':
    cli()

