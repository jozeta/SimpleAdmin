// WebSocket framing (RFC 6455): the handshake key, server frames and masked client frames.
namespace SimpleAdmin
{
    using System;
    using System.Security.Cryptography;
    using System.Text;

    public sealed class WebSocketProtocolException : Exception
    {
        public readonly int Code;
        public WebSocketProtocolException(int code, string message) : base(message) { Code = code; }
    }

    public sealed class WebSocketFrame
    {
        public int Opcode;
        public byte[] Payload;
        public int Length;  // bytes of the buffer this frame used
    }

    public static class WebSocket
    {
        public const string Guid = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11";
        public const int MaxPayload = 1024 * 1024;
        public const int Text = 0x1, Binary = 0x2, Close = 0x8, Ping = 0x9, Pong = 0xA;

        public static string AcceptKey(string key)
        {
            using (SHA1 sha = SHA1.Create())
            {
                return Convert.ToBase64String(sha.ComputeHash(Encoding.ASCII.GetBytes(key + Guid)));
            }
        }

        // True if the Sec-WebSocket-Key is base64 for 16 bytes.
        public static bool KeyOk(string key)
        {
            if (string.IsNullOrEmpty(key)) return false;
            try { return Convert.FromBase64String(key).Length == 16; }
            catch (FormatException) { return false; }
        }

        // One final, unmasked frame (servers never mask).
        public static byte[] EncodeFrame(byte[] payload, int opcode)
        {
            int n = payload.Length;
            int head = n < 126 ? 2 : (n < 65536 ? 4 : 10);
            byte[] frame = new byte[head + n];
            frame[0] = (byte)(0x80 | opcode);
            if (n < 126) frame[1] = (byte)n;
            else if (n < 65536) { frame[1] = 126; frame[2] = (byte)(n >> 8); frame[3] = (byte)n; }
            else
            {
                frame[1] = 127;
                long len = n;
                for (int i = 0; i < 8; i++) frame[2 + i] = (byte)(len >> (56 - 8 * i));
            }
            Buffer.BlockCopy(payload, 0, frame, head, n);
            return frame;
        }

        // Reads one client frame from buffer[offset, offset+count), or returns null if it is not
        // all there yet. Throws WebSocketProtocolException for protocol violations.
        public static WebSocketFrame TryReadFrame(byte[] buffer, int offset, int count)
        {
            if (count < 2) return null;
            int b1 = buffer[offset], b2 = buffer[offset + 1];
            if ((b1 & 0x70) != 0) throw new WebSocketProtocolException(1002, "reserved bits set");
            bool fin = (b1 & 0x80) != 0;
            int opcode = b1 & 0x0F;
            if ((b2 & 0x80) == 0) throw new WebSocketProtocolException(1002, "client frames must be masked");
            long length = b2 & 0x7F;
            if (opcode >= 0x8 && (length > 125 || !fin)) throw new WebSocketProtocolException(1002, "invalid control frame");
            int pos = 2;
            if (length == 126)
            {
                if (count < 4) return null;
                length = (buffer[offset + 2] << 8) | buffer[offset + 3];
                pos = 4;
            }
            else if (length == 127)
            {
                if (count < 10) return null;
                length = 0;
                for (int i = 0; i < 8; i++) length = (length << 8) | buffer[offset + 2 + i];
                pos = 10;
            }
            if (length < 0 || length > MaxPayload) throw new WebSocketProtocolException(1009, "frame too large");
            if (count < pos + 4 + length) return null;
            int maskAt = offset + pos;
            byte[] payload = new byte[length];
            for (int i = 0; i < length; i++) payload[i] = (byte)(buffer[maskAt + 4 + i] ^ buffer[maskAt + (i & 3)]);
            WebSocketFrame frame = new WebSocketFrame();
            frame.Opcode = opcode;
            frame.Payload = payload;
            frame.Length = pos + 4 + (int)length;
            return frame;
        }
    }
}
