// The Users section's rules (docs/api.md, "Users and groups"): what a name or password may be, who
// can't be locked or deleted, and taking a half-made user back. Windows itself is behind
// IAccountStore (44-accounts-windows.cs), so the rules can be tested without touching an account.
namespace SimpleAdmin
{
    using System;
    using System.Collections.Generic;
    using System.Collections.Specialized;
    using System.Globalization;
    using System.Text;
    using System.Text.RegularExpressions;

    public sealed class LocalUser
    {
        public string Name, FullName, Sid;
        public long Rid;
        public bool Disabled;
        public bool Microsoft;  // signs in with a Microsoft account
    }

    public sealed class LocalGroup
    {
        public string Name, Sid;
        public List<string> MemberSids = new List<string>();
        public List<string> Others = new List<string>();  // members that aren't accounts of this computer
        public long Rid { get { return long.Parse(Sid.Substring(Sid.LastIndexOf('-') + 1), CultureInfo.InvariantCulture); } }
    }

    // Each change throws an ApiException (502 system_refused) when Windows refuses it.
    public interface IAccountStore
    {
        List<LocalUser> Users();
        List<LocalGroup> Groups();
        void Create(string name, string fullName, string password);
        void SetPassword(LocalUser user, string password);
        void SetDisabled(LocalUser user, bool disabled);
        void Join(LocalUser user, LocalGroup group);
        void Leave(LocalUser user, LocalGroup group);
        void EndSessions(LocalUser user);
        bool ProfileInUse(LocalUser user);
        void Delete(LocalUser user);
        void DeleteProfile(LocalUser user);
    }

    public sealed class Accounts
    {
        public const string NamePattern = "[A-Za-z0-9_][A-Za-z0-9_.-]{0,19}";
        const string AdministratorsSid = "S-1-5-32-544", UsersSid = "S-1-5-32-545", RemoteDesktopSid = "S-1-5-32-555";
        const int BuiltInAdministrator = 500;
        static readonly HashSet<long> SystemUsers = new HashSet<long>(new long[] { 501, 503, 504 });  // Guest, DefaultAccount, WDAGUtilityAccount
        static readonly Regex Name = new Regex("\\A" + NamePattern + "\\z");
        // Names Windows keeps for devices: a home folder can't have one.
        static readonly Regex Device = new Regex("\\A(con|prn|aux|nul|com[0-9]|lpt[0-9])(\\.|\\z)", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);

        readonly IAccountStore store;
        readonly HashSet<string> current;

        public Accounts(IAccountStore store, string[] current)
        {
            this.store = store;
            this.current = new HashSet<string>(current, StringComparer.Ordinal);
        }

        static ApiException Bad(string message) { return new ApiException(400, "bad_request", message); }

        static bool Same(string a, string b) { return string.Equals(a, b, StringComparison.OrdinalIgnoreCase); }

        static bool HasControl(string text)
        {
            foreach (char ch in text) if (ch < 32 || ch == 127) return true;
            return false;
        }

        // Its length in UTF-8, or refused when it has half a character.
        static int Bytes(string text)
        {
            try { return new UTF8Encoding(false, true).GetByteCount(text); }
            catch (EncoderFallbackException) { throw Bad("The text has a character that isn't valid."); }
        }

        static void CheckName(string name)
        {
            if (name == null || !Name.IsMatch(name))
                throw Bad("The user name must start with a letter, a digit or _, then use only letters (a to z), digits, _, . and -, at most 20 characters.");
        }

        static void CheckNewName(string name)
        {
            CheckName(name);
            if (name.EndsWith(".", StringComparison.Ordinal)) throw Bad("The user name can't end with a period.");
            if (Device.IsMatch(name)) throw Bad("Windows keeps that name for itself.");
        }

        static void CheckFullName(string text)
        {
            if (text == null || text.Length > 64) throw Bad("The full name must be at most 64 characters.");
            if (HasControl(text) || text.IndexOfAny(new char[] { ':', ',', '\u0085', '\u2028', '\u2029' }) >= 0) throw Bad("The full name must not contain control characters, : or ,.");
            if (text.StartsWith("-", StringComparison.Ordinal)) throw Bad("The full name must not start with -.");
            Bytes(text);
        }

        static void CheckPassword(string text)
        {
            if (string.IsNullOrEmpty(text) || text.Length > 256) throw Bad("The password must be 1 to 256 characters.");
            if (HasControl(text)) throw Bad("The password must not contain control characters.");
            if (Bytes(text) > 512) throw Bad("The password must be at most 512 bytes.");
        }

        LocalUser Find(string name)
        {
            CheckName(name);
            foreach (LocalUser u in store.Users()) if (Same(u.Name, name)) return u;
            throw new ApiException(404, "no_such_user", "There is no user with that name.");
        }

