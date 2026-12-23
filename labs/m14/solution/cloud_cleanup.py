"""Clean up orphaned scratch objects. A dry run unless --apply is given."""
import argparse
import sys

from botocore.exceptions import BotoCoreError, ClientError

from cloud_inventory import BUCKET, list_objects, make_client


def get_tags(client, key):
    """Tags are not in the listing; read them one object at a time."""
    response = client.get_object_tagging(Bucket=BUCKET, Key=key)
    return {tag["Key"]: tag["Value"] for tag in response["TagSet"]}


def decide(tags):
    """Return (action, reason) for one object. The protection rule is checked first."""
    if tags.get("keep") == "true":
        return "KEEP", "tag keep=true"
    state = tags.get("state", "unknown")
    if state == "orphaned":
        return "DELETE", "state=orphaned"
    return "SKIP", f"state={state}"


def build_plan(client, only_key=None):
    """One entry per object, sorted by target."""
    plan = []
    for obj in list_objects(client):
        if only_key is not None and obj["Key"] != only_key:
            continue
        action, reason = decide(get_tags(client, obj["Key"]))
        plan.append({"action": action, "target": obj["Key"], "reason": reason})
    return sorted(plan, key=lambda entry: entry["target"])


def apply_plan(client, plan):
    """Delete the DELETE entries. Protection is checked again just before each delete."""
    deleted = 0
    for entry in plan:
        if entry["action"] != "DELETE":
            continue
        if decide(get_tags(client, entry["target"]))[0] != "DELETE":
            continue
        client.delete_object(Bucket=BUCKET, Key=entry["target"])
        deleted += 1
    return deleted


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="delete the planned objects")
    parser.add_argument("--key", help="plan only this one object key")
    args = parser.parse_args()

    try:
        client = make_client()
        plan = build_plan(client, args.key)
        if args.key is not None and not plan:
            print(f"error: no object with key {args.key}", file=sys.stderr)
            return 2
        counts = {name: sum(e["action"] == name for e in plan) for name in ("DELETE", "KEEP", "SKIP")}

        print(f"plan for bucket {BUCKET} ({'apply' if args.apply else 'dry run'})")
        for entry in plan:
            if entry["action"] != "SKIP":
                print(f"{entry['action']:<7} {entry['target']}  {entry['reason']}")
        print(f"summary : {counts['DELETE']} DELETE, {counts['KEEP']} KEEP, {counts['SKIP']} SKIP")

        if args.key is not None and plan[0]["action"] == "KEEP":
            print(f"refused : {args.key} is protected by keep=true; --apply cannot override it")
            return 1
        if not args.apply:
            print(f"dry run : nothing changed. Run again with --apply to delete {counts['DELETE']} objects.")
            return 0
        deleted = apply_plan(client, plan)
        print(f"applied : deleted {deleted} objects." if deleted else "applied : nothing to delete.")
        return 0
    except (BotoCoreError, ClientError) as err:
        print(f"error: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
