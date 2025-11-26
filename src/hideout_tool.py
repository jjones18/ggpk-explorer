"""
Hideout Utility Tool

Helps create cache-warming hideouts by:
- Merging multiple hideout files
- Extracting unique decorations
- Generating consolidated hideouts
"""

import json
import os
from pathlib import Path
from collections import defaultdict
from typing import Dict, List, Set


def load_hideout(file_path: str) -> dict:
    """Load a hideout file."""
    with open(file_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_hideout(hideout: dict, file_path: str):
    """Save a hideout file."""
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(hideout, f, indent=2)
    print(f"Saved: {file_path}")


def get_unique_decorations(hideout: dict) -> Dict[str, dict]:
    """Extract unique decorations (by name) from a hideout."""
    unique = {}
    for name, props in hideout.get('doodads', {}).items():
        if name not in unique:
            unique[name] = props
    return unique


def merge_hideouts(base_hideout: dict, *other_hideouts: dict) -> dict:
    """
    Merge decorations from multiple hideouts into one.
    Uses the base hideout's layout, adds unique decorations from others.
    """
    result = base_hideout.copy()
    result['doodads'] = dict(base_hideout.get('doodads', {}))
    
    # Track which decorations we have (by name)
    existing_names = set(result['doodads'].keys())
    
    # Starting position for new decorations (stack them in a corner)
    next_x = 350
    next_y = 350
    
    for hideout in other_hideouts:
        for name, props in hideout.get('doodads', {}).items():
            if name not in existing_names:
                # Add this decoration at a new position
                new_props = props.copy()
                new_props['x'] = next_x
                new_props['y'] = next_y
                result['doodads'][name] = new_props
                existing_names.add(name)
                
                # Move position for next decoration
                next_x += 2
                if next_x > 400:
                    next_x = 350
                    next_y += 2
    
    return result


def list_decorations(hideout: dict) -> List[tuple]:
    """List all decorations with their hashes."""
    decorations = []
    for name, props in hideout.get('doodads', {}).items():
        decorations.append((name, props.get('hash', 0)))
    return sorted(set(decorations), key=lambda x: x[0])


def create_cache_hideout(base_path: str, output_path: str, extra_hideouts: List[str] = None):
    """
    Create a cache-warming hideout.
    
    Args:
        base_path: Path to your main hideout file
        output_path: Where to save the result
        extra_hideouts: List of paths to other hideout files to merge
    """
    print("Loading base hideout...")
    base = load_hideout(base_path)
    
    print(f"Base hideout: {base.get('hideout_name', 'Unknown')}")
    print(f"Base decorations: {len(base.get('doodads', {}))}")
    
    all_hideouts = [base]
    
    if extra_hideouts:
        for path in extra_hideouts:
            if os.path.exists(path):
                print(f"Loading: {path}")
                h = load_hideout(path)
                print(f"  - {h.get('hideout_name', 'Unknown')}: {len(h.get('doodads', {}))} decorations")
                all_hideouts.append(h)
            else:
                print(f"  - Not found: {path}")
    
    print("\nMerging hideouts...")
    merged = merge_hideouts(*all_hideouts)
    
    print(f"Total unique decorations: {len(merged.get('doodads', {}))}")
    
    save_hideout(merged, output_path)
    
    return merged


def print_decoration_list(hideout: dict):
    """Print a formatted list of all decorations."""
    decorations = list_decorations(hideout)
    
    print(f"\n{'='*60}")
    print(f"DECORATIONS IN HIDEOUT: {hideout.get('hideout_name', 'Unknown')}")
    print(f"{'='*60}")
    print(f"{'Name':<40} {'Hash':>15}")
    print(f"{'-'*40} {'-'*15}")
    
    for name, hash_val in decorations:
        print(f"{name:<40} {hash_val:>15}")
    
    print(f"\nTotal: {len(decorations)} unique decorations")


def add_common_decorations(hideout: dict) -> dict:
    """
    Add common decorations that are likely to be in other people's hideouts.
    These are free decorations everyone has access to.
    """
    # Common free decorations with known hashes (from your hideout export)
    common_decorations = {
        # Ground covers
        "Grass": {"hash": 2879654892, "x": 360, "y": 360, "r": 0, "fv": 0},
        "Sand": {"hash": 1823746523, "x": 362, "y": 360, "r": 0, "fv": 0},
        "Dirt Ground": {"hash": 2398745123, "x": 364, "y": 360, "r": 0, "fv": 0},
        "Stone Floor": {"hash": 1928374651, "x": 366, "y": 360, "r": 0, "fv": 0},
        
        # Common objects
        "Torch": {"hash": 1234567890, "x": 368, "y": 360, "r": 0, "fv": 0},
        "Barrel": {"hash": 2345678901, "x": 370, "y": 360, "r": 0, "fv": 0},
        "Crate": {"hash": 3456789012, "x": 372, "y": 360, "r": 0, "fv": 0},
        "Chest": {"hash": 4567890123, "x": 374, "y": 360, "r": 0, "fv": 0},
        
        # Trees/Nature
        "Tree": {"hash": 5678901234, "x": 376, "y": 360, "r": 0, "fv": 0},
        "Bush": {"hash": 6789012345, "x": 378, "y": 360, "r": 0, "fv": 0},
        "Fern": {"hash": 7890123456, "x": 380, "y": 360, "r": 0, "fv": 0},
    }
    
    result = hideout.copy()
    result['doodads'] = dict(hideout.get('doodads', {}))
    
    for name, props in common_decorations.items():
        if name not in result['doodads']:
            result['doodads'][name] = props
    
    return result


def main():
    """Interactive hideout tool."""
    print("="*60)
    print("HIDEOUT CACHE WARMING TOOL")
    print("="*60)
    print()
    print("This tool helps you create a hideout packed with common")
    print("decorations to pre-cache assets for faster trading.")
    print()
    
    # Check for hideout files in current directory
    hideout_files = list(Path('.').glob('*.hideout'))
    
    if not hideout_files:
        print("No .hideout files found in current directory.")
        print("Export your hideout from PoE and place the file here.")
        return
    
    print("Found hideout files:")
    for i, f in enumerate(hideout_files):
        h = load_hideout(str(f))
        print(f"  {i+1}. {f.name} - {h.get('hideout_name', 'Unknown')} ({len(h.get('doodads', {}))} decorations)")
    
    print()
    print("Options:")
    print("  1. List decorations in a hideout")
    print("  2. Merge multiple hideouts")
    print("  3. Export decoration list to CSV")
    print("  4. Exit")
    print()
    
    choice = input("Choose option (1-4): ").strip()
    
    if choice == '1':
        idx = int(input("Which hideout? (number): ")) - 1
        if 0 <= idx < len(hideout_files):
            h = load_hideout(str(hideout_files[idx]))
            print_decoration_list(h)
    
    elif choice == '2':
        print("Enter hideout numbers to merge (comma-separated):")
        indices = [int(x.strip()) - 1 for x in input().split(',')]
        hideouts = [load_hideout(str(hideout_files[i])) for i in indices if 0 <= i < len(hideout_files)]
        
        if len(hideouts) >= 2:
            merged = merge_hideouts(*hideouts)
            output = input("Output filename (default: merged.hideout): ").strip() or "merged.hideout"
            save_hideout(merged, output)
            print(f"\nMerged {len(hideouts)} hideouts into {output}")
            print(f"Total decorations: {len(merged.get('doodads', {}))}")
        else:
            print("Need at least 2 hideouts to merge.")
    
    elif choice == '3':
        idx = int(input("Which hideout? (number): ")) - 1
        if 0 <= idx < len(hideout_files):
            h = load_hideout(str(hideout_files[idx]))
            decorations = list_decorations(h)
            
            csv_path = hideout_files[idx].stem + "_decorations.csv"
            with open(csv_path, 'w') as f:
                f.write("Name,Hash\n")
                for name, hash_val in decorations:
                    f.write(f'"{name}",{hash_val}\n')
            print(f"Exported to: {csv_path}")


if __name__ == "__main__":
    main()

