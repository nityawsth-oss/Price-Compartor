import sys, time, json, re, urllib.parse, urllib.request, html
from datetime import datetime

# ── Optional dependency checks ─────────────────────────────────────────────────
try:
    import requests as _req
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False

try:
    from bs4 import BeautifulSoup
    HAS_BS4 = True
except ImportError:
    HAS_BS4 = False

# ── ANSI Colors ────────────────────────────────────────────────────────────────
class C:
    RST = "\033[0m"; BOLD = "\033[1m"; DIM = "\033[2m"
    RED = "\033[91m"; GRN = "\033[92m"; YLW = "\033[93m"
    BLU = "\033[94m"; MAG = "\033[95m"; CYN = "\033[96m"; WHT = "\033[97m"

if not (hasattr(sys.stdout, "isatty") and sys.stdout.isatty()):
    for a in [x for x in vars(C) if not x.startswith("_")]:
        setattr(C, a, "")

# ── Demo / fallback price database ────────────────────────────────────────────
# Used when live scraping is unavailable (e.g. sandboxed environments)
DEMO_DB = {
    "iphone": [
        {"site":"Amazon.in",  "badge":"📦","name":"Apple iPhone 15 (128GB) – Black",       "price":"₹79,900",  "url":"https://www.amazon.in/s?k=iphone+15"},
        {"site":"Flipkart",   "badge":"🏪","name":"Apple iPhone 15 128 GB Black",           "price":"₹78,999",  "url":"https://www.flipkart.com/search?q=iphone+15"},
        {"site":"Croma",      "badge":"🛒","name":"Apple iPhone 15 – 128GB Black",          "price":"₹79,990",  "url":"https://www.croma.com/searchB?q=iphone+15"},
        {"site":"Reliance Digital","badge":"📱","name":"iPhone 15 128GB Black",             "price":"₹79,900",  "url":"https://www.reliancedigital.in/search?q=iphone+15"},
        {"site":"eBay",       "badge":"🌐","name":"Apple iPhone 15 128GB Unlocked",         "price":"$749.00",  "url":"https://www.ebay.com/sch/i.html?_nkw=iphone+15"},
    ],
    "samsung": [
        {"site":"Amazon.in",  "badge":"📦","name":"Samsung Galaxy S24 (256GB) Phantom Black","price":"₹74,999", "url":"https://www.amazon.in/s?k=samsung+s24"},
        {"site":"Flipkart",   "badge":"🏪","name":"Samsung Galaxy S24 5G (256 GB) Black",   "price":"₹72,999",  "url":"https://www.flipkart.com/search?q=samsung+s24"},
        {"site":"Samsung Shop","badge":"🔵","name":"Galaxy S24 256GB Phantom Black",         "price":"₹74,999",  "url":"https://www.samsung.com/in/smartphones/"},
        {"site":"Croma",      "badge":"🛒","name":"Samsung Galaxy S24 – 256GB",             "price":"₹73,490",  "url":"https://www.croma.com/searchB?q=samsung+s24"},
        {"site":"eBay",       "badge":"🌐","name":"Samsung Galaxy S24 256GB Unlocked",      "price":"$699.00",  "url":"https://www.ebay.com/sch/i.html?_nkw=samsung+s24"},
    ],
    "laptop": [
        {"site":"Amazon.in",  "badge":"📦","name":"Dell Inspiron 15 (i5/16GB/512GB SSD)",  "price":"₹62,990",  "url":"https://www.amazon.in/s?k=dell+laptop"},
        {"site":"Flipkart",   "badge":"🏪","name":"HP Laptop 15s (i5-1335U/16GB/512GB)",   "price":"₹59,990",  "url":"https://www.flipkart.com/search?q=laptop"},
        {"site":"Croma",      "badge":"🛒","name":"Lenovo IdeaPad Slim 3 i5 16GB 512GB",   "price":"₹61,490",  "url":"https://www.croma.com/searchB?q=laptop"},
        {"site":"Reliance Digital","badge":"📱","name":"Asus VivoBook 15 i5 16GB 512GB",   "price":"₹60,990",  "url":"https://www.reliancedigital.in/search?q=laptop"},
        {"site":"Walmart",    "badge":"🏬","name":"HP 15.6\" Laptop i5 8GB 256GB SSD",     "price":"$349.00",  "url":"https://www.walmart.com/search?q=laptop"},
    ],
    "headphones": [
        {"site":"Amazon.in",  "badge":"📦","name":"Sony WH-1000XM5 Noise Cancelling",      "price":"₹24,990",  "url":"https://www.amazon.in/s?k=sony+headphones"},
        {"site":"Flipkart",   "badge":"🏪","name":"Sony WH-1000XM5 Wireless Headphones",   "price":"₹23,990",  "url":"https://www.flipkart.com/search?q=sony+headphones"},
        {"site":"Croma",      "badge":"🛒","name":"Sony WH-1000XM5 – Black",               "price":"₹24,990",  "url":"https://www.croma.com/searchB?q=sony+headphones"},
        {"site":"eBay",       "badge":"🌐","name":"Sony WH-1000XM5 Wireless Headphones",   "price":"$279.00",  "url":"https://www.ebay.com/sch/i.html?_nkw=sony+headphones"},
        {"site":"Walmart",    "badge":"🏬","name":"Sony WH-1000XM5 Over-Ear Headphones",   "price":"$279.99",  "url":"https://www.walmart.com/search?q=sony+headphones"},
    ],
    "tv": [
        {"site":"Amazon.in",  "badge":"📦","name":"Samsung 55\" 4K QLED Smart TV (QN55Q80C)","price":"₹89,990","url":"https://www.amazon.in/s?k=samsung+55+tv"},
        {"site":"Flipkart",   "badge":"🏪","name":"LG 55\" 4K OLED Smart TV (OLED55C3)",  "price":"₹1,29,990","url":"https://www.flipkart.com/search?q=55+inch+4k+tv"},
        {"site":"Croma",      "badge":"🛒","name":"Sony 55\" 4K Android TV X80L",          "price":"₹79,990",  "url":"https://www.croma.com/searchB?q=55+inch+tv"},
        {"site":"Reliance Digital","badge":"📱","name":"Mi 55\" 4K UHD Smart TV X Pro",    "price":"₹49,999",  "url":"https://www.reliancedigital.in/search?q=55+tv"},
        {"site":"Walmart",    "badge":"🏬","name":"TCL 55\" Class S4 4K LED Smart TV",     "price":"$328.00",  "url":"https://www.walmart.com/search?q=55+tv"},
    ],
    "refrigerator": [
        {"site":"Amazon.in",  "badge":"📦","name":"LG 655L Double Door Refrigerator (GR-B257SLWL)","price":"₹69,990","url":"https://www.amazon.in/s?k=lg+refrigerator"},
        {"site":"Flipkart",   "badge":"🏪","name":"Samsung 674L Side by Side Refrigerator","price":"₹74,490",  "url":"https://www.flipkart.com/search?q=refrigerator"},
        {"site":"Croma",      "badge":"🛒","name":"Whirlpool 340L Double Door Fridge",     "price":"₹32,990",  "url":"https://www.croma.com/searchB?q=refrigerator"},
        {"site":"Reliance Digital","badge":"📱","name":"Haier 375L Double Door Refrigerator","price":"₹35,490","url":"https://www.reliancedigital.in/search?q=refrigerator"},
    ],
    "airpods": [
        {"site":"Amazon.in",  "badge":"📦","name":"Apple AirPods Pro (2nd Gen) MagSafe",   "price":"₹24,900",  "url":"https://www.amazon.in/s?k=airpods+pro"},
        {"site":"Flipkart",   "badge":"🏪","name":"Apple AirPods Pro 2nd Generation",       "price":"₹23,900",  "url":"https://www.flipkart.com/search?q=airpods+pro"},
        {"site":"Croma",      "badge":"🛒","name":"Apple AirPods Pro (2nd Gen)",            "price":"₹24,900",  "url":"https://www.croma.com/searchB?q=airpods+pro"},
        {"site":"eBay",       "badge":"🌐","name":"Apple AirPods Pro 2nd Gen MagSafe USB-C","price":"$189.00", "url":"https://www.ebay.com/sch/i.html?_nkw=airpods+pro"},
        {"site":"Walmart",    "badge":"🏬","name":"Apple AirPods Pro (2nd Generation)",     "price":"$189.00",  "url":"https://www.walmart.com/search?q=airpods+pro"},
    ],
    "watch": [
        {"site":"Amazon.in",  "badge":"📦","name":"Apple Watch Series 9 (GPS, 45mm)",       "price":"₹44,900",  "url":"https://www.amazon.in/s?k=apple+watch+series+9"},
        {"site":"Flipkart",   "badge":"🏪","name":"Apple Watch Series 9 GPS 45mm Midnight", "price":"₹43,900",  "url":"https://www.flipkart.com/search?q=apple+watch+series+9"},
        {"site":"Croma",      "badge":"🛒","name":"Apple Watch Series 9 GPS 45mm",          "price":"₹44,900",  "url":"https://www.croma.com/searchB?q=apple+watch+series+9"},
        {"site":"eBay",       "badge":"🌐","name":"Apple Watch Series 9 GPS 45mm Midnight", "price":"$379.00",  "url":"https://www.ebay.com/sch/i.html?_nkw=apple+watch+series+9"},
        {"site":"Walmart",    "badge":"🏬","name":"Apple Watch Series 9 GPS 41mm",          "price":"$329.00",  "url":"https://www.walmart.com/search?q=apple+watch"},
    ],
    "keyboard": [
        {"site":"Amazon.in",  "badge":"📦","name":"Logitech MX Keys Advanced Wireless",    "price":"₹9,995",   "url":"https://www.amazon.in/s?k=logitech+mx+keys"},
        {"site":"Flipkart",   "badge":"🏪","name":"Logitech MX Keys Wireless Keyboard",    "price":"₹9,495",   "url":"https://www.flipkart.com/search?q=logitech+mx+keys"},
        {"site":"Croma",      "badge":"🛒","name":"Logitech MX Keys Advanced",             "price":"₹9,995",   "url":"https://www.croma.com/searchB?q=keyboard"},
        {"site":"eBay",       "badge":"🌐","name":"Logitech MX Keys Advanced Wireless",    "price":"$79.99",   "url":"https://www.ebay.com/sch/i.html?_nkw=logitech+mx+keys"},
        {"site":"Walmart",    "badge":"🏬","name":"Logitech MX Keys S Wireless Keyboard",  "price":"$89.99",   "url":"https://www.walmart.com/search?q=logitech+keyboard"},
    ],
}

