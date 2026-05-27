"""Length-prefixed JSON framing limits shared by server and clients."""

import json

# Max single TCP frame (JSON payload bytes). Rejects allocation DoS.
MAX_FRAME_BYTES = 1_048_576  # 1 MiB


class FrameTooLarge(Exception):
    def __init__(self, length: int, max_bytes: int = MAX_FRAME_BYTES):
        self.length = length
        self.max_bytes = max_bytes
        super().__init__(f'frame length {length} exceeds max {max_bytes}')


def read_frame(sock, max_bytes: int = MAX_FRAME_BYTES) -> bytes | None:
    """
    Read a 4-byte big-endian length prefix and payload.
    Returns None on clean EOF before a full header/payload.
    Raises FrameTooLarge if declared length exceeds max_bytes.
    """
    raw_length = b''
    while len(raw_length) < 4:
        chunk = sock.recv(4 - len(raw_length))
        if not chunk:
            return None if not raw_length else None
        raw_length += chunk

    msg_length = int.from_bytes(raw_length, 'big')
    if msg_length < 0 or msg_length > max_bytes:
        raise FrameTooLarge(msg_length, max_bytes)

    payload = b''
    while len(payload) < msg_length:
        chunk = sock.recv(min(4096, msg_length - len(payload)))
        if not chunk:
            break
        payload += chunk

    if len(payload) < msg_length:
        return None
    return payload


def read_json_message(sock, max_bytes: int = MAX_FRAME_BYTES):
    """Read one length-prefixed JSON object."""
    payload = read_frame(sock, max_bytes=max_bytes)
    if payload is None:
        return None
    return json.loads(payload.decode('utf-8'))


def encode_frame(data: dict, max_bytes: int = MAX_FRAME_BYTES) -> bytes:
    payload = json.dumps(data).encode('utf-8')
    if len(payload) > max_bytes:
        raise FrameTooLarge(len(payload), max_bytes)
    return len(payload).to_bytes(4, 'big') + payload