        static List<LocalGroup> Pick(List<LocalGroup> all, string[] names)
        {
            List<LocalGroup> picked = new List<LocalGroup>();
            foreach (string name in names)
            {
                LocalGroup found = null;
                foreach (LocalGroup g in all) if (g.Name == name) found = g;
                if (found == null) throw Bad("That group does not exist.");
                if (!picked.Contains(found)) picked.Add(found);
            }
            return picked;
        }

        // Whether this is the only enabled administrator. The built-in Administrator doesn't
        // count: Windows keeps it disabled on most computers. Nor do members from elsewhere.
        bool IsLastAdmin(LocalUser user, List<LocalGroup> groups)
        {
            foreach (LocalGroup g in groups)
            {
                if (g.Sid != AdministratorsSid) continue;
                int enabled = 0;
                bool among = false;
                foreach (LocalUser u in store.Users())
                {
                    if (u.Disabled || u.Rid == BuiltInAdministrator || !g.MemberSids.Contains(u.Sid)) continue;
                    enabled++;
                    if (u.Sid == user.Sid) among = true;
                }
                return among && enabled == 1;
            }
            return false;
        }

        void GuardLastAdmin(LocalUser user, List<LocalGroup> groups)
        {
            if (IsLastAdmin(user, groups)) throw new ApiException(409, "last_admin", "That would leave the computer without an enabled administrator.");
        }

        void GuardCurrent(LocalUser user)
        {
            if (current.Contains(user.Sid))
                throw new ApiException(409, "is_current_user", "You cannot lock or delete the account SimpleAdmin runs as, or the account that is signed in where it was started.");
        }

        public OrderedDictionary Snapshot()
        {
            List<LocalUser> users = store.Users();
            List<LocalGroup> groups = store.Groups();
            List<object> people = new List<object>(), teams = new List<object>();
            Dictionary<string, string> names = new Dictionary<string, string>(StringComparer.Ordinal);
            foreach (LocalUser u in users)
            {
                names[u.Sid] = u.Name;
                List<string> member = new List<string>();
                bool admin = false;
                foreach (LocalGroup g in groups)
                {
                    if (!g.MemberSids.Contains(u.Sid)) continue;
                    member.Add(g.Name);
                    if (g.Sid == AdministratorsSid) admin = true;
                }
                people.Add(Fields("name", u.Name, "full_name", u.FullName ?? "", "id", u.Rid, "groups", member, "locked", u.Disabled, "admin", admin,
                    "system", SystemUsers.Contains(u.Rid), "current", current.Contains(u.Sid)));
            }
            foreach (LocalGroup g in groups)
            {
                List<string> members = new List<string>();
                foreach (string sid in g.MemberSids) if (names.ContainsKey(sid)) members.Add(names[sid]);
                members.AddRange(g.Others);
                teams.Add(Fields("name", g.Name, "id", g.Rid, "members", members, "admin", g.Sid == AdministratorsSid,
                    "system", g.Sid.StartsWith("S-1-5-32-", StringComparison.Ordinal) && g.Sid != RemoteDesktopSid, "primary", new List<object>()));
            }
            return Fields("users", people, "groups", teams);
        }

        static OrderedDictionary Fields(params object[] pairs)
        {
            OrderedDictionary d = new OrderedDictionary();
            for (int i = 0; i < pairs.Length; i += 2) d[(string)pairs[i]] = pairs[i + 1];
            return d;
        }

        public void Create(string name, string fullName, string password, string[] groups)
        {
            CheckNewName(name);
            CheckFullName(fullName);
            CheckPassword(password);
            List<LocalGroup> all = store.Groups();
            List<LocalGroup> join = Pick(all, groups);
            bool taken = false;
            foreach (LocalUser u in store.Users()) if (Same(u.Name, name)) taken = true;
            foreach (LocalGroup g in all) if (Same(g.Name, name)) taken = true;
            if (taken) throw new ApiException(409, "exists", "A user or group with that name already exists.");
            // Everyone is in Users: without it an account can't sign in.
            foreach (LocalGroup g in all)
            {
                if (g.Sid != UsersSid) continue;
                join.Remove(g);
                join.Insert(0, g);
            }
            store.Create(name, fullName, password);  // when this fails there is nothing to take back
            LocalUser made = new LocalUser();
            made.Name = name;
            try
            {
                made = Find(name);
                foreach (LocalGroup g in join) store.Join(made, g);
            }
            catch (Exception)
            {
                try { store.Delete(made); } catch (Exception) { }
                throw;
            }
        }

        // Every check comes before the first change, so a refusal leaves nothing half done.
        public void ChangeGroups(string name, string[] add, string[] remove)
        {
            LocalUser user = Find(name);
            List<LocalGroup> all = store.Groups();
            List<LocalGroup> join = Pick(all, add), leave = Pick(all, remove);
            foreach (LocalGroup g in leave) if (g.Sid == AdministratorsSid) GuardLastAdmin(user, all);
            foreach (LocalGroup g in join) store.Join(user, g);
            foreach (LocalGroup g in leave) store.Leave(user, g);
        }

