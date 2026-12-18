// JSON reader and writer (no dependencies; .NET Framework has no built-in one for PowerShell 5.1).
// Objects read as Dictionary<string, object>, arrays as List<object>, numbers as double.
// C# 5 syntax only: Windows PowerShell 5.1 compiles this with the .NET Framework compiler.
namespace SimpleAdmin
{
    using System;
    using System.Collections;
    using System.Collections.Generic;
    using System.Globalization;
    using System.Management.Automation;
    using System.Text;

    public sealed class JsonException : Exception
    {
        public JsonException(string message) : base(message) { }
    }

    public static class Json
    {
        const int MaxDepth = 64;

        // ---- writing (ASCII only: everything else is escaped, as Python's json.dumps does)

        public static string Write(object value)
        {
            StringBuilder sb = new StringBuilder();
            WriteValue(sb, value, 0);
            return sb.ToString();
        }

        static void WriteValue(StringBuilder sb, object value, int depth)
        {
            if (depth > MaxDepth) throw new JsonException("nested too deeply");
            PSObject ps = value as PSObject;
            if (ps != null)
            {
                if (ps.BaseObject is PSCustomObject)
                {
                    sb.Append('{');
                    bool firstProp = true;
                    foreach (PSPropertyInfo prop in ps.Properties)
                    {
                        if (!firstProp) sb.Append(", ");
                        firstProp = false;
                        WriteString(sb, prop.Name);
                        sb.Append(": ");
                        WriteValue(sb, prop.Value, depth + 1);
                    }
                    sb.Append('}');
                    return;
                }
                value = ps.BaseObject;
            }
            if (value == null) { sb.Append("null"); return; }
            if (value is string) { WriteString(sb, (string)value); return; }
            if (value is char) { WriteString(sb, value.ToString()); return; }
            if (value is bool) { sb.Append((bool)value ? "true" : "false"); return; }
            if (value is double || value is float || value is decimal)
            {
                double d = Convert.ToDouble(value, CultureInfo.InvariantCulture);
                if (double.IsNaN(d) || double.IsInfinity(d)) { sb.Append("null"); return; }
                sb.Append(d.ToString("R", CultureInfo.InvariantCulture));
                return;
            }
            if (value is int || value is long || value is short || value is byte || value is sbyte
                || value is uint || value is ulong || value is ushort)
            {
                sb.Append(Convert.ToString(value, CultureInfo.InvariantCulture));
                return;
            }
            IDictionary dict = value as IDictionary;
            if (dict != null)
            {
                sb.Append('{');
                bool first = true;
                foreach (DictionaryEntry entry in dict)
                {
                    if (!first) sb.Append(", ");
                    first = false;
                    WriteString(sb, Convert.ToString(entry.Key, CultureInfo.InvariantCulture));
                    sb.Append(": ");
                    WriteValue(sb, entry.Value, depth + 1);
                }
                sb.Append('}');
                return;
            }
            IEnumerable list = value as IEnumerable;
            if (list != null)
            {
                sb.Append('[');
                bool first = true;
                foreach (object item in list)
                {
                    if (!first) sb.Append(", ");
                    first = false;
                    WriteValue(sb, item, depth + 1);
                }
                sb.Append(']');
                return;
            }
            WriteString(sb, Convert.ToString(value, CultureInfo.InvariantCulture));
        }

        static void WriteString(StringBuilder sb, string s)
        {
            sb.Append('"');
            foreach (char c in s)
            {
                switch (c)
                {
                    case '"': sb.Append("\\\""); break;
                    case '\\': sb.Append("\\\\"); break;
                    case '\n': sb.Append("\\n"); break;
                    case '\r': sb.Append("\\r"); break;
                    case '\t': sb.Append("\\t"); break;
                    case '\b': sb.Append("\\b"); break;
                    case '\f': sb.Append("\\f"); break;
                    default:
                        if (c < 0x20 || c > 0x7e) sb.Append("\\u").Append(((int)c).ToString("x4"));
                        else sb.Append(c);
                        break;
                }
            }
            sb.Append('"');
        }

        // ---- reading (strict RFC 8259: no NaN, no trailing commas, no leading zeros)

        public static object Parse(string text)
        {
            if (text == null) throw new JsonException("no JSON");
            int pos = 0;
            object value = ReadValue(text, ref pos, 0);
            SkipSpace(text, ref pos);
            if (pos != text.Length) throw new JsonException("extra data after the JSON value");
            return value;
        }

        static void SkipSpace(string t, ref int pos)
        {
            while (pos < t.Length && (t[pos] == ' ' || t[pos] == '\t' || t[pos] == '\n' || t[pos] == '\r')) pos++;
        }

