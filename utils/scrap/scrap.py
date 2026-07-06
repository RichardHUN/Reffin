"""
Fetch country names and their top-tier football leagues/cups into a single JSON file.

Sources:
- Countries: https://api.restcountries.com/countries/v5  (REST Countries v5 API)
- Leagues/Cups: https://v3.football.api-sports.io/leagues  (API-Football v3)

Requirements:
    pip install requests python-dotenv --break-system-packages

.env file (same directory) must contain:
    RESTCOUNTRIES_API_KEY=...      # only if your restcountries plan requires a key; v5 public usually doesn't
    API_FOOTBALL_KEY=...           # your x-apisports-key value

Output:
    leagues_by_country.json
"""

import os
import json
import time
import random
import re
import unicodedata
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import requests
from dotenv import load_dotenv

load_dotenv()

API_FOOTBALL_KEY = os.getenv("API_FOOTBALL_KEY")
if not API_FOOTBALL_KEY:
    raise RuntimeError("Missing API_FOOTBALL_KEY in .env")

RESTCOUNTRIES_API_KEY = os.getenv("RESTCOUNTRIES_API_KEY")

RESTCOUNTRIES_URL = "https://api.restcountries.com/countries/v5"
API_FOOTBALL_BASE = "https://v3.football.api-sports.io"

OUTPUT_FILE = "leagues_by_country.json"


def _env_float(name, default):
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return float(value)
    except ValueError:
        return default


def _env_int(name, default):
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError:
        return default


FOOTBALL_MIN_INTERVAL_SECONDS = _env_float("FOOTBALL_MIN_INTERVAL_SECONDS", 1.2)
FOOTBALL_MAX_INTERVAL_SECONDS = _env_float("FOOTBALL_MAX_INTERVAL_SECONDS", 20.0)
FOOTBALL_MAX_RETRIES = _env_int("FOOTBALL_MAX_RETRIES", 5)
FOOTBALL_BACKOFF_BASE_SECONDS = _env_float("FOOTBALL_BACKOFF_BASE_SECONDS", 1.0)
FOOTBALL_BACKOFF_CAP_SECONDS = _env_float("FOOTBALL_BACKOFF_CAP_SECONDS", 60.0)
FOOTBALL_JITTER_SECONDS = _env_float("FOOTBALL_JITTER_SECONDS", 0.3)
FOOTBALL_REQUEST_TIMEOUT_SECONDS = _env_float("FOOTBALL_REQUEST_TIMEOUT_SECONDS", 30.0)
FOOTBALL_ADAPTIVE_SLOWDOWN_MULTIPLIER = _env_float(
    "FOOTBALL_ADAPTIVE_SLOWDOWN_MULTIPLIER", 1.5
)
SAMPLE_COUNTRIES_LIMIT = _env_int("SAMPLE_COUNTRIES_LIMIT", 0)

RETRY_STATUS_CODES = {429, 500, 502, 503, 504}

# Common country aliases where provider naming differs.
COUNTRY_ALIASES = {
    "bolivia": "Bolivia",
    "brunei": "Brunei Darussalam",
    "cape verde": "Cape Verde",
    "congo": "Congo",
    "cote d ivoire": "Ivory Coast",
    "czechia": "Czech-Republic",
    "laos": "Laos",
    "micronesia": "Micronesia",
    "moldova": "Moldova",
    "north korea": "North-Korea",
    "palestine": "Palestine",
    "russia": "Russia",
    "south korea": "South-Korea",
    "syria": "Syria",
    "tanzania": "Tanzania",
    "timor leste": "Timor-Leste",
    "united states": "USA",
    "vatican city": "Vatican City",
    "venezuela": "Venezuela",
    "viet nam": "Vietnam",
}


def _normalize_name(name):
    text = unicodedata.normalize("NFKD", name)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())


