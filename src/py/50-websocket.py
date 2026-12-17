# WebSocket framing (RFC 6455): handshake key, server frames, reading masked client frames.
import base64
import hashlib
import struct

WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
WS_MAX_PAYLOAD = 1024 * 1024
WS_TEXT, WS_BINARY, WS_CLOSE, WS_PING, WS_PONG = 0x1, 0x2, 0x8, 0x9, 0xA


class WebSocketError(Exception):
    """A client frame breaks the protocol. code is the close code to send back."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def ws_accept_key(key):
    digest = hashlib.sha1((key + WS_GUID).encode("ascii")).digest()
    return base64.b64encode(digest).decode("ascii")


def encode_frame(payload, opcode=WS_TEXT):
    """One final, unmasked frame (servers never mask)."""
    n = len(payload)
    head = bytes([0x80 | opcode])
    if n < 126:
        head += bytes([n])
    elif n < 65536:
        head += bytes([126]) + struct.pack(">H", n)
    else:
        head += bytes([127]) + struct.pack(">Q", n)
    return head + payload


def _read_exact(rfile, n):
    data = b""
    while len(data) < n:
        chunk = rfile.read(n - len(data))
        if not chunk:
            raise ConnectionError("WebSocket closed in the middle of a frame")
        data += chunk
    return data


def _unmask(data, mask):
    if not data:
        return b""
    n = len(data)
    key = (mask * (n // 4 + 1))[:n]
    return (int.from_bytes(data, "big") ^ int.from_bytes(key, "big")).to_bytes(n, "big")


def read_frame(rfile):
    """Read one client frame and return (opcode, unmasked payload).

    Raises WebSocketError for protocol violations (unmasked, reserved bits, bad control frames,
    payloads over WS_MAX_PAYLOAD) and ConnectionError when the stream ends mid-frame.
    """
    b1, b2 = _read_exact(rfile, 2)
    if b1 & 0x70:
        raise WebSocketError(1002, "reserved bits set")
    fin = bool(b1 & 0x80)
    opcode = b1 & 0x0F
    if not b2 & 0x80:
        raise WebSocketError(1002, "client frames must be masked")
    length = b2 & 0x7F
    if opcode >= 0x8 and (length > 125 or not fin):
        raise WebSocketError(1002, "invalid control frame")
    if length == 126:
        length = struct.unpack(">H", _read_exact(rfile, 2))[0]
    elif length == 127:
        length = struct.unpack(">Q", _read_exact(rfile, 8))[0]
    if length > WS_MAX_PAYLOAD:
        raise WebSocketError(1009, "frame too large")
    mask = _read_exact(rfile, 4)
    return opcode, _unmask(_read_exact(rfile, length), mask)


class SocketReader:
    """File-like reader over a socket with rewind, so a timeout mid-frame loses nothing.

    read_frame(reader) either completes (call commit()) or raises socket.timeout (call
    rewind() and try again later).
    """

    def __init__(self, sock):
        self.sock = sock
        self.buf = bytearray()
        self.pos = 0

    def read(self, n):
        while len(self.buf) - self.pos < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                return b""
            self.buf += chunk
        out = bytes(self.buf[self.pos:self.pos + n])
        self.pos += n
        return out

    def commit(self):
        del self.buf[:self.pos]
        self.pos = 0

    def rewind(self):
        self.pos = 0
