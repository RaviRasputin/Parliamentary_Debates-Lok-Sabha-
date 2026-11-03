"""Split the MEA Foreign Affairs Record into items and classify who speaks in each (WP1).

The Record reprints Indian statements, but also foreign leaders' replies, joint communiques and
conference texts. extract.py chunked whole years into 400-word pieces, so the "MEA voice" mixed
all of these. This script:
  1. splits each year at the "Date :" item headers;
  2. classifies each item's speaker (indian_exec / joint / foreign / multilateral_text / other /
     unknown) and audience (multilateral / bilateral / domestic / unknown) by rules on the
     section header, the item title and the opening lines;
  3. rebuilds extract.py's MEA chunks (same rule, same pid) and maps every coded MEA passage in
     validation/sample.csv and sample2.csv to the item its text sits in.

Usage: python3 -I mea_items.py CORPUS_ROOT OUTDIR VALDIR
Writes OUTDIR/mea_items.csv, VALDIR/mea_passage_items.csv, VALDIR/mea_items_check.csv.
Rules only; no model. Nothing is recoded.
"""
import csv, random, re, sys
from collections import Counter
from pathlib import Path

ROOT, OUT, VAL = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
_argv = sys.argv
sys.argv = ["extract.py", str(ROOT), str(OUT)]  # extract.py reads argv at import
sys.path.insert(0, str(Path(__file__).resolve().parent))
import extract  # noqa: E402  (NUC and windows(), kept in sync with the pipeline)
sys.argv = _argv

SEED = 20261026

# ---------------------------------------------------------------- item splitting
VOL = re.compile(r"^(Volume No|\d{4}$|Content$)")


def items_of_year(year):
    text = (ROOT / "Foreign_Affairs_Record-MEA-1955-1999" / f"{year}.md").read_text("utf-8", "ignore")
    parts = re.split(r"(?m)^(?=Date : )", text)
    out, offset = [], 0
    for n, part in enumerate(parts):
        nw = len(part.split())
        lines = [l.strip() for l in part.split("\n") if l.strip()]
        if n == 0:
            out.append({"n": 0, "header": "FRONT MATTER", "title": "", "lead": "", "start": offset, "words": nw})
        else:
            i = 1
            while i < len(lines) and VOL.match(lines[i]):
                i += 1
            header = lines[i] if i < len(lines) else ""
            # titles can run over two lines; join until a line that looks like body text
            title, j = [], i + 1
            while j < len(lines) and len(title) < 3:
                l = lines[j]
                if title and (l[:1].islower() or re.match(r"^(The|A|An|In|On|At|Following|Replying|Speaking|"
                                                          r"Inaugurating|His|Her|Shri|Smt|Sardar|Dr\.|Mr\.)\b", l)
                              and len(" ".join(title)) > 25):
                    break
                title.append(l)
                if not l.endswith(("of", "the", "and", "on", "to", "in", "for", "by", "at", "with", "-", ",")):
                    if len(l) < 60 or j > i + 1:
                        j += 1
                        break
                j += 1
            lead = " ".join(lines[j:j + 8])
            out.append({"n": n, "header": header, "title": " ".join(title), "lead": lead[:600],
                        "start": offset, "words": nw})
        offset += nw
    return out, text


# ---------------------------------------------------------------- classification
INDIAN_NAMES = (r"Nehru|Shastri|Indira|Gandhi|Desai|Charan Singh|Narasimha Rao|Rao\b|Gujral|Deve Gowda|Vajpayee|"
                r"Chandra Shekhar|V\.\s?P\.\s?Singh|Swaran Singh|Chagla|Dinesh Singh|Kewal Singh|Chavan|Vajpeyi|"
                r"Narasimha|Pranab|Mukherjee|Jaswant|Dixit|Solanki|Salman Khurshid|Natwar|"
                r"Chakravarty|Sethna|Pathak|Bhabha|Sarabhai|Parthasarathi|Trivedi|Jha\b|Mishra|Rasgotra|Venkateswaran|Muchkund|Dubey|"
                r"Arundhati Ghose|Ghose|Sathe|Dutt\b|Radhakrishnan|Zakir Husain|Giri\b|Ahmed\b|Sanjiva Reddy|"
                r"Zail Singh|Venkataraman|Shankar Dayal|Narayanan|Hidayatullah|Jatti|Pant\b|Kaul\b|Haksar|"
                r"Kaul|Chinmaya|Azim Husain|Brajesh|Sharma\b|Sinha\b|Vellodi|Rana\b|Gonsalves|Gharekhan|"
                r"Prakash Shah|Hamid Ansari|Lamba|Raghunath|Bajpai|Salve|Shiv Shankar|Madhavsinh|Bhagat|"
                r"Eduardo Faleiro|Faleiro|R\.\s?L\.\s?Bhatia|Kamal Nath|Sukh Ram|Tewari|Venkataraman|Brahmananda")
