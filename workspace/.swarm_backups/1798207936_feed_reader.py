#!/usr/bin/env python3
"""
Lettore del feed RSS per il nodo SIK

Questo modulo implementa le funzioni per leggere il feed RSS del nodo SIK.
"""

import xml.etree.ElementTree as ET
from datetime import datetime
import io

def read_feed():
    """
    Legge il feed RSS del nodo SIK
    
    Returns:
        list: Lista di dizionari contenenti gli elementi del feed
    """
    # Simulazione di un feed RSS
    # In una implementazione reale, qui si farebbe la lettura effettiva da un URL
    rss_content = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Feed RSS SIK</title>
    <link>http://example.com/sik</link>
    <description>Feed RSS per il nodo SIK</description>
    <item>
      <title>Notizia 1</title>
      <description>Descrizione della notizia 1</description>
      <pubDate>Mon, 01 Jan 2024 00:00:00 GMT</pubDate>
    </item>
    <item>
      <title>Notizia 2</title>
      <description>Descrizione della notizia 2</description>
      <pubDate>Tue, 02 Jan 2024 00:00:00 GMT</pubDate>
    </item>
    <item>
      <title>Notizia 3</title>
      <description>Descrizione della notizia 3</description>
      <pubDate>Wed, 03 Jan 2024 00:00:00 GMT</pubDate>
    </item>
  </channel>
</rss>"""
    
    try:
        # Parsing del contenuto RSS
        root = ET.fromstring(rss_content)
        
        items = []
        for item in root.findall('.//item'):
            feed_item = {
                'title': item.find('title').text if item.find('title') is not None else '',
                'description': item.find('description').text if item.find('description') is not None else '',
                'pub_date': item.find('pubDate').text if item.find('pubDate') is not None else ''
            }
            items.append(feed_item)
        
        return items
    except ET.ParseError as e:
        print(f"Errore nel parsing del feed RSS: {e}")
        return []
    except Exception as e:
        print(f"Errore nella lettura del feed: {e}")
        return []

def get_feed_info():
    """
    Ottiene le informazioni generali del feed
    
    Returns:
        dict: Dizionario con le informazioni generali del feed
    """
    # Simulazione delle informazioni del feed
    return {
        'title': 'Feed RSS SIK',
        'link': 'http://example.com/sik',
        'description': 'Feed RSS per il nodo SIK',
        'last_updated': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }

def validate_feed(feed_data):
    """
    Convalida i dati del feed
    
    Args:
        feed_data (list): Lista di elementi del feed
        
    Returns:
        bool: True se il feed è valido, False altrimenti
    """
    if not isinstance(feed_data, list):
        return False
    
    for item in feed_data:
        if not isinstance(item, dict):
            return False
        if 'title' not in item or 'description' not in item or 'pub_date' not in item:
            return False
    
    return True

if __name__ == "__main__":
    # Test della lettura del feed
    print("Testing feed reader...")
    feed_data = read_feed()
    print(f"Feed items: {len(feed_data)}")
    for i, item in enumerate(feed_data):
        print(f"Item {i+1}: {item['title']}")