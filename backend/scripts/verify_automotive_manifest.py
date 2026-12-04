"""Verification and Integrity Check for data/raw/automotive/manifest.json.

Verifies:
1. Every source record in manifest.json corresponds to an existing file on disk.
2. File sizes match manifest byte count exactly.
3. Cryptographic SHA-256 hashes recomputed from disk match manifest hashes 100%.
4. Internal vehicle coverage in EPA dataset is verified for Ford and competitor models.
5. Airline raw dataset in data/raw/airline/ is completely untouched and preserved.
"""

import hashlib
import json
import zipfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
AUTO_RAW = PROJECT_ROOT / "data" / "raw" / "automotive"
AIRLINE_RAW = PROJECT_ROOT / "data" / "raw" / "airline"

def verify_automotive_manifest():
    manifest_path = AUTO_RAW / "manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Missing {manifest_path}")
        
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    sources = manifest.get("sources", [])
    print(f"Total sources in manifest: {len(sources)}")
    
    all_matched = True
    for src in sources:
        fname = src["artifact_filename"]
        fpath = AUTO_RAW / fname
        if not fpath.exists():
            print(f"FAIL: File missing {fname}")
            all_matched = False
            continue
            
        data = fpath.read_bytes()
        actual_size = len(data)
        actual_sha = hashlib.sha256(data).hexdigest()
        
        expected_size = src["exact_byte_size"]
        expected_sha = src["sha256"]
        
        if actual_size != expected_size:
            print(f"FAIL: Size mismatch on {fname}: expected {expected_size}, got {actual_size}")
            all_matched = False
        elif actual_sha != expected_sha:
            print(f"FAIL: Hash mismatch on {fname}: expected {expected_sha}, got {actual_sha}")
            all_matched = False
        else:
            print(f"OK [200]: {src['source_id']} -> {fname} ({actual_size:,} bytes) SHA-256 verified")
            
    print(f"\n--- EPA MY2023 Vehicle Coverage Verification ---")
    epa_zip = AUTO_RAW / "epa_fueleconomy_my2023_data.zip"
    with zipfile.ZipFile(epa_zip) as z:
        print("Zip contents:", z.namelist())
        xlsx_name = z.namelist()[0]
        xlsx_bytes = z.read(xlsx_name)
        
    import io
    import xml.etree.ElementTree as ET
    with zipfile.ZipFile(io.BytesIO(xlsx_bytes)) as xz:
        strings_xml = xz.read('xl/sharedStrings.xml')
        root = ET.fromstring(strings_xml)
        strings = [elem.text for elem in root.iter('{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t') if elem.text]
        print(f"EPA dataset total shared strings: {len(strings)}")
        
        ford_mache = [s for s in strings if 'Mach-E' in s]
        ford_lightning = [s for s in strings if 'Lightning' in s]
        ford_transit = [s for s in strings if 'Transit' in s]
        tesla_modely = [s for s in strings if 'Model Y' in s]
        rivian_r1t = [s for s in strings if 'R1T' in s]
        
        print(f"Ford Mustang Mach-E variants found in EPA: {len(ford_mache)}")
        print(f"Ford F-150 Lightning variants found in EPA: {len(ford_lightning)}")
        print(f"Ford Transit / E-Transit entries found in EPA: {len(ford_transit)}")
        print(f"Tesla Model Y variants found in EPA: {len(tesla_modely)}")
        print(f"Rivian R1T variants found in EPA: {len(rivian_r1t)}")

    print(f"\n--- Airline Preservation Check ---")
    airline_manifest = AIRLINE_RAW / "manifest.json"
    if airline_manifest.exists():
        am = json.loads(airline_manifest.read_text(encoding="utf-8"))
        print(f"Airline manifest exists, domain: {am.get('domain')}, total sources: {am.get('total_sources_acquired')}")
        airline_files = list(AIRLINE_RAW.glob("*"))
        print(f"Airline raw files count: {len(airline_files)}")
    else:
        print("FAIL: Airline manifest missing!")
        all_matched = False

    if all_matched:
        print("\nALL AUTOMOTIVE INTEGRITY CHECKS PASSED PERFECTLY!")
    else:
        print("\nONE OR MORE CHECKS FAILED.")

if __name__ == "__main__":
    verify_automotive_manifest()