INDIAN_ROLE = (r"\b(Prime Minister|President|Vice[- ]President|External Affairs Minister|Minister of External Affairs|"
               r"Foreign Secretary|Minister of State|Deputy Minister|Official Spokesman|Spokesman|"
               r"Government of India|India's|Indian|Ministry of External Affairs|Defence Minister|"
               r"Finance Minister|Home Minister|Commerce Minister|Leader of the Indian Delegation)\b")
NATIONALITY = (r"\b(Afghan|American|U\.?S\.?|US|Soviet|Russian|British|U\.?K\.?|French|German|Chinese|Pakistani|"
               r"Nepal(ese)?|Burmese|Ceylon(ese)?|Sri Lankan|Bangladesh(i)?|Japanese|Yugoslav|Egyptian|U\.?A\.?R\.?|"
               r"Iranian|Iraqi|Indonesian|Malaysian|Canadian|Australian|Italian|Polish|Czech\w*|Hungarian|"
               r"Bulgarian|Romanian|Rumanian|Swedish|Norwegian|Danish|Finnish|Dutch|Belgian|Swiss|Austrian|"
               r"Greek|Turkish|Mexican|Brazilian|Argentin\w+|Cuban|Mongolian|Vietnam\w*|Korean|Thai|Philippine|"
               r"Bhutan\w*|Maldiv\w+|Mauriti\w+|Nigerian|Ghanaian|Kenyan|Tanzanian|Zambian|Zimbabwe\w*|Ugandan|"
               r"Ethiopian|Sudanese|Algerian|Tunisian|Moroccan|Libyan|Saudi|Kuwaiti|Jordanian|Syrian|Lebanese|"
               r"Cypriot|Portuguese|Spanish|Irish|Visiting|Foreign Minister of|Prime Minister of|President of|"
               r"King of|Queen|Emperor|Shah|Prince|Chancellor|Premier|Chairman of)\b")
JOINT = r"\b(Joint (Communiqu?e|Statement|Declaration|Press Statement|Press Release)|Communiqu?e)\b"
AGREEMENT = r"\b(Agreement|Protocol|Treaty|Memorandum|Convention|Accord|Exchange of (Letters|Notes)|Credit|Loan|Grant)s?\b"
MULTI_TEXT = (r"\b(Resolution|Final (Communiqu?e|Declaration|Document)|Declaration of|Political Declaration|"
              r"Economic Declaration|Text of the|Charter)\b")
REPLY = r"(\bReply\b|\bReplies\b|Replying|'s Reply|Response)"
MULTI_FORUM = (r"United Nations|\bU\.?\s?N\.?\b|General Assembly|Security Council|First Committee|Geneva|"
               r"Disarmament (Committee|Commission|Conference)|Conference on Disarmament|Eighteen[- ]Nation|"
               r"\bENDC\b|\bCCD\b|Non[- ]?Aligned|NAM\b|Commonwealth|UNCTAD|UNESCO|IAEA|"
               r"International Atomic Energy|Special Session|SAARC|Summit|Conference of|G-?15|G-?77|"
               r"Group of 77|Bandung|Colombo Plan|ECOSOC|World Health|FAO\b|ILO\b|UNIDO")
DOMESTIC = (r"Lok\s?Sabha|Rajya Sabha|Parliament|Press Conference|Broadcast|to the Nation|Republic Day|"
            r"Independence Day|Official Spokesman|Spokesman|Press Release|in New Delhi|Interview|"
            r"Suo Motu|Statement in")

_rx = lambda p: re.compile(p, re.I)
R_IND_NAME, R_IND_ROLE, R_NAT = re.compile(INDIAN_NAMES), re.compile(INDIAN_ROLE), re.compile(NATIONALITY)
R_JOINT, R_AGR, R_MULTI_TEXT, R_REPLY = _rx(JOINT), re.compile(AGREEMENT), re.compile(MULTI_TEXT), re.compile(REPLY)
R_FORUM, R_DOM = re.compile(MULTI_FORUM), re.compile(DOMESTIC)
POSS = re.compile(r"^(?P<who>.{2,90}?)(?:'s|’s|s')\s?(?:Speech|Statement|Address|Reply|Message|Press Conference|"
                  r"Broadcast|Letter|Interview|Remarks|Toast|Farewell|Talk|Inaugural|Opening|Closing|Intervention)", re.I)
