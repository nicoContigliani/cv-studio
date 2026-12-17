import json
import re
import subprocess
import time
from datetime import datetime, timedelta, timezone
from html import unescape
from urllib.parse import quote_plus, urljoin

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"

SOURCES = {
    "computrabajo": "Computrabajo AR",
    "getonboard": "GetOnBoard",
    "linkedin": "LinkedIn (links)",
}

# Simple in-memory cache: key -> (ts, data)
_CACHE = {}
_CACHE_TTL = 300  # seconds


def _cache_get(key):
    item = _CACHE.get(key)
    if not item:
        return None
    ts, data = item
    if time.time() - ts > _CACHE_TTL:
        _CACHE.pop(key, None)
        return None
    return data


def _cache_set(key, data):
    _CACHE[key] = (time.time(), data)


def _fetch(url, timeout=20):
    """Fetch URL using curl (more reliable against simple bot blocks in this env)."""
    try:
        r = subprocess.run(
            ["curl", "-s", "-L", "-A", UA, "--max-time", str(timeout), "-w", "\n__HTTP__:%{http_code}", url],
            capture_output=True, text=True, encoding="utf-8", errors="ignore"
        )
        out = r.stdout or ""
        m = re.search(r"\n__HTTP__:(\d{3})\s*$", out)
        code = int(m.group(1)) if m else 0
        html = out[: m.start()] if m else out
        return code, html
    except Exception:
        return 0, ""


def _clean(text):
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    text = unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _parse_date_rel(text):
    """Best-effort parse of relative/spanish dates; returns ISO date or None."""
    if not text:
        return None
    t = text.lower().strip()
    now = datetime.now()
    if "hoy" in t:
        return now.date().isoformat()
    if "ayer" in t:
        return (now - timedelta(days=1)).date().isoformat()
    m = re.search(r"hace\s+(\d+)\s+(minuto|hora|día|dias|dia|semana|mes)", t)
    if m:
        n = int(m.group(1))
        unit = m.group(2)
        if "minuto" in unit or "hora" in unit:
            return now.date().isoformat()
        if "d" in unit:
            return (now - timedelta(days=n)).date().isoformat()
        if "semana" in unit:
            return (now - timedelta(days=7 * n)).date().isoformat()
        if "mes" in unit:
            return (now - timedelta(days=30 * n)).date().isoformat()
    # dd/mm/yyyy or yyyy-mm-dd
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", t)
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", t)
    if m:
        return f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    return None


def _within_period(date_iso, period_days):
    if not period_days or period_days <= 0:
        return True
    if not date_iso:
        return True  # unknown date: keep (do not hide)
    try:
        d = datetime.strptime(date_iso, "%Y-%m-%d").date()
        return d >= (datetime.now().date() - timedelta(days=period_days))
    except Exception:
        return True


