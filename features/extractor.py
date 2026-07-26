"""
URL feature extraction module.

Reproduces, as closely as possible, the 30 features of the UCI "Phishing
Websites" dataset (Mohammad, Thabtah & McCluskey, 2014) starting from a raw
URL rather than pre-labelled dataset rows. This is what lets the trained
Random Forest model (trained on the UCI data — see model/train.py) be applied
to a URL a user pastes into the API/extension at inference time.

Encoding convention (matches the original dataset / bachelor thesis):
    -1 -> feature suggests PHISHING
     0 -> feature is SUSPICIOUS / neutral
     1 -> feature suggests LEGITIMATE

Every feature falls into one of three buckets, called out with a comment at
each function:

  [URL-ONLY]   Computed purely by parsing the URL string. Fast, no network,
               always available.
  [LIVE]       Computed via a real-time network call (DNS, TLS handshake,
               WHOIS, HTTP GET + HTML parsing). Best-effort with a timeout;
               falls back to a documented neutral/legitimate default if the
               host is unreachable, blocks scraping, or the lookup times out.
  [APPROXIMATED] The original UCI feature depended on a third-party service
               that not longer offers a free public API (Alexa web traffic,
               Google PageRank, Google index count, backlink counters) or on
               a maintained blacklist feed we don't have access to
               (Statistical_report's PhishTank/StopBadware lists). These are
               approximated with a light local heuristic or a constant
               "assume legitimate" default so they don't inject noise, and
               are listed in APPROXIMATED_FEATURES so callers (e.g. the API)
               can disclose that to the client.
"""

from __future__ import annotations

import re
import socket
import ssl
from dataclasses import dataclass, field
from datetime import datetime, timezone
from urllib.parse import urlparse

import requests
import tldextract
import whois
from bs4 import BeautifulSoup

# Column order MUST match the UCI arff attribute order (minus "Result"),
# since that is the column order the model was trained on.
FEATURE_ORDER = [
    "having_IP_Address",
    "URL_Length",
    "Shortining_Service",
    "having_At_Symbol",
    "double_slash_redirecting",
    "Prefix_Suffix",
    "having_Sub_Domain",
    "SSLfinal_State",
    "Domain_registeration_length",
    "Favicon",
    "port",
    "HTTPS_token",
    "Request_URL",
    "URL_of_Anchor",
    "Links_in_tags",
    "SFH",
    "Submitting_to_email",
    "Abnormal_URL",
    "Redirect",
    "on_mouseover",
    "RightClick",
    "popUpWidnow",
    "Iframe",
    "age_of_domain",
    "DNSRecord",
    "web_traffic",
    "Page_Rank",
    "Google_Index",
    "Links_pointing_to_page",
    "Statistical_report",
]

# Features whose value is a local heuristic / constant fallback rather than a
# genuine real-time measurement, because the original data source is dead,
# paid, or not scrape-able. Exposed so API consumers know which contributions
# to trust less.
APPROXIMATED_FEATURES = [
    "web_traffic",
    "Page_Rank",
    "Google_Index",
    "Links_pointing_to_page",
    "Statistical_report",
]

_SHORTENERS = {
    "bit.ly", "goo.gl", "shorte.st", "go2l.ink", "x.co", "ow.ly", "t.co",
    "tinyurl.com", "tr.im", "is.gd", "cli.gs", "yfrog.com", "migre.me",
    "ff.im", "tiny.cc", "url4.eu", "twit.ac", "su.pr", "twurl.nl",
    "snipurl.com", "short.to", "budurl.com", "ping.fm", "post.ly",
    "just.as", "bkite.com", "snipr.com", "fic.kr", "loopt.us", "doiop.com",
    "twitthis.com", "htxt.it", "aka.ms", "buff.ly", "rebrand.ly", "cutt.ly",
}

_SUSPICIOUS_TLDS = {
    "tk", "ml", "ga", "cf", "gq", "xyz", "top", "work", "click", "loan",
    "review", "country", "kim", "science", "party", "gdn",
}

_TRUSTED_CA_KEYWORDS = (
    "digicert", "let's encrypt", "letsencrypt", "sectigo", "comodo",
    "godaddy", "globalsign", "geotrust", "google trust services",
    "amazon", "microsoft", "entrust", "thawte", "verisign", "ca cert",
    "identrust", "usertrust",
)

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36 "
        "PhishingDetectorBot/1.0"
    )
}


