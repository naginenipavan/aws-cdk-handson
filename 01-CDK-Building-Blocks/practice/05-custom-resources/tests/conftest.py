import os

# boto3 needs a region when the handler module is imported
os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