def scrape_computrabajo(query="", location="mendoza", period_days=0, max_pages=2):
    """Scrape Computrabajo AR public listings. Returns list of job dicts."""
    jobs = []
    seen = set()

    # Build base URL
    if query:
        # /trabajo-de-<query>-en-<location>
        slug_q = re.sub(r"[^a-z0-9]+", "-", query.lower()).strip("-")
        slug_loc = re.sub(r"[^a-z0-9]+", "-", (location or "mendoza").lower()).strip("-") or "mendoza"
        base = f"https://ar.computrabajo.com/trabajo-de-{slug_q}-en-{slug_loc}"
    else:
        # IT category in Mendoza
        base = "https://ar.computrabajo.com/empleos-en-mendoza-area-de-informatica-y-telecomunicaciones"

    for page in range(1, max_pages + 1):
        url = base if page == 1 else f"{base}?p={page}"
        code, html = _fetch(url)
        if code != 200 or not html:
            if page == 1:
                # fallback to generic mendoza systems search
                url2 = "https://ar.computrabajo.com/trabajo-de-sistemas-en-mendoza" + ("" if page == 1 else f"?p={page}")
                code, html = _fetch(url2)
            if code != 200 or not html:
                break

        # Extract job cards by anchors to oferta-de-trabajo
        # Pattern captures href and the anchor text block
        pattern = re.compile(r'<a[^>]+href="(/ofertas-de-trabajo/[^"#?]+[^"]*)"[^>]*>(.*?)</a>', re.S | re.I)
        found_on_page = 0
        for href, inner in pattern.findall(html):
            full_url = "https://ar.computrabajo.com" + href
            if full_url in seen:
                continue
            title = _clean(inner)
            # skip nav/empty anchors
            if len(title) < 5:
                continue
            # heuristic: skip generic texts
            if title.lower() in {"postularme", "ver oferta", "ofertas"}:
                continue
            seen.add(full_url)
            found_on_page += 1
            jobs.append({
                "title": title[:140],
                "company": "Computrabajo",
                "location": (location or "Mendoza").capitalize(),
                "date": None,
                "date_text": "",
                "url": full_url,
                "source": "computrabajo",
                "source_label": "Computrabajo",
                "snippet": "",
            })

        # Try to enrich from article blocks (better titles/companies) if available
        # Look for JSON-LD
        for m in re.finditer(r'<script[^>]+type="application/ld\+json"[^>]*>(.*?)</script>', html, re.S | re.I):
            try:
                data = json.loads(m.group(1).strip())
            except Exception:
                continue
            items = data if isinstance(data, list) else [data]
            for it in items:
                if not isinstance(it, dict):
                    continue
                if it.get("@type") in ("JobPosting",):
                    u = it.get("url") or ""
                    if u and u.startswith("/"):
                        u = "https://ar.computrabajo.com" + u
                    if not u:
                        continue
                    if u in seen:
                        # update existing
                        for j in jobs:
                            if j["url"] == u:
                                j["title"] = _clean(it.get("title")) or j["title"]
                                org = it.get("hiringOrganization") or {}
                                if isinstance(org, dict):
                                    j["company"] = _clean(org.get("name")) or j["company"]
                                loc = it.get("jobLocation") or {}
                                if isinstance(loc, dict):
                                    addr = loc.get("address") or {}
                                    if isinstance(addr, dict):
                                        j["location"] = _clean(addr.get("addressLocality") or addr.get("addressRegion")) or j["location"]
                                dp = it.get("datePosted")
                                if dp:
                                    j["date"] = _parse_date_rel(dp) or (dp[:10] if len(dp) >= 10 else None)
                                    j["date_text"] = dp[:10]
                        continue
                    seen.add(u)
                    org = it.get("hiringOrganization") or {}
                    company = _clean(org.get("name")) if isinstance(org, dict) else "Empresa"
                    loc_obj = it.get("jobLocation") or {}
                    loc_str = (location or "Mendoza").capitalize()
                    if isinstance(loc_obj, dict):
                        addr = loc_obj.get("address") or {}
                        if isinstance(addr, dict):
                            loc_str = _clean(addr.get("addressLocality") or addr.get("addressRegion")) or loc_str
                    dp = it.get("datePosted")
                    date_iso = _parse_date_rel(dp) if dp else None
                    if not date_iso and dp and len(dp) >= 10:
                        date_iso = dp[:10]
                    jobs.append({
                        "title": _clean(it.get("title")) or "Oferta",
                        "company": company or "Empresa",
                        "location": loc_str,
                        "date": date_iso,
                        "date_text": (dp[:10] if dp else ""),
                        "url": u,
                        "source": "computrabajo",
                        "source_label": "Computrabajo",
                        "snippet": _clean((it.get("description") or "")[:180]),
                    })

        if found_on_page == 0 and page > 1:
            break

    # filter by period
    out = []
    for j in jobs:
        if _within_period(j.get("date"), period_days):
            out.append(j)
    # dedupe by url
    dedup = []
    seen2 = set()
    for j in out:
        if j["url"] in seen2:
            continue
        seen2.add(j["url"])
        dedup.append(j)
    return dedup