def _parse_retry_after(value):
    if not value:
        return None

    value = value.strip()
    if value.isdigit():
        return max(0.0, float(value))

    try:
        retry_dt = parsedate_to_datetime(value)
        if retry_dt.tzinfo is None:
            retry_dt = retry_dt.replace(tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        return max(0.0, (retry_dt - now).total_seconds())
    except Exception:
        return None


class FootballApiClient:
    def __init__(self, api_key):
        self.session = requests.Session()
        self.session.headers.update({"x-apisports-key": api_key})
        self.last_request_ts = 0.0
        self.min_interval = max(0.1, FOOTBALL_MIN_INTERVAL_SECONDS)
        self.current_interval = self.min_interval

    def _pace(self):
        now = time.monotonic()
        elapsed = now - self.last_request_ts
        wait = self.current_interval - elapsed
        if wait > 0:
            time.sleep(wait)
        self.last_request_ts = time.monotonic()

    def _compute_backoff(self, attempt_number):
        raw = FOOTBALL_BACKOFF_BASE_SECONDS * (2 ** (attempt_number - 1))
        capped = min(raw, FOOTBALL_BACKOFF_CAP_SECONDS)
        jitter = random.uniform(0.0, max(0.0, FOOTBALL_JITTER_SECONDS))
        return capped + jitter

    def _slow_down(self):
        self.current_interval = min(
            FOOTBALL_MAX_INTERVAL_SECONDS,
            self.current_interval * max(1.0, FOOTBALL_ADAPTIVE_SLOWDOWN_MULTIPLIER),
        )

    def _recover_speed(self):
        self.current_interval = max(self.min_interval, self.current_interval * 0.95)

    def get_json(self, endpoint, params=None):
        url = f"{API_FOOTBALL_BASE}{endpoint}"

        for attempt in range(1, FOOTBALL_MAX_RETRIES + 2):
            self._pace()
            try:
                response = self.session.get(
                    url,
                    params=params,
                    timeout=FOOTBALL_REQUEST_TIMEOUT_SECONDS,
                )
            except requests.RequestException:
                if attempt > FOOTBALL_MAX_RETRIES:
                    raise
                time.sleep(self._compute_backoff(attempt))
                continue

            if response.status_code < 400:
                self._recover_speed()
                return response.json()

            if response.status_code in RETRY_STATUS_CODES and attempt <= FOOTBALL_MAX_RETRIES:
                retry_after_seconds = _parse_retry_after(response.headers.get("Retry-After"))
                if response.status_code == 429:
                    self._slow_down()

                if retry_after_seconds is None:
                    retry_after_seconds = self._compute_backoff(attempt)
                else:
                    retry_after_seconds += random.uniform(
                        0.0, max(0.0, FOOTBALL_JITTER_SECONDS)
                    )

                time.sleep(retry_after_seconds)
                continue

            response.raise_for_status()

        raise RuntimeError("Unexpected retry flow termination")


def fetch_countries():
    """
    Fetch all country common names from REST Countries v5, handling pagination.
    """
    countries = []
    offset = 0
    limit = 50

    headers = {}
    if RESTCOUNTRIES_API_KEY:
        headers["Authorization"] = f"Bearer {RESTCOUNTRIES_API_KEY}"

    while True:
        params = {
            "response_fields": "names.common",
            "limit": limit,
            "offset": offset,
        }
        resp = requests.get(
            RESTCOUNTRIES_URL,
            headers=headers,
            params=params,
            timeout=FOOTBALL_REQUEST_TIMEOUT_SECONDS,
        )
        resp.raise_for_status()
        payload = resp.json()

        objects = payload["data"]["objects"]
        for obj in objects:
            name = obj.get("names", {}).get("common")
            if name:
                countries.append(name)

        meta = payload["data"]["meta"]
        if not meta.get("more"):
            break
        offset += limit

    return countries


def fetch_supported_football_countries(client):
    payload = client.get_json("/countries")
    names = []
    for item in payload.get("response", []):
        name = item.get("name")
        if name:
            names.append(name)
    return names


def resolve_country_name(country_name, supported_by_key):
    normalized = _normalize_name(country_name)

    if normalized in COUNTRY_ALIASES:
        alias_target = COUNTRY_ALIASES[normalized]
        alias_key = _normalize_name(alias_target)
        if alias_key in supported_by_key:
            return supported_by_key[alias_key]

    return supported_by_key.get(normalized)


def fetch_leagues_for_country(client, country_name):
    """
    Fetch all leagues and cups for a given country name from API-Football v3.
    Returns a list of competition names (League + Cup types), no season data.
    """
    params = {"country": country_name}
    payload = client.get_json("/leagues", params=params)

    names = []
    for item in payload.get("response", []):
        league_info = item.get("league", {})
        name = league_info.get("name")
        if name:
            names.append(name)

    return names


def main():
    print("Fetching country list...")
    countries = fetch_countries()
    countries = sorted(set(countries))
    if SAMPLE_COUNTRIES_LIMIT > 0:
        countries = countries[:SAMPLE_COUNTRIES_LIMIT]
        print(f"  -> sample mode enabled: first {len(countries)} countries")
    print(f"  -> {len(countries)} countries found")

    football_client = FootballApiClient(API_FOOTBALL_KEY)
    supported_names = fetch_supported_football_countries(football_client)
    supported_by_key = {_normalize_name(name): name for name in supported_names}
    print(f"  -> {len(supported_names)} API-Football country names loaded")

    result = {}
    skipped_unmatched = []
    failed = []

    try:
        for i, country in enumerate(countries, start=1):
            print(f"[{i}/{len(countries)}] {country} ...", end=" ")
            mapped_country = resolve_country_name(country, supported_by_key)

            if not mapped_country:
                print("skipped (no API-Football country match)")
                skipped_unmatched.append(country)
                result[country] = []
                continue

            try:
                leagues = fetch_leagues_for_country(football_client, mapped_country)
                result[country] = leagues
                if mapped_country != country:
                    print(f"{len(leagues)} competitions (matched as {mapped_country})")
                else:
                    print(f"{len(leagues)} competitions")
            except requests.HTTPError as e:
                print(f"HTTP error: {e}")
                result[country] = []
                failed.append(country)
            except Exception as e:
                print(f"error: {e}")
                result[country] = []
                failed.append(country)
    except KeyboardInterrupt:
        print("\nInterrupted. Saving partial results...")

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"\nDone. Saved to {OUTPUT_FILE}")
    if skipped_unmatched:
        print(f"Skipped unmatched countries: {len(skipped_unmatched)}")
    if failed:
        print(f"Countries with request failures: {len(failed)}")


if __name__ == "__main__":
    main()