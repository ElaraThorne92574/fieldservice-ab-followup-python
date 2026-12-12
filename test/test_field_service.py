from field_service import Assignment, WorkOrder, decide_follow_up


class FakeClient:
    def __init__(self, bucket="treatment"):
        self.bucket = bucket
        self.calls = []

    def user(self, user_id):
        self.calls.append(("user", user_id))
        return {"id": user_id}

    def flag_value(self, key, user_id):
        self.calls.append(("flag", key, user_id))
        return {"value": self.bucket}


def test_completed_order_in_treatment_gets_photo_checkin():
    client = FakeClient()
    result = decide_follow_up(
        client,
        "tech-17",
        "field-photo-follow-up",
        WorkOrder("wo-204", 3, "complete", True),
    )
    assert result == Assignment("tech-17", "treatment", "send_photo_checkin")
    assert client.calls == [("user", "tech-17"), ("flag", "field-photo-follow-up", "tech-17")]


def test_control_bucket_keeps_standard_action():
    result = decide_follow_up(FakeClient("control"), "tech-17", "field-photo-follow-up", WorkOrder("wo-205", 1, "complete", True))
    assert result.next_action == "keep_standard_follow_up"
