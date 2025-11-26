"""
Fetch hideout decoration list from PoEDB
"""

import requests
import re
import json
from bs4 import BeautifulSoup

def fetch_poedb_decorations():
    """Fetch decoration list from PoEDB."""
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
    
    print("Fetching from PoEDB...")
    
    # Try the hideout item page
    urls = [
        'https://poedb.tw/us/Hideout',
        'https://poedb.tw/us/Hideout_doodads',
    ]
    
    decorations = []
    
    for url in urls:
        try:
            r = requests.get(url, headers=headers, timeout=30)
            if r.status_code == 200:
                print(f"Got {url}: {len(r.text)} bytes")
                
                soup = BeautifulSoup(r.text, 'html.parser')
                
                # Look for decoration links/entries
                # PoEDB usually has tables with item data
                tables = soup.find_all('table')
                print(f"Found {len(tables)} tables")
                
                for table in tables:
                    rows = table.find_all('tr')
                    for row in rows:
                        cells = row.find_all(['td', 'th'])
                        if cells:
                            text = ' | '.join(c.get_text(strip=True) for c in cells[:3])
                            if text and len(text) > 5:
                                decorations.append(text)
                
                # Also look for links that might be decorations
                links = soup.find_all('a', href=True)
                for link in links:
                    href = link.get('href', '')
                    text = link.get_text(strip=True)
                    if 'Hideout' in href or 'doodad' in href.lower():
                        if text and len(text) > 2:
                            decorations.append(f"Link: {text} -> {href}")
                
        except Exception as e:
            print(f"Error fetching {url}: {e}")
    
    return list(set(decorations))


def fetch_hideout_showcase_decorations():
    """Try to get decoration info from hideoutshowcase.com"""
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
    
    print("\nFetching from hideoutshowcase.com...")
    
    try:
        # Get a popular hideout with many decorations
        r = requests.get('https://hideoutshowcase.com/hideout/show/4', headers=headers, timeout=30)
        if r.status_code == 200:
            print(f"Got page: {len(r.text)} bytes")
            
            soup = BeautifulSoup(r.text, 'html.parser')
            
            # Look for decoration lists
            items = []
            for elem in soup.find_all(['li', 'span', 'div']):
                text = elem.get_text(strip=True)
                if text and 3 < len(text) < 50:
                    items.append(text)
            
            return items[:100]  # First 100 unique items
            
    except Exception as e:
        print(f"Error: {e}")
    
    return []


if __name__ == "__main__":
    print("="*60)
    print("FETCHING HIDEOUT DECORATION DATA")
    print("="*60)
    
    # Try PoEDB
    deco = fetch_poedb_decorations()
    print(f"\nFound {len(deco)} entries from PoEDB")
    for d in deco[:20]:
        print(f"  - {d[:80]}")
    
    # Try hideoutshowcase
    showcase = fetch_hideout_showcase_decorations()
    print(f"\nFound {len(showcase)} entries from hideoutshowcase")
    for s in showcase[:20]:
        print(f"  - {s[:80]}")