@dataclass
class ExtractionResult:
    url: str
    features: dict = field(default_factory=dict)
    notes: list = field(default_factory=list)  # human-readable caveats (timeouts, blocked fetch, etc.)

    def as_ordered_list(self) -> list:
        return [self.features[name] for name in FEATURE_ORDER]


class URLFeatureExtractor:
    """Extracts UCI-equivalent phishing features from a raw URL."""

    def __init__(self, timeout: float = 5.0, fetch_remote: bool = True):
        self.timeout = timeout
        self.fetch_remote = fetch_remote

    def extract(self, url: str) -> ExtractionResult:
        url = url.strip()
        if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", url):
            url = "http://" + url  # assume scheme if user pasted a bare domain

        parsed = urlparse(url)
        ext = tldextract.extract(url)
        hostname = parsed.hostname or ""
        registered_domain = _registered_domain(ext) or hostname

        result = ExtractionResult(url=url)
        f = result.features

        # ---- URL-only features (always available) ----
        f["having_IP_Address"] = self._having_ip_address(hostname)
        f["URL_Length"] = self._url_length(url)
        f["Shortining_Service"] = self._shortening_service(hostname)
        f["having_At_Symbol"] = self._having_at_symbol(url)
        f["double_slash_redirecting"] = self._double_slash_redirecting(url, parsed)
        f["Prefix_Suffix"] = self._prefix_suffix(ext.domain)
        f["having_Sub_Domain"] = self._having_sub_domain(ext)
        f["port"] = self._port(parsed)
        f["HTTPS_token"] = self._https_token(ext.domain, ext.subdomain)

        # ---- Live network features (best-effort, degrade gracefully) ----
        if self.fetch_remote:
            f["SSLfinal_State"] = self._ssl_final_state(hostname, parsed.scheme, result.notes)
            f["Domain_registeration_length"], f["age_of_domain"], whois_domain = (
                self._whois_features(registered_domain, result.notes)
            )
            f["DNSRecord"] = self._dns_record(hostname, result.notes)
            f["Abnormal_URL"] = self._abnormal_url(hostname, whois_domain, f["DNSRecord"])
            html, final_url, redirect_count = self._fetch_page(url, result.notes)
        else:
            # No network calls at all: SSL/WHOIS/DNS/HTML-derived features fall back to
            # URL-only defaults. Scheme is still visible in the URL string, so http(s) is
            # still used for SSLfinal_State; everything else defaults to "no evidence found".
            result.notes.append(
                "fetch_remote=False: SSL/WHOIS/DNS/HTML features use offline URL-only defaults."
            )
            f["SSLfinal_State"] = 0 if parsed.scheme == "https" else -1
            f["Domain_registeration_length"] = 1
            f["age_of_domain"] = 1
            f["DNSRecord"] = 1
            f["Abnormal_URL"] = 1
            html, final_url, redirect_count = None, url, 0

        f["Redirect"] = 1 if redirect_count >= 2 else 0
        soup = BeautifulSoup(html, "html.parser") if html else None

        f["Favicon"] = self._favicon(soup, final_url, registered_domain)
        f["Request_URL"] = self._request_url(soup, final_url, registered_domain)
        f["URL_of_Anchor"] = self._url_of_anchor(soup, final_url, registered_domain)
        f["Links_in_tags"] = self._links_in_tags(soup, final_url, registered_domain)
        f["SFH"] = self._sfh(soup, registered_domain)
        f["Submitting_to_email"] = self._submitting_to_email(soup)
        f["on_mouseover"] = self._on_mouseover(html)
        f["RightClick"] = self._right_click(html)
        f["popUpWidnow"] = self._popup_window(html)
        f["Iframe"] = self._iframe(soup)

        # ---- Approximated features (dead/paid third-party data sources) ----
        f["web_traffic"] = 0  # Alexa Rank API (original source) was discontinued in 2022; no free equivalent
        f["Page_Rank"] = 1  # Google Toolbar PageRank API discontinued in 2016; assume neutral/legitimate
        f["Google_Index"] = 1  # scraping Google's index count violates ToS; assume indexed/legitimate
        f["Links_pointing_to_page"] = 0  # backlink count needs a paid SEO API (Ahrefs/Moz/Majestic); neutral default
        f["Statistical_report"] = self._statistical_report(hostname, registered_domain)

        # Guarantee full, correctly-ordered, int-typed feature vector.
        for name in FEATURE_ORDER:
            f[name] = int(f.get(name, 0))

        return result

    # ------------------------------------------------------------------
    # URL-only features
    # ------------------------------------------------------------------

    @staticmethod
    def _having_ip_address(hostname: str) -> int:
        # [URL-ONLY] IPv4 (or IPv4-in-hex/octal-ish) literal instead of a domain name is a classic phishing tell.
        ipv4 = r"^(\d{1,3}\.){3}\d{1,3}$"
        ipv6 = r"^[0-9a-fA-F:]+:[0-9a-fA-F:]+$"
        if re.match(ipv4, hostname) or re.match(ipv6, hostname):
            return -1
        return 1

    @staticmethod
    def _url_length(url: str) -> int:
        # [URL-ONLY] thresholds from the original UCI feature definition.
        length = len(url)
        if length < 54:
            return 1
        if length <= 75:
            return 0
        return -1

    @staticmethod
    def _shortening_service(hostname: str) -> int:
        # [URL-ONLY] known URL-shortener domains.
        host = hostname.lower()
        return -1 if host in _SHORTENERS else 1

    @staticmethod
    def _having_at_symbol(url: str) -> int:
        # [URL-ONLY] '@' before the host makes browsers ignore everything before it.
        return -1 if "@" in url else 1

    @staticmethod
    def _double_slash_redirecting(url: str, parsed) -> int:
        # [URL-ONLY] extra "//" appearing after the protocol position signals a redirect trick.
        path_and_beyond = url[len(parsed.scheme) + 3:] if parsed.scheme else url
        return -1 if "//" in path_and_beyond else 1

    @staticmethod
    def _prefix_suffix(domain: str) -> int:
        # [URL-ONLY] hyphens in the registrable domain (e.g. paypal-secure.com) are a common impersonation trick.
        return -1 if domain and "-" in domain else 1

    @staticmethod
    def _having_sub_domain(ext) -> int:
        # [URL-ONLY] count dot-separated subdomain labels (ignore a leading "www").
        sub = ext.subdomain
        if sub.startswith("www."):
            sub = sub[4:]
        elif sub == "www":
            sub = ""
        if sub == "":
            return 1
        dots = sub.count(".") + 1
        if dots == 1:
            return 0
        return -1

    @staticmethod
    def _port(parsed) -> int:
        # [URL-ONLY, approximated] original feature probes several ports via raw sockets;
        # here we only check whether the URL explicitly specifies a non-standard port.
        try:
            port = parsed.port
        except ValueError:
            return -1
        if port is None:
            return 1
        return 1 if port in (80, 443) else -1

    @staticmethod
    def _https_token(domain: str, subdomain: str) -> int:
        # [URL-ONLY] "https" spelled out as part of the hostname (e.g. https-login.com) is a trick, not real TLS.
        combined = f"{subdomain}.{domain}".lower()
        return -1 if "https" in combined else 1

    # ------------------------------------------------------------------
    # Live network features
    # ------------------------------------------------------------------

    def _ssl_final_state(self, hostname: str, scheme: str, notes: list) -> int:
        # [LIVE] TLS handshake: no HTTPS at all -> phishing; HTTPS with a
        # certificate from a widely-trusted CA -> legitimate; HTTPS but
        # untrusted/self-signed/unverifiable -> suspicious.
        if scheme != "https" and not hostname:
            return -1
        try:
            ctx = ssl.create_default_context()
            with socket.create_connection((hostname, 443), timeout=self.timeout) as sock:
                with ctx.wrap_socket(sock, server_hostname=hostname) as ssock:
                    cert = ssock.getpeercert()
            issuer = " ".join(
                v for part in cert.get("issuer", []) for (_, v) in part
            ).lower()
            not_after = datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
            trusted_ca = any(kw in issuer for kw in _TRUSTED_CA_KEYWORDS)
            valid_for_days = (not_after - datetime.now(timezone.utc)).days
            if trusted_ca and valid_for_days > 0:
                return 1
            return 0
        except ssl.SSLCertVerificationError:
            notes.append("TLS certificate failed verification (untrusted/self-signed/expired).")
            return -1
        except Exception as exc:  # noqa: BLE001 - any network failure just degrades the signal
            notes.append(f"Could not complete TLS handshake ({exc.__class__.__name__}); treated as no-HTTPS.")
            return -1 if scheme != "https" else 0

    def _whois_features(self, registered_domain: str, notes: list):
        # [LIVE] domain registration length (>=1 year -> legit) and age (>=6 months -> legit).
        if not registered_domain:
            return -1, -1, None
        try:
            w = whois.whois(registered_domain)
            creation = _naive(_first(w.creation_date))
            expiration = _naive(_first(w.expiration_date))
            now = datetime.now()

            reg_len_feature = -1
            if expiration and creation:
                days = (expiration - creation).days
                reg_len_feature = 1 if days >= 365 else -1

            age_feature = -1
            if creation:
                age_days = (now - creation).days
                age_feature = 1 if age_days >= 180 else -1

            domain_name = _first(w.domain_name)
            if isinstance(domain_name, list):
                domain_name = domain_name[0] if domain_name else None
            return reg_len_feature, age_feature, (domain_name or registered_domain)
        except Exception as exc:  # noqa: BLE001
            notes.append(f"WHOIS lookup failed ({exc.__class__.__name__}); registration length/age unavailable.")
            return -1, -1, None

    def _dns_record(self, hostname: str, notes: list) -> int:
        # [LIVE] a domain with no resolvable DNS record cannot legitimately host anything.
        if not hostname:
            return -1
        try:
            socket.setdefaulttimeout(self.timeout)
            socket.gethostbyname(hostname)
            return 1
        except Exception as exc:  # noqa: BLE001
            notes.append(f"DNS resolution failed ({exc.__class__.__name__}).")
            return -1

    @staticmethod
    def _abnormal_url(hostname: str, whois_domain: str | None, dns_record: int) -> int:
        # [LIVE, approximated] original feature compares the URL host against the WHOIS-registered
        # identity; if WHOIS is unavailable we fall back to "resolves via DNS" as the legitimacy signal.
        if whois_domain:
            return 1 if whois_domain.lower() in hostname.lower() or hostname.lower() in whois_domain.lower() else -1
        return 1 if dns_record == 1 else -1

    def _fetch_page(self, url: str, notes: list):
        try:
            resp = requests.get(
                url, headers=_HEADERS, timeout=self.timeout,
                allow_redirects=True,
            )
            return resp.text, resp.url, len(resp.history)
        except Exception as exc:  # noqa: BLE001
            notes.append(f"Could not fetch page content ({exc.__class__.__name__}); HTML-based features use neutral defaults.")
            return None, url, 0

    @staticmethod
    def _favicon(soup, base_url: str, registered_domain: str) -> int:
        # [LIVE] favicon served from a different domain than the page itself.
        if soup is None:
            return 1
        link = soup.find("link", rel=lambda v: v and "icon" in v.lower())
        href = link.get("href") if link else None
        if not href:
            return 1
        return 1 if _same_site(href, base_url, registered_domain) else -1

    @staticmethod
    def _request_url(soup, base_url: str, registered_domain: str) -> int:
        # [LIVE] % of embedded resources (img/audio/video/embed) loaded from a foreign domain.
        if soup is None:
            return 1
        tags = soup.find_all(["img", "audio", "video", "embed", "source"])
        return _external_ratio_feature(tags, "src", base_url, registered_domain)

    @staticmethod
    def _url_of_anchor(soup, base_url: str, registered_domain: str) -> int:
        # [LIVE] % of <a href> links that point off-site or nowhere ("#", "javascript:void(0)").
        if soup is None:
            return 1
        anchors = soup.find_all("a")
        total = 0
        suspicious = 0
        for a in anchors:
            href = a.get("href")
            if not href:
                continue
            total += 1
            h = href.strip().lower()
            if h in ("#", "") or h.startswith("javascript:") or h.startswith("mailto:"):
                suspicious += 1
            elif not _same_site(href, base_url, registered_domain):
                suspicious += 1
        if total == 0:
            return 1
        ratio = suspicious / total
        if ratio < 0.31:
            return 1
        if ratio <= 0.67:
            return 0
        return -1

    @staticmethod
    def _links_in_tags(soup, base_url: str, registered_domain: str) -> int:
        # [LIVE] % of <link>/<script>/<meta> resources pointing off-site.
        if soup is None:
            return 1
        tags = soup.find_all(["link", "script", "meta"])
        elements = []
        for t in tags:
            src = t.get("href") or t.get("src") or t.get("content")
            if src:
                elements.append((t, src))
        if not elements:
            return 1
        foreign = sum(1 for _, src in elements if not _same_site(src, base_url, registered_domain))
        ratio = foreign / len(elements)
        if ratio < 0.31:
            return 1
        if ratio <= 0.67:
            return 0
        return -1

    @staticmethod
    def _sfh(soup, registered_domain: str) -> int:
        # [LIVE] Server Form Handler: blank action, or action pointing to a foreign domain.
        if soup is None:
            return 1
        forms = soup.find_all("form")
        if not forms:
            return 1
        worst = 1
        for form in forms:
            action = (form.get("action") or "").strip().lower()
            if action in ("", "about:blank"):
                worst = min(worst, -1)
            else:
                ext = tldextract.extract(action)
                if _registered_domain(ext) and _registered_domain(ext) != registered_domain:
                    worst = min(worst, 0)
        return worst

    @staticmethod
    def _submitting_to_email(soup) -> int:
        # [LIVE] form submits directly to an email address instead of a server endpoint.
        if soup is None:
            return 1
        for form in soup.find_all("form"):
            action = (form.get("action") or "")
            if "mailto:" in action.lower():
                return -1
        html = str(soup)
        if "mail(" in html:
            return -1
        return 1

    @staticmethod
    def _on_mouseover(html: str | None) -> int:
        # [LIVE] JS that rewrites the status bar on mouseover (fake link preview) is a classic phishing trick.
        if not html:
            return 1
        return -1 if re.search(r"onmouseover\s*=\s*[\"'].*window\.status", html, re.IGNORECASE) else 1

    @staticmethod
    def _right_click(html: str | None) -> int:
        # [LIVE] disabling right-click hides "view source" / "inspect" from casual users.
        if not html:
            return 1
        return -1 if re.search(r"event\.button\s*==\s*2", html) else 1

    @staticmethod
    def _popup_window(html: str | None) -> int:
        # [LIVE] popup windows containing text fields (typically fake login prompts).
        if not html:
            return 1
        return -1 if re.search(r"window\.open\s*\(", html) and re.search(r"<input", html, re.IGNORECASE) else 1

    @staticmethod
    def _iframe(soup) -> int:
        # [LIVE] (near-)invisible iframes are used to overlay fake content.
        if soup is None:
            return 1
        for frame in soup.find_all("iframe"):
            style = (frame.get("style") or "").replace(" ", "").lower()
            if frame.get("frameborder") == "0" or "border:0" in style or "display:none" in style:
                return -1
        return 1 if not soup.find_all("iframe") else -1

    @staticmethod
    def _statistical_report(hostname: str, registered_domain: str) -> int:
        # [APPROXIMATED] the original feature checks the host/IP against PhishTank & StopBadware
        # blacklists, which require a registered feed. As a light local stand-in we flag hosts
        # on TLDs disproportionately abused for phishing (per Spamhaus/APWG TLD abuse reports).
        tld = registered_domain.rsplit(".", 1)[-1].lower() if registered_domain else ""
        return -1 if tld in _SUSPICIOUS_TLDS else 1


def _external_ratio_feature(tags, attr: str, base_url: str, registered_domain: str) -> int:
    urls = [t.get(attr) for t in tags if t.get(attr)]
    if not urls:
        return 1
    foreign = sum(1 for u in urls if not _same_site(u, base_url, registered_domain))
    ratio = foreign / len(urls)
    if ratio < 0.22:
        return 1
    if ratio <= 0.61:
        return 0
    return -1


def _first(value):
    if isinstance(value, list):
        return value[0] if value else None
    return value


def _naive(dt: datetime | None) -> datetime | None:
    if dt is not None and dt.tzinfo is not None:
        return dt.replace(tzinfo=None)
    return dt


def _same_site(link: str, base_url: str, registered_domain: str) -> bool:
    if not link:
        return True
    if link.startswith("data:"):
        return True
    if link.startswith("/") or not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", link):
        return True  # relative link -> same site
    ext = tldextract.extract(link)
    link_domain = _registered_domain(ext)
    if not link_domain:
        return True
    return link_domain == registered_domain


def _registered_domain(ext) -> str:
    return getattr(ext, "top_domain_under_public_suffix", None) or ext.registered_domain