def scrape_getonboard(query="", period_days=0, max_pages=2):
    """Scrape GetOnBoard programming jobs (public)."""
    jobs = []
    seen = set()
    base = "https://www.getonbrd.com/jobs/programming"
    for page in range(1, max_pages + 1):
        url = base if page == 1 else f"{base}?page={page}"
        code, html = _fetch(url)
        if code != 200 or not html:
            break

        # job links like /empleos/programacion/...
        pattern = re.compile(r'<a[^>]+href="(https://www\.getonbrd\.com/empleos/[^"]+)"[^>]*>(.*?)</a>', re.S | re.I)
        found = 0
        for href, inner in pattern.findall(html):
            if href in seen:
                continue
            title = _clean(inner)
            if len(title) < 5:
                continue
            # filter by query if provided
            if query and query.lower() not in title.lower():
                # keep, but mark lower relevance; we'll not drop here
                pass
            seen.add(href)
            found += 1
            jobs.append({
                "title": title[:140],
                "company": "GetOnBoard",
                "location": "Remoto / LATAM",
                "date": None,
                "date_text": "",
                "url": href,
                "source": "getonboard",
                "source_label": "GetOnBoard",
                "snippet": "",
            })

        # Try to extract company/location near links by a looser block pattern
        # Look for blocks containing href and nearby text
        block_pat = re.compile(r'<a[^>]+href="(https://www\.getonbrd\.com/empleos/[^"]+)"[^>]*>.*?</a>(.*?)</(?:div|li|article)>', re.S | re.I)
        for href, rest in block_pat.findall(html):
            meta = _clean(rest)[:180]
            for j in jobs:
                if j["url"] == href and not j["snippet"]:
                    j["snippet"] = meta
                    # heuristic company extraction: first token chunk before location markers
                    # keep as-is if not sure
                    break

        # JSON-LD JobPostings
        for m in re.finditer(r'<script[^>]+type="application/ld\+json"[^>]*>(.*?)</script>', html, re.S | re.I):
            try:
                data = json.loads(m.group(1).strip())
            except Exception:
                continue
            items = data if isinstance(data, list) else [data]
            # sometimes graph
            if isinstance(data, dict) and "@graph" in data:
                items = data.get("@graph") or []
            for it in items:
                if not isinstance(it, dict) or it.get("@type") != "JobPosting":
                    continue
                u = it.get("url") or ""
                if not u:
                    continue
                if u in seen:
                    for j in jobs:
                        if j["url"] == u:
                            j["title"] = _clean(it.get("title")) or j["title"]
                            org = it.get("hiringOrganization") or {}
                            if isinstance(org, dict):
                                j["company"] = _clean(org.get("name")) or j["company"]
                            loc = it.get("jobLocation")
                            if isinstance(loc, dict):
                                addr = loc.get("address") or {}
                                if isinstance(addr, dict):
                                    j["location"] = _clean(addr.get("addressLocality") or addr.get("addressCountry") or "") or j["location"]
                            elif isinstance(loc, list) and loc:
                                addr = (loc[0] or {}).get("address") or {}
                                if isinstance(addr, dict):
                                    j["location"] = _clean(addr.get("addressLocality") or addr.get("addressCountry") or "") or j["location"]
                            dp = it.get("datePosted")
                            if dp:
                                j["date"] = (dp[:10] if len(dp) >= 10 else _parse_date_rel(dp))
                                j["date_text"] = dp[:10]
                    continue
                seen.add(u)
                org = it.get("hiringOrganization") or {}
                company = _clean(org.get("name")) if isinstance(org, dict) else "Empresa"
                loc_str = "Remoto / LATAM"
                loc = it.get("jobLocation")
                if isinstance(loc, dict):
                    addr = loc.get("address") or {}
                    if isinstance(addr, dict):
                        loc_str = _clean(addr.get("addressLocality") or addr.get("addressCountry") or "") or loc_str
                dp = it.get("datePosted")
                date_iso = dp[:10] if dp and len(dp) >= 10 else _parse_date_rel(dp)
                jobs.append({
                    "title": _clean(it.get("title")) or "Oferta",
                    "company": company or "Empresa",
                    "location": loc_str,
                    "date": date_iso,
                    "date_text": (dp[:10] if dp else ""),
                    "url": u,
                    "source": "getonboard",
                    "source_label": "GetOnBoard",
                    "snippet": _clean((it.get("description") or "")[:180]),
                })

        if found == 0:
            break

    # query filter (soft): prefer matches
    if query:
        q = query.lower()
        matched = [j for j in jobs if q in (j.get("title", "").lower() + " " + j.get("snippet", "").lower())]
        rest = [j for j in jobs if j not in matched]
        jobs = matched + rest

    out = [j for j in jobs if _within_period(j.get("date"), period_days)]
    # dedupe
    dedup = []
    seen2 = set()
    for j in out:
        if j["url"] in seen2:
            continue
        seen2.add(j["url"])
        dedup.append(j)
    return dedup


