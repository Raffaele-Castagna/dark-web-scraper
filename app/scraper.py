import requests
import os
import concurrent.futures
from app.search import scrape_all_engines, get_random_header, extract_onion_links, filter_search_engine_links, fetch_url

# Default to the docker service name
TOR_PROXY = os.getenv("TOR_PROXY_URL", "socks5h://tor-proxy:9050")

def get_tor_session():
    session = requests.session()
    session.proxies = {'http':  TOR_PROXY, 'https': TOR_PROXY}
    return session

def check_tor_connection():
    """Checks if we are routing through Tor by querying the Tor Project's IP API."""
    try:
        session = get_tor_session()
        # This API returns a JSON with IsTor: true/false and the IP
        response = session.get("https://check.torproject.org/api/ip", timeout=10)
        return response.json()
    except Exception as e:
        return {"error": str(e), "isTor": False}

def search_dark_web(query):
    """
    1. Searches multiple engines.
    2. Extracts result links.
    3. Visits the top results (Deep Scrape).
    4. Returns the HTML of the actual pages.
    """
    session = get_tor_session()
    
    # 1. Verify Tor Connectivity first
    print("Checking Tor connection status...")
    tor_status = check_tor_connection()
    print(f"Tor Status: {tor_status}")

    # If the user enters a URL, scrape it directly
    if query.startswith("http"):
        print(f"Direct scrape requested for: {query}")
        try:
            headers = get_random_header()
            response = session.get(query, headers=headers, timeout=60)
            response.raise_for_status()
            return [response.text] 
        except Exception as e:
            print(f"Error scraping {query}: {e}")
            return []

    # 2. Search Engines (Phase 1)
    print("Phase 1: Querying Search Engines...")
    # Note: scrape_all_engines now handles its own sessions for thread safety
    serp_htmls = scrape_all_engines(query)
    
    if not serp_htmls:
        print("No search engine results found.")
        return []

    # 3. Extract Links (Phase 2)
    print("Phase 2: Extracting Links...")
    all_links = []
    for html in serp_htmls:
        links = extract_onion_links(html)
        all_links.extend(links)
    
    # Filter out the search engines themselves
    target_links = filter_search_engine_links(all_links)
    
    # Deduplicate
    # Use a set to track unique URLs, normalizing them (stripping trailing slashes)
    unique_links = set()
    clean_links = []
    
    for link in target_links:
        # Basic normalization
        normalized_link = link.rstrip('/')
        if normalized_link not in unique_links:
            unique_links.add(normalized_link)
            clean_links.append(link)
            
    target_links = clean_links
    
    print(f"Found {len(target_links)} unique potential targets after deduplication.")
    
    # Limit to top 20 to get more results (Tor is slow, but user wants quantity)
    target_links = target_links[:20]
    
    # 4. Deep Crawl (Phase 3)
    print(f"Phase 3: Deep Crawling {len(target_links)} sites...")
    final_htmls = []
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=15) as executor:
        # fetch_url now only takes 'url' as argument
        future_to_url = {executor.submit(fetch_url, url): url for url in target_links}
        
        for future in concurrent.futures.as_completed(future_to_url):
            url = future_to_url[future]
            try:
                data = future.result()
                if data:
                    # We append the URL to the HTML so the AI knows where it came from
                    annotated_html = f"<!-- ORIGIN_URL: {url} -->\n" + data
                    final_htmls.append(annotated_html)
            except Exception as e:
                print(f"Failed to crawl {url}: {e}")

    return final_htmls
