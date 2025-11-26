"""
Download popular hideouts from hideoutshowcase.com to build hash database
"""

import requests
import json
import time
import os

def download_hideout(hideout_id, output_dir='.'):
    """Download a hideout file from hideoutshowcase.com"""
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    
    url = f'https://hideoutshowcase.com/hideout/download/{hideout_id}'
    
    try:
        r = requests.get(url, headers=headers, allow_redirects=True, timeout=30)
        
        if r.status_code == 200 and len(r.content) > 100:
            # Check if it looks like JSON
            try:
                data = json.loads(r.content.decode('utf-8-sig'))
                if 'doodads' in data:
                    output_path = os.path.join(output_dir, f'hideout_{hideout_id}.hideout')
                    with open(output_path, 'w', encoding='utf-8') as f:
                        json.dump(data, f, indent=2)
                    
                    num_doodads = len(data.get('doodads', {}))
                    print(f"Downloaded hideout {hideout_id}: {num_doodads} decorations")
                    return output_path, num_doodads
            except:
                pass
    except Exception as e:
        print(f"Error downloading {hideout_id}: {e}")
    
    return None, 0


def extract_all_hashes(hideout_dir='.'):
    """Extract all decoration hashes from downloaded hideouts."""
    all_hashes = {}
    
    for filename in os.listdir(hideout_dir):
        if filename.endswith('.hideout'):
            path = os.path.join(hideout_dir, filename)
            try:
                with open(path, 'r', encoding='utf-8-sig') as f:
                    data = json.load(f)
                
                for name, props in data.get('doodads', {}).items():
                    if name not in all_hashes:
                        all_hashes[name] = props.get('hash', 0)
            except:
                pass
    
    return all_hashes


def main():
    print("="*60)
    print("DOWNLOADING HIDEOUTS FROM HIDEOUTSHOWCASE.COM")
    print("="*60)
    
    # Create downloads directory
    downloads_dir = 'downloaded_hideouts'
    os.makedirs(downloads_dir, exist_ok=True)
    
    # Download several popular hideouts (IDs from recent ones)
    hideout_ids = [
        8339, 8337, 8335, 8333, 8331, 8329, 8338,
        8300, 8200, 8100, 8000, 7900, 7800, 7700,
        7500, 7000, 6500, 6000, 5500, 5000
    ]
    
    total_downloaded = 0
    for hid in hideout_ids:
        path, count = download_hideout(hid, downloads_dir)
        if path:
            total_downloaded += 1
        time.sleep(0.5)  # Be nice to the server
    
    print(f"\nDownloaded {total_downloaded} hideouts")
    
    # Extract all hashes
    print("\nExtracting decoration hashes...")
    all_hashes = extract_all_hashes(downloads_dir)
    
    # Also include from main directory
    main_hashes = extract_all_hashes('.')
    all_hashes.update(main_hashes)
    
    print(f"Total unique decorations: {len(all_hashes)}")
    
    # Save hash database
    with open('all_decoration_hashes.json', 'w', encoding='utf-8') as f:
        json.dump(all_hashes, f, indent=2, ensure_ascii=False)
    
    print(f"Saved to all_decoration_hashes.json")
    
    # Show some samples
    print("\nSample decorations:")
    for name, hash_val in list(all_hashes.items())[:20]:
        print(f"  {name}: {hash_val}")


if __name__ == "__main__":
    main()