def build_linkedin_search(query, location="Argentina"):
    q = quote_plus(query or "sistemas")
    loc = quote_plus(location or "Argentina")
    url = f"https://www.linkedin.com/jobs/search/?keywords={q}&location={loc}&f_TPR=r2592000"
    return {
        "title": f"Ver resultados en LinkedIn: {query}",
        "company": "LinkedIn",
        "location": location,
        "date": None,
        "date_text": "",
        "url": url,
        "source": "linkedin",
        "source_label": "LinkedIn (búsqueda)",
        "snippet": "Link de búsqueda prearmado (LinkedIn guest es limitado para scraping).",
    }


def search_jobs(profile=None, query="", location="Mendoza", period_days=30, sources=None, page=1, page_size=10):
    """Aggregate search across supported sources. Returns dict with pagination."""
    page = max(1, int(page or 1))
    page_size = max(1, min(50, int(page_size or 10)))
    period_days = int(period_days or 0)
    location = location or "Mendoza"
    sources = sources or ["computrabajo", "getonboard", "linkedin"]
    q = (query or "").strip()
    if not q and profile:
        # build query from profile
        q = (profile.get("headline") or "")
        # pick a couple of key skills
        skills = profile.get("skills") or []
        names = [s.get("name") for s in skills if isinstance(s, dict) and s.get("name")]
        if names:
            q = (q + " " + " ".join(names[:3])).strip()
        q = q[:80]
    if not q:
        q = "sistemas"

    cache_key = json.dumps({"q": q, "loc": location, "pdays": period_days, "src": sorted(sources)}, ensure_ascii=False)
    cached = _cache_get(cache_key)
    if cached is None:
        results = []
        errors = []
        if "computrabajo" in sources:
            try:
                results.extend(scrape_computrabajo(query=q, location=location, period_days=period_days, max_pages=2))
            except Exception as e:
                errors.append(f"computrabajo: {e}")
        if "getonboard" in sources:
            try:
                results.extend(scrape_getonboard(query=q, period_days=period_days, max_pages=1))
            except Exception as e:
                errors.append(f"getonboard: {e}")
        if "linkedin" in sources:
            # provide a search link (and try to fetch guest results lightly)
            results.append(build_linkedin_search(q, "Argentina" if not location else "Argentina"))
            try:
                # light guest scrape (best effort)
                li_q = quote_plus(q)
                li_loc = quote_plus("Argentina")
                code, html = _fetch(f"https://www.linkedin.com/jobs/search/?keywords={li_q}&location={li_loc}", timeout=15)
                if code == 200 and html:
                    # extract /jobs/view/ links
                    pat = re.compile(r'href="(https://[^"]*linkedin\.com/jobs/view/[^"?]+)[^"]*"[^>]*>.*?<span[^>]*>(.*?)</span>', re.S | re.I)
                    seen = set()
                    count = 0
                    for href, inner in pat.findall(html):
                        href = href.split("?")[0]
                        if href in seen:
                            continue
                        title = _clean(inner)
                        if len(title) < 4:
                            continue
                        seen.add(href)
                        results.append({
                            "title": title[:140],
                            "company": "LinkedIn",
                            "location": "Argentina",
                            "date": None,
                            "date_text": "",
                            "url": href,
                            "source": "linkedin",
                            "source_label": "LinkedIn",
                            "snippet": "Resultado guest (puede ser limitado).",
                        })
                        count += 1
                        if count >= 6:
                            break
            except Exception:
                pass

        # sort: dated desc then source
        def sort_key(j):
            d = j.get("date") or ""
            return (1 if d else 0, d)
        results.sort(key=sort_key, reverse=True)
        cached = {"results": results, "errors": errors, "query": q}
        _cache_set(cache_key, cached)

    results = cached["results"]
    total = len(results)
    start = (page - 1) * page_size
    end = start + page_size
    page_items = results[start:end]
    return {
        "query": cached.get("query", q),
        "location": location,
        "period_days": period_days,
        "sources": sources,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
        "results": page_items,
        "errors": cached.get("errors", []),
        "cached": True,
    }
