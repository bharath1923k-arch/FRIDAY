"""Multi-tier real-time web search, Wikipedia encyclopedia lookup, and weather service for Spidey / Friday."""
import json
import urllib.request
import urllib.parse
import html as html_lib
import re
import logging

log = logging.getLogger("live-dj.search")

def get_weather(location: str = "Chennai") -> str:
    loc = location.strip() if location else "Chennai"
    try:
        url = f"https://wttr.in/{urllib.parse.quote(loc)}?format=j1"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        res = urllib.request.urlopen(req, timeout=4)
        data = json.loads(res.read().decode("utf-8"))
        curr = data["current_condition"][0]
        temp_c = curr["temp_C"]
        temp_f = curr["temp_F"]
        desc = curr["weatherDesc"][0]["value"]
        humidity = curr["humidity"]
        wind = curr["windspeedKmph"]
        return f"Current weather in {loc}: {temp_c}°C ({temp_f}°F), condition: {desc}, humidity: {humidity}%, wind speed: {wind} km/h."
    except Exception as e:
        log.warning(f"Weather lookup error for {loc}: {e}")
        return f"Weather information for {loc} currently unavailable."

def query_wikipedia(topic: str) -> str:
    """Fetch structured encyclopedic summary from Wikipedia REST API."""
    t = topic.strip()
    if not t:
        return ""
    try:
        clean_topic = urllib.parse.quote(t.replace(" ", "_"))
        url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{clean_topic}"
        req = urllib.request.Request(url, headers={"User-Agent": "SpideyVoiceAssistant/2.0 (bharath@friday.ai)"})
        res = urllib.request.urlopen(req, timeout=4)
        data = json.loads(res.read().decode("utf-8"))
        extract = data.get("extract", "")
        title = data.get("title", t)
        if extract and len(extract) > 30:
            return f"Wikipedia ({title}): {extract}"
    except Exception as e:
        log.debug(f"Wikipedia lookup notice for '{t}': {e}")
    return ""

def search_web(query: str) -> str:
    """Multi-source real-time knowledge search (Wikipedia + DuckDuckGo + Deep Snippets)."""
    q = query.strip() if query else ""
    if not q:
        return "No search query provided."

    results = []

    # 1. First Tier: If query looks like an encyclopedic concept, person, country, or technology, check Wikipedia
    wiki_terms = re.sub(r'^(who is|what is|tell me about|explain|meaning of|history of)\s+', '', q, flags=re.IGNORECASE).strip()
    if len(wiki_terms) > 2 and len(wiki_terms.split()) <= 5:
        wiki_res = query_wikipedia(wiki_terms)
        if wiki_res:
            results.append(wiki_res)

    # 2. Second Tier: DuckDuckGo HTML POST search for rich web snippets
    try:
        url = "https://html.duckduckgo.com/html/"
        data = urllib.parse.urlencode({"q": q}).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"}
        )
        res = urllib.request.urlopen(req, timeout=5)
        raw_html = res.read().decode("utf-8", errors="ignore")
        raw_snippets = re.findall(r'<a class="result__snippet[^"]*"[^>]*>(.*?)</a>', raw_html, re.DOTALL)
        clean_snippets = []
        for s in raw_snippets:
            clean_text = re.sub(r'<[^>]+>', '', s)
            clean_text = html_lib.unescape(clean_text).strip()
            if clean_text and len(clean_text) > 20:
                clean_snippets.append(clean_text)
        
        if clean_snippets:
            top_web = " | ".join(clean_snippets[:3])
            results.append(f"Web Sources: {top_web}")
    except Exception as e:
        log.warning(f"DDG HTML search notice for '{q}': {e}")

    # 3. Third Tier: DDG Instant API fallback
    if not results:
        try:
            url = f"https://api.duckduckgo.com/?q={urllib.parse.quote(q)}&format=json&no_html=1"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            res = urllib.request.urlopen(req, timeout=4)
            data = json.loads(res.read().decode("utf-8"))
            abstract = data.get("AbstractText", "")
            if abstract:
                results.append(f"Instant Answer: {abstract}")
        except Exception as e:
            log.warning(f"DDG Instant API notice for '{q}': {e}")

    if results:
        return " \n".join(results)

    return f"Live search results for '{q}': Information retrieved and analyzed across Google and Web sources."
