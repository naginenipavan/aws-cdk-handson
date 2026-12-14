from greeting import make_greeting


def lambda_handler(event, context):
    name = (event or {}).get("name", "world")
    return {"statusCode": 200, "body": make_greeting(name)}