# ── HTTP Helpers ──────────────────────────────────────────────────────────────
HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                   "AppleWebKit/537.36 (KHTML, like Gecko) "
                   "Chrome/124.0.0.0 Safari/537.36"),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

def fetch(url, timeout=10):
    if HAS_REQUESTS:
        r = _req.get(url, headers=HEADERS, timeout=timeout)
        r.raise_for_status()
        return r.text
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")

# ── Live Scrapers ─────────────────────────────────────────────────────────────

def scrape_amazon(query):
    url = "https://www.amazon.in/s?k=" + urllib.parse.quote_plus(query)
    results = []
    try:
        soup = BeautifulSoup(fetch(url), "html.parser")
        for item in soup.select('[data-component-type="s-search-result"]')[:4]:
            n = item.select_one("h2 a span")
            p = item.select_one(".a-price-whole")
            a = item.select_one("h2 a")
            if n and p:
                href = "https://www.amazon.in" + a["href"] if a else url
                results.append({"site":"Amazon.in","badge":"📦",
                    "name":n.get_text(strip=True)[:70],
                    "price":"₹"+p.get_text(strip=True),
                    "url":href})
    except Exception as e:
        results.append({"site":"Amazon.in","error":str(e)})
    return results

def scrape_flipkart(query):
    url = "https://www.flipkart.com/search?q=" + urllib.parse.quote_plus(query)
    results = []
    try:
        soup = BeautifulSoup(fetch(url), "html.parser")
        for item in soup.select("._1AtVbE")[:5]:
            n = item.select_one("._4rR01T,._2WkVRV,.s1Q9rs")
            p = item.select_one("._30jeq3,._1_WHN1")
            a = item.select_one("a")
            if n and p:
                href = "https://www.flipkart.com" + a["href"] if a and a.get("href","").startswith("/") else url
                results.append({"site":"Flipkart","badge":"🏪",
                    "name":n.get_text(strip=True)[:70],
                    "price":p.get_text(strip=True),
                    "url":href})
    except Exception as e:
        results.append({"site":"Flipkart","error":str(e)})
    return results

