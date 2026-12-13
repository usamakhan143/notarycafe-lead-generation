import re
import requests

headers = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    )
}
url = "https://notarycafe.com/find-a-notary/arizona"
r = requests.get(url, headers=headers, timeout=45)
print("status", r.status_code, "len", len(r.text))
print(r.text[:400].replace("\n", " "))
cf = (
    "Just a moment" in r.text
    or "Performing security verification" in r.text
    or "cf-challenge" in r.text.lower()
)
print("cloudflare_challenge", cf)
hrefs = re.findall(r'href=["\']/?([A-Za-z][A-Za-z0-9._%-]*)["\']', r.text)
print("href_sample", hrefs[:40])
