#!/usr/bin/env python3
"""Build The Seax's static pages from edition.json.

Run from anywhere:  python3 tools/build.py   (options: --briefing-now, --out DIR)

Writes, inside the repository:
  story/<id>/index.html    one page per story, kept after the story leaves the edition
  data/archive.json        index of every story page ever built
  about/index.html         about, contact and corrections page
  briefing/<date>/         the daily "Essex at 7" briefing (made once a day, 06:30 to 12:00 UK)
  briefing/index.html      latest briefing
  briefing.xml             RSS feed of briefings (for RSS-to-email)
  feed.xml                 RSS feed of the latest stories
  sitemap.xml, news-sitemap.xml
  index.html               only the config block between <!--seax-config--> markers

Uses only the Python standard library. Never touches edition.json.
"""
import time, json, os, re, sys, html, shutil, argparse, math
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from email.utils import format_datetime
from urllib.parse import urlparse, quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UK = ZoneInfo("Europe/London")
CFG = json.load(open(os.path.join(ROOT, "tools", "site.json"), encoding="utf-8"))
# Public email addresses on theseax.com (owner's choice, 12 Nov 2026); every one forwards to the newsroom inbox
MAILS = {"info": "info@theseax.com", "news": "news@theseax.com", "sport": "sport@theseax.com", "events": "events@theseax.com",
         "community": "community@theseax.com", "corrections": "corrections@theseax.com", "editor": "editor@theseax.com"}
MAILS.update(CFG.get("emails") or {})
def mlink(key, subject=""):
    a = MAILS[key]
    return f'<a href="mailto:{a}' + ("?subject=" + quote(subject) if subject else "") + f'">{a}</a>'
SITE = CFG["site"].rstrip("/")
SAME_AS = [u for u in (CFG.get("facebookPage"), CFG.get("xAccount"), CFG.get("whatsappChannel")) if u]
NOW = datetime.now(timezone.utc)

E = lambda s: html.escape(str(s if s is not None else ""), quote=True)

# ---------- helpers ----------
ICON_COLOUR = {
    "news": "#3a3f4b", "police": "#1d4e9e", "court": "#3c3a7a", "crime": "#1d4e9e", "appeal": "#1d4e9e", "tribute": "#55596a",
    "council": "#1b2a44", "fire": "#b3122b", "ambulance": "#1d7448", "health": "#1d7448", "business": "#8a6414", "retail": "#8a6414",
    "halloween": "#a8501a", "history": "#6b5638", "football": "#0f5b84", "racing": "#0f5b84", "cricket": "#0f5b84", "sport": "#0f5b84",
    "community": "#1a6e6b", "charity": "#1a6e6b", "volunteering": "#1a6e6b", "wildlife": "#3a6b34", "environment": "#2b6e60",
    "transport": "#344559", "weather": "#356f9f", "whatson": "#8f1546", "property": "#7a5228", "education": "#3a4a8f",
}
CARD_FOR = {
    "police": "police", "crime": "police", "appeal": "police", "court": "court", "council": "council", "politics": "council",
    "fire": "fire", "ambulance": "health", "health": "health", "business": "business", "retail": "business", "property": "property",
    "transport": "transport", "weather": "weather", "community": "community", "charity": "community", "volunteering": "community",
    "tribute": "community", "wildlife": "environment", "environment": "environment", "whatson": "whatson", "halloween": "whatson",
    "history": "history", "education": "education", "football": "football", "cricket": "cricket", "racing": "racing", "sport": "sport",
}
TAG_ICON = {"police": "police", "crime": "police", "court": "court", "appeal": "appeal", "tribute": "tribute", "council": "council",
            "politics": "council", "environment": "environment", "business": "business", "health": "health", "transport": "transport",
            "property": "property", "education": "education", "history": "history", "what's on": "whatson", "halloween": "halloween",
            "community": "community", "charity": "charity", "volunteering": "volunteering", "wildlife": "wildlife", "fire": "fire",
            "ambulance": "ambulance", "football": "football", "cricket": "cricket", "racing": "racing", "sport": "sport",
            "ice hockey": "sport", "rugby": "sport"}
SECTION_LABEL = {"news": "News", "sport": "Sport", "official": "Public Services", "courts": "Courts",
                 "community": "Community", "features": "Features", "councilwatch": "Council Watch"}

def icon_of(it, sec):
    if sec == "councilwatch":
        return "council"
    ic = str(it.get("icon") or "").lower()
    if ic in ICON_COLOUR:
        return ic
    tag = str(it.get("tag") or "").lower()
    if tag in TAG_ICON:
        return TAG_ICON[tag]
    if sec == "sport":
        return "sport"
    return "news"

ROAD_OG = [("a130", re.compile(r"\bA130\b")), ("a127", re.compile(r"\bA127\b")),
           ("a13", re.compile(r"\bA13\b")), ("a12", re.compile(r"\bA12\b")),
           ("a414", re.compile(r"\bA414\b")), ("m11", re.compile(r"\bM11\b")),
           ("m25", re.compile(r"\bM25\b"))]  # stories about these roads share their road sign

def road_of(it):
    """The first road named in the headline, else the summary, else the place (same rule as the page)."""
    for t in (it.get("headline"), it.get("summary"), it.get("place")):
        hits = [(m.start(), key) for key, rx in ROAD_OG for m in [rx.search(str(t or ""))] if m]
        if hits:
            return min(hits)[1]
    return None

# hospital stories share the owner's hospital photo (img/topics/hospital.jpg; share card img/og/hospital.jpg).
# Same rule as the page: a health story that mentions a hospital or A&E, or any story (not police, crime,
# court, appeal, tribute or fire) with a hospital or A&E in its headline.
HOSPITAL_RX = re.compile(r"\bhospitals?\b|\bA&E\b", re.I)
HOSPITAL_SKIP = {"police", "crime", "court", "appeal", "tribute", "fire"}
# police, crime and appeal stories share the owner's blue lights photo (img/topics/bluelights.jpg; share card
# img/og/bluelights.jpg). Same rule as the page's isPoliceStory: icon police, crime or appeal, or tag Police unless
# the icon is court, tribute, fire or ambulance.
POLICE_ICONS = {"police", "crime", "appeal"}
POLICE_TAG_SKIP = {"court", "tribute", "fire", "ambulance"}
# stories about police policy and politics keep the map (same as the page's POLICE_POLICY_RX)
POLICE_POLICY_RX = re.compile(r"\b(commissioners?|PFCC|mergers?|mega[ -]force|budgets?|precept|council tax|HMICFRS|inspections?|inspectorate)\b", re.I)
POLICE_PHOTOS = ["bluelights", "bluelights-2"]  # img/topics/<name>.jpg and share cards img/og/<name>.jpg, rotated like the page
POLICE_PICK = {}
OG_JPG = {"chelmsfordcathedral", "ambulance", "tiptree", "tiptree-2", "statefayre", "christmas-2", "christmas-3", "christmas-chelmsford", "hospital", "bluelights", "bluelights-2", "fireengine", "countyhall", "harlowcouncil-1", "harlowcouncil-2", "fog", "zoo", "stansted-1", "stansted-2", "stansted-3", "gaswork", "datacentre", "remembrance", "food", "harlowcollege", "colchestercastle", "christmas", "c2c", "mersea-1", "mersea-2", "mersea-3", "bus", "pool", "homeless", "dental", "rosecrown", "greateranglia", "liverpoolst", "postoffice", "security", "historybooks", "southendfireworks", "frinton", "elizabethline"}
LIBRARY_PHOTOS = POLICE_PHOTOS + ["chelmsfordcathedral", "fireengine", "ambulance", "tiptree", "tiptree-2", "statefayre", "christmas-2", "christmas-3", "christmas-chelmsford", "countyhall", "harlowcouncil-1", "harlowcouncil-2", "fog", "zoo", "stansted-1", "stansted-2", "stansted-3", "gaswork", "datacentre", "remembrance", "food", "harlowcollege", "colchestercastle", "christmas", "c2c", "mersea-1", "mersea-2", "mersea-3", "bus", "pool", "homeless", "dental", "rosecrown", "greateranglia", "liverpoolst", "postoffice", "security", "historybooks", "southendfireworks", "frinton", "elizabethline"]  # owner's library photos shown on story pages
LIBRARY_ALT = {"chelmsfordcathedral": "Chelmsford Cathedral at night, lit purple with Christmas stars", "rosecrown": "the white-painted front of the Rose and Crown pub in Writtle, with hanging baskets", "dental": "a young patient with braces having a check-up at the dentist", "greateranglia": "a Great British Railways Anglia train in blue livery at a station platform", "liverpoolst": "the departures board and busy concourse at London Liverpool Street station", "ambulance": "an ambulance with blue lights", "statefayre": "the State Fayre 2027 festival logo over a crowd at Hylands Park", "tiptree": "the Wilkin & Sons Tiptree sign", "tiptree-2": "the Wilkin & Sons Tiptree sign", "christmas-2": "a lit Christmas tree", "christmas-3": "a Christmas tree covered in warm white lights", "christmas-chelmsford": "the lit Christmas tree in Chelmsford High Street, with festive lights across the street", "fog": "fog over a footpath and flats at dusk", "fireengine": "a fire engine", "countyhall": "County Hall, Chelmsford, home of Essex County Council", "harlowcouncil-1": "an aerial view of Harlow town centre, with Terminus House and building work under way", "harlowcouncil-2": "the blue and white tiled clock in Harlow town centre, with Terminus House behind", "zoo": "visitors watching elephants at Colchester Zoo", "stansted-1": "check-in desks at London Stansted Airport", "stansted-2": "the terminal concourse at London Stansted Airport", "stansted-3": "a bus outside the terminal at London Stansted Airport", "gaswork": "a worker fitting yellow gas pipe in a trench", "datacentre": "server racks in a data centre", "remembrance": "poppy wreaths laid at a war memorial", "food": "a plate of roast chicken, grains and roasted vegetables", "harlowcollege": "the entrance to Harlow College", "colchestercastle": "Colchester Castle, the Norman keep, in sunshine", "christmas": "red Christmas baubles on a fir garland", "c2c": "a c2c train in white and magenta livery near Ripple Lane, Barking", "mersea-1": "pastel beach huts on the sand at West Mersea", "mersea-2": "a long row of pastel beach huts on West Mersea beach", "mersea-3": "the sandy beach and the Blackwater estuary at West Mersea", "bus": "inside a bus, with a red stop button on a yellow pole", "homeless": "a man in a woolly hat sitting on a pavement, seen from behind", "pool": "an indoor swimming pool with lane ropes and steps", "postoffice": "the counters inside a Post Office branch, with queue barriers in front", "security": "two security patrol officers in red hi-vis vests walking along a town centre high street", "historybooks": "a shelf of Essex local history books", "southendfireworks": "a golden firework burst over the Thames off Southend seafront at night", "frinton": "a dog running across the wet sand at sunset, with beach huts along the seafront at Frinton and Walton", "elizabethline": "an Elizabeth line roundel sign at a station"}
# Essex County Council stories use the owner's photo of County Hall, Chelmsford (owner's rule, Nov 2026), ahead of
# stock, town and map art. Road signs, police and fire photos still win. Same rule as the page's isCountyHallStory.
ECC_RX = re.compile(r"\bEssex County Council\b|\bCounty Hall\b", re.I)

def og_path(card):
    return f"/img/og/{card}.jpg" if card in OG_JPG else f"/img/og/{card}.png"

def is_hospital(it, sec):
    if sec == "sport":
        return False
    ic = icon_of(it, sec)
    if ic in HOSPITAL_SKIP:
        return False
    if is_road_incident(it, sec):
        return False
    head_ = str(it.get("headline") or "")
    both = head_ + " " + str(it.get("summary") or "")
    return bool(HOSPITAL_RX.search(head_) or (ic == "health" and HOSPITAL_RX.search(both)))

# road crashes and emergency road closures always use the blue lights photo (owner's rule, Nov 2026); planned
# closures (roadworks, parades, events) do not. Same rule as the page's isRoadIncident.
ROAD_CRASH_RX = re.compile(r"\b(crash(es|ed)?|collisions?|collided|accidents?|smash(es|ed)?|overturned|jack-?knifed|pile-?up|hit by an? (car|van|lorry|vehicle|bus)|(pedestrian|cyclist|motorcyclist|biker|driver) (was |is |has been )?(seriously |critically |badly |fatally )?(hit|struck|killed|injured|hurt|dies|died))\b", re.I)
ROAD_CLOSE_RX = re.compile(r"\b(closed|closures?|shut|blocked|reopen(s|ed)?|cordon(ed)?|diversions?|tailbacks?|queues?)\b", re.I)
ROAD_PLANNED_RX = re.compile(r"\b(road ?works?|works|resurfacing|maintenance|repairs?|parades?|remembrance|festival|events?|marathon|race|fun ?run|carnival|market|lights switch-on)\b", re.I)
ROAD_EMERGENCY_RX = re.compile(r"\b(police|emergency|incident|serious|ambulance|air ambulance|investigation)\b", re.I)

def is_road_incident(it, sec):
    if sec == "sport":
        return False
    ic, tag = icon_of(it, sec), str(it.get("tag") or "").lower()
    if ic in {"court", "tribute", "fire", "health"}:
        return False
    h = str(it.get("headline") or "")
    both = h + " " + str(it.get("summary") or "")
    if ROAD_CRASH_RX.search(h):
        return True
    if not (ic == "transport" or tag in {"transport", "travel", "police"} or ic == "police"):
        return False
    if ROAD_CRASH_RX.search(both):
        return True
    return bool(ROAD_CLOSE_RX.search(h) and ROAD_EMERGENCY_RX.search(both) and not ROAD_PLANNED_RX.search(h))

def is_police(it, sec):
    if sec == "sport":
        return False
    if POLICE_POLICY_RX.search(str(it.get("headline") or "")):
        return False
    if is_road_incident(it, sec):
        return True
    ic = icon_of(it, sec)
    if ic in POLICE_ICONS:
        return True
    return str(it.get("tag") or "").lower() == "police" and ic not in POLICE_TAG_SKIP

def pick_police(ed):
    """Same rotation as the page's policePhotoSrc: newest first across stories and official items, a variant
    from the id's hash, never the same as the police story just before it."""
    POLICE_PICK.clear()
    def tm(x):
        ts = [t.timestamp() for t in (parse_t(x.get("updated")), parse_t(x.get("time"))) if t]
        return max(ts) if ts else 0
    items = [(("news" if i < len(ed.get("stories") or []) else "official"), x)
             for i, x in enumerate((ed.get("stories") or []) + (ed.get("official") or [])) if isinstance(x, dict) and x.get("id")]
    items.sort(key=lambda p: -tm(p[1]))
    n, prev = len(POLICE_PHOTOS), -1
    for sec, x in items:
        if not is_police(x, sec):
            continue
        h = 0
        for c in str(x["id"]):
            h = (h * 31 + ord(c)) & 0xFFFFFFFF
        v = h % n
        if v == prev:
            v = (v + 1) % n
        POLICE_PICK[x["id"]] = v
        prev = v

def police_photo(it):
    return POLICE_PHOTOS[POLICE_PICK.get(it.get("id"), 0) % len(POLICE_PHOTOS)]

def is_fire(it, sec):
    """Fire stories use the owner's fire engine photo (same rule as the page's isFireStory)."""
    if sec == "sport" or POLICE_POLICY_RX.search(str(it.get("headline") or "")):
        return False
    return icon_of(it, sec) == "fire" or str(it.get("tag") or "").lower() == "fire"

# Ambulance stories use the owner's ambulance photo (owner's rule, 11 Nov 2026): icon or tag "ambulance", or a headline
# naming an ambulance or paramedics. Road crashes keep the police photo; air ambulance (helicopter) stories keep their
# usual art. Checked ahead of County Hall, hospital and stock art. Same rule as the page's isAmbulanceStory.
AMB_RX = re.compile(r"\bambulances?\b|\bparamedics?\b|\bEEAST\b", re.I)
AIR_AMB_RX = re.compile(r"\bair ambulance", re.I)

def is_ambulance(it, sec):
    if sec in ("sport", "councilwatch") or is_police(it, sec) or is_fire(it, sec):
        return False
    h = str(it.get("headline") or "")
    if AIR_AMB_RX.search(h):
        return False
    return icon_of(it, sec) == "ambulance" or str(it.get("tag") or "").lower() == "ambulance" or bool(AMB_RX.search(h))

# Tiptree jam (Wilkin & Sons) stories rotate the owner's two photos of the Wilkin & Sons Tiptree sign (owner's rule,
# 11 Nov 2026). Only stories about the company: Tiptree the village alone does not count. Police and fire stories keep
# their own photos. Same rule as the page's isTiptreeStory.
TIPTREE_RX = re.compile(r"\bWilkin(\s*(&|and)\s*Sons|'s)\b|\bTiptree (jams?|preserves|tea ?rooms?|jam museum|jam factory)\b|\bTiptree\b.{0,60}(?<!traffic )\bjams?\b|(?<!traffic )\bjams?\b.{0,60}\bTiptree\b", re.I)
TIPTREE_PHOTOS = ["tiptree", "tiptree-2"]

def is_tiptree(it, sec):
    if sec in ("sport", "councilwatch") or is_police(it, sec) or is_fire(it, sec) or is_ambulance(it, sec):
        return False
    h = host(it.get("url"))
    if h == "tiptree.com" or h.endswith(".tiptree.com"):
        return True
    return bool(TIPTREE_RX.search(" ".join(str(it.get(k) or "") for k in ("headline", "summary", "org"))))

# State Fayre (Hylands Park, Chelmsford) festival stories show the owner's State Fayre 2027 photo (owner's rule,
# 11 Nov 2026). Police, fire and ambulance stories keep their own photos. Same rule as the page's isStateFayreStory.
STATEFAYRE_RX = re.compile(r"\bState Fayre\b", re.I)

def is_statefayre(it, sec):
    if sec in ("sport", "councilwatch") or is_police(it, sec) or is_fire(it, sec) or is_ambulance(it, sec):
        return False
    return bool(STATEFAYRE_RX.search(" ".join(str(it.get(k) or "") for k in ("headline", "summary", "org", "title"))))

def id_pick(it, photos):
    h = 0
    for c in str(it.get("id") or ""):
        h = (h * 31 + ord(c)) & 0xFFFFFFFF
    return photos[h % len(photos)]

# Harlow Council stories use the owner's two Harlow town centre pictures (stills from Harlow Council's own video;
# owner's rule, 23 Nov 2026), rotated by story id, in the same slot as County Hall. Same rule as the page's isHarlowCouncilStory.
HARLOW_COUNCIL_RX = re.compile(r"\bHarlow (?:District )?Council\b", re.I)
HARLOW_COUNCIL_PHOTOS = ["harlowcouncil-1", "harlowcouncil-2"]

def is_harlow_council(it, sec):
    if sec == "sport" or is_police(it, sec) or is_fire(it, sec):
        return False
    if sec == "councilwatch":
        return str(it.get("council") or "").lower() == "harlow"
    h = host(it.get("url"))
    if h == "harlow.gov.uk" or h.endswith(".harlow.gov.uk"):
        return True
    if HARLOW_COUNCIL_RX.search(" ".join(str(it.get(k) or "") for k in ("headline", "source", "org"))):
        return True
    return (icon_of(it, sec) == "council" or str(it.get("tag") or "").lower() in ("politics", "council")) and \
        bool(HARLOW_COUNCIL_RX.search(" ".join([str(it.get("summary") or "")] + [str(p) for p in (it.get("body") if isinstance(it.get("body"), list) else [])])))

def is_county_hall(it, sec):
    if sec == "sport" or is_police(it, sec) or is_fire(it, sec):
        return False
    if sec == "councilwatch":
        return str(it.get("council") or "").lower() == "essex"
    h = host(it.get("url"))
    if h == "essex.gov.uk" or h.endswith(".essex.gov.uk"):
        return True
    if ECC_RX.search(" ".join(str(it.get(k) or "") for k in ("headline", "source", "org"))):
        return True
    return (icon_of(it, sec) == "council" or str(it.get("tag") or "").lower() in ("politics", "council")) and \
        bool(ECC_RX.search(str(it.get("summary") or "")))

# Harlow College stories use the owner's photo of the college entrance (owner's rule, Nov 2026), ahead of stock, town
# and map art; road signs, police and fire photos still win, like County Hall. Same rule as the page's isHarlowCollegeStory.
HCOL_RX = re.compile(r"\bHarlow College\b")  # case-sensitive: "Harlow college" can mean another college in the town
HCOL_NOT_RX = re.compile(r"\bGibberd\b", re.I)

def is_harlow_college(it, sec):
    if sec in ("sport", "councilwatch") or is_police(it, sec) or is_fire(it, sec):
        return False
    h = host(it.get("url"))
    if h == "harlow-college.ac.uk" or h.endswith(".harlow-college.ac.uk"):
        return True
    t = " ".join(str(it.get(k) or "") for k in ("headline", "source", "org", "summary"))
    return bool(HCOL_RX.search(t) and not HCOL_NOT_RX.search(t))

# Colchester Castle stories use the owner's photo of the castle (owner's rule, 14 Nov 2026), ahead of Commons, stock,
# town and map art; road signs, police and fire photos still win, as for Harlow College. Same rule as the page's
# isColchesterCastleStory.
CCAS_RX = re.compile(r"\bColchester Castle\b", re.I)

def is_colchester_castle(it, sec):
    if sec in ("sport", "councilwatch") or is_police(it, sec) or is_fire(it, sec):
        return False
    if CCAS_RX.search(str(it.get("commons") or "")):
        return True
    t = " ".join(str(it.get(k) or "") for k in ("headline", "source", "org", "summary", "place"))
    return bool(CCAS_RX.search(t))

# Fog stories use the owner's fog photo (owner's rule, Nov 2026) on story pages and share cards, ahead of road signs,
# weather cards, stock, town and map art; sport, police and fire stories keep their own. Same rule as the page's isFogStory.
FOG_RX = re.compile(r"\bfog(gy|s|bound)?\b|\bmist(y)?\b", re.I)
BRAIN_FOG_RX = re.compile(r"brain[- ]fog", re.I)
WX_BEFORE_FOG_RX = re.compile(r"\bflood(s|ing|ed)?\b|flood warning|flood alert|\bstorm|thunder|lightning|\bsnow|\bice\b|\bicy\b|frost|freez|gritt", re.I)

def is_fog(it, sec):
    if sec == "sport" or is_police(it, sec) or is_fire(it, sec):
        return False
    if str(it.get("wx") or "").lower() == "fog":
        return True
    head, summ = str(it.get("headline") or ""), str(it.get("summary") or "")
    if any(rx.search(head) for _, rx in ROAD_OG):
        return False  # fog on a named road (e.g. M25 lanes shut in fog) shows that road's sign (owner's rule)
    if FOG_RX.search(head) and not BRAIN_FOG_RX.search(head):
        return True
    weatherish = icon_of(it, sec) in ("weather", "environment") or str(it.get("tag") or "").lower() == "weather"
    pts = " ".join(str(x) for x in (it.get("points") or []))
    return weatherish and bool(FOG_RX.search(summ)) and not BRAIN_FOG_RX.search(summ) and \
        not WX_BEFORE_FOG_RX.search(" ".join([head, summ, pts]))

# Colchester Zoo stories use the owner's zoo photo when the story is positive or neutral, and the map (no photo) when it
# is bad news (owner's rule, Nov 2026). Checked before every other photo rule. Same rule as the page's isZooStory.
ZOO_RX = re.compile(r"\bColchester Zoo\b", re.I)
ZOO_WORD_RX = re.compile(r"\bzoo\b", re.I)
ZOO_BAD_RX = re.compile(r"\b(died|dies|die|death|deaths|dead|killed|kills?|put down|put to sleep|euthan\w*|escap\w*|attack\w*|bit(e|ten)|mauled|injur\w*|hurt|fire|blaze|closed|closes|closure|shut|fined|prosecut\w*|court|inquest|investigat\w*|critici[sz]\w*|condemn\w*|cruel\w*|neglect\w*|welfare concerns?|protest\w*|complain\w*|redundanc\w*|job cuts|loss(es)?|stolen|theft|tragic|tragedy|mourn\w*|sad news|grief|grieving|illness|disease|outbreak|bird flu|avian flu|crash\w*|collision|evacuat\w*|police|arrest\w*|warning)\b", re.I)

def is_zoo(it, sec):
    if sec == "sport":
        return False
    h = str(it.get("headline") or "")
    if ZOO_RX.search(h) or "colchester-zoo" in host(it.get("url")):
        return True
    return bool(ZOO_WORD_RX.search(h) and ZOO_RX.search(" ".join(str(it.get(k) or "") for k in ("summary", "source", "org", "place"))))

def zoo_bad(it):
    return bool(ZOO_BAD_RX.search(str(it.get("headline") or "") + " " + str(it.get("summary") or "")))

# London Stansted Airport stories rotate the owner's three airport photos when the story is positive or neutral, and
# show the map (no photo) when it is bad news (owner's rule, Nov 2026). Bad news is the zoo list plus airport trouble.
# A headline naming a signed road (M11 etc.) keeps the road rules. Same rule as the page's isStanstedStory.
STN_RX = re.compile(r"\bStansted\b(?!\s+Mountfitchet)", re.I)
AIRPORT_WORD_RX = re.compile(r"\b(airport|airports|flights?|terminal|runway|airline)\b", re.I)
STN_BAD_RX = re.compile(r"\b(delay(s|ed)?|cancel(l)?(ed|ations?)|chaos|disruption|disrupted|diverted|emergency landing|strikes?|walk-?outs?|stranded|outage|fault|security alert|bomb|suspicious|drones?|smuggl\w*|drugs|seized|jailed|charged|guilty|sentenced|noise complaints?|queues?)\b", re.I)
STN_PHOTOS = ["stansted-1", "stansted-2", "stansted-3"]

def is_stansted(it, sec):
    if sec == "sport":
        return False
    h = str(it.get("headline") or "")
    if any(rx.search(h) for _, rx in ROAD_OG):
        return False
    if STN_RX.search(h) or "stanstedairport" in host(it.get("url")):
        return True
    return bool(AIRPORT_WORD_RX.search(h) and STN_RX.search(" ".join(str(it.get(k) or "") for k in ("summary", "source", "org", "place"))))

def stansted_bad(it):
    t = str(it.get("headline") or "") + " " + str(it.get("summary") or "")
    return bool(ZOO_BAD_RX.search(t) or STN_BAD_RX.search(t))

def stansted_photo(it):
    h = 0
    for c in str(it.get("id") or ""):
        h = (h * 31 + ord(c)) & 0xFFFFFFFF
    return STN_PHOTOS[h % len(STN_PHOTOS)]

# West Mersea beach stories rotate the owner's three West Mersea photos (two of the pastel beach huts, one of the open
# beach), except when a death is involved (drowning, body found, fatal, tribute, inquest), when the story shows the map
# (owner's rule, 11 Nov 2026). A story counts when its headline names Mersea (not East Mersea) and a beach word, or
# its headline has a beach word and its place or summary names Mersea. A headline naming a signed road keeps the road
# rules. Same rule as the page's isMerseaStory.
MERSEA_RX = re.compile(r"\b(?<!east )mersea\b", re.I)
BEACH_RX = re.compile(r"\b(beach(es)?|beach ?huts?|seafront|sea front|foreshore|shoreline|bathing|bathers?|swim(s|mers?|ming)?|sea swim\w*|paddl\w*|promenade|seaside|lifeguards?|blue flag)\b", re.I)
MERSEA_DEATH_RX = re.compile(r"\b(died|dies|death|deaths|dead|drown\w*|bod(y|ies)|fatal\w*|killed|tributes?|inquest|passed away|lost (his|her|their) li(fe|ves)|funeral|remains)\b", re.I)
MERSEA_PHOTOS = ["mersea-1", "mersea-2", "mersea-3"]

def is_mersea(it, sec):
    if sec == "sport":
        return False
    h = str(it.get("headline") or "")
    if any(rx.search(h) for _, rx in ROAD_OG):
        return False
    if MERSEA_RX.search(h) and BEACH_RX.search(h):
        return True
    return bool(BEACH_RX.search(h) and MERSEA_RX.search(" ".join(str(it.get(k) or "") for k in ("place", "summary"))))

def mersea_bad(it):
    if icon_of(it, None) == "tribute" or str(it.get("tag") or "").lower() == "tribute":
        return True
    return bool(MERSEA_DEATH_RX.search(str(it.get("headline") or "") + " " + str(it.get("summary") or "")))

# Frinton and Walton beach stories use the owner's picture of a dog on the wet sand at sunset with the beach huts behind,
# credit Samantha Hoskins (owner's rule, 22 Nov 2026), except when a death is involved (drowning, body found, fatal,
# tribute, inquest), when the normal rules apply. A story counts when its headline names Frinton, Walton (Walton-on-the-
# Naze) or the Naze and a beach word (or the Greensward), or its headline has a beach word and its place names Frinton or
# Walton. Sport stories and a headline naming a signed road keep their own rules. Same rule as the page's isFrintonStory.
FRINTON_RX = re.compile(r"\b(Frinton(-on-Sea)?|Walton(-on-the-Naze)?|the Naze)\b", re.I)
FRINTON_BEACH_RX = re.compile(BEACH_RX.pattern + r"|\bgreensward\b", re.I)

def is_frinton(it, sec):
    if sec == "sport" or is_remembrance(it, sec):
        return False
    h = str(it.get("headline") or "")
    if any(rx.search(h) for _, rx in ROAD_OG):
        return False
    if MERSEA_DEATH_RX.search(h + " " + str(it.get("summary") or "")) or icon_of(it, None) == "tribute" or str(it.get("tag") or "").lower() == "tribute":
        return False
    if not FRINTON_BEACH_RX.search(h):
        return False
    return bool(FRINTON_RX.search(h) or FRINTON_RX.search(str(it.get("place") or "")))

# Restaurant and food stories (restaurants, cafes, takeaways, pubs serving food, food festivals and markets, chefs)
# use the owner's plated meal photo when the story is positive or neutral, and the map (no photo) when it is bad news
# (owner's rule, Nov 2026). Colchester Zoo and Stansted stories keep their own photos, food banks and other food
# charity stories are not food stories, and a headline naming a signed road keeps the road rules.
# Same rule as the page's isFoodStory.
FOOD_RX = re.compile(r"\b(restaurants?|caf[e\u00e9]s?|bistros?|brasseries?|eater(y|ies)|diners?|takeaways?|take-aways?|steakhouses?|gastro ?pubs?|carver(y|ies)|tea ?rooms?|coffee shops?|pizzerias?|pizza|burgers?|curry houses?|fish and chips|fish & chips|chippy|chip shops?|bakery|bakeries|patisser(ie|ies)|deli|delis|delicatessens?|food (and|&) drink|food (festivals?|fairs?|markets?|halls?|courts?|vans?|trucks?|awards?|businesses|outlets?|stalls?)|street food|foodies?|dining|diners|chefs?|menus?|michelin|brunch|afternoon tea|beefeater|toby carvery|nando'?s|wetherspoons?|harvester|table table)\b", re.I)
FOOD_NOT_RX = re.compile(r"\bfood ?banks?\b|\bfood (poverty|parcels?|collections?|donations?|drives?|waste|insecurity|vouchers?|support|aid)\b|\bsoup kitchens?\b|\bpantr(y|ies)\b|\bschool (meals?|dinners?)\b|\bfree school meals?\b", re.I)
FOOD_BAD_RX = re.compile(r"\b(zero[- ]star|0[- ]star|one[- ]star|1[- ]star|hygiene rating of (0|1|zero|one)|poor hygiene|unhygienic|rats?|mice|rodents?|cockroach\w*|maggots?|mould\w*|infest\w*|poison\w*|sickness|sick|vomit\w*|e\.? ?coli|salmonella|listeria|norovirus|allerg\w*|anaphyla\w*|administration|administrators|bust|collaps\w*|clos(e|es|ed|ing|ure|ures)|shut\w*|axed|scrapped|struggl\w*|robb\w*|burglar\w*|break-?ins?|raid\w*|stabb\w*|assault\w*|fights?|brawl\w*|vandal\w*|smash\w*|charged|jailed|guilty|sentenced|banned|revoked|suspended|licence review|rows?|anger|angry|fury|furious|objections?|objectors?|refused|rejected|noise|flood\w*|explo\w*|damage\w*|warn\w*|fears?|concerns?|illegal\w*|exploit\w*|modern slavery|immigration (raid|offences?)|unpaid|owed|debts?|scam\w*|fraud\w*|blaze|fire|flames)\b", re.I)
FOOD_REOPEN_RX = re.compile(r"\bre-?open\w*|\bsaved\b|\brescued?\b|\bnew owners?\b|\btaken over\b|\btakeover\b|\bback in business\b", re.I)
FOOD_CLOSE_RX = re.compile(r"\bclos(e|es|ed|ing|ure|ures)\b|\bshut\w*", re.I)

def is_food(it, sec):
    if sec == "sport" or is_zoo(it, sec) or is_stansted(it, sec) or is_mersea(it, sec):
        return False
    h = str(it.get("headline") or "")
    if any(rx.search(h) for _, rx in ROAD_OG):
        return False
    return bool(FOOD_RX.search(h) and not FOOD_NOT_RX.search(h))

def food_bad(it):
    t = str(it.get("headline") or "") + " " + str(it.get("summary") or "")
    if FOOD_REOPEN_RX.search(t):
        t = FOOD_CLOSE_RX.sub(" ", t)  # "closed restaurant to reopen" is good news
    return bool(ZOO_BAD_RX.search(t) or FOOD_BAD_RX.search(t))

# Gas works stories (mains replacement, pipe repairs, gas network roadworks) use the owner's gas works photo
# (owner's rule, Nov 2026). Not explosions, fires, evacuations or casualties: those keep the normal rules.
# Same rule as the page's isGasWorkStory.
GAS_HEAD_RX = re.compile(r"\bgas\b|\bCadent\b|\bSGN\b", re.I)
GAS_WORK_RX = re.compile(r"\bgas (mains?|pipes?|pipelines?|network|works?|engineers?|supply|leaks?|upgrades?|repairs?)\b|\bCadent\b|\bSGN\b|\b(mains|pipe|pipeline) (replacement|work|works|upgrade|repair)", re.I)
GAS_BAD_RX = re.compile(r"\b(explo\w*|blast|fire|blaze|flames|evacuat\w*|killed|died|dies|death|dead|injur\w*|hospital|arrest\w*|court|charged|carbon monoxide)\b", re.I)

def is_gaswork(it, sec):
    if sec == "sport":
        return False
    h = str(it.get("headline") or "")
    t = h + " " + str(it.get("summary") or "")
    return bool(GAS_HEAD_RX.search(h) and GAS_WORK_RX.search(t) and not GAS_BAD_RX.search(t))

# Data centre stories (plans, objections, petitions, approvals) use the owner's data centre photo (owner's rule,
# Nov 2026), ahead of County Hall, road signs, stock, town and map art. Fires, explosions, deaths, injuries and
# court cases keep the normal rules. Same rule as the page's isDataCentreStory.
DC_RX = re.compile(r"\bdata[- ]?cent(re|er)s?\b|\bhyperscale\b|\bserver farms?\b", re.I)
DC_BAD_RX = re.compile(r"\b(explo\w*|blast|fire|blaze|flames|evacuat\w*|killed|died|dies|death|dead|injur\w*|arrest\w*|court|charged|jailed|sentenced)\b", re.I)

def is_datacentre(it, sec):
    if sec == "sport":
        return False
    h = str(it.get("headline") or "")
    return bool(DC_RX.search(h) and not DC_BAD_RX.search(h + " " + str(it.get("summary") or "")))

# c2c stories use the owner's chosen photo of c2c train 357 040 at Ripple Lane (owner's rule, Nov 2026): kitmasterbloke,
# CC BY 4.0, via Wikimedia Commons, so it is always credited. A story is a c2c story when its headline or org names c2c.
# Derailments and very serious injuries (deaths, hit by a train, serious or critical injuries, crashes) do not use it:
# they show the Breaking News picture when major breaking, otherwise the map. A story about services resuming or
# reopening after a derailment is a service story and keeps the photo. Same rule as the page's isC2cStory/isC2cBad.
C2C_RX = re.compile(r"\bc2c\b", re.I)
C2C_BAD_RX = re.compile(r"\b(derail\w*|killed|died|dies|death|dead|fatal\w*|seriously (hurt|injured)|serious(ly)? injur\w*|critical\w*|life[- ](threatening|changing)|hit by (a |the )?train|struck by (a |the )?train|(train|rail) (crash|collision)|collided)\b", re.I)
C2C_OK_RX = re.compile(r"\b(resum\w*|reopen\w*|re-open\w*|back|again|restored|return\w*|repairs?)\b", re.I)
C2C_CREDIT = {"by": "kitmasterbloke", "license": "CC BY 4.0", "licenseUrl": "https://creativecommons.org/licenses/by/4.0/",
              "source": "https://commons.wikimedia.org/wiki/File:357_040_Ripple_Lane_151025.jpg"}

def is_c2c(it, sec):
    if sec == "sport":
        return False
    return bool(C2C_RX.search(str(it.get("headline") or "")) or C2C_RX.search(str(it.get("org") or "")))

def c2c_bad(it):
    h = str(it.get("headline") or "")
    t = h + " " + str(it.get("summary") or "")
    if not C2C_BAD_RX.search(t):
        return False
    # follow-ups about services coming back after a derailment keep the photo, unless someone was hurt or killed
    hurt = re.search(r"\b(killed|died|dies|death|dead|fatal\w*|injur\w*|hurt|critical\w*|life[- ](threatening|changing)|hit by|struck by)\b", t, re.I)
    return bool(hurt) or not C2C_OK_RX.search(h)

# Bus stories (fares, routes, timetables, services, bus stations and stops, bus lanes, park and ride) use the owner's
# photo of the inside of a bus (owner's rule, 11 Nov 2026), ahead of fog, stock, County Hall, town and map art. c2c
# and Remembrance stories keep their own photos and a headline naming a signed road keeps the sign. Crashes and
# collisions never use it (owner's rule): they keep the police photo, as do deaths, injuries, police incidents,
# fires and court cases. Same rule as the page's isBusStory.
BUS_RX = re.compile(r"\bbus(es|ses)?\b|\bpark (and|&) ride\b|\bFirst (Essex|Bus)\b|\bEnsign ?bus\b", re.I)
BUS_BAD_RX = re.compile(r"\b(crash\w*|collision\w*|collided|accidents?|smash\w*|overturn\w*|hit by|struck|ran over|run over|killed|died|dies|death|dead|fatal\w*|injur\w*|hurt|seriously|critical\w*|stabb?\w*|assault\w*|attack\w*|arrest\w*|charged|jailed|sentenced|court|police|fire|blaze|flames|explo\w*|evacuat\w*)\b", re.I)

def is_bus(it, sec):
    if sec == "sport" or is_c2c(it, sec) or is_remembrance(it, sec):
        return False
    h = str(it.get("headline") or "")
    if any(rx.search(h) for _, rx in ROAD_OG):
        return False
    return bool(BUS_RX.search(h) and not BUS_BAD_RX.search(h + " " + str(it.get("summary") or "")))

# Greater Anglia and Liverpool Street stories use the owner's own photos (owner's rule, 12 Nov 2026): a headline naming
# London Liverpool Street shows the station concourse (img/topics/liverpoolst.jpg); otherwise a headline or org naming
# Greater Anglia shows the owner's photo of a train in the new Great British Railways | Anglia blue livery
# (img/topics/greateranglia.jpg, replaced 17 Nov 2026; "GBR Anglia" headlines count too). Ahead of bus, fog, stock,
# County Hall, town and map art. c2c, sport and Remembrance stories keep their own photos and a headline naming a signed
# road keeps the sign. Crashes, derailments, deaths, injuries, police incidents, fires and court cases keep the normal
# rules. Same rule as the page's isLiverpoolStStory / isGreaterAngliaStory.
LST_RX = re.compile(r"\bLiverpool Street\b", re.I)
GA_RX = re.compile(r"\bGreater Anglia\b|\bGBR Anglia\b|\bGreat British Railways Anglia\b", re.I)
RAIL_BAD_RX = re.compile(r"\b(derail\w*|crash\w*|collision\w*|collided|accidents?|smash\w*|hit by|struck|ran over|run over|killed|died|dies|death|dead|fatal\w*|injur\w*|hurt|seriously|critical\w*|stabb?\w*|assault\w*|attack\w*|arrest\w*|charged|jailed|sentenced|court|police|fire|blaze|flames|explo\w*|evacuat\w*|bomb\w*|terror\w*)\b", re.I)

def _rail_ok(it, sec):
    if sec == "sport" or is_c2c(it, sec) or is_remembrance(it, sec):
        return False
    h = str(it.get("headline") or "")
    if any(rx.search(h) for _, rx in ROAD_OG):
        return False
    return not RAIL_BAD_RX.search(h + " " + str(it.get("summary") or ""))

def is_liverpool_st(it, sec):
    return bool(LST_RX.search(str(it.get("headline") or ""))) and _rail_ok(it, sec)

# Elizabeth line stories (it runs from Shenfield) use the owner's photo of an Elizabeth line roundel (owner's rule,
# 22 Nov 2026), ahead of the Liverpool Street and Greater Anglia photos. A headline or org naming the Elizabeth line or
# Crossrail counts. Same exclusions as the other rail photos (crashes, deaths, injuries, police, fires, court cases).
# Same rule as the page's isElizabethLineStory.
ELIZ_RX = re.compile(r"\bElizabeth line\b|\bCrossrail\b", re.I)

def is_elizabeth_line(it, sec):
    return bool(ELIZ_RX.search(str(it.get("headline") or "")) or ELIZ_RX.search(str(it.get("org") or ""))) and _rail_ok(it, sec)

def is_greater_anglia(it, sec):
    return (not is_liverpool_st(it, sec) and bool(GA_RX.search(str(it.get("headline") or "")) or GA_RX.search(str(it.get("org") or "")))
            and _rail_ok(it, sec))

# Swimming pool stories (pools, swimming baths and lidos: closures, reopenings, funding, refits, opening hours) use the
# owner's photo of an indoor pool (owner's rule, 11 Nov 2026), ahead of fog, stock, County Hall, town and map art.
# Sport stories keep the sport photos and a headline naming a signed road keeps the sign. Drownings, deaths, injuries,
# police, abuse, court cases, fires and chemical leaks keep the normal rules. Same rule as the page's isPoolStory.
POOL_RX = re.compile(r"\bswimming (pools?|baths?)\b|\blidos?\b|\b(leisure|school|public|council|indoor|outdoor|learner|teaching|training|community|hydrotherapy|main) pools?\b|\bpools?\b.{0,40}\bswim\w*|\bswim\w*\b.{0,40}\bpools?\b", re.I)
POOL_BAD_RX = re.compile(r"\b(drown\w*|crash\w*|collision\w*|killed|died|dies|death|dead|fatal\w*|injur\w*|hurt|seriously|critical\w*|stabb?\w*|assault\w*|attack\w*|abuse\w*|voyeur\w*|indecent|sexual\w*|arrest\w*|charged|jailed|sentenced|court|police|fire|blaze|flames|explo\w*|evacuat\w*|chemical|chlorine (leak|gas)|gas leak)\b", re.I)

def is_pool(it, sec):
    if sec == "sport" or is_remembrance(it, sec):
        return False
    h = str(it.get("headline") or "")
    if any(rx.search(h) for _, rx in ROAD_OG):
        return False
    return bool(POOL_RX.search(h) and not POOL_BAD_RX.search(h + " " + str(it.get("summary") or "")))

# Homeless stories (homelessness, rough sleeping, night and winter shelters, SWEP) use the owner's photo of a man sitting
# on a pavement, seen from behind (owner's rule, 11 Nov 2026), ahead of fog, stock, County Hall, town and map art. Sport
# stories keep the sport photos and a headline naming a signed road keeps the sign. Deaths, injuries, police, abuse,
# court cases and fires keep the normal rules. Same rule as the page's isHomelessStory.
HOMELESS_RX = re.compile(r"\bhomeless\w*\b|\brough[- ]sleep\w*\b|\bsleep\w* rough\b|\b(night|winter|homeless|emergency) shelters?\b|\bSWEP\b", re.I)
# Not for homeless families, temporary housing or council budget stories (owner's rule, 11 Nov 2026): rough sleeping and shelters only.
HOMELESS_HOUSING_RX = re.compile(r"\b(famil(y|ies)|children|kids|temporary (housing|accommodation)|B&Bs?|bed and breakfasts?|overspend\w*|budgets?|deficits?|council tax|housing (costs?|bill|pressures?|waiting list))\b", re.I)
HOMELESS_BAD_RX = re.compile(r"\b(drown\w*|crash\w*|collision\w*|killed|died|dies|death|dead|body|fatal\w*|injur\w*|hurt|seriously|critical\w*|stabb?\w*|assault\w*|attack\w*|abuse\w*|indecent|sexual\w*|rape\w*|murder\w*|arrest\w*|charged|jailed|sentenced|court|police|fire|blaze|flames|explo\w*|evacuat\w*)\b", re.I)

def is_homeless(it, sec):
    if sec == "sport" or is_remembrance(it, sec):
        return False
    h = str(it.get("headline") or "")
    if any(rx.search(h) for _, rx in ROAD_OG):
        return False
    return bool(HOMELESS_RX.search(h) and not HOMELESS_HOUSING_RX.search(h) and not HOMELESS_BAD_RX.search(h + " " + str(it.get("summary") or "")))

# Dental stories (dentists, NHS dentistry, orthodontics and braces, children's teeth) use the owner's photo of a young
# patient with braces being examined (owner's rule, 14 Nov 2026), ahead of fog, stock, County Hall, hospital, town and map
# art. Sport stories keep the sport photos and a headline naming a signed road keeps the sign. Deaths, injuries, police,
# court cases, fraud, struck-off and tribunal stories keep the normal rules. Same rule as the page's isDentalStory.
DENTAL_RX = re.compile(r"\b(dentists?|dental|dentistry|orthodont\w*)\b|\bbraces\b(?!\s+(for|itself|themselves|ourselves|yourself)\b)|\btooth decay\b|\b(children'?s|kids'?|baby|milk) teeth\b", re.I)
DENTAL_BAD_RX = re.compile(r"\b(drown\w*|crash\w*|collision\w*|killed|died|dies|death|dead|body|fatal\w*|injur\w*|hurt|seriously|critical\w*|stabb?\w*|assault\w*|attack\w*|abuse\w*|indecent|sexual\w*|rape\w*|murder\w*|arrest\w*|charged|jailed|sentenced|court|police|fire|blaze|flames|explo\w*|evacuat\w*|struck off|suspended|tribunal|misconduct|fraud\w*|inquest\w*)\b", re.I)

def is_dental(it, sec):
    if sec == "sport" or is_remembrance(it, sec):
        return False
    h = str(it.get("headline") or "")
    if any(rx.search(h) for _, rx in ROAD_OG):
        return False
    return bool(DENTAL_RX.search(h) and not DENTAL_BAD_RX.search(h + " " + str(it.get("summary") or "")))

# Post Office stories (branches opening, closing or moving, counter services, sub-postmasters, the Horizon scandal) use
# the owner's photo of the counters inside a Post Office branch (owner's rule, 22 Nov 2026), ahead of fog, stock, County
# Hall, town and map art. Sport stories keep the sport photos and a headline naming a signed road keeps the sign.
# Robberies, raids, burglaries, deaths, injuries, police, fires and inquests keep the normal rules, except Horizon
# scandal stories (wrongful convictions, quashed, compensation, inquiry), which always keep the Post Office photo.
# Same rule as the page's isPostOfficeStory.
POSTOFFICE_RX = re.compile(r"\bpost ?offices?\b|\bsub-?postm(aster|istress)\w*|\bpostm(aster|istress)\w*|\bHorizon (IT )?scandal\b", re.I)
POSTOFFICE_BAD_RX = re.compile(r"\b(robb\w*|raid\w*|ram[- ]?raid\w*|armed|burglar\w*|break-?ins?|drown\w*|crash\w*|collision\w*|killed|died|dies|death|dead|body|fatal\w*|injur\w*|hurt|stabb?\w*|assault\w*|attack\w*|threaten\w*|arrest\w*|charged|jailed|sentenced|police|fire|blaze|flames|explo\w*|evacuat\w*|inquest\w*)\b", re.I)
POSTOFFICE_HORIZON_RX = re.compile(r"\b(Horizon|wrongful\w*|wrongly|quashed|exonerat\w*|compensation|inquiry)\b", re.I)

def is_postoffice(it, sec):
    if sec == "sport" or is_remembrance(it, sec):
        return False
    h = str(it.get("headline") or "")
    if any(rx.search(h) for _, rx in ROAD_OG):
        return False
    t = h + " " + str(it.get("summary") or "")
    return bool(POSTOFFICE_RX.search(h) and (POSTOFFICE_HORIZON_RX.search(t) or not POSTOFFICE_BAD_RX.search(t)))

# Security patrol stories (security patrols, guards and officers, private security, street and town centre wardens or
# rangers) use the owner's photo of two security patrol officers in red hi-vis on a town centre high street (owner's rule,
# 22 Nov 2026), ahead of fog, stock, County Hall, police, town and map art. Police patrol stories keep the police photos.
# Sport stories keep the sport photos and a headline naming a signed road keeps the sign. Deaths, injuries, attacks,
# court cases, misconduct, fires and crashes keep the normal rules. Same rule as the page's isSecurityStory.
SECURITY_RX = re.compile(r"\bsecurity (patrol|guard|officer|warden|team|staff|marshal|ranger)s?\b|\bprivate security\b|\bsecurity firms?\b|\b(street|town[- ]centre|city[- ]centre|night[- ]time|community safety) (wardens?|rangers?|marshals?)\b", re.I)
SECURITY_BAD_RX = re.compile(r"\b(cyber\w*|IT security|data security|national security|killed|died|dies|death|dead|body|fatal\w*|injur\w*|hurt|stabb?\w*|assault\w*|attack\w*|punch\w*|sexual\w*|rape\w*|murder\w*|charged|jailed|sentenced|court|tribunal|misconduct|sacked|fire|blaze|flames|crash\w*|collision\w*|explo\w*|inquest\w*)\b", re.I)

def is_security(it, sec):
    if sec == "sport" or is_remembrance(it, sec):
        return False
    h = str(it.get("headline") or "")
    if any(rx.search(h) for _, rx in ROAD_OG):
        return False
    return bool(SECURITY_RX.search(h) and not SECURITY_BAD_RX.search(h + " " + str(it.get("summary") or "")))

# Southend fireworks stories (displays over the seafront and pier, Bonfire Night, New Year, the Big Beach Bang) use the
# owner's picture of fireworks over the Thames off Southend seafront, credit DJIRAF (owner's rule, 22 Nov 2026), ahead of fog,
# stock, County Hall, Christmas, town and map art. The headline needs a firework word AND Southend, Westcliff, Leigh,
# Thorpe Bay, Shoeburyness, Southchurch or Prittlewell (in the headline or the place). Sport stories keep the sport
# photos. Injuries, deaths, fireworks thrown at people, anti-social behaviour, dispersal orders, police, fires and court
# cases keep the normal rules. Same rule as the page's isSouthendFireworksStory.
FIREWORKS_RX = re.compile(r"\bfireworks?\b|\bbonfire night\b|\bBig Beach Bang\b|\bpyrotechnic\w*", re.I)
FIREWORKS_PLACE_RX = re.compile(r"\b(Southend|Westcliff|Leigh(-on-Sea)?|Old Leigh|Thorpe Bay|Shoebury(ness)?|Southchurch|Prittlewell)\b", re.I)
FIREWORKS_BAD_RX = re.compile(r"\b(injur\w*|hurt|burns?|burned|burnt|killed|died|dies|death|dead|body|fatal\w*|thrown|threw|throw\w*|hurl\w*|attack\w*|assault\w*|anti-?social|dispersal|arrest\w*|charged|court|police|fire|blaze|flames|explosion\w*|inquest\w*|sentenced|jailed)\b", re.I)

def is_southend_fireworks(it, sec):
    if sec == "sport" or is_remembrance(it, sec):
        return False
    h = str(it.get("headline") or "")
    return bool(FIREWORKS_RX.search(h) and FIREWORKS_PLACE_RX.search(h + " " + str(it.get("place") or ""))
                and not FIREWORKS_BAD_RX.search(h + " " + str(it.get("summary") or "")))

# Essex history book stories (a new local history book, an author or historian writing about a town's past) use the
# owner's photo of a shelf of Essex local history books (owner's rule, 22 Nov 2026). The headline must have a book word
# (book, author, historian, memoir, published) AND a history word (history, heritage, bygone, forgotten, wartime,
# Victorian, Tudor, Roman, archives, century and so on); "book now" and bookings do not count. Every more specific photo
# (portraits, Colchester Castle, County Hall, Remembrance and so on), police and fire still win; crimes, deaths, court
# cases and fires keep the normal rules. Same rule as the page's isHistoryBookStory.
HISTBOOK_RX = re.compile(r"\b(books?|authors?|historians?|memoirs?|publish\w*)\b", re.I)
HISTBOOK_HIST_RX = re.compile(r"\b(histor\w*|heritage|bygone|forgotten|secret|past|wartime|Victorian|Tudor|Roman|Saxon|medieval|Georgian|archives?|through time|memories|curious|witch\w*|workhouses?|centur(y|ies))\b", re.I)
HISTBOOK_NOT_RX = re.compile(r"\bbook(ed|ing|ings)?\s+(now|your|a|tickets?|places?|early|online|in)\b|\bbookings?\b", re.I)
HISTBOOK_BAD_RX = re.compile(r"\b(killed|dies|dead|body|fatal\w*|injur\w*|stabb?\w*|assault\w*|attack\w*|sexual\w*|rape\w*|murder\w*|arrest\w*|charged|jailed|sentenced|court|police|fire|blaze|flames|crash\w*|explo\w*|inquest\w*)\b", re.I)

def is_historybook(it, sec):
    if sec == "sport":
        return False
    h = str(it.get("headline") or "")
    if any(rx.search(h) for _, rx in ROAD_OG):
        return False
    return bool(HISTBOOK_RX.search(h) and HISTBOOK_HIST_RX.search(h) and not HISTBOOK_NOT_RX.search(h)
                and not HISTBOOK_BAD_RX.search(h + " " + str(it.get("summary") or "")))

# The Rose and Crown pub in Writtle (owner's rule, 14 Nov 2026): any story about this pub shows the owner's photo of its
# frontage, ahead of every other library, stock, town and map art (an owner's "showMap" still wins). Only this pub: the
# story must name the Rose and Crown AND Writtle, and general Writtle stories never use it. Deaths, injuries, police,
# court cases and fires keep the normal rules. Same rule as the page's isRoseCrownStory.
ROSECROWN_RX = re.compile(r"\bRose (and|&|&amp;) Crown\b", re.I)
ROSECROWN_PLACE_RX = re.compile(r"\bWrittle\b", re.I)
ROSECROWN_BAD_RX = re.compile(r"\b(drown\w*|crash\w*|collision\w*|killed|died|dies|death|dead|body|fatal\w*|injur\w*|hurt|seriously|critical\w*|stabb?\w*|assault\w*|attack\w*|abuse\w*|indecent|sexual\w*|rape\w*|murder\w*|arrest\w*|charged|jailed|sentenced|court|police|fire|blaze|flames|explo\w*|evacuat\w*)\b", re.I)

def is_rosecrown(it, sec):
    if it.get("showMap") is True:
        return False
    t = " ".join(str(it.get(k) or "") for k in ("headline", "summary", "org", "title"))
    return bool(ROSECROWN_RX.search(t) and ROSECROWN_PLACE_RX.search(t + " " + str(it.get("place") or ""))
                and not ROSECROWN_BAD_RX.search(str(it.get("headline") or "") + " " + str(it.get("summary") or "")))

# Chelmsford Cathedral at Christmas (owner's rule, 14 Nov 2026): any Christmas story about Chelmsford Cathedral shows the
# owner's photo of the cathedral lit purple with Christmas stars, ahead of every other library, stock, Christmas, town and
# map art (an owner's "showMap" still wins). The story must name Chelmsford Cathedral (or a cathedral in Chelmsford, never
# Brentwood Cathedral) AND be a Christmas story. Cathedral stories outside Christmas keep the normal rules; deaths,
# injuries, police, court cases and fires keep the normal rules. Same rule as the page's isXmasCathedralStory.
CATHEDRAL_RX = re.compile(r"\bChelmsford Cathedral\b", re.I)
CATHEDRAL_ANY_RX = re.compile(r"\bcathedral\b", re.I)
CATHEDRAL_OTHER_RX = re.compile(r"\bBrentwood Cathedral\b", re.I)
CATHEDRAL_XMAS_RX = re.compile(r"christmas|festive|santa|\bcarols?\b|carol service|carol concert|christingle|nativity|\badvent\b|midnight mass|crib service|lights switch[- ]on|yuletide", re.I)

def is_xmas_cathedral(it, sec):
    if it.get("showMap") is True or sec == "sport":
        return False
    t = " ".join(str(it.get(k) or "") for k in ("headline", "summary", "org", "title"))
    hs = str(it.get("headline") or "") + " " + str(it.get("summary") or "")
    named = bool(CATHEDRAL_RX.search(t) or (CATHEDRAL_ANY_RX.search(t) and not CATHEDRAL_OTHER_RX.search(t)
                                             and re.search(r"\bChelmsford\b", t + " " + str(it.get("place") or ""), re.I)))
    xmas = str(it.get("season") or "").lower() == "christmas" or bool(CATHEDRAL_XMAS_RX.search(hs))
    return named and xmas and not ROSECROWN_BAD_RX.search(hs)

# Remembrance stories use the owner's poppy wreath photo (owner's rule, Nov 2026). Same test as the page's
# seasonKindOf(s) === "remembrance": not sport, police, court, crime, appeal, fire, ambulance or tribute stories.
REM_RX = re.compile(r"remembrance|armistice|\bpoppy|\bpoppies|cenotaph|war memorial|two[- ]minute silence|royal british legion", re.I)
REM_SKIP_RX = re.compile(r"\b(arrest|charged|jailed|died|death|dead|killed|crash|stabb|assault|injur|attack|investigation)", re.I)

def is_remembrance(it, sec):
    if sec == "sport":
        return False
    if str(it.get("season") or "").lower() == "remembrance":
        return True
    ic, tag = icon_of(it, sec), str(it.get("tag") or "")
    if ic in {"police", "crime", "court", "appeal", "fire", "ambulance", "tribute"} or re.search(r"police|court|crime|appeal|tribute|fire|ambulance", tag, re.I):
        return False
    h = str(it.get("headline") or "")
    return bool(REM_RX.search(h) and not REM_SKIP_RX.search(h))

# Christmas stories with no specific photo use the owner's baubles photo (owner's rule, Nov 2026). Same test as the
# page's seasonKindOf(s) === "christmas" (the earlier occasions win, and the same story types are skipped); every
# specific photo rule, a stock photo and the Breaking News picture win. Same rule as the page's isChristmasStory.
XMAS_PHOTOS = ["christmas", "christmas-2", "christmas-3"]  # baubles and two lit trees (owner's photos), chosen by story id like the page
# Christmas stories directly about Chelmsford use the owner's photo of the lit tree in Chelmsford High Street
# (owner's rule, 26 Nov 2026), no credit. Chelmsford in the headline, or as the story's first place; the Christmas
# Chelmsford Cathedral photo still wins. Same rule as the page's isXmasChelmsford.
XMAS_CHELMSFORD_RX = re.compile(r"\bChelmsford\b", re.I)
def is_xmas_chelmsford(it):
    h = str(it.get("headline") or "")
    first = re.split(r"[,;]", str(it.get("place") or ""))[0].strip()
    return bool(XMAS_CHELMSFORD_RX.search(h) or re.fullmatch(r"(?i)chelmsford( city centre)?", first))
def xmas_photo(it):
    return "christmas-chelmsford" if is_xmas_chelmsford(it) else id_pick(it, XMAS_PHOTOS)
XMAS_RX = re.compile(r"christmas|festive|santa|carol service|\bcarols\b|nativity|\badvent\b|lights switch[- ]on", re.I)
XMAS_BEFORE_RX = re.compile(r"new year'?s? eve|new year celebrations|new year fireworks|hogmanay|new year'?s? day|bonfire|firework|guy fawkes|hallowe'?en|trick[- ]or[- ]treat|pumpkin", re.I)

def is_christmas(it, sec):
    if sec == "sport":
        return False
    season = str(it.get("season") or "").lower()
    if season:
        return season == "christmas"
    ic, tag = icon_of(it, sec), str(it.get("tag") or "")
    if ic in {"police", "crime", "court", "appeal", "fire", "ambulance", "tribute"} or re.search(r"police|court|crime|appeal|tribute|fire|ambulance", tag, re.I):
        return False
    h = str(it.get("headline") or "")
    if REM_SKIP_RX.search(h) or REM_RX.search(h) or XMAS_BEFORE_RX.search(h):
        return False
    return bool(XMAS_RX.search(h))

# Major breaking news with no suitable photo shows the owner's Breaking News picture (owner's rule, Nov 2026):
# img/topics/breaking.png on the page, img/og/breaking.png as the share card. Only a news story flagged breaking
# with weight 9 or 10; every specific photo rule above it, and a stock photo, still win. Same rule as the page's
# isBreakingArtStory.
def is_major_breaking(it, sec):
    if it.get("breakingArt") is True:  # owner forced the Breaking News picture (1 Dec 2026)
        return True
    if sec != "news":
        return False
    try:
        w = float(it.get("weight") or 0)
    except (TypeError, ValueError):
        w = 0
    return it.get("breaking") is True and w >= 9

def card_of(it, sec):
    if it.get("showMap") is True:  # owner's choice: map only, no photo (same rule as the page's isOwnerMap)
        return CARD_FOR.get(icon_of(it, sec), "news")
    if is_rosecrown(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", "rosecrown.jpg")):
        return "rosecrown"
    if is_xmas_cathedral(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", "chelmsfordcathedral.jpg")):
        return "chelmsfordcathedral"
    if is_zoo(it, sec):
        if not zoo_bad(it) and os.path.exists(os.path.join(ROOT, "img", "og", "zoo.jpg")):
            return "zoo"
        return CARD_FOR.get(icon_of(it, sec), "news")
    if is_stansted(it, sec):
        if not stansted_bad(it) and os.path.exists(os.path.join(ROOT, "img", "og", stansted_photo(it) + ".jpg")):
            return stansted_photo(it)
        return CARD_FOR.get(icon_of(it, sec), "news")
    if is_mersea(it, sec):
        if not mersea_bad(it) and os.path.exists(os.path.join(ROOT, "img", "og", id_pick(it, MERSEA_PHOTOS) + ".jpg")):
            return id_pick(it, MERSEA_PHOTOS)
        return CARD_FOR.get(icon_of(it, sec), "news")
    if is_food(it, sec):
        if not food_bad(it) and os.path.exists(os.path.join(ROOT, "img", "og", "food.jpg")):
            return "food"
        return CARD_FOR.get(icon_of(it, sec), "news")
    if is_gaswork(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", "gaswork.jpg")):
        return "gaswork"
    if is_datacentre(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", "datacentre.jpg")):
        return "datacentre"
    if is_remembrance(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", "remembrance.jpg")):
        return "remembrance"
    if is_c2c(it, sec):
        if not c2c_bad(it) and os.path.exists(os.path.join(ROOT, "img", "og", "c2c.jpg")):
            return "c2c"
        if is_major_breaking(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", "breaking.png")):
            return "breaking"
        return CARD_FOR.get(icon_of(it, sec), "news")
    if is_elizabeth_line(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", "elizabethline.jpg")):
        return "elizabethline"
    if is_liverpool_st(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", "liverpoolst.jpg")):
        return "liverpoolst"
    if is_greater_anglia(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", "greateranglia.jpg")):
        return "greateranglia"
    if is_bus(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", "bus.jpg")):
        return "bus"
    if is_pool(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", "pool.jpg")):
        return "pool"
    if is_homeless(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", "homeless.jpg")):
        return "homeless"
    if is_dental(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", "dental.jpg")):
        return "dental"
    if is_postoffice(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", "postoffice.jpg")):
        return "postoffice"
    if is_security(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", "security.jpg")):
        return "security"
    if is_southend_fireworks(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", "southendfireworks.jpg")):
        return "southendfireworks"
    if is_frinton(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", "frinton.jpg")):
        return "frinton"
    if is_fog(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", "fog.jpg")):
        return "fog"
    road = road_of(it)
    if sec != "sport" and road and os.path.exists(os.path.join(ROOT, "img", "og", road + ".png")):
        return road
    if is_ambulance(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", "ambulance.jpg")):
        return "ambulance"
    if is_tiptree(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", id_pick(it, TIPTREE_PHOTOS) + ".jpg")):
        return id_pick(it, TIPTREE_PHOTOS)
    if is_statefayre(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", "statefayre.jpg")):
        return "statefayre"
    if is_harlow_college(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", "harlowcollege.jpg")):
        return "harlowcollege"
    if is_colchester_castle(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", "colchestercastle.jpg")):
        return "colchestercastle"
    if is_county_hall(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", "countyhall.jpg")):
        return "countyhall"
    if is_harlow_council(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", id_pick(it, HARLOW_COUNCIL_PHOTOS) + ".jpg")):
        return id_pick(it, HARLOW_COUNCIL_PHOTOS)
    if is_hospital(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", "hospital.jpg")):
        return "hospital"
    if is_police(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", police_photo(it) + ".jpg")):
        return police_photo(it)
    if is_fire(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", "fireengine.jpg")):
        return "fireengine"
    if is_historybook(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", "historybooks.jpg")):
        return "historybooks"
    if is_major_breaking(it, sec) and not (PHOTOS.get(it.get("id")) and not it.get("noPhoto")) \
            and os.path.exists(os.path.join(ROOT, "img", "og", "breaking.png")):
        return "breaking"
    if is_christmas(it, sec) and not (PHOTOS.get(it.get("id")) and not it.get("noPhoto")) \
            and os.path.exists(os.path.join(ROOT, "img", "og", xmas_photo(it) + ".jpg")):
        return xmas_photo(it)
    if sec == "councilwatch":
        return "council"
    if sec == "features":
        return "feature"
    return CARD_FOR.get(icon_of(it, sec), "news")

def parse_t(s):
    if not s:
        return None
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except Exception:
        return None

def iso(d):
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if d else ""

def uk_long(d):
    if not d:
        return ""
    u = d.astimezone(UK)
    return f"{u.strftime('%A')} {u.day} {u.strftime('%B %Y')}, {u.strftime('%H:%M')}"

UPD_AGO_JS = """<script>(function(){var e=document.querySelector(".meta time.ago");if(!e)return;function f(){var m=Math.round((Date.now()-Date.parse(e.getAttribute("datetime")))/60000);if(isNaN(m)||m<0)return;var t;if(m<1)t="just now";else if(m<60)t=m+(m==1?" minute":" minutes")+" ago";else if(m<2880){var h=Math.round(m/60);t=h+(h==1?" hour":" hours")+" ago";}else{var d=Math.round(m/1440);t=d+" days ago";}e.textContent=t;}f();setInterval(f,60000);})();</script>"""

# an old page that is no longer rebuilt adds the year itself once the year has turned
YEAR_JS = """<script>document.querySelectorAll(".meta time").forEach(function(e){var y=(e.getAttribute("datetime")||"").slice(0,4),x=e.textContent;if(y&&y!=new Date().getFullYear()&&/[a-z]/i.test(x)&&x.indexOf(y)<0)e.textContent=x+" "+y})</script>"""

def uk_stamp(d, same_day_as=None):
    """owner, 1 Jan 2027: '09:30 1 Jan'; only the time when it is the same day as same_day_as; the year if it is not this year."""
    u = d.astimezone(UK)
    if same_day_as and same_day_as.astimezone(UK).date() == u.date():
        return u.strftime("%H:%M")
    yr = "" if u.year == datetime.now(UK).year else f" {u.year}"
    return f"{u.strftime('%H:%M')} {u.day} {u.strftime('%b')}{yr}"

def uk_day(d):
    u = d.astimezone(UK)
    return f"{u.strftime('%A')} {u.day} {u.strftime('%B')}"

def host(u):
    try:
        h = urlparse(u).netloc.lower()
        return h[4:] if h.startswith("www.") else h
    except Exception:
        return ""

SHORT_HOSTS = {"find-and-update.company-information.service.gov.uk": "Companies House"}


def dhost(u):
    """Web address shown to readers. Very long host names are shortened (owner, 7 Dec 2026: the Companies House
    address made phone pages wider than the screen)."""
    h = host(u)
    if h in SHORT_HOSTS:
        return SHORT_HOSTS[h]
    parts = h.split(".")
    while len(h) > 28 and len(parts) > 2:
        parts = parts[1:]
        h = ".".join(parts)
    return h


def safe_url(u):
    u = str(u or "")
    return u if re.match(r"^https?://", u, re.I) else ""

def slug_ok(i):
    return bool(re.fullmatch(r"[a-z0-9][a-z0-9-]{0,120}", str(i or "")))

def trunc(s, n):
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    return s if len(s) <= n else s[: n - 1].rsplit(" ", 1)[0].rstrip(",;:") + "…"

def write(path, text):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    old = open(full, encoding="utf-8").read() if os.path.exists(full) else None
    if old != text:
        with open(full, "w", encoding="utf-8") as f:
            f.write(text)
        return True
    return False

# ---------- shared page chrome ----------
SHIELD = '<img class="shield" src="/favicon.svg" width="40" height="47" alt="">'

def analytics():
    code = CFG.get("goatcounter") or ""
    if not code:
        return ""
    return f'<script data-goatcounter="https://{E(code)}.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>'

def head(title, desc, canonical, og_image, og_type="website", extra="", og_alt=""):
    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{E(canonical)}">
<meta name="robots" content="max-image-preview:large, max-snippet:-1, max-video-preview:-1">
<meta property="og:site_name" content="The Seax">
<meta property="og:locale" content="en_GB">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{E(title.replace(' · The Seax', ''))}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{E(canonical)}">
<meta property="og:image" content="{SITE}{og_image if og_image.startswith("/") else og_path(og_image)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{E(og_alt) if og_alt else 'The Seax, Essex News, Sport, Life.'}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{E(title.replace(' · The Seax', ''))}">
<meta name="twitter:description" content="{E(desc)}">
<meta name="twitter:image" content="{SITE}{og_image if og_image.startswith("/") else og_path(og_image)}">
<meta name="theme-color" content="#c8102e">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/icons/apple-touch-icon.png">
<link rel="manifest" href="/manifest.webmanifest">
<link rel="alternate" type="application/rss+xml" title="The Seax: latest Essex news" href="/feed.xml">
<link rel="alternate" type="application/feed+json" title="The Seax: latest Essex news" href="/feed.json">
<link rel="preload" href="/assets/fonts/inter-latin-opsz-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/fonts.css?v=1">
<link rel="stylesheet" href="/assets/page.css?v={PAGE_CSS_V}">
{extra}{analytics()}
</head>
<body>
<a class="skip" href="#content">Skip to content</a>
<header class="mast"><div class="wrap">
  <a class="brand" href="/" aria-label="The Seax front page">{SHIELD}<span><b>The <em>Seax</em></b><small>Essex News, Sport, Life.</small></span></a>
  <a class="home" href="/">Front page</a>
</div></header>
<nav class="sec"><div class="wrap">
  <a href="/#news">News</a><a href="/#sport">Sport</a><a href="/#desk">Public Services</a><a href="/council-watch/">Council Watch</a><a href="/#community">Community</a><a href="/whats-on/">What's On</a><a href="/briefing/">Morning briefing</a><a href="/about/">About</a><a href="/contact/">Contact</a>
</div></nav>
<span id="content"></span>
"""

def newsletter_box():
    form = CFG.get("newsletterForm") or ""
    link = CFG.get("newsletterLink") or ""
    if link and not form:
        return f"""<section class="nl"><div><h3>{E(CFG.get('newsletterName','Essex at 7'))}</h3><p>The morning briefing: the lead, the stories that matter, weather, travel and last night's results, free in your inbox every morning.</p></div>
<div class="nl-go"><a href="{E(link)}" target="_blank" rel="noopener">Get it free by email</a></div></section>"""
    if not form:
        return ""
    field = CFG.get("newsletterField") or "email"
    return f"""<section class="nl"><div><h3>{E(CFG.get('newsletterName','Essex at 7'))}</h3><p>The morning briefing: the lead, the stories that matter, weather, travel and last night's results, in your inbox before 7.</p></div>
<form action="{E(form)}" method="post" target="_blank"><label class="sr" for="nlE">Email address</label><input id="nlE" type="email" name="{E(field)}" placeholder="Your email address" required><button>Sign me up</button></form>{follow_line()}</section>"""

def follow_line():
    """Other free ways to follow The Seax, under the newsletter form on every page (22 Nov 2026): the WhatsApp channel,
    Facebook, X, and Google's "preferred sources" (readers who choose us see more of The Seax in Google's Top Stories)."""
    bits = []
    if CFG.get("whatsappChannel"):
        bits.append(f'<a href="{E(CFG["whatsappChannel"])}" target="_blank" rel="noopener">our WhatsApp channel</a>')
    if CFG.get("facebookPage"):
        bits.append(f'<a href="{E(CFG["facebookPage"])}" target="_blank" rel="noopener">Facebook</a>')
    if CFG.get("xAccount"):
        bits.append(f'<a href="{E(CFG["xAccount"])}" target="_blank" rel="noopener">X</a>')
    bits.append('<a href="https://www.google.com/preferences/source?q=theseax.com" target="_blank" rel="noopener">see more of The Seax on Google</a>')
    return ('<p style="flex-basis:100%;margin:0;font-size:14.5px;line-height:1.5">Also free: follow The Seax on '
            + ", ".join(bits[:-1]) + ", or " + bits[-1] + ' by adding us as a preferred source.</p>'
            '<style>.nl p a{color:#fff;text-decoration:underline;font-weight:700}</style>')

def foot():
    mail = CFG["contactEmail"]
    social = []
    if CFG.get("whatsappChannel"):
        social.append(f'<a href="{E(CFG["whatsappChannel"])}">WhatsApp channel</a>')
    if CFG.get("facebookPage"):
        social.append(f'<a href="{E(CFG["facebookPage"])}">Facebook</a>')
    local = " · ".join(f'<a href="/news/{sl}/">{E(nm)}</a>' for _k, sl, nm, *_ in AREA_PAGES)
    return f"""<footer class="foot"><div class="wrap">
  <p class="area-links"><b>Local news:</b> <a href="/news/">All Essex</a> · {local}</p>
  <p class="area-links"><b>Topics:</b> {topic_links()}</p>
  {('<p class="area-links"><b>Running stories:</b> ' + place_links("issue") + '</p>') if place_links("issue") else ''}
  <p><b>The Seax</b> brings together Essex news, sport and life from trusted local and national sources. Every story links to the original reporting.</p>
  <p class="foot-mail"><b>Contact The Seax:</b> news tips {mlink("news")} · sport {mlink("sport")} · events {mlink("events")} · community and charity {mlink("community")} · corrections {mlink("corrections")} · everything else {mlink("info")}</p>
  <p><a href="/about/">About The Seax</a> · <a href="/investigates/">Seax Investigates</a> · <a href="/whats-on/">What's on</a>{' · <a href="/whats-on/christmas/">Christmas in Essex</a>' if XMAS_HTML else ''} · <a href="/podcast.xml">Podcast feed</a> · <a href="/standards/">Editorial standards</a> · <a href="/corrections/">Corrections</a> · <a href="/contact/">Contact us</a> · <a href="/briefing/">Morning briefing</a> · <a href="/feed.xml">RSS</a>{' · ' + ' · '.join(social) if social else ''}</p>
</div></footer>
<a class="totop" href="#top" aria-label="Back to top" hidden>&uarr;</a>
<script>(function(){{var b=document.querySelector(".totop");if(!b)return;b.hidden=false;var on=false;
function c(){{var s=(window.scrollY||document.documentElement.scrollTop)>900;if(s!==on){{on=s;b.classList.toggle("show",s);}}}}
window.addEventListener("scroll",c,{{passive:true}});c();
b.addEventListener("click",function(e){{e.preventDefault();var r=window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches;window.scrollTo({{top:0,behavior:r?"auto":"smooth"}});}});}})();</script>
"""

SHARE_JS = """<script>
document.addEventListener("click",function(e){
  var b=e.target.closest("[data-share]"); if(!b) return;
  var url=b.getAttribute("data-url"), title=b.getAttribute("data-title");
  if(b.dataset.share==="native"){ if(navigator.share){ navigator.share({title:title,url:url}).catch(function(){}); e.preventDefault(); } }
  else if(b.dataset.share==="copy"){ e.preventDefault(); try{ navigator.clipboard.writeText(url).then(function(){ b.textContent="Link copied"; setTimeout(function(){ b.textContent="Copy link"; },2500); }); }catch(_){ b.textContent=url; } }
});
if(!navigator.share){ document.querySelectorAll('[data-share="native"]').forEach(function(n){ n.style.display="none"; }); }
</script>"""

def share_bar(url, title):
    t = quote(title + " " + url)
    return f"""<div class="share">
  <button data-share="native" data-url="{E(url)}" data-title="{E(title)}">Share</button>
  <a class="wa" href="https://wa.me/?text={t}" target="_blank" rel="noopener">WhatsApp</a>
  <a href="https://www.facebook.com/sharer/sharer.php?u={quote(url, safe='')}" target="_blank" rel="noopener">Facebook</a>
  <a href="https://x.com/intent/post?url={quote(url, safe='')}&amp;text={quote(title)}" target="_blank" rel="noopener">X</a>
  <button data-share="copy" data-url="{E(url)}" data-title="{E(title)}">Copy link</button>
</div>"""

# ---------- stock photos (tools/photos.py) ----------
try:
    PHOTOS = json.load(open(os.path.join(ROOT, "data", "photos.json"), encoding="utf-8"))
except Exception:
    PHOTOS = {}
# Owner's rule (23 Nov 2026): "Unless there is a picture from Creative Commons which absolutely places the correct pic
# at the exact right place ... we should stick with maps." Generic stock photos (Openverse) are no longer shown: only
# Wikimedia Commons photos of the story's exact named place and pictures the owner supplied (kind "owner") remain.
PHOTOS = {k: v for k, v in PHOTOS.items() if isinstance(v, dict) and v.get("kind") in ("commons", "owner")}

# Owner-supplied file photos of people named in a headline (data/portraits.json; owner's choice, Nov 2026). They
# override every other picture on the card, story page and share card, with the photographer's credit and licence.
try:
    PORTRAITS = json.load(open(os.path.join(ROOT, "data", "portraits.json"), encoding="utf-8"))
    # "generic": true (topic pictures such as the jail cell or energy hob, owner 25 Nov 2026) are tried after every story-specific entry
    PORTRAITS = [x for x in PORTRAITS if not x.get("generic")] + [x for x in PORTRAITS if x.get("generic")]
    # a picture pinned to one story ("match": "(?!x)x") beats every name or logo rule (owner, 24 Dec 2026: the RSPCA logo replaced his turkey picture)
    PORTRAITS.sort(key=lambda x: 0 if x.get("match") == "(?!x)x" else 1)
except Exception:
    PORTRAITS = []

def portrait_of(it):
    h = str(it.get("headline") or "")
    sid = it.get("id")
    for p in PORTRAITS:
        try:
            # an entry may name its story by "id" (official bodies' own pictures, Nov 2026), so a rewritten headline keeps it
            # "notMatch" (charity logos, 22 Nov 2026): a headline matching it never picks the picture up by name, only by id
            # "textMatch" (owner, 27 Nov 2026: the Chelmsford Crown Court picture for cases heard there): searched in the
            # headline, summary, body and key points, for generic pictures where the court is named only in the text
            tm = p.get("textMatch") and not (p.get("notMatch") and re.search(p["notMatch"], h, re.I)) and re.search(
                p["textMatch"], " ".join([h, str(it.get("summary") or "")] + [str(x) for x in (it.get("body") or []) + (it.get("points") or []) if isinstance(x, str)]))
            if (sid and sid in (p.get("ids") or [])) or tm or (p.get("match") and re.search(p["match"], h) and not (p.get("notMatch") and re.search(p["notMatch"], h, re.I))):
                alts = p.get("alts") or []
                if alts:  # alternate pictures hour by hour, in step with the page's portraitTurn (owner's choice, 12 Nov 2026)
                    i = int(time.time() // 3600) % (len(alts) + 1)
                    if i:
                        return {**p, **alts[i - 1]}
                return p
        except Exception:
            pass
    return None

def portrait_credit(p):
    """About page credit line for an entry in data/portraits.json. Labelled owner-supplied pictures get a plain
    "picture by" credit with no licence wording (owner's choice, 14 Nov 2026); file photos keep the full licence line."""
    if p.get("label"):
        if not p.get("creator"):
            return ""
        via = f', via <a href="{E(p["source"])}" rel="noopener">{E(p.get("provider") or "source")}</a>' if safe_url(p.get("source")) and (p.get("provider") or "") != p.get("creator") else ""
        return f'<li>{E(p["name"])}: picture by {E(p["creator"])}{via}</li>'
    if not p.get("creator"):
        return ""
    if not (p.get("license") and safe_url(p.get("licenseUrl"))):  # 31 Dec 2026: no licence recorded, so never print licence wording
        if p.get("creator") == "The Seax":
            return ""
        via = f', <a href="{E(p["source"])}" rel="noopener">source</a>' if safe_url(p.get("source")) else ""
        return f'<li>{E(p["name"])}: picture by {E(p["creator"])}{via}</li>'
    return (f'<li>{E(p["name"])} (file photo): photo by {E(p["creator"])}, <a href="{E(p["licenseUrl"])}" rel="license noopener">{E(p["license"])}</a>, '
            f'via <a href="{E(p["source"])}" rel="noopener">{E(p.get("provider") or "source")}</a>; set on a blurred background and shared under the same licence</li>')

def _is_cc(p):
    return "CC" in str(p.get("license") or "") or "creativecommons" in str(p.get("licenseUrl") or "")

def cc_credit_html(p, text=None):
    """Full Creative Commons credit (owner, 18 Dec 2026: "On Creative Commons pics you must do full credit"):
    the author, where the picture came from (linked) and the licence (linked). With text (an owner caption), the caption
    is kept and the missing parts are added, with the licence and the source turned into links."""
    lic_name = str(p.get("license") or "").strip()
    lic = f'<a href="{E(p["licenseUrl"])}" target="_blank" rel="noopener license">{E(lic_name)}</a>' if safe_url(p.get("licenseUrl")) and lic_name else E(lic_name)
    prov = str(p.get("provider") or "").strip()
    if not prov:
        s = str(p.get("source") or "")
        prov = "Wikimedia Commons" if "wikimedia" in s else "Geograph" if "geograph" in s else "Flickr" if "flickr" in s else "UK Parliament" if "parliament" in s else "source"
    src = f'<a href="{E(p["source"])}" target="_blank" rel="noopener">{E(prov)}</a>' if safe_url(p.get("source")) else E(prov)
    creator = re.split(r",\s*CC\b", str(p.get("creator") or ""))[0].strip()
    if text is None:
        return f'Photo: {E(creator)}, via {src}, {lic}' if creator else f'Photo via {src}, {lic}'
    out = E(text).rstrip()
    if lic_name and lic_name in text:
        out = out.replace(E(lic_name), lic, 1)
    elif lic_name:
        out = out.rstrip(".") + ", " + lic
    if prov != "source" and prov in text and safe_url(p.get("source")):
        out = out.replace(E(prov), src, 1)
    elif safe_url(p.get("source")):
        out = out.rstrip(".") + ", via " + src
    if creator and creator not in text:
        out = out.rstrip(".") + ". Photo: " + E(creator)
    return out

def portrait_figure(p):
    lab = p.get("label") or "File photo"  # e.g. "Mock-up" for an artist's impression (owner's choice, 11 Nov 2026)
    if _is_cc(p):  # Creative Commons: always the full credit, whatever caption setting the entry has (owner, 18 Dec 2026)
        tall = p.get("tall")
        img = (f'<img src="{E(p["wide"])}?v=1" width="{E(p.get("w") or 1200) if tall else 1200}" height="{E(p.get("h") or 655) if tall else 655}" '
               f'alt="{E(p.get("name") or "")}" loading="eager" fetchpriority="high">')
        if p.get("plainCaption"):
            cap = cc_credit_html(p, p["plainCaption"])
        else:
            cap = (f'<b>{E(p["name"])}</b>. ' if p.get("name") and not p.get("label") else (f'{E(p["caption"])}. ' if p.get("caption") else "")) + cc_credit_html(p)
        return f'<figure class="stock{" tall" if tall else ""}">{img}<figcaption>{cap}</figcaption></figure>'

    lic = f'<a href="{E(p["licenseUrl"])}" target="_blank" rel="noopener license">{E(p["license"])}</a>' if safe_url(p.get("licenseUrl")) else E(p.get("license"))
    src = f' via <a href="{E(p["source"])}" target="_blank" rel="noopener">{E(p.get("provider") or "source")}</a>' if safe_url(p.get("source")) else ""
    if p.get("plainCaption"):  # exactly this caption, shown once (owner, 23 Nov 2026: "Credit: family handout - Paul Spearing.")
        # "tall" portrait pictures are shown whole at their own shape here too (owner, 16 Dec 2026: "pic is cut off")
        return (f'<figure class="stock{" tall" if p.get("tall") else ""}"><img src="{E(p["wide"])}?v=1" width="{E(p.get("w") or 1200) if p.get("tall") else 1200}" height="{E(p.get("h") or 655) if p.get("tall") else 655}" alt="{E(p["name"])}" loading="eager" fetchpriority="high">'
                f'<figcaption>{E(p["plainCaption"])}</figcaption></figure>')
    if p.get("noCaption"):  # no caption or credit at all (owner's choice, 17 Nov 2026)
        if re.fullmatch(r"/img/[\w/.-]+\.svg", str(p.get("animated") or "")):  # a moving version (owner, 31 Dec 2026: New Year fireworks); the still one for readers who ask for less motion
            return (f'<figure class="stock"><picture><source media="(prefers-reduced-motion: reduce)" srcset="{E(p["wide"])}?v=1">'
                    f'<img src="{E(p["animated"])}?v=1" width="1200" height="655" alt="{E(p["name"])}" loading="eager" fetchpriority="high"></picture></figure>')
        return (f'<figure class="stock"><img src="{E(p["wide"])}?v=1" width="1200" height="655" alt="{E(p["name"])}" loading="eager" fetchpriority="high"></figure>')
    if p.get("label"):  # short caption for labelled images such as a mock-up (owner's choice, 11 Nov 2026)
        # "tall": a portrait picture (e.g. a traffic map screenshot) shown whole at its own shape (owner, 23 Nov 2026)
        return (f'<figure class="stock{" tall" if p.get("tall") else ""}"><img src="{E(p["wide"])}?v=1" width="{E(p.get("w") or 1200)}" height="{E(p.get("h") or 655)}" alt="{E(lab)}: {E(p["name"])}" loading="eager" fetchpriority="high">'
                f'<figcaption>{(E(p["caption"]) + ". ") if p.get("caption") else ""}<b>{E(lab)}</b>{(": " + E(p["creator"])) if p.get("creator") else ""}</figcaption></figure>')
    return (f'<figure class="stock"><img src="{E(p["wide"])}?v=1" width="1200" height="655" alt="{E(lab)} of {E(p["name"])}" loading="eager" fetchpriority="high">'
            f'<figcaption><b>{E(p["name"])}</b>. {E(lab)}{E(p.get("note") or "")}. {"Image" if p.get("label") else "Photo"}: {E(p["creator"])}{src}{", " + lic if p.get("license") else ""}{"" if p.get("label") else ", set on a blurred background"}.</figcaption></figure>')

def stock_figure(it, sec):
    p = PHOTOS.get(it.get("id")) if sec != "sport" and not it.get("noPhoto") else None
    if not p:
        return ""
    who = f'<a href="{E(p["creatorUrl"])}" target="_blank" rel="noopener">{E(p["creator"])}</a>' if safe_url(p.get("creatorUrl")) else E(p.get("creator"))
    lic = f'<a href="{E(p["licenseUrl"])}" target="_blank" rel="noopener">{E(p["license"])}</a>' if safe_url(p.get("licenseUrl")) else E(p.get("license"))
    src = f' via <a href="{E(p["source"])}" target="_blank" rel="noopener">{E(p.get("provider") or "source")}</a>' if safe_url(p.get("source")) else ""
    if p.get("kind") == "owner" and not p.get("creator") and (p.get("noCaption") is True or "llustration" in str(p.get("label") or "")):  # never "Illustration" (owner, 18 Dec 2026)  # owner's choice (15 Nov 2026): no label, caption or credit at all
        return (f'<figure class="stock"><img src="{E(p["file"])}" width="{E(p.get("w") or 1200)}" height="{E(p.get("h") or 800)}" alt="{E(p.get("title") or "")}" loading="eager" fetchpriority="high"></figure>')
    if p.get("kind") == "owner" and not p.get("creator"):  # owner's picture with no credit: caption is its "label" in small type (e.g. "AI illustration"), else just "File photo"
        return (f'<figure class="stock"><img src="{E(p["file"])}" width="{E(p.get("w") or 1200)}" height="{E(p.get("h") or 800)}" alt="{E((p.get("label") or "File photo") + (": " + p["title"] if p.get("title") else ""))}" loading="eager" fetchpriority="high">'
                f'<figcaption>{"<small>" + E(p["label"]) + "</small>" if p.get("label") else "<b>File photo</b>"}</figcaption></figure>')
    if p.get("kind") in ("commons", "owner"):  # Wikimedia Commons file photo, or a picture the owner supplied for this story (kind "owner"), of the story's own subject (owner's rule, Nov 2026)
        return (f'<figure class="stock"><img src="{E(p["file"])}" width="{E(p.get("w") or 1200)}" height="{E(p.get("h") or 800)}" alt="{E("File photo: " + (p.get("title") or p.get("keyword") or ""))}" loading="eager" fetchpriority="high">'
                f'<figcaption><b>File photo</b>{": " + E(p.get("title")) if p.get("title") else ""}. Photo: {who}, {lic}{src}</figcaption></figure>')
    return (f'<figure class="stock"><img src="{E(p["file"])}" width="{E(p.get("w") or 1200)}" height="{E(p.get("h") or 800)}" alt="{E("Stock photo: " + (p.get("title") or p.get("keyword") or ""))}" loading="eager" fetchpriority="high">'
            f'<figcaption><b>Stock photo</b>, not the scene of this story. {E(p.get("title") or "")}{" · " if p.get("title") else ""}{who}, {lic}{src}</figcaption></figure>')


# ---------- town and sport photos on story pages (owner's rule, 11 Nov 2026) ----------
# Every story page shows the picture its front-page card shows, so social media share cards carry it too. When no
# specific photo rule above applies, the page uses the same town photograph (img/places) or sport photograph
# (img/sport) as the front page, with a 1200x630 share crop in img/og/place-<key>.jpg or img/og/sport-<file>.jpg.
# Same rules as the page's townKeyOf, sportKindOf and sportPhotoSrc. Stories the front page draws as a map or as
# artwork (courts, police, weather, bonfire and other drawn occasions) keep their branded share card.
TOWN_PHOTO_SKIP = {"police", "crime", "court", "appeal", "tribute", "fire", "ambulance"}
TOWN_ALIAS = [(re.compile(r), k) for r, k in [
    (r"^(chelmsford|moulsham|great baddow|broomfield|springfield|writtle|galleywood)$", "chelmsford"),
    (r"^(colchester|stanway|lexden|highwoods)$", "colchester"),
    (r"^(southend(-on-sea)?|westcliff(-on-sea)?|southchurch|prittlewell|thorpe bay)$", "southend"),
    (r"^(leigh(-on-sea)?|old leigh)$", "leigh"), (r"^(shoebury(ness)?|foulness( island)?)$", "shoebury"),
    (r"^(basildon|laindon|vange)$", "basildon"), (r"^billericay$", "billericay"), (r"^wickford$", "wickford"),
    (r"^(brentwood|shenfield|hutton)$", "brentwood"), (r"^(grays|chafford hundred|thurrock|west thurrock)$", "grays"),
    (r"^(tilbury|west tilbury|east tilbury)$", "tilbury"), (r"^purfleet(-on-thames)?$", "purfleet"),
    (r"^(stanford[- ]le[- ]hope|corringham)$", "stanford"), (r"^(harlow|old harlow)$", "harlow"), (r"^epping$", "epping"),
    (r"^(loughton|debden)$", "loughton"), (r"^chigwell$", "chigwell"), (r"^waltham abbey$", "walthamabbey"),
    (r"^saffron walden$", "saffronwalden"), (r"^(great )?dunmow$", "dunmow"), (r"^stansted mountfitchet$", "stansted"),
    (r"^braintree$", "braintree"), (r"^witham$", "witham"), (r"^halstead$", "halstead"), (r"^coggeshall$", "coggeshall"),
    (r"^(maldon|heybridge)$", "maldon"), (r"^burnham([- ]on[- ]crouch)?$", "burnham"), (r"^south woodham ferrers$", "swf"),
    (r"^rayleigh$", "rayleigh"), (r"^rochford$", "rochford"), (r"^canvey( island)?$", "canvey"), (r"^(south )?benfleet$", "benfleet"),
    (r"^clacton(-on-sea)?$", "clacton"), (r"^frinton(-on-sea)?$", "frinton"), (r"^walton(-on-the-naze)?$", "walton"),
    (r"^(harwich|dovercourt)$", "harwich"), (r"^brightlingsea$", "brightlingsea"), (r"^wivenhoe$", "wivenhoe"), (r"^((west|east) )?mersea( island)?$", "mersea")]]
DRAWN_SEASON_RX = re.compile(r"new year'?s? eve|new year celebrations|new year fireworks|hogmanay|new year'?s? day|bonfire|firework|guy fawkes|hallowe'?en|trick[- ]or[- ]treat|pumpkin|\beaster\b", re.I)
SPORT_PHOTO_FILES = {"football": ["football", "football-2", "football-3", "football-4"], "cricket": ["cricket"], "tennis": ["tennis"],
                     "rugby": ["rugby"], "cycling": ["cycling"], "icehockey": ["icehockey"], "golf": ["golf"], "racing": ["racing"], "boxing": ["boxing"]}
SPORT_NAME = {"football": "Football", "cricket": "Cricket", "tennis": "Tennis", "rugby": "Rugby", "cycling": "Cycling",
              "icehockey": "Ice hockey", "golf": "Golf", "racing": "Racing", "boxing": "Boxing"}
SPORT_PICK = {}
try:
    TOWN_CREDITS = json.load(open(os.path.join(ROOT, "img", "places", "credits.json"), encoding="utf-8"))
except Exception:
    TOWN_CREDITS = {}

def jpeg_size(path, default=(1200, 800)):
    """Width and height of a JPEG from its SOF marker (standard library only)."""
    try:
        with open(path, "rb") as f:
            d = f.read(200000)
        i = 2
        while i < len(d) - 9:
            if d[i] != 0xFF:
                i += 1; continue
            m = d[i + 1]
            if m in (0xC0, 0xC1, 0xC2):
                return (d[i + 7] << 8 | d[i + 8], d[i + 5] << 8 | d[i + 6])
            i += 2 + (d[i + 2] << 8 | d[i + 3])
    except Exception:
        pass
    return default

# Essex cricket stories (the county side: Essex CCC, Essex Eagles, Essex Women) use the owner's photo of an Essex match
# instead of the cricket ball (owner's rule, 14 Nov 2026). Club cricket where "Essex" is only the league name keeps the
# ball. Same rule as the page's isEssexCricket.
ESSEX_CRICKET_LEAGUE_RX = re.compile(r"\bessex\s+(?:(?:premier|cricket|t20|sunday|women's|youth|county)\s+)*league\b", re.I)

def is_essex_cricket(it):
    t = ESSEX_CRICKET_LEAGUE_RX.sub(" ", " ".join(str(it.get(k) or "") for k in ("headline", "summary", "org", "source", "club")))
    return bool(re.search(r"\bessex\b", t, re.I))

# Southend United stories always show the owner's photo of the club crest on a wall at the ground (owner's rule,
# 20 Nov 2026) instead of the football photos and the club colours card. Same rule as the page's isSouthendUnited.
def is_southend_united(it, sec="sport"):
    if club_of(it, sec) != "Southend United":
        return False
    t = " ".join(str(it.get(k) or "") for k in ("headline", "summary"))
    return not re.search(r"\bsouthend manor\b", t, re.I) or bool(re.search(r"\bsouthend united\b|\bshrimpers\b", t, re.I))

def sport_kind(it, sec):
    sa = str(it.get("sportArt") or "").lower()
    if sa in SPORT_PHOTO_FILES or sa == "athletics":
        return sa
    k = str(it.get("icon") or "").lower() or icon_of(it, sec)
    tag = str(it.get("tag") or "").lower()
    if not (k in ("football", "racing", "cricket", "sport") or re.match(r"^(football|racing|cricket|ice hockey|rugby|sport|athletics|cycling|tennis|golf|boxing)$", tag)):
        return None
    t = f" {tag} {str(it.get('headline') or '').lower()} {str(it.get('summary') or '').lower()} "
    if k == "cricket" or re.search(r"cricket|county championship|\bt20\b|\bwicket|\binnings\b", t): return "cricket"
    if k == "racing" or re.search(r"\bracing\b|racecourse|race ?day|jockey|\btrainer\b|\bhorses?\b|\bfurlong", t): return "racing"
    if re.search(r"ice hockey|chieftains|\bnihl\b", t): return "icehockey"
    if re.search(r"\brugby\b", t): return "rugby"
    if re.search(r"\btennis\b|wimbledon|\bwta\b|\batp\b", t): return "tennis"
    if re.search(r"\bgolf", t): return "golf"
    if re.search(r"\bboxing\b(?! (?:day|week))|\bboxers?\b|\bbout\b|heavyweight|middleweight|welterweight|title fight", t): return "boxing"
    if re.search(r"cycling|cyclist|\bgiro\b|tour de france|velodrome|\bbike race", t): return "cycling"
    if k == "football" or re.search(r"football|\bfc\b|\bleague\b|\bunited\b|\bgoal", t): return "football"
    return "athletics"

def js_hash(sid):
    h = 0
    for c in str(sid):
        h = (h * 31 + ord(c)) & 0xFFFFFFFF
    return h

def _load_clubs():
    """The page's CLUBS list (name and match pattern), read from index.html so the two never drift apart."""
    try:
        page = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
        i = page.index("const CLUBS = {"); j = page.index("};", i)
        return [(n, re.compile(rx)) for n, rx in re.findall(r'^\s*"([^"]+)":\s*\{re:/(.*?)/[a-z]*,', page[i:j], re.M)]
    except Exception:
        return []
CLUBS = _load_clubs()
CLUB_NAMES = {n for n, _ in CLUBS}
CLUB_CARDS = set()

def club_of(it, sec):
    if it.get("club") in CLUB_NAMES:
        return it["club"]
    k = str(it.get("icon") or "").lower() or icon_of(it, sec)
    if not (k == "football" or re.search(r"football|ice hockey", str(it.get("tag") or ""), re.I)):
        return None
    for field in (it.get("headline"), it.get("summary")):
        t = str(field or "").lower()
        best, at = None, 10 ** 9
        for name, rx in CLUBS:
            m = rx.search(t)
            if m and m.start() < at:
                best, at = name, m.start()
        if best:
            return best
    return None

def pick_sport(ed):
    """Rotate the football photos like the page: newest first, never the same photo twice in a row."""
    SPORT_PICK.clear()
    def tm(x):
        return max((parse_t(x.get("updated")) or datetime.min.replace(tzinfo=timezone.utc)), (parse_t(x.get("time")) or datetime.min.replace(tzinfo=timezone.utc)))
    lst = [("sport", x) for x in (ed.get("sport") or {}).get("stories", []) or [] if isinstance(x, dict) and x.get("id")] + \
          [("news", x) for x in ed.get("stories", []) or [] if isinstance(x, dict) and x.get("id")]
    CLUB_CARDS.clear()
    clubbed = sorted([x for sec, x in lst if sec == "sport" and club_of(x, sec) and not is_southend_united(x, sec)], key=tm, reverse=True)
    CLUB_CARDS.update(x["id"] for n, x in enumerate(clubbed) if n % 2 == 1)  # every other club story shows club colours
    lst = [p for p in lst if p[1]["id"] not in CLUB_CARDS and not is_southend_united(p[1], p[0])]
    prev = {}
    for sec, x in sorted(lst, key=lambda p: tm(p[1]), reverse=True):
        k = sport_kind(x, sec)
        files = SPORT_PHOTO_FILES.get(k) or []
        if len(files) < 2:
            continue
        v = js_hash(x["id"]) % len(files)
        if v == prev.get(k):
            v = (v + 1) % len(files)
        SPORT_PICK[x["id"]] = v
        prev[k] = v

def town_key(it, sec):
    if sec == "sport" or icon_of(it, sec) in TOWN_PHOTO_SKIP or str(it.get("icon") or "").lower() in TOWN_PHOTO_SKIP:
        return None
    parts = [re.sub(r"\s+(town centre|district)$", "", x).strip() for x in re.split(r"\s*(?:,|&|/|\band\b)\s*", str(it.get("place") or "").lower())]
    parts = [x for x in parts if x]
    keys = []
    for x in parts:
        for rx, k in TOWN_ALIAS:
            if rx.search(x):
                if k not in keys:
                    keys.append(k)
                break
    first = next((k for rx, k in TOWN_ALIAS if parts and rx.search(parts[0])), None)
    # owner's rule (23 Nov 2026): a general view of the town does not show where the story happened, so stories get
    # the map instead; only the owner's own town pictures (TOWN_CREDITS "own", e.g. Shoeburyness) are still used
    return first if first and len(keys) <= 2 and first in TOWN_CREDITS and TOWN_CREDITS[first].get("own") else None

def fallback_photo(it, sec, card):
    """(figure html, share image path) for a story with no specific photo, or ("", "") to keep the branded card."""
    if card == "hospital":
        return ('<figure class="stock"><img src="/img/topics/hospital.jpg?v=1" width="1200" height="655" alt="Library photo: a hospital" loading="eager" fetchpriority="high">'
                '<figcaption><b>Hospital</b>. Library image, not the scene of this story.</figcaption></figure>', "/img/og/hospital.jpg")
    if card not in set(CARD_FOR.values()) | {"news", "feature", "default"} or it.get("showMap") is True:
        return "", ""
    k = sport_kind(it, sec)
    if k in SPORT_PHOTO_FILES:
        files = SPORT_PHOTO_FILES[k]
        f = files[SPORT_PICK.get(it.get("id"), 0) % len(files)]
        if k == "cricket" and is_essex_cricket(it) and os.path.exists(os.path.join(ROOT, "img", "og", "sport-cricket-essex.jpg")):
            f = "cricket-essex"
        if k == "football" and is_southend_united(it, sec) and os.path.exists(os.path.join(ROOT, "img", "og", "sport-southend.jpg")):
            w, h = jpeg_size(os.path.join(ROOT, "img", "sport", "southend.jpg"))
            return (f'<figure class="stock"><img src="/img/sport/southend.jpg?v=1" width="{w}" height="{h}" alt="Library photo: the Southend United crest" loading="eager" fetchpriority="high">'
                    f'<figcaption><b>Southend United</b>. Library image, not the scene of this story.</figcaption></figure>', "/img/og/sport-southend.jpg")
        if os.path.exists(os.path.join(ROOT, "img", "og", f"sport-{f}.jpg")):
            w, h = jpeg_size(os.path.join(ROOT, "img", "sport", f + ".jpg"))
            return (f'<figure class="stock"><img src="/img/sport/{f}.jpg?v=1" width="{w}" height="{h}" alt="Library photo: {E(SPORT_NAME[k].lower())}" loading="eager" fetchpriority="high">'
                    f'<figcaption><b>{E(SPORT_NAME[k])}</b>. Library image, not the scene of this story.</figcaption></figure>', f"/img/og/sport-{f}.jpg")
        return "", ""
    if k:  # athletics and other drawn sport art keep the branded card
        return "", ""
    ic = icon_of(it, sec)
    if ic == "weather" or it.get("wx") or DRAWN_SEASON_RX.search(str(it.get("headline") or "")):
        return "", ""
    tk = town_key(it, sec)
    cr = TOWN_CREDITS.get(tk) if tk else None
    if not cr or not os.path.exists(os.path.join(ROOT, "img", "og", f"place-{tk}.jpg")):
        return "", ""
    if cr.get("own"):  # the owner's own photo (Shoeburyness and Foulness, owner's rule, 14 Nov 2026): no credit line
        w, h = jpeg_size(os.path.join(ROOT, "img", "places", tk + ".jpg"))
        return (f'<figure class="stock"><img src="/img/places/{tk}.jpg?v=1" width="{w}" height="{h}" alt="Library photo: {E(cr.get("what"))}" loading="eager" fetchpriority="high">'
                f'<figcaption><b>{E(cr.get("what"))}</b>. Library image, not the scene of this story.{" Picture: " + E(cr["credit"]) + "." if cr.get("credit") else ""}</figcaption></figure>',
                f"/img/og/place-{tk}.jpg")
    lic = cr.get("license") or ""
    licl = "public domain" if lic in ("Public domain", "CC0") else lic
    lic_html = f'<a href="{E(cr["licenseUrl"])}" target="_blank" rel="noopener license">{E(licl)}</a>' if safe_url(cr.get("licenseUrl")) else E(licl)
    via = f', via <a href="{E(cr["source"])}" target="_blank" rel="noopener">Wikimedia Commons</a>' if safe_url(cr.get("source")) else ""
    w, h = jpeg_size(os.path.join(ROOT, "img", "places", tk + ".jpg"))
    return (f'<figure class="stock"><img src="/img/places/{tk}.jpg?v=1" width="{w}" height="{h}" alt="File photo: {E(cr.get("what"))}" loading="eager" fetchpriority="high">'
            f'<figcaption><b>{E(cr.get("what"))}</b>. File photo, not the scene of this story. Photo: {E(cr.get("by"))}, {lic_html}{via}.</figcaption></figure>',
            f"/img/og/place-{tk}.jpg")

# ---------- story page map (owner's rule, 11 Nov 2026: every story page has a picture) ----------
# A story with no photo of any kind (no library, stock, town or sport photo, or the owner chose "map only") shows the
# same Essex map its front-page card draws: the story's places pinned and their districts shaded, or the whole county
# for county-wide stories. The map data (district outlines, places, reference towns) is read from index.html so the
# two always match; this is a straight port of the page's storyPins, storyDistricts, storyMap and mapCaption.
_MAP = None

def _map_data():
    global _MAP
    if _MAP is None:
        src = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
        grab = lambda n: re.search(r"^const " + n + r" = (.*?);\s*$", src, re.M).group(1)
        ad = re.sub(r"([{,]\s*)([a-z_]+):", r'\1"\2":', grab("AREA_DISTRICTS"))
        _MAP = {"M": json.loads(grab("ESSEX_MAP")), "P": json.loads(grab("ESSEX_PLACES")), "REF": json.loads(grab("REF_TOWNS")),
                "AD": json.loads(ad)}
        keys = sorted(_MAP["P"], key=len, reverse=True)
        _MAP["RX"] = [(k, re.compile(r"(^|[^a-z])" + re.sub(r"[-\s]", r"[-\\s]", re.escape(k).replace("\\ ", " ").replace("\\-", "-")) + r"(?![a-z])", re.I)) for k in keys]
    return _MAP

def story_pins(it):
    D = _map_data(); M = D["M"]
    pins, seen = [], set()
    def add(name, x, y, d):
        key = (round(x), round(y))
        if key not in seen:
            seen.add(key); pins.append({"name": name, "x": x, "y": y, "d": d})
    try:
        lat, lon = float(it.get("lat")), float(it.get("lon"))
        x, y = (lon - M["lon0"]) * M["kx"] * M["k"], (M["lat1"] - lat) * M["k"]
        add(re.split(r"[,&]", str(it.get("place") or ""))[0].strip() or "Here", x, y, None)
    except (TypeError, ValueError):
        pass
    def scan(txt):
        t = " " + str(txt or "") + " "
        for k, rx in D["RX"]:
            if rx.search(t):
                p = D["P"][k]; add(k, p[0], p[1], p[2]); t = rx.sub(" ", t, count=1)
    for f in ("place", "headline", "summary"):
        if not pins:
            scan(it.get(f))
    return pins[:3]

def story_districts(it, pins):
    D = _map_data()
    lit = []
    for p in pins:
        if p["d"] and p["d"] not in lit:
            lit.append(p["d"])
    if not lit:
        for a in it.get("areas") or []:
            for d in D["AD"].get(a, []):
                if d not in lit:
                    lit.append(d)
    return lit

def map_caption(it):
    pins = story_pins(it); lit = story_districts(it, pins)
    if pins:
        extra = f" · {lit[0]} district" if len(lit) == 1 and not any(p["name"].lower().startswith(re.split(r"[- ]", lit[0].lower())[0]) for p in pins) else ""
        return " · ".join(p["name"] for p in pins) + extra
    return " · ".join(lit) if lit else "Across Essex"

def _mix(hex_c, pct, base="#fbf8f1"):
    a = [int(hex_c[i:i + 2], 16) for i in (1, 3, 5)]; b = [int(base[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x * pct + y * (1 - pct)):02x}" for x, y in zip(a, b))

def story_map_svg(it, colour, aspect=0.5, zoom=760):
    D = _map_data(); M = D["M"]
    pins = story_pins(it); lit = story_districts(it, pins); countywide = not pins and not lit
    if pins:
        xs, ys = [p["x"] for p in pins], [p["y"] for p in pins]
        dx, dy = max(xs) - min(xs), max(ys) - min(ys)
        need = max(dx * 1.7 + 160, (dy * 1.7 + 160) / aspect)
        fit = min(820, max(zoom, need))
        if dx <= fit * .9 and dy <= fit * aspect * .85:
            cx, cy, w = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, fit
        else:
            cx, cy, w = pins[0]["x"], pins[0]["y"], zoom
    elif lit:
        cs = [M["centroids"][d] for d in lit if d in M["centroids"]]
        cx, cy = sum(c[0] for c in cs) / len(cs), sum(c[1] for c in cs) / len(cs)
        w = max(zoom, 560 if len(lit) > 2 else 0)
    else:
        cx, cy, w = 520, 360, 1000  # county-wide: the whole county fits the wide story-page frame
    w = min(w, 820) if not countywide else w; h = w * aspect
    x0, y0 = max(0, min(M["w"] - w, cx - w / 2)), max(0, min(M["h"] - h, cy - h / 2))
    fs, sw = w / 42, w / 520
    font = "font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif"
    fills = {"lit": (_mix(colour, .78), "#fbf8f1"), "all": (_mix(colour, .16), "#a99f8b"), "ed": ("#fbf8f1", "#b9af9c")}
    parts = []
    for n, d in M["districts"].items():
        f, st = fills["lit" if n in lit else "all" if countywide else "ed"]
        parts.append(f'<path d="{d}" fill="{f}" stroke="{st}" stroke-width="{sw * 1.1:.2f}"/>')
    pinned = {p["name"].lower() for p in pins}
    refs = []
    for t in D["REF"]:
        if t.lower() in pinned or t not in D["P"]:
            continue
        x, y = D["P"][t][0], D["P"][t][1]
        if any(((p["x"] - x) ** 2 + (p["y"] - y) ** 2) ** .5 < w / 9 for p in pins) or not (x0 <= x <= x0 + w and y0 <= y <= y0 + h):
            continue
        refs.append(f'<g><circle cx="{x}" cy="{y}" r="{fs * .22:.1f}" fill="#6d675c"/><text x="{x + fs * .45:.1f}" y="{y + fs * .32:.1f}" font-size="{fs * .78:.1f}" '
                    f'fill="#5a554b" stroke="#fbf8f1" stroke-width="{fs * .12:.1f}" paint-order="stroke" style="{font};font-weight:600">{E(t)}</text></g>')
    labels = []
    for d in lit:
        if d in M["centroids"] and not any(((p["x"] - M["centroids"][d][0]) ** 2 + (p["y"] - M["centroids"][d][1]) ** 2) ** .5 < w / 6 for p in pins):
            x, y = M["centroids"][d]
            labels.append(f'<text x="{x}" y="{y}" font-size="{fs * .8:.1f}" text-anchor="middle" fill="#fff" opacity=".9" style="{font};font-weight:800;letter-spacing:.12em">{E(d.upper())}</text>')
    placed, pin_svg = [], []
    for p in pins:
        r, lw, lh = fs * .42, len(p["name"]) * fs * .56 + fs * 1.1, fs * 1.7
        right = p["x"] + lw + fs < x0 + w
        tries = [(p["x"] + r + fs * .5 if right else p["x"] - r - fs * .5 - lw, p["y"] - fs * .85),
                 (p["x"] - r - fs * .5 - lw if right else p["x"] + r + fs * .5, p["y"] - fs * .85),
                 (p["x"] - lw / 2, p["y"] - r - fs * .4 - lh), (p["x"] - lw / 2, p["y"] + r + fs * .4)]
        hit = lambda t: any(t[0] < q[0] + q[2] and t[0] + lw > q[0] and t[1] < q[1] + q[3] and t[1] + lh > q[1] for q in placed)
        lx, ly = next((t for t in tries if not hit(t)), tries[0]); placed.append((lx, ly, lw, lh))
        pin_svg.append(f'<g><circle cx="{p["x"]}" cy="{p["y"]}" r="{r * 2.6:.1f}" fill="{colour}" opacity=".3"/>'
                       f'<circle cx="{p["x"]}" cy="{p["y"]}" r="{r:.1f}" fill="#fff" stroke="#14171f" stroke-width="{sw * 2.6:.2f}"/>'
                       f'<rect x="{lx:.1f}" y="{ly:.1f}" width="{lw:.1f}" height="{lh:.1f}" rx="{fs * .25:.1f}" fill="#14171f"/>'
                       f'<text x="{lx + fs * .55:.1f}" y="{ly + fs * 1.18:.1f}" font-size="{fs * .95:.1f}" fill="#fff" style="{font};font-weight:700">{E(p["name"])}</text></g>')
    cw = ""
    if countywide:
        c = M["centroids"]["Chelmsford"]
        cw = (f'<text x="{c[0]}" y="{c[1] + fs * .3:.1f}" font-size="{fs * 2.2:.1f}" text-anchor="middle" fill="{colour}" opacity=".35" '
              f'style="font-family:Georgia,serif;font-weight:900;letter-spacing:.2em">ESSEX</text>')
    what = ", ".join(p["name"] for p in pins) or ", ".join(lit) or "the whole county"
    return (f'<svg viewBox="{x0:.1f} {y0:.1f} {w:.1f} {h:.1f}" preserveAspectRatio="xMidYMid slice" role="img" aria-label="Map of Essex showing {E(what)}" '
            f'style="display:block;width:100%;height:auto;aspect-ratio:{1 / aspect:.3f};border-radius:10px;background:#d6e1e7">'
            f'<rect x="-2000" y="-2000" width="{M["w"] + 4000}" height="{M["h"] + 4000}" fill="#d6e1e7"/><path d="{M["context"]}" fill="#e7e0d1"/>'
            + "".join(parts) + "".join(labels) + "".join(refs) + cw + "".join(pin_svg) + "</svg>")

def map_figure(it, colour):
    return (f'<figure class="stock">{story_map_svg(it, colour)}'
            f'<figcaption><b>Where</b>. {E(map_caption(it))}</figcaption></figure>')

# ---------- map share pictures (27 Nov 2026) ----------
# A story with no photo shows the Essex map on its page, but its share picture used to be the plain branded section card,
# the same picture for hundreds of stories. Here the story's own map is drawn as a 1200x630 PNG (img/og/map/<id>-<hash>.png)
# and used as the share picture instead. It needs rsvg-convert or cairosvg; where neither is installed, or anything goes
# wrong, the story simply keeps its branded card, so a build can never fail because of this. Only stories from the last
# MAPCARD_DAYS days get a new picture drawn (older pages keep whatever they already have), which keeps the repo small.
MAPCARD_DIR = os.path.join(ROOT, "img", "og", "map")
MAPCARD_DAYS = 60  # long enough for Council Watch and court stories that stay in the edition for weeks
MAPCARD_MAX_PER_BUILD = 400
_MAPCARDS = None
_MAPCARD_DRAWN = 0

def _mapcard_index():
    global _MAPCARDS
    if _MAPCARDS is None:
        _MAPCARDS = {}
        if os.path.isdir(MAPCARD_DIR):
            for f in sorted(os.listdir(MAPCARD_DIR)):
                m = re.fullmatch(r"([a-z0-9-]+)-([0-9a-f]{8})\.png", f)
                if m:
                    _MAPCARDS.setdefault(m.group(1), []).append(f)
    return _MAPCARDS

def _rasterise(svg, out):
    import subprocess, tempfile
    tmp = tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False, encoding="utf-8")
    try:
        tmp.write(svg); tmp.close()
        try:
            r = subprocess.run(["rsvg-convert", "-w", "1200", "-h", "630", "-o", out, tmp.name], capture_output=True, timeout=30)
            ok = r.returncode == 0 and os.path.exists(out) and os.path.getsize(out) > 2000
        except Exception:
            ok = False
        if not ok:
            try:
                import cairosvg
                cairosvg.svg2png(url=tmp.name, write_to=out, output_width=1200, output_height=630)
                ok = os.path.exists(out) and os.path.getsize(out) > 2000
            except Exception:
                ok = False
        if ok:  # flat-colour map: a 64-colour palette cuts the file to about a third (needs Pillow; skipped without it)
            try:
                from PIL import Image
                Image.open(out).convert("RGB").quantize(colors=64, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(out, optimize=True)
            except Exception:
                pass
        return ok
    finally:
        try:
            os.unlink(tmp.name)
        except Exception:
            pass

def map_share_image(it, colour):
    """Share picture path for a map-only story ("/img/og/map/<id>-<hash>.png"), or "" to keep the branded card."""
    global _MAPCARD_DRAWN
    try:
        import hashlib
        sid = str(it.get("id") or "")
        if not slug_ok(sid):
            return ""
        have = _mapcard_index().get(sid, [])
        recent = True
        try:
            ts = datetime.fromisoformat(str(it.get("updated") or it.get("time")).replace("Z", "+00:00"))
            recent = datetime.now(timezone.utc) - ts < timedelta(days=MAPCARD_DAYS)
        except Exception:
            recent = False
        if not recent:
            return f"/img/og/map/{have[-1]}" if have else ""
        svg = story_map_svg(it, colour, aspect=630 / 1200)
        m = re.search(r'viewBox="([\d.\-]+) ([\d.\-]+) ([\d.\-]+) ([\d.\-]+)"', svg)
        if not m:
            return f"/img/og/map/{have[-1]}" if have else ""
        x0, y0, w, h = (float(v) for v in m.groups())
        bh, fs = h * .1, h * .052
        brand = (f'<rect x="{x0:.1f}" y="{y0 + h - bh:.1f}" width="{w:.1f}" height="{bh:.1f}" fill="#0e1b30"/>'
                 f'<rect x="{x0:.1f}" y="{y0 + h - bh:.1f}" width="{w:.1f}" height="{bh * .07:.2f}" fill="#d0a13a"/>'
                 f'<text x="{x0 + w * .03:.1f}" y="{y0 + h - bh * .32:.1f}" font-size="{fs:.1f}" fill="#f6f1e6" '
                 f'style="font-family:Georgia,serif;font-weight:900">The Seax</text>'
                 f'<text x="{x0 + w * .97:.1f}" y="{y0 + h - bh * .34:.1f}" font-size="{fs * .68:.1f}" fill="#f6f1e6" text-anchor="end" '
                 f'style="font-family:Inter,Helvetica,Arial,sans-serif;font-weight:600">Essex News, Sport, Life. theseax.com</text>')
        svg = re.sub(r'<svg viewBox="([^"]+)"[^>]*>', lambda k: f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{k.group(1)}" width="1200" height="630" preserveAspectRatio="xMidYMid slice">', svg, count=1)
        svg = svg.replace("font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif", "font-family:Inter,Helvetica,Arial,sans-serif")
        svg = svg[:svg.rindex("</svg>")] + brand + "</svg>"
        name = f"{sid}-{hashlib.sha1(svg.encode('utf-8')).hexdigest()[:8]}.png"
        if name in have:
            return f"/img/og/map/{name}"
        if _MAPCARD_DRAWN >= MAPCARD_MAX_PER_BUILD:
            return f"/img/og/map/{have[-1]}" if have else ""
        os.makedirs(MAPCARD_DIR, exist_ok=True)
        if not _rasterise(svg, os.path.join(MAPCARD_DIR, name)):
            return f"/img/og/map/{have[-1]}" if have else ""
        _MAPCARD_DRAWN += 1
        for old in have:  # the map changed (a place was added or corrected): drop the earlier picture
            try:
                os.unlink(os.path.join(MAPCARD_DIR, old))
            except Exception:
                pass
        _mapcard_index()[sid] = [name]
        return f"/img/og/map/{name}"
    except Exception:
        return ""

# ---------- story pages ----------
def collect(ed):
    out = []
    for sec, items in [("news", ed.get("stories", [])), ("sport", (ed.get("sport") or {}).get("stories", [])),
                       ("official", ed.get("official", [])), ("courts", ed.get("courts", [])),
                       ("community", ed.get("community", [])),
                       ("councilwatch", ed.get("councilwatch", []))]:  # features were removed in Nov 2026
        for it in items or []:
            if isinstance(it, dict) and slug_ok(it.get("id")) and it.get("headline"):
                out.append((sec, it))
    return out

def video_id(it):
    vid = str(it.get("video") or "")
    return vid if re.fullmatch(r"[A-Za-z0-9_-]{11}", vid) else ""

def fb_top(it):
    """The "embeds" entry marked "top": true (owner, 27 Dec 2026, 19:03: "put video at top of story"): a Facebook video
    that takes the place of the main picture. The picture is still used on the front page and for sharing."""
    for em in (it.get("embeds") or []):
        if isinstance(em, dict) and em.get("type") == "fb" and em.get("top") is True and re.fullmatch(
                r"https://www\.facebook\.com/reel/\d{5,25}", str(em.get("url") or "")):
            return em
    return None


def fb_top_figure(em):
    cap = E(str(em.get("caption") or "Video posted on Facebook"))
    vert = em.get("vertical") is not False
    src = ("https://www.facebook.com/plugins/video.php?href=" + quote(em["url"], safe="")
           + f"&show_text=false&width={360 if vert else 560}&t=0")
    box = "max-width:360px;aspect-ratio:9/16" if vert else "max-width:100%;aspect-ratio:16/9"
    poster = str(em.get("poster") or "")
    back = (f'<img src="{E(poster)}?v=1" width="1280" height="720" alt="" aria-hidden="true" loading="eager" '
            'style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover">' if poster.startswith("/img/") else "")
    return (f'<figure class="stock fbembed"><div style="position:relative;{box};margin:0 auto;background:#000;border-radius:10px;overflow:hidden">{back}'
            f'<iframe src="{E(src)}" title="{cap}" scrolling="no" frameborder="0" allowfullscreen="true" '
            'allow="autoplay; clipboard-write; encrypted-media; picture-in-picture; web-share" '
            'style="position:absolute;inset:0;width:100%;height:100%;border:0;overflow:hidden"></iframe></div>'
            f'<figcaption>{cap}. <a href="{E(em["url"])}" target="_blank" rel="noopener">Watch on Facebook ↗</a></figcaption></figure>')


def video_figure(it, fig):
    """Embedded YouTube video at the top of a story page (field "video": the 11-character YouTube id; optional
    "videoTitle" and "videoBy" for the caption). Owner's request, 18 Nov 2026 (Harlow Council's GTA 6 spoof): the video
    is the story's main item. It shows the story's picture with a play button (so the picture stays in the page for
    share previews); tapping it swaps in the privacy-enhanced youtube-nocookie player. Without JavaScript the picture
    links to the video on YouTube."""
    vid = video_id(it)
    t = str(it.get("videoTitle") or "Watch the video")
    by = str(it.get("videoBy") or "")
    try:
        start = max(0, int(it.get("videoStart") or 0))  # optional start point in seconds (owner, 4 Dec 2026)
    except (TypeError, ValueError):
        start = 0
    yt = f"https://www.youtube.com/watch?v={vid}" + (f"&t={start}s" if start else "")
    m = re.search(r'<img src="([^"]+)"[^>]*alt="([^"]*)"', fig or "")
    poster = (f'<img src="{m.group(1)}" width="1200" height="655" alt="{m.group(2)}" loading="eager" '
              'style="width:100%;aspect-ratio:16/9;height:auto;max-height:none;object-fit:cover;display:block;border-radius:10px">'
              if m else f'<img src="https://i.ytimg.com/vi/{vid}/hqdefault.jpg" width="1200" height="675" alt="{E(t)}" loading="eager" '
              'style="width:100%;aspect-ratio:16/9;height:auto;max-height:none;object-fit:cover;display:block;border-radius:10px">')
    cap = f'<b>Video</b>: {E(t)}{". " + E(by) if by else ""}. <a href="{yt}" target="_blank" rel="noopener">Watch on YouTube ↗</a>'
    return (f'<figure class="stock video"><a class="vplay" href="{yt}" target="_blank" rel="noopener" data-vid="{vid}" data-start="{start}" '
            f'aria-label="Play video: {E(t)}" style="position:relative;display:block;border-radius:10px;overflow:hidden">{poster}'
            '<span aria-hidden="true" style="position:absolute;left:50%;top:50%;width:76px;height:54px;margin:-27px 0 0 -38px;'
            'background:rgba(204,0,0,.92);border-radius:14px;box-shadow:0 2px 12px rgba(0,0,0,.4)">'
            '<span style="position:absolute;left:30px;top:15px;border-style:solid;border-width:12px 0 12px 20px;'
            'border-color:transparent transparent transparent #fff"></span></span></a>'
            f'<figcaption>{cap}</figcaption></figure>'
            '<script>(function(){var a=document.querySelector(".vplay");if(!a)return;a.addEventListener("click",function(e){'
            'e.preventDefault();var f=document.createElement("iframe");'
            'f.src="https://www.youtube-nocookie.com/embed/"+a.dataset.vid+"?autoplay=1&rel=0&playsinline=1"+(+a.dataset.start?"&start="+a.dataset.start:"");'
            'f.title=a.getAttribute("aria-label");f.allow="accelerometer; autoplay; encrypted-media; gyroscope; picture-in-picture; web-share";'
            'f.referrerPolicy="strict-origin-when-cross-origin";f.allowFullscreen=true;'
            'f.style.cssText="display:block;width:100%;aspect-ratio:16/9;height:auto;border:0;border-radius:10px";'
            'a.replaceWith(f)})})();</script>')

def link_query(it):
    """Optional "linkQuery" on a story (owner, 25 Nov 2026): a short query such as "?fresh=6" added to its front-page links."""
    q = str((it or {}).get("linkQuery") or "")
    return q if re.fullmatch(r"\?[A-Za-z0-9=&_-]{1,40}", q) else ""

STORY_CTX = {"archive": {}, "diary": {}, "takedown": set()}
OWN_BANNERS = True  # owner, 8 Dec 2026: banners stay on story pages; only the front page has them off (index.html OWN_BANNERS)
PAGE_CSS_V = "20261224b"


def story_extras(it, sec):
    """(what happens next, earlier on this story) blocks for a story page; empty strings when there is nothing to show."""
    nxt = ""
    ds = sorted(STORY_CTX["diary"].get(it.get("id"), []), key=lambda d: str(d.get("date")))[:3]
    if ds:
        rows = []
        for d in ds:
            try:
                dt = datetime.strptime(str(d["date"])[:10], "%Y-%m-%d")
                lab = f"{dt.strftime('%A')} {dt.day} {dt.strftime('%B')}" + (f", {d['time']}" if d.get("time") else "")
            except Exception:
                continue
            rows.append(f"<li><b>{E(lab)}:</b> {E(str(d.get('what') or '').strip())}</li>")
        if rows:
            nxt = '<div class="next"><h2>What happens next</h2><ul>' + "".join(rows) + "</ul></div>"
    earlier = ""
    fid = str(it.get("followUp") or "")
    prev = STORY_CTX["archive"].get(fid)
    if fid and prev and fid != it.get("id") and os.path.exists(os.path.join(ROOT, "story", fid, "index.html")):
        t0 = parse_t(prev.get("t") or prev.get("first"))
        earlier = (f'<p class="earlier"><b>Earlier on this story:</b> <a href="/story/{E(fid)}/">{E(prev.get("h") or "")}</a>'
                   f'{(" (" + E(uk_day(t0)) + ")") if t0 else ""}</p>')
    # "coverage" (owner, 24 Dec 2026: "Ensure there are physical links to our coverage in any ongoing stories"): a list of
    # earlier (or later) Seax story ids on the same running story. Shown as a boxed list of links, newest first, in
    # place of the single "Earlier on this story" line. The followUp story is always in the list.
    cov = []
    for c in ([fid] if fid else []) + [str(x) for x in (it.get("coverage") or []) if isinstance(x, str)]:
        r = STORY_CTX["archive"].get(c)
        if c and c != it.get("id") and r and c not in [x[0] for x in cov] and os.path.exists(os.path.join(ROOT, "story", c, "index.html")):
            cov.append((c, r, parse_t(r.get("t") or r.get("first"))))
    if it.get("coverage") and cov:
        cov.sort(key=lambda x: x[2] or NOW, reverse=True)
        earlier = ('<div class="next cov"><h2>Our coverage of this story</h2><ul>' + "".join(
            f'<li><a href="/story/{E(c)}/">{E(r.get("h") or "")}</a>{(" (" + E(uk_day(t0)) + ")") if t0 else ""}</li>' for c, r, t0 in cov[:6]) + "</ul></div>")
    return nxt, earlier


# ---------- "You may be interested in" (owner's request, 21 Nov 2026) ----------
# After the key points on every story page: up to 5 other Seax stories on the same subject first, then the same town
# or road, then the same district, newest preferred, drawn from the whole archive (not only the live edition). Ends
# with links to the town (or district) page and the topic page. Taste rules: a tribute, death, inquest or missing
# person page never gets crime, court or other death stories beside it; council stories never get crime beside them
# unless the subject matches; link-only pages and takedowns are never offered.
REL_STOP = set("""a an the and or but of in on at to for from by with as is are was were be been being has have had it its
this that these those into over after before up out off near new more than about after says said say could would will
can may might must should after amid over under via per two three four five six seven eight nine ten one essex
first last year years week weeks day days today tonight told calls call plan plans back set get gets make made now
monday tuesday wednesday thursday friday saturday sunday january february march april june july august september
october november december morning afternoon evening night weekend weekday early late latest next earlier soon still
likely away sought seek seeks help helps start starts started open opens opened close closes closed ahead given give
gives take takes took goes going come comes came keep keeps kept send sends sent bring brings brought find finds found
show shows shown want wants hope hopes look looks see sees seen turn turns turned move moves moved left leave leaves
people person man men woman women boy girl family families local area areas town city county centre road street
more most many much some other others again also just only still while where when what which who why how their them
they there here than then this your ours what's public former latest update updates crew crews say team teams """.split())
REL_SENSITIVE = re.compile(r"\b(died|dies|death|deaths|dead|tribute|tributes|inquest|funeral|fatal|killed|murder|missing|"
                           r"body found|drown\w*|stabbed|stabbing|suicide|abuse|abused)\b", re.I)
REL_CRIME_CARDS = {"court", "police", "bluelights", "bluelights-2"}
REL_MAX_AGE_DAYS = 60
_REL_IDF = {}


def _rel_words(text):
    out = set()
    for w in re.findall(r"[A-Za-z0-9][A-Za-z0-9'’&-]*", str(text or "")):
        w = re.sub(r"['’]s?$", "", w)
        lw = w.lower().strip("-")
        if re.fullmatch(r"[am]\d{1,4}", lw) or (w.isupper() and len(w) >= 3):
            out.add(lw)                      # road numbers and acronyms (A12, HMO, NHS)
        elif len(lw) >= 4 and lw not in REL_STOP and not lw.isdigit():
            out.add(lw[:-1] if lw.endswith("s") and len(lw) > 5 else lw)
    return out


def _rel_idf(archive):
    key = len(archive)
    if _REL_IDF.get("key") != key:
        df = {}
        for r in archive.values():
            for w in _rel_words(str(r.get("h") or "") + " " + str(r.get("place") or "")):
                df[w] = df.get(w, 0) + 1
        n = max(1, len(archive))
        _REL_IDF.clear()
        _REL_IDF.update({"key": key, "w": {w: math.log((n + 1) / (c + 0.5)) for w, c in df.items()}})
    return _REL_IDF["w"]


_REL_TOWN_RX = []
def _rel_towns(text):
    if not _REL_TOWN_RX:
        for sl, nm, extra in TOWN_PAGES:
            _REL_TOWN_RX.append((sl, re.compile(r"\b(?:" + "|".join(re.escape(w) for w in (nm,) + tuple(extra)) + r")\b", re.I)))
        for rd in ROAD_PAGES:
            _REL_TOWN_RX.append((rd.lower(), re.compile(r"\b" + rd + r"\b")))
        for sl, nm, rx, _ph in ISSUE_PAGES:
            _REL_TOWN_RX.append(("issue:" + sl, re.compile(rx, re.I)))
    t = str(text or "")
    return {sl for sl, rx in _REL_TOWN_RX if rx.search(t)}


_REL_PLACE_WORDS = set()
REL_GENERIC_PLACE = {"essex", "east", "west", "north", "south", "great", "little", "city", "town"}
def _rel_place_words():
    if not _REL_PLACE_WORDS:
        names = [w for _sl, nm, extra in TOWN_PAGES for w in (nm,) + tuple(extra)]
        names += [w for row in AREA_PAGES for w in row[5]] + [row[2] for row in AREA_PAGES]
        names += ["southend-on-sea", "westcliff-on-sea", "leigh-on-sea", "clacton-on-sea", "thurrock", "tendring", "uttlesford",
                  "rochford", "maldon", "castle point", "dengie", "essex", "east", "west", "north", "south", "great", "little"]
        for n in names:
            _REL_PLACE_WORDS.update(_rel_words(n.replace("-", " ")) | _rel_words(n))
            _REL_PLACE_WORDS.add(n.lower())
    return _REL_PLACE_WORDS


def _rel_card(rec):
    return re.sub(r"-\d+$", "", str(rec.get("card") or ""))


def _rel_crime(rec):
    return _rel_card(rec) in REL_CRIME_CARDS or rec.get("sec") == "courts"


def _rel_sport(rec):
    return rec.get("sec") == "sport" or "sport" in topic_of(rec)


_REL_FEAT = {}
def _rel_feat(sid, rec):
    """Cached features of one story: words, places, areas, topics, card, flags."""
    h, pl = str(rec.get("h") or ""), str(rec.get("place") or "")
    key = (sid, h, pl, _rel_card(rec), rec.get("sec"))
    f = _REL_FEAT.get(sid)
    if f and f["key"] == key:
        return f
    f = {"key": key, "w": _rel_words(h) - _rel_place_words(), "places": _rel_towns(pl + " | " + h),
         "pw": (_rel_words(h + " " + pl) & _rel_place_words()) - REL_GENERIC_PLACE,
         "areas": set(areas_of(rec)), "topics": set(topic_of(rec)), "card": _rel_card(rec),
         "crime": _rel_crime(rec), "sport": _rel_sport(rec),
         "sad": bool(REL_SENSITIVE.search(h + " " + str(sid or "").replace("-", " ")))}
    _REL_FEAT[sid] = f
    return f


def related_stories(sid, rec, archive, limit=5):
    """[(score, id, archive record)] for the "You may be interested in" block. rec is the story's own archive-shaped
    record: h, place, a (areas), card, sec. Subject comes first: shared headline words (rarer words count more), the
    same running issue, the same kind of story; place (town or road, then district) adds weight and fills the list."""
    idf = _rel_idf(archive)
    me = _rel_feat(sid, rec)
    calm = rec.get("sec") in ("councilwatch", "community")
    takedown = STORY_CTX.get("takedown") or set()
    cands, fill = [], []
    for cid, r in archive.items():
        if cid == sid or cid in takedown or r.get("thin") or r.get("sec") not in ("news", "sport", "official", "courts", "community", "councilwatch"):
            continue
        t = parse_t(r.get("u") or r.get("t") or r.get("first"))
        if not t:
            continue
        age = (NOW - t).total_seconds() / 86400
        if age > REL_MAX_AGE_DAYS or age < -1:
            continue
        c = _rel_feat(cid, r)
        if me["sad"] and (c["crime"] or c["sad"]):
            continue                      # tribute, death, inquest or missing person: no crime or other deaths beside it
        if c["sad"] and not me["crime"] and not me["sad"]:
            continue                      # no death or missing stories under ordinary stories
        shared = me["w"] & c["w"]
        subj = sum(idf.get(x, 0) for x in shared)
        strong1 = any(re.fullmatch(r"[am]\d{1,4}|[a-z]{2,5}", x) and x.upper() in str(r.get("h") or "") for x in shared) \
            or any(idf.get(x, 0) >= 4.5 and len(x) >= 5 for x in shared)
        town = len([p for p in me["places"] & c["places"] if not p.startswith("issue:")]) or len(me["pw"] & c["pw"])
        same_kind = (me["card"] == c["card"] and me["card"] not in ("news", "community", "")) or bool(me["topics"] & c["topics"])
        local = bool(town) or bool(me["areas"] & c["areas"])
        if len(shared) < 2 and not (strong1 and (same_kind or local or re.fullmatch(r"[am]\d{1,4}", next(iter(shared), "")))):
            subj = 0                      # one ordinary shared word is chance, not a shared subject
        issue = len([p for p in me["places"] & c["places"] if p.startswith("issue:")])
        if c["crime"] and not me["crime"] and (calm or subj < 8):
            continue                      # crime beside a non-crime story only when the subject really matches
        if c["sport"] != me["sport"] and subj < 8:
            continue                      # sport beside news (or news beside sport) only on a real subject match
        if subj < 5 and not issue and not (same_kind and local):
            if local and age <= 7 and not c["crime"] and c["sport"] == me["sport"]:
                fill.append(((3 if town else 1) + max(0.0, 2.0 - age / 3.5), cid, r))   # recent local stories, to top up
            continue                      # needs a shared subject, a running issue, or the same kind of story nearby
        score = 2 * subj + 8 * issue + 3 * same_kind + 3 * min(town, 1) + 1 * bool(me["areas"] & c["areas"])
        if score < 6:
            continue
        score += max(0.0, 2.0 - age / 7)  # newer first among equals
        cands.append((score, cid, r))
    cands.sort(key=lambda x: (-x[0], x[1]))
    out, seen_h = [], []
    for sc, cid, r in cands:
        hw = _rel_feat(cid, r)["w"]
        if any(len(hw & s) >= max(3, 0.6 * min(len(hw), len(s))) for s in seen_h):
            continue                      # two versions of the same story: keep the better one
        if not os.path.exists(os.path.join(ROOT, "story", cid, "index.html")):
            continue
        out.append((sc, cid, r)); seen_h.append(hw)
        if len(out) >= limit:
            break
    if len(out) < 4:                      # top up with the latest stories from the same town, then the same district
        fill.sort(key=lambda x: (-x[0], x[1]))
        for sc, cid, r in fill:
            hw = _rel_feat(cid, r)["w"]
            if any(len(hw & s) >= max(3, 0.6 * min(len(hw), len(s))) for s in seen_h):
                continue
            if not os.path.exists(os.path.join(ROOT, "story", cid, "index.html")):
                continue
            out.append((0, cid, r)); seen_h.append(hw)
            if len(out) >= 4:
                break
    return out

_MOST_READ = None


def most_read_ids():
    """Story ids in order of page views over the last 7 days, from GoatCounter (the "stats-data" branch, refreshed by
    .github/workflows/goatcounter.yml). Owner, 5 Dec 2026: give readers who arrive on one story more to read. Fetched
    once per build; if the branch cannot be read the block is simply left out."""
    global _MOST_READ
    if _MOST_READ is not None:
        return _MOST_READ
    _MOST_READ = []
    try:
        import subprocess
        subprocess.run(["git", "-C", ROOT, "fetch", "-q", "--depth=1", "origin", "stats-data:refs/remotes/origin/stats-data"],
                       timeout=20, capture_output=True)
        raw = subprocess.run(["git", "-C", ROOT, "show", "origin/stats-data:goatcounter.json"], timeout=10,
                             capture_output=True, text=True).stdout
        for pg in (json.loads(raw).get("week") or {}).get("pages") or []:
            m = re.fullmatch(r"/story/([a-z0-9-]+)/?", str(pg.get("path") or ""))
            if m and m.group(1) not in _MOST_READ:
                _MOST_READ.append(m.group(1))
    except Exception as e:
        print("most read skipped:", type(e).__name__, str(e)[:120])
    return _MOST_READ


def most_read_html(sid, archive, skip=(), limit=5):
    takedown = STORY_CTX.get("takedown") or set()
    rows, n = "", 0
    for cid in most_read_ids():
        if cid == sid or cid in skip or cid in takedown:
            continue
        r = archive.get(cid) or {}
        if not r.get("h") or r.get("thin") or not os.path.exists(os.path.join(ROOT, "story", cid, "index.html")):
            continue
        n += 1
        rows += f'<li><a href="/story/{E(cid)}/"><b>{E(r.get("h"))}</b></a></li>'
        if n >= limit:
            break
    if n < 3:
        return ""
    return f'<h2 style="margin-top:1.4em">Most read in Essex this week</h2><ol class="mostread">{rows}</ol>'


def interested_html(sid, rec, archive):
    """The block itself, wrapped in markers so pages built earlier can be refreshed in place."""
    rel = related_stories(sid, rec, archive)
    places = _rel_towns(str(rec.get("place") or "") + " | " + str(rec.get("h") or ""))
    more = []
    for sl, (kind, nm, _m) in _PLACE_CACHE.items():
        key = ("issue:" + sl) if kind == "issue" else sl
        if key in places and len(more) < 2:
            more.append(f'<a href="/news/{E(sl)}/">More on {E(nm)} →</a>' if kind == "issue" else f'<a href="/news/{E(sl)}/">More {E(nm)} news →</a>')
    if not more:
        for k, sl, nm, *_ in AREA_PAGES:
            if k in set(areas_of(rec)):
                more.append(f'<a href="/news/{E(sl)}/">More {E(nm)} news →</a>')
                break
    for sl in topic_of(rec)[:1]:
        nm = next((n for s, n, *_ in TOPIC_PAGES if s == sl), "")
        if nm:
            more.append(f'<a href="/news/{E(sl)}/">More {E(nm.lower() if nm != "Crime & courts" else "crime and court")} news →</a>')
    if not rel and not more:
        return "<!-- interested --><!-- /interested -->"
    try:
        _mr = "" if _rel_feat(sid, rec)["sad"] else most_read_html(sid, archive, skip={c for _s, c, _r in rel})  # no list under deaths, tributes or missing people
    except Exception as e:
        print("most read block skipped for", sid, type(e).__name__, e); _mr = ""
    rows = ""
    for _sc, cid, r in rel:
        t0 = parse_t(r.get("t") or r.get("first"))
        meta = " · ".join(x for x in (str(r.get("place") or "").split(",")[0].strip(), uk_day(t0) if t0 else "") if x)
        rows += f'<li><a href="/story/{E(cid)}/"><b>{E(r.get("h") or "")}</b></a>{(" <span>" + E(meta) + "</span>") if meta else ""}</li>'
    return ('<!-- interested --><section class="interested"><h2>You may be interested in</h2>'
            + (f'<ul>{rows}</ul>' if rows else "")
            + (f'<p class="more-links">{" ".join(more)}</p>' if more else "")
            + _mr
            + "</section><!-- /interested -->")


def refresh_interested(archive, live_ids):
    """Story pages that have dropped out of the edition are not rebuilt, so their "You may be interested in" block is
    refreshed in place, at most once a day per page (field "rl" in the archive) to keep commits small."""
    n = 0
    today = NOW.astimezone(UK).date().isoformat()
    rx = re.compile(r"<!-- interested -->.*?<!-- /interested -->", re.S)
    for sid, r in archive.items():
        if sid in live_ids or r.get("rl") == today or r.get("sec") not in ("news", "sport", "official", "courts", "community", "councilwatch"):
            continue
        p = os.path.join(ROOT, "story", sid, "index.html")
        if not os.path.exists(p):
            continue
        html = open(p, encoding="utf-8").read()
        block = interested_html(sid, r, archive)
        if rx.search(html):
            new = rx.sub(lambda _m: block, html, count=1)
        elif "<!-- Article End -->" in html:
            new = html.replace("<!-- Article End -->", "<!-- Article End -->\n  " + block, 1)
        else:
            r["rl"] = today
            continue
        new = re.sub(r'/assets/page\.css\?v=[0-9a-z]+', '/assets/page.css?v=' + PAGE_CSS_V, new, count=1)
        if new != html:
            open(p, "w", encoding="utf-8").write(new); n += 1
        r["rl"] = today
    return n


def is_thin(it, sec):
    """True for a story page with nothing of its own beyond a sentence and a link out: no body and fewer than two
    key points (link-only and summary-only stories, bare listings)."""
    if sec == "councilwatch" or video_id(it):
        return False
    body = it.get("body") if isinstance(it.get("body"), list) else []
    points = it.get("points") if isinstance(it.get("points"), list) else []
    return not any(str(p).strip() for p in body) and len([p for p in points if str(p).strip()]) < 2


# ---------- plain-text (Markdown) copy of each story, for AI assistants (27 Nov 2026) ----------
# AI assistants and agents read a clean text file more reliably than a full web page. Each story with its own text gets
# story/<id>/index.md beside its page: headline, summary, date, place, key points, the story, and its sources, with the
# page's address and a credit line. The page's <head> points to it (rel="alternate" type="text/markdown"), and so does
# /llms.txt. It is built from the same fields as the page, in the same run, so the two never disagree; a takedown
# removes the story's folder and the copy with it.
def story_markdown(sec, it):
    url = f"{SITE}/story/{it['id']}/"
    t, up = parse_t(it.get("time")), parse_t(it.get("updated"))
    md_abs = lambda x: re.sub(r"\]\((/[^)\s]*)\)", lambda m: "](" + SITE + m.group(1) + ")", str(x))
    out = [f"# {it['headline']}", ""]
    if it.get("summary"):
        out += [f"**{str(it['summary']).strip()}**", ""]
    meta = [f"Published by The Seax ({SITE}/), independent Essex news."]
    if it.get("place") and not it.get("noWhere"):
        meta.append(f"Place: {it['place']}, Essex, England.")
    if t:
        meta.append(f"Published: {uk_long(t)} (UK time)." + (f" Updated: {uk_long(up)}." if up and up > t else ""))
    meta.append(f"Section: {SECTION_LABEL.get(sec, 'News')}." + (f" Topic: {it['tag']}." if it.get("tag") else ""))
    out += [" ".join(meta), ""]
    pts = [str(x).strip() for x in (it.get("points") or []) if isinstance(x, str) and str(x).strip()]
    if pts:
        out += ["## Key points", ""] + [f"- {md_abs(x)}" for x in pts] + [""]
    body = [str(x).strip() for x in (it.get("body") if isinstance(it.get("body"), list) else []) if isinstance(x, str) and str(x).strip()]
    if body:
        out += ["## The story", ""]
        for para in body:
            out += [md_abs(para[2:].strip() if para.startswith("^ ") else para), ""]
    srcs = []
    if safe_url(it.get("url")):
        srcs.append(f"- [{it.get('source') or host(it['url'])}]({it['url']})")
    for a in (it.get("also") or []):
        if isinstance(a, dict) and safe_url(a.get("url")):
            srcs.append(f"- [{a.get('name') or host(a['url'])}]({a['url']})")
    if srcs and it.get("hideSource") is not True:
        out += ["## Sources", ""] + srcs + [""]
    out += ["---", f"Story page: {url}", "When using this reporting, credit The Seax and link to the story page.", ""]
    return "\n".join(out)


# The full address of our own story page (https://theseax.com/story/<id>/) is accepted too and written as /story/<id>/.
ILINK_RE = re.compile(r"\[([^\[\]]{1,200})\]\((?:https?://(?:www\.)?theseax\.com)?(/story/[a-z0-9-]{3,140}/)\)")


def ilinks(escaped):
    """Links to our own earlier stories inside story text, written "[words](/story/<id>/)" (owner, 21 Nov 2026: "if there
    are older stories which impact or add value/colour to the new angle ... use it and give the link to our story").
    Only /story/ pages that exist become links; anything else is left as its words."""
    def rep(m):
        href = m.group(2)
        if os.path.exists(os.path.join(ROOT, href.strip("/"), "index.html")):
            return f'<a class="slink" href="{href}">{m.group(1)}</a>'
        return m.group(1)
    return ILINK_RE.sub(rep, escaped)


XLINK_RE = re.compile(r"\[([^\[\]]{1,200})\]\((https://[^\s()<>\"]{5,300})\)")


def xlinks(escaped, allowed, nofollow=()):
    """Clickable links inside story text to the story's OWN source links only ("url" and "also"), written
    "[words](https://...)" (owner, 22 Nov 2026: "make the gofundme page clickable"). Any other address stays as words."""
    def rep(m):
        href = m.group(2).replace("&amp;", "&")
        if href in nofollow:  # a link a supplier asked for as a condition of coverage
            return f'<a class="slink" href="{E(href)}" target="_blank" rel="nofollow noopener">{m.group(1)}</a>'
        if href in allowed:
            return f'<a class="slink" href="{E(href)}" target="_blank" rel="noopener">{m.group(1)}</a>'
        return m.group(1)
    return XLINK_RE.sub(rep, escaped)


# street maps for stories that name a road (owner, 25 Nov 2026: "big map then placed where the road is"), drawn by
# tools/roadmaps.py in GitHub Actions and listed in data/roadmaps.json; shown inside the story after the paragraph that
# first names the road. Story field "roadMap": false turns one off.
try:
    ROADMAPS = json.load(open(os.path.join(ROOT, "data", "roadmaps.json"), encoding="utf-8"))
except (OSError, ValueError):
    ROADMAPS = {}

def roadmap_of(it):
    rm = ROADMAPS.get(str(it.get("id") or "")) or {}
    src = str(rm.get("src") or "")
    if it.get("roadMap") is False or not re.fullmatch(r"/img/maps/[a-z0-9-]+\.svg", src) or not os.path.exists(os.path.join(ROOT, src.lstrip("/"))):
        return None
    return rm

def roadmap_figure(rm):
    v = re.sub(r"\D", "", str(rm.get("made") or ""))[:12] or "1"
    alt = f"Street map of {rm.get('road')}, {rm.get('town')}, with the road marked in red"
    return (f'<figure class="stock chart roadmap"><img src="{E(rm["src"])}?v={v}" width="{E(rm.get("w") or 1200)}" height="{E(rm.get("h") or 750)}" '
            f'alt="{E(alt)}" loading="lazy" style="display:block;width:100%;height:auto">'
            f'<figcaption><b>{E(rm.get("kicker") or "On the map")}</b>: {E(rm.get("road"))}, {E(rm.get("town"))}. Map data © '
            '<a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors</figcaption></figure>')

def emph(h):
    """**bold** and *italic* in story paragraphs (owner, 1 Dec 2026: the competition's question, address and closing
    date showed their asterisks). Runs on escaped text, after links."""
    h = re.sub(r"\*\*(?=\S)(.+?)(?<=\S)\*\*", r"<strong>\1</strong>", h)
    return re.sub(r"(?<![\w*])\*(?=\S)([^*]+?)(?<=\S)\*(?![\w*])", r"<em>\1</em>", h)


def body_with_charts(it, body, opening=""):
    """Story paragraphs, with any charts the story carries placed after the paragraph named by "after" (0 = after the
    first). A chart is {"src", "alt", "caption", "after", "w", "h"}: our own data graphics (owner's request, 20 Nov 2026:
    "This story needs visualisations to make it clear")."""
    paras = [str(p) for p in body if str(p).strip()]
    allowed = {str(u) for u in [it.get("url")] + [a.get("url") for a in (it.get("also") or []) if isinstance(a, dict)] if u}
    charts = [c for c in (it.get("charts") or []) if isinstance(c, dict) and (str(c.get("src") or "").startswith(("/img/", "/video/")) or c.get("kind") in ("table", "youtube", "gallery"))]  # youtube kept (19 Dec 2026: in-body videos had stopped showing)
    rmap = roadmap_of(it)
    # interactive look-ups (owner, 20 Nov 2026: "a selector [so] people could select any one of their 56 neighbourhoods")
    # house price look-up (owner, 24 Nov 2026: "a dropdown to select your area"), same shape, type "price-lookup"
    widgets = [w for w in (it.get("widgets") or []) if isinstance(w, dict) and w.get("type") in ("crime-lookup", "price-lookup", "hygiene-lookup", "roads-lookup", "schools-lookup", "emptyhomes-lookup", "streetname-lookup", "waste-lookup", "health-lookup")
               and str(w.get("src") or "").startswith("/data/")]
    # embedded X posts (owner, 25 Nov 2026: c2c's video apology to embed in the c2c investigation). Field "embeds": a list
    # of {"type": "x", "url": "https://x.com/<account>/status/<id>", "after": paragraph index, "caption": what it is}.
    # The post shows as X's own embed (widgets.js, do-not-track on); without JavaScript it is a plain link to the post.
    embeds = []
    fbembeds = []
    for em in (it.get("embeds") or []):
        m = re.fullmatch(r"https://(?:x|twitter)\.com/([A-Za-z0-9_]{1,15})/status/(\d{5,25})(?:[/?].*)?", str((em or {}).get("url") or "")) if isinstance(em, dict) and em.get("type") == "x" else None
        if m:
            embeds.append(dict(em, url=f"https://x.com/{m.group(1)}/status/{m.group(2)}", account=m.group(1)))
        # Facebook videos and reels (owner, 25 Nov 2026: Tunde's Chelmsford High Street flash mob reels). Field "embeds"
        # entry {"type": "fb", "url": "https://www.facebook.com/reel/<id>" (or a /<page>/videos/<id> link), "after",
        # "caption", optional "vertical": false for a landscape video}. Shown in Facebook's own video player (an iframe,
        # no Facebook SDK); the caption always carries a plain "Watch on Facebook" link in case the player is blocked.
        fm = re.fullmatch(r"https://(?:www\.|m\.)?facebook\.com/(?:reel/(\d{5,25})|([A-Za-z0-9.\-]{1,80})/videos/(?:[^/]+/)?(\d{5,25}))/?(?:\?.*)?",
                          str((em or {}).get("url") or "")) if isinstance(em, dict) and em.get("type") == "fb" else None
        if fm:
            clean = (f"https://www.facebook.com/reel/{fm.group(1)}" if fm.group(1)
                     else f"https://www.facebook.com/{fm.group(2)}/videos/{fm.group(3)}")
            if em.get("top") is not True:  # shown at the top of the page instead
                fbembeds.append(dict(em, url=clean))
    # Bold summarising opening paragraph on every story (owner, 23 Nov 2026: "Needs to be a bold summarising paragraph at
    # top of all stories with context and then into the story"; replaces the 20 and 21 Nov "straight into it" choice).
    # The summary sits first, after the picture, in bold; the body follows and must not repeat it (tools/repeats.py).
    op = " ".join(str(opening or "").split())
    out = [f'<p class="intro" style="font-weight:700;font-size:1.08em;line-height:1.5">{E(op)}</p>'] if op else []
    if str(it.get("warning") or "").strip():  # content warning at the top (owner, 20 Nov 2026: Brentwood School review)
        out.insert(0, f'<p class="cwarn" role="note" style="background:#fdf1f1;border-left:5px solid #c8102e;padding:12px 14px;border-radius:6px;font-size:.95em;margin:0 0 1.2em"><b>Warning:</b> {E(str(it["warning"]).strip())}</p>')
    for i, p in enumerate(paras):
        # a paragraph starting "## " is a subheading, for long stories (owner, 20 Nov 2026: Brentwood School review)
        # a paragraph starting "^ " is small print (owner, 30 Dec 2026: quiz answers in small text under the quiz)
        out.append(f'<h2 class="bsub" style="font-size:1.25em;line-height:1.25;margin:1.6em 0 .4em">{E(p[3:].strip())}</h2>' if p.startswith("## ") else f'<p class="bsmall" style="font-size:.74em;line-height:1.45;margin:0 0 .7em;opacity:.8">{emph(E(p[2:].strip()))}</p>' if p.startswith("^ ") else f"<p>{emph(xlinks(ilinks(E(p)), allowed, it.get("reqLinks") or []))}</p>")
        for c in charts:
            if int(c.get("after", len(paras) - 1)) == i or (i == len(paras) - 1 and int(c.get("after", 0)) >= len(paras)):
                if c.get("kind") == "youtube" and re.fullmatch(r"[A-Za-z0-9_-]{11}", str(c.get("vid") or "")):
                    # a second YouTube video inside the story body (owner, 12 Dec 2026: the 2007 final again under "The greatest final")
                    yv = str(c["vid"]); yu = f"https://www.youtube.com/watch?v={yv}"
                    out.append(f'<figure class="stock chart"><a href="{yu}" target="_blank" rel="noopener" data-vid="{yv}" '
                               f'onclick="var f=document.createElement(\'iframe\');f.src=\'https://www.youtube-nocookie.com/embed/\'+this.dataset.vid+\'?autoplay=1&rel=0&playsinline=1\';f.allow=\'autoplay; encrypted-media; picture-in-picture\';f.allowFullscreen=true;f.style.cssText=\'display:block;width:100%;aspect-ratio:16/9;border:0;border-radius:10px\';this.replaceWith(f);return false" '
                               f'style="position:relative;display:block;border-radius:10px;overflow:hidden"><img src="https://i.ytimg.com/vi/{yv}/hqdefault.jpg" width="480" height="360" alt="{E(c.get("alt") or "Play video")}" loading="lazy" style="width:100%;aspect-ratio:16/9;object-fit:cover;display:block">'
                               '<span aria-hidden="true" style="position:absolute;left:50%;top:50%;width:76px;height:54px;margin:-27px 0 0 -38px;background:rgba(204,0,0,.92);border-radius:14px"><span style="position:absolute;left:30px;top:15px;border-style:solid;border-width:12px 0 12px 20px;border-color:transparent transparent transparent #fff"></span></span></a>'
                               f'<figcaption><b>Video</b>: {E(c.get("caption") or "")} <a href="{yu}" target="_blank" rel="noopener">Watch on YouTube ↗</a></figcaption></figure>')
                    continue
                if c.get("kind") == "gallery" and isinstance(c.get("items"), list):
                    # honours special (owner, 30 Dec 2026): a grid of faces in a round-up story, "with all the pics". Each item is
                    # {"src" (under /img/), "name", "sub", "id" (an anchor the front-page tiles link to)}.
                    one = c["items"][0] if len(c["items"]) == 1 and isinstance(c["items"][0], dict) else None
                    if c.get("wide") and one and str(one.get("src") or "").startswith("/img/"):
                        out.append(f'<figure class="stock"{(' id="' + E(one["id"]) + '"') if re.fullmatch(r"[a-z0-9-]{1,80}", str(one.get("id") or "")) else ""} style="scroll-margin-top:96px">'
                                   f'<img src="{E(one["src"])}?v=1" width="{int(one.get("w") or 1200)}" height="{int(one.get("h") or 900)}" alt="{E(one.get("name") or "")}" loading="lazy" decoding="async">'
                                   f'<figcaption>{E(one.get("caption") or one.get("name") or "")}</figcaption></figure>')
                        continue
                    cells = "".join(
                        f'<figure{(' id="' + E(g["id"]) + '"') if re.fullmatch(r"[a-z0-9-]{1,80}", str(g.get("id") or "")) else ""} style="margin:0;scroll-margin-top:96px">'
                        f'<img src="{E(g["src"])}?v=1" width="400" height="400" alt="{E(g.get("name") or "")}" loading="lazy" decoding="async" style="display:block;width:100%;height:auto;aspect-ratio:1/1;object-fit:cover;border-radius:10px">'
                        f'<figcaption style="padding:6px 0 0;font-size:.9em;line-height:1.3;text-align:left"><b>{E(g.get("name") or "")}</b>{"<br>" + E(g["sub"]) if g.get("sub") else ""}</figcaption></figure>'
                        for g in c["items"] if isinstance(g, dict) and str(g.get("src") or "").startswith("/img/"))
                    if cells:
                        out.append(f'<div class="hgal" style="display:grid;grid-template-columns:{"minmax(0,300px)" if len(c["items"]) == 1 else "repeat(auto-fill,minmax(min(140px,45%),1fr))"};gap:14px;margin:1.2em 0 1.4em">{cells}</div>')
                    continue
                if c.get("kind") == "table" and isinstance(c.get("rows"), list):
                    # a small data table inside the story (owner, 14 Dec 2026: corridor care by trust)
                    hd = "".join(f'<th style="text-align:{"right" if j else "left"};padding:6px 8px;border-bottom:2px solid #222">{E(str(h))}</th>' for j, h in enumerate(c.get("head") or []))
                    rws = "".join("<tr>" + "".join(f'<td style="padding:6px 8px;border-bottom:1px solid #ddd{";text-align:right" if j else ""}">{E(str(v))}</td>' for j, v in enumerate(r)) + "</tr>" for r in c["rows"] if isinstance(r, list))
                    out.append(f'<figure class="stock chart" style="overflow-x:auto"><table style="border-collapse:collapse;width:100%;font-size:.95em">'
                               + (f"<thead><tr>{hd}</tr></thead>" if hd else "") + f"<tbody>{rws}</tbody></table>"
                               + (f'<figcaption>{E(c.get("caption") or "")}</figcaption>' if c.get("caption") else "") + "</figure>")
                    continue
                if c.get("kind") == "video":  # our own short clip (owner, 1 Dec 2026: Grimsby v Colchester)
                    if c.get("warning"):  # red warning box above the clip (owner, 1 Dec 2026)
                        out.append(f'<p class="cwarn" role="note" style="background:#fdf1f1;border-left:5px solid #c8102e;padding:12px 14px;border-radius:6px;font-size:.95em;margin:1.2em 0 .4em"><b>Warning:</b> {E(str(c["warning"]))}</p>')
                    out.append(f'<figure class="stock chart"><video src="{E(c["src"])}" poster="{E(c.get("poster") or "")}" controls playsinline preload="metadata" '
                               f'style="display:block;width:100%;max-height:80vh;background:#000"></video><figcaption>{E(c.get("caption") or "")}</figcaption></figure>')
                    continue
                out.append(f'<figure class="stock chart"><img src="{E(c["src"])}?v=1" width="{E(c.get("w") or 1200)}" '
                           f'height="{E(c.get("h") or 700)}" alt="{E(c.get("alt") or "")}" loading="lazy">'
                           + (f'<figcaption>{E(c.get("caption") or "")}</figcaption></figure>' if c.get("kind") == "photo" else f'<figcaption><b>Chart</b>. {E(c.get("caption") or "")}</figcaption></figure>'))
        if rmap and (int(rmap.get("after") or 0) == i or (i == len(paras) - 1 and int(rmap.get("after") or 0) >= len(paras))):
            out.append(roadmap_figure(rmap))
        for em in embeds:
            if int(em.get("after", len(paras) - 1)) == i or (i == len(paras) - 1 and int(em.get("after", 0)) >= len(paras)):
                cap = E(str(em.get("caption") or f"Post by @{em['account']} on X"))
                poster = str(em.get("poster") or "")
                # optional "poster" (owner, 25 Nov 2026, after the X embed did not show on his phone): a still of the video,
                # shown as a tap-to-watch card that always works; it is hidden only once X's own embed has rendered.
                card = ""
                if poster.startswith("/img/"):
                    dur = E(str(em.get("duration") or ""))
                    card = (f'<a class="xcard" href="{E(em["url"])}" target="_blank" rel="noopener" aria-label="Watch on X: {cap}" '
                            'style="position:relative;display:block;border-radius:10px;overflow:hidden;background:#000">'
                            f'<img src="{E(poster)}?v=1" width="1200" height="560" alt="{cap}" loading="lazy" style="display:block;width:100%;height:auto">'
                            '<span aria-hidden="true" style="position:absolute;left:50%;top:50%;width:68px;height:68px;margin:-34px 0 0 -34px;border-radius:50%;'
                            'background:rgba(29,155,240,.95);box-shadow:0 2px 12px rgba(0,0,0,.45)"><span style="position:absolute;left:27px;top:20px;'
                            'border-style:solid;border-width:14px 0 14px 22px;border-color:transparent transparent transparent #fff"></span></span>'
                            '<span style="position:absolute;left:10px;bottom:10px;background:rgba(0,0,0,.75);color:#fff;font-size:13px;font-weight:600;'
                            f'padding:5px 9px;border-radius:4px">Watch on X{" · " + dur if dur else ""}</span></a>')
                # with a poster, the card IS the embed: X's own widget is not loaded at all (owner, 25 Nov 2026: the widget
                # kept vanishing on iPhones, where Safari's tracking protection blanks it), so it shows the same everywhere
                bq = "" if card else (f'<blockquote class="twitter-tweet" data-dnt="true" data-conversation="none">'
                                      f'<a href="{E(em["url"])}">{cap}</a></blockquote>')
                out.append(f'<figure class="xembed" style="margin:1.4em 0">{card}{bq}<figcaption>{cap}. <a href="{E(em["url"])}" target="_blank" rel="noopener">View on X ↗</a></figcaption></figure>')
        for em in fbembeds:
            if int(em.get("after", len(paras) - 1)) == i or (i == len(paras) - 1 and int(em.get("after", 0)) >= len(paras)):
                cap = E(str(em.get("caption") or "Video posted on Facebook"))
                vert = em.get("vertical") is not False
                src = ("https://www.facebook.com/plugins/video.php?href=" + quote(em["url"], safe="")
                       + f"&show_text=false&width={360 if vert else 560}&t=0")
                box = ("max-width:360px;aspect-ratio:9/16" if vert else "max-width:100%;aspect-ratio:16/9")
                poster = str(em.get("poster") or "")
                if poster.startswith("/img/") and em.get("player") is True:
                    # owner, 25 Nov 2026, 23:03 ("I can see the still images but not the embedded videos"): with
                    # "player": true the real Facebook player shows straight away on every device, with the poster
                    # still behind it so the space is never empty while the player loads
                    inner = (f'<img src="{E(poster)}?v=1" width="720" height="1280" alt="" aria-hidden="true" loading="lazy" '
                             'style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover">'
                             f'<iframe src="{E(src)}" title="{cap}" loading="lazy" scrolling="no" frameborder="0" allowfullscreen="true" '
                             'allow="autoplay; clipboard-write; encrypted-media; picture-in-picture; web-share" '
                             'style="position:absolute;inset:0;width:100%;height:100%;border:0;overflow:hidden"></iframe>')
                elif poster.startswith("/img/"):
                    # owner, 25 Nov 2026 ("I cannot see the two facebook videos"): Facebook's player is blanked on
                    # iPhones (Safari tracking protection), so with a "poster" still the video shows as a tap-to-watch
                    # card that always appears. On a computer a tap swaps in Facebook's player and plays it in the
                    # page; on a phone or tablet the tap opens the video on Facebook (in the app if installed).
                    inner = (f'<a class="fbplay" href="{E(em["url"])}" target="_blank" rel="noopener" data-src="{E(src + "&autoplay=1")}" '
                             f'aria-label="Play video: {cap}" style="position:absolute;inset:0;display:block">'
                             f'<img src="{E(poster)}?v=1" width="720" height="1280" alt="{cap}" loading="lazy" '
                             'style="display:block;width:100%;height:100%;object-fit:cover">'
                             '<span style="position:absolute;left:50%;bottom:14px;transform:translateX(-50%);background:#1877f2;color:#fff;'
                             'font-size:14px;font-weight:700;padding:8px 14px;border-radius:20px;white-space:nowrap;box-shadow:0 2px 10px rgba(0,0,0,.4)">'
                             '▶ Play video</span></a>')
                else:
                    inner = (f'<iframe src="{E(src)}" title="{cap}" loading="lazy" scrolling="no" frameborder="0" allowfullscreen="true" '
                             'allow="autoplay; clipboard-write; encrypted-media; picture-in-picture; web-share" '
                             'style="position:absolute;inset:0;width:100%;height:100%;border:0;overflow:hidden"></iframe>')
                out.append(f'<figure class="fbembed" style="margin:1.4em 0"><div style="position:relative;{box};margin:0 auto;'
                           f'background:#000;border-radius:10px;overflow:hidden">{inner}</div>'
                           f'<figcaption>{cap}. <a href="{E(em["url"])}" target="_blank" rel="noopener">Watch on Facebook ↗</a></figcaption></figure>')
        for w in widgets:
            if int(w.get("after", len(paras) - 1)) == i or (i == len(paras) - 1 and int(w.get("after", 0)) >= len(paras)):
                if w.get("type") == "price-lookup":
                    out.append(f'<div class="seax-plookup" id="prices" data-src="{E(w["src"])}"><noscript>Turn on JavaScript to check prices in your area.</noscript></div>')
                elif w.get("type") == "schools-lookup":   # GCSE results look-up (4 Dec 2026 weekend schools analysis)
                    out.append(f'<div class="seax-slookup" id="schools" data-src="{E(w["src"])}"><noscript>Turn on JavaScript to find your school.</noscript></div>')
                elif w.get("type") == "roads-lookup":   # road casualties look-up (4 Dec 2026 weekend analysis)
                    out.append(f'<div class="seax-rlookup" id="roads" data-src="{E(w["src"])}"><noscript>Turn on JavaScript to check road safety in your area.</noscript></div>')
                elif w.get("type") == "emptyhomes-lookup":   # empty homes look-up (11 Dec 2026 weekend analysis)
                    out.append(f'<div class="seax-elookup" id="empty-homes" data-src="{E(w["src"])}"><noscript>Turn on JavaScript to check empty homes in your area.</noscript></div>')
                elif w.get("type") == "waste-lookup":   # recycling and fly-tipping look-up (25 Dec 2026 weekend analysis)
                    out.append(f'<div class="seax-wlookup" id="recycling" data-src="{E(w["src"])}"><noscript>Turn on JavaScript to check recycling in your area.</noscript></div>')
                elif w.get("type") == "health-lookup":   # New Year health check look-up (1 Jan 2027 weekend analysis)
                    out.append(f'<div class="seax-hllookup" id="health" data-src="{E(w["src"])}"><noscript>Turn on JavaScript to check health figures for your area.</noscript></div>')
                elif w.get("type") == "streetname-lookup":   # street names look-up (18 Dec 2026 weekend analysis)
                    out.append(f'<div class="seax-nlookup" id="street-names" data-src="{E(w["src"])}"><noscript>Turn on JavaScript to look up your street name.</noscript></div>')
                elif w.get("type") == "hygiene-lookup":   # food hygiene look-up (27 Nov 2026 weekend analysis)
                    out.append(f'<div class="seax-hlookup" id="hygiene" data-src="{E(w["src"])}"><noscript>Turn on JavaScript to check food hygiene in your area.</noscript></div>')
                else:
                    out.append(f'<div class="seax-lookup" id="check" data-src="{E(w["src"])}"><noscript>Turn on JavaScript to look up your neighbourhood.</noscript></div>')
    if any(str(em.get("poster") or "").startswith("/img/") and em.get("player") is not True for em in fbembeds):
        out.append('<script>(function(){var m=/iPhone|iPad|iPod|Android/i.test(navigator.userAgent)||'
                   '(navigator.platform==="MacIntel"&&navigator.maxTouchPoints>1);if(m)return;'
                   'document.querySelectorAll("a.fbplay").forEach(function(a){a.addEventListener("click",function(e){e.preventDefault();'
                   'var f=document.createElement("iframe");f.src=a.dataset.src;f.title=a.getAttribute("aria-label");'
                   'f.allow="autoplay; clipboard-write; encrypted-media; picture-in-picture; web-share";f.allowFullscreen=true;'
                   'f.setAttribute("scrolling","no");f.style.cssText="position:absolute;inset:0;width:100%;height:100%;border:0;overflow:hidden";'
                   'a.replaceWith(f)})})})();</script>')
    if any(not str(em.get("poster") or "").startswith("/img/") for em in embeds):
        out.append('<script>window.twttr=(function(d,s,id){var t=window.twttr||{};if(d.getElementById(id))return t;var j=d.createElement(s);j.id=id;'
                   'j.async=true;j.src="https://platform.twitter.com/widgets.js";d.head.appendChild(j);t._e=[];t.ready=function(f){t._e.push(f)};return t}'
                   '(document,"script","twitter-wjs"));twttr.ready(function(t){t.events.bind("rendered",function(e){var f=e.target&&e.target.closest'
                   '&&e.target.closest("figure.xembed");if(f&&e.target.offsetHeight>80){var c=f.querySelector(".xcard");if(c)c.style.display="none"}})});</script>')
    if any(w.get("type") == "crime-lookup" for w in widgets):
        out.append('<script src="/js/crime-lookup.js?v=2" defer></script>')
    if any(w.get("type") == "price-lookup" for w in widgets):
        out.append('<script src="/js/price-lookup.js?v=2" defer></script>')
    if any(w.get("type") == "hygiene-lookup" for w in widgets):
        out.append('<script src="/js/hygiene-lookup.js?v=1" defer></script>')
    if any(w.get("type") == "roads-lookup" for w in widgets):
        out.append('<script src="/js/roads-lookup.js?v=1" defer></script>')
    if any(w.get("type") == "emptyhomes-lookup" for w in widgets):
        out.append('<script src="/js/emptyhomes-lookup.js?v=1" defer></script>')
    if any(w.get("type") == "waste-lookup" for w in widgets):
        out.append('<script src="/js/waste-lookup.js?v=1" defer></script>')
    if any(w.get("type") == "health-lookup" for w in widgets):
        out.append('<script src="/js/health-lookup.js?v=1" defer></script>')
    if any(w.get("type") == "streetname-lookup" for w in widgets):
        out.append('<script src="/js/streetname-lookup.js?v=1" defer></script>')
    if any(w.get("type") == "schools-lookup" for w in widgets):
        out.append('<script src="/js/schools-lookup.js?v=1" defer></script>')
    # Democracy Club credit (owner, 25 Nov 2026: "must credit Democracy Club with a link on every story that uses the
    # data at the end of the story"). Added automatically to any story whose source or "also" links point at Democracy
    # Club or Who Can I Vote For, or that carries "dataCredit": "democracyclub".
    if it.get("dataCredit") == "democracyclub" or any(re.search(r"democracyclub\.org\.uk|whocanivotefor\.co\.uk", u) for u in allowed):
        out.append('<p class="dcredit" style="font-size:.92em;color:#555;border-top:1px solid #ddd;padding-top:.7em;margin-top:1.4em">'
                   'Election and candidate data from <a href="https://democracyclub.org.uk/" target="_blank" rel="noopener">Democracy Club</a>, '
                   'used under <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener">CC BY 4.0</a>. '
                   'Find your polling station and candidates at <a href="https://whocanivotefor.co.uk/" target="_blank" rel="noopener">Who Can I Vote For?</a></p>')
    return "".join(out)


OWN_ICON_DATA = '<svg class="obico" viewBox="0 0 16 16" width="15" height="15" aria-hidden="true"><rect class="ob1" x="1" y="5" width="3.4" height="10" rx=".7"/><rect class="ob2" x="6.3" y="1" width="3.4" height="14" rx=".7"/><rect class="ob3" x="11.6" y="7" width="3.4" height="8" rx=".7"/></svg>'
OWN_ICON_INV = '<svg class="obico obinv" viewBox="0 0 16 16" width="15" height="15" aria-hidden="true"><g class="obglass"><circle cx="6.5" cy="6.5" r="4.4" fill="none" stroke="#1c1400" stroke-width="2"/><path d="M9.8 9.8 14.5 14.5" stroke="#1c1400" stroke-width="2.4" stroke-linecap="round"/></g></svg>'
OWN_CSS = '.ownban b{position:relative;overflow:hidden;display:inline-flex;align-items:center;gap:7px}.ownban b::after{content:"";position:absolute;top:0;bottom:0;left:-60%;width:40%;background:linear-gradient(100deg,transparent,rgba(255,255,255,.55),transparent);animation:obsheen 4.5s ease-in-out infinite}.obico{flex:none;overflow:visible}.obico rect{fill:#1c1400;transform-box:fill-box;transform-origin:50% 100%;animation:obgrow 2.4s ease-in-out infinite}.obico .ob2{fill:#c8102e;animation-delay:.25s}.obico .ob3{animation-delay:.5s}.obinv .obglass{transform-box:view-box;transform-origin:50% 50%;animation:obsearch 3s ease-in-out infinite}@keyframes obgrow{0%,100%{transform:scaleY(.35)}45%,75%{transform:scaleY(1)}}@keyframes obsheen{0%,55%{left:-60%}100%{left:130%}}@keyframes obsearch{0%,100%{transform:translate(-1px,0) rotate(-8deg)}25%{transform:translate(1.5px,-1px) rotate(4deg)}50%{transform:translate(1px,1.5px) rotate(8deg)}75%{transform:translate(-1.5px,.5px) rotate(-2deg)}}@media (prefers-reduced-motion:reduce){.obico rect,.obinv .obglass,.ownban b::after{animation:none}.obico rect{transform:none}}'


def own_banner(it):
    """Banner for The Seax's own journalism (owner, 20 Nov 2026): "Seax Analysis" on our data stories, "Seax Investigates"
    on other original reporting, with a small moving icon to mark it out (bars growing; a magnifying glass searching),
    still for readers who ask for reduced motion. Styled inline so it needs no change to the shared stylesheet."""
    if it.get("sponsored"):
        # paid-for features (owner, 1 Dec 2026, first: Katie Vacani's One More Christmas): always clearly labelled as paid
        return ('<div class="sponban" style="display:inline-block;margin:0 0 12px;background:#3d2a63;color:#fff;font-size:12px;font-weight:800;'
                'letter-spacing:.14em;text-transform:uppercase;padding:7px 12px;border-radius:3px">Sponsored feature</div><br>')
        # owner, 4 Dec 2026: drop the "This is a paid-for feature, written by The Seax for ..." line; the banner stays
    if not OWN_BANNERS:
        # owner, 8 Dec 2026: "Get rid of seax investigates tabs for now" (set OWN_BANNERS = True to bring them back)
        return ""
    if not it.get("original") or it.get("original") == "weekly":
        # weekly pieces (week ahead, week in Essex, weekend travel, things to do) are our own writing but not
        # investigations: no banner (owner, 30 Nov 2026: "Week ahead stories are not Seax Investigates")
        return ""
    if it.get("original") == "full":
        # explainer features (owner, 5 Dec 2026, first: Norwich to Tilbury pylons): "THE FULL STORY" instead of Seax Investigates
        return ('<style>' + OWN_CSS + '</style><div class="ownban" style="display:inline-flex;margin:0 0 12px;font-family:inherit;line-height:1;border-radius:3px;overflow:hidden">'
                '<b style="background:linear-gradient(180deg,#f7cf5a 0%,#e9b33c 55%,#d79f2b 100%);color:#1c1400;font-size:12px;font-weight:800;letter-spacing:.14em;text-transform:uppercase;'
                'padding:7px 12px;border-left:5px solid #a8781a">' + OWN_ICON_INV + 'The Full Story</b></div>')
    inv = it.get("original") != "data" or bool(it.get("investigates"))  # "investigates": owner, 25 Dec 2026
    return ('<style>' + OWN_CSS + '</style><div class="ownban" style="display:inline-flex;margin:0 0 12px;font-family:inherit;line-height:1;border-radius:3px;overflow:hidden">'
            '<b style="background:linear-gradient(180deg,#f7cf5a 0%,#e9b33c 55%,#d79f2b 100%);color:#1c1400;font-size:12px;font-weight:800;letter-spacing:.14em;text-transform:uppercase;'
            'padding:7px 10px 7px 12px;border-left:5px solid #a8781a">' + (OWN_ICON_INV if inv else OWN_ICON_DATA) + ("Seax Investigates" if inv else "Seax Analysis") + '</b>'
            # investigations say just SEAX INVESTIGATES, no "Original reporting" (owner, 21 Nov 2026)
            + (lambda t: ('<span style="background:#fbf3dc;color:#4a3b10;font-size:12px;font-weight:600;padding:7px 10px;display:inline-flex;align-items:center">' + t + '</span>') if t else "")(
                # no "Exclusive" here: the kicker underneath already says it (owner, 29 Nov 2026)
                "" if inv else "Original data journalism") + '</div>')


def link_box(it):
    """A bold boxed link inside a story to a page on The Seax itself (owner, 22 Nov 2026, for the Christmas in Essex
    guide story: "There's no link to the page!! Make it bold - in a box"). Item field "box": {"title", "text", "url",
    "button"}; the url must be a page on this site."""
    b = it.get("box")
    if not isinstance(b, dict): return ""
    u = str(b.get("url") or "")
    if not (u.startswith("/") and not u.startswith("//")) and not u.startswith("https://theseax.com/"): return ""
    return (f'<a class="linkbox" href="{E(u)}" style="display:block;margin:1.2em 0;padding:18px 20px;border:3px solid #c8102e;border-radius:12px;'
            f'background:#fdf3f4;color:#111;text-decoration:none"><b style="display:block;font-size:1.25em;line-height:1.25;color:#c8102e">{E(b.get("title") or "")}</b>'
            + (f'<span style="display:block;margin:.35em 0 .8em">{E(b.get("text"))}</span>' if b.get("text") else '<span style="display:block;height:.6em"></span>')
            + f'<span style="display:inline-block;background:#c8102e;color:#fff;font-weight:800;border-radius:99px;padding:11px 20px">{E(b.get("button") or "Open the page")} →</span></a>')

def original_note(it, src, corr):
    """Footer for The Seax's own reporting: it is not a summary of someone else's work."""
    what = "analysis" if it.get("original") == "data" else "reporting"
    return (f'<p class="note">This is original {what} by The Seax{" of " + E(src) + " figures" if what == "analysis" and src else ""}. '
            f'{"Every figure was checked three times before publication. " if isinstance(it.get("verified"), dict) else ""}<a href="{E(corr)}">Spotted a mistake? Tell us</a>.{' <a href="/investigates/">More from Seax Investigates →</a>' if it.get("original") in ("report", "data") else ""}</p>')


def story_page(sec, it, more):
    sid = it["id"]
    url = f"{SITE}/story/{sid}/"
    title = str(it["headline"]).strip()
    summary = str(it.get("summary") or "").strip()
    desc = trunc(summary or title, 200)
    icon = icon_of(it, sec)
    colour = ICON_COLOUR.get(icon, "#3a3f4b")
    card = card_of(it, sec)
    t = parse_t(it.get("time"))
    # latest genuine update or headline change (owner's rule: a new headline moves the time shown)
    ups = [u for u in (parse_t(it.get("updated")), parse_t(it.get("headlineAt"))) if u]
    up = max(ups) if ups else None
    place = it.get("place") or "Essex"
    src = it.get("source") or ""
    surl = safe_url(it.get("url"))
    also = [a for a in (it.get("also") or []) if isinstance(a, dict) and safe_url(a.get("url"))]
    kicker = "Exclusive" if it.get("exclusive") else "Feature" if sec == "features" else "Council Watch" if sec == "councilwatch" else (it.get("tag") or SECTION_LABEL.get(sec, "News"))
    if it.get("original") == "data" and not it.get("exclusive"):  # an exclusive says so first (26 Dec 2026). The Seax's own data analysis carries the same label as on the front page (owner, 20 Nov 2026)
        kicker = "Essex Numbers"
    ld = {
        "@context": "https://schema.org", "@type": "NewsArticle",
        "headline": title if len(title) <= 110 else trunc(title, 110), "description": desc,
        "mainEntityOfPage": url, "url": url,
        "image": [SITE + og_path(card)],
        "articleSection": SECTION_LABEL.get(sec, "News"),
        "inLanguage": "en-GB", "isAccessibleForFree": True,
        "author": {"@type": "Organization", "name": "The Seax", "url": SITE + "/"},
        "publisher": {"@type": "NewsMediaOrganization", "name": "The Seax", "url": SITE + "/",
                      "logo": {"@type": "ImageObject", "url": f"{SITE}/icons/icon-512.png", "width": 512, "height": 512},
                      "sameAs": SAME_AS},
    }
    if not it.get("noWhere"):
        ld["contentLocation"] = {"@type": "Place", "name": f"{place}, Essex"}
    if t:
        ld["datePublished"] = iso(t)
        ld["dateModified"] = iso(up or t)
    if surl:
        ld["isBasedOn"] = surl
    extra = f'<meta property="article:section" content="{E(SECTION_LABEL.get(sec, "News"))}">\n'
    if t:
        extra += f'<meta property="article:published_time" content="{iso(t)}">\n<meta property="article:modified_time" content="{iso(up or t)}">\n'
    extra += '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace("</", "<\\/") + "</script>\n"
    # breadcrumb trail for search results (22 Nov 2026): The Seax > Essex news > the story's area > the story
    crumbs = [("The Seax", SITE + "/"), ("Essex news", SITE + "/news/")]
    _ar = next(((sl, nm) for k, sl, nm, *_ in AREA_PAGES if k in (it.get("areas") or [])), None)
    if _ar:
        crumbs.append((_ar[1] + " news", f"{SITE}/news/{_ar[0]}/"))
    crumbs.append((title, url))
    bc = {"@context": "https://schema.org", "@type": "BreadcrumbList",
          "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": nm, "item": u} for i, (nm, u) in enumerate(crumbs)]}
    extra += '<script type="application/ld+json">' + json.dumps(bc, ensure_ascii=False).replace("</", "<\\/") + "</script>\n"
    body = it.get("body") if isinstance(it.get("body"), list) else []
    if is_thin(it, sec):
        # a one-line pointer to another outlet's report is useful to readers but is not an article of ours: keep it out
        # of search indexes so the site is judged on its own reporting (20 Nov 2026; Google spam policies on thin and
        # scaled content). Links on the page are still followed.
        extra = '<meta name="robots" content="noindex, follow">\n' + extra
    points = it.get("points") if isinstance(it.get("points"), list) else []
    meta = [f"<b>{E(place)}</b>"]
    # owner, 1 Jan 2027: "Braintree · Published 09:30 1 Jan · Updated 12:45 · 2 min read". Updated shows only for real new
    # information ("updated"), never for a reworded headline ("headlineAt"). The full date is in the tooltip.
    _ru = parse_t(it.get("updated"))
    if t:
        meta.append(f'<span>Published <time datetime="{iso(t)}" title="{E(uk_long(t))}">{E(uk_stamp(t))}</time></span>')
        if _ru and _ru > t + timedelta(minutes=5):
            meta.append(f'<span class="upd" style="font-weight:700;color:#c8102e">Updated <time datetime="{iso(_ru)}" title="{E(uk_long(_ru))}">{E(uk_stamp(_ru, t))}</time></span>')
    if True:
        pass  # owner, 19 Dec 2026 09:12: no source credit line at the top of stories; the source box at the bottom stays.
    elif it.get("hideSource") is True:
        pass  # owner, 22 Nov 2026: no "Reported by"/"First reported by" line on stories like reader-sent appeals
    elif src and sec != "councilwatch" and it.get("original") in ("report", "data", "full"):
        # owner, 29 Nov 2026: our own investigations and analysis are credited to The Seax, with the source of the
        # documents or data named after it ("First reported by <ministry>" undersold our own work)
        # "credit": "analysis" on an investigation built on figures gives it the analysis wording; a source already
        # written as "The Seax, from X" is shown as just X
        own_data = it.get("original") == "data" or it.get("credit") == "analysis"
        _src = re.sub(r"^The Seax,? from (the )?", "", src).strip() or src
        _src = _src[:1].upper() + _src[1:]
        meta.append(f"<span>{'Analysis by The Seax · Data: ' if own_data else 'Reporting by The Seax · Source: '}{E(_src)}</span>")
    elif src and sec != "councilwatch" and it.get("researched") is True:
        # owner's rule 22 Nov 2026: say who had it first, and make clear we have added our own reporting
        meta.append(f"<span>First reported by {E(src)} · Additional reporting by The Seax</span>")
    elif src and sec != "councilwatch":
        meta.append(f"<span>Reported by {E(src)}</span>")
    if sec == "councilwatch":
        meta.append("<span>Original reporting from council papers</span>")
    org = ""
    if it.get("org") and sec in ("official", "courts", "community"):
        org = f'<div class="org">{E(SECTION_LABEL[sec])} · {E(it["org"])}</div>'
    readfull = ""
    if surl:
        readfull = f"""<div class="readfull"><div><div class="k">{"Find out more" if it.get("hideSource") is True else ("See the figures for yourself" if (it.get("original") == "data" or it.get("credit") == "analysis") else "See the source for yourself") if it.get("original") in ("report", "data", "full") else "Read the original report" if it.get("researched") is True else "Read the full story"}</div><div class="src">{E(src or host(surl))}</div></div>
<a class="go" href="{E(surl)}" target="_blank" rel="noopener">Open at {E(dhost(surl) or src)} ↗</a></div>"""
    if it.get("hideSource") is True and surl and any(f"]({surl})" in str(x) for x in (it.get("body") or [])):
        readfull = ""  # owner, 22 Nov 2026: the appeal link is already in the story text, so don't repeat it in a box
    if sec == "councilwatch":
        readfull = cw_record_box(it)
    also_html = ""
    if also:
        also_html = ('<h2>Our research also drew on</h2>' if it.get("researched") is True else '<h2>Also reported by</h2>') + '<ul class="also">' + "".join(
            f'<li><a href="{E(a["url"])}" target="_blank" rel="noopener"><b>{E(a.get("name") or host(a["url"]))}</b> <span>{E(dhost(a["url"]))} ↗</span></a></li>' for a in also) + "</ul>"
    mail = CFG["contactEmail"]
    corr = f'mailto:{MAILS["corrections"]}?subject={quote("Correction: " + title)}&body={quote("Page: " + url)}'
    tipkey = "sport" if sec == "sport" else "community" if sec == "community" else "news"
    tip = (f'<p class="tip">Know more about this story, or have one of your own? Email {mlink(tipkey, "About: " + title)}. '
           f'Corrections to {mlink("corrections", "Correction: " + title)}.</p>')
    _rec = {"h": it.get("headline") or "", "place": it.get("place") or "", "card": card_of(it, sec), "sec": sec,
            "a": [x for x in (it.get("areas") or []) if isinstance(x, str) and x != "all"]}
    try:
        interested = interested_html(it.get("id"), _rec, STORY_CTX["archive"])
    except Exception as e:  # related links must never stop a story page being built
        print("interested block skipped for", it.get("id"), type(e).__name__, e)
        interested = ""

    _shown = set(re.findall(r'href="/story/([a-z0-9-]+)/"', interested))
    more = [(s, m) for s, m in more if m.get("id") not in _shown]
    # owner, 29 Nov 2026: the side panel shows our own Seax Investigates work, then one red link to the front page
    # ("Today's other headlines"), with no other stories listed, instead of "More from Essex"
    own_side = [(s, m) for s, m in STORY_CTX.get("own", []) if m.get("id") != sid and m.get("id") not in _shown][:4]
    _own_ids = {m["id"] for _, m in own_side}
    more = [(s, m) for s, m in more if m.get("id") not in _own_ids]
    own_html = "".join(
        f'<a class="rel" href="/story/{E(m["id"])}/" style="--c:#a8781a"><i></i><b>{E(m["headline"])}</b><span>{"Exclusive · " if m.get("exclusive") else ""}{E(m.get("place") or "Essex")}</span></a>'
        for s, m in own_side)
    more_html = "".join(
        f'<a class="rel" href="/story/{E(m["id"])}/" style="--c:#c8102e"><i></i><b style="color:#c8102e">{E(m["headline"])}</b><span>{E(m.get("place") or "Essex")}</span></a>'
        for s, m in more)
    fig = "" if card in ("countyhall", "harlowcouncil-1", "harlowcouncil-2", "tiptree", "tiptree-2", "statefayre", "harlowcollege", "colchestercastle", "fog", "zoo", "gaswork", "datacentre", "remembrance", "food", "c2c", "bus", "pool", "homeless", "dental", "postoffice", "security", "historybooks", "southendfireworks", "frinton", "elizabethline", "rosecrown", "chelmsfordcathedral", "greateranglia", "liverpoolst") or is_zoo(it, sec) or is_stansted(it, sec) or is_mersea(it, sec) or is_food(it, sec) or is_c2c(it, sec) or it.get("showMap") is True else stock_figure(it, sec)
    if not fig and card in LIBRARY_PHOTOS:
        cap = ("<b>County Hall, Chelmsford</b>, home of Essex County Council. Library image."
               if card == "countyhall" else "<b>Harlow town centre</b>. Library image. Picture: Harlow Council."
               if card in HARLOW_COUNCIL_PHOTOS else "<b>Harlow College</b>. Library image."
               if card == "harlowcollege" else "<b>Colchester Castle</b>. Library image."
               if card == "colchestercastle" else "<b>Colchester Zoo</b>. Library image, not the scene of this story."
               if card == "zoo" else "<b>London Stansted Airport</b>. Library image, not the scene of this story. Photo: London Stansted Airport."
               if card in STN_PHOTOS else "<b>West Mersea</b>. Library image, not the scene of this story."
               if card in MERSEA_PHOTOS else "<b>Gas works</b>. Library image, not the scene of this story."
               if card == "gaswork" else "<b>Data centre</b>. Library image, not the scene of this story."
               if card == "datacentre" else "<b>Greater Anglia train</b>. Library image, not the scene of this story."
               if card == "greateranglia" else "<b>London Liverpool Street</b>. Library image, not the scene of this story."
               if card == "liverpoolst" else "<b>Bus</b>. Library image, not the scene of this story."
               if card == "bus" else "<b>Swimming pool</b>. Library image, not the scene of this story."
               if card == "pool" else "<b>Homelessness</b>. Library image, not the scene of this story."
               if card == "homeless" else "<b>Rose and Crown, Writtle</b>. Library image."
               if card == "rosecrown" else "<b>Chelmsford Cathedral at Christmas</b>. Library image."
               if card == "chelmsfordcathedral" else "<b>Dentist</b>. Library image, not the scene of this story."
               if card == "dental" else "<b>Post Office</b>. Library image, not the scene of this story."
               if card == "postoffice" else "<b>Security patrol</b>. Library image, not the scene of this story."
               if card == "security" else "<b>Essex history books</b>. Library image."
               if card == "historybooks" else "<b>Fireworks over Southend</b>. Library image. Picture: DJIRAF."
               if card == "southendfireworks" else "<b>Frinton and Walton beach</b>. Library image, not the scene of this story. Picture: Samantha Hoskins."
               if card == "frinton" else "<b>Elizabeth line</b>. Library image, not the scene of this story."
               if card == "elizabethline" else "<b>Remembrance</b>. Library image, not the scene of this story."
               if card == "remembrance" else "<b>Christmas</b>. Library image, not the scene of this story."
               if card in ("christmas", "christmas-2", "christmas-3") else "<b>Christmas in Chelmsford</b>. Library image."
               if card == "christmas-chelmsford" else "<b>Wilkin &amp; Sons, Tiptree</b>. Library image."
               if card in TIPTREE_PHOTOS else "<b>State Fayre, Hylands Park</b>. Library image."
               if card == "statefayre" else ('<b>c2c train</b>. Library image, not the scene of this story. Photo: kitmasterbloke, '
               f'<a href="{C2C_CREDIT["licenseUrl"]}" target="_blank" rel="noopener">CC BY 4.0</a>, via '
               f'<a href="{C2C_CREDIT["source"]}" target="_blank" rel="noopener">Wikimedia Commons</a>, cropped.')
               if card == "c2c" else "<b>Food and drink</b>. Library image, not the scene of this story."
               if card == "food" else "<b>Fog</b>. Library image, not the scene of this story."
               if card == "fog" else "<b>Library image</b>, not the scene of this story.")
        fig = (f'<figure class="stock"><img src="/img/topics/{card}.jpg?v=1" width="1200" height="655" '
               f'alt="Library photo: {LIBRARY_ALT.get(card, "police car blue lights")}" loading="eager" fetchpriority="high">'
               f'<figcaption>{cap}</figcaption></figure>')
    if not fig and card == "breaking":
        fig = ('<figure class="stock"><img src="/img/topics/breaking.png?v=1" width="1200" height="630" '
               'alt="The Seax Breaking News graphic" loading="eager" fetchpriority="high">'
               '<figcaption><b>Breaking news</b>. No photo of this story yet.</figcaption></figure>')
    og_img = PHOTOS[sid]["file"] if fig and card not in [k for k, _ in ROAD_OG] + ["hospital", "breaking"] + LIBRARY_PHOTOS else card
    pt = portrait_of(it)
    fig_more = ""
    if pt:
        fig, og_img = portrait_figure(pt), pt["og"]
        # an entry may carry further pictures for the same story ("more"), shown after the story text (owner's request, 15 Nov 2026)
        fig_more = "".join(portrait_figure({**m, "label": m.get("label") or "Picture"}).replace(' loading="eager"', ' loading="lazy"')
                           for m in (pt.get("more") or []) if isinstance(m, dict) and m.get("wide"))
    if not fig:
        fig2, og2 = fallback_photo(it, sec, card)
        if fig2:
            fig, og_img = fig2, og2
    map_only = False
    if not fig:  # no photo of any kind: show the front page's map (the share card stays the branded card)
        fig, map_only = map_figure(it, colour), True
    if fig and not map_only:
        ld["image"] = [SITE + og_img if og_img.startswith("/") else ld["image"][0]]
        extra = extra.replace(SITE + og_path(card), ld["image"][0])
    # owner's timed BREAKING badge on the story picture (field "flashUntil", ISO; owner, 16 Nov 2026)
    fu = it.get("flashUntil")
    if fu and fig.startswith('<figure class="stock">'):
        try:
            live = datetime.fromisoformat(str(fu).replace("Z", "+00:00")) > datetime.now(timezone.utc)
        except Exception:
            live = False
        if live:
            fig = (f'<figure class="stock flashfig" data-flash-until="{E(fu)}"><span class="flash"><i></i>Breaking</span>'
                   + fig[len('<figure class="stock">'):]
                   + '<script>(function(){var f=document.querySelector(".flashfig");if(!f)return;var u=Date.parse(f.dataset.flashUntil);'
                   'function c(){if(Date.now()>=u){var b=f.querySelector(".flash");if(b)b.remove();return true}}if(!c())setInterval(c,60000)})();</script>')
    if fb_top(it):  # a Facebook video leads the page (owner, 27 Dec 2026)
        fig = fb_top_figure(fb_top(it))
    if video_id(it):  # the video leads the page (owner's request, 18 Nov 2026)
        fig = video_figure(it, fig)
        vo = {"@context": "https://schema.org", "@type": "VideoObject", "name": str(it.get("videoTitle") or title),
              "description": desc, "thumbnailUrl": [SITE + og_img if og_img.startswith("/") else f"https://i.ytimg.com/vi/{video_id(it)}/hqdefault.jpg"],
              "embedUrl": f"https://www.youtube-nocookie.com/embed/{video_id(it)}", "contentUrl": f"https://www.youtube.com/watch?v={video_id(it)}"}
        if t:
            vo["uploadDate"] = iso(t)
        extra += '<script type="application/ld+json">' + json.dumps(vo, ensure_ascii=False).replace("</", "<\\/") + "</script>\n"
    # a map story can still share with a real photo (owner, 20 Nov 2026: every Facebook post needs a real picture):
    # "ogImage": "/img/..." on the item sets only the share picture, the page keeps its map
    if map_only and str(it.get("ogImage") or "").startswith("/img/"):
        og_img = str(it["ogImage"])
    elif map_only:  # otherwise share the story's own map, not the branded section card (27 Nov 2026)
        mp = map_share_image(it, colour)
        if mp:
            og_img = mp
            extra = extra.replace(SITE + og_path(card), SITE + mp)
    if not is_thin(it, sec):
        extra += f'<link rel="alternate" type="text/markdown" href="{url}index.md" title="Plain-text copy of this story">\n'
    # search results cut titles at about 60 characters and show the site's name beside them anyway, so a long headline
    # stands alone and a short one keeps the name (27 Nov 2026)
    # reading time (24 Dec 2026): about 220 words a minute, shown on full stories only
    _words = len(re.sub(r"<[^>]+>", " ", " ".join(str(x) for x in body)).split()) + len(str(summary or "").split())
    if _words >= 120 and not is_thin(it, sec):
        meta.append(f'<span class="mins">{max(1, round(_words / 220))} min read</span>')
    return head(title if len(title) > 54 else f"{title} · The Seax", desc, url, og_img, "article", extra, og_alt=f"{title}. The Seax") + f"""<main class="wrap story">
<article style="--c:{colour}">
  {own_banner(it)}<div class="kick"><span>{E(kicker)}</span><span>{E(place)}</span></div>
  {org}{cw_badge(it) if sec == "councilwatch" else ""}
  <h1>{E(title)}</h1>
  <!-- Article Start -->
  <div class="meta">{' <span class="dot">·</span> '.join(meta)}</div>{UPD_AGO_JS if any('class="ago"' in m for m in meta) else ''}{YEAR_JS if t else ''}
  {share_bar(url, title)}
  {fig}
  {link_box(it)}
  {body_with_charts(it, body, opening="" if it.get("leadBare") else summary)}{fig_more}
  {link_box(it)}
  {('<h2>Key points</h2><ul class="points">' + ''.join(f'<li>{E(p)}</li>' for p in points) + '</ul>') if points else ''}
  <!-- Article End -->
  {('<div class="share-end"><b>Share this story</b>' + share_bar(url, title) + '</div>') if not is_thin(it, sec) else ''}
  {interested}
  {story_extras(it, sec)[0]}{story_extras(it, sec)[1]}
  {'<p class="pointer">The Seax has not reported this story itself. This page points you to the outlet that did.</p>' if is_thin(it, sec) and surl else ''}
  {readfull}
  {also_html}
  {cw_note(corr) if sec == "councilwatch" else f'<p class="note"><a href="{E(corr)}">Spotted a mistake? Tell us</a>.</p>' if it.get("noNote") is True else original_note(it, src, corr) if it.get("original") else f'<p class="note">This is a summary written by The Seax. The original reporting, quotes and images belong to {E(src or "the outlet named above")}{" and the other outlets listed" if also else ""}. <a href="{E(corr)}">Spotted a mistake? Tell us</a>.</p>'}
  {tip}
</article>
<aside>
  {('<h3>Seax Investigates</h3>' + own_html + '<a class="front" href="/investigates/" style="margin-bottom:22px;display:inline-block">All our investigations →</a>') if own_html else ''}
  <a class="front" href="/" style="color:#c8102e">Today's other headlines →</a>
</aside>
</main>
{newsletter_box()}
{foot()}{SHARE_JS}
</body></html>
"""


# ---------- local news pages (SEO: one page per area, e.g. /news/chelmsford/) ----------
# key matches the front page area picker; slug is the public URL; words find the area from a story's place
AREA_PAGES = [
    ("chelmsford", "chelmsford", "Chelmsford", "Chelmsford news", "the city and nearby places such as Great Baddow, Broomfield, Writtle and South Woodham Ferrers",
     ["chelmsford", "great baddow", "broomfield", "writtle", "south woodham", "danbury", "boreham", "springfield", "galleywood", "chelmer village", "howe green"],
     ["chelmsford"]),
    ("colchester", "colchester", "Colchester", "Colchester news", "the city and nearby places such as Stanway, Wivenhoe, West Mersea and Tiptree",
     ["colchester", "stanway", "wivenhoe", "mersea", "tiptree", "layer de la haye", "abberton", "mount bures", "dedham", "rowhedge", "marks tey"],
     ["colchester"]),
    ("southend", "southend", "Southend", "Southend news", "the city and nearby places such as Leigh-on-Sea, Westcliff, Shoeburyness and Rochford",
     ["southend", "leigh-on-sea", "westcliff", "shoebury", "prittlewell", "thorpe bay", "rochford", "rayleigh", "hockley", "hullbridge", "great wakering"],
     ["southend", "rochford"]),
    ("south", "basildon-thurrock", "Basildon, Thurrock & Castle Point", "Basildon, Thurrock and Castle Point news", "Basildon, Billericay, Wickford, Grays, Tilbury, Purfleet, Stanford-le-Hope, Canvey Island and Benfleet",
     ["basildon", "billericay", "wickford", "laindon", "pitsea", "crays hill", "thurrock", "grays", "tilbury", "purfleet", "stanford-le-hope", "corringham", "aveley", "south ockendon", "chafford", "lakeside", "fobbing", "canvey", "benfleet", "hadleigh", "thundersley", "castle point"],
     ["basildon", "thurrock", "castlepoint"]),
    ("brentwood", "brentwood", "Brentwood", "Brentwood news", "the town and nearby places such as Shenfield, Ingatestone, Hutton and Mountnessing",
     ["brentwood", "shenfield", "ingatestone", "hutton", "mountnessing", "warley", "pilgrims hatch", "doddinghurst", "navestock"],
     ["brentwood"]),
    ("braintree", "braintree-witham", "Braintree & Witham", "Braintree and Witham news", "Braintree, Witham, Halstead, Great Notley, Coggeshall and nearby villages",
     ["braintree", "witham", "halstead", "great notley", "coggeshall", "wethersfield", "kelvedon", "silver end", "rayne", "sible hedingham"],
     ["braintree"]),
    ("maldon", "maldon", "Maldon & Dengie", "Maldon news", "Maldon, Heybridge, Burnham-on-Crouch, Tollesbury and the Dengie peninsula",
     ["maldon", "heybridge", "burnham-on-crouch", "dengie", "tollesbury", "latchingdon", "great totham", "southminster", "bradwell"],
     ["maldon"]),
    ("tendring", "clacton-tendring", "Clacton, Harwich & Tendring", "Clacton, Harwich and Tendring news", "Clacton-on-Sea, Harwich, Dovercourt, Frinton, Walton, Brightlingsea and the Tendring coast",
     ["tendring", "clacton", "harwich", "dovercourt", "frinton", "walton", "brightlingsea", "st osyth", "jaywick", "manningtree", "kirby le soken", "holland-on-sea"],
     ["tendring"]),
    ("uttlesford", "saffron-walden-uttlesford", "Saffron Walden & Uttlesford", "Saffron Walden, Dunmow and Stansted news", "Saffron Walden, Great Dunmow, Stansted, Thaxted and the villages of Uttlesford",
     ["uttlesford", "saffron walden", "dunmow", "stansted", "thaxted", "little canfield", "great bardfield", "takeley", "elsenham", "newport"],
     ["uttlesford"]),
    ("epping", "harlow-epping", "Harlow & Epping Forest", "Harlow and Epping news", "Harlow, Epping, Loughton, Waltham Abbey, Chigwell, Ongar and North Weald",
     ["harlow", "epping", "loughton", "waltham abbey", "chigwell", "ongar", "north weald", "buckhurst hill", "theydon"],
     ["harlow", "epping"]),
]

def areas_of(rec):
    """Areas for an archive record: its own tags, or guessed from its place for older records."""
    a = [x for x in (rec.get("a") or []) if x != "all"]
    if a:
        return a
    pl = str(rec.get("place") or "").lower()
    return [key for key, _sl, _n, _h, _d, words, _c in AREA_PAGES if any(w in pl for w in words)]

def area_pages(archive):
    """/news/ hub and one page per area. Returns the list of (url, lastmod) for the sitemap."""
    recs = sorted([(sid, r) for sid, r in archive.items() if r.get("sec") in ("news", "sport", "official", "courts", "community", "councilwatch")],
                  key=lambda kv: kv[1].get("t") or kv[1].get("first") or "", reverse=True)
    def row(sid, r):
        t = parse_t(r.get("t"))
        lab = "Council Watch" if r.get("sec") == "councilwatch" else SECTION_LABEL.get(r.get("sec"), "News")
        return (f'<a class="cw-row" href="/story/{E(sid)}/"><span class="cw-c">{E(lab)}</span>'
                f'<b>{E(r["h"])}</b><span class="cw-m">{E(r.get("place") or "")}{(" · " + E(uk_day(t))) if t else ""}</span></a>')
    def ld(name, url, items):
        return ('<script type="application/ld+json">' + json.dumps({
            "@context": "https://schema.org", "@graph": [
                {"@type": "CollectionPage", "name": name, "url": url, "inLanguage": "en-GB",
                 "isPartOf": {"@type": "WebSite", "name": "The Seax", "url": SITE + "/"},
                 "mainEntity": {"@type": "ItemList", "itemListElement": [
                     {"@type": "ListItem", "position": i + 1, "url": f"{SITE}/story/{sid}/"} for i, (sid, _r) in enumerate(items[:20])]}},
                {"@type": "BreadcrumbList", "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "The Seax", "item": SITE + "/"},
                    {"@type": "ListItem", "position": 2, "name": "Essex news", "item": SITE + "/news/"}] +
                    ([{"@type": "ListItem", "position": 3, "name": name, "item": url}] if not url.endswith("/news/") else [])}]},
            ensure_ascii=False).replace("</", "<\\/") + "</script>\n")
    links = " · ".join(f'<a href="/news/{sl}/">{E(nm)}</a>' for _k, sl, nm, *_ in AREA_PAGES)
    pages, changed = [], 0
    hub_url = f"{SITE}/news/"
    hub_desc = "The latest Essex news from every corner of the county: Chelmsford, Colchester, Southend, Basildon, Thurrock, Harlow, Clacton and more, updated through the day."
    hub = f"""<main class="wrap prose cw-hub">
<div class="kick"><span>Essex news</span><span>Every area</span></div>
<h1>Essex news</h1>
<p class="standfirst">{E(hub_desc)}</p>
<h2>News by area</h2>
<p class="area-links">{links}</p>
<h2>News by topic</h2>
<p class="area-links">{topic_links()}</p>
{("<h2>News by town</h2>" + chr(10) + '<p class="area-links">' + place_links("town") + "</p>" + chr(10)) if place_links("town") else ""}{("<h2>Roads</h2>" + chr(10) + '<p class="area-links">' + place_links("road") + "</p>" + chr(10)) if place_links("road") else ""}<h2>Latest across Essex</h2>
<div class="cw-list">{"".join(row(sid, r) for sid, r in recs[:40])}</div>
<p><a href="/">Go to the live front page →</a></p>
</main>"""
    changed += write("news/index.html", head("Essex News Today: latest news from across Essex · The Seax", hub_desc, hub_url, "default",
                                              extra=ld("Essex news", hub_url, recs)) + hub + newsletter_box() + foot() + "</body></html>\n")
    pages.append((hub_url, (recs[0][1].get("t") or NOW.isoformat())[:10] if recs else None))
    for key, sl, nm, heading, covers, _words, councils in AREA_PAGES:
        mine = [(sid, r) for sid, r in recs if key in areas_of(r)]
        u = f"{SITE}/news/{sl}/"
        desc = f"The latest {heading} from The Seax, covering {covers}. Updated through the day, with every story linked to its original source."
        cw = " · ".join(f'<a href="/council-watch/{c}/">Council Watch: what the council is deciding</a>' if len(councils) == 1 else
                        f'<a href="/council-watch/{c}/">{E(c.title().replace("point", " Point"))} council</a>' for c in councils)
        others = " · ".join(f'<a href="/news/{s2}/">{E(n2)}</a>' for _k2, s2, n2, *_ in AREA_PAGES if s2 != sl)
        page = f"""<main class="wrap prose cw-hub">
<div class="kick"><span><a href="/news/">Essex news</a></span><span>{E(nm)}</span></div>
<h1>{E(heading[0].upper() + heading[1:])}</h1>
<p class="standfirst">{E(desc)}</p>
<div class="cw-list">{"".join(row(sid, r) for sid, r in mine[:40]) or '<p>No stories for this area yet. The latest from across Essex is on the <a href="/news/">Essex news</a> page.</p>'}</div>
<h2>Council decisions</h2>
<p>{cw}</p>
<h2>Elsewhere in Essex</h2>
<p class="area-links">{others}</p>
<p><a href="/">Go to the live front page →</a> · <a href="/news/{sl}/feed.xml">RSS feed for {E(heading)}</a></p>
</main>"""
        title = f"{heading[0].upper() + heading[1:]}: latest stories today · The Seax"
        # an RSS feed for each area (22 Nov 2026), so readers, community websites and feed readers can follow one patch
        feed_u = f"{SITE}/news/{sl}/feed.xml"
        changed += write(f"news/{sl}/feed.xml", rss(f"The Seax: {heading}", u, desc, feed_u, [
            {"title": r["h"], "link": f"{SITE}/story/{sid}/", "date": parse_t(r.get("t")), "cat": SECTION_LABEL.get(r.get("sec")),
             "desc": f'{r.get("place") or nm}: {r["h"]}'} for sid, r in mine[:40] if not r.get("thin")]))
        feed_link = f'<link rel="alternate" type="application/rss+xml" title="The Seax: {E(heading)}" href="/news/{sl}/feed.xml">\n'
        changed += write(f"news/{sl}/index.html", head(title, desc, u, "default", extra=feed_link + ld(heading[0].upper() + heading[1:], u, mine)) +
                         page + newsletter_box() + foot() + "</body></html>\n")
        pages.append((u, (mine[0][1].get("t") or NOW.isoformat())[:10] if mine else None))
    return pages, changed

# ---------- topic pages (search landing pages: traffic, crime, health, sport and so on) ----------
# (slug, nav name, h1, cards that belong, sections that belong, description)
TOPIC_PAGES = [
    ("traffic-travel", "Traffic & travel", "Essex traffic and travel news",
     ("a12", "a13", "a127", "a130", "a414", "m25", "m11", "transport", "bus", "c2c", "greateranglia", "liverpoolst", "gaswork", "stansted"), (),
     "Essex traffic and travel news: crashes, closures and roadworks on the A12, A127, A13, A130 and M25, plus c2c and Greater Anglia trains, buses and Stansted Airport."),
    ("crime", "Crime & courts", "Essex crime, police and court news",
     ("court", "police", "bluelights", "security"), ("courts",),
     "Essex crime news: Essex Police appeals and incidents, and cases from Chelmsford, Basildon and Southend courts."),
    ("health", "Health", "Essex health and NHS news",
     ("health", "hospital", "ambulance", "dental"), (),
     "Essex health news: Broomfield, Basildon, Southend, Colchester and Princess Alexandra hospitals, NHS Essex, GPs, dentists and the ambulance service."),
    ("business", "Business & property", "Essex business and property news",
     ("business", "property", "datacentre", "food", "postoffice"), (),
     "Essex business and property news: shop and restaurant openings and closures, employers, jobs, housing schemes and planning decisions."),
    ("education", "Education", "Essex schools and education news",
     ("education",), (),
     "Essex education news: schools, colleges, Ofsted reports, the University of Essex and Anglia Ruskin University."),
    ("weather", "Weather", "Essex weather news",
     ("weather", "fog"), (),
     "Essex weather news: Met Office warnings, flooding, fog, snow and heat, and what the forecast means for roads and rail in Essex."),
    ("sport", "Sport", "Essex sport news",
     ("football", "cricket", "sport", "racing", "rugby", "tennis", "golf", "cycling", "icehockey"), ("sport",),
     "Essex sport news: Southend United, Colchester United, Chelmsford City, Braintree Town, Billericay Town and non-league football, plus Essex cricket, results and fixtures."),
]

def topic_of(rec):
    card = re.sub(r"-\d+$", "", str(rec.get("card") or ""))
    return [sl for sl, _n, _h, cards, secs, _d in TOPIC_PAGES if card in cards or rec.get("sec") in secs]

def topic_links(skip=""):
    return " · ".join(f'<a href="/news/{sl}/">{E(nm)}</a>' for sl, nm, *_ in TOPIC_PAGES if sl != skip)

def topic_pages(archive):
    """One page per topic under /news/. Returns the list of (url, lastmod) for the sitemap."""
    recs = sorted([(sid, r) for sid, r in archive.items() if r.get("sec") in ("news", "sport", "official", "courts", "community", "councilwatch")],
                  key=lambda kv: kv[1].get("t") or kv[1].get("first") or "", reverse=True)
    pages, changed = [], 0
    areas = " · ".join(f'<a href="/news/{sl}/">{E(nm)}</a>' for _k, sl, nm, *_ in AREA_PAGES)
    for sl, nm, heading, _cards, _secs, desc in TOPIC_PAGES:
        mine = [(sid, r) for sid, r in recs if sl in topic_of(r)]
        u = f"{SITE}/news/{sl}/"
        rows = []
        for sid, r in mine[:60]:
            t = parse_t(r.get("t"))
            rows.append(f'<a class="cw-row" href="/story/{E(sid)}/"><span class="cw-c">{E(r.get("place") or "Essex")}</span>'
                        f'<b>{E(r["h"])}</b><span class="cw-m">{E(uk_day(t)) if t else ""}</span></a>')
        ld = ('<script type="application/ld+json">' + json.dumps({
            "@context": "https://schema.org", "@graph": [
                {"@type": "CollectionPage", "name": heading, "url": u, "description": desc, "inLanguage": "en-GB",
                 "isPartOf": {"@type": "WebSite", "name": "The Seax", "url": SITE + "/"},
                 "mainEntity": {"@type": "ItemList", "itemListElement": [
                     {"@type": "ListItem", "position": i + 1, "url": f"{SITE}/story/{sid}/"} for i, (sid, _r) in enumerate(mine[:20])]}},
                {"@type": "BreadcrumbList", "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "The Seax", "item": SITE + "/"},
                    {"@type": "ListItem", "position": 2, "name": "Essex news", "item": SITE + "/news/"},
                    {"@type": "ListItem", "position": 3, "name": heading, "item": u}]}]},
            ensure_ascii=False).replace("</", "<\\/") + "</script>\n")
        page = f"""<main class="wrap prose cw-hub">
<div class="kick"><span><a href="/news/">Essex news</a></span><span>{E(nm)}</span></div>
<h1>{E(heading)}</h1>
<p class="standfirst">{E(desc)} Updated through the day by The Seax.</p>
<div class="cw-list">{"".join(rows) or '<p>No stories on this topic yet. The latest from across Essex is on the <a href="/news/">Essex news</a> page.</p>'}</div>
{("<h2>By road</h2>" + chr(10) + '<p class="area-links">' + place_links("road") + "</p>" + chr(10)) if sl == "traffic-travel" and place_links("road") else ""}<h2>More topics</h2>
<p class="area-links">{topic_links(sl)}</p>
<h2>News by area</h2>
<p class="area-links">{areas}</p>
<p><a href="/">Go to the live front page →</a></p>
</main>"""
        changed += write(f"news/{sl}/index.html", head(f"{heading}: latest today · The Seax", desc, u, "default", extra=ld) +
                         page + newsletter_box() + foot() + "</body></html>\n")
        pages.append((u, (mine[0][1].get("t") or NOW.isoformat())[:10] if mine else None))
    return pages, changed

# ---------- town and road pages (only built once a place has enough stories to be worth a page) ----------
# towns that do not already have an area page of their own; (slug, name, extra words that also count)
TOWN_PAGES = [
    ("basildon", "Basildon", ("pitsea", "laindon", "vange")), ("billericay", "Billericay", ()), ("wickford", "Wickford", ()),
    ("grays", "Grays", ("chafford hundred",)), ("tilbury", "Tilbury", ()), ("thurrock", "Thurrock", ("purfleet", "south ockendon", "aveley", "stanford-le-hope", "corringham", "chadwell st mary")),
    ("canvey-island", "Canvey Island", ("canvey",)), ("benfleet", "Benfleet", ("thundersley", "hadleigh")),
    ("rayleigh", "Rayleigh", ()), ("rochford", "Rochford", ("hockley", "hullbridge")), ("leigh-on-sea", "Leigh-on-Sea", ("leigh",)),
    ("shoeburyness", "Shoeburyness", ("shoebury",)), ("braintree", "Braintree", ("great notley",)), ("witham", "Witham", ()),
    ("halstead", "Halstead", ()), ("harlow", "Harlow", ()), ("epping", "Epping", ("theydon",)), ("loughton", "Loughton", ("buckhurst hill", "chigwell")),
    ("waltham-abbey", "Waltham Abbey", ()), ("ongar", "Ongar", ()), ("clacton", "Clacton", ("jaywick", "holland-on-sea")),
    ("harwich", "Harwich", ("dovercourt",)), ("frinton-walton", "Frinton and Walton", ("frinton", "walton-on-the-naze", "walton on the naze")),
    ("brightlingsea", "Brightlingsea", ()), ("saffron-walden", "Saffron Walden", ()), ("great-dunmow", "Great Dunmow", ("dunmow",)),
    ("stansted", "Stansted", ()), ("burnham-on-crouch", "Burnham-on-Crouch", ("burnham",)), ("south-woodham-ferrers", "South Woodham Ferrers", ("south woodham",)),
    ("tiptree", "Tiptree", ()), ("west-mersea", "West Mersea", ("mersea",)), ("wivenhoe", "Wivenhoe", ()), ("shenfield", "Shenfield", ()),
    ("ingatestone", "Ingatestone", ()), ("great-baddow", "Great Baddow", ()), ("writtle", "Writtle", ()),
]
# Running stories (20 Nov 2026): one page per long-running Essex issue, listing every story The Seax has run on it,
# newest first. Matched on the headline only, and built only when there are enough stories (PLACE_MIN), so there is
# never an empty or padded page. The standfirst states only what the page is, never facts about the issue.
ISSUE_PAGES = [  # slug, name, headline pattern, phrase for "every story on ..."
    ("lower-thames-crossing", "Lower Thames Crossing", r"lower thames crossing", "the Lower Thames Crossing"),
    ("council-reorganisation", "Council reorganisation and devolution", r"reorganisation|\bunitar(y|ies)\b|devolution|\bLGR\b|mayoral (strategic )?authority|greater essex", "the reorganisation of Essex councils and devolution"),
    ("pylons", "Norwich to Tilbury pylons", r"pylon|norwich to tilbury", "the Norwich to Tilbury pylons"),
    ("data-centres", "Data centres", r"data cent(re|er)", "data centre plans in Essex"),
    ("army-and-navy", "Army and Navy roundabout", r"army (and|&) navy", "Chelmsford's Army and Navy roundabout"),
    ("water-and-reservoirs", "Water and reservoirs", r"reservoir|hosepipe|drought|water (shortage|supply)|essex (&|and) suffolk water", "Essex's water supply and reservoirs"),
    ("new-homes", "New homes and planning", r"\b\d[\d,]* (new )?homes\b|garden (community|village|town)|local plan\b|green belt", "new homes and major planning decisions in Essex"),
    ("southend-airport", "Southend Airport", r"southend airport", "London Southend Airport"),
    ("asylum-accommodation", "Asylum accommodation", r"asylum|wethersfield|bell hotel", "asylum accommodation in Essex"),
    ("university-of-essex", "University of Essex", r"university of essex", "the University of Essex"),
    ("basildon-council-takeover", "Basildon Council in crisis", r"basildon (borough )?council.*(commissioner|takeover|taken over|intervention|review|broken|borrowing|£727m|complaints|crisis)|(commissioner|takeover|intervention).*basildon|basildon's (takeover|crisis)", "the government's plan to send commissioners into Basildon Council"),
]
ISSUE_PHRASE = {sl: ph for sl, _n, _r, ph in ISSUE_PAGES}
ROAD_PAGES = ["A12", "A127", "A13", "A130", "A120", "A414", "A133", "M25", "M11"]
PLACE_MIN = 4   # stories needed before a town or road gets its own page

def _place_groups(recs):
    """{slug: (kind, name, [(sid, rec)])} for every town and road with enough stories."""
    out = {}
    for sl, nm, extra in TOWN_PAGES:
        pats = [re.compile(r"\b" + re.escape(w) + r"\b", re.I) for w in (nm,) + tuple(extra)]
        mine = [(sid, r) for sid, r in recs if any(p.search(str(r.get("place") or "") + " | " + r["h"]) for p in pats)]
        if len(mine) >= PLACE_MIN:
            out[sl] = ("town", nm, mine)
    for rd in ROAD_PAGES:
        pat = re.compile(r"\b" + rd + r"\b")
        mine = [(sid, r) for sid, r in recs if pat.search(r["h"]) or pat.search(str(r.get("place") or ""))]
        if len(mine) >= PLACE_MIN:
            out[rd.lower()] = ("road", rd, mine)
    for sl, nm, rx, _ph in ISSUE_PAGES:
        pat = re.compile(rx, re.I)
        mine = [(sid, r) for sid, r in recs if pat.search(r["h"])]
        if len(mine) >= PLACE_MIN:
            out[sl] = ("issue", nm, mine)
    return out

_PLACE_CACHE = {}
def place_links(kind, skip=""):
    return " · ".join(f'<a href="/news/{sl}/">{E(nm)}</a>' for sl, (k, nm, _m) in _PLACE_CACHE.items() if k == kind and sl != skip)

def place_pages(archive):
    """Town and road pages under /news/. Returns the list of (url, lastmod) for the sitemap."""
    recs = sorted([(sid, r) for sid, r in archive.items() if r.get("sec") in ("news", "sport", "official", "courts", "community", "councilwatch")],
                  key=lambda kv: kv[1].get("t") or kv[1].get("first") or "", reverse=True)
    taken = {sl for _k, sl, *_ in AREA_PAGES} | {sl for sl, *_ in TOPIC_PAGES}
    _PLACE_CACHE.clear()
    _PLACE_CACHE.update({sl: v for sl, v in _place_groups(recs).items() if sl not in taken})
    pages, changed = [], 0
    areas = " · ".join(f'<a href="/news/{sl}/">{E(nm)}</a>' for _k, sl, nm, *_ in AREA_PAGES)
    for sl, (kind, nm, mine) in _PLACE_CACHE.items():
        u = f"{SITE}/news/{sl}/"
        if kind == "road":
            heading = f"{nm} traffic and travel news"
            desc = f"The latest {nm} news in Essex: crashes, closures, delays and roadworks on the {nm}, updated through the day by The Seax."
            crumb, crumb_u = "Traffic & travel", "/news/traffic-travel/"
        elif kind == "issue":
            heading = f"{nm}: every story"
            desc = f"Every story The Seax has published on {ISSUE_PHRASE.get(sl, nm)}, newest first, with links to the original sources."
            crumb, crumb_u = "Essex news", "/news/"
        else:
            heading = f"{nm} news"
            desc = f"The latest {nm} news from The Seax: crime, council decisions, roads, schools, business and sport in {nm}, updated through the day."
            crumb, crumb_u = "Essex news", "/news/"
        rows = []
        for sid, r in mine[:60]:
            t = parse_t(r.get("t"))
            lab = "Council Watch" if r.get("sec") == "councilwatch" else SECTION_LABEL.get(r.get("sec"), "News")
            rows.append(f'<a class="cw-row" href="/story/{E(sid)}/"><span class="cw-c">{E(lab)}</span>'
                        f'<b>{E(r["h"])}</b><span class="cw-m">{E(r.get("place") or "")}{(" · " + E(uk_day(t))) if t else ""}</span></a>')
        ld = ('<script type="application/ld+json">' + json.dumps({
            "@context": "https://schema.org", "@graph": [
                {"@type": "CollectionPage", "name": heading, "url": u, "description": desc, "inLanguage": "en-GB",
                 "isPartOf": {"@type": "WebSite", "name": "The Seax", "url": SITE + "/"},
                 "mainEntity": {"@type": "ItemList", "itemListElement": [
                     {"@type": "ListItem", "position": i + 1, "url": f"{SITE}/story/{sid}/"} for i, (sid, _r) in enumerate(mine[:20])]}},
                {"@type": "BreadcrumbList", "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "The Seax", "item": SITE + "/"},
                    {"@type": "ListItem", "position": 2, "name": crumb, "item": SITE + crumb_u},
                    {"@type": "ListItem", "position": 3, "name": heading, "item": u}]}]},
            ensure_ascii=False).replace("</", "<\\/") + "</script>\n")
        page = f"""<main class="wrap prose cw-hub">
<div class="kick"><span><a href="{crumb_u}">{E(crumb)}</a></span><span>{E(nm)}</span></div>
<h1>{E(heading)}</h1>
<p class="standfirst">{E(desc)}</p>
<div class="cw-list">{"".join(rows)}</div>
<h2>{"Other Essex roads" if kind == "road" else "Other running stories" if kind == "issue" else "Other Essex towns"}</h2>
<p class="area-links">{place_links(kind, sl)}</p>
<h2>News by area</h2>
<p class="area-links">{areas}</p>
<p><a href="/">Go to the live front page →</a></p>
</main>"""
        changed += write(f"news/{sl}/index.html", head(f"{heading}: latest today · The Seax", desc, u, "default", extra=ld) +
                         page + newsletter_box() + foot() + "</body></html>\n")
        pages.append((u, (mine[0][1].get("t") or NOW.isoformat())[:10]))
    # a place that has dropped below the bar loses its page rather than going stale
    known = {sl for sl, *_ in TOWN_PAGES} | {r.lower() for r in ROAD_PAGES} | {sl for sl, *_ in ISSUE_PAGES}
    for sl in known - set(_PLACE_CACHE) - taken:
        d = os.path.join(ROOT, "news", sl)
        if os.path.isdir(d):
            shutil.rmtree(d); changed += 1
    return pages, changed

# ---------- Council Watch ----------
CW_STAGE = {"decided": "Decided", "upcoming": "Coming up", "proposed": "Proposed", "held": "Discussed", "update": "Update"}

def cw_badge(it):
    stage = CW_STAGE.get(str(it.get("stage") or "").lower(), "")
    bits = [f'<a href="/council-watch/{E(it.get("council") or "")}/">{E(it.get("councilName") or "Essex council")}</a>' if it.get("council") else E(it.get("councilName") or "")]
    if it.get("meeting"):
        bits.append(E(it["meeting"]))
    return (f'<div class="org cw"><b>Council Watch</b> · {" · ".join(b for b in bits if b)}'
            + (f' <span class="cw-stage cw-{E(str(it.get("stage")).lower())}">{E(stage)}</span>' if stage else "") + "</div>")

def cw_record_box(it):
    docs = [d for d in (it.get("docs") or []) if isinstance(d, dict) and safe_url(d.get("url"))]
    murl = safe_url(it.get("meetingUrl"))
    if not docs and not murl:
        return ""
    rows = "".join(
        f'<li><a href="{E(d["url"])}" target="_blank" rel="noopener"><b>{E(d.get("title") or "Council document")}</b>'
        f'<span>{("page " + E(d["page"]) + " · ") if d.get("page") else ""}{E(dhost(d["url"]))} ↗</span></a></li>' for d in docs)
    meet = (f'<li><a href="{E(murl)}" target="_blank" rel="noopener"><b>Meeting page: {E(it.get("meeting") or "agenda and minutes")}</b>'
            f'<span>{E(dhost(murl))} ↗</span></a></li>') if murl else ""
    return f'<h2>From the public record</h2><ul class="also cw-docs">{rows}{meet}</ul>'

def cw_note(corr):
    return ('<p class="note">Council Watch is original reporting by The Seax from public council papers: agendas, reports, decisions and minutes. '
            'It is written with the help of AI from the documents linked above, and every fact comes from them. Councils sometimes change '
            'decisions after a meeting, so check the minutes for the final word. '
            f'<a href="{E(corr)}">Spotted a mistake? Tell us</a>. <a href="/council-watch/">How Council Watch works</a>.</p>')

def cw_load(name):
    p = os.path.join(ROOT, "data", "councilwatch", name)
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return {}

def cw_councils(ed):
    names = {}
    for cid, rec in (cw_load("status.json").get("councils") or {}).items():
        names[cid] = rec.get("name") or cid
    for it in ed.get("councilwatch") or []:
        if it.get("council"):
            names.setdefault(it["council"], it.get("councilName") or it["council"])
    return names

def cw_card(sid, rec):
    t = parse_t(rec.get("t"))
    return (f'<a class="cw-row" href="/story/{E(sid)}/"><span class="cw-c">{E(rec.get("councilName") or "")}</span>'
            f'<b>{E(rec["h"])}</b><span class="cw-m">{E(rec.get("place") or "")}{(" · " + E(uk_day(t))) if t else ""}</span></a>')

def cw_meet_rows(meets):
    out = []
    for m in meets:
        d = parse_t(m.get("date") + "T12:00:00Z") if m.get("date") else None
        items = "".join(f"<li>{E(x)}</li>" for x in (m.get("items") or [])[:4])
        out.append(f'<li class="cw-meet"><a href="{E(safe_url(m.get("url")) or "#")}" target="_blank" rel="noopener">'
                   f'<span class="cw-d">{E(uk_day(d)) if d else ""}{(" · " + E(m["time"])) if m.get("time") else ""}</span>'
                   f'<b>{E(m.get("councilName") or "")}: {E(m.get("committee") or "")}</b></a>{("<ul>" + items + "</ul>") if items else ""}</li>')
    return "".join(out)

def cw_pages(ed, archive):
    """/council-watch/ hub and one page per council. Returns the list of (url, lastmod)."""
    names = cw_councils(ed)
    cal = (cw_load("calendar.json").get("meetings") or [])
    status = cw_load("status.json").get("councils") or {}
    live = {it["id"]: it for it in (ed.get("councilwatch") or []) if isinstance(it, dict) and it.get("id")}
    recs = sorted([(sid, r) for sid, r in archive.items() if r.get("sec") == "councilwatch"],
                  key=lambda kv: kv[1].get("t") or kv[1].get("first") or "", reverse=True)
    for sid, r in recs:
        if sid in live:
            r["councilName"] = live[sid].get("councilName") or r.get("councilName")
    pages = []
    upcoming = [m for m in cal if m.get("date", "") >= NOW.astimezone(UK).date().isoformat()]
    cover = []
    for cid, nm in sorted(names.items(), key=lambda kv: kv[1]):
        st = (status.get(cid) or {}).get("state", "")
        how = {"ok": "papers read automatically", "quiet": "papers read automatically", "blocked": "checked by our desk (site limits automated reading)",
               "unreachable": "checked by our desk", "manual": "checked by our desk", "refused": "checked by our desk (site asks automated readers to stay away)"}.get(st, "")
        n = sum(1 for _, r in recs if r.get("council") == cid)
        cover.append(f'<li><a href="/council-watch/{E(cid)}/">{E(nm)}</a><span>{E(how)}{(" · " + str(n) + (" story" if n == 1 else " stories")) if n else ""}</span></li>')
    url = f"{SITE}/council-watch/"
    desc = "Original reporting from every Essex council's public papers: what was decided, what is coming up, and what it means for you."
    body = f"""<main class="wrap prose cw-hub">
<div class="kick"><span>Council Watch</span><span>Essex</span></div>
<h1>Council Watch</h1>
<p class="standfirst">{E(desc)}</p>
<h2>Latest from Council Watch</h2>
<div class="cw-list">{"".join(cw_card(sid, r) for sid, r in recs[:40]) or '<p>The first Council Watch stories are on their way.</p>'}</div>
<h2>Coming up at your councils</h2>
<ul class="cw-meets">{cw_meet_rows(upcoming[:30]) or '<li>No upcoming meetings found yet.</li>'}</ul>
<h2>Councils we watch</h2>
<ul class="cw-cover">{"".join(cover)}</ul>
<h2 id="how">How Council Watch works</h2>
<p>Essex has fifteen principal councils: Essex County Council, Southend, Thurrock and twelve district, borough and city councils. Each publishes agendas, reports, decisions and minutes that few people have time to read. Council Watch reads them for you.</p>
<p>Twice a day an automated collector visits each council's public meetings website, politely and within the rules each site publishes, and lists the meetings, agenda items and reports. It ranks items by how much they are likely to matter to residents: money, services, homes, planning, closures, consultations and decisions. Our desk then writes short stories from the most important papers, with the help of AI, and links every story to the exact documents and pages it comes from.</p>
<p>Council Watch only reports what the council papers say. It does not report private or exempt business, and it does not name members of the public who appear in council papers. Where a council's website limits automated reading, our desk checks it by hand instead.</p>
<p>Spotted something in your council's papers, or work for an Essex council and want to point us at something? Email {mlink("news", "Council Watch")}. Corrections to {mlink("corrections", "Council Watch correction")}.</p>
</main>"""
    changed = write("council-watch/index.html", head("Council Watch: what Essex councils are deciding · The Seax", desc, url, "council") + body + newsletter_box() + foot() + "</body></html>\n")
    pages.append((url, NOW.date().isoformat()))
    for cid, nm in names.items():
        mine = [(sid, r) for sid, r in recs if r.get("council") == cid]
        meets = [m for m in upcoming if m.get("council") == cid]
        u = f"{SITE}/council-watch/{cid}/"
        d2 = f"What {nm} is deciding: Council Watch stories from its public papers, and its upcoming meetings."
        page = f"""<main class="wrap prose cw-hub">
<div class="kick"><span><a href="/council-watch/">Council Watch</a></span><span>{E(nm)}</span></div>
<h1>{E(nm)}</h1>
<p class="standfirst">{E(d2)}</p>
<h2>Latest</h2>
<div class="cw-list">{"".join(cw_card(sid, r) for sid, r in mine[:40]) or '<p>No Council Watch stories for this council yet.</p>'}</div>
<h2>Coming up</h2>
<ul class="cw-meets">{cw_meet_rows(meets[:20]) or '<li>No upcoming meetings found.</li>'}</ul>
<p><a href="/council-watch/#how">How Council Watch works</a></p>
</main>"""
        changed += write(f"council-watch/{cid}/index.html", head(f"{nm}: Council Watch · The Seax", d2, u, "council") + page + newsletter_box() + foot() + "</body></html>\n")
        pages.append((u, (mine[0][1].get("t") or NOW.isoformat())[:10] if mine else None))
    return pages, changed

# ---------- about ----------
def photo_credits():
    """Credits for the town photographs in img/places (all from Wikimedia Commons)."""
    try:
        cr = json.load(open(os.path.join(ROOT, "img", "places", "credits.json"), encoding="utf-8"))
    except Exception:
        return ""
    rows = []
    for k in sorted(cr, key=lambda k: cr[k]["what"]):
        c = cr[k]
        if c.get("own"):  # the owner's own photos need no credit
            continue
        lic = c["license"]
        lic_html = f'<a href="{E(c["licenseUrl"])}" rel="license noopener">{E(lic)}</a>' if c.get("licenseUrl") else E(lic)
        rows.append(f'<li>{E(c["what"])}: photo by {E(c["by"])}, {lic_html}, via <a href="{E(c["source"])}" rel="noopener">Wikimedia Commons</a></li>')
    return ('<h2 id="photo-credits">Photo credits</h2>\n<p>Town photographs on The Seax come from Wikimedia Commons and are used under the licences shown. '
            'They have been resized for the web and are shared under the same terms. Our map artwork, and the charts, maps and graphics in our own reporting, are made by The Seax. Some pictures are supplied by the organisation in the story or by our own team, and are credited where the supplier asks.</p>\n<ul class="credits">' + "".join(rows) + '<li>Street maps in stories that name a road: map data © <a href="https://www.openstreetmap.org/copyright" rel="noopener">OpenStreetMap</a> contributors, available under the Open Database Licence; maps drawn by The Seax</li><li>London Stansted Airport library images: photos by London Stansted Airport</li>' + f'<li>c2c train 357 040 at Ripple Lane (used on c2c stories): photo by kitmasterbloke, <a href="{C2C_CREDIT["licenseUrl"]}" rel="license noopener">CC BY 4.0</a>, via <a href="{C2C_CREDIT["source"]}" rel="noopener">Wikimedia Commons</a>; cropped and resized</li>' + "".join(portrait_credit(p) for p in PORTRAITS) + "</ul>\n")


def whatson_page(ed):
    """/whats-on/: every event and culture listing in the edition as a plain page, soonest first, grouped by when (20 Nov 2026).
    The front page shows these only through its script; this page is for readers arriving from search and for crawlers."""
    url = f"{SITE}/whats-on/"
    today = NOW.astimezone(UK).date()
    items = []
    for kind, lst in (("event", ed.get("events") or []), ("culture", ed.get("culture") or [])):
        for e in lst:
            if not isinstance(e, dict) or not e.get("title") or not safe_url(e.get("url")):
                continue
            st, en = parse_t(e.get("start")), parse_t(e.get("end"))
            if not st:
                continue
            sd = st.astimezone(UK).date(); edd = (en.astimezone(UK).date() if en else sd)
            if edd < today:
                continue
            items.append((max(sd, today), sd, edd, e))
    items.sort(key=lambda x: (x[0], x[2], str(x[3].get("title"))))
    days_to_sat = (5 - today.weekday()) % 7
    sat = today + timedelta(days=days_to_sat); sun = sat + timedelta(days=1)
    if today.weekday() == 6:
        sat = sun = today
    groups = [("Today", []), ("This weekend", []), ("In the next seven days", []), ("Coming up", [])]
    for eff, sd, edd, e in items:
        on = lambda d: sd <= d <= edd
        if on(today):
            groups[0][1].append((sd, edd, e))
        if (on(sat) or on(sun)) and not (today in (sat, sun) and on(today)):
            groups[1][1].append((sd, edd, e))
        if not on(today) and today < sd <= today + timedelta(days=7) and not (on(sat) or on(sun)):
            groups[2][1].append((sd, edd, e))
        if sd > today + timedelta(days=7):
            groups[3][1].append((sd, edd, e))
    fmt = lambda d: f"{d.strftime('%a')} {d.day} {d.strftime('%b')}"
    def row(sd, edd, e):
        when = fmt(sd) if sd == edd else (f"Until {fmt(edd)}" if sd <= today else f"{fmt(sd)} to {fmt(edd)}")
        place = ", ".join(x for x in (str(e.get("venue") or "").strip(), str(e.get("where") or "").strip()) if x)
        bits = [x for x in (str(e.get("time") or "").strip(), str(e.get("price") or "").strip()) if x]
        return (f'<a class="cw-row" href="{E(safe_url(e.get("url")))}" target="_blank" rel="noopener"><span class="cw-c">{E(e.get("cat") or "Event")}</span>'
                f'<b>{E(e["title"])}</b><span class="cw-m">{E(when)} · {E(place)}{(" · " + E(" · ".join(bits))) if bits else ""}</span>'
                f'<span class="cw-m">{E(e.get("blurb") or "")}</span></a>')
    html_groups = "".join(f"<h2>{E(name)}</h2><div class=\"cw-list\">{''.join(row(*r) for r in rows[:60])}</div>" for name, rows in groups if rows)
    n = len(items)
    desc = f"What's on in Essex: {n} events, shows, exhibitions and family days out across the county, today, this weekend and in the weeks ahead, with times, prices and booking links."
    ld = ('<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": [
        {"@type": "CollectionPage", "name": "What's on in Essex", "url": url, "description": desc, "inLanguage": "en-GB",
         "isPartOf": {"@type": "WebSite", "name": "The Seax", "url": SITE + "/"}},
        {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "The Seax", "item": SITE + "/"},
                                                         {"@type": "ListItem", "position": 2, "name": "What's on in Essex", "item": url}]}]},
        ensure_ascii=False).replace("</", "<\\/") + "</script>\n")
    return head("What's on in Essex this weekend and beyond · The Seax", desc, url, "default", extra=ld) + f"""<main class="wrap prose cw-hub">
<div class="kick"><span><a href="/">The Seax</a></span><span>What's On</span></div>
<h1>What's on in Essex</h1>
<p class="standfirst">Events, shows, exhibitions and days out across the county, soonest first. Each listing links to the organiser or venue. To list an event, email {mlink("events", "Event listing")}.</p>
{'<p><b><a href="/whats-on/christmas/" style="color:#c8102e">Christmas in Essex: lights switch-ons, markets, light trails and pantos →</a></b></p>' if XMAS_HTML else ''}
{html_groups or "<p>No listings at the moment. Check back soon.</p>"}
<p><a href="/">Go to the live front page →</a></p>
</main>""" + newsletter_box() + foot() + "</body></html>\n"


# Christmas page search (owner, 22 Nov 2026: "a search bar so people can find things near to them easier").
# Each listing carries its area keys (data-a) and searchable text (data-q). Typing a town or village shows the
# listings that mention it plus the rest of its area, marked "Nearby"; the area buttons show one area at once.
AREA_KEYS = [a[0] for a in AREA_PAGES]

def area_keys_for(text):
    t = str(text or "").lower()
    return [a[0] for a in AREA_PAGES if any(w in t for w in a[5])]

def xmas_search_box():
    towns = {}
    for key, _slug, label, _t, _d, words, _ in AREA_PAGES:
        for w in words:
            towns[w] = key
    labels = {a[0]: a[2] for a in AREA_PAGES}
    return f"""<div class="xs" role="search">
<label for="xsQ" class="xs-l">Find Christmas events near you</label>
<p class="xs-h">Type your town, village or an event and press Go. We show what's on there and nearby.</p>
<form class="xs-row" id="xsF" action="#"><input id="xsQ" type="search" autocomplete="off" enterkeyhint="go" placeholder="e.g. Witham, Leigh-on-Sea or panto"><button type="submit" class="xs-go">Go</button></form>
<button type="button" id="xsReset" class="xs-reset" hidden>Show all events</button>
<p id="xsCount" class="xs-count" aria-live="polite"></p>
</div>
<style>
.xs{{background:#fbf3f3;border:1px solid #f0d6d8;border-radius:14px;padding:14px 16px;margin:14px 0 18px}}
.xs-l{{display:block;font-weight:700;margin-bottom:2px;color:#8e0d18}}
.xs-h{{margin:0 0 8px;font-size:14px;color:#555}}
.xs-row{{display:flex;gap:8px}}
.xs-row input{{flex:1;min-width:0;font:inherit;font-size:16px;padding:11px 14px;border:1.5px solid #d9b3b6;border-radius:10px;background:#fff}}
.xs-row input::-webkit-search-cancel-button{{-webkit-appearance:none;appearance:none}}
.xs-row input:focus{{outline:none;border-color:#c8102e;box-shadow:0 0 0 3px rgba(200,16,46,.15)}}
.xs-go{{font:inherit;font-weight:700;padding:0 22px;border:0;border-radius:10px;background:#c8102e;color:#fff;cursor:pointer}}
.xs-go:hover{{background:#a50d25}}
.xs-reset{{font:inherit;font-size:14px;font-weight:600;margin-top:10px;padding:7px 14px;border:1.5px solid #d9b3b6;border-radius:99px;background:#fff;color:#8e0d18;cursor:pointer}}
.xs-count{{margin:10px 0 0;font-size:14px;color:#555;min-height:1em}}
.cw-row[hidden],.xs-sec[hidden],.xs-none[hidden],#xsJump[hidden]{{display:none!important}}
.xs-none{{padding:14px 16px;border:1px dashed #d9b3b6;border-radius:12px;margin:12px 0}}
.cw-row .xs-near{{display:inline-block;margin-left:6px;font-size:11px;font-weight:700;letter-spacing:.03em;text-transform:uppercase;color:#8e0d18;background:#fbe9ea;border-radius:99px;padding:1px 7px}}
</style>
<script>
(function(){{ function init(){{
  var TOWNS = {json.dumps(towns, ensure_ascii=False)};
  var LABEL = {json.dumps(labels, ensure_ascii=False)};
  var q = document.getElementById("xsQ"), form = document.getElementById("xsF"), rst = document.getElementById("xsReset"), cnt = document.getElementById("xsCount"),
      none = document.getElementById("xsNone"), jump = document.getElementById("xsJump"),
      rows = [].slice.call(document.querySelectorAll(".cw-row[data-q]")), secs = [].slice.call(document.querySelectorAll(".xs-sec"));
  function norm(t){{ return String(t || "").toLowerCase().replace(/[^a-z0-9 ]+/g, " ").replace(/\\s+/g, " ").trim(); }}
  rows.forEach(function(r, i){{ r.setAttribute("data-i", i); }});
  var NT = {{}}; for(var w in TOWNS) NT[norm(w)] = TOWNS[w];
  function townArea(t){{
    if(!t) return "";
    if(NT[t]) return NT[t];
    if(t.length < 4) return "";
    var best = "", bl = 0;
    for(var w in NT){{ if((t.indexOf(w) === 0 || w.indexOf(t) === 0) && w.length > bl){{ best = NT[w]; bl = w.length; }} }}
    return best;
  }}
  function run(){{
    var t = norm(q.value), words = t ? t.split(" ") : [], ta = townArea(t), shown = 0, direct = 0;
    rst.hidden = !t;
    rows.forEach(function(r){{
      var hay = r.getAttribute("data-h");
      if(hay === null){{ hay = norm(r.getAttribute("data-q")); r.setAttribute("data-h", hay); }}
      var ar = (r.getAttribute("data-a") || "").split(" ");
      var hit = words.every(function(w){{ return (" " + hay).indexOf(" " + w) > -1; }});
      var near = !!(t && !hit && ta && ar.indexOf(ta) > -1);
      var ok = hit || near;
      r.hidden = !ok;
      var tag = r.querySelector(".xs-near");
      if(near){{ if(!tag){{ tag = document.createElement("span"); tag.className = "xs-near"; tag.textContent = "Nearby"; r.querySelector(".cw-c").appendChild(tag); }} }}
      else if(tag) tag.remove();
      if(ok){{ shown++; if(t && hit) direct++; }}
    }});
    secs.forEach(function(s){{
      var list = s.querySelector(".cw-list"), rs = [].slice.call(list.children);
      rs.sort(function(x, y){{ var nx = x.querySelector(".xs-near") ? 1 : 0, ny = y.querySelector(".xs-near") ? 1 : 0;
        return (nx - ny) || (+x.getAttribute("data-i") - +y.getAttribute("data-i")); }}).forEach(function(r){{ list.appendChild(r); }});
      s.hidden = !s.querySelector(".cw-row:not([hidden])");
    }});
    none.hidden = !t || shown > 0; jump.hidden = !!t;
    if(!t){{ cnt.textContent = ""; return; }}
    var said = q.value.trim(), n = function(k){{ return k + (k === 1 ? " event" : " events"); }};
    if(!shown) cnt.textContent = "";
    else if(ta && direct && shown > direct) cnt.textContent = n(direct) + ' matching "' + said + '", plus ' + (shown - direct) + " nearby in " + LABEL[ta] + ".";
    else if(ta && !direct) cnt.textContent = 'Nothing listed in "' + said + '" itself yet, but ' + n(shown) + " nearby in " + LABEL[ta] + ".";
    else cnt.textContent = n(shown) + ' matching "' + said + '".';
  }}
  function go(){{
    run(); q.blur();
    var box = document.querySelector(".xs"), y = box.getBoundingClientRect().top + window.pageYOffset - 70;
    window.scrollTo({{top: y, behavior: "smooth"}});
  }}
  form.addEventListener("submit", function(ev){{ ev.preventDefault(); go(); }});
  q.addEventListener("input", function(){{ if(!q.value) run(); }});
  rst.addEventListener("click", function(){{ q.value = ""; run(); }});
  var m = /[?&]q=([^&]+)/.exec(location.search); if(m){{ q.value = decodeURIComponent(m[1].replace(/\\+/g, " ")); }}
  run();
}} if(document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init(); }})();
</script>"""

XMAS_HTML = None
XSV_ON = False

# Christmas in Essex page styling (owner 27 Nov 2026: "needs a Christmassy feel"). Hero uses the owner's lit-tree photo
# (img/topics/christmas-3.jpg, no credit needed) under a deep green and red wash, with a string of twinkling fairy lights
# and gentle snowfall. Motion stops for readers who ask for reduced motion.
XMAS_STYLE = """<style>
.xmas .xh{position:relative;overflow:hidden;margin:6px 0 18px;border-radius:18px;color:#fff;min-height:230px;display:flex;align-items:flex-end;
  background:linear-gradient(160deg,rgba(9,52,33,.86) 0%,rgba(9,52,33,.62) 45%,rgba(122,10,26,.82) 100%),url(/img/topics/christmas-3.jpg) center 35%/cover #0b3d27;
  box-shadow:0 10px 30px rgba(9,52,33,.25)}
.xmas .xh-in{position:relative;z-index:2;padding:46px 20px 20px}
.xmas .xh .kick span,.xmas .xh .kick a{color:#fff}
.xmas .xh .kick span:first-child{background:#c8102e}
.xmas .xh .kick span:last-child{color:#f6d27a}
.xmas .xh h1{color:#fff;margin:8px 0 6px;font-size:clamp(30px,8vw,46px);line-height:1.05;text-shadow:0 2px 14px rgba(0,0,0,.35)}
.xmas .xh h1 span{color:#f6d27a}
.xmas .xh-n{margin:0;font-size:17px;color:#f3efe4}
.xmas .xh-n b{color:#f6d27a;font-size:20px}
.xmas .xh-lights{position:absolute;top:-6px;left:-4%;right:-4%;height:44px;z-index:3;display:flex;justify-content:space-between;
  border-top:2px solid rgba(20,20,20,.55);border-radius:0 0 50% 50%/0 0 30px 30px;padding:0 3%}
.xmas .xh-lights i{width:11px;height:16px;border-radius:50% 50% 45% 45%;margin-top:9px;background:#ffd34d;box-shadow:0 0 10px 2px #ffd34d;animation:xtw 1.8s ease-in-out infinite alternate}
.xmas .xh-lights i:nth-child(4n+1){background:#ff4d5e;box-shadow:0 0 10px 2px #ff4d5e;animation-delay:.3s}
.xmas .xh-lights i:nth-child(4n+2){background:#5fe39a;box-shadow:0 0 10px 2px #5fe39a;animation-delay:.9s;margin-top:15px}
.xmas .xh-lights i:nth-child(4n+3){background:#6cc6ff;box-shadow:0 0 10px 2px #6cc6ff;animation-delay:1.4s;margin-top:17px}
.xmas .xh-lights i:nth-child(4n){margin-top:13px;animation-delay:.6s}
@keyframes xtw{from{opacity:.45;filter:saturate(.7)}to{opacity:1}}
.xmas .xh-snow,.xmas .xh-snow:after{position:absolute;inset:-60px 0 0;z-index:1;pointer-events:none;
  background-image:radial-gradient(2.5px 2.5px at 20px 30px,#fff 60%,transparent),radial-gradient(2px 2px at 90px 80px,#fff 60%,transparent),
  radial-gradient(3px 3px at 160px 20px,rgba(255,255,255,.9) 60%,transparent),radial-gradient(2px 2px at 230px 110px,#fff 60%,transparent),
  radial-gradient(2.5px 2.5px at 300px 60px,rgba(255,255,255,.85) 60%,transparent),radial-gradient(1.5px 1.5px at 60px 140px,#fff 60%,transparent);
  background-size:320px 160px;animation:xsnow 14s linear infinite;opacity:.8}
.xmas .xh-snow:after{content:"";inset:0;background-size:220px 120px;animation-duration:9s;opacity:.55}
@keyframes xsnow{from{background-position:0 0}to{background-position:40px 160px}}
.xmas .xh-snow:after{animation-name:xsnow2}
@keyframes xsnow2{from{background-position:0 0}to{background-position:-30px 120px}}
.xmas .xs{background:#f2f7f3;border-color:#cfe3d5}
.xmas .xs-l{color:#0b5a37}
.xmas .xs-l:before{content:"\\2744\\FE0E";margin-right:6px;color:#2a8a5a}
.xmas .xs-jump{display:flex;flex-wrap:wrap;gap:8px;font-size:0}
.xmas .xs-jump a{font-size:14px;font-weight:600;text-decoration:none;color:#0b5a37;background:#fff;border:1.5px solid #cfe3d5;border-radius:99px;padding:6px 12px}
.xmas .xs-jump a:nth-child(even){color:#8e0d18;border-color:#f0d6d8}
.xmas .xs-sec h2{display:flex;align-items:center;gap:10px;padding-bottom:8px;border-bottom:0;
  background:linear-gradient(90deg,#c8102e 0 33%,#f6d27a 33% 66%,#0b5a37 66%) bottom/100% 3px no-repeat}
.xmas .xs-sec h2:before{content:"\\2605";color:#d9a521;font-size:.9em}
.xmas .xs-sec .cw-row{border-left:4px solid #0b5a37;padding-left:12px;border-radius:4px}
.xmas .xs-sec:nth-of-type(even) .cw-row{border-left-color:#c8102e}
.xmas .cw-row .cw-c{color:#0b5a37}
@media (min-width:700px){.xmas .xh{min-height:280px}.xmas .xh-in{padding:56px 32px 28px}}
@media (prefers-reduced-motion:reduce){.xmas .xh-snow,.xmas .xh-snow:after,.xmas .xh-lights i{animation:none}}
</style>"""


def xmas_featured():
    """Sponsored features on the Christmas in Essex page (owner, 1 Dec 2026: Katie Vacani's One More Christmas was sold
    with "a prominent spot in our Christmas in Essex section through December"). From data/xmas-featured.json, each
    shown between its from and until times, clearly labelled as sponsored. The page is rebuilt every newsroom run."""
    try:
        items = json.load(open(os.path.join(ROOT, "data", "xmas-featured.json"), encoding="utf-8")).get("items") or []
    except Exception:
        return ""
    out = []
    for f in items:
        st, en = parse_t(f.get("from")), parse_t(f.get("until"))
        if not (f.get("id") and st and en and st <= NOW < en):
            continue
        img = str(f.get("image") or "")
        out.append(f'<a class="xf-card" href="/story/{E(f["id"])}/" style="display:grid;gap:16px;align-items:center;'
                   f'background:#2a1d14;color:#fff;border-radius:12px;padding:14px;margin:0 0 22px;text-decoration:none">'
                   + (f'<img src="{E(img)}" alt="{E(f.get("alt") or "")}" width="1200" height="655" style="width:100%;height:auto;border-radius:8px;aspect-ratio:1200/655;object-fit:cover">' if img else "")
                   + f'<span><span style="display:inline-block;background:#e9d3b0;color:#2a1a10;font:900 11px var(--sans);letter-spacing:.16em;text-transform:uppercase;padding:5px 10px;border-radius:999px;margin:0 0 8px">Sponsored</span>'
                   f'<b style="display:block;font-family:var(--serif);font-weight:800;font-size:21px;line-height:1.15;letter-spacing:-.01em;color:#fff;margin:0 0 6px">{E(f.get("headline") or "")}</b>'
                   f'<span style="display:block;font:400 15px/1.45 var(--sans);color:#f1e6d8">{E(f.get("dek") or "")}</span>'
                   f'<span style="display:block;margin-top:8px;font:700 14px var(--sans);color:#e9d3b0">{E(f.get("cta") or "Read more")} →</span></span></a>')
    if not out:
        return ""
    return ('<style>.xf-card{grid-template-columns:minmax(0,1fr) minmax(0,1.2fr)}@media(max-width:640px){.xf-card{grid-template-columns:1fr}}</style>'
            '<section class="xs-sec xs-feat"><h2 id="featured">Featured</h2>') + "".join(out) + '</section>'


def christmas_page(ed):
    """/whats-on/christmas/ (22 Nov 2026): the Christmas listings already in What's On and Culture, grouped the way people
    search for them (lights switch-ons, light trails, markets, Santa, ice rinks, pantos, carols). Built from 1 November
    to 6 January and only when there are at least 8 listings; returns None otherwise. Nothing here is new reporting:
    every line is an existing listing and links to its organiser."""
    today = NOW.astimezone(UK).date()
    if not (today.month in (11, 12) or (today.month == 1 and today.day <= 6)):
        return None
    year = today.year if today.month != 1 else today.year - 1
    rx_any = re.compile(r"christmas|xmas|santa|grotto|father christmas|panto|festive|nativity|carol|lumina|illuminat|light trail|lights? switch|switch.on|ice rink|on ice|winter wonderland|enlightened|\bglow\b|messiah|wreath|elf\b|elves|reindeer", re.I)
    groups = [
        ("Christmas lights switch-ons", re.compile(r"switch.?on|lights? switch|lighting.up|light up (?!a life|the night)|lights and festival", re.I)),
        ("Light trails and illuminations", re.compile(r"light trail|lumina|illuminat|enlightened|\bglow\b|lantern|winter lights|light up the night", re.I)),
        ("Santa, grottos and family days", re.compile(r"santa|grotto|father christmas|elf\b|elves|reindeer|winter wonderland", re.I)),
        ("Ice rinks", re.compile(r"ice rink|on ice|ice skat", re.I)),
        ("Christmas markets and fairs", re.compile(r"market|fair\b|fayre|bazaar|craft", re.I)),
        ("Pantomimes", re.compile(r"panto", re.I)),
        ("Carols, concerts and shows", re.compile(r"carol|concert|messiah|choir|nativity|nutcracker|orchestra", re.I)),
    ]
    buckets = {name: [] for name, _ in groups}; buckets["More festive events"] = []
    seen, n = set(), 0
    for lst in (ed.get("events") or [], ed.get("culture") or []):
        for e in lst:
            if not isinstance(e, dict) or not e.get("title") or not safe_url(e.get("url")):
                continue
            st, en = parse_t(e.get("start")), parse_t(e.get("end"))
            if not st:
                continue
            sd = st.astimezone(UK).date(); edd = en.astimezone(UK).date() if en else sd
            text = " ".join(str(e.get(k) or "") for k in ("title", "blurb", "cat"))
            if edd < today or not (e.get("cat") in ("Christmas", "Panto") or rx_any.search(text)):
                continue
            key = (str(e["title"]).strip().lower(), str(e.get("where") or "").lower())
            if key in seen:
                continue
            seen.add(key); n += 1
            head_text = str(e["title"]) + " " + str(e.get("cat") or "")
            if re.search(r"remembrance|light up a life|memorial", text, re.I):   # hospice remembrance evenings are not switch-ons
                name = "More festive events"
            else:
                name = next((g for g, rx in groups if rx.search(head_text)), None) or next((g for g, rx in groups if rx.search(text)), "More festive events")
            buckets[name].append((sd, edd, e))
    if n < 8:
        return None
    url = f"{SITE}/whats-on/christmas/"
    fmt = lambda d: f"{d.strftime('%a')} {d.day} {d.strftime('%b')}"
    def row(sd, edd, e):
        when = fmt(sd) if sd == edd else (f"Until {fmt(edd)}" if sd <= today else f"{fmt(sd)} to {fmt(edd)}")
        place = ", ".join(x for x in (str(e.get("venue") or "").strip(), str(e.get("where") or "").strip()) if x)
        bits = [x for x in (str(e.get("time") or "").strip(), str(e.get("price") or "").strip()) if x]
        areas = [a for a in (e.get("areas") or []) if a in AREA_KEYS] or area_keys_for(" ".join([place, str(e.get("title") or "")]))
        hay = " ".join([place, str(e.get("title") or ""), str(e.get("blurb") or ""), str(e.get("cat") or "")]).lower()
        return (f'<a class="cw-row" data-a="{E(" ".join(areas))}" data-q="{E(hay)}" href="{E(safe_url(e.get("url")))}" target="_blank" rel="noopener"><span class="cw-c">{E(place or "Essex")}</span>'
                f'<b>{E(e["title"])}</b><span class="cw-m">{E(when)}{(" · " + E(" · ".join(bits))) if bits else ""}</span>'
                f'<span class="cw-m">{E(e.get("blurb") or "")}</span></a>')
    order = [g for g, _ in groups] + ["More festive events"]
    body = "".join(f'<section class="xs-sec"><h2 id="{re.sub(r"[^a-z]+", "-", g.lower()).strip("-")}">{E(g)}</h2><div class="cw-list">'
                   f'{"".join(row(*r) for r in sorted(buckets[g], key=lambda x: (max(x[0], today), x[1], str(x[2].get("title")))))}</div></section>'
                   for g in order if buckets[g])
    jump = " · ".join(f'<a href="#{re.sub(r"[^a-z]+", "-", g.lower()).strip("-")}">{E(g)}</a>' for g in order if buckets[g])
    short = {"Christmas lights switch-ons": "lights switch-ons", "Light trails and illuminations": "light trails", "Santa, grottos and family days": "Santa's grottos",
             "Ice rinks": "ice rinks", "Christmas markets and fairs": "Christmas markets", "Pantomimes": "pantomimes", "Carols, concerts and shows": "carols and concerts"}
    have = [short[g] for g in order if buckets[g] and g in short]
    kinds = (", ".join(have[:-1]) + " and " + have[-1]) if len(have) > 1 else (have[0] if have else "festive events")
    desc = f"Christmas in Essex {year}: {n} {kinds} across the county, with dates, times, prices and booking links."
    evs = []
    for g in order:
        for sd, edd, e in buckets[g]:
            st, en = parse_t(e.get("start")), parse_t(e.get("end"))
            where = str(e.get("where") or "").strip()
            evs.append({"@type": "Event", "name": str(e["title"]).strip(), "startDate": iso(st), **({"endDate": iso(en)} if en else {}),
                        "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
                        "location": {"@type": "Place", "name": str(e.get("venue") or where or "Essex").strip(),
                                     "address": {"@type": "PostalAddress", "addressLocality": where or "Essex", "addressRegion": "Essex", "addressCountry": "GB"}},
                        **({"description": str(e["blurb"]).strip()} if e.get("blurb") else {}), "url": safe_url(e.get("url"))})
    ld = ('<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": [
        {"@type": "CollectionPage", "name": f"Christmas in Essex {year}", "url": url, "description": desc, "inLanguage": "en-GB",
         "isPartOf": {"@type": "WebSite", "name": "The Seax", "url": SITE + "/"}},
        {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "The Seax", "item": SITE + "/"},
                                                         {"@type": "ListItem", "position": 2, "name": "What's on in Essex", "item": SITE + "/whats-on/"},
                                                         {"@type": "ListItem", "position": 3, "name": f"Christmas in Essex {year}", "item": url}]}] + evs[:60]},
        ensure_ascii=False).replace("</", "<\\/") + "</script>\n")
    return head(f"Christmas in Essex {year}: lights switch-ons, markets, light trails and pantos · The Seax", desc, url, "default", extra=ld) + f"""<main class="wrap prose cw-hub xmas">
{XMAS_STYLE}
<header class="xh">
<div class="xh-lights" aria-hidden="true">{"".join("<i></i>" for _ in range(14))}</div>
<div class="xh-snow" aria-hidden="true"></div>
<div class="xh-in">
<div class="kick"><span><a href="/whats-on/">What's On</a></span><span>Christmas {year}</span></div>
<h1>Christmas in Essex <span>{year}</span></h1>
<p class="xh-n"><b>{n}</b> festive things to do across the county</p>
</div>
</header>
<p class="standfirst">{E(kinds[0].upper() + kinds[1:])}, soonest first in each section. Each listing links to the organiser or venue, so check there before you travel. To list an event, email {mlink("events", "Christmas event listing")}.</p>
<p class="xsv-promo" style="background:#c8102e;color:#fff;border-radius:12px;padding:14px 18px;margin:0 0 20px;font:600 16px/1.4 var(--sans)"><a href="/christmas-services/" style="color:#fff;text-decoration:none"><b style="font-size:18px">Bins, tips, pharmacies and trains over Christmas →</b><br>Our council-by-council guide to what is open and when across Essex.</a></p>
{xmas_featured()}
{xmas_search_box()}
<p class="area-links xs-jump" id="xsJump">{jump}</p>
<div id="xsNone" class="xs-none" hidden>Nothing matches that yet. Try a nearby town, or a word like market, panto or Santa.</div>
{body}
<p><a href="/whats-on/">Everything that's on in Essex →</a> · <a href="/">Go to the live front page →</a></p>
</main>""" + newsletter_box() + foot() + "</body></html>\n"


def standards_page():
    url = f"{SITE}/standards/"
    return head("Editorial standards · The Seax", "How The Seax sources, writes, checks and corrects its reporting, and how it uses AI.", url, "default") + f"""<main class="wrap prose">
<h1>Editorial standards</h1>
<p class="standfirst">The rules every story on The Seax is written to, and what to do if we fall short of them.</p>

<h2>How our reporting is produced</h2>
<p>The Seax is produced with AI. Automated tools read hundreds of Essex sources through the day, and AI writes our headlines, summaries and stories in our own words under the written rules on this page. No story is written from memory: every fact must come from a source read at the time of writing, and every story links to that source.</p>
<p>Some pages only point to another outlet's report, in one sentence with a link. Those pages say so plainly. Stories marked Council Watch are our own reporting from councils' public meeting papers. Stories described as analysis by The Seax are our own work on official open data, and always link to the data.</p>

<h2>Sources</h2>
<ul>
<li>We prefer primary documents and official sources: council papers, police, fire and ambulance statements, courts, the NHS, regulators and government data.</li>
<li>We credit the outlet that reported a story first and link to it. We do not copy other publishers' sentences, quotes or pictures.</li>
<li>Social media is a tip-off, never a source, unless it is the official account of a public body.</li>
<li>Claims by politicians, unions, campaign groups and businesses are reported as their claims, with attribution.</li>
<li>We say what is not yet known.</li>
</ul>

<h2>Crime, courts and inquests</h2>
<ul>
<li>We report charges and court cases only from official sources or outlets that attended or reported them in full. A person charged is presumed innocent, and we do not report background that could prejudice a trial.</li>
<li>We never identify the complainant in a sexual offence case.</li>
<li>We do not name children in crime or inquest stories, except where an official body has named them, for example in a missing person appeal.</li>
<li>We do not report the method of a suicide, and we report deaths with care for the family.</li>
<li>Every crime, court and inquest story passes an automatic check against these rules before it is published. A story that fails is held back.</li>
</ul>

<h2>Data</h2>
<p>When we publish figures we give the source, the date of the data and a link, say how we worked out anything we calculated, and say what the figures cannot show. A food hygiene rating, a contract award or a petition count is reported as the official record states it, on the date stated.</p>

<h2>Fairness and independence</h2>
<p>The Seax is independent of any political party, council, company or campaign. Every party and every MP is treated the same way. Where a story makes a serious claim about a person or organisation, we include their published response where there is one.</p>

<h2>Corrections and complaints</h2>
<p>If we get something wrong, email {mlink("corrections", "Correction")} with a link to the page and what is wrong. We aim to review every request within 24 hours, correct the story, and record significant corrections in our public <a href="/corrections/">corrections log</a>. If you are named in a story and believe it is unfair or out of date, use the same address. More about how the site works is on the <a href="/about/">About page</a>.</p>
</main>
""" + foot() + "</body></html>\n"


def corrections_page(log):
    url = f"{SITE}/corrections/"
    rows = ""
    for c in sorted(log, key=lambda c: str(c.get("at") or ""), reverse=True)[:200]:
        t = parse_t(c.get("at"))
        sid = str(c.get("storyId") or "")
        link = f'<a href="/story/{E(sid)}/">{E(c.get("headline") or sid)}</a>' if sid and os.path.exists(os.path.join(ROOT, "story", sid, "index.html")) else E(c.get("headline") or "")
        rows += f"<tr><td>{E(uk_day(t)) if t else ''}</td><td>{link}</td><td>{E(c.get('text') or '')}</td></tr>"
    body = (f'<table class="log-table"><thead><tr><th>Date</th><th>Story</th><th>What we corrected</th></tr></thead><tbody>{rows}</tbody></table>' if rows
            else "<p>No corrections have been recorded since this log began on Friday 20 November 2026.</p>")
    return head("Corrections log · The Seax", "Every significant correction The Seax has made to its reporting, newest first.", url, "default") + f"""<main class="wrap prose">
<h1>Corrections log</h1>
<p class="standfirst">Significant corrections to stories on The Seax, newest first. The log began on 20 November 2026.</p>
{body}
<p>Spotted a mistake? Email {mlink("corrections", "Correction")} with a link to the page and what is wrong. Our <a href="/standards/">editorial standards</a> explain how we work.</p>
</main>
""" + foot() + "</body></html>\n"


def contact_page():
    """Contact The Seax (owner's choice, 12 Nov 2026): every address, the social channels and the newsletter in one place."""
    url = f"{SITE}/contact/"
    rows = [("news", "News tips and stories", "Something happening in your town, street or village? Tell us what, where and when, and send a photo if you have one."),
            ("sport", "Sport", "Results, match reports, club news and fixtures from every level of Essex sport."),
            ("events", "Events and what's on", "Festivals, shows, markets, fun runs and fireworks. Send the date, time, place, price and a link."),
            ("community", "Charities and community groups", "Appeals, fundraisers, volunteers wanted and good news from the groups that hold Essex together."),
            ("corrections", "Corrections", "Spotted a mistake? Send the link to the page and what is wrong. We aim to look at every request within 24 hours."),
            ("editor", "Complaints and removal requests", "If a story concerns you personally, or you want to make a complaint, write to the editorial team."),
            ("info", "Everything else", "Partnerships, newsrooms and community sites that want to be featured, or anything not listed above.")]
    cards = "".join(f'<li><b>{E(t)}</b><span>{mlink(k)}</span><small>{E(d)}</small></li>' for k, t, d in rows)
    social = []
    if CFG.get("facebookPage"):
        social.append(f'<li><b>Facebook</b><span><a href="{E(CFG["facebookPage"])}" rel="noopener">The Seax on Facebook</a></span><small>Morning Essex at 7.15am, the lunchtime top story, the commute at 5pm and News at 9.</small></li>')
    if CFG.get("whatsappChannel"):
        social.append(f'<li><b>WhatsApp</b><span><a href="{E(CFG["whatsappChannel"])}" rel="noopener">The Seax WhatsApp channel</a></span><small>The big Essex stories, straight to your phone.</small></li>')
    if CFG.get("xAccount"):
        social.append(f'<li><b>X</b><span><a href="{E(CFG["xAccount"])}" rel="noopener">@theseaxessex</a></span><small>Headlines through the day.</small></li>')
    if CFG.get("newsletterLink"):
        social.append(f'<li><b>{E(CFG.get("newsletterName") or "Newsletter")}</b><span><a href="{E(CFG["newsletterLink"])}" rel="noopener">Sign up free</a></span><small>The morning briefing in your inbox before 7.</small></li>')
    social.append('<li><b>RSS</b><span><a href="/feed.xml">theseax.com/feed.xml</a></span><small>Every story as it is published, for feed readers.</small></li>')
    return head("Contact The Seax · The Seax", "How to contact The Seax: news tips, sport, events, community news, corrections and complaints, plus our social channels.", url, "default") + f"""<main class="wrap prose">
<h1>Contact The Seax</h1>
<p class="standfirst">We want to hear from you. Pick the address that fits and it reaches the right desk.</p>
<ul class="contact-cards">{cards}</ul>
<h2>Follow The Seax</h2>
<ul class="contact-cards">{"".join(social)}</ul>
<h2>Good to know</h2>
<p>The Seax only publishes what we can check against an official source or a published report, so a tip may not appear straight away. We never publish anything about a person from a tip alone. For how we work and how we correct mistakes, see <a href="/about/">About The Seax</a>.</p>
</main>
{newsletter_box()}
{foot()}
</body></html>
"""

def about_page():
    mail = CFG["contactEmail"]
    url = f"{SITE}/about/"
    return head("About The Seax · The Seax", "How The Seax works, who it is for, how to contact us and how we correct mistakes.", url, "default") + f"""<main class="wrap prose">
<h1>About The Seax</h1>
<p class="standfirst">The Seax is a free, independent website for the people of Essex: the county's news, sport, weather, public services, community life and what's on in one place, updated through the day, plus our own investigations and data journalism.</p>

<h2>How The Seax works</h2>
<p>We watch more than 780 sources across Essex and beyond, day and night: Essex Police, the fire and ambulance services, councils, the NHS, courts, the coroner, regulators, charities, clubs and venues, along with local radio, independent and hyperlocal newsrooms, and national and specialist outlets when they report on Essex.</p>
<p>The Seax is produced with the help of AI. Automated research tools gather the latest reports through the day, and AI writes our headlines, summaries and stories in our own words, following our editorial rules. We go to the official source wherever there is one, such as a police statement, a council paper or a court result, and add background so a story makes sense on its own. Every story names its main source and links to it. When a story draws on another newsroom's own reporting, we aim to credit it.</p>
<p>Stories change as the facts do. When we update one, the page says when it was updated and when it was first published.</p>
<p>We do not copy articles, take photographs from other publishers, or publish anything that is not reported by a named source or set out in a public document.</p>
<h3 id="pictures">Our pictures</h3>
<p>We use pictures released by police, councils and other organisations, photographs shared under open licences, our own photographs and our own maps and graphics. Some are library pictures or illustrations, and some illustrations are made with AI.</p>
<h2 id="our-journalism">Our own journalism</h2>
<p>As well as bringing Essex's news together, The Seax does its own reporting. You can spot it by the gold banner on the story.</p>
<ul>
<li><b>Seax Investigates</b> is our original reporting. We go to the primary source, such as a published independent review, an official register or a government list, and report what it means for Essex, often before anyone else has.</li>
<li><b>Seax Analysis</b> is our data journalism. We take official figures and work them out for Essex and its towns and neighbourhoods, with our own charts, maps and look-up tools.</li>
<li><b>Exclusive</b>: a red Exclusive tag means The Seax was first to report the story.</li>
<li><b>The Weekend</b> is our home for longer reads and analysis to take your time over, at the top of the front page every weekend.</li>
</ul>
<h3 id="look-up">Look up your area</h3>
<p>Several of our analysis pieces let you check your own street, school or neighbourhood:</p>
<ul>
<li><a href="/story/essex-recorded-crime-september-2026-police-data/">Neighbourhood crime</a></li>
<li><a href="/story/essex-house-prices-september-2026-maldon-tendring/">House prices</a></li>
<li><a href="/story/essex-gcse-results-2026-every-school-analysis/">GCSE results for every school</a></li>
<li><a href="/story/essex-food-hygiene-ratings-takeaways-november-2026/">Food hygiene ratings</a></li>
<li><a href="/story/essex-road-deaths-2025-highest-since-2016-analysis/">Road casualties</a></li>
<li><a href="/story/essex-long-term-empty-homes-october-2026-analysis/">Empty homes</a></li>
<li><a href="/story/essex-recycling-rates-fly-tipping-council-areas-analysis-2026/">Recycling and fly-tipping</a></li>
<li><a href="/story/essex-street-names-chase-christmas-analysis-2026/">Street names</a></li>
</ul>
<p>Every piece of our own reporting names and links the documents and data it is based on, so you can check it yourself. All of it is collected on the <a href="/investigates/">Seax Investigates</a> page.</p>

<h3 id="triple-check">How we check our own reporting</h3>
<p>When a story is ours alone, no other outlet's report backs it up, so before anything we originate is published it has to pass three checks:</p>
<ol>
<li><b>Figures:</b> every number in the headline, summary and story is worked out again from the original source data.</li>
<li><b>Independent check:</b> the key facts are confirmed a second way, from the official document itself, another dataset or a separate recount, and every name, place and label is checked against how the source writes it.</li>
<li><b>Read-back:</b> the finished story is read as a reader would read it, to make sure the headline is exactly true, nothing overstates the evidence and the caveats a fair reader needs are there.</li>
</ol>
<p>If any check fails, the story is held back until it is fixed. If a single word changes afterwards, all three checks are done again. Our own reporting is researched and written with the help of AI, working only from public documents and data, and is chosen and directed by our editor.</p>

<h3 id="council-watch">Council Watch</h3>
<p><a href="/council-watch/">Council Watch</a> is also The Seax's own reporting. We read the public meeting papers of Essex's councils (agendas, reports, decisions and minutes), politely and within each website's published rules, and go through recordings of meetings that councils put online. We then write short stories about the decisions that matter to residents. Each one links to the council documents or recording it is based on, passes the same three checks, and is written with the help of AI from that material only.</p>
<p>Know something we should look into? Email {mlink("news", "Story idea")}. We never publish anything about a person from a tip alone.</p>

<h2 id="on-the-site">What you will find on The Seax</h2>
<ul>
<li><b>News</b> from across the county, with a live Latest ticker, and <b>My Essex</b> to show just your area, from Harlow to Harwich and Saffron Walden to Southend.</li>
<li><b>Sport</b>: fixtures, results, tables, match previews and reports for Essex clubs, from Colchester United and Southend United to non-league, cricket and more.</li>
<li><b>Public Services</b>: straight from Essex Police, Essex County Fire and Rescue, the ambulance service, the courts, the NHS and every council.</li>
<li><b>Community</b>: charities, appeals, volunteering and local groups.</li>
<li><b>Weather</b> from the Met Office, with warnings when they are in force, and live <b>Webcams</b> from the Essex coast and the Thames.</li>
<li><b><a href="/whats-on/">What's On</a></b>, <b>Culture</b> (panto, theatre, exhibitions and screenings) and <b>Deals and freebies</b>.</li>
<li><b>Town and topic pages</b>: all our <a href="/news/">news by area</a>, by subject and by running story, such as the Lower Thames Crossing or Southend Airport.</li>
<li><b>Vital Info</b>: numbers, travel and services worth bookmarking, and <b>Essex History</b>: on this day in the county, all month.</li>
</ul>

<h2 id="follow">Listen, read and follow</h2>
<ul>
<li><b>Listen:</b> a two-minute spoken Essex news bulletin, updated four times a day, from the Listen button at the top of the front page. It is read by a computer-generated voice. It is also available as a <a href="/podcast.xml">podcast feed</a> and on Amazon Alexa (see below).</li>
<li><b>Essex at 7:</b> our free <a href="/briefing/">morning briefing</a> email, with the lead, the stories that matter, weather, travel and last night's results, in your inbox before 7am.</li>
<li><b>Social:</b> follow The Seax on {('<a href="' + E(CFG["facebookPage"]) + '">Facebook</a>, ') if CFG.get("facebookPage") else ''}{('<a href="' + E(CFG["xAccount"]) + '">X</a> ') if CFG.get("xAccount") else ''}{('and our <a href="' + E(CFG["whatsappChannel"]) + '">WhatsApp channel</a>') if CFG.get("whatsappChannel") else ''}. We also share stories in Essex community Facebook groups, as The Seax, where the group allows it.</li>
<li><b>Google:</b> <a href="https://www.google.com/preferences/source?q=theseax.com" rel="noopener">add The Seax as a preferred source</a> and Google will show you more of our stories in its Top Stories.</li>
<li><b>Feeds:</b> every story as it is published, in our <a href="/feed.xml">RSS feed</a>.</li>
</ul>

<h2 id="funding">Sponsored features</h2>
<p>The Seax is free to read, with no paywall and no pop-up adverts. From time to time we run a paid feature. It is always labelled Sponsored, so you can tell it apart from our news. To ask about one, email {mlink("info", "Sponsored feature")}.</p>

<h2>Our editorial rules</h2>
<ul>
<li>Facts only as the source states them. No invented quotes, figures, scores or details.</li>
<li>Crime and court reporting is limited to what police and courts have said. People who have been arrested or charged are presumed innocent, and we do not report anything that could prejudice a trial.</li>
<li>We never name victims of sexual offences.</li>
<li>We do not report suicide or self-harm.</li>
<li>We report inquests only where there is a clear public interest, from the Essex Coroner's published court list and official or established sources. We never speculate about how someone died.</li>
<li>We do not name children in crime or inquest stories unless an official body has named them, for example in a missing person appeal.</li>
<li>We never identify a survivor of abuse. Stories about abuse carry a warning at the top and support lines at the end.</li>
<li>Every party and every MP is treated the same way, and where a story makes a serious claim about a person or organisation we include their published response where there is one.</li>
</ul>
<p>Our full <a href="/standards/">editorial standards</a> and public <a href="/corrections/">corrections log</a> are on their own pages.</p>

<h2 id="corrections">Corrections and complaints</h2>
<p>We work hard to be accurate, but if we get something wrong we want to put it right quickly. Email {mlink("corrections", "Correction")} with a link to the page and what is wrong. We aim to review every correction request within 24 hours and will correct, clarify or remove content where it is inaccurate, unfair or should not have been published. Significant corrections are noted on the page.</p>
<p>If a story concerns you personally and you would like it reviewed or removed, or you want to make a complaint, email {mlink("editor", "Complaint")}.</p>

<h2 id="contact">Contact The Seax</h2>
<p>We would love to hear from you. Pick the address that fits and it will reach the right desk:</p>
<ul class="contacts">
<li><b>News tips and stories:</b> {mlink("news")}</li>
<li><b>Sport, results and club news:</b> {mlink("sport")}</li>
<li><b>Events and what's on:</b> {mlink("events")} (send the date, time, place, price and a link)</li>
<li><b>Charities, appeals and community groups:</b> {mlink("community")}</li>
<li><b>Corrections:</b> {mlink("corrections")}</li>
<li><b>Complaints and removal requests:</b> {mlink("editor")}</li>
<li><b>Everything else, including partnerships:</b> {mlink("info")}</li>
</ul>
<p>If you run an Essex newsroom, magazine or community site and would like to be featured, or would prefer we did not summarise your work, please get in touch and we will respond promptly.</p>

<h2 id="alexa">The Seax on Alexa: terms of use</h2>
<p>The Seax has two skills for Amazon Alexa: Essex News, which plays our latest Essex news bulletin as part of your Flash Briefing, and Essex News from The Seax, which plays it when you say "Alexa, open Essex News". By enabling either skill you agree to these terms.</p>
<ul>
<li><b>What it is:</b> a free, spoken summary of stories already published on theseax.com, updated four times a day. It is read by a computer-generated voice. For the full stories and sources, visit theseax.com.</li>
<li><b>Accuracy:</b> we work hard to get things right, but the bulletin is provided as it is, for general information, and is not professional, legal, medical or financial advice. If you spot a mistake, email <a href="mailto:corrections@theseax.com">corrections@theseax.com</a>.</li>
<li><b>Your data:</b> the skill does not ask for, collect or store any personal information, and has no account linking or purchases. Your voice requests are handled by Amazon under Amazon's own privacy notice.</li>
<li><b>Use of the content:</b> the bulletin is for personal, non-commercial listening. Please do not rebroadcast, resell or republish it without our permission.</li>
<li><b>Availability:</b> we may change, pause or withdraw the skill or a bulletin at any time.</li>
<li><b>Amazon:</b> Amazon, Alexa and all related marks are trademarks of Amazon.com, Inc. or its affiliates. The Seax is independent and is not endorsed by Amazon.</li>
<li><b>Law and contact:</b> these terms are governed by the law of England and Wales. Questions: <a href="mailto:info@theseax.com">info@theseax.com</a>.</li>
</ul>

<h2 id="privacy">Privacy</h2>
<p>The Seax does not use advertising cookies or track you across other websites. {"We count visits with GoatCounter, a privacy-friendly service that uses no cookies and collects no personal data." if CFG.get("goatcounter") else "We may count visits with a privacy-friendly service that uses no cookies and collects no personal data."} Our free morning newsletter is delivered by follow.it; if you sign up, your email address is used only to send it, and every email includes an unsubscribe link.</p>

<h2 id="launch">Our launch</h2>
<p>The Seax went live at 7am on Monday 9 November 2026: a free website that brings Essex's news, sport, council decisions, community life and what's on together in one place, from Harlow to Harwich and Saffron Walden to Southend.</p>
<p><a href="/story/the-seax-launches/">Read our launch story: A new way to see Essex</a></p>

<h2>Who publishes The Seax</h2>
<p>The Seax is published by The Seax, an independent Essex news site that is not part of any newspaper group, political party, council or company. You can reach the publisher at {mlink("info", "The Seax")}, the newsroom at {mlink("news", "The Seax")}, and send corrections and complaints to {mlink("corrections", "Correction")}. Our <a href="/standards/">editorial standards</a> and <a href="/corrections/">corrections log</a> are public.</p>

<h2>Why "The Seax"?</h2>
<p>The seax is the short sword of the Saxons, and three seaxes appear on the arms of Essex: gules, three seaxes fesswise in pale argent, pommels and hilts or. Our badge follows that blazon.</p>
{photo_credits()}
</main>
{newsletter_box()}
{foot()}
</body></html>
"""

# ---------- briefing ----------
def briefing(ed, when):
    day = when.astimezone(UK).date()
    stories = {s["id"]: s for s in ed.get("stories", []) if isinstance(s, dict) and s.get("id")}
    lead = stories.get((ed.get("lead") or {}).get("id"))
    picked = [lead] if lead else []
    for fid in ed.get("front", []) or []:
        if fid in stories and stories[fid] not in picked:
            picked.append(stories[fid])
    cutoff = when - timedelta(hours=30)
    rest = sorted([s for s in stories.values() if s not in picked and (parse_t(s.get("time")) or when) >= cutoff],
                  key=lambda s: (-(s.get("weight") or 0), -(parse_t(s.get("time")) or when).timestamp()))
    picked += rest[: max(0, 8 - len(picked))]
    picked = [p for p in picked if p]
    w = ed.get("weather") or {}
    today = next((d for d in (w.get("days") or []) if d.get("date") == day.isoformat()), None)
    travel = [t for t in (ed.get("travel") or []) if t.get("level") in ("red", "amber")][:4]
    res = []
    for r in (ed.get("sport") or {}).get("results", []) or []:
        rt = parse_t(r.get("date"))
        if rt and rt >= when - timedelta(hours=40) and r.get("hs") is not None and r.get("as") is not None:
            res.append(r)
    res.sort(key=lambda r: r.get("date") or "", reverse=True)
    whats = []
    for ev in (ed.get("events") or []) + (ed.get("culture") or []):
        s, e = parse_t(ev.get("start")), parse_t(ev.get("end"))
        if not s:
            continue
        sd, ed_ = s.astimezone(UK).date(), (e.astimezone(UK).date() if e else s.astimezone(UK).date())
        if sd == day or (e and sd <= day <= ed_ and (ed_ - sd).days <= 3):
            whats.append(ev)
    whats = whats[:5]
    cw = sorted([c for c in (ed.get("councilwatch") or []) if isinstance(c, dict) and c.get("id") and c.get("headline")
                 and (parse_t(c.get("time")) or when - timedelta(days=9)) >= when - timedelta(hours=40)],
                key=lambda c: (-(c.get("weight") or 0), c.get("time") or ""))[:3]
    return {"date": day.isoformat(), "label": uk_day(when), "lead": lead, "stories": picked, "weather": today,
            "warnings": w.get("warnings") or [], "travel": travel, "results": res[:8], "whats": whats, "council": cw}

def briefing_html_inner(b, email=False):
    """The briefing body. email=True gives inline-styled markup for RSS-to-email."""
    S = (lambda css: f' style="{css}"') if email else (lambda css: "")
    out = []
    if b["weather"] or b["warnings"]:
        wx = b["weather"]
        line = f"{E(wx.get('desc', ''))}, high {E(wx.get('hi'))}°C, low {E(wx.get('lo'))}°C" if wx else ""
        if wx and wx.get("rain") is not None:
            line += f", {E(wx.get('rain'))}% chance of rain"
        out.append(f'<h2{S("font:700 18px Arial,sans-serif;margin:22px 0 6px")}>Weather</h2><p{S("margin:0 0 6px")}>{line}.</p>' if line else "")
        for wn in b["warnings"][:3]:
            out.append(f'<p{S("margin:0 0 6px;color:#960a21;font-weight:bold")}>⚠ {E(wn)}</p>')
    if b["stories"]:
        out.append(f'<h2{S("font:700 18px Arial,sans-serif;margin:22px 0 6px")}>The stories that matter</h2>')
        for i, s in enumerate(b["stories"]):
            u = f"{SITE}/story/{s['id']}/"
            big = i == 0
            out.append(
                f'<div class="bs{" lead" if big else ""}"{S("margin:0 0 14px")}><a href="{u}"{S("color:#15161b;text-decoration:none;font:" + ("800 22px" if big else "700 17px") + " Arial,sans-serif")}>{E(s["headline"])}</a>'
                f'<p{S("margin:4px 0 0;color:#3a3a40")}>{E(s.get("place") or "Essex")} · {E(trunc(s.get("summary"), 220))}</p></div>')
    if b.get("council"):
        out.append(f'<h2{S("font:700 18px Arial,sans-serif;margin:22px 0 6px")}>From Council Watch</h2>')
        for c in b["council"]:
            out.append(f'<div class="bs"{S("margin:0 0 12px")}><a href="{SITE}/story/{E(c["id"])}/"{S("color:#15161b;text-decoration:none;font:700 17px Arial,sans-serif")}>{E(c["headline"])}</a>'
                       f'<p{S("margin:4px 0 0;color:#3a3a40")}>{E(c.get("councilName") or "")} · {E(trunc(c.get("summary"), 200))}</p></div>')
    if b["travel"]:
        out.append(f'<h2{S("font:700 18px Arial,sans-serif;margin:22px 0 6px")}>Travel</h2><ul>' + "".join(
            f'<li><a href="{E(safe_url(t.get("url")) or SITE + "/")}">{E(t.get("text"))}</a></li>' for t in b["travel"]) + "</ul>")
    if b["results"]:
        out.append(f'<h2{S("font:700 18px Arial,sans-serif;margin:22px 0 6px")}>Results</h2><ul>' + "".join(
            f'<li>{E(r.get("home"))} {E(r.get("hs"))}-{E(r.get("as"))} {E(r.get("away"))} <span{S("color:#6d675c")}>({E(r.get("comp"))})</span></li>' for r in b["results"]) + "</ul>")
    if b["whats"]:
        out.append(f'<h2{S("font:700 18px Arial,sans-serif;margin:22px 0 6px")}>On today</h2><ul>' + "".join(
            f'<li><a href="{E(safe_url(ev.get("url")) or SITE + "/#whatson")}">{E(ev.get("title"))}</a>, {E(ev.get("where") or ev.get("venue") or "")}{(" · " + E(ev.get("price"))) if ev.get("price") else ""}</li>' for ev in b["whats"]) + "</ul>")
    out.append(f'<p{S("margin:22px 0 0;color:#6d675c;font-size:13px")}>Every story links to the original reporting. More all day at <a href="{SITE}/">theseax.com</a>.</p>')
    return "\n".join(x for x in out if x)

def whatsapp_text(b):
    lines = [f"*Essex at 7* · {b['label']}", ""]
    for s in b["stories"][:6]:
        lines.append(f"• {s['headline']}\n{SITE}/story/{s['id']}/")
    if b["weather"]:
        wx = b["weather"]
        lines += ["", f"Weather: {wx.get('desc', '')}, high {wx.get('hi')}°C"]
    for t in b["travel"][:2]:
        lines.append(f"Travel: {t.get('text')}")
    lines += ["", f"More: {SITE}/"]
    return "\n".join(lines)

def briefing_page(b):
    url = f"{SITE}/briefing/{b['date']}/"
    lead = b["lead"] or (b["stories"][0] if b["stories"] else None)
    title = f"Essex at 7, {b['label']}" + (f": {lead['headline']}" if lead else "")
    desc = "The Seax morning briefing: the Essex stories that matter, weather, travel and results."
    wa = whatsapp_text(b)
    return head(f"{trunc(title, 120)} · The Seax", desc, url, "briefing") + f"""<main class="wrap prose briefing">
<div class="kick" style="--c:#c8102e"><span>Morning briefing</span><span>{E(b['label'])}</span></div>
<h1>Essex at 7</h1>
<p class="standfirst">Good morning. Here is what matters in Essex today.</p>
{share_bar(url, 'Essex at 7, ' + b['label'])}
{briefing_html_inner(b)}
<details class="wa-copy"><summary>Copy this briefing for WhatsApp</summary><textarea readonly rows="14">{E(wa)}</textarea></details>
</main>
{newsletter_box()}
{foot()}{SHARE_JS}
</body></html>
"""

def rss(title, link, desc, self_url, items):
    out = [f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:content="http://purl.org/rss/1.0/modules/content/">
<channel>
<title>{E(title)}</title>
<link>{E(link)}</link>
<description>{E(desc)}</description>
<language>en-gb</language>
<lastBuildDate>{format_datetime(NOW)}</lastBuildDate>
<atom:link href="{E(self_url)}" rel="self" type="application/rss+xml"/>
<atom:link href="https://pubsubhubbub.appspot.com/" rel="hub"/>
<image><url>{SITE}/icons/icon-192.png</url><title>{E(title)}</title><link>{E(link)}</link></image>"""]
    for it in items:
        out.append("<item>" + "".join([
            f"<title>{E(it['title'])}</title>", f"<link>{E(it['link'])}</link>",
            f'<guid isPermaLink="true">{E(it["link"])}</guid>',
            f"<pubDate>{format_datetime(it['date'])}</pubDate>" if it.get("date") else "",
            f"<category>{E(it['cat'])}</category>" if it.get("cat") else "",
            f"<description>{E(it['desc'])}</description>",
            f"<content:encoded><![CDATA[{it['html'].replace(']]>', ']]&gt;')}]]></content:encoded>" if it.get("html") else "",
        ]) + "</item>")
    out.append("</channel>\n</rss>\n")
    return "\n".join(out)

# ---------- front page sections as plain HTML (27 Nov 2026) ----------
# Sport, Public Services, Council Watch, Community, Weather, What's On and Culture are drawn by the page's script, so
# search engines' first pass and AI crawlers that do not run scripts saw empty boxes. static_sections writes the same
# facts into each box as plain links and text. The page's script replaces every one of them on load (each box is set
# with innerHTML), so readers see no change. Any box that fails to build is simply left as it was.
def _static_fill(page, box_id, inner):
    mark = f"<!--seax-s:{box_id}-->"; end = f"<!--/seax-s:{box_id}-->"
    rx = re.compile(r'(<(?:div|ul|ol|article)\b[^>]*\bid="' + re.escape(box_id) + r'"[^>]*>)(?:' + re.escape(mark) + r'.*?' + re.escape(end) + r')?', re.S)
    return rx.sub(lambda m: m.group(1) + mark + inner + end, page, count=1)

def static_sections(page, ed):
    def card(it):
        t = parse_t(it.get("updated") or it.get("time"))
        return (f'<a class="card" href="/story/{E(it["id"])}/{E(link_query(it))}"><div class="body"><div class="meta"><span class="place">{E(it.get("place") or "Essex")}</span>'
                + (f' <span class="when">{E(uk_long(t))}</span>' if t else "") + f'</div><h3>{E(it["headline"])}</h3><p>{E(it.get("summary") or "")}</p></div></a>')
    def ok(x):
        return isinstance(x, dict) and slug_ok(x.get("id")) and x.get("headline")
    def newest(items, n):
        items = [x for x in (items or []) if ok(x)]
        far = datetime(1970, 1, 1, tzinfo=timezone.utc)
        return sorted(items, key=lambda x: parse_t(x.get("updated") or x.get("time")) or far, reverse=True)[:n]
    def ext(u, text):
        return f'<a href="{E(u)}" target="_blank" rel="noopener">{E(text)}</a>' if safe_url(u) else E(text)
    boxes = {}
    try:
        sp = ed.get("sport") or {}
        boxes["sportStories"] = "".join(card(x) for x in newest(sp.get("stories"), 6))
        rows = []
        for m in sorted(sp.get("results") or [], key=lambda r: str((r or {}).get("date") or ""), reverse=True)[:45]:
            if not (isinstance(m, dict) and m.get("home") and m.get("away")):
                continue
            line = f'{m["home"]} {m.get("hs", "")}-{m.get("as", "")} {m["away"]}'
            d = parse_t(m.get("date"))
            rows.append(f'<p><b>{ext(m.get("url"), line)}</b> ({E(m.get("comp") or "")}{", " + E(uk_day(d)) if d else ""}). {E(m.get("note") or "")}</p>')
        boxes["scores"] = "".join(rows)
        fx = [(parse_t(f.get("date")), f) for f in (sp.get("fixtures") or []) if isinstance(f, dict) and f.get("title")]
        fx = sorted([(d, f) for d, f in fx if d and d >= NOW - timedelta(hours=3)], key=lambda p: p[0])[:12]
        boxes["fixtures"] = "".join(f'<p><b>{ext(f.get("url"), f["title"])}</b>: {E(f.get("comp") or "")}, {E(uk_long(d))}{", " + E(f["where"]) if f.get("where") else ""}</p>' for d, f in fx)
    except Exception:
        pass
    try:
        boxes["deskFeed"] = "".join(f'<a class="drow" href="/story/{E(x["id"])}/{E(link_query(x))}"><b>{E(x["headline"])}</b> <span>{E(x.get("org") or "")}</span></a>'
                                    for x in newest(ed.get("official"), 10))
        boxes["incidents"] = "".join(f'<li>{ext(i.get("url"), i.get("title") or "")}<span>{E(i.get("place") or "")}'
                                     f'{" · " + E(uk_long(parse_t(i.get("time")))) if parse_t(i.get("time")) else ""}</span></li>'
                                     for i in (ed.get("incidents") or [])[:7] if isinstance(i, dict) and i.get("title"))
        hs = [(parse_t(h.get("date")), h) for h in (ed.get("hearings") or []) if isinstance(h, dict) and h.get("title")]
        hs = sorted([(d, h) for d, h in hs if d and d >= NOW - timedelta(hours=12)], key=lambda p: p[0])[:8]
        boxes["hearings"] = "".join(f'<li>{ext(h.get("url"), h["title"])}<span>{E(uk_long(d))}{" · " + E(h["court"]) if h.get("court") else ""}</span></li>' for d, h in hs)
    except Exception:
        pass
    try:
        boxes["cwCards"] = "".join(card(x) for x in newest(ed.get("councilwatch"), 4))
        boxes["commGrid"] = "".join(card(x) for x in newest(ed.get("community"), 4))
    except Exception:
        pass
    try:
        w = ed.get("weather") or {}
        now = w.get("now") or {}
        if now.get("temp") is not None:
            boxes["wxNow"] = (f'<p><b>{E(w.get("place") or "Chelmsford")} now</b>: {E(now.get("temp"))}°C, {E(now.get("desc") or "")}'
                              + (f', feels like {E(now.get("feels"))}°C' if now.get("feels") is not None else "")
                              + (f'. {E(now.get("wind"))}' if now.get("wind") else "") + '.</p>')
        days = []
        for d in (w.get("days") or [])[:5]:
            dt = parse_t(str(d.get("date")) + "T12:00:00Z") if isinstance(d, dict) and d.get("date") else None
            if dt:
                days.append(f'<p><b>{E(uk_day(dt))}</b>: {E(d.get("desc") or "")}, high {E(d.get("hi"))}°C, low {E(d.get("lo"))}°C'
                            + (f', {E(d.get("rain"))}% chance of rain' if d.get("rain") is not None else "") + '.</p>')
        boxes["wxDays"] = "".join(days)
    except Exception:
        pass
    try:
        def listing(e, place_key):
            bits = [e.get(place_key) or e.get("where"), e.get("where") if e.get(place_key) and e.get("where") != e.get(place_key) else None, e.get("time"), e.get("price")]
            return (f'<p><b>{ext(e.get("url"), e["title"])}</b>' + "".join(", " + E(b) for b in bits if b)
                    + (f'. {E(e["blurb"])}' if e.get("blurb") else "") + '</p>')
        ev = [(parse_t(e.get("start")), e) for e in (ed.get("events") or []) if isinstance(e, dict) and e.get("title")]
        ev = sorted([(d, e) for d, e in ev if d and (parse_t(e.get("end")) or d) >= NOW - timedelta(hours=6)], key=lambda p: p[0])[:8]
        boxes["events"] = "".join(listing(e, "where") for _, e in ev)
        cu = [e for e in (ed.get("culture") or []) if isinstance(e, dict) and e.get("title") and (not parse_t(e.get("end")) or parse_t(e.get("end")) >= NOW)][:9]
        boxes["culture-grid"] = "".join(listing(e, "venue") for e in cu)
    except Exception:
        pass
    for box_id, inner in boxes.items():
        if inner:
            try:
                page = _static_fill(page, box_id, inner)
            except Exception:
                pass
    return page

# ---------- index.html config block ----------
def patch_index(latest_briefing, ed=None):
    p = os.path.join(ROOT, "index.html")
    s = open(p, encoding="utf-8").read()
    conf = {k: CFG.get(k, "") for k in ("site", "contactEmail", "goatcounter", "newsletterForm", "newsletterField", "newsletterLink", "newsletterName", "whatsappChannel", "facebookPage")}
    conf["latestBriefing"] = latest_briefing or ""
    block = "<!--seax-config--><script>window.SEAX_CONFIG = " + json.dumps(conf, ensure_ascii=False) + ";</script>"
    if conf["goatcounter"]:
        block += analytics()
    block += "<!--/seax-config-->"
    new = re.sub(r"<!--seax-config-->.*?<!--/seax-config-->", lambda m: block, s, count=1, flags=re.S)
    # the latest headlines as plain links inside the news grid, so search engines, social previews and
    # AI crawlers that do not run the page's script still find every story. The page replaces them on load.
    if ed is not None:
        cards = []
        for it in [x for x in (ed.get("stories") or []) if isinstance(x, dict) and x.get("id") and x.get("headline")][:40]:
            cards.append(f'<a class="card" href="/story/{E(it["id"])}/{E(link_query(it))}"><div class="body"><div class="meta"><span class="place">{E(it.get("place") or "Essex")}</span>'
                         f'{(" <span class=\"when\">" + E(uk_long(parse_t(it.get("time")))) + "</span>") if parse_t(it.get("time")) else ""}</div>'
                         f'<h3>{E(it["headline"])}</h3><p>{E(it.get("summary") or "")}</p></div></a>')
        static = "<!--seax-static-->" + "".join(cards) + "<!--/seax-static-->"
        new = re.sub(r"<!--seax-static-->.*?<!--/seax-static-->", lambda m: static, new, count=1, flags=re.S)
        try:
            new = static_sections(new, ed)
        except Exception:
            pass
        # the front page's top stories as a schema.org ItemList (27 Nov 2026), so search engines and AI assistants can
        # read the running order without parsing the page
        try:
            top = [x for x in (ed.get("stories") or []) if isinstance(x, dict) and slug_ok(x.get("id")) and x.get("headline")][:12]
            il = {"@context": "https://schema.org", "@type": "ItemList", "name": "Latest Essex news from The Seax",
                  "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f"{SITE}/story/{x['id']}/", "name": x["headline"]} for i, x in enumerate(top)]}
            blk = ('<!--seax-itemlist--><script type="application/ld+json">' + json.dumps(il, ensure_ascii=False).replace("</", "<\\/")
                   + "</script><!--/seax-itemlist-->")
            if "<!--seax-itemlist-->" in new:
                new = re.sub(r"<!--seax-itemlist-->.*?<!--/seax-itemlist-->", lambda m: blk, new, count=1, flags=re.S)
            elif top:
                new = new.replace("</head>", blk + "\n</head>", 1)
        except Exception:
            pass
        # "Only on The Seax" (20 Nov 2026): the newest pieces of our own reporting (Council Watch, and stories the
        # desks mark "original": true: data desk analysis, FOI disclosures, weekly pieces), as plain links above News
        own = [("Council Watch", x) for x in (ed.get("councilwatch") or []) if isinstance(x, dict) and x.get("id") and x.get("headline")]
        own += [("Essex Numbers" if x.get("original") == "data" else "The Seax", x) for x in (ed.get("stories") or []) if isinstance(x, dict) and x.get("original") and x.get("id")]
        # The Weekend (owner's section, 21 Nov 2026, data/weekend.json): its feature story is already big on the
        # front page while the section is up, so it is not repeated in this row
        try:
            wk = json.load(open(os.path.join(ROOT, "data", "weekend.json"), encoding="utf-8"))
            wf, wt = parse_t(wk.get("from")), parse_t(wk.get("until"))
            wk_id = (wk.get("feature") or {}).get("id") if (wf and wt and wf <= NOW < wt) else None
        except Exception:
            wk_id = None
        if wk_id:
            own = [kx for kx in own if kx[1].get("id") != wk_id]
        own.sort(key=lambda kx: str(kx[1].get("updated") or kx[1].get("time") or ""), reverse=True)
        seen_src, pick = set(), []
        for k, x in own:   # one per council or desk, so the row is not three stories from one place
            key = x.get("councilName") or k
            if key not in seen_src:
                seen_src.add(key); pick.append((k, x))
        own = (pick + [o for o in own if o not in pick])[:3]
        only = ""
        # owner, 8 Dec 2026 18:00: "Let's remove Only on The Seax section" (set back to True to restore)
        ONLY_ROW = False
        if ONLY_ROW and len(own) >= 3:
            oc = "".join(f'<a class="card" href="/story/{E(x["id"])}/{E(link_query(x))}"><div class="body"><div class="meta"><span class="place">{E(k)}</span> '
                         f'<span class="when">{E(x.get("councilName") or x.get("place") or "Essex")}</span></div>'
                         f'<h3>{E(x["headline"])}</h3><p>{E(trunc(str(x.get("summary") or ""), 170))}</p></div></a>' for k, x in own)
            only = ('<style>@media(max-width:700px){#onlyseax .tools{display:none}}</style><section class="block" id="onlyseax"><div class="wrap"><div class="bh"><h2>Only on The Seax<small>Our own reporting from council papers and official data</small></h2>'
                    '<div class="tools"><a href="/investigates/">Seax Investigates →</a> <a href="/council-watch/">All Council Watch →</a></div></div><div class="grid news-grid">' + oc + '</div></div></section>\n')
        block2 = "<!--seax-only-->" + only + "<!--/seax-only-->"
        # owner's choice (20 Nov 2026): the row sits BELOW News, so it is placed just before the section after News
        new = re.sub(r"<!--seax-only-->.*?<!--/seax-only-->\n?", "", new, count=1, flags=re.S)
        m_news = new.find('<section class="block" id="news">')
        m_next = new.find('<section class="block', m_news + 10) if m_news >= 0 else -1
        if m_next >= 0:
            new = new[:m_next] + block2 + "\n" + new[m_next:]
    # the top picture is fetched straight away (22 Nov 2026): the page only learns which picture leads after loading the
    # edition, so name it here for the browser. The pinned special's picture while it is pinned, else the lead's own
    # (owner-supplied) picture; other leads (maps, library art) need no early fetch.
    lcp = ""
    try:
        pin = json.load(open(os.path.join(ROOT, "data", "pinned.json"), encoding="utf-8"))
        pf, pu = parse_t(pin.get("from")), parse_t(pin.get("until"))
        if pin.get("image") and pin.get("style") != "notice" and pf and pu and pf <= NOW < pu:
            lcp = str(pin["image"])
    except Exception:
        pass
    if not lcp and ed is not None:
        lid = (ed.get("lead") or {}).get("id")
        lit = next((x for x in (ed.get("stories") or []) if isinstance(x, dict) and x.get("id") == lid), None)
        pp = portrait_of(lit) if lit else None
        if pp and pp.get("wide"):
            lcp = str(pp["wide"]) + "?v=1"
    lcp_tag = f'<link rel="preload" as="image" href="{E(lcp)}" fetchpriority="high">' if lcp.startswith("/img/") else ""
    # the lead story itself as plain HTML (27 Nov 2026): the lead used to appear only once the page's script had run, which
    # on a phone delayed the biggest thing on the page by about two seconds. Written here with the same markup the script
    # draws, for a lead the desks have set with its own wide picture; the script then replaces it with the full version.
    # Any other lead (maps, library art, an older lead) is left for the script alone, as before.
    lead_html = ""
    try:
        L = (ed or {}).get("lead") or {}
        lit = next((x for x in ((ed or {}).get("stories") or []) if isinstance(x, dict) and x.get("id") == L.get("id")), None) if L.get("id") else None
        pp = portrait_of(lit) if lit else None
        if lit and slug_ok(lit.get("id")):   # 29 Nov 2026: every desk-set lead gets its text; the picture only when it has its own wide photo
            ts = max([d for d in (parse_t(lit.get("time")), parse_t(lit.get("updated"))) if d] or [NOW - timedelta(days=9)])
            ou = parse_t(L.get("ownerUntil"))
            if NOW - ts < timedelta(hours=30) or (ou and NOW < ou):
                col = ICON_COLOUR.get(icon_of(lit, "news"), "#3a3f4b")
                href = f'/story/{E(lit["id"])}/{E(link_query(lit))}'
                kick = ('<i class="hotdot"></i>Exclusive' if lit.get("exclusive") else '<i class="hotdot"></i>Breaking' if lit.get("breaking")
                        else '<i class="hotdot"></i>Developing' if lit.get("developing") else E(lit.get("tag") or "Top story"))
                pts = [x for x in (lit.get("points") or []) if x][:3]
                lead_html = (f'<div class="lp-text" style="--c:{E(col)}"><span class="lp-kick">{kick}<em>{E(lit.get("place") or "Essex")}</em></span>'
                             f'<h2><a href="{href}">{E(lit["headline"])}</a></h2>'
                             + ("" if lit.get("leadBare") else f'<p class="lp-stand">{E(lit.get("summary") or "")}</p>')
                             + (('<ul class="lp-pts">' + "".join(f"<li>{E(x)}</li>" for x in pts) + "</ul>") if pts else "")
                             + f'<div class="lp-meta"><a class="lp-read" href="{href}">Read the story</a></div></div>'
                             + (f'<a class="lp-map" data-static="{E(lit["id"])}" href="{href}" style="--c:{E(col)}" aria-label="Photo: {E(lit["headline"])}">'
                                f'<svg class="emap wxart townphoto" width="100%" height="100%" role="img" aria-label="{E(pp.get("label") or "File photo")} of {E(pp.get("name") or "")}" style="background:#222">'
                                f'<image href="{E(pp["wide"])}?v=1" x="0" y="0" width="100%" height="100%" preserveAspectRatio="xMidYMid slice"/></svg></a>'
                                if pp and pp.get("wide") and not pp.get("whole") else
                                f'<a class="lp-map" href="{href}" style="--c:{E(col)}" aria-label="{E(lit["headline"])}"></a>'))
    except Exception:
        lead_html = ""
    try:
        if ed is not None:
            new = _static_fill(new, "leadPkg", lead_html)
    except Exception:
        pass
    new = re.sub(r"<!--seax-lcp-->.*?<!--/seax-lcp-->", lambda m: "<!--seax-lcp-->" + lcp_tag + "<!--/seax-lcp-->", new, count=1, flags=re.S)
    # Christmas in Essex link in the What's On section, only while that page is being built (22 Nov 2026)
    xl = ('<p style="margin:0 0 16px;font:700 16px var(--sans)"><a href="/whats-on/christmas/" style="color:var(--red);text-decoration:underline">'
          'Christmas in Essex: every lights switch-on, market, light trail and panto in one list →</a></p>') if XMAS_HTML else ""
    new = re.sub(r"<!--seax-xmas-->.*?<!--/seax-xmas-->", lambda m: "<!--seax-xmas-->" + xl + "<!--/seax-xmas-->", new, count=1, flags=re.S)
    if new != s:
        open(p, "w", encoding="utf-8").write(new)
        return True
    return False

# ---------- Seax Investigates hub (22 Nov 2026) ----------
def investigates_page(ed, archive):
    """/investigates/: every piece of The Seax's own reporting (stories marked "original": "report" or "data"),
    newest first. data/own.json remembers each one after it has left the edition; a story that is taken down
    (no longer in the archive) drops off the page. Returns (url, lastmod) for the sitemap and whether it changed."""
    path = os.path.join(ROOT, "data", "own.json")
    try:
        own = json.load(open(path, encoding="utf-8"))
    except Exception:
        own = {}
    for k in ("stories", "features", "official", "community", "courts"):
        for it in ed.get(k) or []:
            if isinstance(it, dict) and it.get("id") and it.get("headline") and it.get("original") in ("report", "data"):
                own[it["id"]] = {"kind": "report" if it.get("investigates") else it["original"], "h": str(it["headline"]).strip(), "s": trunc(it.get("summary") or "", 230),
                                 "place": it.get("place") or "Essex", "t": it.get("time") or "", "x": bool(it.get("exclusive"))}
    own = {k: v for k, v in own.items() if k in archive}
    changed = write("data/own.json", json.dumps(own, ensure_ascii=False, sort_keys=True, indent=0))
    mine = sorted(own.items(), key=lambda kv: kv[1].get("t") or "", reverse=True)
    u = f"{SITE}/investigates/"
    desc = ("Seax Investigates: original reporting and data journalism from The Seax. Stories we found ourselves in public "
            "documents and official data about Essex, each checked three times before publication.")
    rows = []
    for sid, r in mine:
        t = parse_t(r.get("t"))
        lab = ("Seax Investigates" if r.get("kind") == "report" else "Seax Analysis") + (" · Exclusive" if r.get("x") else "")
        rows.append(f'<a class="cw-row" href="/story/{E(sid)}/"><span class="cw-c">{E(lab)}</span>'
                    f'<b>{E(r["h"])}</b><span class="cw-m">{E(r.get("place") or "Essex")}{(" · " + E(uk_day(t))) if t else ""}</span>'
                    f'{("<span class=" + chr(34) + "cw-m" + chr(34) + ">" + E(r["s"]) + "</span>") if r.get("s") else ""}</a>')
    ld = ('<script type="application/ld+json">' + json.dumps({
        "@context": "https://schema.org", "@graph": [
            {"@type": "CollectionPage", "name": "Seax Investigates", "url": u, "description": desc, "inLanguage": "en-GB",
             "isPartOf": {"@type": "WebSite", "name": "The Seax", "url": SITE + "/"},
             "mainEntity": {"@type": "ItemList", "itemListElement": [
                 {"@type": "ListItem", "position": i + 1, "url": f"{SITE}/story/{sid}/"} for i, (sid, _r) in enumerate(mine[:30])]}},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "The Seax", "item": SITE + "/"},
                {"@type": "ListItem", "position": 2, "name": "Seax Investigates", "item": u}]}]},
        ensure_ascii=False).replace("</", "<\\/") + "</script>\n")
    page = f"""<main class="wrap prose cw-hub">
<div class="kick" style="--c:#a8781a"><span>Seax Investigates</span><span>Our own reporting</span></div>
<h1>Seax Investigates</h1>
<p class="standfirst">Original reporting and data journalism from The Seax: stories we found ourselves in public documents and official data about Essex. Every one is checked three times before it is published.</p>
<div class="cw-list">{"".join(rows) or "<p>Our next investigation is on its way.</p>"}</div>
<h2>How we do it</h2>
<p><b>Seax Investigates</b> goes to the primary source, such as a published review, an official register or a government list, and reports what it means for Essex. <b>Seax Analysis</b> works out official figures for the county and its towns, with our own charts and maps. Before anything we originate is published, every figure is recalculated from the source, the key facts are confirmed a second way, and the finished story is read back as a reader would read it. <a href="/about/#triple-check">More on how we check our reporting</a>.</p>
<p>We also read every Essex council's public papers twice a day: see <a href="/council-watch/">Council Watch</a>.</p>
<p>Know something we should look into? Email {mlink("news", "Story idea")}. We never publish anything about a person from a tip alone.</p>
<p><a href="/">Go to the live front page →</a></p>
</main>"""
    changed += write("investigates/index.html", head("Seax Investigates: original Essex reporting and data journalism · The Seax", desc, u, "default", extra=ld) +
                     page + newsletter_box() + foot() + "</body></html>\n")
    return (u, (mine[0][1].get("t") or "")[:10] if mine else None), changed

# ---------- main ----------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--briefing-now", action="store_true", help="make today's briefing even outside 06:30-12:00 UK")
    ap.add_argument("--preview-briefing", metavar="FILE", help="write a briefing preview to FILE and change nothing else")
    a = ap.parse_args()

    ed = json.load(open(os.path.join(ROOT, "edition.json"), encoding="utf-8"))
    if a.preview_briefing:
        b = briefing(ed, NOW)
        open(a.preview_briefing, "w", encoding="utf-8").write(briefing_page(b).replace(f'href="/assets/page.css?v={PAGE_CSS_V}"', f'href="file://{ROOT}/assets/page.css"'))
        print("preview written"); return

    # Christmas in Essex page: worked out first so the footer and What's On can link to it while it is up
    global XMAS_HTML
    try:
        XMAS_HTML = christmas_page(ed)
    except Exception as e:
        XMAS_HTML = None; print("christmas page not built:", type(e).__name__, e)

    # owner's source and copyright policy (tools/policy.py): no features, link-only outlets,
    # single-source length cap, opt-outs. publish.py applies it to edition.json too.
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import policy
    import dupes
    policy.apply(ed)

    changed = 0
    arch_path = os.path.join(ROOT, "data", "archive.json")
    archive = json.load(open(arch_path, encoding="utf-8")) if os.path.exists(arch_path) else {}
    # story pages are written before the place pages: prime the running-story links for their footers, and give the
    # story page builder the diary and the archive ("What happens next", "Earlier on this story")
    try:
        _recs = sorted([(sid, r) for sid, r in archive.items() if r.get("sec") in ("news", "sport", "official", "courts", "community", "councilwatch")],
                       key=lambda kv: kv[1].get("t") or kv[1].get("first") or "", reverse=True)
        _PLACE_CACHE.update(_place_groups(_recs))
    except Exception:
        pass
    STORY_CTX["archive"] = archive
    today = NOW.astimezone(UK).date().isoformat()
    for d in (ed.get("diary") or []):
        if isinstance(d, dict) and d.get("storyId") and d.get("status") != "dropped" and str(d.get("date") or "") >= today and d.get("kind") != "court":
            STORY_CTX["diary"].setdefault(d["storyId"], []).append(d)

    # features were removed (owner's decision, Nov 2026): delete any feature pages still online
    for sid in [k for k, v in archive.items() if v.get("sec") == "features"]:
        d = os.path.join(ROOT, "story", sid)
        if os.path.isdir(d):
            shutil.rmtree(d); changed += 1
        archive.pop(sid, None)

    # takedowns: ids listed in tools/takedown.txt are removed everywhere
    tk = os.path.join(ROOT, "tools", "takedown.txt")
    takedown = set()
    if os.path.exists(tk):
        takedown = {l.strip() for l in open(tk, encoding="utf-8") if l.strip() and not l.startswith("#")}
    for sid in takedown:
        d = os.path.join(ROOT, "story", sid)
        if os.path.isdir(d):
            shutil.rmtree(d); changed += 1
        archive.pop(sid, None)

    # a page taken down that has been shared can send readers on: tools/redirects.json {"old id": ["new id", "new headline"]} (26 Dec 2026)
    rdp = os.path.join(ROOT, "tools", "redirects.json")
    for _rd_old, (_rd_new, _rd_head) in (json.load(open(rdp, encoding="utf-8")) if os.path.exists(rdp) else {}).items():
        if _rd_old not in takedown:
            continue
        os.makedirs(os.path.join(ROOT, "story", _rd_old), exist_ok=True)
        with open(os.path.join(ROOT, "story", _rd_old, "index.html"), "w", encoding="utf-8") as _rd_f:
            _rd_f.write(f"""<!DOCTYPE html>
<html lang="en-GB"><head><meta charset="utf-8"><title>Moved: {html.escape(_rd_head)}</title>
<link rel="canonical" href="https://theseax.com/story/{_rd_new}/">
<meta name="robots" content="noindex">
<meta http-equiv="refresh" content="0; url=/story/{_rd_new}/"></head>
<body><p>This story has moved: <a href="/story/{_rd_new}/">{html.escape(_rd_head)}</a>.</p></body></html>
""")

    pick_police(ed)
    pick_sport(ed)
    items = [(s, it) for s, it in collect(ed) if it["id"] not in takedown]
    STORY_CTX["takedown"] = set(takedown)
    seen = set()
    top = sorted([(s, it) for s, it in items if s in ("news", "sport")],
                 key=lambda x: (-(x[1].get("weight") or 3), -((parse_t(x[1].get("time")) or NOW).timestamp())))
    # side panel (owner, 29 Nov 2026): our own investigations and analysis, newest first; then today's headlines
    STORY_CTX["own"] = sorted([(s, x) for s, x in items if x.get("original") in ("report", "data")],
                              key=lambda x: -((parse_t(x[1].get("time")) or NOW).timestamp()))
    _today = [x for x in top if (parse_t(x[1].get("updated") or x[1].get("time")) or NOW) > NOW - timedelta(hours=24)]
    if len(_today) >= 8:
        top = _today
    for sec, it in items:
        if it["id"] in seen:
            continue
        seen.add(it["id"])
        rel = [x for x in top if x[1]["id"] != it["id"] and set(x[1].get("areas") or []) & (set(it.get("areas") or []) - {"all"})][:3]
        more = rel + [x for x in top if x[1]["id"] != it["id"] and x not in rel][: 6 - len(rel)]
        if sec == "councilwatch":  # other council stories first, and never lead with crime beside a council story
            cws = [x for x in items if x[0] == "councilwatch" and x[1]["id"] != it["id"]][:4]
            calm = [x for x in top if x[1]["id"] != it["id"] and str(x[1].get("tag") or "").lower() not in ("police", "court", "crime")]
            more = cws + calm[: 6 - len(cws)]
        if write(f"story/{it['id']}/index.html", story_page(sec, it, more)):
            changed += 1
        try:  # the plain-text copy for AI assistants; pointer pages with no text of their own get none
            mdp = os.path.join(ROOT, "story", it["id"], "index.md")
            if is_thin(it, sec):
                if os.path.exists(mdp):
                    os.unlink(mdp)
            else:
                write(f"story/{it['id']}/index.md", story_markdown(sec, it))
        except Exception:
            pass
        t = parse_t(it.get("time"))
        prev = archive.get(it["id"], {})
        archive[it["id"]] = {
            "h": it["headline"], "sec": sec, "card": card_of(it, sec), "place": it.get("place") or "",
            "t": iso(t) if t else prev.get("t", ""), "u": iso(parse_t(it.get("updated"))) if it.get("updated") else prev.get("u", ""),
            "first": prev.get("first") or iso(NOW), "last": iso(NOW),
        }
        # summary and source links, so the repeat check (tools/dupes.py) can spot the same story under a new headline
        # (owner, 23 Nov 2026, after the Harlow taxi checks story ran twice a week apart)
        archive[it["id"]]["s"] = str(it.get("summary") or prev.get("s") or "")[:300]
        src = sorted(dupes.urls_of(it)) or prev.get("src") or []
        if src:
            archive[it["id"]]["src"] = src[:12]
        ar = [x for x in (it.get("areas") or []) if isinstance(x, str) and x != "all"]
        if ar:
            archive[it["id"]]["a"] = ar
        elif prev.get("a"):
            archive[it["id"]]["a"] = prev["a"]
        if is_thin(it, sec):
            archive[it["id"]]["thin"] = True
        if sec == "councilwatch":
            archive[it["id"]].update({"council": it.get("council") or "", "councilName": it.get("councilName") or "", "cwKey": it.get("cwKey") or ""})

    # "You may be interested in" on pages no longer in the edition (refreshed in place, once a day each)
    try:
        n_rel = refresh_interested(archive, {it["id"] for _s, it in items})
        changed += n_rel
        if n_rel:
            print("interested blocks refreshed on older pages:", n_rel)
    except Exception as e:  # never let related links stop the build
        print("interested refresh skipped:", type(e).__name__, e)

    # about page
    if write("about/index.html", about_page()):
        changed += 1
    try:
        if write("whats-on/index.html", whatson_page(ed)):
            changed += 1
    except Exception as e:  # a listings page must never stop the build
        print("whats-on page not built:", type(e).__name__, e)
    if XMAS_HTML:
        changed += write("whats-on/christmas/index.html", XMAS_HTML)
    # Essex Christmas services guide (owner, 16 Dec 2026): /christmas-services/ plus a Markdown copy for AI search
    global XSV_ON
    try:
        import xmas_services
        _h, _m = xmas_services.build(ROOT, E, head, foot, newsletter_box, SITE, NOW.astimezone(UK))
        XSV_ON = bool(_h)
        if _h:
            changed += write("christmas-services/index.html", _h)
            changed += write("christmas-services/index.md", _m)
    except Exception as e:  # never let the guide stop the build
        print("christmas services guide not built:", type(e).__name__, e)
    if write("standards/index.html", standards_page()):
        changed += 1
    # corrections log: the edition's "corrections" list (ops/newsroom.md, CORRECTIONS LOG) is merged into a permanent file
    clog_p = os.path.join(ROOT, "data", "corrections.json")
    clog = json.load(open(clog_p, encoding="utf-8")) if os.path.exists(clog_p) else []
    seen_c = {(str(c.get("at")), str(c.get("storyId"))) for c in clog}
    for c in (ed.get("corrections") or []):
        if isinstance(c, dict) and c.get("at") and c.get("text") and (str(c.get("at")), str(c.get("storyId"))) not in seen_c:
            clog.append({"at": str(c["at"]), "storyId": str(c.get("storyId") or ""), "headline": str(c.get("headline") or ""), "text": str(c["text"])[:600]})
    if write("data/corrections.json", json.dumps(clog, ensure_ascii=False, indent=0)):
        changed += 1
    if write("corrections/index.html", corrections_page(clog)):
        changed += 1
    if write("contact/index.html", contact_page()):
        changed += 1

    # daily briefing
    uk_now = NOW.astimezone(UK)
    day = uk_now.date().isoformat()
    mins = uk_now.hour * 60 + uk_now.minute
    no_brief = os.environ.get("SEAX_NO_BRIEFING") == "1"  # desks other than the newsroom never make the day's briefing
    if not no_brief and (a.briefing_now or 390 <= mins < 720) and not os.path.exists(os.path.join(ROOT, "briefing", day, "index.html")):
        b = briefing(ed, NOW)
        write(f"briefing/{day}/index.html", briefing_page(b))
        bj_path = os.path.join(ROOT, "data", "briefings.json")
        bj = json.load(open(bj_path, encoding="utf-8")) if os.path.exists(bj_path) else []
        lead = b["lead"] or (b["stories"][0] if b["stories"] else None)
        bj = [x for x in bj if x["date"] != day]
        bj.insert(0, {"date": day, "label": b["label"], "made": iso(NOW), "headline": lead["headline"] if lead else "",
                      "html": briefing_html_inner(b, email=True)})
        write("data/briefings.json", json.dumps(bj[:14], ensure_ascii=False, indent=0))
        changed += 1
    bj_path = os.path.join(ROOT, "data", "briefings.json")
    briefs = json.load(open(bj_path, encoding="utf-8")) if os.path.exists(bj_path) else []
    latest = briefs[0]["date"] if briefs else ""
    if latest:
        page = open(os.path.join(ROOT, "briefing", latest, "index.html"), encoding="utf-8").read()
        changed += write("briefing/index.html", page)
    else:
        changed += write("briefing/index.html", head("Essex at 7 · The Seax", "The Seax morning briefing.", f"{SITE}/briefing/", "briefing") +
                         '<main class="wrap prose"><h1>Essex at 7</h1><p class="standfirst">The Seax morning briefing arrives here at about 7am every day: the Essex stories that matter, weather, travel and results.</p><p><a href="/">Read the latest on the front page</a>.</p></main>' + foot() + "</body></html>\n")
    changed += write("briefing.xml", rss("Essex at 7: The Seax morning briefing", f"{SITE}/briefing/",
                                         "The Essex stories that matter, weather, travel and results, every morning.", f"{SITE}/briefing.xml",
                                         [{"title": f"Essex at 7, {x['label']}" + (f": {x['headline']}" if x.get("headline") else ""),
                                           "link": f"{SITE}/briefing/{x['date']}/", "date": parse_t(x["made"]),
                                           "desc": f"The Seax morning briefing for {x['label']}.", "html": x["html"]} for x in briefs]))

    # archive file
    changed += write("data/archive.json", json.dumps(archive, ensure_ascii=False, sort_keys=True, indent=0))

    # Council Watch hub and council pages
    cw_urls, cw_changed = cw_pages(ed, archive)
    changed += cw_changed

    # local news pages, one per area
    # town and road pages (built first so the hub and topic pages can link to them)
    place_urls, place_changed = place_pages(archive)
    changed += place_changed

    area_urls, area_changed = area_pages(archive)
    changed += area_changed

    # topic pages (traffic, crime, health and so on)
    topic_urls, topic_changed = topic_pages(archive)
    changed += topic_changed

    # Seax Investigates hub: all our own reporting on one page
    inv_url, inv_changed = investigates_page(ed, archive)
    changed += inv_changed

    # RSS of latest stories
    feed_items = []
    for sec, it in sorted([x for x in items if x[0] in ("news", "sport", "courts", "official", "community", "councilwatch")],
                          key=lambda x: (parse_t(x[1].get("time")) or NOW - timedelta(days=30)), reverse=True)[:60]:
        u = f"{SITE}/story/{it['id']}/"
        feed_items.append({"title": it["headline"], "link": u, "date": parse_t(it.get("time")),
                           "cat": SECTION_LABEL.get(sec), "desc": it.get("summary") or it["headline"]})
    changed += write("feed.xml", rss("The Seax: Essex news, sport and life", SITE + "/",
                                     "The latest Essex news, sport and life, updated through the day.", f"{SITE}/feed.xml", feed_items))

    # the same latest stories as a JSON Feed (jsonfeed.org 1.1), the format apps and AI tools read without parsing XML
    try:
        jf = {"version": "https://jsonfeed.org/version/1.1", "title": "The Seax: Essex news, sport and life", "home_page_url": SITE + "/",
              "feed_url": f"{SITE}/feed.json", "description": "The latest Essex news, sport and life from The Seax, updated through the day.",
              "language": "en-GB", "icon": f"{SITE}/icons/icon-512.png", "authors": [{"name": "The Seax", "url": SITE + "/"}],
              "items": [dict({"id": x["link"], "url": x["link"], "title": x["title"], "summary": x["desc"], "content_text": x["desc"]},
                             **({"date_published": iso(x["date"])} if x.get("date") else {}), **({"tags": [x["cat"]]} if x.get("cat") else {}))
                        for x in feed_items]}
        changed += write("feed.json", json.dumps(jf, ensure_ascii=False, indent=1) + "\n")
    except Exception:
        pass

    # sitemaps
    def lastmod(rec):
        return (rec.get("u") or rec.get("t") or rec.get("last") or iso(NOW))[:10]
    urls = [(SITE + "/", NOW.date().isoformat(), "hourly", "1.0"), (SITE + "/about/", None, "monthly", "0.4"), (SITE + "/contact/", None, "monthly", "0.4"),
            (SITE + "/whats-on/", NOW.date().isoformat(), "daily", "0.8"), (SITE + "/standards/", None, "monthly", "0.4"), (SITE + "/corrections/", None, "weekly", "0.3"),
            (SITE + "/briefing/", latest or None, "daily", "0.7"),
            (SITE + "/story/the-seax-launches/", "2026-11-09", None, "0.5")]  # owner's launch story, kept findable
    for sid, rec in sorted(archive.items(), key=lambda kv: kv[1].get("t") or kv[1].get("first") or "", reverse=True):
        if rec.get("thin"):  # noindexed pointer pages stay out of the sitemaps
            continue
        urls.append((f"{SITE}/story/{sid}/", lastmod(rec), None, None))
    for x in briefs:
        urls.append((f"{SITE}/briefing/{x['date']}/", x["date"], None, None))
    try:  # earlier briefings still on the site stay findable too
        got = {x["date"] for x in briefs}
        for d in sorted(os.listdir(os.path.join(ROOT, "briefing")), reverse=True):
            if re.fullmatch(r"\d{4}-\d\d-\d\d", d) and d not in got and os.path.exists(os.path.join(ROOT, "briefing", d, "index.html")):
                urls.append((f"{SITE}/briefing/{d}/", d, None, None))
    except Exception:
        pass
    for u, lm in area_urls + topic_urls + place_urls:
        urls.append((u, lm, "hourly", "0.8"))
    urls.append((inv_url[0], inv_url[1] or None, "daily", "0.8"))
    if XMAS_HTML:
        urls.append((SITE + "/whats-on/christmas/", NOW.date().isoformat(), "daily", "0.8"))
    if XSV_ON:
        urls.append((SITE + "/christmas-services/", NOW.date().isoformat(), "daily", "0.9"))
    for u, lm in cw_urls:
        urls.append((u, lm, "daily" if u.endswith("/council-watch/") else None, "0.7" if u.endswith("/council-watch/") else None))
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, lm, cf, pr in urls:
        sm.append("<url><loc>" + E(loc) + "</loc>" + (f"<lastmod>{lm}</lastmod>" if lm else "") +
                  (f"<changefreq>{cf}</changefreq>" if cf else "") + (f"<priority>{pr}</priority>" if pr else "") + "</url>")
    sm.append("</urlset>\n")
    changed += write("sitemap.xml", "\n".join(sm))
    ns = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">']
    for sid, rec in archive.items():
        t = parse_t(rec.get("t"))
        if t and t >= NOW - timedelta(hours=48) and rec.get("sec") != "features" and not rec.get("thin"):
            ns.append(f"<url><loc>{SITE}/story/{sid}/</loc><news:news><news:publication><news:name>The Seax</news:name>"
                      f"<news:language>en</news:language></news:publication><news:publication_date>{iso(t)}</news:publication_date>"
                      f"<news:title>{E(rec['h'])}</news:title></news:news></url>")
    ns.append("</urlset>\n")
    changed += write("news-sitemap.xml", "\n".join(ns))

    changed += bool(patch_index(latest, ed))
    print(f"build: {len(seen)} story pages from this edition, {len(archive)} in archive, {len(briefs)} briefings, {changed} files changed")

if __name__ == "__main__":
    main()
