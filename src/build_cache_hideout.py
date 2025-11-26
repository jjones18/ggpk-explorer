"""
Build a cache-warming hideout with as many decorations as possible.

Strategy:
1. Load the decoration list from wiki
2. Load your base hideout for hashes of decorations you have
3. Generate a hideout file with one of each unique decoration
"""

import json
import os
from pathlib import Path


def load_json(path):
    with open(path, 'r', encoding='utf-8-sig') as f:
        return json.load(f)


def save_json(data, path):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def extract_decoration_hashes(hideout_path):
    """Extract decoration name -> hash mapping from a hideout file."""
    hideout = load_json(hideout_path)
    
    hashes = {}
    for name, props in hideout.get('doodads', {}).items():
        if name not in hashes:
            hashes[name] = props.get('hash', 0)
    
    return hashes


def build_cache_hideout(base_hideout_path, decoration_hashes, output_path, max_decorations=500):
    """
    Build a hideout with many decorations for cache warming.
    
    Args:
        base_hideout_path: Your existing hideout to use as base
        decoration_hashes: Dict of decoration name -> hash
        output_path: Where to save the result
        max_decorations: Maximum decorations to include
    """
    # Load base hideout
    hideout = load_json(base_hideout_path)
    
    print(f"Base hideout: {hideout.get('hideout_name', 'Unknown')}")
    print(f"Original decorations: {len(hideout.get('doodads', {}))}")
    
    # Keep essential items (stash, waypoint, NPCs, etc.)
    essential_keywords = ['stash', 'waypoint', 'map device', 'bench', 'locker', 
                          'helena', 'einhar', 'alva', 'niko', 'jun', 'kirac',
                          'cassia', 'navali', 'lilly', 'faustus', 'eagon', 'ailith']
    
    new_doodads = {}
    
    # Keep essential items from base
    for name, props in hideout.get('doodads', {}).items():
        name_lower = name.lower()
        if any(kw in name_lower for kw in essential_keywords):
            new_doodads[name] = props
    
    print(f"Keeping {len(new_doodads)} essential items")
    
    # Grid for placing decorations
    start_x, start_y = 300, 300
    grid_size = 3
    items_per_row = 30
    
    # Add unique decorations
    added = 0
    x, y = start_x, start_y
    
    for name, hash_val in sorted(decoration_hashes.items()):
        if name in new_doodads:
            continue
        if added >= max_decorations:
            break
        
        new_doodads[name] = {
            "hash": hash_val,
            "x": x,
            "y": y,
            "r": 0,
            "fv": 0
        }
        
        added += 1
        x += grid_size
        if added % items_per_row == 0:
            x = start_x
            y += grid_size
    
    print(f"Added {added} cache decorations")
    print(f"Total decorations: {len(new_doodads)}")
    
    # Create new hideout
    result = {
        "version": hideout.get("version", 1),
        "language": hideout.get("language", "English"),
        "hideout_name": hideout.get("hideout_name", "Coastal Hideout"),
        "hideout_hash": hideout.get("hideout_hash", 33485),
        "doodads": new_doodads
    }
    
    save_json(result, output_path)
    print(f"\nSaved to: {output_path}")
    
    return result


def merge_hideout_hashes(*hideout_paths):
    """Merge decoration hashes from multiple hideout files."""
    all_hashes = {}
    
    for path in hideout_paths:
        if os.path.exists(path):
            hashes = extract_decoration_hashes(path)
            print(f"{path}: {len(hashes)} decorations")
            all_hashes.update(hashes)
    
    return all_hashes


def main():
    print("="*60)
    print("CACHE WARMING HIDEOUT BUILDER")
    print("="*60)
    
    # Find hideout files
    hideout_files = list(Path('.').glob('*.hideout'))
    
    if not hideout_files:
        print("\nNo .hideout files found in current directory.")
        print("Please export your hideout from PoE and place it here.")
        return
    
    print(f"\nFound {len(hideout_files)} hideout file(s):")
    for f in hideout_files:
        print(f"  - {f.name}")
    
    # Use first hideout as base
    base_hideout = str(hideout_files[0])
    print(f"\nUsing {base_hideout} as base")
    
    # Extract hashes from all available hideouts
    print("\nExtracting decoration hashes...")
    all_hashes = merge_hideout_hashes(*[str(f) for f in hideout_files])
    print(f"Total unique decorations with hashes: {len(all_hashes)}")
    
    # Save hash database
    save_json(all_hashes, 'decoration_hashes.json')
    print(f"Saved hash database to decoration_hashes.json")
    
    # Build cache hideout
    print("\nBuilding cache-warming hideout...")
    build_cache_hideout(
        base_hideout,
        all_hashes,
        'cache_warmup.hideout',
        max_decorations=300
    )
    
    print("\n" + "="*60)
    print("DONE!")
    print("="*60)
    print("\nTo use this hideout:")
    print("1. Copy cache_warmup.hideout to Documents\\My Games\\Path of Exile\\")
    print("2. In PoE, go to your hideout")
    print("3. Click Edit -> Import -> Select cache_warmup.hideout")
    print("\nNote: You'll only see decorations you actually own.")
    print("The others will be silently skipped during import.")


if __name__ == "__main__":
    main()

