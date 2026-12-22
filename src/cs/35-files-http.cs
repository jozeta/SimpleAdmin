// The Files routes: what the browser sends, checked, handed to FileArea, and one line in the console
// for each change.
namespace SimpleAdmin
{
    using System;
    using System.Collections.Generic;
    using System.Globalization;
    using System.IO;
    using System.Text;
    using System.Text.RegularExpressions;
    using System.Threading;

    public sealed partial class Server
    {
        const int MaxTextJson = 6 * FileArea.MaxText + 64 * 1024;  // 1 MiB of text, each byte at most 6 in JSON
        const int TextDeadlineMs = 60000, FileStallMs = 30000, FileChunk = 64 * 1024;

        static string Named(string path) { return Log.Printable(path, 200); }
        static string Joined(string folder, string name) { return folder.Length > 0 ? folder.TrimEnd('/') + "/" + name : name; }

        void Changed(Request r, string what) { Log.Say(what + " (from " + r.Ip + ")"); }

        static string Asked(Dictionary<string, string> query, string name)
        {
            string value;
            return query.TryGetValue(name, out value) ? value : "";
        }

        // The body, once every name in it is there as text.
        static IDictionary<string, object> Fields(object read, params string[] names)
        {
            IDictionary<string, object> body = read as IDictionary<string, object>;
            foreach (string name in names)
                if (body == null || !(Get(body, name) is string)) throw new BadRequestException(400, "bad_request", "Send " + string.Join(", ", names) + " as text.");
            return body;
        }

        static string SearchId(object value)
        {
            string id = value as string;
            if (id == null || !Regex.IsMatch(id, @"\A[A-Za-z0-9_-]{0,64}\z")) throw new BadRequestException(400, "bad_request", "id is up to 64 letters, digits, - and _.");
            return id;
        }

        void ApiFiles(Connection c, Request r, string token)
        {
            IDictionary<string, object> body;
            string path, name;
            switch (r.Path)
            {
                case "/api/files": SendJson(c, r, 200, files.Listing(Asked(Query(r), "path")), null); return;
                case "/api/files/info": SendJson(c, r, 200, files.Info(Asked(Query(r), "path")), null); return;
                case "/api/files/download": SendFile(c, r, token); return;
                case "/api/files/upload": TakeFile(c, r, token); return;
                case "/api/files/search": SearchFiles(c, r, token); return;
                case "/api/files/chmod":
                case "/api/files/chown":
                    SendJsonError(c, r, 501, "not_supported", "SimpleAdmin shows a file's owner and attributes on Windows but doesn't change who may use it.");
                    return;
                case "/api/files/search/cancel":
                    searches.Cancel(token, SearchId(Get(Fields(ReadJson(c, r), "id"), "id")));
                    break;
                case "/api/files/text":
                    if (r.Method == "GET") { SendJson(c, r, 200, files.ReadText(Asked(Query(r), "path")), null); return; }
                    body = Fields(ReadJson(c, r, MaxTextJson, TextDeadlineMs), "path", "text");
                    path = (string)Get(body, "path");
                    object saved = files.WriteText(path, (string)Get(body, "text"), Get(body, "expect"));
                    Changed(r, "Saved " + Named(path));
                    SendJson(c, r, 200, saved, null);
                    return;
                case "/api/files/delete":
                    path = (string)Get(Fields(ReadJson(c, r), "path"), "path");
                    files.Delete(path);
                    Changed(r, "Deleted " + Named(path));
                    break;
                case "/api/files/move":
                case "/api/files/copy": MoveOrCopy(c, r, token); return;
                default:
                    body = Fields(ReadJson(c, r), "path", "name");
                    path = (string)Get(body, "path");
                    name = (string)Get(body, "name");
                    if (r.Path == "/api/files/rename")
                    {
                        files.Rename(path, name);
                        Changed(r, "Renamed " + Named(path) + " to " + Named(name));
                        break;
                    }
                    bool folder = r.Path == "/api/files/mkdir";
                    if (folder) files.MakeFolder(path, name); else files.NewFile(path, name);
                    Changed(r, "Created " + (folder ? "folder " : "file ") + Named(Joined(path, name)));
                    Respond(c, r, 201, null, null, null);
                    return;
            }
            Respond(c, r, 204, null, null, null);
        }

        // Each part of a transfer is activity, but only while its session lasts: signing out stops it.
        void Active(string token)
        {
            if (!Sessions.Valid(token)) throw new IOException("the session ended");
            Idle.Touch();
            Sessions.Touch(token);
        }

