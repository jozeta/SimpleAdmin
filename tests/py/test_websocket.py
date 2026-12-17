import io
import os
import struct
import unittest

from tests.helpers import load_built_python

sa = load_built_python()


def client_frame(payload, opcode=0x1, masked=True, fin=True, length=None):
    """A frame as a browser sends it (masked unless told otherwise)."""
    n = len(payload) if length is None else length
    head = bytes([(0x80 if fin else 0) | opcode])
    bit = 0x80 if masked else 0
    if n < 126:
        head += bytes([bit | n])
    elif n < 65536:
        head += bytes([bit | 126]) + struct.pack(">H", n)
    else:
        head += bytes([bit | 127]) + struct.pack(">Q", n)
    if not masked:
        return head + payload
    mask = os.urandom(4)
    return head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload))


class WebSocketTests(unittest.TestCase):
    def test_accept_key_rfc_example(self):
        self.assertEqual(sa.ws_accept_key("dGhlIHNhbXBsZSBub25jZQ=="),
                         "s3pPLMBiTxaQ9kYGzzhZRbK+xOo=")

    def test_frame_roundtrip_masked(self):
        for size in (0, 5, 125, 126, 300, 65535, 65536, 70000):
            payload = os.urandom(size)
            opcode, got = sa.read_frame(io.BytesIO(client_frame(payload, 0x2)))
            self.assertEqual((size, opcode), (size, 0x2))
            self.assertEqual(got, payload)

    def test_encode_frame_server_unmasked(self):
        self.assertEqual(sa.encode_frame(b"hi", 0x1), b"\x81\x02hi")
        self.assertEqual(sa.encode_frame(b"x" * 126, 0x1)[:4], b"\x81\x7e\x00\x7e")
        frame = sa.encode_frame(b"y" * 65536, 0x2)
        self.assertEqual(frame[:2], b"\x82\x7f")
        self.assertEqual(struct.unpack(">Q", frame[2:10])[0], 65536)
        self.assertEqual(len(frame), 10 + 65536)

    def test_oversize_frame_refused(self):
        frame = client_frame(b"", 0x2, length=sa.WS_MAX_PAYLOAD + 1)
        with self.assertRaises(sa.WebSocketError) as ctx:
            sa.read_frame(io.BytesIO(frame))
        self.assertEqual(ctx.exception.code, 1009)

    def test_max_payload_accepted(self):
        payload = b"z" * sa.WS_MAX_PAYLOAD
        self.assertEqual(sa.read_frame(io.BytesIO(client_frame(payload)))[1], payload)

    def test_unmasked_client_frame_refused(self):
        with self.assertRaises(sa.WebSocketError) as ctx:
            sa.read_frame(io.BytesIO(client_frame(b"hi", masked=False)))
        self.assertEqual(ctx.exception.code, 1002)

    def test_bad_control_frames_refused(self):
        for frame in (client_frame(b"x" * 126, 0x9), client_frame(b"", 0x8, fin=False)):
            with self.assertRaises(sa.WebSocketError):
                sa.read_frame(io.BytesIO(frame))

    def test_reserved_bits_refused(self):
        frame = bytearray(client_frame(b"hi"))
        frame[0] |= 0x40
        with self.assertRaises(sa.WebSocketError):
            sa.read_frame(io.BytesIO(bytes(frame)))

    def test_truncated_frame_is_connection_error(self):
        frame = client_frame(b"hello")[:-2]
        with self.assertRaises(ConnectionError):
            sa.read_frame(io.BytesIO(frame))


if __name__ == "__main__":
    unittest.main()