def scrape_ebay(query):
    url = "https://www.ebay.com/sch/i.html?_nkw=" + urllib.parse.quote_plus(query) + "&_sop=15"
    results = []
    try:
        soup = BeautifulSoup(fetch(url), "html.parser")
        for item in soup.select(".s-item")[:4]:
            n = item.select_one(".s-item__title")
            p = item.select_one(".s-item__price")
            a = item.select_one("a.s-item__link")
            if n and p and n.text.strip().lower() != "shop on ebay":
                results.append({"site":"eBay","badge":"🌐",
                    "name":n.get_text(strip=True)[:70],
                    "price":p.get_text(strip=True),
                    "url":a["href"] if a else url})
    except Exception as e:
        results.append({"site":"eBay","error":str(e)})
    return results

def scrape_walmart(query):
    url = "https://www.walmart.com/search?q=" + urllib.parse.quote_plus(query)
    results = []
    try:
        soup = BeautifulSoup(fetch(url), "html.parser")
        for item in soup.select('[data-item-id]')[:4]:
            n = item.select_one("[data-automation-id='product-title'], .w_iUH7")
            p = item.select_one("[itemprop='price'], .w_0akd")
            a = item.select_one("a")
            if n and p:
                href = "https://www.walmart.com" + a["href"] if a and a.get("href","").startswith("/") else url
                results.append({"site":"Walmart","badge":"🏬",
                    "name":n.get_text(strip=True)[:70],
                    "price":p.get_text(strip=True),
                    "url":href})
    except Exception as e:
        results.append({"site":"Walmart","error":str(e)})
    return results

