"""Seed only new buckets in the dedicated local MinIO instance."""
import json
import os
from pathlib import Path

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

HOST = "127.0.0.1:9000"
KEY = "students_fake.csv"
SAMPLE = (Path(__file__).resolve().parents[1] / "data" / KEY).read_bytes()
BUCKETS = {
    "data-private": None,
    "data-public-read": "s3:GetObject",
    "data-public-write": "s3:PutObject",
}


def admin():
    return boto3.client(
        "s3", endpoint_url=f"http://{HOST}", region_name="us-east-1",
        aws_access_key_id=os.environ["MINIO_ROOT_USER"],
        aws_secret_access_key=os.environ["MINIO_ROOT_PASSWORD"],
        config=Config(proxies={}, connect_timeout=3, read_timeout=5,
                      retries={"max_attempts": 0}, s3={"addressing_style": "path"}),
    )


def policy(bucket, action):
    return {"Version": "2012-10-17", "Statement": [{
        "Effect": "Allow", "Principal": {"AWS": ["*"]},
        "Action": [action], "Resource": [f"arn:aws:s3:::{bucket}/*"],
    }]}


def check_policy(client, bucket, action):
    try:
        actual = json.loads(client.get_bucket_policy(Bucket=bucket)["Policy"])
    except ClientError as error:
        code = error.response["Error"]["Code"]
        print(bucket, "get_bucket_policy", code)
        if action is None and code == "NoSuchBucketPolicy":
            return
        raise
    print(bucket, "get_bucket_policy", actual)
    for statement in actual["Statement"]:
        if statement.get("Sid") == "":
            del statement["Sid"]
    if not action or actual["Statement"] != policy(bucket, action)["Statement"]:
        raise SystemExit(f"{bucket}: unexpected policy")


def main():
    client = admin()
    existing = {entry["Name"] for entry in client.list_buckets()["Buckets"]}
    if existing - BUCKETS.keys():
        raise SystemExit("Unexpected buckets. Use a dedicated LAB volume.")
    for bucket, action in BUCKETS.items():
        if bucket not in existing:
            client.create_bucket(Bucket=bucket)
            client.put_object(Bucket=bucket, Key=KEY, Body=SAMPLE, ContentType="text/csv")
            if action:
                client.put_bucket_policy(Bucket=bucket, Policy=json.dumps(policy(bucket, action)))
        check_policy(client, bucket, action)
        if client.get_object(Bucket=bucket, Key=KEY)["Body"].read() != SAMPLE:
            raise SystemExit(f"{bucket}: unexpected sample")
        print(bucket, "admin GET", KEY, "PASS")


if __name__ == "__main__":
    try:
        main()
    except (BotoCoreError, ClientError, KeyError) as error:
        raise SystemExit(f"LAB init failed: {error}") from None