BY = re.compile(r"\b(?:Speech|Statement|Address|Reply|Message|Remarks|Intervention|Letter)s? (?:by|of|from) "
                r"(?P<who>.{2,90}?)(?: at | in | on | to |$)", re.I)


UNQUALIFIED = re.compile(r"^(?:Text of (?:the )?)?(?:The )?(Prime Minister|President|Vice[- ]President|Foreign Minister|"
                         r"External Affairs Minister|EAM|PM|Minister of State|Deputy Minister|Foreign Secretary|"
                         r"Official Spokesman|Spokesman|Minister|Leader of the Indian Delegation|Indian Delegate|"
                         r"Indian Representative|India's (?:Permanent )?Representative)\b", re.I)
FOREIGN_MARK = re.compile(r"\b(H\.\s?E\.|His Excellency|Her Excellency|Mr\.|Mrs\.|Mme\.?|Madame|M\.|Herr|Senor|"
                          r"Señor|General|Marshal|King|Queen|Emperor|Shah|Prince|Princess|Chancellor|Premier)\s", re.I)


def who_class(who):
    """Classify a named speaker string. Indian markers win over foreign ones (an Indian speech
    'in honour of' a foreign guest names both); unqualified offices are Indian (the Record's convention)."""
    if not who:
        return ""
    who = re.split(r"\s+(?:-|--|–|—)\s*", who)[-1].strip()  # 'Banquet in honour of X - Shri Y' -> 'Shri Y'
    if re.search(r"\bIndia(n|'s)?\b|Member of Parliament|\b(Shri|Smt|Sardar|Shrimati|Kumari)\b", who) \
            or R_IND_NAME.search(who):
        return "indian_exec"
    m = UNQUALIFIED.search(who)
    if m:
        rest = who[m.end():].strip()
        # 'Prime Minister', 'Prime Minister's', 'the Minister of State for External Affairs' are Indian;
        # 'Prime Minister of Pakistan', 'President Carter' are not
        if re.match(r"^(of|for) External Affairs|^(for|of) (Science|Defence|Home)", rest) or not rest \
                or re.match(r"^('s|’s|s')", rest) or (re.match(r"^[a-z]", rest) and not re.match(r"^of (?!India)", rest)):
            return "indian_exec"
        return "foreign"
    if R_NAT.search(who) or FOREIGN_MARK.search(who + " "):
        return "foreign"
    return ""


JOINTISH = re.compile(r"\b(Indo|India)[- ]\w+(?:[- ]\w+)? (Declaration|Statement|Press Statement|Dialogue|Communiqu?e|"
                      r"Agreement|Protocol|Treaty|Memorandum)|\b(Lahore|Delhi|Stockholm|Simla|Shimla|Tashkent|"
                      r"Six[- ]Nation) (Declaration|Agreement|Message|Document)|Memorandum of Understanding|"
                      r"\bProtocols?\b|\bAgreement\b|\bTreaty of (Peace|Friendship)", re.I)


