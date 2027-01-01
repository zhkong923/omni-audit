# Digests refer only to the public synthetic test fixture.
FROZEN_PROTOCOL = "e2454b82b1bf36976088371c533fb98e3a8b9d31a899028b5e399fc70be7f6e8"
WITH_STOP = "083dec41c0f5a91afe438cc464bc9079f25adc9ada25774d8d037259693e6227"


def protocol_digest(data):
    # Only the exact dated closure annotation is permitted. Preserve original bytes.
    import hashlib
    digest = hashlib.sha256(data).hexdigest()
    if digest == WITH_STOP:
        lines = data.splitlines(keepends=True)
        digest = hashlib.sha256(b"".join(lines[:1] + lines[3:])).hexdigest()
    if digest != FROZEN_PROTOCOL:
        raise ValueError("Marker protocol drift")
    return digest
