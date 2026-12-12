"""A typed field-service experiment decision."""

from dataclasses import dataclass
from typing import Any

from infrai_client import InfraiClient


@dataclass(frozen=True)
class WorkOrder:
    work_order_id: str
    photo_count: int
    dispatch_status: str
    follow_up_needed: bool


@dataclass(frozen=True)
class Assignment:
    user_id: str
    bucket: str
    next_action: str


def decide_follow_up(client: InfraiClient, user_id: str, flag_key: str, order: WorkOrder) -> Assignment:
    """Resolve the technician, then use the same stable key for the bucket."""
    client.user(user_id)
    value = client.flag_value(flag_key, user_id)
    bucket = str(value.get("value", value.get("default_value", "control")))
    if bucket == "treatment" and order.dispatch_status == "complete" and order.follow_up_needed:
        action = "send_photo_checkin"
    else:
        action = "keep_standard_follow_up"
    return Assignment(user_id=user_id, bucket=bucket, next_action=action)


def request_payload(payload: dict[str, Any]) -> WorkOrder:
    """Convert the service boundary into the typed business input."""
    return WorkOrder(
        work_order_id=str(payload["work_order_id"]),
        photo_count=int(payload["photo_count"]),
        dispatch_status=str(payload["dispatch_status"]),
        follow_up_needed=bool(payload["follow_up_needed"]),
    )


if __name__ == "__main__":
    import argparse
    import json as json_module

    parser = argparse.ArgumentParser(description="Evaluate a field-service follow-up experiment")
    parser.add_argument("--user-id", required=True)
    parser.add_argument("--flag-key", required=True)
    parser.add_argument("--work-order", required=True, help="JSON object with work_order_id, photo_count, dispatch_status, follow_up_needed")
    args = parser.parse_args()
    result = decide_follow_up(InfraiClient(), args.user_id, args.flag_key, request_payload(json_module.loads(args.work_order)))
    print(json_module.dumps(result.__dict__, sort_keys=True))