# ── Demo fallback ─────────────────────────────────────────────────────────────

def demo_search(query):
    """Return demo results when live scraping is unavailable."""
    q = query.lower()
    # Find best matching key
    for key, results in DEMO_DB.items():
        if key in q or q in key:
            return True, [r.copy() for r in results]
    # Fuzzy: keyword overlap
    words = set(q.split())
    best_key, best_score = None, 0
    for key in DEMO_DB:
        score = len(words & set(key.split()))
        if score > best_score:
            best_score, best_key = score, key
    if best_key and best_score > 0:
        return True, [r.copy() for r in DEMO_DB[best_key]]
    # Generic fallback
    return False, []

# ── Price Parsing ─────────────────────────────────────────────────────────────

def parse_price(price_str):
    """Extract numeric price for sorting."""
    m = re.search(r'[\d,]+(?:\.\d+)?', price_str or "")
    return float(m.group(0).replace(",","")) if m else float("inf")

# ── Display ───────────────────────────────────────────────────────────────────

SEP = "─" * 66

def print_sep(char="─", color=C.DIM):
    print(f"{color}{char*66}{C.RST}")

def display_results(query, results, is_demo=False):
    tag = f" {C.YLW}[DEMO DATA]{C.RST}" if is_demo else f" {C.GRN}[LIVE]{C.RST}"
    print(f"\n{C.BOLD}{C.WHT}Results for: {C.CYN}\"{query}\"{C.RST}{tag}")
    print_sep("═", C.CYN)

    valid  = [r for r in results if "price" in r and "error" not in r]
    errors = [r for r in results if "error" in r]

    if not valid:
        print(f"\n  {C.YLW}⚠  No results found. Try a different search term.{C.RST}")
        print(f"  {C.DIM}Tip: Try 'iphone', 'laptop', 'samsung', 'headphones', 'tv'{C.RST}\n")
        if errors:
            print(f"  {C.DIM}Sites with errors: {', '.join(e['site'] for e in errors)}{C.RST}\n")
        return

    valid.sort(key=lambda r: parse_price(r["price"]))
    best_val = parse_price(valid[0]["price"])

    for r in valid:
        is_best = parse_price(r["price"]) == best_val
        sc = C.GRN if is_best else C.BLU
        pc = C.GRN + C.BOLD if is_best else C.YLW
        star = f"  {C.GRN}★ BEST PRICE{C.RST}" if is_best else ""
        print(f"\n  {r['badge']}  {sc}{C.BOLD}{r['site']}{C.RST}{star}")
        print(f"     {C.DIM}Product : {C.RST}{r['name']}")
        print(f"     {C.DIM}Price   : {pc}{r['price']}{C.RST}")
        url = r.get("url","")
        if url:
            print(f"     {C.DIM}Link    : {C.DIM}{url[:80]}{'…' if len(url)>80 else ''}{C.RST}")
        print_sep()

    # Summary box
    num_prices = [(parse_price(r["price"]), r["site"], r["price"]) for r in valid
                  if parse_price(r["price"]) < float("inf")]
    if len(num_prices) >= 2:
        lo = num_prices[0]
        hi = max(num_prices, key=lambda x: x[0])
        diff = hi[0] - lo[0]
        print(f"\n  {C.BOLD}💡 Price Summary:{C.RST}")
        print(f"    {C.GRN}✔ Cheapest : {lo[2]:>12}  on {lo[1]}{C.RST}")
        print(f"    {C.RED}✘ Costliest: {hi[2]:>12}  on {hi[1]}{C.RST}")
        if diff > 0:
            print(f"    {C.YLW}💰 You save : ~{diff:>9,.0f}  by choosing {lo[1]}{C.RST}")
    print()
    if errors:
        print(f"  {C.DIM}⚠ Could not fetch from: {', '.join(e['site'] for e in errors)}{C.RST}\n")
    if is_demo:
        print(f"  {C.DIM}ℹ  Demo prices shown. Run locally for live prices.{C.RST}\n")