        static object ReadValue(string t, ref int pos, int depth)
        {
            if (depth > MaxDepth) throw new JsonException("nested too deeply");
            SkipSpace(t, ref pos);
            if (pos >= t.Length) throw new JsonException("unexpected end of JSON");
            char c = t[pos];
            if (c == '{') return ReadObject(t, ref pos, depth);
            if (c == '[') return ReadArray(t, ref pos, depth);
            if (c == '"') return ReadString(t, ref pos);
            if (c == '-' || (c >= '0' && c <= '9')) return ReadNumber(t, ref pos);
            if (Literal(t, ref pos, "true")) return true;
            if (Literal(t, ref pos, "false")) return false;
            if (Literal(t, ref pos, "null")) return null;
            throw new JsonException("unexpected character at " + pos);
        }

        static bool Literal(string t, ref int pos, string word)
        {
            if (string.CompareOrdinal(t, pos, word, 0, word.Length) != 0) return false;
            pos += word.Length;
            return true;
        }

        static Dictionary<string, object> ReadObject(string t, ref int pos, int depth)
        {
            Dictionary<string, object> result = new Dictionary<string, object>(StringComparer.Ordinal);
            pos++;
            SkipSpace(t, ref pos);
            if (pos < t.Length && t[pos] == '}') { pos++; return result; }
            while (true)
            {
                SkipSpace(t, ref pos);
                if (pos >= t.Length || t[pos] != '"') throw new JsonException("expected a key at " + pos);
                string key = ReadString(t, ref pos);
                SkipSpace(t, ref pos);
                if (pos >= t.Length || t[pos] != ':') throw new JsonException("expected ':' at " + pos);
                pos++;
                result[key] = ReadValue(t, ref pos, depth + 1);
                SkipSpace(t, ref pos);
                if (pos >= t.Length) throw new JsonException("unexpected end of JSON");
                if (t[pos] == ',') { pos++; continue; }
                if (t[pos] == '}') { pos++; return result; }
                throw new JsonException("expected ',' or '}' at " + pos);
            }
        }

        static List<object> ReadArray(string t, ref int pos, int depth)
        {
            List<object> result = new List<object>();
            pos++;
            SkipSpace(t, ref pos);
            if (pos < t.Length && t[pos] == ']') { pos++; return result; }
            while (true)
            {
                result.Add(ReadValue(t, ref pos, depth + 1));
                SkipSpace(t, ref pos);
                if (pos >= t.Length) throw new JsonException("unexpected end of JSON");
                if (t[pos] == ',') { pos++; continue; }
                if (t[pos] == ']') { pos++; return result; }
                throw new JsonException("expected ',' or ']' at " + pos);
            }
        }

        static string ReadString(string t, ref int pos)
        {
            StringBuilder sb = new StringBuilder();
            pos++;
            while (true)
            {
                if (pos >= t.Length) throw new JsonException("unterminated string");
                char c = t[pos++];
                if (c == '"') return sb.ToString();
                if (c < 0x20) throw new JsonException("control character in a string");
                if (c != '\\') { sb.Append(c); continue; }
                if (pos >= t.Length) throw new JsonException("unterminated string");
                char e = t[pos++];
                switch (e)
                {
                    case '"': sb.Append('"'); break;
                    case '\\': sb.Append('\\'); break;
                    case '/': sb.Append('/'); break;
                    case 'b': sb.Append('\b'); break;
                    case 'f': sb.Append('\f'); break;
                    case 'n': sb.Append('\n'); break;
                    case 'r': sb.Append('\r'); break;
                    case 't': sb.Append('\t'); break;
                    case 'u':
                        if (pos + 4 > t.Length) throw new JsonException("bad \\u escape");
                        int code;
                        if (!int.TryParse(t.Substring(pos, 4), NumberStyles.AllowHexSpecifier, CultureInfo.InvariantCulture, out code))
                            throw new JsonException("bad \\u escape");
                        sb.Append((char)code);
                        pos += 4;
                        break;
                    default: throw new JsonException("bad escape");
                }
            }
        }

        static double ReadNumber(string t, ref int pos)
        {
            int start = pos;
            if (t[pos] == '-') pos++;
            if (pos >= t.Length) throw new JsonException("bad number");
            if (t[pos] == '0') pos++;
            else if (t[pos] >= '1' && t[pos] <= '9') { while (pos < t.Length && t[pos] >= '0' && t[pos] <= '9') pos++; }
            else throw new JsonException("bad number");
            if (pos < t.Length && t[pos] == '.')
            {
                pos++;
                int digits = pos;
                while (pos < t.Length && t[pos] >= '0' && t[pos] <= '9') pos++;
                if (pos == digits) throw new JsonException("bad number");
            }
            if (pos < t.Length && (t[pos] == 'e' || t[pos] == 'E'))
            {
                pos++;
                if (pos < t.Length && (t[pos] == '+' || t[pos] == '-')) pos++;
                int digits = pos;
                while (pos < t.Length && t[pos] >= '0' && t[pos] <= '9') pos++;
                if (pos == digits) throw new JsonException("bad number");
            }
            if (pos < t.Length && t[pos] >= '0' && t[pos] <= '9') throw new JsonException("bad number");
            return double.Parse(t.Substring(start, pos - start), NumberStyles.Float, CultureInfo.InvariantCulture);
        }
    }
}