def classify(it):
    h, t, lead = it["header"], it["title"], it["lead"]
    if it["n"] == 0 or re.fullmatch(r"(January|February|March|April|May|June|July|August|September|October|"
                                    r"November|December)", h):
        return "other", "table of contents or front matter"
    ht = f"{h} {t}"
    lw = lead[:300]
    # 0. the MEA's own spokesman
    if re.search(r"Official Spokesman|\bSpokesman's|Spokesman (response|reply)|Statement (by|of) (the )?Government of India|"
                 r"Government of India's", f"{ht} {lw[:200]}", re.I):
        return "indian_exec", "GoI/spokesman statement"
    # 1. replies and responses: Indian unless the speaker is marked foreign
    if R_REPLY.search(t):
        m = re.search(r"(?:Reply|Response) (?:by|of|from) (?P<who>.+)", t) or POSS.search(t)
        wc = who_class(m.group("who")) if m else ""
        if wc == "indian_exec" or re.search(r"Lok\s?Sabha|Rajya\s?Sabha|Parliament|Debate|Right of Reply|"
                                            r"Spokesman|Queries", t, re.I):
            return "indian_exec", "reply/response by Indian speaker"
        return "foreign", "reply by visitor"
    # 2. a named speaker in the title
    m = POSS.search(t) or BY.search(t)
    if m:
        wc = who_class(m.group("who"))
        if wc:
            return wc, "named speaker in title"
    # 3. joint texts and bilateral instruments
    if R_JOINT.search(t) or JOINTISH.search(t):
        if re.search(r"Final Communiqu?e|Communiqu?e (of|issued by|issued at) the (Non|Commonwealth|Conference|Meeting)|"
                     r"Foreign Ministers? of China, France", t, re.I):
            return "multilateral_text", "conference communique"
        return "joint", "joint text or bilateral instrument"
    # 4. conference, UN and foreign texts
    if R_MULTI_TEXT.search(t) or re.search(r"Summit.{0,30}Decla", t) or re.search(r"\b(START|SALT|INF)[- ]?I*\b.*Treaty|National Assembly", t):
        return "multilateral_text", "resolution/declaration/treaty text"
    # 5. Indian official statements, press releases and spokesman's briefings
    if re.search(r"Official Spokesman|OFFICIAL SPOKESMAN|Statement (by|of) (the )?Government of India|"
                 r"Government of India's", ht):
        return "indian_exec", "GoI/spokesman statement"
    if re.search(r"(press release|statement) issued (in|by)", lw, re.I) and re.search(r"New Delhi|Ministry of External", lw):
        if re.search(r"joint statement|joint communiqu", lw, re.I):
            return "joint", "press release of joint statement"
        return "indian_exec", "GoI press release"
    # 6. India in the UN section: India's representative unless named otherwise
    if re.search(r"INDIA (IN|AND) THE UNITED NATIONS", h, re.I):
        return "indian_exec", "India in the UN section"
    # 7. the lead names the speaker
    if re.search(r"(Replying to the toast|In reply,|replied:)", lw):
        return "foreign", "lead is a reply"
    if re.search(r"^The following is the text of (the|a) (speech|statement|address|message|letter|broadcast)", lw, re.I):
        wc = who_class(re.sub(r"^The following is the text of (the|a) \w+ (by|of|delivered by|made by) ", "", lw)[:120])
        if wc:
            return wc, "lead names speaker"
    # 8. an unqualified Indian office or India in the title; INDIA section header
    if who_class(t) == "indian_exec" or re.search(r"\bIndia(n|'s)\b|\bEAM\b", t):
        return "indian_exec", "Indian office or India in title"
    if h.strip().upper() in ("INDIA", "HOME AND FOREIGN AFFAIRS", "PARLIAMENT"):
        return "indian_exec", "INDIA/HOME/PARLIAMENT section"
    if who_class(t) == "indian_exec" or re.search(r"PRIME MINISTER'S|PRESIDENT'S|EXTERNAL AFFAIRS MINISTER'S", h):
        return "indian_exec", "Indian marker in title or section"
    return "unknown", "no rule fired"


def audience(it, speaker):
    t, h, lw = it["title"], it["header"], it["lead"][:300]
    if (re.search(r"(Statement|Reply|Speech|Address|Response)\b.{0,60}\b(in|to) (the )?(Lok\s?Sabha|Rajya\s?Sabha|Parliament)|"
                  r"Suo Mot|Broadcast|to the Nation|Republic Day|Independence Day", t, re.I)
            or h.strip().upper() in ("PARLIAMENT", "FOREIGN AFFAIRS DEBATE")):
        return "domestic"
    if R_FORUM.search(f"{h} {t} {lw}") or re.search(r"CHOGM|Disarmament|Stockholm|Six[- ]Nation|C\.\s?D\.|Plenary|UNHRC", f"{h} {t}"):
        return "multilateral"
    if re.search(r"Press Conference|Spokesman|Interview", f"{h} {t}", re.I) or \
            re.search(r"(press release|statement) issued in New Delhi|Lok Sabha|Rajya Sabha|press conference", lw, re.I):
        return "domestic"
    if speaker in ("joint", "foreign") or re.search(r"Dinner|Banquet|Luncheon|Visit|Toast|Reception|Tour|Abroad|"
                                                    r"Society|Institute|University", f"{h} {t}", re.I):
        return "bilateral"
    if h.strip().upper() in ("INDIA", "HOME AND FOREIGN AFFAIRS"):
        return "domestic"
    if h.isupper():
        return "bilateral"
    return "unknown"


