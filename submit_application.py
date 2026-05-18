import hashlib
import hmac
import json
import os
import sys
import urllib.request
import urllib.error
from datetime import datetime, timezone


SUBMISSION_URL = "https://b12.io/apply/submission"
SIGNING_SECRET = os.environ["B12_SIGNING_SECRET"]


def iso_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def build_payload() -> dict:
    return {
        "timestamp": iso_timestamp(),
        "name": os.environ["APPLICANT_NAME"],
        "email": os.environ["APPLICANT_EMAIL"],
        "resume_link": os.environ["RESUME_LINK"],
        "repository_link": os.environ["REPOSITORY_LINK"],
        "action_run_link": os.environ["ACTION_RUN_LINK"],
    }


def canonical_json(payload: dict) -> bytes:
    return json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")


def create_signature(body: bytes) -> str:
    digest = hmac.new(
        SIGNING_SECRET.encode("utf-8"),
        body,
        hashlib.sha256,
    ).hexdigest()

    return f"sha256={digest}"


def post_submission(body: bytes, signature: str) -> dict:
    request = urllib.request.Request(
        SUBMISSION_URL,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "X-Signature-256": signature,
        },
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            response_body = response.read().decode("utf-8")
            return json.loads(response_body)

    except urllib.error.HTTPError as error:
        print(f"HTTP error: {error.code}", file=sys.stderr)
        print(error.read().decode("utf-8"), file=sys.stderr)
        raise

    except urllib.error.URLError as error:
        print(f"Request failed: {error}", file=sys.stderr)
        raise


def main() -> None:
    payload = build_payload()
    body = canonical_json(payload)
    signature = create_signature(body)

    print("Canonical payload:")
    print(body.decode("utf-8"))

    response = post_submission(body, signature)

    if response.get("success") is True and response.get("receipt"):
        print(f"Receipt: {response['receipt']}")
    else:
        raise RuntimeError(f"Unexpected response: {response}")


if __name__ == "__main__":
    main()