        public void ResetPassword(string name, string password)
        {
            CheckName(name);
            CheckPassword(password);
            LocalUser user = Find(name);
            if (user.Microsoft)
                throw new ApiException(409, "microsoft_account", "This account signs in with a Microsoft account, so its password is changed at account.microsoft.com.");
            store.SetPassword(user, password);
        }

        // Null, or what didn't work although the lock did.
        public string SetLocked(string name, bool locked, bool endSessions)
        {
            LocalUser user = Find(name);
            if (locked)
            {
                GuardCurrent(user);
                GuardLastAdmin(user, store.Groups());
            }
            store.SetDisabled(user, locked);
            if (!locked || !endSessions) return null;
            try { store.EndSessions(user); }
            catch (Exception) { return user.Name + " is locked, but their open sessions couldn't be ended."; }
            return null;
        }

        // Null, or what didn't work although the account is gone.
        public string Delete(string name, bool keepHome)
        {
            LocalUser user = Find(name);
            GuardCurrent(user);
            GuardLastAdmin(user, store.Groups());
            if (!keepHome && store.ProfileInUse(user))
                throw new ApiException(409, "signed_in", user.Name + " is signed in, so their home folder can't be deleted. Lock the account and end its sessions first, or keep the home folder.");
            store.Delete(user);
            if (keepHome) return null;
            try { store.DeleteProfile(user); }
            catch (Exception) { return user.Name + " is deleted, but their home folder couldn't be deleted."; }
            return null;
        }
    }

    // A change as the page asks for it, and what the console says about it (never a password).
    public sealed class AccountChange
    {
        public string Said, Warning, Name;

        static ApiException Bad(string field, string kind) { return new ApiException(400, "bad_request", "\"" + field + "\" must be " + kind + "."); }

        static object Field(IDictionary<string, object> body, string field)
        {
            object value;
            return body.TryGetValue(field, out value) ? value : null;
        }

        static string Text(IDictionary<string, object> body, string field, string missing)
        {
            if (!body.ContainsKey(field) && missing != null) return missing;
            string value = Field(body, field) as string;
            if (value == null) throw Bad(field, "text");
            return value;
        }

        static bool Flag(IDictionary<string, object> body, string field, bool? missing)
        {
            if (!body.ContainsKey(field) && missing.HasValue) return missing.Value;
            object value = Field(body, field);
            if (!(value is bool)) throw Bad(field, "true or false");
            return (bool)value;
        }

        static string[] Names(IDictionary<string, object> body, string field)
        {
            if (!body.ContainsKey(field)) return new string[0];
            IEnumerable<object> items = Field(body, field) as IEnumerable<object>;
            if (items == null) throw Bad(field, "a list of names");
            List<string> names = new List<string>();
            foreach (object item in items)
            {
                if (!(item is string)) throw Bad(field, "a list of names");
                names.Add((string)item);
            }
            return names.ToArray();
        }

        static readonly Regex OnUser = new Regex("\\A/api/users/(" + Accounts.NamePattern + ")/(groups|password|lock|delete)\\z");

        // The user's name and the action a path asks for: { "", "create" } for /api/users itself,
        // null for a path there is nothing behind.
        public static string[] Route(string path)
        {
            if (path == "/api/users") return new string[] { "", "create" };
            Match m = OnUser.Match(path);
            return m.Success ? new string[] { m.Groups[1].Value, m.Groups[2].Value } : null;
        }

        // `action` is "create", or one of the actions on the user `name`.
        public static AccountChange Apply(Accounts accounts, string name, string action, IDictionary<string, object> body)
        {
            AccountChange done = new AccountChange();
            string what;
            switch (action)
            {
                case "create":
                    name = Text(body, "name", null);
                    accounts.Create(name, Text(body, "full_name", ""), Text(body, "password", null), Names(body, "groups"));
                    what = "created";
                    break;
                case "groups":
                    accounts.ChangeGroups(name, Names(body, "add"), Names(body, "remove"));
                    what = "groups changed";
                    break;
                case "password":
                    accounts.ResetPassword(name, Text(body, "password", null));
                    what = "password reset";
                    break;
                case "lock":
                    bool locked = Flag(body, "locked", null);
                    done.Warning = accounts.SetLocked(name, locked, Flag(body, "end_sessions", false));
                    what = locked ? "locked" : "unlocked";
                    break;
                case "delete":
                    done.Warning = accounts.Delete(name, Flag(body, "keep_home", true));
                    what = "deleted";
                    break;
                default: throw new ArgumentException("action");
            }
            done.Name = name;
            done.Said = "User " + name + " " + what;
            return done;
        }
    }
}
