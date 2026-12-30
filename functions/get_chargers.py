
from boto3.dynamodb.conditions import Key

from functions.db import table
from functions.responses import json_response
from functions.towns import normalize_town


def handler(event, context):
    print("Query params:", event.get("queryStringParameters"))

    params = event.get("queryStringParameters") or {}
    town = normalize_town(params.get("town"))

    if town:
        # Pretraga punjača za jedan grad preko GSI indeksa.
        result = table.query(
            IndexName="TownIndex",
            KeyConditionExpression=Key("town").eq(town),
        )
    else:
        # Prikaz svih punjača u Srbiji.
        # Nastavljamo Scan dok ne pročitamo sve stranice tabele.
        items = []
        scan_kwargs = {}

        while True:
            result = table.scan(**scan_kwargs)
            items.extend(result["Items"])

            if "LastEvaluatedKey" not in result:
                break

            scan_kwargs["ExclusiveStartKey"] = result["LastEvaluatedKey"]

        result = {
            "Items": items,
            "Count": len(items),
        }

    print("Count:", result["Count"])

    return json_response(
        200,
        {
            "count": result["Count"],
            "chargers": result["Items"],
        },
    )
