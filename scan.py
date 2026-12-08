#!/usr/bin/env python3
"""Scrap Radar scanner. Pulls free-stuff listings, scores them for scrap/resale
value, geocodes them and writes listings.json for the radar page.
  python scan.py            live scan (runs in GitHub Actions)
  python scan.py --seed F   build from a seed file of 'path|title|hood' lines
"""
import json, re, sys, time, hashlib, os, html, urllib.request, urllib.parse
from datetime import datetime, timezone
import datetime as _dt

CFG = json.load(open("config.json"))
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
NOW = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

SKIP = r"mattress|sofa|couch|love ?seat|recliner|sectional|\bcats?\b|kitten|\bdogs?\b|pupp(y|ies)|rooster|chicken|hens\b|animals|mulch|manure|\bdirt\b|topsoil|eggs?\b|egg carton|dinner|meal|pantry|pick-?up and disposal|removal|wanted|we need|i need|appraisal|valuing|service needed|styrofoam|christmas|halloween|isopod|rabbits?|bunn(y|ies)|goats?|ducks?|parrots?|cactus|aloe|digital|greeting card|incontinence|cpap|diabetic|pillow|crushed shell|bamboo|\bshow\b|koozies|jewels of opar|mocasin"
RULES = [  # (category, score, regex) first match wins
 ("scrap", 5, r"copper|scrap|aluminum|alum\b|stainless|brass|\bmetals?\b|steel|iron\b|punch press|cnc|truck box|wire|radiator|batter(y|ies)|"
            r"\ba/?c\b|air condition|condenser|compressor|hvac|window unit|water heater|filing cabinet|file cabinet|steel shelv|metal shelv|shelving|"
            r"locker|safe\b|motorcycle|dirt ?bike|scooter|moped|\batv\b|go ?kart|boat trailer|utility trailer|jet ?ski|outboard|generator|copier"),
 ("electronics", 5, r"network|switch|access point|camera|server|laptop|computer|\bpc\b|desktop|printer|stereo|receiver|amplifier|speakers?|circuit|electronics|projector|ups\b"),
 ("vehicle", 4, r"boat|trailer|camper|power chair|\bmotor\b|engine|tire|sprocket|brake|truck bed|hover ?board"),
 ("appliance", 5, r"washer|washing machine|dryer|stove|fridge|refrigerator|dishwasher|microwave|appliance|grill|smoker|garage opener|copier"),
 ("electronics", 4, r"monitor|receiver|printer|solar|\btvs?\b|vizio|visio|sony|typewriter|converter|vacuum|inverter|handset"),
 ("resale", 4, r"vinyl|records|tool|paddle board|bike|bicycle|mower|impact window|basketball|treadmill|exercise|gym|shelving|cages|filing cabinet|diesel|hot tub|shed|hospital bed|drexel|ethan allen|home brew"),
 ("materials", 3, r"plywood|lumber|planks|pallets?|\bwood\b|tile|door|sinks?|faucet|countertop|fence|trim|beadboard|t1-11|drywall|window|plumbing|hinges|clamps|hoses|supply lines|fluorescent|roofing|marble|shop light|buckets?"),
 ("furniture", 2, r"dresser|table|chairs?|cabinet|hutch|desk|bookshel|bookcase|bench|headboard|bed ?frame|bedroom|bunk|stools|rack|entertainment|tv stand|wall unit|ottoman|crib|piano|organ"),
 ("curb", 3, r"curb|free stuff|misc|left over|flea market"),
]
CITY = {"lakeland":(28.04,-81.95),"auburndale":(28.065,-81.789),"bartow":(27.896,-81.843),"mulberry":(27.895,-81.973),"nichols":(27.89,-82.03),"plant-city":(28.018,-82.113),"dover":(27.994,-82.22),"seffner":(27.984,-82.276),"brandon":(27.938,-82.286),"valrico":(27.938,-82.236),"riverview":(27.866,-82.326),"tampa":(27.95,-82.46),"lutz":(28.151,-82.461),"odessa":(28.194,-82.59),"land-lakes":(28.219,-82.457),"wesley-chapel":(28.24,-82.33),"zephyrhills":(28.233,-82.181),"dade-city":(28.365,-82.196),"ruskin":(27.72,-82.433),"sun-city-center":(27.718,-82.352),"wimauma":(27.712,-82.299),"saint-petersburg":(27.77,-82.66),"pinellas-park":(27.843,-82.699),"bay-pines":(27.814,-82.778),"seminole":(27.84,-82.791),"largo":(27.909,-82.787),"clearwater-beach":(27.978,-82.827),"clearwater":(27.966,-82.80),"belleair-beach":(27.92,-82.84),"dunedin":(28.02,-82.772),"palm-harbor":(28.078,-82.764),"oldsmar":(28.034,-82.665),"safety-harbor":(27.99,-82.693),"tarpon-springs":(28.146,-82.757),"holiday":(28.188,-82.74),"elfers":(28.217,-82.722),"new-port-richey":(28.244,-82.719),"port-richey":(28.272,-82.72),"hudson":(28.364,-82.693),"aripeka":(28.43,-82.66),"spring-hill":(28.477,-82.525),"brooksville":(28.555,-82.388),"palmetto":(27.521,-82.572),"ellenton":(27.522,-82.528),"bradenton-beach":(27.467,-82.70),"bradenton":(27.499,-82.575),"oneco":(27.45,-82.55),"parrish":(27.588,-82.425),"sarasota":(27.336,-82.531),"bradley":(27.80,-81.98),"pensacola-beach":(30.333,-87.142),"pensacola":(30.421,-87.217),"gulf-breeze":(30.357,-87.164),"navarre-beach":(30.38,-86.86),"navarre":(30.401,-86.863),"east-milton":(30.615,-86.98),"milton, fl":(30.632,-87.04),"milton":(30.632,-87.04),"pace, fl":(30.599,-87.161),"pace":(30.599,-87.161),"jay":(30.953,-87.151),"jay, fl":(30.953,-87.151),"bagdad":(30.598,-87.033),"cantonment":(30.609,-87.34),"molino":(30.724,-87.314),"holley":(30.447,-86.907),"crestview":(30.762,-86.571),"fort-walton-beach":(30.42,-86.617),"mary-esther":(30.41,-86.663),"ensley":(30.519,-87.273),"ferry-pass":(30.51,-87.21),"bellview":(30.462,-87.31),"myrtle-grove":(30.42,-87.31),"warrington":(30.384,-87.275)}
HOOD = {"gulfport":(27.748,-82.703),"st pete beach":(27.725,-82.741),"madeira beach":(27.798,-82.797),"south pasadena":(27.755,-82.738),"coquina key":(27.737,-82.632),"maximo":(27.713,-82.683),"azalea":(27.79,-82.74),"euclid":(27.787,-82.645),"22 ave n":(27.792,-82.675),"south westshore":(27.905,-82.525),"south tampa":(27.915,-82.505),"gandy":(27.893,-82.50),"ybor":(27.96,-82.437),"seminole heights":(27.995,-82.46),"forest hills":(28.045,-82.475),"carrollwood":(28.05,-82.50),"westchase":(28.055,-82.61),"town n country":(28.01,-82.577),"tampa palms":(28.09,-82.38),"new tampa":(28.13,-82.35),"bruce b downs":(28.07,-82.39),"highland city":(27.965,-81.878),"south lakeland":(27.98,-81.96),"33810":(28.11,-82.03),"morton":(28.03,-81.955),"lakewood ranch":(27.41,-82.43),"lwr":(27.41,-82.43),"belleair":(27.935,-82.806),"east lake":(28.11,-82.69),"starkey":(28.2,-82.62)}

