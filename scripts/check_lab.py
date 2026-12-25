"""One-time acceptance checks for the three LAB fixtures."""
from datetime import datetime, timezone
from http.client import HTTPConnection, HTTPException
from uuid import uuid4

from botocore.exceptions import BotoCoreError, ClientError

from init_lab import BUCKETS, HOST, KEY, SAMPLE, admin


def check(client, bucket, method, expected):
    write = method == "PUT"
    key = f"probe-write-{uuid4()}.txt" if write else KEY
    path = f"/{bucket}/{key}"
    connection = HTTPConnection(HOST, timeout=5)
    print(datetime.now(timezone.utc).isoformat(), method, path, "expected", expected)
    cleanup = False
    try:
        connection.request(method, path, body=b"LAB test" if write else None)
        response = connection.getresponse()
        cleanup = write and 200 <= response.status < 300
        data = response.read()
        ok = response.status == expected
        if response.status == 403:
            ok = ok and b"<Code>AccessDenied</Code>" in data
        if not write and response.status == 200:
            ok = ok and data == SAMPLE
        print("actual", response.status, response.getheader("x-amz-request-id"),
              "PASS" if ok else "FAIL")
    except (OSError, HTTPException) as error:
        print("UNKNOWN", error)
        ok = False
    finally:
        connection.close()
        if cleanup:
            try:
                client.delete_object(Bucket=bucket, Key=key)
                print("admin DELETE", path, "PASS")
            except (ClientError, BotoCoreError) as error:
                print("admin DELETE FAIL", path, error)
                ok = False
    return ok


def main():
    write = input("Allow anonymous PUT and admin cleanup in local LAB? [y/N] ").lower() == "y"
    client = admin()
    passed = True
    for bucket, action in BUCKETS.items():
        passed &= check(client, bucket, "GET", 200 if action == "s3:GetObject" else 403)
        if write:
            passed &= check(client, bucket, "PUT", 200 if action == "s3:PutObject" else 403)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