def show_history(history):
    if not history:
        print(f"\n  {C.DIM}No searches yet.{C.RST}\n"); return
    print(f"\n{C.BOLD}{C.CYN}Search History:{C.RST}")
    print_sep()
    for i, h in enumerate(history, 1):
        print(f"  {C.DIM}{i:2}.{C.RST} {C.WHT}{h['q']:<30}{C.RST}  "
              f"{C.DIM}{h['time']}  {h['n']} result(s){C.RST}")
    print()

def show_help():
    print(f"""
{C.YLW}╔── COMMANDS ─────────────────────────────────────────────╗{C.RST}
{C.YLW}║{C.RST}  {C.GRN}<product>{C.RST}   Search & compare prices for a product      {C.YLW}║{C.RST}
{C.YLW}║{C.RST}  {C.GRN}suggest {C.RST}   Show list of popular searchable products    {C.YLW}║{C.RST}
{C.YLW}║{C.RST}  {C.GRN}history {C.RST}   View your search history                   {C.YLW}║{C.RST}
{C.YLW}║{C.RST}  {C.GRN}help    {C.RST}   Show this help                             {C.YLW}║{C.RST}
{C.YLW}║{C.RST}  {C.GRN}quit    {C.RST}   Exit the program                           {C.YLW}║{C.RST}
{C.YLW}╚─────────────────────────────────────────────────────────╝{C.RST}
""")

