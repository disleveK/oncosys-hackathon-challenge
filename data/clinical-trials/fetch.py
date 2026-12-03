"""Retrieve the public registry records and verify their frozen protocol hashes.

Each record's fingerprint covers only its protocolSection (the registered protocol:
eligibility criteria, status, dates, arms and so on), serialized canonically. The rest
of the API response is excluded because the registry regenerates it without a record
update: derivedSection.miscInfoModule.versionHolder changes every day, and derived and
results content can be reprocessed at any time.
"""
import csv
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent


def protocol_sha256(blob):
    """SHA-256 of the canonical JSON of the response's protocolSection."""
    protocol = json.loads(blob)["protocolSection"]
    canonical = json.dumps(protocol, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def fetch(manifest, dest):
    dest.mkdir(exist_ok=True)
    changed = []
    for item in csv.DictReader(manifest.open()):
        file = dest / (item["nct_id"] + ".json")
        if file.exists():
            blob = file.read_bytes()
        else:
            with urlopen(item["api_url"], timeout=30) as response:
                blob = response.read()
        record = json.loads(blob)["protocolSection"]
        if record["identificationModule"]["nctId"] != item["nct_id"]:
            raise SystemExit(f"Wrong record: {file}")
        if protocol_sha256(blob) != item["protocol_sha256"]:
            changed.append(item["nct_id"])
            print(f"CHANGED {item['nct_id']}: the registered protocol no longer matches the frozen version")
            continue
        file.write_bytes(blob)
        print(item["nct_id"], record["statusModule"]["lastUpdatePostDateStruct"]["date"],
              len(record["eligibilityModule"]["eligibilityCriteria"]))
    if changed:
        raise SystemExit(f"Registry record changed: {', '.join(changed)}; ask for a refreshed manifest")


if __name__ == "__main__":
    fetch(HERE / "sources.csv", HERE / "raw")