BIZ = (r"^\s*\*\*.*\*\*\s*$|^\W*(iso|wtb|wanted|looking for|in search of)\b|\bin search of\b|\bwtb\b|^\W*\(\(|read ad\b|\d{1,2}\s?%\s?off|\bon sale\b|\ball on sale|\bsale on\b|\bsale\s*:|super sale|summer\s+sale|black friday|cyber monday|dollar down|come in today|"
       r"financ|wholesale|factory direct|warehouse (sale|event)|largest|thousands of pieces|many to choose|starting at|open floor stock|floor stock|"
       r"\bservices\b|welding service|camera installs|installation|tv mounting|repairs?\b|specialist|handyman|remodeling|pressure washing|painting services|"
       r"paying cash|cash (for|4)|we (will )?buy|\bi (will )?buy\b|\bi pay\b|we pay|\bbuying\b|hauled away for|\bhauling\b|junk removal|we haul|we remove|"
       r"shop local|small business|body shop|thrift store|boutique|free shipping|buy now|best deal|grand opening|call (now|today)|appointment|"
       r"free (estimate|quote)s?|years old\?|roof (replacement|inspection|repair)|delivered to you|delivery available|in stock|\bdealer|\bpart ?out\b|\bpartout")
YARD = (r"(yard|garage|gsrage|estate|moving|multi-?family|community|rummage|tag|clear ?out|clearance|shutdown|liquidation|closing|warehouse|clothing|plant)\s+sale|"
        r"sale encore|closing down|liquidate|^\W*(for ?sale|garage sale|yard sale|moving sale|everything for sale|all different things for sale)\W*$|things for sale|forsale")
SCAM = r"^\W*(free\s+)?(iphone|ipad|macbook|airpods|apple watch|playstation 5|ps5|xbox series|nintendo switch|galaxy s2\d)\b.{0,15}$"   # 'free' flagship gadgets = scam bait
FREEWORD = r"\bfree\b|curb|must go|come get|haul (it )?away|you haul|take it|giveaway|give away|no charge|left ?over|\$0\b"

def kind(title, dupes=0):
    """'biz' = store, dealer or service ad; 'yard' = a yard/estate sale event; '' = a real item."""
    t = title.lower()
    if re.search(BIZ, t) or dupes >= 3: return "biz"
    if re.search(SCAM, t) and not re.search(r"broken|cracked|parts|not working|for parts|damaged|old|box(es)? only|case", t): return "biz"
    if re.search(YARD, t): return "yard"
    return ""

NOTFREE = r"\b(o\.?b\.?o|best offer|make (me |us )?(an? )?offer|send (me )?(an? )?offers?|taking offers|offers?|trades?|for sale|ask for price|preguntar precio|not free|selling|we buy|cash for|financing|free (estimate|quote|delivery|install\w*)|removal|pick ?-?up service|haul(ing)? service|junk (removal|haul\w*)|services|service (comercial|needed|available)|tattoos?|brand new|estimados?|presupuesto|haciendo|diagnostic|re-?pair|new central|pending:)\b|\$\s?[1-9]"

NOTFREE2 = r"\$\s?0\b|\d\s?\$|\$\$|\bfor sell\b|\bvendo\b|\ben (v|b)enta\b|se vende|\bventa\b|\boferta\b|want to buy|\bwtb\b|\biso\b|in search of|looking for (?!(a )?(new|good|forever|loving) home)|can anyone help|will pick up|some price|\bscam\b|wireless event|iphone event|cricket wireless|metro ?pcs|boost mobile"
SALE_EVENT = r"(yard|garage|moving|estate|community|rummage|tag) sale|blow.?out|clear-?out sale|quick sale"
NOTDEAL = r"we buy|cash for|financing|free (estimate|quote|delivery|install\w*)|removal|\bservices?\b|tattoos?|estimados?|presupuesto|diagnostic|re-?pair|want to buy|\bwtb\b|\biso\b|in search of|looking for|for rent|rental|\blease\b|layaway|wholesale|\bdealer\b|in stock|brand new|down payment|per month|\bdeposit\b|\beach\b|\bper\b|starting at|and up\b"
PARTS = (r"\b(hitch|ball mount|coupler|jacks?|winch|tires?|wheels?|rims?|hub ?caps?|fenders?|lights?|locks?|straps?|tie[- ]?downs?|chargers?|covers?|bags?|axles?|springs?|bearings?|connectors?|adapt[eo]rs?|wiring|harness(es)?|mounts?|racks?|carriers?|ramps?|shades?|blinds?|decor|chocks?|sleeves?|receivers?|guides?|rollers?|brackets?|kits?|cake pans?|toys?|models?|1/43|storage|for parts|parts|manuals?|scales?|tongue|sway|reel|tow|tailgate|vents?|plates?|filters?|blades?|tap|soap|tank|brakes?|controller|alarm|members|angle|extensions?|chords?|tier|triers|steps|fan|dryer|kids?|push|load|junker|trailerjunker|hich|footplate|truck|full of|loads?|dungaree|shed|tailgates?|bar|cargo|aosom|cords?|batter(y|ies)|windshield|enclosures?|baskets?)\b")
def classify(title, price=0):
    t = title.lower()
    if price:   # a priced listing may say "obo" or "for sale"; drop only dealer, service, rental and per-piece ads
        if price < 10 or re.search(NOTDEAL, t) or re.search(PARTS, t): return ("skip", 0)   # under $10 = placeholder price; parts/accessories are not the item
    elif re.search(NOTFREE, t) or re.search(NOTFREE2, t): return ("skip", 0)
    if re.search(SALE_EVENT, t) and not re.search(r"\bfree\b|left ?over|curb|gratis", t): return ("skip", 0)
    if re.search(SKIP, t) and not re.search(r"scrap|cages|metal", t): return ("skip", 0)
    for cat, sc, rx in RULES:
        if re.search(rx, t): return (cat, sc)
    return ("other", 1)

