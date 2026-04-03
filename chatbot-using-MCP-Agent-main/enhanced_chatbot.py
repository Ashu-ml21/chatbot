# enhanced_chatbot.py
import requests
import base64
import io
import re
import json
import time
import random
from PIL import Image, ImageEnhance, ImageOps
import pytesseract
from datetime import datetime
from bs4 import BeautifulSoup
from urllib.parse import urlparse, quote_plus
import trafilatura

# Import our custom modules
from email_agent import EmailAgent
from langchain_memory import LangChainConversationMemory
from pdf_processor import PDFProcessor
from mcp_tools import MCPClient
from live_news import fetch_live_news, fetch_breaking_news, fetch_newsapi_country_news

class EnhancedChatbot:
    def __init__(self):
        self.ollama_url = "http://localhost:11434/api/generate"
        
        # OPTIMIZED FOR GRANITE3.2-VISION with fallbacks
        self.multimodal_models = [
            "granite3.2-vision:latest",  # Primary model
            "granite3.2-vision",         # Alternate name
            "granite-vision",            # Fallback
            "llava:1.6-3b",              # Fast backup
            "llava:1.5-3b",              # Reliable backup
            "bakllava:1-7b",             # Quality backup
            "llava:7b"                    # Last resort
        ]
        
        self.text_models = [
            "granite3.2:latest",         # Text version for consistency
            "granite3.2",                # Alternate
            "gemma2:2b",                  # Fast fallback
            "llama2:7b",                   # Reliable fallback
            "mistral:7b",                   # Quality fallback
            "phi:2.7b"                      # Very fast
        ]
        
        self.available_models = self.get_available_models()
        self.ocr_available = self.check_ocr_availability()
        
        # Initialize components
        self.mcp_client = MCPClient()
        self.memory = LangChainConversationMemory()
        self.email_agent = EmailAgent()
        self.pdf_processor = PDFProcessor()
        
        # Web browser settings
        self.user_agent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': self.user_agent})
        
        # Store current PDF data for email attachments
        self.current_pdf_data = None
        
        # Enhanced initialization message
        print("=== Enhanced Chatbot Initialized ===")
        print("Optimized for Granite3.2-Vision")
        print("Available Features:")
        print(f"  Text AI Models: {len(self.available_models)} available")
        print(f"  Multimodal AI: {'Available' if self.get_multimodal_model() else 'Not Available'}")
        print(f"  OCR Text Extraction: {'Available' if self.ocr_available else 'Not Available'}")
        print(f"  PDF Processing: Available")
        print(f"  Live News: Available")
        print(f"  Email Services: Available")
        print(f"  Web Browser: Available")
        print(f"  Web Search: Available")
        print(f"  Memory Management: Available")
        print(f"  Code Generation: Available")
        print(f"  Tool Detection: Available")
        
        if not self.ocr_available:
            print("WARNING: OCR is not available. Install Tesseract for text extraction from images.")
        
        multimodal_model = self.get_multimodal_model()
        if multimodal_model:
            print(f"Primary Vision Model: {multimodal_model}")
        else:
            print("Granite3.2-Vision not available. Install with: ollama pull granite3.2-vision:latest")

    # [All your existing methods remain here until detect_tool_usage]

    def detect_web_request(self, message):
        """Detect if user wants to browse the web or search."""
        if not message:
            return False
            
        message_lower = message.lower()
        
        # URL detection
        url_pattern = r'https?://[^\s]+|www\.[^\s]+|[a-zA-Z0-9-]+\.(com|org|net|io|gov|edu|co|uk|in)/?[^\s]*'
        has_url = re.search(url_pattern, message) is not None
        
        # Web search keywords
        web_keywords = [
            'search for', 'search the web', 'look up', 'find online',
            'google', 'search internet', 'browse', 'website', 'webpage',
            'what does the internet say', 'check online', 'find on the web',
            'search on the internet', 'online search', 'web search',
            'can you search', 'search about', 'find information about',
            'tell me about from the web', 'search and tell me'
        ]
        
        # General knowledge that might need web search
        knowledge_patterns = [
            r'who is (?!the|a|an)',
            r'what is (?!the|a|an|your|my)',
            r'when did',
            r'where is',
            r'latest (news|updates) about',
            r'recent developments in',
            r'current (price|rate|status) of'
        ]
        
        has_web_keyword = any(keyword in message_lower for keyword in web_keywords)
        has_knowledge_pattern = any(re.search(pattern, message_lower) for pattern in knowledge_patterns)
        
        return has_url or has_web_keyword or has_knowledge_pattern

    def extract_url_from_message(self, message):
        """Extract URL from message if present."""
        url_pattern = r'https?://[^\s]+|www\.[^\s]+'
        match = re.search(url_pattern, message)
        if match:
            url = match.group(0)
            if not url.startswith('http'):
                url = 'http://' + url
            return url
        return None

    def extract_search_query(self, message):
        """Extract search query from message."""
        # Remove common search phrases
        search_phrases = [
            r'search for',
            r'search the web for',
            r'look up',
            r'google',
            r'find online',
            r'search on the internet',
            r'search about',
            r'find information about',
            r'tell me about from the web',
            r'search and tell me about'
        ]
        
        query = message
        for phrase in search_phrases:
            query = re.sub(phrase, '', query, flags=re.IGNORECASE)
        
        # Clean up
        query = re.sub(r'[^\w\s]', '', query)
        query = query.strip()
        
        return query if query else message

    def browse_webpage(self, url):
        """Fetch and extract content from a webpage."""
        try:
            print(f"Browsing webpage: {url}")
            
            # Validate URL
            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url
            
            # Fetch webpage
            response = self.session.get(url, timeout=15)
            response.raise_for_status()
            
            # Try trafilatura for better extraction
            downloaded = trafilatura.fetch_url(url)
            if downloaded:
                text = trafilatura.extract(downloaded, include_comments=False, include_tables=True)
                if text:
                    return text[:5000]  # Limit to 5000 chars
            
            # Fallback to BeautifulSoup
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style", "nav", "footer", "header"]):
                script.decompose()
            
            # Get text
            text = soup.get_text()
            
            # Clean up text
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = ' '.join(chunk for chunk in chunks if chunk)
            
            # Limit length
            text = text[:5000]
            
            # Get title
            title = soup.title.string if soup.title else "No title"
            
            return f"Webpage: {title}\nURL: {url}\n\nContent:\n{text}"
            
        except requests.Timeout:
            return f"ERROR: Timeout while trying to access {url}"
        except requests.RequestException as e:
            return f"ERROR: Failed to fetch webpage - {str(e)}"
        except Exception as e:
            return f"ERROR: Unexpected error while browsing - {str(e)}"

    def search_web(self, query):
    """Perform a web search using a search engine."""
    try:
        print(f"Searching web for: {query}")
        
        # Use DuckDuckGo HTML interface (no API key needed)
        search_url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"
        
        response = self.session.get(search_url, timeout=15)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Extract search results
        results = []
        
        # Find result links (DuckDuckGo structure)
        for result in soup.find_all('a', class_='result__a')[:5]:  # Top 5 results
            title = result.get_text()
            link = result.get('href')
            
            # Clean up link
            if link and '//' in link:
                link = link.split('//')[1].split('/')[0]
            
            # Get snippet
            snippet_elem = result.find_next('a', class_='result__snippet')
            snippet = snippet_elem.get_text() if snippet_elem else "No description available"
            
            results.append({
                'title': title,
                'link': link,
                'snippet': snippet
            })
        
        if not results:
            return f"SEARCH RESULTS FOR: '{query}'\n\nNo results found. Try a different search term."
        
        # Format results
        formatted_results = f"SEARCH RESULTS FOR: '{query}'\n\n"
        for i, result in enumerate(results, 1):
            formatted_results += f"{i}. {result['title']}\n"
            formatted_results += f"   URL: {result['link']}\n"
            formatted_results += f"   {result['snippet']}\n\n"
        
        formatted_results += "To browse any of these websites in detail, just ask me to 'visit' or 'open' the URL."
        
        return formatted_results
        
    except Exception as e:
        return f"SEARCH ERROR\n\nUnable to perform web search: {str(e)}\n\nPlease try again later or use a specific URL."

    def summarize_web_content(self, content, query=""):
        """Summarize web content using AI."""
        model = self.get_text_model()
        if not model:
            return content
        
        prompt = f"""
        Please provide a comprehensive summary of the following web content.
        
        {f"Search Query: {query}" if query else ""}
        
        Web Content:
        {content[:2000]}
        
        Please provide:
        1. MAIN TOPICS: What is this content about?
        2. KEY INFORMATION: Important facts, data, or points
        3. SUMMARY: A concise overview in 3-4 sentences
        4. RELEVANCE: How this relates to the user's query (if applicable)
        
        Summary:
        """
        
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "num_predict": 500,
                "temperature": 0.5,
            }
        }
        
        try:
            resp = requests.post(self.ollama_url, json=payload, timeout=30)
            if resp.status_code == 200:
                parsed = resp.json()
                summary = self._parse_ollama_response_text(parsed)
                return f"WEB CONTENT SUMMARY\n\n{summary}\n\n---\nFull content available if needed."
            else:
                return content
        except Exception:
            return content

    # Update detect_tool_usage method to include web browsing
    def detect_tool_usage(self, message):
        """Simplified and more reliable tool detection - ENHANCED WITH WEB BROWSING."""
        if not message:
            return None
            
        message_lower = message.lower().strip()
        
        # Priority-based detection
        if self.detect_email_request(message):
            return 'email'
        
        if self.detect_pdf_request(message):
            return 'pdf_analysis'
        
        # OCR DETECTION - HIGH PRIORITY for images
        if self.detect_ocr_request(message):
            return 'ocr'
        
        # NEWS DETECTION - HIGH PRIORITY
        if self.detect_news_request(message):
            return 'news_search'
        
        # WEB BROWSING DETECTION - NEW
        if self.detect_web_request(message):
            return 'web_browser'
        
        # WEATHER - with more comprehensive patterns
        weather_keywords = [
            'weather', 'temperature', 'forecast', 'humid', 'wind', 
            'degrees', 'celsius', 'fahrenheit'
        ]
        
        weather_phrases = [
            'what is the weather', "what's the weather", 'current weather',
            'how is the weather', 'weather like', 'weather in', 'weather at',
            'temperature in', 'temperature at', 'how hot', 'how cold'
        ]
        
        has_weather_keyword = any(keyword in message_lower for keyword in weather_keywords)
        has_weather_phrase = any(phrase in message_lower for phrase in weather_phrases)
        
        if has_weather_keyword or has_weather_phrase:
            return 'weather'
        
        # CALCULATOR - only clear math
        math_patterns = [
            r'^\d+[\+\-\*\/]\d+$',
            r'calculate\s+[-\d\.\s\+\-\*\/\(\)]+',
            r'compute\s+[-\d\.\s\+\-\*\/\(\)]+', 
            r'what is\s+[-\d\.\s\+\-\*\/\(\)]+',
            r'^\d+(?:\.\d+)?\s*[\+\-\*\/]\s*\d+(?:\.\d+)?$'
        ]
        
        # Additional check: if message contains ONLY numbers and operators
        math_only_pattern = r'^[\d\+\-\*\/\(\)\.\s]+$'
        has_clear_math = any(re.search(pattern, message_lower) for pattern in math_patterns)
        is_math_only = re.match(math_only_pattern, message_lower.replace(' ', ''))
        
        if has_clear_math or is_math_only:
            return 'calculator'
        
        # TIME
        time_keywords = ['time', 'current time', 'what time', 'time now', 'time in']
        if any(keyword in message_lower for keyword in time_keywords):
            return 'time'
        
        # UNIT CONVERSION
        unit_keywords = ['convert', 'kilograms to', 'miles to', 'celsius to', 'pounds to', 'km to']
        if any(keyword in message_lower for keyword in unit_keywords):
            return 'unit_converter'
            
        return None

    # Update extract_tool_parameters method
    def extract_tool_parameters(self, tool_name, message):
        """Extract parameters for different tools - ENHANCED WITH WEB BROWSING."""
        message_lower = message.lower()
        
        if tool_name == 'weather':
            # Extract location from weather queries
            location_patterns = [
                r'weather (?:in|for|at) (.+?)(?:\?|$)',
                r'temperature (?:in|for|at) (.+?)(?:\?|$)',
                r'forecast (?:in|for|at) (.+?)(?:\?|$)',
                r'weather (.+?)$'
            ]
            
            for pattern in location_patterns:
                location_match = re.search(pattern, message_lower)
                if location_match:
                    location = location_match.group(1).strip()
                    # Clean up the location
                    location = re.sub(r'[^\w\s]', '', location)  # Remove punctuation
                    if location and len(location) > 1:
                        return {'location': location.title()}
            
            # Default location if none found
            return {'location': 'New Delhi'}
        
        elif tool_name == 'news_search':
            # Enhanced news query extraction
            country_map = {
                'india': ['india', 'indian'],
                'usa': ['usa', 'us', 'united states', 'america'],
                'uk': ['uk', 'united kingdom', 'britain'],
                'canada': ['canada', 'canadian'],
                'australia': ['australia'],
                'germany': ['germany'],
                'france': ['france'],
                'japan': ['japan']
            }
            
            # Detect specific country
            detected_country = None
            for country, keywords in country_map.items():
                if any(keyword in message_lower for keyword in keywords):
                    detected_country = country
                    break
            
            if detected_country:
                return {'query': detected_country, 'country': detected_country}
            elif 'breaking' in message_lower:
                return {'query': 'breaking news', 'country': 'global'}
            elif 'world' in message_lower or 'international' in message_lower:
                return {'query': 'world news', 'country': 'global'}
            else:
                return {'query': 'latest news', 'country': 'india'}  # Default to India news
        
        elif tool_name == 'web_browser':
            # Check if message contains a URL
            url = self.extract_url_from_message(message)
            if url:
                return {'url': url, 'type': 'url'}
            else:
                # Extract search query
                query = self.extract_search_query(message)
                return {'query': query, 'type': 'search'}
        
        elif tool_name == 'calculator':
            # Extract math expression
            math_match = re.search(r'([-+\d\.\(\)\s\*\/]+)', message)
            if math_match:
                return {'expression': math_match.group(1).strip()}
            return {'expression': message}
        
        elif tool_name == 'time':
            # Extract location for time
            location_match = re.search(r'time in (.+?)(?:\?|$)', message_lower)
            if location_match:
                return {'location': location_match.group(1).title()}
            return {'location': 'local'}
        
        elif tool_name == 'unit_converter':
            # Basic unit conversion parameters (placeholder; can be improved)
            return {'value': '1', 'from_unit': 'celsius', 'to_unit': 'fahrenheit'}
        
        elif tool_name == 'ocr':
            # OCR-specific parameters
            return {'language': 'eng', 'enhance': True}
        
        return {}

    # Add new method to handle web browsing
    def handle_web_request(self, parameters):
        """Handle web browsing and search requests."""
        try:
            request_type = parameters.get('type', 'search')
            
            if request_type == 'url':
                url = parameters.get('url')
                if not url:
                    return "WEB BROWSER\n\nNo URL provided. Please include a valid URL."
                
                # Browse specific URL
                content = self.browse_webpage(url)
                
                # Summarize if content is long
                if len(content) > 1000:
                    content = self.summarize_web_content(content, f"Content from {url}")
                
                return f"WEB BROWSER\n\n{content}"
            
            else:  # search
                query = parameters.get('query', '')
                if not query:
                    return "WEB SEARCH\n\nWhat would you like me to search for?"
                
                # Perform web search
                search_results = self.search_web(query)
                
                # Check if user wants to browse a specific result
                if 'visit' in query.lower() or 'open' in query.lower():
                    url = self.extract_url_from_message(query)
                    if url:
                        content = self.browse_webpage(url)
                        return f"WEB BROWSER\n\n{content}"
                
                return search_results
                
        except Exception as e:
            return f"WEB SERVICE ERROR\n\nUnable to process web request: {str(e)}\n\nPlease try again later."

    # Update create_contextual_response method
    def create_contextual_response(self, user_message, tool_name, tool_result):
        """Create contextual responses for tools."""
        contextual_responses = {
            'weather': f"WEATHER INFORMATION\n\n{tool_result}",
            'news_search': f"LIVE NEWS UPDATE\n\n{tool_result}",
            'web_browser': tool_result,  # Already formatted
            'calculator': f"CALCULATION RESULT\n\n{tool_result}",
            'time': f"CURRENT TIME\n\n{tool_result}",
            'unit_converter': f"UNIT CONVERSION\n\n{tool_result}",
            'ocr': f"OCR TEXT EXTRACTION\n\n{tool_result}"
        }
        
        return contextual_responses.get(tool_name, tool_result)

    # Update _get_welcome_message method
    def _get_welcome_message(self):
        """Get comprehensive welcome message."""
        multimodal_model = self.get_multimodal_model()
        vision_status = "Available" if multimodal_model else "Not Available"
        ocr_status = "Available" if self.ocr_available else "Not Available"
        
        return f"""AI ASSISTANT - Enhanced with Full Image Support & Web Browsing

I'm designed to provide you with comprehensive responses and advanced file processing:

VISION CAPABILITIES:
- Advanced image understanding using {multimodal_model if multimodal_model else 'vision models'}
- Detailed visual descriptions and object recognition
- Context-aware image interpretation
- Professional image analysis
- Status: {vision_status}

OCR TEXT EXTRACTION:
- Extract text from images, screenshots, and documents
- Read text from photos of documents, signs, or books
- Convert image text to editable format
- Support for multiple languages
- Status: {ocr_status}

DOCUMENT PROCESSING:
- PDF analysis and summarization
- Document structure recognition
- Key points extraction

WEB BROWSING & SEARCH:
- Browse any website by URL
- Search the web for information
- Get summaries of web content
- Find real-time information online

REAL-TIME TOOLS:
- Weather forecasts for any location
- Mathematical calculations
- Time zone information
- Unit conversions

Just ask me anything, upload an image/PDF, or ask me to search the web! I'll provide thorough, well-structured analysis.

Example web commands:
- "Search for latest AI developments"
- "Visit https://example.com"
- "What does the internet say about climate change?"
- "Find information about Python programming"

What would you like to explore today?"""

# [All your remaining existing methods remain the same]