import os
from bs4 import BeautifulSoup
import openai
import google.generativeai as genai
import json

def summarize_results(html_contents, query, model="openai"):
    """
    Parses a LIST of HTML content strings and uses OpenAI/Gemini/Fallback to summarize findings.
    Deduplicates results based on URL.
    """
    openai_key = os.getenv("OPENAI_API_KEY")
    google_key = os.getenv("GOOGLE_API_KEY")
    
    all_processed_data = []
    seen_urls = set()

    # Ensure input is a list
    if not isinstance(html_contents, list):
        html_contents = [html_contents] if html_contents else []

    for html_content in html_contents:
        if not html_content:
            continue

        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Flag to check if AI successfully processed this specific page
        ai_processed_this_page = False

        # Extract URL from the annotation we added in scraper.py
        origin_url = "Unknown"
        if "<!-- ORIGIN_URL:" in html_content[:100]:
            try:
                origin_url = html_content.split("<!-- ORIGIN_URL:")[1].split("-->")[0].strip()
            except:
                pass

        page_text = soup.get_text(strip=True)[:4000]
        
        prompt = f"""
        ACT AS AN ELITE DARK WEB OSINT ANALYST.
        Your task is to analyze the following raw HTML text from a dark web site found during a search for "{query}".
        The page URL is: {origin_url}

        GOAL: Extract actionable intelligence that STRICTLY MATCHES the user's query: "{query}".

        STRICT FILTERING RULES:
        1. ONLY return items that are explicitly related to "{query}".
        2. If the user asks for "German RDP", DO NOT return "USA RDP" or generic "RDP" listings unless they mention Germany.
        3. If the user asks for "Citrix", DO NOT return generic "VPN" listings.
        4. If the page is a generic marketplace homepage with no specific listings matching "{query}", return an empty array [].
        5. DO NOT summarize the website itself (e.g. "This is a marketplace for drugs"). We only want specific listings matching the query.

        INSTRUCTIONS:
        1. Identify every distinct relevant item/listing/post on the page that matches "{query}".
        2. For "RDP" or "Credentials", look for details like "Admin Access", "Country", "Price", "Source".
        3. Ignore navigation menus, footers, and generic site text.

        OUTPUT FORMAT:
        Return a JSON array of objects. Each object must have:
        - "vendor": The alias of the seller or the name of the marketplace/forum.
        - "item": A concise, descriptive title of the finding (e.g., "RDP Access - USA - Admin").
        - "price": The price if available (e.g., "$10", "0.002 BTC"), else "N/A".
        - "origin": The type of source (e.g., "Marketplace", "Hacking Forum", "Pastebin").
        - "risk_score": "High" for leaks/access/weapons, "Medium" for drugs/tools, "Low" for info.
        - "summary": A detailed 1-2 sentence intelligence summary of what is being offered.
        - "url": The URL provided above ({origin_url}).

        If the page contains NO relevant intelligence matching "{query}" (just login page, captcha, empty, or unrelated listings), return [].

        RAW CONTENT:
        {page_text}
        """

        # --- AI Integration ---
        try:
            if model == "gemini" and google_key:
                genai.configure(api_key=google_key)
                # Use gemini-2.0-flash as confirmed by the logs
                gemini_model = genai.GenerativeModel('gemini-2.0-flash')
                # Gemini needs a slightly different prompt structure sometimes, but this should work
                # We append specific instruction for JSON
                gemini_prompt = prompt + "\n\nIMPORTANT: Return ONLY the JSON array. No markdown formatting."
                
                # Disable safety settings to allow processing of dark web content (OSINT context)
                safety_settings = [
                    {
                        "category": "HARM_CATEGORY_HARASSMENT",
                        "threshold": "BLOCK_NONE"
                    },
                    {
                        "category": "HARM_CATEGORY_HATE_SPEECH",
                        "threshold": "BLOCK_NONE"
                    },
                    {
                        "category": "HARM_CATEGORY_SEXUALLY_EXPLICIT",
                        "threshold": "BLOCK_NONE"
                    },
                    {
                        "category": "HARM_CATEGORY_DANGEROUS_CONTENT",
                        "threshold": "BLOCK_NONE"
                    },
                ]
                
                response = gemini_model.generate_content(gemini_prompt, safety_settings=safety_settings)
                
                try:
                    content = response.text
                except ValueError:
                    # If response.text fails (e.g. finish_reason is SAFETY or OTHER), fallback
                    print(f"Gemini blocked content (Finish Reason: {response.prompt_feedback}). Falling back to manual.")
                    content = ""
                    ai_processed_this_page = False # Trigger fallback
                
                # Clean up markdown if Gemini adds it
                if "```json" in content:
                    content = content.split("```json")[1].split("```")[0]
                elif "```" in content:
                    content = content.split("```")[1].split("```")[0]
                
                items = json.loads(content)
                
                for item in items:
                    unique_key = f"{item.get('url')}-{item.get('item')}"
                    if unique_key in seen_urls: continue
                    seen_urls.add(unique_key)
                    all_processed_data.append(item)
                
                if items: ai_processed_this_page = True

            elif model == "openai" and openai_key:
                openai.api_key = openai_key
                response = openai.ChatCompletion.create(
                    model="gpt-3.5-turbo",
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.3
                )
                content = response.choices[0].message.content
                items = json.loads(content)
                
                for item in items:
                    unique_key = f"{item.get('url')}-{item.get('item')}"
                    if unique_key in seen_urls: continue
                    seen_urls.add(unique_key)
                    all_processed_data.append(item)
                
                if items: ai_processed_this_page = True
            
            else:
                print(f"Model {model} selected but key missing or invalid.")

        except Exception as e:
            print(f"AI Processing failed ({model}): {e}. Falling back to manual.")
            if model == "gemini" and google_key:
                try:
                    print("Available Gemini Models:")
                    for m in genai.list_models():
                        if 'generateContent' in m.supported_generation_methods:
                            print(f" - {m.name}")
                except:
                    pass

        # --- Fallback / Manual Parsing (Smart Filter) ---
        # Only run fallback if AI didn't produce results for this page
        if not ai_processed_this_page:
             # 1. Check for relevance (Keyword Matching)
             text_content = soup.get_text(" ", strip=True)
             
             # specific logic: if query is "rdp german", we need both "rdp" and "german" (or close enough)
             is_relevant = query.lower() in text_content.lower()
             
             if not is_relevant:
                 # Double check title
                 title = soup.title.string if soup.title else ""
                 if query.lower() in title.lower():
                     is_relevant = True

             if not is_relevant:
                 continue # SKIP this page, it doesn't match the query

             # 2. Extract a relevant snippet
             summary_text = "Relevant content found."
             try:
                 idx = text_content.lower().find(query.lower())
                 if idx != -1:
                     start = max(0, idx - 50)
                     end = min(len(text_content), idx + 150)
                     summary_text = "..." + text_content[start:end] + "..."
                 else:
                     summary_text = text_content[:200] + "..."
             except:
                 pass

             # 3. Add to results
             title = soup.title.string if soup.title else "Unknown Page"
             
             if origin_url != "Unknown":
                url = origin_url
             elif query.startswith("http"):
                url = query
             else:
                url = "N/A"
            
             if url != "N/A" and url in seen_urls:
                continue
             if url != "N/A":
                seen_urls.add(url)

             all_processed_data.append({
                "vendor": "Detected via Keywords",
                "item": title,
                "price": "Check Site",
                "origin": "Dark Web (Local Filter)",
                "risk_score": "Medium",
                "summary": f"MATCH: {summary_text}",
                "url": url
             })

    # If after all that we still have nothing, return the mock data
    if not all_processed_data:
         all_processed_data.append({
            "vendor": "System",
            "item": f"No relevant results found for {query}",
            "price": "N/A",
            "origin": "System",
            "risk_score": "Low",
            "summary": "Try a broader search term or wait a few minutes.",
            "url": "#"
        })

    return all_processed_data
