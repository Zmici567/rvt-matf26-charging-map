import json
import os
import urllib.parse
import urllib.request
from decimal import Decimal

from functions.db import table
from functions.towns import town_from_address

OCM_URL = "https://api.openchargemap.io/v3/poi"


def fetch_chargers():
    """Downloads every charger in Serbia from Open Charge Map, as a list of dicts."""
    # The same parameters as the curl call in the README. The key comes from .env through serverless.yml:
    # never write it into the code, and never print this URL (it would end up in the logs).
    params = {
        "key": os.environ["OCM_API_KEY"],
        "countrycode": "RS",
        "maxresults": 5000,
        "compact": "true",
        "verbose": "false",
    }
    url = f"{OCM_URL}?{urllib.parse.urlencode(params)}"

    # OCM refuses Python's default User-Agent with 403, so we send our own.
    request = urllib.request.Request(url, headers={"User-Agent": "ev-chargers-matf/1.0"})

    with urllib.request.urlopen(request) as response:
        return json.load(response)


def to_item(charger):
    """One OCM charger (see docs/ocm-primer.json) -> one item for our DynamoDB table."""
    address = charger.get("AddressInfo") or {}
    latitude = address.get("Latitude")
    longitude = address.get("Longitude")

    item = {
        "chargerId": str(charger["ID"]),
        "town": town_from_address(address),
        "townRaw": address.get("Town"),
        "title": address.get("Title"),
        "addressLine1": address.get("AddressLine1"),
        "postcode": address.get("Postcode"),
        # boto3 refuses Python floats: DynamoDB numbers must be Decimal(str(value)).
        "latitude": Decimal(str(latitude)) if latitude is not None else None,
        "longitude": Decimal(str(longitude)) if longitude is not None else None,
        "numberOfPoints": charger.get("NumberOfPoints"),
        "isRecentlyVerified": charger.get("IsRecentlyVerified"),
    }

    # Leave out what's missing: DynamoDB refuses "" as an index key (town is TownIndex's key),
    # and the page shows "N/A" for anything that isn't there.
    return {key: value for key, value in item.items() if value not in (None, "")}


def handler(event, context):
    chargers = fetch_chargers()

    # batch_writer() collects the items and sends them with BatchWriteItem, many at once.
    with table.batch_writer() as batch:
        for charger in chargers:
            batch.put_item(Item=to_item(charger))

    print("Synced chargers:", len(chargers))

    return {"synced": len(chargers)}