# ---------------------------------------------------------------- MEA chunk -> item map
def main():
    meta = {}
    for name in ("sample.csv", "sample2.csv"):
        for r in csv.DictReader(open(VAL / name, encoding="utf-8")):
            if r["voice"] == "MEA":
                meta[r["pid"]] = r
    years = sorted({int(r["year"]) for r in meta.values()})
    all_items, pmap = [], []
    for y in range(1962, 2000):
        items, text = items_of_year(y)
        for it in items:
            it["year"] = y
            it["item_id"] = f"MEA-{y}-I{it['n']:04d}"
            it["speaker_class"], it["rule_fired"] = classify(it)
            it["audience"] = audience(it, it["speaker_class"])
        all_items += items
        if y not in years:
            continue
        # rebuild chunks exactly as extract.process_doc
        words = re.sub(r"\s+", " ", text).split()
        starts = [it["start"] for it in items]

        def item_at(w):
            k = 0
            for i, s in enumerate(starts):
                if s <= w:
                    k = i
                else:
                    break
            return items[k]
        cnum = 0
        for s in range(0, len(words), 400):
            seg = words[s:s + 400]
            win, nhits = extract.windows(" ".join(seg))
            if not nhits:
                continue
            cnum += 1
            pid = f"MEA-{y}-{cnum}"
            if pid not in meta:
                continue
            # locate coded text inside the chunk: first 8 words of the coded text
            coded = meta[pid]["text"].split()
            probe = coded[:8]
            pos = next((i for i in range(len(seg) - len(probe) + 1) if seg[i:i + len(probe)] == probe), None)
            if pos is None:
                pmap.append({"code_id": meta[pid]["code_id"], "pid": pid, "year": y, "item_id": "",
                             "straddle": "", "matched": 0})
                continue
            a, b = s + pos, s + min(len(seg), pos + len(coded)) - 1
            ia, ib = item_at(a), item_at(b)
            # the item that holds most of the coded words
            mid = item_at((a + b) // 2)
            pmap.append({"code_id": meta[pid]["code_id"], "pid": pid, "year": y, "item_id": mid["item_id"],
                         "straddle": int(ia["item_id"] != ib["item_id"]), "matched": 1})
    OUT.mkdir(parents=True, exist_ok=True)
    cols = ["item_id", "year", "header", "title", "speaker_class", "audience", "words", "rule_fired", "lead"]
    with open(OUT / "mea_items.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(all_items)
    byid = {it["item_id"]: it for it in all_items}
    for r in pmap:
        it = byid.get(r["item_id"], {})
        r.update(speaker_class=it.get("speaker_class", ""), audience=it.get("audience", ""),
                 header=it.get("header", ""), title=it.get("title", ""))
    with open(VAL / "mea_passage_items.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["code_id", "pid", "year", "item_id", "straddle", "matched",
                                           "speaker_class", "audience", "header", "title"])
        w.writeheader()
        w.writerows(sorted(pmap, key=lambda r: r["code_id"]))
    # 100-item check: stratified by speaker_class among items that carry coded passages, then all items
    coded_ids = {r["item_id"] for r in pmap if r["item_id"]}
    pool = [it for it in all_items if it["item_id"] in coded_ids]
    rnd = random.Random(SEED)
    by = {}
    for it in pool:
        by.setdefault(it["speaker_class"], []).append(it)
    pick = []
    for k in sorted(by):
        rnd.shuffle(by[k])
        pick += by[k][:max(5, round(100 * len(by[k]) / len(pool)))]
    rnd.shuffle(pick)
    pick = sorted(pick[:100], key=lambda it: it["item_id"])
    with open(VAL / "mea_items_check.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["item_id", "year", "header", "title", "lead", "speaker_class",
                                           "audience", "rule_fired", "author_speaker_ok", "author_audience_ok",
                                           "author_note"], extrasaction="ignore")
        w.writeheader()
        w.writerows(pick)
    print("items", len(all_items), Counter(it["speaker_class"] for it in all_items))
    print("coded MEA passages", len(meta), "mapped", sum(r["matched"] for r in pmap), "of", len(pmap))
    print("passages by speaker", Counter(r["speaker_class"] for r in pmap))
    print("passages by audience", Counter(r["audience"] for r in pmap))
    print("straddling", sum(1 for r in pmap if r["straddle"] == 1))


if __name__ == "__main__":
    main()
