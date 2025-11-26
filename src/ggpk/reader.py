"""
GGPK File Reader

Handles reading and parsing the Content.ggpk archive format.
Supports GGPK v3 (Path of Exile 2021+).
"""

import struct
import mmap
from pathlib import Path
from typing import Optional, Iterator, Dict, Union
from tqdm import tqdm

from .records import (
    BaseRecord, GGPKRecord, DirectoryRecord, FileRecord, FreeRecord
)


class GGPKReader:
    """
    Reader for Path of Exile's GGPK archive format.
    
    Uses memory-mapped file access for efficient reading of the large archive.
    Supports GGPK v3 format with 32-byte hashes.
    """
    
    RECORD_TYPES = {
        b'GGPK': GGPKRecord,
        b'PDIR': DirectoryRecord,
        b'FILE': FileRecord,
        b'FREE': FreeRecord,
    }
    
    def __init__(self, path: Union[str, Path]):
        self.path = Path(path)
        self._file = None
        self._mmap: Optional[mmap.mmap] = None
        self._root_record: Optional[GGPKRecord] = None
        self._root_directory: Optional[DirectoryRecord] = None
        self._records: Dict[int, BaseRecord] = {}
        
    def __enter__(self):
        self.open()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        
    def open(self):
        """Open the GGPK file for reading."""
        if not self.path.exists():
            raise FileNotFoundError(f"GGPK file not found: {self.path}")
            
        self._file = open(self.path, 'rb')
        self._mmap = mmap.mmap(self._file.fileno(), 0, access=mmap.ACCESS_READ)
        
        # Read and validate root record
        self._read_root()
        
    def close(self):
        """Close the GGPK file."""
        if self._mmap:
            self._mmap.close()
            self._mmap = None
        if self._file:
            self._file.close()
            self._file = None
    
    @property
    def version(self) -> int:
        """GGPK format version."""
        return self._root_record.version if self._root_record else 0
            
    @property
    def file_size(self) -> int:
        """Total size of the GGPK file in bytes."""
        return self.path.stat().st_size
    
    @property
    def root_directory(self) -> Optional[DirectoryRecord]:
        """The root directory of the archive."""
        return self._root_directory
    
    def _read_root(self):
        """Read and validate the root GGPK record."""
        # Read first record header
        length, record_type = struct.unpack_from('<I4s', self._mmap, 0)
        
        if record_type != b'GGPK':
            raise ValueError(f"Invalid GGPK file: expected 'GGPK' header, got {record_type!r}")
        
        # Parse root record
        data = self._mmap[8:length]
        self._root_record = GGPKRecord.read(data, 0, length)
        
    def _read_record_at(self, offset: int) -> BaseRecord:
        """Read a record at the specified offset."""
        if offset in self._records:
            return self._records[offset]
        
        # Validate offset before reading
        if offset < 0 or offset + 8 > len(self._mmap):
            raise ValueError(f"Invalid offset {offset} (file size: {len(self._mmap)})")
            
        # Read record header
        length, record_type = struct.unpack_from('<I4s', self._mmap, offset)
        
        record_class = self.RECORD_TYPES.get(record_type)
        if record_class is None:
            raise ValueError(f"Unknown record type at offset {offset}: {record_type!r}")
        
        # Read record data (everything after 8-byte header)
        data = self._mmap[offset + 8:offset + length]
        record = record_class.read(data, offset, length)
        
        self._records[offset] = record
        return record
    
    def build_tree(self, show_progress: bool = True) -> DirectoryRecord:
        """
        Build the complete directory tree structure.
        
        This reads all directory and file records, linking them together
        into a navigable tree structure.
        """
        if self._root_record is None:
            raise RuntimeError("GGPK file not opened")
            
        # Find root directory from GGPK record offsets
        root_dir = None
        for offset in self._root_record.record_offsets:
            record = self._read_record_at(offset)
            if isinstance(record, DirectoryRecord):
                root_dir = record
                break
                
        if root_dir is None:
            raise ValueError("Could not find root directory in GGPK")
        
        print(f"Building directory tree (GGPK v{self.version})...")
        
        # Build tree recursively
        self._build_subtree(root_dir, show_progress)
        self._root_directory = root_dir
        
        return root_dir
    
    def _build_subtree(self, directory: DirectoryRecord, show_progress: bool):
        """Recursively build directory subtree."""
        entries = directory.entries
        
        if show_progress and directory.parent is None:
            # Only show progress for root level
            entries = tqdm(entries, desc="Building tree", unit="entries")
        
        for entry in entries:
            try:
                child = self._read_record_at(entry.child_offset)
                
                if isinstance(child, DirectoryRecord):
                    child.parent = directory
                    directory.children.append(child)
                    self._build_subtree(child, show_progress=False)
                    
                elif isinstance(child, FileRecord):
                    child.parent = directory
                    directory.files.append(child)
            except ValueError as e:
                # Skip invalid entries (might be bundle references or corrupted data)
                pass
    
    def iter_all_files(self, directory: Optional[DirectoryRecord] = None) -> Iterator[FileRecord]:
        """Iterate over all files in the archive (or a subdirectory)."""
        if directory is None:
            if self._root_directory is None:
                self.build_tree()
            directory = self._root_directory
            
        for file in directory.files:
            yield file
            
        for child_dir in directory.children:
            yield from self.iter_all_files(child_dir)
    
    def iter_all_directories(self, directory: Optional[DirectoryRecord] = None) -> Iterator[DirectoryRecord]:
        """Iterate over all directories in the archive."""
        if directory is None:
            if self._root_directory is None:
                self.build_tree()
            directory = self._root_directory
            
        yield directory
        
        for child_dir in directory.children:
            yield from self.iter_all_directories(child_dir)
    
    def find_directory(self, path: str) -> Optional[DirectoryRecord]:
        """Find a directory by path (e.g., 'Art/Textures')."""
        if self._root_directory is None:
            self.build_tree()
            
        parts = [p for p in path.strip('/').split('/') if p]
        current = self._root_directory
        
        for part in parts:
            found = None
            for child in current.children:
                if child.name.lower() == part.lower():
                    found = child
                    break
            if found is None:
                return None
            current = found
            
        return current
    
    def find_file(self, path: str) -> Optional[FileRecord]:
        """Find a file by full path."""
        if self._root_directory is None:
            self.build_tree()
            
        parts = [p for p in path.strip('/').split('/') if p]
        if not parts:
            return None
            
        filename = parts[-1]
        dir_path = '/'.join(parts[:-1])
        
        directory = self.find_directory(dir_path) if dir_path else self._root_directory
        if directory is None:
            return None
            
        for file in directory.files:
            if file.name.lower() == filename.lower():
                return file
                
        return None
    
    def read_file_data(self, file: FileRecord) -> bytes:
        """Read the actual content of a file record."""
        return self._mmap[file.data_start:file.data_start + file.data_length]
    
    def extract_file(self, file: FileRecord, output_path: Union[str, Path]):
        """Extract a file to disk."""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        data = self.read_file_data(file)
        output_path.write_bytes(data)
