"""
Export GGPK structure to a JSON file for fast querying.
Only needs to run once - then you can search the JSON instantly.
"""

import json
import sys
import os
from pathlib import Path
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ggpk import GGPKReader


def build_tree_dict(reader, directory, depth=0):
    """Recursively build a dictionary of the directory structure."""
    result = {
        "name": directory.name or "/",
        "path": directory.full_path,
        "type": "directory",
        "children": [],
        "files": []
    }
    
    # Add files
    for f in directory.files:
        result["files"].append({
            "name": f.name,
            "path": f.full_path,
            "size": f.data_length,
            "extension": f.extension,
            "offset": f.data_start
        })
    
    # Add subdirectories recursively
    for child_dir in directory.children:
        result["children"].append(build_tree_dict(reader, child_dir, depth + 1))
    
    return result


def flatten_files(tree, file_list=None):
    """Flatten the tree into a simple list of all files."""
    if file_list is None:
        file_list = []
    
    for f in tree.get("files", []):
        file_list.append(f)
    
    for child in tree.get("children", []):
        flatten_files(child, file_list)
    
    return file_list


def flatten_directories(tree, dir_list=None):
    """Flatten the tree into a simple list of all directories."""
    if dir_list is None:
        dir_list = []
    
    dir_list.append({
        "name": tree["name"],
        "path": tree["path"],
        "file_count": len(tree.get("files", [])),
        "subdir_count": len(tree.get("children", []))
    })
    
    for child in tree.get("children", []):
        flatten_directories(child, dir_list)
    
    return dir_list


def main():
    if len(sys.argv) < 2:
        print("Usage: py export_structure.py <path_to_ggpk> [output_file]")
        print("Example: py export_structure.py \"C:\\J\\PoE\\Content.ggpk\"")
        sys.exit(1)
    
    ggpk_path = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else "ggpk_structure.json"
    
    print(f"Loading GGPK: {ggpk_path}")
    print("This will take a few minutes...")
    print()
    
    start_time = datetime.now()
    
    with GGPKReader(ggpk_path) as reader:
        print(f"GGPK Version: {reader.version}")
        print(f"File Size: {reader.file_size / (1024**3):.2f} GB")
        print()
        
        print("Building directory tree...")
        reader.build_tree(show_progress=True)
        
        print("\nConverting to exportable format...")
        tree = build_tree_dict(reader, reader.root_directory)
        
        print("Flattening file list...")
        all_files = flatten_files(tree)
        all_dirs = flatten_directories(tree)
        
        # Create the export structure
        export_data = {
            "ggpk_path": ggpk_path,
            "ggpk_version": reader.version,
            "file_size": reader.file_size,
            "export_date": datetime.now().isoformat(),
            "stats": {
                "total_files": len(all_files),
                "total_directories": len(all_dirs),
                "total_size": sum(f["size"] for f in all_files)
            },
            "tree": tree,
            "files": all_files,
            "directories": all_dirs
        }
        
        print(f"\nWriting to {output_file}...")
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2)
        
        elapsed = (datetime.now() - start_time).total_seconds()
        file_size = Path(output_file).stat().st_size / (1024 * 1024)
        
        print()
        print("=" * 60)
        print("EXPORT COMPLETE")
        print("=" * 60)
        print(f"Output file: {output_file}")
        print(f"Output size: {file_size:.2f} MB")
        print(f"Total files: {len(all_files):,}")
        print(f"Total directories: {len(all_dirs):,}")
        print(f"Time elapsed: {elapsed:.1f} seconds")
        print()
        print("You can now search this file without reloading the GGPK!")


if __name__ == "__main__":
    main()

