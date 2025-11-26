"""
GGPK Statistics and Analysis

Provides analysis of file sizes, types, and content distribution.
"""

import csv
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Union
from collections import defaultdict
from dataclasses import dataclass, field

from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from tqdm import tqdm

from ggpk.reader import GGPKReader
from ggpk.records import FileRecord, DirectoryRecord


def format_size(size_bytes: int) -> str:
    """Format bytes into human-readable size."""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"


@dataclass
class ExtensionStats:
    """Statistics for a file extension."""
    extension: str
    count: int = 0
    total_size: int = 0
    largest_file: Optional[FileRecord] = None
    
    @property
    def avg_size(self) -> float:
        return self.total_size / self.count if self.count > 0 else 0


@dataclass
class DirectoryStats:
    """Statistics for a directory."""
    path: str
    file_count: int = 0
    total_size: int = 0
    subdirectory_count: int = 0


@dataclass
class AnalysisResult:
    """Complete analysis results."""
    total_files: int = 0
    total_directories: int = 0
    total_file_size: int = 0
    ggpk_file_size: int = 0
    
    extension_stats: Dict[str, ExtensionStats] = field(default_factory=dict)
    top_directories: List[DirectoryStats] = field(default_factory=list)
    largest_files: List[FileRecord] = field(default_factory=list)
    
    # Texture-specific stats
    texture_count: int = 0
    texture_size: int = 0


class GGPKAnalyzer:
    """Analyzes GGPK archive contents."""
    
    # Common texture extensions in PoE
    TEXTURE_EXTENSIONS = {'dds', 'png', 'tga', 'bmp'}
    
    # Common audio extensions
    AUDIO_EXTENSIONS = {'ogg', 'wav', 'mp3', 'bank'}
    
    def __init__(self, reader: GGPKReader):
        self.reader = reader
        self.console = Console()
        
    def analyze(self, show_progress: bool = True) -> AnalysisResult:
        """Perform complete analysis of GGPK contents."""
        result = AnalysisResult()
        result.ggpk_file_size = self.reader.file_size
        
        # Ensure tree is built
        if self.reader.root_directory is None:
            self.console.print("[yellow]Building directory tree...[/yellow]")
            self.reader.build_tree()
        
        # Count directories
        result.total_directories = sum(1 for _ in self.reader.iter_all_directories())
        
        # Analyze all files
        extension_stats: Dict[str, ExtensionStats] = defaultdict(
            lambda: ExtensionStats(extension="")
        )
        all_files: List[FileRecord] = []
        
        files_iter = self.reader.iter_all_files()
        if show_progress:
            files_iter = tqdm(files_iter, desc="Analyzing files", unit="files")
        
        for file in files_iter:
            all_files.append(file)
            result.total_files += 1
            result.total_file_size += file.data_length
            
            # Extension stats
            ext = file.extension or "(no extension)"
            if ext not in extension_stats:
                extension_stats[ext] = ExtensionStats(extension=ext)
            
            stats = extension_stats[ext]
            stats.count += 1
            stats.total_size += file.data_length
            
            if stats.largest_file is None or file.data_length > stats.largest_file.data_length:
                stats.largest_file = file
                
            # Texture tracking
            if ext in self.TEXTURE_EXTENSIONS:
                result.texture_count += 1
                result.texture_size += file.data_length
        
        result.extension_stats = dict(extension_stats)
        
        # Find largest files
        result.largest_files = sorted(all_files, key=lambda f: f.data_length, reverse=True)[:50]
        
        # Analyze top-level directories
        if self.reader.root_directory:
            for child in self.reader.root_directory.children:
                stats = self._analyze_directory(child)
                result.top_directories.append(stats)
            
            result.top_directories.sort(key=lambda d: d.total_size, reverse=True)
        
        return result
    
    def _analyze_directory(self, directory: DirectoryRecord) -> DirectoryStats:
        """Get stats for a directory and all its contents."""
        stats = DirectoryStats(path=directory.full_path)
        stats.subdirectory_count = len(directory.children)
        
        for file in self.reader.iter_all_files(directory):
            stats.file_count += 1
            stats.total_size += file.data_length
            
        return stats
    
    def print_report(self, result: AnalysisResult):
        """Print a formatted analysis report."""
        self.console.print()
        self.console.print("[bold cyan]GGPK Analysis Report[/bold cyan]")
        self.console.print("=" * 50)
        
        # Overview
        overview = Table(title="Overview", show_header=False)
        overview.add_column("Metric", style="cyan")
        overview.add_column("Value", style="green")
        
        overview.add_row("GGPK File Size", format_size(result.ggpk_file_size))
        overview.add_row("Total Content Size", format_size(result.total_file_size))
        overview.add_row("Total Files", f"{result.total_files:,}")
        overview.add_row("Total Directories", f"{result.total_directories:,}")
        overview.add_row("Texture Files", f"{result.texture_count:,}")
        overview.add_row("Texture Size", f"{format_size(result.texture_size)} ({result.texture_size * 100 // result.total_file_size}% of content)")
        
        self.console.print(overview)
        
        # Top directories
        self.console.print()
        dir_table = Table(title="Top Directories by Size")
        dir_table.add_column("Directory", style="cyan")
        dir_table.add_column("Files", justify="right")
        dir_table.add_column("Size", justify="right", style="yellow")
        dir_table.add_column("% of Total", justify="right")
        
        for d in result.top_directories[:15]:
            pct = d.total_size * 100 / result.total_file_size if result.total_file_size else 0
            dir_table.add_row(
                d.path,
                f"{d.file_count:,}",
                format_size(d.total_size),
                f"{pct:.1f}%"
            )
            
        self.console.print(dir_table)
        
        # File types
        self.console.print()
        ext_table = Table(title="File Types by Size")
        ext_table.add_column("Extension", style="cyan")
        ext_table.add_column("Count", justify="right")
        ext_table.add_column("Total Size", justify="right", style="yellow")
        ext_table.add_column("Avg Size", justify="right")
        ext_table.add_column("% of Total", justify="right")
        
        sorted_exts = sorted(
            result.extension_stats.values(),
            key=lambda x: x.total_size,
            reverse=True
        )
        
        for stats in sorted_exts[:20]:
            pct = stats.total_size * 100 / result.total_file_size if result.total_file_size else 0
            ext_table.add_row(
                stats.extension,
                f"{stats.count:,}",
                format_size(stats.total_size),
                format_size(int(stats.avg_size)),
                f"{pct:.1f}%"
            )
            
        self.console.print(ext_table)
        
        # Largest files
        self.console.print()
        files_table = Table(title="Largest Files")
        files_table.add_column("Path", style="cyan", max_width=80)
        files_table.add_column("Size", justify="right", style="yellow")
        
        for f in result.largest_files[:20]:
            files_table.add_row(f.full_path, format_size(f.data_length))
            
        self.console.print(files_table)
    
    def export_file_list(self, output_path: Union[str, Path], 
                         extension_filter: Optional[str] = None,
                         min_size: int = 0):
        """Export file listing to CSV."""
        output_path = Path(output_path)
        
        if self.reader.root_directory is None:
            self.reader.build_tree()
        
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Path', 'Name', 'Extension', 'Size (bytes)', 'Size'])
            
            for file in tqdm(self.reader.iter_all_files(), desc="Exporting"):
                if extension_filter and file.extension != extension_filter.lower():
                    continue
                if file.data_length < min_size:
                    continue
                    
                writer.writerow([
                    file.full_path,
                    file.name,
                    file.extension,
                    file.data_length,
                    format_size(file.data_length)
                ])
        
        self.console.print(f"[green]Exported to: {output_path}[/green]")