        void MoveOrCopy(Connection c, Request r, string token)
        {
            IDictionary<string, object> body = Fields(ReadJson(c, r), "from", "to");
            object given = Get(body, "name");
            if (given != null && !(given is string)) throw new BadRequestException(400, "bad_request", "Send name as text, or leave it out.");
            string from = (string)Get(body, "from"), to = (string)Get(body, "to"), name = given as string;
            string where = Named(from) + " to " + Named(string.IsNullOrEmpty(name) ? to : Joined(to, name));
            if (r.Path == "/api/files/move")
            {
                files.Move(from, to, name);
                Changed(r, "Moved " + where);
                Respond(c, r, 204, null, null, null);
                return;
            }
            // each part copied counts as activity, so a long copy isn't cut off by the idle timeout
            int leftOut = files.Copy(from, to, name, delegate { Active(token); });
            Changed(r, "Copied " + where + (leftOut == 0 ? "" : " (" + leftOut + " hard-linked file" + (leftOut == 1 ? "" : "s") + " left out)"));
            SendJson(c, r, 201, Obj("hard_links", leftOut), null);
        }

        void SearchFiles(Connection c, Request r, string token)
        {
            Dictionary<string, string> query = Query(r);
            string content = query.ContainsKey("content") ? query["content"] : "0";
            if (content != "0" && content != "1") throw new BadRequestException(400, "bad_request", "content is 0 or 1.");
            string id = SearchId(Asked(query, "id"));
            ManualResetEvent stop = searches.Start(token, id);
            if (stop == null) { SendJsonError(c, r, 429, "busy", "Too many searches are running. Try again in a moment."); return; }
            object found;
            try { found = files.Search(Asked(query, "path"), Asked(query, "q"), content == "1", stop); }
            finally { searches.Done(token, stop); }
            SendJson(c, r, 200, found, null);
        }

        // An ASCII name for old browsers, and the exact one.
        static string Attachment(string name)
        {
            StringBuilder plain = new StringBuilder(), exact = new StringBuilder();
            foreach (char ch in name) plain.Append(ch >= 32 && ch < 127 && ch != '"' && ch != '\\' ? ch : '_');
            foreach (byte b in Encoding.UTF8.GetBytes(name))
            {
                char ch = (char)b;
                if (b < 128 && (char.IsLetterOrDigit(ch) || "_.-~".IndexOf(ch) >= 0)) exact.Append(ch);
                else exact.Append('%').Append(b.ToString("X2", CultureInfo.InvariantCulture));
            }
            return "attachment; filename=\"" + plain + "\"; filename*=UTF-8''" + exact;
        }

        void SendFile(Connection c, Request r, string token)
        {
            using (Download file = files.OpenDownload(Asked(Query(r), "path")))
            {
                Respond(c, r, 200, null, "application/octet-stream", new string[] { "Content-Disposition", Attachment(file.Name) }, file.Size);
                byte[] chunk = new byte[FileChunk];
                long left = file.Size;
                int before = c.Socket.SendTimeout;
                c.Socket.SendTimeout = FileStallMs;  // one that takes longer over a part is cut off
                while (left > 0)
                {
                    int n = file.Stream.Read(chunk, 0, (int)Math.Min(left, chunk.Length));
                    if (n == 0) { r.Close = true; break; }  // it shrank meanwhile: the length can't be kept
                    Active(token);
                    c.Arm(FileStallMs);
                    try { c.Stream.Write(chunk, 0, n); }
                    finally { c.Disarm(); }
                    left -= n;
                }
                c.Stream.Flush();
                c.Socket.SendTimeout = before;
            }
        }

        void TakeFile(Connection c, Request r, string token)
        {
            Dictionary<string, string> query = Query(r);
            if (!string.IsNullOrEmpty(r.Header("Transfer-Encoding"))) throw new BadRequestException(400, "bad_request", "Chunked uploads are not supported.");
            long length;
            if (!long.TryParse(r.Header("Content-Length") ?? "", NumberStyles.AllowLeadingSign, CultureInfo.InvariantCulture, out length))
                throw new BadRequestException(411, "length_required", "Send a Content-Length.");
            if (length < 0) throw new BadRequestException(400, "bad_request", "Invalid Content-Length.");
            string path = Asked(query, "path"), name = Asked(query, "name");
            int before = c.Socket.ReceiveTimeout;
            c.Socket.ReceiveTimeout = FileStallMs;
            // A refusal leaves the body unread, so the answer also closes the connection
            files.Upload(path, name, length, delegate(int n)
            {
                Active(token);
                c.Arm(FileStallMs);
                try { return c.Reader.ReadExact(n); }
                finally { c.Disarm(); }
            }, Asked(query, "overwrite") == "1");
            c.Socket.ReceiveTimeout = before;
            r.BodyRead = true;
            Changed(r, "Uploaded " + Named(Joined(path, name)));
            Respond(c, r, 201, null, null, null);
        }
    }
}
