"""
GGPK Record Type Definitions

The GGPK format uses the following record types:
- GGPK: Root record containing pointers to the main directory structure
- PDIR: Directory record containing child entries (files and subdirectories)
- FILE: File record containing actual file data
- FREE: Free space record (unused space from deleted/replaced content)

Each record starts with:
- 4 bytes: Record length (including this header)
- 4 bytes: Record type (ASCII: 'GGPK', 'PDIR', 'FILE', 'FREE')

GGPK v3 (PoE 2021+) uses updated structures with 32-byte hashes.
"""

import struct
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class BaseRecord:
    """Base class for all GGPK records."""
    offset: int  # Position in file where this record starts
    length: int  # Total record length including header
    
    @property
    def data_offset(self) -> int:
        """Offset where record-specific data begins (after 8-byte header)."""
        return self.offset + 8


@dataclass
class GGPKRecord(BaseRecord):
    """
    Root GGPK record.
    
    Contains pointers to:
    - The root directory (PDIR)
    - Free record chain (if any)
    """
    version: int = 0
    record_offsets: List[int] = field(default_factory=list)
    
    @classmethod
    def read(cls, data: bytes, offset: int, length: int) -> 'GGPKRecord':
        """Parse GGPK record from raw bytes."""
        # First 4 bytes after header: version/record count
        version = struct.unpack_from('<I', data, 0)[0]
        
        # Remaining bytes are 8-byte offsets
        num_offsets = (length - 8 - 4) // 8  # Subtract header (8) and version field (4)
        offsets = []
        for i in range(num_offsets):
            off = struct.unpack_from('<Q', data, 4 + i * 8)[0]
            offsets.append(off)
        
        return cls(offset=offset, length=length, version=version, record_offsets=offsets)


@dataclass
class DirectoryEntry:
    """A single entry within a PDIR record (GGPK v3)."""
    name_hash: int  # 32-bit hash of the entry name (for fast lookups)
    child_offset: int  # Offset to child record (FILE or PDIR)
    
    
@dataclass
class DirectoryRecord(BaseRecord):
    """
    Directory (PDIR) record.
    
    GGPK v3 structure:
    - 4 bytes: name_len (number of UTF-16 characters including null)
    - 4 bytes: entry_count
    - 32 bytes: SHA256 hash
    - name_len * 2 bytes: name (UTF-16LE)
    - entry_count * 12 bytes: entries (4-byte hash + 8-byte offset each)
    """
    name_hash: bytes = field(default_factory=bytes)  # 32-byte SHA256 hash
    name: str = ""
    entries: List[DirectoryEntry] = field(default_factory=list)
    
    # Set during tree building
    parent: Optional['DirectoryRecord'] = field(default=None, repr=False)
    children: List['DirectoryRecord'] = field(default_factory=list, repr=False)
    files: List['FileRecord'] = field(default_factory=list, repr=False)
    
    @classmethod
    def read(cls, data: bytes, offset: int, length: int) -> 'DirectoryRecord':
        """Parse PDIR record from raw bytes (GGPK v3 format)."""
        pos = 0
        
        # Name length (4 bytes) - number of UTF-16 characters including null
        name_len = struct.unpack_from('<I', data, pos)[0]
        pos += 4
        
        # Entry count (4 bytes)
        entry_count = struct.unpack_from('<I', data, pos)[0]
        pos += 4
        
        # SHA256 hash (32 bytes)
        name_hash = data[pos:pos + 32]
        pos += 32
        
        # Name (UTF-16LE encoded, including null terminator)
        name_bytes = name_len * 2
        name_raw = data[pos:pos + name_bytes]
        try:
            name = name_raw.decode('utf-16-le').rstrip('\x00') if name_raw else ''
        except Exception:
            name = name_raw.decode('utf-16-le', errors='replace').rstrip('\x00')
        pos += name_bytes
        
        # Entries (12 bytes each: 4-byte hash + 8-byte offset)
        entries = []
        for _ in range(entry_count):
            entry_hash = struct.unpack_from('<I', data, pos)[0]
            child_offset = struct.unpack_from('<Q', data, pos + 4)[0]
            entries.append(DirectoryEntry(name_hash=entry_hash, child_offset=child_offset))
            pos += 12
            
        return cls(
            offset=offset,
            length=length,
            name_hash=name_hash,
            name=name,
            entries=entries
        )
    
    @property
    def full_path(self) -> str:
        """Get full path from root to this directory."""
        parts = []
        current = self
        while current is not None:
            if current.name:
                parts.append(current.name)
            current = current.parent
        return '/'.join(reversed(parts)) or '/'


@dataclass  
class FileRecord(BaseRecord):
    """
    File (FILE) record.
    
    GGPK v3 structure:
    - 4 bytes: name_len
    - 32 bytes: SHA256 hash
    - name_len * 2 bytes: name (UTF-16LE)
    - remaining: file data
    """
    name_hash: bytes = field(default_factory=bytes)  # 32-byte SHA256 hash
    name: str = ""
    data_start: int = 0  # Offset where actual file content begins
    data_length: int = 0  # Size of file content
    
    # Set during tree building
    parent: Optional[DirectoryRecord] = field(default=None, repr=False)
    
    @classmethod
    def read(cls, data: bytes, offset: int, length: int) -> 'FileRecord':
        """Parse FILE record from raw bytes (GGPK v3 format)."""
        pos = 0
        
        # Name length (4 bytes) - number of UTF-16 characters including null
        name_len = struct.unpack_from('<I', data, pos)[0]
        pos += 4
        
        # SHA256 hash (32 bytes)
        name_hash = data[pos:pos + 32]
        pos += 32
        
        # Name (UTF-16LE encoded)
        name_bytes = name_len * 2
        try:
            name = data[pos:pos + name_bytes].decode('utf-16-le').rstrip('\x00')
        except Exception:
            name = data[pos:pos + name_bytes].decode('utf-16-le', errors='replace').rstrip('\x00')
        pos += name_bytes
        
        # Calculate where file data starts and its size
        header_size = 8 + pos  # 8-byte record header + parsed data
        data_start = offset + header_size
        data_length = length - header_size
        
        return cls(
            offset=offset,
            length=length,
            name_hash=name_hash,
            name=name,
            data_start=data_start,
            data_length=data_length
        )
    
    @property
    def full_path(self) -> str:
        """Get full path including filename."""
        if self.parent:
            parent_path = self.parent.full_path
            if parent_path == '/':
                return f'/{self.name}'
            return f'{parent_path}/{self.name}'
        return self.name
    
    @property
    def extension(self) -> str:
        """Get file extension (lowercase)."""
        if '.' in self.name:
            return self.name.rsplit('.', 1)[1].lower()
        return ''


@dataclass
class FreeRecord(BaseRecord):
    """
    Free space (FREE) record.
    
    Represents unused space in the archive, typically from 
    deleted or replaced content during patches.
    """
    next_free_offset: int = 0
    
    @classmethod
    def read(cls, data: bytes, offset: int, length: int) -> 'FreeRecord':
        """Parse FREE record from raw bytes."""
        next_free = struct.unpack_from('<Q', data, 0)[0] if len(data) >= 8 else 0
        return cls(offset=offset, length=length, next_free_offset=next_free)
