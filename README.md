# GGPK Explorer

A Python tool for exploring and analyzing Path of Exile's Content.ggpk archive format.

## Purpose

This is an **educational/research tool** for understanding the GGPK file structure. 
It allows you to:

- Browse the file hierarchy inside Content.ggpk
- Analyze file sizes and types
- Extract individual files for inspection
- Generate reports on content distribution (textures, audio, models, etc.)

## GGPK Format Overview

The GGPK (Grinding Gear Games Package) format is a custom archive containing:
- **GGPK Record**: Root record with pointers to directory structure
- **PDIR Records**: Directory entries with file/folder listings
- **FILE Records**: Actual file data (textures, models, audio, data files)
- **FREE Records**: Unused space from deleted/replaced files

## Installation

```powershell
# Create virtual environment (recommended)
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt
```

## Usage

```powershell
# Analyze GGPK structure
python src/main.py analyze "C:\J\PoE\Content.ggpk"

# Browse contents interactively
python src/main.py browse "C:\J\PoE\Content.ggpk"

# Export file listing
python src/main.py export "C:\J\PoE\Content.ggpk" --output files.csv
```

## Disclaimer

This tool is for educational purposes only. Modifying game files may violate 
Path of Exile's Terms of Service. Use responsibly.

## File Structure

```
ggpk-explorer/
├── src/
│   ├── main.py           # CLI entry point
│   ├── ggpk/
│   │   ├── __init__.py
│   │   ├── reader.py     # GGPK file reader
│   │   ├── records.py    # Record type definitions
│   │   └── browser.py    # Interactive browser
│   └── analysis/
│       ├── __init__.py
│       └── stats.py      # Size/type analysis
├── requirements.txt
└── README.md
```

