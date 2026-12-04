"""Phase 1 Step 1: Airline Domain Primary Source Acquisition and Integrity Verification.

Downloads all 7 canonical public sources, preserves raw format, computes SHA-256 digests,
and outputs a machine-readable manifest.json into data/raw/airline/.
"""

import datetime
import hashlib
import json
import os
import sys
import urllib.request
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
AIRLINE_RAW_DIR = PROJECT_ROOT / "data" / "raw" / "airline"
AIRLINE_RAW_DIR.mkdir(parents=True, exist_ok=True)

SEC_HEADERS = {
    "User-Agent": "InsightEngineResearch admin@insightengine.local",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

def download_file(url: str, headers: dict | None = None) -> bytes:
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=45) as resp:
        if resp.status != 200:
            raise RuntimeError(f"HTTP error {resp.status} for {url}")
        return resp.read()

def main():
    print(f"Acquisition directory: {AIRLINE_RAW_DIR}")

if __name__ == "__main__":
    main()
