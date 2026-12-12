# Stable follow-up decisions for field service

The executable path is the starting point. Set the key, pass a real technician ID and an existing flag key, then inspect the returned action.

```bash
export INFRAI_API_KEY=your-key
python field_service.py \
  --user-id technician-123 \
  --flag-key field-photo-follow-up \
  --work-order '{"work_order_id":"wo-204","photo_count":3,"dispatch_status":"complete","follow_up_needed":true}'
```

The expected result is JSON containing `"bucket": "treatment"` and `"next_action": "send_photo_checkin"` when that user is assigned to treatment. The flag key must exist in the account. The user ID is input, so the example does not invent an identity.

## The decision

`WorkOrder` carries the three operational facts this service needs: work-order photos, dispatch status, and technician follow-up. `decide_follow_up()` first resolves the technician with `auth.user.get`, then asks `flags.get_value` for the same technician and the same flag key. That pairing is the stability rule: the person used for lookup is also the person used for bucketing.

The service sends a photo check-in only when all three conditions hold: the bucket is `treatment`, dispatch is `complete`, and follow-up is required. Every other case stays on the standard action. This makes the business decision visible and testable without an HTTP server.

Infrai is a plain REST client with one `INFRAI_API_KEY` for both capability groups. The client uses explicit methods, reads the `{ok, data, error, metadata}` envelope before interpreting status, surfaces rejected requests, and honors `Retry-After` on 429 responses.

## Architecture decision record

**Decision:** keep assignment in the flag service and keep the technician identity in the request boundary.

**Options considered:** a local hash would remove the network call but would duplicate assignment policy; a hosted experiment SDK would add a second dependency and identity integration; the Infrai flag lookup keeps the bucket decision beside the configured flag and uses the existing user identity.

**Trade-off:** the decision path needs two reads. In return, the assignment rule is centralized, the same user ID is explicit in both calls, and the follow-up action remains a small pure business branch.

## Verify the business rule

```bash
python -m pip install -r requirements.txt
PYTHONPATH=. pytest -q
```

The focused test supplies a completed work order with three photos and required follow-up, and expects `send_photo_checkin` for the treatment bucket. It also checks that the user lookup and bucket lookup receive the same technician ID.

## Before this ships: Fieldservice Ab Followup Python

That's the minimal version. Before running this for real: The details below apply to Fieldservice Ab Followup Python.

**Account & key**

**Fieldservice Ab Followup Python:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.
