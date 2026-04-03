import feedparser

def fetch_live_news(query: str) -> str:
    """Fetch news based on country using RSS feeds."""
    
    query_lower = query.lower().strip()
    
    # Country-specific RSS feeds (reliable, no API key needed)
    country_feeds = {
        'india': 'https://timesofindia.indiatimes.com/rssfeedmostrecent.cms',
        'usa': 'https://feeds.npr.org/1001/rss.xml',
        'uk': 'http://feeds.bbci.co.uk/news/rss.xml',
        'canada': 'https://www.cbc.ca/cmlink/rss-topstories',
        'australia': 'https://www.abc.net.au/news/feed/51120/rss.xml',
        'germany': 'https://www.dw.com/en/rss.xml',
        'france': 'https://www.france24.com/en/france/rss',
        'japan': 'https://www.japantimes.co.jp/feed/',
    }
    
    # Find which country was requested
    detected_country = None
    for country in country_feeds.keys():
        if country in query_lower:
            detected_country = country
            break
    
    # If country detected, fetch that country's RSS feed
    if detected_country:
        try:
            feed = feedparser.parse(country_feeds[detected_country])
            
            news_items = []
            for entry in feed.entries[:10]:
                title = entry.get('title', '').strip()
                if not title:
                    continue
                
                link = entry.get('link', '#')
                pub_date = entry.get('published', '')[:16]
                if not pub_date:
                    pub_date = "Recent"
                
                news_items.append(
                    f"📰 <strong>{title}</strong><br>"
                    f"   🕒 {pub_date}<br>"
                    f'   <a href="{link}" style="color: #667eea; text-decoration: none;" target="_blank">Read More</a>'
                )
            
            if news_items:
                return f"<strong>📰 {detected_country.upper()} NEWS</strong><br><br>" + "<br><br>".join(news_items[:8])
            else:
                return f"⚠️ No news available for {detected_country} at this moment."
                
        except Exception as e:
            return f"⚠️ Error fetching news for {detected_country}: {str(e)}"
    
    # If no specific country, return global news from BBC
    try:
        feed = feedparser.parse('http://feeds.bbci.co.uk/news/rss.xml')
        
        news_items = []
        for entry in feed.entries[:10]:
            title = entry.get('title', '').strip()
            if not title:
                continue
            
            link = entry.get('link', '#')
            desc = entry.get('description', '')[:100]
            
            news_items.append(
                f"🚨 <strong>{title}</strong><br>"
                f"   📝 {desc}<br>"
                f'   <a href="{link}" style="color: #667eea;" target="_blank">Read More</a>'
            )
        
        if news_items:
            return "🚨 <strong>BREAKING NEWS (BBC)</strong><br><br>" + "<br><br>".join(news_items[:8])
            
    except Exception as e:
        return f"⚠️ Error fetching news: {str(e)}"
    
    return "⚠️ Unable to fetch news at this moment."


def fetch_breaking_news(query: str = "breaking news") -> str:
    """Fetch news based on user query, defaulting to breaking news."""
    return fetch_live_news(query)