def area_geo(path, hood, lid):
    h = (hood or "").lower(); slug = path.strip("/").split("/")[-2] if "/" in path.strip("/") else path
    pt = next((v for k, v in HOOD.items() if k in h), None)
    if not pt:
        pt = next((v for k, v in sorted(CITY.items(), key=lambda kv: -len(kv[0])) if slug.startswith(k + "-") or slug == k), None)
    if not pt: return None
    d = hashlib.md5(lid.encode()).digest()   # small stable offset so pins in one area don't stack
    return (round(pt[0] + (d[0] - 128) / 128 * 0.006, 5), round(pt[1] + (d[1] - 128) / 128 * 0.006, 5))

ALIAS = {"st pete beach": "st pete beach", "st. pete beach": "st pete beach", "st pete": "saint-petersburg", "st. pete": "saint-petersburg",
         "st petersburg": "saint-petersburg", "st. petersburg": "saint-petersburg", "land o": "land-lakes", "town 'n' country": "town n country",
         "town n country": "town n country", "temple terrace": (28.035, -82.389), "apollo beach": (27.773, -82.407), "gibsonton": (27.853, -82.382),
         "lithia": (27.866, -82.21), "thonotosassa": (28.061, -82.302), "winter haven": (28.022, -81.733), "haines city": (28.114, -81.618),
         "davenport": (28.161, -81.602), "polk city": (28.182, -81.824), "kathleen": (28.121, -82.023), "highland city": "highland city",
         "ulmerton": (27.894, -82.75), "kenneth city": (27.816, -82.72), "indian rocks": (27.875, -82.85), "treasure island": (27.769, -82.769),
         "redington": (27.82, -82.82), "south pasadena": "south pasadena", "tierra verde": (27.692, -82.723), "citrus park": (28.078, -82.57),
         "egypt lake": (28.017, -82.506), "pebble creek": (28.148, -82.345), "fishhawk": (27.851, -82.21), "bloomingdale": (27.893, -82.24),
         "orlando": (28.538, -81.379), "kissimmee": (28.292, -81.408), "clermont": (28.549, -81.773), "sanford": (28.8, -81.273), "leesburg": (28.811, -81.878),
         "lady lake": (28.917, -81.923), "venice": (27.1, -82.454), "englewood": (26.962, -82.352), "north port": (27.044, -82.236), "ocala": (29.187, -82.14),
         "auburndale": (28.065, -81.789), "lake wales": (27.901, -81.586), "frostproof": (27.746, -81.531), "fort meade": (27.752, -81.802),
         "zephyrhills": (28.233, -82.181), "dade city": (28.365, -82.196), "wesley chapel": (28.24, -82.33), "lutz": (28.151, -82.461),
         "odessa": (28.194, -82.59), "trinity": (28.18, -82.68), "palm harbor": (28.078, -82.764), "riverview": (27.866, -82.326),
         "sun city": (27.718, -82.352), "ellenton": (27.522, -82.528), "lakewood ranch": (27.41, -82.43), "myakka": (27.36, -82.16),
         "haines city": (28.114, -81.618), "eagle lake": (27.978, -81.756), "mulberry": (27.895, -81.973), "bartow": (27.896, -81.843)}

def geo_text(text, lid):
    """Place a listing from free text such as 'Pinellas Park, FL' or 'Off Ulmerton, Largo Mall area'."""
    h = (text or "").lower(); pt = None
    for k, v in sorted(ALIAS.items(), key=lambda kv: -len(kv[0])):
        if k in h:
            pt = v if isinstance(v, tuple) else HOOD.get(v) or CITY.get(v); break
    if not pt: pt = next((v for k, v in HOOD.items() if k in h), None)
    if not pt: pt = next((v for k, v in sorted(CITY.items(), key=lambda kv: -len(kv[0])) if k.replace("-", " ") in h), None)
    if not pt: return None
    d = hashlib.md5(lid.encode()).digest()
    return (round(pt[0] + (d[0] - 128) / 128 * 0.006, 5), round(pt[1] + (d[1] - 128) / 128 * 0.006, 5))

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
    return urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")

PRICE = {}
def cl_parse(page, seen, rows, free_only=False, cheap=0):
    for m in re.finditer(r'<li class="cl-static-search-result"[^>]*>\s*<a href="([^"]+)">(.*?)</a>', page, re.S):
        url, body = m.group(1), m.group(2)
        t = re.search(r'class="title">(.*?)</div>', body, re.S); l = re.search(r'class="location">(.*?)</div>', body, re.S)
        p = re.search(r'class="price">\s*\$?([\d,]+)', body)
        price = int(p.group(1).replace(",", "")) if p else 0
        lid = re.sub(r"\.html$", "", url.rstrip("/").split("/")[-1])
        if lid in seen or not t or (free_only and price != 0) or (cheap and not 2 <= price <= cheap): continue
        seen.add(lid); PRICE[lid] = price
        rows.append((url, html.unescape(t.group(1)).strip(), html.unescape(l.group(1)).strip() if l else "", lid, "cl"))

def src_craigslist(seen, rows):
    for s in CFG["scans"]:
        base = f"https://{s['site']}.craigslist.org/search/%s?lat={s['lat']}&lon={s['lon']}&search_distance={s['miles']}"
        cl_parse(get(base % "zip"), seen, rows); time.sleep(2)
        for q in CFG.get("cl_queries", []):   # free things people post in the for-sale sections ("" = every $0 listing)
            try: cl_parse(get(base % "sss" + "&max_price=1" + ("&query=" + urllib.parse.quote(q) if q else "")), seen, rows, free_only=True)
            except Exception: pass
            time.sleep(2)

