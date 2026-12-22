"""The contract suite's own WebSocket client."""
import socket
import unittest

from tests.contract import harness


class WebSocketClientTests(unittest.TestCase):
    def test_a_frame_cut_by_a_timeout_is_read_whole_later(self):
        ours, theirs = socket.socketpair()
        self.addCleanup(ours.close)
        self.addCleanup(theirs.close)
        ws = harness.WebSocket.__new__(harness.WebSocket)
        ws.sock, ws._buf, ws.closed = ours, b"", False
        frame = b"\x81\x7e\x01\x00" + b"a" * 256
        for cut in (1, 2, 3, 100):
            theirs.sendall(frame[:cut])
            with self.assertRaises(TimeoutError):
                ws.recv_text(0.05)
            theirs.sendall(frame[cut:])
            self.assertEqual(ws.recv_text(1), "a" * 256)
            theirs.sendall(frame[:cut])
            with self.assertRaises(TimeoutError):
                ws.recv_message(0.05)
            theirs.sendall(frame[cut:])
            self.assertEqual(ws.recv_message(1), ("text", "a" * 256))


if __name__ == "__main__":
    unittest.main()
