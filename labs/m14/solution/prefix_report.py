"""Count objects and bytes per prefix with a hand-written continuation-token loop."""
import sys

from cloud_inventory import BUCKET, PAGE_SIZE, make_client

MAX_PAGES = 50


def iter_pages(client):
    """Yield one listing page at a time and stop after MAX_PAGES."""
    token = None
    for _ in range(MAX_PAGES):
        request = {"Bucket": BUCKET, "MaxKeys": PAGE_SIZE}
        if token is not None:
            request["ContinuationToken"] = token
        page = client.list_objects_v2(**request)
        yield page
        if not page["IsTruncated"]:
            return
        token = page["NextContinuationToken"]
    raise RuntimeError(f"stopped after {MAX_PAGES} pages: the listing did not end")


def main():
    client = make_client()
    totals = {}
    pages = 0
    try:
        for page in iter_pages(client):
            pages += 1
            for obj in page.get("Contents", []):
                prefix = obj["Key"].split("/")[0]
                count, size = totals.get(prefix, (0, 0))
                totals[prefix] = (count + 1, size + obj["Size"])
    except RuntimeError as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    print(f"pages   : {pages}")
    for prefix in sorted(totals):
        count, size = totals[prefix]
        print(f"{prefix:<7} : {count} objects, {size} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