def src_cheap(seen, rows):
    """Cheap (not free) things worth buying to scrap or flip, up to cheap_max dollars."""
    mx = CFG.get("cheap_max", 40)
    for s in CFG["scans"]:
        base = f"https://{s['site']}.craigslist.org/search/sss?lat={s['lat']}&lon={s['lon']}&search_distance={s['miles']}&min_price=2&max_price={mx}"
        for q in CFG.get("cheap_queries", []):
            try: cl_parse(get(base + "&query=" + urllib.parse.quote(q)), seen, rows, cheap=mx)
            except Exception: pass
            time.sleep(2)
    for z, q in [(z, q) for z in CFG.get("offerup_zips", [])[:6] for q in CFG.get("cheap_queries_ou", [])]:
        try: pg = get(f"https://offerup.com/search?q={urllib.parse.quote(q)}&price_min=1&price_max={mx}&zipcode={z}&radius=30")
        except Exception: continue
        try: tiles = json.loads(re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', pg, re.S).group(1))["props"]["pageProps"]["searchFeedResponse"]["looseTiles"]
        except Exception: continue
        for t in tiles:
            x = t.get("listing") or {}
            try: pr = float(x.get("price") or 0)
            except ValueError: continue
            lid = "ou-" + str(x.get("listingId", ""))
            if not x.get("listingId") or not 1 <= pr <= mx or lid in seen or x.get("vehicleMiles"): continue
            seen.add(lid); PRICE[lid] = int(round(pr))
            IMG[lid] = ((x.get("image") or {}).get("url") or "")
            rows.append(("https://offerup.com/item/detail/" + x["listingId"], (x.get("title") or "").strip(), x.get("locationName") or "", lid, "ou"))
        time.sleep(2)

def src_offerup(seen, rows):
    for z, q in [(z, q) for z in CFG.get("offerup_zips", []) for q in CFG.get("offerup_queries", ["free"])]:
        try: pg = get(f"https://offerup.com/search?q={urllib.parse.quote(q)}&price_max=0&zipcode={z}&radius=30")
        except Exception: continue
        nd = json.loads(re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', pg, re.S).group(1))
        for t in nd["props"]["pageProps"]["searchFeedResponse"]["looseTiles"]:
            x = t.get("listing") or {}
            try: free = float(x.get("price") or 1) == 0
            except ValueError: free = False
            lid = "ou-" + str(x.get("listingId", ""))
            if not x.get("listingId") or not free or lid in seen: continue
            if x.get("vehicleMiles") or x.get("isFirmPrice"): continue   # a vehicle or a firm price at $0 is a for-sale ad
            seen.add(lid)
            IMG[lid] = ((x.get("image") or {}).get("url") or "")
            OU_SEEN[lid] = ["https://offerup.com/item/detail/" + x["listingId"], (x.get("title") or "").strip()[:110]]
            rows.append(("https://offerup.com/item/detail/" + x["listingId"], (x.get("title") or "").strip(), x.get("locationName") or "", lid, "ou"))
        time.sleep(2)
    try:
        if OU_SEEN: json.dump(OU_SEEN, open("ou_seen.json", "w"))
    except Exception: pass

OU_SEEN = {}
FC_NOT = r"\bo\.?b\.?o\b|best offer|make (me |us )?(an? )?offer|\btrad(e|es|ing)\b|\bselling\b|for sale|\basking\b|venmo|zelle|cash ?app|\$\s?[1-9]|junk removal|haul(ing)? service|\bwe (buy|sell|haul|remove)\b"
def src_freecycle(seen, rows):
    """Freecycle town pages are public: each carries its recent posts, with descriptions, as data in the page."""
    cutoff = time.strftime("%Y-%m-%d", time.gmtime(time.time() - CFG.get("freecycle_days", 21) * 86400))
    for town in CFG.get("freecycle_towns", []):
        try: b = html.unescape(get("https://www.freecycle.org/town/" + town))
        except Exception: continue
        name = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", re.sub(r"FL$", "", town))
        for m in re.finditer(r'\{"id":(\d+),"userId":\d+,"subject":"((?:[^"\\]|\\.)*)","location":"((?:[^"\\]|\\.)*)","description":"((?:[^"\\]|\\.)*)","isApproved":1.{0,80}?"date":"([\d-]+)".{0,60}?"const":"FC_POST_(\w+)"', b, re.S):
            pid, subj, loc, desc, date, typ = m.groups()
            lid = "fc-" + pid
            if typ != "OFFER" or lid in seen or date < cutoff: continue
            try: subj, loc, desc = (json.loads('"' + x + '"') for x in (subj, loc, desc))
            except Exception: pass
            if re.search(FC_NOT, re.sub(r"<[^>]+>|&nbsp;", " ", desc), re.I): continue
            seen.add(lid); loc = loc.strip()
            rows.append(("https://www.freecycle.org/posts/" + pid, subj.strip(), loc + ", " + name if loc and name.lower() not in loc.lower() else (loc or name), lid, "fc"))
        time.sleep(2)

def src_trashnothing(seen, rows):
    for a in CFG.get("trashnothing", []):
        pg = get(f"https://trashnothing.com/beta/browse?latitude={a['lat']}&longitude={a['lon']}&radius={a['radius_m']}&types=offer")
        for m in re.finditer(r'<a href="(/post/(\d+)/[^"]*)"[^>]*class="[^"]*post-list-item offer[^"]*">.*?<span class="post-title">(.*?)</span>\s*<!', pg, re.S):
            lid = "tn-" + m.group(2)
            if lid in seen: continue
            seen.add(lid)
            full = re.sub(r"\s+", " ", html.unescape(re.sub(r"<span.*?</span>", "", m.group(3), flags=re.S))).strip()
            loc = re.search(r"\(([^()]*)\)\s*$", full)
            rows.append(("https://trashnothing.com" + m.group(1), re.sub(r"\s*\([^()]*\)\s*$", "", full), loc.group(1) if loc else "", lid, "tn"))
        time.sleep(2)
    # public group / county browse pages: same post markup; keep only offers ("Free:"), never requests; ids dedupe against the rows above
    for pth in CFG.get("trashnothing_pages", []):
        try: pg = get("https://trashnothing.com/" + pth.strip("/"))
        except Exception: continue
        for m in re.finditer(r'<a href="(/post/(\d+)/[^"]*)"[^>]*class="[^"]*post-list-item offer[^"]*">.*?<span class="post-title">(.*?)</span>\s*<!', pg, re.S):
            lid = "tn-" + m.group(2)
            if lid in seen: continue
            seen.add(lid)
            full = re.sub(r"\s+", " ", html.unescape(re.sub(r"<span.*?</span>", "", m.group(3), flags=re.S))).strip()
            loc = re.search(r"\(([^()]*)\)\s*$", full)
            rows.append(("https://trashnothing.com" + m.group(1), re.sub(r"\s*\([^()]*\)\s*$", "", full), loc.group(1) if loc else "", lid, "tn"))
        time.sleep(2)

def posted_from_text(h):
    """Nextdoor/Facebook show age as '20 hr ago', '3 days ago', 'Nov 18' - turn it into a posted time."""
    now = _dt.datetime.now()
    m = re.search(r"(\d+)\s*(min|hr|hour|day|week|wk)s?\s*ago", h or "", re.I)
    if m:
        n, u = int(m.group(1)), m.group(2).lower()
        d = {"min": _dt.timedelta(minutes=n), "hr": _dt.timedelta(hours=n), "hour": _dt.timedelta(hours=n),
             "day": _dt.timedelta(days=n), "week": _dt.timedelta(weeks=n), "wk": _dt.timedelta(weeks=n)}[u]
        return (now - d).strftime("%Y-%m-%dT%H:%M")
    m = re.search(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+(\d{1,2})\b", h or "")
    if m:
        try:
            d = _dt.datetime.strptime(f"{m.group(1)} {m.group(2)} {now.year}", "%b %d %Y")
            if d > now + _dt.timedelta(days=2): d = d.replace(year=now.year - 1)
            return d.strftime("%Y-%m-%dT12:00")
        except ValueError: return ""
    if re.search(r"\byesterday\b", h or "", re.I): return (now - _dt.timedelta(days=1)).strftime("%Y-%m-%dT12:00")
    if re.search(r"\btoday\b|just now", h or "", re.I): return now.strftime("%Y-%m-%dT%H:%M")
    return ""
BPOSTED = {}

def src_browser(seen, rows):
    p = "browser_rows.json"
    if not os.path.exists(p) or time.time() - os.path.getmtime(p) > 14 * 3600: return   # overnight gap (11 PM-7 AM) must not drop them
    for r in json.load(open(p, encoding="utf-8")).get("rows", []):
        lid = r["id"]
        if lid in seen: continue
        seen.add(lid); PRICE[lid] = r.get("p", 0)
        if r.get("img"): IMG[lid] = r["img"]
        ps = posted_from_text(r.get("h", "") + " " + r.get("age", ""))
        if ps: BPOSTED[lid] = ps
        rows.append((r["u"], r["t"], r.get("h", ""), lid, r["src"]))

def _au_close(txt):
    return (txt or "")[5:16].replace("T", " ")

def src_auctions(seen, rows):
    """Local auction lots: ShopGoodwill local-pickup (Florida Goodwills) and Public Surplus (Florida agencies). Price = current bid."""
    mx = CFG.get("auction_max", CFG.get("cheap_max", 150))
    gw = CFG.get("auction_gw_sellers", {})   # seller id -> pickup city (found from each seller's own listing pages)
    n = 0
    for sid, place in gw.items():
        for pgno in (1, 2, 3):
            if n >= 150: break
            body = {"isSize": False, "isWeddingCatagory": "false", "isMultipleCategories": "false", "isFromHeaderMenuTab": False, "layout": "", "isFromHomePage": False,
                    "searchText": "", "selectedGroup": "", "selectedCategoryIds": "", "selectedSellerIds": str(sid), "lowPrice": "0", "highPrice": str(mx), "searchBuyNowOnly": "",
                    "searchPickupOnly": "true", "searchNoPickupOnly": "false", "searchOneCentShippingOnly": "false", "searchDescriptions": "false", "searchClosedAuctions": "false",
                    "closedAuctionEndingDate": "1/1/2026", "closedAuctionDaysBack": "7", "searchCanadaShipping": "false", "searchInternationalShippingOnly": "false", "sortColumn": "1",
                    "page": str(pgno), "pageSize": "50", "sortDescending": "false", "savedSearchId": 0, "useBuyerPrefs": "true", "searchUSOnlyShipping": "false",
                    "categoryLevelNo": "1", "categoryLevel": 1, "categoryId": 0, "partNumber": "", "catIds": ""}
            try:
                rq = urllib.request.Request("https://buyerapi.shopgoodwill.com/api/Search/ItemListing", data=json.dumps(body).encode(), headers={"User-Agent": UA, "Content-Type": "application/json"})
                its = json.loads(urllib.request.urlopen(rq, timeout=40).read())["searchResults"]["items"]
            except Exception: break
            for x in its:
                lid = "au-gw-%s" % x["itemId"]
                if lid in seen or n >= 150: continue
                seen.add(lid); n += 1
                pr = int(round(x.get("currentPrice") or x.get("minimumBid") or 1)) or 1
                PRICE[lid] = pr
                im = (x.get("imageURL") or "").replace("\\", "/")
                if im: IMG[lid] = im
                rows.append(("https://shopgoodwill.com/item/%s" % x["itemId"], "%s (auction, closes %s)" % (x["title"].strip(), _au_close(x.get("endTime"))), place + ", FL", lid, "au"))
            time.sleep(2)
            if len(its) < 50: break
    # Public Surplus: the Florida list gives price and time left; the pickup city is on each lot page, so only promising lots (right price, sellable kind) are opened (max 40 requests)
    reqs = 0; cand = []
    for q in CFG.get("auction_ps_queries", []):
        if reqs >= 12: break
        try: pg = get("https://www.publicsurplus.com/sms/browse/search?posting=y&keyWord=%s&catId=-1&state=FL&sortBy=closing" % urllib.parse.quote(q)); reqs += 1
        except Exception: continue
        for aid, r in re.findall(r'<tr id="(\d+)searchList">(.*?)</tr>', pg, re.S):
            tds = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t))).strip() for t in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
            if len(tds) < 6: continue
            pm = re.search(r"\$([\d,]+(?:\.\d+)?)", tds[-1])
            if not pm: continue
            pr = float(pm.group(1).replace(",", ""))
            lid = "au-ps-" + aid
            if lid in seen or not 1 <= pr <= mx or classify(tds[1], int(pr))[0] == "skip": continue
            cand.append((aid, tds[1], int(round(pr)), tds[4].split(" updateTimeLeft")[0]))
        time.sleep(2)
    for aid, title, pr, left in cand:
        if reqs >= 40: break
        lid = "au-ps-" + aid
        if lid in seen: continue
        try: lp = get("https://www.publicsurplus.com/sms/auction/view?auc=" + aid); reqs += 1
        except Exception: continue
        time.sleep(2)
        m = re.search(r"Pick-up Location(.*?)Auction Contact", re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", lp))), re.S)
        loc = m.group(1) if m else ""
        cm = re.findall(r"([A-Za-z .'-]+),\s*FL\s*\d{5}", loc)
        place = (cm[-1].strip() + ", FL") if cm else ""
        if not place or not geo_text(place, lid): continue
        seen.add(lid); PRICE[lid] = pr
        rows.append(("https://www.publicsurplus.com/sms/auction/view?auc=" + aid, "%s (auction, %s left)" % (title.strip(), left), place, lid, "au"))

SALE_TIP = "Last afternoon of a sale is when leftovers go free or half price; ask politely before taking anything and never take from a property without the host's say-so."
def sales_events(max_events=60):
    """Upcoming estate sales (estatesales.net) and yard sales (yardsalesearch.com) in the scan areas, next 7 days, merged into events.json as kind 'sale'."""
    today = _dt.date.today(); horizon = today + _dt.timedelta(days=7); evs, reqs = [], 0
    def keep(sid, title, st, en, city, src):
        if en < today or st > horizon: return
        g = geo_text(city, sid)
        if not g: return
        import math
        def _mi(a, b, c, d): return 3959 * 2 * math.asin(math.sqrt(math.sin(math.radians(c - a) / 2) ** 2 + math.cos(math.radians(a)) * math.cos(math.radians(c)) * math.sin(math.radians(d - b) / 2) ** 2))
        if not any(_mi(g[0], g[1], x["lat"], x["lon"]) <= x["miles"] + 10 for x in CFG["scans"]): return
        evs.append({"id": sid, "kind": "sale", "title": title[:90], "start": st.isoformat(), "end": en.isoformat(), "la": g[0], "lo": g[1], "area": city, "tip": SALE_TIP, "src": src})
    for pth in CFG.get("estate_pages", ["Tampa-St-Petersburg", "Lakeland", "Sarasota-Bradenton"]):
        try: pg = get("https://www.estatesales.net/FL/" + pth); reqs += 1
        except Exception: continue
        for t in re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', pg, re.S):
            try: d = json.loads(t)
            except Exception: continue
            if not isinstance(d, dict) or d.get("@type") != "SaleEvent": continue
            try:
                a = d["location"]["address"]; st = _dt.date.fromisoformat(d["startDate"][:10]); en = _dt.date.fromisoformat((d.get("endDate") or d["startDate"])[:10])
                keep("es-" + d["url"].rstrip("/").split("/")[-1], "Estate sale: " + html.unescape(d["name"]), st, en, a.get("addressLocality", "") + ", FL", d["url"].replace(" ", "-"))
            except Exception: continue
        time.sleep(2)
    for z in CFG.get("yardsale_zips", ["33801", "33619", "34205"]):
        try: pg = get("https://www.yardsalesearch.com/garage-sales.html?week=0&zip=" + z); reqs += 1
        except Exception: continue
        txt = re.sub(r"\s+", " ", html.unescape(re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", pg, flags=re.S)))
        for m in re.finditer(r"Where:\s*(.*?)\s*When:\s*\w+, (\w+ \d+, \d{4})(?: - \w+, (\w+ \d+, \d{4}))?\s*Details:\s*(.{0,80})", txt):
            try:
                wh, a, b, det = m.groups(); st = _dt.datetime.strptime(a, "%b %d, %Y").date()
                en = _dt.datetime.strptime(b, "%b %d, %Y").date() if b else st
                cm = re.findall(r"([A-Za-z .'-]+?)\s*,\s*FL\b", wh); city = (cm[-1].strip() if cm else "") + ", FL"
                keep("ys-" + hashlib.md5((wh + a).encode()).hexdigest()[:10], "Yard sale, %s: %s" % (city[:-4], re.split(r"…|Read", det)[0].strip()[:50]), st, en, city, "https://www.yardsalesearch.com/garage-sales.html?week=0&zip=" + z)
            except Exception: continue
        time.sleep(2)
    seen_id = set(); out = []
    for e in sorted(evs, key=lambda e: e["start"]):
        if e["id"] in seen_id: continue
        seen_id.add(e["id"]); out.append(e)
    out = out[:max_events]
    try:
        cur = json.load(open("events.json", encoding="utf-8")) if os.path.exists("events.json") else {"events": [], "tips": []}
        cur["events"] = [e for e in cur.get("events", []) if e.get("kind") != "sale"] + out
        json.dump(cur, open("events.json", "w", encoding="utf-8"))
    except Exception: pass
    return len(out)

IMG = {}
SOURCES = {"craigslist": src_craigslist, "cheap": src_cheap, "offerup": src_offerup, "trashnothing": src_trashnothing, "freecycle": src_freecycle, "signed_in_sites": src_browser, "auctions": src_auctions}

def live_rows(status):
    rows, seen = [], set(); status["sources"] = {}
    for name, fn in SOURCES.items():
        n = len(rows)
        try: fn(seen, rows); status["sources"][name] = len(rows) - n
        except Exception as e: status["sources"][name] = "failed: " + str(e)[:80]
    return rows

# ---------- value estimates ----------
PRICES = CFG.get("scrap_prices", {})
RULE_W = [(r"washer|washing machine", 150, "steel"), (r"dryer", 120, "steel"), (r"fridge|refrigerator|freezer", 220, "steel"), (r"stove|oven|range", 150, "steel"),
          (r"dishwasher", 80, "steel"), (r"microwave", 30, "steel"), (r"water heater", 110, "steel"), (r"grill|smoker", 60, "steel"), (r"treadmill", 200, "steel"),
          (r"filing cabinet", 50, "steel"), (r"shelving", 80, "steel"), (r"mower", 60, "steel"), (r"bed ?frame|headboard", 40, "steel"), (r"cages?", 40, "steel"),
          (r"copper", 15, "copper"), (r"alumin", 20, "aluminum"), (r"stainless", 40, "stainless"), (r"\btvs?\b|monitor|printer|copier", 30, "ewaste")]
EST_PROMPT = """You estimate what a free second-hand item is worth to someone who hauls things away to resell or scrap, in Florida.
Listing title: "%s"
Give typical real-world numbers for this KIND of item, not zeros:
- resale_low: dollars it sells for locally as-is / untested (integer; 0 only if nobody buys this kind of thing used)
- resale_high: dollars a clean working one sells for locally, used (integer)
- weight_lb: typical total weight of the item in pounds if it went to a scrap yard (integer; 0 only for non-metal things like wood, books, clothes)
- metal: main scrap metal: "steel", "copper", "aluminum", "stainless", "ewaste" (electronics) or "none"
- confidence: "high" if the title names a specific item, "medium" if it names a kind of item, "low" if vague
- why: under 12 words
Examples: washing machine -> {"resale_low":20,"resale_high":120,"weight_lb":150,"metal":"steel","confidence":"medium","why":"common appliance, steady used demand"}
aluminum boat no motor -> {"resale_low":150,"resale_high":600,"weight_lb":250,"metal":"aluminum","confidence":"medium","why":"small boats resell; hull is aluminum"}
"curb alert" -> {"resale_low":0,"resale_high":0,"weight_lb":0,"metal":"none","confidence":"low","why":"no item named"}
Reply with one JSON object only."""

def gpu_busy():
    """True while a game or other heavy GPU work is running: the value AI then waits, so it never competes with priority use."""
    try:
        import subprocess
        out = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,memory.total", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=10, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
        util, used, total = [float(x) for x in out.strip().splitlines()[0].split(",")]
        ollama_on_gpu = 0.0
        try:
            ps = json.loads(urllib.request.urlopen("http://localhost:11434/api/ps", timeout=5).read())
            ollama_on_gpu = sum(m.get("size_vram", 0) for m in ps.get("models", [])) / 1048576
        except Exception: pass
        other = used - ollama_on_gpu
        return util >= CFG.get("gpu_busy_util", 40) and ollama_on_gpu == 0 or other > total - 6500
    except Exception:
        return False

def llm_estimate(title):
    body = {"model": CFG.get("estimate_model", "qwen3.5:9b"), "stream": False, "format": "json", "think": False, "keep_alive": "2m",
            "options": {"temperature": 0, "num_predict": 160}, "messages": [{"role": "user", "content": EST_PROMPT % title.replace('"', "'")}]}
    req = urllib.request.Request("http://localhost:11434/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    out = json.loads(urllib.request.urlopen(req, timeout=45).read())["message"]["content"]
    j = json.loads(out)
    num = lambda k: max(0, min(20000, int(float(j.get(k) or 0))))
    return {"rl": num("resale_low"), "rh": max(num("resale_low"), num("resale_high")), "w": min(num("weight_lb"), 5000),
            "m": j.get("metal") if j.get("metal") in PRICES else "none", "cf": j.get("confidence") if j.get("confidence") in ("low", "medium", "high") else "low",
            "why": str(j.get("why", ""))[:80], "by": "ai"}

RULE_R = [(r"riding mower|lawn tractor", 150, 600), (r"golf cart", 400, 1500), (r"camper|travel trailer", 300, 1500), (r"utility trailer|trailer", 200, 900),
          (r"boat", 150, 800), (r"power chair|mobility scooter|wheelchair", 100, 500), (r"hospital bed", 50, 250), (r"shed", 150, 700),
          (r"hot tub|spa\b", 0, 300), (r"treadmill|elliptical|home gym|exercise bike|weight bench|gym", 40, 250), (r"pressure washer|generator", 40, 200),
          (r"mower", 30, 150), (r"chain ?saw|leaf blower|trimmer|weed eater", 20, 90), (r"tools?\b|drill|saw\b|compressor|welder", 20, 150),
          (r"\bbikes?\b|bicycles?", 25, 120), (r"kayak|paddle ?board|canoe", 60, 250), (r"grill|smoker", 20, 120),
          (r"refrigerator|fridge|freezer", 40, 250), (r"washer|dryer|washing machine", 25, 175), (r"stove|range|oven", 30, 175), (r"dishwasher", 15, 80),
          (r"\btvs?\b|television|sony|vizio|samsung tv", 15, 90), (r"monitor", 10, 40), (r"receiver|amplifier|speaker", 20, 120), (r"printer|copier", 0, 40),
          (r"network|switch|router|access point|camera", 10, 80), (r"laptop|computer|\bpc\b|xbox|playstation|ps[345]|nintendo", 30, 200),
          (r"vinyl|records", 20, 150), (r"piano|organ", 0, 0), (r"dresser|cabinet|hutch|desk|table", 10, 80), (r"pallets?", 0, 10), (r"tires?", 0, 40)]

def rule_estimate(title):
    t = title.lower()
    w, m = 0, "none"
    for rx, ww, mm in RULE_W:
        if re.search(rx, t): w, m = ww, mm; break
    rl = rh = 0
    for rx, a, b in RULE_R:
        if re.search(rx, t): rl, rh = a, b; break
    if not w and not rh: return None
    return {"rl": rl, "rh": rh, "w": w, "m": m, "cf": "low", "why": "typical price and weight for this kind of item", "by": "rule"}

AI_NOTE = {}
def sold_factors():
    """Learn from what Austin actually sold things for (../sold.json, kept on the PC only): per-category
    median of sold price / our estimate, once there are 3+ sales in that category (5+ for the overall factor)."""
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sold.json")
    try: rows = [r for r in json.load(open(p)) if r.get("est", 0) > 0 and r.get("sold") is not None]
    except Exception: return {}
    med = lambda xs: sorted(xs)[len(xs) // 2]
    clamp = lambda f: round(max(0.4, min(2.5, f)), 2)
    out, by = {}, {}
    for r in rows: by.setdefault(r.get("c") or "other", []).append(r["sold"] / r["est"])
    for c, xs in by.items():
        if len(xs) >= 3: out[c] = clamp(med(xs))
    allx = [x for xs in by.values() for x in xs]
    if len(allx) >= 5: out["*"] = clamp(med(allx))
    return out

def add_values(items, seed):
    CAL = sold_factors()
    cache = json.load(open("est.json")) if os.path.exists("est.json") else {}
    budget, ai_ok, done = CFG.get("max_estimates_per_run", 30), not seed, 0
    if ai_ok and gpu_busy(): ai_ok = False; AI_NOTE["note"] = "paused: GPU busy (game or other heavy work running)"
    for it in sorted(items, key=lambda i: -i["s"]):
        e = cache.get(it["id"])
        if not e and ai_ok and it["s"] >= 3 and done < budget:
            try: e = llm_estimate(it["t"]); done += 1
            except Exception as ex:
                ai_ok = False; AI_NOTE["note"] = "skipped: local model too slow or not running"   # try again next scan
        if not e: e = rule_estimate(it["t"])
        if not e: continue
        if e.get("by") == "ai": cache[it["id"]] = e
        # mixed items are not solid metal: a heavy "copper" item (AC unit, motor, appliance) is mostly steel
        _w, _m = e["w"] or 0, e["m"]
        if _m == "copper" and _w > 25:
            sc = round(_w * (0.12 * PRICES.get("copper", 0) + 0.88 * PRICES.get("steel", 0)))
        elif _m == "aluminum" and _w > 60:
            sc = round(_w * (0.30 * PRICES.get("aluminum", 0) + 0.70 * PRICES.get("steel", 0)))
        else:
            sc = round(_w * PRICES.get(_m, 0))
        f = CAL.get(it.get("c") or "other", CAL.get("*", 1))
        v = {"rl": round(e["rl"] * f), "rh": round(e["rh"] * f), "sc": sc, "cf": e["cf"], "why": e["why"], "by": e["by"]}
        if f != 1: v["cal"] = f   # adjusted by your own sale prices
        if e["w"] and e["m"] != "none": v["w"], v["m"] = e["w"], e["m"]
        v["best"] = max(sc, v["rl"])   # conservative: scrap value or the as-is resale figure, whichever is higher
        it["v"] = v
    live = {i["id"] for i in items}
    json.dump({k: v for k, v in cache.items() if k in live}, open("est.json", "w"))
    return done

def main():
    seed = sys.argv[2] if len(sys.argv) > 2 and sys.argv[1] == "--seed" else None
    old = {x["id"]: x for x in json.load(open("listings.json"))["items"]} if os.path.exists("listings.json") else {}
    exact = json.load(open("exact.json")) if os.path.exists("exact.json") else {}
    status = {"ok": True, "at": NOW, "source": "seed" if seed else "live"}
    try:
        if seed:
            rows = []
            for ln in open(seed):
                if "|" not in ln: continue
                p, t, h = [x.strip() for x in ln.rstrip("\n").split("|", 2)]
                rows.append(("https://www.craigslist.org/view/d/" + p, t, h, p.split("/")[-1], "cl"))
        else:
            rows = live_rows(status)
            if len(rows) < 20: raise RuntimeError(f"only {len(rows)} listings parsed")
    except Exception as e:
        status.update(ok=False, error=str(e)[:200]); json.dump(status, open("status.json", "w")); print("SCAN FAILED", e); return
    items, lookups = [], 0
    norm = lambda t: re.sub(r"[^a-z]+", " ", t.lower()).strip()[:40]
    flood = {}
    for r in rows: flood[norm(r[1])] = flood.get(norm(r[1]), 0) + 1
    dropped = {"biz": 0, "notfree": 0}
    try: nfchk = json.load(open("ou_check.json")) if os.path.exists("ou_check.json") else {}
    except Exception: nfchk = {}
    for url, title, hood, lid, src in rows:
        cat, score = classify(title, PRICE.get(lid, 0))
        if cat == "skip": continue
        if (nfchk.get(lid) or {}).get("nf"): dropped["notfree"] += 1; continue   # description says it is for sale, trade or gone
        k = kind(title, flood.get(norm(title), 0))
        if k == "biz": dropped["biz"] += 1; continue
        it = {"id": lid, "t": title[:110], "h": hood[:60], "u": url, "c": cat, "s": score, "src": src, "first": old.get(lid, {}).get("first", NOW)}
        if BPOSTED.get(lid): it["posted"] = BPOSTED[lid]
        ex = exact.get(lid)
        if (not ex or "addr" not in ex) and not seed and src == "cl" and score >= 3 and lookups < CFG.get("max_detail_lookups", 25):
            lookups += 1
            try:   # one polite look at the posting for its map pin and post date
                pg = get(url); time.sleep(2)
                la = re.search(r'data-latitude="([-\d.]+)"', pg); lo = re.search(r'data-longitude="([-\d.]+)"', pg)
                dt = re.search(r'datetime="([^"]+)"', pg)
                im = re.search(r'https://images\.craigslist\.org/[\w_]+_(?:300x300|600x450)\.jpg', pg)
                ad = re.search(r'<div class="mapaddress">\s*(.*?)\s*(?:<|$)', pg, re.S)
                body = html.unescape(re.sub(r"<[^>]+>", " ", (re.search(r'<section id="postingbody">(.*?)</section>', pg, re.S) or re.search(r"(.{0})", "")).group(1) or ""))
                ph = re.search(r"(?:\+?1[\s.-]?)?\(?\b\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}\b", body)
                addr = html.unescape(ad.group(1)).strip() if ad else ""
                if addr.lower() in ("google map", ""): addr = ""
                if la and lo: ex = exact[lid] = {"la": float(la.group(1)), "lo": float(lo.group(1)), "posted": dt.group(1)[:16] if dt else "", "img": im.group(0) if im else "",
                                                 "addr": addr[:80], "ph": ph.group(0) if ph and not re.search(r"text only|no calls", body, re.I) else "",
                                                 "txt": bool(re.search(r"text only|text me|no calls", body, re.I))}
            except Exception: pass
        if ex:
            it.update(la=ex["la"], lo=ex["lo"], px="exact")
            for k in ("posted", "n", "s", "img", "addr", "ph", "txt"):
                if ex.get(k): it[k] = ex[k]
        else:
            g = (area_geo(url.replace("https://", ""), hood, lid) if src == "cl" else None) or geo_text(hood, lid)
            if not g and src == "nd": g = geo_text(CFG.get("home_area", "lakeland"), lid)
            if not g and src == "fc": g = geo_text(hood.split(",")[-1], lid)
            if not g: continue
            it.update(la=g[0], lo=g[1], px="area")
        if IMG.get(lid): it["img"] = IMG[lid]
        if PRICE.get(lid): it["p"] = PRICE[lid]
        if k: it["k"] = k
        items.append(it)
    live_ids = {r[3] for r in rows}
    json.dump({k: v for k, v in exact.items() if k in live_ids or seed}, open("exact.json", "w"), indent=0)
    status["estimated_this_run"] = add_values(items, seed)
    # a priced listing stays only when the cautious value (scrap, or as-is resale) clearly beats the asking price
    mult, minp, n0 = CFG.get("deal_min_multiple", 2.5), CFG.get("deal_min_profit", 40), len(items)
    def _deal(i):
        if not i.get("p"): return True
        v = i.get("v")
        if not v or i["p"] < 10: return False
        r = v["best"] / i["p"]
        if v.get("by") == "rule": return mult <= r <= 8     # a rule value 20x the price means the title is a part, not the item
        return r >= mult and v["best"] - i["p"] >= minp
    items = [i for i in items if _deal(i)]
    status["dropped_weak_deals"] = n0 - len(items)
    if AI_NOTE: status["ai_note"] = AI_NOTE["note"]
    status["ai_backlog"] = sum(1 for i in items if i["s"] >= 3 and (i.get("v") or {}).get("by") != "ai")
    try: status["signed_in"] = json.load(open("browser_rows.json", encoding="utf-8")).get("status", {})
    except Exception: pass
    status["dropped_ads"] = dropped["biz"]
    status["dropped_not_free"] = dropped["notfree"]
    status["desc_checked"] = sum(1 for i in items if i.get("src") == "ou" and i["id"] in nfchk)
    status["by_price"] = {"free": sum(1 for i in items if not i.get("p")), "cheap": sum(1 for i in items if i.get("p"))}
    status["by_source"] = {k: sum(1 for i in items if i.get("src") == k) for k in ("cl", "ou", "tn", "fb", "nd", "fc", "au")}
    try: status["sale_events"] = sales_events() if not seed else 0
    except Exception as e: status["sale_events"] = "failed: " + str(e)[:80]
    json.dump({"scanned": NOW, "count": len(items), "prices": PRICES, "items": items}, open("listings.json", "w"), separators=(",", ":"))
    status["count"] = len(items); json.dump(status, open("status.json", "w"))
    print("wrote", len(items), "items;", lookups, "detail lookups")

if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--esttest":
        for t in sys.argv[2:]: print(t, "->", llm_estimate(t))
    else:
        main()
