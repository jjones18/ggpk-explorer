"""
Scrape all hideout decorations from PoE Wiki
"""

import requests
from bs4 import BeautifulSoup
import json
import time

def get_wiki_category_members(category_url, headers):
    """Get all members of a wiki category, following pagination."""
    all_items = []
    url = category_url
    
    while url:
        print(f"Fetching: {url}")
        r = requests.get(url, headers=headers)
        if r.status_code != 200:
            break
            
        soup = BeautifulSoup(r.text, 'html.parser')
        
        # Find category members
        for div in soup.find_all('div', class_='mw-category'):
            for a in div.find_all('a'):
                name = a.get_text(strip=True)
                if name and len(name) > 2:
                    all_items.append(name)
        
        # Find "next page" link
        next_link = None
        for a in soup.find_all('a'):
            if 'next page' in a.get_text().lower():
                href = a.get('href', '')
                if href:
                    next_link = 'https://www.poewiki.net' + href
                    break
        
        url = next_link
        if url:
            time.sleep(0.5)  # Be nice to the server
    
    return list(set(all_items))


def main():
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
    
    print("="*60)
    print("SCRAPING HIDEOUT DECORATIONS FROM POE WIKI")
    print("="*60)
    
    # Main category
    decorations = get_wiki_category_members(
        'https://www.poewiki.net/wiki/Category:Hideout_decorations',
        headers
    )
    
    print(f"\nTotal unique decorations found: {len(decorations)}")
    
    # Sort and save
    decorations = sorted(decorations)
    
    # Save to JSON
    output = {
        "source": "poewiki.net",
        "count": len(decorations),
        "decorations": decorations
    }
    
    with open('hideout_decorations.json', 'w', encoding='utf-8') as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    
    print(f"Saved to hideout_decorations.json")
    
    # Print first 50
    print("\nFirst 50 decorations:")
    for i, d in enumerate(decorations[:50], 1):
        print(f"  {i:3}. {d}")
    
    print(f"\n... and {len(decorations) - 50} more")


if __name__ == "__main__":
    main()

