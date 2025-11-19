import random
import requests
import time
import os
import concurrent.futures
import re
from urllib.parse import urlparse

# Default to the docker service name
TOR_PROXY = os.getenv("TOR_PROXY_URL", "socks5h://tor-proxy:9050")

def get_tor_session():
    session = requests.session()
    session.proxies = {'http':  TOR_PROXY, 'https': TOR_PROXY}
    return session

# List of 15+ User Agents for rotation
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.1 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/92.0.4515.107 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:90.0) Gecko/20100101 Firefox/90.0",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 14_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.1 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (iPad; CPU OS 14_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.1 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (Android 11; Mobile; rv:68.0) Gecko/68.0 Firefox/88.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.164 Safari/537.36 OPR/77.0.4054.277",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.114 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; WOW64; Trident/7.0; rv:11.0) like Gecko",
    "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:89.0) Gecko/20100101 Firefox/89.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/92.0.4515.131 Safari/537.36 Edg/92.0.902.67",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:91.0) Gecko/20100101 Firefox/91.0",
    "Mozilla/5.0 (Windows NT 6.1; Win64; x64; rv:88.0) Gecko/20100101 Firefox/88.0",
    "Mozilla/5.0 (X11; Fedora; Linux x86_64; rv:90.0) Gecko/20100101 Firefox/90.0"
]

SEARCH_ENGINE_ENDPOINTS = [
    "http://juhanurmihxlp77nkq76byazcldy2hlmovfu2epvl5ankdibsot4csyd.onion/search/?q={query}", # Ahmia
    "http://3bbad7fauom4d6sgppalyqddsqbf5u5p56b5k5uk2zxsy3d6ey2jobad.onion/search?q={query}", # OnionLand
    "http://darkhuntyla64h75a3re5e2l3367lqn7ltmdzpgmr6b4nbz3q2iaxrid.onion/search?q={query}", # DarkRunt
    "http://iy3544gmoeclh5de6gez2256v6pjh4omhpqdh2wpeeppjtvqmjhkfwad.onion/torgle/?query={query}", # Torgle
    "http://amnesia7u5odx5xbwtpnqk3edybgud5bmiagu75bnqx2crntw5kry7ad.onion/search?query={query}", # Amnesia
    "http://kaizerwfvp5gxu6cppibp7jhcqptavq3iqef66wbxenh6a2fklibdvid.onion/search?q={query}", # Kaizer
    "http://anima4ffe27xmakwnseih3ic2y7y3l6e7fucwk4oerdn4odf7k74tbid.onion/search?q={query}", # Anima
    "http://tornadoxn3viscgz647shlysdy7ea5zqzwda7hierekeuokh5eh5b3qd.onion/search?q={query}", # Tornado
    "http://tornetupfu7gcgidt33ftnungxzyfq2pygui5qdoyss34xbgx2qruzid.onion/search?q={query}", # TorNet
    "http://torlbmqwtudkorme6prgfpmsnile7ug2zm4u3ejpcncxuhpu4k2j4kyd.onion/index.php?a=search&q={query}", # Torland
    "http://findtorroveq5wdnipkaojfpqulxnkhblymc7aramjzajcvpptd4rjqd.onion/search?q={query}", # Find Tor
    "http://2fd6cemt4gmccflhm6imvdfvli3nf7zn6rfrwpsy7uhxrgbypvwf5fad.onion/search?query={query}", # Excavator    
    "http://oniwayzz74cv2puhsgx4dpjwieww4wdphsydqvf5q7eyz4myjvyw26ad.onion/search.php?s={query}", # Onionway
    "http://tor66sewebgixwhcqfnp5inzp5x5uohhdy3kvtnyfxc2e5mxiuh34iid.onion/search?q={query}", # Tor66
    "http://3fzh7yuupdfyjhwt3ugzqqof6ulbcl27ecev33knxe3u7goi3vfn2qqd.onion/oss/index.php?search={query}", # OSS (Onion Search Server)
]

def get_random_header():
    return {'User-Agent': random.choice(USER_AGENTS)}

def fetch_url(url):
    """Helper to fetch a single URL with error handling. Creates its own session for thread safety."""
    session = get_tor_session()
    headers = get_random_header()
    print(f"Attempting search via: {url}")
    try:
        response = session.get(url, headers=headers, timeout=45)
        if response.status_code == 200:
            if "captcha" in response.text.lower():
                print(f"Captcha detected at {url}, skipping...")
                return None
            # Ensure we actually got content
            if not response.text.strip():
                print(f"Empty response from {url}")
                return None
                
            print(f"Success! Retrieved {len(response.text)} bytes from {url}")
            return response.text
        else:
            print(f"Failed {url} with status {response.status_code}")
            return None
    except Exception as e:
        print(f"Connection error to {url}: {e}")
        return None
    finally:
        session.close()

def scrape_all_engines(query):
    """
    Scrapes all search engines in parallel and returns a list of HTML contents.
    """
    results = []
    urls = [endpoint.format(query=query) for endpoint in SEARCH_ENGINE_ENDPOINTS]
    
    print(f"Starting parallel scrape of {len(urls)} engines...")
    
    # Use ThreadPoolExecutor to run requests in parallel
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        # Create a future for each URL
        future_to_url = {executor.submit(fetch_url, url): url for url in urls}
        
        for future in concurrent.futures.as_completed(future_to_url):
            url = future_to_url[future]
            try:
                data = future.result()
                if data:
                    results.append(data)
            except Exception as e:
                print(f"Exception fetching {url}: {e}")
    
    print(f"Parallel scrape finished. Collected {len(results)} results.")
    return results

def extract_onion_links(html_content):
    """
    Extracts all .onion URLs from the HTML content.
    """
    if not html_content:
        return []
    
    # Regex for V2 and V3 onion addresses
    onion_pattern = re.compile(r'(https?://[a-z2-7]{16,56}\.onion(?:/[^\s"\'<>]*)?)')
    
    links = onion_pattern.findall(html_content)
    
    # Clean and deduplicate
    unique_links = set()
    for link in links:
        # Basic cleanup
        link = link.rstrip('.,)>]')
        unique_links.add(link)
        
    return list(unique_links)

def filter_search_engine_links(links):
    """
    Removes links that belong to the search engines themselves to avoid loops/garbage.
    """
    search_domains = set()
    for endpoint in SEARCH_ENGINE_ENDPOINTS:
        try:
            domain = urlparse(endpoint).netloc
            search_domains.add(domain)
        except:
            pass
            
    filtered = []
    for link in links:
        try:
            domain = urlparse(link).netloc
            if domain not in search_domains:
                filtered.append(link)
        except:
            pass
            
    return filtered