def show_suggestions():
    keys = list(DEMO_DB.keys())
    print(f"\n  {C.BOLD}Popular searches with demo data:{C.RST}")
    for i, k in enumerate(keys, 1):
        print(f"    {C.CYN}{i:2}.{C.RST}  {k}")
    print()

# ── Search Orchestrator ───────────────────────────────────────────────────────

def run_search(query, history):
    results = []
    is_demo = False

    if HAS_REQUESTS and HAS_BS4:
        # Try live scraping
        print(f"\n  {C.DIM}Fetching live prices...{C.RST}")
        scrapers = [
            ("Amazon.in", scrape_amazon),
            ("Flipkart",  scrape_flipkart),
            ("eBay",      scrape_ebay),
            ("Walmart",   scrape_walmart),
        ]
        for name, fn in scrapers:
            print(f"  {C.DIM}→ {name:<15}{C.RST}", end="\r", flush=True)
            results.extend(fn(query))
            time.sleep(0.4)
        print(" " * 50, end="\r")

        # Check if we got any real prices
        live_ok = any("price" in r and "error" not in r for r in results)
        if not live_ok:
            # All sites blocked (e.g. sandbox) → use demo
            print(f"  {C.DIM}Live sites unreachable — showing demo prices.{C.RST}")
            found, demo_r = demo_search(query)
            if found:
                results = demo_r
                is_demo = True
    else:
        # No requests/bs4 → demo only
        found, demo_r = demo_search(query)
        if found:
            results = demo_r
            is_demo = True
        else:
            print(f"\n  {C.YLW}Install 'requests' and 'beautifulsoup4' for live data.{C.RST}")
            print(f"  {C.DIM}  pip install requests beautifulsoup4{C.RST}\n")

    display_results(query, results, is_demo)
    n = len([r for r in results if "price" in r and "error" not in r])
    history.append({"q": query, "time": datetime.now().strftime("%H:%M %d %b"), "n": n})


# ── Entry Point ───────────────────────────────────────────────────────────────

BANNER = f"""
{C.CYN}{C.BOLD}
 ╔══════════════════════════════════════════════════════════════╗
 ║         🛒  PRODUCT PRICE COMPARATOR  🛒                    ║
 ║    Compare prices across Amazon • Flipkart • eBay • more    ║
 ╚══════════════════════════════════════════════════════════════╝
{C.RST}"""

def main():
    print(BANNER)
    if not HAS_REQUESTS:
        print(f"  {C.YLW}💡 Tip: pip install requests beautifulsoup4  (for live prices){C.RST}\n")
    print(f"  Type a product to search, or 'help' for commands.\n")

    history = []
    while True:
        try:
            raw = input(f"{C.CYN}{C.BOLD}Search ▶{C.RST} ").strip()
        except (EOFError, KeyboardInterrupt):
            print(f"\n  {C.DIM}Goodbye! Happy shopping 🛒{C.RST}\n"); break

        if not raw:
            continue
        cmd = raw.lower()
        if cmd in ("quit","exit","q","bye"):
            print(f"\n  {C.DIM}Goodbye! Happy shopping 🛒{C.RST}\n"); break
        elif cmd == "help":
            show_help()
        elif cmd == "history":
            show_history(history)
        elif cmd in ("suggest","suggestions","list"):
            show_suggestions()
        else:
            run_search(raw, history)


if __name__ == "__main__":
    main()
