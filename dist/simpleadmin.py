#!/usr/bin/env python3
# SimpleAdmin - a simple web admin interface for this computer.
# Edit the settings below, then run:  python3 simpleadmin.py

# ---- SimpleAdmin settings ----
# Login password, in plain text. Set one.
# If it is empty, anyone on the allowed networks can log in (a warning is printed at start).
PASSWORD = ""
# Port to listen on.
PORT = 8443
# Address to listen on. "0.0.0.0" = all network interfaces, "127.0.0.1" = this computer only.
BIND = "0.0.0.0"
# Serve HTTPS with a self-signed certificate. Set to False only on a network you fully trust.
HTTPS = True
# Folder where the file browser starts and is confined to. "~" = your home folder.
FILE_ROOT = "~"
# Stop the server after this many minutes with no activity. 0 = never.
IDLE_TIMEOUT_MINUTES = 30
# Who may connect. "private" = this computer, home/office networks (RFC 1918),
# link-local and IPv6 unique-local addresses. You can also list CIDRs, e.g. ["192.168.1.0/24"].
ALLOWED_NETWORKS = ["private"]
# Shell for the terminal. Empty = your login shell.
SHELL = ""
# Turn individual features off by setting them to False.
FEATURES = {
    "dashboard": True,
    "files": True,
    "editor": True,
    "processes": True,
    "terminal": True,
    "services": True,
    "logs": True,
    "updates": True,
    "power": True,
    "users": True,
    "security": True,
}
# Extra host names or IP addresses SimpleAdmin answers to and puts in its certificate, e.g.
# ["server.home.arpa", "studio.tail1234.ts.net"]. List only names you control. No wildcards.
EXTRA_HOSTS = []
# Where the generated certificate is kept.
STATE_DIR = "~/.simpleadmin"
# ---- end of settings ----

# Version and embedded web assets. The two markers below are replaced by build.py.
import base64  # noqa: F401  (used by the generated ASSETS block)

__version__ = "0.2.0"

ASSETS = {
    '/assets/app.css': (
        'text/css; charset=utf-8',
        base64.b64decode(
            "LyogU2ltcGxlQWRtaW4ncyBvd24gc3R5bGVzIG9uIHRvcCBvZiBMw6VkYSBHbGFzcyAyLjUuMCAo"
            "dmVuZG9yL2xhZGEtZ2xhc3MvKS4gRXZlcnl0aGluZyBpcyBwcmVmaXhlZAogICBzYS0uIENvbG91"
            "cnMsIHR5cGUsIHJhZGlpIGFuZCBtb3Rpb24gY29tZSBmcm9tIHRoZSBMw6VkYSBHbGFzcyB0b2tl"
            "bnMsIHNvIGRhcmsgYW5kIGxpZ2h0IGZvbGxvdwogICB0aGUgc3lzdGVtLiBObyBpbmxpbmUgc3R5"
            "bGVzIGFueXdoZXJlICh0aGUgQ1NQIGZvcmJpZHMgdGhlbSk6IHNjcmlwdHMgb25seSBzZXQgY3Vz"
            "dG9tIHByb3BlcnRpZXMKICAgdGhyb3VnaCB0aGUgQ1NTT00gKC0tbGctdmFsdWUgb24gdGhlIHJp"
            "bmdzKS4gKi8KCi8qIFRoZSByaW5nJ3MgdmFsdWUgYW5pbWF0ZXMgKHRpbGUgZWFzaW5nKTogYSBy"
            "ZWdpc3RlcmVkIG51bWJlciBpbnRlcnBvbGF0ZXMsIGFuIHVucmVnaXN0ZXJlZCBvbmUKICAganVt"
            "cHMuIEl0IGluaGVyaXRzIHNvIHRoZSByaW5nJ3MgOjpiZWZvcmUgKHdoaWNoIGRyYXdzIHRoZSBh"
            "cmMpIHNlZXMgdGhlIHZhbHVlIHNldCBvbiB0aGUgcmluZy4gKi8KQHByb3BlcnR5IC0tbGctdmFs"
            "dWUgeyBzeW50YXg6ICI8bnVtYmVyPiI7IGluaGVyaXRzOiB0cnVlOyBpbml0aWFsLXZhbHVlOiAw"
            "OyB9Cgo6cm9vdCB7IC0tc2EtdGFiYmFyLWg6IDYwcHg7IC0tc2Etc2lkZWJhci13OiAyMTZweDsg"
            "fQoKaHRtbCwgYm9keSB7IG1hcmdpbjogMDsgfQpib2R5IHsgbWluLWhlaWdodDogMTAwZHZoOyB9"
            "Ci5zYS1yb290IHsgcG9zaXRpb246IHJlbGF0aXZlOyB6LWluZGV4OiAxOyBtaW4taGVpZ2h0OiAx"
            "MDBkdmg7IH0KLnNhLW5vc2NyaXB0IHsgcGFkZGluZzogdmFyKC0tbGctc3BhY2UteGwpOyB0ZXh0"
            "LWFsaWduOiBjZW50ZXI7IH0KCi8qIC0tLS0gaWNvbnM6IGEgbWFzayBvdmVyIGN1cnJlbnRDb2xv"
            "ciwgc28gdGhleSB0YWtlIHRoZSB0ZXh0IGNvbG91ciBpbiBib3RoIHRoZW1lcyAtLS0tLS0tLS0t"
            "LS0tICovCi5zYS1pIHsgZGlzcGxheTogaW5saW5lLWJsb2NrOyBmbGV4OiBub25lOyB3aWR0aDog"
            "MTZweDsgaGVpZ2h0OiAxNnB4OyBiYWNrZ3JvdW5kLWNvbG9yOiBjdXJyZW50Q29sb3I7IHZlcnRp"
            "Y2FsLWFsaWduOiAtM3B4OwogICAgICAgIC13ZWJraXQtbWFzazogdmFyKC0tc2EtaWNvbikgY2Vu"
            "dGVyIC8gY29udGFpbiBuby1yZXBlYXQ7IG1hc2s6IHZhcigtLXNhLWljb24pIGNlbnRlciAvIGNv"
            "bnRhaW4gbm8tcmVwZWF0OyB9Ci5zYS1pLWwgeyB3aWR0aDogMjJweDsgaGVpZ2h0OiAyMnB4OyB9"
            "Ci5zYS1pLW92ZXJ2aWV3IHsgLS1zYS1pY29uOiB1cmwoInZlbmRvci9sYWRhLWdsYXNzLzIuNi4w"
            "L2ljb25zL292ZXJ2aWV3LnN2ZyIpOyB9Ci5zYS1pLWZvbGRlciB7IC0tc2EtaWNvbjogdXJsKCJ2"
            "ZW5kb3IvbGFkYS1nbGFzcy8yLjYuMC9pY29ucy9mb2xkZXIuc3ZnIik7IH0KLnNhLWktYWN0aXZp"
            "dHkgeyAtLXNhLWljb246IHVybCgidmVuZG9yL2xhZGEtZ2xhc3MvMi42LjAvaWNvbnMvYWN0aXZp"
            "dHkuc3ZnIik7IH0KLnNhLWktdGVybWluYWwgeyAtLXNhLWljb246IHVybCgidmVuZG9yL2xhZGEt"
            "Z2xhc3MvMi42LjAvaWNvbnMvdGVybWluYWwuc3ZnIik7IH0KLnNhLWktZmlsZSB7IC0tc2EtaWNv"
            "bjogdXJsKCJ2ZW5kb3IvbGFkYS1nbGFzcy8yLjYuMC9pY29ucy9maWxlLnN2ZyIpOyB9Ci5zYS1p"
            "LWRvd25sb2FkIHsgLS1zYS1pY29uOiB1cmwoInZlbmRvci9sYWRhLWdsYXNzLzIuNi4wL2ljb25z"
            "L2Rvd25sb2FkLnN2ZyIpOyB9Ci5zYS1pLWFsZXJ0IHsgLS1zYS1pY29uOiB1cmwoInZlbmRvci9s"
            "YWRhLWdsYXNzLzIuNi4wL2ljb25zL2FsZXJ0LnN2ZyIpOyB9Ci5zYS1pLWNsb2NrIHsgLS1zYS1p"
            "Y29uOiB1cmwoInZlbmRvci9sYWRhLWdsYXNzLzIuNi4wL2ljb25zL2Nsb2NrLnN2ZyIpOyB9Ci5z"
            "YS1pLWJveCB7IC0tc2EtaWNvbjogdXJsKCJ2ZW5kb3IvbGFkYS1nbGFzcy8yLjYuMC9pY29ucy9i"
            "b3guc3ZnIik7IH0KLnNhLWktcG93ZXIgeyAtLXNhLWljb246IHVybCgiaWNvbnMvcG93ZXIuc3Zn"
            "Iik7IH0KLnNhLWktY3B1IHsgLS1zYS1pY29uOiB1cmwoImljb25zL2NwdS5zdmciKTsgfQouc2Et"
            "aS1tZW1vcnkgeyAtLXNhLWljb246IHVybCgiaWNvbnMvbWVtb3J5LnN2ZyIpOyB9Ci5zYS1pLWRp"
            "c2sgeyAtLXNhLWljb246IHVybCgiaWNvbnMvZGlzay5zdmciKTsgfQouc2EtaS1ncHUgeyAtLXNh"
            "LWljb246IHVybCgiaWNvbnMvZ3B1LnN2ZyIpOyB9Ci5zYS1pLXNlcnZpY2UgeyAtLXNhLWljb246"
            "IHVybCgiaWNvbnMvc2VydmljZS5zdmciKTsgfQouc2EtaS1sb2dvdXQgeyAtLXNhLWljb246IHVy"
            "bCgiaWNvbnMvbG9nb3V0LnN2ZyIpOyB9Ci5zYS1pLXVzZXJzIHsgLS1zYS1pY29uOiB1cmwoImlj"
            "b25zL3VzZXJzLnN2ZyIpOyB9Ci5zYS1pLWxvY2sgeyAtLXNhLWljb246IHVybCgidmVuZG9yL2xh"
            "ZGEtZ2xhc3MvMi42LjAvaWNvbnMvbG9jay5zdmciKTsgfQouc2EtaS1jaGV2cm9uLXJpZ2h0IHsg"
            "LS1zYS1pY29uOiB1cmwoInZlbmRvci9sYWRhLWdsYXNzLzIuNi4wL2ljb25zL2NoZXZyb24tcmln"
            "aHQuc3ZnIik7IH0KLnNhLWkteCB7IC0tc2EtaWNvbjogdXJsKCJ2ZW5kb3IvbGFkYS1nbGFzcy8y"
            "LjYuMC9pY29ucy94LnN2ZyIpOyB9Ci5zYS1pLWV5ZSB7IC0tc2EtaWNvbjogdXJsKCJ2ZW5kb3Iv"
            "bGFkYS1nbGFzcy8yLjYuMC9pY29ucy9leWUuc3ZnIik7IH0KLnNhLWktcGx1cyB7IC0tc2EtaWNv"
            "bjogdXJsKCJ2ZW5kb3IvbGFkYS1nbGFzcy8yLjYuMC9pY29ucy9wbHVzLnN2ZyIpOyB9Ci5zYS1p"
            "LXNlYXJjaCB7IC0tc2EtaWNvbjogdXJsKCJ2ZW5kb3IvbGFkYS1nbGFzcy8yLjYuMC9pY29ucy9z"
            "ZWFyY2guc3ZnIik7IH0KLnNhLWktY2hlY2stY2lyY2xlIHsgLS1zYS1pY29uOiB1cmwoInZlbmRv"
            "ci9sYWRhLWdsYXNzLzIuNi4wL2ljb25zL2NoZWNrLWNpcmNsZS5zdmciKTsgfQouc2EtaS1pbmZv"
            "IHsgLS1zYS1pY29uOiB1cmwoInZlbmRvci9sYWRhLWdsYXNzLzIuNi4wL2ljb25zL2luZm8uc3Zn"
            "Iik7IH0KLnNhLWktc2hpZWxkLWNoZWNrIHsgLS1zYS1pY29uOiB1cmwoInZlbmRvci9sYWRhLWds"
            "YXNzLzIuNi4wL2ljb25zL3NoaWVsZC1jaGVjay5zdmciKTsgfQouc2EtaS1rZXkgeyAtLXNhLWlj"
            "b246IHVybCgidmVuZG9yL2xhZGEtZ2xhc3MvMi42LjAvaWNvbnMva2V5LnN2ZyIpOyB9Ci5zYS1p"
            "LXRyYXNoIHsgLS1zYS1pY29uOiB1cmwoInZlbmRvci9sYWRhLWdsYXNzLzIuNi4wL2ljb25zL3Ry"
            "YXNoLnN2ZyIpOyB9Ci5zYS1pLWxpbmsgeyAtLXNhLWljb246IHVybCgidmVuZG9yL2xhZGEtZ2xh"
            "c3MvMi42LjAvaWNvbnMvbGluay5zdmciKTsgfQouc2EtaS11cGxvYWQgeyAtLXNhLWljb246IHVy"
            "bCgidmVuZG9yL2xhZGEtZ2xhc3MvMi42LjAvaWNvbnMvdXBsb2FkLnN2ZyIpOyB9Ci5zYS1pLW1l"
            "bnUgeyAtLXNhLWljb246IHVybCgidmVuZG9yL2xhZGEtZ2xhc3MvMi42LjAvaWNvbnMvbWVudS5z"
            "dmciKTsgfQouc2EtaS1lZGl0IHsgLS1zYS1pY29uOiB1cmwoInZlbmRvci9sYWRhLWdsYXNzLzIu"
            "Ni4wL2ljb25zL2VkaXQuc3ZnIik7IH0KLnNhLWktc2hpZWxkIHsgLS1zYS1pY29uOiB1cmwoInZl"
            "bmRvci9sYWRhLWdsYXNzLzIuNi4wL2ljb25zL3NoaWVsZC5zdmciKTsgfQouc2EtaS1yZWZyZXNo"
            "IHsgLS1zYS1pY29uOiB1cmwoInZlbmRvci9sYWRhLWdsYXNzLzIuNi4wL2ljb25zL3JlZnJlc2gu"
            "c3ZnIik7IH0KLnNhLWktaW1hZ2UgeyAtLXNhLWljb246IHVybCgiaWNvbnMvaW1hZ2Uuc3ZnIik7"
            "IH0KLnNhLWktdmlkZW8geyAtLXNhLWljb246IHVybCgiaWNvbnMvdmlkZW8uc3ZnIik7IH0KLnNh"
            "LWktYXVkaW8geyAtLXNhLWljb246IHVybCgiaWNvbnMvYXVkaW8uc3ZnIik7IH0KLnNhLWktY29k"
            "ZSB7IC0tc2EtaWNvbjogdXJsKCJpY29ucy9jb2RlLnN2ZyIpOyB9Ci5zYS1pLXRleHQgeyAtLXNh"
            "LWljb246IHVybCgiaWNvbnMvdGV4dC5zdmciKTsgfQouc2EtaS1zaGVldCB7IC0tc2EtaWNvbjog"
            "dXJsKCJpY29ucy9zaGVldC5zdmciKTsgfQouc2EtaS1jdXQgeyAtLXNhLWljb246IHVybCgiaWNv"
            "bnMvY3V0LnN2ZyIpOyB9Ci5zYS1pLXBhc3RlIHsgLS1zYS1pY29uOiB1cmwoImljb25zL3Bhc3Rl"
            "LnN2ZyIpOyB9Ci5zYS1pLXJlbmFtZSB7IC0tc2EtaWNvbjogdXJsKCJpY29ucy9yZW5hbWUuc3Zn"
            "Iik7IH0KLnNhLWktbW92ZSB7IC0tc2EtaWNvbjogdXJsKCJpY29ucy9tb3ZlLnN2ZyIpOyB9Ci5z"
            "YS1pLWNvcHkgeyAtLXNhLWljb246IHVybCgidmVuZG9yL2xhZGEtZ2xhc3MvMi42LjAvaWNvbnMv"
            "Y29weS5zdmciKTsgfQouc2EtaS1leHRlcm5hbCB7IC0tc2EtaWNvbjogdXJsKCJ2ZW5kb3IvbGFk"
            "YS1nbGFzcy8yLjYuMC9pY29ucy9leHRlcm5hbC5zdmciKTsgfQoKLyogLS0tLSBwZXItbWV0cmlj"
            "IGFjY2VudHM6IGEgZGF0YS1hY2NlbnQgb24gYSBjYXJkIHJlLXJlc29sdmVzIHRoZSBhY2NlbnQg"
            "dGhlcmUgLS0tLS0tLS0tLS0tLS0tLSAqLwouc2EtbWV0cmljIHsgLS1sZy1hY2NlbnQ6IHZhcigt"
            "LWxnLWFjY2VudC1kKTsgLS1sZy1hY2NlbnQtMjogdmFyKC0tbGctYWNjZW50LTItZCk7IH0KQG1l"
            "ZGlhIChwcmVmZXJzLWNvbG9yLXNjaGVtZTogbGlnaHQpIHsKICAuc2EtbWV0cmljIHsgLS1sZy1h"
            "Y2NlbnQ6IHZhcigtLWxnLWFjY2VudC1sKTsgLS1sZy1hY2NlbnQtMjogdmFyKC0tbGctYWNjZW50"
            "LTItbCk7IH0KfQoKLyogLS0tLSBza2lwIGxpbmsgLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLSAq"
            "Lwouc2Etc2tpcCB7IHBvc2l0aW9uOiBmaXhlZDsgei1pbmRleDogMTEwMDsgdG9wOiBtYXgodmFy"
            "KC0tbGctc3BhY2UtcyksIGVudihzYWZlLWFyZWEtaW5zZXQtdG9wKSk7IGxlZnQ6IG1heCh2YXIo"
            "LS1sZy1zcGFjZS1zKSwgZW52KHNhZmUtYXJlYS1pbnNldC1sZWZ0KSk7CiAgICAgICAgICAgdHJh"
            "bnNmb3JtOiB0cmFuc2xhdGVZKC0yMDAlKTsgYmFja2dyb3VuZC1jb2xvcjogdmFyKC0tbGctc3Vy"
            "ZmFjZSk7IH0KLnNhLXNraXA6Zm9jdXMgeyB0cmFuc2Zvcm06IG5vbmU7IH0KLnNhLW1haW46Zm9j"
            "dXMgeyBvdXRsaW5lOiBub25lOyB9Ci5zYS1wYWdlLXRpdGxlW3RhYmluZGV4PSItMSJdOmZvY3Vz"
            "IHsgb3V0bGluZTogbm9uZTsgfQoKLyogLS0tLSBib290LCBzdG9wcGVkIC0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLSAqLwouc2EtYm9vdCwgLnNhLXN0b3BwZWQtcGFnZSB7IG1pbi1oZWlnaHQ6IDEwMGR2"
            "aDsgZGlzcGxheTogZ3JpZDsgcGxhY2UtY29udGVudDogY2VudGVyOyBqdXN0aWZ5LWl0ZW1zOiBj"
            "ZW50ZXI7IGdhcDogdmFyKC0tbGctc3BhY2UtbSk7CiAgICAgICAgICAgICAgICAgICAgICAgICAg"
            "ICAgcGFkZGluZzogbWF4KHZhcigtLWxnLXNwYWNlLWwpLCBlbnYoc2FmZS1hcmVhLWluc2V0LXRv"
            "cCkpIG1heCh2YXIoLS1sZy1zcGFjZS1sKSwgZW52KHNhZmUtYXJlYS1pbnNldC1yaWdodCkpCiAg"
            "ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgbWF4KHZhcigtLWxnLXNwYWNlLWwp"
            "LCBlbnYoc2FmZS1hcmVhLWluc2V0LWJvdHRvbSkpIG1heCh2YXIoLS1sZy1zcGFjZS1sKSwgZW52"
            "KHNhZmUtYXJlYS1pbnNldC1sZWZ0KSk7IH0KLnNhLXN0b3BwZWQgeyB3aWR0aDogbWluKDQ0MHB4"
            "LCBjYWxjKDEwMHZ3IC0gMiAqIHZhcigtLWxnLXNwYWNlLWwpKSk7IH0KLnNhLXN0b3BwZWQgLmxn"
            "LXN0YXRlLXRpdGxlIHsgZm9udC1zaXplOiB2YXIoLS1sZy1mcy10aXRsZSk7IH0KCi8qIC0tLS0g"
            "bG9naW4gLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLSAqLwouc2EtbG9naW4tcGFnZSB7IG1pbi1o"
            "ZWlnaHQ6IDEwMGR2aDsgZGlzcGxheTogZ3JpZDsgcGxhY2UtY29udGVudDogY2VudGVyOyBqdXN0"
            "aWZ5LWl0ZW1zOiBjZW50ZXI7IGdhcDogdmFyKC0tbGctc3BhY2UtbCk7CiAgICAgICAgICAgICAg"
            "ICAgcGFkZGluZzogbWF4KHZhcigtLWxnLXNwYWNlLWwpLCBlbnYoc2FmZS1hcmVhLWluc2V0LXRv"
            "cCkpIG1heCh2YXIoLS1sZy1zcGFjZS1sKSwgZW52KHNhZmUtYXJlYS1pbnNldC1yaWdodCkpCiAg"
            "ICAgICAgICAgICAgICAgICAgICAgICAgbWF4KHZhcigtLWxnLXNwYWNlLWwpLCBlbnYoc2FmZS1h"
            "cmVhLWluc2V0LWJvdHRvbSkpIG1heCh2YXIoLS1sZy1zcGFjZS1sKSwgZW52KHNhZmUtYXJlYS1p"
            "bnNldC1sZWZ0KSk7IH0KLnNhLWxvZ2luIHsgd2lkdGg6IG1pbigzODBweCwgY2FsYygxMDB2dyAt"
            "IDIgKiB2YXIoLS1sZy1zcGFjZS1sKSkpOyBwYWRkaW5nOiB2YXIoLS1sZy1zcGFjZS14bCk7IGRp"
            "c3BsYXk6IGdyaWQ7IGdhcDogdmFyKC0tbGctc3BhY2Utcyk7CiAgICAgICAgICAgIHRleHQtYWxp"
            "Z246IGNlbnRlcjsgfQouc2EtbG9naW4tYXJ0IHsgd2lkdGg6IDExMnB4OyBoZWlnaHQ6IDExMnB4"
            "OyBtYXJnaW46IGNhbGMoLTEgKiB2YXIoLS1sZy1zcGFjZS1zKSkgYXV0byAwOyB9Ci5zYS1sb2dp"
            "bi10aXRsZSB7IG1hcmdpbjogMDsgZm9udC1zaXplOiAyMnB4OyBmb250LXdlaWdodDogNjUwOyBs"
            "ZXR0ZXItc3BhY2luZzogLS4wMmVtOyB9Ci5zYS1sb2dpbi1sZWFkIHsgbWFyZ2luOiAwIDAgdmFy"
            "KC0tbGctc3BhY2Utcyk7IGNvbG9yOiB2YXIoLS1sZy1tdXRlZCk7IH0KLnNhLWxvZ2luLW5vdGlj"
            "ZSB7IG1hcmdpbjogMDsgdGV4dC1hbGlnbjogbGVmdDsgfQouc2EtbG9naW4tZm9ybSB7IGRpc3Bs"
            "YXk6IGdyaWQ7IGdhcDogdmFyKC0tbGctc3BhY2UtbSk7IHRleHQtYWxpZ246IGxlZnQ7IH0KLnNh"
            "LWxvZ2luLWlucHV0LCAuc2EtbG9naW4tYnV0dG9uIHsgbWluLWhlaWdodDogdmFyKC0tbGctdG91"
            "Y2gpOyBmb250LXNpemU6IDE1cHg7IH0KLnNhLWxvZ2luLWJ1dHRvbiB7IHdpZHRoOiAxMDAlOyB9"
            "Ci5zYS1sb2dpbi1lcnJvciB7IG1hcmdpbjogMDsgY29sb3I6IHZhcigtLWxnLWJhZC10ZXh0KTsg"
            "Zm9udC13ZWlnaHQ6IDUwMDsgfQouc2EtbG9naW4tZXJyb3I6ZW1wdHkgeyBkaXNwbGF5OiBub25l"
            "OyB9Ci5zYS1sb2dpbi1mb290ZXIgeyBtYXJnaW46IDA7IGZvbnQtdmFyaWFudC1udW1lcmljOiB0"
            "YWJ1bGFyLW51bXM7IH0KCi8qIC0tLS0gdGhlIG1hY2hpbmUgZ3JhcGhpYyAtLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0gKi8K"
            "LnNhLW1hY2hpbmUgeyBkaXNwbGF5OiBibG9jazsgd2lkdGg6IDEwMCU7IGhlaWdodDogMTAwJTsg"
            "b3ZlcmZsb3c6IHZpc2libGU7IGNvbG9yOiB2YXIoLS1sZy10ZXh0KTsgfQouc2EtbWFjaGluZS1z"
            "aGFkb3cgeyBmaWxsOiB2YXIoLS1sZy1nbGFzcy1zaGFkb3cpOyBvcGFjaXR5OiAuMzU7IH0KLnNh"
            "LW1hY2hpbmUtYm9keSB7IGZpbGw6IGNvbG9yLW1peChpbiBzcmdiLCB2YXIoLS1sZy1zdXJmYWNl"
            "KSA4MiUsIHZhcigtLWxnLWFjY2VudCkpOyBzdHJva2U6IGNvbG9yLW1peChpbiBzcmdiLCB2YXIo"
            "LS1sZy10ZXh0KSA1NSUsIHRyYW5zcGFyZW50KTsgc3Ryb2tlLXdpZHRoOiAxLjc7IH0KLnNhLW1h"
            "Y2hpbmUtc2hlZW4geyBzdHJva2U6IHZhcigtLWxnLWdsYXNzLWhpZ2hsaWdodCk7IHN0cm9rZS13"
            "aWR0aDogMS41OyBzdHJva2UtbGluZWNhcDogcm91bmQ7IH0KLnNhLWJheS1mYWNlIHsgZmlsbDog"
            "Y29sb3ItbWl4KGluIHNyZ2IsIHZhcigtLWxnLWFjY2VudCkgMTQlLCB2YXIoLS1sZy1zdXJmYWNl"
            "KSk7IHN0cm9rZTogY29sb3ItbWl4KGluIHNyZ2IsIHZhcigtLWxnLXRleHQpIDI4JSwgdHJhbnNw"
            "YXJlbnQpOyBzdHJva2Utd2lkdGg6IDEuMjsgfQouc2EtYmF5LXNsb3QgeyBzdHJva2U6IGNvbG9y"
            "LW1peChpbiBzcmdiLCB2YXIoLS1sZy10ZXh0KSAzMCUsIHRyYW5zcGFyZW50KTsgc3Ryb2tlLXdp"
            "ZHRoOiAxLjc7IHN0cm9rZS1saW5lY2FwOiByb3VuZDsgfQouc2EtbWFjaGluZS1mZWV0IHsgc3Ry"
            "b2tlOiBjb2xvci1taXgoaW4gc3JnYiwgdmFyKC0tbGctdGV4dCkgNTUlLCB0cmFuc3BhcmVudCk7"
            "IHN0cm9rZS13aWR0aDogMS43OyBzdHJva2UtbGluZWNhcDogcm91bmQ7IH0KLnNhLWxlZCB7IGZp"
            "bGw6IHZhcigtLWxnLWFjY2VudC0yKTsgfQouc2EtbGVkLWxpdmUgeyBmaWxsOiB2YXIoLS1sZy1v"
            "ayk7IH0KLnNhLWxlZC5zYS1ibGluayB7IGFuaW1hdGlvbjogc2EtYmxpbmsgNzAwbXMgdmFyKC0t"
            "bGctZWFzZS1vdXQpOyB9CkBrZXlmcmFtZXMgc2EtYmxpbmsgeyAwJSB7IG9wYWNpdHk6IC4yNTsg"
            "fSAzMCUgeyBvcGFjaXR5OiAxOyBmaWx0ZXI6IGRyb3Atc2hhZG93KDAgMCAzcHggdmFyKC0tbGct"
            "b2spKTsgfSAxMDAlIHsgb3BhY2l0eTogMTsgfSB9Ci5zYS1tYXJrLXN2ZyB7IHdpZHRoOiAxOHB4"
            "OyBoZWlnaHQ6IDE4cHg7IGZpbGw6IG5vbmU7IHN0cm9rZTogY3VycmVudENvbG9yOyBzdHJva2Ut"
            "d2lkdGg6IDEuNzsgc3Ryb2tlLWxpbmVjYXA6IHJvdW5kOyBzdHJva2UtbGluZWpvaW46IHJvdW5k"
            "OyB9Ci5zYS1tYXJrLWxlZCB7IGZpbGw6IHZhcigtLWxnLW9rKTsgc3Ryb2tlOiBub25lOyB9Cgov"
            "KiAtLS0tIHRoZSBhcHAgc2hlbGw6IHNpZGViYXIgZnJvbSA3NjggcHgsIGJvdHRvbSBiYXIgYmVs"
            "b3cgLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tICovCi5zYS1hcHAgeyBk"
            "aXNwbGF5OiBncmlkOyBncmlkLXRlbXBsYXRlLWNvbHVtbnM6IHZhcigtLXNhLXNpZGViYXItdykg"
            "bWlubWF4KDAsIDFmcik7IGdhcDogdmFyKC0tbGctc3BhY2UtbSk7IGFsaWduLWl0ZW1zOiBzdGFy"
            "dDsKICAgICAgICAgIG1pbi1oZWlnaHQ6IDEwMGR2aDsKICAgICAgICAgIHBhZGRpbmc6IG1heCh2"
            "YXIoLS1sZy1zcGFjZS1tKSwgZW52KHNhZmUtYXJlYS1pbnNldC10b3ApKSBtYXgodmFyKC0tbGct"
            "c3BhY2UtbSksIGVudihzYWZlLWFyZWEtaW5zZXQtcmlnaHQpKQogICAgICAgICAgICAgICAgICAg"
            "bWF4KHZhcigtLWxnLXNwYWNlLW0pLCBlbnYoc2FmZS1hcmVhLWluc2V0LWJvdHRvbSkpIG1heCh2"
            "YXIoLS1sZy1zcGFjZS1tKSwgZW52KHNhZmUtYXJlYS1pbnNldC1sZWZ0KSk7IH0KLnNhLXNpZGVi"
            "YXIgeyBwb3NpdGlvbjogc3RpY2t5OyB0b3A6IHZhcigtLWxnLXNwYWNlLW0pOyBkaXNwbGF5OiBn"
            "cmlkOyBnYXA6IHZhcigtLWxnLXNwYWNlLXMpOyB9Ci5zYS1icmFuZCB7IGZvbnQtc2l6ZTogMTRw"
            "eDsgbGV0dGVyLXNwYWNpbmc6IC0uMDFlbTsgfQouc2EtbWFyayB7IHdpZHRoOiAzMHB4OyBoZWln"
            "aHQ6IDMwcHg7IH0KLnNhLW5hdi1saW5rIHsgZm9udC1zaXplOiAxM3B4OyB9Ci5zYS1uYXYtbGlu"
            "ayAuc2EtaSB7IHdpZHRoOiAxN3B4OyBoZWlnaHQ6IDE3cHg7IH0KLnNhLW5hdi1saW5rW2FyaWEt"
            "Y3VycmVudD0icGFnZSJdIC5zYS1pIHsgY29sb3I6IHZhcigtLWxnLWFjY2VudCk7IH0KLnNhLWNv"
            "bnRlbnQgeyBtaW4td2lkdGg6IDA7IG1pbi1oZWlnaHQ6IGNhbGMoMTAwZHZoIC0gMiAqIHZhcigt"
            "LWxnLXNwYWNlLW0pKTsgZGlzcGxheTogZ3JpZDsgZ3JpZC10ZW1wbGF0ZS1yb3dzOiAxZnIgYXV0"
            "bzsgZ2FwOiB2YXIoLS1sZy1zcGFjZS1sKTsgfQouc2EtbWFpbiB7IG1pbi13aWR0aDogMDsgfQou"
            "c2EtdGFiYmFyIHsgZGlzcGxheTogbm9uZTsgfQoKLnNhLWZvb3RlciB7IGRpc3BsYXk6IGZsZXg7"
            "IGZsZXgtd3JhcDogd3JhcDsgYWxpZ24taXRlbXM6IGNlbnRlcjsganVzdGlmeS1jb250ZW50OiBz"
            "cGFjZS1iZXR3ZWVuOyBnYXA6IHZhcigtLWxnLXNwYWNlLXMpIHZhcigtLWxnLXNwYWNlLW0pOwog"
            "ICAgICAgICAgICAgcGFkZGluZzogdmFyKC0tbGctc3BhY2UtcykgdmFyKC0tbGctc3BhY2UteHMp"
            "OyBib3JkZXItdG9wOiAxcHggc29saWQgdmFyKC0tbGctbGluZSk7IGNvbG9yOiB2YXIoLS1sZy1t"
            "dXRlZCk7IGZvbnQtc2l6ZTogdmFyKC0tbGctZnMtc21hbGwpOyB9Ci5zYS1mb290ZXItaW5mbyB7"
            "IGRpc3BsYXk6IGZsZXg7IGZsZXgtd3JhcDogd3JhcDsgYWxpZ24taXRlbXM6IGNlbnRlcjsgZ2Fw"
            "OiB2YXIoLS1sZy1zcGFjZS14cykgdmFyKC0tbGctc3BhY2UtbSk7IG1pbi13aWR0aDogMDsgfQou"
            "c2EtZm9vdGVyLWl0ZW0geyBkaXNwbGF5OiBpbmxpbmUtZmxleDsgYWxpZ24taXRlbXM6IGNlbnRl"
            "cjsgZ2FwOiB2YXIoLS1sZy1zcGFjZS14cyk7IGZvbnQtdmFyaWFudC1udW1lcmljOiB0YWJ1bGFy"
            "LW51bXM7IG92ZXJmbG93LXdyYXA6IGFueXdoZXJlOyB9Ci5zYS1mb290ZXItaG9zdCAuc2EtbWFy"
            "ay1zdmcgeyB3aWR0aDogMTRweDsgaGVpZ2h0OiAxNHB4OyB9Ci5zYS1mb290ZXItYWN0aW9ucyB7"
            "IGRpc3BsYXk6IGZsZXg7IGZsZXgtd3JhcDogd3JhcDsgZ2FwOiB2YXIoLS1sZy1zcGFjZS1zKTsg"
            "fQouc2EtZm9vdGVyLWJ0biB7IG1pbi1oZWlnaHQ6IHZhcigtLWxnLXRvdWNoKTsgfQoKQG1lZGlh"
            "IChtYXgtd2lkdGg6IDc2Ny45OHB4KSB7CiAgLnNhLWFwcCB7IGdyaWQtdGVtcGxhdGUtY29sdW1u"
            "czogbWlubWF4KDAsIDFmcik7IHBhZGRpbmc6IG1heCh2YXIoLS1sZy1zcGFjZS1zKSwgZW52KHNh"
            "ZmUtYXJlYS1pbnNldC10b3ApKSBtYXgodmFyKC0tbGctc3BhY2UtcyksIGVudihzYWZlLWFyZWEt"
            "aW5zZXQtcmlnaHQpKQogICAgICAgICAgICBjYWxjKHZhcigtLXNhLXRhYmJhci1oKSArIHZhcigt"
            "LWxnLXNwYWNlLXMpICsgZW52KHNhZmUtYXJlYS1pbnNldC1ib3R0b20pKSBtYXgodmFyKC0tbGct"
            "c3BhY2UtcyksIGVudihzYWZlLWFyZWEtaW5zZXQtbGVmdCkpOyB9CiAgLnNhLXNpZGViYXIgeyBk"
            "aXNwbGF5OiBub25lOyB9CiAgLnNhLWNvbnRlbnQgeyBtaW4taGVpZ2h0OiAwOyB9CiAgLnNhLWZv"
            "b3RlciB7IGZsZXgtZGlyZWN0aW9uOiBjb2x1bW47IGFsaWduLWl0ZW1zOiBzdHJldGNoOyB9CiAg"
            "LnNhLWZvb3Rlci1hY3Rpb25zIHsgZGlzcGxheTogZ3JpZDsgZ3JpZC10ZW1wbGF0ZS1jb2x1bW5z"
            "OiAxZnIgMWZyOyB9CiAgLyogVGhlIGJvdHRvbSBiYXI6IGV2ZXJ5IHNlY3Rpb24sIHNjcm9sbGlu"
            "ZyBzaWRld2F5cyBpbnNpZGUgdGhlIGJhciAobmV2ZXIgdGhlIHBhZ2UpLiAqLwogIC5zYS10YWJi"
            "YXIgeyBwb3NpdGlvbjogZml4ZWQ7IHotaW5kZXg6IDUwOyBpbnNldDogYXV0byAwIDAgMDsgZGlz"
            "cGxheTogZmxleDsgZ2FwOiAycHg7IG92ZXJmbG93LXg6IGF1dG87IHNjcm9sbGJhci13aWR0aDog"
            "bm9uZTsKICAgICAgICAgICAgICAgc2Nyb2xsLXNuYXAtdHlwZTogeCBwcm94aW1pdHk7IG92ZXJz"
            "Y3JvbGwtYmVoYXZpb3IteDogY29udGFpbjsKICAgICAgICAgICAgICAgcGFkZGluZzogNnB4IG1h"
            "eCg2cHgsIGVudihzYWZlLWFyZWEtaW5zZXQtcmlnaHQpKSBjYWxjKDZweCArIGVudihzYWZlLWFy"
            "ZWEtaW5zZXQtYm90dG9tKSkgbWF4KDZweCwgZW52KHNhZmUtYXJlYS1pbnNldC1sZWZ0KSk7CiAg"
            "ICAgICAgICAgICAgIGJhY2tncm91bmQtY29sb3I6IHZhcigtLWxnLWdsYXNzLXN0cm9uZyk7IGJh"
            "Y2tncm91bmQtaW1hZ2U6IGxpbmVhci1ncmFkaWVudCgxODBkZWcsIHZhcigtLWxnLWdsYXNzLWZp"
            "bGwtdG9wKSwgdmFyKC0tbGctZ2xhc3MtZmlsbC1ib3R0b20pKTsKICAgICAgICAgICAgICAgYm9y"
            "ZGVyLXRvcDogMXB4IHNvbGlkIHZhcigtLWxnLWdsYXNzLWVkZ2UpOyAtd2Via2l0LWJhY2tkcm9w"
            "LWZpbHRlcjogdmFyKC0tbGctYmx1cik7IGJhY2tkcm9wLWZpbHRlcjogdmFyKC0tbGctYmx1cik7"
            "IH0KICAuc2EtdGFiYmFyOjotd2Via2l0LXNjcm9sbGJhciB7IGRpc3BsYXk6IG5vbmU7IH0KICAu"
            "c2EtdGFiIHsgZmxleDogMSAwIDY0cHg7IG1pbi1oZWlnaHQ6IDQ4cHg7IHNjcm9sbC1zbmFwLWFs"
            "aWduOiBzdGFydDsgZGlzcGxheTogZ3JpZDsganVzdGlmeS1pdGVtczogY2VudGVyOyBhbGlnbi1j"
            "b250ZW50OiBjZW50ZXI7IGdhcDogM3B4OwogICAgICAgICAgICBwYWRkaW5nOiA0cHggNnB4OyBi"
            "b3JkZXItcmFkaXVzOiB2YXIoLS1sZy1yYWRpdXMtY29udHJvbCk7IGNvbG9yOiB2YXIoLS1sZy1t"
            "dXRlZCk7IHRleHQtZGVjb3JhdGlvbjogbm9uZTsgZm9udC1zaXplOiAxMC41cHg7IGZvbnQtd2Vp"
            "Z2h0OiA1MDA7CiAgICAgICAgICAgIHRyYW5zaXRpb246IGNvbG9yIHZhcigtLWxnLWR1ci1xdWlj"
            "aykgdmFyKC0tbGctZWFzZS1vdXQpLCBiYWNrZ3JvdW5kIHZhcigtLWxnLWR1ci1xdWljaykgdmFy"
            "KC0tbGctZWFzZS1vdXQpOyB9CiAgLnNhLXRhYiAuc2EtaSB7IHdpZHRoOiAyMHB4OyBoZWlnaHQ6"
            "IDIwcHg7IHRyYW5zaXRpb246IHRyYW5zZm9ybSB2YXIoLS1sZy1kdXItcXVpY2spIHZhcigtLWxn"
            "LWVhc2Utb3V0KTsgfQogIC5zYS10YWJbYXJpYS1jdXJyZW50PSJwYWdlIl0geyBjb2xvcjogdmFy"
            "KC0tbGctdGV4dCk7IGJhY2tncm91bmQ6IGNvbG9yLW1peChpbiBzcmdiLCB2YXIoLS1sZy1hY2Nl"
            "bnQpIDE0JSwgdHJhbnNwYXJlbnQpOyB9CiAgLnNhLXRhYlthcmlhLWN1cnJlbnQ9InBhZ2UiXSAu"
            "c2EtaSB7IGNvbG9yOiB2YXIoLS1sZy1hY2NlbnQpOyB0cmFuc2Zvcm06IHRyYW5zbGF0ZVkoLTFw"
            "eCk7IH0KICAuc2EtdGFiOmZvY3VzLXZpc2libGUgeyBvdXRsaW5lLW9mZnNldDogLTJweDsgfQp9"
            "CgovKiBOYXJyb3cgcGhvbmVzOiA0NCBweCBpY29uIGJ1dHRvbnMgKG5hbWVkIGJ5IGFyaWEtbGFi"
            "ZWwpLCBzY3JvbGxpbmcgc2lkZXdheXMgaW5zaWRlIHRoZSBiYXIgd2hlbiB0aGUKICAgc2VjdGlv"
            "bnMgZG9uJ3QgYWxsIGZpdCAobmluZSBvZiB0aGVtIG5lZWQgMzk2IHB4KTsgb25seSB0aGUgYWN0"
            "aXZlIG9uZSBzaG93cyBpdHMgdGV4dC4gKi8KQG1lZGlhIChtYXgtd2lkdGg6IDQ3OS45OHB4KSB7"
            "CiAgLnNhLXRhYmJhciB7IGdhcDogMDsgc2Nyb2xsLXNuYXAtdHlwZTogbm9uZTsgcGFkZGluZy1s"
            "ZWZ0OiBtYXgoNHB4LCBlbnYoc2FmZS1hcmVhLWluc2V0LWxlZnQpKTsgcGFkZGluZy1yaWdodDog"
            "bWF4KDRweCwgZW52KHNhZmUtYXJlYS1pbnNldC1yaWdodCkpOyB9CiAgLnNhLXRhYiB7IGZsZXg6"
            "IDEgMSA0NHB4OyBtaW4td2lkdGg6IDQ0cHg7IG1pbi1oZWlnaHQ6IDQ4cHg7IHBhZGRpbmc6IDRw"
            "eCAycHg7IH0KICAuc2EtdGFiOm5vdChbYXJpYS1jdXJyZW50PSJwYWdlIl0pIC5zYS1uYXYtbGFi"
            "ZWwgeyBkaXNwbGF5OiBub25lOyB9CiAgLnNhLXRhYlthcmlhLWN1cnJlbnQ9InBhZ2UiXSB7IGZs"
            "ZXg6IDAgMSBhdXRvOyBwYWRkaW5nLWlubGluZTogNnB4OyB9CiAgLnNhLXRhYlthcmlhLWN1cnJl"
            "bnQ9InBhZ2UiXSAuc2EtbmF2LWxhYmVsIHsgZm9udC1zaXplOiAxMHB4OyB3aGl0ZS1zcGFjZTog"
            "bm93cmFwOyB9Cn0KCi8qIC0tLS0gc2VjdGlvbiB0cmFuc2l0aW9uIC0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tICov"
            "Ci5zYS1lbnRlciB7IGFuaW1hdGlvbjogc2Etc2VjdGlvbi1pbiB2YXIoLS1sZy1kdXItc3RhbmRh"
            "cmQpIHZhcigtLWxnLWVhc2Utb3V0KTsgfQpAa2V5ZnJhbWVzIHNhLXNlY3Rpb24taW4geyBmcm9t"
            "IHsgb3BhY2l0eTogLjM1OyB0cmFuc2Zvcm06IHRyYW5zbGF0ZVkoNnB4KTsgfSB9CgovKiAtLS0t"
            "IHBhZ2VzIC0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0gKi8KLnNhLXBhZ2UgeyBkaXNwbGF5OiBn"
            "cmlkOyBncmlkLXRlbXBsYXRlLWNvbHVtbnM6IG1pbm1heCgwLCAxZnIpOyBnYXA6IHZhcigtLWxn"
            "LXNwYWNlLW0pOyB9Ci5zYS1wYWdlLWhlYWQgeyBkaXNwbGF5OiBmbGV4OyBmbGV4LXdyYXA6IHdy"
            "YXA7IGFsaWduLWl0ZW1zOiBiYXNlbGluZTsganVzdGlmeS1jb250ZW50OiBzcGFjZS1iZXR3ZWVu"
            "OyBnYXA6IHZhcigtLWxnLXNwYWNlLXhzKSB2YXIoLS1sZy1zcGFjZS1tKTsKICAgICAgICAgICAg"
            "ICAgIHBhZGRpbmc6IHZhcigtLWxnLXNwYWNlLXhzKSB2YXIoLS1sZy1zcGFjZS14cykgMDsgfQou"
            "c2EtcGFnZS10aXRsZSB7IG1hcmdpbjogMDsgZm9udC1zaXplOiAyMnB4OyBmb250LXdlaWdodDog"
            "NjUwOyBsZXR0ZXItc3BhY2luZzogLS4wMmVtOyB9Ci5zYS1sYXRlciB7IHBhZGRpbmc6IHZhcigt"
            "LWxnLXNwYWNlLXhsKSB2YXIoLS1sZy1zcGFjZS1tKTsgfQoKLnNhLWxpdmUgeyBkaXNwbGF5OiBp"
            "bmxpbmUtZmxleDsgYWxpZ24taXRlbXM6IGNlbnRlcjsgZ2FwOiB2YXIoLS1sZy1zcGFjZS1zKTsg"
            "bWFyZ2luOiAwOyBmb250LXNpemU6IHZhcigtLWxnLWZzLXNtYWxsKTsgZm9udC12YXJpYW50LW51"
            "bWVyaWM6IHRhYnVsYXItbnVtczsgfQouc2EtbGl2ZS1kb3QgeyBwb3NpdGlvbjogcmVsYXRpdmU7"
            "IHdpZHRoOiA4cHg7IGhlaWdodDogOHB4OyBib3JkZXItcmFkaXVzOiA1MCU7IGJhY2tncm91bmQ6"
            "IHZhcigtLWxnLW9rKTsgZmxleDogbm9uZTsgfQouc2EtbGl2ZS1kb3Q6OmFmdGVyIHsgY29udGVu"
            "dDogIiI7IHBvc2l0aW9uOiBhYnNvbHV0ZTsgaW5zZXQ6IDA7IGJvcmRlci1yYWRpdXM6IDUwJTsg"
            "YmFja2dyb3VuZDogdmFyKC0tbGctb2spOyBhbmltYXRpb246IHNhLXBpbmcgMnMgdmFyKC0tbGct"
            "ZWFzZS1vdXQpIGluZmluaXRlOyB9CkBrZXlmcmFtZXMgc2EtcGluZyB7IGZyb20geyB0cmFuc2Zv"
            "cm06IHNjYWxlKDEpOyBvcGFjaXR5OiAuNjsgfSB0byB7IHRyYW5zZm9ybTogc2NhbGUoMi42KTsg"
            "b3BhY2l0eTogMDsgfSB9CgovKiAtLS0tIGRhc2hib2FyZCAtLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LSAqLwouc2EtdG9wIHsgZGlzcGxheTogZ3JpZDsgZ3JpZC10ZW1wbGF0ZS1jb2x1bW5zOiBtaW5t"
            "YXgoMCwgNWZyKSBtaW5tYXgoMCwgNmZyKTsgZ2FwOiB2YXIoLS1sZy1zcGFjZS1tKTsgYWxpZ24t"
            "aXRlbXM6IHN0cmV0Y2g7IH0KLnNhLXN5c3RlbSB7IGRpc3BsYXk6IGdyaWQ7IGdyaWQtdGVtcGxh"
            "dGUtY29sdW1uczogOTZweCBtaW5tYXgoMCwgMWZyKTsgZ2FwOiB2YXIoLS1sZy1zcGFjZS1sKTsg"
            "YWxpZ24taXRlbXM6IGNlbnRlcjsKICAgICAgICAgICAgIHBhZGRpbmc6IHZhcigtLWxnLXNwYWNl"
            "LWwpOyB9Ci5zYS1zeXN0ZW0tYXJ0IHsgd2lkdGg6IDk2cHg7IGhlaWdodDogOTZweDsgfQouc2Et"
            "c3lzdGVtLWhvc3QgeyBtYXJnaW46IDAgMCB2YXIoLS1sZy1zcGFjZS14cyk7IGZvbnQtc2l6ZTog"
            "dmFyKC0tbGctZnMtdGl0bGUpOyBmb250LXdlaWdodDogNjUwOyBsZXR0ZXItc3BhY2luZzogLS4w"
            "MWVtOyBvdmVyZmxvdy13cmFwOiBhbnl3aGVyZTsgfQouc2Etc3lzdGVtLWt2IHsgZ3JpZC10ZW1w"
            "bGF0ZS1jb2x1bW5zOiBtaW5tYXgoOTZweCwgYXV0bykgbWlubWF4KDAsIDFmcik7IH0KLnNhLXJl"
            "YWNoIHsgZGlzcGxheTogZmxleDsgYWxpZ24taXRlbXM6IGZsZXgtc3RhcnQ7IGdhcDogdmFyKC0t"
            "bGctc3BhY2UteHMpOyBtaW4td2lkdGg6IDA7IG92ZXJmbG93LXdyYXA6IGFueXdoZXJlOyB9Ci5z"
            "YS1yZWFjaCA+IC5zYS1pIHsgbWFyZ2luLXRvcDogM3B4OyB9Ci5zYS1yZWFjaC1nb29kID4gLnNh"
            "LWkgeyBjb2xvcjogdmFyKC0tbGctb2spOyB9Ci5zYS1yZWFjaC13YXJuIHsgY29sb3I6IHZhcigt"
            "LWxnLXdhcm4tdGV4dCk7IH0KLnNhLXJlYWNoLXdhcm4gPiAuc2EtaSB7IGNvbG9yOiB2YXIoLS1s"
            "Zy13YXJuKTsgfQouc2EtcmVhY2gtbmV1dHJhbCA+IC5zYS1pIHsgY29sb3I6IHZhcigtLWxnLW11"
            "dGVkKTsgfQouc2EtaXBzIHsgZGlzcGxheTogZmxleDsgZmxleC13cmFwOiB3cmFwOyBnYXA6IHZh"
            "cigtLWxnLXNwYWNlLXhzKTsgfQoKLnNhLXRpbGVzIHsgZGlzcGxheTogZ3JpZDsgZ3JpZC10ZW1w"
            "bGF0ZS1jb2x1bW5zOiBtaW5tYXgoMCwgMWZyKTsgZ2FwOiB2YXIoLS1sZy1zcGFjZS1tKTsgfQou"
            "c2EtdGlsZSB7IGRpc3BsYXk6IGdyaWQ7IGdyaWQtdGVtcGxhdGUtY29sdW1uczogYXV0byBtaW5t"
            "YXgoMCwgMWZyKTsgYWxpZ24taXRlbXM6IGNlbnRlcjsgZ2FwOiB2YXIoLS1sZy1zcGFjZS1tKTsg"
            "cGFkZGluZzogdmFyKC0tbGctc3BhY2UtbSkgdmFyKC0tbGctc3BhY2UtbCk7IH0KLnNhLXRpbGUt"
            "cmluZyB7IC0tbGctcmluZy1zaXplOiA1MnB4OyAtLWxnLXJpbmctdzogNXB4OyBjb2xvcjogdmFy"
            "KC0tbGctYWNjZW50KTsgdHJhbnNpdGlvbjogLS1sZy12YWx1ZSB2YXIoLS1sZy1kdXItc2xvdykg"
            "dmFyKC0tbGctZWFzZSk7IH0KLnNhLXRpbGUtcmluZyAuc2EtaSB7IHdpZHRoOiAyMHB4OyBoZWln"
            "aHQ6IDIwcHg7IH0KLnNhLXRpbGUtdGV4dCB7IG1pbi13aWR0aDogMDsgZGlzcGxheTogZ3JpZDsg"
            "Z2FwOiAxcHg7IH0KLnNhLXRpbGUtbGFiZWwgeyBkaXNwbGF5OiBmbGV4OyBhbGlnbi1pdGVtczog"
            "Y2VudGVyOyBnYXA6IHZhcigtLWxnLXNwYWNlLXMpOyBtYXJnaW46IDA7IGNvbG9yOiB2YXIoLS1s"
            "Zy1tdXRlZCk7IGZvbnQtd2VpZ2h0OiA1MDA7IH0KLnNhLXRpbGUtYmFkZ2VbaGlkZGVuXSB7IGRp"
            "c3BsYXk6IG5vbmU7IH0KLnNhLXRpbGUtYmFkZ2UgLnNhLWkgeyB3aWR0aDogMTJweDsgaGVpZ2h0"
            "OiAxMnB4OyB2ZXJ0aWNhbC1hbGlnbjogMDsgfQouc2EtdGlsZS12YWx1ZSB7IGZvbnQtc2l6ZTog"
            "MjhweDsgZm9udC13ZWlnaHQ6IDY1MDsgbGV0dGVyLXNwYWNpbmc6IC0uMDJlbTsgbGluZS1oZWln"
            "aHQ6IDEuMTU7IGZvbnQtdmFyaWFudC1udW1lcmljOiB0YWJ1bGFyLW51bXM7IG1pbi1oZWlnaHQ6"
            "IDEuMmVtOyB9Ci5zYS10aWxlLXN1YiB7IG1hcmdpbjogMDsgb3ZlcmZsb3ctd3JhcDogYW55d2hl"
            "cmU7IG1pbi1oZWlnaHQ6IDEuNDVlbTsgfQouc2EtdGlsZS1oaWdoIC5zYS10aWxlLXJpbmcgeyBj"
            "b2xvcjogdmFyKC0tbGctd2Fybik7IH0KLnNhLXNrZWwtbGluZSB7IGRpc3BsYXk6IGlubGluZS1i"
            "bG9jazsgd2lkdGg6IDcwJTsgaGVpZ2h0OiAxZW07IHZlcnRpY2FsLWFsaWduOiBtaWRkbGU7IH0K"
            "Ci5zYS1jaGFydHMgeyBkaXNwbGF5OiBncmlkOyBncmlkLXRlbXBsYXRlLWNvbHVtbnM6IHJlcGVh"
            "dChhdXRvLWZpdCwgbWlubWF4KG1pbigxMDAlLCAzMDBweCksIDFmcikpOyBnYXA6IHZhcigtLWxn"
            "LXNwYWNlLW0pOyB9Ci5zYS1jaGFydC1jYXJkIHsgZGlzcGxheTogZ3JpZDsgZ2FwOiB2YXIoLS1s"
            "Zy1zcGFjZS1zKTsgcGFkZGluZzogdmFyKC0tbGctc3BhY2UtbSkgdmFyKC0tbGctc3BhY2UtbCkg"
            "dmFyKC0tbGctc3BhY2UtbCk7IG1pbi13aWR0aDogMDsgfQouc2EtY2hhcnQtaGVhZCB7IGRpc3Bs"
            "YXk6IGZsZXg7IGZsZXgtd3JhcDogd3JhcDsgYWxpZ24taXRlbXM6IGJhc2VsaW5lOyBqdXN0aWZ5"
            "LWNvbnRlbnQ6IHNwYWNlLWJldHdlZW47IGdhcDogdmFyKC0tbGctc3BhY2UteHMpIHZhcigtLWxn"
            "LXNwYWNlLXMpOyB9Ci5zYS1jaGFydC10aXRsZSB7IG1hcmdpbjogMDsgZm9udC1zaXplOiB2YXIo"
            "LS1sZy1mcy1zdWJ0aXRsZSk7IGZvbnQtd2VpZ2h0OiA2MDA7IH0KLnNhLWNoYXJ0LWJvZHkgeyBt"
            "aW4taGVpZ2h0OiAxODBweDsgZGlzcGxheTogZ3JpZDsgfQouc2EtY2hhcnQgeyAtLWxnLWNoYXJ0"
            "LWhlaWdodDogMTgwcHg7IH0KLnNhLXNrZWwtY2hhcnQgeyBoZWlnaHQ6IDE4MHB4OyBib3JkZXIt"
            "cmFkaXVzOiB2YXIoLS1sZy1yYWRpdXMtY29udHJvbCk7IH0KLnNhLWNoYXJ0cy1lcnJvciB7IHBh"
            "ZGRpbmc6IHZhcigtLWxnLXNwYWNlLWwpOyB9CgpAbWVkaWEgKG1heC13aWR0aDogMTEwMHB4KSB7"
            "CiAgLnNhLXRvcCB7IGdyaWQtdGVtcGxhdGUtY29sdW1uczogbWlubWF4KDAsIDFmcik7IH0KICAu"
            "c2EtdGlsZXMgeyBncmlkLXRlbXBsYXRlLWNvbHVtbnM6IHJlcGVhdChhdXRvLWZpdCwgbWlubWF4"
            "KG1pbigxMDAlLCAyMDBweCksIDFmcikpOyB9Cn0KQG1lZGlhIChtYXgtd2lkdGg6IDQ4MHB4KSB7"
            "CiAgLnNhLXN5c3RlbSB7IGdyaWQtdGVtcGxhdGUtY29sdW1uczogNjRweCBtaW5tYXgoMCwgMWZy"
            "KTsgZ2FwOiB2YXIoLS1sZy1zcGFjZS1tKTsgcGFkZGluZzogdmFyKC0tbGctc3BhY2UtbSk7IGFs"
            "aWduLWl0ZW1zOiBzdGFydDsgfQogIC5zYS1zeXN0ZW0tYXJ0IHsgd2lkdGg6IDY0cHg7IGhlaWdo"
            "dDogNjRweDsgfQogIC5zYS1zeXN0ZW0ta3YgeyBncmlkLXRlbXBsYXRlLWNvbHVtbnM6IG1pbm1h"
            "eCgwLCAxZnIpOyB9CiAgLnNhLXN5c3RlbS1rdiA+IGR0IHsgcGFkZGluZy1ib3R0b206IDA7IH0K"
            "ICAuc2Etc3lzdGVtLWt2ID4gZGQgeyBwYWRkaW5nLXRvcDogMDsgYm94LXNoYWRvdzogbm9uZTsg"
            "fQogIC5zYS1wYWdlLWhlYWQgeyBmbGV4LWRpcmVjdGlvbjogY29sdW1uOyBhbGlnbi1pdGVtczog"
            "ZmxleC1zdGFydDsgfQp9CgovKiAtLS0tIHRoZSBpZGxlIGNvdW50ZG93biB0b2FzdCAoTMOlZGEg"
            "R2xhc3MgLmxnLXRvYXN0KSAtLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tICovCi5zYS1pZGxlLXRvYXN0IHsgcG9zaXRpb246IGZpeGVkOyB6LWluZGV4OiAxMDAwOyBy"
            "aWdodDogbWF4KHZhcigtLWxnLXNwYWNlLWwpLCBlbnYoc2FmZS1hcmVhLWluc2V0LXJpZ2h0KSk7"
            "IGJvdHRvbTogbWF4KHZhcigtLWxnLXNwYWNlLWwpLCBlbnYoc2FmZS1hcmVhLWluc2V0LWJvdHRv"
            "bSkpOwogICAgICAgICAgICAgICAgIHdpZHRoOiBtaW4oMzYwcHgsIGNhbGMoMTAwdncgLSAyICog"
            "dmFyKC0tbGctc3BhY2UtbCkpKTsgYm94LXNpemluZzogYm9yZGVyLWJveDsgYWxpZ24taXRlbXM6"
            "IGZsZXgtc3RhcnQ7CiAgICAgICAgICAgICAgICAgYmFja2dyb3VuZC1jb2xvcjogdmFyKC0tbGct"
            "c3VyZmFjZSk7IGFuaW1hdGlvbjogbGctdG9hc3QtaW4gdmFyKC0tbGctZHVyLXN0YW5kYXJkKSB2"
            "YXIoLS1sZy1lYXNlLW91dCk7IH0KLnNhLWlkbGUtdG9hc3QgLmxnLXRvYXN0LWljb24geyBwYWRk"
            "aW5nLXRvcDogMnB4OyB9Ci5zYS1pZGxlLXRpbWUgeyBmb250LXZhcmlhbnQtbnVtZXJpYzogdGFi"
            "dWxhci1udW1zOyB9Ci5zYS1pZGxlLWFjdGlvbnMgeyBkaXNwbGF5OiBmbGV4OyBtYXJnaW4tdG9w"
            "OiB2YXIoLS1sZy1zcGFjZS1zKTsgfQouc2EtaWRsZS1hY3Rpb25zIC5sZy1idG4geyBtaW4taGVp"
            "Z2h0OiB2YXIoLS1sZy10b3VjaCk7IH0KQG1lZGlhIChtYXgtd2lkdGg6IDc2Ny45OHB4KSB7CiAg"
            "LnNhLWlkbGUtdG9hc3QgeyBib3R0b206IGNhbGModmFyKC0tc2EtdGFiYmFyLWgpICsgdmFyKC0t"
            "bGctc3BhY2UtcykgKyBlbnYoc2FmZS1hcmVhLWluc2V0LWJvdHRvbSkpOyByaWdodDogdmFyKC0t"
            "bGctc3BhY2Utcyk7IGxlZnQ6IHZhcigtLWxnLXNwYWNlLXMpOyB3aWR0aDogYXV0bzsgfQp9Cgov"
            "KiAtLS0tIHVzZXJzIC0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0gKi8KQG1lZGlhIChtaW4t"
            "d2lkdGg6IDQ4MXB4KSB7IC5zYS11c2Vycy1wYWdlIC5zYS1wYWdlLWhlYWQgeyBhbGlnbi1pdGVt"
            "czogY2VudGVyOyB9IH0KLnNhLXVzZXJzLXBhZ2UgLmxnLWJ0biwgLnNhLXVzZXItZHJhd2VyIC5s"
            "Zy1idG4sIC5zYS11c2Vycy1tb2RhbCAubGctYnRuLCAubGctY29uZmlybSAubGctYnRuIHsgbWlu"
            "LWhlaWdodDogdmFyKC0tbGctdG91Y2gpOyB9Ci5zYS11c2Vycy10b29scyB7IGRpc3BsYXk6IGZs"
            "ZXg7IGZsZXgtd3JhcDogd3JhcDsgYWxpZ24taXRlbXM6IGNlbnRlcjsgZ2FwOiB2YXIoLS1sZy1z"
            "cGFjZS1zKSB2YXIoLS1sZy1zcGFjZS1sKTsgfQouc2EtdXNlcnMtc2VhcmNoIHsgZmxleDogMSAx"
            "IDIyMHB4OyBtYXgtd2lkdGg6IDM2MHB4OyB9Ci5zYS11c2Vycy1zZWFyY2ggPiBpbnB1dCB7IG1p"
            "bi1oZWlnaHQ6IHZhcigtLWxnLXRvdWNoKTsgcGFkZGluZy1sZWZ0OiAzNHB4OyB9Ci5zYS11c2Vy"
            "cy1zZWFyY2ggPiAubGctaWNvbiB7IGxlZnQ6IDEycHg7IHdpZHRoOiAxNnB4OyBoZWlnaHQ6IDE2"
            "cHg7IH0KLnNhLXN3aXRjaCB7IGRpc3BsYXk6IGlubGluZS1mbGV4OyBhbGlnbi1pdGVtczogY2Vu"
            "dGVyOyBnYXA6IHZhcigtLWxnLXNwYWNlLXMpOyBtaW4taGVpZ2h0OiB2YXIoLS1sZy10b3VjaCk7"
            "IGN1cnNvcjogcG9pbnRlcjsgfQouc2EtdXNlcnMtYmFubmVyIHsgYWxpZ24taXRlbXM6IGNlbnRl"
            "cjsgfQouc2EtdXNlcnMtYmFubmVyIC5zYS1pIHsgY29sb3I6IHZhcigtLWxnLXdhcm4pOyB9Ci5z"
            "YS11c2Vycy1jYXJkIHsgcGFkZGluZzogMDsgb3ZlcmZsb3c6IGhpZGRlbjsgfQouc2EtdXNlcnMt"
            "Y2FyZCAubGctdGFibGUtd3JhcCB7IGJvcmRlcjogMDsgYm9yZGVyLXJhZGl1czogMDsgfQouc2Et"
            "dXNlcnMgdGQgeyB2ZXJ0aWNhbC1hbGlnbjogbWlkZGxlOyBoZWlnaHQ6IGF1dG87IHBhZGRpbmc6"
            "IDRweCAxMnB4OyB9Ci5zYS11c2VycyB0aCB7IHBhZGRpbmc6IDhweCAxMnB4OyB9Ci5zYS11c2Vy"
            "LW1haW4geyBkaXNwbGF5OiBncmlkOyBnYXA6IDA7IG1pbi13aWR0aDogMDsgfQouc2EtdXNlci1s"
            "aW5rIHsgZm9udDogaW5oZXJpdDsgZm9udC13ZWlnaHQ6IDYwMDsgY29sb3I6IHZhcigtLWxnLXRl"
            "eHQpOyBiYWNrZ3JvdW5kOiBub25lOyBib3JkZXI6IDA7IHBhZGRpbmc6IDAgNHB4OyBtYXJnaW46"
            "IC0xMnB4IDAgLTEycHggLTRweDsgbWluLWhlaWdodDogdmFyKC0tbGctdG91Y2gpOwogICAgICAg"
            "ICAgICAgICAgdGV4dC1hbGlnbjogbGVmdDsgY3Vyc29yOiBwb2ludGVyOyBvdmVyZmxvdy13cmFw"
            "OiBhbnl3aGVyZTsgYm9yZGVyLXJhZGl1czogdmFyKC0tbGctcmFkaXVzLWNvbnRyb2wpOyB9Ci5z"
            "YS11c2VyLW9wZW4geyBjdXJzb3I6IHBvaW50ZXI7IH0KLnNhLXVzZXItZ28geyB3aWR0aDogdmFy"
            "KC0tbGctdG91Y2gpOyBtaW4td2lkdGg6IHZhcigtLWxnLXRvdWNoKTsgaGVpZ2h0OiB2YXIoLS1s"
            "Zy10b3VjaCk7IHRleHQtYWxpZ246IGNlbnRlcjsgY29sb3I6IHZhcigtLWxnLW11dGVkKTsgfQou"
            "c2EtdXNlci1nbyAuc2EtaSB7IHZlcnRpY2FsLWFsaWduOiBtaWRkbGU7IH0KLnNhLXVzZXItbGlu"
            "azpob3ZlciB7IGNvbG9yOiB2YXIoLS1sZy1hY2NlbnQpOyB0ZXh0LWRlY29yYXRpb246IHVuZGVy"
            "bGluZTsgfQouc2EtdXNlci1uYW1lIHsgZm9udC13ZWlnaHQ6IDYwMDsgb3ZlcmZsb3ctd3JhcDog"
            "YW55d2hlcmU7IH0KLnNhLXVzZXItc3ViIHsgb3ZlcmZsb3ctd3JhcDogYW55d2hlcmU7IG1hcmdp"
            "bjogMDsgfQouc2EtY2hpcHMsIC5zYS1iYWRnZXMgeyBkaXNwbGF5OiBmbGV4OyBmbGV4LXdyYXA6"
            "IHdyYXA7IGdhcDogdmFyKC0tbGctc3BhY2UteHMpOyBsaXN0LXN0eWxlOiBub25lOyBtYXJnaW46"
            "IDA7IHBhZGRpbmc6IDA7IH0KLnNhLWJhZGdlLWkgeyB3aWR0aDogMTJweDsgaGVpZ2h0OiAxMnB4"
            "OyBtYXJnaW4tcmlnaHQ6IDNweDsgfQouc2EtbG9jayB7IG1hcmdpbi1yaWdodDogMnB4OyB9Ci8q"
            "IEEgZ3JleWVkIGFjdGlvbiBzaG93cyB0aGUgbG9jayBpbnN0ZWFkIG9mIGl0cyBvd24gaWNvbi4g"
            "Ki8KLmxnLWJ0blthcmlhLWRpc2FibGVkPSJ0cnVlIl0gLnNhLWxvY2sgfiAuc2EtaSB7IGRpc3Bs"
            "YXk6IG5vbmU7IH0KCkBtZWRpYSAobWF4LXdpZHRoOiA3NjcuOThweCkgewogIC5zYS11c2Vycywg"
            "LnNhLXVzZXJzIHRib2R5IHsgZGlzcGxheTogYmxvY2s7IH0KICAuc2EtdXNlcnMgdGhlYWQgeyBk"
            "aXNwbGF5OiBub25lOyB9CiAgLnNhLXVzZXJzIHRib2R5IHRyIHsgZGlzcGxheTogZ3JpZDsgZ2Fw"
            "OiB2YXIoLS1sZy1zcGFjZS14cyk7IHBhZGRpbmc6IHZhcigtLWxnLXNwYWNlLXMpIHZhcigtLWxn"
            "LXNwYWNlLW0pOyB9CiAgLnNhLXVzZXJzIHRib2R5IHRyICsgdHIgeyBib3gtc2hhZG93OiBpbnNl"
            "dCAwIDFweCAwIHZhcigtLWxnLWxpbmUpOyB9CiAgLnNhLXVzZXJzIHRib2R5IHRyICsgdHIgdGQg"
            "eyBib3gtc2hhZG93OiBub25lOyB9CiAgLnNhLXVzZXJzIHRkIHsgZGlzcGxheTogYmxvY2s7IHBh"
            "ZGRpbmc6IDA7IG1pbi13aWR0aDogMDsgfQogIC5zYS11c2VycyB0Ym9keSB0ciB7IHBvc2l0aW9u"
            "OiByZWxhdGl2ZTsgcGFkZGluZy1yaWdodDogY2FsYyh2YXIoLS1sZy10b3VjaCkgKyB2YXIoLS1s"
            "Zy1zcGFjZS14cykpOyB9CiAgLnNhLXVzZXJzIHRkLnNhLXVzZXItZ28geyBwb3NpdGlvbjogYWJz"
            "b2x1dGU7IGluc2V0OiAwIDAgMCBhdXRvOyBkaXNwbGF5OiBncmlkOyBwbGFjZS1pdGVtczogY2Vu"
            "dGVyOyBoZWlnaHQ6IGF1dG87IH0KICAuc2EtdXNlcnMgdGJvZHkgdHI6aG92ZXIgeyBiYWNrZ3Jv"
            "dW5kOiBub25lOyB9CiAgLnNhLXVzZXJzLXNlYXJjaCB7IG1heC13aWR0aDogbm9uZTsgfQp9Cgou"
            "c2EtZHJhd2VyLWhlYWQgeyBkaXNwbGF5OiBmbGV4OyBhbGlnbi1pdGVtczogY2VudGVyOyBqdXN0"
            "aWZ5LWNvbnRlbnQ6IHNwYWNlLWJldHdlZW47IGdhcDogdmFyKC0tbGctc3BhY2Utcyk7IHBhZGRp"
            "bmc6IHZhcigtLWxnLXNwYWNlLW0pIHZhcigtLWxnLXNwYWNlLWwpIDA7IH0KLnNhLWRyYXdlci10"
            "aXRsZSB7IG1hcmdpbjogMDsgZm9udC1zaXplOiB2YXIoLS1sZy1mcy10aXRsZSk7IGZvbnQtd2Vp"
            "Z2h0OiA2NTA7IG92ZXJmbG93LXdyYXA6IGFueXdoZXJlOyB9Ci5zYS1kcmF3ZXItY2xvc2UgeyBw"
            "YWRkaW5nOiAwOyBtaW4td2lkdGg6IHZhcigtLWxnLXRvdWNoKTsgfQouc2EtZHJhd2VyLXNlY3Rp"
            "b24geyBkaXNwbGF5OiBncmlkOyBnYXA6IHZhcigtLWxnLXNwYWNlLXMpOyBtYXJnaW4tdG9wOiB2"
            "YXIoLS1sZy1zcGFjZS1sKTsgfQouc2EtZHJhd2VyLXNlY3Rpb24gLmxnLWxhYmVsIHsgbWFyZ2lu"
            "OiAwOyB9Ci5zYS11c2VyLWhlYWQgeyBkaXNwbGF5OiBncmlkOyBnYXA6IHZhcigtLWxnLXNwYWNl"
            "LXMpOyB9Ci5zYS1ncm91cC1saXN0IHsgZ2FwOiAxMnB4IHZhcigtLWxnLXNwYWNlLXhzKTsgfQou"
            "c2EtZ3JvdXAgeyBwYWRkaW5nLXJpZ2h0OiAwOyB9Ci5zYS1ncm91cDpub3QoOmhhcyguc2EtY2hp"
            "cC1yZW1vdmUpKSB7IHBhZGRpbmctcmlnaHQ6IDhweDsgfQouc2EtZ3JvdXAtbm90ZSB7IGNvbG9y"
            "OiB2YXIoLS1sZy1tdXRlZCk7IGZvbnQtd2VpZ2h0OiA0MDA7IH0KLnNhLWNoaXAtcmVtb3ZlIHsg"
            "bWluLXdpZHRoOiB2YXIoLS1sZy10b3VjaCk7IG1pbi1oZWlnaHQ6IHZhcigtLWxnLXRvdWNoKTsg"
            "bWFyZ2luLWJsb2NrOiAtMTJweDsgcGFkZGluZzogMDsgfQouc2EtY2hpcC1yZW1vdmUgLnNhLWkg"
            "eyB3aWR0aDogMTJweDsgaGVpZ2h0OiAxMnB4OyB9Ci5zYS1hZGRlciAubGctaW5wdXQsIC5zYS1h"
            "ZGRlciAubGctYnRuIHsgd2lkdGg6IDEwMCU7IG1pbi1oZWlnaHQ6IHZhcigtLWxnLXRvdWNoKTsg"
            "fQouc2EtYWN0aW9ucyB7IGRpc3BsYXk6IGdyaWQ7IGdhcDogdmFyKC0tbGctc3BhY2Utcyk7IH0K"
            "LnNhLWFjdGlvbnMgLmxnLWJ0biB7IGp1c3RpZnktY29udGVudDogZmxleC1zdGFydDsgfQouc2Et"
            "aGVscCB7IG1hcmdpbjogMDsgfQouc2EtY3JlYXRlLWZvcm0geyBkaXNwbGF5OiBncmlkOyBnYXA6"
            "IHZhcigtLWxnLXNwYWNlLW0pOyB9Ci5zYS1jcmVhdGUtZm9ybSAubGctaW5wdXQsIC5zYS11c2Vy"
            "cy1tb2RhbCAubGctaW5wdXQgeyBtaW4taGVpZ2h0OiB2YXIoLS1sZy10b3VjaCk7IH0KLnNhLWZp"
            "ZWxkLWVycm9yOmVtcHR5IHsgZGlzcGxheTogbm9uZTsgfQouc2EtcHctcm93IHsgZGlzcGxheTog"
            "ZmxleDsgZ2FwOiB2YXIoLS1sZy1zcGFjZS14cyk7IH0KLnNhLXB3LXJvdyAubGctaW5wdXQgeyBm"
            "bGV4OiAxIDEgYXV0bzsgbWluLXdpZHRoOiAwOyB9Ci5zYS1wdy10b2dnbGUgeyBtaW4td2lkdGg6"
            "IHZhcigtLWxnLXRvdWNoKTsgcGFkZGluZzogMDsgfQouc2EtZmllbGRzZXQgeyBib3JkZXI6IDA7"
            "IG1hcmdpbjogMDsgcGFkZGluZzogMDsgZGlzcGxheTogZ3JpZDsgZ2FwOiAwOyBtaW4td2lkdGg6"
            "IDA7IH0KLnNhLWZpZWxkc2V0IGxlZ2VuZCB7IHBhZGRpbmc6IDAgMCB2YXIoLS1sZy1zcGFjZS14"
            "cyk7IH0KLnNhLWNoZWNrcyB7IGRpc3BsYXk6IGdyaWQ7IH0KLnNhLWNoZWNrIHsgZGlzcGxheTog"
            "ZmxleDsgYWxpZ24taXRlbXM6IGNlbnRlcjsgZmxleC13cmFwOiB3cmFwOyBnYXA6IHZhcigtLWxn"
            "LXNwYWNlLXMpOyBtaW4taGVpZ2h0OiB2YXIoLS1sZy10b3VjaCk7IGN1cnNvcjogcG9pbnRlcjsg"
            "fQouc2EtY2hlY2sgLmxnLWNoZWNrIHsgd2lkdGg6IDIwcHg7IGhlaWdodDogMjBweDsgfQouc2Et"
            "Zm9ybS1hY3Rpb25zIHsgZGlzcGxheTogZmxleDsgZmxleC13cmFwOiB3cmFwOyBqdXN0aWZ5LWNv"
            "bnRlbnQ6IGZsZXgtZW5kOyBnYXA6IHZhcigtLWxnLXNwYWNlLXMpOyBtYXJnaW4tdG9wOiB2YXIo"
            "LS1sZy1zcGFjZS1zKTsgfQouc2EtbW9kYWwtdGV4dCB7IG1hcmdpbjogMCAwIHZhcigtLWxnLXNw"
            "YWNlLW0pOyB9Ci5zYS1tb2RhbC1ib2R5IHsgZGlzcGxheTogZ3JpZDsgZ2FwOiB2YXIoLS1sZy1z"
            "cGFjZS1tKTsgYWxpZ24tY29udGVudDogc3RhcnQ7IH0KLnNhLW1vZGFsLWJvZHkgLnNhLW1vZGFs"
            "LXRleHQgeyBtYXJnaW46IDA7IH0KCi8qIC0tLS0gcmVkdWNlZCBtb3Rpb246IEzDpWRhIEdsYXNz"
            "IHN0b3BzIGl0cyBvd247IHRoZXNlIGFyZSBvdXJzIC0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tICovCkBtZWRpYSAocHJlZmVycy1yZWR1Y2VkLW1vdGlvbjogcmVkdWNlKSB7CiAgLnNh"
            "LWVudGVyLCAuc2EtbGVkLnNhLWJsaW5rLCAuc2EtaWRsZS10b2FzdCwgLnNhLWxpdmUtZG90Ojph"
            "ZnRlciB7IGFuaW1hdGlvbjogbm9uZSAhaW1wb3J0YW50OyB9CiAgLnNhLXRpbGUtcmluZywgLnNh"
            "LXRhYiwgLnNhLXRhYiAuc2EtaSB7IHRyYW5zaXRpb246IG5vbmUgIWltcG9ydGFudDsgfQp9Cgov"
            "KiBXaWRlIHNjcmVlbnM6IHRoZSBtYWNoaW5lIGZpbGxzIG1vcmUgb2YgdGhlIHN5c3RlbSBjYXJk"
            "IG5leHQgdG8gdGhlIHRocmVlIHRpbGVzLiAqLwpAbWVkaWEgKG1pbi13aWR0aDogMTEwMXB4KSB7"
            "CiAgLnNhLXN5c3RlbSB7IGdyaWQtdGVtcGxhdGUtY29sdW1uczogMTMycHggbWlubWF4KDAsIDFm"
            "cik7IHBhZGRpbmc6IHZhcigtLWxnLXNwYWNlLXhsKTsgfQogIC5zYS1zeXN0ZW0tYXJ0IHsgd2lk"
            "dGg6IDEzMnB4OyBoZWlnaHQ6IDEzMnB4OyB9Cn0KCi8qIC0tLS0gU2VjdXJpdHkgc2VjdGlvbiAt"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0gKi8KLnNhLXNlYy1pbnRybyB7IG1hcmdpbjogMCAwIHZhcigtLWxnLXNw"
            "YWNlLXhzKTsgY29sb3I6IHZhcigtLWxnLW11dGVkKTsgbWF4LXdpZHRoOiA3MGNoOyB9Ci5zYS1z"
            "ZWMtc3VtbWFyeSB7IG1hcmdpbjogMCAwIHZhcigtLWxnLXNwYWNlLW0pOyBmb250LXdlaWdodDog"
            "NjAwOyBtaW4taGVpZ2h0OiAxLjRlbTsgfQouc2Etc2VjdXJpdHktcGFnZSAuc2EtcGFnZS1oZWFk"
            "IC5sZy1idG4geyBtaW4taGVpZ2h0OiB2YXIoLS1sZy10b3VjaCk7IH0KLnNhLXNlYy1saXN0IHsg"
            "bGlzdC1zdHlsZTogbm9uZTsgbWFyZ2luOiAwOyBwYWRkaW5nOiAwOyBkaXNwbGF5OiBncmlkOyBn"
            "YXA6IHZhcigtLWxnLXNwYWNlLXMpOyB9CkBtZWRpYSAobWluLXdpZHRoOiA5MDBweCkgeyAuc2Et"
            "c2VjLWxpc3QgeyBncmlkLXRlbXBsYXRlLWNvbHVtbnM6IHJlcGVhdCgyLCBtaW5tYXgoMCwgMWZy"
            "KSk7IH0gfQouc2Etc2VjLWl0ZW0geyBtYXJnaW46IDA7IG1pbi13aWR0aDogMDsgb3ZlcmZsb3ct"
            "d3JhcDogYW55d2hlcmU7IH0KLnNhLXNlYy1oZWFkIHsgZGlzcGxheTogZmxleDsgZmxleC13cmFw"
            "OiB3cmFwOyBhbGlnbi1pdGVtczogY2VudGVyOyBqdXN0aWZ5LWNvbnRlbnQ6IHNwYWNlLWJldHdl"
            "ZW47IGdhcDogdmFyKC0tbGctc3BhY2UteHMpIHZhcigtLWxnLXNwYWNlLXMpOyB9Ci5zYS1zZWMt"
            "dGl0bGUgeyBtYXJnaW46IDA7IGZvbnQtc2l6ZTogMXJlbTsgfQouc2Etc2VjLWRldGFpbCB7IG1h"
            "cmdpbjogdmFyKC0tbGctc3BhY2UteHMpIDAgMDsgfQouc2Etc2VjLWhvdyB7IG1hcmdpbjogdmFy"
            "KC0tbGctc3BhY2UteHMpIDAgMDsgY29sb3I6IHZhcigtLWxnLW11dGVkKTsgZm9udC1zaXplOiAw"
            "LjkyZW07IH0KLnNhLXNlYy1hdHRlbnRpb24geyBib3JkZXItbGVmdDogM3B4IHNvbGlkIHZhcigt"
            "LWxnLXdhcm4pOyB9CgovKiAtLS0tIEZpbGVzIGFuZCB0aGUgZWRpdG9yIC0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0g"
            "Ki8KLnNhLWZpbGVzLXBhZ2UgLmxnLWJ0biwgLnNhLWZpbGVzLW1vZGFsIC5sZy1idG4sIC5zYS1l"
            "ZGl0b3IgLmxnLWJ0biB7IG1pbi1oZWlnaHQ6IHZhcigtLWxnLXRvdWNoKTsgfQouc2EtaGVhZC1h"
            "Y3Rpb25zIHsgZGlzcGxheTogZmxleDsgZmxleC13cmFwOiB3cmFwOyBnYXA6IHZhcigtLWxnLXNw"
            "YWNlLXMpOyB9Ci5zYS1jcnVtYnMgb2wgeyBkaXNwbGF5OiBmbGV4OyBmbGV4LXdyYXA6IHdyYXA7"
            "IGFsaWduLWl0ZW1zOiBjZW50ZXI7IGxpc3Qtc3R5bGU6IG5vbmU7IG1hcmdpbjogMCAwIHZhcigt"
            "LWxnLXNwYWNlLXMpOyBwYWRkaW5nOiAwOyB9Ci5zYS1jcnVtYnMgbGkgeyBkaXNwbGF5OiBpbmxp"
            "bmUtZmxleDsgYWxpZ24taXRlbXM6IGNlbnRlcjsgbWluLXdpZHRoOiAwOyB9Ci5zYS1jcnVtYnMg"
            "bGkgKyBsaTo6YmVmb3JlIHsgY29udGVudDogIi8iOyBjb2xvcjogdmFyKC0tbGctbXV0ZWQpOyBw"
            "YWRkaW5nOiAwIHZhcigtLWxnLXNwYWNlLXhzKTsgfQouc2EtY3J1bWIgeyBmb250OiBpbmhlcml0"
            "OyBjb2xvcjogdmFyKC0tbGctYWNjZW50KTsgYmFja2dyb3VuZDogbm9uZTsgYm9yZGVyOiAwOyBw"
            "YWRkaW5nOiAwIHZhcigtLWxnLXNwYWNlLXhzKTsgbWluLWhlaWdodDogdmFyKC0tbGctdG91Y2gp"
            "OwogICAgICAgICAgICBjdXJzb3I6IHBvaW50ZXI7IGJvcmRlci1yYWRpdXM6IHZhcigtLWxnLXJh"
            "ZGl1cy1jb250cm9sKTsgb3ZlcmZsb3ctd3JhcDogYW55d2hlcmU7IHRleHQtYWxpZ246IGxlZnQ7"
            "IH0KQG1lZGlhIChob3ZlcjogaG92ZXIpIHsgLnNhLWNydW1iOmhvdmVyIHsgdGV4dC1kZWNvcmF0"
            "aW9uOiB1bmRlcmxpbmU7IH0gfQouc2EtY3J1bWItY3VycmVudCB7IGZvbnQtd2VpZ2h0OiA2MDA7"
            "IHBhZGRpbmc6IDAgdmFyKC0tbGctc3BhY2UteHMpOyBvdmVyZmxvdy13cmFwOiBhbnl3aGVyZTsg"
            "fQouc2EtZHJvcCB7IGJvcmRlci1yYWRpdXM6IHZhcigtLWxnLXJhZGl1cy1jYXJkLCAxMnB4KTsg"
            "b3V0bGluZTogMnB4IGRhc2hlZCB0cmFuc3BhcmVudDsgb3V0bGluZS1vZmZzZXQ6IDRweDsgdHJh"
            "bnNpdGlvbjogb3V0bGluZS1jb2xvciAxMjBtczsgfQouc2EtZHJvcC1vdmVyIHsgb3V0bGluZS1j"
            "b2xvcjogdmFyKC0tbGctYWNjZW50KTsgfQouc2EtZmlsZXMtY2FyZCB7IHBhZGRpbmc6IDA7IG92"
            "ZXJmbG93OiBoaWRkZW47IH0KLnNhLWZpbGVzIHsgbGlzdC1zdHlsZTogbm9uZTsgbWFyZ2luOiAw"
            "OyBwYWRkaW5nOiAwOyB9Ci5zYS1maWxlIHsgZGlzcGxheTogZmxleDsgYWxpZ24taXRlbXM6IGNl"
            "bnRlcjsgbWluLXdpZHRoOiAwOyB9Ci8qIFJvd3MgYXJlIHNoYWRlZCBhIGxpdHRsZSBkYXJrZXIg"
            "dGhhbiB0aGUgY2FyZCwgZm9sZGVycyBtb3JlIHRoYW4gZmlsZXMsIGluIGJvdGggdGhlbWVzLiAq"
            "Lwouc2EtZmlsZSB7IGJhY2tncm91bmQtY29sb3I6IHZhcigtLXNhLXJvdy1maWxlKTsgfQouc2Et"
            "ZmlsZVtkYXRhLXR5cGU9ImRpciJdIHsgYmFja2dyb3VuZC1jb2xvcjogdmFyKC0tc2Etcm93LWRp"
            "cik7IH0KLnNhLWZpbGVzLXBhZ2UgeyAtLXNhLXJvdy1maWxlOiByZ2JhKDAsIDAsIDAsIC4xMCk7"
            "IC0tc2Etcm93LWRpcjogcmdiYSgwLCAwLCAwLCAuMjIpOyB9CkBtZWRpYSAocHJlZmVycy1jb2xv"
            "ci1zY2hlbWU6IGxpZ2h0KSB7IC5zYS1maWxlcy1wYWdlIHsgLS1zYS1yb3ctZmlsZTogcmdiYSgw"
            "LCAwLCAwLCAuMDMpOyAtLXNhLXJvdy1kaXI6IHJnYmEoMCwgMCwgMCwgLjA3KTsgfSB9Ci5zYS1m"
            "aWxlcy10b29scyB7IGRpc3BsYXk6IGZsZXg7IGZsZXgtd3JhcDogd3JhcDsgYWxpZ24taXRlbXM6"
            "IGNlbnRlcjsganVzdGlmeS1jb250ZW50OiBzcGFjZS1iZXR3ZWVuOyBnYXA6IDAgdmFyKC0tbGct"
            "c3BhY2UtbSk7IG1hcmdpbjogMCAwIHZhcigtLWxnLXNwYWNlLXhzKTsgfQouc2EtZmlsZXMtdG9v"
            "bHMgLnNhLWNoZWNrIHsgbWFyZ2luLWxlZnQ6IGF1dG87IH0KLnNhLWhpbnQtdG91Y2ggeyBkaXNw"
            "bGF5OiBub25lOyB9CkBtZWRpYSAocG9pbnRlcjogY29hcnNlKSB7IC5zYS1oaW50LXRvdWNoIHsg"
            "ZGlzcGxheTogaW5saW5lOyB9IC5zYS1oaW50LW1vdXNlIHsgZGlzcGxheTogbm9uZTsgfSB9Ci5z"
            "YS1maWxlcy1iZWxvdyB7IG1pbi1oZWlnaHQ6IDY0cHg7IH0KLnNhLWZpbGUgKyAuc2EtZmlsZSB7"
            "IGJveC1zaGFkb3c6IGluc2V0IDAgMXB4IDAgdmFyKC0tbGctbGluZSk7IH0KLnNhLWZpbGUtbmFt"
            "ZSB7IGZsZXg6IDEgMSBhdXRvOyBtaW4td2lkdGg6IDA7IGRpc3BsYXk6IGZsZXg7IGFsaWduLWl0"
            "ZW1zOiBjZW50ZXI7IGdhcDogdmFyKC0tbGctc3BhY2Utcyk7IGZvbnQ6IGluaGVyaXQ7IGNvbG9y"
            "OiB2YXIoLS1sZy10ZXh0KTsKICAgICAgICAgICAgICAgIGJhY2tncm91bmQ6IG5vbmU7IGJvcmRl"
            "cjogMDsgcGFkZGluZzogdmFyKC0tbGctc3BhY2UteHMpIHZhcigtLWxnLXNwYWNlLW0pOyBtaW4t"
            "aGVpZ2h0OiB2YXIoLS1sZy10b3VjaCk7IHRleHQtYWxpZ246IGxlZnQ7IGN1cnNvcjogcG9pbnRl"
            "cjsgfQpAbWVkaWEgKGhvdmVyOiBob3ZlcikgeyAuc2EtZmlsZS1uYW1lOmhvdmVyIC5zYS1maWxl"
            "LWxhYmVsIHsgY29sb3I6IHZhcigtLWxnLWFjY2VudCk7IHRleHQtZGVjb3JhdGlvbjogdW5kZXJs"
            "aW5lOyB9IH0KLnNhLWZpbGUtdGV4dCB7IGRpc3BsYXk6IGdyaWQ7IG1pbi13aWR0aDogMDsgfQou"
            "c2EtZmlsZS1sYWJlbCB7IGZvbnQtd2VpZ2h0OiA2MDA7IG92ZXJmbG93LXdyYXA6IGFueXdoZXJl"
            "OyB9Ci5zYS1maWxlLW1ldGEgeyBvdmVyZmxvdy13cmFwOiBhbnl3aGVyZTsgfQouc2EtZmlsZS1p"
            "IHsgZmxleDogbm9uZTsgY29sb3I6IHZhcigtLWxnLW11dGVkKTsgfQouc2EtZmlsZS1kaXIgeyBj"
            "b2xvcjogdmFyKC0tbGctYWNjZW50KTsgfQovKiBGaWxlIGljb25zIHRha2UgYSBjb2xvdXIgYnkg"
            "a2luZCAoZ3JhcGhpY3MsIGF0IGxlYXN0IDM6MSBvbiB0aGUgcm93IGluIGVhY2ggdGhlbWUpOyB0"
            "aGUgbmFtZQogICBiZXNpZGUgdGhlbSBhbHdheXMgc3RheXMgaW4gdGhlIHRleHQgY29sb3VyLCBz"
            "byB0aGUgY29sb3VyIGlzIG5ldmVyIHRoZSBvbmx5IGN1ZS4gKi8KLnNhLWZpbGVzLXBhZ2UgeyAt"
            "LXNhLWstaW1hZ2U6ICNmNDcyYjY7IC0tc2Etay12aWRlbzogI2MwODRmYzsgLS1zYS1rLWF1ZGlv"
            "OiAjZmI5MjNjOyAtLXNhLWstYm94OiAjZDZhNTVjOyAtLXNhLWstY29kZTogIzYwYTVmYTsgLS1z"
            "YS1rLXRleHQ6ICNhM2I4Y2M7IC0tc2Etay1zaGVldDogIzRhZGU4MDsgLS1zYS1rLXRlcm1pbmFs"
            "OiAjMmRkNGJmOyAtLXNhLWsta2V5OiAjZmFjYzE1OyAtLXNhLWstZGlzazogI2E1YjRmYzsgfQpA"
            "bWVkaWEgKHByZWZlcnMtY29sb3Itc2NoZW1lOiBsaWdodCkgeyAuc2EtZmlsZXMtcGFnZSB7IC0t"
            "c2Etay1pbWFnZTogI2JlMTg1ZDsgLS1zYS1rLXZpZGVvOiAjN2UyMmNlOyAtLXNhLWstYXVkaW86"
            "ICNjMjQxMGM7IC0tc2Etay1ib3g6ICM5MjQwMGU7IC0tc2Etay1jb2RlOiAjMWQ0ZWQ4OyAtLXNh"
            "LWstdGV4dDogIzQ3NTU2OTsgLS1zYS1rLXNoZWV0OiAjMTU4MDNkOyAtLXNhLWstdGVybWluYWw6"
            "ICMwZjc2NmU7IC0tc2Etay1rZXk6ICNhMTYyMDc7IC0tc2Etay1kaXNrOiAjNDMzOGNhOyB9IH0K"
            "LnNhLWZpbGUtZmlsZS5zYS1pLWltYWdlIHsgY29sb3I6IHZhcigtLXNhLWstaW1hZ2UpOyB9Ci5z"
            "YS1maWxlLWZpbGUuc2EtaS12aWRlbyB7IGNvbG9yOiB2YXIoLS1zYS1rLXZpZGVvKTsgfQouc2Et"
            "ZmlsZS1maWxlLnNhLWktYXVkaW8geyBjb2xvcjogdmFyKC0tc2Etay1hdWRpbyk7IH0KLnNhLWZp"
            "bGUtZmlsZS5zYS1pLWJveCB7IGNvbG9yOiB2YXIoLS1zYS1rLWJveCk7IH0KLnNhLWZpbGUtZmls"
            "ZS5zYS1pLWNvZGUgeyBjb2xvcjogdmFyKC0tc2Etay1jb2RlKTsgfQouc2EtZmlsZS1maWxlLnNh"
            "LWktdGV4dCB7IGNvbG9yOiB2YXIoLS1zYS1rLXRleHQpOyB9Ci5zYS1maWxlLWZpbGUuc2EtaS1z"
            "aGVldCB7IGNvbG9yOiB2YXIoLS1zYS1rLXNoZWV0KTsgfQouc2EtZmlsZS1maWxlLnNhLWktdGVy"
            "bWluYWwgeyBjb2xvcjogdmFyKC0tc2Etay10ZXJtaW5hbCk7IH0KLnNhLWZpbGUtZmlsZS5zYS1p"
            "LWtleSB7IGNvbG9yOiB2YXIoLS1zYS1rLWtleSk7IH0KLnNhLWZpbGUtZmlsZS5zYS1pLWRpc2sg"
            "eyBjb2xvcjogdmFyKC0tc2Etay1kaXNrKTsgfQouc2EtZmlsZSB7IC13ZWJraXQtdG91Y2gtY2Fs"
            "bG91dDogbm9uZTsgLXdlYmtpdC11c2VyLXNlbGVjdDogbm9uZTsgdXNlci1zZWxlY3Q6IG5vbmU7"
            "IH0KLnNhLWZpbGUtY3V0IC5zYS1maWxlLW5hbWUgeyBvcGFjaXR5OiAuNTsgfQouc2EtZmlsZXMt"
            "aGludCB7IG1hcmdpbjogMDsgfQouc2EtcGFzdGUgeyBkaXNwbGF5OiBpbmxpbmUtZmxleDsgfQou"
            "c2EtcGFzdGU6ZW1wdHkgeyBkaXNwbGF5OiBub25lOyB9Ci5zYS1wYXN0ZSA+IC5sZy1idG46Zmly"
            "c3QtY2hpbGQgeyBib3JkZXItdG9wLXJpZ2h0LXJhZGl1czogMDsgYm9yZGVyLWJvdHRvbS1yaWdo"
            "dC1yYWRpdXM6IDA7IH0KLnNhLXBhc3RlLWNsZWFyIHsgd2lkdGg6IHZhcigtLWxnLXRvdWNoKTsg"
            "bWluLXdpZHRoOiB2YXIoLS1sZy10b3VjaCk7IGp1c3RpZnktY29udGVudDogY2VudGVyOyBib3Jk"
            "ZXItdG9wLWxlZnQtcmFkaXVzOiAwOyBib3JkZXItYm90dG9tLWxlZnQtcmFkaXVzOiAwOyBtYXJn"
            "aW4tbGVmdDogLTFweDsgfQouc2Etcm93LW1lbnUgW3JvbGU9Im1lbnVpdGVtIl0gPiAuc2EtaSB7"
            "IGZsZXg6IG5vbmU7IGNvbG9yOiB2YXIoLS1sZy1tdXRlZCk7IH0KLnNhLXJvdy1tZW51IFtyb2xl"
            "PSJtZW51aXRlbSJdW2RhdGEtZGFuZ2VyXSA+IC5zYS1pIHsgY29sb3I6IHZhcigtLWxnLWJhZC10"
            "ZXh0KTsgfQpAbWVkaWEgKHBvaW50ZXI6IGNvYXJzZSkgeyAuc2Etcm93LW1lbnUgW3JvbGU9Im1l"
            "bnVpdGVtIl0geyBtaW4taGVpZ2h0OiB2YXIoLS1sZy10b3VjaCk7IH0gfQouc2EtcGljay1saXN0"
            "IHsgbGlzdC1zdHlsZTogbm9uZTsgbWFyZ2luOiAwOyBwYWRkaW5nOiAwOyBtYXgtaGVpZ2h0OiBt"
            "aW4oNTB2aCwgMzYwcHgpOyBvdmVyZmxvdzogYXV0bzsgfQouc2EtcGljay1mb2xkZXIgeyBkaXNw"
            "bGF5OiBmbGV4OyBhbGlnbi1pdGVtczogY2VudGVyOyBnYXA6IHZhcigtLWxnLXNwYWNlLXMpOyB3"
            "aWR0aDogMTAwJTsgbWluLWhlaWdodDogdmFyKC0tbGctdG91Y2gpOyBwYWRkaW5nOiAwIHZhcigt"
            "LWxnLXNwYWNlLXMpOwogICAgICAgICAgICAgICAgICBmb250OiBpbmhlcml0OyBjb2xvcjogdmFy"
            "KC0tbGctdGV4dCk7IGJhY2tncm91bmQ6IG5vbmU7IGJvcmRlcjogMDsgYm9yZGVyLXJhZGl1czog"
            "dmFyKC0tbGctcmFkaXVzLWNvbnRyb2wpOyB0ZXh0LWFsaWduOiBsZWZ0OyBjdXJzb3I6IHBvaW50"
            "ZXI7IG92ZXJmbG93LXdyYXA6IGFueXdoZXJlOyB9CkBtZWRpYSAoaG92ZXI6IGhvdmVyKSB7IC5z"
            "YS1waWNrLWZvbGRlcjpob3ZlciB7IGJhY2tncm91bmQ6IGNvbG9yLW1peChpbiBzcmdiLCB2YXIo"
            "LS1sZy1hY2NlbnQpIDEyJSwgdHJhbnNwYXJlbnQpOyB9IH0KLnNhLXByb3BzIHsgZGlzcGxheTog"
            "Z3JpZDsgZ3JpZC10ZW1wbGF0ZS1jb2x1bW5zOiBtYXgtY29udGVudCBtaW5tYXgoMCwgMWZyKTsg"
            "Z2FwOiB2YXIoLS1sZy1zcGFjZS14cykgdmFyKC0tbGctc3BhY2UtbSk7IG1hcmdpbjogMDsgfQou"
            "c2EtcHJvcHMgZHQgeyBjb2xvcjogdmFyKC0tbGctbXV0ZWQpOyB9Ci5zYS1wcm9wcyBkZCB7IG1h"
            "cmdpbjogMDsgb3ZlcmZsb3ctd3JhcDogYW55d2hlcmU7IH0KLnNhLXVwbG9hZHMgeyBkaXNwbGF5"
            "OiBncmlkOyBnYXA6IHZhcigtLWxnLXNwYWNlLXhzKTsgbWFyZ2luLWJvdHRvbTogdmFyKC0tbGct"
            "c3BhY2Utcyk7IH0KLnNhLXVwbG9hZHM6ZW1wdHkgeyBkaXNwbGF5OiBub25lOyB9Ci5zYS11cGxv"
            "YWQgeyBkaXNwbGF5OiBncmlkOyBncmlkLXRlbXBsYXRlLWNvbHVtbnM6IG1pbm1heCgwLCAxZnIp"
            "IGF1dG87IGdhcDogdmFyKC0tbGctc3BhY2UteHMpIHZhcigtLWxnLXNwYWNlLXMpOyBhbGlnbi1p"
            "dGVtczogY2VudGVyOyBwYWRkaW5nOiB2YXIoLS1sZy1zcGFjZS1zKSB2YXIoLS1sZy1zcGFjZS1t"
            "KTsgfQouc2EtdXBsb2FkLW5hbWUgeyBvdmVyZmxvdy13cmFwOiBhbnl3aGVyZTsgZm9udC13ZWln"
            "aHQ6IDYwMDsgfQouc2EtdXBsb2FkLXNpZGUgeyBkaXNwbGF5OiBpbmxpbmUtZmxleDsgYWxpZ24t"
            "aXRlbXM6IGNlbnRlcjsgZ2FwOiB2YXIoLS1sZy1zcGFjZS1zKTsgfQouc2EtdXBsb2FkLXBjdCB7"
            "IGZvbnQtdmFyaWFudC1udW1lcmljOiB0YWJ1bGFyLW51bXM7IG1pbi13aWR0aDogNGNoOyB0ZXh0"
            "LWFsaWduOiByaWdodDsgfQouc2EtdXBsb2FkLWNhbmNlbCB7IHdpZHRoOiB2YXIoLS1sZy10b3Vj"
            "aCk7IG1pbi13aWR0aDogdmFyKC0tbGctdG91Y2gpOyBtaW4taGVpZ2h0OiB2YXIoLS1sZy10b3Vj"
            "aCk7IGp1c3RpZnktY29udGVudDogY2VudGVyOyB9Ci5zYS11cGxvYWQgcHJvZ3Jlc3MgeyBncmlk"
            "LWNvbHVtbjogMSAvIC0xOyB3aWR0aDogMTAwJTsgaGVpZ2h0OiA2cHg7IGFjY2VudC1jb2xvcjog"
            "dmFyKC0tbGctYWNjZW50KTsgfQouc2EtZmlsZXMtbW9kYWwgLnNhLW1vZGFsLXRleHQgeyBvdmVy"
            "Zmxvdy13cmFwOiBhbnl3aGVyZTsgfQoKLmxnLW1vZGFsLnNhLWVkaXRvciB7IHdpZHRoOiBtaW4o"
            "MTEwMHB4LCA5NnZ3KTsgbWF4LXdpZHRoOiA5NnZ3OyBoZWlnaHQ6IG1pbig5MHZoLCA5MDBweCk7"
            "IG1heC1oZWlnaHQ6IDkwdmg7IGZsZXgtZGlyZWN0aW9uOiBjb2x1bW47IH0KLmxnLW1vZGFsLnNh"
            "LWVkaXRvcltvcGVuXSB7IGRpc3BsYXk6IGZsZXg7IH0KLnNhLWVkLWhlYWQgeyBkaXNwbGF5OiBm"
            "bGV4OyBmbGV4LXdyYXA6IHdyYXA7IGFsaWduLWl0ZW1zOiBjZW50ZXI7IGp1c3RpZnktY29udGVu"
            "dDogc3BhY2UtYmV0d2VlbjsgZ2FwOiB2YXIoLS1sZy1zcGFjZS1zKTsKICAgICAgICAgICAgICBw"
            "YWRkaW5nOiB2YXIoLS1sZy1zcGFjZS1tKSB2YXIoLS1sZy1zcGFjZS1sKTsgYm9yZGVyLWJvdHRv"
            "bTogMXB4IHNvbGlkIHZhcigtLWxnLWxpbmUpOyB9Ci5zYS1lZC10aXRsZSB7IGRpc3BsYXk6IGdy"
            "aWQ7IG1pbi13aWR0aDogMDsgfQouc2EtZWQtdGl0bGUgLmxnLW1vZGFsLXRpdGxlIHsgbWFyZ2lu"
            "OiAwOyBvdmVyZmxvdy13cmFwOiBhbnl3aGVyZTsgfQouc2EtZWQtc3RhdHVzIHsgbWluLWhlaWdo"
            "dDogMS4yZW07IH0KLnNhLWVkLW5vdGUgeyBjb2xvcjogdmFyKC0tbGctd2Fybi10ZXh0KTsgfQou"
            "c2EtZWQtbm90ZTplbXB0eSB7IGRpc3BsYXk6IG5vbmU7IH0KLnNhLWVkLWFjdGlvbnMgeyBkaXNw"
            "bGF5OiBmbGV4OyBnYXA6IHZhcigtLWxnLXNwYWNlLXMpOyB9Ci5zYS1lZC1ib2R5IHsgZmxleDog"
            "MSAxIGF1dG87IG1pbi1oZWlnaHQ6IDA7IGRpc3BsYXk6IGZsZXg7IGZsZXgtZGlyZWN0aW9uOiBj"
            "b2x1bW47IH0KLnNhLWVkLWJvZHkgPiAubGctc3RhdGUgeyBtYXJnaW46IGF1dG87IH0KLnNhLWVk"
            "LWZyYW1lIHsgZmxleDogMSAxIGF1dG87IG1pbi1oZWlnaHQ6IDA7IGRpc3BsYXk6IGZsZXg7IGZv"
            "bnQtZmFtaWx5OiB2YXIoLS1sZy1tb25vKTsgZm9udC1zaXplOiAxM3B4OyBsaW5lLWhlaWdodDog"
            "MS41OyB9Ci5zYS1lZC1ndXR0ZXIgeyBmbGV4OiBub25lOyBvdmVyZmxvdzogaGlkZGVuOyB3aGl0"
            "ZS1zcGFjZTogcHJlOyB0ZXh0LWFsaWduOiByaWdodDsgcGFkZGluZzogdmFyKC0tbGctc3BhY2Ut"
            "cykgdmFyKC0tbGctc3BhY2UtcykgdmFyKC0tbGctc3BhY2UtcykgdmFyKC0tbGctc3BhY2UtbSk7"
            "CiAgICAgICAgICAgICAgICBjb2xvcjogdmFyKC0tbGctbXV0ZWQpOyBib3JkZXItcmlnaHQ6IDFw"
            "eCBzb2xpZCB2YXIoLS1sZy1saW5lKTsgdXNlci1zZWxlY3Q6IG5vbmU7IG1pbi13aWR0aDogM2No"
            "OyB9Ci5zYS1lZC10ZXh0IHsgZmxleDogMSAxIGF1dG87IG1pbi13aWR0aDogMDsgcmVzaXplOiBu"
            "b25lOyBib3JkZXI6IDA7IG91dGxpbmU6IG5vbmU7IG1hcmdpbjogMDsgcGFkZGluZzogdmFyKC0t"
            "bGctc3BhY2UtcykgdmFyKC0tbGctc3BhY2UtbSk7CiAgICAgICAgICAgICAgZm9udDogaW5oZXJp"
            "dDsgbGluZS1oZWlnaHQ6IGluaGVyaXQ7IGNvbG9yOiB2YXIoLS1sZy10ZXh0KTsgYmFja2dyb3Vu"
            "ZDogdHJhbnNwYXJlbnQ7IHdoaXRlLXNwYWNlOiBwcmU7IG92ZXJmbG93OiBhdXRvOyB0YWItc2l6"
            "ZTogNDsgfQouc2EtZWQtdGV4dDpmb2N1cy12aXNpYmxlIHsgYm94LXNoYWRvdzogaW5zZXQgMCAw"
            "IDAgMnB4IHZhcigtLWxnLWFjY2VudCk7IH0KLyogUGhvbmVzLCB1cHJpZ2h0IG9yIG9uIHRoZWly"
            "IHNpZGU6IHRoZSBlZGl0b3IgZmlsbHMgdGhlIHNjcmVlbiwgY2xlYXIgb2YgdGhlIG5vdGNoIGFu"
            "ZCBob21lIGJhci4gKi8KQG1lZGlhIChtYXgtd2lkdGg6IDQ4MHB4KSwgKG1heC1oZWlnaHQ6IDQ4"
            "MHB4KSB7CiAgLmxnLW1vZGFsLnNhLWVkaXRvciB7IHdpZHRoOiAxMDB2dzsgbWF4LXdpZHRoOiAx"
            "MDB2dzsgaGVpZ2h0OiAxMDBkdmg7IG1heC1oZWlnaHQ6IDEwMGR2aDsgYm9yZGVyLXJhZGl1czog"
            "MDsKICAgICAgICAgICAgICAgICAgICAgICAgcGFkZGluZzogZW52KHNhZmUtYXJlYS1pbnNldC10"
            "b3ApIGVudihzYWZlLWFyZWEtaW5zZXQtcmlnaHQpIGVudihzYWZlLWFyZWEtaW5zZXQtYm90dG9t"
            "KSBlbnYoc2FmZS1hcmVhLWluc2V0LWxlZnQpOyB9CiAgLnNhLWVkLWZyYW1lIHsgZm9udC1zaXpl"
            "OiAxNnB4OyB9IC8qIGlPUyBkb2Vzbid0IHpvb20gaW50byBhIDE2IHB4IGZpZWxkICovCn0K"
        ),
    ),
    '/assets/icons/audio.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTkgMThWNS41bDExLTJ2MTIuNSIvPjxjaXJjbGUgY3g9IjYu"
            "NSIgY3k9IjE4IiByPSIyLjUiLz48Y2lyY2xlIGN4PSIxNy41IiBjeT0iMTYiIHI9IjIuNSIvPjwv"
            "c3ZnPgo="
        ),
    ),
    '/assets/icons/code.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTguNSA3LjVMNCAxMmw0LjUgNC41TTE1LjUgNy41TDIwIDEy"
            "bC00LjUgNC41TTEzLjUgNWwtMyAxNCIvPjwvc3ZnPgo="
        ),
    ),
    '/assets/icons/cpu.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHJlY3QgeD0iNi41IiB5PSI2LjUiIHdpZHRoPSIxMSIgaGVpZ2h0PSIxMSIg"
            "cng9IjIiLz48cmVjdCB4PSI5Ljc1IiB5PSI5Ljc1IiB3aWR0aD0iNC41IiBoZWlnaHQ9IjQuNSIg"
            "cng9IjEiLz48cGF0aCBkPSJNOS41IDMuNXYzTTE0LjUgMy41djNNOS41IDE3LjV2M00xNC41IDE3"
            "LjV2M00zLjUgOS41aDNNMy41IDE0LjVoM00xNy41IDkuNWgzTTE3LjUgMTQuNWgzIi8+PC9zdmc+"
            "Cg=="
        ),
    ),
    '/assets/icons/cut.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PGNpcmNsZSBjeD0iNi41IiBjeT0iMTcuNSIgcj0iMi43NSIvPjxjaXJjbGUg"
            "Y3g9IjE3LjUiIGN5PSIxNy41IiByPSIyLjc1Ii8+PHBhdGggZD0iTTguNSAxNS41TDE4IDMuNU0x"
            "NS41IDE1LjVMNiAzLjUiLz48L3N2Zz4K"
        ),
    ),
    '/assets/icons/disk.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHJlY3QgeD0iMy41IiB5PSI1IiB3aWR0aD0iMTciIGhlaWdodD0iMTQiIHJ4"
            "PSIyLjUiLz48cGF0aCBkPSJNMy41IDEzLjVoMTdNNyAxNi41aDVNMTYuNSAxNi41di4wMSIvPjwv"
            "c3ZnPgo="
        ),
    ),
    '/assets/icons/favicon.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9IiM1QTkzQzQiIHN0"
            "cm9rZS13aWR0aD0iMS43IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0i"
            "cm91bmQiPjxyZWN0IHg9IjMuNSIgeT0iNSIgd2lkdGg9IjE3IiBoZWlnaHQ9IjE0IiByeD0iMyIv"
            "PjxwYXRoIGQ9Ik0zLjUgMTJoMTdNMTEgOC41aDUuNU0xMSAxNS41aDMuNSIvPjxjaXJjbGUgY3g9"
            "IjcuMjUiIGN5PSI4LjUiIHI9IjEuMSIgZmlsbD0iIzg4QzBEMCIgc3Ryb2tlPSJub25lIi8+PGNp"
            "cmNsZSBjeD0iNy4yNSIgY3k9IjE1LjUiIHI9IjEuMSIgZmlsbD0iIzVBOTNDNCIgc3Ryb2tlPSJu"
            "b25lIi8+PC9zdmc+Cg=="
        ),
    ),
    '/assets/icons/gpu.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTMuNSA1LjV2MTQiLz48cmVjdCB4PSI1LjUiIHk9IjciIHdp"
            "ZHRoPSIxNSIgaGVpZ2h0PSI5LjUiIHJ4PSIyIi8+PGNpcmNsZSBjeD0iMTEiIGN5PSIxMS43NSIg"
            "cj0iMi42Ii8+PHBhdGggZD0iTTExIDkuMTV2MS4yTTEzLjI1IDEyLjk1bC0xLjA1LS42TTguNzUg"
            "MTIuOTVsMS4wNS0uNiIvPjxwYXRoIGQ9Ik0xNi4yNSAxMGgxLjc1TTE2LjI1IDEzLjVoMS43NU04"
            "IDE2LjV2Mi41TTEzIDE2LjV2Mi41Ii8+PC9zdmc+Cg=="
        ),
    ),
    '/assets/icons/image.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHJlY3QgeD0iMy41IiB5PSI0LjUiIHdpZHRoPSIxNyIgaGVpZ2h0PSIxNSIg"
            "cng9IjIiLz48Y2lyY2xlIGN4PSI5IiBjeT0iOS41IiByPSIxLjc1Ii8+PHBhdGggZD0iTTIwLjUg"
            "MTUuNWwtNC41LTQuNS04LjUgOC41Ii8+PC9zdmc+Cg=="
        ),
    ),
    '/assets/icons/logout.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTE0IDQuNUg3YTIgMiAwIDAgMC0yIDJ2MTFhMiAyIDAgMCAw"
            "IDIgMmg3Ii8+PHBhdGggZD0iTTEwLjUgMTJoMTBNMTcgOC41bDMuNSAzLjUtMy41IDMuNSIvPjwv"
            "c3ZnPgo="
        ),
    ),
    '/assets/icons/memory.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHJlY3QgeD0iMyIgeT0iNyIgd2lkdGg9IjE4IiBoZWlnaHQ9IjkuNSIgcng9"
            "IjEuNSIvPjxwYXRoIGQ9Ik03IDEwdjNNMTAuNSAxMHYzTTE0IDEwdjNNMTcuNSAxMHYzTTUuNSAx"
            "Ni41djIuNU04LjUgMTYuNXYyLjVNMTUuNSAxNi41djIuNU0xOC41IDE2LjV2Mi41Ii8+PC9zdmc+"
            "Cg=="
        ),
    ),
    '/assets/icons/move.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTMuNSA3YTIgMiAwIDAgMSAyLTJoNGwyIDIuNWg3YTIgMiAw"
            "IDAgMSAyIDJWMTdhMiAyIDAgMCAxLTIgMmgtMTNhMiAyIDAgMCAxLTItMlY3eiIvPjxwYXRoIGQ9"
            "Ik05IDEzLjI1aDZNMTIuNzUgMTAuNzVsMi41IDIuNS0yLjUgMi41Ii8+PC9zdmc+Cg=="
        ),
    ),
    '/assets/icons/paste.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHJlY3QgeD0iNSIgeT0iNC41IiB3aWR0aD0iMTQiIGhlaWdodD0iMTYiIHJ4"
            "PSIyIi8+PHBhdGggZD0iTTkgNC41VjMuNWg2djFNOSA0LjVoNnYyLjVIOXoiLz48L3N2Zz4K"
        ),
    ),
    '/assets/icons/power.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTEyIDMuNXY4Ii8+PHBhdGggZD0iTTcuNCA2LjRhNy41IDcu"
            "NSAwIDEgMCA5LjIgMCIvPjwvc3ZnPgo="
        ),
    ),
    '/assets/icons/rename.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHJlY3QgeD0iMy41IiB5PSI3IiB3aWR0aD0iMTciIGhlaWdodD0iMTAiIHJ4"
            "PSIyIi8+PHBhdGggZD0iTTE0IDQuNWgyLjVNMTQgMTkuNWgyLjVNMTUuMjUgNC41djE1TTcgMTJo"
            "NCIvPjwvc3ZnPgo="
        ),
    ),
    '/assets/icons/service.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTE5LjUgMTJhNy41IDcuNSAwIDAgMS0xMi44IDUuM000LjUg"
            "MTJhNy41IDcuNSAwIDAgMSAxMi44LTUuMyIvPjxwYXRoIGQ9Ik0xNy41IDMuNXYzLjNoLTMuM002"
            "LjUgMjAuNXYtMy4zaDMuMyIvPjxjaXJjbGUgY3g9IjEyIiBjeT0iMTIiIHI9IjIuNSIvPjwvc3Zn"
            "Pgo="
        ),
    ),
    '/assets/icons/sheet.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHJlY3QgeD0iMy41IiB5PSI0LjUiIHdpZHRoPSIxNyIgaGVpZ2h0PSIxNSIg"
            "cng9IjIiLz48cGF0aCBkPSJNMy41IDkuNWgxN00zLjUgMTQuNWgxN005LjUgOS41djEwIi8+PC9z"
            "dmc+Cg=="
        ),
    ),
    '/assets/icons/text.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTEzLjUgMy41SDdhMiAyIDAgMCAwLTIgMnYxM2EyIDIgMCAw"
            "IDAgMiAyaDEwYTIgMiAwIDAgMCAyLTJWOWwtNS41LTUuNXoiLz48cGF0aCBkPSJNMTMuNSAzLjVW"
            "OUgxOU04LjUgMTNoN004LjUgMTYuNWg3Ii8+PC9zdmc+Cg=="
        ),
    ),
    '/assets/icons/users.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PGNpcmNsZSBjeD0iOSIgY3k9IjgiIHI9IjMuNSIvPjxwYXRoIGQ9Ik0yLjUg"
            "MTkuNXYtMWE1IDUgMCAwIDEgNS01aDNhNSA1IDAgMCAxIDUgNXYxIi8+PHBhdGggZD0iTTE1LjUg"
            "NC43YTMuNSAzLjUgMCAwIDEgMCA2LjYiLz48cGF0aCBkPSJNMTguNSAxMy45YTUgNSAwIDAgMSAz"
            "IDQuNnYxIi8+PC9zdmc+Cg=="
        ),
    ),
    '/assets/icons/video.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHJlY3QgeD0iMy41IiB5PSI1LjUiIHdpZHRoPSIxNyIgaGVpZ2h0PSIxMyIg"
            "cng9IjIiLz48cGF0aCBkPSJNMTAgOS4yNXY1LjVsNC43NS0yLjc1eiIvPjwvc3ZnPgo="
        ),
    ),
    '/': (
        'text/html; charset=utf-8',
        base64.b64decode(
            "PCFkb2N0eXBlIGh0bWw+CjxodG1sIGxhbmc9ImVuIiBkYXRhLWFjY2VudD0iZmpvcmQiIGRhdGEt"
            "YWNjZW50LTI9ImZyb3N0LWN5YW4iPgo8aGVhZD4KPG1ldGEgY2hhcnNldD0idXRmLTgiPgo8bWV0"
            "YSBuYW1lPSJ2aWV3cG9ydCIgY29udGVudD0id2lkdGg9ZGV2aWNlLXdpZHRoLCBpbml0aWFsLXNj"
            "YWxlPTEsIHZpZXdwb3J0LWZpdD1jb3ZlciI+CjxtZXRhIG5hbWU9ImNvbG9yLXNjaGVtZSIgY29u"
            "dGVudD0iZGFyayBsaWdodCI+CjxtZXRhIG5hbWU9InJlZmVycmVyIiBjb250ZW50PSJuby1yZWZl"
            "cnJlciI+Cjx0aXRsZT5TaW1wbGVBZG1pbjwvdGl0bGU+CjxsaW5rIHJlbD0iaWNvbiIgaHJlZj0i"
            "L2Fzc2V0cy9pY29ucy9mYXZpY29uLnN2ZyIgdHlwZT0iaW1hZ2Uvc3ZnK3htbCI+CjxsaW5rIHJl"
            "bD0ic3R5bGVzaGVldCIgaHJlZj0iL2Fzc2V0cy92ZW5kb3IvbGFkYS1nbGFzcy8yLjYuMC9sYWRh"
            "LWdsYXNzLmNzcyI+CjxsaW5rIHJlbD0ic3R5bGVzaGVldCIgaHJlZj0iL2Fzc2V0cy9hcHAuY3Nz"
            "Ij4KPHNjcmlwdCBzcmM9Ii9hc3NldHMvdmVuZG9yL2xhZGEtZ2xhc3MvMi42LjAvbGFkYS1nbGFz"
            "cy5qcyIgZGVmZXI+PC9zY3JpcHQ+CjxzY3JpcHQgdHlwZT0ibW9kdWxlIiBzcmM9Ii9hc3NldHMv"
            "anMvbWFpbi5qcyI+PC9zY3JpcHQ+CjwvaGVhZD4KPGJvZHkgY2xhc3M9ImxnIGxnLWJhY2tkcm9w"
            "Ij4KPGRpdiBpZD0iYXBwIiBjbGFzcz0ic2Etcm9vdCI+CjxtYWluIGlkPSJtYWluIiBjbGFzcz0i"
            "c2EtYm9vdCI+CjxkaXYgY2xhc3M9ImxnLXN0YXRlIGxnLXN0YXRlLWxvYWRpbmciIHJvbGU9InN0"
            "YXR1cyIgYXJpYS1saXZlPSJwb2xpdGUiPgo8c3BhbiBjbGFzcz0ibGctc3RhdGUtaWNvbiI+PHNw"
            "YW4gY2xhc3M9ImxnLXNwaW5uZXIiIGFyaWEtaGlkZGVuPSJ0cnVlIj48L3NwYW4+PC9zcGFuPgo8"
            "cCBjbGFzcz0ibGctc3RhdGUtdGl0bGUiPkxvYWRpbmcgU2ltcGxlQWRtaW7igKY8L3A+CjwvZGl2"
            "Pgo8L21haW4+CjwvZGl2Pgo8bm9zY3JpcHQ+PHAgY2xhc3M9InNhLW5vc2NyaXB0Ij5TaW1wbGVB"
            "ZG1pbiBuZWVkcyBKYXZhU2NyaXB0LiBUdXJuIGl0IG9uIGZvciB0aGlzIHBhZ2UsIHRoZW4gcmVs"
            "b2FkLjwvcD48L25vc2NyaXB0Pgo8L2JvZHk+CjwvaHRtbD4K"
        ),
    ),
    '/assets/js/api.js': (
        'text/javascript; charset=utf-8',
        base64.b64decode(
            "Ly8gVGhlIG9uZSB3YXkgdGhlIHdlYiBhcHAgdGFsa3MgdG8gdGhlIHNlcnZlciAoZG9jcy9hcGku"
            "bWQpLgovLyAgIHJlcXVlc3QobWV0aG9kLCBwYXRoLCBib2R5PykgLT4gUHJvbWlzZTxqc29uIHwg"
            "bnVsbD46IGV2ZXJ5IGNhbGwgc2VuZHMgWC1TaW1wbGVBZG1pbjogMSBhbmQgdGhlCi8vICAgICBz"
            "ZXNzaW9uIGNvb2tpZSAoY3JlZGVudGlhbHMgInNhbWUtb3JpZ2luIjsgZmV0Y2ggYWRkcyB0aGUg"
            "T3JpZ2luIG9uIHNhbWUtb3JpZ2luIFBPU1RzKS4gQQovLyAgICAgbm9uLTJ4eCBhbnN3ZXIgdGhy"
            "b3dzIEFwaUVycm9yKGNvZGUsIG1lc3NhZ2UsIHN0YXR1cyk7IGEgbmV0d29yayBmYWlsdXJlIHRo"
            "cm93cwovLyAgICAgQXBpRXJyb3IoIm5ldHdvcmsiLCAuLi4sIDApLiAyMDQgcmVzb2x2ZXMgdG8g"
            "bnVsbC4KLy8gICBvcGVuU3RhdHMob25NZXNzYWdlLCBvbkNsb3NlKSAtPiB7Y2xvc2UoKX06IHRo"
            "ZSAvd3Mvc3RhdHMgc3RyZWFtOyBvbk1lc3NhZ2UgZ2V0cyBlYWNoIHBhcnNlZAovLyAgICAgc3Rh"
            "dHMgb2JqZWN0LCBvbkNsb3NlKGV2ZW50KSBydW5zIG9uY2Ugd2hlbiB0aGUgc29ja2V0IGVuZHMg"
            "Zm9yIGFueSByZWFzb24gb3RoZXIgdGhhbiBjbG9zZSgpLgovLyAgIG9uQWN0aXZpdHkoZm4pOiBm"
            "bigpIHJ1bnMgYWZ0ZXIgZXZlcnkgc3VjY2Vzc2Z1bCBhdXRoZW50aWNhdGVkIEhUVFAgcmVxdWVz"
            "dCwgYmVjYXVzZSBlYWNoIG9uZQovLyAgICAgcmVzZXRzIHRoZSBzZXJ2ZXIncyBpZGxlIHRpbWVy"
            "IChXZWJTb2NrZXQgdHJhZmZpYyBkb2VzIG5vdCkuCgpleHBvcnQgY2xhc3MgQXBpRXJyb3IgZXh0"
            "ZW5kcyBFcnJvciB7CiAgY29uc3RydWN0b3IoY29kZSwgbWVzc2FnZSwgc3RhdHVzLCBkYXRhKSB7"
            "CiAgICBzdXBlcihtZXNzYWdlKTsKICAgIHRoaXMubmFtZSA9ICJBcGlFcnJvciI7CiAgICB0aGlz"
            "LmNvZGUgPSBjb2RlOwogICAgdGhpcy5zdGF0dXMgPSBzdGF0dXM7CiAgICB0aGlzLmRhdGEgPSBk"
            "YXRhIHx8IHt9OwogIH0KfQoKbGV0IGFjdGl2aXR5TGlzdGVuZXIgPSBudWxsOwpleHBvcnQgZnVu"
            "Y3Rpb24gb25BY3Rpdml0eShmbikgewogIGFjdGl2aXR5TGlzdGVuZXIgPSBmbjsKfQoKLy8gUGF0"
            "aHMgdGhhdCBkb24ndCBjb3VudCBhcyBhY3Rpdml0eTogdGhlIHNlc3Npb24gcHJvYmUgbmVlZHMg"
            "bm8gbG9naW4uCmNvbnN0IE5PVF9BQ1RJVklUWSA9IG5ldyBTZXQoWyIvYXBpL3Nlc3Npb24iLCAi"
            "L2FwaS9sb2dpbiJdKTsKCmV4cG9ydCBhc3luYyBmdW5jdGlvbiByZXF1ZXN0KG1ldGhvZCwgcGF0"
            "aCwgYm9keSkgewogIGNvbnN0IGluaXQgPSB7CiAgICBtZXRob2QsCiAgICBjcmVkZW50aWFsczog"
            "InNhbWUtb3JpZ2luIiwKICAgIGNhY2hlOiAibm8tc3RvcmUiLAogICAgaGVhZGVyczogeyAiWC1T"
            "aW1wbGVBZG1pbiI6ICIxIiwgQWNjZXB0OiAiYXBwbGljYXRpb24vanNvbiIgfSwKICB9OwogIGlm"
            "IChib2R5ICE9PSB1bmRlZmluZWQpIHsKICAgIGluaXQuaGVhZGVyc1siQ29udGVudC1UeXBlIl0g"
            "PSAiYXBwbGljYXRpb24vanNvbiI7CiAgICBpbml0LmJvZHkgPSBKU09OLnN0cmluZ2lmeShib2R5"
            "KTsKICB9CiAgbGV0IHJlczsKICB0cnkgewogICAgcmVzID0gYXdhaXQgZmV0Y2gocGF0aCwgaW5p"
            "dCk7CiAgfSBjYXRjaCB7CiAgICB0aHJvdyBuZXcgQXBpRXJyb3IoIm5ldHdvcmsiLCAiU2ltcGxl"
            "QWRtaW4gaXNuJ3QgYW5zd2VyaW5nLiIsIDApOwogIH0KICBsZXQgZGF0YSA9IG51bGw7CiAgaWYg"
            "KHJlcy5zdGF0dXMgIT09IDIwNCkgewogICAgY29uc3QgdGV4dCA9IGF3YWl0IHJlcy50ZXh0KCk7"
            "CiAgICBpZiAodGV4dCkgewogICAgICB0cnkgewogICAgICAgIGRhdGEgPSBKU09OLnBhcnNlKHRl"
            "eHQpOwogICAgICB9IGNhdGNoIHsKICAgICAgICBkYXRhID0gbnVsbDsKICAgICAgfQogICAgfQog"
            "IH0KICBpZiAoIXJlcy5vaykgewogICAgY29uc3QgY29kZSA9IChkYXRhICYmIHR5cGVvZiBkYXRh"
            "LmVycm9yID09PSAic3RyaW5nIiAmJiBkYXRhLmVycm9yKSB8fCBgaHR0cF8ke3Jlcy5zdGF0dXN9"
            "YDsKICAgIGNvbnN0IG1lc3NhZ2UgPSAoZGF0YSAmJiB0eXBlb2YgZGF0YS5tZXNzYWdlID09PSAi"
            "c3RyaW5nIiAmJiBkYXRhLm1lc3NhZ2UpIHx8IGBUaGUgc2VydmVyIGFuc3dlcmVkICR7cmVzLnN0"
            "YXR1c30uYDsKICAgIHRocm93IG5ldyBBcGlFcnJvcihjb2RlLCBtZXNzYWdlLCByZXMuc3RhdHVz"
            "LCBkYXRhKTsKICB9CiAgaWYgKGFjdGl2aXR5TGlzdGVuZXIgJiYgIU5PVF9BQ1RJVklUWS5oYXMo"
            "cGF0aCkpIGFjdGl2aXR5TGlzdGVuZXIoKTsKICByZXR1cm4gZGF0YTsKfQoKZXhwb3J0IGZ1bmN0"
            "aW9uIG9wZW5TdGF0cyhvbk1lc3NhZ2UsIG9uQ2xvc2UpIHsKICBjb25zdCBzY2hlbWUgPSBsb2Nh"
            "dGlvbi5wcm90b2NvbCA9PT0gImh0dHBzOiIgPyAid3NzOiIgOiAid3M6IjsKICBjb25zdCB3cyA9"
            "IG5ldyBXZWJTb2NrZXQoYCR7c2NoZW1lfS8vJHtsb2NhdGlvbi5ob3N0fS93cy9zdGF0c2ApOwog"
            "IGxldCBjbG9zZWRCeVVzID0gZmFsc2U7CiAgd3MuYWRkRXZlbnRMaXN0ZW5lcigibWVzc2FnZSIs"
            "IChldmVudCkgPT4gewogICAgbGV0IGZyYW1lOwogICAgdHJ5IHsKICAgICAgZnJhbWUgPSBKU09O"
            "LnBhcnNlKGV2ZW50LmRhdGEpOwogICAgfSBjYXRjaCB7CiAgICAgIHJldHVybjsKICAgIH0KICAg"
            "IGlmIChmcmFtZSAmJiB0eXBlb2YgZnJhbWUgPT09ICJvYmplY3QiKSBvbk1lc3NhZ2UoZnJhbWUp"
            "OwogIH0pOwogIHdzLmFkZEV2ZW50TGlzdGVuZXIoImNsb3NlIiwgKGV2ZW50KSA9PiB7CiAgICBp"
            "ZiAoIWNsb3NlZEJ5VXMgJiYgb25DbG9zZSkgb25DbG9zZShldmVudCk7CiAgfSk7CiAgcmV0dXJu"
            "IHsKICAgIGNsb3NlKCkgewogICAgICBjbG9zZWRCeVVzID0gdHJ1ZTsKICAgICAgdHJ5IHsKICAg"
            "ICAgICB3cy5jbG9zZSgxMDAwKTsKICAgICAgfSBjYXRjaCB7CiAgICAgICAgLy8gYWxyZWFkeSBj"
            "bG9zZWQKICAgICAgfQogICAgfSwKICB9Owp9CgovLyBUaGUgdXNlcnMgZW5kcG9pbnRzIChkb2Nz"
            "L2FwaS5tZCwgIlVzZXJzIGFuZCBncm91cHMiKS4gRXZlcnkgY2hhbmdlIGlzIGEgUE9TVDsgdGhl"
            "IHBhc3N3b3JkIG9ubHkKLy8gZXZlciBnb2VzIGludG8gYSByZXF1ZXN0IGJvZHkgaGVyZS4KY29u"
            "c3QgdXNlclBhdGggPSAobmFtZSwgYWN0aW9uKSA9PiBgL2FwaS91c2Vycy8ke2VuY29kZVVSSUNv"
            "bXBvbmVudChuYW1lKX0vJHthY3Rpb259YDsKLy8gVGhlIGZpbGVzIGVuZHBvaW50cyAoZG9jcy9h"
            "cGkubWQsICJGaWxlcyIpLiBQYXRocyBhcmUgcmVsYXRpdmUgdG8gRklMRV9ST09UICgiIiBpcyB0"
            "aGUgdG9wKS4KY29uc3Qgd2l0aFF1ZXJ5ID0gKHBhdGgsIHBhcmFtcykgPT4gYCR7cGF0aH0/JHtu"
            "ZXcgVVJMU2VhcmNoUGFyYW1zKHBhcmFtcyl9YDsKCmZ1bmN0aW9uIHBhcnNlRXJyb3Ioc3RhdHVz"
            "LCB0ZXh0KSB7CiAgbGV0IGRhdGEgPSBudWxsOwogIHRyeSB7CiAgICBkYXRhID0gdGV4dCA/IEpT"
            "T04ucGFyc2UodGV4dCkgOiBudWxsOwogIH0gY2F0Y2ggewogICAgZGF0YSA9IG51bGw7CiAgfQog"
            "IGNvbnN0IGNvZGUgPSAoZGF0YSAmJiB0eXBlb2YgZGF0YS5lcnJvciA9PT0gInN0cmluZyIgJiYg"
            "ZGF0YS5lcnJvcikgfHwgYGh0dHBfJHtzdGF0dXN9YDsKICBjb25zdCBtZXNzYWdlID0gKGRhdGEg"
            "JiYgdHlwZW9mIGRhdGEubWVzc2FnZSA9PT0gInN0cmluZyIgJiYgZGF0YS5tZXNzYWdlKSB8fCBg"
            "VGhlIHNlcnZlciBhbnN3ZXJlZCAke3N0YXR1c30uYDsKICByZXR1cm4gbmV3IEFwaUVycm9yKGNv"
            "ZGUsIG1lc3NhZ2UsIHN0YXR1cywgZGF0YSk7Cn0KCmV4cG9ydCBjb25zdCBmaWxlc0FwaSA9IHsK"
            "ICBsaXN0OiAocGF0aCkgPT4gcmVxdWVzdCgiR0VUIiwgd2l0aFF1ZXJ5KCIvYXBpL2ZpbGVzIiwg"
            "eyBwYXRoIH0pKSwKICBta2RpcjogKHBhdGgsIG5hbWUpID0+IHJlcXVlc3QoIlBPU1QiLCAiL2Fw"
            "aS9maWxlcy9ta2RpciIsIHsgcGF0aCwgbmFtZSB9KSwKICByZW5hbWU6IChwYXRoLCBuYW1lKSA9"
            "PiByZXF1ZXN0KCJQT1NUIiwgIi9hcGkvZmlsZXMvcmVuYW1lIiwgeyBwYXRoLCBuYW1lIH0pLAog"
            "IHJlbW92ZTogKHBhdGgpID0+IHJlcXVlc3QoIlBPU1QiLCAiL2FwaS9maWxlcy9kZWxldGUiLCB7"
            "IHBhdGggfSksCiAgbmV3RmlsZTogKHBhdGgsIG5hbWUpID0+IHJlcXVlc3QoIlBPU1QiLCAiL2Fw"
            "aS9maWxlcy9uZXciLCB7IHBhdGgsIG5hbWUgfSksCiAgbW92ZTogKGZyb20sIHRvLCBuYW1lKSA9"
            "PiByZXF1ZXN0KCJQT1NUIiwgIi9hcGkvZmlsZXMvbW92ZSIsIHsgZnJvbSwgdG8sIG5hbWU6IG5h"
            "bWUgfHwgbnVsbCB9KSwKICBjb3B5OiAoZnJvbSwgdG8sIG5hbWUpID0+IHJlcXVlc3QoIlBPU1Qi"
            "LCAiL2FwaS9maWxlcy9jb3B5IiwgeyBmcm9tLCB0bywgbmFtZTogbmFtZSB8fCBudWxsIH0pLAog"
            "IGluZm86IChwYXRoKSA9PiByZXF1ZXN0KCJHRVQiLCB3aXRoUXVlcnkoIi9hcGkvZmlsZXMvaW5m"
            "byIsIHsgcGF0aCB9KSksCiAgdGV4dDogKHBhdGgpID0+IHJlcXVlc3QoIkdFVCIsIHdpdGhRdWVy"
            "eSgiL2FwaS9maWxlcy90ZXh0IiwgeyBwYXRoIH0pKSwKICBzYXZlOiAocGF0aCwgdGV4dCwgZXhw"
            "ZWN0KSA9PiByZXF1ZXN0KCJQT1NUIiwgIi9hcGkvZmlsZXMvdGV4dCIsIHsgcGF0aCwgdGV4dCwg"
            "ZXhwZWN0IH0pLAogIGRvd25sb2FkVXJsOiAocGF0aCkgPT4gd2l0aFF1ZXJ5KCIvYXBpL2ZpbGVz"
            "L2Rvd25sb2FkIiwgeyBwYXRoIH0pLAogIC8vIFN0cmVhbXMgb25lIEZpbGUgYXMgdGhlIHJlcXVl"
            "c3QgYm9keS4gWE1MSHR0cFJlcXVlc3QsIGJlY2F1c2UgZmV0Y2ggY2FuJ3QgcmVwb3J0IHVwbG9h"
            "ZAogIC8vIHByb2dyZXNzLiBvblByb2dyZXNzKGZyYWN0aW9uIDAuLjEpLiBSZXNvbHZlcyBvbiAy"
            "MDE7IHJlamVjdHMgd2l0aCBBcGlFcnJvciBvdGhlcndpc2UuCiAgLy8gUmV0dXJucyB7cHJvbWlz"
            "ZSwgYWJvcnQoKX0uCiAgdXBsb2FkKHBhdGgsIGZpbGUsIHsgb3ZlcndyaXRlID0gZmFsc2UsIG9u"
            "UHJvZ3Jlc3MgfSA9IHt9KSB7CiAgICBjb25zdCB4aHIgPSBuZXcgWE1MSHR0cFJlcXVlc3QoKTsK"
            "ICAgIGNvbnN0IHBhcmFtcyA9IHsgcGF0aCwgbmFtZTogZmlsZS5uYW1lIH07CiAgICBpZiAob3Zl"
            "cndyaXRlKSBwYXJhbXMub3ZlcndyaXRlID0gIjEiOwogICAgY29uc3QgcHJvbWlzZSA9IG5ldyBQ"
            "cm9taXNlKChyZXNvbHZlLCByZWplY3QpID0+IHsKICAgICAgeGhyLm9wZW4oIlBPU1QiLCB3aXRo"
            "UXVlcnkoIi9hcGkvZmlsZXMvdXBsb2FkIiwgcGFyYW1zKSk7CiAgICAgIHhoci5zZXRSZXF1ZXN0"
            "SGVhZGVyKCJYLVNpbXBsZUFkbWluIiwgIjEiKTsKICAgICAgeGhyLnNldFJlcXVlc3RIZWFkZXIo"
            "IkNvbnRlbnQtVHlwZSIsICJhcHBsaWNhdGlvbi9vY3RldC1zdHJlYW0iKTsKICAgICAgeGhyLnVw"
            "bG9hZC5hZGRFdmVudExpc3RlbmVyKCJwcm9ncmVzcyIsIChldmVudCkgPT4gewogICAgICAgIGlm"
            "IChvblByb2dyZXNzICYmIGV2ZW50Lmxlbmd0aENvbXB1dGFibGUgJiYgZXZlbnQudG90YWwgPiAw"
            "KSBvblByb2dyZXNzKGV2ZW50LmxvYWRlZCAvIGV2ZW50LnRvdGFsKTsKICAgICAgfSk7CiAgICAg"
            "IHhoci5hZGRFdmVudExpc3RlbmVyKCJsb2FkIiwgKCkgPT4gewogICAgICAgIGlmICh4aHIuc3Rh"
            "dHVzID09PSAyMDEpIHsKICAgICAgICAgIGlmIChhY3Rpdml0eUxpc3RlbmVyKSBhY3Rpdml0eUxp"
            "c3RlbmVyKCk7CiAgICAgICAgICByZXNvbHZlKCk7CiAgICAgICAgfSBlbHNlIHsKICAgICAgICAg"
            "IHJlamVjdChwYXJzZUVycm9yKHhoci5zdGF0dXMsIHhoci5yZXNwb25zZVRleHQpKTsKICAgICAg"
            "ICB9CiAgICAgIH0pOwogICAgICB4aHIuYWRkRXZlbnRMaXN0ZW5lcigiZXJyb3IiLCAoKSA9PiBy"
            "ZWplY3QobmV3IEFwaUVycm9yKCJuZXR3b3JrIiwgIlNpbXBsZUFkbWluIGlzbid0IGFuc3dlcmlu"
            "Zy4iLCAwKSkpOwogICAgICB4aHIuYWRkRXZlbnRMaXN0ZW5lcigiYWJvcnQiLCAoKSA9PiByZWpl"
            "Y3QobmV3IEFwaUVycm9yKCJhYm9ydGVkIiwgIlRoZSB1cGxvYWQgd2FzIHN0b3BwZWQuIiwgMCkp"
            "KTsKICAgICAgeGhyLnNlbmQoZmlsZSk7CiAgICB9KTsKICAgIHJldHVybiB7IHByb21pc2UsIGFi"
            "b3J0OiAoKSA9PiB4aHIuYWJvcnQoKSB9OwogIH0sCn07CgpleHBvcnQgY29uc3Qgc2VjdXJpdHlB"
            "cGkgPSB7CiAgY2hlY2tzOiAoKSA9PiByZXF1ZXN0KCJHRVQiLCAiL2FwaS9zZWN1cml0eSIpLAp9"
            "OwoKZXhwb3J0IGNvbnN0IHVzZXJzQXBpID0gewogIGxpc3Q6ICgpID0+IHJlcXVlc3QoIkdFVCIs"
            "ICIvYXBpL3VzZXJzIiksCiAgY3JlYXRlOiAoYm9keSkgPT4gcmVxdWVzdCgiUE9TVCIsICIvYXBp"
            "L3VzZXJzIiwgYm9keSksCiAgZ3JvdXBzOiAobmFtZSwgYWRkLCByZW1vdmUpID0+IHJlcXVlc3Qo"
            "IlBPU1QiLCB1c2VyUGF0aChuYW1lLCAiZ3JvdXBzIiksIHsgYWRkLCByZW1vdmUgfSksCiAgcGFz"
            "c3dvcmQ6IChuYW1lLCBwYXNzd29yZCkgPT4gcmVxdWVzdCgiUE9TVCIsIHVzZXJQYXRoKG5hbWUs"
            "ICJwYXNzd29yZCIpLCB7IHBhc3N3b3JkIH0pLAogIGxvY2s6IChuYW1lLCBsb2NrZWQsIGVuZFNl"
            "c3Npb25zKSA9PiByZXF1ZXN0KCJQT1NUIiwgdXNlclBhdGgobmFtZSwgImxvY2siKSwgbG9ja2Vk"
            "ID8geyBsb2NrZWQsIGVuZF9zZXNzaW9uczogZW5kU2Vzc2lvbnMgfSA6IHsgbG9ja2VkIH0pLAog"
            "IHJlbW92ZTogKG5hbWUsIGtlZXBIb21lKSA9PiByZXF1ZXN0KCJQT1NUIiwgdXNlclBhdGgobmFt"
            "ZSwgImRlbGV0ZSIpLCB7IGtlZXBfaG9tZToga2VlcEhvbWUgfSksCn07Cg=="
        ),
    ),
    '/assets/js/dashboard.js': (
        'text/javascript; charset=utf-8',
        base64.b64decode(
            "Ly8gVGhlIGRhc2hib2FyZDogYSBzeXN0ZW0gY2FyZCwgdGhyZWUgc3RhdCB0aWxlcyAoQ1BVLCBt"
            "ZW1vcnksIHRoZSBmdWxsZXN0IGRpc2spIGFuZCB0aHJlZSBsaXZlCi8vIGxpbmUgY2hhcnRzIG92"
            "ZXIgdGhlIGxhc3QgNSBtaW51dGVzIChDUFUgJSwgbWVtb3J5ICUsIEdQVSAlKS4KLy8gICBtb3Vu"
            "dERhc2hib2FyZChwYWdlLCB7c3lzdGVtLCBzdGF0c30pIC0+IHtkZXN0cm95KCl9Ci8vIHN0YXRz"
            "IGlzIHRoZSBzaGVsbCdzIHN0cmVhbToge2ZyYW1lcywgc3Vic2NyaWJlKGZuKSwgZXJyb3IsIHJl"
            "dHJ5KCl9OyBmbiBnZXRzIHt0eXBlOiAiZnJhbWUiIHwKLy8gImVycm9yIiB8ICJyZWNvdmVyZWQi"
            "fS4gRGF0YSBvbmx5IGV2ZXIgZ29lcyBpbiBhcyB0ZXh0IChMYWRhR2xhc3MubnVtYmVyIGFuZCBj"
            "aGFydCBsYWJlbHMgdXNlCi8vIHRleHRDb250ZW50IHRvbykuIFRoZSBwYWdlIGNhcnJpZXMgZGF0"
            "YS1zYW1wbGVzIChmcmFtZXMgZHJhd24gc28gZmFyKSBmb3IgdGVzdHMgYW5kIHRvb2xpbmcuCmlt"
            "cG9ydCB7IGgsIGljb24sIHN0YXRlLCBieXRlcywgZHVyYXRpb24gfSBmcm9tICIuL2RvbS5qcyI7"
            "CmltcG9ydCB7IG1hY2hpbmUsIHB1bHNlIH0gZnJvbSAiLi9ncmFwaGljcy5qcyI7Cgpjb25zdCBw"
            "Y3QgPSAodXNlZCwgdG90YWwpID0+IChOdW1iZXIuaXNGaW5pdGUodXNlZCkgJiYgTnVtYmVyLmlz"
            "RmluaXRlKHRvdGFsKSAmJiB0b3RhbCA+IDAgPyAodXNlZCAvIHRvdGFsKSAqIDEwMCA6IG51bGwp"
            "Owpjb25zdCBmbXRQY3QgPSAodikgPT4gYCR7TWF0aC5yb3VuZCh2KX0lYDsKY29uc3QgSElHSCA9"
            "IDkwOwovLyAyNC1ob3VyIGNsb2NrIHdoYXRldmVyIHRoZSBsb2NhbGUgKEhIOk1NOlNTKS4KY29u"
            "c3QgdGltZUZtdCA9IG5ldyBJbnRsLkRhdGVUaW1lRm9ybWF0KHVuZGVmaW5lZCwgeyBob3VyOiAi"
            "Mi1kaWdpdCIsIG1pbnV0ZTogIjItZGlnaXQiLCBzZWNvbmQ6ICIyLWRpZ2l0IiwgaG91ckN5Y2xl"
            "OiAiaDIzIiB9KTsKY29uc3QgZm10VGltZSA9IChtcykgPT4gdGltZUZtdC5mb3JtYXQobmV3IERh"
            "dGUobXMpKTsKCmZ1bmN0aW9uIHRpbGUoa2luZCwgbGFiZWwsIGFjY2VudCkgewogIGNvbnN0IHZh"
            "bHVlID0gaCgic3BhbiIsIHsgY2xhc3M6ICJzYS10aWxlLXZhbHVlIiwgdGV4dDogIuKAkyIgfSk7"
            "CiAgY29uc3QgcmluZyA9IGgoImRpdiIsIHsgY2xhc3M6ICJsZy1yaW5nIHNhLXRpbGUtcmluZyIs"
            "IGF0dHJzOiB7ICJhcmlhLWhpZGRlbiI6ICJ0cnVlIiB9IH0sIFtpY29uKGtpbmQpXSk7CiAgY29u"
            "c3Qgc3ViID0gaCgicCIsIHsgY2xhc3M6ICJzYS10aWxlLXN1YiBsZy1tdXRlZCBsZy1zbWFsbCIg"
            "fSwgW2goInNwYW4iLCB7IGNsYXNzOiAibGctc2tlbGV0b24gc2Etc2tlbC1saW5lIiB9KV0pOwog"
            "IGNvbnN0IGJhZGdlID0gaCgic3BhbiIsIHsgY2xhc3M6ICJsZy1zZXZlcml0eSBsZy1zZXZlcml0"
            "eS13YXJuIHNhLXRpbGUtYmFkZ2UiLCBhdHRyczogeyBoaWRkZW46IHRydWUgfSB9LCBbaWNvbigi"
            "YWxlcnQiKSwgIkhpZ2giXSk7CiAgY29uc3Qgcm9vdCA9IGgoInNlY3Rpb24iLCB7IGNsYXNzOiBg"
            "bGctY2FyZCBzYS10aWxlIHNhLW1ldHJpYyBzYS10aWxlLSR7a2luZH1gLCBhdHRyczogeyAiZGF0"
            "YS1hY2NlbnQiOiBhY2NlbnQsICJhcmlhLWxhYmVsIjogbGFiZWwgfSB9LCBbCiAgICByaW5nLAog"
            "ICAgaCgiZGl2IiwgeyBjbGFzczogInNhLXRpbGUtdGV4dCIgfSwgWwogICAgICBoKCJwIiwgeyBj"
            "bGFzczogInNhLXRpbGUtbGFiZWwiIH0sIFtsYWJlbCwgYmFkZ2VdKSwKICAgICAgdmFsdWUsCiAg"
            "ICAgIHN1YiwKICAgIF0pLAogIF0pOwogIGxldCBzaG93biA9IG51bGw7CiAgcmV0dXJuIHsKICAg"
            "IHJvb3QsCiAgICBzZXQodiwgdGV4dCkgewogICAgICBpZiAodiA9PT0gbnVsbCkgewogICAgICAg"
            "IHZhbHVlLnJlcGxhY2VDaGlsZHJlbigi4oCTIik7CiAgICAgICAgdmFsdWUucmVtb3ZlQXR0cmli"
            "dXRlKCJhcmlhLWxhYmVsIik7CiAgICAgICAgdmFsdWUuY2xhc3NMaXN0LnJlbW92ZSgibGctbnVt"
            "YmVyIik7CiAgICAgICAgc2hvd24gPSBudWxsOwogICAgICAgIHJpbmcuc3R5bGUuc2V0UHJvcGVy"
            "dHkoIi0tbGctdmFsdWUiLCAiMCIpOwogICAgICAgIGJhZGdlLmhpZGRlbiA9IHRydWU7CiAgICAg"
            "IH0gZWxzZSB7CiAgICAgICAgY29uc3Qgcm91bmRlZCA9IE1hdGgucm91bmQodik7CiAgICAgICAg"
            "aWYgKHJvdW5kZWQgIT09IHNob3duKSB7CiAgICAgICAgICBMYWRhR2xhc3MubnVtYmVyKHZhbHVl"
            "LCByb3VuZGVkIC8gMTAwLCB7IGZvcm1hdDogeyBzdHlsZTogInBlcmNlbnQiLCBtYXhpbXVtRnJh"
            "Y3Rpb25EaWdpdHM6IDAgfSB9KTsKICAgICAgICAgIHNob3duID0gcm91bmRlZDsKICAgICAgICB9"
            "CiAgICAgICAgcmluZy5zdHlsZS5zZXRQcm9wZXJ0eSgiLS1sZy12YWx1ZSIsIFN0cmluZyhNYXRo"
            "Lm1pbigxMDAsIE1hdGgubWF4KDAsIHYpKSkpOwogICAgICAgIGJhZGdlLmhpZGRlbiA9IHYgPCBI"
            "SUdIOwogICAgICAgIHJvb3QuY2xhc3NMaXN0LnRvZ2dsZSgic2EtdGlsZS1oaWdoIiwgdiA+PSBI"
            "SUdIKTsKICAgICAgfQogICAgICBzdWIudGV4dENvbnRlbnQgPSB0ZXh0OwogICAgfSwKICB9Owp9"
            "CgpmdW5jdGlvbiBjaGFydENhcmQodGl0bGUsIG5vdGUsIGFjY2VudCwgYWNjZW50MikgewogIGNv"
            "bnN0IGVsID0gaCgiZGl2IiwgeyBjbGFzczogInNhLWNoYXJ0IiB9KTsKICBjb25zdCBib2R5ID0g"
            "aCgiZGl2IiwgeyBjbGFzczogInNhLWNoYXJ0LWJvZHkiIH0sIFtoKCJkaXYiLCB7IGNsYXNzOiAi"
            "bGctc2tlbGV0b24gc2Etc2tlbC1jaGFydCIsIGF0dHJzOiB7ICJhcmlhLWhpZGRlbiI6ICJ0cnVl"
            "IiB9IH0pXSk7CiAgY29uc3QgY2FyZCA9IGgoInNlY3Rpb24iLCB7CiAgICBjbGFzczogImxnLWNh"
            "cmQgc2EtY2hhcnQtY2FyZCBzYS1tZXRyaWMiLAogICAgYXR0cnM6IHsgImRhdGEtYWNjZW50Ijog"
            "YWNjZW50LCAiZGF0YS1hY2NlbnQtMiI6IGFjY2VudDIgfHwgbnVsbCwgImFyaWEtbGFiZWxsZWRi"
            "eSI6IGBzYS1oLSR7dGl0bGUudG9Mb3dlckNhc2UoKX1gIH0sCiAgfSwgWwogICAgaCgiaGVhZGVy"
            "IiwgeyBjbGFzczogInNhLWNoYXJ0LWhlYWQiIH0sIFsKICAgICAgaCgiaDIiLCB7IGNsYXNzOiAi"
            "c2EtY2hhcnQtdGl0bGUiLCB0ZXh0OiB0aXRsZSwgYXR0cnM6IHsgaWQ6IGBzYS1oLSR7dGl0bGUu"
            "dG9Mb3dlckNhc2UoKX1gIH0gfSksCiAgICAgIGgoInNwYW4iLCB7IGNsYXNzOiAibGctbXV0ZWQg"
            "bGctc21hbGwiLCB0ZXh0OiBub3RlIH0pLAogICAgXSksCiAgICBib2R5LAogIF0pOwogIHJldHVy"
            "biB7IGNhcmQsIGJvZHksIGVsLCBjaGFydDogbnVsbCB9Owp9CgovLyBUaGUgdHdvIHJlYWNoYWJp"
            "bGl0eSBsaW5lcyBmb3IgdGhlIHN5c3RlbSBjYXJkOiBhbiBpY29uIHBsdXMgd29yZHMsIHNvIG1l"
            "YW5pbmcgbmV2ZXIgcmVzdHMgb24gY29sb3VyLgovLyBgcmVhY2hgIGNvbWVzIGZyb20gL2FwaS9z"
            "eXN0ZW07IGFuIG9sZGVyIHNlcnZlciBzZW5kcyBub25lLCBhbmQgdGhlbiBubyBsaW5lIGlzIHNo"
            "b3duLgpjb25zdCBJTlRFUk5FVCA9IHsKICBibG9ja2VkOiBbImdvb2QiLCAic2hpZWxkLWNoZWNr"
            "IiwgIkJsb2NrZWQgYnkgeW91ciBzZXR0aW5ncyJdLAogIGV4cG9zZWQ6IFsid2FybiIsICJhbGVy"
            "dCIsICJSZWFjaGFibGU6IHRoaXMgY29tcHV0ZXIgaGFzIGEgcHVibGljIGFkZHJlc3MiXSwKICBw"
            "b3J0X2ZvcndhcmRfb25seTogWyJuZXV0cmFsIiwgImluZm8iLCAiT25seSB0aHJvdWdoIGEgcG9y"
            "dCBmb3J3YXJkIG9uIHlvdXIgcm91dGVyIl0sCn07CmZ1bmN0aW9uIHJlYWNoTGluZSh0b25lLCBp"
            "Y29uTmFtZSwgdGV4dCkgewogIHJldHVybiBoKCJkZCIsIHt9LCBbaCgic3BhbiIsIHsgY2xhc3M6"
            "IGBzYS1yZWFjaCBzYS1yZWFjaC0ke3RvbmV9YCB9LCBbaWNvbihpY29uTmFtZSksIGgoInNwYW4i"
            "LCB7IHRleHQgfSldKV0pOwp9CmZ1bmN0aW9uIHJlYWNoYWJpbGl0eVJvd3MocmVhY2gpIHsKICBp"
            "ZiAoIXJlYWNoIHx8IHR5cGVvZiByZWFjaCAhPT0gIm9iamVjdCIpIHJldHVybiBbXTsKICBjb25z"
            "dCByb3dzID0gW107CiAgY29uc3QgbGFuID0gcmVhY2gubGFuOwogIGlmIChsYW4gJiYgdHlwZW9m"
            "IGxhbi5yZWFjaGFibGUgPT09ICJib29sZWFuIikgewogICAgcm93cy5wdXNoKGgoImR0IiwgeyB0"
            "ZXh0OiAiTG9jYWwgbmV0d29yayIgfSkpOwogICAgaWYgKCFsYW4ucmVhY2hhYmxlKSByb3dzLnB1"
            "c2gocmVhY2hMaW5lKCJuZXV0cmFsIiwgImxvY2siLCAiTm90IHJlYWNoYWJsZSBmcm9tIG90aGVy"
            "IGRldmljZXMiKSk7CiAgICBlbHNlIGlmICh0eXBlb2YgbGFuLnVybCA9PT0gInN0cmluZyIgJiYg"
            "bGFuLnVybCkgcm93cy5wdXNoKHJlYWNoTGluZSgiZ29vZCIsICJjaGVjay1jaXJjbGUiLCBgUmVh"
            "Y2hhYmxlIGF0ICR7bGFuLnVybH1gKSk7CiAgICBlbHNlIHJvd3MucHVzaChyZWFjaExpbmUoImdv"
            "b2QiLCAiY2hlY2stY2lyY2xlIiwgIlJlYWNoYWJsZSBvbiB5b3VyIG5ldHdvcmsiKSk7CiAgfQog"
            "IGNvbnN0IG5ldCA9IE9iamVjdC5oYXNPd24oSU5URVJORVQsIHJlYWNoLmludGVybmV0KSA/IElO"
            "VEVSTkVUW3JlYWNoLmludGVybmV0XSA6IG51bGw7CiAgaWYgKG5ldCkgcm93cy5wdXNoKGgoImR0"
            "IiwgeyB0ZXh0OiAiSW50ZXJuZXQiIH0pLCByZWFjaExpbmUoLi4ubmV0KSk7CiAgcmV0dXJuIHJv"
            "d3M7Cn0KCmV4cG9ydCBmdW5jdGlvbiBtb3VudERhc2hib2FyZChwYWdlLCB7IHN5c3RlbSwgc3Rh"
            "dHMgfSkgewogIGNvbnN0IG1vdW50ZWRBdCA9IHBlcmZvcm1hbmNlLm5vdygpOwogIHBhZ2UuY2xh"
            "c3NMaXN0LmFkZCgic2EtZGFzaGJvYXJkIik7CiAgcGFnZS5zZXRBdHRyaWJ1dGUoImRhdGEtc2Ft"
            "cGxlcyIsICIwIik7CgogIC8vIC0tLS0gaGVhZGVyIC0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLQog"
            "IGNvbnN0IHVwZGF0ZWQgPSBoKCJzcGFuIiwgeyBjbGFzczogInNhLWxpdmUtdGV4dCIsIHRleHQ6"
            "ICJDb25uZWN0aW5n4oCmIiB9KTsKICBjb25zdCBoZWFkID0gaCgiaGVhZGVyIiwgeyBjbGFzczog"
            "InNhLXBhZ2UtaGVhZCIgfSwgWwogICAgaCgiaDEiLCB7IGNsYXNzOiAic2EtcGFnZS10aXRsZSIs"
            "IHRleHQ6ICJEYXNoYm9hcmQiIH0pLAogICAgaCgicCIsIHsgY2xhc3M6ICJzYS1saXZlIGxnLW11"
            "dGVkIiB9LCBbaCgic3BhbiIsIHsgY2xhc3M6ICJzYS1saXZlLWRvdCIsIGF0dHJzOiB7ICJhcmlh"
            "LWhpZGRlbiI6ICJ0cnVlIiB9IH0pLCB1cGRhdGVkXSksCiAgXSk7CgogIC8vIC0tLS0gc3lzdGVt"
            "IGNhcmQgLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLQogIGNvbnN0IGFydCA9IG1hY2hpbmUoKTsKICBjb25z"
            "dCB1cHRpbWUgPSBoKCJkZCIsIHsgdGV4dDogZHVyYXRpb24oc3lzdGVtLnVwdGltZV9zKSB9KTsK"
            "ICBjb25zdCBpcHMgPSBBcnJheS5pc0FycmF5KHN5c3RlbS5pcHMpICYmIHN5c3RlbS5pcHMubGVu"
            "Z3RoCiAgICA/IGgoImRkIiwgeyBjbGFzczogInNhLWlwcyIgfSwgc3lzdGVtLmlwcy5tYXAoKGlw"
            "KSA9PiBoKCJzcGFuIiwgeyBjbGFzczogImxnLXRhZyBsZy1tb25vIiwgdGV4dDogU3RyaW5nKGlw"
            "KSB9KSkpCiAgICA6IGgoImRkIiwgeyBjbGFzczogImxnLW11dGVkIiwgdGV4dDogIk5vbmUgZm91"
            "bmQiIH0pOwogIGNvbnN0IHJlYWNoUm93cyA9IHJlYWNoYWJpbGl0eVJvd3Moc3lzdGVtLnJlYWNo"
            "KTsKICBjb25zdCBvc1RleHQgPSBbc3lzdGVtLm9zLCBzeXN0ZW0ub3NfdmVyc2lvbl0uZmlsdGVy"
            "KEJvb2xlYW4pLmpvaW4oIiAiKTsKICBjb25zdCBzeXN0ZW1DYXJkID0gaCgic2VjdGlvbiIsIHsg"
            "Y2xhc3M6ICJsZy1jYXJkIHNhLXN5c3RlbSIsIGF0dHJzOiB7ICJhcmlhLWxhYmVsbGVkYnkiOiAi"
            "c2EtaC1zeXN0ZW0iIH0gfSwgWwogICAgaCgiZGl2IiwgeyBjbGFzczogInNhLXN5c3RlbS1hcnQi"
            "IH0sIFthcnRdKSwKICAgIGgoImRpdiIsIHsgY2xhc3M6ICJzYS1zeXN0ZW0tdGV4dCIgfSwgWwog"
            "ICAgICBoKCJoMiIsIHsgY2xhc3M6ICJzYS1zeXN0ZW0taG9zdCIsIHRleHQ6IHN5c3RlbS5ob3N0"
            "bmFtZSwgYXR0cnM6IHsgaWQ6ICJzYS1oLXN5c3RlbSIgfSB9KSwKICAgICAgaCgiZGwiLCB7IGNs"
            "YXNzOiAibGcta3Ygc2Etc3lzdGVtLWt2IiB9LCBbCiAgICAgICAgaCgiZHQiLCB7IHRleHQ6ICJI"
            "b3N0bmFtZSIgfSksIGgoImRkIiwgeyBjbGFzczogImxnLW1vbm8iLCB0ZXh0OiBzeXN0ZW0uaG9z"
            "dG5hbWUgfSksCiAgICAgICAgaCgiZHQiLCB7IHRleHQ6ICJPcGVyYXRpbmcgc3lzdGVtIiB9KSwg"
            "aCgiZGQiLCB7IHRleHQ6IG9zVGV4dCB8fCAiVW5rbm93biIgfSksCiAgICAgICAgaCgiZHQiLCB7"
            "IHRleHQ6ICJVcHRpbWUiIH0pLCB1cHRpbWUsCiAgICAgICAgaCgiZHQiLCB7IHRleHQ6ICJJUCBh"
            "ZGRyZXNzZXMiIH0pLCBpcHMsCiAgICAgICAgLi4ucmVhY2hSb3dzLAogICAgICBdKSwKICAgIF0p"
            "LAogIF0pOwoKICAvLyAtLS0tIHRpbGVzIGFuZCBjaGFydHMgLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0KICBjb25z"
            "dCB0aWxlcyA9IHsKICAgIGNwdTogdGlsZSgiY3B1IiwgIkNQVSIsICJmam9yZCIpLAogICAgbWVt"
            "OiB0aWxlKCJtZW1vcnkiLCAiTWVtb3J5IiwgImF1cm9yYS12aW9sZXQiKSwKICAgIGRpc2s6IHRp"
            "bGUoImRpc2siLCAiRnVsbGVzdCBkaXNrIiwgImJpcmNoLWdvbGQiKSwKICB9OwogIGNvbnN0IGNo"
            "YXJ0cyA9IHsKICAgIGNwdTogY2hhcnRDYXJkKCJDUFUiLCAiJSBidXN5LCBsYXN0IDUgbWludXRl"
            "cyIsICJmam9yZCIpLAogICAgbWVtOiBjaGFydENhcmQoIk1lbW9yeSIsICIlIHVzZWQsIGxhc3Qg"
            "NSBtaW51dGVzIiwgImF1cm9yYS12aW9sZXQiKSwKICAgIGdwdTogY2hhcnRDYXJkKCJHUFUiLCAi"
            "JSBidXN5LCBsYXN0IDUgbWludXRlcyIsICJhcmN0aWMtdGVhbCIpLAogIH07CiAgY29uc3QgdGls"
            "ZXNHcmlkID0gaCgiZGl2IiwgeyBjbGFzczogInNhLXRpbGVzIiB9LCBbdGlsZXMuY3B1LnJvb3Qs"
            "IHRpbGVzLm1lbS5yb290LCB0aWxlcy5kaXNrLnJvb3RdKTsKICBjb25zdCBjaGFydHNHcmlkID0g"
            "aCgiZGl2IiwgeyBjbGFzczogInNhLWNoYXJ0cyIgfSwgW2NoYXJ0cy5jcHUuY2FyZCwgY2hhcnRz"
            "Lm1lbS5jYXJkLCBjaGFydHMuZ3B1LmNhcmRdKTsKICBjb25zdCBjaGFydHNIb3N0ID0gaCgiZGl2"
            "IiwgeyBjbGFzczogInNhLWNoYXJ0cy1ob3N0IiB9LCBbY2hhcnRzR3JpZF0pOwogIHBhZ2UuYXBw"
            "ZW5kKGhlYWQsIGgoImRpdiIsIHsgY2xhc3M6ICJzYS10b3AiIH0sIFtzeXN0ZW1DYXJkLCB0aWxl"
            "c0dyaWRdKSwgY2hhcnRzSG9zdCk7CgogIC8vIC0tLS0gZHJhd2luZyAtLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLQogIGZ1bmN0aW9uIGVuc3VyZUNoYXJ0KGMsIG9wdHMpIHsKICAgIGlmIChjLmNoYXJ0"
            "KSByZXR1cm47CiAgICBjLmJvZHkucmVwbGFjZUNoaWxkcmVuKGMuZWwpOwogICAgYy5jaGFydCA9"
            "IExhZGFHbGFzcy5jaGFydC5saW5lKGMuZWwsIG9wdHMpOwogIH0KCiAgLy8gVGhlIEdQVSBjYXJk"
            "IGhvbGRzIGFuIGVtcHR5IHN0YXRlIHVudGlsIGEgZnJhbWUgY2FycmllcyBhIHJlYWRpbmcgKG51"
            "bGwgPSBjYW4ndCBiZSByZWFkKS4KICBmdW5jdGlvbiBzZXRHcHVFbXB0eShjLCBlbXB0eSkgewog"
            "ICAgaWYgKGVtcHR5ICYmICFjLmVtcHR5U3RhdGUpIHsKICAgICAgaWYgKGMuY2hhcnQpIGMuY2hh"
            "cnQuZGVzdHJveSgpOwogICAgICBjLmNoYXJ0ID0gbnVsbDsKICAgICAgYy5lbXB0eVN0YXRlID0g"
            "c3RhdGUoewogICAgICAgIGtpbmQ6ICJlbXB0eSIsIGljb25OYW1lOiAiZ3B1IiwgdGl0bGU6ICJH"
            "UFUgdXNhZ2UgaXNuJ3QgYXZhaWxhYmxlIG9uIHRoaXMgbWFjaGluZSIsCiAgICAgICAgdGV4dDog"
            "IlRoZXJlIGlzIG5vIGdyYXBoaWNzIHByb2Nlc3NvciBTaW1wbGVBZG1pbiBjYW4gcmVhZCwgb3Ig"
            "cmVhZGluZyBpdCBuZWVkcyBhZG1pbmlzdHJhdG9yIHJpZ2h0cy4iLAogICAgICB9KTsKICAgICAg"
            "Yy5ib2R5LnJlcGxhY2VDaGlsZHJlbihjLmVtcHR5U3RhdGUpOwogICAgfSBlbHNlIGlmICghZW1w"
            "dHkgJiYgYy5lbXB0eVN0YXRlKSB7CiAgICAgIGMuZW1wdHlTdGF0ZSA9IG51bGw7CiAgICB9CiAg"
            "fQoKICBmdW5jdGlvbiBkcmF3KCkgewogICAgY29uc3QgZnJhbWVzID0gc3RhdHMuZnJhbWVzOwog"
            "ICAgcGFnZS5zZXRBdHRyaWJ1dGUoImRhdGEtc2FtcGxlcyIsIFN0cmluZyhmcmFtZXMubGVuZ3Ro"
            "KSk7CiAgICBpZiAoIWZyYW1lcy5sZW5ndGgpIHJldHVybjsKICAgIGNvbnN0IGxhc3QgPSBmcmFt"
            "ZXNbZnJhbWVzLmxlbmd0aCAtIDFdOwogICAgY29uc3QgdCA9IChmKSA9PiAoTnVtYmVyKGYudHMp"
            "IHx8IDApICogMTAwMDsKCiAgICAvLyB0aWxlcwogICAgY29uc3QgY3B1Tm93ID0gTnVtYmVyLmlz"
            "RmluaXRlKGxhc3QuY3B1X3BjdCkgPyBsYXN0LmNwdV9wY3QgOiBudWxsOwogICAgY29uc3QgY3B1"
            "VmFscyA9IGZyYW1lcy5tYXAoKGYpID0+IGYuY3B1X3BjdCkuZmlsdGVyKE51bWJlci5pc0Zpbml0"
            "ZSk7CiAgICBjb25zdCBhdmcgPSBjcHVWYWxzLmxlbmd0aCA/IGNwdVZhbHMucmVkdWNlKChhLCBi"
            "KSA9PiBhICsgYiwgMCkgLyBjcHVWYWxzLmxlbmd0aCA6IG51bGw7CiAgICBjb25zdCBzcGFuID0g"
            "TWF0aC5tYXgoMCwgKE51bWJlcihsYXN0LnRzKSB8fCAwKSAtIChOdW1iZXIoZnJhbWVzWzBdLnRz"
            "KSB8fCAwKSk7CiAgICBjb25zdCBvdmVyID0gc3BhbiA8IDkwID8gYCR7TWF0aC5tYXgoMiwgTWF0"
            "aC5yb3VuZChzcGFuIC8gMikgKiAyKX0gc2Vjb25kc2AgOiBgJHtNYXRoLnJvdW5kKHNwYW4gLyA2"
            "MCl9IG1pbnV0ZXNgOwogICAgdGlsZXMuY3B1LnNldChjcHVOb3csIGF2ZyA9PT0gbnVsbCB8fCBm"
            "cmFtZXMubGVuZ3RoIDwgMiA/ICJBdmVyYWdlIGFwcGVhcnMgYWZ0ZXIgYSBmZXcgc2Vjb25kcyIg"
            "OiBgQXZlcmFnZSAke2ZtdFBjdChhdmcpfSBvdmVyIHRoZSBsYXN0ICR7b3Zlcn1gKTsKICAgIGNv"
            "bnN0IG1lbSA9IGxhc3QubWVtIHx8IHt9OwogICAgdGlsZXMubWVtLnNldChwY3QobWVtLnVzZWQs"
            "IG1lbS50b3RhbCksIGAke2J5dGVzKG1lbS51c2VkKX0gb2YgJHtieXRlcyhtZW0udG90YWwpfWAp"
            "OwogICAgY29uc3QgZGlza3MgPSBBcnJheS5pc0FycmF5KGxhc3QuZGlza3MpID8gbGFzdC5kaXNr"
            "cyA6IFtdOwogICAgbGV0IGZ1bGxlc3QgPSBudWxsOwogICAgZm9yIChjb25zdCBkIG9mIGRpc2tz"
            "KSB7CiAgICAgIGNvbnN0IHAgPSBwY3QoZC51c2VkLCBkLnRvdGFsKTsKICAgICAgaWYgKHAgIT09"
            "IG51bGwgJiYgKCFmdWxsZXN0IHx8IHAgPiBmdWxsZXN0LnApKSBmdWxsZXN0ID0geyBkLCBwIH07"
            "CiAgICB9CiAgICB0aWxlcy5kaXNrLnNldChmdWxsZXN0ID8gZnVsbGVzdC5wIDogbnVsbCwgZnVs"
            "bGVzdCA/IGAke2J5dGVzKGZ1bGxlc3QuZC51c2VkKX0gb2YgJHtieXRlcyhmdWxsZXN0LmQudG90"
            "YWwpfSBvbiAke2Z1bGxlc3QuZC5tb3VudH1gIDogIk5vIGRpc2tzIGZvdW5kIik7CgogICAgLy8g"
            "Y2hhcnRzCiAgICBjb25zdCB5ID0geyBmb3JtYXQ6IGZtdFBjdCwgbWluOiAwLCBtYXg6IDEwMCB9"
            "OyAgLy8gZXZlcnkgZ3JhcGggaXMgYSBwZXJjZW50YWdlOiBhIGZpeGVkIDDigJMxMDAgYXhpcwog"
            "ICAgY29uc3QgeCA9IHsgdHlwZTogInRpbWUiLCBmb3JtYXQ6IGZtdFRpbWUgfTsKICAgIGVuc3Vy"
            "ZUNoYXJ0KGNoYXJ0cy5jcHUsIHsgbGFiZWw6ICJDUFUgYnVzeSwgcGVyY2VudCIsIGFyZWE6IHRy"
            "dWUsIHgsIHksIHNlcmllczogW10gfSk7CiAgICBlbnN1cmVDaGFydChjaGFydHMubWVtLCB7IGxh"
            "YmVsOiAiTWVtb3J5IHVzZWQsIHBlcmNlbnQiLCBhcmVhOiB0cnVlLCB4LCB5LCBzZXJpZXM6IFtd"
            "IH0pOwogICAgY2hhcnRzLmNwdS5jaGFydC51cGRhdGUoeyBzZXJpZXM6IFt7IG5hbWU6ICJDUFUi"
            "LCBwb2ludHM6IGZyYW1lcy5tYXAoKGYpID0+IFt0KGYpLCBmLmNwdV9wY3RdKSB9XSB9KTsKICAg"
            "IGNoYXJ0cy5tZW0uY2hhcnQudXBkYXRlKHsgc2VyaWVzOiBbeyBuYW1lOiAiTWVtb3J5IiwgcG9p"
            "bnRzOiBmcmFtZXMubWFwKChmKSA9PiBbdChmKSwgcGN0KGYubWVtICYmIGYubWVtLnVzZWQsIGYu"
            "bWVtICYmIGYubWVtLnRvdGFsKV0pIH1dIH0pOwoKICAgIC8vIEEgZnJhbWUgdGhhdCBjb3VsZG4n"
            "dCByZWFkIHRoZSBHUFUgKG51bGwpIGlzIGEgZ2FwIGluIHRoZSBsaW5lLCBub3QgYSB6ZXJvLgog"
            "ICAgY29uc3QgZ3B1ID0gKGYpID0+IChOdW1iZXIuaXNGaW5pdGUoZi5ncHVfcGN0KSA/IGYuZ3B1"
            "X3BjdCA6IG51bGwpOwogICAgY29uc3QgYW55R3B1ID0gZnJhbWVzLnNvbWUoKGYpID0+IGdwdShm"
            "KSAhPT0gbnVsbCk7CiAgICBzZXRHcHVFbXB0eShjaGFydHMuZ3B1LCAhYW55R3B1KTsKICAgIGlm"
            "IChhbnlHcHUpIHsKICAgICAgZW5zdXJlQ2hhcnQoY2hhcnRzLmdwdSwgeyBsYWJlbDogIkdQVSBi"
            "dXN5LCBwZXJjZW50IiwgYXJlYTogdHJ1ZSwgeCwgeSwgc2VyaWVzOiBbXSB9KTsKICAgICAgY2hh"
            "cnRzLmdwdS5jaGFydC51cGRhdGUoeyBzZXJpZXM6IFt7IG5hbWU6ICJHUFUiLCBwb2ludHM6IGZy"
            "YW1lcy5tYXAoKGYpID0+IFt0KGYpLCBncHUoZildKSB9XSB9KTsKICAgIH0KCiAgICB1cHRpbWUu"
            "dGV4dENvbnRlbnQgPSBkdXJhdGlvbihzeXN0ZW0udXB0aW1lX3MgKyAocGVyZm9ybWFuY2Uubm93"
            "KCkgLSBtb3VudGVkQXQpIC8gMTAwMCk7CiAgICB1cGRhdGVkLnRleHRDb250ZW50ID0gYExpdmUs"
            "IHVwZGF0ZWQgJHtmbXRUaW1lKHQobGFzdCkpfWA7CiAgfQoKICBmdW5jdGlvbiBzaG93RXJyb3Io"
            "KSB7CiAgICBjb25zdCByZXRyeSA9IGgoImJ1dHRvbiIsIHsgY2xhc3M6ICJsZy1idG4iLCB0ZXh0"
            "OiAiVHJ5IGFnYWluIiwgYXR0cnM6IHsgdHlwZTogImJ1dHRvbiIgfSB9KTsKICAgIHJldHJ5LmFk"
            "ZEV2ZW50TGlzdGVuZXIoImNsaWNrIiwgKCkgPT4gewogICAgICBjaGFydHNIb3N0LnJlcGxhY2VD"
            "aGlsZHJlbihjaGFydHNHcmlkKTsKICAgICAgdXBkYXRlZC50ZXh0Q29udGVudCA9ICJDb25uZWN0"
            "aW5n4oCmIjsKICAgICAgc3RhdHMucmV0cnkoKTsKICAgIH0pOwogICAgdXBkYXRlZC50ZXh0Q29u"
            "dGVudCA9ICJOb3QgdXBkYXRpbmciOwogICAgY2hhcnRzSG9zdC5yZXBsYWNlQ2hpbGRyZW4oaCgi"
            "c2VjdGlvbiIsIHsgY2xhc3M6ICJsZy1jYXJkIHNhLWNoYXJ0cy1lcnJvciIgfSwgWwogICAgICBz"
            "dGF0ZSh7CiAgICAgICAga2luZDogImVycm9yIiwKICAgICAgICB0aXRsZTogIkxpdmUgc3RhdHMg"
            "c3RvcHBlZCIsCiAgICAgICAgdGV4dDogIlRoZSBjb25uZWN0aW9uIHRvIFNpbXBsZUFkbWluIGRy"
            "b3BwZWQsIGJ1dCBpdCdzIHN0aWxsIHJ1bm5pbmcuIFRyeSBhZ2FpbiB0byByZWNvbm5lY3QuIiwK"
            "ICAgICAgICBhY3Rpb25zOiBbcmV0cnldLAogICAgICB9KSwKICAgIF0pKTsKICB9CgogIGNvbnN0"
            "IHVuc3Vic2NyaWJlID0gc3RhdHMuc3Vic2NyaWJlKChldmVudCkgPT4gewogICAgaWYgKGV2ZW50"
            "LnR5cGUgPT09ICJmcmFtZSIpIHsKICAgICAgZHJhdygpOwogICAgICBwdWxzZShhcnQpOwogICAg"
            "fSBlbHNlIGlmIChldmVudC50eXBlID09PSAiZXJyb3IiKSB7CiAgICAgIHNob3dFcnJvcigpOwog"
            "ICAgfSBlbHNlIGlmIChldmVudC50eXBlID09PSAicmVjb3ZlcmVkIikgewogICAgICBjaGFydHNI"
            "b3N0LnJlcGxhY2VDaGlsZHJlbihjaGFydHNHcmlkKTsKICAgIH0KICB9KTsKICBpZiAoc3RhdHMu"
            "ZXJyb3IpIHNob3dFcnJvcigpOwogIGVsc2UgZHJhdygpOwoKICByZXR1cm4gewogICAgZGVzdHJv"
            "eSgpIHsKICAgICAgdW5zdWJzY3JpYmUoKTsKICAgICAgZm9yIChjb25zdCBjIG9mIE9iamVjdC52"
            "YWx1ZXMoY2hhcnRzKSkgaWYgKGMuY2hhcnQpIGMuY2hhcnQuZGVzdHJveSgpOwogICAgfSwKICB9"
            "Owp9Cg=="
        ),
    ),
    '/assets/js/dom.js': (
        'text/javascript; charset=utf-8',
        base64.b64decode(
            "Ly8gU21hbGwgRE9NIGhlbHBlcnMuIFRleHQgb25seSBldmVyIGdvZXMgaW4gYXMgdGV4dENvbnRl"
            "bnQ7IGF0dHJpYnV0ZXMgd2l0aCBzZXRBdHRyaWJ1dGUgKGlubGluZQovLyBldmVudCBoYW5kbGVy"
            "cyBhcmUgcmVmdXNlZCksIHNvIHNlcnZlciBkYXRhIGNhbiBuZXZlciBiZWNvbWUgbWFya3VwIG9y"
            "IHNjcmlwdC4KCmNvbnN0IFNWR19OUyA9ICJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI7Cgpm"
            "dW5jdGlvbiBhcHBseShub2RlLCBvcHRzLCBjaGlsZHJlbikgewogIGNvbnN0IG8gPSBvcHRzIHx8"
            "IHt9OwogIGlmIChvLmNsYXNzKSBub2RlLnNldEF0dHJpYnV0ZSgiY2xhc3MiLCBvLmNsYXNzKTsK"
            "ICBpZiAoby50ZXh0ICE9PSB1bmRlZmluZWQgJiYgby50ZXh0ICE9PSBudWxsKSBub2RlLnRleHRD"
            "b250ZW50ID0gU3RyaW5nKG8udGV4dCk7CiAgZm9yIChjb25zdCBbaywgdl0gb2YgT2JqZWN0LmVu"
            "dHJpZXMoby5hdHRycyB8fCB7fSkpIHsKICAgIGlmICgvXm9uL2kudGVzdChrKSkgdGhyb3cgbmV3"
            "IEVycm9yKGByZWZ1c2luZyBpbmxpbmUgaGFuZGxlciBhdHRyaWJ1dGUgJHtrfWApOwogICAgaWYg"
            "KHYgPT09IGZhbHNlIHx8IHYgPT09IG51bGwgfHwgdiA9PT0gdW5kZWZpbmVkKSBjb250aW51ZTsK"
            "ICAgIG5vZGUuc2V0QXR0cmlidXRlKGssIHYgPT09IHRydWUgPyAiIiA6IFN0cmluZyh2KSk7CiAg"
            "fQogIGZvciAoY29uc3QgW3R5cGUsIGZuXSBvZiBPYmplY3QuZW50cmllcyhvLm9uIHx8IHt9KSkg"
            "bm9kZS5hZGRFdmVudExpc3RlbmVyKHR5cGUsIGZuKTsKICBmb3IgKGNvbnN0IGMgb2YgY2hpbGRy"
            "ZW4gfHwgW10pIHsKICAgIGlmIChjID09PSBudWxsIHx8IGMgPT09IHVuZGVmaW5lZCB8fCBjID09"
            "PSBmYWxzZSkgY29udGludWU7CiAgICBub2RlLmFwcGVuZCh0eXBlb2YgYyA9PT0gInN0cmluZyIg"
            "fHwgdHlwZW9mIGMgPT09ICJudW1iZXIiID8gZG9jdW1lbnQuY3JlYXRlVGV4dE5vZGUoU3RyaW5n"
            "KGMpKSA6IGMpOwogIH0KICByZXR1cm4gbm9kZTsKfQoKLy8gaCgiZGl2Iiwge2NsYXNzLCB0ZXh0"
            "LCBhdHRycywgb259LCBbY2hpbGRyZW5dKSAtPiBIVE1MRWxlbWVudApleHBvcnQgZnVuY3Rpb24g"
            "aCh0YWcsIG9wdHMsIGNoaWxkcmVuKSB7CiAgcmV0dXJuIGFwcGx5KGRvY3VtZW50LmNyZWF0ZUVs"
            "ZW1lbnQodGFnKSwgb3B0cywgY2hpbGRyZW4pOwp9CgovLyBzKCJwYXRoIiwge2F0dHJzfSwgW2No"
            "aWxkcmVuXSkgLT4gU1ZHRWxlbWVudApleHBvcnQgZnVuY3Rpb24gcyh0YWcsIG9wdHMsIGNoaWxk"
            "cmVuKSB7CiAgcmV0dXJuIGFwcGx5KGRvY3VtZW50LmNyZWF0ZUVsZW1lbnROUyhTVkdfTlMsIHRh"
            "ZyksIG9wdHMsIGNoaWxkcmVuKTsKfQoKLy8gaWNvbigiY3B1IikgLT4gYSBkZWNvcmF0aXZlIGlj"
            "b24gZHJhd24gYnkgQ1NTIChhIG1hc2sgb3ZlciBjdXJyZW50Q29sb3I7IHNlZSBhcHAuY3NzIC5z"
            "YS1pLSopLgpleHBvcnQgZnVuY3Rpb24gaWNvbihuYW1lLCBleHRyYSkgewogIHJldHVybiBoKCJz"
            "cGFuIiwgeyBjbGFzczogYHNhLWkgc2EtaS0ke25hbWV9JHtleHRyYSA/IGAgJHtleHRyYX1gIDog"
            "IiJ9YCwgYXR0cnM6IHsgImFyaWEtaGlkZGVuIjogInRydWUiIH0gfSk7Cn0KCmV4cG9ydCBjb25z"
            "dCByZWR1Y2VkTW90aW9uID0gKCkgPT4gbWF0Y2hNZWRpYSgiKHByZWZlcnMtcmVkdWNlZC1tb3Rp"
            "b246IHJlZHVjZSkiKS5tYXRjaGVzOwoKLy8gc3RhdGUoe2tpbmQsIHRpdGxlLCB0ZXh0LCBhY3Rp"
            "b24sIGljb259KSAtPiBhIEzDpWRhIEdsYXNzIC5sZy1zdGF0ZSBibG9jayAoZW1wdHksIGxvYWRp"
            "bmcsIGVycm9yKS4KZXhwb3J0IGZ1bmN0aW9uIHN0YXRlKHsga2luZCwgdGl0bGUsIHRleHQsIGFj"
            "dGlvbnMsIGljb25OYW1lIH0pIHsKICBjb25zdCByb2xlcyA9IHsgbG9hZGluZzogInN0YXR1cyIs"
            "IGVycm9yOiAiYWxlcnQiIH07CiAgY29uc3QgaWNvbk5vZGUgPSBraW5kID09PSAibG9hZGluZyIK"
            "ICAgID8gaCgic3BhbiIsIHsgY2xhc3M6ICJsZy1zcGlubmVyIiwgYXR0cnM6IHsgImFyaWEtaGlk"
            "ZGVuIjogInRydWUiIH0gfSkKICAgIDogaWNvbihpY29uTmFtZSB8fCAoa2luZCA9PT0gImVycm9y"
            "IiA/ICJhbGVydCIgOiAiYm94IiksICJzYS1pLWwiKTsKICByZXR1cm4gaCgiZGl2IiwgewogICAg"
            "Y2xhc3M6IGBsZy1zdGF0ZSBsZy1zdGF0ZS0ke2tpbmR9YCwKICAgIGF0dHJzOiB7IHJvbGU6IHJv"
            "bGVzW2tpbmRdIHx8IG51bGwsICJhcmlhLWxpdmUiOiBraW5kID09PSAibG9hZGluZyIgPyAicG9s"
            "aXRlIiA6IG51bGwgfSwKICB9LCBbCiAgICBoKCJzcGFuIiwgeyBjbGFzczogImxnLXN0YXRlLWlj"
            "b24iIH0sIFtpY29uTm9kZV0pLAogICAgaCgicCIsIHsgY2xhc3M6ICJsZy1zdGF0ZS10aXRsZSIs"
            "IHRleHQ6IHRpdGxlIH0pLAogICAgdGV4dCA/IGgoInAiLCB7IGNsYXNzOiAibGctc3RhdGUtdGV4"
            "dCIsIHRleHQgfSkgOiBudWxsLAogICAgYWN0aW9ucyAmJiBhY3Rpb25zLmxlbmd0aCA/IGgoImRp"
            "diIsIHsgY2xhc3M6ICJsZy1zdGF0ZS1hY3Rpb25zIiB9LCBhY3Rpb25zKSA6IG51bGwsCiAgXSk7"
            "Cn0KCi8vIEZvcm1hdHRpbmcgc2hhcmVkIGJ5IHRoZSBzY3JlZW5zLgpjb25zdCBVTklUUyA9IFsi"
            "QiIsICJLQiIsICJNQiIsICJHQiIsICJUQiIsICJQQiJdOwpleHBvcnQgZnVuY3Rpb24gYnl0ZXMo"
            "bikgewogIGlmICghTnVtYmVyLmlzRmluaXRlKG4pIHx8IG4gPCAwKSByZXR1cm4gIuKAkyI7CiAg"
            "bGV0IGkgPSAwOwogIGxldCB2ID0gbjsKICB3aGlsZSAodiA+PSAxMDAwICYmIGkgPCBVTklUUy5s"
            "ZW5ndGggLSAxKSB7CiAgICB2IC89IDEwMDA7CiAgICBpICs9IDE7CiAgfQogIHJldHVybiBgJHt2"
            "ID49IDEwMCB8fCBpID09PSAwID8gTWF0aC5yb3VuZCh2KSA6IHYudG9GaXhlZCgxKX0gJHtVTklU"
            "U1tpXX1gOwp9CgpleHBvcnQgZnVuY3Rpb24gZHVyYXRpb24oc2Vjb25kcykgewogIGlmICghTnVt"
            "YmVyLmlzRmluaXRlKHNlY29uZHMpIHx8IHNlY29uZHMgPCAwKSByZXR1cm4gIuKAkyI7CiAgY29u"
            "c3QgZCA9IE1hdGguZmxvb3Ioc2Vjb25kcyAvIDg2NDAwKTsKICBjb25zdCBocnMgPSBNYXRoLmZs"
            "b29yKChzZWNvbmRzICUgODY0MDApIC8gMzYwMCk7CiAgY29uc3QgbWluID0gTWF0aC5mbG9vcigo"
            "c2Vjb25kcyAlIDM2MDApIC8gNjApOwogIGNvbnN0IHBsdXJhbCA9IChuLCB3KSA9PiBgJHtufSAk"
            "e3d9JHtuID09PSAxID8gIiIgOiAicyJ9YDsKICBpZiAoZCA+IDApIHJldHVybiBgJHtwbHVyYWwo"
            "ZCwgImRheSIpfSwgJHtwbHVyYWwoaHJzLCAiaG91ciIpfWA7CiAgaWYgKGhycyA+IDApIHJldHVy"
            "biBgJHtwbHVyYWwoaHJzLCAiaG91ciIpfSwgJHtwbHVyYWwobWluLCAibWludXRlIil9YDsKICBy"
            "ZXR1cm4gcGx1cmFsKE1hdGgubWF4KG1pbiwgMCksICJtaW51dGUiKTsKfQoKZXhwb3J0IGZ1bmN0"
            "aW9uIGNsb2NrKHNlY29uZHMpIHsKICBjb25zdCB0ID0gTWF0aC5tYXgoMCwgTWF0aC5jZWlsKHNl"
            "Y29uZHMpKTsKICByZXR1cm4gYCR7TWF0aC5mbG9vcih0IC8gNjApfToke1N0cmluZyh0ICUgNjAp"
            "LnBhZFN0YXJ0KDIsICIwIil9YDsKfQo="
        ),
    ),
    '/assets/js/editor.js': (
        'text/javascript; charset=utf-8',
        base64.b64decode(
            "Ly8gVGhlIHRleHQgZWRpdG9yLCBvcGVuZWQgZnJvbSBGaWxlcyBvdmVyIHRoZSBwYWdlOiBVVEYt"
            "OCB0ZXh0IGZpbGVzIHVwIHRvIDEgTUIsIHdpdGggbGluZQovLyBudW1iZXJzLCBTYXZlIChhbHNv"
            "IEN0cmwvQ21kK1MpIGFuZCBhIGNoZWNrIHRoYXQgdGhlIGZpbGUgZGlkbid0IGNoYW5nZSBvbiBk"
            "aXNrIHNpbmNlIGl0IHdhcwovLyBvcGVuZWQgKGRvY3MvYXBpLm1kLCAiRmlsZXMiOiBHRVQvUE9T"
            "VCAvYXBpL2ZpbGVzL3RleHQgd2l0aCBleHBlY3Qge210aW1lX25zLCBzaXplfSkuCi8vICAgb3Bl"
            "bkVkaXRvcih7cGF0aCwgbmFtZSwgdHJpZ2dlciwgb25TYXZlZH0pIC0+IHtkZXN0cm95KCl9ICAg"
            "ZGVzdHJveSByZW1vdmVzIGl0IGF0IG9uY2UKLy8gQSBmaWxlIHdob3NlIGV2ZXJ5IGxpbmUgYnJl"
            "YWsgaXMgQ1JMRiBpcyBzaG93biB3aXRoIExGIChhcyBhIHRleHRhcmVhIGRvZXMgYW55d2F5KSBh"
            "bmQgc2F2ZWQgd2l0aAovLyBDUkxGOyBhIGZpbGUgdGhhdCBtaXhlcyB0aGVtIHNheXMgc28gYW5k"
            "IGlzIHNhdmVkIHdpdGggTEYuCi8vIENsb3Npbmcgd2l0aCB1bnNhdmVkIGNoYW5nZXMgYXNrcyBm"
            "aXJzdCwgYWxzbyBmb3IgRXNjLiBUaGUgdGV4dCBvbmx5IGV2ZXIgZ29lcyBpbnRvIGEgdGV4dGFy"
            "ZWEuCmltcG9ydCB7IEFwaUVycm9yLCBmaWxlc0FwaSB9IGZyb20gIi4vYXBpLmpzIjsKaW1wb3J0"
            "IHsgaCwgaWNvbiwgc3RhdGUgfSBmcm9tICIuL2RvbS5qcyI7CgpleHBvcnQgY29uc3QgTUFYX1RF"
            "WFRfQllURVMgPSAxMDI0ICogMTAyNDsKY29uc3QgdG9hc3QgPSAodGl0bGUsIG9wdHMpID0+IExh"
            "ZGFHbGFzcy50b2FzdCh0aXRsZSwgb3B0cyk7CmxldCBjb3VudGVyID0gMDsKCmZ1bmN0aW9uIGRl"
            "c2NyaWJlKGVycikgewogIHJldHVybiBlcnIgaW5zdGFuY2VvZiBBcGlFcnJvciA/IGVyci5tZXNz"
            "YWdlIDogIlNvbWV0aGluZyB3ZW50IHdyb25nLiI7Cn0KCmV4cG9ydCBmdW5jdGlvbiBvcGVuRWRp"
            "dG9yKHsgcGF0aCwgbmFtZSwgdHJpZ2dlciwgb25TYXZlZCB9KSB7CiAgY29uc3QgdGl0bGVJZCA9"
            "IGBzYS1lZC0keysrY291bnRlcn1gOwogIGxldCBleHBlY3QgPSBudWxsOyAgICAgLy8ge210aW1l"
            "X25zLCBzaXplfSBvZiB3aGF0IGlzIG9uIGRpc2ssIGZyb20gdGhlIGxhc3Qgb3BlbiBvciBzYXZl"
            "CiAgbGV0IHNhdmVkID0gIiI7ICAgICAgICAvLyB0aGUgdGV4dCBhcyBsYXN0IG9wZW5lZCBvciBz"
            "YXZlZAogIGxldCBzYXZpbmcgPSBmYWxzZTsKICBsZXQgY3JsZiA9IGZhbHNlOyAgICAgIC8vIHRo"
            "ZSBmaWxlIHVzZWQgQ1JMRiBsaW5lIGVuZGluZ3M6IHNhdmUgaXQgdGhhdCB3YXkgYWdhaW4KICBs"
            "ZXQgZ29uZSA9IGZhbHNlOwogIGNvbnN0IGJveGVzID0gbmV3IFNldCgpOyAgLy8gdGhlIG9wZW4g"
            "cXVlc3Rpb25zLCByZW1vdmVkIHdpdGggdGhlIGVkaXRvcgoKICBjb25zdCBzdGF0dXMgPSBoKCJz"
            "cGFuIiwgeyBjbGFzczogInNhLWVkLXN0YXR1cyBsZy1tdXRlZCBsZy1zbWFsbCIsIGF0dHJzOiB7"
            "ICJhcmlhLWxpdmUiOiAicG9saXRlIiB9IH0pOwogIGNvbnN0IG5vdGUgPSBoKCJzcGFuIiwgeyBj"
            "bGFzczogInNhLWVkLW5vdGUgbGctc21hbGwiIH0pOwogIGNvbnN0IHNhdmUgPSBoKCJidXR0b24i"
            "LCB7IGNsYXNzOiAibGctYnRuIGxnLWJ0bi1wcmltYXJ5IiwgYXR0cnM6IHsgdHlwZTogImJ1dHRv"
            "biIsIGRpc2FibGVkOiB0cnVlIH0gfSwgW2goInNwYW4iLCB7IHRleHQ6ICJTYXZlIiB9KV0pOwog"
            "IGNvbnN0IGNsb3NlQnRuID0gaCgiYnV0dG9uIiwgeyBjbGFzczogImxnLWJ0biIsIGF0dHJzOiB7"
            "IHR5cGU6ICJidXR0b24iLCAiYXJpYS1sYWJlbCI6IGBDbG9zZSAke25hbWV9YCB9IH0sIFtpY29u"
            "KCJ4IiksIGgoInNwYW4iLCB7IHRleHQ6ICJDbG9zZSIgfSldKTsKICBjb25zdCBndXR0ZXIgPSBo"
            "KCJkaXYiLCB7IGNsYXNzOiAic2EtZWQtZ3V0dGVyIiwgYXR0cnM6IHsgImFyaWEtaGlkZGVuIjog"
            "InRydWUiIH0gfSk7CiAgY29uc3QgYXJlYSA9IGgoInRleHRhcmVhIiwgeyBjbGFzczogInNhLWVk"
            "LXRleHQiLCBhdHRyczogeyBzcGVsbGNoZWNrOiAiZmFsc2UiLCBhdXRvY2FwaXRhbGl6ZTogIm9m"
            "ZiIsIGF1dG9jb21wbGV0ZTogIm9mZiIsIHdyYXA6ICJvZmYiLCAiYXJpYS1sYWJlbCI6IGBDb250"
            "ZW50cyBvZiAke25hbWV9YCB9IH0pOwogIGNvbnN0IGJvZHkgPSBoKCJkaXYiLCB7IGNsYXNzOiAi"
            "c2EtZWQtYm9keSIgfSwgW3N0YXRlKHsga2luZDogImxvYWRpbmciLCB0aXRsZTogIk9wZW5pbmfi"
            "gKYiIH0pXSk7CiAgY29uc3QgZGlhbG9nID0gaCgiZGlhbG9nIiwgeyBjbGFzczogImxnLW1vZGFs"
            "IHNhLWVkaXRvciIsIGF0dHJzOiB7ICJhcmlhLWxhYmVsbGVkYnkiOiB0aXRsZUlkLCAiZGF0YS1s"
            "Zy1zdGF0aWMiOiB0cnVlIH0gfSwgWwogICAgaCgiaGVhZGVyIiwgeyBjbGFzczogInNhLWVkLWhl"
            "YWQiIH0sIFsKICAgICAgaCgiZGl2IiwgeyBjbGFzczogInNhLWVkLXRpdGxlIiB9LCBbCiAgICAg"
            "ICAgaCgiaDIiLCB7IGNsYXNzOiAibGctbW9kYWwtdGl0bGUiLCB0ZXh0OiBuYW1lLCBhdHRyczog"
            "eyBpZDogdGl0bGVJZCB9IH0pLAogICAgICAgIHN0YXR1cywKICAgICAgICBub3RlLAogICAgICBd"
            "KSwKICAgICAgaCgiZGl2IiwgeyBjbGFzczogInNhLWVkLWFjdGlvbnMiIH0sIFtjbG9zZUJ0biwg"
            "c2F2ZV0pLAogICAgXSksCiAgICBib2R5LAogIF0pOwoKICBjb25zdCBkaXJ0eSA9ICgpID0+IGV4"
            "cGVjdCAhPT0gbnVsbCAmJiBhcmVhLnZhbHVlICE9PSBzYXZlZDsKICBmdW5jdGlvbiByZWZyZXNo"
            "KCkgewogICAgc2F2ZS5kaXNhYmxlZCA9ICFkaXJ0eSgpIHx8IHNhdmluZzsKICAgIHN0YXR1cy50"
            "ZXh0Q29udGVudCA9IHNhdmluZyA/ICJTYXZpbmfigKYiIDogZGlydHkoKSA/ICJVbnNhdmVkIGNo"
            "YW5nZXMiIDogZXhwZWN0ID8gIlNhdmVkIiA6ICIiOwogIH0KICBmdW5jdGlvbiBudW1iZXJzKCkg"
            "ewogICAgY29uc3QgbGluZXMgPSBhcmVhLnZhbHVlLnNwbGl0KCJcbiIpLmxlbmd0aDsKICAgIGlm"
            "IChndXR0ZXIuZGF0YXNldC5saW5lcyA9PT0gU3RyaW5nKGxpbmVzKSkgcmV0dXJuOwogICAgZ3V0"
            "dGVyLmRhdGFzZXQubGluZXMgPSBTdHJpbmcobGluZXMpOwogICAgZ3V0dGVyLnRleHRDb250ZW50"
            "ID0gQXJyYXkuZnJvbSh7IGxlbmd0aDogbGluZXMgfSwgKF8sIGkpID0+IGkgKyAxKS5qb2luKCJc"
            "biIpOwogIH0KICBhcmVhLmFkZEV2ZW50TGlzdGVuZXIoImlucHV0IiwgKCkgPT4gewogICAgbnVt"
            "YmVycygpOwogICAgcmVmcmVzaCgpOwogIH0pOwogIGFyZWEuYWRkRXZlbnRMaXN0ZW5lcigic2Ny"
            "b2xsIiwgKCkgPT4gewogICAgZ3V0dGVyLnNjcm9sbFRvcCA9IGFyZWEuc2Nyb2xsVG9wOwogIH0p"
            "OwogIGFyZWEuYWRkRXZlbnRMaXN0ZW5lcigia2V5ZG93biIsIChldmVudCkgPT4gewogICAgaWYg"
            "KChldmVudC5jdHJsS2V5IHx8IGV2ZW50Lm1ldGFLZXkpICYmIGV2ZW50LmtleS50b0xvd2VyQ2Fz"
            "ZSgpID09PSAicyIpIHsKICAgICAgZXZlbnQucHJldmVudERlZmF1bHQoKTsKICAgICAgaWYgKCFz"
            "YXZlLmRpc2FibGVkKSBkb1NhdmUoZXhwZWN0KTsKICAgIH0KICB9KTsKICBzYXZlLmFkZEV2ZW50"
            "TGlzdGVuZXIoImNsaWNrIiwgKCkgPT4gZG9TYXZlKGV4cGVjdCkpOwogIGNsb3NlQnRuLmFkZEV2"
            "ZW50TGlzdGVuZXIoImNsaWNrIiwgKCkgPT4gdHJ5Q2xvc2UoKSk7CiAgLy8gRXNjOiBhc2sgZmly"
            "c3Qgd2hlbiB0aGVyZSBhcmUgdW5zYXZlZCBjaGFuZ2VzLiBUaGUgb3ZlcmxheSBjbG9zZXMgdGhl"
            "IG5ld2VzdCBkaWFsb2cgb24gYQogIC8vIGRvY3VtZW50IGtleWRvd24gdW5sZXNzIGl0IHdhcyBw"
            "cmV2ZW50ZWQsIHNvIGhhbmRsZSBpdCBoZXJlIGZpcnN0OyAiY2FuY2VsIiBjb3ZlcnMgdGhlCiAg"
            "Ly8gYnJvd3NlcidzIG93biBjbG9zZSByZXF1ZXN0LgogIGRpYWxvZy5hZGRFdmVudExpc3RlbmVy"
            "KCJrZXlkb3duIiwgKGV2ZW50KSA9PiB7CiAgICBpZiAoZXZlbnQua2V5ICE9PSAiRXNjYXBlIiB8"
            "fCBldmVudC5pc0NvbXBvc2luZyB8fCBldmVudC50YXJnZXQuY2xvc2VzdCgiZGlhbG9nIikgIT09"
            "IGRpYWxvZykgcmV0dXJuOwogICAgZXZlbnQucHJldmVudERlZmF1bHQoKTsKICAgIHRyeUNsb3Nl"
            "KCk7CiAgfSk7CiAgZGlhbG9nLmFkZEV2ZW50TGlzdGVuZXIoImNhbmNlbCIsIChldmVudCkgPT4g"
            "ewogICAgZXZlbnQucHJldmVudERlZmF1bHQoKTsKICAgIGV2ZW50LnN0b3BJbW1lZGlhdGVQcm9w"
            "YWdhdGlvbigpOwogICAgdHJ5Q2xvc2UoKTsKICB9KTsKCiAgZG9jdW1lbnQuYm9keS5hcHBlbmQo"
            "ZGlhbG9nKTsKICBMYWRhR2xhc3Mub3ZlcmxheS5vcGVuKGRpYWxvZywgeyB0cmlnZ2VyOiB0cmln"
            "Z2VyIHx8IGRvY3VtZW50LmFjdGl2ZUVsZW1lbnQsIG1vZGFsOiB0cnVlLCBvbkNsb3NlOiAoKSA9"
            "PiB7CiAgICBnb25lID0gdHJ1ZTsKICAgIGRpYWxvZy5yZW1vdmUoKTsKICB9IH0pOwogIGNsb3Nl"
            "QnRuLmZvY3VzKCk7CiAgbG9hZCgpOwoKICBhc3luYyBmdW5jdGlvbiBsb2FkKCkgewogICAgYm9k"
            "eS5yZXBsYWNlQ2hpbGRyZW4oc3RhdGUoeyBraW5kOiAibG9hZGluZyIsIHRpdGxlOiAiT3Blbmlu"
            "Z+KApiIgfSkpOwogICAgbGV0IGZpbGU7CiAgICB0cnkgewogICAgICBmaWxlID0gYXdhaXQgZmls"
            "ZXNBcGkudGV4dChwYXRoKTsKICAgIH0gY2F0Y2ggKGVycikgewogICAgICBjb25zdCBkb3dubG9h"
            "ZCA9IGgoImEiLCB7IGNsYXNzOiAibGctYnRuIiwgYXR0cnM6IHsgaHJlZjogZmlsZXNBcGkuZG93"
            "bmxvYWRVcmwocGF0aCksIGRvd25sb2FkOiBuYW1lIH0gfSwgW2ljb24oImRvd25sb2FkIiksIGgo"
            "InNwYW4iLCB7IHRleHQ6ICJEb3dubG9hZCBpbnN0ZWFkIiB9KV0pOwogICAgICBjb25zdCBjYW5u"
            "b3QgPSBlcnIgaW5zdGFuY2VvZiBBcGlFcnJvciAmJiAoZXJyLmNvZGUgPT09ICJub3RfdGV4dCIg"
            "fHwgZXJyLmNvZGUgPT09ICJ0b29fbGFyZ2UiKTsKICAgICAgYm9keS5yZXBsYWNlQ2hpbGRyZW4o"
            "c3RhdGUoewogICAgICAgIGtpbmQ6ICJlcnJvciIsCiAgICAgICAgdGl0bGU6IGNhbm5vdCA/ICJU"
            "aGlzIGZpbGUgY2FuJ3QgYmUgZWRpdGVkIGhlcmUiIDogIkNvdWxkbid0IG9wZW4gdGhlIGZpbGUi"
            "LAogICAgICAgIHRleHQ6IGRlc2NyaWJlKGVyciksCiAgICAgICAgYWN0aW9uczogY2Fubm90ID8g"
            "W2Rvd25sb2FkXSA6IFtyZXRyeUJ1dHRvbigpXSwKICAgICAgfSkpOwogICAgICByZXR1cm47CiAg"
            "ICB9CiAgICBleHBlY3QgPSB7IG10aW1lX25zOiBmaWxlLm10aW1lX25zLCBzaXplOiBmaWxlLnNp"
            "emUgfTsKICAgIGNvbnN0IGJyZWFrcyA9IChmaWxlLnRleHQubWF0Y2goL1xyXG58XHJ8XG4vZykg"
            "fHwgW10pOwogICAgY3JsZiA9IGJyZWFrcy5sZW5ndGggPiAwICYmIGJyZWFrcy5ldmVyeSgoYikg"
            "PT4gYiA9PT0gIlxyXG4iKTsKICAgIG5vdGUudGV4dENvbnRlbnQgPSAhY3JsZiAmJiBicmVha3Mu"
            "c29tZSgoYikgPT4gYiAhPT0gIlxuIikKICAgICAgPyAiVGhpcyBmaWxlIG1peGVzIGxpbmUgZW5k"
            "aW5nczsgc2F2aW5nIHVzZXMgTEYgKFxcbikgdGhyb3VnaG91dC4iIDogIiI7CiAgICBhcmVhLnZh"
            "bHVlID0gZmlsZS50ZXh0OwogICAgc2F2ZWQgPSBhcmVhLnZhbHVlOyAgLy8gYXMgdGhlIHRleHRh"
            "cmVhIGhvbGRzIGl0IChsaW5lIGJyZWFrcyBhcyBcbikKICAgIGJvZHkucmVwbGFjZUNoaWxkcmVu"
            "KGgoImRpdiIsIHsgY2xhc3M6ICJzYS1lZC1mcmFtZSIgfSwgW2d1dHRlciwgYXJlYV0pKTsKICAg"
            "IG51bWJlcnMoKTsKICAgIHJlZnJlc2goKTsKICAgIGFyZWEuZm9jdXMoKTsKICAgIGFyZWEuc2V0"
            "U2VsZWN0aW9uUmFuZ2UoMCwgMCk7CiAgICBhcmVhLnNjcm9sbFRvcCA9IDA7CiAgfQoKICBhc3lu"
            "YyBmdW5jdGlvbiBkb1NhdmUoZXhwZWN0ZWQpIHsKICAgIGlmIChzYXZpbmcpIHJldHVybjsKICAg"
            "IHNhdmluZyA9IHRydWU7CiAgICByZWZyZXNoKCk7CiAgICBjb25zdCB0ZXh0ID0gYXJlYS52YWx1"
            "ZTsKICAgIHRyeSB7CiAgICAgIGNvbnN0IHJlc3VsdCA9IGF3YWl0IGZpbGVzQXBpLnNhdmUocGF0"
            "aCwgY3JsZiA/IHRleHQucmVwbGFjZSgvXG4vZywgIlxyXG4iKSA6IHRleHQsIGV4cGVjdGVkKTsK"
            "ICAgICAgZXhwZWN0ID0geyBtdGltZV9uczogcmVzdWx0Lm10aW1lX25zLCBzaXplOiByZXN1bHQu"
            "c2l6ZSB9OwogICAgICBzYXZlZCA9IHRleHQ7CiAgICAgIHRvYXN0KGAke25hbWV9IHNhdmVkYCwg"
            "eyB0eXBlOiAib2siIH0pOwogICAgICBpZiAob25TYXZlZCkgb25TYXZlZCgpOwogICAgfSBjYXRj"
            "aCAoZXJyKSB7CiAgICAgIGlmIChlcnIgaW5zdGFuY2VvZiBBcGlFcnJvciAmJiBlcnIuY29kZSA9"
            "PT0gImNoYW5nZWQiKSB7CiAgICAgICAgc2F2aW5nID0gZmFsc2U7CiAgICAgICAgcmVmcmVzaCgp"
            "OwogICAgICAgIGNoYW5nZWRPbkRpc2soKTsKICAgICAgICByZXR1cm47CiAgICAgIH0KICAgICAg"
            "dG9hc3QoYENvdWxkbid0IHNhdmUgJHtuYW1lfWAsIHsgdHlwZTogImJhZCIsIGRlc2NyaXB0aW9u"
            "OiBkZXNjcmliZShlcnIpIH0pOwogICAgfSBmaW5hbGx5IHsKICAgICAgc2F2aW5nID0gZmFsc2U7"
            "CiAgICAgIHJlZnJlc2goKTsKICAgIH0KICB9CgogIGZ1bmN0aW9uIGFzayh0aXRsZSwgdGV4dCwg"
            "Y2hvaWNlcykgewogICAgcmV0dXJuIG5ldyBQcm9taXNlKChyZXNvbHZlKSA9PiB7CiAgICAgIGNv"
            "bnN0IGlkID0gYHNhLWVkLWFzay0keysrY291bnRlcn1gOwogICAgICBsZXQgYW5zd2VyID0gImNh"
            "bmNlbCI7CiAgICAgIGNvbnN0IGJ1dHRvbnMgPSBjaG9pY2VzLm1hcCgoeyBsYWJlbCwgdmFsdWUs"
            "IGRhbmdlciwgcHJpbWFyeSB9KSA9PiB7CiAgICAgICAgY29uc3QgYiA9IGgoImJ1dHRvbiIsIHsg"
            "Y2xhc3M6IGBsZy1idG4ke2RhbmdlciA/ICIgbGctYnRuLWRhbmdlciIgOiAiIn0ke3ByaW1hcnkg"
            "PyAiIGxnLWJ0bi1wcmltYXJ5IiA6ICIifWAsIHRleHQ6IGxhYmVsLCBhdHRyczogeyB0eXBlOiAi"
            "YnV0dG9uIiB9IH0pOwogICAgICAgIGIuYWRkRXZlbnRMaXN0ZW5lcigiY2xpY2siLCAoKSA9PiB7"
            "CiAgICAgICAgICBhbnN3ZXIgPSB2YWx1ZTsKICAgICAgICAgIExhZGFHbGFzcy5vdmVybGF5LmNs"
            "b3NlKGJveCwgIiIpOwogICAgICAgIH0pOwogICAgICAgIHJldHVybiBiOwogICAgICB9KTsKICAg"
            "ICAgY29uc3QgYm94ID0gaCgiZGlhbG9nIiwgeyBjbGFzczogImxnLW1vZGFsIHNhLWZpbGVzLW1v"
            "ZGFsIiwgYXR0cnM6IHsgImFyaWEtbGFiZWxsZWRieSI6IGlkIH0gfSwgWwogICAgICAgIGgoImgy"
            "IiwgeyBjbGFzczogImxnLW1vZGFsLXRpdGxlIiwgdGV4dDogdGl0bGUsIGF0dHJzOiB7IGlkIH0g"
            "fSksCiAgICAgICAgaCgiZGl2IiwgeyBjbGFzczogImxnLW1vZGFsLWJvZHkgc2EtbW9kYWwtYm9k"
            "eSIgfSwgW2goInAiLCB7IGNsYXNzOiAic2EtbW9kYWwtdGV4dCIsIHRleHQgfSldKSwKICAgICAg"
            "ICBoKCJkaXYiLCB7IGNsYXNzOiAibGctbW9kYWwtYWN0aW9ucyIgfSwgYnV0dG9ucyksCiAgICAg"
            "IF0pOwogICAgICBkb2N1bWVudC5ib2R5LmFwcGVuZChib3gpOwogICAgICBib3hlcy5hZGQoYm94"
            "KTsKICAgICAgTGFkYUdsYXNzLm92ZXJsYXkub3Blbihib3gsIHsKICAgICAgICB0cmlnZ2VyOiBk"
            "b2N1bWVudC5hY3RpdmVFbGVtZW50LAogICAgICAgIG1vZGFsOiB0cnVlLAogICAgICAgIG9uQ2xv"
            "c2U6ICgpID0+IHsKICAgICAgICAgIGJveGVzLmRlbGV0ZShib3gpOwogICAgICAgICAgYm94LnJl"
            "bW92ZSgpOwogICAgICAgICAgcmVzb2x2ZShhbnN3ZXIpOwogICAgICAgIH0sCiAgICAgIH0pOwog"
            "ICAgICBidXR0b25zWzBdLmZvY3VzKCk7CiAgICB9KTsKICB9CgogIGZ1bmN0aW9uIHJldHJ5QnV0"
            "dG9uKCkgewogICAgY29uc3QgcmV0cnkgPSBoKCJidXR0b24iLCB7IGNsYXNzOiAibGctYnRuIiwg"
            "dGV4dDogIlRyeSBhZ2FpbiIsIGF0dHJzOiB7IHR5cGU6ICJidXR0b24iIH0gfSk7CiAgICByZXRy"
            "eS5hZGRFdmVudExpc3RlbmVyKCJjbGljayIsICgpID0+IGxvYWQoKSk7CiAgICByZXR1cm4gcmV0"
            "cnk7CiAgfQoKICBhc3luYyBmdW5jdGlvbiBjaGFuZ2VkT25EaXNrKCkgewogICAgY29uc3QgY2hv"
            "aWNlID0gYXdhaXQgYXNrKGAke25hbWV9IGNoYW5nZWQgb24gZGlza2AsICJTb21lb25lIG9yIHNv"
            "bWV0aGluZyBjaGFuZ2VkIHRoaXMgZmlsZSBhZnRlciB5b3Ugb3BlbmVkIGl0LiBPdmVyd3JpdGUg"
            "dGhlaXIgY2hhbmdlcyB3aXRoIHlvdXJzLCBvciByZWxvYWQgdGhlIGZpbGUgYW5kIGxvc2UgeW91"
            "cnM/IiwgWwogICAgICB7IGxhYmVsOiAiQ2FuY2VsIiwgdmFsdWU6ICJjYW5jZWwiIH0sCiAgICAg"
            "IHsgbGFiZWw6ICJSZWxvYWQiLCB2YWx1ZTogInJlbG9hZCIgfSwKICAgICAgeyBsYWJlbDogIk92"
            "ZXJ3cml0ZSIsIHZhbHVlOiAib3ZlcndyaXRlIiwgZGFuZ2VyOiB0cnVlIH0sCiAgICBdKTsKICAg"
            "IGlmIChjaG9pY2UgPT09ICJvdmVyd3JpdGUiKSBkb1NhdmUobnVsbCk7CiAgICBlbHNlIGlmIChj"
            "aG9pY2UgPT09ICJyZWxvYWQiKSBsb2FkKCk7CiAgfQoKICBhc3luYyBmdW5jdGlvbiB0cnlDbG9z"
            "ZSgpIHsKICAgIGlmIChkaXJ0eSgpKSB7CiAgICAgIGNvbnN0IGNob2ljZSA9IGF3YWl0IGFzaygi"
            "RGlzY2FyZCB5b3VyIGNoYW5nZXM/IiwgYFlvdXIgY2hhbmdlcyB0byAke25hbWV9IGhhdmVuJ3Qg"
            "YmVlbiBzYXZlZC5gLCBbCiAgICAgICAgeyBsYWJlbDogIktlZXAgZWRpdGluZyIsIHZhbHVlOiAi"
            "a2VlcCIgfSwKICAgICAgICB7IGxhYmVsOiAiRGlzY2FyZCIsIHZhbHVlOiAiZGlzY2FyZCIsIGRh"
            "bmdlcjogdHJ1ZSB9LAogICAgICBdKTsKICAgICAgaWYgKGNob2ljZSAhPT0gImRpc2NhcmQiKSB7"
            "CiAgICAgICAgYXJlYS5mb2N1cygpOwogICAgICAgIHJldHVybjsKICAgICAgfQogICAgfQogICAg"
            "TGFkYUdsYXNzLm92ZXJsYXkuY2xvc2UoZGlhbG9nLCAiIik7CiAgfQoKICByZXR1cm4gewogICAg"
            "ZGVzdHJveSgpIHsKICAgICAgaWYgKGdvbmUpIHJldHVybjsKICAgICAgZ29uZSA9IHRydWU7CiAg"
            "ICAgIGZvciAoY29uc3QgYm94IG9mIGJveGVzKSBib3gucmVtb3ZlKCk7CiAgICAgIGJveGVzLmNs"
            "ZWFyKCk7CiAgICAgIGRpYWxvZy5yZW1vdmUoKTsKICAgIH0sCiAgfTsKfQo="
        ),
    ),
    '/assets/js/files.js': (
        'text/javascript; charset=utf-8',
        base64.b64decode(
            "Ly8gVGhlIEZpbGVzIHNlY3Rpb246IGJyb3dzZSB0aGUgZm9sZGVyIFNpbXBsZUFkbWluIG1heSB1"
            "c2UgKEZJTEVfUk9PVCksIHVwbG9hZCAocGlja2VyIG9yIGRyYWcKLy8gYW5kIGRyb3ApLCBkb3du"
            "bG9hZCwgbmV3IGZvbGRlciwgcmVuYW1lIGFuZCBkZWxldGU7IHRleHQgZmlsZXMgb3BlbiBpbiB0"
            "aGUgZWRpdG9yIChlZGl0b3IuanMpLgovLyBBUEk6IGRvY3MvYXBpLm1kLCAiRmlsZXMiLiBQYXRo"
            "cyBhcmUgcmVsYXRpdmUgdG8gRklMRV9ST09UICgiIiBpcyB0aGUgdG9wKTsgdGhlIGN1cnJlbnQg"
            "Zm9sZGVyCi8vIGxpdmVzIGluIG1lbW9yeS4gRXZlcnkgbmFtZSBhbmQgbWVzc2FnZSBmcm9tIHRo"
            "ZSBzZXJ2ZXIgZ29lcyBpbiBhcyB0ZXh0IChoKCkgLyB0ZXh0Q29udGVudCkuCi8vICAgbW91bnRG"
            "aWxlcyhwYWdlLCB7ZWRpdG9yfSkgLT4ge2Rlc3Ryb3koKX0gICBlZGl0b3I6IGZhbHNlIHdoZW4g"
            "RkVBVFVSRVMgdHVybnMgaXQgb2ZmCmltcG9ydCB7IEFwaUVycm9yLCBmaWxlc0FwaSB9IGZyb20g"
            "Ii4vYXBpLmpzIjsKaW1wb3J0IHsgYnl0ZXMsIGgsIGljb24sIHN0YXRlIH0gZnJvbSAiLi9kb20u"
            "anMiOwppbXBvcnQgeyBvcGVuRWRpdG9yLCBNQVhfVEVYVF9CWVRFUyB9IGZyb20gIi4vZWRpdG9y"
            "LmpzIjsKaW1wb3J0IHsgcm93TWVudSB9IGZyb20gIi4vcm93bWVudS5qcyI7Cgpjb25zdCB0b2Fz"
            "dCA9ICh0aXRsZSwgb3B0cykgPT4gTGFkYUdsYXNzLnRvYXN0KHRpdGxlLCBvcHRzKTsKbGV0IGNv"
            "dW50ZXIgPSAwOwpjb25zdCB1aWQgPSAocHJlZml4KSA9PiBgJHtwcmVmaXh9LSR7Kytjb3VudGVy"
            "fWA7CmNvbnN0IGpvaW4gPSAoZm9sZGVyLCBuYW1lKSA9PiAoZm9sZGVyID8gYCR7Zm9sZGVyfS8k"
            "e25hbWV9YCA6IG5hbWUpOwoKLy8gMjQtaG91ciBjbG9jayB3aGF0ZXZlciB0aGUgbG9jYWxlLgpj"
            "b25zdCB3aGVuRm10ID0gbmV3IEludGwuRGF0ZVRpbWVGb3JtYXQodW5kZWZpbmVkLCB7IHllYXI6"
            "ICJudW1lcmljIiwgbW9udGg6ICJzaG9ydCIsIGRheTogIm51bWVyaWMiLCBob3VyOiAiMi1kaWdp"
            "dCIsIG1pbnV0ZTogIjItZGlnaXQiLCBob3VyQ3ljbGU6ICJoMjMiIH0pOwpjb25zdCBUWVBFX0lD"
            "T04gPSB7IGRpcjogImZvbGRlciIsIGZpbGU6ICJmaWxlIiwgbGluazogImxpbmsiLCBvdGhlcjog"
            "ImZpbGUiIH07Ci8vIEEgZmlsZSdzIGljb24gZnJvbSBpdHMgZXh0ZW5zaW9uIChsb3dlciBjYXNl"
            "KTsgYW55dGhpbmcgZWxzZSBnZXRzIHRoZSBwbGFpbiBmaWxlIGljb24uCmNvbnN0IEtJTkRfRVhU"
            "UyA9IHsKICBpbWFnZTogInBuZyBqcGcganBlZyBnaWYgd2VicCBibXAgdGlmIHRpZmYgaGVpYyBo"
            "ZWlmIHN2ZyBpY28gYXZpZiByYXcgY3IyIG5lZiBwc2QiLAogIHZpZGVvOiAibXA0IG00diBtb3Yg"
            "YXZpIG1rdiB3ZWJtIHdtdiBmbHYgbXBnIG1wZWcgM2dwIiwKICBhdWRpbzogIm1wMyBtNGEgYWFj"
            "IHdhdiBmbGFjIG9nZyBvZ2Egb3B1cyBhaWZmIGFpZiB3bWEgbWlkIG1pZGkiLAogIGJveDogInpp"
            "cCB0YXIgZ3ogdGd6IGJ6MiB0YnoyIHh6IHR4eiA3eiByYXIgenN0IGx6IGx6bWEgY2FiIGRlYiBy"
            "cG0gcGtnIGFwayBqYXIgd2FyIiwKICBjb2RlOiAicHkganMgbWpzIGNqcyB0cyB0c3gganN4IGMg"
            "aCBjYyBjcHAgaHBwIGNzIGphdmEga3Qgc3dpZnQgZ28gcnMgcmIgcGhwIHBsIGx1YSByIG0gbW0g"
            "c2NhbGEgZGFydCBzcWwgaHRtbCBodG0gY3NzIHNjc3MgdnVlIGpzb24geG1sIHlhbWwgeW1sIHRv"
            "bWwiLAogIHRleHQ6ICJ0eHQgbWQgbWFya2Rvd24gcnN0IGxvZyBpbmkgY29uZiBjZmcgZW52IHBk"
            "ZiBkb2MgZG9jeCBvZHQgcnRmIHBhZ2VzIHRleCIsCiAgc2hlZXQ6ICJjc3YgdHN2IHhscyB4bHN4"
            "IG9kcyBudW1iZXJzIiwKICB0ZXJtaW5hbDogInNoIGJhc2ggenNoIGZpc2ggcHMxIHBzbTEgYmF0"
            "IGNtZCBjb21tYW5kIiwKICBrZXk6ICJwZW0ga2V5IGNydCBjZXIgZGVyIHAxMiBwZnggcHViIGFz"
            "YyBncGciLAogIGRpc2s6ICJkbWcgaXNvIGltZyB2aGQgdmhkeCB2bWRrIHFjb3cyIiwKfTsKY29u"
            "c3QgRVhUX0tJTkQgPSBuZXcgTWFwKE9iamVjdC5lbnRyaWVzKEtJTkRfRVhUUykuZmxhdE1hcCgo"
            "W2tpbmQsIGV4dHNdKSA9PiBleHRzLnNwbGl0KCIgIikubWFwKChleHQpID0+IFtleHQsIGtpbmRd"
            "KSkpOwpmdW5jdGlvbiBmaWxlSWNvbihuYW1lKSB7CiAgY29uc3QgZG90ID0gbmFtZS5sYXN0SW5k"
            "ZXhPZigiLiIpOwogIHJldHVybiBkb3QgPiAwID8gRVhUX0tJTkQuZ2V0KG5hbWUuc2xpY2UoZG90"
            "ICsgMSkudG9Mb3dlckNhc2UoKSkgfHwgImZpbGUiIDogImZpbGUiOwp9CmNvbnN0IEhJRERFTl9L"
            "RVkgPSAic2EtZmlsZXMtc2hvdy1oaWRkZW4iOwpjb25zdCBpc0hpZGRlbiA9IChuYW1lKSA9PiBu"
            "YW1lLnN0YXJ0c1dpdGgoIi4iKTsKZnVuY3Rpb24gcmVhZFNob3dIaWRkZW4oKSB7CiAgdHJ5IHsg"
            "cmV0dXJuIGxvY2FsU3RvcmFnZS5nZXRJdGVtKEhJRERFTl9LRVkpID09PSAiMSI7IH0gY2F0Y2gg"
            "eyByZXR1cm4gZmFsc2U7IH0KfQoKY29uc3QgcGFyZW50T2YgPSAocCkgPT4gKHAuaW5jbHVkZXMo"
            "Ii8iKSA/IHAuc2xpY2UoMCwgcC5sYXN0SW5kZXhPZigiLyIpKSA6ICIiKTsKY29uc3QgZm9sZCA9"
            "IChzKSA9PiBTdHJpbmcocykubm9ybWFsaXplKCJORkMiKS50b0xvd2VyQ2FzZSgpOwpjb25zdCBw"
            "bHVyYWwgPSAobiwgb25lLCBtYW55KSA9PiBgJHtuLnRvTG9jYWxlU3RyaW5nKCl9ICR7biA9PT0g"
            "MSA/IG9uZSA6IG1hbnl9YDsKLy8gIm5vdGVzIGNvcHkudHh0IiwgIm5vdGVzIGNvcHkgMi50eHQi"
            "LCDigKY6IHRoZSBmaXJzdCBuYW1lIG5vdCBpbiB0YWtlbiAoYSBTZXQgb2YgZm9sZGVkIG5hbWVz"
            "Ci8vIHdoZW4gdGhlIGRpc2sgaWdub3JlcyBjYXNlLCBlbHNlIGV4YWN0IG5hbWVzKS4gRm9sZGVy"
            "cyBhbmQgZG90IGZpbGVzIGtlZXAgdGhlIHdob2xlIG5hbWUuCmZ1bmN0aW9uIGNvcHlOYW1lKG5h"
            "bWUsIGlzRGlyLCB0YWtlbiwgZm9sZHMpIHsKICBjb25zdCBkb3QgPSBpc0RpciA/IC0xIDogbmFt"
            "ZS5sYXN0SW5kZXhPZigiLiIpOwogIGNvbnN0IFtzdGVtLCBleHRdID0gZG90ID4gMCA/IFtuYW1l"
            "LnNsaWNlKDAsIGRvdCksIG5hbWUuc2xpY2UoZG90KV0gOiBbbmFtZSwgIiJdOwogIGZvciAobGV0"
            "IGkgPSAxOyA7IGkrKykgewogICAgY29uc3QgbiA9IGAke3N0ZW19IGNvcHkke2kgPiAxID8gYCAk"
            "e2l9YCA6ICIifSR7ZXh0fWA7CiAgICBpZiAoIXRha2VuLmhhcyhmb2xkcyA/IGZvbGQobikgOiBu"
            "KSkgcmV0dXJuIG47CiAgfQp9CmNvbnN0IFRZUEVfV09SRCA9IHsgZGlyOiAiRm9sZGVyIiwgZmls"
            "ZTogIkZpbGUiLCBsaW5rOiAiTGluayBvdXRzaWRlIiwgb3RoZXI6ICJTcGVjaWFsIGZpbGUiIH07"
            "CgpmdW5jdGlvbiBkZXNjcmliZShlcnIpIHsKICByZXR1cm4gZXJyIGluc3RhbmNlb2YgQXBpRXJy"
            "b3IgPyBlcnIubWVzc2FnZSA6ICJTb21ldGhpbmcgd2VudCB3cm9uZy4iOwp9CgpleHBvcnQgZnVu"
            "Y3Rpb24gbW91bnRGaWxlcyhwYWdlLCB7IGVkaXRvciA9IHRydWUgfSA9IHt9KSB7CiAgbGV0IHBh"
            "dGggPSAiIjsKICBsZXQgZGF0YSA9IG51bGw7CiAgbGV0IGRlc3Ryb3llZCA9IGZhbHNlOwogIGxl"
            "dCBsb2FkU2VxID0gMDsKICBjb25zdCBvdmVybGF5cyA9IG5ldyBTZXQoKTsKICBjb25zdCBlZGl0"
            "b3JzID0gbmV3IFNldCgpOyAgLy8gb3BlbiBlZGl0b3JzLCByZW1vdmVkIHdpdGggdGhlIHZpZXcg"
            "KGxvZ291dCwgaWRsZSB0aW1lb3V0KQoKICAvLyAtLS0tIHBhZ2UgZnJhbWUgLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0KICBjb25zdCBwaWNrZXIgPSBoKCJpbnB1dCIsIHsgY2xhc3M6ICJsZy1zci1vbmx5"
            "IiwgYXR0cnM6IHsgdHlwZTogImZpbGUiLCBtdWx0aXBsZTogdHJ1ZSwgdGFiaW5kZXg6ICItMSIs"
            "ICJhcmlhLWhpZGRlbiI6ICJ0cnVlIiB9IH0pOwogIHBpY2tlci5hZGRFdmVudExpc3RlbmVyKCJj"
            "aGFuZ2UiLCAoKSA9PiB7CiAgICBjb25zdCBmaWxlcyA9IEFycmF5LmZyb20ocGlja2VyLmZpbGVz"
            "IHx8IFtdKTsKICAgIHBpY2tlci52YWx1ZSA9ICIiOwogICAgaWYgKGZpbGVzLmxlbmd0aCkgdXBs"
            "b2FkQWxsKGZpbGVzKTsKICB9KTsKICBjb25zdCB1cGxvYWRCdG4gPSBidXR0b24oeyBsYWJlbDog"
            "IlVwbG9hZCIsIGljb25OYW1lOiAidXBsb2FkIiwgcHJpbWFyeTogdHJ1ZSB9KTsKICB1cGxvYWRC"
            "dG4uYWRkRXZlbnRMaXN0ZW5lcigiY2xpY2siLCAoKSA9PiBwaWNrZXIuY2xpY2soKSk7CiAgY29u"
            "c3QgZm9sZGVyQnRuID0gYnV0dG9uKHsgbGFiZWw6ICJOZXcgZm9sZGVyIiwgaWNvbk5hbWU6ICJw"
            "bHVzIiB9KTsKICBmb2xkZXJCdG4uYWRkRXZlbnRMaXN0ZW5lcigiY2xpY2siLCAoKSA9PiBuZXdG"
            "b2xkZXIoZm9sZGVyQnRuKSk7CiAgY29uc3QgZmlsZUJ0biA9IGJ1dHRvbih7IGxhYmVsOiAiTmV3"
            "IGZpbGUiLCBpY29uTmFtZTogImZpbGUiIH0pOwogIGZpbGVCdG4uYWRkRXZlbnRMaXN0ZW5lcigi"
            "Y2xpY2siLCAoKSA9PiBuZXdGaWxlKGZpbGVCdG4pKTsKICAvLyBXaGF0IHdhcyBjdXQgb3IgY29w"
            "aWVkICh7bW9kZTogImN1dCIgfCAiY29weSIsIHBhdGgsIG5hbWUsIHR5cGV9KSwgZm9yIHRoaXMg"
            "cGFnZSBvbmx5LgogIGxldCBoZWxkID0gbnVsbDsKICBjb25zdCBwYXN0ZUhvc3QgPSBoKCJzcGFu"
            "IiwgeyBjbGFzczogInNhLXBhc3RlIiB9KTsKICBjb25zdCBjcnVtYnMgPSBoKCJuYXYiLCB7IGNs"
            "YXNzOiAic2EtY3J1bWJzIiwgYXR0cnM6IHsgImFyaWEtbGFiZWwiOiAiRm9sZGVyIiB9IH0pOwog"
            "IGNvbnN0IHVwbG9hZHNIb3N0ID0gaCgiZGl2IiwgeyBjbGFzczogInNhLXVwbG9hZHMiLCBhdHRy"
            "czogeyAiYXJpYS1saXZlIjogInBvbGl0ZSIgfSB9KTsKICBjb25zdCBsaXN0SG9zdCA9IGgoImRp"
            "diIpOwogIGxldCBzaG93SGlkZGVuID0gcmVhZFNob3dIaWRkZW4oKTsKICBjb25zdCBoaWRkZW5C"
            "b3ggPSBoKCJpbnB1dCIsIHsgY2xhc3M6ICJsZy1jaGVjayIsIGF0dHJzOiB7IHR5cGU6ICJjaGVj"
            "a2JveCIsIGlkOiB1aWQoInNhLWhpZGRlbiIpIH0gfSk7CiAgaGlkZGVuQm94LmNoZWNrZWQgPSBz"
            "aG93SGlkZGVuOwogIGhpZGRlbkJveC5hZGRFdmVudExpc3RlbmVyKCJjaGFuZ2UiLCAoKSA9PiB7"
            "CiAgICBzaG93SGlkZGVuID0gaGlkZGVuQm94LmNoZWNrZWQ7CiAgICB0cnkgeyBsb2NhbFN0b3Jh"
            "Z2Uuc2V0SXRlbShISURERU5fS0VZLCBzaG93SGlkZGVuID8gIjEiIDogIjAiKTsgfSBjYXRjaCB7"
            "IC8qIHByaXZhdGUgbW9kZTogdGhpcyBwYWdlIG9ubHkgKi8gfQogICAgaWYgKGRhdGEgJiYgZGF0"
            "YS5wYXRoID09PSBwYXRoKSByZW5kZXJMaXN0KCk7ICAvLyBub3Qgb3ZlciBhbiBlcnJvciBjYXJk"
            "IGZvciBhbm90aGVyIGZvbGRlcgogIH0pOwogIC8vIEhvdyB0byByZWFjaCB0aGUgbWVudSwgd29y"
            "ZGVkIGZvciB0aGUgZGV2aWNlIChDU1Mgc2hvd3Mgb25lKTogdG91Y2ggZmlyc3Qgb24gcGhvbmVz"
            "LgogIGNvbnN0IGhpbnQgPSBoKCJwIiwgeyBjbGFzczogInNhLWZpbGVzLWhpbnQgbGctbXV0ZWQg"
            "bGctc21hbGwiIH0sIFsKICAgIGgoInNwYW4iLCB7IGNsYXNzOiAic2EtaGludC10b3VjaCIsIHRl"
            "eHQ6ICJQcmVzcyBhbmQgaG9sZCBhbiBpdGVtIGZvciBtb3JlLiIgfSksCiAgICBoKCJzcGFuIiwg"
            "eyBjbGFzczogInNhLWhpbnQtbW91c2UiLCB0ZXh0OiAiUmlnaHQtY2xpY2sgYW4gaXRlbSBmb3Ig"
            "bW9yZSAoU2hpZnQrRjEwIGZyb20gdGhlIGtleWJvYXJkKS4iIH0pLAogIF0pOwogIGNvbnN0IHRv"
            "b2xzID0gaCgiZGl2IiwgeyBjbGFzczogInNhLWZpbGVzLXRvb2xzIiB9LCBbCiAgICBoaW50LAog"
            "ICAgaCgibGFiZWwiLCB7IGNsYXNzOiAic2EtY2hlY2siLCBhdHRyczogeyBmb3I6IGhpZGRlbkJv"
            "eC5pZCB9IH0sIFtoaWRkZW5Cb3gsIGgoInNwYW4iLCB7IHRleHQ6ICJTaG93IGhpZGRlbiBmaWxl"
            "cyIgfSldKSwKICBdKTsKICBjb25zdCBkcm9wWm9uZSA9IGgoImRpdiIsIHsgY2xhc3M6ICJzYS1k"
            "cm9wIiB9LCBbbGlzdEhvc3RdKTsKICBwYWdlLmNsYXNzTGlzdC5hZGQoInNhLWZpbGVzLXBhZ2Ui"
            "KTsKICBwYWdlLmFwcGVuZCgKICAgIGgoImhlYWRlciIsIHsgY2xhc3M6ICJzYS1wYWdlLWhlYWQi"
            "IH0sIFsKICAgICAgaCgiaDEiLCB7IGNsYXNzOiAic2EtcGFnZS10aXRsZSIsIHRleHQ6ICJGaWxl"
            "cyIgfSksCiAgICAgIGgoImRpdiIsIHsgY2xhc3M6ICJzYS1oZWFkLWFjdGlvbnMiIH0sIFtwYXN0"
            "ZUhvc3QsIGZpbGVCdG4sIGZvbGRlckJ0biwgdXBsb2FkQnRuXSksCiAgICBdKSwKICAgIGNydW1i"
            "cywKICAgIHRvb2xzLAogICAgdXBsb2Fkc0hvc3QsCiAgICBkcm9wWm9uZSwKICAgIHBpY2tlciwK"
            "ICApOwoKICAvLyBEcmFnIGFuZCBkcm9wOiBmaWxlcyBkcm9wcGVkIGFueXdoZXJlIG9uIHRoZSBs"
            "aXN0IGdvIGludG8gdGhlIGN1cnJlbnQgZm9sZGVyLgogIGxldCBkcmFnRGVwdGggPSAwOwogIGRy"
            "b3Bab25lLmFkZEV2ZW50TGlzdGVuZXIoImRyYWdlbnRlciIsIChldmVudCkgPT4gewogICAgaWYg"
            "KCFoYXNGaWxlcyhldmVudCkpIHJldHVybjsKICAgIGV2ZW50LnByZXZlbnREZWZhdWx0KCk7CiAg"
            "ICBkcmFnRGVwdGggKz0gMTsKICAgIGRyb3Bab25lLmNsYXNzTGlzdC5hZGQoInNhLWRyb3Atb3Zl"
            "ciIpOwogIH0pOwogIGRyb3Bab25lLmFkZEV2ZW50TGlzdGVuZXIoImRyYWdvdmVyIiwgKGV2ZW50"
            "KSA9PiB7CiAgICBpZiAoIWhhc0ZpbGVzKGV2ZW50KSkgcmV0dXJuOwogICAgZXZlbnQucHJldmVu"
            "dERlZmF1bHQoKTsKICAgIGV2ZW50LmRhdGFUcmFuc2Zlci5kcm9wRWZmZWN0ID0gImNvcHkiOwog"
            "IH0pOwogIGRyb3Bab25lLmFkZEV2ZW50TGlzdGVuZXIoImRyYWdsZWF2ZSIsICgpID0+IHsKICAg"
            "IGRyYWdEZXB0aCA9IE1hdGgubWF4KDAsIGRyYWdEZXB0aCAtIDEpOwogICAgaWYgKCFkcmFnRGVw"
            "dGgpIGRyb3Bab25lLmNsYXNzTGlzdC5yZW1vdmUoInNhLWRyb3Atb3ZlciIpOwogIH0pOwogIGRy"
            "b3Bab25lLmFkZEV2ZW50TGlzdGVuZXIoImRyb3AiLCAoZXZlbnQpID0+IHsKICAgIGlmICghaGFz"
            "RmlsZXMoZXZlbnQpKSByZXR1cm47CiAgICBldmVudC5wcmV2ZW50RGVmYXVsdCgpOwogICAgZHJh"
            "Z0RlcHRoID0gMDsKICAgIGRyb3Bab25lLmNsYXNzTGlzdC5yZW1vdmUoInNhLWRyb3Atb3ZlciIp"
            "OwogICAgY29uc3QgZmlsZXMgPSBBcnJheS5mcm9tKGV2ZW50LmRhdGFUcmFuc2Zlci5maWxlcyB8"
            "fCBbXSk7CiAgICBpZiAoZmlsZXMubGVuZ3RoKSB1cGxvYWRBbGwoZmlsZXMpOwogIH0pOwogIGZ1"
            "bmN0aW9uIGhhc0ZpbGVzKGV2ZW50KSB7CiAgICByZXR1cm4gISEoZXZlbnQuZGF0YVRyYW5zZmVy"
            "ICYmIEFycmF5LmZyb20oZXZlbnQuZGF0YVRyYW5zZmVyLnR5cGVzIHx8IFtdKS5pbmNsdWRlcygi"
            "RmlsZXMiKSk7CiAgfQoKICBmdW5jdGlvbiBidXR0b24oeyBsYWJlbCwgaWNvbk5hbWUsIHByaW1h"
            "cnksIGRhbmdlciB9KSB7CiAgICBjb25zdCBjbHMgPSBbImxnLWJ0biIsIHByaW1hcnkgPyAibGct"
            "YnRuLXByaW1hcnkiIDogIiIsIGRhbmdlciA/ICJsZy1idG4tZGFuZ2VyIiA6ICIiXS5maWx0ZXIo"
            "Qm9vbGVhbikuam9pbigiICIpOwogICAgcmV0dXJuIGgoImJ1dHRvbiIsIHsgY2xhc3M6IGNscywg"
            "YXR0cnM6IHsgdHlwZTogImJ1dHRvbiIgfSB9LCBbaWNvbk5hbWUgPyBpY29uKGljb25OYW1lKSA6"
            "IG51bGwsIGgoInNwYW4iLCB7IHRleHQ6IGxhYmVsIH0pXSk7CiAgfQoKICAvLyAtLS0tIGxvYWRp"
            "bmcgYW5kIHRoZSBsaXN0IC0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLQogIGFzeW5jIGZ1bmN0aW9uIGxvYWQodGFyZ2V0"
            "ID0gcGF0aCwgeyBxdWlldCB9ID0ge30pIHsKICAgIGNvbnN0IHNlcSA9ICsrbG9hZFNlcTsKICAg"
            "IGlmICghcXVpZXQpIGxpc3RIb3N0LnJlcGxhY2VDaGlsZHJlbihoKCJzZWN0aW9uIiwgeyBjbGFz"
            "czogImxnLWNhcmQiIH0sIFtzdGF0ZSh7IGtpbmQ6ICJsb2FkaW5nIiwgdGl0bGU6ICJMb2FkaW5n"
            "4oCmIiB9KV0pKTsKICAgIGxldCBib2R5OwogICAgdHJ5IHsKICAgICAgYm9keSA9IGF3YWl0IGZp"
            "bGVzQXBpLmxpc3QodGFyZ2V0KTsKICAgIH0gY2F0Y2ggKGVycikgewogICAgICBpZiAoZGVzdHJv"
            "eWVkIHx8IHNlcSAhPT0gbG9hZFNlcSkgcmV0dXJuOwogICAgICBjb25zdCByZXRyeSA9IGgoImJ1"
            "dHRvbiIsIHsgY2xhc3M6ICJsZy1idG4iLCB0ZXh0OiAiVHJ5IGFnYWluIiwgYXR0cnM6IHsgdHlw"
            "ZTogImJ1dHRvbiIgfSB9KTsKICAgICAgcmV0cnkuYWRkRXZlbnRMaXN0ZW5lcigiY2xpY2siLCAo"
            "KSA9PiBsb2FkKHRhcmdldCkpOwogICAgICBjb25zdCBhY3Rpb25zID0gW3JldHJ5XTsKICAgICAg"
            "aWYgKHRhcmdldCkgewogICAgICAgIGNvbnN0IHRvcCA9IGgoImJ1dHRvbiIsIHsgY2xhc3M6ICJs"
            "Zy1idG4iLCB0ZXh0OiAiR28gdG8gdGhlIHRvcCBmb2xkZXIiLCBhdHRyczogeyB0eXBlOiAiYnV0"
            "dG9uIiB9IH0pOwogICAgICAgIHRvcC5hZGRFdmVudExpc3RlbmVyKCJjbGljayIsICgpID0+IGxv"
            "YWQoIiIpKTsKICAgICAgICBhY3Rpb25zLnB1c2godG9wKTsKICAgICAgfQogICAgICBwYXRoID0g"
            "dGFyZ2V0OwogICAgICBkYXRhID0gbnVsbDsgIC8vIHRoZSBvbGQgbGlzdGluZyBtdXN0IG5ldmVy"
            "IGJlIGRyYXduLCBvciBhY3RlZCBvbiwgdW5kZXIgdGhpcyBwYXRoCiAgICAgIHJlbmRlckNydW1i"
            "cygpOwogICAgICBsaXN0SG9zdC5yZXBsYWNlQ2hpbGRyZW4oaCgic2VjdGlvbiIsIHsgY2xhc3M6"
            "ICJsZy1jYXJkIiB9LCBbc3RhdGUoeyBraW5kOiAiZXJyb3IiLCB0aXRsZTogIkNvdWxkbid0IG9w"
            "ZW4gdGhpcyBmb2xkZXIiLCB0ZXh0OiBkZXNjcmliZShlcnIpLCBhY3Rpb25zIH0pXSkpOwogICAg"
            "ICByZXR1cm47CiAgICB9CiAgICBpZiAoZGVzdHJveWVkIHx8IHNlcSAhPT0gbG9hZFNlcSkgcmV0"
            "dXJuOwogICAgZGF0YSA9IGJvZHk7CiAgICBwYXRoID0gYm9keS5wYXRoOwogICAgcmVuZGVyQ3J1"
            "bWJzKCk7CiAgICByZW5kZXJMaXN0KCk7CiAgfQoKICBmdW5jdGlvbiByZW5kZXJDcnVtYnMoKSB7"
            "CiAgICBjb25zdCBwYXJ0cyA9IHBhdGggPyBwYXRoLnNwbGl0KCIvIikgOiBbXTsKICAgIGNvbnN0"
            "IGl0ZW1zID0gW3sgbGFiZWw6ICJIb21lIiwgcGF0aDogIiIgfV07CiAgICBwYXJ0cy5mb3JFYWNo"
            "KChwYXJ0LCBpKSA9PiBpdGVtcy5wdXNoKHsgbGFiZWw6IHBhcnQsIHBhdGg6IHBhcnRzLnNsaWNl"
            "KDAsIGkgKyAxKS5qb2luKCIvIikgfSkpOwogICAgY3J1bWJzLnJlcGxhY2VDaGlsZHJlbihoKCJv"
            "bCIsIHt9LCBpdGVtcy5tYXAoKGl0ZW0sIGkpID0+IHsKICAgICAgY29uc3QgbGFzdCA9IGkgPT09"
            "IGl0ZW1zLmxlbmd0aCAtIDE7CiAgICAgIGlmIChsYXN0KSByZXR1cm4gaCgibGkiLCB7fSwgW2go"
            "InNwYW4iLCB7IGNsYXNzOiAic2EtY3J1bWItY3VycmVudCIsIHRleHQ6IGl0ZW0ubGFiZWwsIGF0"
            "dHJzOiB7ICJhcmlhLWN1cnJlbnQiOiAibG9jYXRpb24iIH0gfSldKTsKICAgICAgY29uc3QgbGlu"
            "ayA9IGgoImJ1dHRvbiIsIHsgY2xhc3M6ICJzYS1jcnVtYiIsIHRleHQ6IGl0ZW0ubGFiZWwsIGF0"
            "dHJzOiB7IHR5cGU6ICJidXR0b24iIH0gfSk7CiAgICAgIGxpbmsuYWRkRXZlbnRMaXN0ZW5lcigi"
            "Y2xpY2siLCAoKSA9PiBsb2FkKGl0ZW0ucGF0aCkpOwogICAgICByZXR1cm4gaCgibGkiLCB7fSwg"
            "W2xpbmtdKTsKICAgIH0pKSk7CiAgfQoKICBmdW5jdGlvbiByZW5kZXJMaXN0KCkgewogICAgY29u"
            "c3QgYWxsID0gKGRhdGEgJiYgQXJyYXkuaXNBcnJheShkYXRhLmVudHJpZXMpKSA/IGRhdGEuZW50"
            "cmllcyA6IFtdOwogICAgY29uc3QgZW50cmllcyA9IHNob3dIaWRkZW4gPyBhbGwgOiBhbGwuZmls"
            "dGVyKChlKSA9PiAhaXNIaWRkZW4oU3RyaW5nKGUubmFtZSkpKTsKICAgIGlmICghZW50cmllcy5s"
            "ZW5ndGggJiYgYWxsLmxlbmd0aCkgewogICAgICBsaXN0SG9zdC5yZXBsYWNlQ2hpbGRyZW4oaCgi"
            "c2VjdGlvbiIsIHsgY2xhc3M6ICJsZy1jYXJkIiB9LCBbCiAgICAgICAgc3RhdGUoeyBraW5kOiAi"
            "ZW1wdHkiLCBpY29uTmFtZTogImV5ZSIsIHRpdGxlOiAiT25seSBoaWRkZW4gZmlsZXMgaGVyZSIs"
            "IHRleHQ6ICJUaWNrIFNob3cgaGlkZGVuIGZpbGVzIHRvIHNlZSB0aGVtLiIgfSksCiAgICAgIF0p"
            "KTsKICAgICAgcmV0dXJuOwogICAgfQogICAgaWYgKCFlbnRyaWVzLmxlbmd0aCkgewogICAgICBs"
            "aXN0SG9zdC5yZXBsYWNlQ2hpbGRyZW4oaCgic2VjdGlvbiIsIHsgY2xhc3M6ICJsZy1jYXJkIiB9"
            "LCBbCiAgICAgICAgc3RhdGUoeyBraW5kOiAiZW1wdHkiLCBpY29uTmFtZTogImZvbGRlciIsIHRp"
            "dGxlOiAiVGhpcyBmb2xkZXIgaXMgZW1wdHkiLCB0ZXh0OiAiRHJvcCBmaWxlcyBoZXJlLCBvciB1"
            "c2UgVXBsb2FkIG9yIE5ldyBmb2xkZXIuIiB9KSwKICAgICAgXSkpOwogICAgICByZXR1cm47CiAg"
            "ICB9CiAgICBsaXN0SG9zdC5yZXBsYWNlQ2hpbGRyZW4oCiAgICAgIGgoInNlY3Rpb24iLCB7IGNs"
            "YXNzOiAibGctY2FyZCBzYS1maWxlcy1jYXJkIiB9LCBbCiAgICAgICAgaCgidWwiLCB7IGNsYXNz"
            "OiAic2EtZmlsZXMiLCBhdHRyczogeyAiYXJpYS1sYWJlbCI6ICJGaWxlcyBhbmQgZm9sZGVycyIg"
            "fSB9LCBlbnRyaWVzLm1hcChyb3cpKSwKICAgICAgXSksCiAgICAgIC8vIFRoZSBlbXB0eSBzcGFj"
            "ZSB1bmRlciB0aGUgbGlzdDogcmlnaHQtY2xpY2sgaGVyZSBmb3IgdGhlIGZvbGRlcidzIG93biBt"
            "ZW51LgogICAgICBoKCJkaXYiLCB7IGNsYXNzOiAic2EtZmlsZXMtYmVsb3ciLCBhdHRyczogeyAi"
            "YXJpYS1oaWRkZW4iOiAidHJ1ZSIgfSB9KSwKICAgICk7CiAgfQoKICBmdW5jdGlvbiBtZXRhKGUp"
            "IHsKICAgIGNvbnN0IHdoZW4gPSB0eXBlb2YgZS5tdGltZSA9PT0gIm51bWJlciIgPyB3aGVuRm10"
            "LmZvcm1hdChuZXcgRGF0ZShlLm10aW1lICogMTAwMCkpIDogIiI7CiAgICBpZiAoZS50eXBlID09"
            "PSAiZmlsZSIpIHJldHVybiBgJHtieXRlcyhlLnNpemUpfSDCtyAke3doZW59YDsKICAgIHJldHVy"
            "biBgJHtUWVBFX1dPUkRbZS50eXBlXSB8fCAiSXRlbSJ9IMK3ICR7d2hlbn1gOwogIH0KCiAgZnVu"
            "Y3Rpb24gcm93KGUpIHsKICAgIGNvbnN0IG5hbWUgPSBTdHJpbmcoZS5uYW1lKTsKICAgIGNvbnN0"
            "IG1haW4gPSBoKCJidXR0b24iLCB7IGNsYXNzOiAic2EtZmlsZS1uYW1lIiwgYXR0cnM6IHsgdHlw"
            "ZTogImJ1dHRvbiIgfSB9LCBbCiAgICAgIGljb24oZS50eXBlID09PSAiZmlsZSIgPyBmaWxlSWNv"
            "bihuYW1lKSA6IFRZUEVfSUNPTltlLnR5cGVdIHx8ICJmaWxlIiwgYHNhLWZpbGUtaSBzYS1maWxl"
            "LSR7ZS50eXBlfWApLAogICAgICBoKCJzcGFuIiwgeyBjbGFzczogInNhLWZpbGUtdGV4dCIgfSwg"
            "WwogICAgICAgIGgoInNwYW4iLCB7IGNsYXNzOiAic2EtZmlsZS1sYWJlbCIsIHRleHQ6IG5hbWUg"
            "fSksCiAgICAgICAgaCgic3BhbiIsIHsgY2xhc3M6ICJzYS1maWxlLW1ldGEgbGctbXV0ZWQgbGct"
            "c21hbGwiLCB0ZXh0OiBtZXRhKGUpIH0pLAogICAgICBdKSwKICAgIF0pOwogICAgY29uc3QgbGkg"
            "PSBoKCJsaSIsIHsgY2xhc3M6ICJzYS1maWxlIiwgYXR0cnM6IHsgImRhdGEtbmFtZSI6IG5hbWUs"
            "ICJkYXRhLXR5cGUiOiBlLnR5cGUgfSB9LCBbbWFpbl0pOwogICAgbWFpbi5hZGRFdmVudExpc3Rl"
            "bmVyKCJjbGljayIsICgpID0+IHsKICAgICAgaWYgKGUudHlwZSA9PT0gImRpciIpIGxvYWQoam9p"
            "bihwYXRoLCBuYW1lKSk7CiAgICAgIGVsc2UgaWYgKGUudHlwZSA9PT0gImZpbGUiICYmIGVkaXRh"
            "YmxlKGUpKSBlZGl0KGUsIG1haW4pOwogICAgICAvLyBOb3RoaW5nIHRvIG9wZW4gZGlyZWN0bHk6"
            "IG9mZmVyIHdoYXQgY2FuIGJlIGRvbmUuIEFmdGVyIHRoaXMgY2xpY2ssIG9yIHRoZSBtZW51J3Mg"
            "b3duCiAgICAgIC8vICJjbGljayBvdXRzaWRlIiBoYW5kbGluZyB3b3VsZCBjbG9zZSBpdCBzdHJh"
            "aWdodCBhd2F5LgogICAgICBlbHNlIHNldFRpbWVvdXQoKCkgPT4gbWVudS5vcGVuQXQobGkpLCAw"
            "KTsKICAgIH0pOwogICAgaWYgKGUudHlwZSA9PT0gImRpciIpIG1haW4uc2V0QXR0cmlidXRlKCJh"
            "cmlhLWxhYmVsIiwgYE9wZW4gZm9sZGVyICR7bmFtZX1gKTsKICAgIGlmIChoZWxkICYmIGhlbGQu"
            "bW9kZSA9PT0gImN1dCIgJiYgaGVsZC5wYXRoID09PSBqb2luKHBhdGgsIG5hbWUpKSBsaS5jbGFz"
            "c0xpc3QuYWRkKCJzYS1maWxlLWN1dCIpOwogICAgcmV0dXJuIGxpOwogIH0KCiAgLy8gVGhlIGVu"
            "dHJ5IGEgcm93IHN0YW5kcyBmb3IsIGZyb20gdGhlIG9wZW4gbGlzdGluZy4KICBmdW5jdGlvbiBl"
            "bnRyeU9mKHJvd0VsKSB7CiAgICBpZiAoIXJvd0VsIHx8ICFkYXRhIHx8IGRhdGEucGF0aCAhPT0g"
            "cGF0aCB8fCAhQXJyYXkuaXNBcnJheShkYXRhLmVudHJpZXMpKSByZXR1cm4gbnVsbDsKICAgIHJl"
            "dHVybiBkYXRhLmVudHJpZXMuZmluZCgoZW4pID0+IFN0cmluZyhlbi5uYW1lKSA9PT0gcm93RWwu"
            "ZGF0YXNldC5uYW1lKSB8fCBudWxsOwogIH0KCiAgY29uc3QgZWRpdGFibGUgPSAoZSkgPT4gZWRp"
            "dG9yICYmIGUudHlwZSA9PT0gImZpbGUiICYmIGUuc2l6ZSA8PSBNQVhfVEVYVF9CWVRFUzsKCiAg"
            "Ly8gLS0tLSBkaWFsb2dzIC0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0KICBmdW5jdGlvbiBvcGVu"
            "KGRpYWxvZywgdHJpZ2dlcikgewogICAgZG9jdW1lbnQuYm9keS5hcHBlbmQoZGlhbG9nKTsKICAg"
            "IG92ZXJsYXlzLmFkZChkaWFsb2cpOwogICAgTGFkYUdsYXNzLm92ZXJsYXkub3BlbihkaWFsb2cs"
            "IHsKICAgICAgdHJpZ2dlcjogdHJpZ2dlciB8fCBkb2N1bWVudC5hY3RpdmVFbGVtZW50LAogICAg"
            "ICBtb2RhbDogdHJ1ZSwKICAgICAgb25DbG9zZTogKCkgPT4gewogICAgICAgIG92ZXJsYXlzLmRl"
            "bGV0ZShkaWFsb2cpOwogICAgICAgIGRpYWxvZy5yZW1vdmUoKTsKICAgICAgfSwKICAgIH0pOwog"
            "IH0KICBjb25zdCBjbG9zZSA9IChkaWFsb2cpID0+IExhZGFHbGFzcy5vdmVybGF5LmNsb3NlKGRp"
            "YWxvZywgIiIpOwoKICBmdW5jdGlvbiBtb2RhbCh0aXRsZSwgYm9keSwgZm9vdGVyKSB7CiAgICBj"
            "b25zdCB0aXRsZUlkID0gdWlkKCJzYS1mZGxnIik7CiAgICBjb25zdCBkaWFsb2cgPSBoKCJkaWFs"
            "b2ciLCB7IGNsYXNzOiAibGctbW9kYWwgc2EtZmlsZXMtbW9kYWwiLCBhdHRyczogeyAiYXJpYS1s"
            "YWJlbGxlZGJ5IjogdGl0bGVJZCB9IH0sIFsKICAgICAgaCgiaDIiLCB7IGNsYXNzOiAibGctbW9k"
            "YWwtdGl0bGUiLCB0ZXh0OiB0aXRsZSwgYXR0cnM6IHsgaWQ6IHRpdGxlSWQgfSB9KSwKICAgICAg"
            "aCgiZGl2IiwgeyBjbGFzczogImxnLW1vZGFsLWJvZHkgc2EtbW9kYWwtYm9keSIgfSwgYm9keSks"
            "CiAgICAgIGZvb3RlciA/IGgoImRpdiIsIHsgY2xhc3M6ICJsZy1tb2RhbC1hY3Rpb25zIiB9LCBm"
            "b290ZXIpIDogbnVsbCwKICAgIF0pOwogICAgcmV0dXJuIGRpYWxvZzsKICB9CgogIC8vIEEgZm9y"
            "bSB3aXRoIG9uZSB0ZXh0IGZpZWxkOiBDYW5jZWwgYW5kIGEgc3VibWl0IGJ1dHRvbiBydW5uaW5n"
            "IHN1Ym1pdCh2YWx1ZSkgKHRydWUgY2xvc2VzKS4KICBmdW5jdGlvbiBhc2tOYW1lKHsgdGl0bGUs"
            "IGxhYmVsLCB2YWx1ZSwgY29uZmlybUxhYmVsLCBzdWJtaXQsIHRyaWdnZXIgfSkgewogICAgY29u"
            "c3QgaW5wdXQgPSBoKCJpbnB1dCIsIHsgY2xhc3M6ICJsZy1pbnB1dCIsIGF0dHJzOiB7IHR5cGU6"
            "ICJ0ZXh0IiwgaWQ6IHVpZCgic2EtbmFtZSIpLCBhdXRvY29tcGxldGU6ICJvZmYiLCBhdXRvY2Fw"
            "aXRhbGl6ZTogIm9mZiIsIHNwZWxsY2hlY2s6ICJmYWxzZSIsIHJlcXVpcmVkOiB0cnVlIH0gfSk7"
            "CiAgICBpbnB1dC52YWx1ZSA9IHZhbHVlIHx8ICIiOwogICAgY29uc3QgZXJyID0gaCgicCIsIHsg"
            "Y2xhc3M6ICJsZy1maWVsZC1lcnJvciBzYS1maWVsZC1lcnJvciIsIGF0dHJzOiB7IGlkOiBgJHtp"
            "bnB1dC5pZH0tZXJyYCB9IH0pOwogICAgY29uc3QgY2FuY2VsID0gaCgiYnV0dG9uIiwgeyBjbGFz"
            "czogImxnLWJ0biIsIHRleHQ6ICJDYW5jZWwiLCBhdHRyczogeyB0eXBlOiAiYnV0dG9uIiwgImRh"
            "dGEtbGctY2xvc2UiOiB0cnVlLCB2YWx1ZTogImNhbmNlbCIgfSB9KTsKICAgIGNvbnN0IG9rID0g"
            "aCgiYnV0dG9uIiwgeyBjbGFzczogImxnLWJ0biBsZy1idG4tcHJpbWFyeSIsIHRleHQ6IGNvbmZp"
            "cm1MYWJlbCwgYXR0cnM6IHsgdHlwZTogInN1Ym1pdCIgfSB9KTsKICAgIGNvbnN0IHRpdGxlSWQg"
            "PSB1aWQoInNhLWZkbGciKTsKICAgIGNvbnN0IGZvcm0gPSBoKCJmb3JtIiwgeyBhdHRyczogeyBu"
            "b3ZhbGlkYXRlOiB0cnVlIH0gfSwgWwogICAgICBoKCJoMiIsIHsgY2xhc3M6ICJsZy1tb2RhbC10"
            "aXRsZSIsIHRleHQ6IHRpdGxlLCBhdHRyczogeyBpZDogdGl0bGVJZCB9IH0pLAogICAgICBoKCJk"
            "aXYiLCB7IGNsYXNzOiAibGctbW9kYWwtYm9keSBzYS1tb2RhbC1ib2R5IiB9LCBbCiAgICAgICAg"
            "aCgiZGl2IiwgeyBjbGFzczogImxnLWZpZWxkIiB9LCBbaCgibGFiZWwiLCB7IHRleHQ6IGxhYmVs"
            "LCBhdHRyczogeyBmb3I6IGlucHV0LmlkIH0gfSksIGlucHV0LCBlcnJdKSwKICAgICAgXSksCiAg"
            "ICAgIGgoImRpdiIsIHsgY2xhc3M6ICJsZy1tb2RhbC1hY3Rpb25zIiB9LCBbY2FuY2VsLCBva10p"
            "LAogICAgXSk7CiAgICBjb25zdCBkaWFsb2cgPSBoKCJkaWFsb2ciLCB7IGNsYXNzOiAibGctbW9k"
            "YWwgc2EtZmlsZXMtbW9kYWwiLCBhdHRyczogeyAiYXJpYS1sYWJlbGxlZGJ5IjogdGl0bGVJZCB9"
            "IH0sIFtmb3JtXSk7CiAgICBsZXQgYnVzeSA9IGZhbHNlOwogICAgZm9ybS5hZGRFdmVudExpc3Rl"
            "bmVyKCJzdWJtaXQiLCBhc3luYyAoZXZlbnQpID0+IHsKICAgICAgZXZlbnQucHJldmVudERlZmF1"
            "bHQoKTsKICAgICAgaWYgKGJ1c3kpIHJldHVybjsKICAgICAgY29uc3QgdiA9IGlucHV0LnZhbHVl"
            "OwogICAgICBjb25zdCBwcm9ibGVtID0gbmFtZVByb2JsZW0odik7CiAgICAgIGlmIChwcm9ibGVt"
            "KSB7CiAgICAgICAgZXJyLnRleHRDb250ZW50ID0gcHJvYmxlbTsKICAgICAgICBpbnB1dC5zZXRB"
            "dHRyaWJ1dGUoImFyaWEtaW52YWxpZCIsICJ0cnVlIik7CiAgICAgICAgaW5wdXQuc2V0QXR0cmli"
            "dXRlKCJhcmlhLWRlc2NyaWJlZGJ5IiwgZXJyLmlkKTsKICAgICAgICBpbnB1dC5mb2N1cygpOwog"
            "ICAgICAgIHJldHVybjsKICAgICAgfQogICAgICBidXN5ID0gdHJ1ZTsKICAgICAgb2suc2V0QXR0"
            "cmlidXRlKCJhcmlhLWJ1c3kiLCAidHJ1ZSIpOwogICAgICB0cnkgewogICAgICAgIGNvbnN0IG1l"
            "c3NhZ2UgPSBhd2FpdCBzdWJtaXQodik7CiAgICAgICAgaWYgKG1lc3NhZ2UpIHsKICAgICAgICAg"
            "IGVyci50ZXh0Q29udGVudCA9IG1lc3NhZ2U7CiAgICAgICAgICBpbnB1dC5zZXRBdHRyaWJ1dGUo"
            "ImFyaWEtaW52YWxpZCIsICJ0cnVlIik7CiAgICAgICAgICBpbnB1dC5zZXRBdHRyaWJ1dGUoImFy"
            "aWEtZGVzY3JpYmVkYnkiLCBlcnIuaWQpOwogICAgICAgICAgaW5wdXQuZm9jdXMoKTsKICAgICAg"
            "ICB9IGVsc2UgewogICAgICAgICAgY2xvc2UoZGlhbG9nKTsKICAgICAgICB9CiAgICAgIH0gZmlu"
            "YWxseSB7CiAgICAgICAgYnVzeSA9IGZhbHNlOwogICAgICAgIG9rLnJlbW92ZUF0dHJpYnV0ZSgi"
            "YXJpYS1idXN5Iik7CiAgICAgIH0KICAgIH0pOwogICAgb3BlbihkaWFsb2csIHRyaWdnZXIpOwog"
            "ICAgaW5wdXQuZm9jdXMoKTsKICAgIGNvbnN0IGRvdCA9IGlucHV0LnZhbHVlLmxhc3RJbmRleE9m"
            "KCIuIik7CiAgICBpbnB1dC5zZXRTZWxlY3Rpb25SYW5nZSgwLCBkb3QgPiAwID8gZG90IDogaW5w"
            "dXQudmFsdWUubGVuZ3RoKTsKICB9CgogIGZ1bmN0aW9uIG5hbWVQcm9ibGVtKHYpIHsKICAgIGlm"
            "ICghdiB8fCAhdi50cmltKCkpIHJldHVybiAiRW50ZXIgYSBuYW1lLiI7CiAgICBpZiAodiA9PT0g"
            "Ii4iIHx8IHYgPT09ICIuLiIpIHJldHVybiAiVGhhdCBuYW1lIGlzbid0IGFsbG93ZWQuIjsKICAg"
            "IGlmICh2LmluY2x1ZGVzKCIvIikpIHJldHVybiAiQSBuYW1lIGNhbid0IGNvbnRhaW4gLy4iOwog"
            "ICAgaWYgKG5ldyBUZXh0RW5jb2RlcigpLmVuY29kZSh2KS5sZW5ndGggPiAyNTUpIHJldHVybiAi"
            "VGhhdCBuYW1lIGlzIHRvbyBsb25nLiI7CiAgICByZXR1cm4gIiI7CiAgfQoKICAvLyBSZXR1cm5z"
            "IHRoZSBlcnJvciB0ZXh0IHRvIHNob3cgaW4gdGhlIGZpZWxkLCBvciAiIiB3aGVuIGRvbmUuCiAg"
            "Y29uc3QgSElEREVOX05PVEUgPSAiSXQncyBoaWRkZW4uIFRpY2sgU2hvdyBoaWRkZW4gZmlsZXMg"
            "dG8gc2VlIGl0LiI7CiAgY29uc3QgaGlkZGVuTm90ZSA9IChuYW1lKSA9PiAoIXNob3dIaWRkZW4g"
            "JiYgaXNIaWRkZW4obmFtZSkgPyB7IGRlc2NyaXB0aW9uOiBISURERU5fTk9URSB9IDoge30pOwoK"
            "ICBhc3luYyBmdW5jdGlvbiBjaGFuZ2VkKHJ1biwgb2tUaXRsZSwgbmFtZSwgb25Eb25lKSB7CiAg"
            "ICB0cnkgewogICAgICBhd2FpdCBydW4oKTsKICAgIH0gY2F0Y2ggKGVycikgewogICAgICBpZiAo"
            "ZXJyIGluc3RhbmNlb2YgQXBpRXJyb3IgJiYgWyJleGlzdHMiLCAiYmFkX25hbWUiLCAiaXNfZm9s"
            "ZGVyIl0uaW5jbHVkZXMoZXJyLmNvZGUpKSByZXR1cm4gZXJyLm1lc3NhZ2U7CiAgICAgIHRvYXN0"
            "KCJUaGF0IGRpZG4ndCB3b3JrIiwgeyB0eXBlOiAiYmFkIiwgZGVzY3JpcHRpb246IGRlc2NyaWJl"
            "KGVycikgfSk7CiAgICAgIHJldHVybiAiIjsKICAgIH0KICAgIHRvYXN0KG9rVGl0bGUsIHsgdHlw"
            "ZTogIm9rIiwgLi4uaGlkZGVuTm90ZShuYW1lKSB9KTsKICAgIGF3YWl0IGxvYWQocGF0aCwgeyBx"
            "dWlldDogdHJ1ZSB9KTsKICAgIGlmIChvbkRvbmUpIG9uRG9uZSgpOwogICAgcmV0dXJuICIiOwog"
            "IH0KCiAgZnVuY3Rpb24gbmV3Rm9sZGVyKHRyaWdnZXIpIHsKICAgIGNvbnN0IGhlcmUgPSBwYXRo"
            "OwogICAgYXNrTmFtZSh7CiAgICAgIHRpdGxlOiAiTmV3IGZvbGRlciIsCiAgICAgIGxhYmVsOiAi"
            "TmFtZSIsCiAgICAgIGNvbmZpcm1MYWJlbDogIkNyZWF0ZSIsCiAgICAgIHRyaWdnZXIsCiAgICAg"
            "IHN1Ym1pdDogKG5hbWUpID0+IGNoYW5nZWQoKCkgPT4gZmlsZXNBcGkubWtkaXIoaGVyZSwgbmFt"
            "ZSksIGBGb2xkZXIgJHtuYW1lfSBjcmVhdGVkYCwgbmFtZSksCiAgICB9KTsKICB9CgogIGZ1bmN0"
            "aW9uIG5ld0ZpbGUodHJpZ2dlcikgewogICAgY29uc3QgaGVyZSA9IHBhdGg7CiAgICBhc2tOYW1l"
            "KHsKICAgICAgdGl0bGU6ICJOZXcgZmlsZSIsCiAgICAgIGxhYmVsOiAiTmFtZSIsCiAgICAgIGNv"
            "bmZpcm1MYWJlbDogIkNyZWF0ZSIsCiAgICAgIHRyaWdnZXIsCiAgICAgIHN1Ym1pdDogKG5hbWUp"
            "ID0+IGNoYW5nZWQoKCkgPT4gZmlsZXNBcGkubmV3RmlsZShoZXJlLCBuYW1lKSwgYCR7bmFtZX0g"
            "Y3JlYXRlZGAsIG5hbWUsICgpID0+IHsKICAgICAgICAvLyBhZnRlciB0aGUgbmFtZSBkaWFsb2cg"
            "aGFzIGNsb3NlZAogICAgICAgIGlmIChlZGl0b3IgJiYgaGVyZSA9PT0gcGF0aCkgc2V0VGltZW91"
            "dCgoKSA9PiBlZGl0KHsgbmFtZSwgdHlwZTogImZpbGUiLCBzaXplOiAwIH0sIGZpbGVCdG4pLCAw"
            "KTsKICAgICAgfSksCiAgICB9KTsKICB9CgogIGZ1bmN0aW9uIHJlbmFtZShlLCB0cmlnZ2VyKSB7"
            "CiAgICBjb25zdCBmcm9tID0gam9pbihwYXRoLCBlLm5hbWUpOwogICAgYXNrTmFtZSh7CiAgICAg"
            "IHRpdGxlOiBgUmVuYW1lICR7ZS5uYW1lfWAsCiAgICAgIGxhYmVsOiAiTmV3IG5hbWUiLAogICAg"
            "ICB2YWx1ZTogZS5uYW1lLAogICAgICBjb25maXJtTGFiZWw6ICJSZW5hbWUiLAogICAgICB0cmln"
            "Z2VyLAogICAgICBzdWJtaXQ6IChuYW1lKSA9PiAobmFtZSA9PT0gZS5uYW1lID8gUHJvbWlzZS5y"
            "ZXNvbHZlKCIiKSA6IGNoYW5nZWQoKCkgPT4gZmlsZXNBcGkucmVuYW1lKGZyb20sIG5hbWUpLCBg"
            "UmVuYW1lZCB0byAke25hbWV9YCwgbmFtZSkpLAogICAgfSk7CiAgfQoKICBmdW5jdGlvbiByZW1v"
            "dmUoZSwgdHJpZ2dlcikgewogICAgY29uc3QgdGFyZ2V0ID0gam9pbihwYXRoLCBlLm5hbWUpOwog"
            "ICAgY29uc3QgdGV4dCA9IGUudHlwZSA9PT0gImRpciIKICAgICAgPyBgRGVsZXRlIHRoZSBmb2xk"
            "ZXIgJHtlLm5hbWV9IGFuZCBldmVyeXRoaW5nIGluIGl0PyBUaGlzIGNhbid0IGJlIHVuZG9uZS5g"
            "CiAgICAgIDogZS50eXBlID09PSAibGluayIKICAgICAgICA/IGBEZWxldGUgdGhlIGxpbmsgJHtl"
            "Lm5hbWV9PyBXaGF0IGl0IHBvaW50cyB0byBzdGF5cy5gCiAgICAgICAgOiBgRGVsZXRlICR7ZS5u"
            "YW1lfT8gVGhpcyBjYW4ndCBiZSB1bmRvbmUuYDsKICAgIGNvbnN0IGNhbmNlbCA9IGgoImJ1dHRv"
            "biIsIHsgY2xhc3M6ICJsZy1idG4iLCB0ZXh0OiAiQ2FuY2VsIiwgYXR0cnM6IHsgdHlwZTogImJ1"
            "dHRvbiIsICJkYXRhLWxnLWNsb3NlIjogdHJ1ZSwgdmFsdWU6ICJjYW5jZWwiIH0gfSk7CiAgICBj"
            "b25zdCBvayA9IGgoImJ1dHRvbiIsIHsgY2xhc3M6ICJsZy1idG4gbGctYnRuLWRhbmdlciIsIHRl"
            "eHQ6ICJEZWxldGUiLCBhdHRyczogeyB0eXBlOiAiYnV0dG9uIiB9IH0pOwogICAgY29uc3QgZGlh"
            "bG9nID0gbW9kYWwoZS50eXBlID09PSAiZGlyIiA/IGBEZWxldGUgZm9sZGVyICR7ZS5uYW1lfWAg"
            "OiBgRGVsZXRlICR7ZS5uYW1lfWAsIFtoKCJwIiwgeyBjbGFzczogInNhLW1vZGFsLXRleHQiLCB0"
            "ZXh0IH0pXSwgW2NhbmNlbCwgb2tdKTsKICAgIG9rLmFkZEV2ZW50TGlzdGVuZXIoImNsaWNrIiwg"
            "YXN5bmMgKCkgPT4gewogICAgICBvay5zZXRBdHRyaWJ1dGUoImFyaWEtYnVzeSIsICJ0cnVlIik7"
            "CiAgICAgIG9rLmRpc2FibGVkID0gdHJ1ZTsKICAgICAgdHJ5IHsKICAgICAgICBhd2FpdCBmaWxl"
            "c0FwaS5yZW1vdmUodGFyZ2V0KTsKICAgICAgfSBjYXRjaCAoZXJyKSB7CiAgICAgICAgdG9hc3Qo"
            "YENvdWxkbid0IGRlbGV0ZSAke2UubmFtZX1gLCB7IHR5cGU6ICJiYWQiLCBkZXNjcmlwdGlvbjog"
            "ZGVzY3JpYmUoZXJyKSB9KTsKICAgICAgICBjbG9zZShkaWFsb2cpOwogICAgICAgIHJldHVybjsK"
            "ICAgICAgfQogICAgICBjbG9zZShkaWFsb2cpOwogICAgICB0b2FzdChgJHtlLm5hbWV9IGRlbGV0"
            "ZWRgLCB7IHR5cGU6ICJvayIgfSk7CiAgICAgIGxvYWQocGF0aCwgeyBxdWlldDogdHJ1ZSB9KTsK"
            "ICAgIH0pOwogICAgb3BlbihkaWFsb2csIHRyaWdnZXIpOwogICAgY2FuY2VsLmZvY3VzKCk7CiAg"
            "fQoKICBmdW5jdGlvbiBlZGl0KGUsIHRyaWdnZXIpIHsKICAgIGVkaXRvcnMuYWRkKG9wZW5FZGl0"
            "b3IoeyBwYXRoOiBqb2luKHBhdGgsIGUubmFtZSksIG5hbWU6IGUubmFtZSwgdHJpZ2dlciwgb25T"
            "YXZlZDogKCkgPT4gbG9hZChwYXRoLCB7IHF1aWV0OiB0cnVlIH0pIH0pKTsKICB9CgogIC8vIC0t"
            "LS0gdGhlIGNvbnRleHQgbWVudSAtLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0KICBmdW5jdGlvbiBkb3dubG9hZChlKSB7"
            "CiAgICBjb25zdCBhID0gaCgiYSIsIHsgYXR0cnM6IHsgaHJlZjogZmlsZXNBcGkuZG93bmxvYWRV"
            "cmwoam9pbihwYXRoLCBlLm5hbWUpKSwgZG93bmxvYWQ6IGUubmFtZSB9IH0pOwogICAgZG9jdW1l"
            "bnQuYm9keS5hcHBlbmQoYSk7CiAgICBhLmNsaWNrKCk7CiAgICBhLnJlbW92ZSgpOwogIH0KCiAg"
            "ZnVuY3Rpb24gbWVudUl0ZW1zKHJvd0VsKSB7CiAgICBjb25zdCBlID0gZW50cnlPZihyb3dFbCk7"
            "CiAgICBjb25zdCB0cmlnZ2VyID0gcm93RWwgPyByb3dFbC5xdWVyeVNlbGVjdG9yKCJidXR0b24i"
            "KSA6IG51bGw7CiAgICBjb25zdCBwYXN0ZUhlcmUgPSBoZWxkID8gW3sgbGFiZWw6IGBQYXN0ZSAk"
            "e2hlbGQubmFtZX1gLCBpY29uOiAicGFzdGUiLCBydW46ICgpID0+IHBhc3RlKHBhdGgpIH1dIDog"
            "W107CiAgICBpZiAoIWUpIHsKICAgICAgcmV0dXJuIFsKICAgICAgICB7IGxhYmVsOiAiTmV3IGZp"
            "bGUiLCBpY29uOiAiZmlsZSIsIHJ1bjogKCkgPT4gbmV3RmlsZShmaWxlQnRuKSB9LAogICAgICAg"
            "IHsgbGFiZWw6ICJOZXcgZm9sZGVyIiwgaWNvbjogInBsdXMiLCBydW46ICgpID0+IG5ld0ZvbGRl"
            "cihmb2xkZXJCdG4pIH0sCiAgICAgICAgeyBsYWJlbDogIlVwbG9hZCIsIGljb246ICJ1cGxvYWQi"
            "LCBydW46ICgpID0+IHBpY2tlci5jbGljaygpIH0sCiAgICAgICAgLi4ucGFzdGVIZXJlLAogICAg"
            "ICAgIHsgbGFiZWw6ICJSZWZyZXNoIiwgaWNvbjogInJlZnJlc2giLCBydW46ICgpID0+IGxvYWQo"
            "cGF0aCkgfSwKICAgICAgXTsKICAgIH0KICAgIGNvbnN0IGF0ID0gam9pbihwYXRoLCBlLm5hbWUp"
            "OwogICAgY29uc3QgaG9sZCA9IChtb2RlKSA9PiAoeyBsYWJlbDogbW9kZSA9PT0gImN1dCIgPyAi"
            "Q3V0IiA6ICJDb3B5IiwgaWNvbjogbW9kZSA9PT0gImN1dCIgPyAiY3V0IiA6ICJjb3B5IiwgcnVu"
            "OiAoKSA9PiBob2xkSXQobW9kZSwgZSkgfSk7CiAgICBjb25zdCByZW5hbWVfID0geyBsYWJlbDog"
            "IlJlbmFtZSIsIGljb246ICJyZW5hbWUiLCBydW46ICgpID0+IHJlbmFtZShlLCB0cmlnZ2VyKSB9"
            "OwogICAgY29uc3QgcHJvcHMgPSB7IGxhYmVsOiAiUHJvcGVydGllcyIsIGljb246ICJpbmZvIiwg"
            "cnVuOiAoKSA9PiBwcm9wZXJ0aWVzKGUsIHRyaWdnZXIpIH07CiAgICBjb25zdCBkZWwgPSB7IGxh"
            "YmVsOiAiRGVsZXRlIiwgaWNvbjogInRyYXNoIiwgZGFuZ2VyOiB0cnVlLCBydW46ICgpID0+IHJl"
            "bW92ZShlLCB0cmlnZ2VyKSB9OwogICAgY29uc3QgbW92ZVRvID0geyBsYWJlbDogIk1vdmUgdG/i"
            "gKYiLCBpY29uOiAibW92ZSIsIHJ1bjogKCkgPT4gcGlja0ZvbGRlcihlLCAibW92ZSIsIHRyaWdn"
            "ZXIpIH07CiAgICBjb25zdCBjb3B5VG8gPSB7IGxhYmVsOiAiQ29weSB0b+KApiIsIGljb246ICJj"
            "b3B5IiwgcnVuOiAoKSA9PiBwaWNrRm9sZGVyKGUsICJjb3B5IiwgdHJpZ2dlcikgfTsKICAgIGlm"
            "IChlLnR5cGUgPT09ICJkaXIiKSB7CiAgICAgIHJldHVybiBbeyBsYWJlbDogIk9wZW4iLCBpY29u"
            "OiAiZm9sZGVyIiwgcnVuOiAoKSA9PiBsb2FkKGF0KSB9LCAic2VwIiwgaG9sZCgiY3V0IiksIGhv"
            "bGQoImNvcHkiKSwKICAgICAgICAuLi4oaGVsZCA/IFt7IGxhYmVsOiAiUGFzdGUgaW50byIsIGlj"
            "b246ICJwYXN0ZSIsIHJ1bjogKCkgPT4gcGFzdGUoYXQpIH1dIDogW10pLCAic2VwIiwKICAgICAg"
            "ICByZW5hbWVfLCBtb3ZlVG8sIGNvcHlUbywgInNlcCIsIHByb3BzLCAic2VwIiwgZGVsXTsKICAg"
            "IH0KICAgIGlmIChlLnR5cGUgPT09ICJmaWxlIikgewogICAgICByZXR1cm4gW3sgbGFiZWw6ICJP"
            "cGVuIiwgaWNvbjogImV4dGVybmFsIiwgcnVuOiAoKSA9PiAoZWRpdGFibGUoZSkgPyBlZGl0KGUs"
            "IHRyaWdnZXIpIDogZG93bmxvYWQoZSkpIH0sCiAgICAgICAgLi4uKGVkaXRhYmxlKGUpID8gW3sg"
            "bGFiZWw6ICJFZGl0IiwgaWNvbjogImVkaXQiLCBydW46ICgpID0+IGVkaXQoZSwgdHJpZ2dlcikg"
            "fV0gOiBbXSksCiAgICAgICAgeyBsYWJlbDogIkRvd25sb2FkIiwgaWNvbjogImRvd25sb2FkIiwg"
            "cnVuOiAoKSA9PiBkb3dubG9hZChlKSB9LCAic2VwIiwgaG9sZCgiY3V0IiksIGhvbGQoImNvcHki"
            "KSwgInNlcCIsCiAgICAgICAgcmVuYW1lXywgbW92ZVRvLCBjb3B5VG8sICJzZXAiLCBwcm9wcywg"
            "InNlcCIsIGRlbF07CiAgICB9CiAgICBpZiAoZS50eXBlID09PSAibGluayIpIHJldHVybiBbcmVu"
            "YW1lXywgInNlcCIsIHByb3BzLCAic2VwIiwgZGVsXTsKICAgIHJldHVybiBbaG9sZCgiY3V0Iiks"
            "ICJzZXAiLCByZW5hbWVfLCBtb3ZlVG8sICJzZXAiLCBwcm9wcywgInNlcCIsIGRlbF07ICAvLyBh"
            "IGRldmljZSBvciBGSUZPCiAgfQoKICBjb25zdCBtZW51ID0gcm93TWVudShkcm9wWm9uZSwgeyBy"
            "b3c6ICIuc2EtZmlsZSIsIGl0ZW1zOiBtZW51SXRlbXMsIGxhYmVsOiAiRmlsZSBhY3Rpb25zIiwg"
            "Y2xhc3NOYW1lOiAic2EtZmlsZXMtbWVudSIgfSk7CgogIC8vIEtleXMgb24gYSBmb2N1c2VkIHJv"
            "dzogRjIgcmVuYW1lLCBEZWxldGUgZGVsZXRlLCBDdHJsL0NtZCtDLCBYIGFuZCBWLgogIGRyb3Ba"
            "b25lLmFkZEV2ZW50TGlzdGVuZXIoImtleWRvd24iLCAoZXZlbnQpID0+IHsKICAgIGNvbnN0IHQg"
            "PSBldmVudC50YXJnZXQ7CiAgICBpZiAoISh0IGluc3RhbmNlb2YgRWxlbWVudCkgfHwgdC5jbG9z"
            "ZXN0KCJpbnB1dCwgdGV4dGFyZWEsIFtyb2xlPW1lbnVdIikpIHJldHVybjsKICAgIGNvbnN0IGUg"
            "PSBlbnRyeU9mKHQuY2xvc2VzdCgiLnNhLWZpbGUiKSk7CiAgICBjb25zdCBtb2QgPSAoZXZlbnQu"
            "Y3RybEtleSB8fCBldmVudC5tZXRhS2V5KSAmJiAhZXZlbnQuYWx0S2V5ICYmICFldmVudC5zaGlm"
            "dEtleTsKICAgIGNvbnN0IGtleSA9IGV2ZW50LmtleS50b0xvd2VyQ2FzZSgpOwogICAgbGV0IHJ1"
            "biA9IG51bGw7CiAgICBpZiAoZSAmJiBldmVudC5rZXkgPT09ICJGMiIgJiYgIW1vZCkgcnVuID0g"
            "KCkgPT4gcmVuYW1lKGUsIHQpOwogICAgZWxzZSBpZiAoZSAmJiAoZXZlbnQua2V5ID09PSAiRGVs"
            "ZXRlIiB8fCAoZXZlbnQua2V5ID09PSAiQmFja3NwYWNlIiAmJiBldmVudC5tZXRhS2V5KSkpIHJ1"
            "biA9ICgpID0+IHJlbW92ZShlLCB0KTsKICAgIGVsc2UgaWYgKGUgJiYgbW9kICYmIChrZXkgPT09"
            "ICJjIiB8fCBrZXkgPT09ICJ4IikgJiYgZS50eXBlICE9PSAibGluayIpIHJ1biA9ICgpID0+IGhv"
            "bGRJdChrZXkgPT09ICJ4IiA/ICJjdXQiIDogImNvcHkiLCBlKTsKICAgIGVsc2UgaWYgKG1vZCAm"
            "JiBrZXkgPT09ICJ2IiAmJiBoZWxkKSBydW4gPSAoKSA9PiBwYXN0ZShwYXRoKTsKICAgIGlmICgh"
            "cnVuKSByZXR1cm47CiAgICBldmVudC5wcmV2ZW50RGVmYXVsdCgpOwogICAgcnVuKCk7CiAgfSk7"
            "CgogIC8vIC0tLS0gY3V0LCBjb3B5IGFuZCBwYXN0ZSAtLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tCiAgZnVuY3Rpb24g"
            "aG9sZEl0KG1vZGUsIGUpIHsKICAgIGhlbGQgPSB7IG1vZGUsIHBhdGg6IGpvaW4ocGF0aCwgZS5u"
            "YW1lKSwgbmFtZTogU3RyaW5nKGUubmFtZSksIHR5cGU6IGUudHlwZSB9OwogICAgcmVuZGVyUGFz"
            "dGUoKTsKICAgIG1hcmtDdXQoKTsKICAgIHRvYXN0KG1vZGUgPT09ICJjdXQiID8gYCR7ZS5uYW1l"
            "fSBjdXRgIDogYCR7ZS5uYW1lfSBjb3BpZWRgLCB7IGRlc2NyaXB0aW9uOiAiT3BlbiBhIGZvbGRl"
            "ciBhbmQgY2hvb3NlIFBhc3RlLiIgfSk7CiAgfQoKICAvLyBEaW1zIHRoZSByb3cgdGhhdCBpcyBj"
            "dXQsIHdpdGhvdXQgcmVkcmF3aW5nIHRoZSBsaXN0IChmb2N1cyBzdGF5cyB3aGVyZSBpdCBpcyku"
            "CiAgZnVuY3Rpb24gbWFya0N1dCgpIHsKICAgIGZvciAoY29uc3QgbGkgb2YgbGlzdEhvc3QucXVl"
            "cnlTZWxlY3RvckFsbCgiLnNhLWZpbGUiKSkgewogICAgICBsaS5jbGFzc0xpc3QudG9nZ2xlKCJz"
            "YS1maWxlLWN1dCIsICEhaGVsZCAmJiBoZWxkLm1vZGUgPT09ICJjdXQiICYmIGhlbGQucGF0aCA9"
            "PT0gam9pbihwYXRoLCBsaS5kYXRhc2V0Lm5hbWUpKTsKICAgIH0KICB9CgogIGZ1bmN0aW9uIHJl"
            "bmRlclBhc3RlKCkgewogICAgaWYgKCFoZWxkKSB7CiAgICAgIHBhc3RlSG9zdC5yZXBsYWNlQ2hp"
            "bGRyZW4oKTsKICAgICAgcmV0dXJuOwogICAgfQogICAgY29uc3QgcGFzdGVCdG4gPSBidXR0b24o"
            "eyBsYWJlbDogYFBhc3RlICR7aGVsZC5uYW1lfWAsIGljb25OYW1lOiAicGFzdGUiIH0pOwogICAg"
            "cGFzdGVCdG4uYWRkRXZlbnRMaXN0ZW5lcigiY2xpY2siLCAoKSA9PiBwYXN0ZShwYXRoKSk7CiAg"
            "ICBjb25zdCBjbGVhciA9IGgoImJ1dHRvbiIsIHsgY2xhc3M6ICJsZy1idG4gbGctYnRuLWdob3N0"
            "IHNhLXBhc3RlLWNsZWFyIiwgYXR0cnM6IHsgdHlwZTogImJ1dHRvbiIsICJhcmlhLWxhYmVsIjog"
            "YEZvcmdldCAke2hlbGQubmFtZX1gIH0gfSwgW2ljb24oIngiKV0pOwogICAgY2xlYXIuYWRkRXZl"
            "bnRMaXN0ZW5lcigiY2xpY2siLCAoKSA9PiB7CiAgICAgIGhlbGQgPSBudWxsOwogICAgICByZW5k"
            "ZXJQYXN0ZSgpOwogICAgICBtYXJrQ3V0KCk7CiAgICB9KTsKICAgIHBhc3RlSG9zdC5yZXBsYWNl"
            "Q2hpbGRyZW4ocGFzdGVCdG4sIGNsZWFyKTsKICB9CgogIC8vIFRoZSBuYW1lcyBpbiBmb2xkZXIg"
            "KGEgU2V0LCBmb2xkZWQgd2hlbiB0aGUgZGlzayBpZ25vcmVzIGNhc2UpIGFuZCB3aGV0aGVyIHRo"
            "ZXkncmUgZm9sZGVkLgogIGFzeW5jIGZ1bmN0aW9uIG5hbWVzSW4oZm9sZGVyKSB7CiAgICBjb25z"
            "dCBsaXN0aW5nID0gZGF0YSAmJiBkYXRhLnBhdGggPT09IGZvbGRlciA/IGRhdGEgOiBhd2FpdCBm"
            "aWxlc0FwaS5saXN0KGZvbGRlcik7CiAgICBjb25zdCBmb2xkcyA9IGxpc3RpbmcuZm9sZF9jYXNl"
            "ID09PSB0cnVlOwogICAgcmV0dXJuIHsgdGFrZW46IG5ldyBTZXQoKGxpc3RpbmcuZW50cmllcyB8"
            "fCBbXSkubWFwKChlbikgPT4gKGZvbGRzID8gZm9sZChlbi5uYW1lKSA6IFN0cmluZyhlbi5uYW1l"
            "KSkpKSwgZm9sZHMgfTsKICB9CgogIC8vIFB1dHMgd2hhdCBpcyBoZWxkIGludG8gZm9sZGVyLiBB"
            "IGNvcHkgaW50byBpdHMgb3duIGZvbGRlciBnZXRzIGEgImNvcHkiIG5hbWU7IGEgdGFrZW4gbmFt"
            "ZQogIC8vIGVsc2V3aGVyZSBhc2tzIEtlZXAgYm90aCBvciBDYW5jZWwuIEEgY3V0IGl0ZW0gaXMg"
            "bW92ZWQgYW5kIHRoZW4gbm8gbG9uZ2VyIGhlbGQuCiAgYXN5bmMgZnVuY3Rpb24gcGFzdGUoaW50"
            "bykgewogICAgaWYgKCFoZWxkKSByZXR1cm47CiAgICBjb25zdCBpdCA9IGhlbGQ7CiAgICBjb25z"
            "dCBjdXQgPSBpdC5tb2RlID09PSAiY3V0IjsKICAgIGNvbnN0IGZyb20gPSBwYXJlbnRPZihpdC5w"
            "YXRoKTsKICAgIGlmIChjdXQgJiYgZnJvbSA9PT0gaW50bykgewogICAgICBoZWxkID0gbnVsbDsK"
            "ICAgICAgcmVuZGVyUGFzdGUoKTsKICAgICAgbWFya0N1dCgpOwogICAgICByZXR1cm47CiAgICB9"
            "CiAgICBsZXQgbmFtZSA9IG51bGw7CiAgICB0cnkgewogICAgICBjb25zdCB7IHRha2VuLCBmb2xk"
            "cyB9ID0gYXdhaXQgbmFtZXNJbihpbnRvKTsKICAgICAgaWYgKHRha2VuLmhhcyhmb2xkcyA/IGZv"
            "bGQoaXQubmFtZSkgOiBpdC5uYW1lKSkgewogICAgICAgIGlmIChjdXQgfHwgZnJvbSAhPT0gaW50"
            "bykgewogICAgICAgICAgaWYgKCEoYXdhaXQga2VlcEJvdGgoaXQubmFtZSkpKSByZXR1cm47CiAg"
            "ICAgICAgfQogICAgICAgIG5hbWUgPSBjb3B5TmFtZShpdC5uYW1lLCBpdC50eXBlID09PSAiZGly"
            "IiwgdGFrZW4sIGZvbGRzKTsKICAgICAgfQogICAgICBpZiAoY3V0KSBhd2FpdCBmaWxlc0FwaS5t"
            "b3ZlKGl0LnBhdGgsIGludG8sIG5hbWUpOwogICAgICBlbHNlIGF3YWl0IGZpbGVzQXBpLmNvcHko"
            "aXQucGF0aCwgaW50bywgbmFtZSk7CiAgICB9IGNhdGNoIChlcnIpIHsKICAgICAgdG9hc3QoY3V0"
            "ID8gYENvdWxkbid0IG1vdmUgJHtpdC5uYW1lfWAgOiBgQ291bGRuJ3QgY29weSAke2l0Lm5hbWV9"
            "YCwgeyB0eXBlOiAiYmFkIiwgZGVzY3JpcHRpb246IGRlc2NyaWJlKGVycikgfSk7CiAgICAgIHJl"
            "dHVybjsKICAgIH0KICAgIGlmIChjdXQpIHsKICAgICAgaGVsZCA9IG51bGw7CiAgICAgIHJlbmRl"
            "clBhc3RlKCk7CiAgICB9CiAgICBjb25zdCBkb25lID0gbmFtZSB8fCBpdC5uYW1lOwogICAgdG9h"
            "c3QoY3V0ID8gYE1vdmVkICR7ZG9uZX1gIDogYENvcGllZCAke2RvbmV9YCwgeyB0eXBlOiAib2si"
            "LCAuLi5oaWRkZW5Ob3RlKGRvbmUpIH0pOwogICAgYXdhaXQgbG9hZChwYXRoLCB7IHF1aWV0OiB0"
            "cnVlIH0pOwogIH0KCiAgZnVuY3Rpb24ga2VlcEJvdGgobmFtZSkgewogICAgcmV0dXJuIG5ldyBQ"
            "cm9taXNlKChyZXNvbHZlKSA9PiB7CiAgICAgIGNvbnN0IGNhbmNlbCA9IGgoImJ1dHRvbiIsIHsg"
            "Y2xhc3M6ICJsZy1idG4iLCB0ZXh0OiAiQ2FuY2VsIiwgYXR0cnM6IHsgdHlwZTogImJ1dHRvbiIg"
            "fSB9KTsKICAgICAgY29uc3QgYm90aCA9IGgoImJ1dHRvbiIsIHsgY2xhc3M6ICJsZy1idG4gbGct"
            "YnRuLXByaW1hcnkiLCB0ZXh0OiAiS2VlcCBib3RoIiwgYXR0cnM6IHsgdHlwZTogImJ1dHRvbiIg"
            "fSB9KTsKICAgICAgY29uc3QgZGlhbG9nID0gbW9kYWwoYCR7bmFtZX0gaXMgYWxyZWFkeSBoZXJl"
            "YCwgW2goInAiLCB7IGNsYXNzOiAic2EtbW9kYWwtdGV4dCIsIHRleHQ6IGBTb21ldGhpbmcgY2Fs"
            "bGVkICR7bmFtZX0gaXMgYWxyZWFkeSBpbiB0aGlzIGZvbGRlci4gS2VlcCBib3RoIGdpdmVzIHRo"
            "ZSBuZXcgb25lIGEgbmFtZSB3aXRoICJjb3B5IiBpbiBpdC5gIH0pXSwgW2NhbmNlbCwgYm90aF0p"
            "OwogICAgICBsZXQgYW5zd2VyID0gZmFsc2U7CiAgICAgIGNhbmNlbC5hZGRFdmVudExpc3RlbmVy"
            "KCJjbGljayIsICgpID0+IGNsb3NlKGRpYWxvZykpOwogICAgICBib3RoLmFkZEV2ZW50TGlzdGVu"
            "ZXIoImNsaWNrIiwgKCkgPT4gewogICAgICAgIGFuc3dlciA9IHRydWU7CiAgICAgICAgY2xvc2Uo"
            "ZGlhbG9nKTsKICAgICAgfSk7CiAgICAgIGRvY3VtZW50LmJvZHkuYXBwZW5kKGRpYWxvZyk7CiAg"
            "ICAgIG92ZXJsYXlzLmFkZChkaWFsb2cpOwogICAgICBMYWRhR2xhc3Mub3ZlcmxheS5vcGVuKGRp"
            "YWxvZywgewogICAgICAgIHRyaWdnZXI6IGRvY3VtZW50LmFjdGl2ZUVsZW1lbnQsCiAgICAgICAg"
            "bW9kYWw6IHRydWUsCiAgICAgICAgb25DbG9zZTogKCkgPT4gewogICAgICAgICAgb3ZlcmxheXMu"
            "ZGVsZXRlKGRpYWxvZyk7CiAgICAgICAgICBkaWFsb2cucmVtb3ZlKCk7CiAgICAgICAgICByZXNv"
            "bHZlKGFuc3dlcik7CiAgICAgICAgfSwKICAgICAgfSk7CiAgICAgIGJvdGguZm9jdXMoKTsKICAg"
            "IH0pOwogIH0KCiAgLy8gLS0tLSBNb3ZlIHRv4oCmIGFuZCBDb3B5IHRv4oCmOiBhIHNtYWxsIGZv"
            "bGRlciBicm93c2VyIC0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "CiAgZnVuY3Rpb24gcGlja0ZvbGRlcihlLCBtb2RlLCB0cmlnZ2VyKSB7CiAgICBjb25zdCBtb3Zp"
            "bmcgPSBtb2RlID09PSAibW92ZSI7CiAgICBjb25zdCBmcm9tID0gam9pbihwYXRoLCBlLm5hbWUp"
            "OwogICAgbGV0IGN1ciA9IHBhdGg7CiAgICBsZXQgc2VxID0gMDsKICAgIGNvbnN0IHBpY2tDcnVt"
            "YnMgPSBoKCJuYXYiLCB7IGNsYXNzOiAic2EtY3J1bWJzIiwgYXR0cnM6IHsgImFyaWEtbGFiZWwi"
            "OiAiRm9sZGVyIiB9IH0pOwogICAgY29uc3QgbGlzdCA9IGgoImRpdiIsIHsgY2xhc3M6ICJzYS1w"
            "aWNrIiB9KTsKICAgIGNvbnN0IGNhbmNlbCA9IGgoImJ1dHRvbiIsIHsgY2xhc3M6ICJsZy1idG4i"
            "LCB0ZXh0OiAiQ2FuY2VsIiwgYXR0cnM6IHsgdHlwZTogImJ1dHRvbiIsICJkYXRhLWxnLWNsb3Nl"
            "IjogdHJ1ZSwgdmFsdWU6ICJjYW5jZWwiIH0gfSk7CiAgICBjb25zdCBvayA9IGgoImJ1dHRvbiIs"
            "IHsgY2xhc3M6ICJsZy1idG4gbGctYnRuLXByaW1hcnkiLCB0ZXh0OiBtb3ZpbmcgPyAiTW92ZSBo"
            "ZXJlIiA6ICJDb3B5IGhlcmUiLCBhdHRyczogeyB0eXBlOiAiYnV0dG9uIiB9IH0pOwogICAgY29u"
            "c3QgZGlhbG9nID0gbW9kYWwoYCR7bW92aW5nID8gIk1vdmUiIDogIkNvcHkifSAke2UubmFtZX1g"
            "LCBbcGlja0NydW1icywgbGlzdF0sIFtjYW5jZWwsIG9rXSk7CiAgICBkaWFsb2cuY2xhc3NMaXN0"
            "LmFkZCgic2EtcGljay1tb2RhbCIpOwoKICAgIGFzeW5jIGZ1bmN0aW9uIHNob3coZm9sZGVyKSB7"
            "CiAgICAgIGNvbnN0IG1pbmUgPSArK3NlcTsKICAgICAgbGlzdC5yZXBsYWNlQ2hpbGRyZW4oc3Rh"
            "dGUoeyBraW5kOiAibG9hZGluZyIsIHRpdGxlOiAiTG9hZGluZ+KApiIgfSkpOwogICAgICBsZXQg"
            "Ym9keTsKICAgICAgdHJ5IHsKICAgICAgICBib2R5ID0gYXdhaXQgZmlsZXNBcGkubGlzdChmb2xk"
            "ZXIpOwogICAgICB9IGNhdGNoIChlcnIpIHsKICAgICAgICBpZiAobWluZSAhPT0gc2VxKSByZXR1"
            "cm47CiAgICAgICAgbGlzdC5yZXBsYWNlQ2hpbGRyZW4oc3RhdGUoeyBraW5kOiAiZXJyb3IiLCB0"
            "aXRsZTogIkNvdWxkbid0IG9wZW4gdGhpcyBmb2xkZXIiLCB0ZXh0OiBkZXNjcmliZShlcnIpIH0p"
            "KTsKICAgICAgICByZXR1cm47CiAgICAgIH0KICAgICAgaWYgKG1pbmUgIT09IHNlcSkgcmV0dXJu"
            "OwogICAgICBjdXIgPSBib2R5LnBhdGg7CiAgICAgIGNvbnN0IHBhcnRzID0gY3VyID8gY3VyLnNw"
            "bGl0KCIvIikgOiBbXTsKICAgICAgY29uc3QgaXRlbXMgPSBbeyBsYWJlbDogIkhvbWUiLCBwYXRo"
            "OiAiIiB9LCAuLi5wYXJ0cy5tYXAoKHBhcnQsIGkpID0+ICh7IGxhYmVsOiBwYXJ0LCBwYXRoOiBw"
            "YXJ0cy5zbGljZSgwLCBpICsgMSkuam9pbigiLyIpIH0pKV07CiAgICAgIHBpY2tDcnVtYnMucmVw"
            "bGFjZUNoaWxkcmVuKGgoIm9sIiwge30sIGl0ZW1zLm1hcCgoaXRlbSwgaSkgPT4gewogICAgICAg"
            "IGlmIChpID09PSBpdGVtcy5sZW5ndGggLSAxKSByZXR1cm4gaCgibGkiLCB7fSwgW2goInNwYW4i"
            "LCB7IGNsYXNzOiAic2EtY3J1bWItY3VycmVudCIsIHRleHQ6IGl0ZW0ubGFiZWwsIGF0dHJzOiB7"
            "ICJhcmlhLWN1cnJlbnQiOiAibG9jYXRpb24iIH0gfSldKTsKICAgICAgICBjb25zdCBiID0gaCgi"
            "YnV0dG9uIiwgeyBjbGFzczogInNhLWNydW1iIiwgdGV4dDogaXRlbS5sYWJlbCwgYXR0cnM6IHsg"
            "dHlwZTogImJ1dHRvbiIgfSB9KTsKICAgICAgICBiLmFkZEV2ZW50TGlzdGVuZXIoImNsaWNrIiwg"
            "KCkgPT4gc2hvdyhpdGVtLnBhdGgpKTsKICAgICAgICByZXR1cm4gaCgibGkiLCB7fSwgW2JdKTsK"
            "ICAgICAgfSkpKTsKICAgICAgY29uc3QgZm9sZGVycyA9IChib2R5LmVudHJpZXMgfHwgW10pLmZp"
            "bHRlcigoZW4pID0+IGVuLnR5cGUgPT09ICJkaXIiICYmIChzaG93SGlkZGVuIHx8ICFpc0hpZGRl"
            "bihTdHJpbmcoZW4ubmFtZSkpKSk7CiAgICAgIGlmICghZm9sZGVycy5sZW5ndGgpIHsKICAgICAg"
            "ICBsaXN0LnJlcGxhY2VDaGlsZHJlbihoKCJwIiwgeyBjbGFzczogImxnLW11dGVkIHNhLW1vZGFs"
            "LXRleHQiLCB0ZXh0OiAiTm8gZm9sZGVycyBpbiBoZXJlLiIgfSkpOwogICAgICAgIHJldHVybjsK"
            "ICAgICAgfQogICAgICBsaXN0LnJlcGxhY2VDaGlsZHJlbihoKCJ1bCIsIHsgY2xhc3M6ICJzYS1w"
            "aWNrLWxpc3QiIH0sIGZvbGRlcnMubWFwKChlbikgPT4gewogICAgICAgIGNvbnN0IGIgPSBoKCJi"
            "dXR0b24iLCB7IGNsYXNzOiAic2EtcGljay1mb2xkZXIiLCBhdHRyczogeyB0eXBlOiAiYnV0dG9u"
            "IiB9IH0sIFtpY29uKCJmb2xkZXIiLCAic2EtZmlsZS1pIHNhLWZpbGUtZGlyIiksIGgoInNwYW4i"
            "LCB7IHRleHQ6IFN0cmluZyhlbi5uYW1lKSB9KV0pOwogICAgICAgIGIuYWRkRXZlbnRMaXN0ZW5l"
            "cigiY2xpY2siLCAoKSA9PiBzaG93KGpvaW4oY3VyLCBTdHJpbmcoZW4ubmFtZSkpKSk7CiAgICAg"
            "ICAgcmV0dXJuIGgoImxpIiwge30sIFtiXSk7CiAgICAgIH0pKSk7CiAgICB9CgogICAgb2suYWRk"
            "RXZlbnRMaXN0ZW5lcigiY2xpY2siLCBhc3luYyAoKSA9PiB7CiAgICAgIGlmIChvay5kaXNhYmxl"
            "ZCkgcmV0dXJuOwogICAgICBsZXQgbmFtZSA9IG51bGw7CiAgICAgIGlmIChjdXIgPT09IHBhdGgg"
            "JiYgbW92aW5nKSB7CiAgICAgICAgdG9hc3QoYCR7ZS5uYW1lfSBpcyBhbHJlYWR5IGluIHRoaXMg"
            "Zm9sZGVyYCk7CiAgICAgICAgcmV0dXJuOwogICAgICB9CiAgICAgIG9rLmRpc2FibGVkID0gdHJ1"
            "ZTsKICAgICAgb2suc2V0QXR0cmlidXRlKCJhcmlhLWJ1c3kiLCAidHJ1ZSIpOwogICAgICB0cnkg"
            "ewogICAgICAgIGlmICghbW92aW5nICYmIGN1ciA9PT0gcGF0aCkgewogICAgICAgICAgY29uc3Qg"
            "eyB0YWtlbiwgZm9sZHMgfSA9IGF3YWl0IG5hbWVzSW4oY3VyKTsKICAgICAgICAgIG5hbWUgPSBj"
            "b3B5TmFtZShTdHJpbmcoZS5uYW1lKSwgZS50eXBlID09PSAiZGlyIiwgdGFrZW4sIGZvbGRzKTsK"
            "ICAgICAgICB9CiAgICAgICAgaWYgKG1vdmluZykgYXdhaXQgZmlsZXNBcGkubW92ZShmcm9tLCBj"
            "dXIsIG5hbWUpOwogICAgICAgIGVsc2UgYXdhaXQgZmlsZXNBcGkuY29weShmcm9tLCBjdXIsIG5h"
            "bWUpOwogICAgICB9IGNhdGNoIChlcnIpIHsKICAgICAgICB0b2FzdChtb3ZpbmcgPyBgQ291bGRu"
            "J3QgbW92ZSAke2UubmFtZX1gIDogYENvdWxkbid0IGNvcHkgJHtlLm5hbWV9YCwgeyB0eXBlOiAi"
            "YmFkIiwgZGVzY3JpcHRpb246IGRlc2NyaWJlKGVycikgfSk7CiAgICAgICAgcmV0dXJuOwogICAg"
            "ICB9IGZpbmFsbHkgewogICAgICAgIG9rLmRpc2FibGVkID0gZmFsc2U7CiAgICAgICAgb2sucmVt"
            "b3ZlQXR0cmlidXRlKCJhcmlhLWJ1c3kiKTsKICAgICAgfQogICAgICBjbG9zZShkaWFsb2cpOwog"
            "ICAgICBpZiAobW92aW5nICYmIGhlbGQgJiYgaGVsZC5wYXRoID09PSBmcm9tKSB7CiAgICAgICAg"
            "aGVsZCA9IG51bGw7CiAgICAgICAgcmVuZGVyUGFzdGUoKTsKICAgICAgfQogICAgICB0b2FzdCht"
            "b3ZpbmcgPyBgTW92ZWQgJHtlLm5hbWV9YCA6IGBDb3BpZWQgJHtuYW1lIHx8IGUubmFtZX1gLCB7"
            "IHR5cGU6ICJvayIgfSk7CiAgICAgIGxvYWQocGF0aCwgeyBxdWlldDogdHJ1ZSB9KTsKICAgIH0p"
            "OwogICAgb3BlbihkaWFsb2csIHRyaWdnZXIpOwogICAgc2hvdyhjdXIpOwogICAgb2suZm9jdXMo"
            "KTsKICB9CgogIC8vIC0tLS0gUHJvcGVydGllcyAtLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tCiAgYXN5"
            "bmMgZnVuY3Rpb24gcHJvcGVydGllcyhlLCB0cmlnZ2VyKSB7CiAgICBsZXQgaW5mbzsKICAgIHRy"
            "eSB7CiAgICAgIGluZm8gPSBhd2FpdCBmaWxlc0FwaS5pbmZvKGpvaW4ocGF0aCwgZS5uYW1lKSk7"
            "CiAgICB9IGNhdGNoIChlcnIpIHsKICAgICAgdG9hc3QoYENvdWxkbid0IHJlYWQgJHtlLm5hbWV9"
            "YCwgeyB0eXBlOiAiYmFkIiwgZGVzY3JpcHRpb246IGRlc2NyaWJlKGVycikgfSk7CiAgICAgIHJl"
            "dHVybjsKICAgIH0KICAgIGNvbnN0IHRpbWUgPSAodCkgPT4gKHR5cGVvZiB0ID09PSAibnVtYmVy"
            "IiA/IHdoZW5GbXQuZm9ybWF0KG5ldyBEYXRlKHQgKiAxMDAwKSkgOiBudWxsKTsKICAgIGNvbnN0"
            "IGtpbmQgPSB7IGRpcjogIkZvbGRlciIsIGZpbGU6ICJGaWxlIiwgbGluazogaW5mby5saW5rX2lu"
            "c2lkZSA9PT0gbnVsbCA/ICJMaW5rIG91dHNpZGUiIDogIkxpbmsiLCBvdGhlcjogIlNwZWNpYWwg"
            "ZmlsZSIgfVtpbmZvLnR5cGVdIHx8ICJJdGVtIjsKICAgIGNvbnN0IHdoZXJlID0gcGFyZW50T2Yo"
            "aW5mby5wYXRoIHx8ICIiKTsKICAgIGNvbnN0IHNpemVUZXh0ID0gKG4pID0+IChuID49IDEwMjQg"
            "PyBgJHtieXRlcyhuKX0gKCR7bi50b0xvY2FsZVN0cmluZygpfSBieXRlcylgIDogYnl0ZXMobikp"
            "OwogICAgY29uc3Qgcm93cyA9IFtbIktpbmQiLCBraW5kXSwgWyJXaGVyZSIsIHdoZXJlID8gYEhv"
            "bWUvJHt3aGVyZX1gIDogIkhvbWUiXV07CiAgICBpZiAoaW5mby50eXBlID09PSAiZGlyIikgewog"
            "ICAgICByb3dzLnB1c2goWyJDb250YWlucyIsIGAke2luZm8ucGFydGlhbCA/ICJBdCBsZWFzdCAi"
            "IDogIiJ9JHtwbHVyYWwoaW5mby5pdGVtcyB8fCAwLCAiaXRlbSIsICJpdGVtcyIpfSwgJHtzaXpl"
            "VGV4dChpbmZvLnNpemUgfHwgMCl9YF0pOwogICAgfSBlbHNlIGlmIChpbmZvLnR5cGUgPT09ICJm"
            "aWxlIikgewogICAgICByb3dzLnB1c2goWyJTaXplIiwgc2l6ZVRleHQoaW5mby5zaXplIHx8IDAp"
            "XSk7CiAgICB9CiAgICBpZiAoaW5mby50eXBlID09PSAibGluayIpIHJvd3MucHVzaChbIlBvaW50"
            "cyB0byIsIGluZm8ubGlua19pbnNpZGUgPT09IG51bGwgPyAiU29tZXdoZXJlIG91dHNpZGUgdGhl"
            "IGZvbGRlciBTaW1wbGVBZG1pbiBtYXkgdXNlIiA6IGBIb21lLyR7aW5mby5saW5rX2luc2lkZX1g"
            "XSk7CiAgICByb3dzLnB1c2goWyJNb2RpZmllZCIsIHRpbWUoaW5mby5tdGltZSldLCBbIkNoYW5n"
            "ZWQiLCB0aW1lKGluZm8uY3RpbWUpXSwgWyJDcmVhdGVkIiwgdGltZShpbmZvLmNyZWF0ZWQpXSk7"
            "CiAgICByb3dzLnB1c2goWyJQZXJtaXNzaW9ucyIsIGAke2luZm8ubW9kZX0gKCR7aW5mby5tb2Rl"
            "X29jdGFsfSlgXSwgWyJPd25lciIsIGAke2luZm8ub3duZXJ9LCBncm91cCAke2luZm8uZ3JvdXB9"
            "YF0pOwogICAgY29uc3QgZGwgPSBoKCJkbCIsIHsgY2xhc3M6ICJzYS1wcm9wcyIgfSwgcm93cy5m"
            "aWx0ZXIoKFssIHZdKSA9PiB2KS5mbGF0TWFwKChbaywgdl0pID0+IFtoKCJkdCIsIHsgdGV4dDog"
            "ayB9KSwgaCgiZGQiLCB7IHRleHQ6IHYgfSldKSk7CiAgICBjb25zdCBjbG9zZUJ0biA9IGgoImJ1"
            "dHRvbiIsIHsgY2xhc3M6ICJsZy1idG4gbGctYnRuLXByaW1hcnkiLCB0ZXh0OiAiQ2xvc2UiLCBh"
            "dHRyczogeyB0eXBlOiAiYnV0dG9uIiwgImRhdGEtbGctY2xvc2UiOiB0cnVlLCB2YWx1ZTogImNs"
            "b3NlIiB9IH0pOwogICAgY29uc3QgZGlhbG9nID0gbW9kYWwoU3RyaW5nKGUubmFtZSksIFtkbF0s"
            "IFtjbG9zZUJ0bl0pOwogICAgb3BlbihkaWFsb2csIHRyaWdnZXIpOwogICAgY2xvc2VCdG4uZm9j"
            "dXMoKTsKICB9CgogIC8vIC0tLS0gdXBsb2FkcyAtLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tCiAg"
            "bGV0IHVwbG9hZGluZyA9IGZhbHNlOwogIGNvbnN0IHF1ZXVlID0gW107CgogIGZ1bmN0aW9uIHVw"
            "bG9hZEFsbChmaWxlcykgewogICAgY29uc3QgZm9sZGVyID0gcGF0aDsKICAgIGZvciAoY29uc3Qg"
            "ZmlsZSBvZiBmaWxlcykgcXVldWUucHVzaCh7IGZpbGUsIGZvbGRlciB9KTsKICAgIGlmICghdXBs"
            "b2FkaW5nKSBydW5RdWV1ZSgpOwogIH0KCiAgYXN5bmMgZnVuY3Rpb24gcnVuUXVldWUoKSB7CiAg"
            "ICB1cGxvYWRpbmcgPSB0cnVlOwogICAgbGV0IGRvbmUgPSAwOwogICAgbGV0IGZhaWxlZCA9IDA7"
            "CiAgICBsZXQgaGlkZGVuID0gMDsKICAgIHdoaWxlIChxdWV1ZS5sZW5ndGggJiYgIWRlc3Ryb3ll"
            "ZCkgewogICAgICBjb25zdCB7IGZpbGUsIGZvbGRlciB9ID0gcXVldWUuc2hpZnQoKTsKICAgICAg"
            "Y29uc3QgcmVzdWx0ID0gYXdhaXQgdXBsb2FkT25lKGZpbGUsIGZvbGRlcik7CiAgICAgIGlmIChy"
            "ZXN1bHQgPT09ICJkb25lIikgewogICAgICAgIGRvbmUgKz0gMTsKICAgICAgICBpZiAoaXNIaWRk"
            "ZW4oZmlsZS5uYW1lKSkgaGlkZGVuICs9IDE7CiAgICAgIH0KICAgICAgZWxzZSBpZiAocmVzdWx0"
            "ID09PSAiZmFpbGVkIikgZmFpbGVkICs9IDE7CiAgICB9CiAgICB1cGxvYWRpbmcgPSBmYWxzZTsK"
            "ICAgIGlmIChkZXN0cm95ZWQpIHJldHVybjsKICAgIGlmIChkb25lKSB0b2FzdChkb25lID09PSAx"
            "ID8gIjEgZmlsZSB1cGxvYWRlZCIgOiBgJHtkb25lfSBmaWxlcyB1cGxvYWRlZGAsIHsgdHlwZTog"
            "Im9rIiwgLi4uKGhpZGRlbiAmJiAhc2hvd0hpZGRlbiA/IHsgZGVzY3JpcHRpb246IEhJRERFTl9O"
            "T1RFIH0gOiB7fSkgfSk7CiAgICBpZiAoZmFpbGVkKSB0b2FzdChmYWlsZWQgPT09IDEgPyAiMSB1"
            "cGxvYWQgZmFpbGVkIiA6IGAke2ZhaWxlZH0gdXBsb2FkcyBmYWlsZWRgLCB7IHR5cGU6ICJiYWQi"
            "IH0pOwogICAgbG9hZChwYXRoLCB7IHF1aWV0OiB0cnVlIH0pOwogIH0KCiAgLy8gV2hhdCBpcyBh"
            "bHJlYWR5IGNhbGxlZCBuYW1lIGluIGZvbGRlciwgYXMgZmFyIGFzIHRoZSBvcGVuIGxpc3Rpbmcg"
            "a25vd3MgKG51bGwgaWYgbm90aGluZykuCiAgLy8gT24gYSBkaXNrIHRoYXQgaWdub3JlcyBjYXNl"
            "ICh0aGUgbGlzdGluZydzIGZvbGRfY2FzZSwgYXMgbWFjT1MgZGlza3MgYnkgZGVmYXVsdCksIG5h"
            "bWVzCiAgLy8gdGhhdCBkaWZmZXIgb25seSBpbiBjYXNlIG9yIFVuaWNvZGUgZm9ybSBhcmUgdGhl"
            "IHNhbWUgZW50cnkuCiAgZnVuY3Rpb24gbGlzdGVkKGZvbGRlciwgbmFtZSkgewogICAgaWYgKCFk"
            "YXRhIHx8IGRhdGEucGF0aCAhPT0gZm9sZGVyIHx8ICFBcnJheS5pc0FycmF5KGRhdGEuZW50cmll"
            "cykpIHJldHVybiBudWxsOwogICAgY29uc3QgZXhhY3QgPSBkYXRhLmVudHJpZXMuZmluZCgoZW4p"
            "ID0+IGVuLm5hbWUgPT09IG5hbWUpOwogICAgaWYgKGV4YWN0IHx8IGRhdGEuZm9sZF9jYXNlICE9"
            "PSB0cnVlKSByZXR1cm4gZXhhY3QgfHwgbnVsbDsKICAgIHJldHVybiBkYXRhLmVudHJpZXMuZmlu"
            "ZCgoZW4pID0+IGZvbGQoZW4ubmFtZSkgPT09IGZvbGQobmFtZSkpIHx8IG51bGw7CiAgfQoKICBh"
            "c3luYyBmdW5jdGlvbiB1cGxvYWRPbmUoZmlsZSwgZm9sZGVyLCBvdmVyd3JpdGUgPSBmYWxzZSkg"
            "ewogICAgLy8gQXNrIGJlZm9yZSBzZW5kaW5nOiB0aGUgc2VydmVyIHJlZnVzZXMgYW4gZXhpc3Rp"
            "bmcgbmFtZSBiZWZvcmUgcmVhZGluZyB0aGUgYm9keSwgYW5kIGEKICAgIC8vIGJyb3dzZXIgc3Rp"
            "bGwgc2VuZGluZyBhIGxhcmdlIGZpbGUgbWF5IHRoZW4gc2VlIG9ubHkgYSByZXNldCBjb25uZWN0"
            "aW9uLCBub3QgdGhlIGFuc3dlci4KICAgIGNvbnN0IHRoZXJlID0gb3ZlcndyaXRlID8gbnVsbCA6"
            "IGxpc3RlZChmb2xkZXIsIGZpbGUubmFtZSk7CiAgICBpZiAodGhlcmUgJiYgdGhlcmUudHlwZSA9"
            "PT0gImRpciIpIHsKICAgICAgdG9hc3QoYENvdWxkbid0IHVwbG9hZCAke2ZpbGUubmFtZX1gLCB7"
            "IHR5cGU6ICJiYWQiLCBkZXNjcmlwdGlvbjogIkEgZm9sZGVyIHdpdGggdGhhdCBuYW1lIGlzIGFs"
            "cmVhZHkgdGhlcmUuIiB9KTsKICAgICAgcmV0dXJuICJmYWlsZWQiOwogICAgfQogICAgaWYgKHRo"
            "ZXJlKSB7CiAgICAgIGlmICghKGF3YWl0IGNvbmZpcm1SZXBsYWNlKHRoZXJlLm5hbWUpKSkgcmV0"
            "dXJuICJza2lwcGVkIjsKICAgICAgb3ZlcndyaXRlID0gdHJ1ZTsKICAgIH0KICAgIGNvbnN0IGJh"
            "ciA9IGgoInByb2dyZXNzIiwgeyBhdHRyczogeyBtYXg6ICIxMDAiLCB2YWx1ZTogIjAiLCAiYXJp"
            "YS1sYWJlbCI6IGBVcGxvYWRpbmcgJHtmaWxlLm5hbWV9YCB9IH0pOwogICAgY29uc3QgcGN0ID0g"
            "aCgic3BhbiIsIHsgY2xhc3M6ICJzYS11cGxvYWQtcGN0IGxnLXNtYWxsIiwgdGV4dDogIjAgJSIg"
            "fSk7CiAgICBjb25zdCBjYW5jZWwgPSBoKCJidXR0b24iLCB7IGNsYXNzOiAibGctYnRuIGxnLWJ0"
            "bi1naG9zdCBzYS11cGxvYWQtY2FuY2VsIiwgYXR0cnM6IHsgdHlwZTogImJ1dHRvbiIsICJhcmlh"
            "LWxhYmVsIjogYENhbmNlbCB1cGxvYWQgb2YgJHtmaWxlLm5hbWV9YCB9IH0sIFtpY29uKCJ4Iild"
            "KTsKICAgIGNvbnN0IGl0ZW0gPSBoKCJkaXYiLCB7IGNsYXNzOiAibGctY2FyZCBzYS11cGxvYWQi"
            "IH0sIFsKICAgICAgaCgic3BhbiIsIHsgY2xhc3M6ICJzYS11cGxvYWQtbmFtZSIsIHRleHQ6IGZp"
            "bGUubmFtZSB9KSwKICAgICAgaCgic3BhbiIsIHsgY2xhc3M6ICJzYS11cGxvYWQtc2lkZSIgfSwg"
            "W2goInNwYW4iLCB7IGNsYXNzOiAibGctbXV0ZWQgbGctc21hbGwiLCB0ZXh0OiBieXRlcyhmaWxl"
            "LnNpemUpIH0pLCBwY3QsIGNhbmNlbF0pLAogICAgICBiYXIsCiAgICBdKTsKICAgIHVwbG9hZHNI"
            "b3N0LmFwcGVuZChpdGVtKTsKICAgIGNvbnN0IGpvYiA9IGZpbGVzQXBpLnVwbG9hZChmb2xkZXIs"
            "IGZpbGUsIHsgb3ZlcndyaXRlLCBvblByb2dyZXNzOiAoZikgPT4gewogICAgICBiYXIudmFsdWUg"
            "PSBNYXRoLnJvdW5kKGYgKiAxMDApOwogICAgICBwY3QudGV4dENvbnRlbnQgPSBgJHtNYXRoLnJv"
            "dW5kKGYgKiAxMDApfSAlYDsKICAgIH0gfSk7CiAgICBjYW5jZWwuYWRkRXZlbnRMaXN0ZW5lcigi"
            "Y2xpY2siLCAoKSA9PiBqb2IuYWJvcnQoKSk7CiAgICB0cnkgewogICAgICBhd2FpdCBqb2IucHJv"
            "bWlzZTsKICAgICAgcmV0dXJuICJkb25lIjsKICAgIH0gY2F0Y2ggKGVycikgewogICAgICBpZiAo"
            "ZXJyIGluc3RhbmNlb2YgQXBpRXJyb3IgJiYgZXJyLmNvZGUgPT09ICJhYm9ydGVkIikgcmV0dXJu"
            "ICJza2lwcGVkIjsKICAgICAgaWYgKGVyciBpbnN0YW5jZW9mIEFwaUVycm9yICYmIGVyci5jb2Rl"
            "ID09PSAiZXhpc3RzIiAmJiAhb3ZlcndyaXRlKSB7CiAgICAgICAgaXRlbS5yZW1vdmUoKTsKICAg"
            "ICAgICBpZiAoYXdhaXQgY29uZmlybVJlcGxhY2UoZmlsZS5uYW1lKSkgcmV0dXJuIHVwbG9hZE9u"
            "ZShmaWxlLCBmb2xkZXIsIHRydWUpOwogICAgICAgIHJldHVybiAic2tpcHBlZCI7CiAgICAgIH0K"
            "ICAgICAgdG9hc3QoYENvdWxkbid0IHVwbG9hZCAke2ZpbGUubmFtZX1gLCB7IHR5cGU6ICJiYWQi"
            "LCBkZXNjcmlwdGlvbjogZGVzY3JpYmUoZXJyKSB9KTsKICAgICAgcmV0dXJuICJmYWlsZWQiOwog"
            "ICAgfSBmaW5hbGx5IHsKICAgICAgaXRlbS5yZW1vdmUoKTsKICAgIH0KICB9CgogIGZ1bmN0aW9u"
            "IGNvbmZpcm1SZXBsYWNlKG5hbWUpIHsKICAgIHJldHVybiBuZXcgUHJvbWlzZSgocmVzb2x2ZSkg"
            "PT4gewogICAgICBjb25zdCBza2lwID0gaCgiYnV0dG9uIiwgeyBjbGFzczogImxnLWJ0biIsIHRl"
            "eHQ6ICJTa2lwIiwgYXR0cnM6IHsgdHlwZTogImJ1dHRvbiIgfSB9KTsKICAgICAgY29uc3QgcmVw"
            "bGFjZSA9IGgoImJ1dHRvbiIsIHsgY2xhc3M6ICJsZy1idG4gbGctYnRuLWRhbmdlciIsIHRleHQ6"
            "ICJSZXBsYWNlIiwgYXR0cnM6IHsgdHlwZTogImJ1dHRvbiIgfSB9KTsKICAgICAgY29uc3QgZGlh"
            "bG9nID0gbW9kYWwoYFJlcGxhY2UgJHtuYW1lfT9gLCBbaCgicCIsIHsgY2xhc3M6ICJzYS1tb2Rh"
            "bC10ZXh0IiwgdGV4dDogYEEgZmlsZSBjYWxsZWQgJHtuYW1lfSBpcyBhbHJlYWR5IGluIHRoaXMg"
            "Zm9sZGVyLiBSZXBsYWNpbmcgaXQgY2FuJ3QgYmUgdW5kb25lLmAgfSldLCBbc2tpcCwgcmVwbGFj"
            "ZV0pOwogICAgICBsZXQgYW5zd2VyID0gZmFsc2U7CiAgICAgIHNraXAuYWRkRXZlbnRMaXN0ZW5l"
            "cigiY2xpY2siLCAoKSA9PiBjbG9zZShkaWFsb2cpKTsKICAgICAgcmVwbGFjZS5hZGRFdmVudExp"
            "c3RlbmVyKCJjbGljayIsICgpID0+IHsKICAgICAgICBhbnN3ZXIgPSB0cnVlOwogICAgICAgIGNs"
            "b3NlKGRpYWxvZyk7CiAgICAgIH0pOwogICAgICBkb2N1bWVudC5ib2R5LmFwcGVuZChkaWFsb2cp"
            "OwogICAgICBvdmVybGF5cy5hZGQoZGlhbG9nKTsKICAgICAgTGFkYUdsYXNzLm92ZXJsYXkub3Bl"
            "bihkaWFsb2csIHsKICAgICAgICB0cmlnZ2VyOiBkb2N1bWVudC5hY3RpdmVFbGVtZW50LAogICAg"
            "ICAgIG1vZGFsOiB0cnVlLAogICAgICAgIG9uQ2xvc2U6ICgpID0+IHsKICAgICAgICAgIG92ZXJs"
            "YXlzLmRlbGV0ZShkaWFsb2cpOwogICAgICAgICAgZGlhbG9nLnJlbW92ZSgpOwogICAgICAgICAg"
            "cmVzb2x2ZShhbnN3ZXIpOwogICAgICAgIH0sCiAgICAgIH0pOwogICAgICBza2lwLmZvY3VzKCk7"
            "CiAgICB9KTsKICB9CgogIGxvYWQoIiIpOwogIHJldHVybiB7CiAgICBkZXN0cm95KCkgewogICAg"
            "ICBkZXN0cm95ZWQgPSB0cnVlOwogICAgICBxdWV1ZS5sZW5ndGggPSAwOwogICAgICBmb3IgKGNv"
            "bnN0IGQgb2Ygb3ZlcmxheXMpIGQucmVtb3ZlKCk7CiAgICAgIG92ZXJsYXlzLmNsZWFyKCk7CiAg"
            "ICAgIGZvciAoY29uc3QgZWQgb2YgZWRpdG9ycykgZWQuZGVzdHJveSgpOwogICAgICBlZGl0b3Jz"
            "LmNsZWFyKCk7CiAgICAgIG1lbnUuZGVzdHJveSgpOwogICAgfSwKICB9Owp9Cg=="
        ),
    ),
    '/assets/js/graphics.js': (
        'text/javascript; charset=utf-8',
        base64.b64decode(
            "Ly8gU2ltcGxlQWRtaW4ncyBvd24gZ3JhcGhpY3MsIGRyYXduIGFzIFNWRyBET00gKG5vIG1hcmt1"
            "cCBzdHJpbmdzKSBzbyBDU1MgY2FuIGNvbG91ciB0aGVtIHdpdGggdGhlCi8vIEzDpWRhIEdsYXNz"
            "IHRva2VucyBpbiBib3RoIHRoZW1lcy4KLy8gICBtYWNoaW5lKCkgIHRoZSBob3N0OiBhIHNtYWxs"
            "IHNlcnZlciB3aXRoIHRocmVlIGRyaXZlIGJheXM7IGl0cyBmaXJzdCBzdGF0dXMgbGlnaHQgYmxp"
            "bmtzIG9uY2UKLy8gICAgICAgICAgICAgIHBlciBzdGF0cyBmcmFtZSAocHVsc2Uoc3ZnKSksIHN0"
            "YW5kaW5nIHN0aWxsIHVuZGVyIHJlZHVjZWQgbW90aW9uLgovLyAgIG1hcmsoKSAgICAgdGhlIGJy"
            "YW5kIG1hcms6IGEgYmF5IHdpdGggYSBzdGF0dXMgbGlnaHQsIG9uIHRoZSAyNCBweCBpY29uIGdy"
            "aWQuCmltcG9ydCB7IHMgfSBmcm9tICIuL2RvbS5qcyI7CgpleHBvcnQgZnVuY3Rpb24gbWFjaGlu"
            "ZSgpIHsKICBjb25zdCBiYXlzID0gWzAsIDEsIDJdLm1hcCgoaSkgPT4gewogICAgY29uc3QgeSA9"
            "IDI2ICsgaSAqIDI0OwogICAgcmV0dXJuIHMoImciLCB7IGNsYXNzOiAic2EtYmF5IiB9LCBbCiAg"
            "ICAgIHMoInJlY3QiLCB7IGNsYXNzOiAic2EtYmF5LWZhY2UiLCBhdHRyczogeyB4OiAyNCwgeSwg"
            "d2lkdGg6IDcyLCBoZWlnaHQ6IDE3LCByeDogNC41IH0gfSksCiAgICAgIHMoImNpcmNsZSIsIHsg"
            "Y2xhc3M6IGBzYS1sZWQke2kgPT09IDAgPyAiIHNhLWxlZC1saXZlIiA6ICIifWAsIGF0dHJzOiB7"
            "IGN4OiAzNCwgY3k6IHkgKyA4LjUsIHI6IDIuNiB9IH0pLAogICAgICBzKCJwYXRoIiwgeyBjbGFz"
            "czogInNhLWJheS1zbG90IiwgYXR0cnM6IHsgZDogYE00NiAke3kgKyA4LjV9SCR7aSA9PT0gMiA/"
            "IDcwIDogODZ9YCB9IH0pLAogICAgXSk7CiAgfSk7CiAgcmV0dXJuIHMoInN2ZyIsIHsKICAgIGNs"
            "YXNzOiAic2EtbWFjaGluZSIsCiAgICBhdHRyczogeyB2aWV3Qm94OiAiMCAwIDEyMCAxMjAiLCAi"
            "YXJpYS1oaWRkZW4iOiAidHJ1ZSIsIGZvY3VzYWJsZTogImZhbHNlIiB9LAogIH0sIFsKICAgIHMo"
            "ImVsbGlwc2UiLCB7IGNsYXNzOiAic2EtbWFjaGluZS1zaGFkb3ciLCBhdHRyczogeyBjeDogNjAs"
            "IGN5OiAxMDgsIHJ4OiA0Miwgcnk6IDUgfSB9KSwKICAgIHMoInJlY3QiLCB7IGNsYXNzOiAic2Et"
            "bWFjaGluZS1ib2R5IiwgYXR0cnM6IHsgeDogMTQsIHk6IDE0LCB3aWR0aDogOTIsIGhlaWdodDog"
            "ODgsIHJ4OiAxMiB9IH0pLAogICAgcygicGF0aCIsIHsgY2xhc3M6ICJzYS1tYWNoaW5lLXNoZWVu"
            "IiwgYXR0cnM6IHsgZDogIk0yMiAxOC41aDc2IiB9IH0pLAogICAgLi4uYmF5cywKICAgIHMoInBh"
            "dGgiLCB7IGNsYXNzOiAic2EtbWFjaGluZS1mZWV0IiwgYXR0cnM6IHsgZDogIk0yOCAxMDJ2NE05"
            "MiAxMDJ2NCIgfSB9KSwKICBdKTsKfQoKZXhwb3J0IGZ1bmN0aW9uIHB1bHNlKHN2ZykgewogIGNv"
            "bnN0IGxlZCA9IHN2ZyAmJiBzdmcucXVlcnlTZWxlY3RvcigiLnNhLWxlZC1saXZlIik7CiAgaWYg"
            "KCFsZWQpIHJldHVybjsKICBsZWQuY2xhc3NMaXN0LnJlbW92ZSgic2EtYmxpbmsiKTsKICAvLyBS"
            "ZXN0YXJ0IHRoZSBhbmltYXRpb246IHJlYWRpbmcgYSBsYXlvdXQgcHJvcGVydHkgZmx1c2hlcyB0"
            "aGUgcmVtb3ZhbCBmaXJzdC4KICB2b2lkIGxlZC5nZXRCb3VuZGluZ0NsaWVudFJlY3QoKTsKICBs"
            "ZWQuY2xhc3NMaXN0LmFkZCgic2EtYmxpbmsiKTsKfQoKZXhwb3J0IGZ1bmN0aW9uIG1hcmsoKSB7"
            "CiAgcmV0dXJuIHMoInN2ZyIsIHsgY2xhc3M6ICJzYS1tYXJrLXN2ZyIsIGF0dHJzOiB7IHZpZXdC"
            "b3g6ICIwIDAgMjQgMjQiLCAiYXJpYS1oaWRkZW4iOiAidHJ1ZSIsIGZvY3VzYWJsZTogImZhbHNl"
            "IiB9IH0sIFsKICAgIHMoInJlY3QiLCB7IGF0dHJzOiB7IHg6IDMuNSwgeTogNSwgd2lkdGg6IDE3"
            "LCBoZWlnaHQ6IDE0LCByeDogMyB9IH0pLAogICAgcygicGF0aCIsIHsgYXR0cnM6IHsgZDogIk0z"
            "LjUgMTJoMTdNMTEgOC41aDUuNU0xMSAxNS41aDMuNSIgfSB9KSwKICAgIHMoImNpcmNsZSIsIHsg"
            "Y2xhc3M6ICJzYS1tYXJrLWxlZCIsIGF0dHJzOiB7IGN4OiA3LjI1LCBjeTogOC41LCByOiAxLjEg"
            "fSB9KSwKICAgIHMoImNpcmNsZSIsIHsgYXR0cnM6IHsgY3g6IDcuMjUsIGN5OiAxNS41LCByOiAx"
            "LjEgfSB9KSwKICBdKTsKfQo="
        ),
    ),
    '/assets/js/idle.js': (
        'text/javascript; charset=utf-8',
        base64.b64decode(
            "Ly8gVGhlIGlkbGUgY291bnRkb3duLiBzdGFydElkbGVXYXRjaChnZXRSZW1haW5pbmcsIG9uS2Vl"
            "cFJ1bm5pbmcpIGNoZWNrcyBnZXRSZW1haW5pbmcoKSAoc2Vjb25kcwovLyB1bnRpbCB0aGUgc2Vy"
            "dmVyIHN0b3BzIGZvciBpbmFjdGl2aXR5LCBvciBudWxsIHdoZW4gaXQgbmV2ZXIgZG9lcykgb25j"
            "ZSBhIHNlY29uZC4gQXQgMTIwIHMgb3IKLy8gbGVzcyBpdCBzaG93cyBhIEzDpWRhIEdsYXNzIHRv"
            "YXN0IHdpdGggYSBsaXZlIGNvdW50ZG93biBhbmQgYSAiS2VlcCBydW5uaW5nIiBidXR0b24sIHdo"
            "aWNoIGNhbGxzCi8vIG9uS2VlcFJ1bm5pbmcoKSAodGhlIGNhbGxlciBwb3N0cyAvYXBpL2tlZXBh"
            "bGl2ZSkuIFRoZSB0b2FzdCBsZWF2ZXMgb25jZSBtb3JlIHRoYW4gMTIwIHMgcmVtYWluLgovLyBT"
            "Y3JlZW4gcmVhZGVycyBoZWFyIHRoZSB3YXJuaW5nIHdoZW4gaXQgYXBwZWFycyBhbmQgdGhlbiBl"
            "dmVyeSAzMCBzLCBub3QgZXZlcnkgdGljay4KLy8gUmV0dXJucyB7c3RvcCgpfS4KaW1wb3J0IHsg"
            "aCwgY2xvY2sgfSBmcm9tICIuL2RvbS5qcyI7CgpleHBvcnQgY29uc3QgV0FSTl9BVCA9IDEyMDsK"
            "CmV4cG9ydCBmdW5jdGlvbiBzdGFydElkbGVXYXRjaChnZXRSZW1haW5pbmcsIG9uS2VlcFJ1bm5p"
            "bmcpIHsKICBsZXQgdG9hc3QgPSBudWxsOwogIGxldCB0aW1lRWwgPSBudWxsOwogIGxldCBsaXZl"
            "ID0gbnVsbDsKICBsZXQgYnV0dG9uID0gbnVsbDsKICBsZXQgbGFzdFNwb2tlbiA9IG51bGw7Cgog"
            "IGZ1bmN0aW9uIHNob3cocmVtYWluaW5nKSB7CiAgICB0aW1lRWwgPSBoKCJzcGFuIiwgeyBjbGFz"
            "czogInNhLWlkbGUtdGltZSIsIHRleHQ6IGNsb2NrKHJlbWFpbmluZykgfSk7CiAgICBsaXZlID0g"
            "aCgic3BhbiIsIHsgY2xhc3M6ICJsZy1zci1vbmx5IiwgYXR0cnM6IHsgImFyaWEtbGl2ZSI6ICJh"
            "c3NlcnRpdmUiLCAiYXJpYS1hdG9taWMiOiAidHJ1ZSIgfSB9KTsKICAgIGJ1dHRvbiA9IGgoImJ1"
            "dHRvbiIsIHsKICAgICAgY2xhc3M6ICJsZy1idG4gbGctYnRuLXByaW1hcnkiLAogICAgICB0ZXh0"
            "OiAiS2VlcCBydW5uaW5nIiwKICAgICAgYXR0cnM6IHsgdHlwZTogImJ1dHRvbiIgfSwKICAgICAg"
            "b246IHsgY2xpY2s6IGtlZXBSdW5uaW5nIH0sCiAgICB9KTsKICAgIHRvYXN0ID0gaCgiZGl2Iiwg"
            "eyBjbGFzczogImxnLXRvYXN0IGxnLXdhcm4gc2EtaWRsZS10b2FzdCIsIGF0dHJzOiB7IHJvbGU6"
            "ICJyZWdpb24iLCAiYXJpYS1sYWJlbCI6ICJJZGxlIHRpbWVvdXQiIH0gfSwgWwogICAgICBoKCJz"
            "cGFuIiwgeyBjbGFzczogImxnLXRvYXN0LWljb24iIH0sIFtoKCJzcGFuIiwgeyBjbGFzczogInNh"
            "LWkgc2EtaS1jbG9jayIsIGF0dHJzOiB7ICJhcmlhLWhpZGRlbiI6ICJ0cnVlIiB9IH0pXSksCiAg"
            "ICAgIGgoImRpdiIsIHsgY2xhc3M6ICJsZy10b2FzdC1ib2R5IiB9LCBbCiAgICAgICAgaCgic3Ry"
            "b25nIiwgeyBjbGFzczogImxnLXRvYXN0LXRpdGxlIiwgYXR0cnM6IHsgImFyaWEtaGlkZGVuIjog"
            "InRydWUiIH0gfSwgWyJTaW1wbGVBZG1pbiBzdG9wcyBpbiAiLCB0aW1lRWxdKSwKICAgICAgICBo"
            "KCJzcGFuIiwgeyBjbGFzczogImxnLXRvYXN0LWRlc2NyaXB0aW9uIiwgdGV4dDogIk5vdGhpbmcg"
            "aGFzIGhhcHBlbmVkIGhlcmUgZm9yIGEgd2hpbGUsIHNvIGl0IHdpbGwgc3RvcCB0byBrZWVwIHRo"
            "aXMgY29tcHV0ZXIgc2FmZS4iIH0pLAogICAgICAgIGgoInNwYW4iLCB7IGNsYXNzOiAic2EtaWRs"
            "ZS1hY3Rpb25zIiB9LCBbYnV0dG9uXSksCiAgICAgIF0pLAogICAgICBsaXZlLAogICAgXSk7CiAg"
            "ICBkb2N1bWVudC5ib2R5LmFwcGVuZCh0b2FzdCk7CiAgICBsYXN0U3Bva2VuID0gbnVsbDsKICB9"
            "CgogIGZ1bmN0aW9uIGhpZGUoKSB7CiAgICBpZiAoIXRvYXN0KSByZXR1cm47CiAgICB0b2FzdC5y"
            "ZW1vdmUoKTsKICAgIHRvYXN0ID0gdGltZUVsID0gbGl2ZSA9IGJ1dHRvbiA9IG51bGw7CiAgfQoK"
            "ICBmdW5jdGlvbiBzcGVhayhyZW1haW5pbmcpIHsKICAgIGNvbnN0IGJ1Y2tldCA9IE1hdGguY2Vp"
            "bChyZW1haW5pbmcgLyAzMCk7CiAgICBpZiAoYnVja2V0ID09PSBsYXN0U3Bva2VuKSByZXR1cm47"
            "CiAgICBsYXN0U3Bva2VuID0gYnVja2V0OwogICAgY29uc3QgdCA9IE1hdGgubWF4KDAsIE1hdGgu"
            "Y2VpbChyZW1haW5pbmcpKTsKICAgIGNvbnN0IHdvcmRzID0gdCA+PSA2MCA/IGAke01hdGgucm91"
            "bmQodCAvIDYwKX0gbWludXRlJHtNYXRoLnJvdW5kKHQgLyA2MCkgPT09IDEgPyAiIiA6ICJzIn1g"
            "IDogYCR7dH0gc2Vjb25kc2A7CiAgICBsaXZlLnRleHRDb250ZW50ID0gYFNpbXBsZUFkbWluIHN0"
            "b3BzIGluIGFib3V0ICR7d29yZHN9LiBDaG9vc2UgS2VlcCBydW5uaW5nIHRvIHN0YXkuYDsKICB9"
            "CgogIGFzeW5jIGZ1bmN0aW9uIGtlZXBSdW5uaW5nKCkgewogICAgaWYgKCFidXR0b24pIHJldHVy"
            "bjsKICAgIGJ1dHRvbi5kaXNhYmxlZCA9IHRydWU7CiAgICB0cnkgewogICAgICBhd2FpdCBvbktl"
            "ZXBSdW5uaW5nKCk7CiAgICAgIGhpZGUoKTsgICAvLyBhIG5vLW9wIHdoZW4gb25LZWVwUnVubmlu"
            "ZyBhbHJlYWR5IGVuZGVkIHRoZSB3YXRjaCAoZS5nLiB0aGUgc2Vzc2lvbiBoYWQgZW5kZWQpCiAg"
            "ICB9IGNhdGNoIHsKICAgICAgaWYgKGJ1dHRvbikgewogICAgICAgIGJ1dHRvbi5kaXNhYmxlZCA9"
            "IGZhbHNlOwogICAgICAgIGxpdmUudGV4dENvbnRlbnQgPSAiQ291bGRuJ3QgcmVhY2ggU2ltcGxl"
            "QWRtaW4uIFRyeSBhZ2Fpbi4iOwogICAgICB9CiAgICB9CiAgfQoKICBmdW5jdGlvbiB0aWNrKCkg"
            "ewogICAgY29uc3QgcmVtYWluaW5nID0gZ2V0UmVtYWluaW5nKCk7CiAgICBpZiAocmVtYWluaW5n"
            "ID09PSBudWxsIHx8IHJlbWFpbmluZyA9PT0gdW5kZWZpbmVkIHx8ICFOdW1iZXIuaXNGaW5pdGUo"
            "cmVtYWluaW5nKSB8fCByZW1haW5pbmcgPiBXQVJOX0FUKSB7CiAgICAgIGhpZGUoKTsKICAgICAg"
            "cmV0dXJuOwogICAgfQogICAgaWYgKCF0b2FzdCkgc2hvdyhyZW1haW5pbmcpOwogICAgdGltZUVs"
            "LnRleHRDb250ZW50ID0gY2xvY2socmVtYWluaW5nKTsKICAgIHNwZWFrKHJlbWFpbmluZyk7CiAg"
            "fQoKICB0aWNrKCk7CiAgY29uc3QgdGltZXIgPSBzZXRJbnRlcnZhbCh0aWNrLCAxMDAwKTsKICBy"
            "ZXR1cm4gewogICAgc3RvcCgpIHsKICAgICAgY2xlYXJJbnRlcnZhbCh0aW1lcik7CiAgICAgIGhp"
            "ZGUoKTsKICAgIH0sCiAgfTsKfQo="
        ),
    ),
    '/assets/js/login.js': (
        'text/javascript; charset=utf-8',
        base64.b64decode(
            "Ly8gVGhlIGxvZ2luIHNjcmVlbi4gc2hvd0xvZ2luKHJvb3QsIHt2ZXJzaW9uLCBub3RpY2UsIG9u"
            "TG9nZ2VkSW59KSByZXBsYWNlcyByb290J3MgY29udGVudCB3aXRoIHRoZQovLyBmb3JtOyBvbkxv"
            "Z2dlZEluKCkgcnVucyBhZnRlciBhIHN1Y2Nlc3NmdWwgUE9TVCAvYXBpL2xvZ2luLiBub3RpY2Ug"
            "aXMgYW4gb3B0aW9uYWwgbGluZSBzaG93bgovLyBhYm92ZSB0aGUgZm9ybSAoZS5nLiBhZnRlciB0"
            "aGUgc2Vzc2lvbiBlbmRlZCkuCmltcG9ydCB7IHJlcXVlc3QgfSBmcm9tICIuL2FwaS5qcyI7Cmlt"
            "cG9ydCB7IGggfSBmcm9tICIuL2RvbS5qcyI7CmltcG9ydCB7IG1hY2hpbmUgfSBmcm9tICIuL2dy"
            "YXBoaWNzLmpzIjsKCmZ1bmN0aW9uIGVycm9yVGV4dChlcnIpIHsKICBpZiAoZXJyLmNvZGUgPT09"
            "ICJ3cm9uZ19wYXNzd29yZCIpIHsKICAgIHJldHVybiAiV3JvbmcgcGFzc3dvcmQuIFVzZSB0aGUg"
            "UEFTU1dPUkQgc2V0IGF0IHRoZSB0b3Agb2YgdGhlIFNpbXBsZUFkbWluIHNjcmlwdCBvbiB0aGF0"
            "IGNvbXB1dGVyLiI7CiAgfQogIGlmIChlcnIuY29kZSA9PT0gInRvb19tYW55X2F0dGVtcHRzIikg"
            "ewogICAgY29uc3Qgd2FpdCA9IE1hdGguY2VpbChOdW1iZXIoZXJyLmRhdGEucmV0cnlfYWZ0ZXIp"
            "IHx8IDMwKTsKICAgIHJldHVybiBgVG9vIG1hbnkgd3JvbmcgcGFzc3dvcmRzLiBXYWl0ICR7d2Fp"
            "dH0gc2Vjb25kcywgdGhlbiB0cnkgYWdhaW4uYDsKICB9CiAgaWYgKGVyci5jb2RlID09PSAibmV0"
            "d29yayIpIHJldHVybiAiU2ltcGxlQWRtaW4gaXNuJ3QgYW5zd2VyaW5nLiBDaGVjayB0aGF0IGl0"
            "J3Mgc3RpbGwgcnVubmluZyBvbiB0aGUgY29tcHV0ZXIuIjsKICByZXR1cm4gYENvdWxkbid0IGxv"
            "ZyBpbjogJHtlcnIubWVzc2FnZX1gOwp9CgpleHBvcnQgZnVuY3Rpb24gc2hvd0xvZ2luKHJvb3Qs"
            "IHsgdmVyc2lvbiwgbm90aWNlLCBvbkxvZ2dlZEluIH0pIHsKICBkb2N1bWVudC50aXRsZSA9ICJM"
            "b2cgaW4g4oCTIFNpbXBsZUFkbWluIjsKICBjb25zdCBpbnB1dCA9IGgoImlucHV0IiwgewogICAg"
            "Y2xhc3M6ICJsZy1pbnB1dCBzYS1sb2dpbi1pbnB1dCIsCiAgICBhdHRyczogeyBpZDogInNhLXBh"
            "c3N3b3JkIiwgdHlwZTogInBhc3N3b3JkIiwgbmFtZTogInBhc3N3b3JkIiwgYXV0b2NvbXBsZXRl"
            "OiAiY3VycmVudC1wYXNzd29yZCIsIHJlcXVpcmVkOiBmYWxzZSwgYXV0b2ZvY3VzOiB0cnVlIH0s"
            "CiAgfSk7CiAgY29uc3QgZXJyb3IgPSBoKCJwIiwgeyBjbGFzczogInNhLWxvZ2luLWVycm9yIiwg"
            "YXR0cnM6IHsgcm9sZTogImFsZXJ0IiwgaWQ6ICJzYS1sb2dpbi1lcnJvciIgfSB9KTsKICBjb25z"
            "dCBidXR0b24gPSBoKCJidXR0b24iLCB7IGNsYXNzOiAibGctYnRuIGxnLWJ0bi1wcmltYXJ5IHNh"
            "LWxvZ2luLWJ1dHRvbiIsIHRleHQ6ICJMb2cgaW4iLCBhdHRyczogeyB0eXBlOiAic3VibWl0IiB9"
            "IH0pOwoKICBjb25zdCBmb3JtID0gaCgiZm9ybSIsIHsgY2xhc3M6ICJzYS1sb2dpbi1mb3JtIiwg"
            "YXR0cnM6IHsgbm92YWxpZGF0ZTogdHJ1ZSB9IH0sIFsKICAgIGgoImRpdiIsIHsgY2xhc3M6ICJs"
            "Zy1maWVsZCIgfSwgWwogICAgICBoKCJsYWJlbCIsIHsgdGV4dDogIlBhc3N3b3JkIiwgYXR0cnM6"
            "IHsgZm9yOiAic2EtcGFzc3dvcmQiIH0gfSksCiAgICAgIGlucHV0LAogICAgXSksCiAgICBlcnJv"
            "ciwKICAgIGJ1dHRvbiwKICBdKTsKCiAgZm9ybS5hZGRFdmVudExpc3RlbmVyKCJzdWJtaXQiLCBh"
            "c3luYyAoZXZlbnQpID0+IHsKICAgIGV2ZW50LnByZXZlbnREZWZhdWx0KCk7CiAgICBidXR0b24u"
            "ZGlzYWJsZWQgPSB0cnVlOwogICAgYnV0dG9uLnRleHRDb250ZW50ID0gIkxvZ2dpbmcgaW7igKYi"
            "OwogICAgZXJyb3IudGV4dENvbnRlbnQgPSAiIjsKICAgIGlucHV0LnJlbW92ZUF0dHJpYnV0ZSgi"
            "YXJpYS1pbnZhbGlkIik7CiAgICBpbnB1dC5yZW1vdmVBdHRyaWJ1dGUoImFyaWEtZGVzY3JpYmVk"
            "YnkiKTsKICAgIHRyeSB7CiAgICAgIGF3YWl0IHJlcXVlc3QoIlBPU1QiLCAiL2FwaS9sb2dpbiIs"
            "IHsgcGFzc3dvcmQ6IGlucHV0LnZhbHVlIH0pOwogICAgICBvbkxvZ2dlZEluKCk7CiAgICB9IGNh"
            "dGNoIChlcnIpIHsKICAgICAgZXJyb3IudGV4dENvbnRlbnQgPSBlcnJvclRleHQoZXJyKTsKICAg"
            "ICAgaW5wdXQuc2V0QXR0cmlidXRlKCJhcmlhLWludmFsaWQiLCAidHJ1ZSIpOwogICAgICBpbnB1"
            "dC5zZXRBdHRyaWJ1dGUoImFyaWEtZGVzY3JpYmVkYnkiLCAic2EtbG9naW4tZXJyb3IiKTsKICAg"
            "ICAgYnV0dG9uLmRpc2FibGVkID0gZmFsc2U7CiAgICAgIGJ1dHRvbi50ZXh0Q29udGVudCA9ICJM"
            "b2cgaW4iOwogICAgICBpbnB1dC52YWx1ZSA9ICIiOwogICAgICBpbnB1dC5mb2N1cygpOwogICAg"
            "fQogIH0pOwoKICBjb25zdCBjYXJkID0gaCgibWFpbiIsIHsgY2xhc3M6ICJsZy1jYXJkIHNhLWxv"
            "Z2luIGxnLWVudGVyIiwgYXR0cnM6IHsgaWQ6ICJtYWluIiB9IH0sIFsKICAgIGgoImRpdiIsIHsg"
            "Y2xhc3M6ICJzYS1sb2dpbi1hcnQiIH0sIFttYWNoaW5lKCldKSwKICAgIGgoImgxIiwgeyBjbGFz"
            "czogInNhLWxvZ2luLXRpdGxlIiwgdGV4dDogIlNpbXBsZUFkbWluIiB9KSwKICAgIGgoInAiLCB7"
            "IGNsYXNzOiAic2EtbG9naW4tbGVhZCIsIHRleHQ6ICJMb2cgaW4gdG8gbWFuYWdlIHRoaXMgY29t"
            "cHV0ZXIuIiB9KSwKICAgIG5vdGljZSA/IGgoInAiLCB7IGNsYXNzOiAibGctYWxlcnQgbGctYWxl"
            "cnQtaW5mbyBzYS1sb2dpbi1ub3RpY2UiLCBhdHRyczogeyByb2xlOiAic3RhdHVzIiB9IH0sIFtu"
            "b3RpY2VdKSA6IG51bGwsCiAgICBmb3JtLAogIF0pOwogIGNvbnN0IGZvb3RlciA9IGgoImZvb3Rl"
            "ciIsIHsgY2xhc3M6ICJzYS1sb2dpbi1mb290ZXIgbGctbXV0ZWQgbGctc21hbGwiLCB0ZXh0OiB2"
            "ZXJzaW9uID8gYFZlcnNpb24gJHt2ZXJzaW9ufWAgOiAiIiB9KTsKICByb290LnJlcGxhY2VDaGls"
            "ZHJlbihoKCJkaXYiLCB7IGNsYXNzOiAic2EtbG9naW4tcGFnZSIgfSwgW2NhcmQsIGZvb3Rlcl0p"
            "KTsKICBpbnB1dC5mb2N1cygpOwp9Cg=="
        ),
    ),
    '/assets/js/main.js': (
        'text/javascript; charset=utf-8',
        base64.b64decode(
            "Ly8gU3RhcnQtdXA6IGFzayB0aGUgc2VydmVyIHdoZXRoZXIgdGhpcyBicm93c2VyIGlzIGxvZ2dl"
            "ZCBpbiwgdGhlbiBzaG93IHRoZSBsb2dpbiBzY3JlZW4gb3IgdGhlCi8vIGFwcC4gQWxzbyB0aGUg"
            "InN0b3BwZWQiIHNjcmVlbiwgc2hvd24gd2hlbiB0aGUgc2VydmVyIGhhcyBnb25lIGF3YXkuCmlt"
            "cG9ydCB7IHJlcXVlc3QgfSBmcm9tICIuL2FwaS5qcyI7CmltcG9ydCB7IGgsIGljb24gfSBmcm9t"
            "ICIuL2RvbS5qcyI7CmltcG9ydCB7IHNob3dMb2dpbiB9IGZyb20gIi4vbG9naW4uanMiOwppbXBv"
            "cnQgeyBzdGFydFNoZWxsIH0gZnJvbSAiLi9zaGVsbC5qcyI7Cgpjb25zdCBTVE9QUEVEX1RFWFQg"
            "PSAiU2ltcGxlQWRtaW4gaGFzIHN0b3BwZWQuIFN0YXJ0IGl0IGFnYWluIG9uIHRoZSBtYWNoaW5l"
            "LCB0aGVuIHJlbG9hZCB0aGlzIHBhZ2UuIjsKY29uc3Qgcm9vdCA9IGRvY3VtZW50LmdldEVsZW1l"
            "bnRCeUlkKCJhcHAiKTsKbGV0IHZlcnNpb24gPSAiIjsKCmZ1bmN0aW9uIHNob3dTdG9wcGVkKCkg"
            "ewogIGRvY3VtZW50LnRpdGxlID0gIlN0b3BwZWQg4oCTIFNpbXBsZUFkbWluIjsKICBjb25zdCBy"
            "ZWxvYWQgPSBoKCJidXR0b24iLCB7IGNsYXNzOiAibGctYnRuIGxnLWJ0bi1wcmltYXJ5IiwgdGV4"
            "dDogIlJlbG9hZCIsIGF0dHJzOiB7IHR5cGU6ICJidXR0b24iIH0gfSk7CiAgcmVsb2FkLmFkZEV2"
            "ZW50TGlzdGVuZXIoImNsaWNrIiwgKCkgPT4gbG9jYXRpb24ucmVsb2FkKCkpOwogIHJvb3QucmVw"
            "bGFjZUNoaWxkcmVuKGgoIm1haW4iLCB7IGNsYXNzOiAic2Etc3RvcHBlZC1wYWdlIiwgYXR0cnM6"
            "IHsgaWQ6ICJtYWluIiB9IH0sIFsKICAgIGgoInNlY3Rpb24iLCB7IGNsYXNzOiAibGctY2FyZCBz"
            "YS1zdG9wcGVkIGxnLWVudGVyIiB9LCBbCiAgICAgIGgoImRpdiIsIHsgY2xhc3M6ICJsZy1zdGF0"
            "ZSBsZy1zdGF0ZS1lbXB0eSIsIGF0dHJzOiB7IHJvbGU6ICJzdGF0dXMiIH0gfSwgWwogICAgICAg"
            "IGgoInNwYW4iLCB7IGNsYXNzOiAibGctc3RhdGUtaWNvbiIgfSwgW2ljb24oInBvd2VyIiwgInNh"
            "LWktbCIpXSksCiAgICAgICAgaCgiaDEiLCB7IGNsYXNzOiAibGctc3RhdGUtdGl0bGUiLCB0ZXh0"
            "OiAiU3RvcHBlZCIgfSksCiAgICAgICAgaCgicCIsIHsgY2xhc3M6ICJsZy1zdGF0ZS10ZXh0Iiwg"
            "dGV4dDogU1RPUFBFRF9URVhUIH0pLAogICAgICAgIGgoImRpdiIsIHsgY2xhc3M6ICJsZy1zdGF0"
            "ZS1hY3Rpb25zIiB9LCBbcmVsb2FkXSksCiAgICAgIF0pLAogICAgXSksCiAgICB2ZXJzaW9uID8g"
            "aCgicCIsIHsgY2xhc3M6ICJsZy1tdXRlZCBsZy1zbWFsbCBzYS1sb2dpbi1mb290ZXIiLCB0ZXh0"
            "OiBgVmVyc2lvbiAke3ZlcnNpb259YCB9KSA6IG51bGwsCiAgXSkpOwogIHJlbG9hZC5mb2N1cygp"
            "Owp9CgpmdW5jdGlvbiB0b0xvZ2luKG5vdGljZSkgewogIHNob3dMb2dpbihyb290LCB7IHZlcnNp"
            "b24sIG5vdGljZSwgb25Mb2dnZWRJbjogdG9BcHAgfSk7Cn0KCmZ1bmN0aW9uIHRvQXBwKCkgewog"
            "IHN0YXJ0U2hlbGwocm9vdCwgeyBvbkxvZ2dlZE91dDogdG9Mb2dpbiwgb25TdG9wcGVkOiBzaG93"
            "U3RvcHBlZCB9KTsKfQoKYXN5bmMgZnVuY3Rpb24gYm9vdCgpIHsKICBsZXQgc2Vzc2lvbjsKICB0"
            "cnkgewogICAgc2Vzc2lvbiA9IGF3YWl0IHJlcXVlc3QoIkdFVCIsICIvYXBpL3Nlc3Npb24iKTsK"
            "ICB9IGNhdGNoIHsKICAgIHNob3dTdG9wcGVkKCk7CiAgICByZXR1cm47CiAgfQogIHZlcnNpb24g"
            "PSAoc2Vzc2lvbiAmJiBzZXNzaW9uLnZlcnNpb24pIHx8ICIiOwogIGlmIChzZXNzaW9uICYmIHNl"
            "c3Npb24uYXV0aGVudGljYXRlZCkgdG9BcHAoKTsKICBlbHNlIHRvTG9naW4oKTsKfQoKYm9vdCgp"
            "Owo="
        ),
    ),
    '/assets/js/rights.js': (
        'text/javascript; charset=utf-8',
        base64.b64decode(
            "Ly8gVGhlIG9uZSBhZG1pbi1yaWdodHMgcnVsZSBmb3IgZXZlcnkgc2VjdGlvbjogYW4gYWN0aW9u"
            "IHRoYXQgbmVlZHMgYWRtaW5pc3RyYXRvciByaWdodHMgc3RheXMKLy8gZm9jdXNhYmxlIGJ1dCBn"
            "cmV5ZWQgKGFyaWEtZGlzYWJsZWQpIHdpdGggYSBsb2NrIGljb24gd2hpbGUgU2ltcGxlQWRtaW4g"
            "cnVucyB3aXRob3V0IHRoZW0sIGFuZAovLyBhY3RpdmF0aW5nIGl0IGV4cGxhaW5zIHdoeSBpbiBh"
            "IHRvYXN0IGFuZCBkb2VzIG5vdGhpbmcgZWxzZS4gVGhlIHNlcnZlciBzdGlsbCBhbnN3ZXJzCi8v"
            "IDQwMyBub3RfZWxldmF0ZWQsIHNvIHRoaXMgaXMgYSBjb3VydGVzeSwgbm90IGEgZ2F0ZS4KLy8g"
            "ICBjcmVhdGVHdWFyZHMoe2VsZXZhdGVkLCBsb2FkZWQ/LCBvbk5vdExvYWRlZD99KSAtPiB7Z3Vh"
            "cmQoYnRuLCBydW4sIGJsb2NrPyksIHN5bmMoKX0KLy8gICAgIGVsZXZhdGVkKCkgICAgdHJ1ZSB3"
            "aGVuIFNpbXBsZUFkbWluIHJ1bnMgd2l0aCBhZG1pbmlzdHJhdG9yIHJpZ2h0cwovLyAgICAgbG9h"
            "ZGVkKCkgICAgICBmYWxzZSB3aGlsZSB0aGUgc2VjdGlvbidzIGRhdGEgaXNuJ3QgdGhlcmUgKG5v"
            "IGxvY2ssIGNsaWNrIGNhbGxzIG9uTm90TG9hZGVkKQovLyAgICAgYmxvY2sgICAgICAgICBwZXIg"
            "YnV0dG9uOiBhIHJlYXNvbiAoc3RyaW5nLCBvciBub25lKSB0aGUgYnV0dG9uIGNhbid0IGJlIHVz"
            "ZWQsIHRvYXN0ZWQ7Ci8vICAgICAgICAgICAgICAgICAgIGZpeGVkIHdoZW4gdGhlIGJ1dHRvbiBp"
            "cyBndWFyZGVkIChzZWN0aW9ucyByZWJ1aWxkIHRoZWlyIGJ1dHRvbnMgb24gcmVuZGVyKQovLyAg"
            "ICAgb25Ob3RMb2FkZWQgICBkZWZhdWx0OiBhIGdlbmVyaWMgImNvdWxkbid0IGJlIGxvYWRlZCIg"
            "dG9hc3QsIHNvIGEgY2xpY2sgaXMgbmV2ZXIgc2lsZW50CmltcG9ydCB7IGljb24gfSBmcm9tICIu"
            "L2RvbS5qcyI7CgpleHBvcnQgY29uc3QgTkVFRFNfQURNSU4gPSAiVGhpcyBuZWVkcyBhZG1pbmlz"
            "dHJhdG9yIHJpZ2h0cy4gU3RhcnQgU2ltcGxlQWRtaW4gYXMgYWRtaW5pc3RyYXRvciAoV2luZG93"
            "cykgb3Igd2l0aCBzdWRvIChtYWNPUy9MaW51eCkuIjsKCmNvbnN0IHRvYXN0ID0gKHRpdGxlLCBv"
            "cHRzKSA9PiBMYWRhR2xhc3MudG9hc3QodGl0bGUsIG9wdHMpOwoKZXhwb3J0IGZ1bmN0aW9uIGNy"
            "ZWF0ZUd1YXJkcyh7IGVsZXZhdGVkLCBsb2FkZWQgPSAoKSA9PiB0cnVlLCBvbk5vdExvYWRlZCA9"
            "ICgpID0+IHRvYXN0KCJUaGlzIGNvdWxkbid0IGJlIGxvYWRlZC4gVHJ5IGFnYWluLiIsIHsgdHlw"
            "ZTogImJhZCIgfSkgfSkgewogIGNvbnN0IGd1YXJkZWQgPSBuZXcgU2V0KCk7CgogIGZ1bmN0aW9u"
            "IGd1YXJkKGJ0biwgcnVuLCBibG9jaykgewogICAgaWYgKGd1YXJkZWQuaGFzKGJ0bikpIHJldHVy"
            "biBidG47CiAgICBjb25zdCBzeW5jID0gKCkgPT4gewogICAgICBjb25zdCBvZmYgPSAhbG9hZGVk"
            "KCkgfHwgIWVsZXZhdGVkKCkgfHwgISFibG9jazsKICAgICAgaWYgKG9mZikgYnRuLnNldEF0dHJp"
            "YnV0ZSgiYXJpYS1kaXNhYmxlZCIsICJ0cnVlIik7CiAgICAgIGVsc2UgYnRuLnJlbW92ZUF0dHJp"
            "YnV0ZSgiYXJpYS1kaXNhYmxlZCIpOwogICAgICBjb25zdCBsb2NrID0gYnRuLnF1ZXJ5U2VsZWN0"
            "b3IoIi5zYS1sb2NrIik7CiAgICAgIGNvbnN0IG5lZWRMb2NrID0gbG9hZGVkKCkgJiYgIWVsZXZh"
            "dGVkKCk7CiAgICAgIGlmIChuZWVkTG9jayAmJiAhbG9jaykgYnRuLnByZXBlbmQoaWNvbigibG9j"
            "ayIsICJzYS1sb2NrIikpOwogICAgICBpZiAoIW5lZWRMb2NrICYmIGxvY2spIGxvY2sucmVtb3Zl"
            "KCk7CiAgICB9OwogICAgYnRuLmFkZEV2ZW50TGlzdGVuZXIoImNsaWNrIiwgKGV2ZW50KSA9PiB7"
            "CiAgICAgIGV2ZW50LnByZXZlbnREZWZhdWx0KCk7CiAgICAgIGlmICghbG9hZGVkKCkpIHJldHVy"
            "biB2b2lkIG9uTm90TG9hZGVkKCk7CiAgICAgIGlmICghZWxldmF0ZWQoKSkgcmV0dXJuIHZvaWQg"
            "dG9hc3QoTkVFRFNfQURNSU4sIHsgdHlwZTogImJhZCIgfSk7CiAgICAgIGlmIChibG9jaykgcmV0"
            "dXJuIHZvaWQgdG9hc3QoYmxvY2ssIHsgdHlwZTogImluZm8iIH0pOwogICAgICByZXR1cm4gdm9p"
            "ZCBydW4oYnRuKTsKICAgIH0pOwogICAgYnRuLnN5bmNHdWFyZCA9IHN5bmM7CiAgICBzeW5jKCk7"
            "CiAgICBndWFyZGVkLmFkZChidG4pOwogICAgcmV0dXJuIGJ0bjsKICB9CgogIGZ1bmN0aW9uIHN5"
            "bmMoKSB7CiAgICBmb3IgKGNvbnN0IGIgb2YgZ3VhcmRlZCkgewogICAgICBpZiAoIWIuaXNDb25u"
            "ZWN0ZWQpIGd1YXJkZWQuZGVsZXRlKGIpOwogICAgICBlbHNlIGIuc3luY0d1YXJkKCk7CiAgICB9"
            "CiAgfQoKICByZXR1cm4geyBndWFyZCwgc3luYyB9Owp9Cg=="
        ),
    ),
    '/assets/js/rowmenu.js': (
        'text/javascript; charset=utf-8',
        base64.b64decode(
            "Ly8gQSBjb250ZXh0IG1lbnUgZm9yIHRoZSByb3dzIG9mIGEgbGlzdCwgb24gTMOlZGEgR2xhc3Mn"
            "cyBtZW51IChMYWRhR2xhc3MuY29udGV4dE1lbnUpOiByaWdodC1jbGljawovLyB3aXRoIGEgbW91"
            "c2UsIFNoaWZ0K0YxMCBmcm9tIHRoZSBrZXlib2FyZCwgcHJlc3MgYW5kIGhvbGQgb24gYSB0b3Vj"
            "aCBzY3JlZW4uIEFuZHJvaWQgc2VuZHMgYQovLyBjb250ZXh0bWVudSBldmVudCBmb3IgYSBsb25n"
            "IHByZXNzIGl0c2VsZjsgaU9TIGRvZXNuJ3QsIHNvIG9uZSBpcyBzZW50IGFmdGVyIEhPTERfTVMu"
            "IFRoZSBjbGljawovLyB0aGF0IGVuZHMgYSBwcmVzcyBhbmQgaG9sZCBpcyBzd2FsbG93ZWQsIHNv"
            "IGxpZnRpbmcgdGhlIGZpbmdlciBkb2Vzbid0IGFsc28gb3BlbiB0aGUgcm93LgovLyAgIHJvd01l"
            "bnUoem9uZSwge3JvdzogIi5zZWxlY3RvciIsIGl0ZW1zKHJvd0VsfG51bGwpIC0+IFtpdGVtIHwg"
            "InNlcCJdLCBsYWJlbCwgY2xhc3NOYW1lfSkKLy8gICAgIGl0ZW06IHtsYWJlbCwgaWNvbiwgcnVu"
            "KCksIGRhbmdlcn0gICAgICAgICAtPiB7b3BlbkF0KGVsKSwgZGVzdHJveSgpfQovLyBMYWJlbHMg"
            "Z28gaW4gYXMgdGV4dC4KaW1wb3J0IHsgaCwgaWNvbiB9IGZyb20gIi4vZG9tLmpzIjsKCmNvbnN0"
            "IEhPTERfTVMgPSA1NTA7CmNvbnN0IFNMT1BfUFggPSAxMDsKbGV0IGNvdW50ZXIgPSAwOwoKZXhw"
            "b3J0IGZ1bmN0aW9uIHJvd01lbnUoem9uZSwgeyByb3csIGl0ZW1zLCBsYWJlbCwgY2xhc3NOYW1l"
            "ID0gIiIgfSkgewogIGNvbnN0IG1lbnUgPSBoKCJkaXYiLCB7IGNsYXNzOiBgbGctbWVudSBzYS1y"
            "b3ctbWVudSAke2NsYXNzTmFtZX1gLnRyaW0oKSwgYXR0cnM6IHsgcm9sZTogIm1lbnUiLCBpZDog"
            "YHNhLXJvdy1tZW51LSR7Kytjb3VudGVyfWAsICJhcmlhLWxhYmVsIjogbGFiZWwgfSB9KTsKICBk"
            "b2N1bWVudC5ib2R5LmFwcGVuZChtZW51KTsKICBsZXQgYWN0aW9ucyA9IG5ldyBNYXAoKTsKICBs"
            "ZXQgbGFzdE5hdGl2ZSA9IDA7CgogIGZ1bmN0aW9uIGJ1aWxkKHJvd0VsKSB7CiAgICBhY3Rpb25z"
            "ID0gbmV3IE1hcCgpOwogICAgY29uc3QgZWxzID0gW107CiAgICBmb3IgKGNvbnN0IGl0ZW0gb2Yg"
            "aXRlbXMocm93RWwpKSB7CiAgICAgIGlmIChpdGVtID09PSAic2VwIikgewogICAgICAgIGlmIChl"
            "bHMubGVuZ3RoICYmICFlbHNbZWxzLmxlbmd0aCAtIDFdLmNsYXNzTGlzdC5jb250YWlucygibGct"
            "bWVudS1zZXAiKSkgZWxzLnB1c2goaCgiZGl2IiwgeyBjbGFzczogImxnLW1lbnUtc2VwIiwgYXR0"
            "cnM6IHsgcm9sZTogInNlcGFyYXRvciIgfSB9KSk7CiAgICAgICAgY29udGludWU7CiAgICAgIH0K"
            "ICAgICAgY29uc3QgdmFsdWUgPSBgaSR7YWN0aW9ucy5zaXplfWA7CiAgICAgIGFjdGlvbnMuc2V0"
            "KHZhbHVlLCBpdGVtLnJ1bik7CiAgICAgIGNvbnN0IGIgPSBoKCJidXR0b24iLCB7IGF0dHJzOiB7"
            "IHR5cGU6ICJidXR0b24iLCByb2xlOiAibWVudWl0ZW0iLCAiZGF0YS12YWx1ZSI6IHZhbHVlIH0g"
            "fSwgWwogICAgICAgIGl0ZW0uaWNvbiA/IGljb24oaXRlbS5pY29uKSA6IG51bGwsCiAgICAgICAg"
            "aCgic3BhbiIsIHsgY2xhc3M6ICJsZy1tZW51LWxhYmVsIiwgdGV4dDogaXRlbS5sYWJlbCB9KSwK"
            "ICAgICAgXSk7CiAgICAgIGlmIChpdGVtLmRhbmdlcikgYi5zZXRBdHRyaWJ1dGUoImRhdGEtZGFu"
            "Z2VyIiwgIiIpOwogICAgICBlbHMucHVzaChiKTsKICAgIH0KICAgIHdoaWxlIChlbHMubGVuZ3Ro"
            "ICYmIGVsc1tlbHMubGVuZ3RoIC0gMV0uY2xhc3NMaXN0LmNvbnRhaW5zKCJsZy1tZW51LXNlcCIp"
            "KSBlbHMucG9wKCk7CiAgICBtZW51LnJlcGxhY2VDaGlsZHJlbiguLi5lbHMpOwogIH0KCiAgLy8g"
            "QmVmb3JlIEzDpWRhIEdsYXNzJ3Mgb3duIGxpc3RlbmVyIChzYW1lIHRhcmdldCwgYWRkZWQgZmly"
            "c3QpOiBmaWxsIHRoZSBtZW51IGZvciB3aGF0IHdhcyBoaXQsCiAgLy8gYW5kIGZvY3VzIHRoYXQg"
            "cm93IHNvIGZvY3VzIGdvZXMgYmFjayB0byBpdCB3aGVuIHRoZSBtZW51IGNsb3Nlcy4KICBjb25z"
            "dCBvbk1lbnUgPSAoZXZlbnQpID0+IHsKICAgIGlmIChldmVudC5pc1RydXN0ZWQpIGxhc3ROYXRp"
            "dmUgPSBEYXRlLm5vdygpOwogICAgY29uc3Qgcm93RWwgPSBldmVudC50YXJnZXQgaW5zdGFuY2Vv"
            "ZiBFbGVtZW50ID8gZXZlbnQudGFyZ2V0LmNsb3Nlc3Qocm93KSA6IG51bGw7CiAgICBidWlsZChy"
            "b3dFbCAmJiB6b25lLmNvbnRhaW5zKHJvd0VsKSA/IHJvd0VsIDogbnVsbCk7CiAgICBjb25zdCBm"
            "b2N1c2FibGUgPSByb3dFbCAmJiByb3dFbC5xdWVyeVNlbGVjdG9yKCJidXR0b24iKTsKICAgIGlm"
            "IChmb2N1c2FibGUgJiYgZG9jdW1lbnQuYWN0aXZlRWxlbWVudCAhPT0gZm9jdXNhYmxlKSBmb2N1"
            "c2FibGUuZm9jdXMoeyBwcmV2ZW50U2Nyb2xsOiB0cnVlIH0pOwogIH07CiAgem9uZS5hZGRFdmVu"
            "dExpc3RlbmVyKCJjb250ZXh0bWVudSIsIG9uTWVudSk7CiAgY29uc3Qgb2ZmID0gTGFkYUdsYXNz"
            "LmNvbnRleHRNZW51KHpvbmUsIG1lbnUpOwogIG1lbnUuYWRkRXZlbnRMaXN0ZW5lcigibGctc2Vs"
            "ZWN0IiwgKGV2ZW50KSA9PiB7CiAgICBjb25zdCBydW4gPSBhY3Rpb25zLmdldChldmVudC5kZXRh"
            "aWwgJiYgZXZlbnQuZGV0YWlsLnZhbHVlKTsKICAgIGlmIChydW4pIHJ1bigpOwogIH0pOwoKICBm"
            "dW5jdGlvbiBvcGVuQXQoZWwpIHsKICAgIGNvbnN0IHIgPSBlbC5nZXRCb3VuZGluZ0NsaWVudFJl"
            "Y3QoKTsKICAgIGVsLmRpc3BhdGNoRXZlbnQobmV3IE1vdXNlRXZlbnQoImNvbnRleHRtZW51Iiwg"
            "eyBidWJibGVzOiB0cnVlLCBjYW5jZWxhYmxlOiB0cnVlLCBjbGllbnRYOiByLmxlZnQgKyAxNiwg"
            "Y2xpZW50WTogci5ib3R0b20gfSkpOwogIH0KCiAgLy8gU2hpZnQrRjEwIG9wZW5zIGF0IHRoZSBm"
            "b2N1c2VkIHJvdyAoTMOlZGEgR2xhc3MncyBvd24gaGFuZGxlciB3b3VsZCBvcGVuIGF0IHRoZSB3"
            "aG9sZSBsaXN0KS4KICBjb25zdCBvbktleSA9IChldmVudCkgPT4gewogICAgaWYgKGV2ZW50Lmtl"
            "eSAhPT0gIkYxMCIgfHwgIWV2ZW50LnNoaWZ0S2V5IHx8IGV2ZW50LmN0cmxLZXkgfHwgZXZlbnQu"
            "bWV0YUtleSB8fCBldmVudC5hbHRLZXkpIHJldHVybjsKICAgIGV2ZW50LnByZXZlbnREZWZhdWx0"
            "KCk7CiAgICBldmVudC5zdG9wUHJvcGFnYXRpb24oKTsKICAgIGNvbnN0IHJvd0VsID0gZXZlbnQu"
            "dGFyZ2V0IGluc3RhbmNlb2YgRWxlbWVudCA/IGV2ZW50LnRhcmdldC5jbG9zZXN0KHJvdykgOiBu"
            "dWxsOwogICAgb3BlbkF0KHJvd0VsICYmIHpvbmUuY29udGFpbnMocm93RWwpID8gcm93RWwgOiB6"
            "b25lKTsKICB9OwogIHpvbmUuYWRkRXZlbnRMaXN0ZW5lcigia2V5ZG93biIsIG9uS2V5LCB0cnVl"
            "KTsKCiAgLy8gUHJlc3MgYW5kIGhvbGQuCiAgbGV0IHRpbWVyID0gbnVsbDsKICBsZXQgc3RhcnQg"
            "PSBudWxsOwogIGxldCBzd2FsbG93ID0gZmFsc2U7CiAgY29uc3Qgc3RvcCA9ICgpID0+IHsKICAg"
            "IGNsZWFyVGltZW91dCh0aW1lcik7CiAgICB0aW1lciA9IG51bGw7CiAgfTsKICBjb25zdCBvbkRv"
            "d24gPSAoZXZlbnQpID0+IHsKICAgIHN3YWxsb3cgPSBmYWxzZTsKICAgIHN0b3AoKTsKICAgIGlm"
            "IChldmVudC5wb2ludGVyVHlwZSAhPT0gInRvdWNoIiAmJiBldmVudC5wb2ludGVyVHlwZSAhPT0g"
            "InBlbiIpIHJldHVybjsKICAgIGNvbnN0IHRhcmdldCA9IGV2ZW50LnRhcmdldDsKICAgIHN0YXJ0"
            "ID0geyB4OiBldmVudC5jbGllbnRYLCB5OiBldmVudC5jbGllbnRZIH07CiAgICB0aW1lciA9IHNl"
            "dFRpbWVvdXQoKCkgPT4gewogICAgICB0aW1lciA9IG51bGw7CiAgICAgIHN3YWxsb3cgPSB0cnVl"
            "OwogICAgICBpZiAoRGF0ZS5ub3coKSAtIGxhc3ROYXRpdmUgPCAxMDAwKSByZXR1cm47ICAvLyB0"
            "aGUgYnJvd3NlciBvcGVuZWQgaXQgYWxyZWFkeSAoQW5kcm9pZCkKICAgICAgdGFyZ2V0LmRpc3Bh"
            "dGNoRXZlbnQobmV3IE1vdXNlRXZlbnQoImNvbnRleHRtZW51IiwgeyBidWJibGVzOiB0cnVlLCBj"
            "YW5jZWxhYmxlOiB0cnVlLCBjbGllbnRYOiBzdGFydC54LCBjbGllbnRZOiBzdGFydC55IH0pKTsK"
            "ICAgIH0sIEhPTERfTVMpOwogIH07CiAgY29uc3Qgb25Nb3ZlID0gKGV2ZW50KSA9PiB7CiAgICBp"
            "ZiAodGltZXIgJiYgc3RhcnQgJiYgTWF0aC5oeXBvdChldmVudC5jbGllbnRYIC0gc3RhcnQueCwg"
            "ZXZlbnQuY2xpZW50WSAtIHN0YXJ0LnkpID4gU0xPUF9QWCkgc3RvcCgpOwogIH07CiAgLy8gQWZ0"
            "ZXIgYSBob2xkLCBjYW5jZWwgdGhlIHRvdWNoJ3MgZm9sbG93LXVwIG1vdXNlIGV2ZW50czogc29t"
            "ZSBicm93c2VycyBmb2N1cyB0aGUgcm93IHVuZGVyCiAgLy8gdGhlIGZpbmdlciBvbiBsaWZ0LCB3"
            "aGljaCB3b3VsZCBjb3VudCBhcyBmb2N1cyBsZWF2aW5nIHRoZSBtZW51IGFuZCBjbG9zZSBpdC4K"
            "ICBjb25zdCBvblRvdWNoRW5kID0gKGV2ZW50KSA9PiB7CiAgICBpZiAoc3dhbGxvdyAmJiBldmVu"
            "dC5jYW5jZWxhYmxlKSBldmVudC5wcmV2ZW50RGVmYXVsdCgpOwogIH07CiAgY29uc3Qgb25DbGlj"
            "ayA9IChldmVudCkgPT4gewogICAgaWYgKCFzd2FsbG93KSByZXR1cm47CiAgICBzd2FsbG93ID0g"
            "ZmFsc2U7CiAgICBldmVudC5wcmV2ZW50RGVmYXVsdCgpOwogICAgZXZlbnQuc3RvcFByb3BhZ2F0"
            "aW9uKCk7CiAgfTsKICB6b25lLmFkZEV2ZW50TGlzdGVuZXIoInBvaW50ZXJkb3duIiwgb25Eb3du"
            "KTsKICB6b25lLmFkZEV2ZW50TGlzdGVuZXIoInBvaW50ZXJtb3ZlIiwgb25Nb3ZlKTsKICB6b25l"
            "LmFkZEV2ZW50TGlzdGVuZXIoInBvaW50ZXJ1cCIsIHN0b3ApOwogIHpvbmUuYWRkRXZlbnRMaXN0"
            "ZW5lcigicG9pbnRlcmNhbmNlbCIsIHN0b3ApOwogIHpvbmUuYWRkRXZlbnRMaXN0ZW5lcigiY2xp"
            "Y2siLCBvbkNsaWNrLCB0cnVlKTsKICB6b25lLmFkZEV2ZW50TGlzdGVuZXIoInRvdWNoZW5kIiwg"
            "b25Ub3VjaEVuZCwgeyBwYXNzaXZlOiBmYWxzZSB9KTsKCiAgcmV0dXJuIHsKICAgIG9wZW5BdCwK"
            "ICAgIGRlc3Ryb3koKSB7CiAgICAgIHN0b3AoKTsKICAgICAgb2ZmKCk7CiAgICAgIHpvbmUucmVt"
            "b3ZlRXZlbnRMaXN0ZW5lcigiY29udGV4dG1lbnUiLCBvbk1lbnUpOwogICAgICB6b25lLnJlbW92"
            "ZUV2ZW50TGlzdGVuZXIoImtleWRvd24iLCBvbktleSwgdHJ1ZSk7CiAgICAgIHpvbmUucmVtb3Zl"
            "RXZlbnRMaXN0ZW5lcigicG9pbnRlcmRvd24iLCBvbkRvd24pOwogICAgICB6b25lLnJlbW92ZUV2"
            "ZW50TGlzdGVuZXIoInBvaW50ZXJtb3ZlIiwgb25Nb3ZlKTsKICAgICAgem9uZS5yZW1vdmVFdmVu"
            "dExpc3RlbmVyKCJwb2ludGVydXAiLCBzdG9wKTsKICAgICAgem9uZS5yZW1vdmVFdmVudExpc3Rl"
            "bmVyKCJwb2ludGVyY2FuY2VsIiwgc3RvcCk7CiAgICAgIHpvbmUucmVtb3ZlRXZlbnRMaXN0ZW5l"
            "cigiY2xpY2siLCBvbkNsaWNrLCB0cnVlKTsKICAgICAgem9uZS5yZW1vdmVFdmVudExpc3RlbmVy"
            "KCJ0b3VjaGVuZCIsIG9uVG91Y2hFbmQpOwogICAgICBtZW51LnJlbW92ZSgpOwogICAgfSwKICB9"
            "Owp9Cg=="
        ),
    ),
    '/assets/js/security.js': (
        'text/javascript; charset=utf-8',
        base64.b64decode(
            "Ly8gVGhlIFNlY3VyaXR5IHNlY3Rpb246IGEgcmVhZC1vbmx5IGxpc3Qgb2YgY2hlY2tzIChHRVQg"
            "L2FwaS9zZWN1cml0eSwgZG9jcy9hcGkubWQgIlNlY3VyaXR5Ci8vIGNoZWNrcyIpLiBDaGVja3Mg"
            "dGhhdCBuZWVkIGF0dGVudGlvbiBjb21lIGZpcnN0OyBlYWNoIHNob3dzIGl0cyBzdGF0ZSBhcyBh"
            "biBpY29uIGFuZCBhIHdvcmQsCi8vIHdoYXQgd2FzIGZvdW5kLCBhbmQgaG93IHRvIGNoYW5nZSBp"
            "dC4gRXZlcnkgdmFsdWUgZnJvbSB0aGUgc2VydmVyIGlzIHJlbmRlcmVkIHdpdGggdGV4dENvbnRl"
            "bnQuCmltcG9ydCB7IHNlY3VyaXR5QXBpIH0gZnJvbSAiLi9hcGkuanMiOwppbXBvcnQgeyBoLCBp"
            "Y29uLCBzdGF0ZSB9IGZyb20gIi4vZG9tLmpzIjsKCmNvbnN0IFNUQVRFUyA9IHsKICBhdHRlbnRp"
            "b246IHsgd29yZDogIk5lZWRzIGF0dGVudGlvbiIsIGJhZGdlOiAibGctYmFkZ2Utd2FybiIsIGlj"
            "b25OYW1lOiAiYWxlcnQiLCBvcmRlcjogMCB9LAogIHVua25vd246IHsgd29yZDogIkNhbid0IHRl"
            "bGwiLCBiYWRnZTogIiIsIGljb25OYW1lOiAiaW5mbyIsIG9yZGVyOiAxIH0sCiAgb2s6IHsgd29y"
            "ZDogIk9uIiwgYmFkZ2U6ICJsZy1iYWRnZS1vayIsIGljb25OYW1lOiAiY2hlY2stY2lyY2xlIiwg"
            "b3JkZXI6IDIgfSwKfTsKCi8vIDI0LWhvdXIgY2xvY2sgd2hhdGV2ZXIgdGhlIGxvY2FsZS4KY29u"
            "c3QgdGltZUZtdCA9IG5ldyBJbnRsLkRhdGVUaW1lRm9ybWF0KHVuZGVmaW5lZCwgeyBob3VyOiAi"
            "Mi1kaWdpdCIsIG1pbnV0ZTogIjItZGlnaXQiLCBzZWNvbmQ6ICIyLWRpZ2l0IiwgaG91ckN5Y2xl"
            "OiAiaDIzIiB9KTsKCmZ1bmN0aW9uIGRlc2NyaWJlKGVycikgewogIHJldHVybiAoZXJyICYmIGVy"
            "ci5tZXNzYWdlKSB8fCAiU29tZXRoaW5nIHdlbnQgd3JvbmcuIFRyeSBhZ2Fpbi4iOwp9CgpleHBv"
            "cnQgZnVuY3Rpb24gbW91bnRTZWN1cml0eShwYWdlKSB7CiAgbGV0IGRlc3Ryb3llZCA9IGZhbHNl"
            "OwogIGxldCBidXN5ID0gZmFsc2U7CiAgY29uc3QgYWdhaW4gPSBoKCJidXR0b24iLCB7IGNsYXNz"
            "OiAibGctYnRuIiwgYXR0cnM6IHsgdHlwZTogImJ1dHRvbiIgfSB9LCBbaWNvbigicmVmcmVzaCIp"
            "LCBoKCJzcGFuIiwgeyB0ZXh0OiAiQ2hlY2sgYWdhaW4iIH0pXSk7CiAgYWdhaW4uYWRkRXZlbnRM"
            "aXN0ZW5lcigiY2xpY2siLCAoKSA9PiBsb2FkKCkpOwogIGNvbnN0IHN1bW1hcnkgPSBoKCJwIiwg"
            "eyBjbGFzczogInNhLXNlYy1zdW1tYXJ5IiwgYXR0cnM6IHsgImFyaWEtbGl2ZSI6ICJwb2xpdGUi"
            "IH0gfSk7CiAgY29uc3QgbGlzdEhvc3QgPSBoKCJkaXYiKTsKICBwYWdlLmNsYXNzTGlzdC5hZGQo"
            "InNhLXNlY3VyaXR5LXBhZ2UiKTsKICBwYWdlLmFwcGVuZCgKICAgIGgoImhlYWRlciIsIHsgY2xh"
            "c3M6ICJzYS1wYWdlLWhlYWQiIH0sIFtoKCJoMSIsIHsgY2xhc3M6ICJzYS1wYWdlLXRpdGxlIiwg"
            "dGV4dDogIlNlY3VyaXR5IiB9KSwgYWdhaW5dKSwKICAgIGgoInAiLCB7IGNsYXNzOiAic2Etc2Vj"
            "LWludHJvIiwgdGV4dDogIkEgcXVpY2sgbG9vayBhdCB0aGlzIGNvbXB1dGVyJ3MgYmFzaWMgcHJv"
            "dGVjdGlvbnMgYW5kIGF0IFNpbXBsZUFkbWluJ3Mgb3duIHNldHRpbmdzLiBOb3RoaW5nIGlzIGNo"
            "YW5nZWQgZnJvbSBoZXJlLiIgfSksCiAgICBzdW1tYXJ5LAogICAgbGlzdEhvc3QsCiAgKTsKCiAg"
            "YXN5bmMgZnVuY3Rpb24gbG9hZCgpIHsKICAgIGlmIChidXN5KSByZXR1cm47CiAgICBidXN5ID0g"
            "dHJ1ZTsKICAgIGFnYWluLmRpc2FibGVkID0gdHJ1ZTsKICAgIHN1bW1hcnkudGV4dENvbnRlbnQg"
            "PSAiIjsKICAgIGxpc3RIb3N0LnJlcGxhY2VDaGlsZHJlbihzdGF0ZSh7IGtpbmQ6ICJsb2FkaW5n"
            "IiwgdGl0bGU6ICJDaGVja2luZ+KApiIgfSkpOwogICAgbGV0IGJvZHk7CiAgICB0cnkgewogICAg"
            "ICBib2R5ID0gYXdhaXQgc2VjdXJpdHlBcGkuY2hlY2tzKCk7CiAgICB9IGNhdGNoIChlcnIpIHsK"
            "ICAgICAgaWYgKGRlc3Ryb3llZCkgcmV0dXJuOwogICAgICBjb25zdCByZXRyeSA9IGgoImJ1dHRv"
            "biIsIHsgY2xhc3M6ICJsZy1idG4iLCB0ZXh0OiAiVHJ5IGFnYWluIiwgYXR0cnM6IHsgdHlwZTog"
            "ImJ1dHRvbiIgfSB9KTsKICAgICAgcmV0cnkuYWRkRXZlbnRMaXN0ZW5lcigiY2xpY2siLCAoKSA9"
            "PiBsb2FkKCkpOwogICAgICBsaXN0SG9zdC5yZXBsYWNlQ2hpbGRyZW4oc3RhdGUoeyBraW5kOiAi"
            "ZXJyb3IiLCB0aXRsZTogIkNvdWxkbid0IHJ1biB0aGUgY2hlY2tzIiwgdGV4dDogZGVzY3JpYmUo"
            "ZXJyKSwgYWN0aW9uczogW3JldHJ5XSB9KSk7CiAgICAgIHJldHVybjsKICAgIH0gZmluYWxseSB7"
            "CiAgICAgIGJ1c3kgPSBmYWxzZTsKICAgICAgYWdhaW4uZGlzYWJsZWQgPSBmYWxzZTsKICAgIH0K"
            "ICAgIGlmIChkZXN0cm95ZWQpIHJldHVybjsKICAgIHJlbmRlcihib2R5KTsKICB9CgogIGZ1bmN0"
            "aW9uIHJlbmRlcihib2R5KSB7CiAgICBjb25zdCBjaGVja3MgPSAoQXJyYXkuaXNBcnJheShib2R5"
            "ICYmIGJvZHkuY2hlY2tzKSA/IGJvZHkuY2hlY2tzIDogW10pCiAgICAgIC5maWx0ZXIoKGMpID0+"
            "IGMgJiYgU1RBVEVTW2Muc3RhdGVdKQogICAgICAubWFwKChjLCBpKSA9PiAoeyBjLCBpIH0pKQog"
            "ICAgICAuc29ydCgoYSwgYikgPT4gU1RBVEVTW2EuYy5zdGF0ZV0ub3JkZXIgLSBTVEFURVNbYi5j"
            "LnN0YXRlXS5vcmRlciB8fCBhLmkgLSBiLmkpCiAgICAgIC5tYXAoKHsgYyB9KSA9PiBjKTsKICAg"
            "IGlmICghY2hlY2tzLmxlbmd0aCkgewogICAgICBsaXN0SG9zdC5yZXBsYWNlQ2hpbGRyZW4oc3Rh"
            "dGUoeyBraW5kOiAiZW1wdHkiLCBpY29uTmFtZTogInNoaWVsZCIsIHRpdGxlOiAiTm8gY2hlY2tz"
            "IiwgdGV4dDogIlRoaXMgc3lzdGVtIGdhdmUgbm8gY2hlY2tzIHRvIHNob3cuIiB9KSk7CiAgICAg"
            "IHJldHVybjsKICAgIH0KICAgIGNvbnN0IGNvdW50ID0gKHMpID0+IGNoZWNrcy5maWx0ZXIoKGMp"
            "ID0+IGMuc3RhdGUgPT09IHMpLmxlbmd0aDsKICAgIGNvbnN0IHBhcnRzID0gW107CiAgICBpZiAo"
            "Y291bnQoImF0dGVudGlvbiIpKSBwYXJ0cy5wdXNoKGAke2NvdW50KCJhdHRlbnRpb24iKX0gbmVl"
            "ZCR7Y291bnQoImF0dGVudGlvbiIpID09PSAxID8gInMiIDogIiJ9IGF0dGVudGlvbmApOwogICAg"
            "cGFydHMucHVzaChgJHtjb3VudCgib2siKX0gb25gKTsKICAgIGlmIChjb3VudCgidW5rbm93biIp"
            "KSBwYXJ0cy5wdXNoKGAke2NvdW50KCJ1bmtub3duIil9IGNhbid0IHRlbGxgKTsKICAgIGNvbnN0"
            "IHdoZW4gPSB0eXBlb2YgYm9keS5jaGVja2VkX2F0ID09PSAibnVtYmVyIiA/IGAgwrcgQ2hlY2tl"
            "ZCAke3RpbWVGbXQuZm9ybWF0KG5ldyBEYXRlKGJvZHkuY2hlY2tlZF9hdCAqIDEwMDApKX1gIDog"
            "IiI7CiAgICBzdW1tYXJ5LnRleHRDb250ZW50ID0gcGFydHMuam9pbigiIMK3ICIpICsgd2hlbjsK"
            "ICAgIGxpc3RIb3N0LnJlcGxhY2VDaGlsZHJlbihoKCJ1bCIsIHsgY2xhc3M6ICJzYS1zZWMtbGlz"
            "dCIgfSwgY2hlY2tzLm1hcChpdGVtKSkpOwogIH0KCiAgZnVuY3Rpb24gaXRlbShjKSB7CiAgICBj"
            "b25zdCBzdCA9IFNUQVRFU1tjLnN0YXRlXTsKICAgIHJldHVybiBoKCJsaSIsIHsgY2xhc3M6IGBs"
            "Zy1jYXJkIHNhLXNlYy1pdGVtIHNhLXNlYy0ke2Muc3RhdGV9YCwgYXR0cnM6IHsgImRhdGEtY2hl"
            "Y2siOiBTdHJpbmcoYy5pZCkgfSB9LCBbCiAgICAgIGgoImRpdiIsIHsgY2xhc3M6ICJzYS1zZWMt"
            "aGVhZCIgfSwgWwogICAgICAgIGgoImgyIiwgeyBjbGFzczogInNhLXNlYy10aXRsZSIsIHRleHQ6"
            "IFN0cmluZyhjLnRpdGxlKSB9KSwKICAgICAgICBoKCJzcGFuIiwgeyBjbGFzczogYGxnLWJhZGdl"
            "ICR7c3QuYmFkZ2V9YC50cmltKCkgfSwgW2ljb24oc3QuaWNvbk5hbWUsICJzYS1iYWRnZS1pIiks"
            "IHN0LndvcmRdKSwKICAgICAgXSksCiAgICAgIGgoInAiLCB7IGNsYXNzOiAic2Etc2VjLWRldGFp"
            "bCIsIHRleHQ6IFN0cmluZyhjLmRldGFpbCkgfSksCiAgICAgIGMuaG93ID8gaCgicCIsIHsgY2xh"
            "c3M6ICJzYS1zZWMtaG93IiwgdGV4dDogU3RyaW5nKGMuaG93KSB9KSA6IG51bGwsCiAgICBdKTsK"
            "ICB9CgogIGxvYWQoKTsKICByZXR1cm4gewogICAgZGVzdHJveSgpIHsKICAgICAgZGVzdHJveWVk"
            "ID0gdHJ1ZTsKICAgIH0sCiAgfTsKfQo="
        ),
    ),
    '/assets/js/shell.js': (
        'text/javascript; charset=utf-8',
        base64.b64decode(
            "Ly8gVGhlIHNpZ25lZC1pbiBhcHA6IHNpZGViYXIgKGJvdHRvbSBiYXIgb24gcGhvbmVzKSwgdGhl"
            "IGN1cnJlbnQgc2VjdGlvbiwgYW5kIHRoZSBmb290ZXIgd2l0aCB0aGUKLy8gdmVyc2lvbiwgaG9z"
            "dG5hbWUsIHByaXZpbGVnZSBiYWRnZSwgTG9nIG91dCBhbmQgU3RvcCBTaW1wbGVBZG1pbi4KLy8g"
            "ICBzdGFydFNoZWxsKHJvb3QsIHtvbkxvZ2dlZE91dChub3RpY2U/KSwgb25TdG9wcGVkKCl9KQov"
            "LyBUaGUgc2hlbGwgb3ducyB0aGUgb25lIC93cy9zdGF0cyBzdHJlYW06IGl0IGtlZXBzIHRoZSBs"
            "YXN0IDE1MCBmcmFtZXMgZm9yIHRoZSBkYXNoYm9hcmQsIGZlZWRzCi8vIHRoZSBpZGxlIGNvdW50"
            "ZG93biwgYW5kIHdoZW4gdGhlIHNvY2tldCBjbG9zZXMgd2l0aG91dCBhIGxvZ291dCBpdCBhc2tz"
            "IC9hcGkvc2Vzc2lvbiB3aGV0aGVyIHRoZQovLyBzZXJ2ZXIgaXMgZ29uZSAoc3RvcHBlZCkgb3Ig"
            "dGhlIHNlc3Npb24gZW5kZWQgKGJhY2sgdG8gbG9naW4pLiBXaXRoIHRoZSBkYXNoYm9hcmQgdHVy"
            "bmVkIG9mZiBpbgovLyBGRUFUVVJFUyB0aGVyZSBpcyBubyBzdHJlYW0gKHRoZSBzZXJ2ZXIgcmVm"
            "dXNlcyBpdCk7IHRoZSBjb3VudGRvd24gdGhlbiBydW5zIGZyb20gdGhlIGxhc3QgcmVxdWVzdC4K"
            "aW1wb3J0IHsgcmVxdWVzdCwgb3BlblN0YXRzLCBvbkFjdGl2aXR5LCBBcGlFcnJvciB9IGZyb20g"
            "Ii4vYXBpLmpzIjsKaW1wb3J0IHsgaCwgaWNvbiwgc3RhdGUgfSBmcm9tICIuL2RvbS5qcyI7Cmlt"
            "cG9ydCB7IG1hcmsgfSBmcm9tICIuL2dyYXBoaWNzLmpzIjsKaW1wb3J0IHsgc3RhcnRJZGxlV2F0"
            "Y2ggfSBmcm9tICIuL2lkbGUuanMiOwppbXBvcnQgeyBtb3VudERhc2hib2FyZCB9IGZyb20gIi4v"
            "ZGFzaGJvYXJkLmpzIjsKaW1wb3J0IHsgbW91bnRVc2VycyB9IGZyb20gIi4vdXNlcnMuanMiOwpp"
            "bXBvcnQgeyBtb3VudFNlY3VyaXR5IH0gZnJvbSAiLi9zZWN1cml0eS5qcyI7CmltcG9ydCB7IG1v"
            "dW50RmlsZXMgfSBmcm9tICIuL2ZpbGVzLmpzIjsKCmV4cG9ydCBjb25zdCBISVNUT1JZID0gMTUw"
            "OyAgIC8vIDUgbWludXRlcyBhdCBvbmUgZnJhbWUgZXZlcnkgMiBzCgpjb25zdCBTRUNUSU9OUyA9"
            "IFsKICB7IGlkOiAiZGFzaGJvYXJkIiwgbGFiZWw6ICJEYXNoYm9hcmQiLCBpY29uOiAib3ZlcnZp"
            "ZXciLCBmZWF0dXJlOiAiZGFzaGJvYXJkIiB9LAogIHsgaWQ6ICJmaWxlcyIsIGxhYmVsOiAiRmls"
            "ZXMiLCBpY29uOiAiZm9sZGVyIiwgZmVhdHVyZTogImZpbGVzIiB9LAogIHsgaWQ6ICJwcm9jZXNz"
            "ZXMiLCBsYWJlbDogIlByb2Nlc3NlcyIsIGljb246ICJhY3Rpdml0eSIsIGZlYXR1cmU6ICJwcm9j"
            "ZXNzZXMiLAogICAgdGV4dDogIlNlZSB3aGF0J3MgcnVubmluZywgc29ydGVkIGJ5IENQVSBvciBt"
            "ZW1vcnksIGFuZCBlbmQgYSBwcm9jZXNzIHRoYXQgbWlzYmVoYXZlcy4iIH0sCiAgeyBpZDogInRl"
            "cm1pbmFsIiwgbGFiZWw6ICJUZXJtaW5hbCIsIGljb246ICJ0ZXJtaW5hbCIsIGZlYXR1cmU6ICJ0"
            "ZXJtaW5hbCIsCiAgICB0ZXh0OiAiQSByZWFsIHNoZWxsIG9uIHRoaXMgY29tcHV0ZXIsIHJpZ2h0"
            "IGluIHRoZSBicm93c2VyLiIgfSwKICB7IGlkOiAic2VydmljZXMiLCBsYWJlbDogIlNlcnZpY2Vz"
            "IiwgaWNvbjogInNlcnZpY2UiLCBmZWF0dXJlOiAic2VydmljZXMiLAogICAgdGV4dDogIlN0YXJ0"
            "LCBzdG9wIGFuZCByZXN0YXJ0IHN5c3RlbSBzZXJ2aWNlcywgYW5kIHNlZSB3aGV0aGVyIGVhY2gg"
            "b25lIGlzIHJ1bm5pbmcuIiB9LAogIHsgaWQ6ICJsb2dzIiwgbGFiZWw6ICJMb2dzIiwgaWNvbjog"
            "ImZpbGUiLCBmZWF0dXJlOiAibG9ncyIsCiAgICB0ZXh0OiAiUmVhZCBhbmQgZm9sbG93IHRoZSBz"
            "eXN0ZW0gbG9ncywgd2l0aCBzZWFyY2guIiB9LAogIHsgaWQ6ICJ1c2VycyIsIGxhYmVsOiAiVXNl"
            "cnMiLCBpY29uOiAidXNlcnMiLCBmZWF0dXJlOiAidXNlcnMiIH0sCiAgeyBpZDogInNlY3VyaXR5"
            "IiwgbGFiZWw6ICJTZWN1cml0eSIsIGljb246ICJzaGllbGQiLCBmZWF0dXJlOiAic2VjdXJpdHki"
            "IH0sCiAgeyBpZDogInVwZGF0ZXMiLCBsYWJlbDogIlVwZGF0ZXMiLCBpY29uOiAiZG93bmxvYWQi"
            "LCBmZWF0dXJlOiAidXBkYXRlcyIsCiAgICB0ZXh0OiAiU2VlIHdoaWNoIHVwZGF0ZXMgYXJlIHdh"
            "aXRpbmcgYW5kIGluc3RhbGwgdGhlbS4iIH0sCiAgeyBpZDogInBvd2VyIiwgbGFiZWw6ICJQb3dl"
            "ciIsIGljb246ICJwb3dlciIsIGZlYXR1cmU6ICJwb3dlciIsCiAgICB0ZXh0OiAiUmVzdGFydCBv"
            "ciBzaHV0IGRvd24gdGhpcyBjb21wdXRlci4iIH0sCl07Cgpjb25zdCBSRUNPTk5FQ1RfVFJJRVMg"
            "PSAzOwoKZXhwb3J0IGFzeW5jIGZ1bmN0aW9uIHN0YXJ0U2hlbGwocm9vdCwgeyBvbkxvZ2dlZE91"
            "dCwgb25TdG9wcGVkIH0pIHsKICBsZXQgc3lzdGVtID0gbnVsbDsKICBsZXQgc3RyZWFtID0gbnVs"
            "bDsKICBsZXQgaWRsZSA9IG51bGw7CiAgbGV0IGVuZGVkID0gZmFsc2U7ICAgICAgICAgICAgLy8g"
            "bG9nZ2VkIG91dCwgc3RvcHBlZCBvciBzZXNzaW9uIGdvbmU6IGlnbm9yZSBsYXRlIHNvY2tldCBl"
            "dmVudHMKICBsZXQgdHJpZXMgPSAwOwogIGxldCByZWNvbm5lY3RUaW1lciA9IG51bGw7CiAgbGV0"
            "IGlkbGVFc3RpbWF0ZSA9IG51bGw7ICAgICAgLy8ge3ZhbHVlLCBhdH06IHNlY29uZHMgbGVmdCBh"
            "dCBhIG1vbWVudCAocGVyZm9ybWFuY2Uubm93KCkpCiAgbGV0IHZpZXcgPSBudWxsOyAgICAgICAg"
            "ICAgICAgLy8gdGhlIG1vdW50ZWQgc2VjdGlvbjoge2Rlc3Ryb3koKX0KICBjb25zdCBmcmFtZXMg"
            "PSBbXTsKICBjb25zdCBsaXN0ZW5lcnMgPSBuZXcgU2V0KCk7CiAgY29uc3Qgc3RyZWFtU3RhdGUg"
            "PSB7IGVycm9yOiBmYWxzZSB9OwoKICAvLyAtLS0tIGxvYWRpbmcgYW5kIGVycm9yIGJlZm9yZSB0"
            "aGUgc2hlbGwgZXhpc3RzIC0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tCiAgYXN5bmMgZnVuY3Rpb24gbG9hZCgpIHsKICAgIHJvb3QucmVwbGFjZUNoaWxkcmVuKGgo"
            "Im1haW4iLCB7IGNsYXNzOiAic2EtYm9vdCIsIGF0dHJzOiB7IGlkOiAibWFpbiIgfSB9LCBbCiAg"
            "ICAgIHN0YXRlKHsga2luZDogImxvYWRpbmciLCB0aXRsZTogIkxvYWRpbmcgU2ltcGxlQWRtaW7i"
            "gKYiIH0pLAogICAgXSkpOwogICAgdHJ5IHsKICAgICAgc3lzdGVtID0gYXdhaXQgcmVxdWVzdCgi"
            "R0VUIiwgIi9hcGkvc3lzdGVtIik7CiAgICB9IGNhdGNoIChlcnIpIHsKICAgICAgaWYgKGVyciBp"
            "bnN0YW5jZW9mIEFwaUVycm9yICYmIGVyci5zdGF0dXMgPT09IDQwMSkgcmV0dXJuIG9uTG9nZ2Vk"
            "T3V0KCk7CiAgICAgIGlmIChlcnIgaW5zdGFuY2VvZiBBcGlFcnJvciAmJiBlcnIuY29kZSA9PT0g"
            "Im5ldHdvcmsiKSByZXR1cm4gZW5kKG9uU3RvcHBlZCk7CiAgICAgIGNvbnN0IHJldHJ5ID0gaCgi"
            "YnV0dG9uIiwgeyBjbGFzczogImxnLWJ0biIsIHRleHQ6ICJUcnkgYWdhaW4iLCBhdHRyczogeyB0"
            "eXBlOiAiYnV0dG9uIiB9LCBvbjogeyBjbGljazogbG9hZCB9IH0pOwogICAgICByb290LnJlcGxh"
            "Y2VDaGlsZHJlbihoKCJtYWluIiwgeyBjbGFzczogInNhLWJvb3QiLCBhdHRyczogeyBpZDogIm1h"
            "aW4iIH0gfSwgWwogICAgICAgIHN0YXRlKHsga2luZDogImVycm9yIiwgdGl0bGU6ICJDb3VsZG4n"
            "dCBsb2FkIHRoaXMgY29tcHV0ZXIncyBkZXRhaWxzIiwgdGV4dDogZXJyLm1lc3NhZ2UsIGFjdGlv"
            "bnM6IFtyZXRyeV0gfSksCiAgICAgIF0pKTsKICAgICAgcmV0cnkuZm9jdXMoKTsKICAgICAgcmV0"
            "dXJuIHVuZGVmaW5lZDsKICAgIH0KICAgIC8vIExvYWRpbmcgL2FwaS9zeXN0ZW0gd2FzIGFjdGl2"
            "aXR5OiBzdGFydCB0aGUgZXN0aW1hdGUgaGVyZSwgZnJhbWVzIHJlZmluZSBpdC4KICAgIGlmIChz"
            "eXN0ZW0uaWRsZV90aW1lb3V0X3MgPiAwKSBpZGxlRXN0aW1hdGUgPSB7IHZhbHVlOiBzeXN0ZW0u"
            "aWRsZV90aW1lb3V0X3MsIGF0OiBwZXJmb3JtYW5jZS5ub3coKSB9OwogICAgYnVpbGQoKTsKICAg"
            "IGlmIChkYXNoYm9hcmRPbigpKSBjb25uZWN0KCk7CiAgICBpZGxlID0gc3RhcnRJZGxlV2F0Y2go"
            "aWRsZVJlbWFpbmluZywga2VlcFJ1bm5pbmcpOwogICAgcmV0dXJuIHVuZGVmaW5lZDsKICB9Cgog"
            "IC8vICJLZWVwIHJ1bm5pbmciOiBhIDQwMSBtZWFucyB0aGUgc2Vzc2lvbiBoYXMgYWxyZWFkeSBl"
            "bmRlZCwgc28gZ28gYmFjayB0byBsb2dpbi4KICBhc3luYyBmdW5jdGlvbiBrZWVwUnVubmluZygp"
            "IHsKICAgIHRyeSB7CiAgICAgIGF3YWl0IHJlcXVlc3QoIlBPU1QiLCAiL2FwaS9rZWVwYWxpdmUi"
            "KTsKICAgIH0gY2F0Y2ggKGVycikgewogICAgICBpZiAoZXJyIGluc3RhbmNlb2YgQXBpRXJyb3Ig"
            "JiYgZXJyLnN0YXR1cyA9PT0gNDAxKSB7CiAgICAgICAgZW5kKCgpID0+IG9uTG9nZ2VkT3V0KCJZ"
            "b3VyIHNlc3Npb24gZW5kZWQuIExvZyBpbiBhZ2FpbiB0byBjb250aW51ZS4iKSk7CiAgICAgICAg"
            "cmV0dXJuOwogICAgICB9CiAgICAgIHRocm93IGVycjsKICAgIH0KICB9CgogIC8vIC0tLS0gdGhl"
            "IGlkbGUgZXN0aW1hdGUgLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0KICBmdW5jdGlvbiBpZGxlUmVtYWluaW5nKCkgewog"
            "ICAgaWYgKCFpZGxlRXN0aW1hdGUgfHwgaWRsZUVzdGltYXRlLnZhbHVlID09PSBudWxsIHx8IGlk"
            "bGVFc3RpbWF0ZS52YWx1ZSA9PT0gdW5kZWZpbmVkKSByZXR1cm4gbnVsbDsKICAgIHJldHVybiBp"
            "ZGxlRXN0aW1hdGUudmFsdWUgLSAocGVyZm9ybWFuY2Uubm93KCkgLSBpZGxlRXN0aW1hdGUuYXQp"
            "IC8gMTAwMDsKICB9CiAgb25BY3Rpdml0eSgoKSA9PiB7CiAgICAvLyBFdmVyeSBhdXRoZW50aWNh"
            "dGVkIHJlcXVlc3QgcmVzdGFydHMgdGhlIHNlcnZlcidzIGlkbGUgdGltZXIuCiAgICBpZiAoc3lz"
            "dGVtICYmIHN5c3RlbS5pZGxlX3RpbWVvdXRfcyA+IDApIGlkbGVFc3RpbWF0ZSA9IHsgdmFsdWU6"
            "IHN5c3RlbS5pZGxlX3RpbWVvdXRfcywgYXQ6IHBlcmZvcm1hbmNlLm5vdygpIH07CiAgfSk7Cgog"
            "IC8vIC0tLS0gdGhlIHN0YXRzIHN0cmVhbSAtLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0KICBmdW5jdGlvbiBjb25uZWN0"
            "KCkgewogICAgY2xlYXJUaW1lb3V0KHJlY29ubmVjdFRpbWVyKTsKICAgIGlmIChzdHJlYW0pIHN0"
            "cmVhbS5jbG9zZSgpOwogICAgc3RyZWFtID0gb3BlblN0YXRzKG9uRnJhbWUsIG9uU3RyZWFtQ2xv"
            "c2VkKTsKICB9CgogIGZ1bmN0aW9uIG9uRnJhbWUoZnJhbWUpIHsKICAgIHRyaWVzID0gMDsKICAg"
            "IGlmIChzdHJlYW1TdGF0ZS5lcnJvcikgewogICAgICBzdHJlYW1TdGF0ZS5lcnJvciA9IGZhbHNl"
            "OwogICAgICBmb3IgKGNvbnN0IGZuIG9mIGxpc3RlbmVycykgZm4oeyB0eXBlOiAicmVjb3ZlcmVk"
            "IiB9KTsKICAgIH0KICAgIGlmICgiaWRsZV9yZW1haW5pbmdfcyIgaW4gZnJhbWUpIGlkbGVFc3Rp"
            "bWF0ZSA9IHsgdmFsdWU6IGZyYW1lLmlkbGVfcmVtYWluaW5nX3MsIGF0OiBwZXJmb3JtYW5jZS5u"
            "b3coKSB9OwogICAgZnJhbWVzLnB1c2goZnJhbWUpOwogICAgaWYgKGZyYW1lcy5sZW5ndGggPiBI"
            "SVNUT1JZKSBmcmFtZXMuc3BsaWNlKDAsIGZyYW1lcy5sZW5ndGggLSBISVNUT1JZKTsKICAgIGZv"
            "ciAoY29uc3QgZm4gb2YgbGlzdGVuZXJzKSBmbih7IHR5cGU6ICJmcmFtZSIsIGZyYW1lIH0pOwog"
            "IH0KCiAgYXN5bmMgZnVuY3Rpb24gb25TdHJlYW1DbG9zZWQoKSB7CiAgICBzdHJlYW0gPSBudWxs"
            "OwogICAgaWYgKGVuZGVkKSByZXR1cm47CiAgICBsZXQgc2Vzc2lvbjsKICAgIHRyeSB7CiAgICAg"
            "IHNlc3Npb24gPSBhd2FpdCByZXF1ZXN0KCJHRVQiLCAiL2FwaS9zZXNzaW9uIik7CiAgICB9IGNh"
            "dGNoIHsKICAgICAgcmV0dXJuIGVuZChvblN0b3BwZWQpOyAgICAgICAgICAgLy8gbm9ib2R5IGFu"
            "c3dlcnM6IHRoZSBzZXJ2ZXIgaGFzIHN0b3BwZWQKICAgIH0KICAgIGlmIChlbmRlZCkgcmV0dXJu"
            "IHVuZGVmaW5lZDsKICAgIGlmICghc2Vzc2lvbiB8fCAhc2Vzc2lvbi5hdXRoZW50aWNhdGVkKSBy"
            "ZXR1cm4gZW5kKCgpID0+IG9uTG9nZ2VkT3V0KCJZb3VyIHNlc3Npb24gZW5kZWQuIExvZyBpbiBh"
            "Z2FpbiB0byBjb250aW51ZS4iKSk7CiAgICB0cmllcyArPSAxOwogICAgaWYgKHRyaWVzIDw9IFJF"
            "Q09OTkVDVF9UUklFUykgewogICAgICByZWNvbm5lY3RUaW1lciA9IHNldFRpbWVvdXQoY29ubmVj"
            "dCwgMTAwMCAqIHRyaWVzKTsKICAgIH0gZWxzZSB7CiAgICAgIHN0cmVhbVN0YXRlLmVycm9yID0g"
            "dHJ1ZTsKICAgICAgZm9yIChjb25zdCBmbiBvZiBsaXN0ZW5lcnMpIGZuKHsgdHlwZTogImVycm9y"
            "IiB9KTsKICAgIH0KICAgIHJldHVybiB1bmRlZmluZWQ7CiAgfQoKICBjb25zdCBzdGF0c0FwaSA9"
            "IHsKICAgIGZyYW1lcywKICAgIHN1YnNjcmliZShmbikgewogICAgICBsaXN0ZW5lcnMuYWRkKGZu"
            "KTsKICAgICAgcmV0dXJuICgpID0+IGxpc3RlbmVycy5kZWxldGUoZm4pOwogICAgfSwKICAgIGdl"
            "dCBlcnJvcigpIHsgcmV0dXJuIHN0cmVhbVN0YXRlLmVycm9yOyB9LAogICAgcmV0cnkoKSB7CiAg"
            "ICAgIHRyaWVzID0gMDsKICAgICAgc3RyZWFtU3RhdGUuZXJyb3IgPSBmYWxzZTsKICAgICAgY29u"
            "bmVjdCgpOwogICAgfSwKICB9OwoKICAvLyAtLS0tIGxlYXZpbmc6IGxvZ291dCwgc3RvcCwgc2Vz"
            "c2lvbiBnb25lIC0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tCiAgZnVuY3Rpb24gZW5kKG5leHQpIHsKICAgIGlmIChlbmRlZCkgcmV0dXJuIHVuZGVmaW5l"
            "ZDsKICAgIGVuZGVkID0gdHJ1ZTsKICAgIGNsZWFyVGltZW91dChyZWNvbm5lY3RUaW1lcik7CiAg"
            "ICBpZiAoc3RyZWFtKSBzdHJlYW0uY2xvc2UoKTsKICAgIHN0cmVhbSA9IG51bGw7CiAgICBpZiAo"
            "aWRsZSkgaWRsZS5zdG9wKCk7CiAgICBpZiAodmlldykgdmlldy5kZXN0cm95KCk7CiAgICBvbkFj"
            "dGl2aXR5KG51bGwpOwogICAgd2luZG93LnJlbW92ZUV2ZW50TGlzdGVuZXIoImhhc2hjaGFuZ2Ui"
            "LCByb3V0ZSk7CiAgICByZXR1cm4gbmV4dCgpOwogIH0KCiAgYXN5bmMgZnVuY3Rpb24gbG9nb3V0"
            "KGJ1dHRvbikgewogICAgYnV0dG9uLmRpc2FibGVkID0gdHJ1ZTsKICAgIHRyeSB7CiAgICAgIGF3"
            "YWl0IHJlcXVlc3QoIlBPU1QiLCAiL2FwaS9sb2dvdXQiKTsKICAgIH0gY2F0Y2ggKGVycikgewog"
            "ICAgICBpZiAoZXJyLmNvZGUgPT09ICJuZXR3b3JrIikgcmV0dXJuIGVuZChvblN0b3BwZWQpOwog"
            "ICAgICBpZiAoZXJyLnN0YXR1cyAhPT0gNDAxKSB7CiAgICAgICAgYnV0dG9uLmRpc2FibGVkID0g"
            "ZmFsc2U7CiAgICAgICAgTGFkYUdsYXNzLnRvYXN0KCJDb3VsZG4ndCBsb2cgb3V0IiwgeyB0eXBl"
            "OiAiYmFkIiwgZGVzY3JpcHRpb246IGVyci5tZXNzYWdlIH0pOwogICAgICAgIHJldHVybiB1bmRl"
            "ZmluZWQ7CiAgICAgIH0KICAgIH0KICAgIHJldHVybiBlbmQoKCkgPT4gb25Mb2dnZWRPdXQoIllv"
            "dSdyZSBsb2dnZWQgb3V0LiIpKTsKICB9CgogIGFzeW5jIGZ1bmN0aW9uIHN0b3AoYnV0dG9uKSB7"
            "CiAgICBjb25zdCBvayA9IGF3YWl0IExhZGFHbGFzcy5jb25maXJtKHsKICAgICAgdGl0bGU6ICJT"
            "dG9wIFNpbXBsZUFkbWluPyIsCiAgICAgIGJvZHk6IGBTaW1wbGVBZG1pbiBvbiAke3N5c3RlbS5o"
            "b3N0bmFtZX0gc3RvcHMgYW5kIHRoaXMgcGFnZSBzdG9wcyB3b3JraW5nLiBUbyB1c2UgaXQgYWdh"
            "aW4sIHN0YXJ0IHRoZSBzY3JpcHQgb24gdGhhdCBjb21wdXRlci5gLAogICAgICBjb25maXJtTGFi"
            "ZWw6ICJTdG9wIFNpbXBsZUFkbWluIiwKICAgICAgY2FuY2VsTGFiZWw6ICJLZWVwIHJ1bm5pbmci"
            "LAogICAgICBkYW5nZXI6IHRydWUsCiAgICB9KTsKICAgIGlmICghb2spIHJldHVybiB1bmRlZmlu"
            "ZWQ7CiAgICBidXR0b24uZGlzYWJsZWQgPSB0cnVlOwogICAgdHJ5IHsKICAgICAgYXdhaXQgcmVx"
            "dWVzdCgiUE9TVCIsICIvYXBpL3N0b3AiKTsKICAgIH0gY2F0Y2ggKGVycikgewogICAgICBpZiAo"
            "ZXJyLmNvZGUgIT09ICJuZXR3b3JrIikgewogICAgICAgIGJ1dHRvbi5kaXNhYmxlZCA9IGZhbHNl"
            "OwogICAgICAgIExhZGFHbGFzcy50b2FzdCgiQ291bGRuJ3Qgc3RvcCBTaW1wbGVBZG1pbiIsIHsg"
            "dHlwZTogImJhZCIsIGRlc2NyaXB0aW9uOiBlcnIubWVzc2FnZSB9KTsKICAgICAgICByZXR1cm4g"
            "dW5kZWZpbmVkOwogICAgICB9CiAgICB9CiAgICByZXR1cm4gZW5kKG9uU3RvcHBlZCk7CiAgfQoK"
            "ICAvLyAtLS0tIGxheW91dCAtLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tCiAgbGV0IHNlY3Rpb25Ib3N0"
            "ID0gbnVsbDsKICBjb25zdCBuYXZMaW5rcyA9IFtdOwoKICBmdW5jdGlvbiBkYXNoYm9hcmRPbigp"
            "IHsKICAgIHJldHVybiB2aXNpYmxlU2VjdGlvbnMoKS5zb21lKChzZWMpID0+IHNlYy5pZCA9PT0g"
            "ImRhc2hib2FyZCIpOwogIH0KCiAgZnVuY3Rpb24gdmlzaWJsZVNlY3Rpb25zKCkgewogICAgY29u"
            "c3QgZmVhdHVyZXMgPSAoc3lzdGVtICYmIHN5c3RlbS5mZWF0dXJlcykgfHwge307CiAgICByZXR1"
            "cm4gU0VDVElPTlMuZmlsdGVyKChzZWMpID0+ICFzZWMuZmVhdHVyZSB8fCBmZWF0dXJlc1tzZWMu"
            "ZmVhdHVyZV0gIT09IGZhbHNlKTsKICB9CgogIGZ1bmN0aW9uIG5hdkl0ZW0oc2VjLCBjbHMpIHsK"
            "ICAgIC8vIGFyaWEtbGFiZWw6IG9uIHBob25lcyB0aGUgYm90dG9tIGJhciBzaG93cyBvbmx5IGlj"
            "b25zICh0aGUgYWN0aXZlIHRhYiBrZWVwcyBpdHMgdGV4dCkuCiAgICBjb25zdCBsaW5rID0gaCgi"
            "YSIsIHsgY2xhc3M6IGNscywgYXR0cnM6IHsgaHJlZjogYCMvJHtzZWMuaWR9YCwgImRhdGEtc2Vj"
            "dGlvbiI6IHNlYy5pZCwgImFyaWEtbGFiZWwiOiBzZWMubGFiZWwgfSB9LCBbCiAgICAgIGljb24o"
            "c2VjLmljb24pLAogICAgICBoKCJzcGFuIiwgeyBjbGFzczogInNhLW5hdi1sYWJlbCIsIHRleHQ6"
            "IHNlYy5sYWJlbCB9KSwKICAgIF0pOwogICAgbmF2TGlua3MucHVzaChsaW5rKTsKICAgIHJldHVy"
            "biBsaW5rOwogIH0KCiAgZnVuY3Rpb24gYnVpbGQoKSB7CiAgICBjb25zdCBzZWN0aW9ucyA9IHZp"
            "c2libGVTZWN0aW9ucygpOwogICAgY29uc3QgbG9nb3V0QnRuID0gaCgiYnV0dG9uIiwgeyBjbGFz"
            "czogImxnLWJ0biBsZy1idG4tZ2hvc3Qgc2EtZm9vdGVyLWJ0biIsIGF0dHJzOiB7IHR5cGU6ICJi"
            "dXR0b24iIH0gfSwgW2ljb24oImxvZ291dCIpLCAiTG9nIG91dCJdKTsKICAgIGxvZ291dEJ0bi5h"
            "ZGRFdmVudExpc3RlbmVyKCJjbGljayIsICgpID0+IGxvZ291dChsb2dvdXRCdG4pKTsKICAgIGNv"
            "bnN0IHN0b3BCdG4gPSBoKCJidXR0b24iLCB7IGNsYXNzOiAibGctYnRuIGxnLWJ0bi1kYW5nZXIg"
            "c2EtZm9vdGVyLWJ0biIsIGF0dHJzOiB7IHR5cGU6ICJidXR0b24iIH0gfSwgW2ljb24oInBvd2Vy"
            "IiksICJTdG9wIFNpbXBsZUFkbWluIl0pOwogICAgc3RvcEJ0bi5hZGRFdmVudExpc3RlbmVyKCJj"
            "bGljayIsICgpID0+IHN0b3Aoc3RvcEJ0bikpOwoKICAgIHNlY3Rpb25Ib3N0ID0gaCgiZGl2Iiwg"
            "eyBjbGFzczogInNhLXNlY3Rpb24iIH0pOwogICAgY29uc3Qgc2lkZWJhciA9IGgoImFzaWRlIiwg"
            "eyBjbGFzczogImxnLXNpZGViYXIgc2Etc2lkZWJhciIgfSwgWwogICAgICBoKCJkaXYiLCB7IGNs"
            "YXNzOiAibGctYnJhbmQgc2EtYnJhbmQiIH0sIFtoKCJzcGFuIiwgeyBjbGFzczogImxnLW1hcmsg"
            "c2EtbWFyayIgfSwgW21hcmsoKV0pLCBoKCJzcGFuIiwgeyB0ZXh0OiAiU2ltcGxlQWRtaW4iIH0p"
            "XSksCiAgICAgIGgoIm5hdiIsIHsgY2xhc3M6ICJsZy1uYXYgc2EtbmF2IiwgYXR0cnM6IHsgImFy"
            "aWEtbGFiZWwiOiAiU2VjdGlvbnMiIH0gfSwgc2VjdGlvbnMubWFwKChzZWMpID0+IG5hdkl0ZW0o"
            "c2VjLCAic2EtbmF2LWxpbmsiKSkpLAogICAgXSk7CiAgICBjb25zdCB0YWJiYXIgPSBoKCJuYXYi"
            "LCB7IGNsYXNzOiAic2EtdGFiYmFyIiwgYXR0cnM6IHsgImFyaWEtbGFiZWwiOiAiU2VjdGlvbnMi"
            "IH0gfSwKICAgICAgc2VjdGlvbnMubWFwKChzZWMpID0+IG5hdkl0ZW0oc2VjLCAic2EtdGFiIikp"
            "KTsKICAgIGNvbnN0IGZvb3RlciA9IGgoImZvb3RlciIsIHsgY2xhc3M6ICJzYS1mb290ZXIiIH0s"
            "IFsKICAgICAgaCgiZGl2IiwgeyBjbGFzczogInNhLWZvb3Rlci1pbmZvIiB9LCBbCiAgICAgICAg"
            "aCgic3BhbiIsIHsgY2xhc3M6ICJzYS1mb290ZXItaXRlbSIsIHRleHQ6IGBWZXJzaW9uICR7c3lz"
            "dGVtLnZlcnNpb259YCB9KSwKICAgICAgICBoKCJzcGFuIiwgeyBjbGFzczogInNhLWZvb3Rlci1p"
            "dGVtIHNhLWZvb3Rlci1ob3N0IiB9LCBbbWFyaygpLCBoKCJzcGFuIiwgeyB0ZXh0OiBzeXN0ZW0u"
            "aG9zdG5hbWUgfSldKSwKICAgICAgICBzeXN0ZW0uZWxldmF0ZWQKICAgICAgICAgID8gaCgic3Bh"
            "biIsIHsgY2xhc3M6ICJsZy1iYWRnZSBsZy1iYWRnZS13YXJuIHNhLXJvbGUiLCB0ZXh0OiAiQWRt"
            "aW5pc3RyYXRvciIgfSkKICAgICAgICAgIDogaCgic3BhbiIsIHsgY2xhc3M6ICJsZy1iYWRnZSBz"
            "YS1yb2xlIiwgdGV4dDogIlN0YW5kYXJkIHVzZXIiIH0pLAogICAgICBdKSwKICAgICAgaCgiZGl2"
            "IiwgeyBjbGFzczogInNhLWZvb3Rlci1hY3Rpb25zIiB9LCBbbG9nb3V0QnRuLCBzdG9wQnRuXSks"
            "CiAgICBdKTsKICAgIGNvbnN0IG1haW4gPSBoKCJtYWluIiwgeyBjbGFzczogInNhLW1haW4iLCBh"
            "dHRyczogeyBpZDogIm1haW4iLCB0YWJpbmRleDogIi0xIiB9IH0sIFtzZWN0aW9uSG9zdF0pOwog"
            "ICAgY29uc3Qgc2tpcCA9IGgoImEiLCB7IGNsYXNzOiAic2Etc2tpcCBsZy1idG4iLCB0ZXh0OiAi"
            "U2tpcCB0byBjb250ZW50IiwgYXR0cnM6IHsgaHJlZjogIiNtYWluIiB9IH0pOwogICAgc2tpcC5h"
            "ZGRFdmVudExpc3RlbmVyKCJjbGljayIsIChldmVudCkgPT4gewogICAgICBldmVudC5wcmV2ZW50"
            "RGVmYXVsdCgpOwogICAgICBtYWluLmZvY3VzKCk7CiAgICB9KTsKICAgIHJvb3QucmVwbGFjZUNo"
            "aWxkcmVuKAogICAgICBza2lwLAogICAgICBoKCJkaXYiLCB7IGNsYXNzOiAic2EtYXBwIiB9LCBb"
            "c2lkZWJhciwgaCgiZGl2IiwgeyBjbGFzczogInNhLWNvbnRlbnQiIH0sIFttYWluLCBmb290ZXJd"
            "KV0pLAogICAgICB0YWJiYXIsCiAgICApOwogICAgd2luZG93LmFkZEV2ZW50TGlzdGVuZXIoImhh"
            "c2hjaGFuZ2UiLCByb3V0ZSk7CiAgICByb3V0ZSgpOwogIH0KCiAgZnVuY3Rpb24gY3VycmVudCgp"
            "IHsKICAgIGNvbnN0IGlkID0gKGxvY2F0aW9uLmhhc2gubWF0Y2goL14jXC8oW2Etel0rKSQvKSB8"
            "fCBbXSlbMV07CiAgICBjb25zdCBzZWN0aW9ucyA9IHZpc2libGVTZWN0aW9ucygpOwogICAgcmV0"
            "dXJuIHNlY3Rpb25zLmZpbmQoKHNlYykgPT4gc2VjLmlkID09PSBpZCkgfHwgc2VjdGlvbnNbMF0g"
            "fHwgbnVsbDsKICB9CgogIGZ1bmN0aW9uIHJvdXRlKGV2ZW50KSB7CiAgICBjb25zdCBzZWMgPSBj"
            "dXJyZW50KCk7CiAgICBmb3IgKGNvbnN0IGxpbmsgb2YgbmF2TGlua3MpIHsKICAgICAgaWYgKHNl"
            "YyAmJiBsaW5rLmRhdGFzZXQuc2VjdGlvbiA9PT0gc2VjLmlkKSB7CiAgICAgICAgbGluay5zZXRB"
            "dHRyaWJ1dGUoImFyaWEtY3VycmVudCIsICJwYWdlIik7CiAgICAgICAgLy8gVGhlIHBob25lIGJh"
            "ciBzY3JvbGxzIGluc2lkZSBpdHNlbGYgd2hlbiB0aGUgc2VjdGlvbnMgZG9uJ3QgYWxsIGZpdDog"
            "a2VlcCB0aGUgYWN0aXZlIG9uZSBpbiB2aWV3LgogICAgICAgIGlmIChsaW5rLmNsYXNzTGlzdC5j"
            "b250YWlucygic2EtdGFiIikgJiYgbGluay5zY3JvbGxJbnRvVmlldykgbGluay5zY3JvbGxJbnRv"
            "Vmlldyh7IGlubGluZTogIm5lYXJlc3QiLCBibG9jazogIm5lYXJlc3QiIH0pOwogICAgICB9CiAg"
            "ICAgIGVsc2UgbGluay5yZW1vdmVBdHRyaWJ1dGUoImFyaWEtY3VycmVudCIpOwogICAgfQogICAg"
            "aWYgKHZpZXcpIHZpZXcuZGVzdHJveSgpOwogICAgdmlldyA9IG51bGw7CiAgICBkb2N1bWVudC50"
            "aXRsZSA9IHNlYyA/IGAke3NlYy5sYWJlbH0g4oCTIFNpbXBsZUFkbWluYCA6ICJTaW1wbGVBZG1p"
            "biI7CiAgICBjb25zdCBwYWdlID0gaCgiZGl2IiwgeyBjbGFzczogInNhLXBhZ2UiIH0pOwogICAg"
            "c2VjdGlvbkhvc3QucmVwbGFjZUNoaWxkcmVuKHBhZ2UpOwogICAgLy8gU2VjdGlvbiB0cmFuc2l0"
            "aW9uOiByZXN0YXJ0IHRoZSBlbnRyYW5jZSBhbmltYXRpb24gb24gZWFjaCBjaGFuZ2UgKG5vbmUg"
            "dW5kZXIgcmVkdWNlZCBtb3Rpb24pLgogICAgc2VjdGlvbkhvc3QuY2xhc3NMaXN0LnJlbW92ZSgi"
            "c2EtZW50ZXIiKTsKICAgIHZvaWQgc2VjdGlvbkhvc3Qub2Zmc2V0V2lkdGg7CiAgICBzZWN0aW9u"
            "SG9zdC5jbGFzc0xpc3QuYWRkKCJzYS1lbnRlciIpOwogICAgaWYgKCFzZWMpIHsKICAgICAgcGFn"
            "ZS5hcHBlbmQoCiAgICAgICAgaCgiaGVhZGVyIiwgeyBjbGFzczogInNhLXBhZ2UtaGVhZCIgfSwg"
            "W2goImgxIiwgeyBjbGFzczogInNhLXBhZ2UtdGl0bGUiLCB0ZXh0OiAiU2ltcGxlQWRtaW4iIH0p"
            "XSksCiAgICAgICAgaCgic2VjdGlvbiIsIHsgY2xhc3M6ICJsZy1jYXJkIHNhLWxhdGVyIiB9LCBb"
            "CiAgICAgICAgICBzdGF0ZSh7CiAgICAgICAgICAgIGtpbmQ6ICJlbXB0eSIsCiAgICAgICAgICAg"
            "IGljb25OYW1lOiAib3ZlcnZpZXciLAogICAgICAgICAgICB0aXRsZTogIkV2ZXJ5IHNlY3Rpb24g"
            "aXMgdHVybmVkIG9mZiIsCiAgICAgICAgICAgIHRleHQ6ICJGRUFUVVJFUyBpbiB0aGUgc2V0dGlu"
            "Z3MgYXQgdGhlIHRvcCBvZiB0aGUgU2ltcGxlQWRtaW4gZmlsZSB0dXJucyBldmVyeSBzZWN0aW9u"
            "IG9mZi4gVHVybiBvbmUgb24gdGhlcmUgYW5kIHN0YXJ0IFNpbXBsZUFkbWluIGFnYWluLiIsCiAg"
            "ICAgICAgICB9KSwKICAgICAgICBdKSwKICAgICAgKTsKICAgIH0gZWxzZSBpZiAoc2VjLmlkID09"
            "PSAiZGFzaGJvYXJkIikgewogICAgICB2aWV3ID0gbW91bnREYXNoYm9hcmQocGFnZSwgeyBzeXN0"
            "ZW0sIHN0YXRzOiBzdGF0c0FwaSB9KTsKICAgIH0gZWxzZSBpZiAoc2VjLmlkID09PSAidXNlcnMi"
            "KSB7CiAgICAgIHZpZXcgPSBtb3VudFVzZXJzKHBhZ2UsIHsgb3M6IHN5c3RlbSAmJiBzeXN0ZW0u"
            "b3MgfSk7CiAgICB9IGVsc2UgaWYgKHNlYy5pZCA9PT0gImZpbGVzIikgewogICAgICB2aWV3ID0g"
            "bW91bnRGaWxlcyhwYWdlLCB7IGVkaXRvcjogIShzeXN0ZW0gJiYgc3lzdGVtLmZlYXR1cmVzICYm"
            "IHN5c3RlbS5mZWF0dXJlcy5lZGl0b3IgPT09IGZhbHNlKSB9KTsKICAgIH0gZWxzZSBpZiAoc2Vj"
            "LmlkID09PSAic2VjdXJpdHkiKSB7CiAgICAgIHZpZXcgPSBtb3VudFNlY3VyaXR5KHBhZ2UpOwog"
            "ICAgfSBlbHNlIHsKICAgICAgcGFnZS5hcHBlbmQoCiAgICAgICAgaCgiaGVhZGVyIiwgeyBjbGFz"
            "czogInNhLXBhZ2UtaGVhZCIgfSwgW2goImgxIiwgeyBjbGFzczogInNhLXBhZ2UtdGl0bGUiLCB0"
            "ZXh0OiBzZWMubGFiZWwgfSldKSwKICAgICAgICBoKCJzZWN0aW9uIiwgeyBjbGFzczogImxnLWNh"
            "cmQgc2EtbGF0ZXIiIH0sIFsKICAgICAgICAgIHN0YXRlKHsga2luZDogImVtcHR5IiwgaWNvbk5h"
            "bWU6IHNlYy5pY29uLCB0aXRsZTogIkNvbWluZyBpbiBhIGxhdGVyIHZlcnNpb24iLCB0ZXh0OiBz"
            "ZWMudGV4dCB9KSwKICAgICAgICBdKSwKICAgICAgKTsKICAgIH0KICAgIGlmIChldmVudCkgewog"
            "ICAgICBjb25zdCBoZWFkaW5nID0gcGFnZS5xdWVyeVNlbGVjdG9yKCJoMSIpOwogICAgICBpZiAo"
            "aGVhZGluZykgewogICAgICAgIGhlYWRpbmcuc2V0QXR0cmlidXRlKCJ0YWJpbmRleCIsICItMSIp"
            "OwogICAgICAgIGhlYWRpbmcuZm9jdXMoeyBwcmV2ZW50U2Nyb2xsOiB0cnVlIH0pOwogICAgICB9"
            "CiAgICB9CiAgfQoKICBhd2FpdCBsb2FkKCk7Cn0K"
        ),
    ),
    '/assets/js/users.js': (
        'text/javascript; charset=utf-8',
        base64.b64decode(
            "Ly8gVGhlIFVzZXJzIHNlY3Rpb246IHRoZSBhY2NvdW50cyBvbiB0aGlzIGNvbXB1dGVyLCB0aGVp"
            "ciBncm91cHMsIGFuZCB0aGUgY2hhbmdlcyBhbiBhZG1pbmlzdHJhdG9yCi8vIGNhbiBtYWtlIChu"
            "ZXcgdXNlciwgZ3JvdXBzLCBwYXNzd29yZCwgbG9jaywgZGVsZXRlKS4gQVBJOiBkb2NzL2FwaS5t"
            "ZCwgIlVzZXJzIGFuZCBncm91cHMiLgovLyAgIG1vdW50VXNlcnMocGFnZSwge29zfSkgLT4ge2Rl"
            "c3Ryb3koKX0gICBvczogIkxpbnV4IiBvciAibWFjT1MiLCBmcm9tIC9hcGkvc3lzdGVtCi8vIEV2"
            "ZXJ5IG5hbWUgYW5kIG1lc3NhZ2UgZnJvbSB0aGUgc2VydmVyIGdvZXMgaW4gYXMgdGV4dCAodGV4"
            "dENvbnRlbnQgdmlhIGgoKSk7IHBhc3N3b3JkcyBsaXZlCi8vIG9ubHkgaW4gYSBwYXNzd29yZCBm"
            "aWVsZCwgYXJlIHNlbnQgb25jZSBpbiBhIHJlcXVlc3QgYm9keSwgYW5kIGFyZSBjbGVhcmVkIHdo"
            "ZW4gdGhlIGZvcm0gY2xvc2VzLgovLyBXaXRob3V0IGFkbWluaXN0cmF0b3IgcmlnaHRzIHRoZSBs"
            "aXN0IHN0aWxsIHdvcmtzOyBldmVyeSBjaGFuZ2UgYWN0aW9uIHN0YXlzIGZvY3VzYWJsZSBidXQK"
            "Ly8gZ3JleWVkIChhcmlhLWRpc2FibGVkKSB3aXRoIGEgbG9jayBpY29uLCBhbmQgYWN0aXZhdGlu"
            "ZyBvbmUgZXhwbGFpbnMgd2h5IGluIGEgdG9hc3QgKHRoZSBzaGFyZWQKLy8gcnVsZSBpcyBpbiBy"
            "aWdodHMuanMpLgppbXBvcnQgeyBBcGlFcnJvciwgdXNlcnNBcGkgfSBmcm9tICIuL2FwaS5qcyI7"
            "CmltcG9ydCB7IGgsIGljb24sIHN0YXRlIH0gZnJvbSAiLi9kb20uanMiOwppbXBvcnQgeyBORUVE"
            "U19BRE1JTiwgY3JlYXRlR3VhcmRzIH0gZnJvbSAiLi9yaWdodHMuanMiOwoKY29uc3QgTkFNRV9S"
            "RSA9IC9eW2Etel9dW2EtejAtOV8tXXswLDMxfSQvOwpjb25zdCBCQU5ORVIgPSAiUnVuIFNpbXBs"
            "ZUFkbWluIGFzIGFkbWluaXN0cmF0b3IgLyByb290IHRvIG1hbmFnZSB1c2Vycy4iOwpjb25zdCBO"
            "RUVEU19IVFRQUyA9ICJVc2UgSFRUUFMgdG8gc2V0IHBhc3N3b3JkcyBmcm9tIGFub3RoZXIgZGV2"
            "aWNlLiI7CmNvbnN0IE5PVF9MT0FERUQgPSAiVXNlcnMgY291bGRuJ3QgYmUgbG9hZGVkLiBUcnkg"
            "UmV0cnkuIjsKY29uc3QgQ1VSUkVOVF9SRUFTT04gPSAiWW91IGNhbid0IGxvY2sgb3IgZGVsZXRl"
            "IHRoZSBhY2NvdW50IFNpbXBsZUFkbWluIHJ1bnMgYXMuIjsKY29uc3QgUEFTU1dPUkRfQ0hBUlMg"
            "PSAiQUJDREVGR0hJSktMTU5PUFFSU1RVVldYWVphYmNkZWZnaGlqa2xtbm9wcXJzdHV2d3h5ejAx"
            "MjM0NTY3ODkiOwpjb25zdCBQQVNTV09SRF9MRU5HVEggPSAxNjsKY29uc3QgTUFYX0NISVBTID0g"
            "MzsKLy8gTGludXggZ3JvdXBzIHdob3NlIG1lbWJlcnMgY2FuIG1ha2UgdGhlbXNlbHZlcyByb290"
            "IChkb2NrZXIvbHhkL2xpYnZpcnQgcnVuIHByaXZpbGVnZWQKLy8gY29udGFpbmVycyBvciBWTXMs"
            "IGRpc2sgcmVhZHMgcmF3IGRpc2tzLCBzaGFkb3cgcmVhZHMgcGFzc3dvcmQgaGFzaGVzLCByb290"
            "IG93bnMgc3lzdGVtIGZpbGVzKS4KLy8gSm9pbmluZyBvbmUgZ2V0cyB0aGUgc2FtZSAiZnVsbCBj"
            "b250cm9sIiBjb25maXJtYXRpb24gYXMgYW4gYWRtaW5pc3RyYXRvciBncm91cC4KY29uc3QgUk9P"
            "VF9FUVVJVkFMRU5UX0dST1VQUyA9IFsiZG9ja2VyIiwgImx4ZCIsICJkaXNrIiwgInNoYWRvdyIs"
            "ICJsaWJ2aXJ0IiwgInJvb3QiXTsKCmxldCBjb3VudGVyID0gMDsKY29uc3QgdWlkID0gKHByZWZp"
            "eCkgPT4gYCR7cHJlZml4fS0keysrY291bnRlcn1gOwpjb25zdCB0b2FzdCA9ICh0aXRsZSwgb3B0"
            "cykgPT4gTGFkYUdsYXNzLnRvYXN0KHRpdGxlLCBvcHRzKTsKCi8vIDE2IGNoYXJhY3RlcnMgZnJv"
            "bSBsZXR0ZXJzIGFuZCBkaWdpdHMsIGRyYXduIHdpdGggcmVqZWN0aW9uIHNhbXBsaW5nIHNvIGVh"
            "Y2ggaXMgdW5pZm9ybS4KZXhwb3J0IGZ1bmN0aW9uIGdlbmVyYXRlUGFzc3dvcmQoKSB7CiAgY29u"
            "c3QgbGltaXQgPSBNYXRoLmZsb29yKDIgKiogMzIgLyBQQVNTV09SRF9DSEFSUy5sZW5ndGgpICog"
            "UEFTU1dPUkRfQ0hBUlMubGVuZ3RoOwogIGNvbnN0IGJ1ZiA9IG5ldyBVaW50MzJBcnJheSgxKTsK"
            "ICBsZXQgb3V0ID0gIiI7CiAgd2hpbGUgKG91dC5sZW5ndGggPCBQQVNTV09SRF9MRU5HVEgpIHsK"
            "ICAgIGNyeXB0by5nZXRSYW5kb21WYWx1ZXMoYnVmKTsKICAgIGlmIChidWZbMF0gPCBsaW1pdCkg"
            "b3V0ICs9IFBBU1NXT1JEX0NIQVJTW2J1ZlswXSAlIFBBU1NXT1JEX0NIQVJTLmxlbmd0aF07CiAg"
            "fQogIHJldHVybiBvdXQ7Cn0KCmZ1bmN0aW9uIGRlc2NyaWJlKGVycikgewogIGlmICghKGVyciBp"
            "bnN0YW5jZW9mIEFwaUVycm9yKSkgcmV0dXJuICJTb21ldGhpbmcgd2VudCB3cm9uZy4iOwogIGlm"
            "IChlcnIuY29kZSA9PT0gIm5lZWRzX2h0dHBzIikgcmV0dXJuIE5FRURTX0hUVFBTOwogIGlmIChl"
            "cnIuY29kZSA9PT0gIm5vdF9lbGV2YXRlZCIpIHJldHVybiBORUVEU19BRE1JTjsKICByZXR1cm4g"
            "ZXJyLm1lc3NhZ2U7Cn0KCmV4cG9ydCBmdW5jdGlvbiBtb3VudFVzZXJzKHBhZ2UsIHsgb3MgfSA9"
            "IHt9KSB7CiAgbGV0IGRhdGEgPSBudWxsOyAgICAgICAgICAgICAgIC8vIHRoZSBsYXN0IGdvb2Qg"
            "R0VUIC9hcGkvdXNlcnMKICBsZXQgc2hvd1N5c3RlbSA9IGZhbHNlOwogIGxldCBxdWVyeSA9ICIi"
            "OwogIGxldCBkZXN0cm95ZWQgPSBmYWxzZTsKICBsZXQgZHJhd2VyVmlldyA9IG51bGw7ICAgICAg"
            "ICAgLy8ge25hbWUsIGRpYWxvZywgcmVuZGVyKCl9IHdoaWxlIGEgdXNlcidzIGRyYXdlciBpcyBv"
            "cGVuCiAgY29uc3Qgb3ZlcmxheXMgPSBuZXcgU2V0KCk7ICAgIC8vIGV2ZXJ5IGRpYWxvZyB0aGlz"
            "IHNlY3Rpb24gb3BlbmVkLCByZW1vdmVkIG9uIGRlc3Ryb3kKICBjb25zdCBsb2FkZWQgPSAoKSA9"
            "PiAhIWRhdGE7CiAgY29uc3QgZWxldmF0ZWQgPSAoKSA9PiAhIShkYXRhICYmIGRhdGEuZWxldmF0"
            "ZWQpOwogIGNvbnN0IHsgZ3VhcmQsIHN5bmM6IHN5bmNHdWFyZHMgfSA9IGNyZWF0ZUd1YXJkcyh7"
            "IGVsZXZhdGVkLCBsb2FkZWQsIG9uTm90TG9hZGVkOiAoKSA9PiB0b2FzdChOT1RfTE9BREVELCB7"
            "IHR5cGU6ICJiYWQiIH0pIH0pOwoKICAvLyAtLS0tIHBhZ2UgZnJhbWUgLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0KICBjb25zdCBuZXdVc2VyQnRuID0gZ3VhcmQoYnV0dG9uKHsgbGFiZWw6ICJOZXcgdXNl"
            "ciIsIGljb25OYW1lOiAicGx1cyIsIHByaW1hcnk6IHRydWUgfSksIHN0YXJ0Q3JlYXRlKTsKICBj"
            "b25zdCBiYW5uZXJIb3N0ID0gaCgiZGl2Iik7CiAgY29uc3QgbGlzdEhvc3QgPSBoKCJkaXYiKTsK"
            "ICBjb25zdCBzZWFyY2ggPSBoKCJpbnB1dCIsIHsgY2xhc3M6ICJsZy1pbnB1dCIsIGF0dHJzOiB7"
            "IHR5cGU6ICJzZWFyY2giLCAiYXJpYS1sYWJlbCI6ICJTZWFyY2ggdXNlcnMiLCBwbGFjZWhvbGRl"
            "cjogIlNlYXJjaCB1c2VycyIsIGF1dG9jb21wbGV0ZTogIm9mZiIsIHNwZWxsY2hlY2s6ICJmYWxz"
            "ZSIgfSB9KTsKICBzZWFyY2guYWRkRXZlbnRMaXN0ZW5lcigiaW5wdXQiLCAoKSA9PiB7CiAgICBx"
            "dWVyeSA9IHNlYXJjaC52YWx1ZS50cmltKCkudG9Mb3dlckNhc2UoKTsKICAgIHJlbmRlckxpc3Qo"
            "KTsKICB9KTsKICBjb25zdCBzeXN0ZW1Ub2dnbGUgPSBoKCJpbnB1dCIsIHsgY2xhc3M6ICJsZy10"
            "b2dnbGUiLCBhdHRyczogeyB0eXBlOiAiY2hlY2tib3giLCBpZDogdWlkKCJzYS1zeXMiKSB9IH0p"
            "OwogIHN5c3RlbVRvZ2dsZS5hZGRFdmVudExpc3RlbmVyKCJjaGFuZ2UiLCAoKSA9PiB7CiAgICBz"
            "aG93U3lzdGVtID0gc3lzdGVtVG9nZ2xlLmNoZWNrZWQ7CiAgICByZW5kZXJMaXN0KCk7CiAgfSk7"
            "CiAgY29uc3QgdG9vbHMgPSBoKCJkaXYiLCB7IGNsYXNzOiAic2EtdXNlcnMtdG9vbHMiIH0sIFsK"
            "ICAgIGgoImRpdiIsIHsgY2xhc3M6ICJsZy1zZWFyY2ggc2EtdXNlcnMtc2VhcmNoIiB9LCBbaCgi"
            "c3BhbiIsIHsgY2xhc3M6ICJsZy1pY29uIHNhLWkgc2EtaS1zZWFyY2giLCBhdHRyczogeyAiYXJp"
            "YS1oaWRkZW4iOiAidHJ1ZSIgfSB9KSwgc2VhcmNoXSksCiAgICBoKCJsYWJlbCIsIHsgY2xhc3M6"
            "ICJzYS1zd2l0Y2giLCBhdHRyczogeyBmb3I6IHN5c3RlbVRvZ2dsZS5pZCB9IH0sIFtzeXN0ZW1U"
            "b2dnbGUsIGgoInNwYW4iLCB7IHRleHQ6ICJTaG93IHN5c3RlbSBhY2NvdW50cyIgfSldKSwKICBd"
            "KTsKICBwYWdlLmNsYXNzTGlzdC5hZGQoInNhLXVzZXJzLXBhZ2UiKTsKICBwYWdlLmFwcGVuZCgK"
            "ICAgIGgoImhlYWRlciIsIHsgY2xhc3M6ICJzYS1wYWdlLWhlYWQiIH0sIFtoKCJoMSIsIHsgY2xh"
            "c3M6ICJzYS1wYWdlLXRpdGxlIiwgdGV4dDogIlVzZXJzIiB9KSwgbmV3VXNlckJ0bl0pLAogICAg"
            "YmFubmVySG9zdCwKICAgIHRvb2xzLAogICAgbGlzdEhvc3QsCiAgKTsKCiAgLy8gLS0tLSBidXR0"
            "b25zIHRoYXQgbmVlZCBhZG1pbmlzdHJhdG9yIHJpZ2h0cyAtLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tCiAgZnVuY3Rpb24gYnV0dG9uKHsgbGFiZWwsIGlj"
            "b25OYW1lLCBwcmltYXJ5LCBkYW5nZXIsIGdob3N0IH0pIHsKICAgIGNvbnN0IGNscyA9IFsibGct"
            "YnRuIiwgcHJpbWFyeSA/ICJsZy1idG4tcHJpbWFyeSIgOiAiIiwgZGFuZ2VyID8gImxnLWJ0bi1k"
            "YW5nZXIiIDogIiIsIGdob3N0ID8gImxnLWJ0bi1naG9zdCIgOiAiIl0uZmlsdGVyKEJvb2xlYW4p"
            "LmpvaW4oIiAiKTsKICAgIGNvbnN0IGIgPSBoKCJidXR0b24iLCB7IGNsYXNzOiBjbHMsIGF0dHJz"
            "OiB7IHR5cGU6ICJidXR0b24iIH0gfSwgW2ljb25OYW1lID8gaWNvbihpY29uTmFtZSkgOiBudWxs"
            "LCBoKCJzcGFuIiwgeyB0ZXh0OiBsYWJlbCB9KV0pOwogICAgYi5kYXRhc2V0LmxhYmVsID0gbGFi"
            "ZWw7CiAgICByZXR1cm4gYjsKICB9CgogIC8vIC0tLS0gbG9hZGluZyAtLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLQogIGFzeW5jIGZ1bmN0aW9uIGxvYWQoeyBxdWlldCB9ID0ge30pIHsKICAgIGlmICgh"
            "cXVpZXQpIHsKICAgICAgbGlzdEhvc3QucmVwbGFjZUNoaWxkcmVuKHN0YXRlKHsga2luZDogImxv"
            "YWRpbmciLCB0aXRsZTogIkxvYWRpbmcgdXNlcnPigKYiIH0pKTsKICAgIH0KICAgIHRyeSB7CiAg"
            "ICAgIGRhdGEgPSBhd2FpdCB1c2Vyc0FwaS5saXN0KCk7CiAgICB9IGNhdGNoIChlcnIpIHsKICAg"
            "ICAgaWYgKGRlc3Ryb3llZCkgcmV0dXJuIGZhbHNlOwogICAgICBpZiAocXVpZXQgJiYgZGF0YSkg"
            "ewogICAgICAgIHRvYXN0KCJDb3VsZG4ndCByZWZyZXNoIHRoZSBsaXN0IiwgeyB0eXBlOiAiYmFk"
            "IiwgZGVzY3JpcHRpb246IGRlc2NyaWJlKGVycikgfSk7CiAgICAgICAgcmV0dXJuIGZhbHNlOwog"
            "ICAgICB9CiAgICAgIGRhdGEgPSBudWxsOwogICAgICBjb25zdCByZXRyeSA9IGgoImJ1dHRvbiIs"
            "IHsgY2xhc3M6ICJsZy1idG4iLCB0ZXh0OiAiUmV0cnkiLCBhdHRyczogeyB0eXBlOiAiYnV0dG9u"
            "IiB9IH0pOwogICAgICByZXRyeS5hZGRFdmVudExpc3RlbmVyKCJjbGljayIsICgpID0+IGxvYWQo"
            "KSk7CiAgICAgIGxpc3RIb3N0LnJlcGxhY2VDaGlsZHJlbihzdGF0ZSh7IGtpbmQ6ICJlcnJvciIs"
            "IHRpdGxlOiAiQ291bGRuJ3QgbG9hZCB0aGUgdXNlcnMiLCB0ZXh0OiBkZXNjcmliZShlcnIpLCBh"
            "Y3Rpb25zOiBbcmV0cnldIH0pKTsKICAgICAgcmVuZGVyQmFubmVyKCk7CiAgICAgIHN5bmNHdWFy"
            "ZHMoKTsKICAgICAgcmV0dXJuIGZhbHNlOwogICAgfQogICAgaWYgKGRlc3Ryb3llZCkgcmV0dXJu"
            "IGZhbHNlOwogICAgcmVuZGVyQmFubmVyKCk7CiAgICByZW5kZXJMaXN0KCk7CiAgICBzeW5jR3Vh"
            "cmRzKCk7CiAgICBpZiAoZHJhd2VyVmlldykgZHJhd2VyVmlldy5yZW5kZXIoKTsKICAgIHJldHVy"
            "biB0cnVlOwogIH0KCiAgZnVuY3Rpb24gcmVuZGVyQmFubmVyKCkgewogICAgaWYgKCFkYXRhIHx8"
            "IGRhdGEuZWxldmF0ZWQpIHsKICAgICAgYmFubmVySG9zdC5yZXBsYWNlQ2hpbGRyZW4oKTsKICAg"
            "ICAgcmV0dXJuOwogICAgfQogICAgYmFubmVySG9zdC5yZXBsYWNlQ2hpbGRyZW4oaCgiZGl2Iiwg"
            "eyBjbGFzczogImxnLWFsZXJ0IGxnLWFsZXJ0LXdhcm4gc2EtdXNlcnMtYmFubmVyIiwgYXR0cnM6"
            "IHsgcm9sZTogInN0YXR1cyIgfSB9LCBbCiAgICAgIGljb24oImxvY2siLCAic2EtaS1sIiksCiAg"
            "ICAgIGgoInAiLCB7IHRleHQ6IEJBTk5FUiB9KSwKICAgIF0pKTsKICB9CgogIC8vIC0tLS0gdGhl"
            "IGxpc3QgLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLQogIGNvbnN0IGFjdGlvbmFibGUgPSAodSkgPT4g"
            "TkFNRV9SRS50ZXN0KHUubmFtZSk7CgogIGZ1bmN0aW9uIHJlbmRlckxpc3QoKSB7CiAgICBpZiAo"
            "IWRhdGEpIHJldHVybjsKICAgIGNvbnN0IHBlb3BsZSA9IGRhdGEudXNlcnMuZmlsdGVyKCh1KSA9"
            "PiAhdS5zeXN0ZW0pOwogICAgY29uc3Qgcm93cyA9IGRhdGEudXNlcnMuZmlsdGVyKCh1KSA9PiAo"
            "c2hvd1N5c3RlbSB8fCAhdS5zeXN0ZW0pCiAgICAgICYmICghcXVlcnkgfHwgdS5uYW1lLnRvTG93"
            "ZXJDYXNlKCkuaW5jbHVkZXMocXVlcnkpIHx8IFN0cmluZyh1LmZ1bGxfbmFtZSB8fCAiIikudG9M"
            "b3dlckNhc2UoKS5pbmNsdWRlcyhxdWVyeSkpKTsKICAgIGlmICghcm93cy5sZW5ndGgpIHsKICAg"
            "ICAgaWYgKCFxdWVyeSAmJiAhc2hvd1N5c3RlbSAmJiAhcGVvcGxlLmxlbmd0aCkgewogICAgICAg"
            "IGNvbnN0IGNyZWF0ZSA9IGd1YXJkKGJ1dHRvbih7IGxhYmVsOiAiTmV3IHVzZXIiLCBpY29uTmFt"
            "ZTogInBsdXMiLCBwcmltYXJ5OiB0cnVlIH0pLCBzdGFydENyZWF0ZSk7CiAgICAgICAgbGlzdEhv"
            "c3QucmVwbGFjZUNoaWxkcmVuKGgoInNlY3Rpb24iLCB7IGNsYXNzOiAibGctY2FyZCIgfSwgWwog"
            "ICAgICAgICAgc3RhdGUoeyBraW5kOiAiZW1wdHkiLCBpY29uTmFtZTogInVzZXJzIiwgdGl0bGU6"
            "ICJPbmx5IHN5c3RlbSBhY2NvdW50cyBoZXJlLiBDcmVhdGUgdGhlIGZpcnN0IHVzZXIuIiwgYWN0"
            "aW9uczogW2NyZWF0ZV0gfSksCiAgICAgICAgXSkpOwogICAgICB9IGVsc2UgewogICAgICAgIGxp"
            "c3RIb3N0LnJlcGxhY2VDaGlsZHJlbihoKCJzZWN0aW9uIiwgeyBjbGFzczogImxnLWNhcmQiIH0s"
            "IFsKICAgICAgICAgIHN0YXRlKHsga2luZDogImVtcHR5IiwgaWNvbk5hbWU6ICJzZWFyY2giLCB0"
            "aXRsZTogYE5vIHVzZXJzIG1hdGNoIOKAnCR7c2VhcmNoLnZhbHVlLnRyaW0oKX3igJ0uYCwgdGV4"
            "dDogc2hvd1N5c3RlbSA/IG51bGwgOiAiU3lzdGVtIGFjY291bnRzIGFyZSBoaWRkZW4uIFR1cm4g"
            "b24g4oCcU2hvdyBzeXN0ZW0gYWNjb3VudHPigJ0gdG8gaW5jbHVkZSB0aGVtLiIgfSksCiAgICAg"
            "ICAgXSkpOwogICAgICB9CiAgICAgIHJldHVybjsKICAgIH0KICAgIGNvbnN0IHRhYmxlID0gaCgi"
            "dGFibGUiLCB7IGNsYXNzOiAibGctdGFibGUgc2EtdXNlcnMiIH0sIFsKICAgICAgaCgiY2FwdGlv"
            "biIsIHsgY2xhc3M6ICJsZy1zci1vbmx5IiwgdGV4dDogIkFjY291bnRzIG9uIHRoaXMgY29tcHV0"
            "ZXIiIH0pLAogICAgICBoKCJ0aGVhZCIsIHt9LCBbaCgidHIiLCB7fSwgWwogICAgICAgIGgoInRo"
            "IiwgeyBhdHRyczogeyBzY29wZTogImNvbCIgfSwgdGV4dDogIlVzZXIiIH0pLAogICAgICAgIGgo"
            "InRoIiwgeyBhdHRyczogeyBzY29wZTogImNvbCIgfSwgdGV4dDogIkdyb3VwcyIgfSksCiAgICAg"
            "ICAgaCgidGgiLCB7IGF0dHJzOiB7IHNjb3BlOiAiY29sIiB9LCB0ZXh0OiAiU3RhdHVzIiB9KSwK"
            "ICAgICAgICBoKCJ0aCIsIHsgYXR0cnM6IHsgc2NvcGU6ICJjb2wiIH0gfSwgW2goInNwYW4iLCB7"
            "IGNsYXNzOiAibGctc3Itb25seSIsIHRleHQ6ICJPcGVuIiB9KV0pLAogICAgICBdKV0pLAogICAg"
            "ICBoKCJ0Ym9keSIsIHt9LCByb3dzLm1hcCh1c2VyUm93KSksCiAgICBdKTsKICAgIGxpc3RIb3N0"
            "LnJlcGxhY2VDaGlsZHJlbihoKCJzZWN0aW9uIiwgeyBjbGFzczogImxnLWNhcmQgc2EtdXNlcnMt"
            "Y2FyZCIgfSwgW2goImRpdiIsIHsgY2xhc3M6ICJsZy10YWJsZS13cmFwIiB9LCBbdGFibGVdKV0p"
            "KTsKICB9CgogIGZ1bmN0aW9uIGJhZGdlKHRleHQsIGNscywgaWNvbk5hbWUpIHsKICAgIHJldHVy"
            "biBoKCJzcGFuIiwgeyBjbGFzczogYGxnLWJhZGdlICR7Y2xzIHx8ICIifWAudHJpbSgpIH0sIFtp"
            "Y29uTmFtZSA/IGljb24oaWNvbk5hbWUsICJzYS1iYWRnZS1pIikgOiBudWxsLCB0ZXh0XSk7CiAg"
            "fQoKICBmdW5jdGlvbiB1c2VyUm93KHUpIHsKICAgIGNvbnN0IG9rID0gYWN0aW9uYWJsZSh1KTsK"
            "ICAgIGxldCBuYW1lTm9kZTsKICAgIGlmIChvaykgewogICAgICBuYW1lTm9kZSA9IGgoImJ1dHRv"
            "biIsIHsgY2xhc3M6ICJzYS11c2VyLWxpbmsiLCB0ZXh0OiB1Lm5hbWUsIGF0dHJzOiB7IHR5cGU6"
            "ICJidXR0b24iLCAiYXJpYS1sYWJlbCI6IGBNYW5hZ2UgJHt1Lm5hbWV9YCB9IH0pOwogICAgICBu"
            "YW1lTm9kZS5hZGRFdmVudExpc3RlbmVyKCJjbGljayIsICgpID0+IG9wZW5Vc2VyKHUubmFtZSwg"
            "bmFtZU5vZGUpKTsKICAgIH0gZWxzZSB7CiAgICAgIG5hbWVOb2RlID0gaCgic3BhbiIsIHsgY2xh"
            "c3M6ICJzYS11c2VyLW5hbWUiLCB0ZXh0OiB1Lm5hbWUgfSk7CiAgICB9CiAgICBjb25zdCBzdWIg"
            "PSBbdS5mdWxsX25hbWUsIGBJRCAke3UuaWR9YF0uZmlsdGVyKCh4KSA9PiB4ICE9PSAiIiAmJiB4"
            "ICE9PSB1bmRlZmluZWQgJiYgeCAhPT0gbnVsbCkuam9pbigiIMK3ICIpOwogICAgY29uc3QgZ3Jv"
            "dXBzID0gdS5ncm91cHMgfHwgW107CiAgICBjb25zdCBjaGlwcyA9IGdyb3Vwcy5zbGljZSgwLCBN"
            "QVhfQ0hJUFMpLm1hcCgoZykgPT4gaCgic3BhbiIsIHsgY2xhc3M6ICJsZy1jaGlwIGxnLXBsYWlu"
            "IiwgdGV4dDogZyB9KSk7CiAgICBpZiAoZ3JvdXBzLmxlbmd0aCA+IE1BWF9DSElQUykgY2hpcHMu"
            "cHVzaChoKCJzcGFuIiwgeyBjbGFzczogImxnLWNoaXAgbGctcGxhaW4iLCB0ZXh0OiBgKyR7Z3Jv"
            "dXBzLmxlbmd0aCAtIE1BWF9DSElQU31gIH0pKTsKICAgIGNvbnN0IHN0YXR1cyA9IFtdOwogICAg"
            "aWYgKHUuY3VycmVudCkgc3RhdHVzLnB1c2goYmFkZ2UoIllvdSIsICJsZy1iYWRnZS1vayIpKTsK"
            "ICAgIGlmICh1LmFkbWluKSBzdGF0dXMucHVzaChiYWRnZSgiQWRtaW5pc3RyYXRvciIsICJsZy1i"
            "YWRnZS13YXJuIikpOwogICAgaWYgKHUubG9ja2VkID09PSB0cnVlKSBzdGF0dXMucHVzaChiYWRn"
            "ZSgiTG9ja2VkIiwgImxnLWJhZGdlLWJhZCIsICJsb2NrIikpOwogICAgaWYgKHUuc3lzdGVtKSBz"
            "dGF0dXMucHVzaChiYWRnZSgiU3lzdGVtIikpOwogICAgaWYgKCFvaykgc3RhdHVzLnB1c2goYmFk"
            "Z2UoIlJlYWQtb25seSIpKTsKICAgIGNvbnN0IHRyID0gaCgidHIiLCB7IGNsYXNzOiAic2EtdXNl"
            "ciIsIGF0dHJzOiB7ICJkYXRhLXVzZXIiOiB1Lm5hbWUgfSB9LCBbCiAgICAgIGgoInRkIiwgeyBj"
            "bGFzczogInNhLXVzZXItbWFpbiIgfSwgW25hbWVOb2RlLCBoKCJzcGFuIiwgeyBjbGFzczogInNh"
            "LXVzZXItc3ViIGxnLW11dGVkIGxnLXNtYWxsIiwgdGV4dDogc3ViIH0pXSksCiAgICAgIGgoInRk"
            "IiwgeyBjbGFzczogInNhLXVzZXItZ3JvdXBzIiB9LCBbaCgiZGl2IiwgeyBjbGFzczogInNhLWNo"
            "aXBzIiB9LCBjaGlwcyldKSwKICAgICAgaCgidGQiLCB7IGNsYXNzOiAic2EtdXNlci1zdGF0dXMi"
            "IH0sIFtoKCJkaXYiLCB7IGNsYXNzOiAic2EtYmFkZ2VzIiB9LCBzdGF0dXMpXSksCiAgICAgIGgo"
            "InRkIiwgeyBjbGFzczogInNhLXVzZXItZ28iIH0sIFtvayA/IGljb24oImNoZXZyb24tcmlnaHQi"
            "LCAic2EtaS1sIikgOiBudWxsXSksCiAgICBdKTsKICAgIGlmIChvaykgewogICAgICAvLyBUaGUg"
            "d2hvbGUgcm93IChjYXJkIG9uIHBob25lcykgb3BlbnMgdGhlIHVzZXI7IHRoZSBjaGV2cm9uIGlz"
            "IHRoZSB2aXNpYmxlIGN1ZS4KICAgICAgdHIuY2xhc3NMaXN0LmFkZCgic2EtdXNlci1vcGVuIik7"
            "CiAgICAgIHRyLmFkZEV2ZW50TGlzdGVuZXIoImNsaWNrIiwgKGV2ZW50KSA9PiB7CiAgICAgICAg"
            "aWYgKGV2ZW50LnRhcmdldC5jbG9zZXN0KCJidXR0b24iKSkgcmV0dXJuOwogICAgICAgIG9wZW5V"
            "c2VyKHUubmFtZSwgbmFtZU5vZGUpOwogICAgICB9KTsKICAgIH0KICAgIHJldHVybiB0cjsKICB9"
            "CgogIC8vIC0tLS0gb3ZlcmxheXM6IGRyYXdlcnMgYW5kIGRpYWxvZ3MgLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLQogIGZ1bmN0aW9uIG9w"
            "ZW4oZGlhbG9nLCB0cmlnZ2VyLCBvbkNsb3NlKSB7CiAgICBkb2N1bWVudC5ib2R5LmFwcGVuZChk"
            "aWFsb2cpOwogICAgb3ZlcmxheXMuYWRkKGRpYWxvZyk7CiAgICBMYWRhR2xhc3Mub3ZlcmxheS5v"
            "cGVuKGRpYWxvZywgewogICAgICB0cmlnZ2VyOiB0cmlnZ2VyIHx8IGRvY3VtZW50LmFjdGl2ZUVs"
            "ZW1lbnQsCiAgICAgIG1vZGFsOiB0cnVlLAogICAgICBvbkNsb3NlOiAodmFsdWUpID0+IHsKICAg"
            "ICAgICBvdmVybGF5cy5kZWxldGUoZGlhbG9nKTsKICAgICAgICBkaWFsb2cucmVtb3ZlKCk7CiAg"
            "ICAgICAgaWYgKG9uQ2xvc2UpIG9uQ2xvc2UodmFsdWUpOwogICAgICB9LAogICAgfSk7CiAgfQog"
            "IGNvbnN0IGNsb3NlT3ZlcmxheSA9IChkaWFsb2cpID0+IExhZGFHbGFzcy5vdmVybGF5LmNsb3Nl"
            "KGRpYWxvZywgIiIpOwoKICAvLyBBIG1vZGFsIHdpdGggYSBmb3JtOiBDYW5jZWwsIGFuZCBhIHN1"
            "Ym1pdCBidXR0b24gdGhhdCBydW5zIGBzdWJtaXQoKWAgKHRydWUgY2xvc2VzIGl0KS4KICBmdW5j"
            "dGlvbiBmb3JtRGlhbG9nKHsgdGl0bGUsIGNvbnRlbnQsIGNvbmZpcm1MYWJlbCwgZGFuZ2VyLCBz"
            "dWJtaXQsIHRyaWdnZXIsIGZvY3VzIH0pIHsKICAgIGNvbnN0IHRpdGxlSWQgPSB1aWQoInNhLWRs"
            "ZyIpOwogICAgY29uc3QgY2FuY2VsID0gaCgiYnV0dG9uIiwgeyBjbGFzczogImxnLWJ0biIsIHRl"
            "eHQ6ICJDYW5jZWwiLCBhdHRyczogeyB0eXBlOiAiYnV0dG9uIiwgImRhdGEtbGctY2xvc2UiOiB0"
            "cnVlLCB2YWx1ZTogImNhbmNlbCIgfSB9KTsKICAgIGNvbnN0IG9rID0gaCgiYnV0dG9uIiwgeyBj"
            "bGFzczogYGxnLWJ0biAke2RhbmdlciA/ICJsZy1idG4tZGFuZ2VyIiA6ICJsZy1idG4tcHJpbWFy"
            "eSJ9YCwgdGV4dDogY29uZmlybUxhYmVsLCBhdHRyczogeyB0eXBlOiAic3VibWl0IiB9IH0pOwog"
            "ICAgY29uc3QgZm9ybSA9IGgoImZvcm0iLCB7IGF0dHJzOiB7IG5vdmFsaWRhdGU6IHRydWUgfSB9"
            "LCBbCiAgICAgIGgoImgyIiwgeyBjbGFzczogImxnLW1vZGFsLXRpdGxlIiwgdGV4dDogdGl0bGUs"
            "IGF0dHJzOiB7IGlkOiB0aXRsZUlkIH0gfSksCiAgICAgIGgoImRpdiIsIHsgY2xhc3M6ICJsZy1t"
            "b2RhbC1ib2R5IHNhLW1vZGFsLWJvZHkiIH0sIGNvbnRlbnQpLAogICAgICBoKCJkaXYiLCB7IGNs"
            "YXNzOiAibGctbW9kYWwtYWN0aW9ucyIgfSwgW2NhbmNlbCwgb2tdKSwKICAgIF0pOwogICAgY29u"
            "c3QgZGlhbG9nID0gaCgiZGlhbG9nIiwgeyBjbGFzczogImxnLW1vZGFsIHNhLXVzZXJzLW1vZGFs"
            "IiwgYXR0cnM6IHsgImFyaWEtbGFiZWxsZWRieSI6IHRpdGxlSWQgfSB9LCBbZm9ybV0pOwogICAg"
            "bGV0IGJ1c3kgPSBmYWxzZTsKICAgIGZvcm0uYWRkRXZlbnRMaXN0ZW5lcigic3VibWl0IiwgYXN5"
            "bmMgKGV2ZW50KSA9PiB7CiAgICAgIGV2ZW50LnByZXZlbnREZWZhdWx0KCk7CiAgICAgIGlmIChi"
            "dXN5IHx8IG9rLmRpc2FibGVkKSByZXR1cm47CiAgICAgIGJ1c3kgPSB0cnVlOwogICAgICBvay5z"
            "ZXRBdHRyaWJ1dGUoImFyaWEtYnVzeSIsICJ0cnVlIik7CiAgICAgIGxldCBkb25lID0gZmFsc2U7"
            "CiAgICAgIHRyeSB7CiAgICAgICAgZG9uZSA9IGF3YWl0IHN1Ym1pdCgpOwogICAgICB9IGZpbmFs"
            "bHkgewogICAgICAgIGJ1c3kgPSBmYWxzZTsKICAgICAgICBvay5yZW1vdmVBdHRyaWJ1dGUoImFy"
            "aWEtYnVzeSIpOwogICAgICB9CiAgICAgIGlmIChkb25lKSBjbG9zZU92ZXJsYXkoZGlhbG9nKTsK"
            "ICAgIH0pOwogICAgb3BlbihkaWFsb2csIHRyaWdnZXIpOwogICAgaWYgKGZvY3VzKSBmb2N1cy5m"
            "b2N1cygpOwogICAgcmV0dXJuIHsgZGlhbG9nLCBvayB9OwogIH0KCiAgZnVuY3Rpb24gZmllbGQo"
            "bGFiZWwsIGNvbnRyb2wsIGhlbHApIHsKICAgIGNvbnN0IGlkID0gY29udHJvbC5pZCB8fCAoY29u"
            "dHJvbC5pZCA9IHVpZCgic2EtZiIpKTsKICAgIGNvbnN0IGVyciA9IGgoInAiLCB7IGNsYXNzOiAi"
            "bGctZmllbGQtZXJyb3Igc2EtZmllbGQtZXJyb3IiLCBhdHRyczogeyBpZDogYCR7aWR9LWVycmAg"
            "fSB9KTsKICAgIGNvbnN0IGhlbHBOb2RlID0gaGVscCA/IGgoInAiLCB7IGNsYXNzOiAibGctbXV0"
            "ZWQgbGctc21hbGwgc2EtaGVscCIsIHRleHQ6IGhlbHAsIGF0dHJzOiB7IGlkOiBgJHtpZH0taGVs"
            "cGAgfSB9KSA6IG51bGw7CiAgICBjb25zdCB3cmFwID0gaCgiZGl2IiwgeyBjbGFzczogImxnLWZp"
            "ZWxkIiB9LCBbaCgibGFiZWwiLCB7IHRleHQ6IGxhYmVsLCBhdHRyczogeyBmb3I6IGlkIH0gfSks"
            "IGNvbnRyb2wsIGhlbHBOb2RlLCBlcnJdKTsKICAgIHdyYXAuc2V0RXJyb3IgPSAobXNnKSA9PiB7"
            "CiAgICAgIGVyci50ZXh0Q29udGVudCA9IG1zZyB8fCAiIjsKICAgICAgaWYgKG1zZykgewogICAg"
            "ICAgIGNvbnRyb2wuc2V0QXR0cmlidXRlKCJhcmlhLWludmFsaWQiLCAidHJ1ZSIpOwogICAgICAg"
            "IGNvbnRyb2wuc2V0QXR0cmlidXRlKCJhcmlhLWRlc2NyaWJlZGJ5IiwgYCR7aWR9LWVycmApOwog"
            "ICAgICB9IGVsc2UgewogICAgICAgIGNvbnRyb2wucmVtb3ZlQXR0cmlidXRlKCJhcmlhLWludmFs"
            "aWQiKTsKICAgICAgICBpZiAoaGVscE5vZGUpIGNvbnRyb2wuc2V0QXR0cmlidXRlKCJhcmlhLWRl"
            "c2NyaWJlZGJ5IiwgaGVscE5vZGUuaWQpOwogICAgICAgIGVsc2UgY29udHJvbC5yZW1vdmVBdHRy"
            "aWJ1dGUoImFyaWEtZGVzY3JpYmVkYnkiKTsKICAgICAgfQogICAgfTsKICAgIGlmIChoZWxwTm9k"
            "ZSkgY29udHJvbC5zZXRBdHRyaWJ1dGUoImFyaWEtZGVzY3JpYmVkYnkiLCBoZWxwTm9kZS5pZCk7"
            "CiAgICBjb250cm9sLmFkZEV2ZW50TGlzdGVuZXIoImlucHV0IiwgKCkgPT4gd3JhcC5zZXRFcnJv"
            "cigiIikpOwogICAgcmV0dXJuIHdyYXA7CiAgfQoKICBmdW5jdGlvbiBwYXNzd29yZEZpZWxkKGxh"
            "YmVsKSB7CiAgICBjb25zdCBpbnB1dCA9IGgoImlucHV0IiwgewogICAgICBjbGFzczogImxnLWlu"
            "cHV0IHNhLXBhc3N3b3JkIiwKICAgICAgYXR0cnM6IHsgdHlwZTogInBhc3N3b3JkIiwgYXV0b2Nv"
            "bXBsZXRlOiAibmV3LXBhc3N3b3JkIiwgbWF4bGVuZ3RoOiAiMjU2IiwgYXV0b2NhcGl0YWxpemU6"
            "ICJvZmYiLCBzcGVsbGNoZWNrOiAiZmFsc2UiIH0sCiAgICB9KTsKICAgIGNvbnN0IHRvZ2dsZSA9"
            "IGgoImJ1dHRvbiIsIHsgY2xhc3M6ICJsZy1idG4gc2EtcHctdG9nZ2xlIiwgYXR0cnM6IHsgdHlw"
            "ZTogImJ1dHRvbiIsICJhcmlhLXByZXNzZWQiOiAiZmFsc2UiLCAiYXJpYS1sYWJlbCI6ICJTaG93"
            "IHBhc3N3b3JkIiB9IH0sIFtpY29uKCJleWUiKV0pOwogICAgY29uc3QgZ2VuID0gaCgiYnV0dG9u"
            "IiwgeyBjbGFzczogImxnLWJ0biIsIHRleHQ6ICJHZW5lcmF0ZSIsIGF0dHJzOiB7IHR5cGU6ICJi"
            "dXR0b24iIH0gfSk7CiAgICBjb25zdCBzZXRTaG93biA9IChzaG93bikgPT4gewogICAgICBpbnB1"
            "dC50eXBlID0gc2hvd24gPyAidGV4dCIgOiAicGFzc3dvcmQiOwogICAgICB0b2dnbGUuc2V0QXR0"
            "cmlidXRlKCJhcmlhLXByZXNzZWQiLCBTdHJpbmcoc2hvd24pKTsKICAgICAgdG9nZ2xlLnNldEF0"
            "dHJpYnV0ZSgiYXJpYS1sYWJlbCIsIHNob3duID8gIkhpZGUgcGFzc3dvcmQiIDogIlNob3cgcGFz"
            "c3dvcmQiKTsKICAgIH07CiAgICB0b2dnbGUuYWRkRXZlbnRMaXN0ZW5lcigiY2xpY2siLCAoKSA9"
            "PiBzZXRTaG93bihpbnB1dC50eXBlID09PSAicGFzc3dvcmQiKSk7CiAgICBnZW4uYWRkRXZlbnRM"
            "aXN0ZW5lcigiY2xpY2siLCAoKSA9PiB7CiAgICAgIGlucHV0LnZhbHVlID0gZ2VuZXJhdGVQYXNz"
            "d29yZCgpOwogICAgICBpbnB1dC5kaXNwYXRjaEV2ZW50KG5ldyBFdmVudCgiaW5wdXQiLCB7IGJ1"
            "YmJsZXM6IHRydWUgfSkpOwogICAgICBzZXRTaG93bih0cnVlKTsKICAgIH0pOwogICAgY29uc3Qg"
            "cm93ID0gaCgiZGl2IiwgeyBjbGFzczogInNhLXB3LXJvdyIgfSwgW2lucHV0LCB0b2dnbGUsIGdl"
            "bl0pOwogICAgLy8gZmllbGQoKSBwdXRzIHRoZSBpbnB1dCB1bmRlciBpdHMgbGFiZWw7IHRoZSBy"
            "b3cgdGhlbiB3cmFwcyBpdCB3aXRoIHRoZSB0d28gYnV0dG9ucy4KICAgIGNvbnN0IHdyYXAgPSBm"
            "aWVsZChsYWJlbCwgaW5wdXQsICJBIGdlbmVyYXRlZCBwYXNzd29yZCBpcyBzaG93biBzbyB5b3Ug"
            "Y2FuIHBhc3MgaXQgb24uIEl0IGlzbid0IGtlcHQgYW55d2hlcmUgYWZ0ZXIgeW91IGNsb3NlIHRo"
            "aXMgZm9ybS4iKTsKICAgIGlucHV0LmFmdGVyKHJvdyk7CiAgICByb3cucHJlcGVuZChpbnB1dCk7"
            "CiAgICByZXR1cm4geyBub2RlOiB3cmFwLCBpbnB1dCwgY2xlYXIoKSB7IGlucHV0LnZhbHVlID0g"
            "IiI7IHNldFNob3duKGZhbHNlKTsgfSB9OwogIH0KCiAgLy8gLS0tLSBjaGFuZ2VzIC0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tCiAgZnVuY3Rpb24gc3RhbGUobmFtZSkgewogICAgdG9hc3QoYCR7bmFt"
            "ZX0gZG9lc24ndCBleGlzdCBhbnkgbW9yZWAsIHsgdHlwZTogImluZm8iIH0pOwogICAgaWYgKGRy"
            "YXdlclZpZXcgJiYgZHJhd2VyVmlldy5uYW1lID09PSBuYW1lKSBjbG9zZU92ZXJsYXkoZHJhd2Vy"
            "Vmlldy5kaWFsb2cpOwogICAgbG9hZCh7IHF1aWV0OiB0cnVlIH0pOwogIH0KCiAgLy8gUnVucyBv"
            "bmUgY2hhbmdlLiBSZXNvbHZlcyB0cnVlIHdoZW4gaXQgd2VudCB0aHJvdWdoOyB0aGUgc2VydmVy"
            "J3Mgb3duIG1lc3NhZ2Ugb24gYSByZWZ1c2FsLgogIC8vIEEgY2hhbmdlIHRoYXQgd29ya2VkIG9u"
            "bHkgaW4gcGFydCBhbnN3ZXJzIHt3YXJuaW5nfTogc2hvd24gYXMgYSBsb25nZXItbGl2ZWQgdG9h"
            "c3QgKEzDpWRhCiAgLy8gR2xhc3MgdG9hc3RzIGhhdmUgbm8gd2FybiB0eXBlLCBzbyBpbmZvKS4g"
            "VGhlIGxpc3QgcmVsb2FkcyBhZnRlciBldmVyeSBjaGFuZ2UsIGZhaWxlZCBvbmVzCiAgLy8gdG9v"
            "LCBzbyB0aGUgZHJhd2VyIG5ldmVyIHNob3dzIGEgc3RhdGUgdGhlIHNlcnZlciBubyBsb25nZXIg"
            "aGFzLgogIGFzeW5jIGZ1bmN0aW9uIGNoYW5nZShuYW1lLCBydW4sIHsgb2ssIGZhaWxUaXRsZSB9"
            "KSB7CiAgICBsZXQgcmVzdWx0OwogICAgdHJ5IHsKICAgICAgcmVzdWx0ID0gYXdhaXQgcnVuKCk7"
            "CiAgICB9IGNhdGNoIChlcnIpIHsKICAgICAgaWYgKGVyciBpbnN0YW5jZW9mIEFwaUVycm9yICYm"
            "IGVyci5jb2RlID09PSAibm9fc3VjaF91c2VyIikgc3RhbGUobmFtZSk7CiAgICAgIGVsc2Ugewog"
            "ICAgICAgIHRvYXN0KGZhaWxUaXRsZSwgeyB0eXBlOiAiYmFkIiwgZGVzY3JpcHRpb246IGRlc2Ny"
            "aWJlKGVycikgfSk7CiAgICAgICAgYXdhaXQgbG9hZCh7IHF1aWV0OiB0cnVlIH0pOwogICAgICB9"
            "CiAgICAgIHJldHVybiBmYWxzZTsKICAgIH0KICAgIGNvbnN0IHdhcm5pbmcgPSByZXN1bHQgJiYg"
            "dHlwZW9mIHJlc3VsdC53YXJuaW5nID09PSAic3RyaW5nIiA/IHJlc3VsdC53YXJuaW5nIDogIiI7"
            "CiAgICBpZiAod2FybmluZykgdG9hc3Qob2ssIHsgdHlwZTogImluZm8iLCBkZXNjcmlwdGlvbjog"
            "d2FybmluZywgZHVyYXRpb246IDEwMDAwIH0pOwogICAgZWxzZSB0b2FzdChvaywgeyB0eXBlOiAi"
            "b2siIH0pOwogICAgYXdhaXQgbG9hZCh7IHF1aWV0OiB0cnVlIH0pOwogICAgcmV0dXJuIHRydWU7"
            "CiAgfQoKICBmdW5jdGlvbiBjb25maXJtQWRtaW4obmFtZSwgY29uZmlybUxhYmVsKSB7CiAgICBy"
            "ZXR1cm4gTGFkYUdsYXNzLmNvbmZpcm0oewogICAgICB0aXRsZTogYEdpdmUgJHtuYW1lfSBmdWxs"
            "IGNvbnRyb2w/YCwKICAgICAgYm9keTogYFRoaXMgZ2l2ZXMgJHtuYW1lfSBmdWxsIGNvbnRyb2wg"
            "b2YgdGhpcyBjb21wdXRlci5gLAogICAgICBjb25maXJtTGFiZWwsCiAgICAgIGNhbmNlbExhYmVs"
            "OiAiQ2FuY2VsIiwKICAgICAgZGFuZ2VyOiB0cnVlLAogICAgfSk7CiAgfQoKICBjb25zdCBncm91"
            "cEJ5TmFtZSA9IChuYW1lKSA9PiAoZGF0YS5ncm91cHMgfHwgW10pLmZpbmQoKGcpID0+IGcubmFt"
            "ZSA9PT0gbmFtZSk7CiAgLy8gQWRtaW5pc3RyYXRvciBncm91cHMsIGFuZCBvbiBMaW51eCB0aGUg"
            "Z3JvdXBzIHRoYXQgYW1vdW50IHRvIHJvb3QuCiAgY29uc3QgZ2l2ZXNGdWxsQ29udHJvbCA9IChu"
            "YW1lKSA9PiB7CiAgICBjb25zdCBnID0gZ3JvdXBCeU5hbWUobmFtZSk7CiAgICByZXR1cm4gISEo"
            "ZyAmJiBnLmFkbWluKSB8fCAob3MgPT09ICJMaW51eCIgJiYgUk9PVF9FUVVJVkFMRU5UX0dST1VQ"
            "Uy5pbmNsdWRlcyhuYW1lKSk7CiAgfTsKCiAgYXN5bmMgZnVuY3Rpb24gYWRkVG9Hcm91cCh1LCBn"
            "cm91cCkgewogICAgaWYgKGdpdmVzRnVsbENvbnRyb2woZ3JvdXApICYmICEoYXdhaXQgY29uZmly"
            "bUFkbWluKHUubmFtZSwgYEFkZCB0byAke2dyb3VwfWApKSkgcmV0dXJuOwogICAgYXdhaXQgY2hh"
            "bmdlKHUubmFtZSwgKCkgPT4gdXNlcnNBcGkuZ3JvdXBzKHUubmFtZSwgW2dyb3VwXSwgW10pLCB7"
            "IG9rOiBgQWRkZWQgJHt1Lm5hbWV9IHRvICR7Z3JvdXB9YCwgZmFpbFRpdGxlOiBgQ291bGRuJ3Qg"
            "YWRkICR7dS5uYW1lfSB0byAke2dyb3VwfWAgfSk7CiAgfQoKICBhc3luYyBmdW5jdGlvbiByZW1v"
            "dmVGcm9tR3JvdXAodSwgZ3JvdXApIHsKICAgIGNvbnN0IGcgPSBncm91cEJ5TmFtZShncm91cCk7"
            "CiAgICBpZiAoZyAmJiBnLmFkbWluKSB7CiAgICAgIGNvbnN0IHllcyA9IGF3YWl0IExhZGFHbGFz"
            "cy5jb25maXJtKHsKICAgICAgICB0aXRsZTogYFJlbW92ZSAke3UubmFtZX0gZnJvbSAke2dyb3Vw"
            "fT9gLAogICAgICAgIGJvZHk6IGAke3UubmFtZX0gbG9zZXMgdGhlIGFkbWluaXN0cmF0b3Igcmln"
            "aHRzIHRoaXMgZ3JvdXAgZ2l2ZXMuYCwKICAgICAgICBjb25maXJtTGFiZWw6IGBSZW1vdmUgZnJv"
            "bSAke2dyb3VwfWAsCiAgICAgICAgY2FuY2VsTGFiZWw6ICJDYW5jZWwiLAogICAgICAgIGRhbmdl"
            "cjogdHJ1ZSwKICAgICAgfSk7CiAgICAgIGlmICgheWVzKSByZXR1cm47CiAgICB9CiAgICBhd2Fp"
            "dCBjaGFuZ2UodS5uYW1lLCAoKSA9PiB1c2Vyc0FwaS5ncm91cHModS5uYW1lLCBbXSwgW2dyb3Vw"
            "XSksIHsgb2s6IGBSZW1vdmVkICR7dS5uYW1lfSBmcm9tICR7Z3JvdXB9YCwgZmFpbFRpdGxlOiBg"
            "Q291bGRuJ3QgcmVtb3ZlICR7dS5uYW1lfSBmcm9tICR7Z3JvdXB9YCB9KTsKICB9CgogIGZ1bmN0"
            "aW9uIHJlc2V0UGFzc3dvcmQodSwgdHJpZ2dlcikgewogICAgY29uc3QgcHcgPSBwYXNzd29yZEZp"
            "ZWxkKCJOZXcgcGFzc3dvcmQiKTsKICAgIGNvbnN0IHsgZGlhbG9nIH0gPSBmb3JtRGlhbG9nKHsK"
            "ICAgICAgdGl0bGU6IGBSZXNldCBwYXNzd29yZCBmb3IgJHt1Lm5hbWV9YCwKICAgICAgY29udGVu"
            "dDogW3B3Lm5vZGVdLAogICAgICBjb25maXJtTGFiZWw6ICJSZXNldCBwYXNzd29yZCIsCiAgICAg"
            "IHRyaWdnZXIsCiAgICAgIGZvY3VzOiBwdy5pbnB1dCwKICAgICAgYXN5bmMgc3VibWl0KCkgewog"
            "ICAgICAgIGlmICghcHcuaW5wdXQudmFsdWUpIHsKICAgICAgICAgIHB3Lm5vZGUuc2V0RXJyb3Io"
            "IkVudGVyIGEgcGFzc3dvcmQuIik7CiAgICAgICAgICBwdy5pbnB1dC5mb2N1cygpOwogICAgICAg"
            "ICAgcmV0dXJuIGZhbHNlOwogICAgICAgIH0KICAgICAgICBjb25zdCBkb25lID0gYXdhaXQgY2hh"
            "bmdlKHUubmFtZSwgKCkgPT4gdXNlcnNBcGkucGFzc3dvcmQodS5uYW1lLCBwdy5pbnB1dC52YWx1"
            "ZSksIHsgb2s6IGBQYXNzd29yZCByZXNldCBmb3IgJHt1Lm5hbWV9YCwgZmFpbFRpdGxlOiBgQ291"
            "bGRuJ3QgcmVzZXQgdGhlIHBhc3N3b3JkIGZvciAke3UubmFtZX1gIH0pOwogICAgICAgIGlmIChk"
            "b25lKSBwdy5jbGVhcigpOwogICAgICAgIHJldHVybiBkb25lOwogICAgICB9LAogICAgfSk7CiAg"
            "ICBkaWFsb2cuYWRkRXZlbnRMaXN0ZW5lcigiY2xvc2UiLCAoKSA9PiBwdy5jbGVhcigpKTsKICB9"
            "CgogIGZ1bmN0aW9uIGxvY2tVc2VyKHUsIHRyaWdnZXIpIHsKICAgIGNvbnN0IGxvY2tpbmcgPSB1"
            "LmxvY2tlZCAhPT0gdHJ1ZTsKICAgIGNvbnN0IGVuZCA9IGgoImlucHV0IiwgeyBjbGFzczogImxn"
            "LWNoZWNrIiwgYXR0cnM6IHsgdHlwZTogImNoZWNrYm94IiwgaWQ6IHVpZCgic2EtZW5kIiksIGNo"
            "ZWNrZWQ6IHRydWUgfSB9KTsKICAgIGVuZC5jaGVja2VkID0gdHJ1ZTsKICAgIGNvbnN0IGNvbnRl"
            "bnQgPSBbaCgicCIsIHsgY2xhc3M6ICJzYS1tb2RhbC10ZXh0IiwgdGV4dDogbG9ja2luZwogICAg"
            "ICA/IGAke3UubmFtZX0gd29uJ3QgYmUgYWJsZSB0byBsb2cgaW4sIHdpdGggYSBwYXNzd29yZCBv"
            "ciBhbiBTU0gga2V5LCB1bnRpbCB5b3UgdW5sb2NrIHRoZSBhY2NvdW50LmAKICAgICAgOiBgJHt1"
            "Lm5hbWV9IHdpbGwgYmUgYWJsZSB0byBsb2cgaW4gYWdhaW4uYCB9KV07CiAgICBpZiAobG9ja2lu"
            "ZykgY29udGVudC5wdXNoKGgoImxhYmVsIiwgeyBjbGFzczogInNhLWNoZWNrIiwgYXR0cnM6IHsg"
            "Zm9yOiBlbmQuaWQgfSB9LCBbZW5kLCBoKCJzcGFuIiwgeyB0ZXh0OiAiQWxzbyBlbmQgdGhlaXIg"
            "b3BlbiBzZXNzaW9ucyBub3ciIH0pXSkpOwogICAgZm9ybURpYWxvZyh7CiAgICAgIHRpdGxlOiBg"
            "JHtsb2NraW5nID8gIkxvY2siIDogIlVubG9jayJ9ICR7dS5uYW1lfWAsCiAgICAgIGNvbnRlbnQs"
            "CiAgICAgIGNvbmZpcm1MYWJlbDogbG9ja2luZyA/ICJMb2NrIGFjY291bnQiIDogIlVubG9jayBh"
            "Y2NvdW50IiwKICAgICAgZGFuZ2VyOiBsb2NraW5nLAogICAgICB0cmlnZ2VyLAogICAgICBhc3lu"
            "YyBzdWJtaXQoKSB7CiAgICAgICAgcmV0dXJuIGNoYW5nZSh1Lm5hbWUsICgpID0+IHVzZXJzQXBp"
            "LmxvY2sodS5uYW1lLCBsb2NraW5nLCBlbmQuY2hlY2tlZCksIHsKICAgICAgICAgIG9rOiBsb2Nr"
            "aW5nID8gYCR7dS5uYW1lfSBpcyBsb2NrZWRgIDogYCR7dS5uYW1lfSBpcyB1bmxvY2tlZGAsCiAg"
            "ICAgICAgICBmYWlsVGl0bGU6IGBDb3VsZG4ndCAke2xvY2tpbmcgPyAibG9jayIgOiAidW5sb2Nr"
            "In0gJHt1Lm5hbWV9YCwKICAgICAgICB9KTsKICAgICAgfSwKICAgIH0pOwogIH0KCiAgZnVuY3Rp"
            "b24gZGVsZXRlVXNlcih1LCB0cmlnZ2VyKSB7CiAgICBjb25zdCB0eXBlZCA9IGgoImlucHV0Iiwg"
            "eyBjbGFzczogImxnLWlucHV0IiwgYXR0cnM6IHsgdHlwZTogInRleHQiLCBhdXRvY29tcGxldGU6"
            "ICJvZmYiLCBhdXRvY2FwaXRhbGl6ZTogIm9mZiIsIHNwZWxsY2hlY2s6ICJmYWxzZSIgfSB9KTsK"
            "ICAgIGNvbnN0IGtlZXBJZCA9IHVpZCgic2EtaG9tZSIpOwogICAgY29uc3Qga2VlcCA9IGgoImlu"
            "cHV0IiwgeyBjbGFzczogImxnLWNoZWNrIiwgYXR0cnM6IHsgdHlwZTogInJhZGlvIiwgbmFtZTog"
            "a2VlcElkLCBpZDogYCR7a2VlcElkfS1rZWVwYCwgY2hlY2tlZDogdHJ1ZSB9IH0pOwogICAga2Vl"
            "cC5jaGVja2VkID0gdHJ1ZTsKICAgIGNvbnN0IGRyb3AgPSBoKCJpbnB1dCIsIHsgY2xhc3M6ICJs"
            "Zy1jaGVjayIsIGF0dHJzOiB7IHR5cGU6ICJyYWRpbyIsIG5hbWU6IGtlZXBJZCwgaWQ6IGAke2tl"
            "ZXBJZH0tZHJvcGAgfSB9KTsKICAgIGNvbnN0IGNvbnRlbnQgPSBbCiAgICAgIGgoInAiLCB7IGNs"
            "YXNzOiAic2EtbW9kYWwtdGV4dCIsIHRleHQ6IGBUaGlzIHJlbW92ZXMgdGhlIGFjY291bnQgJHt1"
            "Lm5hbWV9LiBJdCBjYW4ndCBiZSB1bmRvbmUuYCB9KSwKICAgICAgaCgiZmllbGRzZXQiLCB7IGNs"
            "YXNzOiAic2EtZmllbGRzZXQiIH0sIFsKICAgICAgICBoKCJsZWdlbmQiLCB7IGNsYXNzOiAibGct"
            "bGFiZWwiLCB0ZXh0OiAiVGhlaXIgZmlsZXMiIH0pLAogICAgICAgIGgoImxhYmVsIiwgeyBjbGFz"
            "czogInNhLWNoZWNrIiwgYXR0cnM6IHsgZm9yOiBrZWVwLmlkIH0gfSwgW2tlZXAsIGgoInNwYW4i"
            "LCB7IHRleHQ6ICJLZWVwIHRoZSBob21lIGZvbGRlciIgfSldKSwKICAgICAgICBoKCJsYWJlbCIs"
            "IHsgY2xhc3M6ICJzYS1jaGVjayIsIGF0dHJzOiB7IGZvcjogZHJvcC5pZCB9IH0sIFtkcm9wLCBo"
            "KCJzcGFuIiwgeyB0ZXh0OiAiRGVsZXRlIHRoZSBob21lIGZvbGRlciB0b28iIH0pXSksCiAgICAg"
            "IF0pLAogICAgICBmaWVsZChgVHlwZSAke3UubmFtZX0gdG8gY29uZmlybWAsIHR5cGVkKSwKICAg"
            "IF07CiAgICBjb25zdCB7IG9rIH0gPSBmb3JtRGlhbG9nKHsKICAgICAgdGl0bGU6IGBEZWxldGUg"
            "JHt1Lm5hbWV9YCwKICAgICAgY29udGVudCwKICAgICAgY29uZmlybUxhYmVsOiAiRGVsZXRlIHVz"
            "ZXIiLAogICAgICBkYW5nZXI6IHRydWUsCiAgICAgIHRyaWdnZXIsCiAgICAgIGZvY3VzOiB0eXBl"
            "ZCwKICAgICAgYXN5bmMgc3VibWl0KCkgewogICAgICAgIGNvbnN0IGRvbmUgPSBhd2FpdCBjaGFu"
            "Z2UodS5uYW1lLCAoKSA9PiB1c2Vyc0FwaS5yZW1vdmUodS5uYW1lLCBrZWVwLmNoZWNrZWQpLCB7"
            "IG9rOiBgVXNlciAke3UubmFtZX0gZGVsZXRlZGAsIGZhaWxUaXRsZTogYENvdWxkbid0IGRlbGV0"
            "ZSAke3UubmFtZX1gIH0pOwogICAgICAgIGlmIChkb25lICYmIGRyYXdlclZpZXcgJiYgZHJhd2Vy"
            "Vmlldy5uYW1lID09PSB1Lm5hbWUpIGNsb3NlT3ZlcmxheShkcmF3ZXJWaWV3LmRpYWxvZyk7CiAg"
            "ICAgICAgcmV0dXJuIGRvbmU7CiAgICAgIH0sCiAgICB9KTsKICAgIG9rLmRpc2FibGVkID0gdHJ1"
            "ZTsKICAgIHR5cGVkLmFkZEV2ZW50TGlzdGVuZXIoImlucHV0IiwgKCkgPT4gewogICAgICBvay5k"
            "aXNhYmxlZCA9IHR5cGVkLnZhbHVlICE9PSB1Lm5hbWU7CiAgICB9KTsKICB9CgogIC8vIC0tLS0g"
            "YSB1c2VyJ3MgZHJhd2VyIC0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLQogIGZ1bmN0aW9uIGRyYXdlcih0aXRsZVRl"
            "eHQsIHRyaWdnZXIsIG9uQ2xvc2UsIGZpeGVkKSB7CiAgICBjb25zdCB0aXRsZUlkID0gdWlkKCJz"
            "YS1kcnciKTsKICAgIGNvbnN0IGJvZHkgPSBoKCJkaXYiLCB7IGNsYXNzOiAibGctZHJhd2VyLWJv"
            "ZHkgc2EtZHJhd2VyLWJvZHkiIH0pOwogICAgY29uc3QgY2xvc2UgPSBoKCJidXR0b24iLCB7IGNs"
            "YXNzOiAibGctYnRuIGxnLWJ0bi1naG9zdCBzYS1kcmF3ZXItY2xvc2UiLCBhdHRyczogeyB0eXBl"
            "OiAiYnV0dG9uIiwgImFyaWEtbGFiZWwiOiAiQ2xvc2UiLCAiZGF0YS1sZy1jbG9zZSI6IHRydWUs"
            "IHZhbHVlOiAiIiB9IH0sIFtpY29uKCJ4IildKTsKICAgIGNvbnN0IGhlYWQgPSBoKCJoZWFkZXIi"
            "LCB7IGNsYXNzOiAic2EtZHJhd2VyLWhlYWQiIH0sIFtoKCJoMiIsIHsgY2xhc3M6ICJzYS1kcmF3"
            "ZXItdGl0bGUiLCB0ZXh0OiB0aXRsZVRleHQsIGF0dHJzOiB7IGlkOiB0aXRsZUlkIH0gfSksIGNs"
            "b3NlXSk7CiAgICBjb25zdCBkaWFsb2cgPSBoKCJkaWFsb2ciLCB7IGNsYXNzOiAibGctZHJhd2Vy"
            "IHNhLXVzZXItZHJhd2VyIiwgYXR0cnM6IHsgImFyaWEtbGFiZWxsZWRieSI6IHRpdGxlSWQgfSB9"
            "LCBbCiAgICAgIGgoImRpdiIsIHsgY2xhc3M6ICJsZy1kcmF3ZXItaGFuZGxlIiwgYXR0cnM6IHsg"
            "ImFyaWEtaGlkZGVuIjogInRydWUiIH0gfSksCiAgICAgIGhlYWQsCiAgICAgIGJvZHksCiAgICBd"
            "KTsKICAgIGlmIChmaXhlZCkgZGlhbG9nLnNldEF0dHJpYnV0ZSgiZGF0YS1sZy1zdGF0aWMiLCAi"
            "Iik7ICAgLy8gYSBjbGljayBvdXRzaWRlIG5ldmVyIGRpc2NhcmRzIHRoZSBmb3JtCiAgICBvcGVu"
            "KGRpYWxvZywgdHJpZ2dlciwgb25DbG9zZSk7CiAgICByZXR1cm4geyBkaWFsb2csIGJvZHksIGhl"
            "YWQgfTsKICB9CgogIGZ1bmN0aW9uIG9wZW5Vc2VyKG5hbWUsIHRyaWdnZXIpIHsKICAgIGNvbnN0"
            "IHZpZXcgPSBkcmF3ZXIobmFtZSwgdHJpZ2dlciwgKCkgPT4gewogICAgICBpZiAoZHJhd2VyVmll"
            "dyAmJiBkcmF3ZXJWaWV3LmRpYWxvZyA9PT0gdmlldy5kaWFsb2cpIGRyYXdlclZpZXcgPSBudWxs"
            "OwogICAgfSk7CiAgICBkcmF3ZXJWaWV3ID0gewogICAgICBuYW1lLAogICAgICBkaWFsb2c6IHZp"
            "ZXcuZGlhbG9nLAogICAgICByZW5kZXIoKSB7CiAgICAgICAgY29uc3QgdSA9IGRhdGEgJiYgZGF0"
            "YS51c2Vycy5maW5kKCh4KSA9PiB4Lm5hbWUgPT09IG5hbWUpOwogICAgICAgIGlmICghdSkgewog"
            "ICAgICAgICAgY2xvc2VPdmVybGF5KHZpZXcuZGlhbG9nKTsKICAgICAgICAgIHJldHVybjsKICAg"
            "ICAgICB9CiAgICAgICAgY29uc3QgaGFkRm9jdXMgPSB2aWV3LmJvZHkuY29udGFpbnMoZG9jdW1l"
            "bnQuYWN0aXZlRWxlbWVudCk7CiAgICAgICAgdmlldy5ib2R5LnJlcGxhY2VDaGlsZHJlbiguLi51"
            "c2VyQm9keSh1KSk7CiAgICAgICAgaWYgKGhhZEZvY3VzKSB2aWV3LmJvZHkucXVlcnlTZWxlY3Rv"
            "cigiaDMiKT8uZm9jdXM/LigpOwogICAgICB9LAogICAgfTsKICAgIGRyYXdlclZpZXcucmVuZGVy"
            "KCk7CiAgfQoKICBmdW5jdGlvbiB1c2VyQm9keSh1KSB7CiAgICBjb25zdCBiYWRnZXMgPSBbXTsK"
            "ICAgIGlmICh1LmN1cnJlbnQpIGJhZGdlcy5wdXNoKGJhZGdlKCJZb3UiLCAibGctYmFkZ2Utb2si"
            "KSk7CiAgICBpZiAodS5hZG1pbikgYmFkZ2VzLnB1c2goYmFkZ2UoIkFkbWluaXN0cmF0b3IiLCAi"
            "bGctYmFkZ2Utd2FybiIpKTsKICAgIGlmICh1LmxvY2tlZCA9PT0gdHJ1ZSkgYmFkZ2VzLnB1c2go"
            "YmFkZ2UoIkxvY2tlZCIsICJsZy1iYWRnZS1iYWQiLCAibG9jayIpKTsKICAgIGNvbnN0IHN1YiA9"
            "IFt1LmZ1bGxfbmFtZSwgYElEICR7dS5pZH1gXS5maWx0ZXIoKHgpID0+IHggIT09ICIiICYmIHgg"
            "IT09IHVuZGVmaW5lZCAmJiB4ICE9PSBudWxsKS5qb2luKCIgwrcgIik7CgogICAgLy8gR3JvdXBz"
            "OiB0aGUgcHJpbWFyeSBncm91cCBpcyBmaXhlZDsgZXZlcnkgb3RoZXIgb25lIGhhcyBhIHJlbW92"
            "ZSBidXR0b24uCiAgICBjb25zdCBuYW1lcyA9IG5ldyBTZXQodS5ncm91cHMgfHwgW10pOwogICAg"
            "Zm9yIChjb25zdCBnIG9mIGRhdGEuZ3JvdXBzIHx8IFtdKSBpZiAoKGcucHJpbWFyeSB8fCBbXSku"
            "aW5jbHVkZXModS5uYW1lKSkgbmFtZXMuYWRkKGcubmFtZSk7CiAgICBjb25zdCBjaGlwcyA9IFsu"
            "Li5uYW1lc10ubWFwKChnbmFtZSkgPT4gewogICAgICBjb25zdCBnID0gZ3JvdXBCeU5hbWUoZ25h"
            "bWUpOwogICAgICBjb25zdCBwcmltYXJ5ID0gISEoZyAmJiAoZy5wcmltYXJ5IHx8IFtdKS5pbmNs"
            "dWRlcyh1Lm5hbWUpKTsKICAgICAgY29uc3QgY2hpcCA9IGgoImxpIiwgeyBjbGFzczogYGxnLWNo"
            "aXAgbGctcGxhaW4gc2EtZ3JvdXAke2cgJiYgZy5hZG1pbiA/ICIgc2EtZ3JvdXAtYWRtaW4iIDog"
            "IiJ9YCwgYXR0cnM6IHsgImRhdGEtZ3JvdXAiOiBnbmFtZSB9IH0sIFsKICAgICAgICBoKCJzcGFu"
            "IiwgeyB0ZXh0OiBnbmFtZSB9KSwKICAgICAgICBwcmltYXJ5ID8gaCgic3BhbiIsIHsgY2xhc3M6"
            "ICJzYS1ncm91cC1ub3RlIiwgdGV4dDogInByaW1hcnkiIH0pIDogbnVsbCwKICAgICAgICBnICYm"
            "IGcuYWRtaW4gPyBoKCJzcGFuIiwgeyBjbGFzczogInNhLWdyb3VwLW5vdGUiLCB0ZXh0OiAiYWRt"
            "aW5pc3RyYXRvciIgfSkgOiBudWxsLAogICAgICBdKTsKICAgICAgaWYgKCFwcmltYXJ5KSB7CiAg"
            "ICAgICAgY29uc3Qgcm0gPSBoKCJidXR0b24iLCB7IGNsYXNzOiAibGctYnRuIGxnLWJ0bi1naG9z"
            "dCBzYS1jaGlwLXJlbW92ZSIsIGF0dHJzOiB7IHR5cGU6ICJidXR0b24iLCAiYXJpYS1sYWJlbCI6"
            "IGBSZW1vdmUgZnJvbSAke2duYW1lfWAgfSB9LCBbaWNvbigieCIpXSk7CiAgICAgICAgZ3VhcmQo"
            "cm0sICgpID0+IHJlbW92ZUZyb21Hcm91cCh1LCBnbmFtZSkpOwogICAgICAgIGNoaXAuYXBwZW5k"
            "KHJtKTsKICAgICAgfQogICAgICByZXR1cm4gY2hpcDsKICAgIH0pOwoKICAgIGxldCBhZGRlcjsK"
            "ICAgIGNvbnN0IGF2YWlsYWJsZSA9IChkYXRhLmdyb3VwcyB8fCBbXSkuZmlsdGVyKChnKSA9PiAh"
            "bmFtZXMuaGFzKGcubmFtZSkpOwogICAgaWYgKGVsZXZhdGVkKCkpIHsKICAgICAgY29uc3QgaW5w"
            "dXQgPSBoKCJpbnB1dCIsIHsgY2xhc3M6ICJsZy1pbnB1dCIsIGF0dHJzOiB7IHR5cGU6ICJ0ZXh0"
            "IiwgImFyaWEtbGFiZWwiOiAiQWRkIHRvIGdyb3VwIiwgcGxhY2Vob2xkZXI6ICJBZGQgdG8gZ3Jv"
            "dXDigKYiLCBhdXRvY29tcGxldGU6ICJvZmYiLCBzcGVsbGNoZWNrOiAiZmFsc2UiIH0gfSk7CiAg"
            "ICAgIGFkZGVyID0gaCgiZGl2IiwgeyBjbGFzczogInNhLWFkZGVyIiB9LCBbaW5wdXRdKTsKICAg"
            "ICAgTGFkYUdsYXNzLmNvbWJvYm94KGlucHV0LCB7CiAgICAgICAgb3B0aW9uczogYXZhaWxhYmxl"
            "Lm1hcCgoZykgPT4gKHsgdmFsdWU6IGcubmFtZSwgbGFiZWw6IGcuYWRtaW4gPyBgJHtnLm5hbWV9"
            "IChhZG1pbmlzdHJhdG9yIGdyb3VwKWAgOiBnLm5hbWUgfSkpLAogICAgICAgIG9uU2VsZWN0KHZh"
            "bHVlKSB7CiAgICAgICAgICBpbnB1dC52YWx1ZSA9ICIiOwogICAgICAgICAgYWRkVG9Hcm91cCh1"
            "LCB2YWx1ZSk7CiAgICAgICAgfSwKICAgICAgfSk7CiAgICB9IGVsc2UgewogICAgICBhZGRlciA9"
            "IGgoImRpdiIsIHsgY2xhc3M6ICJzYS1hZGRlciIgfSwgW2d1YXJkKGJ1dHRvbih7IGxhYmVsOiAi"
            "QWRkIHRvIGdyb3VwIiwgaWNvbk5hbWU6ICJwbHVzIiB9KSwgKCkgPT4ge30pXSk7CiAgICB9Cgog"
            "ICAgY29uc3QgbG9ja0J0biA9IGd1YXJkKGJ1dHRvbih7IGxhYmVsOiB1LmxvY2tlZCA9PT0gdHJ1"
            "ZSA/ICJVbmxvY2siIDogIkxvY2siLCBpY29uTmFtZTogInNoaWVsZCIgfSksIChiKSA9PiBsb2Nr"
            "VXNlcih1LCBiKSwgdS5jdXJyZW50ID8gQ1VSUkVOVF9SRUFTT04gOiBudWxsKTsKICAgIGNvbnN0"
            "IGRlbEJ0biA9IGd1YXJkKGJ1dHRvbih7IGxhYmVsOiAiRGVsZXRlIHVzZXIiLCBpY29uTmFtZTog"
            "InRyYXNoIiwgZGFuZ2VyOiB0cnVlIH0pLCAoYikgPT4gZGVsZXRlVXNlcih1LCBiKSwgdS5jdXJy"
            "ZW50ID8gQ1VSUkVOVF9SRUFTT04gOiBudWxsKTsKICAgIGNvbnN0IHB3QnRuID0gZ3VhcmQoYnV0"
            "dG9uKHsgbGFiZWw6ICJSZXNldCBwYXNzd29yZCIsIGljb25OYW1lOiAia2V5IiB9KSwgKGIpID0+"
            "IHJlc2V0UGFzc3dvcmQodSwgYikpOwogICAgZm9yIChjb25zdCBiIG9mIFtsb2NrQnRuLCBkZWxC"
            "dG4sIHB3QnRuXSkgYi5jbGFzc0xpc3QuYWRkKCJzYS1hY3Rpb24iKTsKCiAgICByZXR1cm4gWwog"
            "ICAgICBoKCJkaXYiLCB7IGNsYXNzOiAic2EtdXNlci1oZWFkIiB9LCBbCiAgICAgICAgaCgicCIs"
            "IHsgY2xhc3M6ICJsZy1tdXRlZCBzYS11c2VyLXN1YiIsIHRleHQ6IHN1YiB9KSwKICAgICAgICBo"
            "KCJkaXYiLCB7IGNsYXNzOiAic2EtYmFkZ2VzIiB9LCBiYWRnZXMpLAogICAgICBdKSwKICAgICAg"
            "aCgic2VjdGlvbiIsIHsgY2xhc3M6ICJzYS1kcmF3ZXItc2VjdGlvbiIgfSwgWwogICAgICAgIGgo"
            "ImgzIiwgeyBjbGFzczogImxnLWxhYmVsIiwgdGV4dDogIkdyb3VwcyIsIGF0dHJzOiB7IHRhYmlu"
            "ZGV4OiAiLTEiIH0gfSksCiAgICAgICAgY2hpcHMubGVuZ3RoID8gaCgidWwiLCB7IGNsYXNzOiAi"
            "c2EtY2hpcHMgc2EtZ3JvdXAtbGlzdCIgfSwgY2hpcHMpIDogaCgicCIsIHsgY2xhc3M6ICJsZy1t"
            "dXRlZCIsIHRleHQ6ICJOb3QgaW4gYW55IGdyb3VwLiIgfSksCiAgICAgICAgYWRkZXIsCiAgICAg"
            "IF0pLAogICAgICBoKCJzZWN0aW9uIiwgeyBjbGFzczogInNhLWRyYXdlci1zZWN0aW9uIiB9LCBb"
            "CiAgICAgICAgaCgiaDMiLCB7IGNsYXNzOiAibGctbGFiZWwiLCB0ZXh0OiAiQWNjb3VudCIgfSks"
            "CiAgICAgICAgaCgiZGl2IiwgeyBjbGFzczogInNhLWFjdGlvbnMiIH0sIFtwd0J0biwgbG9ja0J0"
            "biwgZGVsQnRuXSksCiAgICAgICAgdS5jdXJyZW50ID8gaCgicCIsIHsgY2xhc3M6ICJsZy1tdXRl"
            "ZCBsZy1zbWFsbCBzYS1oZWxwIiwgdGV4dDogQ1VSUkVOVF9SRUFTT04gfSkgOiBudWxsLAogICAg"
            "ICAgIHUubG9ja2VkID09PSBudWxsID8gaCgicCIsIHsgY2xhc3M6ICJsZy1tdXRlZCBsZy1zbWFs"
            "bCBzYS1oZWxwIiwgdGV4dDogIldoZXRoZXIgdGhpcyBhY2NvdW50IGlzIGxvY2tlZCBjYW4ndCBi"
            "ZSByZWFkIHdpdGhvdXQgYWRtaW5pc3RyYXRvciByaWdodHMuIiB9KSA6IG51bGwsCiAgICAgIF0p"
            "LAogICAgXTsKICB9CgogIC8vIC0tLS0gbmV3IHVzZXIgLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLQog"
            "IGZ1bmN0aW9uIHN0YXJ0Q3JlYXRlKHRyaWdnZXIpIHsKICAgIGNvbnN0IHZpZXcgPSBkcmF3ZXIo"
            "Ik5ldyB1c2VyIiwgdHJpZ2dlciwgbnVsbCwgdHJ1ZSk7CiAgICBjb25zdCBuYW1lID0gaCgiaW5w"
            "dXQiLCB7IGNsYXNzOiAibGctaW5wdXQiLCBhdHRyczogeyB0eXBlOiAidGV4dCIsIG1heGxlbmd0"
            "aDogIjMyIiwgYXV0b2NvbXBsZXRlOiAib2ZmIiwgYXV0b2NhcGl0YWxpemU6ICJvZmYiLCBzcGVs"
            "bGNoZWNrOiAiZmFsc2UiIH0gfSk7CiAgICBjb25zdCBmdWxsID0gaCgiaW5wdXQiLCB7IGNsYXNz"
            "OiAibGctaW5wdXQiLCBhdHRyczogeyB0eXBlOiAidGV4dCIsIG1heGxlbmd0aDogIjY0IiwgYXV0"
            "b2NvbXBsZXRlOiAib2ZmIiB9IH0pOwogICAgY29uc3QgbmFtZUZpZWxkID0gZmllbGQoIlVzZXIg"
            "bmFtZSIsIG5hbWUsICJMb3dlcmNhc2UgbGV0dGVycywgZGlnaXRzLCAtIGFuZCBfICh1cCB0byAz"
            "MiksIHN0YXJ0aW5nIHdpdGggYSBsZXR0ZXIgb3IgXy4iKTsKICAgIGNvbnN0IGZ1bGxGaWVsZCA9"
            "IGZpZWxkKCJGdWxsIG5hbWUiLCBmdWxsLCAiT3B0aW9uYWwuIE5vIGNvbG9ucyBvciBjb21tYXMu"
            "Iik7CiAgICBjb25zdCBwdyA9IHBhc3N3b3JkRmllbGQoIlBhc3N3b3JkIik7CiAgICBjb25zdCBj"
            "aGVja3MgPSBbXTsKICAgIC8vIEFub3RoZXIgdXNlcidzIHByaW1hcnkgKHBlcnNvbmFsKSBncm91"
            "cCBpcyBub3Qgb2ZmZXJlZDogam9pbmluZyBpdCBvcGVucyB0aGVpciBmaWxlcy4KICAgIGNvbnN0"
            "IG9mZmVyZWQgPSAoZykgPT4gZy5hZG1pbiB8fCAoIWcuc3lzdGVtICYmICEoZy5wcmltYXJ5IHx8"
            "IFtdKS5sZW5ndGgpOwogICAgY29uc3QgZ3JvdXBSb3dzID0gKGRhdGEuZ3JvdXBzIHx8IFtdKS5m"
            "aWx0ZXIob2ZmZXJlZCkubWFwKChnKSA9PiB7CiAgICAgIGNvbnN0IGJveCA9IGgoImlucHV0Iiwg"
            "eyBjbGFzczogImxnLWNoZWNrIiwgYXR0cnM6IHsgdHlwZTogImNoZWNrYm94IiwgaWQ6IHVpZCgi"
            "c2EtZ3JwIiksIHZhbHVlOiBnLm5hbWUgfSB9KTsKICAgICAgY2hlY2tzLnB1c2goYm94KTsKICAg"
            "ICAgcmV0dXJuIGgoImxhYmVsIiwgeyBjbGFzczogInNhLWNoZWNrIiwgYXR0cnM6IHsgZm9yOiBi"
            "b3guaWQgfSB9LCBbCiAgICAgICAgYm94LAogICAgICAgIGgoInNwYW4iLCB7IHRleHQ6IGcubmFt"
            "ZSB9KSwKICAgICAgICBnLmFkbWluID8gaCgic3BhbiIsIHsgY2xhc3M6ICJsZy1iYWRnZSBsZy1i"
            "YWRnZS13YXJuIiwgdGV4dDogIkFkbWluaXN0cmF0b3IgZ3JvdXAiIH0pIDogbnVsbCwKICAgICAg"
            "XSk7CiAgICB9KTsKICAgIGNvbnN0IHN1Ym1pdCA9IGgoImJ1dHRvbiIsIHsgY2xhc3M6ICJsZy1i"
            "dG4gbGctYnRuLXByaW1hcnkiLCB0ZXh0OiAiQ3JlYXRlIHVzZXIiLCBhdHRyczogeyB0eXBlOiAi"
            "c3VibWl0IiB9IH0pOwogICAgY29uc3QgY2FuY2VsID0gaCgiYnV0dG9uIiwgeyBjbGFzczogImxn"
            "LWJ0biIsIHRleHQ6ICJDYW5jZWwiLCBhdHRyczogeyB0eXBlOiAiYnV0dG9uIiwgImRhdGEtbGct"
            "Y2xvc2UiOiB0cnVlLCB2YWx1ZTogImNhbmNlbCIgfSB9KTsKICAgIGNvbnN0IGZvcm0gPSBoKCJm"
            "b3JtIiwgeyBjbGFzczogInNhLWNyZWF0ZS1mb3JtIiwgYXR0cnM6IHsgbm92YWxpZGF0ZTogdHJ1"
            "ZSB9IH0sIFsKICAgICAgZGF0YS5maWxldmF1bHQgPyBoKCJkaXYiLCB7IGNsYXNzOiAibGctYWxl"
            "cnQgbGctYWxlcnQtaW5mbyIsIGF0dHJzOiB7IHJvbGU6ICJub3RlIiB9IH0sIFsKICAgICAgICBp"
            "Y29uKCJhbGVydCIsICJzYS1pLWwiKSwKICAgICAgICBoKCJwIiwgeyB0ZXh0OiAiRmlsZVZhdWx0"
            "IGlzIG9uLiBUaGUgbmV3IHVzZXIgY2FuIGxvZyBpbiBidXQgY2FuJ3QgdW5sb2NrIEZpbGVWYXVs"
            "dCBhdCBzdGFydHVwLCBiZWNhdXNlIFNpbXBsZUFkbWluIG5ldmVyIGFza3MgZm9yIGFuIGFkbWlu"
            "aXN0cmF0b3IncyBwYXNzd29yZC4iIH0pLAogICAgICBdKSA6IG51bGwsCiAgICAgIG5hbWVGaWVs"
            "ZCwKICAgICAgZnVsbEZpZWxkLAogICAgICBwdy5ub2RlLAogICAgICBoKCJmaWVsZHNldCIsIHsg"
            "Y2xhc3M6ICJzYS1maWVsZHNldCIgfSwgWwogICAgICAgIGgoImxlZ2VuZCIsIHsgY2xhc3M6ICJs"
            "Zy1sYWJlbCIsIHRleHQ6ICJHcm91cHMiIH0pLAogICAgICAgIGdyb3VwUm93cy5sZW5ndGggPyBo"
            "KCJkaXYiLCB7IGNsYXNzOiAic2EtY2hlY2tzIiB9LCBncm91cFJvd3MpIDogaCgicCIsIHsgY2xh"
            "c3M6ICJsZy1tdXRlZCIsIHRleHQ6ICJUaGVyZSBhcmUgbm8gZ3JvdXBzIHRvIGpvaW4uIiB9KSwK"
            "ICAgICAgXSksCiAgICAgIGgoImRpdiIsIHsgY2xhc3M6ICJzYS1mb3JtLWFjdGlvbnMiIH0sIFtj"
            "YW5jZWwsIHN1Ym1pdF0pLAogICAgXSk7CiAgICB2aWV3LmJvZHkuYXBwZW5kKGZvcm0pOwogICAg"
            "bmFtZS5mb2N1cygpOwogICAgLy8gVGhlIGRyYXdlciBpcyBhIGRpYWxvZzsgY2xvc2luZyBpdCBi"
            "eSBhbnkgcm91dGUgZHJvcHMgdGhlIHBhc3N3b3JkIGFuZCB0aGUgcmVmZXJlbmNlcyB0byBpdC4K"
            "ICAgIHZpZXcuZGlhbG9nLmFkZEV2ZW50TGlzdGVuZXIoImNsb3NlIiwgKCkgPT4gcHcuY2xlYXIo"
            "KSk7CgogICAgbGV0IGJ1c3kgPSBmYWxzZTsKICAgIGZvcm0uYWRkRXZlbnRMaXN0ZW5lcigic3Vi"
            "bWl0IiwgYXN5bmMgKGV2ZW50KSA9PiB7CiAgICAgIGV2ZW50LnByZXZlbnREZWZhdWx0KCk7CiAg"
            "ICAgIGlmIChidXN5KSByZXR1cm47CiAgICAgIGNvbnN0IHByb2JsZW1zID0gW107CiAgICAgIGNv"
            "bnN0IG4gPSBuYW1lLnZhbHVlOwogICAgICBjb25zdCBmbiA9IGZ1bGwudmFsdWU7CiAgICAgIGlm"
            "ICghTkFNRV9SRS50ZXN0KG4pKSBwcm9ibGVtcy5wdXNoKFtuYW1lRmllbGQsIG5hbWUsICJVc2Ug"
            "bG93ZXJjYXNlIGxldHRlcnMsIGRpZ2l0cywgLSBhbmQgXywgc3RhcnRpbmcgd2l0aCBhIGxldHRl"
            "ciBvciBfICh1cCB0byAzMiBjaGFyYWN0ZXJzKS4iXSk7CiAgICAgIGVsc2UgaWYgKGRhdGEudXNl"
            "cnMuc29tZSgodSkgPT4gdS5uYW1lID09PSBuKSkgcHJvYmxlbXMucHVzaChbbmFtZUZpZWxkLCBu"
            "YW1lLCAiQSB1c2VyIHdpdGggdGhhdCBuYW1lIGFscmVhZHkgZXhpc3RzLiJdKTsKICAgICAgaWYg"
            "KGZuLmxlbmd0aCA+IDY0IHx8IC9bXHUwMDAwLVx1MDAxZlx1MDA3ZjosXS8udGVzdChmbikpIHBy"
            "b2JsZW1zLnB1c2goW2Z1bGxGaWVsZCwgZnVsbCwgIlVwIHRvIDY0IGNoYXJhY3RlcnMsIHdpdGgg"
            "bm8gY29sb25zIG9yIGNvbW1hcy4iXSk7CiAgICAgIGlmICghcHcuaW5wdXQudmFsdWUpIHByb2Js"
            "ZW1zLnB1c2goW3B3Lm5vZGUsIHB3LmlucHV0LCAiRW50ZXIgYSBwYXNzd29yZC4iXSk7CiAgICAg"
            "IG5hbWVGaWVsZC5zZXRFcnJvcigiIik7IGZ1bGxGaWVsZC5zZXRFcnJvcigiIik7IHB3Lm5vZGUu"
            "c2V0RXJyb3IoIiIpOwogICAgICBpZiAocHJvYmxlbXMubGVuZ3RoKSB7CiAgICAgICAgZm9yIChj"
            "b25zdCBbd3JhcCwgLCBtc2ddIG9mIHByb2JsZW1zKSB3cmFwLnNldEVycm9yKG1zZyk7CiAgICAg"
            "ICAgcHJvYmxlbXNbMF1bMV0uZm9jdXMoKTsKICAgICAgICByZXR1cm47CiAgICAgIH0KICAgICAg"
            "Y29uc3QgZ3JvdXBzID0gY2hlY2tzLmZpbHRlcigoYykgPT4gYy5jaGVja2VkKS5tYXAoKGMpID0+"
            "IGMudmFsdWUpOwogICAgICBpZiAoZ3JvdXBzLnNvbWUoZ2l2ZXNGdWxsQ29udHJvbCkgJiYgIShh"
            "d2FpdCBjb25maXJtQWRtaW4obiwgIkNyZWF0ZSB1c2VyIikpKSByZXR1cm47CiAgICAgIGJ1c3kg"
            "PSB0cnVlOwogICAgICBzdWJtaXQuc2V0QXR0cmlidXRlKCJhcmlhLWJ1c3kiLCAidHJ1ZSIpOwog"
            "ICAgICBjb25zdCBwYXNzd29yZCA9IHB3LmlucHV0LnZhbHVlOwogICAgICB0cnkgewogICAgICAg"
            "IGF3YWl0IHVzZXJzQXBpLmNyZWF0ZSh7IG5hbWU6IG4sIGZ1bGxfbmFtZTogZm4sIHBhc3N3b3Jk"
            "LCBncm91cHMgfSk7CiAgICAgIH0gY2F0Y2ggKGVycikgewogICAgICAgIGJ1c3kgPSBmYWxzZTsK"
            "ICAgICAgICBzdWJtaXQucmVtb3ZlQXR0cmlidXRlKCJhcmlhLWJ1c3kiKTsKICAgICAgICB0b2Fz"
            "dChgQ291bGRuJ3QgY3JlYXRlICR7bn1gLCB7IHR5cGU6ICJiYWQiLCBkZXNjcmlwdGlvbjogZGVz"
            "Y3JpYmUoZXJyKSB9KTsKICAgICAgICBhd2FpdCBsb2FkKHsgcXVpZXQ6IHRydWUgfSk7CiAgICAg"
            "ICAgcmV0dXJuOwogICAgICB9CiAgICAgIHB3LmNsZWFyKCk7CiAgICAgIGNsb3NlT3ZlcmxheSh2"
            "aWV3LmRpYWxvZyk7CiAgICAgIHRvYXN0KGBVc2VyICR7bn0gY3JlYXRlZGAsIHsgdHlwZTogIm9r"
            "IiB9KTsKICAgICAgYXdhaXQgbG9hZCh7IHF1aWV0OiB0cnVlIH0pOwogICAgfSk7CiAgfQoKICBs"
            "b2FkKCk7CgogIHJldHVybiB7CiAgICBkZXN0cm95KCkgewogICAgICBkZXN0cm95ZWQgPSB0cnVl"
            "OwogICAgICBmb3IgKGNvbnN0IGQgb2Ygb3ZlcmxheXMpIHsKICAgICAgICB0cnkgewogICAgICAg"
            "ICAgTGFkYUdsYXNzLm92ZXJsYXkuY2xvc2UoZCwgIiIpOwogICAgICAgIH0gY2F0Y2ggewogICAg"
            "ICAgICAgZC5yZW1vdmUoKTsKICAgICAgICB9CiAgICAgIH0KICAgICAgb3ZlcmxheXMuY2xlYXIo"
            "KTsKICAgIH0sCiAgfTsKfQo="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/activity.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTMgMTJoNGwyLjUtNiA1IDEyIDIuNS02aDQiLz48L3N2Zz4K"
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/alert.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTEyIDMuNWw5LjUgMTYuNWgtMTlMMTIgMy41eiIvPjxwYXRo"
            "IGQ9Ik0xMiAxMHY0LjVNMTIgMTcuNXYuMDEiLz48L3N2Zz4K"
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/app.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHJlY3QgeD0iMy41IiB5PSI0LjUiIHdpZHRoPSIxNyIgaGVpZ2h0PSIxNSIg"
            "cng9IjIuNSIvPjxwYXRoIGQ9Ik0zLjUgMTAuNWgxN00xMiA0LjV2Nk05LjUgMTVoNSIvPjwvc3Zn"
            "Pgo="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/bell.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTYgMTYuNVYxMWE2IDYgMCAwIDEgMTIgMHY1LjVsMS41IDJo"
            "LTE1bDEuNS0yeiIvPjxwYXRoIGQ9Ik0xMCAyMC41YTIgMiAwIDAgMCA0IDAiLz48L3N2Zz4K"
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/box.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTEyIDNsOCA0LjV2OUwxMiAyMWwtOC00LjV2LTlMMTIgM3oi"
            "Lz48cGF0aCBkPSJNMTIgMTJsOC00LjVNMTIgMTJ2OU0xMiAxMkw0IDcuNSIvPjwvc3ZnPgo="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/bug.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHJlY3QgeD0iNy41IiB5PSI3LjUiIHdpZHRoPSI5IiBoZWlnaHQ9IjEyIiBy"
            "eD0iNC41Ii8+PHBhdGggZD0iTTEyIDExLjV2OE05IDcuNWEzIDMgMCAwIDEgNiAwTTMuNSAxM2g0"
            "TTE2LjUgMTNoNE00LjUgOC41bDMgMk0xOS41IDguNWwtMyAyTTQuNSAxOWwzLTIuNU0xOS41IDE5"
            "bC0zLTIuNSIvPjwvc3ZnPgo="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/chart.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTQgMjBWMTBNMTAgMjBWNE0xNiAyMHYtN00yMSAyMEgzIi8+"
            "PC9zdmc+Cg=="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/check-circle.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PGNpcmNsZSBjeD0iMTIiIGN5PSIxMiIgcj0iOSIvPjxwYXRoIGQ9Ik04IDEy"
            "LjVsMyAzIDUtNiIvPjwvc3ZnPgo="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/check.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTUgMTIuNWw0LjUgNC41TDE5IDcuNSIvPjwvc3ZnPgo="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/chevron-down.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTYgOS41bDYgNiA2LTYiLz48L3N2Zz4K"
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/chevron-right.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTkuNSA2bDYgNi02IDYiLz48L3N2Zz4K"
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/clock.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PGNpcmNsZSBjeD0iMTIiIGN5PSIxMiIgcj0iOSIvPjxwYXRoIGQ9Ik0xMiA3"
            "djVsMy41IDIiLz48L3N2Zz4K"
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/copy.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHJlY3QgeD0iOC41IiB5PSI4LjUiIHdpZHRoPSIxMiIgaGVpZ2h0PSIxMiIg"
            "cng9IjIiLz48cGF0aCBkPSJNMTUuNSA4LjVWNS41YTIgMiAwIDAgMC0yLTJoLThhMiAyIDAgMCAw"
            "LTIgMnY4YTIgMiAwIDAgMCAyIDJoMyIvPjwvc3ZnPgo="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/download.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTEyIDR2MTEuNU03LjUgMTFMMTIgMTUuNSAxNi41IDExTTQg"
            "MTV2M2EyIDIgMCAwIDAgMiAyaDEyYTIgMiAwIDAgMCAyLTJ2LTMiLz48L3N2Zz4K"
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/edit.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTQgMjBsMS00LjVMMTUuNSA1YTIgMiAwIDAgMSAzIDBsLjUu"
            "NWEyIDIgMCAwIDEgMCAzTDguNSAxOSA0IDIweiIvPjxwYXRoIGQ9Ik0xMy41IDdsMy41IDMuNSIv"
            "Pjwvc3ZnPgo="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/external.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTE0IDRoNnY2TTIwIDRsLTkgOU0xOCAxNHY0LjVhMS41IDEu"
            "NSAwIDAgMS0xLjUgMS41aC0xMUExLjUgMS41IDAgMCAxIDQgMTguNXYtMTFBMS41IDEuNSAwIDAg"
            "MSA1LjUgNkgxMCIvPjwvc3ZnPgo="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/eye.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTIuNSAxMlM2IDUuNSAxMiA1LjUgMjEuNSAxMiAyMS41IDEy"
            "IDE4IDE4LjUgMTIgMTguNSAyLjUgMTIgMi41IDEyeiIvPjxjaXJjbGUgY3g9IjEyIiBjeT0iMTIi"
            "IHI9IjMiLz48L3N2Zz4K"
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/file.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTEzLjUgMy41SDdhMiAyIDAgMCAwLTIgMnYxM2EyIDIgMCAw"
            "IDAgMiAyaDEwYTIgMiAwIDAgMCAyLTJWOWwtNS41LTUuNXoiLz48cGF0aCBkPSJNMTMuNSAzLjVW"
            "OUgxOSIvPjwvc3ZnPgo="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/filter.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTQgNWgxNmwtNiA3LjVWMTlsLTQgMS41di04TDQgNXoiLz48"
            "L3N2Zz4K"
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/folder.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTMuNSA3YTIgMiAwIDAgMSAyLTJoNGwyIDIuNWg3YTIgMiAw"
            "IDAgMSAyIDJWMTdhMiAyIDAgMCAxLTIgMmgtMTNhMiAyIDAgMCAxLTItMlY3eiIvPjwvc3ZnPgo="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/globe.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PGNpcmNsZSBjeD0iMTIiIGN5PSIxMiIgcj0iOSIvPjxwYXRoIGQ9Ik0zIDEy"
            "aDE4TTEyIDNjMi41IDIuNiAzLjcgNS42IDMuNyA5UzE0LjUgMTguNCAxMiAyMWMtMi41LTIuNi0z"
            "LjctNS42LTMuNy05UzkuNSA1LjYgMTIgM3oiLz48L3N2Zz4K"
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/info.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PGNpcmNsZSBjeD0iMTIiIGN5PSIxMiIgcj0iOSIvPjxwYXRoIGQ9Ik0xMiAx"
            "MXY1LjVNMTIgNy41di4wMSIvPjwvc3ZnPgo="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/key.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PGNpcmNsZSBjeD0iOCIgY3k9IjE1IiByPSI0Ii8+PHBhdGggZD0iTTExIDEy"
            "bDktOU0xNi41IDYuNWwyLjUgMi41TTE0IDlsMiAyIi8+PC9zdmc+Cg=="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/layers.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTQgOGw4LTQgOCA0LTggNC04LTR6Ii8+PHBhdGggZD0iTTQg"
            "MTJsOCA0IDgtNE00IDE2bDggNCA4LTQiLz48L3N2Zz4K"
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/link.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTEwIDE0YTQgNCAwIDAgMCA1LjcgMGwzLTNhNCA0IDAgMCAw"
            "LTUuNy01LjdsLTEgMU0xNCAxMGE0IDQgMCAwIDAtNS43IDBsLTMgM2E0IDQgMCAwIDAgNS43IDUu"
            "N2wxLTEiLz48L3N2Zz4K"
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/list.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTkgNmgxMU05IDEyaDExTTkgMThoMTEiLz48Y2lyY2xlIGN4"
            "PSI0LjUiIGN5PSI2IiByPSIuNiIvPjxjaXJjbGUgY3g9IjQuNSIgY3k9IjEyIiByPSIuNiIvPjxj"
            "aXJjbGUgY3g9IjQuNSIgY3k9IjE4IiByPSIuNiIvPjwvc3ZnPgo="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/lock.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHJlY3QgeD0iNSIgeT0iMTAuNSIgd2lkdGg9IjE0IiBoZWlnaHQ9IjEwIiBy"
            "eD0iMiIvPjxwYXRoIGQ9Ik04IDEwLjVWNy41YTQgNCAwIDAgMSA4IDB2MyIvPjwvc3ZnPgo="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/mail.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHJlY3QgeD0iMyIgeT0iNS41IiB3aWR0aD0iMTgiIGhlaWdodD0iMTMiIHJ4"
            "PSIyIi8+PHBhdGggZD0iTTMuNSA3bDguNSA2IDguNS02Ii8+PC9zdmc+Cg=="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/menu.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTQgN2gxNk00IDEyaDE2TTQgMTdoMTYiLz48L3N2Zz4K"
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/minus.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTUgMTJoMTQiLz48L3N2Zz4K"
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/moon.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTIwIDE0LjVBOCA4IDAgMCAxIDkuNSA0YTggOCAwIDEgMCAx"
            "MC41IDEwLjV6Ii8+PC9zdmc+Cg=="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/overview.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHJlY3QgeD0iMy41IiB5PSIzLjUiIHdpZHRoPSI3IiBoZWlnaHQ9IjciIHJ4"
            "PSIxLjUiLz48cmVjdCB4PSIxMy41IiB5PSIzLjUiIHdpZHRoPSI3IiBoZWlnaHQ9IjciIHJ4PSIx"
            "LjUiLz48cmVjdCB4PSIzLjUiIHk9IjEzLjUiIHdpZHRoPSI3IiBoZWlnaHQ9IjciIHJ4PSIxLjUi"
            "Lz48cmVjdCB4PSIxMy41IiB5PSIxMy41IiB3aWR0aD0iNyIgaGVpZ2h0PSI3IiByeD0iMS41Ii8+"
            "PC9zdmc+Cg=="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/plus.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTEyIDV2MTRNNSAxMmgxNCIvPjwvc3ZnPgo="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/refresh.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTIwIDExYTggOCAwIDAgMC0xNC41LTQuNUw0IDhNNCA0djRo"
            "NE00IDEzYTggOCAwIDAgMCAxNC41IDQuNUwyMCAxNk0yMCAyMHYtNGgtNCIvPjwvc3ZnPgo="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/scan.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTggMy41SDUuNWEyIDIgMCAwIDAtMiAyVjhNMTYgMy41aDIu"
            "NWEyIDIgMCAwIDEgMiAyVjhNOCAyMC41SDUuNWEyIDIgMCAwIDEtMi0yVjE2TTE2IDIwLjVoMi41"
            "YTIgMiAwIDAgMCAyLTJWMTZNNyAxMmgxMCIvPjwvc3ZnPgo="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/search.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PGNpcmNsZSBjeD0iMTEiIGN5PSIxMSIgcj0iNi41Ii8+PHBhdGggZD0iTTIw"
            "IDIwbC00LjItNC4yIi8+PC9zdmc+Cg=="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/settings.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PGNpcmNsZSBjeD0iMTIiIGN5PSIxMiIgcj0iMyIvPjxwYXRoIGQ9Ik0xMiAy"
            "LjV2M00xMiAxOC41djNNMi41IDEyaDNNMTguNSAxMmgzTTUuMyA1LjNsMi4xIDIuMU0xNi42IDE2"
            "LjZsMi4xIDIuMU01LjMgMTguN2wyLjEtMi4xTTE2LjYgNy40bDIuMS0yLjEiLz48L3N2Zz4K"
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/shield-check.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTEyIDNsNyAzdjZjMCA0LjUtMyA3LjUtNyA5LTQtMS41LTct"
            "NC41LTctOVY2bDctM3oiLz48cGF0aCBkPSJNOSAxMmwyIDIgNC00Ii8+PC9zdmc+Cg=="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/shield.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTEyIDNsNyAzdjZjMCA0LjUtMyA3LjUtNyA5LTQtMS41LTct"
            "NC41LTctOVY2bDctM3oiLz48L3N2Zz4K"
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/sprite.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIGNsYXNzPSJsZy1zcHJpdGUi"
            "IGFyaWEtaGlkZGVuPSJ0cnVlIiBzdHlsZT0iZGlzcGxheTpub25lIj4KPHN5bWJvbCBpZD0iYWN0"
            "aXZpdHkiIHZpZXdCb3g9IjAgMCAyNCAyNCI+PHBhdGggZD0iTTMgMTJoNGwyLjUtNiA1IDEyIDIu"
            "NS02aDQiLz48L3N5bWJvbD4KPHN5bWJvbCBpZD0iYWxlcnQiIHZpZXdCb3g9IjAgMCAyNCAyNCI+"
            "PHBhdGggZD0iTTEyIDMuNWw5LjUgMTYuNWgtMTlMMTIgMy41eiIvPjxwYXRoIGQ9Ik0xMiAxMHY0"
            "LjVNMTIgMTcuNXYuMDEiLz48L3N5bWJvbD4KPHN5bWJvbCBpZD0iYXBwIiB2aWV3Qm94PSIwIDAg"
            "MjQgMjQiPjxyZWN0IHg9IjMuNSIgeT0iNC41IiB3aWR0aD0iMTciIGhlaWdodD0iMTUiIHJ4PSIy"
            "LjUiLz48cGF0aCBkPSJNMy41IDEwLjVoMTdNMTIgNC41djZNOS41IDE1aDUiLz48L3N5bWJvbD4K"
            "PHN5bWJvbCBpZD0iYmVsbCIgdmlld0JveD0iMCAwIDI0IDI0Ij48cGF0aCBkPSJNNiAxNi41VjEx"
            "YTYgNiAwIDAgMSAxMiAwdjUuNWwxLjUgMmgtMTVsMS41LTJ6Ii8+PHBhdGggZD0iTTEwIDIwLjVh"
            "MiAyIDAgMCAwIDQgMCIvPjwvc3ltYm9sPgo8c3ltYm9sIGlkPSJib3giIHZpZXdCb3g9IjAgMCAy"
            "NCAyNCI+PHBhdGggZD0iTTEyIDNsOCA0LjV2OUwxMiAyMWwtOC00LjV2LTlMMTIgM3oiLz48cGF0"
            "aCBkPSJNMTIgMTJsOC00LjVNMTIgMTJ2OU0xMiAxMkw0IDcuNSIvPjwvc3ltYm9sPgo8c3ltYm9s"
            "IGlkPSJidWciIHZpZXdCb3g9IjAgMCAyNCAyNCI+PHJlY3QgeD0iNy41IiB5PSI3LjUiIHdpZHRo"
            "PSI5IiBoZWlnaHQ9IjEyIiByeD0iNC41Ii8+PHBhdGggZD0iTTEyIDExLjV2OE05IDcuNWEzIDMg"
            "MCAwIDEgNiAwTTMuNSAxM2g0TTE2LjUgMTNoNE00LjUgOC41bDMgMk0xOS41IDguNWwtMyAyTTQu"
            "NSAxOWwzLTIuNU0xOS41IDE5bC0zLTIuNSIvPjwvc3ltYm9sPgo8c3ltYm9sIGlkPSJjaGFydCIg"
            "dmlld0JveD0iMCAwIDI0IDI0Ij48cGF0aCBkPSJNNCAyMFYxME0xMCAyMFY0TTE2IDIwdi03TTIx"
            "IDIwSDMiLz48L3N5bWJvbD4KPHN5bWJvbCBpZD0iY2hlY2siIHZpZXdCb3g9IjAgMCAyNCAyNCI+"
            "PHBhdGggZD0iTTUgMTIuNWw0LjUgNC41TDE5IDcuNSIvPjwvc3ltYm9sPgo8c3ltYm9sIGlkPSJj"
            "aGVjay1jaXJjbGUiIHZpZXdCb3g9IjAgMCAyNCAyNCI+PGNpcmNsZSBjeD0iMTIiIGN5PSIxMiIg"
            "cj0iOSIvPjxwYXRoIGQ9Ik04IDEyLjVsMyAzIDUtNiIvPjwvc3ltYm9sPgo8c3ltYm9sIGlkPSJj"
            "aGV2cm9uLWRvd24iIHZpZXdCb3g9IjAgMCAyNCAyNCI+PHBhdGggZD0iTTYgOS41bDYgNiA2LTYi"
            "Lz48L3N5bWJvbD4KPHN5bWJvbCBpZD0iY2hldnJvbi1yaWdodCIgdmlld0JveD0iMCAwIDI0IDI0"
            "Ij48cGF0aCBkPSJNOS41IDZsNiA2LTYgNiIvPjwvc3ltYm9sPgo8c3ltYm9sIGlkPSJjbG9jayIg"
            "dmlld0JveD0iMCAwIDI0IDI0Ij48Y2lyY2xlIGN4PSIxMiIgY3k9IjEyIiByPSI5Ii8+PHBhdGgg"
            "ZD0iTTEyIDd2NWwzLjUgMiIvPjwvc3ltYm9sPgo8c3ltYm9sIGlkPSJjb3B5IiB2aWV3Qm94PSIw"
            "IDAgMjQgMjQiPjxyZWN0IHg9IjguNSIgeT0iOC41IiB3aWR0aD0iMTIiIGhlaWdodD0iMTIiIHJ4"
            "PSIyIi8+PHBhdGggZD0iTTE1LjUgOC41VjUuNWEyIDIgMCAwIDAtMi0yaC04YTIgMiAwIDAgMC0y"
            "IDJ2OGEyIDIgMCAwIDAgMiAyaDMiLz48L3N5bWJvbD4KPHN5bWJvbCBpZD0iZG93bmxvYWQiIHZp"
            "ZXdCb3g9IjAgMCAyNCAyNCI+PHBhdGggZD0iTTEyIDR2MTEuNU03LjUgMTFMMTIgMTUuNSAxNi41"
            "IDExTTQgMTV2M2EyIDIgMCAwIDAgMiAyaDEyYTIgMiAwIDAgMCAyLTJ2LTMiLz48L3N5bWJvbD4K"
            "PHN5bWJvbCBpZD0iZWRpdCIgdmlld0JveD0iMCAwIDI0IDI0Ij48cGF0aCBkPSJNNCAyMGwxLTQu"
            "NUwxNS41IDVhMiAyIDAgMCAxIDMgMGwuNS41YTIgMiAwIDAgMSAwIDNMOC41IDE5IDQgMjB6Ii8+"
            "PHBhdGggZD0iTTEzLjUgN2wzLjUgMy41Ii8+PC9zeW1ib2w+CjxzeW1ib2wgaWQ9ImV4dGVybmFs"
            "IiB2aWV3Qm94PSIwIDAgMjQgMjQiPjxwYXRoIGQ9Ik0xNCA0aDZ2Nk0yMCA0bC05IDlNMTggMTR2"
            "NC41YTEuNSAxLjUgMCAwIDEtMS41IDEuNWgtMTFBMS41IDEuNSAwIDAgMSA0IDE4LjV2LTExQTEu"
            "NSAxLjUgMCAwIDEgNS41IDZIMTAiLz48L3N5bWJvbD4KPHN5bWJvbCBpZD0iZXllIiB2aWV3Qm94"
            "PSIwIDAgMjQgMjQiPjxwYXRoIGQ9Ik0yLjUgMTJTNiA1LjUgMTIgNS41IDIxLjUgMTIgMjEuNSAx"
            "MiAxOCAxOC41IDEyIDE4LjUgMi41IDEyIDIuNSAxMnoiLz48Y2lyY2xlIGN4PSIxMiIgY3k9IjEy"
            "IiByPSIzIi8+PC9zeW1ib2w+CjxzeW1ib2wgaWQ9ImZpbGUiIHZpZXdCb3g9IjAgMCAyNCAyNCI+"
            "PHBhdGggZD0iTTEzLjUgMy41SDdhMiAyIDAgMCAwLTIgMnYxM2EyIDIgMCAwIDAgMiAyaDEwYTIg"
            "MiAwIDAgMCAyLTJWOWwtNS41LTUuNXoiLz48cGF0aCBkPSJNMTMuNSAzLjVWOUgxOSIvPjwvc3lt"
            "Ym9sPgo8c3ltYm9sIGlkPSJmaWx0ZXIiIHZpZXdCb3g9IjAgMCAyNCAyNCI+PHBhdGggZD0iTTQg"
            "NWgxNmwtNiA3LjVWMTlsLTQgMS41di04TDQgNXoiLz48L3N5bWJvbD4KPHN5bWJvbCBpZD0iZm9s"
            "ZGVyIiB2aWV3Qm94PSIwIDAgMjQgMjQiPjxwYXRoIGQ9Ik0zLjUgN2EyIDIgMCAwIDEgMi0yaDRs"
            "MiAyLjVoN2EyIDIgMCAwIDEgMiAyVjE3YTIgMiAwIDAgMS0yIDJoLTEzYTIgMiAwIDAgMS0yLTJW"
            "N3oiLz48L3N5bWJvbD4KPHN5bWJvbCBpZD0iZ2xvYmUiIHZpZXdCb3g9IjAgMCAyNCAyNCI+PGNp"
            "cmNsZSBjeD0iMTIiIGN5PSIxMiIgcj0iOSIvPjxwYXRoIGQ9Ik0zIDEyaDE4TTEyIDNjMi41IDIu"
            "NiAzLjcgNS42IDMuNyA5UzE0LjUgMTguNCAxMiAyMWMtMi41LTIuNi0zLjctNS42LTMuNy05Uzku"
            "NSA1LjYgMTIgM3oiLz48L3N5bWJvbD4KPHN5bWJvbCBpZD0iaW5mbyIgdmlld0JveD0iMCAwIDI0"
            "IDI0Ij48Y2lyY2xlIGN4PSIxMiIgY3k9IjEyIiByPSI5Ii8+PHBhdGggZD0iTTEyIDExdjUuNU0x"
            "MiA3LjV2LjAxIi8+PC9zeW1ib2w+CjxzeW1ib2wgaWQ9ImtleSIgdmlld0JveD0iMCAwIDI0IDI0"
            "Ij48Y2lyY2xlIGN4PSI4IiBjeT0iMTUiIHI9IjQiLz48cGF0aCBkPSJNMTEgMTJsOS05TTE2LjUg"
            "Ni41bDIuNSAyLjVNMTQgOWwyIDIiLz48L3N5bWJvbD4KPHN5bWJvbCBpZD0ibGF5ZXJzIiB2aWV3"
            "Qm94PSIwIDAgMjQgMjQiPjxwYXRoIGQ9Ik00IDhsOC00IDggNC04IDQtOC00eiIvPjxwYXRoIGQ9"
            "Ik00IDEybDggNCA4LTRNNCAxNmw4IDQgOC00Ii8+PC9zeW1ib2w+CjxzeW1ib2wgaWQ9Imxpbmsi"
            "IHZpZXdCb3g9IjAgMCAyNCAyNCI+PHBhdGggZD0iTTEwIDE0YTQgNCAwIDAgMCA1LjcgMGwzLTNh"
            "NCA0IDAgMCAwLTUuNy01LjdsLTEgMU0xNCAxMGE0IDQgMCAwIDAtNS43IDBsLTMgM2E0IDQgMCAw"
            "IDAgNS43IDUuN2wxLTEiLz48L3N5bWJvbD4KPHN5bWJvbCBpZD0ibGlzdCIgdmlld0JveD0iMCAw"
            "IDI0IDI0Ij48cGF0aCBkPSJNOSA2aDExTTkgMTJoMTFNOSAxOGgxMSIvPjxjaXJjbGUgY3g9IjQu"
            "NSIgY3k9IjYiIHI9Ii42Ii8+PGNpcmNsZSBjeD0iNC41IiBjeT0iMTIiIHI9Ii42Ii8+PGNpcmNs"
            "ZSBjeD0iNC41IiBjeT0iMTgiIHI9Ii42Ii8+PC9zeW1ib2w+CjxzeW1ib2wgaWQ9ImxvY2siIHZp"
            "ZXdCb3g9IjAgMCAyNCAyNCI+PHJlY3QgeD0iNSIgeT0iMTAuNSIgd2lkdGg9IjE0IiBoZWlnaHQ9"
            "IjEwIiByeD0iMiIvPjxwYXRoIGQ9Ik04IDEwLjVWNy41YTQgNCAwIDAgMSA4IDB2MyIvPjwvc3lt"
            "Ym9sPgo8c3ltYm9sIGlkPSJtYWlsIiB2aWV3Qm94PSIwIDAgMjQgMjQiPjxyZWN0IHg9IjMiIHk9"
            "IjUuNSIgd2lkdGg9IjE4IiBoZWlnaHQ9IjEzIiByeD0iMiIvPjxwYXRoIGQ9Ik0zLjUgN2w4LjUg"
            "NiA4LjUtNiIvPjwvc3ltYm9sPgo8c3ltYm9sIGlkPSJtZW51IiB2aWV3Qm94PSIwIDAgMjQgMjQi"
            "PjxwYXRoIGQ9Ik00IDdoMTZNNCAxMmgxNk00IDE3aDE2Ii8+PC9zeW1ib2w+CjxzeW1ib2wgaWQ9"
            "Im1pbnVzIiB2aWV3Qm94PSIwIDAgMjQgMjQiPjxwYXRoIGQ9Ik01IDEyaDE0Ii8+PC9zeW1ib2w+"
            "CjxzeW1ib2wgaWQ9Im1vb24iIHZpZXdCb3g9IjAgMCAyNCAyNCI+PHBhdGggZD0iTTIwIDE0LjVB"
            "OCA4IDAgMCAxIDkuNSA0YTggOCAwIDEgMCAxMC41IDEwLjV6Ii8+PC9zeW1ib2w+CjxzeW1ib2wg"
            "aWQ9Im92ZXJ2aWV3IiB2aWV3Qm94PSIwIDAgMjQgMjQiPjxyZWN0IHg9IjMuNSIgeT0iMy41IiB3"
            "aWR0aD0iNyIgaGVpZ2h0PSI3IiByeD0iMS41Ii8+PHJlY3QgeD0iMTMuNSIgeT0iMy41IiB3aWR0"
            "aD0iNyIgaGVpZ2h0PSI3IiByeD0iMS41Ii8+PHJlY3QgeD0iMy41IiB5PSIxMy41IiB3aWR0aD0i"
            "NyIgaGVpZ2h0PSI3IiByeD0iMS41Ii8+PHJlY3QgeD0iMTMuNSIgeT0iMTMuNSIgd2lkdGg9Ijci"
            "IGhlaWdodD0iNyIgcng9IjEuNSIvPjwvc3ltYm9sPgo8c3ltYm9sIGlkPSJwbHVzIiB2aWV3Qm94"
            "PSIwIDAgMjQgMjQiPjxwYXRoIGQ9Ik0xMiA1djE0TTUgMTJoMTQiLz48L3N5bWJvbD4KPHN5bWJv"
            "bCBpZD0icmVmcmVzaCIgdmlld0JveD0iMCAwIDI0IDI0Ij48cGF0aCBkPSJNMjAgMTFhOCA4IDAg"
            "MCAwLTE0LjUtNC41TDQgOE00IDR2NGg0TTQgMTNhOCA4IDAgMCAwIDE0LjUgNC41TDIwIDE2TTIw"
            "IDIwdi00aC00Ii8+PC9zeW1ib2w+CjxzeW1ib2wgaWQ9InNjYW4iIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCI+PHBhdGggZD0iTTggMy41SDUuNWEyIDIgMCAwIDAtMiAyVjhNMTYgMy41aDIuNWEyIDIgMCAw"
            "IDEgMiAyVjhNOCAyMC41SDUuNWEyIDIgMCAwIDEtMi0yVjE2TTE2IDIwLjVoMi41YTIgMiAwIDAg"
            "MCAyLTJWMTZNNyAxMmgxMCIvPjwvc3ltYm9sPgo8c3ltYm9sIGlkPSJzZWFyY2giIHZpZXdCb3g9"
            "IjAgMCAyNCAyNCI+PGNpcmNsZSBjeD0iMTEiIGN5PSIxMSIgcj0iNi41Ii8+PHBhdGggZD0iTTIw"
            "IDIwbC00LjItNC4yIi8+PC9zeW1ib2w+CjxzeW1ib2wgaWQ9InNldHRpbmdzIiB2aWV3Qm94PSIw"
            "IDAgMjQgMjQiPjxjaXJjbGUgY3g9IjEyIiBjeT0iMTIiIHI9IjMiLz48cGF0aCBkPSJNMTIgMi41"
            "djNNMTIgMTguNXYzTTIuNSAxMmgzTTE4LjUgMTJoM001LjMgNS4zbDIuMSAyLjFNMTYuNiAxNi42"
            "bDIuMSAyLjFNNS4zIDE4LjdsMi4xLTIuMU0xNi42IDcuNGwyLjEtMi4xIi8+PC9zeW1ib2w+Cjxz"
            "eW1ib2wgaWQ9InNoaWVsZCIgdmlld0JveD0iMCAwIDI0IDI0Ij48cGF0aCBkPSJNMTIgM2w3IDN2"
            "NmMwIDQuNS0zIDcuNS03IDktNC0xLjUtNy00LjUtNy05VjZsNy0zeiIvPjwvc3ltYm9sPgo8c3lt"
            "Ym9sIGlkPSJzaGllbGQtY2hlY2siIHZpZXdCb3g9IjAgMCAyNCAyNCI+PHBhdGggZD0iTTEyIDNs"
            "NyAzdjZjMCA0LjUtMyA3LjUtNyA5LTQtMS41LTctNC41LTctOVY2bDctM3oiLz48cGF0aCBkPSJN"
            "OSAxMmwyIDIgNC00Ii8+PC9zeW1ib2w+CjxzeW1ib2wgaWQ9InN1biIgdmlld0JveD0iMCAwIDI0"
            "IDI0Ij48Y2lyY2xlIGN4PSIxMiIgY3k9IjEyIiByPSI0Ii8+PHBhdGggZD0iTTEyIDIuNXYyTTEy"
            "IDE5LjV2Mk0yLjUgMTJoMk0xOS41IDEyaDJNNS4zIDUuM2wxLjQgMS40TTE3LjMgMTcuM2wxLjQg"
            "MS40TTUuMyAxOC43bDEuNC0xLjRNMTcuMyA2LjdsMS40LTEuNCIvPjwvc3ltYm9sPgo8c3ltYm9s"
            "IGlkPSJ0ZXJtaW5hbCIgdmlld0JveD0iMCAwIDI0IDI0Ij48cmVjdCB4PSIzIiB5PSI0LjUiIHdp"
            "ZHRoPSIxOCIgaGVpZ2h0PSIxNSIgcng9IjIiLz48cGF0aCBkPSJNNyA5LjVsMyAyLjUtMyAyLjVN"
            "MTIuNSAxNWg0LjUiLz48L3N5bWJvbD4KPHN5bWJvbCBpZD0idHJhc2giIHZpZXdCb3g9IjAgMCAy"
            "NCAyNCI+PHBhdGggZD0iTTQgNi41aDE2TTkuNSA2LjVWNC41aDV2Mk02LjUgNi41bDEgMTNhMS41"
            "IDEuNSAwIDAgMCAxLjUgMS41aDZhMS41IDEuNSAwIDAgMCAxLjUtMS41bDEtMTNNMTAgMTAuNXY2"
            "TTE0IDEwLjV2NiIvPjwvc3ltYm9sPgo8c3ltYm9sIGlkPSJ1cGxvYWQiIHZpZXdCb3g9IjAgMCAy"
            "NCAyNCI+PHBhdGggZD0iTTEyIDE1LjVWNE03LjUgOC41TDEyIDRsNC41IDQuNU00IDE1djNhMiAy"
            "IDAgMCAwIDIgMmgxMmEyIDIgMCAwIDAgMi0ydi0zIi8+PC9zeW1ib2w+CjxzeW1ib2wgaWQ9InVz"
            "ZXIiIHZpZXdCb3g9IjAgMCAyNCAyNCI+PGNpcmNsZSBjeD0iMTIiIGN5PSI4IiByPSI0Ii8+PHBh"
            "dGggZD0iTTQuNSAyMC41YTcuNSA3LjUgMCAwIDEgMTUgMCIvPjwvc3ltYm9sPgo8c3ltYm9sIGlk"
            "PSJ4IiB2aWV3Qm94PSIwIDAgMjQgMjQiPjxwYXRoIGQ9Ik02IDZsMTIgMTJNMTggNkw2IDE4Ii8+"
            "PC9zeW1ib2w+Cjwvc3ZnPgo="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/sun.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PGNpcmNsZSBjeD0iMTIiIGN5PSIxMiIgcj0iNCIvPjxwYXRoIGQ9Ik0xMiAy"
            "LjV2Mk0xMiAxOS41djJNMi41IDEyaDJNMTkuNSAxMmgyTTUuMyA1LjNsMS40IDEuNE0xNy4zIDE3"
            "LjNsMS40IDEuNE01LjMgMTguN2wxLjQtMS40TTE3LjMgNi43bDEuNC0xLjQiLz48L3N2Zz4K"
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/terminal.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHJlY3QgeD0iMyIgeT0iNC41IiB3aWR0aD0iMTgiIGhlaWdodD0iMTUiIHJ4"
            "PSIyIi8+PHBhdGggZD0iTTcgOS41bDMgMi41LTMgMi41TTEyLjUgMTVoNC41Ii8+PC9zdmc+Cg=="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/trash.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTQgNi41aDE2TTkuNSA2LjVWNC41aDV2Mk02LjUgNi41bDEg"
            "MTNhMS41IDEuNSAwIDAgMCAxLjUgMS41aDZhMS41IDEuNSAwIDAgMCAxLjUtMS41bDEtMTNNMTAg"
            "MTAuNXY2TTE0IDEwLjV2NiIvPjwvc3ZnPgo="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/upload.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTEyIDE1LjVWNE03LjUgOC41TDEyIDRsNC41IDQuNU00IDE1"
            "djNhMiAyIDAgMCAwIDIgMmgxMmEyIDIgMCAwIDAgMi0ydi0zIi8+PC9zdmc+Cg=="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/user.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PGNpcmNsZSBjeD0iMTIiIGN5PSI4IiByPSI0Ii8+PHBhdGggZD0iTTQuNSAy"
            "MC41YTcuNSA3LjUgMCAwIDEgMTUgMCIvPjwvc3ZnPgo="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/icons/x.svg': (
        'image/svg+xml',
        base64.b64decode(
            "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAy"
            "NCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1cnJlbnRDb2xv"
            "ciIgc3Ryb2tlLXdpZHRoPSIxLjciIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVq"
            "b2luPSJyb3VuZCI+PHBhdGggZD0iTTYgNmwxMiAxMk0xOCA2TDYgMTgiLz48L3N2Zz4K"
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/lada-glass.css': (
        'text/css; charset=utf-8',
        base64.b64decode(
            "LyogTMOlZGEgR2xhc3MgMi42LjA6IHRoZSBzaGFyZWQgbG9vayBvZiBKb2hhbidzIGFwcHMgKHRv"
            "b2xzL2Rlc2lnbikuCiAgIERhcmsgY2hhcmNvYWwgZnJvc3RlZCBnbGFzcyBpcyB0aGUgbWFpbiB0"
            "aGVtZSwgbGlnaHQgdGhlIGFsdGVybmF0aXZlOyBjb21wYWN0IGRlbnNpdHk7IGN1c3RvbQogICBh"
            "Y2NlbnRzLiBWYWx1ZXMgY29tZSBmcm9tIEzDpWRhICh0b2tlbnMuanNvbik7IG5vIGJ1aWxkIHN0"
            "ZXAsIG5vIGRlcGVuZGVuY2llcywgd29ya3MgZnJvbSBmaWxlOi8vLgoKICAgVXNlOiAgIDxsaW5r"
            "IHJlbD0ic3R5bGVzaGVldCIgaHJlZj0idmVuZG9yL2xhZGEtZ2xhc3MvMi4wLjAvbGFkYS1nbGFz"
            "cy5jc3MiPgogICBCb290c3RyYXAgYXBwczogYWxzbyA8bGluayByZWw9InN0eWxlc2hlZXQiIGhy"
            "ZWY9InZlbmRvci9sYWRhLWdsYXNzLzIuMC4wL2xhZGEtZ2xhc3MtYm9vdHN0cmFwLmNzcyI+IGFm"
            "dGVyIGl0LgogICAgICAgICAgPGJvZHkgY2xhc3M9ImxnIGxnLWJhY2tkcm9wIj4gIOKApiBjb21w"
            "b25lbnRzIGJlbG93IOKApgogICBUaGVtZTogIGZvbGxvd3MgdGhlIHN5c3RlbTsgZm9yY2Ugb25l"
            "IHdpdGggPGh0bWwgZGF0YS10aGVtZT0iZGFya3xsaWdodCI+LgogICBBY2NlbnQ6IDxodG1sIGRh"
            "dGEtYWNjZW50PSJhcmN0aWMtdGVhbCIgZGF0YS1hY2NlbnQtMj0iYXVyb3JhLWdyZWVuIj4sIG9y"
            "IHNldCB5b3VyIG93bjoKICAgICAgICAgICA6cm9vdCB7IC0tbGctYWNjZW50LWQ6ICPigKY7IC0t"
            "bGctYWNjZW50LWw6ICPigKY7IH0gIChkID0gZGFyayB0aGVtZSwgbCA9IGxpZ2h0IHRoZW1lKQog"
            "ICBEZW5zaXR5OiBjb21wYWN0IGJ5IGRlZmF1bHQ7IDxodG1sIGRhdGEtZGVuc2l0eT0iY29tZm9y"
            "dGFibGUiPiBmb3IgbW9yZSByb29tLgogICBFdmVyeXRoaW5nIGlzIHByZWZpeGVkIGxnLSBzbyBp"
            "dCBkb2Vzbid0IGNvbGxpZGUgd2l0aCBhbiBhcHAncyBvd24gQ1NTLiAqLwoKLyogLS0tLSB0b2tl"
            "bnMgLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tICovCjpyb290IHsKICAvKiBkYXJrIHRoZW1lICov"
            "CiAgLS1sZy1iZy1kOiAjMTQxNjE5OwogIC0tbGctc2lkZWJhci1kOiAjMUIxRTIzOwogIC0tbGct"
            "c3VyZmFjZS1kOiAjMUUyMTI3OwogIC0tbGctZWxldmF0ZWQtZDogIzI1MjkzMDsKICAtLWxnLWNv"
            "ZGUtZDogIzBGMTIxNzsKICAtLWxnLXRleHQtZDogI0VDRUVFRjsKICAtLWxnLW11dGVkLWQ6ICM4"
            "RTk2QTI7CiAgLS1sZy1ib3JkZXItZDogIzJDMzEzQTsKICAtLWxnLW9rLWQ6ICM0N0I1Nzc7CiAg"
            "LS1sZy13YXJuLWQ6ICNFMDlCM0Q7CiAgLS1sZy1iYWQtZDogI0UwNUE1QTsKICAtLWxnLW9rLXRl"
            "eHQtZDogIzUwQjk3RTsKICAtLWxnLXdhcm4tdGV4dC1kOiAjRTA5QjNEOwogIC0tbGctYmFkLXRl"
            "eHQtZDogI0U3ODI4MjsKICAtLWxnLW9uLWFjY2VudC1kOiAjMEYxMjE3OwogIC0tbGctYmFja2Ry"
            "b3AtZnJvbS1kOiAjMTExNTFCOwogIC0tbGctYmFja2Ryb3AtdG8tZDogIzE4MUIyMTsKICAvKiBs"
            "aWdodCB0aGVtZSAqLwogIC0tbGctYmctbDogI0Y3RjZGMzsKICAtLWxnLXNpZGViYXItbDogI0VG"
            "RUNFNjsKICAtLWxnLXN1cmZhY2UtbDogI0ZDRkJGOTsKICAtLWxnLWVsZXZhdGVkLWw6ICNGRkZG"
            "RkY7CiAgLS1sZy1jb2RlLWw6ICNGNUY3RkE7CiAgLS1sZy10ZXh0LWw6ICMxQTFEMjE7CiAgLS1s"
            "Zy1tdXRlZC1sOiAjNUM2NDZFOwogIC0tbGctYm9yZGVyLWw6ICNERkRERDc7CiAgLS1sZy1vay1s"
            "OiAjMkM4QzU4OwogIC0tbGctd2Fybi1sOiAjQjg3NDFBOwogIC0tbGctYmFkLWw6ICNCODNCM0I7"
            "CiAgLS1sZy1vay10ZXh0LWw6ICMyMTZBNDM7CiAgLS1sZy13YXJuLXRleHQtbDogIzg0NTQxMzsK"
            "ICAtLWxnLWJhZC10ZXh0LWw6ICNBMjM0MzQ7CiAgLS1sZy1vbi1hY2NlbnQtbDogI0ZGRkZGRjsK"
            "ICAtLWxnLWJhY2tkcm9wLWZyb20tbDogI0VBRjBGNTsKICAtLWxnLWJhY2tkcm9wLXRvLWw6ICNG"
            "M0Y1Rjg7CiAgLyogYWNjZW50czogZmpvcmQgYW5kIGZyb3N0LWN5YW4gYnkgZGVmYXVsdCAqLwog"
            "IC0tbGctYWNjZW50LWQ6ICM1QTkzQzQ7IC0tbGctYWNjZW50LWw6ICMyQjVCODQ7CiAgLS1sZy1h"
            "Y2NlbnQtMi1kOiAjODhDMEQwOyAtLWxnLWFjY2VudC0yLWw6ICMyQTcyODg7CiAgLyogc3BhY2lu"
            "ZyAoNC1wdCBzY2FsZSksIHJhZGlpLCB0eXBlLCBtb3Rpb24gKi8KICAtLWxnLXNwYWNlLXh4czog"
            "MnB4OyAtLWxnLXNwYWNlLXhzOiA0cHg7IC0tbGctc3BhY2UtczogOHB4OyAtLWxnLXNwYWNlLW06"
            "IDEycHg7IC0tbGctc3BhY2UtbDogMTZweDsgLS1sZy1zcGFjZS14bDogMjRweDsgLS1sZy1zcGFj"
            "ZS14eGw6IDMycHg7CiAgLS1sZy1yYWRpdXMtY29udHJvbDogOXB4OyAtLWxnLXJhZGl1cy1jYXJk"
            "OiAxMnB4OyAtLWxnLXJhZGl1cy1zbWFsbDogNnB4OyAtLWxnLXJhZGl1cy1zaGVldDogMTZweDsK"
            "ICAtLWxnLWZzLWJvZHk6IDEzcHg7IC0tbGctZnMtc21hbGw6IDExcHg7IC0tbGctZnMtbGFiZWw6"
            "IDExcHg7IC0tbGctZnMtc3VidGl0bGU6IDEzcHg7IC0tbGctZnMtdGl0bGU6IDE4cHg7IC0tbGct"
            "ZnMta3BpOiAyMnB4OyAtLWxnLWZzLW1vbm86IDEycHg7CiAgLS1sZy1kdXItcXVpY2s6IDE0MG1z"
            "OyAtLWxnLWR1ci1zdGFuZGFyZDogMzIwbXM7IC0tbGctZHVyLWRhdGE6IDM1MG1zOyAtLWxnLWR1"
            "ci1zbG93OiA1NTBtczsKICAtLWxnLWVhc2U6IGN1YmljLWJlemllciguMjIsIC42MSwgLjM2LCAx"
            "KTsKICAtLWxnLWVhc2Utb3V0OiBjdWJpYy1iZXppZXIoMCwgMCwgLjIsIDEpOwogIC0tbGctdG91"
            "Y2g6IDQ0cHg7CiAgLS1sZy1zY2FsZTogMC42NTsgICAgICAgICAgLyogcGFuZWwgaW5zZXRzOiBj"
            "b21wYWN0ICovCiAgLS1sZy1yb3c6IDIwcHg7CiAgLS1sZy1mb250OiAtYXBwbGUtc3lzdGVtLCBC"
            "bGlua01hY1N5c3RlbUZvbnQsICJTRiBQcm8gVGV4dCIsICJTZWdvZSBVSSIsIHN5c3RlbS11aSwg"
            "c2Fucy1zZXJpZjsKICAtLWxnLW1vbm86IHVpLW1vbm9zcGFjZSwgIlNGIE1vbm8iLCBNZW5sbywg"
            "Q29uc29sYXMsIG1vbm9zcGFjZTsKICAtLWxnLWJsdXI6IGJsdXIoMjJweCkgc2F0dXJhdGUoMTUw"
            "JSk7CiAgLyogZ2xhc3MgKHBhbmVsIGdyYWRpZW50LCBlZGdlLCB0b3AgbGlnaHQsIHNoYWRvdywg"
            "cHJpbWFyeSBnbG93KSAqLwogIC0tbGctZ2xhc3MtZmlsbC10b3AtZDogcmdiYSgyNTUsMjU1LDI1"
            "NSwuMDU1KTsgLS1sZy1nbGFzcy1maWxsLXRvcC1sOiByZ2JhKDI1NSwyNTUsMjU1LC44NSk7CiAg"
            "LS1sZy1nbGFzcy1maWxsLWJvdHRvbS1kOiByZ2JhKDI1NSwyNTUsMjU1LC4wMik7IC0tbGctZ2xh"
            "c3MtZmlsbC1ib3R0b20tbDogcmdiYSgyNTUsMjU1LDI1NSwuNTUpOwogIC0tbGctZ2xhc3MtZWRn"
            "ZS1kOiByZ2JhKDI1NSwyNTUsMjU1LC4wOCk7IC0tbGctZ2xhc3MtZWRnZS1sOiByZ2JhKDI2LDI5"
            "LDMzLC4xMSk7CiAgLS1sZy1nbGFzcy1oaWdobGlnaHQtZDogcmdiYSgyNTUsMjU1LDI1NSwuMDYp"
            "OyAtLWxnLWdsYXNzLWhpZ2hsaWdodC1sOiByZ2JhKDI1NSwyNTUsMjU1LC45KTsKICAtLWxnLWds"
            "YXNzLXNoYWRvdy1kOiByZ2JhKDAsMCwwLC42KTsgLS1sZy1nbGFzcy1zaGFkb3ctbDogcmdiYSg0"
            "MCw1MCw3MCwuMTYpOwogIC0tbGctZ2xhc3MtZ2xvdy1kOiAwLjM1OyAtLWxnLWdsYXNzLWdsb3ct"
            "bDogMC4yMjsKfQo6cm9vdFtkYXRhLWRlbnNpdHk9ImNvbWZvcnRhYmxlIl0sIFtkYXRhLWRlbnNp"
            "dHk9ImNvbWZvcnRhYmxlIl0geyAtLWxnLXNjYWxlOiAxOyAtLWxnLXJvdzogMjhweDsgfQoKLyog"
            "YWNjZW50IHByZXNldHMgKEzDpWRhJ3MgYWNjZW50IHRoZW1lcykgKi8KW2RhdGEtYWNjZW50PSJm"
            "am9yZCJdIHsgLS1sZy1hY2NlbnQtZDogIzVBOTNDNDsgLS1sZy1hY2NlbnQtbDogIzJCNUI4NDsg"
            "fQpbZGF0YS1hY2NlbnQ9ImFyY3RpYy10ZWFsIl0geyAtLWxnLWFjY2VudC1kOiAjNDU5QUEzOyAt"
            "LWxnLWFjY2VudC1sOiAjMjE2QjczOyB9CltkYXRhLWFjY2VudD0ic2xhdGUtc3RlZWwiXSB7IC0t"
            "bGctYWNjZW50LWQ6ICM3RDkxQTg7IC0tbGctYWNjZW50LWw6ICM0MTUxNjQ7IH0KW2RhdGEtYWNj"
            "ZW50PSJmcm9zdC1jeWFuIl0geyAtLWxnLWFjY2VudC1kOiAjODhDMEQwOyAtLWxnLWFjY2VudC1s"
            "OiAjMkE3Mjg4OyB9CltkYXRhLWFjY2VudD0iYXVyb3JhLWdyZWVuIl0geyAtLWxnLWFjY2VudC1k"
            "OiAjQTNCRThDOyAtLWxnLWFjY2VudC1sOiAjNDU3NjNFOyB9CltkYXRhLWFjY2VudD0iYXVyb3Jh"
            "LXZpb2xldCJdIHsgLS1sZy1hY2NlbnQtZDogI0I0OEVBRDsgLS1sZy1hY2NlbnQtbDogIzcxNEQ4"
            "ODsgfQpbZGF0YS1hY2NlbnQ9ImxpbmdvbmJlcnJ5Il0geyAtLWxnLWFjY2VudC1kOiAjRDk2RTc1"
            "OyAtLWxnLWFjY2VudC1sOiAjQTgzNTQxOyB9CltkYXRhLWFjY2VudD0iY2xvdWRiZXJyeSJdIHsg"
            "LS1sZy1hY2NlbnQtZDogI0UwOTE1QzsgLS1sZy1hY2NlbnQtbDogI0FENTkxRDsgfQpbZGF0YS1h"
            "Y2NlbnQ9ImJpcmNoLWdvbGQiXSB7IC0tbGctYWNjZW50LWQ6ICNFMUJDNkQ7IC0tbGctYWNjZW50"
            "LWw6ICM4QzZBMTY7IH0KW2RhdGEtYWNjZW50PSJtaWRuaWdodC1pbmRpZ28iXSB7IC0tbGctYWNj"
            "ZW50LWQ6ICM4RDk1RTM7IC0tbGctYWNjZW50LWw6ICM0MTQ3OUM7IH0KW2RhdGEtYWNjZW50LTI9"
            "ImZqb3JkIl0geyAtLWxnLWFjY2VudC0yLWQ6ICM1QTkzQzQ7IC0tbGctYWNjZW50LTItbDogIzJC"
            "NUI4NDsgfQpbZGF0YS1hY2NlbnQtMj0iYXJjdGljLXRlYWwiXSB7IC0tbGctYWNjZW50LTItZDog"
            "IzQ1OUFBMzsgLS1sZy1hY2NlbnQtMi1sOiAjMjE2QjczOyB9CltkYXRhLWFjY2VudC0yPSJzbGF0"
            "ZS1zdGVlbCJdIHsgLS1sZy1hY2NlbnQtMi1kOiAjN0Q5MUE4OyAtLWxnLWFjY2VudC0yLWw6ICM0"
            "MTUxNjQ7IH0KW2RhdGEtYWNjZW50LTI9ImZyb3N0LWN5YW4iXSB7IC0tbGctYWNjZW50LTItZDog"
            "Izg4QzBEMDsgLS1sZy1hY2NlbnQtMi1sOiAjMkE3Mjg4OyB9CltkYXRhLWFjY2VudC0yPSJhdXJv"
            "cmEtZ3JlZW4iXSB7IC0tbGctYWNjZW50LTItZDogI0EzQkU4QzsgLS1sZy1hY2NlbnQtMi1sOiAj"
            "NDU3NjNFOyB9CltkYXRhLWFjY2VudC0yPSJhdXJvcmEtdmlvbGV0Il0geyAtLWxnLWFjY2VudC0y"
            "LWQ6ICNCNDhFQUQ7IC0tbGctYWNjZW50LTItbDogIzcxNEQ4ODsgfQpbZGF0YS1hY2NlbnQtMj0i"
            "bGluZ29uYmVycnkiXSB7IC0tbGctYWNjZW50LTItZDogI0Q5NkU3NTsgLS1sZy1hY2NlbnQtMi1s"
            "OiAjQTgzNTQxOyB9CltkYXRhLWFjY2VudC0yPSJjbG91ZGJlcnJ5Il0geyAtLWxnLWFjY2VudC0y"
            "LWQ6ICNFMDkxNUM7IC0tbGctYWNjZW50LTItbDogI0FENTkxRDsgfQpbZGF0YS1hY2NlbnQtMj0i"
            "YmlyY2gtZ29sZCJdIHsgLS1sZy1hY2NlbnQtMi1kOiAjRTFCQzZEOyAtLWxnLWFjY2VudC0yLWw6"
            "ICM4QzZBMTY7IH0KW2RhdGEtYWNjZW50LTI9Im1pZG5pZ2h0LWluZGlnbyJdIHsgLS1sZy1hY2Nl"
            "bnQtMi1kOiAjOEQ5NUUzOyAtLWxnLWFjY2VudC0yLWw6ICM0MTQ3OUM7IH0KCi8qIFRoZSBhY3Rp"
            "dmUgdGhlbWU6IGRhcmsgdW5sZXNzIHRoZSBzeXN0ZW0gYXNrcyBmb3IgbGlnaHQ7IGRhdGEtdGhl"
            "bWUgZm9yY2VzIG9uZSAoYWxzbyBvbiBhbnkKICAgZWxlbWVudCwgZS5nLiBhIHByZXZpZXcgc2hv"
            "d2luZyBib3RoKS4gKi8KOnJvb3QsIFtkYXRhLXRoZW1lPSJkYXJrIl0gewogIC0tbGctYmc6IHZh"
            "cigtLWxnLWJnLWQpOwogIC0tbGctc2lkZWJhcjogdmFyKC0tbGctc2lkZWJhci1kKTsKICAtLWxn"
            "LXN1cmZhY2U6IHZhcigtLWxnLXN1cmZhY2UtZCk7CiAgLS1sZy1lbGV2YXRlZDogdmFyKC0tbGct"
            "ZWxldmF0ZWQtZCk7CiAgLS1sZy1jb2RlOiB2YXIoLS1sZy1jb2RlLWQpOwogIC0tbGctdGV4dDog"
            "dmFyKC0tbGctdGV4dC1kKTsKICAtLWxnLW11dGVkOiB2YXIoLS1sZy1tdXRlZC1kKTsKICAtLWxn"
            "LWJvcmRlcjogdmFyKC0tbGctYm9yZGVyLWQpOwogIC0tbGctb2s6IHZhcigtLWxnLW9rLWQpOwog"
            "IC0tbGctd2FybjogdmFyKC0tbGctd2Fybi1kKTsKICAtLWxnLWJhZDogdmFyKC0tbGctYmFkLWQp"
            "OwogIC0tbGctb2stdGV4dDogdmFyKC0tbGctb2stdGV4dC1kKTsKICAtLWxnLXdhcm4tdGV4dDog"
            "dmFyKC0tbGctd2Fybi10ZXh0LWQpOwogIC0tbGctYmFkLXRleHQ6IHZhcigtLWxnLWJhZC10ZXh0"
            "LWQpOwogIC0tbGctb24tYWNjZW50OiB2YXIoLS1sZy1vbi1hY2NlbnQtZCk7CiAgLS1sZy1iYWNr"
            "ZHJvcC1mcm9tOiB2YXIoLS1sZy1iYWNrZHJvcC1mcm9tLWQpOwogIC0tbGctYmFja2Ryb3AtdG86"
            "IHZhcigtLWxnLWJhY2tkcm9wLXRvLWQpOwogIC0tbGctYWNjZW50OiB2YXIoLS1sZy1hY2NlbnQt"
            "ZCk7CiAgLS1sZy1nbGFzcy1maWxsLXRvcDogdmFyKC0tbGctZ2xhc3MtZmlsbC10b3AtZCk7CiAg"
            "LS1sZy1nbGFzcy1maWxsLWJvdHRvbTogdmFyKC0tbGctZ2xhc3MtZmlsbC1ib3R0b20tZCk7CiAg"
            "LS1sZy1nbGFzcy1lZGdlOiB2YXIoLS1sZy1nbGFzcy1lZGdlLWQpOwogIC0tbGctZ2xhc3MtaGln"
            "aGxpZ2h0OiB2YXIoLS1sZy1nbGFzcy1oaWdobGlnaHQtZCk7CiAgLS1sZy1nbGFzcy1zaGFkb3c6"
            "IHZhcigtLWxnLWdsYXNzLXNoYWRvdy1kKTsKICAtLWxnLWdsYXNzLWdsb3c6IHZhcigtLWxnLWds"
            "YXNzLWdsb3ctZCk7CiAgLS1sZy1hY2NlbnQtMjogdmFyKC0tbGctYWNjZW50LTItZCk7CiAgLS1s"
            "Zy1nbGFzczogcmdiYSgzMCwgMzMsIDM5LCAwLjU1KTsKICAtLWxnLWdsYXNzLXN0cm9uZzogcmdi"
            "YSgzMCwgMzMsIDM5LCAwLjc4KTsKICAtLWxnLWxpbmU6IHJnYmEoMjU1LCAyNTUsIDI1NSwgLjA4"
            "KTsKICAtLWxnLWxpbmUtMjogcmdiYSgyNTUsIDI1NSwgMjU1LCAuMTUpOwogIC0tbGctZmllbGQ6"
            "IHJnYmEoMjU1LCAyNTUsIDI1NSwgLjA0KTsKICAtLWxnLWVkZ2U6IGxpbmVhci1ncmFkaWVudChy"
            "Z2JhKDI1NSwgMjU1LCAyNTUsIC4xNCksIHJnYmEoMjU1LCAyNTUsIDI1NSwgLjA0KSk7CiAgLS1s"
            "Zy1zaGFkb3c6IDAgNHB4IDIwcHggcmdiYSgwLCAwLCAwLCAuMjgpOwogIC0tbGctZ2xvdzogLjMw"
            "OyAtLWxnLWdsb3ctMjogLjE4OyAtLWxnLWFydDogcmdiYSgyNTUsIDI1NSwgMjU1LCAuMDcpOwog"
            "IC0tbGctbGl0LXRvcDogODQlOyAtLWxnLWxpdC1ib3R0b206IDEwMCU7CiAgY29sb3Itc2NoZW1l"
            "OiBkYXJrOwp9CkBtZWRpYSAocHJlZmVycy1jb2xvci1zY2hlbWU6IGxpZ2h0KSB7CiAgOnJvb3Q6"
            "bm90KFtkYXRhLXRoZW1lPSJkYXJrIl0pIHsKICAtLWxnLWJnOiB2YXIoLS1sZy1iZy1sKTsKICAt"
            "LWxnLXNpZGViYXI6IHZhcigtLWxnLXNpZGViYXItbCk7CiAgLS1sZy1zdXJmYWNlOiB2YXIoLS1s"
            "Zy1zdXJmYWNlLWwpOwogIC0tbGctZWxldmF0ZWQ6IHZhcigtLWxnLWVsZXZhdGVkLWwpOwogIC0t"
            "bGctY29kZTogdmFyKC0tbGctY29kZS1sKTsKICAtLWxnLXRleHQ6IHZhcigtLWxnLXRleHQtbCk7"
            "CiAgLS1sZy1tdXRlZDogdmFyKC0tbGctbXV0ZWQtbCk7CiAgLS1sZy1ib3JkZXI6IHZhcigtLWxn"
            "LWJvcmRlci1sKTsKICAtLWxnLW9rOiB2YXIoLS1sZy1vay1sKTsKICAtLWxnLXdhcm46IHZhcigt"
            "LWxnLXdhcm4tbCk7CiAgLS1sZy1iYWQ6IHZhcigtLWxnLWJhZC1sKTsKICAtLWxnLW9rLXRleHQ6"
            "IHZhcigtLWxnLW9rLXRleHQtbCk7CiAgLS1sZy13YXJuLXRleHQ6IHZhcigtLWxnLXdhcm4tdGV4"
            "dC1sKTsKICAtLWxnLWJhZC10ZXh0OiB2YXIoLS1sZy1iYWQtdGV4dC1sKTsKICAtLWxnLW9uLWFj"
            "Y2VudDogdmFyKC0tbGctb24tYWNjZW50LWwpOwogIC0tbGctYmFja2Ryb3AtZnJvbTogdmFyKC0t"
            "bGctYmFja2Ryb3AtZnJvbS1sKTsKICAtLWxnLWJhY2tkcm9wLXRvOiB2YXIoLS1sZy1iYWNrZHJv"
            "cC10by1sKTsKICAtLWxnLWFjY2VudDogdmFyKC0tbGctYWNjZW50LWwpOwogIC0tbGctZ2xhc3Mt"
            "ZmlsbC10b3A6IHZhcigtLWxnLWdsYXNzLWZpbGwtdG9wLWwpOwogIC0tbGctZ2xhc3MtZmlsbC1i"
            "b3R0b206IHZhcigtLWxnLWdsYXNzLWZpbGwtYm90dG9tLWwpOwogIC0tbGctZ2xhc3MtZWRnZTog"
            "dmFyKC0tbGctZ2xhc3MtZWRnZS1sKTsKICAtLWxnLWdsYXNzLWhpZ2hsaWdodDogdmFyKC0tbGct"
            "Z2xhc3MtaGlnaGxpZ2h0LWwpOwogIC0tbGctZ2xhc3Mtc2hhZG93OiB2YXIoLS1sZy1nbGFzcy1z"
            "aGFkb3ctbCk7CiAgLS1sZy1nbGFzcy1nbG93OiB2YXIoLS1sZy1nbGFzcy1nbG93LWwpOwogIC0t"
            "bGctYWNjZW50LTI6IHZhcigtLWxnLWFjY2VudC0yLWwpOwogIC0tbGctZ2xhc3M6IHJnYmEoMjUy"
            "LCAyNTEsIDI0OSwgMC42KTsKICAtLWxnLWdsYXNzLXN0cm9uZzogcmdiYSgyNTIsIDI1MSwgMjQ5"
            "LCAwLjgyKTsKICAtLWxnLWxpbmU6IHJnYmEoMjAsIDI0LCAzMiwgLjA5KTsKICAtLWxnLWxpbmUt"
            "MjogcmdiYSgyMCwgMjQsIDMyLCAuMTYpOwogIC0tbGctZmllbGQ6IHJnYmEoMjAsIDI0LCAzMiwg"
            "LjAzKTsKICAtLWxnLWVkZ2U6IGxpbmVhci1ncmFkaWVudChyZ2JhKDI1NSwgMjU1LCAyNTUsIC44"
            "NSksIHJnYmEoMCwgMCwgMCwgLjA2KSk7CiAgLS1sZy1zaGFkb3c6IDAgNHB4IDIwcHggcmdiYSgw"
            "LCAwLCAwLCAuMDcpOwogIC0tbGctZ2xvdzogLjI2OyAtLWxnLWdsb3ctMjogLjIyOyAtLWxnLWFy"
            "dDogcmdiYSgzMCwgNDAsIDYwLCAuMTApOwogIC0tbGctbGl0LXRvcDogMTAwJTsgLS1sZy1saXQt"
            "Ym90dG9tOiA4NiU7CiAgY29sb3Itc2NoZW1lOiBsaWdodDsKICB9Cn0KW2RhdGEtdGhlbWU9Imxp"
            "Z2h0Il0gewogIC0tbGctYmc6IHZhcigtLWxnLWJnLWwpOwogIC0tbGctc2lkZWJhcjogdmFyKC0t"
            "bGctc2lkZWJhci1sKTsKICAtLWxnLXN1cmZhY2U6IHZhcigtLWxnLXN1cmZhY2UtbCk7CiAgLS1s"
            "Zy1lbGV2YXRlZDogdmFyKC0tbGctZWxldmF0ZWQtbCk7CiAgLS1sZy1jb2RlOiB2YXIoLS1sZy1j"
            "b2RlLWwpOwogIC0tbGctdGV4dDogdmFyKC0tbGctdGV4dC1sKTsKICAtLWxnLW11dGVkOiB2YXIo"
            "LS1sZy1tdXRlZC1sKTsKICAtLWxnLWJvcmRlcjogdmFyKC0tbGctYm9yZGVyLWwpOwogIC0tbGct"
            "b2s6IHZhcigtLWxnLW9rLWwpOwogIC0tbGctd2FybjogdmFyKC0tbGctd2Fybi1sKTsKICAtLWxn"
            "LWJhZDogdmFyKC0tbGctYmFkLWwpOwogIC0tbGctb2stdGV4dDogdmFyKC0tbGctb2stdGV4dC1s"
            "KTsKICAtLWxnLXdhcm4tdGV4dDogdmFyKC0tbGctd2Fybi10ZXh0LWwpOwogIC0tbGctYmFkLXRl"
            "eHQ6IHZhcigtLWxnLWJhZC10ZXh0LWwpOwogIC0tbGctb24tYWNjZW50OiB2YXIoLS1sZy1vbi1h"
            "Y2NlbnQtbCk7CiAgLS1sZy1iYWNrZHJvcC1mcm9tOiB2YXIoLS1sZy1iYWNrZHJvcC1mcm9tLWwp"
            "OwogIC0tbGctYmFja2Ryb3AtdG86IHZhcigtLWxnLWJhY2tkcm9wLXRvLWwpOwogIC0tbGctYWNj"
            "ZW50OiB2YXIoLS1sZy1hY2NlbnQtbCk7CiAgLS1sZy1nbGFzcy1maWxsLXRvcDogdmFyKC0tbGct"
            "Z2xhc3MtZmlsbC10b3AtbCk7CiAgLS1sZy1nbGFzcy1maWxsLWJvdHRvbTogdmFyKC0tbGctZ2xh"
            "c3MtZmlsbC1ib3R0b20tbCk7CiAgLS1sZy1nbGFzcy1lZGdlOiB2YXIoLS1sZy1nbGFzcy1lZGdl"
            "LWwpOwogIC0tbGctZ2xhc3MtaGlnaGxpZ2h0OiB2YXIoLS1sZy1nbGFzcy1oaWdobGlnaHQtbCk7"
            "CiAgLS1sZy1nbGFzcy1zaGFkb3c6IHZhcigtLWxnLWdsYXNzLXNoYWRvdy1sKTsKICAtLWxnLWds"
            "YXNzLWdsb3c6IHZhcigtLWxnLWdsYXNzLWdsb3ctbCk7CiAgLS1sZy1hY2NlbnQtMjogdmFyKC0t"
            "bGctYWNjZW50LTItbCk7CiAgLS1sZy1nbGFzczogcmdiYSgyNTIsIDI1MSwgMjQ5LCAwLjYpOwog"
            "IC0tbGctZ2xhc3Mtc3Ryb25nOiByZ2JhKDI1MiwgMjUxLCAyNDksIDAuODIpOwogIC0tbGctbGlu"
            "ZTogcmdiYSgyMCwgMjQsIDMyLCAuMDkpOwogIC0tbGctbGluZS0yOiByZ2JhKDIwLCAyNCwgMzIs"
            "IC4xNik7CiAgLS1sZy1maWVsZDogcmdiYSgyMCwgMjQsIDMyLCAuMDMpOwogIC0tbGctZWRnZTog"
            "bGluZWFyLWdyYWRpZW50KHJnYmEoMjU1LCAyNTUsIDI1NSwgLjg1KSwgcmdiYSgwLCAwLCAwLCAu"
            "MDYpKTsKICAtLWxnLXNoYWRvdzogMCA0cHggMjBweCByZ2JhKDAsIDAsIDAsIC4wNyk7CiAgLS1s"
            "Zy1nbG93OiAuMjY7IC0tbGctZ2xvdy0yOiAuMjI7IC0tbGctYXJ0OiByZ2JhKDMwLCA0MCwgNjAs"
            "IC4xMCk7CiAgLS1sZy1saXQtdG9wOiAxMDAlOyAtLWxnLWxpdC1ib3R0b206IDg2JTsKICBjb2xv"
            "ci1zY2hlbWU6IGxpZ2h0Owp9Ci8qIC0tLS0gYmFzZSAtLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0gKi8KLmxnIHsgZm9udC1mYW1pbHk6IHZhcigtLWxnLWZvbnQpOyBmb250LXNpemU6IHZhcigt"
            "LWxnLWZzLWJvZHkpOyBsaW5lLWhlaWdodDogMS40NTsgY29sb3I6IHZhcigtLWxnLXRleHQpOwog"
            "ICAgICBiYWNrZ3JvdW5kOiB2YXIoLS1sZy1iZyk7IC13ZWJraXQtZm9udC1zbW9vdGhpbmc6IGFu"
            "dGlhbGlhc2VkOyB0ZXh0LXNpemUtYWRqdXN0OiAxMDAlOyB9Ci5sZyAqLCAubGcgKjo6YmVmb3Jl"
            "LCAubGcgKjo6YWZ0ZXIgeyBib3gtc2l6aW5nOiBib3JkZXItYm94OyB9Ci5sZyA6d2hlcmUoYSkg"
            "eyBjb2xvcjogdmFyKC0tbGctYWNjZW50KTsgdGV4dC11bmRlcmxpbmUtb2Zmc2V0OiAycHg7IH0g"
            "IC8qIGxvdyBzcGVjaWZpY2l0eTogLmxnLWJ0biogb24gYSBsaW5rIHdpbnMgKi8KLmxnIDpmb2N1"
            "cy12aXNpYmxlIHsgb3V0bGluZTogMnB4IHNvbGlkIHZhcigtLWxnLWFjY2VudCk7IG91dGxpbmUt"
            "b2Zmc2V0OiAycHg7IGJvcmRlci1yYWRpdXM6IHZhcigtLWxnLXJhZGl1cy1jb250cm9sKTsgfQou"
            "bGcgOjpzZWxlY3Rpb24geyBiYWNrZ3JvdW5kOiBjb2xvci1taXgoaW4gc3JnYiwgdmFyKC0tbGct"
            "YWNjZW50KSAzNSUsIHRyYW5zcGFyZW50KTsgfQoubGcgaW1nLCAubGcgc3ZnIHsgbWF4LXdpZHRo"
            "OiAxMDAlOyB9CgovKiBUaGUgY2FsbSBiYWNrZHJvcCB0aGUgZ2xhc3MgZnJvc3RzOiBhIHJhZGlh"
            "bCBhY2NlbnQtdGludGVkIHdhc2ggZnJvbSB0aGUgdG9wIGxlZnQsIGEgc2Vjb25kIGdsb3cgaW4K"
            "ICAgdGhlIG90aGVyIGFjY2VudCBib3R0b20gcmlnaHQsIG92ZXIgYSBzb2Z0IGdyYWRpZW50LiAq"
            "LwoubGctYmFja2Ryb3AgeyBtaW4taGVpZ2h0OiAxMDB2aDsgYmFja2dyb3VuZDoKICAgIHJhZGlh"
            "bC1ncmFkaWVudCgxMjAlIDgwJSBhdCAwIDAsIGNvbG9yLW1peChpbiBzcmdiLCB2YXIoLS1sZy1h"
            "Y2NlbnQpIGNhbGModmFyKC0tbGctZ2xvdykgKiA3MCUpLCB0cmFuc3BhcmVudCksIHRyYW5zcGFy"
            "ZW50IDYwJSksCiAgICByYWRpYWwtZ3JhZGllbnQoNjAwcHggY2lyY2xlIGF0IDEwMCUgMTAwJSwg"
            "Y29sb3ItbWl4KGluIHNyZ2IsIHZhcigtLWxnLWFjY2VudC0yKSBjYWxjKHZhcigtLWxnLWdsb3ct"
            "MikgKiAxMDAlKSwgdHJhbnNwYXJlbnQpLCB0cmFuc3BhcmVudCA3MCUpLAogICAgbGluZWFyLWdy"
            "YWRpZW50KDEzNWRlZywgdmFyKC0tbGctYmFja2Ryb3AtZnJvbSksIHZhcigtLWxnLWJhY2tkcm9w"
            "LXRvKSk7CiAgYmFja2dyb3VuZC1hdHRhY2htZW50OiBmaXhlZDsgfQoubGctYXJ0IHsgcG9zaXRp"
            "b246IGZpeGVkOyBpbnNldDogYXV0byAtODBweCAtODBweCBhdXRvOyB3aWR0aDogNDIwcHg7IGhl"
            "aWdodDogNDIwcHg7IGNvbG9yOiB2YXIoLS1sZy1hcnQpOwogICAgICAgICAgcG9pbnRlci1ldmVu"
            "dHM6IG5vbmU7IHotaW5kZXg6IDA7IH0KCi8qIC0tLS0gdGV4dCAtLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tICovCi5sZy10aXRsZSB7IGZvbnQtc2l6ZTogdmFyKC0tbGctZnMtdGl0bGUpOyBm"
            "b250LXdlaWdodDogNjAwOyBsZXR0ZXItc3BhY2luZzogLS4wMWVtOyBtYXJnaW46IDAgMCB2YXIo"
            "LS1sZy1zcGFjZS14cyk7IH0KLmxnLXN1YnRpdGxlIHsgZm9udC1zaXplOiB2YXIoLS1sZy1mcy1z"
            "dWJ0aXRsZSk7IGZvbnQtd2VpZ2h0OiA1MDA7IG1hcmdpbjogMCAwIHZhcigtLWxnLXNwYWNlLXhz"
            "KTsgfQoubGctbGFiZWwgeyBmb250LXNpemU6IHZhcigtLWxnLWZzLWxhYmVsKTsgZm9udC13ZWln"
            "aHQ6IDYwMDsgbGV0dGVyLXNwYWNpbmc6IC4wOGVtOyB0ZXh0LXRyYW5zZm9ybTogdXBwZXJjYXNl"
            "OwogICAgICAgICAgICBjb2xvcjogdmFyKC0tbGctbXV0ZWQpOyBtYXJnaW46IDAgMCB2YXIoLS1s"
            "Zy1zcGFjZS1zKTsgfQoubGctbXV0ZWQgeyBjb2xvcjogdmFyKC0tbGctbXV0ZWQpOyB9Ci5sZy1z"
            "bWFsbCB7IGZvbnQtc2l6ZTogdmFyKC0tbGctZnMtc21hbGwpOyB9Ci8qIFZpc3VhbGx5IGhpZGRl"
            "biwgc3RpbGwgcmVhZCBieSBzY3JlZW4gcmVhZGVycyAobGl2ZSByZWdpb25zLCBleHRyYSBsYWJl"
            "bHMpLiAqLwoubGctc3Itb25seSB7IHBvc2l0aW9uOiBhYnNvbHV0ZSAhaW1wb3J0YW50OyB3aWR0"
            "aDogMXB4OyBoZWlnaHQ6IDFweDsgcGFkZGluZzogMDsgbWFyZ2luOiAtMXB4OyBvdmVyZmxvdzog"
            "aGlkZGVuOyBjbGlwOiByZWN0KDAgMCAwIDApOwogICAgICAgICAgICAgIGNsaXAtcGF0aDogaW5z"
            "ZXQoNTAlKTsgd2hpdGUtc3BhY2U6IG5vd3JhcDsgYm9yZGVyOiAwOyB9Ci5sZy1tb25vLCAubGcg"
            "Y29kZSB7IGZvbnQtZmFtaWx5OiB2YXIoLS1sZy1tb25vKTsgZm9udC1zaXplOiB2YXIoLS1sZy1m"
            "cy1tb25vKTsgfQoubGctY29kZSB7IGZvbnQtZmFtaWx5OiB2YXIoLS1sZy1tb25vKTsgZm9udC1z"
            "aXplOiB2YXIoLS1sZy1mcy1tb25vKTsgYmFja2dyb3VuZDogdmFyKC0tbGctY29kZSk7IGNvbG9y"
            "OiB2YXIoLS1sZy10ZXh0KTsKICAgICAgICAgICBib3JkZXI6IDFweCBzb2xpZCB2YXIoLS1sZy1n"
            "bGFzcy1lZGdlKTsgYmFja2dyb3VuZC1jbGlwOiBwYWRkaW5nLWJveDsgYm9yZGVyLXJhZGl1czog"
            "dmFyKC0tbGctcmFkaXVzLWNvbnRyb2wpOwogICAgICAgICAgIGJveC1zaGFkb3c6IGluc2V0IDAg"
            "MXB4IDJweCByZ2JhKDAsIDAsIDAsIC4xMik7IHBhZGRpbmc6IHZhcigtLWxnLXNwYWNlLXMpIHZh"
            "cigtLWxnLXNwYWNlLW0pOyBvdmVyZmxvdy14OiBhdXRvOyB9CgovKiAtLS0tIGdsYXNzIHN1cmZh"
            "Y2VzIC0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLSAqLwovKiBBIGZhaW50IHZlcnRpY2FsIGdyYWRpZW50"
            "IG92ZXIgdGhlIGZyb3N0ZWQgdGludCwgYSAxIHB4IGVkZ2UsIGEgc29mdCB0b3AgbGlnaHQgYW5k"
            "IGEgbGF5ZXJlZAogICBzaGFkb3cuIENsZWFuIGNvcm5lcnM6IHRoZSBiYWNrZ3JvdW5kIHN0b3Bz"
            "IGF0IHRoZSBpbnNpZGUgb2YgdGhlIGJvcmRlciAocGFkZGluZy1ib3gpLCBzbyBhCiAgIHNlbWkt"
            "dHJhbnNwYXJlbnQgZWRnZSBuZXZlciBzaG93cyBhIGhhbG8uIE92ZXJyaWRlcyBzZXQgYmFja2dy"
            "b3VuZC1jb2xvciBvbmx5ICh0aGUgc2hvcnRoYW5kCiAgIHdvdWxkIHJlc2V0IHRoZSBjbGlwKS4g"
            "Ki8KLmxnLWdsYXNzLCAubGctY2FyZCwgLmxnLXNpZGViYXIsIC5sZy10b2FzdCwgLmxnLXBvcHVw"
            "LCAubGctZW1wdHksIC5sZy1tb2RhbCwgLmxnLWRyYXdlciwgLmxnLXBhbGV0dGUsIC5sZy1wb3Bv"
            "dmVyLCAubGctbWVudSwgLmxnLWNvbWJvYm94LCAubGctbm90aWZpY2F0aW9ucyB7CiAgcG9zaXRp"
            "b246IHJlbGF0aXZlOyBpc29sYXRpb246IGlzb2xhdGU7CiAgYmFja2dyb3VuZC1jb2xvcjogdmFy"
            "KC0tbGctZ2xhc3MpOwogIGJhY2tncm91bmQtaW1hZ2U6IGxpbmVhci1ncmFkaWVudCgxODBkZWcs"
            "IHZhcigtLWxnLWdsYXNzLWZpbGwtdG9wKSwgdmFyKC0tbGctZ2xhc3MtZmlsbC1ib3R0b20pKTsK"
            "ICBiYWNrZ3JvdW5kLWNsaXA6IHBhZGRpbmctYm94OwogIGJvcmRlcjogMXB4IHNvbGlkIHZhcigt"
            "LWxnLWdsYXNzLWVkZ2UpOyBib3JkZXItcmFkaXVzOiB2YXIoLS1sZy1yYWRpdXMtY2FyZCk7CiAg"
            "LXdlYmtpdC1iYWNrZHJvcC1maWx0ZXI6IHZhcigtLWxnLWJsdXIpOyBiYWNrZHJvcC1maWx0ZXI6"
            "IHZhcigtLWxnLWJsdXIpOwogIC0tbGctbGlmdDogaW5zZXQgMCAxcHggMCB2YXIoLS1sZy1nbGFz"
            "cy1oaWdobGlnaHQpLCAwIDFweCAycHggY29sb3ItbWl4KGluIHNyZ2IsIHZhcigtLWxnLWdsYXNz"
            "LXNoYWRvdykgMjUlLCB0cmFuc3BhcmVudCksCiAgICAgICAgICAgICAwIDEwcHggMjhweCAtMTJw"
            "eCB2YXIoLS1sZy1nbGFzcy1zaGFkb3cpOwogIGJveC1zaGFkb3c6IHZhcigtLWxnLWxpZnQpOyB9"
            "Ci5sZy1jYXJkIHsgcGFkZGluZzogY2FsYyh2YXIoLS1sZy1zcGFjZS1sKSAqIHZhcigtLWxnLXNj"
            "YWxlKSArIDFweCk7IH0KLmxnLWNhcmQubGctaG92ZXIgeyB0cmFuc2l0aW9uOiB0cmFuc2Zvcm0g"
            "dmFyKC0tbGctZHVyLXF1aWNrKSB2YXIoLS1sZy1lYXNlLW91dCksIGJveC1zaGFkb3cgdmFyKC0t"
            "bGctZHVyLXF1aWNrKSB2YXIoLS1sZy1lYXNlLW91dCk7IH0KLmxnLWNhcmQubGctaG92ZXI6aG92"
            "ZXIgeyB0cmFuc2Zvcm06IHRyYW5zbGF0ZVkoLTFweCk7IGJveC1zaGFkb3c6IHZhcigtLWxnLWxp"
            "ZnQpLCAwIDAgMCAxcHggY29sb3ItbWl4KGluIHNyZ2IsIHZhcigtLWxnLWFjY2VudCkgNDUlLCB0"
            "cmFuc3BhcmVudCk7IH0KQHN1cHBvcnRzIG5vdCAoKGJhY2tkcm9wLWZpbHRlcjogYmx1cigxcHgp"
            "KSBvciAoLXdlYmtpdC1iYWNrZHJvcC1maWx0ZXI6IGJsdXIoMXB4KSkpIHsKICAubGctZ2xhc3Ms"
            "IC5sZy1jYXJkLCAubGctc2lkZWJhciwgLmxnLXRvYXN0LCAubGctcG9wdXAsIC5sZy1lbXB0eSwg"
            "LmxnLW1vZGFsLCAubGctZHJhd2VyLCAubGctcGFsZXR0ZSwgLmxnLXBvcG92ZXIsIC5sZy1tZW51"
            "LCAubGctY29tYm9ib3gsIC5sZy1ub3RpZmljYXRpb25zIHsgYmFja2dyb3VuZC1jb2xvcjogdmFy"
            "KC0tbGctc3VyZmFjZSk7IH0KfQoKLyogLS0tLSBsYXlvdXQ6IGFwcCBzaGVsbCwgc3RhY2ssIHJv"
            "dywgcmVzcG9uc2l2ZSBncmlkIC0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tICovCi5sZy1hcHAgeyBwb3NpdGlvbjogcmVsYXRpdmU7IHotaW5kZXg6IDE7IGRp"
            "c3BsYXk6IGdyaWQ7IGdyaWQtdGVtcGxhdGUtY29sdW1uczogMjAwcHggbWlubWF4KDAsIDFmcik7"
            "CiAgICAgICAgICBnYXA6IHZhcigtLWxnLXNwYWNlLW0pOyBwYWRkaW5nOiB2YXIoLS1sZy1zcGFj"
            "ZS1tKTsgbWluLWhlaWdodDogMTAwdmg7IGFsaWduLWl0ZW1zOiBzdGFydDsgfQoubGctc2lkZWJh"
            "ciB7IHBvc2l0aW9uOiBzdGlja3k7IHRvcDogdmFyKC0tbGctc3BhY2UtbSk7IHBhZGRpbmc6IHZh"
            "cigtLWxnLXNwYWNlLXMpOyBiYWNrZ3JvdW5kLWNvbG9yOiB2YXIoLS1sZy1nbGFzcy1zdHJvbmcp"
            "OyB9Ci5sZy1icmFuZCB7IGRpc3BsYXk6IGZsZXg7IGFsaWduLWl0ZW1zOiBjZW50ZXI7IGdhcDog"
            "dmFyKC0tbGctc3BhY2Utcyk7IGZvbnQtd2VpZ2h0OiA2MDA7IHBhZGRpbmc6IHZhcigtLWxnLXNw"
            "YWNlLXhzKSB2YXIoLS1sZy1zcGFjZS1zKSB2YXIoLS1sZy1zcGFjZS1tKTsgfQoubGctbmF2IHsg"
            "ZGlzcGxheTogZ3JpZDsgZ2FwOiB2YXIoLS1sZy1zcGFjZS14eHMpOyB9Ci5sZy1uYXYgYSB7IGRp"
            "c3BsYXk6IGZsZXg7IGFsaWduLWl0ZW1zOiBjZW50ZXI7IGdhcDogdmFyKC0tbGctc3BhY2Utcyk7"
            "IHBhZGRpbmc6IDVweCB2YXIoLS1sZy1zcGFjZS1zKTsgYm9yZGVyLXJhZGl1czogdmFyKC0tbGct"
            "cmFkaXVzLWNvbnRyb2wpOwogICAgICAgICAgICBjb2xvcjogdmFyKC0tbGctbXV0ZWQpOyB0ZXh0"
            "LWRlY29yYXRpb246IG5vbmU7IG1pbi1oZWlnaHQ6IDI4cHg7IHdoaXRlLXNwYWNlOiBub3dyYXA7"
            "CiAgICAgICAgICAgIHRyYW5zaXRpb246IGJhY2tncm91bmQgdmFyKC0tbGctZHVyLXF1aWNrKSB2"
            "YXIoLS1sZy1lYXNlLW91dCksIGNvbG9yIHZhcigtLWxnLWR1ci1xdWljaykgdmFyKC0tbGctZWFz"
            "ZS1vdXQpOyB9Ci5sZy1uYXYgYTpob3ZlciB7IGJhY2tncm91bmQ6IHZhcigtLWxnLWZpZWxkKTsg"
            "Y29sb3I6IHZhcigtLWxnLXRleHQpOyB9Ci5sZy1uYXYgYTppcyhbYXJpYS1jdXJyZW50PSJwYWdl"
            "Il0sIFthcmlhLWN1cnJlbnQ9ImxvY2F0aW9uIl0sIFthcmlhLWN1cnJlbnQ9InRydWUiXSkgeyBi"
            "YWNrZ3JvdW5kOiBjb2xvci1taXgoaW4gc3JnYiwgdmFyKC0tbGctYWNjZW50KSAxNCUsIHRyYW5z"
            "cGFyZW50KTsgY29sb3I6IHZhcigtLWxnLXRleHQpOwogICAgICAgICAgICAgICAgICAgICAgICAg"
            "ICAgICAgICAgYm94LXNoYWRvdzogaW5zZXQgMCAwIDAgMXB4IGNvbG9yLW1peChpbiBzcmdiLCB2"
            "YXIoLS1sZy1hY2NlbnQpIDI0JSwgdHJhbnNwYXJlbnQpOyB9Ci5sZy1uYXYgYTppcyhbYXJpYS1j"
            "dXJyZW50PSJwYWdlIl0sIFthcmlhLWN1cnJlbnQ9ImxvY2F0aW9uIl0sIFthcmlhLWN1cnJlbnQ9"
            "InRydWUiXSkgLmxnLWljb24geyBjb2xvcjogdmFyKC0tbGctYWNjZW50KTsgfQoubGctbWFpbiB7"
            "IG1pbi13aWR0aDogMDsgZGlzcGxheTogZ3JpZDsgZ3JpZC10ZW1wbGF0ZS1jb2x1bW5zOiBtaW5t"
            "YXgoMCwgMWZyKTsgZ2FwOiB2YXIoLS1sZy1zcGFjZS1tKTsgfQoubGctaGVhZGVyIHsgZGlzcGxh"
            "eTogZmxleDsgYWxpZ24taXRlbXM6IGNlbnRlcjsganVzdGlmeS1jb250ZW50OiBzcGFjZS1iZXR3"
            "ZWVuOyBnYXA6IHZhcigtLWxnLXNwYWNlLW0pOyBmbGV4LXdyYXA6IHdyYXA7IH0KLmxnLXN0YWNr"
            "IHsgZGlzcGxheTogZ3JpZDsgZ3JpZC10ZW1wbGF0ZS1jb2x1bW5zOiBtaW5tYXgoMCwgMWZyKTsg"
            "Z2FwOiB2YXIoLS1sZy1zcGFjZS1tKTsgfQoubGctcm93IHsgZGlzcGxheTogZmxleDsgZ2FwOiB2"
            "YXIoLS1sZy1zcGFjZS1zKTsgZmxleC13cmFwOiB3cmFwOyBhbGlnbi1pdGVtczogY2VudGVyOyB9"
            "Ci5sZy1ncmlkIHsgZGlzcGxheTogZ3JpZDsgZ2FwOiB2YXIoLS1sZy1zcGFjZS1tKTsgZ3JpZC10"
            "ZW1wbGF0ZS1jb2x1bW5zOiByZXBlYXQoYXV0by1maXQsIG1pbm1heChtaW4oMTAwJSwgdmFyKC0t"
            "bGctY29sLCAyMDBweCkpLCAxZnIpKTsgfQovKiBQaG9uZXM6IHRoZSBzaWRlYmFyIGJlY29tZXMg"
            "YSB0b3AgYmFyIHdob3NlIG1lbnUgc2Nyb2xscyBzaWRld2F5cyAobmV2ZXIgdGhlIHBhZ2UpLiAq"
            "LwpAbWVkaWEgKG1heC13aWR0aDogNzYwcHgpIHsKICAubGctYXBwIHsgZ3JpZC10ZW1wbGF0ZS1j"
            "b2x1bW5zOiBtaW5tYXgoMCwgMWZyKTsgcGFkZGluZzogdmFyKC0tbGctc3BhY2Utcyk7IGdhcDog"
            "dmFyKC0tbGctc3BhY2Utcyk7IH0KICAubGctc2lkZWJhciB7IHBvc2l0aW9uOiBzdGF0aWM7IGRp"
            "c3BsYXk6IGZsZXg7IGFsaWduLWl0ZW1zOiBjZW50ZXI7IGdhcDogdmFyKC0tbGctc3BhY2Utcyk7"
            "IG1pbi13aWR0aDogMDsgfQogIC5sZy1icmFuZCB7IHBhZGRpbmc6IHZhcigtLWxnLXNwYWNlLXhz"
            "KTsgfQogIC5sZy1uYXYgeyBkaXNwbGF5OiBmbGV4OyBvdmVyZmxvdy14OiBhdXRvOyBzY3JvbGxi"
            "YXItd2lkdGg6IG5vbmU7IG1pbi13aWR0aDogMDsgfQogIC5sZy1zaWRlYmFyIC5sZy1sYWJlbCB7"
            "IGRpc3BsYXk6IG5vbmU7IH0KfQoKLyogLS0tLSBjb250cm9scyAtLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0gKi8KLmxnLWJ0biB7IGRpc3BsYXk6IGlubGluZS1mbGV4OyBhbGlnbi1pdGVtczog"
            "Y2VudGVyOyBqdXN0aWZ5LWNvbnRlbnQ6IGNlbnRlcjsgZ2FwOiB2YXIoLS1sZy1zcGFjZS14cyk7"
            "CiAgICAgICAgICBmb250OiBpbmhlcml0OyBmb250LXdlaWdodDogNjAwOyBsaW5lLWhlaWdodDog"
            "MS4yOyBwYWRkaW5nOiA2cHggMTJweDsgbWluLWhlaWdodDogMjhweDsgY3Vyc29yOiBwb2ludGVy"
            "OwogICAgICAgICAgYm9yZGVyLXJhZGl1czogdmFyKC0tbGctcmFkaXVzLWNvbnRyb2wpOyBib3Jk"
            "ZXI6IDFweCBzb2xpZCB2YXIoLS1sZy1saW5lLTIpOyBiYWNrZ3JvdW5kOiB2YXIoLS1sZy1maWVs"
            "ZCk7IGJhY2tncm91bmQtY2xpcDogcGFkZGluZy1ib3g7CiAgICAgICAgICBjb2xvcjogdmFyKC0t"
            "bGctdGV4dCk7IHRleHQtZGVjb3JhdGlvbjogbm9uZTsgYm94LXNoYWRvdzogaW5zZXQgMCAxcHgg"
            "MCB2YXIoLS1sZy1nbGFzcy1oaWdobGlnaHQpOwogICAgICAgICAgdHJhbnNpdGlvbjogdHJhbnNm"
            "b3JtIHZhcigtLWxnLWR1ci1xdWljaykgdmFyKC0tbGctZWFzZS1vdXQpLCBmaWx0ZXIgdmFyKC0t"
            "bGctZHVyLXF1aWNrKSwgYmFja2dyb3VuZCB2YXIoLS1sZy1kdXItcXVpY2spLAogICAgICAgICAg"
            "ICAgICAgICAgICAgYm9yZGVyLWNvbG9yIHZhcigtLWxnLWR1ci1xdWljayksIGJveC1zaGFkb3cg"
            "dmFyKC0tbGctZHVyLXF1aWNrKTsgfQoubGctYnRuOmhvdmVyIHsgYm9yZGVyLWNvbG9yOiBjb2xv"
            "ci1taXgoaW4gc3JnYiwgdmFyKC0tbGctYWNjZW50KSA1NSUsIHZhcigtLWxnLWxpbmUtMikpOyB9"
            "Ci5sZy1idG46YWN0aXZlIHsgdHJhbnNmb3JtOiBzY2FsZSguOTgpOyB9Ci5sZy1idG46ZGlzYWJs"
            "ZWQsIC5sZy1idG5bYXJpYS1kaXNhYmxlZD0idHJ1ZSJdIHsgb3BhY2l0eTogLjU7IGN1cnNvcjog"
            "bm90LWFsbG93ZWQ7IHRyYW5zZm9ybTogbm9uZTsgfQovKiBMaXQ6IGEgZ3JhZGllbnQgZnJvbSB0"
            "aGUgYWNjZW50ICh0b3dhcmQgdGhlIHRleHQgY29sb3VyLCBzbyBvbi1hY2NlbnQgY29udHJhc3Qg"
            "bmV2ZXIgZHJvcHMgYmVsb3cKICAgdGhlIHNvbGlkIGFjY2VudCdzKSwgYW4gaW5uZXIgdG9wIGhp"
            "Z2hsaWdodCBhbmQgYW4gYWNjZW50IGdsb3cuICovCi5sZy1idG4tcHJpbWFyeSB7IGJvcmRlci1j"
            "b2xvcjogdHJhbnNwYXJlbnQ7IGNvbG9yOiB2YXIoLS1sZy1vbi1hY2NlbnQpOwogICAgICAgICAg"
            "ICAgICAgICBiYWNrZ3JvdW5kOiBsaW5lYXItZ3JhZGllbnQoMTgwZGVnLCBjb2xvci1taXgoaW4g"
            "c3JnYiwgdmFyKC0tbGctYWNjZW50KSB2YXIoLS1sZy1saXQtdG9wKSwgdmFyKC0tbGctdGV4dCkp"
            "LAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBj"
            "b2xvci1taXgoaW4gc3JnYiwgdmFyKC0tbGctYWNjZW50KSB2YXIoLS1sZy1saXQtYm90dG9tKSwg"
            "dmFyKC0tbGctdGV4dCkpKTsKICAgICAgICAgICAgICAgICAgYm94LXNoYWRvdzogaW5zZXQgMCAx"
            "cHggMCByZ2JhKDI1NSwgMjU1LCAyNTUsIC4yOCksCiAgICAgICAgICAgICAgICAgICAgICAgICAg"
            "ICAgIDAgNHB4IDE0cHggLTRweCBjb2xvci1taXgoaW4gc3JnYiwgdmFyKC0tbGctYWNjZW50KSBj"
            "YWxjKHZhcigtLWxnLWdsYXNzLWdsb3cpICogMTcwJSksIHRyYW5zcGFyZW50KTsgfQoubGctYnRu"
            "LXByaW1hcnk6aG92ZXIgeyBmaWx0ZXI6IGJyaWdodG5lc3MoMS4wNyk7IGJvcmRlci1jb2xvcjog"
            "dHJhbnNwYXJlbnQ7IH0KLmxnLWJ0bi1naG9zdCB7IGJhY2tncm91bmQ6IHRyYW5zcGFyZW50OyBi"
            "b3JkZXItY29sb3I6IHRyYW5zcGFyZW50OyBjb2xvcjogdmFyKC0tbGctYWNjZW50KTsgYm94LXNo"
            "YWRvdzogbm9uZTsgfQoubGctYnRuLWRhbmdlciB7IGJhY2tncm91bmQ6IGNvbG9yLW1peChpbiBz"
            "cmdiLCB2YXIoLS1sZy1iYWQpIDE0JSwgdHJhbnNwYXJlbnQpOyBib3JkZXItY29sb3I6IHRyYW5z"
            "cGFyZW50OyBjb2xvcjogdmFyKC0tbGctYmFkLXRleHQpOwogICAgICAgICAgICAgICAgIGJveC1z"
            "aGFkb3c6IGluc2V0IDAgMCAwIDFweCBjb2xvci1taXgoaW4gc3JnYiwgdmFyKC0tbGctYmFkKSAy"
            "NiUsIHRyYW5zcGFyZW50KTsgfQoubGctYnRuLWljb24geyBwYWRkaW5nOiA1cHg7IG1pbi13aWR0"
            "aDogMjhweDsgfQoKLmxnLWlucHV0IHsgZm9udDogaW5oZXJpdDsgY29sb3I6IHZhcigtLWxnLXRl"
            "eHQpOyBiYWNrZ3JvdW5kOiB2YXIoLS1sZy1maWVsZCk7IGJhY2tncm91bmQtY2xpcDogcGFkZGlu"
            "Zy1ib3g7IGJvcmRlcjogMXB4IHNvbGlkIHZhcigtLWxnLWxpbmUtMik7CiAgICAgICAgICAgIGJv"
            "cmRlci1yYWRpdXM6IHZhcigtLWxnLXJhZGl1cy1jb250cm9sKTsgcGFkZGluZzogNXB4IDlweDsg"
            "bWluLWhlaWdodDogMjhweDsgd2lkdGg6IDEwMCU7IG1heC13aWR0aDogMTAwJTsKICAgICAgICAg"
            "ICAgYm94LXNoYWRvdzogaW5zZXQgMCAxcHggMnB4IHJnYmEoMCwgMCwgMCwgLjEwKTsKICAgICAg"
            "ICAgICAgdHJhbnNpdGlvbjogYm9yZGVyLWNvbG9yIHZhcigtLWxnLWR1ci1xdWljayksIGJveC1z"
            "aGFkb3cgdmFyKC0tbGctZHVyLXF1aWNrKTsgfQoubGctaW5wdXQ6OnBsYWNlaG9sZGVyIHsgY29s"
            "b3I6IHZhcigtLWxnLW11dGVkKTsgb3BhY2l0eTogMTsgfQoubGctaW5wdXQ6Zm9jdXMgeyBvdXRs"
            "aW5lOiBub25lOyBib3JkZXItY29sb3I6IHZhcigtLWxnLWFjY2VudCk7IGJveC1zaGFkb3c6IDAg"
            "MCAwIDNweCBjb2xvci1taXgoaW4gc3JnYiwgdmFyKC0tbGctYWNjZW50KSAyNSUsIHRyYW5zcGFy"
            "ZW50KTsgfQp0ZXh0YXJlYS5sZy1pbnB1dCB7IG1pbi1oZWlnaHQ6IDcycHg7IHJlc2l6ZTogdmVy"
            "dGljYWw7IH0KLmxnLWZpZWxkIHsgZGlzcGxheTogZ3JpZDsgZ2FwOiB2YXIoLS1sZy1zcGFjZS14"
            "cyk7IH0KLmxnLWZpZWxkID4gbGFiZWwgeyBmb250LXdlaWdodDogNTAwOyB9CgoubGctdGFicyB7"
            "IGRpc3BsYXk6IGlubGluZS1mbGV4OyBnYXA6IDJweDsgcGFkZGluZzogM3B4OyBiYWNrZ3JvdW5k"
            "OiB2YXIoLS1sZy1maWVsZCk7IGJhY2tncm91bmQtY2xpcDogcGFkZGluZy1ib3g7IGJvcmRlcjog"
            "MXB4IHNvbGlkIHZhcigtLWxnLWxpbmUpOwogICAgICAgICAgIGJvcmRlci1yYWRpdXM6IHZhcigt"
            "LWxnLXJhZGl1cy1jb250cm9sKTsgbWF4LXdpZHRoOiAxMDAlOyBvdmVyZmxvdy14OiBhdXRvOyBi"
            "b3gtc2hhZG93OiBpbnNldCAwIDFweCAycHggcmdiYSgwLCAwLCAwLCAuMTApOyB9Ci5sZy10YWIg"
            "eyBmb250OiBpbmhlcml0OyBib3JkZXI6IDA7IGJhY2tncm91bmQ6IHRyYW5zcGFyZW50OyBjb2xv"
            "cjogdmFyKC0tbGctbXV0ZWQpOyBwYWRkaW5nOiA0cHggMTFweDsgYm9yZGVyLXJhZGl1czogdmFy"
            "KC0tbGctcmFkaXVzLXNtYWxsKTsgY3Vyc29yOiBwb2ludGVyOwogICAgICAgICAgd2hpdGUtc3Bh"
            "Y2U6IG5vd3JhcDsgdHJhbnNpdGlvbjogYmFja2dyb3VuZCB2YXIoLS1sZy1kdXItcXVpY2spLCBj"
            "b2xvciB2YXIoLS1sZy1kdXItcXVpY2spOyB9Ci5sZy10YWI6aG92ZXIgeyBjb2xvcjogdmFyKC0t"
            "bGctdGV4dCk7IH0KLmxnLXRhYlthcmlhLXNlbGVjdGVkPSJ0cnVlIl0geyBiYWNrZ3JvdW5kOiBs"
            "aW5lYXItZ3JhZGllbnQoMTgwZGVnLCB2YXIoLS1sZy1nbGFzcy1maWxsLXRvcCksIHZhcigtLWxn"
            "LWdsYXNzLWZpbGwtYm90dG9tKSksIHZhcigtLWxnLWdsYXNzLXN0cm9uZyk7CiAgICAgICAgICAg"
            "ICAgICAgICAgICAgICAgICAgICAgIGNvbG9yOiB2YXIoLS1sZy10ZXh0KTsKICAgICAgICAgICAg"
            "ICAgICAgICAgICAgICAgICAgICAgYm94LXNoYWRvdzogaW5zZXQgMCAxcHggMCB2YXIoLS1sZy1n"
            "bGFzcy1oaWdobGlnaHQpLCAwIDAgMCAxcHggdmFyKC0tbGctZ2xhc3MtZWRnZSksIDAgMXB4IDNw"
            "eCByZ2JhKDAsIDAsIDAsIC4xNSk7IH0KCi5sZy10b2dnbGUgeyBhcHBlYXJhbmNlOiBub25lOyAt"
            "d2Via2l0LWFwcGVhcmFuY2U6IG5vbmU7IHdpZHRoOiAzNHB4OyBoZWlnaHQ6IDIwcHg7IGJvcmRl"
            "ci1yYWRpdXM6IDk5OXB4OyBtYXJnaW46IDA7IGN1cnNvcjogcG9pbnRlcjsKICAgICAgICAgICAg"
            "IGJhY2tncm91bmQ6IHZhcigtLWxnLWxpbmUtMik7IHBvc2l0aW9uOiByZWxhdGl2ZTsgZmxleDog"
            "bm9uZTsgYm94LXNoYWRvdzogaW5zZXQgMCAxcHggMnB4IHJnYmEoMCwgMCwgMCwgLjE4KTsKICAg"
            "ICAgICAgICAgIHRyYW5zaXRpb246IGJhY2tncm91bmQgdmFyKC0tbGctZHVyLXF1aWNrKSB2YXIo"
            "LS1sZy1lYXNlLW91dCk7IH0KLmxnLXRvZ2dsZTo6YWZ0ZXIgeyBjb250ZW50OiAiIjsgcG9zaXRp"
            "b246IGFic29sdXRlOyBsZWZ0OiAzcHg7IHRvcDogM3B4OyB3aWR0aDogMTRweDsgaGVpZ2h0OiAx"
            "NHB4OyBib3JkZXItcmFkaXVzOiA1MCU7IGJhY2tncm91bmQ6ICNmZmY7CiAgICAgICAgICAgICAg"
            "ICAgICAgYm94LXNoYWRvdzogMCAxcHggMnB4IHJnYmEoMCwgMCwgMCwgLjMpOyB0cmFuc2l0aW9u"
            "OiB0cmFuc2Zvcm0gdmFyKC0tbGctZHVyLXF1aWNrKSB2YXIoLS1sZy1lYXNlLW91dCk7IH0KLmxn"
            "LXRvZ2dsZTpjaGVja2VkIHsgYmFja2dyb3VuZDogbGluZWFyLWdyYWRpZW50KDE4MGRlZywgY29s"
            "b3ItbWl4KGluIHNyZ2IsIHZhcigtLWxnLWFjY2VudCkgdmFyKC0tbGctbGl0LXRvcCksIHZhcigt"
            "LWxnLXRleHQpKSwKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg"
            "ICAgICAgY29sb3ItbWl4KGluIHNyZ2IsIHZhcigtLWxnLWFjY2VudCkgdmFyKC0tbGctbGl0LWJv"
            "dHRvbSksIHZhcigtLWxnLXRleHQpKSk7CiAgICAgICAgICAgICAgICAgICAgICBib3gtc2hhZG93"
            "OiBpbnNldCAwIDFweCAwIHJnYmEoMjU1LCAyNTUsIDI1NSwgLjIyKSwgMCAwIDEwcHggLTJweCBj"
            "b2xvci1taXgoaW4gc3JnYiwgdmFyKC0tbGctYWNjZW50KSBjYWxjKHZhcigtLWxnLWdsYXNzLWds"
            "b3cpICogMTQwJSksIHRyYW5zcGFyZW50KTsgfQoubGctdG9nZ2xlOmNoZWNrZWQ6OmFmdGVyIHsg"
            "dHJhbnNmb3JtOiB0cmFuc2xhdGVYKDE0cHgpOyB9CgovKiAtLS0tIGZvcm1zOiBjaGVja2JveCwg"
            "cmFkaW8sIHNlbGVjdCwgc2VnbWVudGVkLCBzbGlkZXIsIHNlYXJjaCwgc3RlcHBlciAtLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0gKi8KLmxnLWNoZWNrIHsgYXBwZWFyYW5jZTogbm9uZTsg"
            "LXdlYmtpdC1hcHBlYXJhbmNlOiBub25lOyBwb3NpdGlvbjogcmVsYXRpdmU7IGZsZXg6IG5vbmU7"
            "IHdpZHRoOiAxNnB4OyBoZWlnaHQ6IDE2cHg7IG1hcmdpbjogMDsgY3Vyc29yOiBwb2ludGVyOwog"
            "ICAgICAgICAgICBib3JkZXItcmFkaXVzOiB2YXIoLS1sZy1yYWRpdXMtc21hbGwpOyBib3JkZXI6"
            "IDFweCBzb2xpZCB2YXIoLS1sZy1saW5lLTIpOyBiYWNrZ3JvdW5kOiB2YXIoLS1sZy1maWVsZCk7"
            "IGJhY2tncm91bmQtY2xpcDogcGFkZGluZy1ib3g7CiAgICAgICAgICAgIGJveC1zaGFkb3c6IGlu"
            "c2V0IDAgMXB4IDAgdmFyKC0tbGctZ2xhc3MtaGlnaGxpZ2h0KTsgdmVydGljYWwtYWxpZ246IG1p"
            "ZGRsZTsKICAgICAgICAgICAgdHJhbnNpdGlvbjogYmFja2dyb3VuZCB2YXIoLS1sZy1kdXItcXVp"
            "Y2spIHZhcigtLWxnLWVhc2Utb3V0KSwgYm9yZGVyLWNvbG9yIHZhcigtLWxnLWR1ci1xdWljayks"
            "IGJveC1zaGFkb3cgdmFyKC0tbGctZHVyLXF1aWNrKTsgfQoubGctY2hlY2tbdHlwZT0icmFkaW8i"
            "XSB7IGJvcmRlci1yYWRpdXM6IDUwJTsgfQoubGctY2hlY2s6aG92ZXIgeyBib3JkZXItY29sb3I6"
            "IGNvbG9yLW1peChpbiBzcmdiLCB2YXIoLS1sZy1hY2NlbnQpIDU1JSwgdmFyKC0tbGctbGluZS0y"
            "KSk7IH0KLmxnLWNoZWNrOmNoZWNrZWQsIC5sZy1jaGVjazppbmRldGVybWluYXRlIHsgYm9yZGVy"
            "LWNvbG9yOiB0cmFuc3BhcmVudDsKICAgIGJhY2tncm91bmQ6IGxpbmVhci1ncmFkaWVudCgxODBk"
            "ZWcsIGNvbG9yLW1peChpbiBzcmdiLCB2YXIoLS1sZy1hY2NlbnQpIHZhcigtLWxnLWxpdC10b3Ap"
            "LCB2YXIoLS1sZy10ZXh0KSksCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg"
            "ICBjb2xvci1taXgoaW4gc3JnYiwgdmFyKC0tbGctYWNjZW50KSB2YXIoLS1sZy1saXQtYm90dG9t"
            "KSwgdmFyKC0tbGctdGV4dCkpKTsKICAgIGJveC1zaGFkb3c6IGluc2V0IDAgMXB4IDAgcmdiYSgy"
            "NTUsIDI1NSwgMjU1LCAuMjUpLCAwIDAgOHB4IC0ycHggY29sb3ItbWl4KGluIHNyZ2IsIHZhcigt"
            "LWxnLWFjY2VudCkgY2FsYyh2YXIoLS1sZy1nbGFzcy1nbG93KSAqIDE0MCUpLCB0cmFuc3BhcmVu"
            "dCk7IH0KLmxnLWNoZWNrOjphZnRlciB7IGNvbnRlbnQ6ICIiOyBwb3NpdGlvbjogYWJzb2x1dGU7"
            "IGRpc3BsYXk6IG5vbmU7IH0KLmxnLWNoZWNrW3R5cGU9ImNoZWNrYm94Il06OmFmdGVyIHsgbGVm"
            "dDogNC41cHg7IHRvcDogMS41cHg7IHdpZHRoOiA0cHg7IGhlaWdodDogOHB4OyBib3JkZXI6IHNv"
            "bGlkIHZhcigtLWxnLW9uLWFjY2VudCk7IGJvcmRlci13aWR0aDogMCAycHggMnB4IDA7IHRyYW5z"
            "Zm9ybTogcm90YXRlKDQ1ZGVnKTsgfQoubGctY2hlY2tbdHlwZT0iY2hlY2tib3giXTppbmRldGVy"
            "bWluYXRlOjphZnRlciB7IGxlZnQ6IDNweDsgdG9wOiA2cHg7IHdpZHRoOiA4cHg7IGhlaWdodDog"
            "MDsgYm9yZGVyLXdpZHRoOiAycHggMCAwIDA7IHRyYW5zZm9ybTogbm9uZTsgfQoubGctY2hlY2tb"
            "dHlwZT0icmFkaW8iXTo6YWZ0ZXIgeyBsZWZ0OiA0cHg7IHRvcDogNHB4OyB3aWR0aDogNnB4OyBo"
            "ZWlnaHQ6IDZweDsgYm9yZGVyLXJhZGl1czogNTAlOyBiYWNrZ3JvdW5kOiB2YXIoLS1sZy1vbi1h"
            "Y2NlbnQpOyB9Ci5sZy1jaGVjazpjaGVja2VkOjphZnRlciwgLmxnLWNoZWNrOmluZGV0ZXJtaW5h"
            "dGU6OmFmdGVyIHsgZGlzcGxheTogYmxvY2s7IH0KLmxnLWNoZWNrOmRpc2FibGVkLCAubGctc2Vs"
            "ZWN0OmRpc2FibGVkLCAubGctc2xpZGVyOmRpc2FibGVkIHsgb3BhY2l0eTogLjU7IGN1cnNvcjog"
            "bm90LWFsbG93ZWQ7IH0KLmxnLWNoZWNrOnVzZXItaW52YWxpZCB7IGJvcmRlci1jb2xvcjogdmFy"
            "KC0tbGctYmFkKTsgYm94LXNoYWRvdzogMCAwIDAgM3B4IGNvbG9yLW1peChpbiBzcmdiLCB2YXIo"
            "LS1sZy1iYWQpIDIyJSwgdHJhbnNwYXJlbnQpOyB9CgovKiBUaGUgY2hldnJvbiBpcyB0d28gZ3Jh"
            "ZGllbnRzLCBzbyB0aGVyZSBpcyBubyBpbWFnZSB0byBsb2FkLiAqLwoubGctc2VsZWN0IHsgYXBw"
            "ZWFyYW5jZTogbm9uZTsgLXdlYmtpdC1hcHBlYXJhbmNlOiBub25lOyBmb250OiBpbmhlcml0OyBj"
            "b2xvcjogdmFyKC0tbGctdGV4dCk7IGN1cnNvcjogcG9pbnRlcjsgd2lkdGg6IDEwMCU7IG1heC13"
            "aWR0aDogMTAwJTsgbWluLWhlaWdodDogMjhweDsKICAgICAgICAgICAgIHBhZGRpbmc6IDVweCAy"
            "OHB4IDVweCA5cHg7IGJvcmRlcjogMXB4IHNvbGlkIHZhcigtLWxnLWxpbmUtMik7IGJvcmRlci1y"
            "YWRpdXM6IHZhcigtLWxnLXJhZGl1cy1jb250cm9sKTsKICAgICAgICAgICAgIGJhY2tncm91bmQt"
            "Y29sb3I6IHZhcigtLWxnLWZpZWxkKTsgYmFja2dyb3VuZC1jbGlwOiBwYWRkaW5nLWJveDsKICAg"
            "ICAgICAgICAgIGJhY2tncm91bmQtaW1hZ2U6IGxpbmVhci1ncmFkaWVudCg0NWRlZywgdHJhbnNw"
            "YXJlbnQgNTAlLCB2YXIoLS1sZy1tdXRlZCkgNTAlKSwgbGluZWFyLWdyYWRpZW50KDEzNWRlZywg"
            "dmFyKC0tbGctbXV0ZWQpIDUwJSwgdHJhbnNwYXJlbnQgNTAlKTsKICAgICAgICAgICAgIGJhY2tn"
            "cm91bmQtcG9zaXRpb246IGNhbGMoMTAwJSAtIDE1cHgpIDUwJSwgY2FsYygxMDAlIC0gMTBweCkg"
            "NTAlOyBiYWNrZ3JvdW5kLXNpemU6IDVweCA1cHg7IGJhY2tncm91bmQtcmVwZWF0OiBuby1yZXBl"
            "YXQ7CiAgICAgICAgICAgICBib3gtc2hhZG93OiBpbnNldCAwIDFweCAycHggcmdiYSgwLCAwLCAw"
            "LCAuMTApOyB0cmFuc2l0aW9uOiBib3JkZXItY29sb3IgdmFyKC0tbGctZHVyLXF1aWNrKSwgYm94"
            "LXNoYWRvdyB2YXIoLS1sZy1kdXItcXVpY2spOyB9Ci5sZy1zZWxlY3Q6aG92ZXIgeyBib3JkZXIt"
            "Y29sb3I6IGNvbG9yLW1peChpbiBzcmdiLCB2YXIoLS1sZy1hY2NlbnQpIDU1JSwgdmFyKC0tbGct"
            "bGluZS0yKSk7IH0KLmxnLXNlbGVjdDpmb2N1cyB7IG91dGxpbmU6IG5vbmU7IGJvcmRlci1jb2xv"
            "cjogdmFyKC0tbGctYWNjZW50KTsgYm94LXNoYWRvdzogMCAwIDAgM3B4IGNvbG9yLW1peChpbiBz"
            "cmdiLCB2YXIoLS1sZy1hY2NlbnQpIDI1JSwgdHJhbnNwYXJlbnQpOyB9Ci5sZy1zZWxlY3Q6dXNl"
            "ci1pbnZhbGlkLCAubGctaW5wdXQ6dXNlci1pbnZhbGlkLCAubGctc3RlcHBlcjpoYXMoaW5wdXQ6"
            "dXNlci1pbnZhbGlkKSwgLmxnLXNlYXJjaDpoYXMoaW5wdXQ6dXNlci1pbnZhbGlkKSB7IGJvcmRl"
            "ci1jb2xvcjogdmFyKC0tbGctYmFkKTsgfQoubGctc2VsZWN0OnVzZXItaW52YWxpZDpmb2N1cywg"
            "LmxnLWlucHV0OnVzZXItaW52YWxpZDpmb2N1cyB7IGJveC1zaGFkb3c6IDAgMCAwIDNweCBjb2xv"
            "ci1taXgoaW4gc3JnYiwgdmFyKC0tbGctYmFkKSAyNSUsIHRyYW5zcGFyZW50KTsgfQovKiBhcmlh"
            "LWludmFsaWQ9InRydWUiIGxvb2tzIHRoZSBzYW1lLCBmb3IgZXJyb3JzIHRoZSBhcHAgZmluZHMg"
            "aXRzZWxmIChzZXJ2ZXIgc2lkZSwgY3Jvc3MtZmllbGQpLiAqLwoubGctc2VsZWN0W2FyaWEtaW52"
            "YWxpZD0idHJ1ZSJdLCAubGctaW5wdXRbYXJpYS1pbnZhbGlkPSJ0cnVlIl0sIC5sZy1zZWFyY2gg"
            "PiBpbnB1dFthcmlhLWludmFsaWQ9InRydWUiXSwgLmxnLXN0ZXBwZXI6aGFzKGlucHV0W2FyaWEt"
            "aW52YWxpZD0idHJ1ZSJdKSB7IGJvcmRlci1jb2xvcjogdmFyKC0tbGctYmFkKTsgfQoubGctY2hl"
            "Y2tbYXJpYS1pbnZhbGlkPSJ0cnVlIl0geyBib3JkZXItY29sb3I6IHZhcigtLWxnLWJhZCk7IGJv"
            "eC1zaGFkb3c6IDAgMCAwIDNweCBjb2xvci1taXgoaW4gc3JnYiwgdmFyKC0tbGctYmFkKSAyMiUs"
            "IHRyYW5zcGFyZW50KTsgfQoubGctc2VsZWN0IG9wdGlvbiB7IGJhY2tncm91bmQ6IHZhcigtLWxn"
            "LWVsZXZhdGVkKTsgY29sb3I6IHZhcigtLWxnLXRleHQpOyB9CgoubGctc2VnbWVudGVkIHsgZGlz"
            "cGxheTogaW5saW5lLWZsZXg7IGdhcDogMnB4OyBwYWRkaW5nOiAzcHg7IG1heC13aWR0aDogMTAw"
            "JTsgb3ZlcmZsb3cteDogYXV0bzsgYmFja2dyb3VuZDogdmFyKC0tbGctZmllbGQpOyBiYWNrZ3Jv"
            "dW5kLWNsaXA6IHBhZGRpbmctYm94OwogICAgICAgICAgICAgICAgYm9yZGVyOiAxcHggc29saWQg"
            "dmFyKC0tbGctbGluZSk7IGJvcmRlci1yYWRpdXM6IHZhcigtLWxnLXJhZGl1cy1jb250cm9sKTsg"
            "Ym94LXNoYWRvdzogaW5zZXQgMCAxcHggMnB4IHJnYmEoMCwgMCwgMCwgLjEwKTsgfQoubGctc2Vn"
            "bWVudGVkIGlucHV0IHsgcG9zaXRpb246IGFic29sdXRlOyB3aWR0aDogMXB4OyBoZWlnaHQ6IDFw"
            "eDsgbWFyZ2luOiAwOyBvdmVyZmxvdzogaGlkZGVuOyBjbGlwLXBhdGg6IGluc2V0KDUwJSk7IHBv"
            "aW50ZXItZXZlbnRzOiBub25lOyB9Ci5sZy1zZWdtZW50ZWQgbGFiZWwgeyBwb3NpdGlvbjogcmVs"
            "YXRpdmU7IHBhZGRpbmc6IDRweCAxMXB4OyBib3JkZXItcmFkaXVzOiB2YXIoLS1sZy1yYWRpdXMt"
            "c21hbGwpOyBjb2xvcjogdmFyKC0tbGctbXV0ZWQpOyBjdXJzb3I6IHBvaW50ZXI7IHdoaXRlLXNw"
            "YWNlOiBub3dyYXA7CiAgICAgICAgICAgICAgICAgICAgICB0cmFuc2l0aW9uOiBiYWNrZ3JvdW5k"
            "IHZhcigtLWxnLWR1ci1xdWljayksIGNvbG9yIHZhcigtLWxnLWR1ci1xdWljayk7IH0KLmxnLXNl"
            "Z21lbnRlZCBsYWJlbDpob3ZlciB7IGNvbG9yOiB2YXIoLS1sZy10ZXh0KTsgfQoubGctc2VnbWVu"
            "dGVkIGlucHV0OmNoZWNrZWQgKyBsYWJlbCB7IGJhY2tncm91bmQ6IGxpbmVhci1ncmFkaWVudCgx"
            "ODBkZWcsIHZhcigtLWxnLWdsYXNzLWZpbGwtdG9wKSwgdmFyKC0tbGctZ2xhc3MtZmlsbC1ib3R0"
            "b20pKSwgdmFyKC0tbGctZ2xhc3Mtc3Ryb25nKTsgY29sb3I6IHZhcigtLWxnLXRleHQpOwogICAg"
            "ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGJveC1zaGFkb3c6IGluc2V0IDAgMXB4"
            "IDAgdmFyKC0tbGctZ2xhc3MtaGlnaGxpZ2h0KSwgMCAwIDAgMXB4IHZhcigtLWxnLWdsYXNzLWVk"
            "Z2UpLCAwIDFweCAzcHggcmdiYSgwLCAwLCAwLCAuMTUpOyB9Ci5sZy1zZWdtZW50ZWQgaW5wdXQ6"
            "Zm9jdXMtdmlzaWJsZSArIGxhYmVsIHsgb3V0bGluZTogMnB4IHNvbGlkIHZhcigtLWxnLWFjY2Vu"
            "dCk7IG91dGxpbmUtb2Zmc2V0OiAycHg7IH0KLmxnLXNlZ21lbnRlZCBpbnB1dDpkaXNhYmxlZCAr"
            "IGxhYmVsIHsgb3BhY2l0eTogLjU7IGN1cnNvcjogbm90LWFsbG93ZWQ7IH0KCi8qIC0tbGctZmls"
            "bCAodGhlIGZpbGxlZCBzaGFyZSBvZiB0aGUgdHJhY2spIGlzIGtlcHQgdXAgdG8gZGF0ZSBieSBs"
            "YWRhLWdsYXNzLmpzOyAwJSB1bnRpbCBpdCBydW5zLiAqLwoubGctc2xpZGVyIHsgYXBwZWFyYW5j"
            "ZTogbm9uZTsgLXdlYmtpdC1hcHBlYXJhbmNlOiBub25lOyB3aWR0aDogMTAwJTsgaGVpZ2h0OiAy"
            "MHB4OyBtYXJnaW46IDA7IGJhY2tncm91bmQ6IHRyYW5zcGFyZW50OyBjdXJzb3I6IHBvaW50ZXI7"
            "IC0tbGctZmlsbDogMCU7IH0KLmxnLXNsaWRlcjpmb2N1cyB7IG91dGxpbmU6IG5vbmU7IH0KLmxn"
            "LXNsaWRlcjo6LXdlYmtpdC1zbGlkZXItcnVubmFibGUtdHJhY2sgeyBoZWlnaHQ6IDZweDsgYm9y"
            "ZGVyLXJhZGl1czogOTk5cHg7IGJvcmRlcjogMXB4IHNvbGlkIHZhcigtLWxnLWxpbmUpOwogICAg"
            "YmFja2dyb3VuZDogbGluZWFyLWdyYWRpZW50KDkwZGVnLCB2YXIoLS1sZy1hY2NlbnQpIHZhcigt"
            "LWxnLWZpbGwpLCB0cmFuc3BhcmVudCB2YXIoLS1sZy1maWxsKSksIHZhcigtLWxnLWZpZWxkKTsg"
            "Ym94LXNoYWRvdzogaW5zZXQgMCAxcHggMnB4IHJnYmEoMCwgMCwgMCwgLjEyKTsgfQoubGctc2xp"
            "ZGVyOjotbW96LXJhbmdlLXRyYWNrIHsgaGVpZ2h0OiA2cHg7IGJvcmRlci1yYWRpdXM6IDk5OXB4"
            "OyBib3JkZXI6IDFweCBzb2xpZCB2YXIoLS1sZy1saW5lKTsgYmFja2dyb3VuZDogdmFyKC0tbGct"
            "ZmllbGQpOyB9Ci5sZy1zbGlkZXI6Oi1tb3otcmFuZ2UtcHJvZ3Jlc3MgeyBoZWlnaHQ6IDZweDsg"
            "Ym9yZGVyLXJhZGl1czogOTk5cHg7IGJhY2tncm91bmQ6IHZhcigtLWxnLWFjY2VudCk7IH0KLmxn"
            "LXNsaWRlcjo6LXdlYmtpdC1zbGlkZXItdGh1bWIgeyAtd2Via2l0LWFwcGVhcmFuY2U6IG5vbmU7"
            "IGFwcGVhcmFuY2U6IG5vbmU7IHdpZHRoOiAxNnB4OyBoZWlnaHQ6IDE2cHg7IG1hcmdpbi10b3A6"
            "IC02cHg7IGJvcmRlci1yYWRpdXM6IDUwJTsgYm9yZGVyOiAxcHggc29saWQgdmFyKC0tbGctZ2xh"
            "c3MtZWRnZSk7CiAgICBiYWNrZ3JvdW5kOiBsaW5lYXItZ3JhZGllbnQoMTgwZGVnLCAjZmZmLCAj"
            "RTNFNkVBKTsgYm94LXNoYWRvdzogaW5zZXQgMCAxcHggMCAjZmZmLCAwIDFweCAzcHggcmdiYSgw"
            "LCAwLCAwLCAuMzUpOyB0cmFuc2l0aW9uOiB0cmFuc2Zvcm0gdmFyKC0tbGctZHVyLXF1aWNrKSB2"
            "YXIoLS1sZy1lYXNlLW91dCk7IH0KLmxnLXNsaWRlcjo6LW1vei1yYW5nZS10aHVtYiB7IHdpZHRo"
            "OiAxNHB4OyBoZWlnaHQ6IDE0cHg7IGJvcmRlci1yYWRpdXM6IDUwJTsgYm9yZGVyOiAxcHggc29s"
            "aWQgdmFyKC0tbGctZ2xhc3MtZWRnZSk7IGJhY2tncm91bmQ6ICNGMkY0RjY7IGJveC1zaGFkb3c6"
            "IDAgMXB4IDNweCByZ2JhKDAsIDAsIDAsIC4zNSk7IH0KLmxnLXNsaWRlcjpob3Zlcjo6LXdlYmtp"
            "dC1zbGlkZXItdGh1bWIgeyB0cmFuc2Zvcm06IHNjYWxlKDEuMDgpOyB9Ci5sZy1zbGlkZXI6Zm9j"
            "dXMtdmlzaWJsZTo6LXdlYmtpdC1zbGlkZXItdGh1bWIgeyBvdXRsaW5lOiAycHggc29saWQgdmFy"
            "KC0tbGctYWNjZW50KTsgb3V0bGluZS1vZmZzZXQ6IDJweDsgfQoubGctc2xpZGVyOmZvY3VzLXZp"
            "c2libGU6Oi1tb3otcmFuZ2UtdGh1bWIgeyBvdXRsaW5lOiAycHggc29saWQgdmFyKC0tbGctYWNj"
            "ZW50KTsgb3V0bGluZS1vZmZzZXQ6IDJweDsgfQoKLmxnLXNlYXJjaCB7IHBvc2l0aW9uOiByZWxh"
            "dGl2ZTsgZGlzcGxheTogYmxvY2s7IHdpZHRoOiAxMDAlOyBtYXgtd2lkdGg6IDEwMCU7IH0KLmxn"
            "LXNlYXJjaCA+IC5sZy1pY29uIHsgcG9zaXRpb246IGFic29sdXRlOyBsZWZ0OiA4cHg7IHRvcDog"
            "NTAlOyB0cmFuc2Zvcm06IHRyYW5zbGF0ZVkoLTUwJSk7IGNvbG9yOiB2YXIoLS1sZy1tdXRlZCk7"
            "IHBvaW50ZXItZXZlbnRzOiBub25lOyB9Ci5sZy1zZWFyY2ggPiAubGcta2JkIHsgcG9zaXRpb246"
            "IGFic29sdXRlOyByaWdodDogN3B4OyB0b3A6IDUwJTsgdHJhbnNmb3JtOiB0cmFuc2xhdGVZKC01"
            "MCUpOyBwb2ludGVyLWV2ZW50czogbm9uZTsgfQoubGctc2VhcmNoID4gaW5wdXQgeyBmb250OiBp"
            "bmhlcml0OyBjb2xvcjogdmFyKC0tbGctdGV4dCk7IHdpZHRoOiAxMDAlOyBtaW4taGVpZ2h0OiAy"
            "OHB4OyBwYWRkaW5nOiA1cHggMzRweCA1cHggMjhweDsgYmFja2dyb3VuZDogdmFyKC0tbGctZmll"
            "bGQpOyBiYWNrZ3JvdW5kLWNsaXA6IHBhZGRpbmctYm94OwogICAgICAgICAgICAgICAgICAgICBi"
            "b3JkZXI6IDFweCBzb2xpZCB2YXIoLS1sZy1saW5lLTIpOyBib3JkZXItcmFkaXVzOiB2YXIoLS1s"
            "Zy1yYWRpdXMtY29udHJvbCk7IGJveC1zaGFkb3c6IGluc2V0IDAgMXB4IDJweCByZ2JhKDAsIDAs"
            "IDAsIC4xMCk7CiAgICAgICAgICAgICAgICAgICAgIGFwcGVhcmFuY2U6IG5vbmU7IC13ZWJraXQt"
            "YXBwZWFyYW5jZTogbm9uZTsgdHJhbnNpdGlvbjogYm9yZGVyLWNvbG9yIHZhcigtLWxnLWR1ci1x"
            "dWljayksIGJveC1zaGFkb3cgdmFyKC0tbGctZHVyLXF1aWNrKTsgfQoubGctc2VhcmNoID4gaW5w"
            "dXQ6OnBsYWNlaG9sZGVyIHsgY29sb3I6IHZhcigtLWxnLW11dGVkKTsgb3BhY2l0eTogMTsgfQou"
            "bGctc2VhcmNoID4gaW5wdXQ6Zm9jdXMgeyBvdXRsaW5lOiBub25lOyBib3JkZXItY29sb3I6IHZh"
            "cigtLWxnLWFjY2VudCk7IGJveC1zaGFkb3c6IDAgMCAwIDNweCBjb2xvci1taXgoaW4gc3JnYiwg"
            "dmFyKC0tbGctYWNjZW50KSAyNSUsIHRyYW5zcGFyZW50KTsgfQoubGctc2VhcmNoID4gaW5wdXQ6"
            "ZGlzYWJsZWQgeyBvcGFjaXR5OiAuNTsgY3Vyc29yOiBub3QtYWxsb3dlZDsgfQoubGctc2VhcmNo"
            "ID4gaW5wdXQ6dXNlci1pbnZhbGlkIHsgYm9yZGVyLWNvbG9yOiB2YXIoLS1sZy1iYWQpOyB9Ci5s"
            "Zy1zZWFyY2ggPiBpbnB1dDo6LXdlYmtpdC1zZWFyY2gtY2FuY2VsLWJ1dHRvbiB7IC13ZWJraXQt"
            "YXBwZWFyYW5jZTogbm9uZTsgYXBwZWFyYW5jZTogbm9uZTsgd2lkdGg6IDEycHg7IGhlaWdodDog"
            "MTJweDsgY3Vyc29yOiBwb2ludGVyOwogICAgYmFja2dyb3VuZDogbGluZWFyLWdyYWRpZW50KDQ1"
            "ZGVnLCB0cmFuc3BhcmVudCA0NSUsIHZhcigtLWxnLW11dGVkKSA0NSUgNTUlLCB0cmFuc3BhcmVu"
            "dCA1NSUpLCBsaW5lYXItZ3JhZGllbnQoMTM1ZGVnLCB0cmFuc3BhcmVudCA0NSUsIHZhcigtLWxn"
            "LW11dGVkKSA0NSUgNTUlLCB0cmFuc3BhcmVudCA1NSUpOyB9CgoubGctc3RlcHBlciB7IGRpc3Bs"
            "YXk6IGlubGluZS1mbGV4OyBhbGlnbi1pdGVtczogc3RyZXRjaDsgbWF4LXdpZHRoOiAxMDAlOyBi"
            "b3JkZXI6IDFweCBzb2xpZCB2YXIoLS1sZy1saW5lLTIpOyBib3JkZXItcmFkaXVzOiB2YXIoLS1s"
            "Zy1yYWRpdXMtY29udHJvbCk7IG92ZXJmbG93OiBoaWRkZW47CiAgICAgICAgICAgICAgYmFja2dy"
            "b3VuZDogdmFyKC0tbGctZmllbGQpOyBiYWNrZ3JvdW5kLWNsaXA6IHBhZGRpbmctYm94OyBib3gt"
            "c2hhZG93OiBpbnNldCAwIDFweCAycHggcmdiYSgwLCAwLCAwLCAuMTApOwogICAgICAgICAgICAg"
            "IHRyYW5zaXRpb246IGJvcmRlci1jb2xvciB2YXIoLS1sZy1kdXItcXVpY2spLCBib3gtc2hhZG93"
            "IHZhcigtLWxnLWR1ci1xdWljayk7IH0KLmxnLXN0ZXBwZXI6Zm9jdXMtd2l0aGluIHsgYm9yZGVy"
            "LWNvbG9yOiB2YXIoLS1sZy1hY2NlbnQpOyBib3gtc2hhZG93OiAwIDAgMCAzcHggY29sb3ItbWl4"
            "KGluIHNyZ2IsIHZhcigtLWxnLWFjY2VudCkgMjUlLCB0cmFuc3BhcmVudCk7IH0KLmxnLXN0ZXBw"
            "ZXIgPiBidXR0b24geyBmb250OiBpbmhlcml0OyBmb250LXdlaWdodDogNjAwOyBtaW4td2lkdGg6"
            "IDI4cHg7IGJvcmRlcjogMDsgYmFja2dyb3VuZDogdHJhbnNwYXJlbnQ7IGNvbG9yOiB2YXIoLS1s"
            "Zy1tdXRlZCk7IGN1cnNvcjogcG9pbnRlcjsKICAgICAgICAgICAgICAgICAgICAgICB0cmFuc2l0"
            "aW9uOiBiYWNrZ3JvdW5kIHZhcigtLWxnLWR1ci1xdWljayksIGNvbG9yIHZhcigtLWxnLWR1ci1x"
            "dWljayk7IH0KLmxnLXN0ZXBwZXIgPiBidXR0b246aG92ZXIgeyBiYWNrZ3JvdW5kOiB2YXIoLS1s"
            "Zy1maWVsZCk7IGNvbG9yOiB2YXIoLS1sZy10ZXh0KTsgfQoubGctc3RlcHBlciA+IGJ1dHRvbjph"
            "Y3RpdmUgeyBiYWNrZ3JvdW5kOiB2YXIoLS1sZy1saW5lKTsgfQoubGctc3RlcHBlciA+IGJ1dHRv"
            "bjpkaXNhYmxlZCB7IG9wYWNpdHk6IC41OyBjdXJzb3I6IG5vdC1hbGxvd2VkOyB9Ci5sZy1zdGVw"
            "cGVyID4gYnV0dG9uOmZvY3VzLXZpc2libGUgeyBvdXRsaW5lOiAycHggc29saWQgdmFyKC0tbGct"
            "YWNjZW50KTsgb3V0bGluZS1vZmZzZXQ6IC0ycHg7IGJvcmRlci1yYWRpdXM6IDA7IH0KLmxnLXN0"
            "ZXBwZXIgPiBpbnB1dCB7IGZvbnQ6IGluaGVyaXQ7IGNvbG9yOiB2YXIoLS1sZy10ZXh0KTsgdGV4"
            "dC1hbGlnbjogY2VudGVyOyB3aWR0aDogNC41ZW07IG1pbi13aWR0aDogMDsgYm9yZGVyOiAwOyBi"
            "b3JkZXItaW5saW5lOiAxcHggc29saWQgdmFyKC0tbGctbGluZSk7IGJvcmRlci1yYWRpdXM6IDA7"
            "CiAgICAgICAgICAgICAgICAgICAgICBiYWNrZ3JvdW5kOiB0cmFuc3BhcmVudDsgcGFkZGluZzog"
            "NXB4IDRweDsgLW1vei1hcHBlYXJhbmNlOiB0ZXh0ZmllbGQ7IGFwcGVhcmFuY2U6IHRleHRmaWVs"
            "ZDsgfQoubGctc3RlcHBlciA+IGlucHV0Ojotd2Via2l0LWlubmVyLXNwaW4tYnV0dG9uLCAubGct"
            "c3RlcHBlciA+IGlucHV0Ojotd2Via2l0LW91dGVyLXNwaW4tYnV0dG9uIHsgLXdlYmtpdC1hcHBl"
            "YXJhbmNlOiBub25lOyBtYXJnaW46IDA7IH0KLmxnLXN0ZXBwZXIgPiBpbnB1dDpmb2N1cyB7IG91"
            "dGxpbmU6IG5vbmU7IH0KLmxnLXN0ZXBwZXIgPiBpbnB1dDpkaXNhYmxlZCB7IG9wYWNpdHk6IC41"
            "OyBjdXJzb3I6IG5vdC1hbGxvd2VkOyB9CgovKiBQaWxsczogYSAxMiAlIHRpbnQgYW5kIGEgdGhp"
            "biB0aW50ZWQgaW5uZXIgb3V0bGluZSAodGhlIG5ldXRyYWwgY2hpcCB0aW50cyA1ICUgc28gbXV0"
            "ZWQgdGV4dCBrZWVwcyBBQSkuICovCi5sZy1jaGlwIHsgZGlzcGxheTogaW5saW5lLWZsZXg7IGFs"
            "aWduLWl0ZW1zOiBjZW50ZXI7IGdhcDogNXB4OyBmb250LXNpemU6IHZhcigtLWxnLWZzLXNtYWxs"
            "KTsgZm9udC13ZWlnaHQ6IDUwMDsgbGluZS1oZWlnaHQ6IDEuNTsKICAgICAgICAgICBwYWRkaW5n"
            "OiAxcHggOHB4OyBib3JkZXItcmFkaXVzOiA5OTlweDsgY29sb3I6IHZhcigtLWxnLW11dGVkKTsg"
            "YmFja2dyb3VuZDogY29sb3ItbWl4KGluIHNyZ2IsIHZhcigtLWxnLW11dGVkKSA1JSwgdHJhbnNw"
            "YXJlbnQpOwogICAgICAgICAgIGJveC1zaGFkb3c6IGluc2V0IDAgMCAwIDFweCBjb2xvci1taXgo"
            "aW4gc3JnYiwgdmFyKC0tbGctbXV0ZWQpIDIyJSwgdHJhbnNwYXJlbnQpOyB9Ci5sZy1jaGlwOjpi"
            "ZWZvcmUgeyBjb250ZW50OiAiIjsgd2lkdGg6IDZweDsgaGVpZ2h0OiA2cHg7IGJvcmRlci1yYWRp"
            "dXM6IDUwJTsgYmFja2dyb3VuZDogY3VycmVudENvbG9yOyB9Ci5sZy1jaGlwLmxnLW9rICAgeyBj"
            "b2xvcjogdmFyKC0tbGctb2stdGV4dCk7ICAgYmFja2dyb3VuZDogY29sb3ItbWl4KGluIHNyZ2Is"
            "IHZhcigtLWxnLW9rKSAxMiUsIHRyYW5zcGFyZW50KTsKICAgICAgICAgICAgICAgICAgIGJveC1z"
            "aGFkb3c6IGluc2V0IDAgMCAwIDFweCBjb2xvci1taXgoaW4gc3JnYiwgdmFyKC0tbGctb2spIDI2"
            "JSwgdHJhbnNwYXJlbnQpOyB9Ci5sZy1jaGlwLmxnLXdhcm4geyBjb2xvcjogdmFyKC0tbGctd2Fy"
            "bi10ZXh0KTsgYmFja2dyb3VuZDogY29sb3ItbWl4KGluIHNyZ2IsIHZhcigtLWxnLXdhcm4pIDEy"
            "JSwgdHJhbnNwYXJlbnQpOwogICAgICAgICAgICAgICAgICAgYm94LXNoYWRvdzogaW5zZXQgMCAw"
            "IDAgMXB4IGNvbG9yLW1peChpbiBzcmdiLCB2YXIoLS1sZy13YXJuKSAyNiUsIHRyYW5zcGFyZW50"
            "KTsgfQoubGctY2hpcC5sZy1iYWQgIHsgY29sb3I6IHZhcigtLWxnLWJhZC10ZXh0KTsgIGJhY2tn"
            "cm91bmQ6IGNvbG9yLW1peChpbiBzcmdiLCB2YXIoLS1sZy1iYWQpIDEyJSwgdHJhbnNwYXJlbnQp"
            "OwogICAgICAgICAgICAgICAgICAgYm94LXNoYWRvdzogaW5zZXQgMCAwIDAgMXB4IGNvbG9yLW1p"
            "eChpbiBzcmdiLCB2YXIoLS1sZy1iYWQpIDI2JSwgdHJhbnNwYXJlbnQpOyB9Ci5sZy1jaGlwLmxn"
            "LW9rOjpiZWZvcmUgeyBiYWNrZ3JvdW5kOiB2YXIoLS1sZy1vayk7IH0gLmxnLWNoaXAubGctd2Fy"
            "bjo6YmVmb3JlIHsgYmFja2dyb3VuZDogdmFyKC0tbGctd2Fybik7IH0gLmxnLWNoaXAubGctYmFk"
            "OjpiZWZvcmUgeyBiYWNrZ3JvdW5kOiB2YXIoLS1sZy1iYWQpOyB9Ci5sZy1jaGlwLmxnLXBsYWlu"
            "OjpiZWZvcmUgeyBkaXNwbGF5OiBub25lOyB9CgovKiAtLS0tIGRhdGEgLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLSAqLwoubGcta3BpIC5sZy1rcGktdmFsdWUgeyBmb250LXNpemU6IHZhcigt"
            "LWxnLWZzLWtwaSk7IGZvbnQtd2VpZ2h0OiA2NTA7IGxldHRlci1zcGFjaW5nOiAtLjAyZW07IGxp"
            "bmUtaGVpZ2h0OiAxLjE7IG1hcmdpbi10b3A6IHZhcigtLWxnLXNwYWNlLXhzKTsKICAgICAgICAg"
            "ICAgICAgICAgICAgICAgZm9udC12YXJpYW50LW51bWVyaWM6IHRhYnVsYXItbnVtczsgfQovKiBD"
            "bGVhbiBjb3JuZXJzOiB0aGUgcm91bmRlZCB3cmFwcGVyIGNsaXBzIChvdmVyZmxvdzogaGlkZGVu"
            "LCB0aGVuIHNpZGV3YXlzIHNjcm9sbGluZyBmb3Igd2lkZSB0YWJsZXM7CiAgIGFueSBub24tdmlz"
            "aWJsZSBvdmVyZmxvdyBjbGlwcyB0byB0aGUgcm91bmRlZCBwYWRkaW5nIGJveCksIGJvcmRlcnMg"
            "c3RheSBzZXBhcmF0ZSwgYW5kIHRoZSByb3cKICAgbGluZXMgYXJlIGRyYXduIGluc2lkZSB0aGUg"
            "Y2VsbHMsIHNvIG5vdGhpbmcgcG9rZXMgcGFzdCB0aGUgY29ybmVycy4gKi8KLmxnLXRhYmxlLXdy"
            "YXAgeyBtYXgtd2lkdGg6IDEwMCU7IG92ZXJmbG93OiBoaWRkZW47IG92ZXJmbG93LXg6IGF1dG87"
            "IGJvcmRlcjogMXB4IHNvbGlkIHZhcigtLWxnLWdsYXNzLWVkZ2UpOwogICAgICAgICAgICAgICAg"
            "IGJvcmRlci1yYWRpdXM6IHZhcigtLWxnLXJhZGl1cy1jYXJkKTsgYmFja2dyb3VuZC1jbGlwOiBw"
            "YWRkaW5nLWJveDsgfQoubGctdGFibGUgeyB3aWR0aDogMTAwJTsgYm9yZGVyLWNvbGxhcHNlOiBz"
            "ZXBhcmF0ZTsgYm9yZGVyLXNwYWNpbmc6IDA7IH0KLmxnLXRhYmxlIHRoIHsgdGV4dC1hbGlnbjog"
            "bGVmdDsgZm9udC1zaXplOiB2YXIoLS1sZy1mcy1sYWJlbCk7IGZvbnQtd2VpZ2h0OiA2MDA7IGxl"
            "dHRlci1zcGFjaW5nOiAuMDdlbTsgdGV4dC10cmFuc2Zvcm06IHVwcGVyY2FzZTsKICAgICAgICAg"
            "ICAgICAgY29sb3I6IHZhcigtLWxnLW11dGVkKTsgcGFkZGluZzogNXB4IDhweDsgd2hpdGUtc3Bh"
            "Y2U6IG5vd3JhcDsgYmFja2dyb3VuZDogdmFyKC0tbGctZmllbGQpOwogICAgICAgICAgICAgICBi"
            "b3gtc2hhZG93OiBpbnNldCAwIC0xcHggMCB2YXIoLS1sZy1saW5lKTsgfQoubGctdGFibGUgdGQg"
            "eyBwYWRkaW5nOiA1cHggOHB4OyBoZWlnaHQ6IHZhcigtLWxnLXJvdyk7IH0KLmxnLXRhYmxlIHRi"
            "b2R5IHRyICsgdHIgdGQgeyBib3gtc2hhZG93OiBpbnNldCAwIDFweCAwIHZhcigtLWxnLWxpbmUp"
            "OyB9Ci5sZy10YWJsZSB0Ym9keSB0ciB7IHRyYW5zaXRpb246IGJhY2tncm91bmQgdmFyKC0tbGct"
            "ZHVyLXF1aWNrKTsgfQoubGctdGFibGUgdGJvZHkgdHI6aG92ZXIgeyBiYWNrZ3JvdW5kOiBjb2xv"
            "ci1taXgoaW4gc3JnYiwgdmFyKC0tbGctdGV4dCkgNSUsIHRyYW5zcGFyZW50KTsgfQoubGctbnVt"
            "IHsgdGV4dC1hbGlnbjogcmlnaHQ7IGZvbnQtdmFyaWFudC1udW1lcmljOiB0YWJ1bGFyLW51bXM7"
            "IH0KLyogU29ydGFibGUgaGVhZGVyczogYSBidXR0b24gaW5zaWRlIHRoZSB0aCAoYWRkZWQgYnkg"
            "bGFkYS1nbGFzcy5qcykgY2FycmllcyB0aGUgZm9jdXMgcmluZyBhbmQgdGhlCiAgIGRpcmVjdGlv"
            "biBhcnJvdzsgYXJpYS1zb3J0IGlzIHRoZSBzdGF0ZS4gKi8KLmxnLXRhYmxlIHRoIC5sZy1zb3J0"
            "LWJ0biB7IGFsbDogdW5zZXQ7IGJveC1zaXppbmc6IGJvcmRlci1ib3g7IGRpc3BsYXk6IGlubGlu"
            "ZS1mbGV4OyBhbGlnbi1pdGVtczogY2VudGVyOyBnYXA6IDRweDsgY3Vyc29yOiBwb2ludGVyOwog"
            "ICAgICAgICAgICAgICAgICAgICAgICAgICAgY29sb3I6IGluaGVyaXQ7IGZvbnQ6IGluaGVyaXQ7"
            "IGxldHRlci1zcGFjaW5nOiBpbmhlcml0OyB0ZXh0LXRyYW5zZm9ybTogaW5oZXJpdDsgYm9yZGVy"
            "LXJhZGl1czogdmFyKC0tbGctcmFkaXVzLXNtYWxsKTsgfQoubGctdGFibGUgdGggLmxnLXNvcnQt"
            "YnRuOmhvdmVyIHsgY29sb3I6IHZhcigtLWxnLXRleHQpOyB9Ci5sZy10YWJsZSB0aCAubGctc29y"
            "dC1idG46Zm9jdXMtdmlzaWJsZSB7IG91dGxpbmU6IDJweCBzb2xpZCB2YXIoLS1sZy1hY2NlbnQp"
            "OyBvdXRsaW5lLW9mZnNldDogMnB4OyB9Ci5sZy10YWJsZSB0aCAubGctc29ydC1idG46OmFmdGVy"
            "IHsgY29udGVudDogIiI7IHdpZHRoOiAwOyBoZWlnaHQ6IDA7IGJvcmRlcjogNHB4IHNvbGlkIHRy"
            "YW5zcGFyZW50OyBvcGFjaXR5OiAuMzU7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg"
            "ICAgYm9yZGVyLXRvcC1jb2xvcjogY3VycmVudENvbG9yOyBib3JkZXItYm90dG9tLXdpZHRoOiAw"
            "OyB9Ci5sZy10YWJsZSB0aFthcmlhLXNvcnQ9ImFzY2VuZGluZyJdIC5sZy1zb3J0LWJ0bjo6YWZ0"
            "ZXIgeyBib3JkZXItdG9wLWNvbG9yOiB0cmFuc3BhcmVudDsgYm9yZGVyLWJvdHRvbS1jb2xvcjog"
            "Y3VycmVudENvbG9yOyBib3JkZXItdG9wLXdpZHRoOiAwOyBib3JkZXItYm90dG9tLXdpZHRoOiA0"
            "cHg7IG9wYWNpdHk6IDE7IH0KLmxnLXRhYmxlIHRoW2FyaWEtc29ydD0iZGVzY2VuZGluZyJdIC5s"
            "Zy1zb3J0LWJ0bjo6YWZ0ZXIgeyBvcGFjaXR5OiAxOyB9Ci5sZy10YWJsZSB0aFthcmlhLXNvcnQ9"
            "ImFzY2VuZGluZyJdLCAubGctdGFibGUgdGhbYXJpYS1zb3J0PSJkZXNjZW5kaW5nIl0geyBjb2xv"
            "cjogdmFyKC0tbGctdGV4dCk7IH0KLmxnLXRhYmxlIHRoIC5sZy1jaGVjaywgLmxnLXRhYmxlIHRk"
            "IC5sZy1jaGVjayB7IHZlcnRpY2FsLWFsaWduOiBtaWRkbGU7IH0KLmxnLXRhYmxlIHRib2R5IHRy"
            "W2RhdGEtbGctc2VsZWN0ZWRdIHsgYmFja2dyb3VuZDogY29sb3ItbWl4KGluIHNyZ2IsIHZhcigt"
            "LWxnLWFjY2VudCkgMTIlLCB0cmFuc3BhcmVudCk7IH0KLmxnLXRhYmxlIHRib2R5IHRyW2RhdGEt"
            "bGctc2VsZWN0ZWRdOmhvdmVyIHsgYmFja2dyb3VuZDogY29sb3ItbWl4KGluIHNyZ2IsIHZhcigt"
            "LWxnLWFjY2VudCkgMTYlLCB0cmFuc3BhcmVudCk7IH0KLyogU3RpY2t5IGhlYWRlcjogdGhlIHdy"
            "YXAgYmVjb21lcyB0aGUgdmVydGljYWwgc2Nyb2xsZXIgKHNldCAtLWxnLXRhYmxlLW1heCBvciBh"
            "IG1heC1oZWlnaHQpOyB0aGUKICAgaGVhZGVyIGNlbGxzIG5lZWQgYW4gb3BhcXVlIGJhc2UsIHNp"
            "bmNlIHRoZSBmaWVsZCB0aW50IGFsb25lIGlzIHNlZS10aHJvdWdoLiAqLwoubGctdGFibGUtc3Rp"
            "Y2t5IHsgbWF4LWhlaWdodDogdmFyKC0tbGctdGFibGUtbWF4LCAzMjBweCk7IG92ZXJmbG93LXk6"
            "IGF1dG87IH0KLmxnLXRhYmxlLXN0aWNreSB0aCB7IHBvc2l0aW9uOiBzdGlja3k7IHRvcDogMDsg"
            "ei1pbmRleDogMTsKICAgICAgICAgICAgICAgICAgICAgIGJhY2tncm91bmQ6IGxpbmVhci1ncmFk"
            "aWVudCh2YXIoLS1sZy1maWVsZCksIHZhcigtLWxnLWZpZWxkKSksIHZhcigtLWxnLXN1cmZhY2Up"
            "OyB9Ci8qIEVtcHR5IHN0YXRlOiBhIGZ1bGwtd2lkdGggcm93ICh1c2UgY29sc3Bhbikgd2l0aCBh"
            "biBpY29uIGFuZCBhIG11dGVkIG1lc3NhZ2UuICovCi5sZy10YWJsZSB0Ym9keSB0ci5sZy10YWJs"
            "ZS1lbXB0eTpob3ZlciB7IGJhY2tncm91bmQ6IG5vbmU7IH0KLmxnLXRhYmxlLWVtcHR5IHRkIHsg"
            "dGV4dC1hbGlnbjogY2VudGVyOyBjb2xvcjogdmFyKC0tbGctbXV0ZWQpOyBwYWRkaW5nOiB2YXIo"
            "LS1sZy1zcGFjZS1sKSB2YXIoLS1sZy1zcGFjZS1tKTsgaGVpZ2h0OiBhdXRvOyB9Ci5sZy10YWJs"
            "ZS1lbXB0eSAubGctaWNvbiB7IHdpZHRoOiAyNHB4OyBoZWlnaHQ6IDI0cHg7IGRpc3BsYXk6IGJs"
            "b2NrOyBtYXJnaW46IDAgYXV0byB2YXIoLS1sZy1zcGFjZS14cyk7IGNvbG9yOiB2YXIoLS1sZy1h"
            "cnQpOyB9CgovKiAtLS0tIGZlZWRiYWNrIC0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tICovCi8q"
            "IFRoZSBhY2NlbnQgc3RyaXBlIGlzIGEgY2xpcHBlZCA6OmJlZm9yZSAob3ZlcmZsb3c6IGhpZGRl"
            "biBmb2xsb3dzIHRoZSByb3VuZGVkIGNvcm5lciksIG5vdCBhCiAgIGJvcmRlci1sZWZ0IHRoYXQg"
            "d291bGQgYmVuZCBhbG9uZyBpdC4gKi8KLmxnLXRvYXN0IHsgZGlzcGxheTogZmxleDsgZ2FwOiB2"
            "YXIoLS1sZy1zcGFjZS1zKTsgYWxpZ24taXRlbXM6IGZsZXgtc3RhcnQ7IHBhZGRpbmc6IHZhcigt"
            "LWxnLXNwYWNlLXMpIHZhcigtLWxnLXNwYWNlLW0pIHZhcigtLWxnLXNwYWNlLXMpIGNhbGModmFy"
            "KC0tbGctc3BhY2UtbSkgKyAzcHgpOwogICAgICAgICAgICBtYXgtd2lkdGg6IDQyMHB4OyBvdmVy"
            "ZmxvdzogaGlkZGVuOyAtLWxnLXN0cmlwZTogdmFyKC0tbGctYWNjZW50KTsgfQoubGctdG9hc3Q6"
            "OmJlZm9yZSB7IGNvbnRlbnQ6ICIiOyBwb3NpdGlvbjogYWJzb2x1dGU7IGluc2V0OiAwIGF1dG8g"
            "MCAwOyB3aWR0aDogM3B4OyBiYWNrZ3JvdW5kOiB2YXIoLS1sZy1zdHJpcGUpOyBwb2ludGVyLWV2"
            "ZW50czogbm9uZTsgfQoubGctdG9hc3QubGctb2sgeyAtLWxnLXN0cmlwZTogdmFyKC0tbGctb2sp"
            "OyB9IC5sZy10b2FzdC5sZy13YXJuIHsgLS1sZy1zdHJpcGU6IHZhcigtLWxnLXdhcm4pOyB9IC5s"
            "Zy10b2FzdC5sZy1iYWQgeyAtLWxnLXN0cmlwZTogdmFyKC0tbGctYmFkKTsgfQoubGctdG9hc3Qg"
            "c3Ryb25nIHsgZGlzcGxheTogYmxvY2s7IH0KLyogVGhlIHRvYXN0ZXIgKExhZGFHbGFzcy50b2Fz"
            "dCk6IGEgZml4ZWQsIHplcm8taGVpZ2h0IGNvcm5lciAoYSBtYW51YWwgcG9wb3ZlciBpbiB0aGUg"
            "dG9wIGxheWVyLCBzbyBpdAogICBzdGF5cyBhYm92ZSBhbiBvcGVuIG1vZGFsIGl0IG1vdmVzIGlu"
            "dG87IHRoZSByZXNldHMgdW5kbyB0aGUgVUEgcG9wb3ZlciBib3gpOyBpdHMgdG9hc3RzIHNpdCBh"
            "dCBpdHMgYm90dG9tIGVkZ2UgYW5kIHRoZQogICBzY3JpcHQgc3RhY2tzIHRoZW0gd2l0aCBpbmxp"
            "bmUgdHJhbnNmb3JtcyBmcm9tIExhZGFHbGFzcy50b2FzdC5vZmZzZXRzKCkgKGZhbm5lZCBvdXQg"
            "d2hpbGUKICAgZGF0YS1sZy1leHBhbmRlZCkuIFRoZXkgc2xpZGUgaW4gKHRyYW5zbGF0ZSwgc28g"
            "dGhlIGlubGluZSB0cmFuc2Zvcm0gaXMgdW50b3VjaGVkKSwgZm9sbG93IGEgZHJhZwogICByaWdo"
            "dCBhbmQgZmFkZSBvdXQ7IG5vdGhpbmcgbW92ZXMgdW5kZXIgcmVkdWNlZCBtb3Rpb24uICovCi5s"
            "Zy10b2FzdGVyIHsgcG9zaXRpb246IGZpeGVkOyBpbnNldDogYXV0byB2YXIoLS1sZy1zcGFjZS1s"
            "KSB2YXIoLS1sZy1zcGFjZS1sKSBhdXRvOyB6LWluZGV4OiAxMDAwOyB3aWR0aDogbWluKDM1NnB4"
            "LCBjYWxjKDEwMHZ3IC0gMiAqIHZhcigtLWxnLXNwYWNlLWwpKSk7CiAgICAgICAgICAgICAgaGVp"
            "Z2h0OiAwOyBtYXJnaW46IDA7IHBhZGRpbmc6IDA7IGJvcmRlcjogMDsgYmFja2dyb3VuZDogdHJh"
            "bnNwYXJlbnQ7IG92ZXJmbG93OiB2aXNpYmxlOyBmb250LWZhbWlseTogdmFyKC0tbGctZm9udCk7"
            "IGZvbnQtc2l6ZTogdmFyKC0tbGctZnMtYm9keSk7IGxpbmUtaGVpZ2h0OiAxLjQ1OyBjb2xvcjog"
            "dmFyKC0tbGctdGV4dCk7IH0KLmxnLXRvYXN0ZXIgPiAubGctdG9hc3QgeyBwb3NpdGlvbjogYWJz"
            "b2x1dGU7IHJpZ2h0OiAwOyBib3R0b206IDA7IHdpZHRoOiAxMDAlOyBtYXgtd2lkdGg6IG5vbmU7"
            "IGJveC1zaXppbmc6IGJvcmRlci1ib3g7IGFsaWduLWl0ZW1zOiBjZW50ZXI7CiAgICB0cmFuc2Zv"
            "cm0tb3JpZ2luOiA1MCUgMDsgdG91Y2gtYWN0aW9uOiBwYW4teTsgY3Vyc29yOiBncmFiOyB1c2Vy"
            "LXNlbGVjdDogbm9uZTsKICAgIHRyYW5zaXRpb246IHRyYW5zZm9ybSB2YXIoLS1sZy1kdXItc3Rh"
            "bmRhcmQpIHZhcigtLWxnLWVhc2Utb3V0KSwgb3BhY2l0eSB2YXIoLS1sZy1kdXItc3RhbmRhcmQp"
            "IHZhcigtLWxnLWVhc2Utb3V0KSwKICAgICAgICAgICAgICAgIGhlaWdodCB2YXIoLS1sZy1kdXIt"
            "c3RhbmRhcmQpIHZhcigtLWxnLWVhc2Utb3V0KTsKICAgIGFuaW1hdGlvbjogbGctdG9hc3QtaW4g"
            "dmFyKC0tbGctZHVyLXN0YW5kYXJkKSB2YXIoLS1sZy1lYXNlLW91dCk7IH0KLmxnLXRvYXN0ZXIg"
            "PiAubGctdG9hc3RbZGF0YS1sZy1kcmFnZ2luZ10geyB0cmFuc2l0aW9uOiBub25lOyBjdXJzb3I6"
            "IGdyYWJiaW5nOyB9Ci5sZy10b2FzdGVyID4gLmxnLXRvYXN0W2luZXJ0XSB7IHBvaW50ZXItZXZl"
            "bnRzOiBub25lOyB9Ci5sZy10b2FzdGVyID4gLmxnLXRvYXN0ID4gKiB7IHRyYW5zaXRpb246IG9w"
            "YWNpdHkgdmFyKC0tbGctZHVyLXF1aWNrKTsgfQoubGctdG9hc3RlciA+IC5sZy10b2FzdFtkYXRh"
            "LWxnLWJlaGluZF0gPiAqIHsgb3BhY2l0eTogMDsgfQoubGctdG9hc3QubGctaW5mbywgLmxnLXRv"
            "YXN0LmxnLWxvYWRpbmcgeyAtLWxnLXN0cmlwZTogdmFyKC0tbGctYWNjZW50KTsgfQoubGctdG9h"
            "c3QtaWNvbiB7IGRpc3BsYXk6IGlubGluZS1mbGV4OyBmbGV4OiBub25lOyBjb2xvcjogdmFyKC0t"
            "bGctc3RyaXBlKTsgfQoubGctdG9hc3QtaWNvbiA+IC5sZy1pY29uIHsgd2lkdGg6IDE4cHg7IGhl"
            "aWdodDogMThweDsgfQoubGctdG9hc3QtYm9keSB7IGZsZXg6IDEgMSBhdXRvOyBtaW4td2lkdGg6"
            "IDA7IG92ZXJmbG93LXdyYXA6IGFueXdoZXJlOyB9Ci5sZy10b2FzdC10aXRsZSB7IGRpc3BsYXk6"
            "IGJsb2NrOyBmb250LXdlaWdodDogNjAwOyB9Ci5sZy10b2FzdC1kZXNjcmlwdGlvbiB7IGRpc3Bs"
            "YXk6IGJsb2NrOyBtYXJnaW4tdG9wOiAxcHg7IH0KLmxnLXRvYXN0LWRlc2NyaXB0aW9uW2hpZGRl"
            "bl0geyBkaXNwbGF5OiBub25lOyB9Ci5sZy10b2FzdC1jbG9zZSB7IGZsZXg6IG5vbmU7IGRpc3Bs"
            "YXk6IGlubGluZS1ncmlkOyBwbGFjZS1pdGVtczogY2VudGVyOyB3aWR0aDogMjJweDsgaGVpZ2h0"
            "OiAyMnB4OyBwYWRkaW5nOiAwOyBtYXJnaW46IDA7CiAgICAgICAgICAgICAgICAgIGZvbnQ6IGlu"
            "aGVyaXQ7IGNvbG9yOiB2YXIoLS1sZy1tdXRlZCk7IGJhY2tncm91bmQ6IHRyYW5zcGFyZW50OyBi"
            "b3JkZXI6IDA7IGJvcmRlci1yYWRpdXM6IHZhcigtLWxnLXJhZGl1cy1zbWFsbCk7IGN1cnNvcjog"
            "cG9pbnRlcjsKICAgICAgICAgICAgICAgICAgdHJhbnNpdGlvbjogYmFja2dyb3VuZCB2YXIoLS1s"
            "Zy1kdXItcXVpY2spLCBjb2xvciB2YXIoLS1sZy1kdXItcXVpY2spOyB9Ci5sZy10b2FzdC1jbG9z"
            "ZTpob3ZlciB7IGJhY2tncm91bmQ6IHZhcigtLWxnLWZpZWxkKTsgY29sb3I6IHZhcigtLWxnLXRl"
            "eHQpOyB9Ci5sZy10b2FzdC1jbG9zZTpmb2N1cy12aXNpYmxlIHsgb3V0bGluZTogMnB4IHNvbGlk"
            "IHZhcigtLWxnLWFjY2VudCk7IG91dGxpbmUtb2Zmc2V0OiAtMnB4OyB9ICAgLyogaW5zaWRlOiB0"
            "aGUgdG9hc3QgY2xpcHMgKi8KQGtleWZyYW1lcyBsZy10b2FzdC1pbiB7IGZyb20geyB0cmFuc2xh"
            "dGU6IDAgY2FsYygxMDAlICsgdmFyKC0tbGctc3BhY2UtbCkpOyB9IH0gICAvKiBmcm9tIGJlbG93"
            "IHRoZSBzY3JlZW4gZWRnZSAqLwoubGctZW1wdHkgeyB0ZXh0LWFsaWduOiBjZW50ZXI7IHBhZGRp"
            "bmc6IHZhcigtLWxnLXNwYWNlLXhsKSB2YXIoLS1sZy1zcGFjZS1tKTsgY29sb3I6IHZhcigtLWxn"
            "LW11dGVkKTsgfQoubGctZW1wdHkgPiBzdmcgeyB3aWR0aDogODhweDsgaGVpZ2h0OiA4OHB4OyBj"
            "b2xvcjogdmFyKC0tbGctYXJ0KTsgZGlzcGxheTogYmxvY2s7IG1hcmdpbjogMCBhdXRvIHZhcigt"
            "LWxnLXNwYWNlLXMpOyB9Ci5sZy1lbXB0eSBzdHJvbmcgeyBjb2xvcjogdmFyKC0tbGctdGV4dCk7"
            "IGRpc3BsYXk6IGJsb2NrOyBtYXJnaW4tYm90dG9tOiB2YXIoLS1sZy1zcGFjZS14eHMpOyB9Cgov"
            "KiAtLS0tIGZlZWRiYWNrOiBwcm9ncmVzcywgcmluZywgc3Bpbm5lciwgc2tlbGV0b24sIGFsZXJ0"
            "LCBiYW5uZXIgLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0gKi8KLyogQSBu"
            "YXRpdmUgPHByb2dyZXNzPjogYWRkIGEgdmFsdWUgZm9yIGEgYmFyLCBsZWF2ZSBpdCBvdXQgZm9y"
            "IHRoZSBpbmRldGVybWluYXRlIHB1bHNlIChhIDEyMCBweAogICB0aWxlIHdob3NlIGVkZ2VzIGFy"
            "ZSB0cmFuc3BhcmVudCwgbW92ZWQgYnkgZXhhY3RseSBvbmUgdGlsZSwgc28gdGhlIGxvb3AgaGFz"
            "IG5vIHNlYW0pLiAqLwoubGctcHJvZ3Jlc3MgeyBhcHBlYXJhbmNlOiBub25lOyAtd2Via2l0LWFw"
            "cGVhcmFuY2U6IG5vbmU7IGRpc3BsYXk6IGJsb2NrOyB3aWR0aDogMTAwJTsgaGVpZ2h0OiA2cHg7"
            "IG1hcmdpbjogMDsgb3ZlcmZsb3c6IGhpZGRlbjsgYm9yZGVyOiAxcHggc29saWQgdmFyKC0tbGct"
            "bGluZSk7CiAgICAgICAgICAgICAgIGJvcmRlci1yYWRpdXM6IDk5OXB4OyBiYWNrZ3JvdW5kOiB2"
            "YXIoLS1sZy1maWVsZCk7IGNvbG9yOiB2YXIoLS1sZy1hY2NlbnQpOyBib3gtc2hhZG93OiBpbnNl"
            "dCAwIDFweCAycHggcmdiYSgwLCAwLCAwLCAuMTIpOyB9Ci5sZy1wcm9ncmVzczo6LXdlYmtpdC1w"
            "cm9ncmVzcy1iYXIgeyBiYWNrZ3JvdW5kOiB0cmFuc3BhcmVudDsgfQoubGctcHJvZ3Jlc3M6Oi13"
            "ZWJraXQtcHJvZ3Jlc3MtdmFsdWUgeyBiYWNrZ3JvdW5kOiB2YXIoLS1sZy1hY2NlbnQpOyBib3Jk"
            "ZXItcmFkaXVzOiA5OTlweDsgdHJhbnNpdGlvbjogd2lkdGggdmFyKC0tbGctZHVyLXN0YW5kYXJk"
            "KSB2YXIoLS1sZy1lYXNlKTsgfQoubGctcHJvZ3Jlc3M6Oi1tb3otcHJvZ3Jlc3MtYmFyIHsgYmFj"
            "a2dyb3VuZDogdmFyKC0tbGctYWNjZW50KTsgYm9yZGVyLXJhZGl1czogOTk5cHg7IH0KLmxnLXBy"
            "b2dyZXNzOmluZGV0ZXJtaW5hdGUgeyBiYWNrZ3JvdW5kOiBsaW5lYXItZ3JhZGllbnQoOTBkZWcs"
            "IHRyYW5zcGFyZW50LCB2YXIoLS1sZy1hY2NlbnQpLCB0cmFuc3BhcmVudCkgMCAwIC8gMTIwcHgg"
            "MTAwJSByZXBlYXQteCwgdmFyKC0tbGctZmllbGQpOwogICAgICAgICAgICAgICAgICAgICAgICAg"
            "ICAgIGFuaW1hdGlvbjogbGctcHVsc2UgMS40cyBsaW5lYXIgaW5maW5pdGU7IH0KQGtleWZyYW1l"
            "cyBsZy1wdWxzZSB7IGZyb20geyBiYWNrZ3JvdW5kLXBvc2l0aW9uOiAwIDAsIDAgMDsgfSB0byB7"
            "IGJhY2tncm91bmQtcG9zaXRpb246IDEyMHB4IDAsIDAgMDsgfSB9CgovKiBBIGNpcmN1bGFyIGdh"
            "dWdlOiAtLWxnLXZhbHVlIDAgdG8gMTAwIG9uIHRoZSBlbGVtZW50OyB0aGUgYXBwIHNldHMgcm9s"
            "ZT0icHJvZ3Jlc3NiYXIiIGFuZCBhcmlhLXZhbHVlbm93LgogICBUaGUgcmluZyBpcyBhIGNvbmlj"
            "IGdyYWRpZW50IGN1dCB0byBhIGJhbmQgYnkgYSBtYXNrOyBjb250ZW50IChhIG51bWJlcikgc2l0"
            "cyBpbiB0aGUgbWlkZGxlLiAqLwoubGctcmluZyB7IC0tbGctdmFsdWU6IDA7IC0tbGctcmluZy1z"
            "aXplOiA0NHB4OyAtLWxnLXJpbmctdzogNHB4OyBwb3NpdGlvbjogcmVsYXRpdmU7IGRpc3BsYXk6"
            "IGlubGluZS1ncmlkOyBwbGFjZS1pdGVtczogY2VudGVyOyBmbGV4OiBub25lOwogICAgICAgICAg"
            "IHdpZHRoOiB2YXIoLS1sZy1yaW5nLXNpemUpOyBoZWlnaHQ6IHZhcigtLWxnLXJpbmctc2l6ZSk7"
            "IGZvbnQtc2l6ZTogdmFyKC0tbGctZnMtc21hbGwpOyBmb250LXdlaWdodDogNjAwOyBmb250LXZh"
            "cmlhbnQtbnVtZXJpYzogdGFidWxhci1udW1zOyB9Ci5sZy1yaW5nOjpiZWZvcmUgeyBjb250ZW50"
            "OiAiIjsgcG9zaXRpb246IGFic29sdXRlOyBpbnNldDogMDsgYm9yZGVyLXJhZGl1czogNTAlOwog"
            "ICAgICAgICAgICAgICAgICAgYmFja2dyb3VuZDogY29uaWMtZ3JhZGllbnQodmFyKC0tbGctYWNj"
            "ZW50KSBjYWxjKHZhcigtLWxnLXZhbHVlKSAqIDElKSwgdmFyKC0tbGctbGluZS0yKSAwKTsKICAg"
            "ICAgICAgICAgICAgICAgIC13ZWJraXQtbWFzazogcmFkaWFsLWdyYWRpZW50KGZhcnRoZXN0LXNp"
            "ZGUsIHRyYW5zcGFyZW50IGNhbGMoMTAwJSAtIHZhcigtLWxnLXJpbmctdykpLCAjMDAwIGNhbGMo"
            "MTAwJSAtIHZhcigtLWxnLXJpbmctdykgKyAuNXB4KSk7CiAgICAgICAgICAgICAgICAgICBtYXNr"
            "OiByYWRpYWwtZ3JhZGllbnQoZmFydGhlc3Qtc2lkZSwgdHJhbnNwYXJlbnQgY2FsYygxMDAlIC0g"
            "dmFyKC0tbGctcmluZy13KSksICMwMDAgY2FsYygxMDAlIC0gdmFyKC0tbGctcmluZy13KSArIC41"
            "cHgpKTsgfQoKLmxnLXNwaW5uZXIgeyBkaXNwbGF5OiBpbmxpbmUtYmxvY2s7IGZsZXg6IG5vbmU7"
            "IHdpZHRoOiAxNnB4OyBoZWlnaHQ6IDE2cHg7IHZlcnRpY2FsLWFsaWduOiAtM3B4OyBib3JkZXIt"
            "cmFkaXVzOiA1MCU7CiAgICAgICAgICAgICAgYm9yZGVyOiAycHggc29saWQgdmFyKC0tbGctbGlu"
            "ZS0yKTsgYm9yZGVyLXRvcC1jb2xvcjogdmFyKC0tbGctYWNjZW50KTsgYW5pbWF0aW9uOiBsZy1z"
            "cGluIC44cyBsaW5lYXIgaW5maW5pdGU7IH0KQGtleWZyYW1lcyBsZy1zcGluIHsgdG8geyB0cmFu"
            "c2Zvcm06IHJvdGF0ZSgzNjBkZWcpOyB9IH0KCi8qIFRoZSBzaGltbWVyIGdyYWRpZW50IChhcyAu"
            "bGctc2hpbW1lcikgYXMgYSBtb3ZpbmcgaGlnaGxpZ2h0IG9uIGEgcGxhY2Vob2xkZXIgYmxvY2su"
            "IFRoZSBoaWdobGlnaHQKICAgaXMgYSAyNDAgcHggdGlsZSB3aXRoIG1hdGNoaW5nIGVkZ2VzLCBt"
            "b3ZlZCBieSBleGFjdGx5IG9uZSB0aWxlOiBzZWFtbGVzcy4gKi8KLmxnLXNrZWxldG9uIHsgZGlz"
            "cGxheTogYmxvY2s7IG1pbi1oZWlnaHQ6IDFlbTsgYm9yZGVyLXJhZGl1czogdmFyKC0tbGctcmFk"
            "aXVzLXNtYWxsKTsgY29sb3I6IHRyYW5zcGFyZW50OyB1c2VyLXNlbGVjdDogbm9uZTsKICAgICAg"
            "ICAgICAgICAgYmFja2dyb3VuZDogbGluZWFyLWdyYWRpZW50KDExMGRlZywgdHJhbnNwYXJlbnQg"
            "MzUlLCBjb2xvci1taXgoaW4gc3JnYiwgdmFyKC0tbGctdGV4dCkgMTElLCB0cmFuc3BhcmVudCkg"
            "NTAlLCB0cmFuc3BhcmVudCA2NSUpIDAgMCAvIDI0MHB4IDEwMCUgcmVwZWF0LXgsIHZhcigtLWxn"
            "LWZpZWxkKTsKICAgICAgICAgICAgICAgYW5pbWF0aW9uOiBsZy1za2VsZXRvbiAxLjhzIGxpbmVh"
            "ciBpbmZpbml0ZTsgfQpAa2V5ZnJhbWVzIGxnLXNrZWxldG9uIHsgZnJvbSB7IGJhY2tncm91bmQt"
            "cG9zaXRpb246IDAgMCwgMCAwOyB9IHRvIHsgYmFja2dyb3VuZC1wb3NpdGlvbjogMjQwcHggMCwg"
            "MCAwOyB9IH0KCi8qIEFsZXJ0IChpbmxpbmUpIGFuZCBiYW5uZXIgKGZ1bGwgd2lkdGgpOiBhIHRv"
            "bmUtdGludGVkIGdsYXNzIHBhbmVsIHdpdGggdGhlIHRvYXN0J3MgY2xpcHBlZCBzdHJpcGUsCiAg"
            "IGFuIGljb24gc2xvdCAodGhlIGZpcnN0IHN2ZyksIGEgdGl0bGUgYW5kIHRleHQuIEJvZHkgdGV4"
            "dCBpcyAtLWxnLXRleHQgZm9yIGNvbnRyYXN0IG9uIHRoZSB0aW50LiAqLwoubGctYWxlcnQsIC5s"
            "Zy1iYW5uZXIgeyAtLWxnLXRvbmU6IHZhcigtLWxnLWFjY2VudCk7IC0tbGctc3RyaXBlOiB2YXIo"
            "LS1sZy10b25lKTsgLS1sZy10b25lLXRleHQ6IHZhcigtLWxnLXRleHQpOwogIHBvc2l0aW9uOiBy"
            "ZWxhdGl2ZTsgZGlzcGxheTogZmxleDsgYWxpZ24taXRlbXM6IGZsZXgtc3RhcnQ7IGdhcDogdmFy"
            "KC0tbGctc3BhY2Utcyk7IG92ZXJmbG93OiBoaWRkZW47IGNvbG9yOiB2YXIoLS1sZy10ZXh0KTsK"
            "ICBwYWRkaW5nOiB2YXIoLS1sZy1zcGFjZS1zKSB2YXIoLS1sZy1zcGFjZS1tKSB2YXIoLS1sZy1z"
            "cGFjZS1zKSBjYWxjKHZhcigtLWxnLXNwYWNlLW0pICsgM3B4KTsKICBiYWNrZ3JvdW5kLWNvbG9y"
            "OiBjb2xvci1taXgoaW4gc3JnYiwgdmFyKC0tbGctdG9uZSkgMTAlLCB2YXIoLS1sZy1nbGFzcykp"
            "OyBiYWNrZ3JvdW5kLWNsaXA6IHBhZGRpbmctYm94OwogIGJvcmRlcjogMXB4IHNvbGlkIGNvbG9y"
            "LW1peChpbiBzcmdiLCB2YXIoLS1sZy10b25lKSAyNCUsIHZhcigtLWxnLWdsYXNzLWVkZ2UpKTsg"
            "Ym9yZGVyLXJhZGl1czogdmFyKC0tbGctcmFkaXVzLWNhcmQpOwogIGJveC1zaGFkb3c6IGluc2V0"
            "IDAgMXB4IDAgdmFyKC0tbGctZ2xhc3MtaGlnaGxpZ2h0KTsgfQoubGctYWxlcnQ6OmJlZm9yZSwg"
            "LmxnLWJhbm5lcjo6YmVmb3JlIHsgY29udGVudDogIiI7IHBvc2l0aW9uOiBhYnNvbHV0ZTsgaW5z"
            "ZXQ6IDAgYXV0byAwIDA7IHdpZHRoOiAzcHg7IGJhY2tncm91bmQ6IHZhcigtLWxnLXN0cmlwZSk7"
            "IHBvaW50ZXItZXZlbnRzOiBub25lOyB9Ci5sZy1hbGVydC1pbmZvIHsgLS1sZy10b25lOiB2YXIo"
            "LS1sZy1hY2NlbnQpOyAtLWxnLXRvbmUtdGV4dDogdmFyKC0tbGctdGV4dCk7IH0KLmxnLWFsZXJ0"
            "LW9rICAgeyAtLWxnLXRvbmU6IHZhcigtLWxnLW9rKTsgICAtLWxnLXRvbmUtdGV4dDogdmFyKC0t"
            "bGctb2stdGV4dCk7IH0KLmxnLWFsZXJ0LXdhcm4geyAtLWxnLXRvbmU6IHZhcigtLWxnLXdhcm4p"
            "OyAtLWxnLXRvbmUtdGV4dDogdmFyKC0tbGctd2Fybi10ZXh0KTsgfQoubGctYWxlcnQtYmFkICB7"
            "IC0tbGctdG9uZTogdmFyKC0tbGctYmFkKTsgIC0tbGctdG9uZS10ZXh0OiB2YXIoLS1sZy1iYWQt"
            "dGV4dCk7IH0KLmxnLWFsZXJ0ID4gLmxnLWljb24sIC5sZy1iYW5uZXIgPiAubGctaWNvbiB7IGNv"
            "bG9yOiB2YXIoLS1sZy10b25lKTsgbWFyZ2luLXRvcDogMnB4OyB9Ci5sZy1hbGVydC10aXRsZSwg"
            "LmxnLWFsZXJ0IHN0cm9uZywgLmxnLWJhbm5lciBzdHJvbmcgeyBkaXNwbGF5OiBibG9jazsgZm9u"
            "dC13ZWlnaHQ6IDYwMDsgY29sb3I6IHZhcigtLWxnLXRvbmUtdGV4dCk7IH0KLmxnLWFsZXJ0IHAs"
            "IC5sZy1iYW5uZXIgcCB7IG1hcmdpbjogMDsgfQoubGctYmFubmVyIHsgd2lkdGg6IDEwMCU7IGJv"
            "cmRlci13aWR0aDogMCAwIDFweDsgYm9yZGVyLXJhZGl1czogMDsganVzdGlmeS1jb250ZW50OiBj"
            "ZW50ZXI7IH0KCi8qIC0tLS0gbmF2aWdhdGlvbjogYnJlYWRjcnVtYnMsIHBhZ2luYXRpb24sIGxv"
            "YWQgbW9yZSwgYWNjb3JkaW9uLCBzdGVwcyAtLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tICovCi5sZy1icmVhZGNydW1icyBvbCB7IGRpc3BsYXk6IGZsZXg7IGZsZXgtd3JhcDogd3Jh"
            "cDsgYWxpZ24taXRlbXM6IGNlbnRlcjsgZ2FwOiB2YXIoLS1sZy1zcGFjZS14cyk7IG1hcmdpbjog"
            "MDsgcGFkZGluZzogMDsgbGlzdC1zdHlsZTogbm9uZTsgfQoubGctYnJlYWRjcnVtYnMgbGkgeyBk"
            "aXNwbGF5OiBpbmxpbmUtZmxleDsgYWxpZ24taXRlbXM6IGNlbnRlcjsgZ2FwOiB2YXIoLS1sZy1z"
            "cGFjZS14cyk7IGNvbG9yOiB2YXIoLS1sZy1tdXRlZCk7IG1pbi13aWR0aDogMDsgfQoubGctYnJl"
            "YWRjcnVtYnMgbGkgKyBsaTo6YmVmb3JlIHsgY29udGVudDogIi8iOyBjb250ZW50OiAiLyIgLyAi"
            "IjsgY29sb3I6IHZhcigtLWxnLWxpbmUtMik7IH0KLmxnLWJyZWFkY3J1bWJzIGEgeyBjb2xvcjog"
            "dmFyKC0tbGctbXV0ZWQpOyB0ZXh0LWRlY29yYXRpb246IG5vbmU7IGJvcmRlci1yYWRpdXM6IHZh"
            "cigtLWxnLXJhZGl1cy1zbWFsbCk7IH0KLmxnLWJyZWFkY3J1bWJzIGE6aG92ZXIgeyBjb2xvcjog"
            "dmFyKC0tbGctdGV4dCk7IHRleHQtZGVjb3JhdGlvbjogdW5kZXJsaW5lOyB9Ci5sZy1icmVhZGNy"
            "dW1icyBbYXJpYS1jdXJyZW50PSJwYWdlIl0geyBjb2xvcjogdmFyKC0tbGctdGV4dCk7IGZvbnQt"
            "d2VpZ2h0OiA1MDA7IH0KCi5sZy1wYWdpbmF0aW9uIHsgZGlzcGxheTogZmxleDsgZmxleC13cmFw"
            "OiB3cmFwOyBhbGlnbi1pdGVtczogY2VudGVyOyBnYXA6IHZhcigtLWxnLXNwYWNlLXh4cyk7IG1h"
            "cmdpbjogMDsgcGFkZGluZzogMDsgbGlzdC1zdHlsZTogbm9uZTsgfQoubGctcGFnaW5hdGlvbiA6"
            "aXMoYSwgYnV0dG9uKSB7IGRpc3BsYXk6IGlubGluZS1mbGV4OyBhbGlnbi1pdGVtczogY2VudGVy"
            "OyBqdXN0aWZ5LWNvbnRlbnQ6IGNlbnRlcjsgbWluLXdpZHRoOiAyOHB4OyBtaW4taGVpZ2h0OiAy"
            "OHB4OyBwYWRkaW5nOiAwIHZhcigtLWxnLXNwYWNlLXMpOwogICAgZm9udDogaW5oZXJpdDsgZm9u"
            "dC12YXJpYW50LW51bWVyaWM6IHRhYnVsYXItbnVtczsgY29sb3I6IHZhcigtLWxnLW11dGVkKTsg"
            "dGV4dC1kZWNvcmF0aW9uOiBub25lOyBjdXJzb3I6IHBvaW50ZXI7IGJhY2tncm91bmQ6IHRyYW5z"
            "cGFyZW50OwogICAgYm9yZGVyOiAxcHggc29saWQgdHJhbnNwYXJlbnQ7IGJvcmRlci1yYWRpdXM6"
            "IHZhcigtLWxnLXJhZGl1cy1jb250cm9sKTsKICAgIHRyYW5zaXRpb246IGJhY2tncm91bmQgdmFy"
            "KC0tbGctZHVyLXF1aWNrKSB2YXIoLS1sZy1lYXNlLW91dCksIGNvbG9yIHZhcigtLWxnLWR1ci1x"
            "dWljaykgdmFyKC0tbGctZWFzZS1vdXQpOyB9Ci5sZy1wYWdpbmF0aW9uIDppcyhhLCBidXR0b24p"
            "OmhvdmVyIHsgYmFja2dyb3VuZDogdmFyKC0tbGctZmllbGQpOyBjb2xvcjogdmFyKC0tbGctdGV4"
            "dCk7IH0KLmxnLXBhZ2luYXRpb24gOmlzKGEsIGJ1dHRvbilbYXJpYS1jdXJyZW50PSJwYWdlIl0g"
            "eyBiYWNrZ3JvdW5kOiBjb2xvci1taXgoaW4gc3JnYiwgdmFyKC0tbGctYWNjZW50KSAxNCUsIHRy"
            "YW5zcGFyZW50KTsgY29sb3I6IHZhcigtLWxnLXRleHQpOyBmb250LXdlaWdodDogNjAwOwogICAg"
            "Ym94LXNoYWRvdzogaW5zZXQgMCAwIDAgMXB4IGNvbG9yLW1peChpbiBzcmdiLCB2YXIoLS1sZy1h"
            "Y2NlbnQpIDI0JSwgdHJhbnNwYXJlbnQpOyB9Ci5sZy1wYWdpbmF0aW9uIDppcyhhLCBidXR0b24p"
            "OmlzKDpkaXNhYmxlZCwgW2FyaWEtZGlzYWJsZWQ9InRydWUiXSkgeyBvcGFjaXR5OiAuNTsgY3Vy"
            "c29yOiBub3QtYWxsb3dlZDsgYmFja2dyb3VuZDogdHJhbnNwYXJlbnQ7IH0KCi5sZy1sb2FkLW1v"
            "cmUgeyBkaXNwbGF5OiBmbGV4OyBhbGlnbi1pdGVtczogY2VudGVyOyBqdXN0aWZ5LWNvbnRlbnQ6"
            "IGNlbnRlcjsgZ2FwOiB2YXIoLS1sZy1zcGFjZS1zKTsgd2lkdGg6IDEwMCU7IG1pbi1oZWlnaHQ6"
            "IDI4cHg7IHBhZGRpbmc6IDZweCAxMnB4OwogICAgICAgICAgICAgICAgZm9udDogaW5oZXJpdDsg"
            "Zm9udC13ZWlnaHQ6IDUwMDsgY29sb3I6IHZhcigtLWxnLW11dGVkKTsgY3Vyc29yOiBwb2ludGVy"
            "OyBiYWNrZ3JvdW5kOiB0cmFuc3BhcmVudDsgYmFja2dyb3VuZC1jbGlwOiBwYWRkaW5nLWJveDsK"
            "ICAgICAgICAgICAgICAgIGJvcmRlcjogMXB4IGRhc2hlZCB2YXIoLS1sZy1saW5lLTIpOyBib3Jk"
            "ZXItcmFkaXVzOiB2YXIoLS1sZy1yYWRpdXMtY29udHJvbCk7CiAgICAgICAgICAgICAgICB0cmFu"
            "c2l0aW9uOiBiYWNrZ3JvdW5kIHZhcigtLWxnLWR1ci1xdWljayksIGNvbG9yIHZhcigtLWxnLWR1"
            "ci1xdWljayksIGJvcmRlci1jb2xvciB2YXIoLS1sZy1kdXItcXVpY2spOyB9Ci5sZy1sb2FkLW1v"
            "cmU6aG92ZXIgeyBiYWNrZ3JvdW5kOiB2YXIoLS1sZy1maWVsZCk7IGNvbG9yOiB2YXIoLS1sZy10"
            "ZXh0KTsgYm9yZGVyLWNvbG9yOiBjb2xvci1taXgoaW4gc3JnYiwgdmFyKC0tbGctYWNjZW50KSA1"
            "NSUsIHZhcigtLWxnLWxpbmUtMikpOyB9Ci5sZy1sb2FkLW1vcmU6ZGlzYWJsZWQsIC5sZy1sb2Fk"
            "LW1vcmVbYXJpYS1idXN5PSJ0cnVlIl0geyBvcGFjaXR5OiAuNjsgY3Vyc29yOiBwcm9ncmVzczsg"
            "fQoKLyogPGRldGFpbHMgY2xhc3M9ImxnLWFjY29yZGlvbiI+PHN1bW1hcnk+4oCmPC9zdW1tYXJ5"
            "PuKApjwvZGV0YWlscz47IHRoZSBjaGV2cm9uIGlzIHR3byBib3JkZXJzLiAqLwoubGctYWNjb3Jk"
            "aW9uIHsgYm9yZGVyOiAxcHggc29saWQgdmFyKC0tbGctZ2xhc3MtZWRnZSk7IGJvcmRlci1yYWRp"
            "dXM6IHZhcigtLWxnLXJhZGl1cy1jYXJkKTsgYmFja2dyb3VuZC1jb2xvcjogdmFyKC0tbGctZmll"
            "bGQpOyBiYWNrZ3JvdW5kLWNsaXA6IHBhZGRpbmctYm94OyB9Ci5sZy1hY2NvcmRpb24gKyAubGct"
            "YWNjb3JkaW9uIHsgbWFyZ2luLXRvcDogdmFyKC0tbGctc3BhY2UteHMpOyB9Ci5sZy1hY2NvcmRp"
            "b24gPiBzdW1tYXJ5IHsgZGlzcGxheTogZmxleDsgYWxpZ24taXRlbXM6IGNlbnRlcjsganVzdGlm"
            "eS1jb250ZW50OiBzcGFjZS1iZXR3ZWVuOyBnYXA6IHZhcigtLWxnLXNwYWNlLXMpOyBwYWRkaW5n"
            "OiA2cHggdmFyKC0tbGctc3BhY2UtbSk7IG1pbi1oZWlnaHQ6IDMycHg7CiAgICAgICAgICAgICAg"
            "ICAgICAgICAgICAgZm9udC13ZWlnaHQ6IDUwMDsgY3Vyc29yOiBwb2ludGVyOyBsaXN0LXN0eWxl"
            "OiBub25lOyBib3JkZXItcmFkaXVzOiB2YXIoLS1sZy1yYWRpdXMtY2FyZCk7IH0KLmxnLWFjY29y"
            "ZGlvbiA+IHN1bW1hcnk6Oi13ZWJraXQtZGV0YWlscy1tYXJrZXIgeyBkaXNwbGF5OiBub25lOyB9"
            "Ci5sZy1hY2NvcmRpb24gPiBzdW1tYXJ5OjphZnRlciB7IGNvbnRlbnQ6ICIiOyBmbGV4OiBub25l"
            "OyB3aWR0aDogNnB4OyBoZWlnaHQ6IDZweDsgbWFyZ2luLXJpZ2h0OiAzcHg7IGJvcmRlcjogc29s"
            "aWQgdmFyKC0tbGctbXV0ZWQpOyBib3JkZXItd2lkdGg6IDAgMS43cHggMS43cHggMDsKICAgICAg"
            "ICAgICAgICAgICAgICAgICAgICAgICAgICAgdHJhbnNmb3JtOiByb3RhdGUoNDVkZWcpOyB0cmFu"
            "c2l0aW9uOiB0cmFuc2Zvcm0gdmFyKC0tbGctZHVyLXF1aWNrKSB2YXIoLS1sZy1lYXNlLW91dCk7"
            "IH0KLmxnLWFjY29yZGlvbiA+IHN1bW1hcnk6aG92ZXIgeyBiYWNrZ3JvdW5kOiB2YXIoLS1sZy1m"
            "aWVsZCk7IH0KLmxnLWFjY29yZGlvbltvcGVuXSA+IHN1bW1hcnk6OmFmdGVyIHsgdHJhbnNmb3Jt"
            "OiByb3RhdGUoMjI1ZGVnKTsgfQoubGctYWNjb3JkaW9uID4gOm5vdChzdW1tYXJ5KSB7IG1hcmdp"
            "bjogMDsgcGFkZGluZzogMCB2YXIoLS1sZy1zcGFjZS1tKSB2YXIoLS1sZy1zcGFjZS1tKTsgfQou"
            "bGctYWNjb3JkaW9uID4gc3VtbWFyeTpmb2N1cy12aXNpYmxlIHsgb3V0bGluZS1vZmZzZXQ6IC0y"
            "cHg7IH0KCi8qIEVhY2ggaXRlbSBnZXRzIGRhdGEtc3RhdGU9ImRvbmV8Y3VycmVudHx0b2RvIiAo"
            "dGhlIGFwcCBhZGRzIGFyaWEtY3VycmVudD0ic3RlcCIgb24gdGhlIGN1cnJlbnQgb25lKS4KICAg"
            "VGhlIG1hcmtlciBzaG93cyB0aGUgc3RlcCBudW1iZXIsIGEgY2hlY2sgd2hlbiBkb25lOyBhIGxp"
            "bmUgam9pbnMgdGhlIHN0ZXBzIGFuZCB3cmFwcyB3aXRoIHRoZW0uICovCi5sZy1zdGVwcyB7IGRp"
            "c3BsYXk6IGZsZXg7IGZsZXgtd3JhcDogd3JhcDsgZ2FwOiB2YXIoLS1sZy1zcGFjZS1zKSB2YXIo"
            "LS1sZy1zcGFjZS1tKTsgbWFyZ2luOiAwOyBwYWRkaW5nOiAwOyBsaXN0LXN0eWxlOiBub25lOyBj"
            "b3VudGVyLXJlc2V0OiBsZy1zdGVwOyB9Ci5sZy1zdGVwcyA+IGxpIHsgY291bnRlci1pbmNyZW1l"
            "bnQ6IGxnLXN0ZXA7IGRpc3BsYXk6IGZsZXg7IGFsaWduLWl0ZW1zOiBjZW50ZXI7IGdhcDogdmFy"
            "KC0tbGctc3BhY2Utcyk7IGZsZXg6IDEgMSBhdXRvOyBtaW4td2lkdGg6IDA7IGNvbG9yOiB2YXIo"
            "LS1sZy1tdXRlZCk7IH0KLmxnLXN0ZXBzID4gbGk6OmJlZm9yZSB7IGNvbnRlbnQ6IGNvdW50ZXIo"
            "bGctc3RlcCk7IGZsZXg6IG5vbmU7IGRpc3BsYXk6IGdyaWQ7IHBsYWNlLWl0ZW1zOiBjZW50ZXI7"
            "IHdpZHRoOiAyMnB4OyBoZWlnaHQ6IDIycHg7IGJvcmRlci1yYWRpdXM6IDUwJTsKICAgIGZvbnQt"
            "c2l6ZTogdmFyKC0tbGctZnMtc21hbGwpOyBmb250LXdlaWdodDogNjAwOyBmb250LXZhcmlhbnQt"
            "bnVtZXJpYzogdGFidWxhci1udW1zOyBjb2xvcjogdmFyKC0tbGctbXV0ZWQpOwogICAgYmFja2dy"
            "b3VuZDogY29sb3ItbWl4KGluIHNyZ2IsIHZhcigtLWxnLW11dGVkKSA1JSwgdHJhbnNwYXJlbnQp"
            "OyBib3gtc2hhZG93OiBpbnNldCAwIDAgMCAxcHggY29sb3ItbWl4KGluIHNyZ2IsIHZhcigtLWxn"
            "LW11dGVkKSAyOCUsIHRyYW5zcGFyZW50KTsgfQoubGctc3RlcHMgPiBsaTpub3QoOmxhc3QtY2hp"
            "bGQpOjphZnRlciB7IGNvbnRlbnQ6ICIiOyBmbGV4OiAxIDEgMTZweDsgbWluLXdpZHRoOiAxNnB4"
            "OyBoZWlnaHQ6IDFweDsgYmFja2dyb3VuZDogdmFyKC0tbGctbGluZS0yKTsgfQoubGctc3RlcHMg"
            "PiBsaVtkYXRhLXN0YXRlPSJjdXJyZW50Il0geyBjb2xvcjogdmFyKC0tbGctdGV4dCk7IGZvbnQt"
            "d2VpZ2h0OiA1MDA7IH0KLmxnLXN0ZXBzID4gbGlbZGF0YS1zdGF0ZT0iY3VycmVudCJdOjpiZWZv"
            "cmUgeyBjb2xvcjogdmFyKC0tbGctdGV4dCk7IGJhY2tncm91bmQ6IGNvbG9yLW1peChpbiBzcmdi"
            "LCB2YXIoLS1sZy1hY2NlbnQpIDE0JSwgdHJhbnNwYXJlbnQpOwogICAgYm94LXNoYWRvdzogaW5z"
            "ZXQgMCAwIDAgMS41cHggdmFyKC0tbGctYWNjZW50KTsgfQoubGctc3RlcHMgPiBsaVtkYXRhLXN0"
            "YXRlPSJkb25lIl0geyBjb2xvcjogdmFyKC0tbGctdGV4dCk7IH0KLmxnLXN0ZXBzID4gbGlbZGF0"
            "YS1zdGF0ZT0iZG9uZSJdOjpiZWZvcmUgeyBjb250ZW50OiAiXDI3MTMiOyBjb2xvcjogdmFyKC0t"
            "bGctb24tYWNjZW50KTsgYm94LXNoYWRvdzogaW5zZXQgMCAxcHggMCByZ2JhKDI1NSwgMjU1LCAy"
            "NTUsIC4yNSk7CiAgICBiYWNrZ3JvdW5kOiBsaW5lYXItZ3JhZGllbnQoMTgwZGVnLCBjb2xvci1t"
            "aXgoaW4gc3JnYiwgdmFyKC0tbGctYWNjZW50KSB2YXIoLS1sZy1saXQtdG9wKSwgdmFyKC0tbGct"
            "dGV4dCkpLCBjb2xvci1taXgoaW4gc3JnYiwgdmFyKC0tbGctYWNjZW50KSB2YXIoLS1sZy1saXQt"
            "Ym90dG9tKSwgdmFyKC0tbGctdGV4dCkpKTsgfQoubGctc3RlcHMgPiBsaVtkYXRhLXN0YXRlPSJk"
            "b25lIl06OmFmdGVyIHsgYmFja2dyb3VuZDogdmFyKC0tbGctYWNjZW50KTsgfQoKLyogLS0tLSBk"
            "YXRhIGRpc3BsYXk6IGJhZGdlLCBjb3VudGVyLCBhdmF0YXIsIGtleS12YWx1ZSwgZGl2aWRlciwg"
            "dGFnIC0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tICovCi5sZy1iYWRnZSB7IGRp"
            "c3BsYXk6IGlubGluZS1mbGV4OyBhbGlnbi1pdGVtczogY2VudGVyOyBmb250LXNpemU6IHZhcigt"
            "LWxnLWZzLXNtYWxsKTsgZm9udC13ZWlnaHQ6IDYwMDsgbGluZS1oZWlnaHQ6IDEuNTsgcGFkZGlu"
            "ZzogMCA2cHg7IGJvcmRlci1yYWRpdXM6IHZhcigtLWxnLXJhZGl1cy1zbWFsbCk7CiAgICAgICAg"
            "ICAgIGNvbG9yOiB2YXIoLS1sZy10ZXh0KTsgYmFja2dyb3VuZDogY29sb3ItbWl4KGluIHNyZ2Is"
            "IHZhcigtLWxnLXRleHQpIDEwJSwgdHJhbnNwYXJlbnQpOyBib3gtc2hhZG93OiBpbnNldCAwIDAg"
            "MCAxcHggdmFyKC0tbGctbGluZSk7IH0KLmxnLWJhZGdlLW9rICAgeyBjb2xvcjogdmFyKC0tbGct"
            "b2stdGV4dCk7ICAgYmFja2dyb3VuZDogY29sb3ItbWl4KGluIHNyZ2IsIHZhcigtLWxnLW9rKSAx"
            "MiUsIHRyYW5zcGFyZW50KTsgICBib3gtc2hhZG93OiBpbnNldCAwIDAgMCAxcHggY29sb3ItbWl4"
            "KGluIHNyZ2IsIHZhcigtLWxnLW9rKSAyNiUsIHRyYW5zcGFyZW50KTsgfQoubGctYmFkZ2Utd2Fy"
            "biB7IGNvbG9yOiB2YXIoLS1sZy13YXJuLXRleHQpOyBiYWNrZ3JvdW5kOiBjb2xvci1taXgoaW4g"
            "c3JnYiwgdmFyKC0tbGctd2FybikgMTIlLCB0cmFuc3BhcmVudCk7IGJveC1zaGFkb3c6IGluc2V0"
            "IDAgMCAwIDFweCBjb2xvci1taXgoaW4gc3JnYiwgdmFyKC0tbGctd2FybikgMjYlLCB0cmFuc3Bh"
            "cmVudCk7IH0KLmxnLWJhZGdlLWJhZCAgeyBjb2xvcjogdmFyKC0tbGctYmFkLXRleHQpOyAgYmFj"
            "a2dyb3VuZDogY29sb3ItbWl4KGluIHNyZ2IsIHZhcigtLWxnLWJhZCkgMTIlLCB0cmFuc3BhcmVu"
            "dCk7ICBib3gtc2hhZG93OiBpbnNldCAwIDAgMCAxcHggY29sb3ItbWl4KGluIHNyZ2IsIHZhcigt"
            "LWxnLWJhZCkgMjYlLCB0cmFuc3BhcmVudCk7IH0KLyogQSBudW1iZXIgb24gYW4gaWNvbiBvciB0"
            "YWI6IHNvbGlkIGFjY2VudC4gLWZsb2F0IHBpbnMgaXQgdG8gdGhlIHRvcCByaWdodCBvZiBhIHBv"
            "c2l0aW9uZWQgcGFyZW50LiAqLwoubGctY291bnRlciB7IGRpc3BsYXk6IGlubGluZS1ncmlkOyBw"
            "bGFjZS1pdGVtczogY2VudGVyOyBtaW4td2lkdGg6IDE2cHg7IGhlaWdodDogMTZweDsgcGFkZGlu"
            "ZzogMCA1cHg7IGJvcmRlci1yYWRpdXM6IDk5OXB4OyBmb250LXNpemU6IDEwcHg7IGZvbnQtd2Vp"
            "Z2h0OiA3MDA7IGxpbmUtaGVpZ2h0OiAxOwogICAgICAgICAgICAgIGZvbnQtdmFyaWFudC1udW1l"
            "cmljOiB0YWJ1bGFyLW51bXM7IGNvbG9yOiB2YXIoLS1sZy1vbi1hY2NlbnQpOyBiYWNrZ3JvdW5k"
            "OiB2YXIoLS1sZy1hY2NlbnQpOyBib3gtc2hhZG93OiBpbnNldCAwIDFweCAwIHJnYmEoMjU1LCAy"
            "NTUsIDI1NSwgLjI1KTsgfQoubGctY291bnRlci1mbG9hdCB7IHBvc2l0aW9uOiBhYnNvbHV0ZTsg"
            "dG9wOiAtNXB4OyByaWdodDogLTZweDsgfQoubGctY291bnRlcltoaWRkZW5dIHsgZGlzcGxheTog"
            "bm9uZTsgfQoKLmxnLWF2YXRhciB7IC0tbGctYXZhdGFyLXNpemU6IDI4cHg7IGRpc3BsYXk6IGlu"
            "bGluZS1ncmlkOyBwbGFjZS1pdGVtczogY2VudGVyOyBmbGV4OiBub25lOyB3aWR0aDogdmFyKC0t"
            "bGctYXZhdGFyLXNpemUpOyBoZWlnaHQ6IHZhcigtLWxnLWF2YXRhci1zaXplKTsgb3ZlcmZsb3c6"
            "IGhpZGRlbjsKICAgICAgICAgICAgIGJvcmRlci1yYWRpdXM6IDUwJTsgZm9udC1zaXplOiBjYWxj"
            "KHZhcigtLWxnLWF2YXRhci1zaXplKSAqIC4zOCk7IGZvbnQtd2VpZ2h0OiA2MDA7IGxpbmUtaGVp"
            "Z2h0OiAxOyB0ZXh0LXRyYW5zZm9ybTogdXBwZXJjYXNlOyBjb2xvcjogdmFyKC0tbGctdGV4dCk7"
            "CiAgICAgICAgICAgICBiYWNrZ3JvdW5kOiBjb2xvci1taXgoaW4gc3JnYiwgdmFyKC0tbGctYWNj"
            "ZW50KSAyMCUsIHRyYW5zcGFyZW50KTsKICAgICAgICAgICAgIGJveC1zaGFkb3c6IGluc2V0IDAg"
            "MCAwIDFweCBjb2xvci1taXgoaW4gc3JnYiwgdmFyKC0tbGctYWNjZW50KSAzMCUsIHRyYW5zcGFy"
            "ZW50KSwgaW5zZXQgMCAxcHggMCB2YXIoLS1sZy1nbGFzcy1oaWdobGlnaHQpOyB9Ci5sZy1hdmF0"
            "YXItcyB7IC0tbGctYXZhdGFyLXNpemU6IDIycHg7IH0KLmxnLWF2YXRhci1sIHsgLS1sZy1hdmF0"
            "YXItc2l6ZTogNDBweDsgfQoubGctYXZhdGFyID4gLmxnLWljb24geyB3aWR0aDogNTUlOyBoZWln"
            "aHQ6IDU1JTsgdmVydGljYWwtYWxpZ246IGJhc2VsaW5lOyB9Ci5sZy1hdmF0YXIgPiBpbWcgeyB3"
            "aWR0aDogMTAwJTsgaGVpZ2h0OiAxMDAlOyBvYmplY3QtZml0OiBjb3ZlcjsgfQoKLmxnLWt2IHsg"
            "ZGlzcGxheTogZ3JpZDsgZ3JpZC10ZW1wbGF0ZS1jb2x1bW5zOiBtaW5tYXgoODBweCwgMzglKSBt"
            "aW5tYXgoMCwgMWZyKTsgbWFyZ2luOiAwOyB9Ci5sZy1rdiA+IGR0LCAubGcta3YgPiBkZCB7IG1h"
            "cmdpbjogMDsgcGFkZGluZzogNXB4IDA7IG92ZXJmbG93LXdyYXA6IGFueXdoZXJlOyB9Ci5sZy1r"
            "diA+IGR0IHsgY29sb3I6IHZhcigtLWxnLW11dGVkKTsgcGFkZGluZy1yaWdodDogdmFyKC0tbGct"
            "c3BhY2UtbSk7IH0KLmxnLWt2ID4gOm50aC1jaGlsZChuKzMpIHsgYm94LXNoYWRvdzogaW5zZXQg"
            "MCAxcHggMCB2YXIoLS1sZy1saW5lKTsgfQoKLyogQSBrZXljYXA6IGEgbGl0IGtleSB3aXRoIGEg"
            "dGhpY2tlciBib3R0b20gZWRnZS4gKi8KLmxnLWtiZCB7IGRpc3BsYXk6IGlubGluZS1ibG9jazsg"
            "bWluLXdpZHRoOiAxLjZlbTsgdGV4dC1hbGlnbjogY2VudGVyOyBmb250OiBpbmhlcml0OyBmb250"
            "LXNpemU6IHZhcigtLWxnLWZzLXNtYWxsKTsgbGluZS1oZWlnaHQ6IDEuNDsgcGFkZGluZzogMCA1"
            "cHg7CiAgICAgICAgICBib3JkZXItcmFkaXVzOiB2YXIoLS1sZy1yYWRpdXMtc21hbGwpOyBjb2xv"
            "cjogdmFyKC0tbGctbXV0ZWQpOyBiYWNrZ3JvdW5kOiB2YXIoLS1sZy1maWVsZCk7IGJhY2tncm91"
            "bmQtY2xpcDogcGFkZGluZy1ib3g7IGJvcmRlcjogMXB4IHNvbGlkIHZhcigtLWxnLWxpbmUtMik7"
            "CiAgICAgICAgICBib3gtc2hhZG93OiBpbnNldCAwIDFweCAwIHZhcigtLWxnLWdsYXNzLWhpZ2hs"
            "aWdodCksIGluc2V0IDAgLTFweCAwIHZhcigtLWxnLWxpbmUpOyB9Cgpoci5sZy1kaXZpZGVyIHsg"
            "aGVpZ2h0OiAxcHg7IG1hcmdpbjogdmFyKC0tbGctc3BhY2UtbSkgMDsgYm9yZGVyOiAwOyBiYWNr"
            "Z3JvdW5kOiB2YXIoLS1sZy1saW5lKTsgfQoubGctZGl2aWRlcjpub3QoaHIpIHsgZGlzcGxheTog"
            "ZmxleDsgYWxpZ24taXRlbXM6IGNlbnRlcjsgZ2FwOiB2YXIoLS1sZy1zcGFjZS1zKTsgbWFyZ2lu"
            "OiB2YXIoLS1sZy1zcGFjZS1tKSAwOyBjb2xvcjogdmFyKC0tbGctbXV0ZWQpOyBmb250LXNpemU6"
            "IHZhcigtLWxnLWZzLXNtYWxsKTsgfQoubGctZGl2aWRlcjpub3QoaHIpOjpiZWZvcmUsIC5sZy1k"
            "aXZpZGVyOm5vdChocik6OmFmdGVyIHsgY29udGVudDogIiI7IGZsZXg6IDE7IGhlaWdodDogMXB4"
            "OyBiYWNrZ3JvdW5kOiB2YXIoLS1sZy1saW5lKTsgfQoKLmxnLXRhZyB7IGRpc3BsYXk6IGlubGlu"
            "ZS1mbGV4OyBhbGlnbi1pdGVtczogY2VudGVyOyBnYXA6IHZhcigtLWxnLXNwYWNlLXhzKTsgbWF4"
            "LXdpZHRoOiAxMDAlOyBmb250LXNpemU6IHZhcigtLWxnLWZzLXNtYWxsKTsgZm9udC13ZWlnaHQ6"
            "IDUwMDsgbGluZS1oZWlnaHQ6IDEuNTsgcGFkZGluZzogMXB4IDhweDsKICAgICAgICAgIGJvcmRl"
            "ci1yYWRpdXM6IHZhcigtLWxnLXJhZGl1cy1zbWFsbCk7IGNvbG9yOiB2YXIoLS1sZy10ZXh0KTsg"
            "YmFja2dyb3VuZDogY29sb3ItbWl4KGluIHNyZ2IsIHZhcigtLWxnLXRleHQpIDYlLCB0cmFuc3Bh"
            "cmVudCk7IGJveC1zaGFkb3c6IGluc2V0IDAgMCAwIDFweCB2YXIoLS1sZy1saW5lKTsgfQoubGct"
            "dGFnID4gYnV0dG9uIHsgcG9zaXRpb246IHJlbGF0aXZlOyBmbGV4OiBub25lOyB3aWR0aDogMTRw"
            "eDsgaGVpZ2h0OiAxNHB4OyBtYXJnaW46IDAgLTRweCAwIDA7IHBhZGRpbmc6IDA7IGJvcmRlcjog"
            "MDsgYm9yZGVyLXJhZGl1czogNTAlOyBjdXJzb3I6IHBvaW50ZXI7IGNvbG9yOiB2YXIoLS1sZy1t"
            "dXRlZCk7CiAgICBiYWNrZ3JvdW5kOiBsaW5lYXItZ3JhZGllbnQoNDVkZWcsIHRyYW5zcGFyZW50"
            "IDQ0JSwgY3VycmVudENvbG9yIDQ0JSA1NiUsIHRyYW5zcGFyZW50IDU2JSkgY2VudGVyIC8gOHB4"
            "IDhweCBuby1yZXBlYXQsCiAgICAgICAgICAgICAgICBsaW5lYXItZ3JhZGllbnQoMTM1ZGVnLCB0"
            "cmFuc3BhcmVudCA0NCUsIGN1cnJlbnRDb2xvciA0NCUgNTYlLCB0cmFuc3BhcmVudCA1NiUpIGNl"
            "bnRlciAvIDhweCA4cHggbm8tcmVwZWF0OwogICAgdHJhbnNpdGlvbjogYmFja2dyb3VuZC1jb2xv"
            "ciB2YXIoLS1sZy1kdXItcXVpY2spLCBjb2xvciB2YXIoLS1sZy1kdXItcXVpY2spOyB9Ci5sZy10"
            "YWcgPiBidXR0b246OmFmdGVyIHsgY29udGVudDogIiI7IHBvc2l0aW9uOiBhYnNvbHV0ZTsgaW5z"
            "ZXQ6IC04cHg7IH0gICAvKiBhIGJpZ2dlciB0YXAgYXJlYSB0aGFuIHRoZSAxNCBweCBtYXJrICov"
            "Ci5sZy10YWcgPiBidXR0b246aG92ZXIgeyBjb2xvcjogdmFyKC0tbGctdGV4dCk7IGJhY2tncm91"
            "bmQtY29sb3I6IHZhcigtLWxnLWxpbmUpOyB9CgovKiAtLS0tIG1vZGFsczogPGRpYWxvZyBjbGFz"
            "cz0ibGctbW9kYWwiPiAoTGFkYUdsYXNzLm1vZGFsIC8gY29uZmlybSkgLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tICovCi8qIFRoZSAyLjAgZ2xhc3Mgb24gdGhlIHNvbGlkIHN1"
            "cmZhY2UgKG9wYXF1ZSwgc28gdGhlIHBhZ2UgbmV2ZXIgc2hvd3MgdGhyb3VnaCB0aGUgdGV4dCks"
            "IGNlbnRyZWQgaW4KICAgdGhlIHRvcCBsYXllciBvdmVyIGEgZGltbWVkLCBibHVycmVkIGJhY2tk"
            "cm9wLiBUaXRsZSBhbmQgYWN0aW9ucyBzdGF5IHB1dDsgb25seSAubGctbW9kYWwtYm9keQogICBz"
            "Y3JvbGxzLiBPcGVucyBhbmQgY2xvc2VzIHdpdGggYSBxdWljayBmYWRlIGFuZCBzY2FsZSBmcm9t"
            "IC45NiAodGhlIHNjcmlwdCBzZXRzIGRhdGEtbGctY2xvc2luZwogICB3aGlsZSBpdCBjbG9zZXMp"
            "OyBub3RoaW5nIGFuaW1hdGVzIHVuZGVyIHJlZHVjZWQgbW90aW9uLiBwb3NpdGlvbjogZml4ZWQg"
            "YWdhaW4gKHRoZSBnbGFzcyByZWNpcGUKICAgc2V0cyByZWxhdGl2ZSksIHNvIHRoZSB0b3AgbGF5"
            "ZXIgY2VudHJlcyBpdC4gKi8KLmxnLW1vZGFsIHsgcG9zaXRpb246IGZpeGVkOyBpbnNldDogMDsg"
            "aGVpZ2h0OiBmaXQtY29udGVudDsgYm94LXNpemluZzogYm9yZGVyLWJveDsgd2lkdGg6IG1pbig0"
            "NDBweCwgOTJ2dyk7IG1heC13aWR0aDogOTJ2dzsgbWF4LWhlaWdodDogbWluKDg1dmgsIDc2MHB4"
            "KTsgbWFyZ2luOiBhdXRvOyBwYWRkaW5nOiAwOwogICAgICAgICAgICBjb2xvcjogdmFyKC0tbGct"
            "dGV4dCk7IGZvbnQ6IGluaGVyaXQ7IG92ZXJmbG93OiBoaWRkZW47IGJhY2tncm91bmQtY29sb3I6"
            "IHZhcigtLWxnLXN1cmZhY2UpOyB9Ci8qIGEgMTIgJSBkYW5nZXIgdGludCBoZXJlICgxNCAlIG9u"
            "IHRoZSBsaWdodGVyIG1vZGFsIGdsYXNzIGZhbGxzIHNob3J0IG9mIEFBIGluIGRhcmspICovCi5s"
            "Zy1tb2RhbCAubGctYnRuLWRhbmdlciB7IGJhY2tncm91bmQ6IGNvbG9yLW1peChpbiBzcmdiLCB2"
            "YXIoLS1sZy1iYWQpIDEyJSwgdHJhbnNwYXJlbnQpOyBiYWNrZ3JvdW5kLWNsaXA6IHBhZGRpbmct"
            "Ym94OyB9Ci5sZy1tb2RhbFtvcGVuXSwgLmxnLW1vZGFsID4gZm9ybSB7IGRpc3BsYXk6IGZsZXg7"
            "IGZsZXgtZGlyZWN0aW9uOiBjb2x1bW47IG1pbi1oZWlnaHQ6IDA7IH0KLmxnLW1vZGFsID4gZm9y"
            "bSB7IGZsZXg6IDEgMSBhdXRvOyBtYXJnaW46IDA7IH0KLmxnLW1vZGFsLWxnIHsgd2lkdGg6IG1p"
            "big5NjBweCwgOTJ2dyk7IH0KLmxnLW1vZGFsLXRpdGxlIHsgbWFyZ2luOiAwOyBwYWRkaW5nOiB2"
            "YXIoLS1sZy1zcGFjZS1sKSB2YXIoLS1sZy1zcGFjZS1sKSB2YXIoLS1sZy1zcGFjZS1zKTsgZm9u"
            "dC1zaXplOiB2YXIoLS1sZy1mcy10aXRsZSk7IGZvbnQtd2VpZ2h0OiA2MDA7IGxpbmUtaGVpZ2h0"
            "OiAxLjM7IH0KLmxnLW1vZGFsLWJvZHkgeyBmbGV4OiAxIDEgYXV0bzsgbWluLWhlaWdodDogMDsg"
            "b3ZlcmZsb3c6IGF1dG87IG1hcmdpbjogMDsgcGFkZGluZzogdmFyKC0tbGctc3BhY2UtcykgdmFy"
            "KC0tbGctc3BhY2UtbCk7IH0KLmxnLW1vZGFsLWFjdGlvbnMgeyBkaXNwbGF5OiBmbGV4OyBmbGV4"
            "LXdyYXA6IHdyYXA7IGp1c3RpZnktY29udGVudDogZmxleC1lbmQ7IGdhcDogdmFyKC0tbGctc3Bh"
            "Y2Utcyk7IHBhZGRpbmc6IHZhcigtLWxnLXNwYWNlLW0pIHZhcigtLWxnLXNwYWNlLWwpIHZhcigt"
            "LWxnLXNwYWNlLWwpOyB9Ci5sZy1tb2RhbDo6YmFja2Ryb3AgeyBiYWNrZ3JvdW5kOiByZ2JhKDUs"
            "IDgsIDEyLCAuNTUpOyAtd2Via2l0LWJhY2tkcm9wLWZpbHRlcjogYmx1cigzcHgpOyBiYWNrZHJv"
            "cC1maWx0ZXI6IGJsdXIoM3B4KTsgfQoubGctbW9kYWxbb3Blbl0geyBhbmltYXRpb246IGxnLW1v"
            "ZGFsLWluIHZhcigtLWxnLWR1ci1xdWljaykgdmFyKC0tbGctZWFzZS1vdXQpOyB9Ci5sZy1tb2Rh"
            "bFtvcGVuXTo6YmFja2Ryb3AgeyBhbmltYXRpb246IGxnLWJhY2tkcm9wLWluIHZhcigtLWxnLWR1"
            "ci1xdWljaykgdmFyKC0tbGctZWFzZS1vdXQpOyB9Ci5sZy1tb2RhbFtkYXRhLWxnLWNsb3Npbmdd"
            "IHsgYW5pbWF0aW9uOiBsZy1tb2RhbC1vdXQgdmFyKC0tbGctZHVyLXF1aWNrKSB2YXIoLS1sZy1l"
            "YXNlKSBmb3J3YXJkczsgfQoubGctbW9kYWxbZGF0YS1sZy1jbG9zaW5nXTo6YmFja2Ryb3AgeyBh"
            "bmltYXRpb246IGxnLWJhY2tkcm9wLW91dCB2YXIoLS1sZy1kdXItcXVpY2spIHZhcigtLWxnLWVh"
            "c2UpIGZvcndhcmRzOyB9CkBrZXlmcmFtZXMgbGctbW9kYWwtaW4geyBmcm9tIHsgb3BhY2l0eTog"
            "MDsgdHJhbnNmb3JtOiBzY2FsZSguOTYpOyB9IH0KQGtleWZyYW1lcyBsZy1tb2RhbC1vdXQgeyB0"
            "byB7IG9wYWNpdHk6IDA7IHRyYW5zZm9ybTogc2NhbGUoLjk2KTsgfSB9CkBrZXlmcmFtZXMgbGct"
            "YmFja2Ryb3AtaW4geyBmcm9tIHsgb3BhY2l0eTogMDsgfSB9CkBrZXlmcmFtZXMgbGctYmFja2Ry"
            "b3Atb3V0IHsgdG8geyBvcGFjaXR5OiAwOyB9IH0KLyogQSBmaWVsZCdzIHZhbGlkYXRpb24gbWVz"
            "c2FnZSAoZm9ybSBkaWFsb2dzIGFkZCBpdCBhZnRlciB0aGUgaW52YWxpZCBmaWVsZCkuICovCi5s"
            "Zy1maWVsZC1lcnJvciB7IG1hcmdpbjogMDsgY29sb3I6IHZhcigtLWxnLWJhZC10ZXh0KTsgZm9u"
            "dC1zaXplOiB2YXIoLS1sZy1mcy1zbWFsbCk7IH0KLmxnLWZpZWxkLWVycm9yOmVtcHR5IHsgZGlz"
            "cGxheTogbm9uZTsgfQoKLyogLS0tLSBicm93c2VyLWV4dGVuc2lvbiBwb3B1cCAtLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLSAqLwoubGctcG9wdXAgeyB3aWR0aDogMzYwcHg7IG1heC13aWR0aDogMTAwJTsgcGFkZGlu"
            "ZzogY2FsYyh2YXIoLS1sZy1zcGFjZS1sKSAqIHZhcigtLWxnLXNjYWxlKSArIDRweCk7IH0KLmxn"
            "LW1hcmsgeyB3aWR0aDogMjhweDsgaGVpZ2h0OiAyOHB4OyBib3JkZXItcmFkaXVzOiB2YXIoLS1s"
            "Zy1yYWRpdXMtY29udHJvbCk7IGRpc3BsYXk6IGdyaWQ7IHBsYWNlLWl0ZW1zOiBjZW50ZXI7IGZs"
            "ZXg6IG5vbmU7CiAgICAgICAgICAgYmFja2dyb3VuZDogY29sb3ItbWl4KGluIHNyZ2IsIHZhcigt"
            "LWxnLWFjY2VudCkgMjAlLCB0cmFuc3BhcmVudCk7IGNvbG9yOiB2YXIoLS1sZy1hY2NlbnQpOwog"
            "ICAgICAgICAgIGJveC1zaGFkb3c6IGluc2V0IDAgMCAwIDFweCBjb2xvci1taXgoaW4gc3JnYiwg"
            "dmFyKC0tbGctYWNjZW50KSAzMCUsIHRyYW5zcGFyZW50KSwgaW5zZXQgMCAxcHggMCB2YXIoLS1s"
            "Zy1nbGFzcy1oaWdobGlnaHQpOyB9CgovKiAtLS0tIGljb25zIC0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0gKi8KLmxnLWljb24geyB3aWR0aDogMTZweDsgaGVpZ2h0OiAxNnB4OyBmbGV4OiBu"
            "b25lOyBmaWxsOiBub25lOyBzdHJva2U6IGN1cnJlbnRDb2xvcjsgc3Ryb2tlLXdpZHRoOiAxLjc7"
            "CiAgICAgICAgICAgc3Ryb2tlLWxpbmVjYXA6IHJvdW5kOyBzdHJva2UtbGluZWpvaW46IHJvdW5k"
            "OyB2ZXJ0aWNhbC1hbGlnbjogLTNweDsgfQoubGctaWNvbi1sIHsgd2lkdGg6IDIwcHg7IGhlaWdo"
            "dDogMjBweDsgfQoKLyogLS0tLSBleHRyYXMgKG9wdC1pbjogb25seSB3aGVyZSBhbiBlbGVtZW50"
            "IGhhcyB0aGUgY2xhc3MpIC0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LSAqLwovKiBTcG90bGlnaHQgaG92ZXI6IGEgc29mdCBhY2NlbnQgbGlnaHQgZm9sbG93cyB0aGUg"
            "cG9pbnRlciAobGFkYS1nbGFzcy5qcyBzZXRzIC0tbGcteCAvIC0tbGcteSkuICovCjp3aGVyZSgu"
            "bGctc3BvdGxpZ2h0KSB7IHBvc2l0aW9uOiByZWxhdGl2ZTsgfSAgIC8qIHplcm8gc3BlY2lmaWNp"
            "dHk6IGEgcG9zaXRpb25lZCBob3N0IChzdGlja3kgc2lkZWJhcikga2VlcHMgaXRzIG93biAqLwou"
            "bGctc3BvdGxpZ2h0OjphZnRlciB7IGNvbnRlbnQ6ICIiOyBwb3NpdGlvbjogYWJzb2x1dGU7IGlu"
            "c2V0OiAwOyBib3JkZXItcmFkaXVzOiBpbmhlcml0OyBwb2ludGVyLWV2ZW50czogbm9uZTsgb3Bh"
            "Y2l0eTogMDsgdHJhbnNpdGlvbjogb3BhY2l0eSB2YXIoLS1sZy1kdXItc3RhbmRhcmQpIHZhcigt"
            "LWxnLWVhc2Utb3V0KTsgYmFja2dyb3VuZDogcmFkaWFsLWdyYWRpZW50KDE4MHB4IGNpcmNsZSBh"
            "dCB2YXIoLS1sZy14LCA1MCUpIHZhcigtLWxnLXksIDUwJSksIGNvbG9yLW1peChpbiBzcmdiLCB2"
            "YXIoLS1sZy1hY2NlbnQpIGNhbGModmFyKC0tbGctZ2xhc3MtZ2xvdykgKiA1MCUpLCB0cmFuc3Bh"
            "cmVudCksIHRyYW5zcGFyZW50IDYwJSk7IH0KLmxnLXNwb3RsaWdodDpob3Zlcjo6YWZ0ZXIgeyBv"
            "cGFjaXR5OiAxOyB9Ci8qIFNoaW1tZXIgdGV4dDogYSBsaWdodCBzd2VlcCBhY3Jvc3MgdGV4dCwg"
            "Zm9yIGxvYWRpbmcgc3RhdGVzIG9yIGEgaGVybyB0aXRsZSAoMi44IHMgbG9vcCkuICovCi5sZy1z"
            "aGltbWVyIHsgY29sb3I6IHRyYW5zcGFyZW50OyAtd2Via2l0LWJhY2tncm91bmQtY2xpcDogdGV4"
            "dDsgYmFja2dyb3VuZC1jbGlwOiB0ZXh0OwogICAgICAgICAgICAgIGJhY2tncm91bmQtaW1hZ2U6"
            "IGxpbmVhci1ncmFkaWVudCgxMTBkZWcsIHZhcigtLWxnLW11dGVkKSAzNSUsIHZhcigtLWxnLXRl"
            "eHQpIDUwJSwgdmFyKC0tbGctbXV0ZWQpIDY1JSk7CiAgICAgICAgICAgICAgYmFja2dyb3VuZC1z"
            "aXplOiAyNTAlIDEwMCU7IGJhY2tncm91bmQtcG9zaXRpb246IDEwMCUgMDsgYW5pbWF0aW9uOiBs"
            "Zy1zaGltbWVyIDIuOHMgZWFzZS1pbi1vdXQgaW5maW5pdGU7IH0KQGtleWZyYW1lcyBsZy1zaGlt"
            "bWVyIHsgZnJvbSB7IGJhY2tncm91bmQtcG9zaXRpb246IDEwMCUgMDsgfSB0byB7IGJhY2tncm91"
            "bmQtcG9zaXRpb246IC0xMDAlIDA7IH0gfQoKLyogLS0tLSBtb3Rpb24gLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLSAqLwovKiBRdWljayBtaWNyby1hbmltYXRpb25zIChob3ZlciwgcHJlc3Mp"
            "IHVzZSAtLWxnLWR1ci1xdWljazsgbGFyZ2VyIGNoYW5nZXMgYXJlIHNsb3cgYW5kIHNtb290aC4g"
            "Q29udGVudAogICBuZXZlciBkZXBlbmRzIG9uIHRoZW06IC5sZy1lbnRlciBvbmx5IG1vdmVzLCBp"
            "dCBuZXZlciBzdGFydHMgaW52aXNpYmxlLiAqLwoubGctZW50ZXIgeyBhbmltYXRpb246IGxnLXJp"
            "c2UgdmFyKC0tbGctZHVyLXNsb3cpIHZhcigtLWxnLWVhc2UpIGJvdGg7IH0KQGtleWZyYW1lcyBs"
            "Zy1yaXNlIHsgZnJvbSB7IHRyYW5zZm9ybTogdHJhbnNsYXRlWSg4cHgpOyB9IHRvIHsgdHJhbnNm"
            "b3JtOiBub25lOyB9IH0KLmxnLWZhZGUgeyB0cmFuc2l0aW9uOiBvcGFjaXR5IHZhcigtLWxnLWR1"
            "ci1zbG93KSB2YXIoLS1sZy1lYXNlKSwgdHJhbnNmb3JtIHZhcigtLWxnLWR1ci1zbG93KSB2YXIo"
            "LS1sZy1lYXNlKTsgfQoKLyogLS0tLSB0b3VjaDogNDQgcHggdGFyZ2V0cyBvbiB0b3VjaCBzY3Jl"
            "ZW5zLCBjb21wYWN0IGxvb2sgb24gZGVza3RvcCAtLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tICovCkBtZWRpYSAocG9pbnRlcjogY29hcnNlKSB7CiAgLmxnLWJ0biwgLmxnLWlu"
            "cHV0LCAubGctbmF2IGEsIC5sZy10YWIsIC5sZy1zZWxlY3QsIC5sZy1zZWFyY2ggPiBpbnB1dCwg"
            "LmxnLXN0ZXBwZXIsIC5sZy1zZWdtZW50ZWQgbGFiZWwgeyBtaW4taGVpZ2h0OiB2YXIoLS1sZy10"
            "b3VjaCk7IH0KICAubGctc3RlcHBlciA+IGJ1dHRvbiB7IG1pbi13aWR0aDogdmFyKC0tbGctdG91"
            "Y2gpOyB9CiAgLmxnLWJ0bi1pY29uIHsgbWluLXdpZHRoOiB2YXIoLS1sZy10b3VjaCk7IH0KICAu"
            "bGctcGFnaW5hdGlvbiA6aXMoYSwgYnV0dG9uKSB7IG1pbi13aWR0aDogdmFyKC0tbGctdG91Y2gp"
            "OyBtaW4taGVpZ2h0OiB2YXIoLS1sZy10b3VjaCk7IH0KICAubGctbG9hZC1tb3JlLCAubGctYWNj"
            "b3JkaW9uID4gc3VtbWFyeSB7IG1pbi1oZWlnaHQ6IHZhcigtLWxnLXRvdWNoKTsgfQogIC5sZy1z"
            "ZXR0aW5ncy1yb3csIC5sZy1hYm91dC1saW5rcyBhIHsgbWluLWhlaWdodDogdmFyKC0tbGctdG91"
            "Y2gpOyB9CiAgLmxnLXRvZ2dsZSB7IHdpZHRoOiA0NHB4OyBoZWlnaHQ6IDI2cHg7IH0gLmxnLXRv"
            "Z2dsZTo6YWZ0ZXIgeyB3aWR0aDogMjBweDsgaGVpZ2h0OiAyMHB4OyB9IC5sZy10b2dnbGU6Y2hl"
            "Y2tlZDo6YWZ0ZXIgeyB0cmFuc2Zvcm06IHRyYW5zbGF0ZVgoMThweCk7IH0KfQoKLyogLS0tLSBk"
            "cmF3ZXI6IDxkaWFsb2cgY2xhc3M9ImxnLWRyYXdlciI+IChMYWRhR2xhc3MuZHJhd2VyKSAtLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tICovCi8qIEEgc2lkZSBzaGVl"
            "dCBmcm9tIHRoZSByaWdodCAobWluKDQyMHB4LCA5MHZ3KSwgcmFkaXVzIG9uIGl0cyBsZWZ0IGNv"
            "cm5lcnMpOyBhdCA3NjAgcHggYW5kIG5hcnJvd2VyIGEKICAgYm90dG9tIHNoZWV0ICh1cCB0byA4"
            "NXZoLCByYWRpdXMgb24gaXRzIHRvcCBjb3JuZXJzKSB3aXRoIGEgZHJhZyBoYW5kbGUuIEl0IHNs"
            "aWRlcyBpbiBhbmQgb3V0CiAgICh0aGUgc2NyaXB0IHNldHMgZGF0YS1sZy1jbG9zaW5nIHdoaWxl"
            "IGl0IGNsb3Nlczsgbm90aGluZyBhbmltYXRlcyB1bmRlciByZWR1Y2VkIG1vdGlvbikuIFdoaWxl"
            "IHRoZQogICBoYW5kbGUgaXMgZHJhZ2dlZCB0aGUgc2NyaXB0IHNldHMgYW4gaW5saW5lIHRyYW5z"
            "Zm9ybTsgbGV0dGluZyBnbyBzcHJpbmdzIGJhY2sgd2l0aCBhIHRyYW5zaXRpb24sIG9yCiAgIHRo"
            "ZSBjbG9zaW5nIHNsaWRlIHN0YXJ0cyBhdCB0aGUgZHJhZ2dlZCBvZmZzZXQgKC0tbGctZHJhZy15"
            "KS4gKi8KLmxnLWRyYXdlciB7IHBvc2l0aW9uOiBmaXhlZDsgaW5zZXQ6IDAgMCAwIGF1dG87IG1h"
            "cmdpbjogMDsgcGFkZGluZzogMDsgYm94LXNpemluZzogYm9yZGVyLWJveDsgZGlzcGxheTogbm9u"
            "ZTsKICAgICAgICAgICAgIHdpZHRoOiBtaW4oNDIwcHgsIDkwdncpOyBtYXgtd2lkdGg6IDkwdnc7"
            "IGhlaWdodDogMTAwZHZoOyBtYXgtaGVpZ2h0OiAxMDBkdmg7IG92ZXJmbG93OiBoaWRkZW47CiAg"
            "ICAgICAgICAgICBib3JkZXItcmFkaXVzOiB2YXIoLS1sZy1yYWRpdXMtc2hlZXQpIDAgMCB2YXIo"
            "LS1sZy1yYWRpdXMtc2hlZXQpOyBib3JkZXItcmlnaHQ6IDA7IH0KLmxnLWRyYXdlcltvcGVuXSB7"
            "IGRpc3BsYXk6IGZsZXg7IGZsZXgtZGlyZWN0aW9uOiBjb2x1bW47IGFuaW1hdGlvbjogbGctZHJh"
            "d2VyLWluLXggdmFyKC0tbGctZHVyLXN0YW5kYXJkKSB2YXIoLS1sZy1lYXNlLW91dCk7IH0KLmxn"
            "LWRyYXdlcltkYXRhLWxnLWNsb3NpbmddIHsgYW5pbWF0aW9uOiBsZy1kcmF3ZXItb3V0LXggdmFy"
            "KC0tbGctZHVyLXF1aWNrKSB2YXIoLS1sZy1lYXNlKSBmb3J3YXJkczsgfQoubGctZHJhd2VyOjpi"
            "YWNrZHJvcCB7IGJhY2tncm91bmQ6IHJnYmEoNSwgOCwgMTIsIC41NSk7IC13ZWJraXQtYmFja2Ry"
            "b3AtZmlsdGVyOiBibHVyKDNweCk7IGJhY2tkcm9wLWZpbHRlcjogYmx1cigzcHgpOyB9Ci5sZy1k"
            "cmF3ZXJbb3Blbl06OmJhY2tkcm9wIHsgYW5pbWF0aW9uOiBsZy1iYWNrZHJvcC1pbiB2YXIoLS1s"
            "Zy1kdXItcXVpY2spIHZhcigtLWxnLWVhc2Utb3V0KTsgfQoubGctZHJhd2VyW2RhdGEtbGctY2xv"
            "c2luZ106OmJhY2tkcm9wIHsgYW5pbWF0aW9uOiBsZy1iYWNrZHJvcC1vdXQgdmFyKC0tbGctZHVy"
            "LXF1aWNrKSB2YXIoLS1sZy1lYXNlKSBmb3J3YXJkczsgfQoubGctZHJhd2VyOm5vdChbZGF0YS1s"
            "Zy1kcmFnZ2luZ10pOm5vdChbZGF0YS1sZy1jbG9zaW5nXSkgeyB0cmFuc2l0aW9uOiB0cmFuc2Zv"
            "cm0gdmFyKC0tbGctZHVyLXF1aWNrKSB2YXIoLS1sZy1lYXNlLW91dCk7IH0KLmxnLWRyYXdlci1i"
            "b2R5IHsgZmxleDogMSAxIGF1dG87IG1pbi1oZWlnaHQ6IDA7IG92ZXJmbG93OiBhdXRvOyBwYWRk"
            "aW5nOiB2YXIoLS1sZy1zcGFjZS1sKTsgfQoubGctZHJhd2VyLWhhbmRsZSB7IGRpc3BsYXk6IG5v"
            "bmU7IGZsZXg6IDAgMCBhdXRvOyBhbGlnbi1pdGVtczogY2VudGVyOyBqdXN0aWZ5LWNvbnRlbnQ6"
            "IGNlbnRlcjsgaGVpZ2h0OiAyOHB4OyBjdXJzb3I6IGdyYWI7IHRvdWNoLWFjdGlvbjogbm9uZTsg"
            "fQoubGctZHJhd2VyLWhhbmRsZTo6YmVmb3JlIHsgY29udGVudDogIiI7IHdpZHRoOiA0MHB4OyBo"
            "ZWlnaHQ6IDRweDsgYm9yZGVyLXJhZGl1czogMnB4OyBiYWNrZ3JvdW5kOiB2YXIoLS1sZy1ib3Jk"
            "ZXIpOyB9Ci5sZy1kcmF3ZXJbZGF0YS1sZy1kcmFnZ2luZ10gLmxnLWRyYXdlci1oYW5kbGUgeyBj"
            "dXJzb3I6IGdyYWJiaW5nOyB9CkBrZXlmcmFtZXMgbGctZHJhd2VyLWluLXggeyBmcm9tIHsgdHJh"
            "bnNmb3JtOiB0cmFuc2xhdGVYKDEwMCUpOyB9IH0KQGtleWZyYW1lcyBsZy1kcmF3ZXItb3V0LXgg"
            "eyB0byB7IHRyYW5zZm9ybTogdHJhbnNsYXRlWCgxMDAlKTsgfSB9CkBrZXlmcmFtZXMgbGctZHJh"
            "d2VyLWluLXkgeyBmcm9tIHsgdHJhbnNmb3JtOiB0cmFuc2xhdGVZKDEwMCUpOyB9IH0KQGtleWZy"
            "YW1lcyBsZy1kcmF3ZXItb3V0LXkgeyBmcm9tIHsgdHJhbnNmb3JtOiB0cmFuc2xhdGVZKHZhcigt"
            "LWxnLWRyYWcteSwgMHB4KSk7IH0gdG8geyB0cmFuc2Zvcm06IHRyYW5zbGF0ZVkoMTAwJSk7IH0g"
            "fQpAbWVkaWEgKG1heC13aWR0aDogNzYwcHgpIHsKICAubGctZHJhd2VyIHsgaW5zZXQ6IGF1dG8g"
            "MCAwIDA7IHdpZHRoOiAxMDAlOyBtYXgtd2lkdGg6IDEwMCU7IGhlaWdodDogYXV0bzsgbWF4LWhl"
            "aWdodDogODV2aDsgYm9yZGVyOiAxcHggc29saWQgdmFyKC0tbGctZ2xhc3MtZWRnZSk7IGJvcmRl"
            "ci1ib3R0b206IDA7CiAgICAgICAgICAgICAgIGJvcmRlci1yYWRpdXM6IHZhcigtLWxnLXJhZGl1"
            "cy1zaGVldCkgdmFyKC0tbGctcmFkaXVzLXNoZWV0KSAwIDA7IH0KICAubGctZHJhd2VyW29wZW5d"
            "IHsgYW5pbWF0aW9uLW5hbWU6IGxnLWRyYXdlci1pbi15OyB9CiAgLmxnLWRyYXdlcltkYXRhLWxn"
            "LWNsb3NpbmddIHsgYW5pbWF0aW9uLW5hbWU6IGxnLWRyYXdlci1vdXQteTsgfQogIC5sZy1kcmF3"
            "ZXItaGFuZGxlIHsgZGlzcGxheTogZmxleDsgfQp9CgovKiAtLS0tIGNvbW1hbmQgcGFsZXR0ZTog"
            "PGRpYWxvZyBjbGFzcz0ibGctcGFsZXR0ZSI+IChMYWRhR2xhc3MucGFsZXR0ZSkgLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0gKi8KLyogVGhlIDIuMCBnbGFzcyBvbiB0aGUgc29s"
            "aWQgc3VyZmFjZSwgNzAgcHggZnJvbSB0aGUgdG9wIGFuZCBjZW50cmVkLCBvdmVyIHRoZSBkaW1t"
            "ZWQgYmFja2Ryb3A6IGEKICAgc2VhcmNoIGZpZWxkICh0aGUgY29tYm9ib3gpIGFib3ZlIGEgc2Ny"
            "b2xsaW5nIGxpc3Rib3ggb2YgZ3JvdXBlZCBjb21tYW5kcy4gT3BlbnMgYW5kIGNsb3NlcyBsaWtl"
            "IGEKICAgbW9kYWwgKGZhZGUgYW5kIHNjYWxlIGZyb20gLjk2OyBub3RoaW5nIGFuaW1hdGVzIHVu"
            "ZGVyIHJlZHVjZWQgbW90aW9uKS4gKi8KLmxnLXBhbGV0dGUgeyBwb3NpdGlvbjogZml4ZWQ7IGlu"
            "c2V0OiA3MHB4IDAgYXV0byAwOyBtYXJnaW46IDAgYXV0bzsgcGFkZGluZzogMDsgYm94LXNpemlu"
            "ZzogYm9yZGVyLWJveDsgd2lkdGg6IG1pbig1NjBweCwgOTJ2dyk7IG1heC13aWR0aDogOTJ2dzsK"
            "ICAgICAgICAgICAgICBtYXgtaGVpZ2h0OiBjYWxjKDEwMHZoIC0gMTQwcHgpOyBjb2xvcjogdmFy"
            "KC0tbGctdGV4dCk7IGZvbnQ6IGluaGVyaXQ7IG92ZXJmbG93OiBoaWRkZW47IGJhY2tncm91bmQt"
            "Y29sb3I6IHZhcigtLWxnLXN1cmZhY2UpOyB9Ci5sZy1wYWxldHRlW29wZW5dIHsgZGlzcGxheTog"
            "ZmxleDsgZmxleC1kaXJlY3Rpb246IGNvbHVtbjsgYW5pbWF0aW9uOiBsZy1tb2RhbC1pbiB2YXIo"
            "LS1sZy1kdXItcXVpY2spIHZhcigtLWxnLWVhc2Utb3V0KTsgfQoubGctcGFsZXR0ZVtkYXRhLWxn"
            "LWNsb3NpbmddIHsgYW5pbWF0aW9uOiBsZy1tb2RhbC1vdXQgdmFyKC0tbGctZHVyLXF1aWNrKSB2"
            "YXIoLS1sZy1lYXNlKSBmb3J3YXJkczsgfQoubGctcGFsZXR0ZTo6YmFja2Ryb3AgeyBiYWNrZ3Jv"
            "dW5kOiByZ2JhKDUsIDgsIDEyLCAuNTUpOyAtd2Via2l0LWJhY2tkcm9wLWZpbHRlcjogYmx1cigz"
            "cHgpOyBiYWNrZHJvcC1maWx0ZXI6IGJsdXIoM3B4KTsgfQoubGctcGFsZXR0ZVtvcGVuXTo6YmFj"
            "a2Ryb3AgeyBhbmltYXRpb246IGxnLWJhY2tkcm9wLWluIHZhcigtLWxnLWR1ci1xdWljaykgdmFy"
            "KC0tbGctZWFzZS1vdXQpOyB9Ci5sZy1wYWxldHRlW2RhdGEtbGctY2xvc2luZ106OmJhY2tkcm9w"
            "IHsgYW5pbWF0aW9uOiBsZy1iYWNrZHJvcC1vdXQgdmFyKC0tbGctZHVyLXF1aWNrKSB2YXIoLS1s"
            "Zy1lYXNlKSBmb3J3YXJkczsgfQoubGctcGFsZXR0ZS1pbnB1dCB7IGZsZXg6IG5vbmU7IHdpZHRo"
            "OiAxMDAlOyBib3gtc2l6aW5nOiBib3JkZXItYm94OyBtYXJnaW46IDA7IHBhZGRpbmc6IDEzcHgg"
            "dmFyKC0tbGctc3BhY2UtbCk7IGJvcmRlcjogMDsgYm9yZGVyLWJvdHRvbTogMXB4IHNvbGlkIHZh"
            "cigtLWxnLWxpbmUpOwogICAgICAgICAgICAgICAgICAgIGJhY2tncm91bmQ6IHRyYW5zcGFyZW50"
            "OyBjb2xvcjogdmFyKC0tbGctdGV4dCk7IGZvbnQ6IGluaGVyaXQ7IGZvbnQtc2l6ZTogMTVweDsg"
            "b3V0bGluZTogbm9uZTsgfQoubGctcGFsZXR0ZS1pbnB1dDpmb2N1cy12aXNpYmxlIHsgYm9yZGVy"
            "LWJvdHRvbS1jb2xvcjogdmFyKC0tbGctYWNjZW50KTsgfSAgIC8qIHRoZSBmaWVsZCBhbHdheXMg"
            "aGFzIGZvY3VzOyB0aGUgYWNjZW50IGxpbmUgbWFya3MgaXQgKi8KLmxnLXBhbGV0dGUtaW5wdXQ6"
            "OnBsYWNlaG9sZGVyIHsgY29sb3I6IHZhcigtLWxnLW11dGVkKTsgb3BhY2l0eTogMTsgfQoubGct"
            "cGFsZXR0ZS1saXN0IHsgZmxleDogMSAxIGF1dG87IG1pbi1oZWlnaHQ6IDA7IG92ZXJmbG93OiBh"
            "dXRvOyBwYWRkaW5nOiB2YXIoLS1sZy1zcGFjZS14cyk7IH0KLmxnLXBhbGV0dGUtbGlzdDplbXB0"
            "eSB7IGRpc3BsYXk6IG5vbmU7IH0KLmxnLXBhbGV0dGUtaGVhZGluZyB7IHBhZGRpbmc6IHZhcigt"
            "LWxnLXNwYWNlLXMpIHZhcigtLWxnLXNwYWNlLXMpIHZhcigtLWxnLXNwYWNlLXhzKTsgY29sb3I6"
            "IHZhcigtLWxnLW11dGVkKTsgZm9udC1zaXplOiB2YXIoLS1sZy1mcy1zbWFsbCk7CiAgICAgICAg"
            "ICAgICAgICAgICAgICB0ZXh0LXRyYW5zZm9ybTogdXBwZXJjYXNlOyBsZXR0ZXItc3BhY2luZzog"
            "LjA2ZW07IH0KLmxnLXBhbGV0dGUtaXRlbSB7IGRpc3BsYXk6IGZsZXg7IGFsaWduLWl0ZW1zOiBj"
            "ZW50ZXI7IGdhcDogdmFyKC0tbGctc3BhY2Utcyk7IHBhZGRpbmc6IHZhcigtLWxnLXNwYWNlLXMp"
            "IDEwcHg7IGJvcmRlci1yYWRpdXM6IHZhcigtLWxnLXJhZGl1cy1jb250cm9sKTsgY3Vyc29yOiBw"
            "b2ludGVyOyB9Ci5sZy1wYWxldHRlLWxhYmVsIHsgbWluLXdpZHRoOiAwOyBvdmVyZmxvdy13cmFw"
            "OiBhbnl3aGVyZTsgfQoubGctcGFsZXR0ZS1pdGVtID4gLmxnLWtiZCB7IG1hcmdpbi1sZWZ0OiBh"
            "dXRvOyBmbGV4OiBub25lOyB9Ci5sZy1wYWxldHRlLWl0ZW1bYXJpYS1zZWxlY3RlZD0idHJ1ZSJd"
            "IHsgYmFja2dyb3VuZDogY29sb3ItbWl4KGluIHNyZ2IsIHZhcigtLWxnLWFjY2VudCkgMTYlLCB0"
            "cmFuc3BhcmVudCk7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgYm94"
            "LXNoYWRvdzogaW5zZXQgMCAwIDAgMXB4IGNvbG9yLW1peChpbiBzcmdiLCB2YXIoLS1sZy1hY2Nl"
            "bnQpIDMwJSwgdHJhbnNwYXJlbnQpOyB9Ci5sZy1wYWxldHRlLWVtcHR5IHsgbWFyZ2luOiAwOyBw"
            "YWRkaW5nOiAyMnB4OyB0ZXh0LWFsaWduOiBjZW50ZXI7IGNvbG9yOiB2YXIoLS1sZy1tdXRlZCk7"
            "IH0KLmxnLXBhbGV0dGUtZW1wdHk6ZW1wdHkgeyBkaXNwbGF5OiBub25lOyB9CgovKiAtLS0tIGZs"
            "b2F0aW5nOiB0b29sdGlwLCBwb3BvdmVyLCBtZW51cywgY29tYm9ib3ggbGlzdCAoTGFkYUdsYXNz"
            "LnBsYWNlKSAtLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tICovCi8qIEZpeGVkIHBhbmVs"
            "cyBwbGFjZWQgYnkgdGhlIHNjcmlwdCAodG9wL2xlZnQgZnJvbSBwbGFjZSgpOyBkYXRhLWxnLXNp"
            "ZGUgc2F5cyB3aGljaCBzaWRlIGl0IHRvb2spLAogICBpbiB0aGUgdG9wIGxheWVyIGFzIG1hbnVh"
            "bCBwb3BvdmVycyB3aGVyZSBzdXBwb3J0ZWQuIEhpZGRlbiB1bmxlc3MgZGF0YS1sZy1vcGVuIChh"
            "bHNvIHdpdGhvdXQKICAgcG9wb3ZlciBzdXBwb3J0KS4gVGhlIFVBIHBvcG92ZXIgbG9vayAoYm9y"
            "ZGVyLCBwYWRkaW5nLCBDYW52YXMgY29sb3VycykgaXMgcmVzZXQuIFBvcG92ZXIgYW5kIG1lbnVz"
            "CiAgIGFyZSB0aGUgMi4wIGdsYXNzIG9uIHRoZSBzb2xpZCBzdXJmYWNlOyB0aGUgdG9vbHRpcCBp"
            "cyBhIHNtYWxsIHNvbGlkIGxhYmVsIHRoYXQgbmV2ZXIgdGFrZXMgdGhlCiAgIHBvaW50ZXIuIFRo"
            "ZXkgZmFkZSBpbiBxdWlja2x5ICh0aGUgbW9kYWwncyBvcGVuIGFuaW1hdGlvbik7IG5vdGhpbmcg"
            "YW5pbWF0ZXMgdW5kZXIgcmVkdWNlZCBtb3Rpb24uICovCi5sZy10b29sdGlwLCAubGctcG9wb3Zl"
            "ciwgLmxnLW1lbnUsIC5sZy1jb21ib2JveCwgLmxnLW5vdGlmaWNhdGlvbnMgeyBwb3NpdGlvbjog"
            "Zml4ZWQ7IGluc2V0OiBhdXRvOyBtYXJnaW46IDA7IHotaW5kZXg6IDEwMDE7IGJveC1zaXppbmc6"
            "IGJvcmRlci1ib3g7CiAgICBjb2xvcjogdmFyKC0tbGctdGV4dCk7IGZvbnQ6IGluaGVyaXQ7IG92"
            "ZXJmbG93OiB2aXNpYmxlOyB9Ci5sZy10b29sdGlwOm5vdChbZGF0YS1sZy1vcGVuXSksIC5sZy1w"
            "b3BvdmVyOm5vdChbZGF0YS1sZy1vcGVuXSksIC5sZy1tZW51Om5vdChbZGF0YS1sZy1vcGVuXSks"
            "IC5sZy1jb21ib2JveDpub3QoW2RhdGEtbGctb3Blbl0pLCAubGctbm90aWZpY2F0aW9uczpub3Qo"
            "W2RhdGEtbGctb3Blbl0pIHsgZGlzcGxheTogbm9uZTsgfQoubGctdG9vbHRpcFtkYXRhLWxnLW9w"
            "ZW5dLCAubGctcG9wb3ZlcltkYXRhLWxnLW9wZW5dLCAubGctbWVudVtkYXRhLWxnLW9wZW5dLCAu"
            "bGctY29tYm9ib3hbZGF0YS1sZy1vcGVuXSwgLmxnLW5vdGlmaWNhdGlvbnNbZGF0YS1sZy1vcGVu"
            "XSB7IGFuaW1hdGlvbjogbGctbW9kYWwtaW4gdmFyKC0tbGctZHVyLXF1aWNrKSB2YXIoLS1sZy1l"
            "YXNlLW91dCk7IH0KLmxnLXRvb2x0aXAgeyBkaXNwbGF5OiBmbGV4OyBhbGlnbi1pdGVtczogY2Vu"
            "dGVyOyBnYXA6IHZhcigtLWxnLXNwYWNlLXMpOyBtYXgtd2lkdGg6IG1pbigyODBweCwgY2FsYygx"
            "MDB2dyAtIDE2cHgpKTsgcGFkZGluZzogNHB4IDhweDsKICAgICAgICAgICAgICBib3JkZXI6IDFw"
            "eCBzb2xpZCB2YXIoLS1sZy1saW5lLTIpOyBib3JkZXItcmFkaXVzOiB2YXIoLS1sZy1yYWRpdXMt"
            "c21hbGwpOyBiYWNrZ3JvdW5kOiB2YXIoLS1sZy1lbGV2YXRlZCk7IGZvbnQtc2l6ZTogdmFyKC0t"
            "bGctZnMtc21hbGwpOwogICAgICAgICAgICAgIGxpbmUtaGVpZ2h0OiAxLjQ7IG92ZXJmbG93LXdy"
            "YXA6IGFueXdoZXJlOyBwb2ludGVyLWV2ZW50czogbm9uZTsgYm94LXNoYWRvdzogMCA2cHggMThw"
            "eCAtOHB4IHZhcigtLWxnLWdsYXNzLXNoYWRvdyk7IH0KLmxnLXRvb2x0aXAgPiAubGcta2JkIHsg"
            "ZmxleDogbm9uZTsgfQoubGctcG9wb3ZlciwgLmxnLW1lbnUsIC5sZy1jb21ib2JveCB7IGJhY2tn"
            "cm91bmQtY29sb3I6IHZhcigtLWxnLXN1cmZhY2UpOyBtYXgtaGVpZ2h0OiBjYWxjKDEwMHZoIC0g"
            "MTZweCk7IH0KLmxnLXBvcG92ZXIgeyBwYWRkaW5nOiB2YXIoLS1sZy1zcGFjZS1tKTsgbWF4LXdp"
            "ZHRoOiBtaW4oMzYwcHgsIGNhbGMoMTAwdncgLSAxNnB4KSk7IG92ZXJmbG93OiBhdXRvOyB9Ci5s"
            "Zy1tZW51LCAubGctY29tYm9ib3ggeyBtaW4td2lkdGg6IDE4MHB4OyBtYXgtd2lkdGg6IG1pbigz"
            "MjBweCwgY2FsYygxMDB2dyAtIDE2cHgpKTsgcGFkZGluZzogdmFyKC0tbGctc3BhY2UteHMpOyBv"
            "dmVyZmxvdzogYXV0bzsgfQoubGctY29tYm9ib3ggeyBtYXgtaGVpZ2h0OiBtaW4oMjgwcHgsIGNh"
            "bGMoMTAwdmggLSAxNnB4KSk7IG1heC13aWR0aDogY2FsYygxMDB2dyAtIDE2cHgpOyB9Ci5sZy1t"
            "ZW51LWl0ZW0sIC5sZy1tZW51IFtyb2xlPSJtZW51aXRlbSJdLCAubGctY29tYm9ib3gtb3B0aW9u"
            "IHsKICAgIGRpc3BsYXk6IGZsZXg7IGFsaWduLWl0ZW1zOiBjZW50ZXI7IGdhcDogdmFyKC0tbGct"
            "c3BhY2Utcyk7IHdpZHRoOiAxMDAlOyBib3gtc2l6aW5nOiBib3JkZXItYm94OyBtYXJnaW46IDA7"
            "IHBhZGRpbmc6IDZweCAxMHB4OyBib3JkZXI6IDA7CiAgICBib3JkZXItcmFkaXVzOiB2YXIoLS1s"
            "Zy1yYWRpdXMtY29udHJvbCk7IGJhY2tncm91bmQ6IHRyYW5zcGFyZW50OyBjb2xvcjogaW5oZXJp"
            "dDsgZm9udDogaW5oZXJpdDsgdGV4dC1hbGlnbjogbGVmdDsgdGV4dC1kZWNvcmF0aW9uOiBub25l"
            "OyBjdXJzb3I6IHBvaW50ZXI7IH0KLmxnLW1lbnUgW3JvbGU9Im1lbnVpdGVtIl0gPiAubGctaWNv"
            "biB7IGZsZXg6IG5vbmU7IGNvbG9yOiB2YXIoLS1sZy1tdXRlZCk7IH0KLmxnLW1lbnUgW3JvbGU9"
            "Im1lbnVpdGVtIl0gPiAubGcta2JkIHsgbWFyZ2luLWxlZnQ6IGF1dG87IGZsZXg6IG5vbmU7IH0K"
            "LmxnLW1lbnUgW3JvbGU9Im1lbnVpdGVtIl06aXMoOmhvdmVyLCA6Zm9jdXMpIHsgb3V0bGluZTog"
            "bm9uZTsgYmFja2dyb3VuZDogY29sb3ItbWl4KGluIHNyZ2IsIHZhcigtLWxnLWFjY2VudCkgMTYl"
            "LCB0cmFuc3BhcmVudCk7IH0KLmxnLW1lbnUgW3JvbGU9Im1lbnVpdGVtIl06Zm9jdXMtdmlzaWJs"
            "ZSB7IGJveC1zaGFkb3c6IGluc2V0IDAgMCAwIDFweCBjb2xvci1taXgoaW4gc3JnYiwgdmFyKC0t"
            "bGctYWNjZW50KSA1NSUsIHRyYW5zcGFyZW50KTsgfQoubGctbWVudSBbcm9sZT0ibWVudWl0ZW0i"
            "XVtkYXRhLWRhbmdlcl0sIC5sZy1tZW51IFtyb2xlPSJtZW51aXRlbSJdW2RhdGEtZGFuZ2VyXSA+"
            "IC5sZy1pY29uIHsgY29sb3I6IHZhcigtLWxnLWJhZC10ZXh0KTsgfQoubGctbWVudSBbcm9sZT0i"
            "bWVudWl0ZW0iXVtkYXRhLWRhbmdlcl06aXMoOmhvdmVyLCA6Zm9jdXMpIHsgYmFja2dyb3VuZDog"
            "Y29sb3ItbWl4KGluIHNyZ2IsIHZhcigtLWxnLWJhZCkgMTIlLCB0cmFuc3BhcmVudCk7IH0KLmxn"
            "LW1lbnUgW3JvbGU9Im1lbnVpdGVtIl06aXMoOmRpc2FibGVkLCBbYXJpYS1kaXNhYmxlZD0idHJ1"
            "ZSJdKSB7IG9wYWNpdHk6IC41OyBjdXJzb3I6IG5vdC1hbGxvd2VkOyBiYWNrZ3JvdW5kOiB0cmFu"
            "c3BhcmVudDsgfQoubGctbWVudS1zZXAgeyBoZWlnaHQ6IDFweDsgbWFyZ2luOiB2YXIoLS1sZy1z"
            "cGFjZS14cykgNnB4OyBiYWNrZ3JvdW5kOiB2YXIoLS1sZy1saW5lKTsgfQoubGctY29tYm9ib3gt"
            "b3B0aW9uIHsgb3ZlcmZsb3ctd3JhcDogYW55d2hlcmU7IH0KLmxnLWNvbWJvYm94LW9wdGlvblth"
            "cmlhLXNlbGVjdGVkPSJ0cnVlIl0geyBiYWNrZ3JvdW5kOiBjb2xvci1taXgoaW4gc3JnYiwgdmFy"
            "KC0tbGctYWNjZW50KSAxNiUsIHRyYW5zcGFyZW50KTsKICAgICAgICAgICAgICAgICAgICAgICAg"
            "ICAgICAgICAgICAgICAgICAgICBib3gtc2hhZG93OiBpbnNldCAwIDAgMCAxcHggY29sb3ItbWl4"
            "KGluIHNyZ2IsIHZhcigtLWxnLWFjY2VudCkgMzAlLCB0cmFuc3BhcmVudCk7IH0KCi8qIC0tLS0g"
            "bnVtYmVycyBhbmQgY2hhcnRzIC0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0gKi8KLyogTGFkYUdsYXNzLm51"
            "bWJlcjogb25lIHJvbGxpbmcgY29sdW1uIHBlciBkaWdpdCAoLS1sZy1kIGlzIHRoZSBkaWdpdCBz"
            "aG93biksIHN0YXRpYyBzeW1ib2xzICovCi5sZy1udW1iZXIgeyBkaXNwbGF5OiBpbmxpbmUtZmxl"
            "eDsgYWxpZ24taXRlbXM6IGZsZXgtc3RhcnQ7IHdoaXRlLXNwYWNlOiBub3dyYXA7IGZvbnQtdmFy"
            "aWFudC1udW1lcmljOiB0YWJ1bGFyLW51bXM7IGxpbmUtaGVpZ2h0OiAxLjI7IH0KLmxnLWRpZ2l0"
            "IHsgZGlzcGxheTogaW5saW5lLWJsb2NrOyBoZWlnaHQ6IDEuMmVtOyBvdmVyZmxvdzogaGlkZGVu"
            "OyB9Ci5sZy1kaWdpdC1jb2wgeyBkaXNwbGF5OiBmbGV4OyBmbGV4LWRpcmVjdGlvbjogY29sdW1u"
            "OyB0cmFuc2Zvcm06IHRyYW5zbGF0ZVkoY2FsYyh2YXIoLS1sZy1kLCAwKSAqIC0xLjJlbSkpOwog"
            "ICAgICAgICAgICAgICAgdHJhbnNpdGlvbjogdHJhbnNmb3JtIHZhcigtLWxnLWR1ci1zbG93KSB2"
            "YXIoLS1sZy1lYXNlLW91dCk7IH0KLmxnLWRpZ2l0LWNvbCA+IHNwYW4geyBkaXNwbGF5OiBibG9j"
            "azsgaGVpZ2h0OiAxLjJlbTsgdGV4dC1hbGlnbjogY2VudGVyOyB9Ci5sZy1udW1iZXItc3ltIHsg"
            "ZGlzcGxheTogaW5saW5lLWJsb2NrOyB9Ci5sZy1kZWx0YSB7IGRpc3BsYXk6IGlubGluZS1ibG9j"
            "azsgbWFyZ2luLWlubGluZS1zdGFydDogdmFyKC0tbGctc3BhY2Utcyk7IHBhZGRpbmc6IDFweCA2"
            "cHg7IGJvcmRlci1yYWRpdXM6IDk5OXB4OyBmb250LXNpemU6IHZhcigtLWxnLWZzLXNtYWxsKTsK"
            "ICAgICAgICAgICAgZm9udC13ZWlnaHQ6IDYwMDsgbGluZS1oZWlnaHQ6IDEuNTsgdmVydGljYWwt"
            "YWxpZ246IG1pZGRsZTsgZm9udC12YXJpYW50LW51bWVyaWM6IHRhYnVsYXItbnVtczsKICAgICAg"
            "ICAgICAgY29sb3I6IHZhcigtLWxnLW11dGVkKTsgYmFja2dyb3VuZDogY29sb3ItbWl4KGluIHNy"
            "Z2IsIHZhcigtLWxnLW11dGVkKSA1JSwgdHJhbnNwYXJlbnQpOyB9Ci5sZy1kZWx0YS11cCAgIHsg"
            "Y29sb3I6IHZhcigtLWxnLW9rLXRleHQpOyAgYmFja2dyb3VuZDogY29sb3ItbWl4KGluIHNyZ2Is"
            "IHZhcigtLWxnLW9rKSAxMiUsIHRyYW5zcGFyZW50KTsgfQoubGctZGVsdGEtZG93biB7IGNvbG9y"
            "OiB2YXIoLS1sZy1iYWQtdGV4dCk7IGJhY2tncm91bmQ6IGNvbG9yLW1peChpbiBzcmdiLCB2YXIo"
            "LS1sZy1iYWQpIDEyJSwgdHJhbnNwYXJlbnQpOyB9Ci8qIGNoYXJ0cyBkcmF3IFNWRyBpbnRvIC5s"
            "Zy1jaGFydDsgdGV4dCBpbiBhIGNoYXJ0IHVzZXMgdGV4dCB0b2tlbnMsIG1hcmtzIHVzZSB0aGUg"
            "c2VyaWVzIGNvbG91cnMgKi8KLmxnLWNoYXJ0IHsgcG9zaXRpb246IHJlbGF0aXZlOyBkaXNwbGF5"
            "OiBibG9jazsgd2lkdGg6IDEwMCU7IGNvbG9yOiB2YXIoLS1sZy1tdXRlZCk7IGZvbnQtc2l6ZTog"
            "dmFyKC0tbGctZnMtc21hbGwpOyBmb250LXZhcmlhbnQtbnVtZXJpYzogdGFidWxhci1udW1zOyB9"
            "Ci5sZy1jaGFydCBzdmcgeyBkaXNwbGF5OiBibG9jazsgd2lkdGg6IDEwMCU7IGhlaWdodDogYXV0"
            "bzsgb3ZlcmZsb3c6IHZpc2libGU7IH0KLyogTGFkYUdsYXNzLmNoYXJ0LnNwYXJrbGluZTogc21h"
            "bGwsIG5vIGF4ZXMsIGluIHRoZSBhY2NlbnQgKi8KLmxnLXNwYXJrbGluZSB7IGRpc3BsYXk6IGJs"
            "b2NrOyB3aWR0aDogMTAwJTsgaGVpZ2h0OiAzMnB4OyB9Ci5sZy1zcGFya2xpbmUgPiBzdmcgeyBk"
            "aXNwbGF5OiBibG9jazsgd2lkdGg6IDEwMCU7IGhlaWdodDogMTAwJTsgb3ZlcmZsb3c6IHZpc2li"
            "bGU7IH0KLmxnLXNwYXJrbGluZS1saW5lIHsgZmlsbDogbm9uZTsgc3Ryb2tlOiB2YXIoLS1sZy1h"
            "Y2NlbnQpOyBzdHJva2Utd2lkdGg6IDI7IHN0cm9rZS1saW5lY2FwOiByb3VuZDsgc3Ryb2tlLWxp"
            "bmVqb2luOiByb3VuZDsgfQoubGctc3BhcmtsaW5lLWFyZWEgeyBmaWxsOiB2YXIoLS1sZy1hY2Nl"
            "bnQpOyBmaWxsLW9wYWNpdHk6IC4xNDsgc3Ryb2tlOiBub25lOyB9Ci8qIExhZGFHbGFzcy5jaGFy"
            "dC5saW5lIC8gYmFyIC8gZG9udXQgLyBtZXRlcjogcmVjZXNzaXZlIGhhaXJsaW5lIGdyaWQgYW5k"
            "IGF4ZXMsIHRleHQgaW4gdGV4dCB0b2tlbnMsCiAgIG1hcmtzIGluIHRoZSBzZXJpZXMgY29sb3Vy"
            "cyAoc2V0IGJ5IHRoZSBzY3JpcHQpOyB0aGUgZW1wdHkgc3RhdGUgc2l0cyBvdmVyIHRoZSBwbG90"
            "ICovCi5sZy1jaGFydDpmb2N1cy12aXNpYmxlIHsgb3V0bGluZTogMnB4IHNvbGlkIHZhcigtLWxn"
            "LWFjY2VudCk7IG91dGxpbmUtb2Zmc2V0OiA0cHg7IGJvcmRlci1yYWRpdXM6IHZhcigtLWxnLXJh"
            "ZGl1cy1zbWFsbCk7IH0KLmxnLWNoYXJ0ID4gLmxnLWNoYXJ0LXN2ZyB7IGhlaWdodDogdmFyKC0t"
            "bGctY2hhcnQtaGVpZ2h0LCAyMDBweCk7IH0KLmxnLWNoYXJ0LWRvbnV0IHsgZGlzcGxheTogZmxl"
            "eDsgZmxleC13cmFwOiB3cmFwOyBhbGlnbi1pdGVtczogY2VudGVyOyBnYXA6IHZhcigtLWxnLXNw"
            "YWNlLW0pOyB9Ci5sZy1jaGFydC1kb251dCA+IC5sZy1jaGFydC1zdmcgeyBmbGV4OiBub25lOyB3"
            "aWR0aDogMTYwcHg7IGhlaWdodDogMTYwcHg7IH0KLmxnLWNoYXJ0LW1ldGVyID4gLmxnLWNoYXJ0"
            "LXN2ZyB7IHdpZHRoOiAxMDAlOyBtYXgtd2lkdGg6IDI0MHB4OyBoZWlnaHQ6IDE0MHB4OyBtYXJn"
            "aW4taW5saW5lOiBhdXRvOyB9Ci5sZy1jaGFydCAubGctY2hhcnQtc3dhdGNoLCAubGctY2hhcnQt"
            "dGlwIC5sZy1jaGFydC1zd2F0Y2ggeyBkaXNwbGF5OiBpbmxpbmUtYmxvY2s7IGZsZXg6IG5vbmU7"
            "IHdpZHRoOiAxNnB4OyBoZWlnaHQ6IDEwcHg7IG92ZXJmbG93OiB2aXNpYmxlOyB9Ci5sZy1jaGFy"
            "dC10aWNrLCAubGctY2hhcnQtdmFsdWUsIC5sZy1jaGFydC1lbmRsYWJlbCB7IGZvbnQtc2l6ZTog"
            "MTFweDsgZmlsbDogdmFyKC0tbGctbXV0ZWQpOyB9Ci5sZy1jaGFydC12YWx1ZSwgLmxnLWNoYXJ0"
            "LWVuZGxhYmVsIHsgZmlsbDogdmFyKC0tbGctdGV4dCk7IH0KLmxnLWNoYXJ0LWdyaWRsaW5lIHsg"
            "c3Ryb2tlOiB2YXIoLS1sZy1saW5lKTsgc3Ryb2tlLXdpZHRoOiAxOyBzaGFwZS1yZW5kZXJpbmc6"
            "IGNyaXNwRWRnZXM7IH0KLmxnLWNoYXJ0LXplcm8geyBzdHJva2U6IHZhcigtLWxnLWxpbmUtMik7"
            "IHN0cm9rZS13aWR0aDogMTsgc2hhcGUtcmVuZGVyaW5nOiBjcmlzcEVkZ2VzOyB9Ci5sZy1jaGFy"
            "dC1saW5lIHsgc3Ryb2tlLXdpZHRoOiAyOyBzdHJva2UtbGluZWNhcDogcm91bmQ7IHN0cm9rZS1s"
            "aW5lam9pbjogcm91bmQ7IH0KLmxnLWNoYXJ0LWFyZWEgeyBmaWxsLW9wYWNpdHk6IC4xMjsgc3Ry"
            "b2tlOiBub25lOyB9Ci5sZy1jaGFydC1tYXJrZXIsIC5sZy1jaGFydC1kb3QgeyBzdHJva2U6IHZh"
            "cigtLWxnLXN1cmZhY2UpOyBzdHJva2Utd2lkdGg6IDI7IH0KLmxnLWNoYXJ0LWNyb3NzIHsgc3Ry"
            "b2tlOiB2YXIoLS1sZy1saW5lLTIpOyBzdHJva2Utd2lkdGg6IDE7IHNoYXBlLXJlbmRlcmluZzog"
            "Y3Jpc3BFZGdlczsgfQoubGctY2hhcnQtYmFuZCB7IGZpbGw6IHZhcigtLWxnLXRleHQpOyBmaWxs"
            "LW9wYWNpdHk6IC4wNjsgfQoubGctY2hhcnQtaGF0Y2ggeyBzdHJva2U6IHZhcigtLWxnLXN1cmZh"
            "Y2UpOyBzdHJva2Utd2lkdGg6IDI7IHN0cm9rZS1vcGFjaXR5OiAuNzsgfQoubGctY2hhcnQtaGF0"
            "Y2gtZG90IHsgZmlsbDogdmFyKC0tbGctc3VyZmFjZSk7IGZpbGwtb3BhY2l0eTogLjg7IH0KLmxn"
            "LWNoYXJ0LXNlZ3NbZGF0YS1sZy1ob3Zlcl0gLmxnLWNoYXJ0LXNlZzpub3QoW2RhdGEtbGctYWN0"
            "aXZlXSkgeyBvcGFjaXR5OiAuNDU7IH0KLmxnLWNoYXJ0LXNlZyB7IHRyYW5zaXRpb246IG9wYWNp"
            "dHkgdmFyKC0tbGctZHVyLXF1aWNrKSB2YXIoLS1sZy1lYXNlLW91dCk7IH0KLmxnLWNoYXJ0LWNl"
            "bnRlciB7IGZvbnQtc2l6ZTogMjBweDsgZm9udC13ZWlnaHQ6IDYwMDsgZmlsbDogdmFyKC0tbGct"
            "dGV4dCk7IH0KLmxnLWNoYXJ0LXRyYWNrIHsgZmlsbDogdmFyKC0tbGctbGluZS0yKTsgfQoubGct"
            "Y2hhcnQtbWV0ZXItdmFsdWUgeyBmb250LXNpemU6IDI0cHg7IGZvbnQtd2VpZ2h0OiA2MDA7IGZp"
            "bGw6IHZhcigtLWxnLXRleHQpOyB9Ci5sZy1jaGFydC1tZXRlci1sYWJlbCB7IGZvbnQtc2l6ZTog"
            "MTFweDsgZmlsbDogdmFyKC0tbGctbXV0ZWQpOyB9Ci5sZy1jaGFydC1sZWdlbmQgeyBkaXNwbGF5"
            "OiBmbGV4OyBmbGV4LXdyYXA6IHdyYXA7IGdhcDogNHB4IHZhcigtLWxnLXNwYWNlLW0pOyBtYXJn"
            "aW4tYm90dG9tOiB2YXIoLS1sZy1zcGFjZS1zKTsgY29sb3I6IHZhcigtLWxnLXRleHQpOyB9Ci5s"
            "Zy1jaGFydC1kb251dCA+IC5sZy1jaGFydC1sZWdlbmQgeyBmbGV4LWRpcmVjdGlvbjogY29sdW1u"
            "OyBtYXJnaW46IDA7IH0KLmxnLWNoYXJ0LWtleSB7IGRpc3BsYXk6IGlubGluZS1mbGV4OyBhbGln"
            "bi1pdGVtczogY2VudGVyOyBnYXA6IDZweDsgfQoubGctY2hhcnQta2V5LXZhbHVlIHsgY29sb3I6"
            "IHZhcigtLWxnLW11dGVkKTsgfQoubGctY2hhcnQtZW1wdHkgeyBwb3NpdGlvbjogYWJzb2x1dGU7"
            "IGluc2V0OiAwOyBkaXNwbGF5OiBncmlkOyBwbGFjZS1pdGVtczogY2VudGVyOyBjb2xvcjogdmFy"
            "KC0tbGctbXV0ZWQpOyB9Ci5sZy10b29sdGlwLmxnLWNoYXJ0LXRpcCB7IGZsZXgtZGlyZWN0aW9u"
            "OiBjb2x1bW47IGFsaWduLWl0ZW1zOiBzdHJldGNoOyBnYXA6IDJweDsgZm9udC12YXJpYW50LW51"
            "bWVyaWM6IHRhYnVsYXItbnVtczsgfQoubGctY2hhcnQtdGlwLXggeyBjb2xvcjogdmFyKC0tbGct"
            "bXV0ZWQpOyB9Ci5sZy1jaGFydC10aXAtcm93IHsgZGlzcGxheTogZmxleDsgYWxpZ24taXRlbXM6"
            "IGNlbnRlcjsgZ2FwOiA2cHg7IH0KLmxnLWNoYXJ0LXRpcC12YWx1ZSB7IGZvbnQtd2VpZ2h0OiA2"
            "MDA7IH0KLmxnLWNoYXJ0LXRpcC1uYW1lIHsgY29sb3I6IHZhcigtLWxnLW11dGVkKTsgfQoKLyog"
            "LS0tLSBub3RpZmljYXRpb25zIChMYWRhR2xhc3Mubm90aWZpY2F0aW9ucykgLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0gKi8KLyogVGhlIGJl"
            "bGwgY2FycmllcyBhIGZsb2F0aW5nIC5sZy1jb3VudGVyLiBUaGUgcGFuZWwgaXMgYSBmbG9hdGlu"
            "ZyBwYW5lbCBsaWtlIHRoZSBtZW51cyAodGhlIDIuMCBnbGFzcyBvbgogICB0aGUgc29saWQgc3Vy"
            "ZmFjZSk6IGEgaGVhZGVyLCB0aGVuIHRoZSBpdGVtcyBncm91cGVkIFRvZGF5IC8gRWFybGllci4g"
            "RWFjaCBpdGVtIGhhcyBhIDMgcHggdHlwZSBzdHJpcGUKICAgKC0tbGctc3RyaXBlLCBhcyB0b2Fz"
            "dHMgYW5kIGFsZXJ0cywgaW4gdGhlICotdGV4dCBzdGF0dXMgY29sb3VycyksIGFuIGljb24gaW4g"
            "dGhlIHNhbWUgY29sb3VyLCBpdHMgdGV4dCwgdGhlIHRpbWUgYW5kIGFuIHVucmVhZCBkb3QKICAg"
            "KHVucmVhZCBpcyBhbHNvIHNhaWQgaW4gdGV4dCBhbmQgc2hvd24gYnkgYSBib2xkZXIgdGl0bGUs"
            "IG5ldmVyIGJ5IGNvbG91ciBhbG9uZSkuIEhvdmVyIGFuZCBmb2N1cyB1c2UKICAgdGhlIG1lbnVz"
            "JyAxNiAlIGFjY2VudCBmaWxsLiAqLwoubGctbm90aWZpY2F0aW9ucy1iZWxsIHsgcG9zaXRpb246"
            "IHJlbGF0aXZlOyB9Ci5sZy1ub3RpZmljYXRpb25zIHsgZGlzcGxheTogZmxleDsgZmxleC1kaXJl"
            "Y3Rpb246IGNvbHVtbjsgd2lkdGg6IG1pbigzNjBweCwgY2FsYygxMDB2dyAtIDE2cHgpKTsgbWF4"
            "LWhlaWdodDogbWluKDQ4MHB4LCBjYWxjKDEwMHZoIC0gMTZweCkpOwogICAgICAgICAgICAgICAg"
            "ICAgIHBhZGRpbmc6IDA7IG92ZXJmbG93OiBoaWRkZW47IGJhY2tncm91bmQtY29sb3I6IHZhcigt"
            "LWxnLXN1cmZhY2UpOyB9Ci5sZy1ub3RpZmljYXRpb25zOmZvY3VzIHsgb3V0bGluZTogbm9uZTsg"
            "fQoubGctbm90aWZpY2F0aW9uczpmb2N1cy12aXNpYmxlIHsgb3V0bGluZTogMnB4IHNvbGlkIHZh"
            "cigtLWxnLWFjY2VudCk7IG91dGxpbmUtb2Zmc2V0OiAycHg7IH0KLmxnLW5vdGlmaWNhdGlvbnMt"
            "aGVhZCB7IGRpc3BsYXk6IGZsZXg7IGFsaWduLWl0ZW1zOiBjZW50ZXI7IGdhcDogdmFyKC0tbGct"
            "c3BhY2Utcyk7IGZsZXg6IG5vbmU7CiAgICAgICAgICAgICAgICAgICAgICAgICBwYWRkaW5nOiB2"
            "YXIoLS1sZy1zcGFjZS1zKSB2YXIoLS1sZy1zcGFjZS1zKSB2YXIoLS1sZy1zcGFjZS1zKSB2YXIo"
            "LS1sZy1zcGFjZS1tKTsgYm9yZGVyLWJvdHRvbTogMXB4IHNvbGlkIHZhcigtLWxnLWxpbmUpOyB9"
            "Ci5sZy1ub3RpZmljYXRpb25zLXRpdGxlIHsgbWFyZ2luLXJpZ2h0OiBhdXRvOyBmb250LXdlaWdo"
            "dDogNjAwOyB9Ci5sZy1ub3RpZmljYXRpb25zLW1hcmstYWxsIHsgbWluLWhlaWdodDogMDsgcGFk"
            "ZGluZzogM3B4IDhweDsgZm9udC1zaXplOiB2YXIoLS1sZy1mcy1zbWFsbCk7IGNvbG9yOiB2YXIo"
            "LS1sZy10ZXh0KTsgfSAgIC8qIHRoZSBhY2NlbnQgaXMgdW5kZXIgQUEgb24gdGhlIHBhbmVsICov"
            "Ci5sZy1ub3RpZmljYXRpb25zLW1hcmstYWxsOmhvdmVyOm5vdCg6ZGlzYWJsZWQpIHsgYmFja2dy"
            "b3VuZDogdmFyKC0tbGctZmllbGQpOyB9Ci5sZy1ub3RpZmljYXRpb25zLW1hcmstYWxsOmRpc2Fi"
            "bGVkIHsgY29sb3I6IHZhcigtLWxnLW11dGVkKTsgb3BhY2l0eTogLjc7IGN1cnNvcjogZGVmYXVs"
            "dDsgfQoubGctbm90aWZpY2F0aW9ucy1ib2R5IHsgZmxleDogMSAxIGF1dG87IG1pbi1oZWlnaHQ6"
            "IDA7IG92ZXJmbG93OiBhdXRvOyBvdmVyc2Nyb2xsLWJlaGF2aW9yOiBjb250YWluOyBwYWRkaW5n"
            "OiB2YXIoLS1sZy1zcGFjZS14cyk7IH0KLmxnLW5vdGlmaWNhdGlvbnMtZ3JvdXAgeyBtYXJnaW46"
            "IHZhcigtLWxnLXNwYWNlLXMpIHZhcigtLWxnLXNwYWNlLXMpIHZhcigtLWxnLXNwYWNlLXhzKTsg"
            "Zm9udC1zaXplOiB2YXIoLS1sZy1mcy1sYWJlbCk7IGZvbnQtd2VpZ2h0OiA2MDA7CiAgICAgICAg"
            "ICAgICAgICAgICAgICAgICAgbGV0dGVyLXNwYWNpbmc6IC4wOGVtOyB0ZXh0LXRyYW5zZm9ybTog"
            "dXBwZXJjYXNlOyBjb2xvcjogdmFyKC0tbGctbXV0ZWQpOyB9Ci5sZy1ub3RpZmljYXRpb25zLWdy"
            "b3VwOmZpcnN0LWNoaWxkIHsgbWFyZ2luLXRvcDogdmFyKC0tbGctc3BhY2UteHMpOyB9Ci5sZy1u"
            "b3RpZmljYXRpb25zLWxpc3QgeyBsaXN0LXN0eWxlOiBub25lOyBtYXJnaW46IDA7IHBhZGRpbmc6"
            "IDA7IGRpc3BsYXk6IGdyaWQ7IGdhcDogMnB4OyB9Ci5sZy1ub3RpZmljYXRpb25zLWVtcHR5IHsg"
            "bWFyZ2luOiAwOyBwYWRkaW5nOiB2YXIoLS1sZy1zcGFjZS14bCkgdmFyKC0tbGctc3BhY2UtbSk7"
            "IHRleHQtYWxpZ246IGNlbnRlcjsgY29sb3I6IHZhcigtLWxnLW11dGVkKTsgfQoubGctbm90aWZp"
            "Y2F0aW9uIHsgLS1sZy1zdHJpcGU6IHZhcigtLWxnLWFjY2VudCk7IHBvc2l0aW9uOiByZWxhdGl2"
            "ZTsgZGlzcGxheTogZmxleDsgYWxpZ24taXRlbXM6IGZsZXgtc3RhcnQ7IGJvcmRlci1yYWRpdXM6"
            "IHZhcigtLWxnLXJhZGl1cy1jb250cm9sKTsKICAgICAgICAgICAgICAgICAgIHRyYW5zaXRpb246"
            "IGJhY2tncm91bmQtY29sb3IgdmFyKC0tbGctZHVyLXF1aWNrKSB2YXIoLS1sZy1lYXNlLW91dCk7"
            "IH0KLmxnLW5vdGlmaWNhdGlvbjo6YmVmb3JlIHsgY29udGVudDogIiI7IHBvc2l0aW9uOiBhYnNv"
            "bHV0ZTsgaW5zZXQ6IDdweCBhdXRvIDdweCAwOyB3aWR0aDogM3B4OyBib3JkZXItcmFkaXVzOiAy"
            "cHg7IGJhY2tncm91bmQ6IHZhcigtLWxnLXN0cmlwZSk7IHBvaW50ZXItZXZlbnRzOiBub25lOyB9"
            "Ci8qIFRoZSAqLXRleHQgc3RhdHVzIGNvbG91cnM6IHRoZXkga2VlcCAzOjEgb24gdGhlIGZvY3Vz"
            "ZWQgZmlsbCwgd2hlcmUgdGhlIHBsYWluIG9uZXMgZG9uJ3QuICovCi5sZy1ub3RpZmljYXRpb24u"
            "bGctb2sgeyAtLWxnLXN0cmlwZTogdmFyKC0tbGctb2stdGV4dCk7IH0gLmxnLW5vdGlmaWNhdGlv"
            "bi5sZy13YXJuIHsgLS1sZy1zdHJpcGU6IHZhcigtLWxnLXdhcm4tdGV4dCk7IH0gLmxnLW5vdGlm"
            "aWNhdGlvbi5sZy1iYWQgeyAtLWxnLXN0cmlwZTogdmFyKC0tbGctYmFkLXRleHQpOyB9Ci5sZy1u"
            "b3RpZmljYXRpb246aXMoOmhvdmVyLCA6Zm9jdXMtd2l0aGluKSB7IGJhY2tncm91bmQ6IGNvbG9y"
            "LW1peChpbiBzcmdiLCB2YXIoLS1sZy1hY2NlbnQpIDE2JSwgdHJhbnNwYXJlbnQpOyB9Ci8qIE11"
            "dGVkIGlzIHVuZGVyIEFBIG9uIHRoYXQgZmlsbCBpbiBkYXJrOiB0aGUgZGVzY3JpcHRpb24gYW5k"
            "IHRpbWUgdGFrZSB0aGUgdGV4dCBjb2xvdXIgdGhlcmUuICovCi5sZy1ub3RpZmljYXRpb246aXMo"
            "OmhvdmVyLCA6Zm9jdXMtd2l0aGluKSA6aXMoLmxnLW5vdGlmaWNhdGlvbi1kZXNjLCAubGctbm90"
            "aWZpY2F0aW9uLXRpbWUpIHsgY29sb3I6IHZhcigtLWxnLXRleHQpOyB9Ci5sZy1ub3RpZmljYXRp"
            "b24gLmxnLW5vdGlmaWNhdGlvbi1tYWluIHsgZmxleDogMSAxIGF1dG87IG1pbi13aWR0aDogMDsg"
            "ZGlzcGxheTogZmxleDsgYWxpZ24taXRlbXM6IGZsZXgtc3RhcnQ7IGdhcDogdmFyKC0tbGctc3Bh"
            "Y2Utcyk7IG1hcmdpbjogMDsKICAgIHBhZGRpbmc6IDhweCA0cHggOHB4IDEycHg7IGJvcmRlcjog"
            "MDsgYm9yZGVyLXJhZGl1czogdmFyKC0tbGctcmFkaXVzLWNvbnRyb2wpOyBiYWNrZ3JvdW5kOiB0"
            "cmFuc3BhcmVudDsgY29sb3I6IHZhcigtLWxnLXRleHQpOwogICAgZm9udDogaW5oZXJpdDsgdGV4"
            "dC1hbGlnbjogbGVmdDsgdGV4dC1kZWNvcmF0aW9uOiBub25lOyBjdXJzb3I6IHBvaW50ZXI7IH0K"
            "LmxnLW5vdGlmaWNhdGlvbiAubGctbm90aWZpY2F0aW9uLW1haW46Zm9jdXMgeyBvdXRsaW5lOiBu"
            "b25lOyB9Ci5sZy1ub3RpZmljYXRpb24gLmxnLW5vdGlmaWNhdGlvbi1tYWluOmZvY3VzLXZpc2li"
            "bGUgeyBvdXRsaW5lOiAycHggc29saWQgdmFyKC0tbGctYWNjZW50KTsgb3V0bGluZS1vZmZzZXQ6"
            "IC0ycHg7IH0KLmxnLW5vdGlmaWNhdGlvbi1pY29uIHsgZmxleDogbm9uZTsgZGlzcGxheTogaW5s"
            "aW5lLWZsZXg7IHBhZGRpbmctdG9wOiAxcHg7IGNvbG9yOiB2YXIoLS1sZy1zdHJpcGUpOyB9Ci5s"
            "Zy1ub3RpZmljYXRpb24taWNvbiA+IC5sZy1pY29uIHsgd2lkdGg6IDE2cHg7IGhlaWdodDogMTZw"
            "eDsgfQoubGctbm90aWZpY2F0aW9uLXRleHQgeyBmbGV4OiAxIDEgYXV0bzsgbWluLXdpZHRoOiAw"
            "OyBkaXNwbGF5OiBncmlkOyBnYXA6IDFweDsgb3ZlcmZsb3ctd3JhcDogYW55d2hlcmU7IH0KLmxn"
            "LW5vdGlmaWNhdGlvbi10aXRsZSB7IGZvbnQtd2VpZ2h0OiA1MDA7IH0KLmxnLW5vdGlmaWNhdGlv"
            "bltkYXRhLWxnLXVucmVhZF0gLmxnLW5vdGlmaWNhdGlvbi10aXRsZSB7IGZvbnQtd2VpZ2h0OiA2"
            "NTA7IH0KLmxnLW5vdGlmaWNhdGlvbi1kZXNjLCAubGctbm90aWZpY2F0aW9uLXRpbWUgeyBjb2xv"
            "cjogdmFyKC0tbGctbXV0ZWQpOyBmb250LXNpemU6IHZhcigtLWxnLWZzLXNtYWxsKTsgfQoubGct"
            "bm90aWZpY2F0aW9uLWRvdCB7IGZsZXg6IG5vbmU7IHdpZHRoOiA4cHg7IGhlaWdodDogOHB4OyBt"
            "YXJnaW46IDVweCAycHggMCAwOyBib3JkZXItcmFkaXVzOiA1MCU7IGJhY2tncm91bmQ6IHZhcigt"
            "LWxnLWFjY2VudCk7IH0KLmxnLW5vdGlmaWNhdGlvbi1yZW1vdmUgeyBmbGV4OiBub25lOyBkaXNw"
            "bGF5OiBpbmxpbmUtZ3JpZDsgcGxhY2UtaXRlbXM6IGNlbnRlcjsgd2lkdGg6IDI0cHg7IGhlaWdo"
            "dDogMjRweDsgbWFyZ2luOiA2cHggNHB4IDAgMDsgcGFkZGluZzogMDsgYm9yZGVyOiAwOwogICAg"
            "ICAgICAgICAgICAgICAgICAgICAgIGJvcmRlci1yYWRpdXM6IHZhcigtLWxnLXJhZGl1cy1zbWFs"
            "bCk7IGJhY2tncm91bmQ6IHRyYW5zcGFyZW50OyBjb2xvcjogdmFyKC0tbGctbXV0ZWQpOyBjdXJz"
            "b3I6IHBvaW50ZXI7CiAgICAgICAgICAgICAgICAgICAgICAgICAgdHJhbnNpdGlvbjogYmFja2dy"
            "b3VuZC1jb2xvciB2YXIoLS1sZy1kdXItcXVpY2spLCBjb2xvciB2YXIoLS1sZy1kdXItcXVpY2sp"
            "OyB9Ci5sZy1ub3RpZmljYXRpb24tcmVtb3ZlID4gLmxnLWljb24geyB3aWR0aDogMTRweDsgaGVp"
            "Z2h0OiAxNHB4OyB9Ci5sZy1ub3RpZmljYXRpb24tcmVtb3ZlOmhvdmVyIHsgYmFja2dyb3VuZDog"
            "dmFyKC0tbGctZmllbGQpOyBjb2xvcjogdmFyKC0tbGctdGV4dCk7IH0KLmxnLW5vdGlmaWNhdGlv"
            "bi1yZW1vdmU6Zm9jdXMtdmlzaWJsZSB7IG91dGxpbmU6IDJweCBzb2xpZCB2YXIoLS1sZy1hY2Nl"
            "bnQpOyBvdXRsaW5lLW9mZnNldDogLTJweDsgY29sb3I6IHZhcigtLWxnLXRleHQpOyB9CkBtZWRp"
            "YSAocG9pbnRlcjogY29hcnNlKSB7CiAgLmxnLW5vdGlmaWNhdGlvbiAubGctbm90aWZpY2F0aW9u"
            "LW1haW4geyBtaW4taGVpZ2h0OiB2YXIoLS1sZy10b3VjaCk7IH0KICAubGctbm90aWZpY2F0aW9u"
            "LXJlbW92ZSB7IHdpZHRoOiB2YXIoLS1sZy10b3VjaCk7IGhlaWdodDogdmFyKC0tbGctdG91Y2gp"
            "OyBtYXJnaW46IDA7IH0KfQoKLyogLS0tLSAyLjMgc2hhcmVkIHBhcnRzOiBhYm91dCwgZmlyc3Qt"
            "cnVuLCBzZXR0aW5ncywgc2V2ZXJpdHksIHN0YXRlIChDU1Mgb25seSkgLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tICovCi8qIEFib3V0IC8gV2hhdCdzIG5ldy4gUHV0IGl0IGluIGEgY2FyZCBvciBh"
            "IG1vZGFsOyB0aGUgYXBwIGZpbGxzIHRoZSB2ZXJzaW9uIGZyb20gaXRzIHNpbmdsZSBzb3VyY2UK"
            "ICAgKHBhY2thZ2UuanNvbiwgVkVSU0lPTiwgSW5mby5wbGlzdCkgc28gaXQgbWF0Y2hlcyB0aGUg"
            "UkVBRE1FIGFuZCBDSEFOR0VMT0cuCiAgIDxzZWN0aW9uIGNsYXNzPSJsZy1jYXJkIGxnLWFib3V0"
            "IiBhcmlhLWxhYmVsbGVkYnk9ImFib3V0LW5hbWUiPgogICAgIDxkaXYgY2xhc3M9ImxnLWFib3V0"
            "LWhlYWQiPjxzcGFuIGNsYXNzPSJsZy1tYXJrIj48c3ZnIGNsYXNzPSJsZy1pY29uIiBhcmlhLWhp"
            "ZGRlbj0idHJ1ZSI+4oCmPC9zdmc+PC9zcGFuPgogICAgICAgPGRpdj48aDIgY2xhc3M9ImxnLWFi"
            "b3V0LW5hbWUiIGlkPSJhYm91dC1uYW1lIj5BcHA8L2gyPjxwIGNsYXNzPSJsZy1hYm91dC12ZXJz"
            "aW9uIj5WZXJzaW9uIDEuNC4wPC9wPjwvZGl2PjwvZGl2PgogICAgIDxwIGNsYXNzPSJsZy1hYm91"
            "dC10ZXh0Ij5PbmUgbGluZSBvbiB3aGF0IHRoZSBhcHAgaXMuPC9wPgogICAgIDxkaXYgY2xhc3M9"
            "ImxnLWFib3V0LW5ldyI+PGgzIGNsYXNzPSJsZy1hYm91dC1uZXctdGl0bGUiPldoYXQncyBuZXcg"
            "aW4gMS40LjA8L2gzPjx1bD48bGk+4oCmPC9saT48L3VsPjwvZGl2PgogICAgIDx1bCBjbGFzcz0i"
            "bGctYWJvdXQtbGlua3MiPjxsaT48YSBocmVmPSJSRUFETUUubWQiPlJFQURNRTwvYT48L2xpPjxs"
            "aT48YSBocmVmPSJDSEFOR0VMT0cubWQiPkNoYW5nZWxvZzwvYT48L2xpPjxsaT48YSBocmVmPSJM"
            "SUNFTlNFIj5MaWNlbmNlPC9hPjwvbGk+PC91bD4KICAgPC9zZWN0aW9uPiAqLwoubGctYWJvdXQg"
            "eyBkaXNwbGF5OiBncmlkOyBnYXA6IHZhcigtLWxnLXNwYWNlLW0pOyBtYXgtd2lkdGg6IDU2MHB4"
            "OyB9Ci5sZy1hYm91dC1oZWFkIHsgZGlzcGxheTogZmxleDsgYWxpZ24taXRlbXM6IGNlbnRlcjsg"
            "Z2FwOiB2YXIoLS1sZy1zcGFjZS1tKTsgbWluLXdpZHRoOiAwOyB9Ci5sZy1hYm91dC1oZWFkID4g"
            "LmxnLW1hcmsgeyB3aWR0aDogNDhweDsgaGVpZ2h0OiA0OHB4OyBib3JkZXItcmFkaXVzOiB2YXIo"
            "LS1sZy1yYWRpdXMtY2FyZCk7IH0KLmxnLWFib3V0LWhlYWQgPiAubGctbWFyayA+IC5sZy1pY29u"
            "IHsgd2lkdGg6IDI0cHg7IGhlaWdodDogMjRweDsgfQoubGctYWJvdXQtbmFtZSB7IG1hcmdpbjog"
            "MDsgZm9udC1zaXplOiB2YXIoLS1sZy1mcy1zdWJ0aXRsZSk7IGZvbnQtd2VpZ2h0OiA2MDA7IGxl"
            "dHRlci1zcGFjaW5nOiAtLjAxZW07IH0KLmxnLWFib3V0LXZlcnNpb24geyBtYXJnaW46IDA7IGNv"
            "bG9yOiB2YXIoLS1sZy1tdXRlZCk7IGZvbnQtc2l6ZTogdmFyKC0tbGctZnMtc21hbGwpOyBmb250"
            "LXZhcmlhbnQtbnVtZXJpYzogdGFidWxhci1udW1zOyB9Ci5sZy1hYm91dC10ZXh0IHsgbWFyZ2lu"
            "OiAwOyBjb2xvcjogdmFyKC0tbGctbXV0ZWQpOyB9Ci5sZy1hYm91dC1uZXcgeyBkaXNwbGF5OiBn"
            "cmlkOyBnYXA6IHZhcigtLWxnLXNwYWNlLXhzKTsgfQoubGctYWJvdXQtbmV3LXRpdGxlIHsgbWFy"
            "Z2luOiAwOyBmb250LXNpemU6IHZhcigtLWxnLWZzLWxhYmVsKTsgZm9udC13ZWlnaHQ6IDYwMDsg"
            "bGV0dGVyLXNwYWNpbmc6IC4wOGVtOyB0ZXh0LXRyYW5zZm9ybTogdXBwZXJjYXNlOyBjb2xvcjog"
            "dmFyKC0tbGctbXV0ZWQpOyB9Ci5sZy1hYm91dC1uZXcgdWwgeyBtYXJnaW46IDA7IHBhZGRpbmct"
            "bGVmdDogMS4yZW07IGRpc3BsYXk6IGdyaWQ7IGdhcDogdmFyKC0tbGctc3BhY2UteHhzKTsgfQou"
            "bGctYWJvdXQtbmV3IGxpOjptYXJrZXIgeyBjb2xvcjogdmFyKC0tbGctYWNjZW50KTsgfQoubGct"
            "YWJvdXQtbGlua3MgeyBkaXNwbGF5OiBmbGV4OyBmbGV4LXdyYXA6IHdyYXA7IGdhcDogdmFyKC0t"
            "bGctc3BhY2UteHhzKSB2YXIoLS1sZy1zcGFjZS1tKTsgbGlzdC1zdHlsZTogbm9uZTsgbWFyZ2lu"
            "OiAwOyBwYWRkaW5nOiB2YXIoLS1sZy1zcGFjZS1zKSAwIDA7CiAgICAgICAgICAgICAgICAgIGJv"
            "cmRlci10b3A6IDFweCBzb2xpZCB2YXIoLS1sZy1saW5lKTsgfQoubGctYWJvdXQtbGlua3MgYSB7"
            "IGRpc3BsYXk6IGlubGluZS1mbGV4OyBhbGlnbi1pdGVtczogY2VudGVyOyBnYXA6IHZhcigtLWxn"
            "LXNwYWNlLXh4cyk7IG1pbi1oZWlnaHQ6IDI4cHg7IH0KCi8qIEZpcnN0LXJ1bjogYSBzaG9ydCB3"
            "ZWxjb21lLCB1cCB0byB0aHJlZSBudW1iZXJlZCBzdGVwcywgYW5kIG9uZSBwcmltYXJ5ICJHZXQg"
            "c3RhcnRlZCIgKHRoZSBhcHAKICAgc3RvcmVzIHRoYXQgaXQgd2FzIHNlZW4sIGUuZy4gaW4gbG9j"
            "YWxTdG9yYWdlIGluc2lkZSB0cnkvY2F0Y2gsIGFuZCBkb2Vzbid0IHNob3cgaXQgYWdhaW4pLgog"
            "ICA8c2VjdGlvbiBjbGFzcz0ibGctY2FyZCBsZy1maXJzdHJ1biIgYXJpYS1sYWJlbGxlZGJ5PSJm"
            "ci10aXRsZSI+PGgyIGNsYXNzPSJsZy1maXJzdHJ1bi10aXRsZSIgaWQ9ImZyLXRpdGxlIj5XZWxj"
            "b21lIHRvIEFwcDwvaDI+CiAgICAgPHAgY2xhc3M9ImxnLWZpcnN0cnVuLXRleHQiPuKApjwvcD4K"
            "ICAgICA8b2wgY2xhc3M9ImxnLWZpcnN0cnVuLXN0ZXBzIiByb2xlPSJsaXN0Ij48bGk+PHN0cm9u"
            "Zz5BZGQgYSB0YXJnZXQ8L3N0cm9uZz48c3Bhbj7igKY8L3NwYW4+PC9saT7igKY8L29sPgogICAg"
            "IDxkaXYgY2xhc3M9ImxnLWZpcnN0cnVuLWFjdGlvbnMiPjxidXR0b24gdHlwZT0iYnV0dG9uIiBj"
            "bGFzcz0ibGctYnRuIGxnLWJ0bi1wcmltYXJ5Ij5HZXQgc3RhcnRlZDwvYnV0dG9uPjwvZGl2Pjwv"
            "c2VjdGlvbj4KICAgcm9sZT0ibGlzdCIga2VlcHMgdGhlIGxpc3QgcmVhZCBhcyBvbmUgaW4gU2Fm"
            "YXJpLCB3aGljaCBkcm9wcyBpdCB3aXRoIGxpc3Qtc3R5bGU6IG5vbmUuICovCi5sZy1maXJzdHJ1"
            "biB7IGRpc3BsYXk6IGdyaWQ7IGdhcDogdmFyKC0tbGctc3BhY2UtbSk7IG1heC13aWR0aDogNTIw"
            "cHg7IH0KLmxnLWZpcnN0cnVuLXRpdGxlIHsgbWFyZ2luOiAwOyBmb250LXNpemU6IHZhcigtLWxn"
            "LWZzLXRpdGxlKTsgZm9udC13ZWlnaHQ6IDYwMDsgbGV0dGVyLXNwYWNpbmc6IC0uMDFlbTsgfQou"
            "bGctZmlyc3RydW4tdGV4dCB7IG1hcmdpbjogMDsgY29sb3I6IHZhcigtLWxnLW11dGVkKTsgfQou"
            "bGctZmlyc3RydW4tc3RlcHMgeyBsaXN0LXN0eWxlOiBub25lOyBjb3VudGVyLXJlc2V0OiBsZy1m"
            "aXJzdHJ1bjsgbWFyZ2luOiAwOyBwYWRkaW5nOiAwOyBkaXNwbGF5OiBncmlkOyBnYXA6IHZhcigt"
            "LWxnLXNwYWNlLXMpOyB9Ci5sZy1maXJzdHJ1bi1zdGVwcyA+IGxpIHsgY291bnRlci1pbmNyZW1l"
            "bnQ6IGxnLWZpcnN0cnVuOyBkaXNwbGF5OiBncmlkOyBncmlkLXRlbXBsYXRlLWNvbHVtbnM6IDI0"
            "cHggbWlubWF4KDAsIDFmcik7IGNvbHVtbi1nYXA6IHZhcigtLWxnLXNwYWNlLXMpOyBhbGlnbi1p"
            "dGVtczogc3RhcnQ7IH0KLmxnLWZpcnN0cnVuLXN0ZXBzID4gbGk6OmJlZm9yZSB7IGNvbnRlbnQ6"
            "IGNvdW50ZXIobGctZmlyc3RydW4pOyBncmlkLXJvdzogc3BhbiAyOyBkaXNwbGF5OiBncmlkOyBw"
            "bGFjZS1pdGVtczogY2VudGVyOyB3aWR0aDogMjRweDsgaGVpZ2h0OiAyNHB4OyBib3JkZXItcmFk"
            "aXVzOiA1MCU7CiAgICBmb250LXNpemU6IHZhcigtLWxnLWZzLXNtYWxsKTsgZm9udC13ZWlnaHQ6"
            "IDYwMDsgZm9udC12YXJpYW50LW51bWVyaWM6IHRhYnVsYXItbnVtczsgY29sb3I6IHZhcigtLWxn"
            "LXRleHQpOwogICAgYmFja2dyb3VuZDogY29sb3ItbWl4KGluIHNyZ2IsIHZhcigtLWxnLWFjY2Vu"
            "dCkgMTQlLCB0cmFuc3BhcmVudCk7IGJveC1zaGFkb3c6IGluc2V0IDAgMCAwIDFweCBjb2xvci1t"
            "aXgoaW4gc3JnYiwgdmFyKC0tbGctYWNjZW50KSAzMCUsIHRyYW5zcGFyZW50KTsgfQoubGctZmly"
            "c3RydW4tc3RlcHMgPiBsaSA+IHN0cm9uZyB7IGRpc3BsYXk6IGJsb2NrOyBmb250LXdlaWdodDog"
            "NjAwOyBwYWRkaW5nLXRvcDogMnB4OyB9Ci5sZy1maXJzdHJ1bi1zdGVwcyA+IGxpID4gc3BhbiB7"
            "IGNvbG9yOiB2YXIoLS1sZy1tdXRlZCk7IGZvbnQtc2l6ZTogdmFyKC0tbGctZnMtc21hbGwpOyB9"
            "Ci5sZy1maXJzdHJ1bi1hY3Rpb25zIHsgZGlzcGxheTogZmxleDsgZmxleC13cmFwOiB3cmFwOyBq"
            "dXN0aWZ5LWNvbnRlbnQ6IGZsZXgtZW5kOyBnYXA6IHZhcigtLWxnLXNwYWNlLXMpOyB9CgovKiBT"
            "ZXR0aW5nczogc2VjdGlvbnMgd2l0aCBhIGhlYWRpbmcsIHJvd3Mgd2l0aCBsYWJlbCArIGRlc2Ny"
            "aXB0aW9uIG9uIHRoZSBsZWZ0IGFuZCB0aGUgY29udHJvbAogICAoLmxnLXRvZ2dsZSwgLmxnLXNl"
            "bGVjdCwgLmxnLXN0ZXBwZXIsIC5sZy1zZWdtZW50ZWQsIGEgYnV0dG9uKSBvbiB0aGUgcmlnaHQu"
            "IEluIGEgcGFuZWwgdW5kZXIgNDgwIHB4CiAgIHRoZSBjb250cm9sIGRyb3BzIHVuZGVyIHRoZSB0"
            "ZXh0LCBleGNlcHQgYSBsb25lIHN3aXRjaCwgd2hpY2ggc3RheXMgYXQgdGhlIGVuZCBvZiBpdHMg"
            "cm93LiBUaGUgbGFzdAogICByb3cgb2YgYSBzZWN0aW9uIGNhbiBiZSAubGctc2V0dGluZ3MtcmVz"
            "ZXQgKGEgcXVpZXQgcmVzZXQgd2l0aCBhIGRhbmdlciBidXR0b24pLiBMYWJlbCB0aGUgY29udHJv"
            "bDoKICAgPGxhYmVsIGZvcj4gb24gLmxnLXNldHRpbmdzLWxhYmVsLCBvciBhcmlhLWxhYmVsIHBs"
            "dXMgYXJpYS1kZXNjcmliZWRieSBwb2ludGluZyBhdCB0aGUgZGVzY3JpcHRpb24uCiAgIDxkaXYg"
            "Y2xhc3M9ImxnLXNldHRpbmdzIj48c2VjdGlvbiBjbGFzcz0ibGctY2FyZCBsZy1zZXR0aW5ncy1z"
            "ZWN0aW9uIiBhcmlhLWxhYmVsbGVkYnk9InMtbG9vayI+CiAgICAgPGgyIGNsYXNzPSJsZy1zZXR0"
            "aW5ncy1oZWFkaW5nIiBpZD0icy1sb29rIj5BcHBlYXJhbmNlPC9oMj4KICAgICA8ZGl2IGNsYXNz"
            "PSJsZy1zZXR0aW5ncy1yb3ciPjxkaXYgY2xhc3M9ImxnLXNldHRpbmdzLXRleHQiPjxsYWJlbCBj"
            "bGFzcz0ibGctc2V0dGluZ3MtbGFiZWwiIGZvcj0idGhlbWUiPlRoZW1lPC9sYWJlbD4KICAgICAg"
            "IDxzcGFuIGNsYXNzPSJsZy1zZXR0aW5ncy1kZXNjIiBpZD0idGhlbWUtZCI+4oCmPC9zcGFuPjwv"
            "ZGl2PgogICAgICAgPGRpdiBjbGFzcz0ibGctc2V0dGluZ3MtY29udHJvbCI+PHNlbGVjdCBjbGFz"
            "cz0ibGctc2VsZWN0IiBpZD0idGhlbWUiIGFyaWEtZGVzY3JpYmVkYnk9InRoZW1lLWQiPuKApjwv"
            "c2VsZWN0PjwvZGl2PjwvZGl2PgogICA8L3NlY3Rpb24+PC9kaXY+ICovCi5sZy1zZXR0aW5ncyB7"
            "IGNvbnRhaW5lcjogbGctc2V0dGluZ3MgLyBpbmxpbmUtc2l6ZTsgZGlzcGxheTogZ3JpZDsgZ3Jp"
            "ZC10ZW1wbGF0ZS1jb2x1bW5zOiBtaW5tYXgoMCwgMWZyKTsgZ2FwOiB2YXIoLS1sZy1zcGFjZS1t"
            "KTsgfQoubGctc2V0dGluZ3Mtc2VjdGlvbiB7IGRpc3BsYXk6IGdyaWQ7IGdyaWQtdGVtcGxhdGUt"
            "Y29sdW1uczogbWlubWF4KDAsIDFmcik7IH0KLmxnLXNldHRpbmdzLWhlYWRpbmcgeyBtYXJnaW46"
            "IDAgMCB2YXIoLS1sZy1zcGFjZS14eHMpOyBmb250LXNpemU6IHZhcigtLWxnLWZzLWxhYmVsKTsg"
            "Zm9udC13ZWlnaHQ6IDYwMDsgbGV0dGVyLXNwYWNpbmc6IC4wOGVtOyB0ZXh0LXRyYW5zZm9ybTog"
            "dXBwZXJjYXNlOyBjb2xvcjogdmFyKC0tbGctbXV0ZWQpOyB9Ci5sZy1zZXR0aW5ncy1yb3cgeyBk"
            "aXNwbGF5OiBmbGV4OyBhbGlnbi1pdGVtczogY2VudGVyOyBqdXN0aWZ5LWNvbnRlbnQ6IHNwYWNl"
            "LWJldHdlZW47IGdhcDogdmFyKC0tbGctc3BhY2UteHMpIHZhcigtLWxnLXNwYWNlLW0pOyBwYWRk"
            "aW5nOiB2YXIoLS1sZy1zcGFjZS1zKSAwOyBtaW4taGVpZ2h0OiA0NHB4OyB9Ci5sZy1zZXR0aW5n"
            "cy1yb3cgKyAubGctc2V0dGluZ3Mtcm93IHsgYm94LXNoYWRvdzogaW5zZXQgMCAxcHggMCB2YXIo"
            "LS1sZy1saW5lKTsgfQoubGctc2V0dGluZ3MtdGV4dCB7IGZsZXg6IDEgMSBhdXRvOyBtaW4td2lk"
            "dGg6IDA7IGRpc3BsYXk6IGdyaWQ7IGdhcDogMXB4OyBvdmVyZmxvdy13cmFwOiBhbnl3aGVyZTsg"
            "fQoubGctc2V0dGluZ3MtbGFiZWwgeyBmb250LXdlaWdodDogNTAwOyBjb2xvcjogdmFyKC0tbGct"
            "dGV4dCk7IH0KLmxnLXNldHRpbmdzLWRlc2MgeyBjb2xvcjogdmFyKC0tbGctbXV0ZWQpOyBmb250"
            "LXNpemU6IHZhcigtLWxnLWZzLXNtYWxsKTsgfQoubGctc2V0dGluZ3MtY29udHJvbCB7IGZsZXg6"
            "IDAgMSBhdXRvOyBtaW4td2lkdGg6IDA7IG1heC13aWR0aDogNTUlOyBkaXNwbGF5OiBmbGV4OyBm"
            "bGV4LXdyYXA6IHdyYXA7IGFsaWduLWl0ZW1zOiBjZW50ZXI7IGp1c3RpZnktY29udGVudDogZmxl"
            "eC1lbmQ7IGdhcDogdmFyKC0tbGctc3BhY2UteHMpOyB9Ci5sZy1zZXR0aW5ncy1jb250cm9sID4g"
            "LmxnLXNlbGVjdCB7IHdpZHRoOiBhdXRvOyBtaW4td2lkdGg6IDE1MHB4OyB9Ci5sZy1zZXR0aW5n"
            "cy1yZXNldCB7IG1hcmdpbi10b3A6IHZhcigtLWxnLXNwYWNlLXhzKTsgfQoubGctc2V0dGluZ3Mt"
            "cm93LmxnLXNldHRpbmdzLXJlc2V0IHsgYm94LXNoYWRvdzogaW5zZXQgMCAxcHggMCB2YXIoLS1s"
            "Zy1saW5lLTIpOyB9CkBjb250YWluZXIgbGctc2V0dGluZ3MgKG1heC13aWR0aDogNDgwcHgpIHsK"
            "ICAubGctc2V0dGluZ3Mtcm93Om5vdCg6aGFzKD4gLmxnLXNldHRpbmdzLWNvbnRyb2wgPiAubGct"
            "dG9nZ2xlOm9ubHktY2hpbGQpKSB7IGZsZXgtZGlyZWN0aW9uOiBjb2x1bW47IGFsaWduLWl0ZW1z"
            "OiBzdHJldGNoOyB9CiAgLmxnLXNldHRpbmdzLXJvdzpub3QoOmhhcyg+IC5sZy1zZXR0aW5ncy1j"
            "b250cm9sID4gLmxnLXRvZ2dsZTpvbmx5LWNoaWxkKSkgPiAubGctc2V0dGluZ3MtY29udHJvbCB7"
            "IG1heC13aWR0aDogbm9uZTsganVzdGlmeS1jb250ZW50OiBmbGV4LXN0YXJ0OyB9CiAgLmxnLXNl"
            "dHRpbmdzLXJvdzpub3QoOmhhcyg+IC5sZy1zZXR0aW5ncy1jb250cm9sID4gLmxnLXRvZ2dsZTpv"
            "bmx5LWNoaWxkKSkgPiAubGctc2V0dGluZ3MtY29udHJvbCA+IC5sZy1zZWxlY3QgeyB3aWR0aDog"
            "MTAwJTsgfQp9CgovKiBTZXZlcml0eSBiYWRnZXM6IHRoZSBsZXZlbCBpbiBhbiBpY29uIEFORCBh"
            "IHdvcmQgKG5ldmVyIGNvbG91ciBhbG9uZSksIGluIHRoZSB0b2FzdCBhbmQgbm90aWZpY2F0aW9u"
            "CiAgIGNvbG91cnMgYW5kIGljb25zOiBvayAoY2hlY2stY2lyY2xlKSwgaW5mbyAoaW5mbyksIHdh"
            "cm4gKGFsZXJ0KSwgY3JpdGljYWwgKHRoZSBiYWQgISBpbiBhIGNpcmNsZSkuCiAgIENyaXRpY2Fs"
            "IGlzIHRoZSBiYWQgdG9uZSB3aXRoIGEgc3Ryb25nZXIgZmlsbCBhbmQgb3V0bGluZS4KICAgPHNw"
            "YW4gY2xhc3M9ImxnLXNldmVyaXR5IGxnLXNldmVyaXR5LWNyaXRpY2FsIj48c3ZnIGNsYXNzPSJs"
            "Zy1pY29uIiB2aWV3Qm94PSIwIDAgMjQgMjQiIGFyaWEtaGlkZGVuPSJ0cnVlIj4KICAgICA8Y2ly"
            "Y2xlIGN4PSIxMiIgY3k9IjEyIiByPSI5Ii8+PHBhdGggZD0iTTEyIDcuNXY1LjVNMTIgMTYuNXYu"
            "MDEiLz48L3N2Zz5Dcml0aWNhbDwvc3Bhbj4gKi8KLmxnLXNldmVyaXR5IHsgLS1sZy10b25lOiB2"
            "YXIoLS1sZy1tdXRlZCk7IGRpc3BsYXk6IGlubGluZS1mbGV4OyBhbGlnbi1pdGVtczogY2VudGVy"
            "OyBnYXA6IDRweDsgZmxleDogbm9uZTsgd2hpdGUtc3BhY2U6IG5vd3JhcDsKICAgICAgICAgICAg"
            "ICAgZm9udC1zaXplOiB2YXIoLS1sZy1mcy1zbWFsbCk7IGZvbnQtd2VpZ2h0OiA2MDA7IGxpbmUt"
            "aGVpZ2h0OiAxLjU7IHBhZGRpbmc6IDAgN3B4IDAgNXB4OyBib3JkZXItcmFkaXVzOiB2YXIoLS1s"
            "Zy1yYWRpdXMtc21hbGwpOwogICAgICAgICAgICAgICBjb2xvcjogdmFyKC0tbGctdGV4dCk7IGJh"
            "Y2tncm91bmQ6IGNvbG9yLW1peChpbiBzcmdiLCB2YXIoLS1sZy10b25lKSAxMiUsIHRyYW5zcGFy"
            "ZW50KTsKICAgICAgICAgICAgICAgYm94LXNoYWRvdzogaW5zZXQgMCAwIDAgMXB4IGNvbG9yLW1p"
            "eChpbiBzcmdiLCB2YXIoLS1sZy10b25lKSAyNiUsIHRyYW5zcGFyZW50KTsgfQoubGctc2V2ZXJp"
            "dHkgPiAubGctaWNvbiB7IHdpZHRoOiAxM3B4OyBoZWlnaHQ6IDEzcHg7IHZlcnRpY2FsLWFsaWdu"
            "OiAwOyBjb2xvcjogdmFyKC0tbGctc2V2ZXJpdHktaWNvbiwgY3VycmVudENvbG9yKTsgfQoubGct"
            "c2V2ZXJpdHktb2sgICB7IC0tbGctdG9uZTogdmFyKC0tbGctb2spOyAgIGNvbG9yOiB2YXIoLS1s"
            "Zy1vay10ZXh0KTsgfQoubGctc2V2ZXJpdHktaW5mbyB7IC0tbGctdG9uZTogdmFyKC0tbGctYWNj"
            "ZW50KTsgLS1sZy1zZXZlcml0eS1pY29uOiB2YXIoLS1sZy1hY2NlbnQpOyBjb2xvcjogdmFyKC0t"
            "bGctdGV4dCk7IH0KLmxnLXNldmVyaXR5LXdhcm4geyAtLWxnLXRvbmU6IHZhcigtLWxnLXdhcm4p"
            "OyBjb2xvcjogdmFyKC0tbGctd2Fybi10ZXh0KTsgfQoubGctc2V2ZXJpdHktY3JpdGljYWwgeyAt"
            "LWxnLXRvbmU6IHZhcigtLWxnLWJhZCk7IGNvbG9yOiB2YXIoLS1sZy1iYWQtdGV4dCk7IGZvbnQt"
            "d2VpZ2h0OiA3MDA7CiAgICAgICAgICAgICAgICAgICAgICAgIGJhY2tncm91bmQ6IGNvbG9yLW1p"
            "eChpbiBzcmdiLCB2YXIoLS1sZy1iYWQpIDE2JSwgdHJhbnNwYXJlbnQpOyBib3gtc2hhZG93OiBp"
            "bnNldCAwIDAgMCAxcHggY29sb3ItbWl4KGluIHNyZ2IsIHZhcigtLWxnLWJhZCkgNTUlLCB0cmFu"
            "c3BhcmVudCk7IH0KCi8qIFN0YXRlIGJsb2NrOiB3aGF0IGEgdmlldyBzaG93cyB3aGVuIGl0IGlz"
            "IGVtcHR5LCBsb2FkaW5nLCBmYWlsZWQgb3IgZG9uZS4gQW4gaWNvbiAob3IgYSBzcGlubmVyKQog"
            "ICBpbiBhIHRpbnRlZCBjaXJjbGUsIGEgdGl0bGUsIGEgbGluZSBvZiB0ZXh0IGFuZCBhbiBvcHRp"
            "b25hbCBhY3Rpb24uIFVzZSBpdCBpbnNpZGUgYSBjYXJkLCBhIHRhYmxlCiAgIGNlbGwgb3IgYSBw"
            "YWdlOyAubGctZW1wdHkgKHRoZSBnbGFzcyBwYW5lbCB3aXRoIGEgbGFyZ2UgZ3JhcGhpYykga2Vl"
            "cHMgd29ya2luZyBhcyBiZWZvcmUuCiAgIFJvbGVzOiBsb2FkaW5nIHJvbGU9InN0YXR1cyIgYXJp"
            "YS1saXZlPSJwb2xpdGUiOyBlcnJvciByb2xlPSJhbGVydCI7IHN1Y2Nlc3Mgcm9sZT0ic3RhdHVz"
            "IjsgZW1wdHkgbm9uZS4KICAgPGRpdiBjbGFzcz0ibGctc3RhdGUgbGctc3RhdGUtZXJyb3IiIHJv"
            "bGU9ImFsZXJ0Ij48c3BhbiBjbGFzcz0ibGctc3RhdGUtaWNvbiI+PHN2ZyBjbGFzcz0ibGctaWNv"
            "biIgYXJpYS1oaWRkZW49InRydWUiPuKApjwvc3ZnPjwvc3Bhbj4KICAgICA8cCBjbGFzcz0ibGct"
            "c3RhdGUtdGl0bGUiPlNjYW4gZmFpbGVkPC9wPjxwIGNsYXNzPSJsZy1zdGF0ZS10ZXh0Ij7igKY8"
            "L3A+CiAgICAgPGRpdiBjbGFzcz0ibGctc3RhdGUtYWN0aW9ucyI+PGJ1dHRvbiB0eXBlPSJidXR0"
            "b24iIGNsYXNzPSJsZy1idG4iPlRyeSBhZ2FpbjwvYnV0dG9uPjwvZGl2PjwvZGl2PgogICBMb2Fk"
            "aW5nOiA8c3BhbiBjbGFzcz0ibGctc3RhdGUtaWNvbiI+PHNwYW4gY2xhc3M9ImxnLXNwaW5uZXIi"
            "IGFyaWEtaGlkZGVuPSJ0cnVlIj48L3NwYW4+PC9zcGFuPiAoc3RpbGwgdW5kZXIgcmVkdWNlZCBt"
            "b3Rpb24pLiAqLwoubGctc3RhdGUgeyAtLWxnLXRvbmU6IHZhcigtLWxnLW11dGVkKTsgZGlzcGxh"
            "eTogZ3JpZDsganVzdGlmeS1pdGVtczogY2VudGVyOyBhbGlnbi1jb250ZW50OiBjZW50ZXI7IGdh"
            "cDogdmFyKC0tbGctc3BhY2UteHhzKTsgdGV4dC1hbGlnbjogY2VudGVyOwogICAgICAgICAgICBw"
            "YWRkaW5nOiB2YXIoLS1sZy1zcGFjZS14bCkgdmFyKC0tbGctc3BhY2UtbSk7IGNvbG9yOiB2YXIo"
            "LS1sZy1tdXRlZCk7IG92ZXJmbG93LXdyYXA6IGFueXdoZXJlOyB9Ci5sZy1zdGF0ZS1pY29uIHsg"
            "ZGlzcGxheTogZ3JpZDsgcGxhY2UtaXRlbXM6IGNlbnRlcjsgd2lkdGg6IDQ0cHg7IGhlaWdodDog"
            "NDRweDsgbWFyZ2luLWJvdHRvbTogdmFyKC0tbGctc3BhY2UteHMpOyBib3JkZXItcmFkaXVzOiA1"
            "MCU7IGNvbG9yOiB2YXIoLS1sZy10b25lKTsKICAgICAgICAgICAgICAgICBiYWNrZ3JvdW5kOiBj"
            "b2xvci1taXgoaW4gc3JnYiwgdmFyKC0tbGctdG9uZSkgMTIlLCB0cmFuc3BhcmVudCk7IGJveC1z"
            "aGFkb3c6IGluc2V0IDAgMCAwIDFweCBjb2xvci1taXgoaW4gc3JnYiwgdmFyKC0tbGctdG9uZSkg"
            "MjYlLCB0cmFuc3BhcmVudCk7IH0KLmxnLXN0YXRlLWljb24gPiAubGctaWNvbiB7IHdpZHRoOiAy"
            "MnB4OyBoZWlnaHQ6IDIycHg7IH0KLmxnLXN0YXRlLWljb24gPiAubGctc3Bpbm5lciB7IHdpZHRo"
            "OiAyMnB4OyBoZWlnaHQ6IDIycHg7IHZlcnRpY2FsLWFsaWduOiAwOyB9Ci5sZy1zdGF0ZS10aXRs"
            "ZSB7IG1hcmdpbjogMDsgY29sb3I6IHZhcigtLWxnLXRleHQpOyBmb250LXdlaWdodDogNjAwOyB9"
            "Ci5sZy1zdGF0ZS10ZXh0IHsgbWFyZ2luOiAwOyBtYXgtd2lkdGg6IDQ2Y2g7IH0KLmxnLXN0YXRl"
            "LWFjdGlvbnMgeyBkaXNwbGF5OiBmbGV4OyBmbGV4LXdyYXA6IHdyYXA7IGp1c3RpZnktY29udGVu"
            "dDogY2VudGVyOyBnYXA6IHZhcigtLWxnLXNwYWNlLXMpOyBtYXJnaW4tdG9wOiB2YXIoLS1sZy1z"
            "cGFjZS1zKTsgfQoubGctc3RhdGUtZW1wdHkgICB7IC0tbGctdG9uZTogdmFyKC0tbGctbXV0ZWQp"
            "OyB9Ci5sZy1zdGF0ZS1sb2FkaW5nIHsgLS1sZy10b25lOiB2YXIoLS1sZy1hY2NlbnQpOyB9Ci5s"
            "Zy1zdGF0ZS1lcnJvciAgIHsgLS1sZy10b25lOiB2YXIoLS1sZy1iYWQpOyB9Ci5sZy1zdGF0ZS1z"
            "dWNjZXNzIHsgLS1sZy10b25lOiB2YXIoLS1sZy1vayk7IH0KCi8qIC0tLS0gMi404oCTMi41IGRv"
            "Y2thYmxlIHBhbmVsczogLmxnLWRvY2stbGF5b3V0IChMYWRhR2xhc3MuZG9jaykgLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLSAqLwovKiBBIG1haW4gdmlldyB3aXRoIGRv"
            "Y2tzIG9uIHRoZSBsZWZ0LCByaWdodCBhbmQgYm90dG9tLiBBIGRvY2sgaG9sZHMgZnJhbWVzIChz"
            "dGFja2VkKTsgYSBmcmFtZQogICBob2xkcyBwYW5lbHMsIHNob3duIGFzIHRhYnMgd2hlbiB0aGVy"
            "ZSBhcmUgc2V2ZXJhbCAoLmxnLWRvY2staGVhZCkuIERvY2tzIHJlc2l6ZSBmcm9tIHRoZWlyCiAg"
            "IGlubmVyIGVkZ2UgKC5sZy1kb2NrLXJlc2l6ZSk7IGZyYW1lcyBmb2xkIHRvIGEgcmFpbC4gVGhl"
            "IEpTIHNldHMgLS1sZy1kb2NrLWxlZnQgLyAtcmlnaHQgLwogICAtYm90dG9tICgwIGZvciBhbiBl"
            "bXB0eSBkb2NrKS4gKi8KLmxnLWRvY2stbGF5b3V0IHsgLS1sZy1kb2NrLWxlZnQ6IDBweDsgLS1s"
            "Zy1kb2NrLXJpZ2h0OiAwcHg7IC0tbGctZG9jay1ib3R0b206IDBweDsKICBwb3NpdGlvbjogcmVs"
            "YXRpdmU7IGRpc3BsYXk6IGdyaWQ7IG1pbi13aWR0aDogMDsgbWluLWhlaWdodDogMDsKICBncmlk"
            "LXRlbXBsYXRlLWNvbHVtbnM6IHZhcigtLWxnLWRvY2stbGVmdCkgbWlubWF4KDAsIDFmcikgdmFy"
            "KC0tbGctZG9jay1yaWdodCk7CiAgZ3JpZC10ZW1wbGF0ZS1yb3dzOiBtaW5tYXgoMCwgMWZyKSB2"
            "YXIoLS1sZy1kb2NrLWJvdHRvbSk7CiAgZ3JpZC10ZW1wbGF0ZS1hcmVhczogImxlZnQgbWFpbiBy"
            "aWdodCIgImxlZnQgYm90dG9tIHJpZ2h0IjsgfQoubGctZG9jay1sYXlvdXQgPiBbZGF0YS1sZy1k"
            "b2NrLW1haW5dIHsgZ3JpZC1hcmVhOiBtYWluOyBtaW4td2lkdGg6IDA7IG1pbi1oZWlnaHQ6IDA7"
            "IH0KLmxnLWRvY2sgeyBkaXNwbGF5OiBmbGV4OyBnYXA6IHZhcigtLWxnLXNwYWNlLXMpOyBtaW4t"
            "d2lkdGg6IDA7IG1pbi1oZWlnaHQ6IDA7IGJveC1zaXppbmc6IGJvcmRlci1ib3g7IH0KLmxnLWRv"
            "Y2tbZGF0YS1zaWRlPSJsZWZ0Il0geyBncmlkLWFyZWE6IGxlZnQ7IGZsZXgtZGlyZWN0aW9uOiBj"
            "b2x1bW47IHBhZGRpbmctcmlnaHQ6IHZhcigtLWxnLXNwYWNlLXMpOyB9Ci5sZy1kb2NrW2RhdGEt"
            "c2lkZT0icmlnaHQiXSB7IGdyaWQtYXJlYTogcmlnaHQ7IGZsZXgtZGlyZWN0aW9uOiBjb2x1bW47"
            "IHBhZGRpbmctbGVmdDogdmFyKC0tbGctc3BhY2Utcyk7IH0KLmxnLWRvY2tbZGF0YS1zaWRlPSJi"
            "b3R0b20iXSB7IGdyaWQtYXJlYTogYm90dG9tOyBmbGV4LWRpcmVjdGlvbjogcm93OyBwYWRkaW5n"
            "LXRvcDogdmFyKC0tbGctc3BhY2Utcyk7IH0KLmxnLWRvY2tbZGF0YS1lbXB0eV0geyBkaXNwbGF5"
            "OiBub25lOyB9Ci5sZy1kb2NrLWZyYW1lIHsgZmxleDogMSAxIDA7IGRpc3BsYXk6IGZsZXg7IGZs"
            "ZXgtZGlyZWN0aW9uOiBjb2x1bW47IG1pbi13aWR0aDogMDsgbWluLWhlaWdodDogMDsgZ2FwOiB2"
            "YXIoLS1sZy1zcGFjZS14eHMpOyB9Ci5sZy1kb2NrLXBhbmVsIHsgcG9zaXRpb246IHJlbGF0aXZl"
            "OyBmbGV4OiAxIDEgMDsgbWluLXdpZHRoOiAwOyBtaW4taGVpZ2h0OiAwOyBvdmVyZmxvdzogYXV0"
            "bzsgYm94LXNpemluZzogYm9yZGVyLWJveDsgfQoubGctZG9jay1wYW5lbC5sZy1kb2NrLWluYWN0"
            "aXZlIHsgZGlzcGxheTogbm9uZSAhaW1wb3J0YW50OyB9Ci5sZy1kb2NrLXRvb2xzIHsgcG9zaXRp"
            "b246IGFic29sdXRlOyB0b3A6IHZhcigtLWxnLXNwYWNlLXhzKTsgcmlnaHQ6IHZhcigtLWxnLXNw"
            "YWNlLXhzKTsgei1pbmRleDogMjsgZGlzcGxheTogZmxleDsgZ2FwOiB2YXIoLS1sZy1zcGFjZS14"
            "eHMpOyB9Ci5sZy1kb2NrLXRvb2xzW2hpZGRlbl0geyBkaXNwbGF5OiBub25lOyB9Ci5sZy1kb2Nr"
            "LXRvb2xzIC5sZy1idG4sIC5sZy1kb2NrLWhlYWQtdG9vbHMgLmxnLWJ0biB7IHdpZHRoOiAyOHB4"
            "OyBoZWlnaHQ6IDI4cHg7IG1pbi13aWR0aDogMDsgbWluLWhlaWdodDogMDsgcGFkZGluZzogMDsg"
            "fQoubGctZG9jay10b29scyAubGctaWNvbiwgLmxnLWRvY2staGVhZC10b29scyAubGctaWNvbiB7"
            "IHdpZHRoOiAxNnB4OyBoZWlnaHQ6IDE2cHg7IH0KLmxnLWRvY2stZ3JpcCwgLmxnLWRvY2stdGFi"
            "IHsgY3Vyc29yOiBncmFiOyB0b3VjaC1hY3Rpb246IG5vbmU7IH0KLmxnLWRvY2stZHJhZ2dpbmcg"
            "LmxnLWRvY2stZ3JpcCwgLmxnLWRvY2stZHJhZ2dpbmcgLmxnLWRvY2stdGFiIHsgY3Vyc29yOiBn"
            "cmFiYmluZzsgfQovKiBUaGUgdGFiIGJhciBvZiBhIGZyYW1lIHdpdGggc2V2ZXJhbCBwYW5lbHMu"
            "ICovCi5sZy1kb2NrLWhlYWQgeyBkaXNwbGF5OiBmbGV4OyBhbGlnbi1pdGVtczogY2VudGVyOyBn"
            "YXA6IHZhcigtLWxnLXNwYWNlLXhzKTsgZmxleDogbm9uZTsgbWluLXdpZHRoOiAwOyBwYWRkaW5n"
            "OiB2YXIoLS1sZy1zcGFjZS14eHMpOwogIGJvcmRlcjogMXB4IHNvbGlkIHZhcigtLWxnLWxpbmUp"
            "OyBib3JkZXItcmFkaXVzOiB2YXIoLS1sZy1yYWRpdXMtY29udHJvbCk7IGJhY2tncm91bmQtY29s"
            "b3I6IHZhcigtLWxnLWdsYXNzLXN0cm9uZyk7IH0KLmxnLWRvY2stdGFibGlzdCB7IGRpc3BsYXk6"
            "IGZsZXg7IGZsZXg6IDE7IG1pbi13aWR0aDogMDsgZ2FwOiB2YXIoLS1sZy1zcGFjZS14eHMpOyBv"
            "dmVyZmxvdy14OiBhdXRvOyBzY3JvbGxiYXItd2lkdGg6IG5vbmU7IH0KLmxnLWRvY2stdGFiIHsg"
            "ZmxleDogMCAxIGF1dG87IG1pbi13aWR0aDogMDsgcGFkZGluZzogNHB4IDEwcHg7IGJvcmRlcjog"
            "MDsgYm9yZGVyLXJhZGl1czogdmFyKC0tbGctcmFkaXVzLXNtYWxsKTsgYmFja2dyb3VuZDogdHJh"
            "bnNwYXJlbnQ7CiAgY29sb3I6IHZhcigtLWxnLW11dGVkKTsgZm9udDogaW5oZXJpdDsgZm9udC1z"
            "aXplOiB2YXIoLS1sZy1mcy1zbWFsbCk7IHdoaXRlLXNwYWNlOiBub3dyYXA7IG92ZXJmbG93OiBo"
            "aWRkZW47IHRleHQtb3ZlcmZsb3c6IGVsbGlwc2lzOyB9Ci5sZy1kb2NrLXRhYjpob3ZlciB7IGNv"
            "bG9yOiB2YXIoLS1sZy10ZXh0KTsgfQoubGctZG9jay10YWJbYXJpYS1zZWxlY3RlZD0idHJ1ZSJd"
            "IHsgY29sb3I6IHZhcigtLWxnLXRleHQpOyBiYWNrZ3JvdW5kOiBjb2xvci1taXgoaW4gc3JnYiwg"
            "dmFyKC0tbGctYWNjZW50KSAxOCUsIHRyYW5zcGFyZW50KTsgfQoubGctZG9jay10YWI6Zm9jdXMt"
            "dmlzaWJsZSB7IG91dGxpbmU6IDJweCBzb2xpZCB2YXIoLS1sZy1hY2NlbnQpOyBvdXRsaW5lLW9m"
            "ZnNldDogLTJweDsgfQoubGctZG9jay1oZWFkLXRvb2xzIHsgZGlzcGxheTogZmxleDsgZ2FwOiB2"
            "YXIoLS1sZy1zcGFjZS14eHMpOyBmbGV4OiBub25lOyB9Ci8qIEZvbGRlZDogb25seSB0aGUgdG9v"
            "bHMgc2hvdzsgaW4gYSBkb2NrIHdoZXJlIGV2ZXJ5IGZyYW1lIGlzIGZvbGRlZCwgdGhlIGRvY2sg"
            "aXMgYSByYWlsLiAqLwoubGctZG9jay1mcmFtZVtkYXRhLWZvbGRlZF0geyBmbGV4OiAwIDAgYXV0"
            "bzsgfQoubGctZG9jay1mcmFtZVtkYXRhLWZvbGRlZF0gLmxnLWRvY2stdGFibGlzdCB7IGRpc3Bs"
            "YXk6IG5vbmU7IH0KLmxnLWRvY2stcGFuZWwubGctZG9jay1mb2xkZWQgeyBmbGV4OiAwIDAgYXV0"
            "bzsgbWluLWhlaWdodDogMzZweDsgb3ZlcmZsb3c6IHZpc2libGU7IH0KLmxnLWRvY2stcGFuZWwu"
            "bGctZG9jay1mb2xkZWQgPiA6bm90KC5sZy1kb2NrLXRvb2xzKSB7IGRpc3BsYXk6IG5vbmUgIWlt"
            "cG9ydGFudDsgfQoubGctZG9jay1mcmFtZVtkYXRhLXRhYnNdW2RhdGEtZm9sZGVkXSAubGctZG9j"
            "ay1wYW5lbCB7IGRpc3BsYXk6IG5vbmUgIWltcG9ydGFudDsgfQoubGctZG9ja1tkYXRhLWZvbGRl"
            "ZF0geyBwYWRkaW5nOiAwOyB9Ci5sZy1kb2NrW2RhdGEtZm9sZGVkXSAubGctZG9jay1mcmFtZSB7"
            "IGZsZXg6IDEgMSAwOyB9Ci5sZy1kb2NrW2RhdGEtZm9sZGVkXSAubGctZG9jay1wYW5lbCwgLmxn"
            "LWRvY2tbZGF0YS1mb2xkZWRdIC5sZy1kb2NrLWhlYWQgeyBmbGV4OiAxIDEgMDsgcGFkZGluZzog"
            "MDsgYmFja2dyb3VuZDogbm9uZTsgYm9yZGVyLWNvbG9yOiB0cmFuc3BhcmVudDsgYm94LXNoYWRv"
            "dzogbm9uZTsgfQoubGctZG9ja1tkYXRhLWZvbGRlZF06bm90KFtkYXRhLXNpZGU9ImJvdHRvbSJd"
            "KSA6aXMoLmxnLWRvY2stdG9vbHMsIC5sZy1kb2NrLWhlYWQtdG9vbHMpIHsgcG9zaXRpb246IHN0"
            "YXRpYzsgZmxleC1kaXJlY3Rpb246IGNvbHVtbjsgYWxpZ24taXRlbXM6IGNlbnRlcjsganVzdGlm"
            "eS1jb250ZW50OiBjZW50ZXI7IGhlaWdodDogMTAwJTsgfQoubGctZG9ja1tkYXRhLWZvbGRlZF06"
            "bm90KFtkYXRhLXNpZGU9ImJvdHRvbSJdKSAubGctZG9jay1oZWFkIHsgZmxleC1kaXJlY3Rpb246"
            "IGNvbHVtbjsganVzdGlmeS1jb250ZW50OiBjZW50ZXI7IH0KLmxnLWRvY2tbZGF0YS1zaWRlPSJi"
            "b3R0b20iXVtkYXRhLWZvbGRlZF0gOmlzKC5sZy1kb2NrLXRvb2xzLCAubGctZG9jay1oZWFkLXRv"
            "b2xzKSB7IHBvc2l0aW9uOiBzdGF0aWM7IGp1c3RpZnktY29udGVudDogY2VudGVyOyB3aWR0aDog"
            "MTAwJTsgaGVpZ2h0OiAxMDAlOyBhbGlnbi1pdGVtczogY2VudGVyOyB9Ci8qIFRoZSByZXNpemUg"
            "c2VwYXJhdG9yIHN0cmFkZGxlcyB0aGUgZG9jaydzIGlubmVyIGVkZ2UuICovCi5sZy1kb2NrLXJl"
            "c2l6ZSB7IHotaW5kZXg6IDM7IHRvdWNoLWFjdGlvbjogbm9uZTsgYmFja2dyb3VuZDogdHJhbnNw"
            "YXJlbnQ7IGJvcmRlci1yYWRpdXM6IDRweDsgfQoubGctZG9jay1yZXNpemVbZGF0YS1zaWRlPSJs"
            "ZWZ0Il0geyBncmlkLWFyZWE6IGxlZnQ7IGp1c3RpZnktc2VsZjogZW5kOyB3aWR0aDogOHB4OyBt"
            "YXJnaW4tcmlnaHQ6IC00cHg7IGN1cnNvcjogY29sLXJlc2l6ZTsgfQoubGctZG9jay1yZXNpemVb"
            "ZGF0YS1zaWRlPSJyaWdodCJdIHsgZ3JpZC1hcmVhOiByaWdodDsganVzdGlmeS1zZWxmOiBzdGFy"
            "dDsgd2lkdGg6IDhweDsgbWFyZ2luLWxlZnQ6IC00cHg7IGN1cnNvcjogY29sLXJlc2l6ZTsgfQou"
            "bGctZG9jay1yZXNpemVbZGF0YS1zaWRlPSJib3R0b20iXSB7IGdyaWQtYXJlYTogYm90dG9tOyBh"
            "bGlnbi1zZWxmOiBzdGFydDsgaGVpZ2h0OiA4cHg7IG1hcmdpbi10b3A6IC00cHg7IGN1cnNvcjog"
            "cm93LXJlc2l6ZTsgfQoubGctZG9jay1yZXNpemVbaGlkZGVuXSB7IGRpc3BsYXk6IG5vbmU7IH0K"
            "LmxnLWRvY2stcmVzaXplOmlzKDpob3ZlciwgOmZvY3VzLXZpc2libGUsIC5pcy1kcmFnZ2luZykg"
            "eyBiYWNrZ3JvdW5kOiBjb2xvci1taXgoaW4gc3JnYiwgdmFyKC0tbGctYWNjZW50KSA0NSUsIHRy"
            "YW5zcGFyZW50KTsgb3V0bGluZTogbm9uZTsgfQovKiBXaGlsZSBhIHRhYiBvciBncmlwIGlzIGRy"
            "YWdnZWQ6IHdoZXJlIGl0IHdvdWxkIGxhbmQgKGEgc2lkZSwgb3IgYW5vdGhlciBmcmFtZSBhcyBh"
            "IHRhYikuICovCi5sZy1kb2NrLXRhcmdldHMgeyBwb3NpdGlvbjogYWJzb2x1dGU7IGluc2V0OiAw"
            "OyB6LWluZGV4OiAyMDsgcG9pbnRlci1ldmVudHM6IG5vbmU7IGRpc3BsYXk6IG5vbmU7IH0KLmxn"
            "LWRvY2stZHJhZ2dpbmcgLmxnLWRvY2stdGFyZ2V0cyB7IGRpc3BsYXk6IGJsb2NrOyB9Ci5sZy1k"
            "b2NrLXRhcmdldCB7IHBvc2l0aW9uOiBhYnNvbHV0ZTsgZGlzcGxheTogZ3JpZDsgcGxhY2UtaXRl"
            "bXM6IGNlbnRlcjsgYm9yZGVyOiAycHggZGFzaGVkIGNvbG9yLW1peChpbiBzcmdiLCB2YXIoLS1s"
            "Zy1hY2NlbnQpIDU1JSwgdHJhbnNwYXJlbnQpOwogIGJvcmRlci1yYWRpdXM6IHZhcigtLWxnLXJh"
            "ZGl1cy1jYXJkKTsgY29sb3I6IHZhcigtLWxnLXRleHQpOyBmb250LXNpemU6IHZhcigtLWxnLWZz"
            "LXNtYWxsKTsgdGV4dC10cmFuc2Zvcm06IGNhcGl0YWxpemU7IHRleHQtYWxpZ246IGNlbnRlcjsK"
            "ICBiYWNrZ3JvdW5kOiBjb2xvci1taXgoaW4gc3JnYiwgdmFyKC0tbGctYWNjZW50KSA4JSwgdHJh"
            "bnNwYXJlbnQpOyBib3gtc2l6aW5nOiBib3JkZXItYm94OyB9Ci5sZy1kb2NrLXRhcmdldFtkYXRh"
            "LXNpZGVdIHsgcGxhY2UtaXRlbXM6IHN0YXJ0IGNlbnRlcjsgcGFkZGluZy10b3A6IHZhcigtLWxn"
            "LXNwYWNlLW0pOyB9ICAgICAgLyogbGFiZWxzIGNsZWFyIG9mIHRoZSBmcmFtZSB0YXJnZXRzICov"
            "Ci5sZy1kb2NrLXRhcmdldFtkYXRhLXNpZGU9ImxlZnQiXSB7IGxlZnQ6IDA7IHRvcDogMDsgYm90"
            "dG9tOiAwOyB3aWR0aDogMjIlOyB9Ci5sZy1kb2NrLXRhcmdldFtkYXRhLXNpZGU9InJpZ2h0Il0g"
            "eyByaWdodDogMDsgdG9wOiAwOyBib3R0b206IDA7IHdpZHRoOiAyMiU7IH0KLmxnLWRvY2stdGFy"
            "Z2V0W2RhdGEtc2lkZT0iYm90dG9tIl0geyBsZWZ0OiAyMiU7IHJpZ2h0OiAyMiU7IGJvdHRvbTog"
            "MDsgaGVpZ2h0OiAzMCU7IH0KLmxnLWRvY2stdGFyZ2V0LXRhYiB7IHRleHQtdHJhbnNmb3JtOiBu"
            "b25lOyBib3JkZXItc3R5bGU6IGRvdHRlZDsgei1pbmRleDogMTsgYmFja2dyb3VuZDogY29sb3It"
            "bWl4KGluIHNyZ2IsIHZhcigtLWxnLWJnKSA1NSUsIHRyYW5zcGFyZW50KTsgfQoubGctZG9jay10"
            "YXJnZXQuaXMtYWN0aXZlIHsgYmFja2dyb3VuZDogY29sb3ItbWl4KGluIHNyZ2IsIHZhcigtLWxn"
            "LWFjY2VudCkgMjYlLCB0cmFuc3BhcmVudCk7IGJvcmRlci1zdHlsZTogc29saWQ7IH0KQG1lZGlh"
            "IChwb2ludGVyOiBjb2Fyc2UpIHsKICAubGctZG9jay10b29scyAubGctYnRuLCAubGctZG9jay1o"
            "ZWFkLXRvb2xzIC5sZy1idG4geyB3aWR0aDogdmFyKC0tbGctdG91Y2gpOyBoZWlnaHQ6IHZhcigt"
            "LWxnLXRvdWNoKTsgfQogIC5sZy1kb2NrLXRhYiB7IG1pbi1oZWlnaHQ6IHZhcigtLWxnLXRvdWNo"
            "KTsgfQogIC5sZy1kb2NrLXJlc2l6ZVtkYXRhLXNpZGU9ImxlZnQiXSwgLmxnLWRvY2stcmVzaXpl"
            "W2RhdGEtc2lkZT0icmlnaHQiXSB7IHdpZHRoOiAxNnB4OyB9CiAgLmxnLWRvY2stcmVzaXplW2Rh"
            "dGEtc2lkZT0ibGVmdCJdIHsgbWFyZ2luLXJpZ2h0OiAtOHB4OyB9IC5sZy1kb2NrLXJlc2l6ZVtk"
            "YXRhLXNpZGU9InJpZ2h0Il0geyBtYXJnaW4tbGVmdDogLThweDsgfQogIC5sZy1kb2NrLXJlc2l6"
            "ZVtkYXRhLXNpZGU9ImJvdHRvbSJdIHsgaGVpZ2h0OiAxNnB4OyBtYXJnaW4tdG9wOiAtOHB4OyB9"
            "Cn0KCi8qIC0tLS0gYWNjZXNzaWJpbGl0eSBwcmVmZXJlbmNlcyAtLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tICovCkBtZWRp"
            "YSAocHJlZmVycy1yZWR1Y2VkLW1vdGlvbjogcmVkdWNlKSB7CiAgLmxnLCAubGcgKiwgLmxnICo6"
            "OmJlZm9yZSwgLmxnICo6OmFmdGVyIHsgYW5pbWF0aW9uOiBub25lICFpbXBvcnRhbnQ7IHRyYW5z"
            "aXRpb24tZHVyYXRpb246IDFtcyAhaW1wb3J0YW50OyBzY3JvbGwtYmVoYXZpb3I6IGF1dG8gIWlt"
            "cG9ydGFudDsgfQogIC8qIHRoZSBleHRyYXMgc3RvcCAoYWxzbyBvdXRzaWRlIC5sZyk6IG5vIG1v"
            "dmluZyBsaWdodCwgYW5kIHRoZSBzaGltbWVyIGlzIHN0YXRpYyBtdXRlZCB0ZXh0ICovCiAgLmxn"
            "LXNwb3RsaWdodDo6YWZ0ZXIgeyBkaXNwbGF5OiBub25lOyB9CiAgLmxnLXNoaW1tZXIgeyBhbmlt"
            "YXRpb246IG5vbmU7IGJhY2tncm91bmQ6IG5vbmU7IGNvbG9yOiB2YXIoLS1sZy1tdXRlZCk7IH0K"
            "ICAvKiBsb2FkZXJzIHN0b3AgdG9vOiB0aGUgc3Bpbm5lciBpcyBhIHN0aWxsIGFyYywgdGhlIHNr"
            "ZWxldG9uIGEgc3RpbGwgYmxvY2ssIHRoZSBwdWxzZSBhIHN0aWxsIGJhciAqLwogIC5sZy1zcGlu"
            "bmVyLCAubGctc2tlbGV0b24sIC5sZy1wcm9ncmVzczppbmRldGVybWluYXRlIHsgYW5pbWF0aW9u"
            "OiBub25lICFpbXBvcnRhbnQ7IH0KICAubGctc3RhdGUtaWNvbiA+IC5sZy1zcGlubmVyIHsgYW5p"
            "bWF0aW9uOiBub25lICFpbXBvcnRhbnQ7IH0gICAvKiB0aGUgc3RhdGUgc3RpbGwgc2F5cyBMb2Fk"
            "aW5nIGluIGl0cyB0aXRsZSAqLwogIC8qIG1vZGFscyBvcGVuIGFuZCBjbG9zZSBhdCBvbmNlICov"
            "CiAgLmxnLW1vZGFsLCAubGctbW9kYWw6OmJhY2tkcm9wLCAubGctZHJhd2VyLCAubGctZHJhd2Vy"
            "OjpiYWNrZHJvcCwgLmxnLXBhbGV0dGUsIC5sZy1wYWxldHRlOjpiYWNrZHJvcCB7IGFuaW1hdGlv"
            "bjogbm9uZSAhaW1wb3J0YW50OyB9CiAgLmxnLXRvb2x0aXAsIC5sZy1wb3BvdmVyLCAubGctbWVu"
            "dSwgLmxnLWNvbWJvYm94LCAubGctbm90aWZpY2F0aW9ucyB7IGFuaW1hdGlvbjogbm9uZSAhaW1w"
            "b3J0YW50OyB9CiAgLmxnLW5vdGlmaWNhdGlvbiwgLmxnLW5vdGlmaWNhdGlvbi1yZW1vdmUgeyB0"
            "cmFuc2l0aW9uOiBub25lICFpbXBvcnRhbnQ7IH0KICAvKiBudW1iZXJzIGNoYW5nZSBhdCBvbmNl"
            "ICovCiAgLmxnLWRpZ2l0LWNvbCB7IHRyYW5zaXRpb246IG5vbmUgIWltcG9ydGFudDsgfQogIC5s"
            "Zy1jaGFydC1zZWcgeyB0cmFuc2l0aW9uOiBub25lICFpbXBvcnRhbnQ7IH0KICAvKiB0b2FzdHMg"
            "YXBwZWFyLCBzdGFjayBhbmQgbGVhdmUgYXQgb25jZSAqLwogIC5sZy10b2FzdGVyID4gLmxnLXRv"
            "YXN0LCAubGctdG9hc3RlciA+IC5sZy10b2FzdCA+ICosIC5sZy10b2FzdC1jbG9zZSB7IGFuaW1h"
            "dGlvbjogbm9uZSAhaW1wb3J0YW50OyB0cmFuc2l0aW9uOiBub25lICFpbXBvcnRhbnQ7IH0KICAu"
            "bGctcHJvZ3Jlc3M6aW5kZXRlcm1pbmF0ZSB7IGJhY2tncm91bmQ6IGxpbmVhci1ncmFkaWVudCg5"
            "MGRlZywgdmFyKC0tbGctYWNjZW50KSAwIDM1JSwgdHJhbnNwYXJlbnQgMzUlKSwgdmFyKC0tbGct"
            "ZmllbGQpOyB9Cn0KQG1lZGlhIChwcmVmZXJzLXJlZHVjZWQtdHJhbnNwYXJlbmN5OiByZWR1Y2Up"
            "IHsKICAubGctZ2xhc3MsIC5sZy1jYXJkLCAubGctc2lkZWJhciwgLmxnLXRvYXN0LCAubGctcG9w"
            "dXAsIC5sZy1lbXB0eSwgLmxnLW1vZGFsLCAubGctZHJhd2VyLCAubGctcGFsZXR0ZSwgLmxnLXBv"
            "cG92ZXIsIC5sZy1tZW51LCAubGctY29tYm9ib3gsIC5sZy1ub3RpZmljYXRpb25zIHsgYmFja2dy"
            "b3VuZC1jb2xvcjogdmFyKC0tbGctc3VyZmFjZSk7IC13ZWJraXQtYmFja2Ryb3AtZmlsdGVyOiBu"
            "b25lOyBiYWNrZHJvcC1maWx0ZXI6IG5vbmU7IH0KICAubGctYmFja2Ryb3AgeyBiYWNrZ3JvdW5k"
            "OiB2YXIoLS1sZy1iZyk7IH0KfQpAbWVkaWEgKGZvcmNlZC1jb2xvcnM6IGFjdGl2ZSkgewogIC5s"
            "Zy1kb2NrLXRhcmdldCB7IGJvcmRlci1jb2xvcjogSGlnaGxpZ2h0OyB9IC5sZy1kb2NrLXRhYlth"
            "cmlhLXNlbGVjdGVkPSJ0cnVlIl0geyBvdXRsaW5lOiAycHggc29saWQgSGlnaGxpZ2h0OyB9IC5s"
            "Zy1kb2NrLXRhcmdldC5pcy1hY3RpdmUgeyBiYWNrZ3JvdW5kOiBIaWdobGlnaHQ7IGNvbG9yOiBI"
            "aWdobGlnaHRUZXh0OyB9IC5sZy1kb2NrLXJlc2l6ZTppcyg6aG92ZXIsIDpmb2N1cy12aXNpYmxl"
            "LCAuaXMtZHJhZ2dpbmcpIHsgYmFja2dyb3VuZDogSGlnaGxpZ2h0OyB9CiAgLmxnLWdsYXNzLCAu"
            "bGctY2FyZCwgLmxnLXNpZGViYXIsIC5sZy10b2FzdCwgLmxnLXBvcHVwLCAubGctZW1wdHksIC5s"
            "Zy1tb2RhbCwgLmxnLWRyYXdlciwgLmxnLXBhbGV0dGUsIC5sZy1wb3BvdmVyLCAubGctbWVudSwg"
            "LmxnLWNvbWJvYm94LCAubGctbm90aWZpY2F0aW9ucyB7IGJvcmRlcjogMXB4IHNvbGlkIENhbnZh"
            "c1RleHQ7IH0KICAubGctdG9nZ2xlLCAubGctY2hlY2ssIC5sZy1zZWxlY3QsIC5sZy1zdGVwcGVy"
            "IHsgYm9yZGVyOiAxcHggc29saWQgQ2FudmFzVGV4dDsgfQogIC5sZy1zaGltbWVyIHsgYmFja2dy"
            "b3VuZDogbm9uZTsgY29sb3I6IENhbnZhc1RleHQ7IH0KICAubGctbm90aWZpY2F0aW9uOjpiZWZv"
            "cmUsIC5sZy1ub3RpZmljYXRpb24tZG90IHsgZm9yY2VkLWNvbG9yLWFkanVzdDogbm9uZTsgYmFj"
            "a2dyb3VuZDogQ2FudmFzVGV4dDsgfQogIC5sZy1ub3RpZmljYXRpb246aXMoOmhvdmVyLCA6Zm9j"
            "dXMtd2l0aGluKSB7IG91dGxpbmU6IDFweCBzb2xpZCBIaWdobGlnaHQ7IH0KICAubGctbm90aWZp"
            "Y2F0aW9ucy1oZWFkIHsgYm9yZGVyLWJvdHRvbS1jb2xvcjogQ2FudmFzVGV4dDsgfQogIC5sZy1h"
            "bGVydCwgLmxnLWJhbm5lciwgLmxnLWFjY29yZGlvbiwgLmxnLWxvYWQtbW9yZSwgLmxnLXBhZ2lu"
            "YXRpb24gOmlzKGEsIGJ1dHRvbilbYXJpYS1jdXJyZW50PSJwYWdlIl0geyBib3JkZXI6IDFweCBz"
            "b2xpZCBDYW52YXNUZXh0OyB9CiAgLmxnLXJpbmc6OmJlZm9yZSB7IGJhY2tncm91bmQ6IGNvbmlj"
            "LWdyYWRpZW50KEhpZ2hsaWdodCBjYWxjKHZhcigtLWxnLXZhbHVlKSAqIDElKSwgR3JheVRleHQg"
            "MCk7IH0KICAubGctc3Bpbm5lciB7IGJvcmRlci1jb2xvcjogR3JheVRleHQ7IGJvcmRlci10b3At"
            "Y29sb3I6IEhpZ2hsaWdodDsgfQogIC5sZy1zZXZlcml0eSwgLmxnLXN0YXRlLWljb24sIC5sZy1m"
            "aXJzdHJ1bi1zdGVwcyA+IGxpOjpiZWZvcmUgeyBib3JkZXI6IDFweCBzb2xpZCBDYW52YXNUZXh0"
            "OyB9CiAgLmxnLXByb2dyZXNzOjotd2Via2l0LXByb2dyZXNzLXZhbHVlIHsgYmFja2dyb3VuZDog"
            "SGlnaGxpZ2h0OyB9IC5sZy1wcm9ncmVzczo6LW1vei1wcm9ncmVzcy1iYXIgeyBiYWNrZ3JvdW5k"
            "OiBIaWdobGlnaHQ7IH0KfQpAbWVkaWEgcHJpbnQgewogIC5sZy1iYWNrZHJvcCB7IGJhY2tncm91"
            "bmQ6IG5vbmU7IH0KICAubGctZ2xhc3MsIC5sZy1jYXJkLCAubGctc2lkZWJhciwgLmxnLXRvYXN0"
            "LCAubGctcG9wdXAsIC5sZy1lbXB0eSwgLmxnLW1vZGFsLCAubGctZHJhd2VyLCAubGctcGFsZXR0"
            "ZSwgLmxnLXBvcG92ZXIsIC5sZy1tZW51LCAubGctY29tYm9ib3gsIC5sZy1ub3RpZmljYXRpb25z"
            "IHsgYmFja2dyb3VuZDogbm9uZTsgYm94LXNoYWRvdzogbm9uZTsgYm9yZGVyOiAxcHggc29saWQg"
            "Izk5OTsgfQogIC5sZy1zaGltbWVyIHsgYW5pbWF0aW9uOiBub25lOyBiYWNrZ3JvdW5kOiBub25l"
            "OyBjb2xvcjogaW5oZXJpdDsgfQogIC5sZy1zcGlubmVyLCAubGctc2tlbGV0b24geyBhbmltYXRp"
            "b246IG5vbmU7IH0KICAubGctbm90aWZpY2F0aW9ucyB7IGRpc3BsYXk6IG5vbmUgIWltcG9ydGFu"
            "dDsgfSAgIC8qIGEgcGFzc2luZyBwYW5lbCwgbm90IHBhZ2UgY29udGVudCAqLwp9CgovKiBBbiBp"
            "bmxpbmVkIGljb24gc3ByaXRlIChpY29ucy9zcHJpdGUuc3ZnKSB0YWtlcyBubyBzcGFjZS4gKi8K"
            "LmxnLXNwcml0ZSB7IHBvc2l0aW9uOiBhYnNvbHV0ZTsgd2lkdGg6IDA7IGhlaWdodDogMDsgb3Zl"
            "cmZsb3c6IGhpZGRlbjsgfQo="
        ),
    ),
    '/assets/vendor/lada-glass/2.6.0/lada-glass.js': (
        'text/javascript; charset=utf-8',
        base64.b64decode(
            "LyogTMOlZGEgR2xhc3MgMi42LjA6IGJlaGF2aW91ciBmb3IgbGFkYS1nbGFzcy5jc3MgKHRvb2xz"
            "L2Rlc2lnbikuIEdlbmVyYXRlZCBmcm9tIGRlc2lnbi9qcy8gYnkgYnVpbGQucHk7IGRvIG5vdCBl"
            "ZGl0LiAqLwovLyBPcGVucyB0aGUgd3JhcHBlciB0aGF0IDk5LWZvb3QuanMgY2xvc2VzLiBidWls"
            "ZC5weSBjb25jYXRlbmF0ZXMgZGVzaWduL2pzLyouanMgaW4gbmFtZSBvcmRlcgovLyBpbnRvIGxh"
            "ZGEtZ2xhc3MuanM7IGV2ZXJ5IHBhcnQgaW4gYmV0d2VlbiBpcyBwbGFpbiBzdGF0ZW1lbnRzIHRo"
            "YXQgYXR0YWNoIHRvIExHLgooZnVuY3Rpb24gKHJvb3QpIHsKInVzZSBzdHJpY3QiOwoKY29uc3Qg"
            "TEcgPSB7fTsKTEcudmVyc2lvbiA9ICIyLjYuMCI7ICAgICAgICAgICAgLy8gYnVpbGQucHk6IGRl"
            "c2lnbi9WRVJTSU9OCkxHLnRva2VucyA9IHsiYWNjZW50cyI6IFt7Im5hbWUiOiAiZmpvcmQiLCAi"
            "ZCI6ICIjNUE5M0M0IiwgImwiOiAiIzJCNUI4NCJ9LCB7Im5hbWUiOiAiYXJjdGljLXRlYWwiLCAi"
            "ZCI6ICIjNDU5QUEzIiwgImwiOiAiIzIxNkI3MyJ9LCB7Im5hbWUiOiAic2xhdGUtc3RlZWwiLCAi"
            "ZCI6ICIjN0Q5MUE4IiwgImwiOiAiIzQxNTE2NCJ9LCB7Im5hbWUiOiAiZnJvc3QtY3lhbiIsICJk"
            "IjogIiM4OEMwRDAiLCAibCI6ICIjMkE3Mjg4In0sIHsibmFtZSI6ICJhdXJvcmEtZ3JlZW4iLCAi"
            "ZCI6ICIjQTNCRThDIiwgImwiOiAiIzQ1NzYzRSJ9LCB7Im5hbWUiOiAiYXVyb3JhLXZpb2xldCIs"
            "ICJkIjogIiNCNDhFQUQiLCAibCI6ICIjNzE0RDg4In0sIHsibmFtZSI6ICJsaW5nb25iZXJyeSIs"
            "ICJkIjogIiNEOTZFNzUiLCAibCI6ICIjQTgzNTQxIn0sIHsibmFtZSI6ICJjbG91ZGJlcnJ5Iiwg"
            "ImQiOiAiI0UwOTE1QyIsICJsIjogIiNBRDU5MUQifSwgeyJuYW1lIjogImJpcmNoLWdvbGQiLCAi"
            "ZCI6ICIjRTFCQzZEIiwgImwiOiAiIzhDNkExNiJ9LCB7Im5hbWUiOiAibWlkbmlnaHQtaW5kaWdv"
            "IiwgImQiOiAiIzhEOTVFMyIsICJsIjogIiM0MTQ3OUMifV19OyAgICAgICAvLyBidWlsZC5weTog"
            "eyBhY2NlbnRzOiBbe25hbWUsIGQsIGx9LCDigKZdIH0gZnJvbSB0b2tlbnMuanNvbiwgaW4gaXRz"
            "IG9yZGVyCkxHLl9hZGRlZCA9IFtdOyAgICAgICAgICAgICAgICAgICAgICAvLyBmdW5jdGlvbnMg"
            "Y2FsbGVkIHdpdGggZWFjaCBlbGVtZW50IGFkZGVkIHRvIHRoZSBkb2N1bWVudCAob25lIHNoYXJl"
            "ZCBNdXRhdGlvbk9ic2VydmVyLCBzZXQgdXAgaW4gMDQtc3RlcHBlci5qcykKTEcuX2luaXQgPSBb"
            "XTsgICAgICAgICAgICAgICAgICAgICAgIC8vIHBhcnRzIHB1c2ggc2V0dXAgZnVuY3Rpb25zIChk"
            "ZWxlZ2F0ZWQgbGlzdGVuZXJzKTsgOTktZm9vdC5qcyBydW5zIHRoZW0gb25jZSB0aGUgRE9NIGlz"
            "IHJlYWR5CgovLyAtLS0gU2hhcmVkIHV0aWxpdGllcyAoTGFkYUdsYXNzLnV0aWwpIC0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLQpjb25zdCBT"
            "VkdfTlMgPSAiaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciOwpsZXQgdWlkQ291bnQgPSAwOwoK"
            "Ly8gQXR0cmlidXRlcyBhcmUgc2V0IHdpdGggc2V0QXR0cmlidXRlOyBpbmxpbmUgaGFuZGxlcnMg"
            "KG9uKikgYXJlIHJlZnVzZWQsIHNvIGFwcCBkYXRhIHBhc3NlZCBhcwovLyBhdHRyaWJ1dGVzIGNh"
            "biBuZXZlciBiZWNvbWUgc2NyaXB0LgpmdW5jdGlvbiBzZXRBdHRycyhub2RlLCBhdHRycykgewog"
            "IGZvciAoY29uc3QgayBvZiBPYmplY3Qua2V5cyhhdHRycyB8fCB7fSkpIHsKICAgIGlmICgvXm9u"
            "L2kudGVzdChrKSkgdGhyb3cgbmV3IEVycm9yKGBMYWRhR2xhc3M6IHJlZnVzaW5nIGlubGluZSBo"
            "YW5kbGVyIGF0dHJpYnV0ZSAke2t9YCk7CiAgICBub2RlLnNldEF0dHJpYnV0ZShrLCBTdHJpbmco"
            "YXR0cnNba10pKTsKICB9Cn0KCmZ1bmN0aW9uIGFwcGVuZChub2RlLCBjaGlsZHJlbikgewogIGZv"
            "ciAoY29uc3QgYyBvZiBjaGlsZHJlbiB8fCBbXSkgewogICAgaWYgKGMgPT09IG51bGwgfHwgYyA9"
            "PT0gdW5kZWZpbmVkIHx8IGMgPT09IGZhbHNlKSBjb250aW51ZTsKICAgIG5vZGUuYXBwZW5kKHR5"
            "cGVvZiBjID09PSAic3RyaW5nIiB8fCB0eXBlb2YgYyA9PT0gIm51bWJlciIgPyBkb2N1bWVudC5j"
            "cmVhdGVUZXh0Tm9kZShTdHJpbmcoYykpIDogYyk7CiAgfQp9CgpMRy51dGlsID0gewogIC8vIGVs"
            "KHRhZywge2NsYXNzLCB0ZXh0LCBhdHRyc30sIGNoaWxkcmVuPyk6IGFuIGVsZW1lbnQ7IHRleHQg"
            "Z29lcyBpbiBhcyB0ZXh0Q29udGVudCBvbmx5LCBhbmQKICAvLyBzdHJpbmcgY2hpbGRyZW4gYmVj"
            "b21lIHRleHQgbm9kZXMuCiAgZWwodGFnLCBvcHRzLCBjaGlsZHJlbikgewogICAgY29uc3QgbyA9"
            "IG9wdHMgfHwge307CiAgICBjb25zdCBub2RlID0gZG9jdW1lbnQuY3JlYXRlRWxlbWVudCh0YWcp"
            "OwogICAgaWYgKG8uY2xhc3MpIG5vZGUuY2xhc3NOYW1lID0gby5jbGFzczsKICAgIGlmIChvLnRl"
            "eHQgIT09IHVuZGVmaW5lZCAmJiBvLnRleHQgIT09IG51bGwpIG5vZGUudGV4dENvbnRlbnQgPSBT"
            "dHJpbmcoby50ZXh0KTsKICAgIHNldEF0dHJzKG5vZGUsIG8uYXR0cnMpOwogICAgYXBwZW5kKG5v"
            "ZGUsIGNoaWxkcmVuKTsKICAgIHJldHVybiBub2RlOwogIH0sCgogIC8vIHN2Zyh0YWcsIGF0dHJz"
            "LCBjaGlsZHJlbj8pOiBhbiBTVkcgZWxlbWVudC4gQSBub24tZmluaXRlIG51bWJlciAoTmFOLCDC"
            "sUluZmluaXR5KSB0aHJvd3MsIHNvIGEKICAvLyBiYWQgY2hhcnQgdmFsdWUgbmV2ZXIgcmVhY2hl"
            "cyBhbiBhdHRyaWJ1dGUuCiAgc3ZnKHRhZywgYXR0cnMsIGNoaWxkcmVuKSB7CiAgICBjb25zdCBu"
            "b2RlID0gZG9jdW1lbnQuY3JlYXRlRWxlbWVudE5TKFNWR19OUywgdGFnKTsKICAgIGZvciAoY29u"
            "c3QgayBvZiBPYmplY3Qua2V5cyhhdHRycyB8fCB7fSkpIHsKICAgICAgY29uc3QgdiA9IGF0dHJz"
            "W2tdOwogICAgICBpZiAodHlwZW9mIHYgPT09ICJudW1iZXIiICYmICFOdW1iZXIuaXNGaW5pdGUo"
            "dikpIHRocm93IG5ldyBFcnJvcihgTGFkYUdsYXNzOiBub24tZmluaXRlICR7a309JHt2fSBvbiA8"
            "JHt0YWd9PmApOwogICAgfQogICAgc2V0QXR0cnMobm9kZSwgYXR0cnMpOwogICAgYXBwZW5kKG5v"
            "ZGUsIGNoaWxkcmVuKTsKICAgIHJldHVybiBub2RlOwogIH0sCgogIC8vIGZvY3VzYWJsZXMocm9v"
            "dCk6IHRoZSBlbGVtZW50cyBUYWIgY2FuIHJlYWNoIGluc2lkZSByb290LCBpbiBkb2N1bWVudCBv"
            "cmRlci4KICBmb2N1c2FibGVzKHJvb3QpIHsKICAgIGNvbnN0IHNlbCA9ICdhW2hyZWZdLCBhcmVh"
            "W2hyZWZdLCBidXR0b24sIGlucHV0LCBzZWxlY3QsIHRleHRhcmVhLCBpZnJhbWUsIHN1bW1hcnks"
            "IGF1ZGlvW2NvbnRyb2xzXSwgdmlkZW9bY29udHJvbHNdLCBbY29udGVudGVkaXRhYmxlXTpub3Qo"
            "W2NvbnRlbnRlZGl0YWJsZT0iZmFsc2UiXSksIFt0YWJpbmRleF0nOwogICAgcmV0dXJuIEFycmF5"
            "LmZyb20ocm9vdC5xdWVyeVNlbGVjdG9yQWxsKHNlbCkpLmZpbHRlcigoZSkgPT4KICAgICAgIWUu"
            "ZGlzYWJsZWQgJiYgZS5nZXRBdHRyaWJ1dGUoInRhYmluZGV4IikgIT09ICItMSIgJiYgIShlLnR5"
            "cGUgPT09ICJoaWRkZW4iICYmIGUudGFnTmFtZSA9PT0gIklOUFVUIikgJiYKICAgICAgIWUuY2xv"
            "c2VzdCgiW2hpZGRlbl0sIFtpbmVydF0iKSAmJiBlLmdldENsaWVudFJlY3RzKCkubGVuZ3RoID4g"
            "MCk7CiAgfSwKCiAgcmVkdWNlZE1vdGlvbigpIHsKICAgIHJldHVybiB0eXBlb2YgbWF0Y2hNZWRp"
            "YSA9PT0gImZ1bmN0aW9uIiAmJiBtYXRjaE1lZGlhKCIocHJlZmVycy1yZWR1Y2VkLW1vdGlvbjog"
            "cmVkdWNlKSIpLm1hdGNoZXM7CiAgfSwKCiAgLy8gb25LZXkoZWwsIHsiRXNjYXBlIjogZm4sICJT"
            "aGlmdCtUYWIiOiBmbiwgIk1vZCtrIjogZm59KToga2V5ZG93biBzaG9ydGN1dHMgb24gZWwuIE1v"
            "ZCBpcyBNZXRhCiAgLy8gb24gQXBwbGUgcGxhdGZvcm1zIGFuZCBDdHJsIGVsc2V3aGVyZTsgbW9k"
            "aWZpZXJzIG11c3QgbWF0Y2ggZXhhY3RseTsgbGV0dGVycyBpZ25vcmUgY2FzZS4KICAvLyBmbiBn"
            "ZXRzIHRoZSBldmVudCAoY2FsbCBwcmV2ZW50RGVmYXVsdCB0aGVyZSBpZiBuZWVkZWQpLiBSZXR1"
            "cm5zIGEgZnVuY3Rpb24gdGhhdCByZW1vdmVzIGl0LgogIG9uS2V5KGVsLCBtYXApIHsKICAgIGNv"
            "bnN0IGhhbmRsZXIgPSAoZSkgPT4gewogICAgICBjb25zdCBrID0gZS5rZXkgfHwgIiI7ICAgLy8g"
            "Q2hyb21lJ3MgYXV0b2ZpbGwgZmlyZXMga2V5ZG93biBldmVudHMgd2l0aG91dCBhIGtleQogICAg"
            "ICBjb25zdCBtYWMgPSAvXihNYWN8aVApLy50ZXN0KCh0eXBlb2YgbmF2aWdhdG9yICE9PSAidW5k"
            "ZWZpbmVkIiAmJiBuYXZpZ2F0b3IucGxhdGZvcm0pIHx8ICIiKTsKICAgICAgZm9yIChjb25zdCBj"
            "b21ibyBvZiBPYmplY3Qua2V5cyhtYXApKSB7CiAgICAgICAgY29uc3QgcGFydHMgPSBjb21iby5z"
            "cGxpdCgiKyIpOwogICAgICAgIGNvbnN0IGtleSA9IHBhcnRzLnBvcCgpOwogICAgICAgIGNvbnN0"
            "IHdhbnQgPSB7IGN0cmw6IGZhbHNlLCBtZXRhOiBmYWxzZSwgYWx0OiBmYWxzZSwgc2hpZnQ6IGZh"
            "bHNlIH07CiAgICAgICAgZm9yIChjb25zdCBtIG9mIHBhcnRzKSB7CiAgICAgICAgICBjb25zdCBu"
            "ID0gbS50b0xvd2VyQ2FzZSgpOwogICAgICAgICAgaWYgKG4gPT09ICJtb2QiKSB3YW50W21hYyA/"
            "ICJtZXRhIiA6ICJjdHJsIl0gPSB0cnVlOwogICAgICAgICAgZWxzZSBpZiAobiBpbiB3YW50KSB3"
            "YW50W25dID0gdHJ1ZTsKICAgICAgICB9CiAgICAgICAgY29uc3Qga2V5T2sgPSBrZXkubGVuZ3Ro"
            "ID09PSAxID8gay50b0xvd2VyQ2FzZSgpID09PSBrZXkudG9Mb3dlckNhc2UoKSA6IGsgPT09IGtl"
            "eTsKICAgICAgICBpZiAoa2V5T2sgJiYgISFlLmN0cmxLZXkgPT09IHdhbnQuY3RybCAmJiAhIWUu"
            "bWV0YUtleSA9PT0gd2FudC5tZXRhICYmICEhZS5hbHRLZXkgPT09IHdhbnQuYWx0ICYmICEhZS5z"
            "aGlmdEtleSA9PT0gd2FudC5zaGlmdCkgewogICAgICAgICAgbWFwW2NvbWJvXShlKTsKICAgICAg"
            "ICAgIHJldHVybjsKICAgICAgICB9CiAgICAgIH0KICAgIH07CiAgICBlbC5hZGRFdmVudExpc3Rl"
            "bmVyKCJrZXlkb3duIiwgaGFuZGxlcik7CiAgICByZXR1cm4gKCkgPT4gZWwucmVtb3ZlRXZlbnRM"
            "aXN0ZW5lcigia2V5ZG93biIsIGhhbmRsZXIpOwogIH0sCgogIC8vIHVpZChwcmVmaXgpOiBhIHVu"
            "aXF1ZSBpZCBmb3IgYXJpYS0qIHdpcmluZywgbmV2ZXIgb25lIGFscmVhZHkgdXNlZCBpbiB0aGUg"
            "cGFnZS4KICB1aWQocHJlZml4KSB7CiAgICBsZXQgaWQ7CiAgICBkbyB7IGlkID0gYCR7cHJlZml4"
            "IHx8ICJsZyJ9LSR7Kyt1aWRDb3VudH1gOyB9IHdoaWxlICh0eXBlb2YgZG9jdW1lbnQgIT09ICJ1"
            "bmRlZmluZWQiICYmIGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKGlkKSk7CiAgICByZXR1cm4gaWQ7"
            "CiAgfSwKfTsKCi8vIE92ZXJsYXkgY29yZSAoTGFkYUdsYXNzLm92ZXJsYXkpLCBzaGFyZWQgYnkg"
            "bW9kYWxzLCB0aGUgZHJhd2VyLCB0aGUgcGFsZXR0ZSBhbmQgbGF0ZXIgb3ZlcmxheXMuCi8vIEJ1"
            "aWx0IG9uIHRoZSBuYXRpdmUgPGRpYWxvZz46IHNob3dNb2RhbCgpIGdpdmVzIHRoZSBmb2N1cyB0"
            "cmFwLCB0aGUgdG9wIGxheWVyIGFuZCA6OmJhY2tkcm9wLgovLyAgIG9wZW4oZGlhbG9nLCB7dHJp"
            "Z2dlciwgbW9kYWwgPSB0cnVlLCBvbkNsb3NlfSkgIHNob3cgaXQsIHJlbWVtYmVyIHRoZSB0cmln"
            "Z2VyIChkZWZhdWx0OiB0aGUKLy8gICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg"
            "ICAgICAgICAgICAgICBmb2N1c2VkIGVsZW1lbnQpIGFuZCBhZGQgaXQgdG8gdGhlIHN0YWNrCi8v"
            "ICAgY2xvc2UoZGlhbG9nLCByZXR1cm5WYWx1ZT8pICAgICAgICAgICAgICAgICAgICAgcGxheSB0"
            "aGUgY2xvc2UgYW5pbWF0aW9uLCBjbG9zZSBpdCwgYW5kIHB1dAovLyAgICAgICAgICAgICAgICAg"
            "ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGZvY3VzIGJhY2sgb24gaXRzIHRyaWdn"
            "ZXIKLy8gICBzdGFjaygpICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICB0"
            "aGUgb3BlbiBvdmVybGF5cywgbmV3ZXN0IGxhc3QgKGluY2wuIGNsb3Npbmcgb25lcykKLy8gICBp"
            "c09wZW4oZGlhbG9nKSAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBvcGVuIGFuZCBu"
            "b3QgY2xvc2luZwovLyBvcGVuKCkgZHVyaW5nIHRoZSBjbG9zZSBhbmltYXRpb24gY2FuY2VscyB0"
            "aGUgY2xvc2U6IHRoZSBkaWFsb2cgc3RheXMgb3BlbiwgYXMgaXQgd2FzLgovLyBFc2MgY2xvc2Vz"
            "IG9ubHkgdGhlIG5ld2VzdCBvdmVybGF5LiBBIGNsaWNrIG9uIGEgbW9kYWwncyBiYWNrZHJvcCBj"
            "bG9zZXMgaXQgdW5sZXNzIHRoZSBkaWFsb2cgaGFzCi8vIGRhdGEtbGctc3RhdGljLiBBIDxidXR0"
            "b24gdHlwZT0iYnV0dG9uIiBkYXRhLWxnLWNsb3NlIHZhbHVlPSLigKYiPiBjbG9zZXMgaXRzIGRp"
            "YWxvZyB3aXRoIHRoYXQKLy8gdmFsdWUgYW5kIHNraXBzIGZvcm0gdmFsaWRhdGlvbiAodXNlIGl0"
            "IGZvciBDYW5jZWwsIHNvIEVudGVyIGluIGEgZmllbGQgbmV2ZXIgbWVhbnMgQ2FuY2VsKS4gQQov"
            "LyA8Zm9ybSBtZXRob2Q9ImRpYWxvZyI+IGluc2lkZSBjbG9zZXMgaXQgdGhyb3VnaCBjbG9zZSgp"
            "LCB3aXRoIHRoZSBzdWJtaXQgYnV0dG9uJ3MgdmFsdWUuIEhvd2V2ZXIgYSBkaWFsb2cgY2xvc2Vz"
            "IChldmVuIGRpYWxvZy5jbG9zZSgpIGZyb20gdGhlIGFwcCksIHRoZSBzdGFjaywgdGhlIGZvY3Vz"
            "Ci8vIGFuZCBvbkNsb3NlIGFyZSBzZXR0bGVkIG9uY2U6IGF0IG9uY2UgZm9yIGNsb3NlKCksIGFu"
            "ZCBvdGhlcndpc2Ugd2hlbiBpdHMgb3BlbiBhdHRyaWJ1dGUgZ29lcwovLyAoYSBNdXRhdGlvbk9i"
            "c2VydmVyLCB3aGljaCB1bmxpa2UgdGhlICJjbG9zZSIgZXZlbnQgZG9lc24ndCB3YWl0IGZvciBh"
            "IHJlbmRlcmVkIGZyYW1lKS4gRWFjaAovLyBvcGVuaW5nIGhhcyBpdHMgb3duIGdlbmVyYXRpb24s"
            "IHNvIGEgbGF0ZSBjbG9zZSBldmVudCwgYW5pbWF0aW9uZW5kIG9yIHRpbWVyIGZyb20gYW4gZWFy"
            "bGllcgovLyBvcGVuaW5nIG5ldmVyIHNldHRsZXMgYSByZW9wZW5lZCBkaWFsb2cuIEFuIG9wZW4g"
            "b3ZlcmxheSByZW1vdmVkIGZyb20gdGhlIGRvY3VtZW50IHdpdGhvdXQgYmVpbmcKLy8gY2xvc2Vk"
            "IGlzIHBydW5lZCAoc2V0dGxlZCwgb25DbG9zZSBjYWxsZWQpIGJlZm9yZSB0aGUgc3RhY2sgaXMg"
            "dXNlZC4KLy8gTEcuX292ZXJsYXlDaGFuZ2U6IGZ1bmN0aW9ucyBjYWxsZWQgYWZ0ZXIgYW4gb3Zl"
            "cmxheSBlbnRlcnMgb3IgbGVhdmVzIHRoZSBzdGFjayAodGhlIHRvYXN0ZXIKLy8gZm9sbG93cyB0"
            "aGUgbmV3ZXN0IG1vZGFsIHdpdGggaXQpLgpjb25zdCBvdmVybGF5U3RhY2sgPSBbXTsKY29uc3Qg"
            "b3ZlcmxheVN0YXRlID0gbmV3IFdlYWtNYXAoKTsgICAvLyBkaWFsb2cgLT4ge2dlbiwgdHJpZ2dl"
            "ciwgbW9kYWwsIG9uQ2xvc2UsIGNsb3NpbmcsIHRpbWVyLCBvbkVuZH0KY29uc3Qgb3ZlcmxheVdp"
            "cmVkID0gbmV3IFdlYWtTZXQoKTsKbGV0IG92ZXJsYXlHZW4gPSAwOwpMRy5fb3ZlcmxheUNoYW5n"
            "ZSA9IFtdOwoKZnVuY3Rpb24gb3ZlcmxheUNoYW5nZWQoKSB7CiAgZm9yIChjb25zdCBmbiBvZiBM"
            "Ry5fb3ZlcmxheUNoYW5nZSkgewogICAgdHJ5IHsgZm4oKTsgfSBjYXRjaCAoZSkgeyBjb25zb2xl"
            "LmVycm9yKCJMYWRhR2xhc3Mgb3ZlcmxheSBjaGFuZ2U6IiwgZSk7IH0KICB9Cn0KCmZ1bmN0aW9u"
            "IG92ZXJsYXlJc0RpYWxvZyhkKSB7CiAgcmV0dXJuIHR5cGVvZiBIVE1MRGlhbG9nRWxlbWVudCA9"
            "PT0gImZ1bmN0aW9uIiAmJiBkIGluc3RhbmNlb2YgSFRNTERpYWxvZ0VsZW1lbnQ7Cn0KCi8vIFRo"
            "ZSBjbG9zZSBhbmltYXRpb24gaXMgd2hhdGV2ZXIgdGhlIENTUyBnaXZlcyBbZGF0YS1sZy1jbG9z"
            "aW5nXTsgbm9uZSAob3IgcmVkdWNlZCBtb3Rpb24pIGNsb3NlcyBhdCBvbmNlLgpmdW5jdGlvbiBv"
            "dmVybGF5QW5pbWF0ZXMoZCkgewogIGlmIChMRy51dGlsLnJlZHVjZWRNb3Rpb24oKSkgcmV0dXJu"
            "IGZhbHNlOwogIGNvbnN0IGNzID0gZ2V0Q29tcHV0ZWRTdHlsZShkKTsKICByZXR1cm4gY3MuYW5p"
            "bWF0aW9uTmFtZSAhPT0gIm5vbmUiICYmIHBhcnNlRmxvYXQoY3MuYW5pbWF0aW9uRHVyYXRpb24p"
            "ID4gMDsKfQoKLy8gb3ZlcmxheUZpbmlzaChkLCBnZW4/KTogc2V0dGxlIHRoZSBvcGVuaW5nIGBn"
            "ZW5gIChkZWZhdWx0OiB0aGUgY3VycmVudCBvbmUpIG9uY2UuCmZ1bmN0aW9uIG92ZXJsYXlGaW5p"
            "c2goZCwgZ2VuKSB7CiAgY29uc3Qgc3QgPSBvdmVybGF5U3RhdGUuZ2V0KGQpOwogIGNvbnN0IGkg"
            "PSBvdmVybGF5U3RhY2suaW5kZXhPZihkKTsKICBpZiAoIXN0IHx8IGkgPCAwKSByZXR1cm47ICAg"
            "ICAgICAgICAgICAgICAgICAgICAgIC8vIG5vdCBvdXJzLCBvciBhbHJlYWR5IHNldHRsZWQKICBp"
            "ZiAoZ2VuICE9PSB1bmRlZmluZWQgJiYgZ2VuICE9PSBzdC5nZW4pIHJldHVybjsgIC8vIGFuIGVh"
            "cmxpZXIgb3BlbmluZydzIGxhdGUgc2lnbmFsCiAgY29uc3Qgd2FzVG9wID0gaSA9PT0gb3Zlcmxh"
            "eVN0YWNrLmxlbmd0aCAtIDE7CiAgb3ZlcmxheVN0YWNrLnNwbGljZShpLCAxKTsKICBjbGVhclRp"
            "bWVvdXQoc3QudGltZXIpOwogIGlmIChzdC5vbkVuZCkgZC5yZW1vdmVFdmVudExpc3RlbmVyKCJh"
            "bmltYXRpb25lbmQiLCBzdC5vbkVuZCk7CiAgZC5yZW1vdmVBdHRyaWJ1dGUoImRhdGEtbGctY2xv"
            "c2luZyIpOwogIG92ZXJsYXlTdGF0ZS5kZWxldGUoZCk7CiAgLy8gT25seSB0aGUgbmV3ZXN0IG92"
            "ZXJsYXkgaGFuZHMgZm9jdXMgYmFjazogYW4gb2xkZXIgb25lIGNsb3NpbmcgdW5kZXJuZWF0aCBs"
            "ZWF2ZXMgaXQgd2hlcmUgaXQgaXMuCiAgLy8gQSByZW1vdmVkIGRpYWxvZyBvbmx5IGRvZXMgc28g"
            "d2hlbiBmb2N1cyB3YXMgbG9zdCB3aXRoIGl0IChpdCBjYW4ndCBob2xkIGZvY3VzIGFueSBtb3Jl"
            "KS4KICBjb25zdCBsb3N0ID0gIWRvY3VtZW50LmFjdGl2ZUVsZW1lbnQgfHwgZG9jdW1lbnQuYWN0"
            "aXZlRWxlbWVudCA9PT0gZG9jdW1lbnQuYm9keTsKICBpZiAod2FzVG9wICYmIChkLmlzQ29ubmVj"
            "dGVkIHx8IGxvc3QpKSB7CiAgICBjb25zdCB0ID0gb3ZlcmxheVJldHVyblRhcmdldChzdC50cmln"
            "Z2VyKTsKICAgIGlmICh0KSB0LmZvY3VzKCk7CiAgfQogIG92ZXJsYXlDaGFuZ2VkKCk7CiAgaWYg"
            "KHR5cGVvZiBzdC5vbkNsb3NlID09PSAiZnVuY3Rpb24iKSBzdC5vbkNsb3NlKGQucmV0dXJuVmFs"
            "dWUpOwp9CgovLyBXaGVyZSBmb2N1cyBnb2VzIGJhY2sgdG86IHRoZSB0cmlnZ2VyLCBvciB3aGVu"
            "IGl0IGNhbid0IHRha2UgZm9jdXMgYW55IG1vcmUgKHJlbW92ZWQsIG9yIGhpZGRlbiBsaWtlCi8v"
            "IHRoZSBpdGVtIG9mIGEgbWVudSB0aGF0IGNsb3NlZCB3aGVuIHRoaXMgb3ZlcmxheSBvcGVuZWQg"
            "b3ZlciBpdCkgdGhlIHRyaWdnZXIgb2YgdGhlIGZsb2F0aW5nIHBhbmVsCi8vIHRoYXQgaGVsZCBp"
            "dCAoTEcuX2Zsb2F0LCBmb2xsb3dpbmcgaXRzIHJldHVyblRvIGNoYWluKSwgZWxzZSB0aGUgZmly"
            "c3QgY29udHJvbCBvZiB0aGUgb3ZlcmxheSBub3cKLy8gb24gdG9wLiBOdWxsIHdoZW4gdGhlcmUg"
            "aXMgbm93aGVyZSBzZW5zaWJsZS4KZnVuY3Rpb24gb3ZlcmxheVJldHVyblRhcmdldCh0cmlnZ2Vy"
            "KSB7CiAgY29uc3Qgb2sgPSAoeCkgPT4gISF4ICYmIHguaXNDb25uZWN0ZWQgJiYgdHlwZW9mIHgu"
            "Zm9jdXMgPT09ICJmdW5jdGlvbiIgJiYgeC5nZXRDbGllbnRSZWN0cygpLmxlbmd0aCA+IDA7CiAg"
            "bGV0IHQgPSB0cmlnZ2VyOwogIGZvciAobGV0IG4gPSAwOyB0ICYmICFvayh0KSAmJiBuIDwgMTA7"
            "IG4rKykgdCA9IExHLl9mbG9hdCA/IExHLl9mbG9hdC5iYWNrRm9yKHQpIDogbnVsbDsKICBpZiAo"
            "b2sodCkpIHJldHVybiB0OwogIGNvbnN0IHRvcCA9IG92ZXJsYXlTdGFja1tvdmVybGF5U3RhY2su"
            "bGVuZ3RoIC0gMV07CiAgcmV0dXJuIHRvcCA/IExHLnV0aWwuZm9jdXNhYmxlcyh0b3ApLmZpbmQo"
            "b2spIHx8IG51bGwgOiBudWxsOwp9CgovLyBTZXR0bGUgb3BlbiBvdmVybGF5cyB0aGF0IHdlcmUg"
            "cmVtb3ZlZCBmcm9tIHRoZSBkb2N1bWVudCB3aXRob3V0IGJlaW5nIGNsb3NlZC4KZnVuY3Rpb24g"
            "b3ZlcmxheVBydW5lKCkgewogIGZvciAoY29uc3QgZCBvZiBvdmVybGF5U3RhY2suc2xpY2UoKS5y"
            "ZXZlcnNlKCkpIGlmICghZC5pc0Nvbm5lY3RlZCkgb3ZlcmxheUZpbmlzaChkKTsKfQoKZnVuY3Rp"
            "b24gb3ZlcmxheVdpcmUoZCkgewogIGlmIChvdmVybGF5V2lyZWQuaGFzKGQpKSByZXR1cm47CiAg"
            "b3ZlcmxheVdpcmVkLmFkZChkKTsKICAvLyBCb3RoIG9ubHkgY291bnQgd2hpbGUgdGhlIGRpYWxv"
            "ZyBpcyBjbG9zZWQ6IGJ5IHRoZSB0aW1lIGEgcXVldWVkIGNsb3NlIGV2ZW50IChvciB0aGUgcmVj"
            "b3JkIG9mCiAgLy8gb3BlbigpIGRyb3BwaW5nIGFuIGFwcC1zZXQgb3BlbiBhdHRyaWJ1dGUpIGFy"
            "cml2ZXMsIHRoZSBkaWFsb2cgbWF5IGJlIG9wZW4gYWdhaW4uCiAgZC5hZGRFdmVudExpc3RlbmVy"
            "KCJjbG9zZSIsICgpID0+IHsgaWYgKCFkLm9wZW4pIG92ZXJsYXlGaW5pc2goZCk7IH0pOwogIGlm"
            "ICh0eXBlb2YgTXV0YXRpb25PYnNlcnZlciA9PT0gImZ1bmN0aW9uIikgewogICAgbmV3IE11dGF0"
            "aW9uT2JzZXJ2ZXIoKCkgPT4geyBpZiAoIWQub3Blbikgb3ZlcmxheUZpbmlzaChkKTsgfSkub2Jz"
            "ZXJ2ZShkLCB7IGF0dHJpYnV0ZXM6IHRydWUsIGF0dHJpYnV0ZUZpbHRlcjogWyJvcGVuIl0gfSk7"
            "CiAgfQogIC8vIFRoZSBicm93c2VyJ3MgRXNjIChjbG9zZSByZXF1ZXN0KSBvbiBhIG1vZGFsOiBy"
            "dW4gaXQgdGhyb3VnaCBjbG9zZSgpIHNvIGl0IGFuaW1hdGVzLgogIGQuYWRkRXZlbnRMaXN0ZW5l"
            "cigiY2FuY2VsIiwgKGUpID0+IHsKICAgIGlmICghb3ZlcmxheVN0YXRlLmhhcyhkKSkgcmV0dXJu"
            "OwogICAgZS5wcmV2ZW50RGVmYXVsdCgpOwogICAgTEcub3ZlcmxheS5jbG9zZShkLCAiIik7CiAg"
            "fSk7CiAgLy8gQmFja2Ryb3A6IHRoZSBwcmVzcyBhbmQgdGhlIGNsaWNrIGJvdGggbGFuZCBvbiB0"
            "aGUgZGlhbG9nIGl0c2VsZiwgb3V0c2lkZSBpdHMgYm94LiAoQSBkcmFnCiAgLy8gdGhhdCBzdGFy"
            "dHMgaW5zaWRlIGFuZCBlbmRzIG91dHNpZGUgZG9lc24ndCBjb3VudC4pCiAgbGV0IGRvd25PdXRz"
            "aWRlID0gZmFsc2U7CiAgY29uc3Qgb3V0c2lkZSA9IChlKSA9PiB7CiAgICBpZiAoZS50YXJnZXQg"
            "IT09IGQpIHJldHVybiBmYWxzZTsKICAgIGNvbnN0IHIgPSBkLmdldEJvdW5kaW5nQ2xpZW50UmVj"
            "dCgpOwogICAgcmV0dXJuIGUuY2xpZW50WCA8IHIubGVmdCB8fCBlLmNsaWVudFggPiByLnJpZ2h0"
            "IHx8IGUuY2xpZW50WSA8IHIudG9wIHx8IGUuY2xpZW50WSA+IHIuYm90dG9tOwogIH07CiAgZC5h"
            "ZGRFdmVudExpc3RlbmVyKCJwb2ludGVyZG93biIsIChlKSA9PiB7IGRvd25PdXRzaWRlID0gb3V0"
            "c2lkZShlKTsgfSk7CiAgZC5hZGRFdmVudExpc3RlbmVyKCJjbGljayIsIChlKSA9PiB7CiAgICBj"
            "b25zdCBzdCA9IG92ZXJsYXlTdGF0ZS5nZXQoZCk7CiAgICBjb25zdCBoaXQgPSBkb3duT3V0c2lk"
            "ZSAmJiBvdXRzaWRlKGUpOwogICAgZG93bk91dHNpZGUgPSBmYWxzZTsKICAgIGlmIChoaXQgJiYg"
            "c3QgJiYgc3QubW9kYWwgJiYgIWQuaGFzQXR0cmlidXRlKCJkYXRhLWxnLXN0YXRpYyIpKSBMRy5v"
            "dmVybGF5LmNsb3NlKGQsICIiKTsKICB9KTsKfQoKTEcub3ZlcmxheSA9IHsKICBvcGVuKGQsIG9w"
            "dHMpIHsKICAgIGlmICghb3ZlcmxheUlzRGlhbG9nKGQpKSB0aHJvdyBuZXcgVHlwZUVycm9yKCJM"
            "YWRhR2xhc3Mub3ZlcmxheS5vcGVuOiBleHBlY3RlZCBhIDxkaWFsb2c+IGVsZW1lbnQiKTsKICAg"
            "IGNvbnN0IG8gPSBvcHRzIHx8IHt9OwogICAgb3ZlcmxheVBydW5lKCk7CiAgICBjb25zdCBjdXIg"
            "PSBvdmVybGF5U3RhdGUuZ2V0KGQpOwogICAgaWYgKGN1ciAmJiBjdXIuY2xvc2luZyAmJiBkLm9w"
            "ZW4pIHsKICAgICAgLy8gUmVvcGVuZWQgZHVyaW5nIGl0cyBjbG9zZSBhbmltYXRpb246IGNhbmNl"
            "bCB0aGUgY2xvc2UgYW5kIGtlZXAgdGhpcyBvcGVuaW5nIChzYW1lIHBsYWNlIGluCiAgICAgIC8v"
            "IHRoZSBzdGFjaywgc2FtZSB0cmlnZ2VyIGFuZCBvbkNsb3NlKTsgYSBsYXRlIGFuaW1hdGlvbmVu"
            "ZCBvciB0aW1lciBubyBsb25nZXIgc2V0dGxlcyBpdC4KICAgICAgY2xlYXJUaW1lb3V0KGN1ci50"
            "aW1lcik7CiAgICAgIGlmIChjdXIub25FbmQpIGQucmVtb3ZlRXZlbnRMaXN0ZW5lcigiYW5pbWF0"
            "aW9uZW5kIiwgY3VyLm9uRW5kKTsKICAgICAgZC5yZW1vdmVBdHRyaWJ1dGUoImRhdGEtbGctY2xv"
            "c2luZyIpOwogICAgICBjdXIuZ2VuID0gKytvdmVybGF5R2VuOwogICAgICBjdXIuY2xvc2luZyA9"
            "IGZhbHNlOyBjdXIudGltZXIgPSAwOyBjdXIub25FbmQgPSBudWxsOwogICAgICByZXR1cm47CiAg"
            "ICB9CiAgICBpZiAoY3VyKSByZXR1cm47ICAgLy8gYWxyZWFkeSBvcGVuCiAgICBvdmVybGF5V2ly"
            "ZShkKTsKICAgIGNvbnN0IHRyaWdnZXIgPSBvLnRyaWdnZXIgfHwgKGRvY3VtZW50LmFjdGl2ZUVs"
            "ZW1lbnQgIT09IGRvY3VtZW50LmJvZHkgPyBkb2N1bWVudC5hY3RpdmVFbGVtZW50IDogbnVsbCk7"
            "CiAgICBkLnJlbW92ZUF0dHJpYnV0ZSgiZGF0YS1sZy1jbG9zaW5nIik7CiAgICAvLyBPcGVuZWQg"
            "b3V0c2lkZSB0aGUgb3ZlcmxheSBjb3JlIChhbiBvcGVuIGF0dHJpYnV0ZSk6IGRyb3AgaXQgd2l0"
            "aG91dCBhIGNsb3NlIGV2ZW50LCB0aGVuIHJlb3BlbiBwcm9wZXJseS4KICAgIGlmIChkLm9wZW4p"
            "IGQucmVtb3ZlQXR0cmlidXRlKCJvcGVuIik7CiAgICAvLyBTaG93biBmaXJzdCwgc28gYSBkaWFs"
            "b2cgdGhlIGJyb3dzZXIgcmVmdXNlcyAoZS5nLiBub3QgaW4gdGhlIGRvY3VtZW50KSBuZXZlciBl"
            "bnRlcnMgdGhlIHN0YWNrLgogICAgaWYgKG8ubW9kYWwgPT09IGZhbHNlKSBkLnNob3coKTsgZWxz"
            "ZSBkLnNob3dNb2RhbCgpOwogICAgb3ZlcmxheVN0YXRlLnNldChkLCB7IGdlbjogKytvdmVybGF5"
            "R2VuLCB0cmlnZ2VyLCBtb2RhbDogby5tb2RhbCAhPT0gZmFsc2UsIG9uQ2xvc2U6IG8ub25DbG9z"
            "ZSwgY2xvc2luZzogZmFsc2UsIHRpbWVyOiAwLCBvbkVuZDogbnVsbCB9KTsKICAgIG92ZXJsYXlT"
            "dGFjay5wdXNoKGQpOwogICAgb3ZlcmxheUNoYW5nZWQoKTsKICB9LAoKICBjbG9zZShkLCByZXR1"
            "cm5WYWx1ZSkgewogICAgY29uc3Qgc3QgPSBvdmVybGF5U3RhdGUuZ2V0KGQpOwogICAgaWYgKCFz"
            "dCkgeyBpZiAob3ZlcmxheUlzRGlhbG9nKGQpICYmIGQub3BlbikgZC5jbG9zZShyZXR1cm5WYWx1"
            "ZSk7IHJldHVybjsgfQogICAgaWYgKHN0LmNsb3NpbmcpIHJldHVybjsKICAgIHN0LmNsb3Npbmcg"
            "PSB0cnVlOwogICAgY29uc3QgZ2VuID0gc3QuZ2VuOwogICAgY29uc3QgZG9uZSA9ICgpID0+IHsK"
            "ICAgICAgY29uc3QgY3VyID0gb3ZlcmxheVN0YXRlLmdldChkKTsKICAgICAgaWYgKCFjdXIgfHwg"
            "Y3VyLmdlbiAhPT0gZ2VuKSByZXR1cm47ICAgLy8gc2V0dGxlZCBhbHJlYWR5LCBtYXliZSByZW9w"
            "ZW5lZCBzaW5jZQogICAgICBpZiAoZC5vcGVuKSBkLmNsb3NlKHJldHVyblZhbHVlID09PSB1bmRl"
            "ZmluZWQgPyAiIiA6IFN0cmluZyhyZXR1cm5WYWx1ZSkpOwogICAgICBvdmVybGF5RmluaXNoKGQs"
            "IGdlbik7CiAgICB9OwogICAgZC5zZXRBdHRyaWJ1dGUoImRhdGEtbGctY2xvc2luZyIsICIiKTsK"
            "ICAgIGlmICghb3ZlcmxheUFuaW1hdGVzKGQpKSB7IGRvbmUoKTsgcmV0dXJuOyB9CiAgICBzdC5v"
            "bkVuZCA9IChlKSA9PiB7IGlmIChlLnRhcmdldCA9PT0gZCkgZG9uZSgpOyB9OwogICAgZC5hZGRF"
            "dmVudExpc3RlbmVyKCJhbmltYXRpb25lbmQiLCBzdC5vbkVuZCk7CiAgICBzdC50aW1lciA9IHNl"
            "dFRpbWVvdXQoZG9uZSwgNjAwKTsgICAvLyBpbiBjYXNlIGFuaW1hdGlvbmVuZCBuZXZlciBjb21l"
            "cwogIH0sCgogIHN0YWNrKCkgewogICAgb3ZlcmxheVBydW5lKCk7CiAgICByZXR1cm4gb3Zlcmxh"
            "eVN0YWNrLnNsaWNlKCk7CiAgfSwKCiAgLy8gaXNPcGVuKGQpOiBpbiB0aGUgc3RhY2sgYW5kIG5v"
            "dCBwbGF5aW5nIGl0cyBjbG9zZSBhbmltYXRpb24gKG9wZW4oKSB0aGVuIGNhbmNlbHMgdGhlIGNs"
            "b3NlKS4KICBpc09wZW4oZCkgewogICAgb3ZlcmxheVBydW5lKCk7CiAgICBjb25zdCBzdCA9IG92"
            "ZXJsYXlTdGF0ZS5nZXQoZCk7CiAgICByZXR1cm4gISFzdCAmJiAhc3QuY2xvc2luZzsKICB9LAp9"
            "OwoKTEcuX2luaXQucHVzaCgoKSA9PiB7CiAgLy8gRXNjIGNsb3NlcyB0aGUgbmV3ZXN0IG92ZXJs"
            "YXkgb25seS4gQnViYmxlIHBoYXNlLCBzbyBhIHdpZGdldCBpbnNpZGUgdGhhdCBoYW5kbGVzIEVz"
            "YyBpdHNlbGYKICAvLyAoYW5kIGNhbGxzIHByZXZlbnREZWZhdWx0KSB3aW5zOyBwcmV2ZW50RGVm"
            "YXVsdCBoZXJlIGFsc28gc3RvcHMgdGhlIGJyb3dzZXIgY2xvc2luZyBhIGxvd2VyIG1vZGFsLgog"
            "IGRvY3VtZW50LmFkZEV2ZW50TGlzdGVuZXIoImtleWRvd24iLCAoZSkgPT4gewogICAgaWYgKGUu"
            "a2V5ICE9PSAiRXNjYXBlIiB8fCBlLmRlZmF1bHRQcmV2ZW50ZWQgfHwgZS5pc0NvbXBvc2luZykg"
            "cmV0dXJuOwogICAgb3ZlcmxheVBydW5lKCk7CiAgICBpZiAoIW92ZXJsYXlTdGFjay5sZW5ndGgp"
            "IHJldHVybjsKICAgIGUucHJldmVudERlZmF1bHQoKTsKICAgIExHLm92ZXJsYXkuY2xvc2Uob3Zl"
            "cmxheVN0YWNrW292ZXJsYXlTdGFjay5sZW5ndGggLSAxXSwgIiIpOwogIH0pOwogIGRvY3VtZW50"
            "LmFkZEV2ZW50TGlzdGVuZXIoImNsaWNrIiwgKGUpID0+IHsKICAgIGNvbnN0IHQgPSBlLnRhcmdl"
            "dDsKICAgIGNvbnN0IGIgPSB0ICYmIHR5cGVvZiB0LmNsb3Nlc3QgPT09ICJmdW5jdGlvbiIgPyB0"
            "LmNsb3Nlc3QoIltkYXRhLWxnLWNsb3NlXSIpIDogbnVsbDsKICAgIGNvbnN0IGQgPSBiID8gYi5j"
            "bG9zZXN0KCJkaWFsb2ciKSA6IG51bGw7CiAgICBpZiAoIWQgfHwgIW92ZXJsYXlTdGF0ZS5oYXMo"
            "ZCkpIHJldHVybjsKICAgIGUucHJldmVudERlZmF1bHQoKTsKICAgIExHLm92ZXJsYXkuY2xvc2Uo"
            "ZCwgYi52YWx1ZSAhPT0gdW5kZWZpbmVkID8gYi52YWx1ZSA6ICIiKTsKICB9KTsKICAvLyA8Zm9y"
            "bSBtZXRob2Q9ImRpYWxvZyI+IGluIGFuIG9wZW4gb3ZlcmxheTogY2xvc2UgdGhyb3VnaCBjbG9z"
            "ZSgpIChhbmltYXRlZCkgd2l0aCB0aGUKICAvLyBzdWJtaXR0ZXIncyB2YWx1ZSwgaW5zdGVhZCBv"
            "ZiB0aGUgYnJvd3NlcidzIGluc3RhbnQgY2xvc2UuCiAgZG9jdW1lbnQuYWRkRXZlbnRMaXN0ZW5l"
            "cigic3VibWl0IiwgKGUpID0+IHsKICAgIGNvbnN0IGYgPSBlLnRhcmdldDsKICAgIGlmICghZiB8"
            "fCBmLm1ldGhvZCAhPT0gImRpYWxvZyIgfHwgZS5kZWZhdWx0UHJldmVudGVkKSByZXR1cm47CiAg"
            "ICBjb25zdCBkID0gZi5jbG9zZXN0KCJkaWFsb2ciKTsKICAgIGlmICghZCB8fCAhb3ZlcmxheVN0"
            "YXRlLmhhcyhkKSkgcmV0dXJuOwogICAgZS5wcmV2ZW50RGVmYXVsdCgpOwogICAgTEcub3Zlcmxh"
            "eS5jbG9zZShkLCBlLnN1Ym1pdHRlciAmJiBlLnN1Ym1pdHRlci52YWx1ZSAhPT0gdW5kZWZpbmVk"
            "ID8gZS5zdWJtaXR0ZXIudmFsdWUgOiAiIik7CiAgfSk7Cn0pOwoKLy8gUGxhY2VtZW50IChMYWRh"
            "R2xhc3MucGxhY2UpIGFuZCB0aGUgZmxvYXRpbmctcGFuZWwgY29yZSBzaGFyZWQgYnkgdGhlIHRv"
            "b2x0aXAsIHBvcG92ZXIsIG1lbnVzIGFuZAovLyBjb21ib2JveCAobGF0ZXIgdGhlIGNoYXJ0IHRv"
            "b2x0aXApLgovLyAgIHBsYWNlKGFuY2hvclJlY3QsIGZsb2F0U2l6ZSwgdmlld3BvcnQsIHNpZGUg"
            "PSAiYm90dG9tIiwgZ2FwID0gNikg4oaSIHt0b3AsIGxlZnQsIHNpZGV9Ci8vICAgICBwdXRzIHRo"
            "ZSBmbG9hdCBvbiBgc2lkZWAgb2YgdGhlIGFuY2hvciAoY2VudHJlZCBhbG9uZyBpdCksIGZsaXBz"
            "IHRvIHRoZSBvcHBvc2l0ZSBzaWRlIHdoZW4gaXQKLy8gICAgIGRvZXNuJ3QgZml0IGJ1dCB0aGUg"
            "b3Bwb3NpdGUgZG9lcywgdGhlbiBjbGFtcHMgaXQgaW5zaWRlIHRoZSB2aWV3cG9ydCB3aXRoIGFu"
            "IDggcHggbWFyZ2luLiBQdXJlLgpjb25zdCBQTEFDRV9NQVJHSU4gPSA4Owpjb25zdCBQTEFDRV9P"
            "UFBPU0lURSA9IHsgdG9wOiAiYm90dG9tIiwgYm90dG9tOiAidG9wIiwgbGVmdDogInJpZ2h0Iiwg"
            "cmlnaHQ6ICJsZWZ0IiB9OwoKTEcucGxhY2UgPSAoYSwgZiwgdnAsIHNpZGUsIGdhcCkgPT4gewog"
            "IGNvbnN0IHMwID0gUExBQ0VfT1BQT1NJVEVbc2lkZV0gPyBzaWRlIDogImJvdHRvbSI7CiAgY29u"
            "c3QgZyA9IGdhcCA9PT0gdW5kZWZpbmVkID8gNiA6IGdhcDsKICBjb25zdCBmaXRzID0gKHMpID0+"
            "IChzID09PSAiYm90dG9tIiA/IGEuYm90dG9tICsgZyArIGYuaGVpZ2h0IDw9IHZwLmhlaWdodCAt"
            "IFBMQUNFX01BUkdJTgogICAgOiBzID09PSAidG9wIiA/IGEudG9wIC0gZyAtIGYuaGVpZ2h0ID49"
            "IFBMQUNFX01BUkdJTgogICAgICA6IHMgPT09ICJyaWdodCIgPyBhLnJpZ2h0ICsgZyArIGYud2lk"
            "dGggPD0gdnAud2lkdGggLSBQTEFDRV9NQVJHSU4KICAgICAgICA6IGEubGVmdCAtIGcgLSBmLndp"
            "ZHRoID49IFBMQUNFX01BUkdJTik7CiAgY29uc3QgcyA9ICFmaXRzKHMwKSAmJiBmaXRzKFBMQUNF"
            "X09QUE9TSVRFW3MwXSkgPyBQTEFDRV9PUFBPU0lURVtzMF0gOiBzMDsKICBsZXQgdG9wLCBsZWZ0"
            "OwogIGlmIChzID09PSAiYm90dG9tIiB8fCBzID09PSAidG9wIikgewogICAgdG9wID0gcyA9PT0g"
            "ImJvdHRvbSIgPyBhLmJvdHRvbSArIGcgOiBhLnRvcCAtIGcgLSBmLmhlaWdodDsKICAgIGxlZnQg"
            "PSBhLmxlZnQgKyAoYS5yaWdodCAtIGEubGVmdCkgLyAyIC0gZi53aWR0aCAvIDI7CiAgfSBlbHNl"
            "IHsKICAgIGxlZnQgPSBzID09PSAicmlnaHQiID8gYS5yaWdodCArIGcgOiBhLmxlZnQgLSBnIC0g"
            "Zi53aWR0aDsKICAgIHRvcCA9IGEudG9wICsgKGEuYm90dG9tIC0gYS50b3ApIC8gMiAtIGYuaGVp"
            "Z2h0IC8gMjsKICB9CiAgY29uc3QgY2xhbXAgPSAodiwgc2l6ZSwgcm9vbSkgPT4gTWF0aC5tYXgo"
            "UExBQ0VfTUFSR0lOLCBNYXRoLm1pbih2LCByb29tIC0gUExBQ0VfTUFSR0lOIC0gc2l6ZSkpOwog"
            "IHJldHVybiB7IHRvcDogY2xhbXAodG9wLCBmLmhlaWdodCwgdnAuaGVpZ2h0KSwgbGVmdDogY2xh"
            "bXAobGVmdCwgZi53aWR0aCwgdnAud2lkdGgpLCBzaWRlOiBzIH07Cn07CgovLyBGbG9hdGluZyBw"
            "YW5lbHMgKExHLl9mbG9hdCwgaW50ZXJuYWwpLiBBIHNob3duIHBhbmVsIGlzIGEgbWFudWFsIHBv"
            "cG92ZXIgd2hlcmUgc3VwcG9ydGVkOiB0aGUgdG9wCi8vIGxheWVyIGtlZXBzIGl0IGFib3ZlIGV2"
            "ZXJ5dGhpbmcgYXQgdmlld3BvcnQgY29vcmRpbmF0ZXMgKGEgZGlhbG9nJ3MgdHJhbnNmb3JtLCBi"
            "YWNrZHJvcC1maWx0ZXIgb3IKLy8gb3ZlcmZsb3cgd291bGQgb3RoZXJ3aXNlIG1vdmUgb3IgY2xp"
            "cCBpdCkuIEEgbW9kYWwgZGlhbG9nIG1ha2VzIHRoZSByZXN0IG9mIHRoZSBwYWdlIGluZXJ0LCBz"
            "byBhCi8vIHBhbmVsIHdob3NlIGhvc3QgKGl0cyB0cmlnZ2VyKSBpcyBpbnNpZGUgYW4gb3BlbiBk"
            "aWFsb2cgaXMgbW92ZWQgaW50byB0aGF0IGRpYWxvZyB3aGlsZSBzaG93biwgYW5kCi8vIHB1dCBi"
            "YWNrIHdoZXJlIGl0IHdhcyB3aGVuIGhpZGRlbiAob25lIHRoZSBzY3JpcHQgbWFkZSwgbmV2ZXIg"
            "cGxhY2VkIGJlZm9yZSwgZ29lcyB0byBib2R5KS4gSXQgaXMKLy8gcGxhY2VkIHdpdGggcGxhY2Uo"
            "KSBhbmQgZm9sbG93cyBzY3JvbGwgYW5kIHJlc2l6ZS4KLy8gICBzaG93KGVsLCB7YW5jaG9yKHNp"
            "emUpIOKGkiByZWN0LCBzaWRlLCBnYXAsIGhvc3R9KSAvIGhpZGUoZWwpIC8gdXBkYXRlKGVsKSAv"
            "IHNob3duKGVsKQovLyAgIG9wZW4oZWwsIHvigKZzaG93IG9wdGlvbnMsIHRyaWdnZXIsIHJldHVy"
            "blRvLCBvbkNsb3NlfSkgLyBjbG9zZShlbCwge2ZvY3VzfSkgLyBpc09wZW4oZWwpIC8gYmFja0Zv"
            "cihub2RlKQovLyAgICAgb3BlbigpIGFsc28gYWRkcyBpdCB0byB0aGUgZGlzbWlzcyBzdGFjazog"
            "RXNjIGNsb3NlcyB0aGUgbmV3ZXN0IChmb2N1cyBiYWNrIG9uIHJldHVyblRvIG9yIHRoZQovLyAg"
            "ICAgdHJpZ2dlciwgYW5kIHRoZSBFc2MgbmV2ZXIgcmVhY2hlcyBhbiBlbmNsb3NpbmcgbW9kYWwp"
            "OyBhIGNsaWNrIG9yIGZvY3VzIG91dHNpZGUgdGhlIHBhbmVsIGFuZAovLyAgICAgaXRzIHRyaWdn"
            "ZXIgY2xvc2VzIGl0OyBzbyBkb2VzIGEgbW9kYWwgb3BlbmluZyBvdmVyIGl0IG9yIGl0cyBkaWFs"
            "b2cgY2xvc2luZy4KY29uc3QgZmxvYXRDYW4gPSB0eXBlb2YgSFRNTEVsZW1lbnQgIT09ICJ1bmRl"
            "ZmluZWQiICYmIHR5cGVvZiBIVE1MRWxlbWVudC5wcm90b3R5cGUuc2hvd1BvcG92ZXIgPT09ICJm"
            "dW5jdGlvbiI7CmNvbnN0IGZsb2F0U2hvd24gPSBuZXcgTWFwKCk7ICAgLy8gZWwgLT4ge2FuY2hv"
            "ciwgc2lkZSwgZ2FwfQpjb25zdCBmbG9hdEhvbWUgPSBuZXcgV2Vha01hcCgpOyAvLyBlbCAtPiBw"
            "bGFjZWhvbGRlciBjb21tZW50IHdoZXJlIGl0IGNhbWUgZnJvbSwgb3IgImJvZHkiCmNvbnN0IGZs"
            "b2F0TGF5ZXJzID0gW107ICAgICAgICAgLy8gbmV3ZXN0IGxhc3Q6IHtlbCwgdHJpZ2dlciwgcmV0"
            "dXJuVG8sIG9uQ2xvc2V9CmNvbnN0IGZsb2F0QmFjayA9IG5ldyBXZWFrTWFwKCk7IC8vIGVsIC0+"
            "IHdoZXJlIGl0cyBmb2N1cyBnb2VzIGJhY2sgdG8gKHJldHVyblRvIG9yIHRyaWdnZXIpLCBrZXB0"
            "IGFmdGVyIGl0IGNsb3NlcwoKZnVuY3Rpb24gZmxvYXRQb3NpdGlvbihlbCkgewogIGNvbnN0IHN0"
            "ID0gZmxvYXRTaG93bi5nZXQoZWwpOwogIGlmICghc3QpIHJldHVybjsKICBjb25zdCBzaXplID0g"
            "eyB3aWR0aDogZWwub2Zmc2V0V2lkdGgsIGhlaWdodDogZWwub2Zmc2V0SGVpZ2h0IH07ICAgLy8g"
            "bGF5b3V0IHNpemU6IHRoZSBvcGVuIGFuaW1hdGlvbidzIHNjYWxlIGRvZXNuJ3QgY291bnQKICBj"
            "b25zdCBwID0gTEcucGxhY2Uoc3QuYW5jaG9yKHNpemUpLCBzaXplLCB7IHdpZHRoOiBkb2N1bWVu"
            "dC5kb2N1bWVudEVsZW1lbnQuY2xpZW50V2lkdGgsIGhlaWdodDogd2luZG93LmlubmVySGVpZ2h0"
            "IH0sIHN0LnNpZGUsIHN0LmdhcCk7CiAgZWwuc3R5bGUuc2V0UHJvcGVydHkoInRvcCIsIGAke01h"
            "dGgucm91bmQocC50b3ApfXB4YCk7ICAgICAvLyB3aG9sZSBwaXhlbHMga2VlcCB0aGUgdGV4dCBj"
            "cmlzcAogIGVsLnN0eWxlLnNldFByb3BlcnR5KCJsZWZ0IiwgYCR7TWF0aC5yb3VuZChwLmxlZnQp"
            "fXB4YCk7CiAgZWwuc2V0QXR0cmlidXRlKCJkYXRhLWxnLXNpZGUiLCBwLnNpZGUpOwp9CgpmdW5j"
            "dGlvbiBmbG9hdExheWVyQ2xvc2UoTCwgZm9jdXMpIHsKICBjb25zdCBpID0gZmxvYXRMYXllcnMu"
            "aW5kZXhPZihMKTsKICBpZiAoaSA8IDApIHJldHVybjsKICBmbG9hdExheWVycy5zcGxpY2UoaSwg"
            "MSk7CiAgTEcuX2Zsb2F0LmhpZGUoTC5lbCk7CiAgLy8gRXNjIGFsd2F5cyBoYW5kcyBmb2N1cyBi"
            "YWNrOyBhbiBvdXRzaWRlIGNsaWNrIG9yIGZvY3VzIG9ubHkgd2hlbiBmb2N1cyB3YXMgaW4gdGhl"
            "IHBhbmVsIChvciBsb3N0KS4KICBjb25zdCBiYWNrID0gTC5yZXR1cm5UbyB8fCBMLnRyaWdnZXI7"
            "CiAgY29uc3QgbG9zdCA9ICFkb2N1bWVudC5hY3RpdmVFbGVtZW50IHx8IGRvY3VtZW50LmFjdGl2"
            "ZUVsZW1lbnQgPT09IGRvY3VtZW50LmJvZHkgfHwgTC5lbC5jb250YWlucyhkb2N1bWVudC5hY3Rp"
            "dmVFbGVtZW50KTsKICBpZiAoKGZvY3VzIHx8IGxvc3QpICYmIGJhY2sgJiYgYmFjay5pc0Nvbm5l"
            "Y3RlZCAmJiB0eXBlb2YgYmFjay5mb2N1cyA9PT0gImZ1bmN0aW9uIikgYmFjay5mb2N1cygpOwog"
            "IGlmICh0eXBlb2YgTC5vbkNsb3NlID09PSAiZnVuY3Rpb24iKSBMLm9uQ2xvc2UoKTsKfQoKLy8g"
            "Q2xvc2UgdGhlIG5ld2VzdCBwYW5lbHMgZG93biB0byB0aGUgZmlyc3Qgb25lIHRoYXQgaG9sZHMg"
            "dGhlIGV2ZW50J3MgdGFyZ2V0IChhIGNsaWNrIG9yIGZvY3VzCi8vIG91dHNpZGUpLiBUaGUgZXZl"
            "bnQgcGF0aCBjb3VudHMgdG9vOiBhIGNsaWNrIG9uIGEgY29udHJvbCB0aGF0IHRoZSBwYW5lbCBy"
            "ZW1vdmVkIG9yIHJlYnVpbHQgd2hpbGUKLy8gaGFuZGxpbmcgaXQgKGEgbm90aWZpY2F0aW9uJ3Mg"
            "cmVtb3ZlIGJ1dHRvbikgaXMgc3RpbGwgYSBjbGljayBpbnNpZGUsIHRob3VnaCB0aGUgdGFyZ2V0"
            "IGlzIGRldGFjaGVkLgpmdW5jdGlvbiBmbG9hdE91dHNpZGUoZSkgewogIGNvbnN0IHRhcmdldCA9"
            "IGUudGFyZ2V0OwogIGNvbnN0IHBhdGggPSB0eXBlb2YgZS5jb21wb3NlZFBhdGggPT09ICJmdW5j"
            "dGlvbiIgPyBlLmNvbXBvc2VkUGF0aCgpIDogW107CiAgY29uc3QgaG9sZHMgPSAobikgPT4gISFu"
            "ICYmICgodGFyZ2V0ICYmIG4uY29udGFpbnModGFyZ2V0KSkgfHwgcGF0aC5pbmNsdWRlcyhuKSk7"
            "CiAgZm9yIChjb25zdCBMIG9mIGZsb2F0TGF5ZXJzLnNsaWNlKCkucmV2ZXJzZSgpKSB7CiAgICBp"
            "ZiAodGFyZ2V0ICYmIChob2xkcyhMLmVsKSB8fCBob2xkcyhMLnRyaWdnZXIpKSkgcmV0dXJuOwog"
            "ICAgZmxvYXRMYXllckNsb3NlKEwsIGZhbHNlKTsKICB9Cn0KCkxHLl9mbG9hdCA9IHsKICBzaG93"
            "KGVsLCBvcHRzKSB7CiAgICBjb25zdCBvID0gb3B0cyB8fCB7fTsKICAgIGNvbnN0IGRsZyA9IG8u"
            "aG9zdCAmJiB0eXBlb2Ygby5ob3N0LmNsb3Nlc3QgPT09ICJmdW5jdGlvbiIgPyBvLmhvc3QuY2xv"
            "c2VzdCgiZGlhbG9nW29wZW5dIikgOiBudWxsOwogICAgaWYgKGRsZyAmJiAhZGxnLmNvbnRhaW5z"
            "KGVsKSkgewogICAgICBpZiAoIWZsb2F0SG9tZS5oYXMoZWwpKSB7CiAgICAgICAgLy8gV2hlcmUg"
            "dG8gZ28gYmFjayB0bzogYSBwbGFjZWhvbGRlciB3aGVyZSBpdCB3YXMsIG9yIGJvZHkgZm9yIG9u"
            "ZSBtYWRlIGJ5IHRoZSBzY3JpcHQuCiAgICAgICAgbGV0IGhvbWUgPSAiYm9keSI7CiAgICAgICAg"
            "aWYgKGVsLmlzQ29ubmVjdGVkKSB7IGhvbWUgPSBkb2N1bWVudC5jcmVhdGVDb21tZW50KCJsZy1m"
            "bG9hdCIpOyBlbC5iZWZvcmUoaG9tZSk7IH0KICAgICAgICBmbG9hdEhvbWUuc2V0KGVsLCBob21l"
            "KTsKICAgICAgfQogICAgICBkbGcuYXBwZW5kKGVsKTsKICAgIH0gZWxzZSBpZiAoIWVsLmlzQ29u"
            "bmVjdGVkKSB7CiAgICAgIGRvY3VtZW50LmJvZHkuYXBwZW5kKGVsKTsKICAgIH0KICAgIGVsLnNl"
            "dEF0dHJpYnV0ZSgiZGF0YS1sZy1vcGVuIiwgIiIpOwogICAgaWYgKGZsb2F0Q2FuKSB7CiAgICAg"
            "IGlmICghZWwuaGFzQXR0cmlidXRlKCJwb3BvdmVyIikpIGVsLnNldEF0dHJpYnV0ZSgicG9wb3Zl"
            "ciIsICJtYW51YWwiKTsKICAgICAgaWYgKCFlbC5tYXRjaGVzKCI6cG9wb3Zlci1vcGVuIikpIHsg"
            "dHJ5IHsgZWwuc2hvd1BvcG92ZXIoKTsgfSBjYXRjaCAoXykgeyAvKiBub3QgaW4gYSBkb2N1bWVu"
            "dCAqLyB9IH0KICAgIH0KICAgIGZsb2F0U2hvd24uc2V0KGVsLCB7IGFuY2hvcjogby5hbmNob3Is"
            "IHNpZGU6IG8uc2lkZSB8fCAiYm90dG9tIiwgZ2FwOiBvLmdhcCB9KTsKICAgIGZsb2F0UG9zaXRp"
            "b24oZWwpOwogIH0sCiAgaGlkZShlbCkgewogICAgaWYgKCFmbG9hdFNob3duLmhhcyhlbCkpIHJl"
            "dHVybjsKICAgIGZsb2F0U2hvd24uZGVsZXRlKGVsKTsKICAgIGlmIChmbG9hdENhbiAmJiBlbC5t"
            "YXRjaGVzKCI6cG9wb3Zlci1vcGVuIikpIHsgdHJ5IHsgZWwuaGlkZVBvcG92ZXIoKTsgfSBjYXRj"
            "aCAoXykgeyAvKiBhbHJlYWR5IGdvbmUgKi8gfSB9CiAgICBlbC5yZW1vdmVBdHRyaWJ1dGUoImRh"
            "dGEtbGctb3BlbiIpOwogICAgY29uc3QgaG9tZSA9IGZsb2F0SG9tZS5nZXQoZWwpOwogICAgaWYg"
            "KGhvbWUpIHsKICAgICAgZmxvYXRIb21lLmRlbGV0ZShlbCk7CiAgICAgIGlmIChob21lID09PSAi"
            "Ym9keSIpIGRvY3VtZW50LmJvZHkuYXBwZW5kKGVsKTsKICAgICAgZWxzZSBpZiAoaG9tZS5pc0Nv"
            "bm5lY3RlZCkgaG9tZS5yZXBsYWNlV2l0aChlbCk7CiAgICAgIGVsc2UgaG9tZS5yZW1vdmUoKTsK"
            "ICAgIH0KICB9LAogIHVwZGF0ZShlbCkgeyBmbG9hdFBvc2l0aW9uKGVsKTsgfSwKICBzaG93bihl"
            "bCkgeyByZXR1cm4gZmxvYXRTaG93bi5oYXMoZWwpOyB9LAogIG9wZW4oZWwsIG9wdHMpIHsKICAg"
            "IGNvbnN0IG8gPSBvcHRzIHx8IHt9OwogICAgaWYgKExHLl9mbG9hdC5pc09wZW4oZWwpKSByZXR1"
            "cm47CiAgICBMRy5fZmxvYXQuc2hvdyhlbCwgbyk7CiAgICBmbG9hdExheWVycy5wdXNoKHsgZWws"
            "IHRyaWdnZXI6IG8udHJpZ2dlciB8fCBudWxsLCByZXR1cm5Ubzogby5yZXR1cm5UbyB8fCBudWxs"
            "LCBvbkNsb3NlOiBvLm9uQ2xvc2UgfSk7CiAgICBpZiAoby5yZXR1cm5UbyB8fCBvLnRyaWdnZXIp"
            "IGZsb2F0QmFjay5zZXQoZWwsIG8ucmV0dXJuVG8gfHwgby50cmlnZ2VyKTsgZWxzZSBmbG9hdEJh"
            "Y2suZGVsZXRlKGVsKTsKICB9LAogIGNsb3NlKGVsLCBvcHRzKSB7CiAgICBjb25zdCBMID0gZmxv"
            "YXRMYXllcnMuZmluZCgoeCkgPT4geC5lbCA9PT0gZWwpOwogICAgaWYgKEwpIGZsb2F0TGF5ZXJD"
            "bG9zZShMLCAhIShvcHRzICYmIG9wdHMuZm9jdXMpKTsKICB9LAogIGlzT3BlbihlbCkgeyByZXR1"
            "cm4gZmxvYXRMYXllcnMuc29tZSgoeCkgPT4geC5lbCA9PT0gZWwpOyB9LAogIC8vIGJhY2tGb3Io"
            "bm9kZSk6IHJldHVyblRvIG9yIHRoZSB0cmlnZ2VyIG9mIHRoZSBwYW5lbCAob3BlbiBvciBjbG9z"
            "ZWQgc2luY2UpIHRoYXQgaG9sZHMgbm9kZSwgb3IgbnVsbC4KICBiYWNrRm9yKG5vZGUpIHsKICAg"
            "IGZvciAobGV0IG4gPSBub2RlOyBuOyBuID0gbi5wYXJlbnRFbGVtZW50KSBpZiAoZmxvYXRCYWNr"
            "LmhhcyhuKSkgcmV0dXJuIGZsb2F0QmFjay5nZXQobik7CiAgICByZXR1cm4gbnVsbDsKICB9LAp9"
            "OwoKTEcuX292ZXJsYXlDaGFuZ2UucHVzaCgoKSA9PiB7CiAgY29uc3QgbW9kYWxzID0gTEcub3Zl"
            "cmxheS5zdGFjaygpLmZpbHRlcigoZCkgPT4gZC5vcGVuKTsKICBjb25zdCBuZXdlc3QgPSBtb2Rh"
            "bHNbbW9kYWxzLmxlbmd0aCAtIDFdOwogIGZvciAoY29uc3QgTCBvZiBmbG9hdExheWVycy5zbGlj"
            "ZSgpLnJldmVyc2UoKSkgewogICAgY29uc3QgZCA9IEwuZWwuY2xvc2VzdCgiZGlhbG9nIik7CiAg"
            "ICBpZiAoKGQgJiYgIWQub3BlbikgfHwgKG5ld2VzdCAmJiAhbmV3ZXN0LmNvbnRhaW5zKEwuZWwp"
            "KSkgZmxvYXRMYXllckNsb3NlKEwsIGZhbHNlKTsKICB9Cn0pOwoKTEcuX2luaXQucHVzaCgoKSA9"
            "PiB7CiAgLy8gQ2FwdHVyZSBwaGFzZSwgc28gRXNjIGNsb3NlcyB0aGUgbmV3ZXN0IHBhbmVsIGJl"
            "Zm9yZSBhbnkgd2lkZ2V0IG9yIHRoZSBvdmVybGF5IGNvcmUgc2VlcyBpdDsKICAvLyBwcmV2ZW50"
            "RGVmYXVsdCBrZWVwcyB0aGUgb3ZlcmxheSBjb3JlIChhbmQgdGhlIGJyb3dzZXIncyBkaWFsb2cg"
            "Y2FuY2VsKSBmcm9tIGFsc28gY2xvc2luZyBhIG1vZGFsLgogIGRvY3VtZW50LmFkZEV2ZW50TGlz"
            "dGVuZXIoImtleWRvd24iLCAoZSkgPT4gewogICAgaWYgKGUua2V5ICE9PSAiRXNjYXBlIiB8fCBl"
            "LmRlZmF1bHRQcmV2ZW50ZWQgfHwgZS5pc0NvbXBvc2luZyB8fCAhZmxvYXRMYXllcnMubGVuZ3Ro"
            "KSByZXR1cm47CiAgICBlLnByZXZlbnREZWZhdWx0KCk7CiAgICBmbG9hdExheWVyQ2xvc2UoZmxv"
            "YXRMYXllcnNbZmxvYXRMYXllcnMubGVuZ3RoIC0gMV0sIHRydWUpOwogIH0sIHRydWUpOwogIGRv"
            "Y3VtZW50LmFkZEV2ZW50TGlzdGVuZXIoImNsaWNrIiwgKGUpID0+IHsgaWYgKGZsb2F0TGF5ZXJz"
            "Lmxlbmd0aCkgZmxvYXRPdXRzaWRlKGUpOyB9KTsKICBkb2N1bWVudC5hZGRFdmVudExpc3RlbmVy"
            "KCJmb2N1c2luIiwgKGUpID0+IHsgaWYgKGZsb2F0TGF5ZXJzLmxlbmd0aCkgZmxvYXRPdXRzaWRl"
            "KGUpOyB9KTsKICBjb25zdCBmb2xsb3cgPSAoKSA9PiB7IGZvciAoY29uc3QgZWwgb2YgZmxvYXRT"
            "aG93bi5rZXlzKCkpIGZsb2F0UG9zaXRpb24oZWwpOyB9OwogIGRvY3VtZW50LmFkZEV2ZW50TGlz"
            "dGVuZXIoInNjcm9sbCIsIGZvbGxvdywgeyBjYXB0dXJlOiB0cnVlLCBwYXNzaXZlOiB0cnVlIH0p"
            "OwogIHdpbmRvdy5hZGRFdmVudExpc3RlbmVyKCJyZXNpemUiLCBmb2xsb3cpOwp9KTsKCi8vIFNw"
            "b3RsaWdodCBob3ZlciAoLmxnLXNwb3RsaWdodCk6IG9uZSBkZWxlZ2F0ZWQgcG9pbnRlcm1vdmUg"
            "bGlzdGVuZXIga2VlcHMgLS1sZy14IGFuZCAtLWxnLXkgKHB4LAovLyByZWxhdGl2ZSB0byB0aGUg"
            "ZWxlbWVudCkgdXAgdG8gZGF0ZTsgdGhlIENTUyBkcmF3cyB0aGUgbGlnaHQgdGhlcmUuIFVuZGVy"
            "IHJlZHVjZWQgbW90aW9uIHRoZSBDU1MKLy8gaGlkZXMgdGhlIGxpZ2h0LCBzbyB1cGRhdGluZyB0"
            "aGUgdHdvIHByb3BlcnRpZXMgY29zdHMgbm90aGluZyB2aXNpYmxlLgpMRy5faW5pdC5wdXNoKCgp"
            "ID0+IHsKICBkb2N1bWVudC5hZGRFdmVudExpc3RlbmVyKCJwb2ludGVybW92ZSIsIChlKSA9PiB7"
            "CiAgICBjb25zdCB0ID0gZS50YXJnZXQ7CiAgICBjb25zdCBlbCA9IHQgJiYgdHlwZW9mIHQuY2xv"
            "c2VzdCA9PT0gImZ1bmN0aW9uIiA/IHQuY2xvc2VzdCgiLmxnLXNwb3RsaWdodCIpIDogbnVsbDsK"
            "ICAgIGlmICghZWwpIHJldHVybjsKICAgIGNvbnN0IHIgPSBlbC5nZXRCb3VuZGluZ0NsaWVudFJl"
            "Y3QoKTsKICAgIGVsLnN0eWxlLnNldFByb3BlcnR5KCItLWxnLXgiLCBgJHtlLmNsaWVudFggLSBy"
            "LmxlZnR9cHhgKTsKICAgIGVsLnN0eWxlLnNldFByb3BlcnR5KCItLWxnLXkiLCBgJHtlLmNsaWVu"
            "dFkgLSByLnRvcH1weGApOwogIH0sIHsgcGFzc2l2ZTogdHJ1ZSB9KTsKfSk7CgovLyBOdW1iZXIg"
            "c3RlcHBlciAoLmxnLXN0ZXBwZXIgd2l0aCA8YnV0dG9uIGRhdGEtbGctc3RlcD0iLTF8MSI+IGFy"
            "b3VuZCA8aW5wdXQgdHlwZT0ibnVtYmVyIj4pIGFuZAovLyB0aGUgc2xpZGVyIGZpbGwgKC5sZy1z"
            "bGlkZXIga2VlcHMgLS1sZy1maWxsLCB0aGUgZmlsbGVkIHNoYXJlIG9mIHRoZSB0cmFjaywgdXAg"
            "dG8gZGF0ZSkuIEJvdGggdXNlCi8vIGRlbGVnYXRlZCBsaXN0ZW5lcnMgYW5kIGEgTXV0YXRpb25P"
            "YnNlcnZlciwgc28gY29udHJvbHMgYWRkZWQgbGF0ZXIgd29yayB3aXRob3V0IGFueSBzZXR1cC4g"
            "VGhlCi8vIGZpbGwgYWxzbyByZS1zeW5jcyBvbiBmb2N1cywgcG9pbnRlciBwcmVzcywgY2hhbmdl"
            "IGFuZCBmb3JtIHJlc2V0LCBzbyBhIHNjcmlwdCBzZXR0aW5nIGB2YWx1ZWAKLy8gKHdoaWNoIGZp"
            "cmVzIG5vIGV2ZW50KSBpcyBjb3JyZWN0ZWQgYXMgc29vbiBhcyB0aGUgc2xpZGVyIGlzIHVzZWQu"
            "Ci8vIGRlY2ltYWxzKG4pOiBkaWdpdHMgYWZ0ZXIgdGhlIHBvaW50LCBhbHNvIGZvciBleHBvbmVu"
            "dCBub3RhdGlvbiAoU3RyaW5nKDFlLTcpIGlzICIxZS03IjogNykuCmZ1bmN0aW9uIGRlY2ltYWxz"
            "KG4pIHsKICBjb25zdCBtID0gL14tP1xkKig/OlwuKFxkKykpPyg/OmUoWystXT9cZCspKT8kL2ku"
            "ZXhlYyhTdHJpbmcobikpOwogIGlmICghbSkgcmV0dXJuIDA7CiAgY29uc3QgZCA9IChtWzFdID8g"
            "bVsxXS5sZW5ndGggOiAwKSAtIChtWzJdID8gTnVtYmVyKG1bMl0pIDogMCk7CiAgcmV0dXJuIE1h"
            "dGgubWluKDEwMCwgTWF0aC5tYXgoMCwgZCkpOyAgIC8vIHRvRml4ZWQgdGFrZXMgMOKAkzEwMAp9"
            "CgpmdW5jdGlvbiBzdGVwSW5wdXQoaW5wdXQsIGRpcikgewogIGlmIChpbnB1dC5kaXNhYmxlZCB8"
            "fCBpbnB1dC5yZWFkT25seSkgcmV0dXJuOwogIGNvbnN0IG51bSA9ICh2KSA9PiAodiA9PT0gIiIg"
            "fHwgdiA9PT0gbnVsbCB8fCB2ID09PSB1bmRlZmluZWQgPyBOYU4gOiBOdW1iZXIodikpOwogIGNv"
            "bnN0IG1pbiA9IG51bShpbnB1dC5taW4pLCBtYXggPSBudW0oaW5wdXQubWF4KTsKICBjb25zdCBz"
            "dGVwQXR0ciA9IG51bShpbnB1dC5zdGVwKTsKICBjb25zdCBzdGVwID0gTnVtYmVyLmlzRmluaXRl"
            "KHN0ZXBBdHRyKSAmJiBzdGVwQXR0ciA+IDAgPyBzdGVwQXR0ciA6IDE7CiAgY29uc3QgY3VyID0g"
            "bnVtKGlucHV0LnZhbHVlKTsKICBjb25zdCBiYXNlID0gTnVtYmVyLmlzRmluaXRlKGN1cikgPyBj"
            "dXIgOiAoTnVtYmVyLmlzRmluaXRlKG1pbikgPyBtaW4gOiAwKTsKICBsZXQgbmV4dCA9IGJhc2Ug"
            "KyBkaXIgKiBzdGVwOwogIG5leHQgPSBOdW1iZXIobmV4dC50b0ZpeGVkKE1hdGgubWF4KGRlY2lt"
            "YWxzKHN0ZXApLCBkZWNpbWFscyhiYXNlKSkpKTsgICAvLyAwLjEgKyAwLjIgc3RheXMgMC4zCiAg"
            "aWYgKE51bWJlci5pc0Zpbml0ZShtYXgpICYmIG5leHQgPiBtYXgpIG5leHQgPSBtYXg7CiAgaWYg"
            "KE51bWJlci5pc0Zpbml0ZShtaW4pICYmIG5leHQgPCBtaW4pIG5leHQgPSBtaW47CiAgaWYgKFN0"
            "cmluZyhuZXh0KSA9PT0gaW5wdXQudmFsdWUpIHJldHVybjsKICBpbnB1dC52YWx1ZSA9IFN0cmlu"
            "ZyhuZXh0KTsKICBpbnB1dC5kaXNwYXRjaEV2ZW50KG5ldyBFdmVudCgiaW5wdXQiLCB7IGJ1YmJs"
            "ZXM6IHRydWUgfSkpOwogIGlucHV0LmRpc3BhdGNoRXZlbnQobmV3IEV2ZW50KCJjaGFuZ2UiLCB7"
            "IGJ1YmJsZXM6IHRydWUgfSkpOwp9CgpmdW5jdGlvbiBzeW5jU2xpZGVyKHIpIHsKICBjb25zdCBt"
            "aW4gPSBOdW1iZXIoci5taW4gPT09ICIiID8gMCA6IHIubWluKSwgbWF4ID0gTnVtYmVyKHIubWF4"
            "ID09PSAiIiA/IDEwMCA6IHIubWF4KTsKICBjb25zdCBzcGFuID0gbWF4IC0gbWluOwogIGNvbnN0"
            "IHBjdCA9IHNwYW4gPiAwID8gTWF0aC5taW4oMTAwLCBNYXRoLm1heCgwLCAoKE51bWJlcihyLnZh"
            "bHVlKSAtIG1pbikgLyBzcGFuKSAqIDEwMCkpIDogMDsKICByLnN0eWxlLnNldFByb3BlcnR5KCIt"
            "LWxnLWZpbGwiLCBgJHtOdW1iZXIocGN0LnRvRml4ZWQoMikpfSVgKTsKfQoKLy8gc3luY1NsaWRl"
            "cnMocm9vdD8pOiBzZXQgdGhlIGZpbGwgb24gZXZlcnkgc2xpZGVyIHVuZGVyIHJvb3QgKGRlZmF1"
            "bHQ6IHRoZSBkb2N1bWVudCkuCkxHLnN5bmNTbGlkZXJzID0gKHJvb3QpID0+IHsKICBmb3IgKGNv"
            "bnN0IHIgb2YgKHJvb3QgfHwgZG9jdW1lbnQpLnF1ZXJ5U2VsZWN0b3JBbGwoIi5sZy1zbGlkZXIi"
            "KSkgc3luY1NsaWRlcihyKTsKfTsKCkxHLl9pbml0LnB1c2goKCkgPT4gewogIGRvY3VtZW50LmFk"
            "ZEV2ZW50TGlzdGVuZXIoImNsaWNrIiwgKGUpID0+IHsKICAgIGNvbnN0IHQgPSBlLnRhcmdldDsK"
            "ICAgIGNvbnN0IGIgPSB0ICYmIHR5cGVvZiB0LmNsb3Nlc3QgPT09ICJmdW5jdGlvbiIgPyB0LmNs"
            "b3Nlc3QoIltkYXRhLWxnLXN0ZXBdIikgOiBudWxsOwogICAgaWYgKCFiKSByZXR1cm47CiAgICBl"
            "LnByZXZlbnREZWZhdWx0KCk7ICAgLy8gYSBzdGVwIGJ1dHRvbiB3aXRob3V0IHR5cGU9ImJ1dHRv"
            "biIgd291bGQgb3RoZXJ3aXNlIHN1Ym1pdCBpdHMgZm9ybQogICAgY29uc3QgZGlyID0gTnVtYmVy"
            "KGIuZ2V0QXR0cmlidXRlKCJkYXRhLWxnLXN0ZXAiKSkgPCAwID8gLTEgOiAxOwogICAgY29uc3Qg"
            "d3JhcCA9IGIuY2xvc2VzdCgiLmxnLXN0ZXBwZXIiKTsKICAgIGNvbnN0IGlucHV0ID0gd3JhcCA/"
            "IHdyYXAucXVlcnlTZWxlY3RvcignaW5wdXRbdHlwZT0ibnVtYmVyIl0nKSA6IG51bGw7CiAgICBp"
            "ZiAoaW5wdXQpIHN0ZXBJbnB1dChpbnB1dCwgZGlyKTsKICB9KTsKICBkb2N1bWVudC5hZGRFdmVu"
            "dExpc3RlbmVyKCJpbnB1dCIsIChlKSA9PiB7CiAgICBjb25zdCB0ID0gZS50YXJnZXQ7CiAgICBp"
            "ZiAodCAmJiB0LmNsYXNzTGlzdCAmJiB0LmNsYXNzTGlzdC5jb250YWlucygibGctc2xpZGVyIikp"
            "IHN5bmNTbGlkZXIodCk7CiAgfSk7CiAgY29uc3QgcmVzeW5jID0gKGUpID0+IHsKICAgIGNvbnN0"
            "IHQgPSBlLnRhcmdldDsKICAgIGlmICh0ICYmIHQuY2xhc3NMaXN0ICYmIHQuY2xhc3NMaXN0LmNv"
            "bnRhaW5zKCJsZy1zbGlkZXIiKSkgc3luY1NsaWRlcih0KTsKICB9OwogIGZvciAoY29uc3QgdHlw"
            "ZSBvZiBbImZvY3VzaW4iLCAicG9pbnRlcmRvd24iLCAiY2hhbmdlIl0pIGRvY3VtZW50LmFkZEV2"
            "ZW50TGlzdGVuZXIodHlwZSwgcmVzeW5jKTsKICAvLyBBIHJlc2V0IHJlc3RvcmVzIHZhbHVlcyBh"
            "ZnRlciB0aGUgZXZlbnQsIHNvIGxvb2sgYWdhaW4gb25jZSBpdCBoYXMgYXBwbGllZC4KICBkb2N1"
            "bWVudC5hZGRFdmVudExpc3RlbmVyKCJyZXNldCIsIChlKSA9PiB7CiAgICBjb25zdCBmID0gZS50"
            "YXJnZXQ7CiAgICBpZiAoZiAmJiB0eXBlb2YgZi5xdWVyeVNlbGVjdG9yQWxsID09PSAiZnVuY3Rp"
            "b24iKSBzZXRUaW1lb3V0KCgpID0+IExHLnN5bmNTbGlkZXJzKGYpLCAwKTsKICB9KTsKICBpZiAo"
            "dHlwZW9mIE11dGF0aW9uT2JzZXJ2ZXIgPT09ICJmdW5jdGlvbiIpIHsKICAgIG5ldyBNdXRhdGlv"
            "bk9ic2VydmVyKChyZWNvcmRzKSA9PiB7CiAgICAgIGZvciAoY29uc3QgcmVjIG9mIHJlY29yZHMp"
            "IHsKICAgICAgICBmb3IgKGNvbnN0IG4gb2YgcmVjLmFkZGVkTm9kZXMpIHsKICAgICAgICAgIGlm"
            "IChuLm5vZGVUeXBlICE9PSAxKSBjb250aW51ZTsKICAgICAgICAgIGlmIChuLmNsYXNzTGlzdC5j"
            "b250YWlucygibGctc2xpZGVyIikpIHN5bmNTbGlkZXIobik7CiAgICAgICAgICBMRy5zeW5jU2xp"
            "ZGVycyhuKTsKICAgICAgICAgIGZvciAoY29uc3QgZm4gb2YgTEcuX2FkZGVkKSBmbihuKTsKICAg"
            "ICAgICB9CiAgICAgIH0KICAgIH0pLm9ic2VydmUoZG9jdW1lbnQuZG9jdW1lbnRFbGVtZW50LCB7"
            "IGNoaWxkTGlzdDogdHJ1ZSwgc3VidHJlZTogdHJ1ZSB9KTsKICB9CiAgTEcuc3luY1NsaWRlcnMo"
            "KTsKfSk7CgovLyBGdXp6eSBtYXRjaGluZyAoTGFkYUdsYXNzLmZ1enp5KSwgdXNlZCBieSB0aGUg"
            "Y29tbWFuZCBwYWxldHRlIGFuZCB0aGUgY29tYm9ib3guCi8vICAgZnV6enkocXVlcnksIHRleHQp"
            "IOKGkiBudW1iZXIgfCBudWxsICAgY2FzZS1pbnNlbnNpdGl2ZSBzdWJzZXF1ZW5jZSBtYXRjaDsg"
            "bnVsbCB3aGVuIHRoZSBxdWVyeSdzCi8vICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg"
            "ICAgICAgICBjaGFyYWN0ZXJzIGRvbid0IGFsbCBhcHBlYXIgaW4gb3JkZXIsIDAgZm9yIGFuIGVt"
            "cHR5IHF1ZXJ5LgovLyBIaWdoZXIgaXMgYmV0dGVyOiArMyBmb3IgZWFjaCBtYXRjaGVkIGNoYXJh"
            "Y3RlciBhdCBhIHdvcmQgc3RhcnQsICsyIGZvciBlYWNoIG9uZSByaWdodCBhZnRlciB0aGUKLy8g"
            "cHJldmlvdXMgbWF0Y2gsICs1IHdoZW4gdGhlIHRleHQgc3RhcnRzIHdpdGggdGhlIHF1ZXJ5LiBF"
            "YWNoIHBsYWNlIHRoZSBmaXJzdCBjaGFyYWN0ZXIgb2NjdXJzIGlzCi8vIHRyaWVkIGFzIGEgc3Rh"
            "cnQgKHRoZSByZXN0IG1hdGNoZWQgbGVmdG1vc3QgZnJvbSB0aGVyZSkgYW5kIHRoZSBiZXN0IHNj"
            "b3JlIHdpbnMuIFB1cmUuCmNvbnN0IGZ1enp5V29yZFN0YXJ0ID0gKHQsIGkpID0+IGkgPT09IDAg"
            "fHwgL1teXHB7TH1ccHtOfV0vdS50ZXN0KHRbaSAtIDFdKTsKCkxHLmZ1enp5ID0gKHF1ZXJ5LCB0"
            "ZXh0KSA9PiB7CiAgY29uc3QgcSA9IFN0cmluZyhxdWVyeSA9PT0gbnVsbCB8fCBxdWVyeSA9PT0g"
            "dW5kZWZpbmVkID8gIiIgOiBxdWVyeSkudG9Mb3dlckNhc2UoKTsKICBjb25zdCB0ID0gU3RyaW5n"
            "KHRleHQgPT09IG51bGwgfHwgdGV4dCA9PT0gdW5kZWZpbmVkID8gIiIgOiB0ZXh0KS50b0xvd2Vy"
            "Q2FzZSgpOwogIGlmICghcSkgcmV0dXJuIDA7CiAgbGV0IGJlc3QgPSBudWxsOwogIGZvciAobGV0"
            "IHN0YXJ0ID0gdC5pbmRleE9mKHFbMF0pOyBzdGFydCA+PSAwOyBzdGFydCA9IHQuaW5kZXhPZihx"
            "WzBdLCBzdGFydCArIDEpKSB7CiAgICBsZXQgc2NvcmUgPSBmdXp6eVdvcmRTdGFydCh0LCBzdGFy"
            "dCkgPyAzIDogMDsKICAgIGxldCBwcmV2ID0gc3RhcnQ7CiAgICBmb3IgKGxldCBqID0gMTsgaiA8"
            "IHEubGVuZ3RoICYmIHNjb3JlICE9PSBudWxsOyBqKyspIHsKICAgICAgY29uc3QgaSA9IHQuaW5k"
            "ZXhPZihxW2pdLCBwcmV2ICsgMSk7CiAgICAgIGlmIChpIDwgMCkgeyBzY29yZSA9IG51bGw7IGJy"
            "ZWFrOyB9CiAgICAgIGlmIChmdXp6eVdvcmRTdGFydCh0LCBpKSkgc2NvcmUgKz0gMzsKICAgICAg"
            "aWYgKGkgPT09IHByZXYgKyAxKSBzY29yZSArPSAyOwogICAgICBwcmV2ID0gaTsKICAgIH0KICAg"
            "IGlmIChzY29yZSA9PT0gbnVsbCkgYnJlYWs7ICAgLy8gYSBsYXRlciBzdGFydCBjYW4ndCBtYXRj"
            "aCB3aGF0IGFuIGVhcmxpZXIgb25lIGNvdWxkbid0CiAgICBpZiAoYmVzdCA9PT0gbnVsbCB8fCBz"
            "Y29yZSA+IGJlc3QpIGJlc3QgPSBzY29yZTsKICB9CiAgaWYgKGJlc3QgIT09IG51bGwgJiYgdC5z"
            "dGFydHNXaXRoKHEpKSBiZXN0ICs9IDU7CiAgcmV0dXJuIGJlc3Q7Cn07CgovLyBNb2RhbHMgKExh"
            "ZGFHbGFzcy5tb2RhbCwgTGFkYUdsYXNzLmNvbmZpcm0pIG9uIHRoZSBvdmVybGF5IGNvcmUsIGFu"
            "ZCBmb3JtLWRpYWxvZyB2YWxpZGF0aW9uLgovLyAgIG1vZGFsLm9wZW4oZGlhbG9nLCB7dHJpZ2dl"
            "cn0pICAgYSA8ZGlhbG9nIGNsYXNzPSJsZy1tb2RhbCI+IGFzIGEgbW9kYWwgb3ZlcmxheQovLyAg"
            "IG1vZGFsLmNsb3NlKGRpYWxvZywgdmFsdWU/KSAgICAgY2xvc2UgaXQgKGFuaW1hdGVkKSwgZm9j"
            "dXMgYmFjayBvbiB0aGUgdHJpZ2dlcgovLyAgIGNvbmZpcm0oe3RpdGxlLCBib2R5LCBjb25maXJt"
            "TGFiZWwgPSAiT0siLCBjYW5jZWxMYWJlbCA9ICJDYW5jZWwiLCBkYW5nZXIgPSBmYWxzZX0pIOKG"
            "kiBQcm9taXNlPGJvb2xlYW4+Ci8vICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBi"
            "dWlsZHMgaXRzIG93biBkaWFsb2cgKGFsbCB0ZXh0IHZpYSB0ZXh0Q29udGVudCksIHJlc29sdmVz"
            "IHRydWUKLy8gICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIG9ubHkgZm9yIHRoZSBj"
            "b25maXJtIGJ1dHRvbiwgYW5kIHJlbW92ZXMgdGhlIGRpYWxvZyBhZnRlciBjbG9zaW5nCi8vIEZv"
            "cm0gZGlhbG9nczogd2hlbiBhIGZvcm0gaW5zaWRlIGFuIC5sZy1tb2RhbCBmYWlscyB2YWxpZGF0"
            "aW9uIG9uIHN1Ym1pdCwgZWFjaCBpbnZhbGlkIGZpZWxkIGdldHMKLy8gYXJpYS1pbnZhbGlkPSJ0"
            "cnVlIiBhbmQgYSBzaWJsaW5nIC5sZy1maWVsZC1lcnJvciB3aXRoIHRoZSBicm93c2VyJ3MgbWVz"
            "c2FnZSAoaW5zdGVhZCBvZiB0aGUKLy8gYnJvd3NlcidzIGJ1YmJsZSksIGZvY3VzIGdvZXMgdG8g"
            "dGhlIGZpcnN0IG9uZSwgYW5kIHRoZSBkaWFsb2cgc3RheXMgb3Blbi4gRWRpdGluZyBhIGZpZWxk"
            "IHVudGlsCi8vIGl0IGlzIHZhbGlkIGNsZWFycyBib3RoLgpMRy5tb2RhbCA9IHsKICBvcGVuKGQs"
            "IG9wdHMpIHsKICAgIGlmICh0eXBlb2YgSFRNTERpYWxvZ0VsZW1lbnQgIT09ICJmdW5jdGlvbiIg"
            "fHwgIShkIGluc3RhbmNlb2YgSFRNTERpYWxvZ0VsZW1lbnQpKSB7CiAgICAgIHRocm93IG5ldyBU"
            "eXBlRXJyb3IoIkxhZGFHbGFzcy5tb2RhbC5vcGVuOiBleHBlY3RlZCBhIDxkaWFsb2c+IGVsZW1l"
            "bnQiKTsKICAgIH0KICAgIExHLm92ZXJsYXkub3BlbihkLCB7IHRyaWdnZXI6IChvcHRzIHx8IHt9"
            "KS50cmlnZ2VyLCBtb2RhbDogdHJ1ZSB9KTsKICB9LAogIGNsb3NlKGQsIHZhbHVlKSB7CiAgICBM"
            "Ry5vdmVybGF5LmNsb3NlKGQsIHZhbHVlKTsKICB9LAp9OwoKTEcuY29uZmlybSA9IChvcHRzKSA9"
            "PiB7CiAgY29uc3QgbyA9IG9wdHMgfHwge307CiAgY29uc3QgeyBlbCwgdWlkIH0gPSBMRy51dGls"
            "OwogIGNvbnN0IHRyaWdnZXIgPSBkb2N1bWVudC5hY3RpdmVFbGVtZW50ICE9PSBkb2N1bWVudC5i"
            "b2R5ID8gZG9jdW1lbnQuYWN0aXZlRWxlbWVudCA6IG51bGw7CiAgY29uc3QgdGl0bGVJZCA9IHVp"
            "ZCgibGctY29uZmlybS10aXRsZSIpLCBib2R5SWQgPSB1aWQoImxnLWNvbmZpcm0tYm9keSIpOwog"
            "IGNvbnN0IGNhbmNlbCA9IGVsKCJidXR0b24iLCB7IGNsYXNzOiAibGctYnRuIiwgdGV4dDogby5j"
            "YW5jZWxMYWJlbCB8fCAiQ2FuY2VsIiwgYXR0cnM6IHsgdHlwZTogImJ1dHRvbiIsIHZhbHVlOiAi"
            "Y2FuY2VsIiwgImRhdGEtbGctY2xvc2UiOiAiIiB9IH0pOwogIGNvbnN0IG9rID0gZWwoImJ1dHRv"
            "biIsIHsgY2xhc3M6IGBsZy1idG4gJHtvLmRhbmdlciA/ICJsZy1idG4tZGFuZ2VyIiA6ICJsZy1i"
            "dG4tcHJpbWFyeSJ9YCwgdGV4dDogby5jb25maXJtTGFiZWwgfHwgIk9LIiwgYXR0cnM6IHsgdHlw"
            "ZTogInN1Ym1pdCIsIHZhbHVlOiAiY29uZmlybSIgfSB9KTsKICBjb25zdCBoYXNCb2R5ID0gby5i"
            "b2R5ICE9PSB1bmRlZmluZWQgJiYgby5ib2R5ICE9PSBudWxsICYmIG8uYm9keSAhPT0gIiI7CiAg"
            "Y29uc3QgYXR0cnMgPSB7ICJhcmlhLWxhYmVsbGVkYnkiOiB0aXRsZUlkIH07CiAgaWYgKGhhc0Jv"
            "ZHkpIGF0dHJzWyJhcmlhLWRlc2NyaWJlZGJ5Il0gPSBib2R5SWQ7CiAgY29uc3QgZCA9IGVsKCJk"
            "aWFsb2ciLCB7IGNsYXNzOiAibGctbW9kYWwgbGctY29uZmlybSIsIGF0dHJzIH0sIFsKICAgIGVs"
            "KCJmb3JtIiwgeyBhdHRyczogeyBtZXRob2Q6ICJkaWFsb2ciIH0gfSwgWwogICAgICBlbCgiaDIi"
            "LCB7IGNsYXNzOiAibGctbW9kYWwtdGl0bGUiLCB0ZXh0OiBvLnRpdGxlID09PSB1bmRlZmluZWQg"
            "PyAiIiA6IG8udGl0bGUsIGF0dHJzOiB7IGlkOiB0aXRsZUlkIH0gfSksCiAgICAgIGhhc0JvZHkg"
            "PyBlbCgicCIsIHsgY2xhc3M6ICJsZy1tb2RhbC1ib2R5IiwgdGV4dDogby5ib2R5LCBhdHRyczog"
            "eyBpZDogYm9keUlkIH0gfSkgOiBudWxsLAogICAgICBlbCgiZGl2IiwgeyBjbGFzczogImxnLW1v"
            "ZGFsLWFjdGlvbnMiIH0sIFtjYW5jZWwsIG9rXSksCiAgICBdKSwKICBdKTsKICBkb2N1bWVudC5i"
            "b2R5LmFwcGVuZChkKTsKICByZXR1cm4gbmV3IFByb21pc2UoKHJlc29sdmUpID0+IHsKICAgIExH"
            "Lm92ZXJsYXkub3BlbihkLCB7CiAgICAgIHRyaWdnZXIsCiAgICAgIG1vZGFsOiB0cnVlLAogICAg"
            "ICBvbkNsb3NlOiAodmFsdWUpID0+IHsgZC5yZW1vdmUoKTsgcmVzb2x2ZSh2YWx1ZSA9PT0gImNv"
            "bmZpcm0iKTsgfSwKICAgIH0pOwogICAgLy8gQSBkZXN0cnVjdGl2ZSBhY3Rpb24gc3RhcnRzIG9u"
            "IENhbmNlbCwgc28gYSBzdHJheSBFbnRlciBkb2Vzbid0IGRlbGV0ZSBhbnl0aGluZy4KICAgIChv"
            "LmRhbmdlciA/IGNhbmNlbCA6IG9rKS5mb2N1cygpOwogIH0pOwp9OwoKZnVuY3Rpb24gbW9kYWxG"
            "aWVsZEVycm9yKGZpZWxkKSB7CiAgY29uc3QgbmV4dCA9IGZpZWxkLm5leHRFbGVtZW50U2libGlu"
            "ZzsKICBpZiAobmV4dCAmJiBuZXh0LmNsYXNzTGlzdC5jb250YWlucygibGctZmllbGQtZXJyb3Ii"
            "KSkgcmV0dXJuIG5leHQ7CiAgY29uc3QgZXJyID0gTEcudXRpbC5lbCgicCIsIHsgY2xhc3M6ICJs"
            "Zy1maWVsZC1lcnJvciIsIGF0dHJzOiB7IGlkOiBMRy51dGlsLnVpZCgibGctZXJyIiksICJkYXRh"
            "LWxnLWF1dG8iOiAiIiB9IH0pOwogIGZpZWxkLmFmdGVyKGVycik7CiAgcmV0dXJuIGVycjsKfQoK"
            "ZnVuY3Rpb24gbW9kYWxEZXNjcmliZWRCeShmaWVsZCwgaWQsIGFkZCkgewogIGNvbnN0IGlkcyA9"
            "IChmaWVsZC5nZXRBdHRyaWJ1dGUoImFyaWEtZGVzY3JpYmVkYnkiKSB8fCAiIikuc3BsaXQoL1xz"
            "Ky8pLmZpbHRlcigoeCkgPT4geCAmJiB4ICE9PSBpZCk7CiAgaWYgKGFkZCkgaWRzLnB1c2goaWQp"
            "OwogIGlmIChpZHMubGVuZ3RoKSBmaWVsZC5zZXRBdHRyaWJ1dGUoImFyaWEtZGVzY3JpYmVkYnki"
            "LCBpZHMuam9pbigiICIpKTsKICBlbHNlIGZpZWxkLnJlbW92ZUF0dHJpYnV0ZSgiYXJpYS1kZXNj"
            "cmliZWRieSIpOwp9CgpMRy5faW5pdC5wdXNoKCgpID0+IHsKICBjb25zdCBwZW5kaW5nRm9jdXMg"
            "PSBuZXcgV2Vha1NldCgpOwogIC8vICJpbnZhbGlkIiBkb2Vzbid0IGJ1YmJsZSwgc28gbGlzdGVu"
            "IGluIHRoZSBjYXB0dXJlIHBoYXNlLgogIGRvY3VtZW50LmFkZEV2ZW50TGlzdGVuZXIoImludmFs"
            "aWQiLCAoZSkgPT4gewogICAgY29uc3QgZmllbGQgPSBlLnRhcmdldDsKICAgIGNvbnN0IGZvcm0g"
            "PSBmaWVsZCAmJiBmaWVsZC5mb3JtOwogICAgaWYgKCFmb3JtIHx8ICFmb3JtLmNsb3Nlc3QoIi5s"
            "Zy1tb2RhbCIpKSByZXR1cm47CiAgICBlLnByZXZlbnREZWZhdWx0KCk7ICAgLy8gb3VyIG1lc3Nh"
            "Z2UgaW5zdGVhZCBvZiB0aGUgYnJvd3NlcidzIGJ1YmJsZQogICAgZmllbGQuc2V0QXR0cmlidXRl"
            "KCJhcmlhLWludmFsaWQiLCAidHJ1ZSIpOwogICAgY29uc3QgZXJyID0gbW9kYWxGaWVsZEVycm9y"
            "KGZpZWxkKTsKICAgIGVyci50ZXh0Q29udGVudCA9IGZpZWxkLnZhbGlkYXRpb25NZXNzYWdlOwog"
            "ICAgaWYgKCFlcnIuaWQpIGVyci5pZCA9IExHLnV0aWwudWlkKCJsZy1lcnIiKTsKICAgIG1vZGFs"
            "RGVzY3JpYmVkQnkoZmllbGQsIGVyci5pZCwgdHJ1ZSk7CiAgICAvLyBFdmVyeSBpbnZhbGlkIGZp"
            "ZWxkIGZpcmVzIGluIG9uZSBnbzsgZm9jdXMgdGhlIGZpcnN0IG9uY2UgdGhleSBhbGwgaGF2ZS4K"
            "ICAgIGlmICghcGVuZGluZ0ZvY3VzLmhhcyhmb3JtKSkgewogICAgICBwZW5kaW5nRm9jdXMuYWRk"
            "KGZvcm0pOwogICAgICBxdWV1ZU1pY3JvdGFzaygoKSA9PiB7CiAgICAgICAgcGVuZGluZ0ZvY3Vz"
            "LmRlbGV0ZShmb3JtKTsKICAgICAgICBjb25zdCBmaXJzdCA9IGZvcm0ucXVlcnlTZWxlY3Rvcign"
            "W2FyaWEtaW52YWxpZD0idHJ1ZSJdJyk7CiAgICAgICAgaWYgKGZpcnN0KSBmaXJzdC5mb2N1cygp"
            "OwogICAgICB9KTsKICAgIH0KICB9LCB0cnVlKTsKCiAgY29uc3QgY2xlYXIgPSAoZSkgPT4gewog"
            "ICAgY29uc3QgZmllbGQgPSBlLnRhcmdldDsKICAgIGlmICghZmllbGQgfHwgIWZpZWxkLnZhbGlk"
            "aXR5IHx8ICFmaWVsZC5jbG9zZXN0IHx8ICFmaWVsZC5jbG9zZXN0KCIubGctbW9kYWwiKSkgcmV0"
            "dXJuOwogICAgaWYgKGZpZWxkLmdldEF0dHJpYnV0ZSgiYXJpYS1pbnZhbGlkIikgIT09ICJ0cnVl"
            "IiB8fCAhZmllbGQudmFsaWRpdHkudmFsaWQpIHJldHVybjsKICAgIGZpZWxkLnJlbW92ZUF0dHJp"
            "YnV0ZSgiYXJpYS1pbnZhbGlkIik7CiAgICBjb25zdCBuZXh0ID0gZmllbGQubmV4dEVsZW1lbnRT"
            "aWJsaW5nOwogICAgaWYgKG5leHQgJiYgbmV4dC5jbGFzc0xpc3QuY29udGFpbnMoImxnLWZpZWxk"
            "LWVycm9yIikpIHsKICAgICAgbW9kYWxEZXNjcmliZWRCeShmaWVsZCwgbmV4dC5pZCwgZmFsc2Up"
            "OwogICAgICBpZiAobmV4dC5oYXNBdHRyaWJ1dGUoImRhdGEtbGctYXV0byIpKSBuZXh0LnJlbW92"
            "ZSgpOyBlbHNlIG5leHQudGV4dENvbnRlbnQgPSAiIjsKICAgIH0KICB9OwogIGRvY3VtZW50LmFk"
            "ZEV2ZW50TGlzdGVuZXIoImlucHV0IiwgY2xlYXIpOwogIGRvY3VtZW50LmFkZEV2ZW50TGlzdGVu"
            "ZXIoImNoYW5nZSIsIGNsZWFyKTsKfSk7CgovLyBEcmF3ZXIgLyBzaGVldCAoTGFkYUdsYXNzLmRy"
            "YXdlcikgb24gdGhlIG92ZXJsYXkgY29yZTogYSA8ZGlhbG9nIGNsYXNzPSJsZy1kcmF3ZXIiPi4g"
            "QSBzaWRlIHNoZWV0Ci8vIGZyb20gdGhlIHJpZ2h0IG9uIHdpZGUgc2NyZWVucywgYSBib3R0b20g"
            "c2hlZXQgd2l0aCBhIGRyYWcgaGFuZGxlICgubGctZHJhd2VyLWhhbmRsZSkgYXQgNzYwIHB4Ci8v"
            "IGFuZCBuYXJyb3dlciAobGF5b3V0IGlzIHB1cmUgQ1NTKS4KLy8gICBkcmF3ZXIub3BlbihkaWFs"
            "b2csIHt0cmlnZ2VyfSkgICBvcGVuIGl0IGFzIGEgbW9kYWwgb3ZlcmxheQovLyAgIGRyYXdlci5j"
            "bG9zZShkaWFsb2cpICAgICAgICAgICAgIGNsb3NlIGl0IChhbmltYXRlZCksIGZvY3VzIGJhY2sg"
            "b24gdGhlIHRyaWdnZXIKLy8gICBkcmF3ZXIuc2hvdWxkRGlzbWlzcyhkeSwgdmVsb2NpdHkpICAg"
            "cHVyZTogdHJ1ZSB3aGVuIGR5ID49IDgwIHB4LCBvciBkeSA+IDIwIHB4IGFuZCB2ZWxvY2l0eSA+"
            "IDAuNSBweC9tcwovLyBEcmFnZ2luZyB0aGUgaGFuZGxlIGRvd24gbW92ZXMgdGhlIHNoZWV0IChp"
            "bmxpbmUgdHJhbnNmb3JtKTsgbGV0dGluZyBnbyBlaXRoZXIgY2xvc2VzIGl0ICh0aGUKLy8gY2xv"
            "c2luZyBhbmltYXRpb24gc3RhcnRzIGF0IHRoZSBkcmFnZ2VkIG9mZnNldCwgLS1sZy1kcmFnLXkp"
            "IG9yIGxldHMgaXQgc3ByaW5nIGJhY2sgKGEgdHJhbnNpdGlvbiksCi8vIGFuZCB0aGUgaW5saW5l"
            "IHRyYW5zZm9ybSBpcyBhbHdheXMgcmVtb3ZlZCBhZ2Fpbi4KTEcuZHJhd2VyID0gewogIG9wZW4o"
            "ZCwgb3B0cykgewogICAgaWYgKHR5cGVvZiBIVE1MRGlhbG9nRWxlbWVudCAhPT0gImZ1bmN0aW9u"
            "IiB8fCAhKGQgaW5zdGFuY2VvZiBIVE1MRGlhbG9nRWxlbWVudCkpIHsKICAgICAgdGhyb3cgbmV3"
            "IFR5cGVFcnJvcigiTGFkYUdsYXNzLmRyYXdlci5vcGVuOiBleHBlY3RlZCBhIDxkaWFsb2c+IGVs"
            "ZW1lbnQiKTsKICAgIH0KICAgIGQuc3R5bGUucmVtb3ZlUHJvcGVydHkoIi0tbGctZHJhZy15Iik7"
            "CiAgICBMRy5vdmVybGF5Lm9wZW4oZCwgeyB0cmlnZ2VyOiAob3B0cyB8fCB7fSkudHJpZ2dlciwg"
            "bW9kYWw6IHRydWUgfSk7CiAgfSwKICBjbG9zZShkKSB7CiAgICBMRy5vdmVybGF5LmNsb3NlKGQp"
            "OwogIH0sCiAgc2hvdWxkRGlzbWlzcyhkeSwgdmVsb2NpdHkpIHsKICAgIHJldHVybiBkeSA+PSA4"
            "MCB8fCAoZHkgPiAyMCAmJiB2ZWxvY2l0eSA+IDAuNSk7CiAgfSwKfTsKCkxHLl9pbml0LnB1c2go"
            "KCkgPT4gewogIGxldCBkcmFnID0gbnVsbDsgICAvLyB7ZCwgaWQsIHkwLCBzYW1wbGVzOiBbe3ks"
            "IHR9XX0KICBjb25zdCBlbmQgPSAoZSwgY2FuY2VsbGVkKSA9PiB7CiAgICBpZiAoIWRyYWcgfHwg"
            "ZS5wb2ludGVySWQgIT09IGRyYWcuaWQpIHJldHVybjsKICAgIGNvbnN0IHsgZCwgeTAsIHNhbXBs"
            "ZXMgfSA9IGRyYWc7CiAgICBkcmFnID0gbnVsbDsKICAgIGNvbnN0IGR5ID0gTWF0aC5tYXgoMCwg"
            "ZS5jbGllbnRZIC0geTApOwogICAgY29uc3Qgbm93ID0gcGVyZm9ybWFuY2Uubm93KCk7CiAgICAv"
            "LyBTcGVlZCBvdmVyIHRoZSBsYXN0IDEwMCBtcyBvZiBtb3ZlbWVudCAoYXQgbGVhc3QgMTYgbXMs"
            "IHNvIG9uZSBqaXR0ZXJ5IHNhbXBsZSBpc24ndCBhIGZsaWNrKS4KICAgIGNvbnN0IHJlZiA9IHNh"
            "bXBsZXMuZmluZCgocykgPT4gbm93IC0gcy50IDw9IDEwMCkgfHwgc2FtcGxlc1tzYW1wbGVzLmxl"
            "bmd0aCAtIDFdOwogICAgY29uc3QgdmVsb2NpdHkgPSByZWYgPyAoZS5jbGllbnRZIC0gcmVmLnkp"
            "IC8gTWF0aC5tYXgoMTYsIG5vdyAtIHJlZi50KSA6IDA7CiAgICBjb25zdCBkaXNtaXNzID0gIWNh"
            "bmNlbGxlZCAmJiBMRy5kcmF3ZXIuc2hvdWxkRGlzbWlzcyhkeSwgdmVsb2NpdHkpOwogICAgLy8g"
            "VGhlIGNsb3Npbmcga2V5ZnJhbWUgc3RhcnRzIGZyb20gdGhlIGRyYWdnZWQgb2Zmc2V0LCBzbyB0"
            "aGUgc2hlZXQgc2xpZGVzIG9uIGZyb20gd2hlcmUgdGhlCiAgICAvLyBmaW5nZXIgbGVmdCBpdDsg"
            "YSBzcHJpbmctYmFjayBpcyBhIENTUyB0cmFuc2l0aW9uIGZyb20gdGhlIGlubGluZSB0cmFuc2Zv"
            "cm0gdG8gbm9uZS4KICAgIGlmIChkaXNtaXNzKSBkLnN0eWxlLnNldFByb3BlcnR5KCItLWxnLWRy"
            "YWcteSIsIGR5ICsgInB4Iik7CiAgICBkLnN0eWxlLnRyYW5zZm9ybSA9ICIiOwogICAgaWYgKGRp"
            "c21pc3MpIExHLmRyYXdlci5jbG9zZShkKTsKICAgIGQucmVtb3ZlQXR0cmlidXRlKCJkYXRhLWxn"
            "LWRyYWdnaW5nIik7CiAgfTsKICBkb2N1bWVudC5hZGRFdmVudExpc3RlbmVyKCJwb2ludGVyZG93"
            "biIsIChlKSA9PiB7CiAgICBjb25zdCBoID0gZS50YXJnZXQgJiYgdHlwZW9mIGUudGFyZ2V0LmNs"
            "b3Nlc3QgPT09ICJmdW5jdGlvbiIgPyBlLnRhcmdldC5jbG9zZXN0KCIubGctZHJhd2VyLWhhbmRs"
            "ZSIpIDogbnVsbDsKICAgIGNvbnN0IGQgPSBoID8gaC5jbG9zZXN0KCJkaWFsb2cubGctZHJhd2Vy"
            "IikgOiBudWxsOwogICAgaWYgKCFkIHx8ICFkLm9wZW4gfHwgZHJhZykgcmV0dXJuOwogICAgZHJh"
            "ZyA9IHsgZCwgaWQ6IGUucG9pbnRlcklkLCB5MDogZS5jbGllbnRZLCBzYW1wbGVzOiBbeyB5OiBl"
            "LmNsaWVudFksIHQ6IHBlcmZvcm1hbmNlLm5vdygpIH1dIH07CiAgICBkLnNldEF0dHJpYnV0ZSgi"
            "ZGF0YS1sZy1kcmFnZ2luZyIsICIiKTsKICAgIHRyeSB7IGguc2V0UG9pbnRlckNhcHR1cmUoZS5w"
            "b2ludGVySWQpOyB9IGNhdGNoIChfKSB7IC8qIHN5bnRoZXRpYyBwb2ludGVyIGlkcyBjYW4ndCBi"
            "ZSBjYXB0dXJlZCAqLyB9CiAgfSk7CiAgZG9jdW1lbnQuYWRkRXZlbnRMaXN0ZW5lcigicG9pbnRl"
            "cm1vdmUiLCAoZSkgPT4gewogICAgaWYgKCFkcmFnIHx8IGUucG9pbnRlcklkICE9PSBkcmFnLmlk"
            "KSByZXR1cm47CiAgICBkcmFnLnNhbXBsZXMucHVzaCh7IHk6IGUuY2xpZW50WSwgdDogcGVyZm9y"
            "bWFuY2Uubm93KCkgfSk7CiAgICBpZiAoZHJhZy5zYW1wbGVzLmxlbmd0aCA+IDIwKSBkcmFnLnNh"
            "bXBsZXMuc2hpZnQoKTsKICAgIGRyYWcuZC5zdHlsZS50cmFuc2Zvcm0gPSBgdHJhbnNsYXRlWSgk"
            "e01hdGgubWF4KDAsIGUuY2xpZW50WSAtIGRyYWcueTApfXB4KWA7CiAgfSk7CiAgZG9jdW1lbnQu"
            "YWRkRXZlbnRMaXN0ZW5lcigicG9pbnRlcnVwIiwgKGUpID0+IGVuZChlLCBmYWxzZSkpOwogIGRv"
            "Y3VtZW50LmFkZEV2ZW50TGlzdGVuZXIoInBvaW50ZXJjYW5jZWwiLCAoZSkgPT4gZW5kKGUsIHRy"
            "dWUpKTsKfSk7CgovLyBUb2FzdHMgKExhZGFHbGFzcy50b2FzdCksIFNvbm5lci1zdHlsZTogc3Rh"
            "Y2tlZCBpbiB0aGUgYm90dG9tLXJpZ2h0IGNvcm5lciwgZmFubmVkIG91dCB3aGlsZSB0aGUKLy8g"
            "cG9pbnRlciBvciBmb2N1cyBpcyBvbiB0aGVtICh3aGljaCBhbHNvIHBhdXNlcyB0aGVpciB0aW1l"
            "cnMpLCBkaXNtaXNzZWQgYnkgw5cgb3IgYSBkcmFnIHJpZ2h0LiBBIMOXCi8vIHByZXNzZWQgZnJv"
            "bSB0aGUga2V5Ym9hcmQgaGFuZHMgZm9jdXMgdG8gdGhlIG5leHQgdG9hc3QncyDDlywgb3IgYmFj"
            "ayB0byB3aGVyZSBpdCB3YXMgYmVmb3JlLgovLyAgIHRvYXN0KHRpdGxlLCB7dHlwZTogImluZm8i"
            "fCJvayJ8ImJhZCJ8ImxvYWRpbmciLCBkZXNjcmlwdGlvbiwgZHVyYXRpb24gPSA0MDAwfSkg4oaS"
            "IHt1cGRhdGUodGl0bGUsIG9wdHMpLCBkaXNtaXNzKCl9Ci8vICAgICBkdXJhdGlvbiAwIG9yIHR5"
            "cGUgImxvYWRpbmciOiBzdGF5cyB1bnRpbCB1cGRhdGVkIG9yIGRpc21pc3NlZC4gdXBkYXRlKCkg"
            "Y2hhbmdlcyB0aGUgdG9hc3QgaW4KLy8gICAgIHBsYWNlIGFuZCByZXN0YXJ0cyBpdHMgdGltZXIg"
            "d2l0aCB0aGUgbmV3IHR5cGUncyBkdXJhdGlvbi4KLy8gICB0b2FzdC5wcm9taXNlKHByb21pc2Us"
            "IHtsb2FkaW5nLCBzdWNjZXNzLCBlcnJvcn0pIOKGkiBwcm9taXNlOiBhIGxvYWRpbmcgdG9hc3Qg"
            "dGhhdCB0dXJucyBvayBvciBiYWQ7Ci8vICAgICBzdWNjZXNzIGFuZCBlcnJvciBhcmUgc3RyaW5n"
            "cyBvciBmdW5jdGlvbnMgb2YgdGhlIHZhbHVlIC8gcmVhc29uLgovLyAgIHRvYXN0Lm9mZnNldHMo"
            "Y291bnQsIGV4cGFuZGVkLCBoZWlnaHQgPSA2MCkg4oaSIFt7eSwgc2NhbGUsIG9wYWNpdHl9XSwg"
            "bmV3ZXN0IGxhc3QgKHB1cmUpLgovLyBUaGUgdG9hc3RlciBpcyBhIGxhemlseSBtYWRlIDxzZWN0"
            "aW9uIGNsYXNzPSJsZy10b2FzdGVyIiBhcmlhLWxpdmU9InBvbGl0ZSI+OyBiYWQgdG9hc3RzIGdl"
            "dAovLyByb2xlPSJhbGVydCIuIEFsbCB0ZXh0IGdvZXMgaW4gYXMgdGV4dENvbnRlbnQuIEEgbW9k"
            "YWwgZGlhbG9nIG1ha2VzIHRoZSByZXN0IG9mIHRoZSBwYWdlIGluZXJ0IGFuZAovLyBjb3ZlcnMg"
            "aXQsIHNvIHdoaWxlIG9uZSBpcyBvcGVuIHRoZSB0b2FzdGVyIGxpdmVzIGluc2lkZSB0aGUgbmV3"
            "ZXN0IG1vZGFsIG92ZXJsYXksIGFuZCBiYWNrIGluCi8vIGJvZHkgd2hlbiB0aGUgbGFzdCBjbG9z"
            "ZXMuIEl0IGlzIGEgbWFudWFsIHBvcG92ZXIgd2hlcmUgc3VwcG9ydGVkOiB0aGUgdG9wIGxheWVy"
            "IGtlZXBzIGl0IGFib3ZlCi8vIHRoZSBkaWFsb2cgYW5kIGF0IHRoZSB2aWV3cG9ydCdzIGNvcm5l"
            "ciAoYSBkaWFsb2cncyB0cmFuc2Zvcm0gb3IgYmFja2Ryb3AtZmlsdGVyIHdvdWxkIG90aGVyd2lz"
            "ZQovLyBiZWNvbWUgaXRzIGNvbnRhaW5pbmcgYmxvY2ssIGFuZCBpdHMgb3ZlcmZsb3cgd291bGQg"
            "Y2xpcCBpdCkuCihmdW5jdGlvbiAoKSB7CiAgY29uc3QgVFlQRVMgPSBbImluZm8iLCAib2siLCAi"
            "YmFkIiwgImxvYWRpbmciXTsKICBjb25zdCBWSVNJQkxFID0gMywgU1dJUEUgPSA5MCwgR0FQID0g"
            "OCwgTEVBVkVfTVMgPSAzMjA7ICAgLy8gTEVBVkVfTVM6IC0tbGctZHVyLXN0YW5kYXJkCiAgY29u"
            "c3QgZWwgPSBMRy51dGlsLmVsOwogIGNvbnN0IGljb24gPSAocGF0aHMsIGNpcmNsZSkgPT4gTEcu"
            "dXRpbC5zdmcoInN2ZyIsIHsgY2xhc3M6ICJsZy1pY29uIiwgdmlld0JveDogIjAgMCAyNCAyNCIs"
            "ICJhcmlhLWhpZGRlbiI6ICJ0cnVlIiB9LAogICAgKGNpcmNsZSA/IFtMRy51dGlsLnN2ZygiY2ly"
            "Y2xlIiwgeyBjeDogMTIsIGN5OiAxMiwgcjogOSB9KV0gOiBbXSkuY29uY2F0KHBhdGhzLm1hcCgo"
            "ZCkgPT4gTEcudXRpbC5zdmcoInBhdGgiLCB7IGQgfSkpKSk7CiAgY29uc3QgSUNPTlMgPSB7CiAg"
            "ICBvazogKCkgPT4gaWNvbihbIk04IDEyLjVsMyAzIDUtNiJdLCB0cnVlKSwKICAgIGJhZDogKCkg"
            "PT4gaWNvbihbIk0xMiA3LjV2NS41TTEyIDE2LjV2LjAxIl0sIHRydWUpLAogICAgaW5mbzogKCkg"
            "PT4gaWNvbihbIk0xMiAxMXY1LjVNMTIgNy41di4wMSJdLCB0cnVlKSwKICAgIGxvYWRpbmc6ICgp"
            "ID0+IGVsKCJzcGFuIiwgeyBjbGFzczogImxnLXNwaW5uZXIiIH0pLAogIH07CgogIGxldCB0b2Fz"
            "dGVyID0gbnVsbCwgdG9hc3RzID0gW10sIGhvdmVyZWQgPSBmYWxzZSwgZm9jdXNlZCA9IGZhbHNl"
            "OwogIGxldCBiZWZvcmUgPSBudWxsOyAgIC8vIHdoYXQgaGFkIGZvY3VzIGJlZm9yZSBmb2N1cyBt"
            "b3ZlZCBpbnRvIHRoZSB0b2FzdGVyCiAgY29uc3QgZXhwYW5kZWQgPSAoKSA9PiBob3ZlcmVkIHx8"
            "IGZvY3VzZWQ7CiAgY29uc3Qgbm93ID0gKCkgPT4gKHR5cGVvZiBwZXJmb3JtYW5jZSAhPT0gInVu"
            "ZGVmaW5lZCIgPyBwZXJmb3JtYW5jZS5ub3coKSA6IERhdGUubm93KCkpOwoKICBmdW5jdGlvbiBv"
            "ZmZzZXRzKGNvdW50LCBpc0V4cGFuZGVkLCBoZWlnaHQpIHsKICAgIGNvbnN0IGggPSBoZWlnaHQg"
            "PT09IHVuZGVmaW5lZCA/IDYwIDogaGVpZ2h0OwogICAgY29uc3Qgb3V0ID0gW107CiAgICBmb3Ig"
            "KGxldCBpID0gMDsgaSA8IGNvdW50OyBpKyspIHsKICAgICAgY29uc3QgayA9IGNvdW50IC0gMSAt"
            "IGk7CiAgICAgIGNvbnN0IHN0ZXAgPSBpc0V4cGFuZGVkID8gaCArIEdBUCA6IDEwOwogICAgICBv"
            "dXQucHVzaCh7IHk6IGsgPT09IDAgPyAwIDogLWsgKiBzdGVwLCBzY2FsZTogaXNFeHBhbmRlZCA/"
            "IDEgOiBNYXRoLnJvdW5kKCgxIC0gayAqIDAuMDUpICogMTAwMCkgLyAxMDAwLCBvcGFjaXR5OiBr"
            "ID49IFZJU0lCTEUgPyAwIDogMSB9KTsKICAgIH0KICAgIHJldHVybiBvdXQ7CiAgfQoKICBmdW5j"
            "dGlvbiBsYXlvdXQoKSB7CiAgICBpZiAoIXRvYXN0ZXIpIHJldHVybjsKICAgIGNvbnN0IGV4ID0g"
            "ZXhwYW5kZWQoKTsKICAgIGNvbnN0IHNob3duID0gdG9hc3RzLnNsaWNlKC1WSVNJQkxFKTsKICAg"
            "IC8vIEZ1bGwgaGVpZ2h0IGZyb20gc2Nyb2xsSGVpZ2h0IChwbHVzIHRoZSBib3JkZXJzKSwgc28g"
            "aXQgaG9sZHMgd2hpbGUgYSB0b2FzdCBpcyBjbGFtcGVkIHRvIHRoZSBmcm9udCBvbmUncyBoZWln"
            "aHQuCiAgICBjb25zdCBmdWxsID0gKG4pID0+IG4uc2Nyb2xsSGVpZ2h0ICsgbi5vZmZzZXRIZWln"
            "aHQgLSBuLmNsaWVudEhlaWdodDsKICAgIGNvbnN0IGggPSBNYXRoLm1heCgwLCAuLi5zaG93bi5t"
            "YXAoKHIpID0+IGZ1bGwoci5lbCkpKSB8fCA2MDsKICAgIGNvbnN0IGZyb250ID0gdG9hc3RzLmxl"
            "bmd0aCA/IGZ1bGwodG9hc3RzW3RvYXN0cy5sZW5ndGggLSAxXS5lbCkgOiAwOwogICAgb2Zmc2V0"
            "cyh0b2FzdHMubGVuZ3RoLCBleCwgaCkuZm9yRWFjaCgobywgaSkgPT4gewogICAgICBjb25zdCBy"
            "ID0gdG9hc3RzW2ldOwogICAgICByLmJhc2UgPSBgdHJhbnNsYXRlWSgke28ueX1weCkgc2NhbGUo"
            "JHtvLnNjYWxlfSlgOwogICAgICAvLyBDb2xsYXBzZWQsIHRoZSB0b2FzdHMgYmVoaW5kIHRha2Ug"
            "dGhlIGZyb250IG9uZSdzIGhlaWdodCwgc28gb25seSB0aGVpciAxMCBweCBlZGdlIHBlZWtzIG91"
            "dC4KICAgICAgLy8gVGhlaXIgY29udGVudCBmYWRlcyBvdXQgKGRhdGEtbGctYmVoaW5kKSBzbyBp"
            "dCBkb2Vzbid0IHNob3cgdGhyb3VnaCB0aGUgZnJvbnQgdG9hc3QncyBnbGFzcy4KICAgICAgY29u"
            "c3QgYmVoaW5kID0gIWV4ICYmIGkgPCB0b2FzdHMubGVuZ3RoIC0gMTsKICAgICAgaWYgKGJlaGlu"
            "ZCkgci5lbC5zdHlsZS5oZWlnaHQgPSBmcm9udCArICJweCI7IGVsc2Ugci5lbC5zdHlsZS5yZW1v"
            "dmVQcm9wZXJ0eSgiaGVpZ2h0Iik7CiAgICAgIGlmIChiZWhpbmQpIHIuZWwuc2V0QXR0cmlidXRl"
            "KCJkYXRhLWxnLWJlaGluZCIsICIiKTsgZWxzZSByLmVsLnJlbW92ZUF0dHJpYnV0ZSgiZGF0YS1s"
            "Zy1iZWhpbmQiKTsKICAgICAgci5lbC5zdHlsZS56SW5kZXggPSBTdHJpbmcoaSArIDEpOwogICAg"
            "ICBpZiAoby5vcGFjaXR5KSByLmVsLnJlbW92ZUF0dHJpYnV0ZSgiaW5lcnQiKTsgZWxzZSByLmVs"
            "LnNldEF0dHJpYnV0ZSgiaW5lcnQiLCAiIik7CiAgICAgIGlmIChyLmRyYWcpIHJldHVybjsKICAg"
            "ICAgci5lbC5zdHlsZS50cmFuc2Zvcm0gPSByLmJhc2U7CiAgICAgIHIuZWwuc3R5bGUub3BhY2l0"
            "eSA9IFN0cmluZyhvLm9wYWNpdHkpOwogICAgfSk7CiAgICAvLyBXaGlsZSBmYW5uZWQgb3V0IHRo"
            "ZSB0b2FzdGVyIGNvdmVycyB0aGUgc3RhY2ssIHNvIHRoZSBnYXBzIGJldHdlZW4gdG9hc3RzIGRv"
            "bid0IGVuZCB0aGUgaG92ZXIuCiAgICBpZiAoZXggJiYgdG9hc3RzLmxlbmd0aCkgdG9hc3Rlci5z"
            "dHlsZS5oZWlnaHQgPSBNYXRoLm1pbih0b2FzdHMubGVuZ3RoLCBWSVNJQkxFKSAqIChoICsgR0FQ"
            "KSArICJweCI7CiAgICBlbHNlIHRvYXN0ZXIuc3R5bGUucmVtb3ZlUHJvcGVydHkoImhlaWdodCIp"
            "OwogICAgaWYgKGV4KSB0b2FzdGVyLnNldEF0dHJpYnV0ZSgiZGF0YS1sZy1leHBhbmRlZCIsICIi"
            "KTsgZWxzZSB0b2FzdGVyLnJlbW92ZUF0dHJpYnV0ZSgiZGF0YS1sZy1leHBhbmRlZCIpOwogIH0K"
            "CiAgZnVuY3Rpb24gc3RhcnRUaW1lcihyKSB7CiAgICBjbGVhclRpbWVvdXQoci50aW1lcik7CiAg"
            "ICByLnRpbWVyID0gbnVsbDsKICAgIGlmIChleHBhbmRlZCgpIHx8ICEoci5yZW1haW5pbmcgPiAw"
            "KSB8fCByLnJlbWFpbmluZyA9PT0gSW5maW5pdHkpIHJldHVybjsKICAgIHIuc3RhcnRlZCA9IG5v"
            "dygpOwogICAgci50aW1lciA9IHNldFRpbWVvdXQoKCkgPT4gZGlzbWlzcyhyKSwgci5yZW1haW5p"
            "bmcpOwogIH0KICBmdW5jdGlvbiBwYXVzZVRpbWVyKHIpIHsKICAgIGlmICghci50aW1lcikgcmV0"
            "dXJuOwogICAgY2xlYXJUaW1lb3V0KHIudGltZXIpOwogICAgci50aW1lciA9IG51bGw7CiAgICBy"
            "LnJlbWFpbmluZyA9IE1hdGgubWF4KDAsIHIucmVtYWluaW5nIC0gKG5vdygpIC0gci5zdGFydGVk"
            "KSk7CiAgfQogIGZ1bmN0aW9uIHNldEV4cGFuZGVkKGZuKSB7CiAgICBjb25zdCB3YXMgPSBleHBh"
            "bmRlZCgpOwogICAgZm4oKTsKICAgIGlmICh3YXMgPT09IGV4cGFuZGVkKCkpIHJldHVybjsKICAg"
            "IGZvciAoY29uc3QgciBvZiB0b2FzdHMpIHsgaWYgKGV4cGFuZGVkKCkpIHBhdXNlVGltZXIocik7"
            "IGVsc2Ugc3RhcnRUaW1lcihyKTsgfQogICAgbGF5b3V0KCk7CiAgfQoKICBjb25zdCBjYW5Qb3Bv"
            "dmVyID0gdHlwZW9mIEhUTUxFbGVtZW50ICE9PSAidW5kZWZpbmVkIiAmJiB0eXBlb2YgSFRNTEVs"
            "ZW1lbnQucHJvdG90eXBlLnNob3dQb3BvdmVyID09PSAiZnVuY3Rpb24iOwogIGNvbnN0IGlzTW9k"
            "YWwgPSAoZCkgPT4geyB0cnkgeyByZXR1cm4gZC5tYXRjaGVzKCI6bW9kYWwiKTsgfSBjYXRjaCAo"
            "XykgeyByZXR1cm4gdHJ1ZTsgfSB9OwoKICAvLyBwbGFjZSgpOiB0aGUgdG9hc3RlciBpbnRvIHRo"
            "ZSBuZXdlc3Qgb3BlbiBtb2RhbCBvdmVybGF5IChvciBib2R5KSwgc2hvd24gaW4gdGhlIHRvcCBs"
            "YXllci4KICAvLyBNb3ZpbmcgaXQga2VlcHMgaXRzIHRvYXN0cywgdGhlaXIgdGltZXJzIGFuZCB0"
            "aGUgc3RhY2s7IGEgbW92ZWQgcG9wb3ZlciBpcyBoaWRkZW4sIHNvIHNob3cgaXQgYWdhaW4uCiAg"
            "ZnVuY3Rpb24gcGxhY2UoKSB7CiAgICBpZiAoIXRvYXN0ZXIpIHJldHVybjsKICAgIGNvbnN0IG1v"
            "ZGFscyA9IExHLm92ZXJsYXkgPyBMRy5vdmVybGF5LnN0YWNrKCkuZmlsdGVyKChkKSA9PiBkLm9w"
            "ZW4gJiYgZC5pc0Nvbm5lY3RlZCAmJiBpc01vZGFsKGQpKSA6IFtdOwogICAgY29uc3QgaG9zdCA9"
            "IG1vZGFscy5sZW5ndGggPyBtb2RhbHNbbW9kYWxzLmxlbmd0aCAtIDFdIDogZG9jdW1lbnQuYm9k"
            "eTsKICAgIGlmICh0b2FzdGVyLnBhcmVudE5vZGUgIT09IGhvc3QpIHsKICAgICAgY29uc3QgaGFk"
            "ID0gdG9hc3Rlci5jb250YWlucyhkb2N1bWVudC5hY3RpdmVFbGVtZW50KTsKICAgICAgaG9zdC5h"
            "cHBlbmQodG9hc3Rlcik7CiAgICAgIGlmIChoYWQpIHNldEV4cGFuZGVkKCgpID0+IHsgZm9jdXNl"
            "ZCA9IGZhbHNlOyB9KTsgICAvLyBtb3ZpbmcgaXQgZHJvcHMgdGhlIGZvY3VzIHdpdGhvdXQgYSBm"
            "b2N1c291dAogICAgfQogICAgaWYgKGNhblBvcG92ZXIgJiYgIXRvYXN0ZXIubWF0Y2hlcygiOnBv"
            "cG92ZXItb3BlbiIpKSB7CiAgICAgIHRyeSB7IHRvYXN0ZXIuc2hvd1BvcG92ZXIoKTsgfSBjYXRj"
            "aCAoXykgeyAvKiBub3QgaW4gYSBkb2N1bWVudCAqLyB9CiAgICB9CiAgICBsYXlvdXQoKTsKICB9"
            "CiAgTEcuX292ZXJsYXlDaGFuZ2UucHVzaChwbGFjZSk7CgogIGZ1bmN0aW9uIGVuc3VyZVRvYXN0"
            "ZXIoKSB7CiAgICBpZiAodG9hc3RlcikgeyBwbGFjZSgpOyByZXR1cm4gdG9hc3RlcjsgfQogICAg"
            "dG9hc3RlciA9IGVsKCJzZWN0aW9uIiwgeyBjbGFzczogImxnLXRvYXN0ZXIiLCBhdHRyczogeyAi"
            "YXJpYS1saXZlIjogInBvbGl0ZSIsICJhcmlhLWxhYmVsIjogIk5vdGlmaWNhdGlvbnMiIH0gfSk7"
            "CiAgICBpZiAoY2FuUG9wb3ZlcikgdG9hc3Rlci5zZXRBdHRyaWJ1dGUoInBvcG92ZXIiLCAibWFu"
            "dWFsIik7CiAgICB0b2FzdGVyLmFkZEV2ZW50TGlzdGVuZXIoInBvaW50ZXJlbnRlciIsICgpID0+"
            "IHNldEV4cGFuZGVkKCgpID0+IHsgaG92ZXJlZCA9IHRydWU7IH0pKTsKICAgIHRvYXN0ZXIuYWRk"
            "RXZlbnRMaXN0ZW5lcigicG9pbnRlcmxlYXZlIiwgKCkgPT4gc2V0RXhwYW5kZWQoKCkgPT4geyBo"
            "b3ZlcmVkID0gZmFsc2U7IH0pKTsKICAgIHRvYXN0ZXIuYWRkRXZlbnRMaXN0ZW5lcigiZm9jdXNp"
            "biIsIChlKSA9PiB7CiAgICAgIGlmICghdG9hc3Rlci5jb250YWlucyhlLnJlbGF0ZWRUYXJnZXQp"
            "KSBiZWZvcmUgPSBlLnJlbGF0ZWRUYXJnZXQgfHwgbnVsbDsKICAgICAgc2V0RXhwYW5kZWQoKCkg"
            "PT4geyBmb2N1c2VkID0gdHJ1ZTsgfSk7CiAgICB9KTsKICAgIHRvYXN0ZXIuYWRkRXZlbnRMaXN0"
            "ZW5lcigiZm9jdXNvdXQiLCAoZSkgPT4gewogICAgICBpZiAoIXRvYXN0ZXIuY29udGFpbnMoZS5y"
            "ZWxhdGVkVGFyZ2V0KSkgc2V0RXhwYW5kZWQoKCkgPT4geyBmb2N1c2VkID0gZmFsc2U7IH0pOwog"
            "ICAgfSk7CiAgICBwbGFjZSgpOwogICAgcmV0dXJuIHRvYXN0ZXI7CiAgfQoKICBmdW5jdGlvbiBk"
            "aXNtaXNzKHIsIHN3aXBlZCkgewogICAgY29uc3QgaSA9IHRvYXN0cy5pbmRleE9mKHIpOwogICAg"
            "aWYgKGkgPCAwKSByZXR1cm47CiAgICBjb25zdCBoYWRGb2N1cyA9IHIuZWwuY29udGFpbnMoZG9j"
            "dW1lbnQuYWN0aXZlRWxlbWVudCk7ICAgLy8gY2hlY2tlZCBiZWZvcmUgaXQgdHVybnMgaW5lcnQK"
            "ICAgIHRvYXN0cy5zcGxpY2UoaSwgMSk7CiAgICBjbGVhclRpbWVvdXQoci50aW1lcik7CiAgICBy"
            "LmRyYWcgPSBudWxsOwogICAgLy8gS2V5Ym9hcmQgZGlzbWlzcyAoZm9jdXMgd2FzIGluIGl0KTog"
            "YmVmb3JlIGl0IGdvZXMgaW5lcnQgb3IgaXMgcmVtb3ZlZCwgZm9jdXMgbW92ZXMgdG8gdGhlIMOX"
            "IG9mCiAgICAvLyB0aGUgdG9hc3QgdGhhdCB0YWtlcyBpdHMgcGxhY2UgYW1vbmcgdGhlIHZpc2li"
            "bGUgb25lcywgb3Igd2l0aCBub25lIGxlZnQgYmFjayB3aGVyZSBpdCB3YXMKICAgIC8vIGJlZm9y"
            "ZSB0aGUgdG9hc3RlciBnb3QgaXQuCiAgICBpZiAoaGFkRm9jdXMpIHsKICAgICAgbGF5b3V0KCk7"
            "ICAgLy8gYSB0b2FzdCB0aGF0IG1vdmVzIGludG8gdGhlIHZpc2libGUgdGhyZWUgbG9zZXMgaW5l"
            "cnQgZmlyc3QKICAgICAgY29uc3Qgc2hvd24gPSB0b2FzdHMuc2xpY2UoLVZJU0lCTEUpOwogICAg"
            "ICBjb25zdCBuZXh0ID0gc2hvd24ubGVuZ3RoID8gc2hvd25bTWF0aC5taW4oTWF0aC5tYXgoaSAt"
            "ICh0b2FzdHMubGVuZ3RoIC0gc2hvd24ubGVuZ3RoKSwgMCksIHNob3duLmxlbmd0aCAtIDEpXSA6"
            "IG51bGw7CiAgICAgIGNvbnN0IHggPSBuZXh0ID8gbmV4dC5lbC5xdWVyeVNlbGVjdG9yKCIubGct"
            "dG9hc3QtY2xvc2UiKSA6IG51bGw7CiAgICAgIGlmICh4KSB4LmZvY3VzKCk7CiAgICAgIGVsc2Ug"
            "aWYgKGJlZm9yZSAmJiBiZWZvcmUuaXNDb25uZWN0ZWQgJiYgdHlwZW9mIGJlZm9yZS5mb2N1cyA9"
            "PT0gImZ1bmN0aW9uIikgYmVmb3JlLmZvY3VzKCk7CiAgICB9CiAgICByLmVsLnNldEF0dHJpYnV0"
            "ZSgiZGF0YS1sZy1yZW1vdmluZyIsICIiKTsKICAgIHIuZWwuc2V0QXR0cmlidXRlKCJpbmVydCIs"
            "ICIiKTsKICAgIHIuZWwucmVtb3ZlQXR0cmlidXRlKCJkYXRhLWxnLWRyYWdnaW5nIik7CiAgICBy"
            "LmVsLnN0eWxlLnRyYW5zZm9ybSA9IHN3aXBlZCA/IGB0cmFuc2xhdGVYKDExMCUpICR7ci5iYXNl"
            "fWAgOiBgJHtyLmJhc2V9IHRyYW5zbGF0ZVkoMTZweCkgc2NhbGUoMC45NSlgOwogICAgci5lbC5z"
            "dHlsZS5vcGFjaXR5ID0gIjAiOwogICAgLy8gUmVtb3ZlZCBieSBhIHRpbWVyLCBub3QgdHJhbnNp"
            "dGlvbmVuZCAod2hpY2ggbWF5IG5ldmVyIGZpcmUpOyBhdCBvbmNlIHVuZGVyIHJlZHVjZWQgbW90"
            "aW9uLgogICAgaWYgKExHLnV0aWwucmVkdWNlZE1vdGlvbigpKSByLmVsLnJlbW92ZSgpOyBlbHNl"
            "IHNldFRpbWVvdXQoKCkgPT4gci5lbC5yZW1vdmUoKSwgTEVBVkVfTVMpOwogICAgaWYgKCF0b2Fz"
            "dHMubGVuZ3RoKSB7IGhvdmVyZWQgPSBmYWxzZTsgZm9jdXNlZCA9IGZhbHNlOyB9CiAgICBpZiAo"
            "IWV4cGFuZGVkKCkpIGZvciAoY29uc3QgdCBvZiB0b2FzdHMpIGlmICghdC50aW1lcikgc3RhcnRU"
            "aW1lcih0KTsKICAgIGxheW91dCgpOwogIH0KCiAgZnVuY3Rpb24gYXBwbHkociwgdGl0bGUsIG9w"
            "dHMpIHsKICAgIGNvbnN0IG8gPSBvcHRzIHx8IHt9OwogICAgY29uc3QgdHlwZSA9IFRZUEVTLmlu"
            "Y2x1ZGVzKG8udHlwZSkgPyBvLnR5cGUgOiAiaW5mbyI7CiAgICByLmVsLmNsYXNzTmFtZSA9ICJs"
            "Zy10b2FzdCBsZy0iICsgdHlwZTsKICAgIGlmICh0eXBlID09PSAiYmFkIikgci5lbC5zZXRBdHRy"
            "aWJ1dGUoInJvbGUiLCAiYWxlcnQiKTsgZWxzZSByLmVsLnJlbW92ZUF0dHJpYnV0ZSgicm9sZSIp"
            "OwogICAgci5pY29uLnJlcGxhY2VDaGlsZHJlbihJQ09OU1t0eXBlXSgpKTsKICAgIHIudGl0bGUu"
            "dGV4dENvbnRlbnQgPSB0aXRsZSA9PT0gdW5kZWZpbmVkIHx8IHRpdGxlID09PSBudWxsID8gIiIg"
            "OiBTdHJpbmcodGl0bGUpOwogICAgY29uc3QgZGVzYyA9IG8uZGVzY3JpcHRpb24gPT09IHVuZGVm"
            "aW5lZCB8fCBvLmRlc2NyaXB0aW9uID09PSBudWxsID8gIiIgOiBTdHJpbmcoby5kZXNjcmlwdGlv"
            "bik7CiAgICByLmRlc2MudGV4dENvbnRlbnQgPSBkZXNjOwogICAgci5kZXNjLmhpZGRlbiA9ICFk"
            "ZXNjOwogICAgY29uc3QgZCA9IHR5cGVvZiBvLmR1cmF0aW9uID09PSAibnVtYmVyIiAmJiBvLmR1"
            "cmF0aW9uID49IDAgPyBvLmR1cmF0aW9uIDogNDAwMDsKICAgIHIucmVtYWluaW5nID0gdHlwZSA9"
            "PT0gImxvYWRpbmciIHx8IGQgPT09IDAgPyBJbmZpbml0eSA6IGQ7CiAgICBzdGFydFRpbWVyKHIp"
            "OwogIH0KCiAgZnVuY3Rpb24gYXR0YWNoRHJhZyhyKSB7CiAgICBjb25zdCBuID0gci5lbDsKICAg"
            "IGNvbnN0IGVuZCA9IChlLCBjYW5jZWxsZWQpID0+IHsKICAgICAgaWYgKCFyLmRyYWcgfHwgZS5w"
            "b2ludGVySWQgIT09IHIuZHJhZy5pZCkgcmV0dXJuOwogICAgICBjb25zdCBkeCA9IE1hdGgubWF4"
            "KDAsIGUuY2xpZW50WCAtIHIuZHJhZy54MCk7CiAgICAgIHIuZHJhZyA9IG51bGw7CiAgICAgIG4u"
            "cmVtb3ZlQXR0cmlidXRlKCJkYXRhLWxnLWRyYWdnaW5nIik7CiAgICAgIGlmICghY2FuY2VsbGVk"
            "ICYmIGR4ID49IFNXSVBFKSBkaXNtaXNzKHIsIHRydWUpOyBlbHNlIGxheW91dCgpOwogICAgfTsK"
            "ICAgIG4uYWRkRXZlbnRMaXN0ZW5lcigicG9pbnRlcmRvd24iLCAoZSkgPT4gewogICAgICBpZiAo"
            "ci5kcmFnIHx8ICF0b2FzdHMuaW5jbHVkZXMocikgfHwgKGUuYnV0dG9uICE9PSB1bmRlZmluZWQg"
            "JiYgZS5idXR0b24gIT09IDApKSByZXR1cm47CiAgICAgIGlmIChlLnRhcmdldCAmJiB0eXBlb2Yg"
            "ZS50YXJnZXQuY2xvc2VzdCA9PT0gImZ1bmN0aW9uIiAmJiBlLnRhcmdldC5jbG9zZXN0KCJidXR0"
            "b24iKSkgcmV0dXJuOwogICAgICByLmRyYWcgPSB7IGlkOiBlLnBvaW50ZXJJZCwgeDA6IGUuY2xp"
            "ZW50WCB9OwogICAgICBuLnNldEF0dHJpYnV0ZSgiZGF0YS1sZy1kcmFnZ2luZyIsICIiKTsKICAg"
            "ICAgdHJ5IHsgbi5zZXRQb2ludGVyQ2FwdHVyZShlLnBvaW50ZXJJZCk7IH0gY2F0Y2ggKF8pIHsg"
            "Lyogc3ludGhldGljIHBvaW50ZXIgaWRzIGNhbid0IGJlIGNhcHR1cmVkICovIH0KICAgIH0pOwog"
            "ICAgbi5hZGRFdmVudExpc3RlbmVyKCJwb2ludGVybW92ZSIsIChlKSA9PiB7CiAgICAgIGlmICgh"
            "ci5kcmFnIHx8IGUucG9pbnRlcklkICE9PSByLmRyYWcuaWQpIHJldHVybjsKICAgICAgY29uc3Qg"
            "ZHggPSBNYXRoLm1heCgwLCBlLmNsaWVudFggLSByLmRyYWcueDApOwogICAgICBuLnN0eWxlLnRy"
            "YW5zZm9ybSA9IGB0cmFuc2xhdGVYKCR7ZHh9cHgpICR7ci5iYXNlfWA7CiAgICAgIG4uc3R5bGUu"
            "b3BhY2l0eSA9IFN0cmluZyhNYXRoLm1heCgwLCAxIC0gZHggLyAyNTApKTsKICAgIH0pOwogICAg"
            "bi5hZGRFdmVudExpc3RlbmVyKCJwb2ludGVydXAiLCAoZSkgPT4gZW5kKGUsIGZhbHNlKSk7CiAg"
            "ICBuLmFkZEV2ZW50TGlzdGVuZXIoInBvaW50ZXJjYW5jZWwiLCAoZSkgPT4gZW5kKGUsIHRydWUp"
            "KTsKICB9CgogIExHLnRvYXN0ID0gZnVuY3Rpb24gdG9hc3QodGl0bGUsIG9wdHMpIHsKICAgIGNv"
            "bnN0IGhvc3QgPSBlbnN1cmVUb2FzdGVyKCk7CiAgICBjb25zdCByID0geyB0aW1lcjogbnVsbCwg"
            "cmVtYWluaW5nOiAwLCBzdGFydGVkOiAwLCBiYXNlOiAiIiwgZHJhZzogbnVsbCB9OwogICAgci5p"
            "Y29uID0gZWwoInNwYW4iLCB7IGNsYXNzOiAibGctdG9hc3QtaWNvbiIsIGF0dHJzOiB7ICJhcmlh"
            "LWhpZGRlbiI6ICJ0cnVlIiB9IH0pOwogICAgci50aXRsZSA9IGVsKCJzdHJvbmciLCB7IGNsYXNz"
            "OiAibGctdG9hc3QtdGl0bGUiIH0pOwogICAgci5kZXNjID0gZWwoInNwYW4iLCB7IGNsYXNzOiAi"
            "bGctdG9hc3QtZGVzY3JpcHRpb24gbGctbXV0ZWQiIH0pOwogICAgY29uc3QgY2xvc2UgPSBlbCgi"
            "YnV0dG9uIiwgeyBjbGFzczogImxnLXRvYXN0LWNsb3NlIiwgYXR0cnM6IHsgdHlwZTogImJ1dHRv"
            "biIsICJhcmlhLWxhYmVsIjogIkRpc21pc3MiIH0gfSwKICAgICAgW2ljb24oWyJNNiA2bDEyIDEy"
            "TTE4IDZMNiAxOCJdKV0pOwogICAgci5lbCA9IGVsKCJkaXYiLCB7IGNsYXNzOiAibGctdG9hc3Qi"
            "IH0sIFtyLmljb24sIGVsKCJkaXYiLCB7IGNsYXNzOiAibGctdG9hc3QtYm9keSIgfSwgW3IudGl0"
            "bGUsIHIuZGVzY10pLCBjbG9zZV0pOwogICAgY2xvc2UuYWRkRXZlbnRMaXN0ZW5lcigiY2xpY2si"
            "LCAoKSA9PiBkaXNtaXNzKHIpKTsKICAgIGF0dGFjaERyYWcocik7CiAgICB0b2FzdHMucHVzaChy"
            "KTsKICAgIGhvc3QuYXBwZW5kKHIuZWwpOwogICAgYXBwbHkociwgdGl0bGUsIG9wdHMpOwogICAg"
            "bGF5b3V0KCk7CiAgICByZXR1cm4gewogICAgICB1cGRhdGUodCwgbykgeyBpZiAodG9hc3RzLmlu"
            "Y2x1ZGVzKHIpKSBhcHBseShyLCB0LCBvKTsgfSwKICAgICAgZGlzbWlzcygpIHsgZGlzbWlzcyhy"
            "KTsgfSwKICAgIH07CiAgfTsKCiAgTEcudG9hc3Qub2Zmc2V0cyA9IG9mZnNldHM7CgogIExHLnRv"
            "YXN0LnByb21pc2UgPSBmdW5jdGlvbiAocHJvbWlzZSwgbXNncykgewogICAgY29uc3QgbSA9IG1z"
            "Z3MgfHwge307CiAgICBjb25zdCB0ZXh0ID0gKHYsIHgpID0+ICh0eXBlb2YgdiA9PT0gImZ1bmN0"
            "aW9uIiA/IHYoeCkgOiB2KTsKICAgIGNvbnN0IHQgPSBMRy50b2FzdChtLmxvYWRpbmcgPT09IHVu"
            "ZGVmaW5lZCA/ICJMb2FkaW5n4oCmIiA6IG0ubG9hZGluZywgeyB0eXBlOiAibG9hZGluZyIgfSk7"
            "CiAgICBQcm9taXNlLnJlc29sdmUocHJvbWlzZSkudGhlbigKICAgICAgKHYpID0+IHsgaWYgKG0u"
            "c3VjY2VzcyA9PT0gdW5kZWZpbmVkKSB0LmRpc21pc3MoKTsgZWxzZSB0LnVwZGF0ZSh0ZXh0KG0u"
            "c3VjY2VzcywgdiksIHsgdHlwZTogIm9rIiB9KTsgfSwKICAgICAgKGUpID0+IHQudXBkYXRlKG0u"
            "ZXJyb3IgPT09IHVuZGVmaW5lZCA/IChlICYmIGUubWVzc2FnZSkgfHwgIkZhaWxlZCIgOiB0ZXh0"
            "KG0uZXJyb3IsIGUpLCB7IHR5cGU6ICJiYWQiIH0pLAogICAgKS5jYXRjaCgoZXJyKSA9PiB7IHQu"
            "ZGlzbWlzcygpOyBjb25zb2xlLmVycm9yKCJMYWRhR2xhc3MudG9hc3QucHJvbWlzZToiLCBlcnIp"
            "OyB9KTsKICAgIHJldHVybiBwcm9taXNlOwogIH07Cn0pKCk7CgovLyBDb21tYW5kIHBhbGV0dGUg"
            "KExhZGFHbGFzcy5wYWxldHRlKSBvbiB0aGUgb3ZlcmxheSBjb3JlOiBhIDxkaWFsb2cgY2xhc3M9"
            "ImxnLXBhbGV0dGUiPiBhYm91dCA3MCBweAovLyBmcm9tIHRoZSB0b3Agd2l0aCBhIHNlYXJjaCBm"
            "aWVsZCBhbmQgYSBncm91cGVkLCBmdXp6eS1maWx0ZXJlZCBsaXN0IG9mIGNvbW1hbmRzLgovLyAg"
            "IHBhbGV0dGUoe2NvbW1hbmRzLCBwbGFjZWhvbGRlciA9ICJUeXBlIGEgY29tbWFuZCBvciBzZWFy"
            "Y2jigKYiLCBzaG9ydGN1dCA9IHRydWV9KSDihpIge29wZW4oKSwgY2xvc2UoKSwgc2V0Q29tbWFu"
            "ZHMobGlzdCksIGRlc3Ryb3koKX0KLy8gICBjb21tYW5kOiB7Z3JvdXA/LCBsYWJlbCwga2V5d29y"
            "ZHM/OiBbXSwgc2hvcnRjdXQ/OiAi4oyYRSIsIHJ1bigpfQovLyBXaXRoIHNob3J0Y3V0LCBNb2Qr"
            "SyAoTWV0YSBvbiBBcHBsZSBwbGF0Zm9ybXMsIEN0cmwgZWxzZXdoZXJlKSB0b2dnbGVzIGl0IGZy"
            "b20gYW55d2hlcmU7IGRlc3Ryb3koKQovLyByZW1vdmVzIHRoYXQgZG9jdW1lbnQgbGlzdGVuZXIg"
            "YW5kIGNsb3NlcyB0aGUgcGFsZXR0ZSAoY2FsbCBpdCB3aGVuIHRoZSBhcHAgZHJvcHMgdGhlIHBh"
            "bGV0dGUpLiBHcm91cHMKLy8ga2VlcCB0aGUgb3JkZXIgdGhleSBmaXJzdCBhcHBlYXIgaW47IGlu"
            "c2lkZSBhIGdyb3VwIHRoZSBiZXN0IExHLmZ1enp5IHNjb3JlIG92ZXIgdGhlIGxhYmVsIGFuZAov"
            "LyBrZXl3b3JkcyBjb21lcyBmaXJzdCwgdGhlbiB0aGUgb3JpZ2luYWwgb3JkZXIuIFRoZSBmaWVs"
            "ZCBpcyBhbiBBUklBIGNvbWJvYm94IChhcmlhLWNvbnRyb2xzLAovLyBhcmlhLWV4cGFuZGVkLCBh"
            "cmlhLWFjdGl2ZWRlc2NlbmRhbnQpIG92ZXIgYSBsaXN0Ym94IG9mIG9wdGlvbnM7IOKGkeKGkyB3"
            "cmFwLCBFbnRlciBvciBhIGNsaWNrIHJ1bnMgYQovLyBjb21tYW5kLCBFc2MgY2xvc2VzICh0aGUg"
            "b3ZlcmxheSBjb3JlJ3MgRXNjKS4gQSBjb21tYW5kIHJ1bnMgYWZ0ZXIgdGhlIHBhbGV0dGUgaGFz"
            "IGNsb3NlZCBhbmQKLy8gZm9jdXMgaXMgYmFjayBvbiBpdHMgdHJpZ2dlciwgc28gaXQgY2FuIG9w"
            "ZW4gYW5vdGhlciBvdmVybGF5LiBBbGwgdGV4dCBnb2VzIGluIGFzIHRleHRDb250ZW50LgovLyBU"
            "aGUgQVJJQSBjb21ib2JveC9saXN0Ym94IHBhdHRlcm4sIHNoYXJlZCBieSB0aGUgcGFsZXR0ZSBh"
            "bmQgdGhlIGNvbWJvYm94ICgxMi1jb21ib2JveC5qcyk6Ci8vICAgX29wdGlvbihjbHMsIGNoaWxk"
            "cmVuLCBvbkhvdmVyLCBvblBpY2spIOKGkiBhIHJvbGU9Im9wdGlvbiIgZWxlbWVudCB3aXRoIGFu"
            "IGlkOyBwb2ludGVybW92ZSBjYWxscwovLyAgICAgb25Ib3ZlciwgYSBjbGljayBvblBpY2ssIGFu"
            "ZCBhIHByZXNzIG5ldmVyIHRha2VzIGZvY3VzIGZyb20gdGhlIGZpZWxkLgovLyAgIF9hY3RpdmVP"
            "cHRpb24oaW5wdXQsIG9wdGlvbnMsIGkpOiBtYXJrcyBvcHRpb24gaSBhcmlhLXNlbGVjdGVkLCBw"
            "b2ludHMgdGhlIGZpZWxkJ3MKLy8gICAgIGFyaWEtYWN0aXZlZGVzY2VuZGFudCBhdCBpdCBhbmQg"
            "c2Nyb2xscyBpdCBpbnRvIHZpZXcgKC0xIG9yIG91dCBvZiByYW5nZTogbm9uZSkuCkxHLl9vcHRp"
            "b24gPSAoY2xzLCBjaGlsZHJlbiwgb25Ib3Zlciwgb25QaWNrKSA9PiB7CiAgY29uc3Qgb3B0ID0g"
            "TEcudXRpbC5lbCgiZGl2IiwgeyBjbGFzczogY2xzLCBhdHRyczogeyByb2xlOiAib3B0aW9uIiwg"
            "aWQ6IExHLnV0aWwudWlkKGNscyksICJhcmlhLXNlbGVjdGVkIjogImZhbHNlIiB9IH0sIGNoaWxk"
            "cmVuKTsKICBvcHQuYWRkRXZlbnRMaXN0ZW5lcigicG9pbnRlcm1vdmUiLCBvbkhvdmVyKTsKICBv"
            "cHQuYWRkRXZlbnRMaXN0ZW5lcigibW91c2Vkb3duIiwgKGUpID0+IGUucHJldmVudERlZmF1bHQo"
            "KSk7ICAgLy8ga2VlcCBmb2N1cyBpbiB0aGUgZmllbGQKICBvcHQuYWRkRXZlbnRMaXN0ZW5lcigi"
            "Y2xpY2siLCBvblBpY2spOwogIHJldHVybiBvcHQ7Cn07CkxHLl9hY3RpdmVPcHRpb24gPSAoaW5w"
            "dXQsIG9wdGlvbnMsIGkpID0+IHsKICBvcHRpb25zLmZvckVhY2goKG8sIGopID0+IG8uc2V0QXR0"
            "cmlidXRlKCJhcmlhLXNlbGVjdGVkIiwgaiA9PT0gaSA/ICJ0cnVlIiA6ICJmYWxzZSIpKTsKICBj"
            "b25zdCBjdXIgPSBvcHRpb25zW2ldOwogIGlmICghY3VyKSB7IGlucHV0LnJlbW92ZUF0dHJpYnV0"
            "ZSgiYXJpYS1hY3RpdmVkZXNjZW5kYW50Iik7IHJldHVybjsgfQogIGlucHV0LnNldEF0dHJpYnV0"
            "ZSgiYXJpYS1hY3RpdmVkZXNjZW5kYW50IiwgY3VyLmlkKTsKICBpZiAodHlwZW9mIGN1ci5zY3Jv"
            "bGxJbnRvVmlldyA9PT0gImZ1bmN0aW9uIikgY3VyLnNjcm9sbEludG9WaWV3KHsgYmxvY2s6ICJu"
            "ZWFyZXN0IiB9KTsKfTsKCkxHLnBhbGV0dGUgPSAob3B0cykgPT4gewogIGNvbnN0IG8gPSBvcHRz"
            "IHx8IHt9OwogIGNvbnN0IHsgZWwsIHVpZCB9ID0gTEcudXRpbDsKICBsZXQgY29tbWFuZHMgPSBb"
            "XTsKICBsZXQgc2hvd24gPSBbXTsgICAgIC8vIFt7Y21kLCBvcHR9XSBpbiBkaXNwbGF5IG9yZGVy"
            "CiAgbGV0IHNlbCA9IDA7CiAgbGV0IHBlbmRpbmcgPSBudWxsOyAvLyB0aGUgY29tbWFuZCB0byBy"
            "dW4gb25jZSBjbG9zZWQKCiAgY29uc3QgbGlzdElkID0gdWlkKCJsZy1wYWxldHRlLWxpc3QiKTsK"
            "ICBjb25zdCBpbnB1dCA9IGVsKCJpbnB1dCIsIHsgY2xhc3M6ICJsZy1wYWxldHRlLWlucHV0Iiwg"
            "YXR0cnM6IHsKICAgIHR5cGU6ICJ0ZXh0Iiwgcm9sZTogImNvbWJvYm94IiwgImFyaWEtZXhwYW5k"
            "ZWQiOiAiZmFsc2UiLCAiYXJpYS1jb250cm9scyI6IGxpc3RJZCwgImFyaWEtYXV0b2NvbXBsZXRl"
            "IjogImxpc3QiLAogICAgImFyaWEtbGFiZWwiOiAiQ29tbWFuZCIsIGF1dG9jb21wbGV0ZTogIm9m"
            "ZiIsIHNwZWxsY2hlY2s6ICJmYWxzZSIsCiAgICBwbGFjZWhvbGRlcjogby5wbGFjZWhvbGRlciA9"
            "PT0gdW5kZWZpbmVkID8gIlR5cGUgYSBjb21tYW5kIG9yIHNlYXJjaOKApiIgOiBvLnBsYWNlaG9s"
            "ZGVyLAogIH0gfSk7CiAgY29uc3QgbGlzdCA9IGVsKCJkaXYiLCB7IGNsYXNzOiAibGctcGFsZXR0"
            "ZS1saXN0IiwgYXR0cnM6IHsgaWQ6IGxpc3RJZCwgcm9sZTogImxpc3Rib3giLCAiYXJpYS1sYWJl"
            "bCI6ICJDb21tYW5kcyIgfSB9KTsKICBjb25zdCBlbXB0eSA9IGVsKCJwIiwgeyBjbGFzczogImxn"
            "LXBhbGV0dGUtZW1wdHkiLCBhdHRyczogeyByb2xlOiAic3RhdHVzIiB9IH0pOwogIGNvbnN0IGQg"
            "PSBlbCgiZGlhbG9nIiwgeyBjbGFzczogImxnLXBhbGV0dGUiLCBhdHRyczogeyAiYXJpYS1sYWJl"
            "bCI6ICJDb21tYW5kIHBhbGV0dGUiIH0gfSwgW2lucHV0LCBsaXN0LCBlbXB0eV0pOwoKICBjb25z"
            "dCBpc09wZW4gPSAoKSA9PiBMRy5vdmVybGF5LmlzT3BlbihkKTsgICAvLyBmYWxzZSB3aGlsZSB0"
            "aGUgY2xvc2UgYW5pbWF0aW9uIHBsYXlzLCBzbyBNb2QrSyByZW9wZW5zIGl0CgogIGZ1bmN0aW9u"
            "IHNlbGVjdChpKSB7CiAgICBzZWwgPSBpOwogICAgTEcuX2FjdGl2ZU9wdGlvbihpbnB1dCwgc2hv"
            "d24ubWFwKChzKSA9PiBzLm9wdCksIGkpOwogIH0KCiAgZnVuY3Rpb24gcmVuZGVyKCkgewogICAg"
            "Y29uc3QgcSA9IGlucHV0LnZhbHVlLnRyaW0oKTsKICAgIGNvbnN0IGdyb3VwcyA9IFtdOyAgIC8v"
            "IFt7bmFtZSwgaXRlbXM6IFt7Y21kLCBzY29yZSwgaX1dfV0gaW4gZmlyc3QtYXBwZWFyYW5jZSBv"
            "cmRlcgogICAgY29tbWFuZHMuZm9yRWFjaCgoY21kLCBpKSA9PiB7CiAgICAgIGNvbnN0IG5hbWUg"
            "PSBjbWQuZ3JvdXAgPT09IHVuZGVmaW5lZCB8fCBjbWQuZ3JvdXAgPT09IG51bGwgPyAiIiA6IFN0"
            "cmluZyhjbWQuZ3JvdXApOwogICAgICBsZXQgZyA9IGdyb3Vwcy5maW5kKCh4KSA9PiB4Lm5hbWUg"
            "PT09IG5hbWUpOwogICAgICBpZiAoIWcpIHsgZyA9IHsgbmFtZSwgaXRlbXM6IFtdIH07IGdyb3Vw"
            "cy5wdXNoKGcpOyB9CiAgICAgIGxldCBzY29yZSA9IG51bGw7CiAgICAgIGZvciAoY29uc3QgdCBv"
            "ZiBbY21kLmxhYmVsXS5jb25jYXQoY21kLmtleXdvcmRzIHx8IFtdKSkgewogICAgICAgIGNvbnN0"
            "IHMgPSBMRy5mdXp6eShxLCB0KTsKICAgICAgICBpZiAocyAhPT0gbnVsbCAmJiAoc2NvcmUgPT09"
            "IG51bGwgfHwgcyA+IHNjb3JlKSkgc2NvcmUgPSBzOwogICAgICB9CiAgICAgIGlmIChzY29yZSAh"
            "PT0gbnVsbCkgZy5pdGVtcy5wdXNoKHsgY21kLCBzY29yZSwgaSB9KTsKICAgIH0pOwogICAgc2hv"
            "d24gPSBbXTsKICAgIGxpc3QucmVwbGFjZUNoaWxkcmVuKCk7CiAgICBmb3IgKGNvbnN0IGcgb2Yg"
            "Z3JvdXBzKSB7CiAgICAgIGlmICghZy5pdGVtcy5sZW5ndGgpIGNvbnRpbnVlOwogICAgICBnLml0"
            "ZW1zLnNvcnQoKGEsIGIpID0+IGIuc2NvcmUgLSBhLnNjb3JlIHx8IGEuaSAtIGIuaSk7CiAgICAg"
            "IGxldCBib3ggPSBsaXN0OwogICAgICBpZiAoZy5uYW1lKSB7CiAgICAgICAgY29uc3QgaGlkID0g"
            "dWlkKCJsZy1wYWxldHRlLWdyb3VwIik7CiAgICAgICAgYm94ID0gZWwoImRpdiIsIHsgY2xhc3M6"
            "ICJsZy1wYWxldHRlLWdyb3VwIiwgYXR0cnM6IHsgcm9sZTogImdyb3VwIiwgImFyaWEtbGFiZWxs"
            "ZWRieSI6IGhpZCB9IH0sIFsKICAgICAgICAgIGVsKCJkaXYiLCB7IGNsYXNzOiAibGctcGFsZXR0"
            "ZS1oZWFkaW5nIiwgdGV4dDogZy5uYW1lLCBhdHRyczogeyBpZDogaGlkLCByb2xlOiAicHJlc2Vu"
            "dGF0aW9uIiB9IH0pLAogICAgICAgIF0pOwogICAgICAgIGxpc3QuYXBwZW5kKGJveCk7CiAgICAg"
            "IH0KICAgICAgZm9yIChjb25zdCBpdCBvZiBnLml0ZW1zKSB7CiAgICAgICAgY29uc3QgbiA9IHNo"
            "b3duLmxlbmd0aDsKICAgICAgICBjb25zdCBvcHQgPSBMRy5fb3B0aW9uKCJsZy1wYWxldHRlLWl0"
            "ZW0iLCBbCiAgICAgICAgICBlbCgic3BhbiIsIHsgY2xhc3M6ICJsZy1wYWxldHRlLWxhYmVsIiwg"
            "dGV4dDogaXQuY21kLmxhYmVsIH0pLAogICAgICAgICAgaXQuY21kLnNob3J0Y3V0ID8gZWwoImti"
            "ZCIsIHsgY2xhc3M6ICJsZy1rYmQiLCB0ZXh0OiBpdC5jbWQuc2hvcnRjdXQgfSkgOiBudWxsLAog"
            "ICAgICAgIF0sICgpID0+IHsgaWYgKHNlbCAhPT0gbikgc2VsZWN0KG4pOyB9LCAoKSA9PiBydW5B"
            "dChuKSk7CiAgICAgICAgc2hvd24ucHVzaCh7IGNtZDogaXQuY21kLCBvcHQgfSk7CiAgICAgICAg"
            "Ym94LmFwcGVuZChvcHQpOwogICAgICB9CiAgICB9CiAgICBlbXB0eS50ZXh0Q29udGVudCA9IHNo"
            "b3duLmxlbmd0aCA/ICIiIDogIk5vIHJlc3VsdHMiOwogICAgaW5wdXQuc2V0QXR0cmlidXRlKCJh"
            "cmlhLWV4cGFuZGVkIiwgc2hvd24ubGVuZ3RoID8gInRydWUiIDogImZhbHNlIik7CiAgICBzZWxl"
            "Y3Qoc2hvd24ubGVuZ3RoID8gTWF0aC5taW4oTWF0aC5tYXgoc2VsLCAwKSwgc2hvd24ubGVuZ3Ro"
            "IC0gMSkgOiAtMSk7CiAgfQoKICBmdW5jdGlvbiBydW5BdChpKSB7CiAgICBjb25zdCBzID0gc2hv"
            "d25baV07CiAgICBpZiAoIXMpIHJldHVybjsKICAgIHBlbmRpbmcgPSBzLmNtZDsKICAgIGFwaS5j"
            "bG9zZSgpOwogIH0KCiAgTEcudXRpbC5vbktleShpbnB1dCwgewogICAgQXJyb3dEb3duOiAoZSkg"
            "PT4geyBlLnByZXZlbnREZWZhdWx0KCk7IGlmIChzaG93bi5sZW5ndGgpIHNlbGVjdCgoc2VsICsg"
            "MSkgJSBzaG93bi5sZW5ndGgpOyB9LAogICAgQXJyb3dVcDogKGUpID0+IHsgZS5wcmV2ZW50RGVm"
            "YXVsdCgpOyBpZiAoc2hvd24ubGVuZ3RoKSBzZWxlY3QoKHNlbCAtIDEgKyBzaG93bi5sZW5ndGgp"
            "ICUgc2hvd24ubGVuZ3RoKTsgfSwKICAgIEVudGVyOiAoZSkgPT4geyBlLnByZXZlbnREZWZhdWx0"
            "KCk7IGlmICghZS5pc0NvbXBvc2luZykgcnVuQXQoc2VsKTsgfSwKICB9KTsKICBpbnB1dC5hZGRF"
            "dmVudExpc3RlbmVyKCJpbnB1dCIsICgpID0+IHsgc2VsID0gMDsgcmVuZGVyKCk7IH0pOwoKICBj"
            "b25zdCBhcGkgPSB7CiAgICBvcGVuKCkgewogICAgICBpZiAoaXNPcGVuKCkpIHJldHVybjsKICAg"
            "ICAgcGVuZGluZyA9IG51bGw7CiAgICAgIGlucHV0LnZhbHVlID0gIiI7CiAgICAgIHNlbCA9IDA7"
            "CiAgICAgIHJlbmRlcigpOwogICAgICBpZiAoIWQuaXNDb25uZWN0ZWQpIGRvY3VtZW50LmJvZHku"
            "YXBwZW5kKGQpOwogICAgICBMRy5vdmVybGF5Lm9wZW4oZCwgewogICAgICAgIG1vZGFsOiB0cnVl"
            "LAogICAgICAgIG9uQ2xvc2U6ICgpID0+IHsKICAgICAgICAgIGQucmVtb3ZlKCk7CiAgICAgICAg"
            "ICBjb25zdCBjID0gcGVuZGluZzsKICAgICAgICAgIHBlbmRpbmcgPSBudWxsOwogICAgICAgICAg"
            "aWYgKGMgJiYgdHlwZW9mIGMucnVuID09PSAiZnVuY3Rpb24iKSBjLnJ1bigpOwogICAgICAgIH0s"
            "CiAgICAgIH0pOwogICAgICBpbnB1dC5mb2N1cygpOwogICAgfSwKICAgIGNsb3NlKCkgewogICAg"
            "ICBpZiAoaXNPcGVuKCkpIExHLm92ZXJsYXkuY2xvc2UoZCk7CiAgICB9LAogICAgc2V0Q29tbWFu"
            "ZHMobGlzdEluKSB7CiAgICAgIGNvbW1hbmRzID0gQXJyYXkuaXNBcnJheShsaXN0SW4pID8gbGlz"
            "dEluLnNsaWNlKCkgOiBbXTsKICAgICAgcmVuZGVyKCk7CiAgICB9LAogIH07CiAgYXBpLnNldENv"
            "bW1hbmRzKG8uY29tbWFuZHMpOwoKICBsZXQgb2ZmS2V5ID0gbnVsbDsKICBpZiAoby5zaG9ydGN1"
            "dCAhPT0gZmFsc2UgJiYgdHlwZW9mIGRvY3VtZW50ICE9PSAidW5kZWZpbmVkIikgewogICAgb2Zm"
            "S2V5ID0gTEcudXRpbC5vbktleShkb2N1bWVudCwgewogICAgICAiTW9kK2siOiAoZSkgPT4gewog"
            "ICAgICAgIGUucHJldmVudERlZmF1bHQoKTsKICAgICAgICBpZiAoaXNPcGVuKCkpIGFwaS5jbG9z"
            "ZSgpOyBlbHNlIGFwaS5vcGVuKCk7CiAgICAgIH0sCiAgICB9KTsKICB9CiAgLy8gZGVzdHJveSgp"
            "OiByZW1vdmUgdGhlIE1vZCtLIHNob3J0Y3V0IGFuZCBjbG9zZSB0aGUgcGFsZXR0ZSAobm8gcGVu"
            "ZGluZyBjb21tYW5kIHJ1bnMpLgogIGFwaS5kZXN0cm95ID0gKCkgPT4gewogICAgaWYgKG9mZktl"
            "eSkgeyBvZmZLZXkoKTsgb2ZmS2V5ID0gbnVsbDsgfQogICAgcGVuZGluZyA9IG51bGw7CiAgICBh"
            "cGkuY2xvc2UoKTsKICB9OwogIHJldHVybiBhcGk7Cn07CgovLyBUb29sdGlwczogW2RhdGEtbGct"
            "dG9vbHRpcD0idGV4dCJdLCB3aXRoIGFuIG9wdGlvbmFsIGRhdGEtbGctc2hvcnRjdXQ9IuKMmEUi"
            "IHNob3duIGFzIGEga2V5Y2FwLgovLyBPbmUgc2hhcmVkIDxkaXYgY2xhc3M9ImxnLXRvb2x0aXAi"
            "IHJvbGU9InRvb2x0aXAiPiwgbGlua2VkIGZyb20gdGhlIHRyaWdnZXIgd2l0aCBhcmlhLWRlc2Ny"
            "aWJlZGJ5Ci8vIHdoaWxlIGl0IHNob3dzLiBJdCBzaG93cyA0MDAgbXMgYWZ0ZXIgYSBtb3VzZSBv"
            "ciBwZW4gaG92ZXJzIHRoZSB0cmlnZ2VyLCBhdCBvbmNlIG9uIGtleWJvYXJkIGZvY3VzCi8vICg6"
            "Zm9jdXMtdmlzaWJsZSksIGFib3ZlIHRoZSB0cmlnZ2VyIChiZWxvdyB3aGVuIHRoZXJlIGlzIG5v"
            "IHJvb20pLCBhbmQgaGlkZXMgb24gbGVhdmUsIGJsdXIsIGEKLy8gcHJlc3MsIG9yIEVzYyAodGhh"
            "dCBFc2MgZ29lcyBubyBmdXJ0aGVyLCBzbyBpdCBuZXZlciBhbHNvIGNsb3NlcyBhbiBlbmNsb3Np"
            "bmcgbW9kYWwpLiBEZWxlZ2F0ZWQKLy8gbGlzdGVuZXJzLCBzbyB0cmlnZ2VycyBhZGRlZCBsYXRl"
            "ciB3b3JrLiBUZXh0IGdvZXMgaW4gYXMgdGV4dENvbnRlbnQuCihmdW5jdGlvbiAoKSB7CiAgY29u"
            "c3QgREVMQVkgPSA0MDA7CiAgY29uc3QgeyBlbCwgdWlkIH0gPSBMRy51dGlsOwogIGxldCB0aXAg"
            "PSBudWxsLCBjdXJyZW50ID0gbnVsbCwgcGVuZGluZyA9IG51bGwsIHRpbWVyID0gMDsKCiAgY29u"
            "c3QgdHJpZ2dlck9mID0gKHQpID0+ICh0ICYmIHR5cGVvZiB0LmNsb3Nlc3QgPT09ICJmdW5jdGlv"
            "biIgPyB0LmNsb3Nlc3QoIltkYXRhLWxnLXRvb2x0aXBdIikgOiBudWxsKTsKICBjb25zdCBmb2N1"
            "c1Zpc2libGUgPSAodCkgPT4geyB0cnkgeyByZXR1cm4gdC5tYXRjaGVzKCI6Zm9jdXMtdmlzaWJs"
            "ZSIpOyB9IGNhdGNoIChfKSB7IHJldHVybiB0cnVlOyB9IH07CgogIGZ1bmN0aW9uIGNhbmNlbCgp"
            "IHsgY2xlYXJUaW1lb3V0KHRpbWVyKTsgdGltZXIgPSAwOyBwZW5kaW5nID0gbnVsbDsgfQoKICBm"
            "dW5jdGlvbiBoaWRlKCkgewogICAgY2FuY2VsKCk7CiAgICBpZiAoIWN1cnJlbnQpIHJldHVybjsK"
            "ICAgIGNvbnN0IGlkcyA9IChjdXJyZW50LmdldEF0dHJpYnV0ZSgiYXJpYS1kZXNjcmliZWRieSIp"
            "IHx8ICIiKS5zcGxpdCgvXHMrLykuZmlsdGVyKCh4KSA9PiB4ICYmIHggIT09IHRpcC5pZCk7CiAg"
            "ICBpZiAoaWRzLmxlbmd0aCkgY3VycmVudC5zZXRBdHRyaWJ1dGUoImFyaWEtZGVzY3JpYmVkYnki"
            "LCBpZHMuam9pbigiICIpKTsgZWxzZSBjdXJyZW50LnJlbW92ZUF0dHJpYnV0ZSgiYXJpYS1kZXNj"
            "cmliZWRieSIpOwogICAgY3VycmVudCA9IG51bGw7CiAgICBMRy5fZmxvYXQuaGlkZSh0aXApOwog"
            "IH0KCiAgZnVuY3Rpb24gc2hvdyh0KSB7CiAgICBjYW5jZWwoKTsKICAgIGlmIChjdXJyZW50ID09"
            "PSB0KSByZXR1cm47CiAgICBoaWRlKCk7CiAgICBjb25zdCB0ZXh0ID0gdC5nZXRBdHRyaWJ1dGUo"
            "ImRhdGEtbGctdG9vbHRpcCIpOwogICAgaWYgKCF0ZXh0IHx8ICF0LmlzQ29ubmVjdGVkKSByZXR1"
            "cm47CiAgICBpZiAoIXRpcCkgdGlwID0gZWwoImRpdiIsIHsgY2xhc3M6ICJsZy10b29sdGlwIiwg"
            "YXR0cnM6IHsgcm9sZTogInRvb2x0aXAiLCBpZDogdWlkKCJsZy10b29sdGlwIikgfSB9KTsKICAg"
            "IGNvbnN0IHNjID0gdC5nZXRBdHRyaWJ1dGUoImRhdGEtbGctc2hvcnRjdXQiKTsKICAgIHRpcC5y"
            "ZXBsYWNlQ2hpbGRyZW4oZWwoInNwYW4iLCB7IHRleHQgfSkpOwogICAgaWYgKHNjKSB0aXAuYXBw"
            "ZW5kKGVsKCJrYmQiLCB7IGNsYXNzOiAibGcta2JkIiwgdGV4dDogc2MgfSkpOwogICAgY3VycmVu"
            "dCA9IHQ7CiAgICBjb25zdCBpZHMgPSAodC5nZXRBdHRyaWJ1dGUoImFyaWEtZGVzY3JpYmVkYnki"
            "KSB8fCAiIikuc3BsaXQoL1xzKy8pLmZpbHRlcihCb29sZWFuKTsKICAgIHQuc2V0QXR0cmlidXRl"
            "KCJhcmlhLWRlc2NyaWJlZGJ5IiwgaWRzLmNvbmNhdCh0aXAuaWQpLmpvaW4oIiAiKSk7CiAgICBM"
            "Ry5fZmxvYXQuc2hvdyh0aXAsIHsgYW5jaG9yOiAoKSA9PiB0LmdldEJvdW5kaW5nQ2xpZW50UmVj"
            "dCgpLCBzaWRlOiAidG9wIiwgaG9zdDogdCB9KTsKICB9CgogIC8vIEl0cyBtb2RhbCBjbG9zZWQg"
            "KG9yIHdhcyByZW1vdmVkKSB3aGlsZSBpdCBzaG93ZWQ6IGhpZGUgaXQsIHNvIGl0IGdvZXMgYmFj"
            "ayB0byBib2R5IGFuZCB0aGUKICAvLyB0cmlnZ2VyIGxvc2VzIGFyaWEtZGVzY3JpYmVkYnkuCiAg"
            "TEcuX292ZXJsYXlDaGFuZ2UucHVzaCgoKSA9PiB7CiAgICBjb25zdCBkID0gdGlwICYmIGN1cnJl"
            "bnQgPyB0aXAuY2xvc2VzdCgiZGlhbG9nIikgOiBudWxsOwogICAgaWYgKGN1cnJlbnQgJiYgKCF0"
            "aXAuaXNDb25uZWN0ZWQgfHwgKGQgJiYgIWQub3BlbikpKSBoaWRlKCk7CiAgfSk7CgogIExHLl9p"
            "bml0LnB1c2goKCkgPT4gewogICAgZG9jdW1lbnQuYWRkRXZlbnRMaXN0ZW5lcigicG9pbnRlcm92"
            "ZXIiLCAoZSkgPT4gewogICAgICBpZiAoY3VycmVudCAmJiAhY3VycmVudC5pc0Nvbm5lY3RlZCkg"
            "aGlkZSgpOwogICAgICBpZiAoZS5wb2ludGVyVHlwZSA9PT0gInRvdWNoIikgcmV0dXJuOwogICAg"
            "ICBjb25zdCB0ID0gdHJpZ2dlck9mKGUudGFyZ2V0KTsKICAgICAgaWYgKCF0IHx8IHQgPT09IGN1"
            "cnJlbnQgfHwgdCA9PT0gcGVuZGluZykgcmV0dXJuOwogICAgICBjYW5jZWwoKTsKICAgICAgcGVu"
            "ZGluZyA9IHQ7CiAgICAgIHRpbWVyID0gc2V0VGltZW91dCgoKSA9PiBzaG93KHQpLCBERUxBWSk7"
            "CiAgICB9KTsKICAgIGRvY3VtZW50LmFkZEV2ZW50TGlzdGVuZXIoInBvaW50ZXJvdXQiLCAoZSkg"
            "PT4gewogICAgICBjb25zdCB0ID0gdHJpZ2dlck9mKGUudGFyZ2V0KTsKICAgICAgaWYgKCF0IHx8"
            "IHQuY29udGFpbnMoZS5yZWxhdGVkVGFyZ2V0KSkgcmV0dXJuOwogICAgICBpZiAodCA9PT0gcGVu"
            "ZGluZykgY2FuY2VsKCk7CiAgICAgIGlmICh0ID09PSBjdXJyZW50KSBoaWRlKCk7CiAgICB9KTsK"
            "ICAgIGRvY3VtZW50LmFkZEV2ZW50TGlzdGVuZXIoInBvaW50ZXJkb3duIiwgaGlkZSwgdHJ1ZSk7"
            "CiAgICBkb2N1bWVudC5hZGRFdmVudExpc3RlbmVyKCJmb2N1c2luIiwgKGUpID0+IHsKICAgICAg"
            "Y29uc3QgdCA9IHRyaWdnZXJPZihlLnRhcmdldCk7CiAgICAgIGlmICh0ICYmIGZvY3VzVmlzaWJs"
            "ZShlLnRhcmdldCkpIHNob3codCk7CiAgICAgIGVsc2UgaWYgKGN1cnJlbnQgJiYgISh0ICYmIHQg"
            "PT09IGN1cnJlbnQpKSBoaWRlKCk7CiAgICB9KTsKICAgIGRvY3VtZW50LmFkZEV2ZW50TGlzdGVu"
            "ZXIoImZvY3Vzb3V0IiwgKGUpID0+IHsKICAgICAgaWYgKGN1cnJlbnQgJiYgY3VycmVudC5jb250"
            "YWlucyhlLnRhcmdldCkgJiYgIWN1cnJlbnQuY29udGFpbnMoZS5yZWxhdGVkVGFyZ2V0KSkgaGlk"
            "ZSgpOwogICAgfSk7CiAgICAvLyBDYXB0dXJlIG9uIHdpbmRvdywgc28gdGhpcyBFc2MgaXMgaGFu"
            "ZGxlZCBiZWZvcmUgZXZlcnl0aGluZyBvbiBkb2N1bWVudDogdGhlIGZsb2F0aW5nIHBhbmVscwog"
            "ICAgLy8gKHBvcG92ZXIsIG1lbnVzKSwgd2lkZ2V0cyBhbmQgdGhlIG92ZXJsYXkgY29yZS4gT25l"
            "IGxheWVyIHBlciBFc2M6IHRoZSB0b29sdGlwIGdvZXMgZmlyc3QuCiAgICB3aW5kb3cuYWRkRXZl"
            "bnRMaXN0ZW5lcigia2V5ZG93biIsIChlKSA9PiB7CiAgICAgIGlmIChlLmtleSAhPT0gIkVzY2Fw"
            "ZSIgfHwgIWN1cnJlbnQgfHwgZS5pc0NvbXBvc2luZyB8fCBlLmRlZmF1bHRQcmV2ZW50ZWQpIHJl"
            "dHVybjsKICAgICAgZS5wcmV2ZW50RGVmYXVsdCgpOwogICAgICBoaWRlKCk7CiAgICB9LCB0cnVl"
            "KTsKICB9KTsKfSkoKTsKCi8vIFBvcG92ZXJzLCBkcm9wZG93biBtZW51cyBhbmQgY29udGV4dCBt"
            "ZW51cywgb24gdGhlIGZsb2F0aW5nLXBhbmVsIGNvcmUgKDAyLXBsYWNlLmpzKS4gTm9uZSBvZiB0"
            "aGVtCi8vIGlzIGEgbW9kYWwgZGlhbG9nOiBFc2MsIGEgY2xpY2sgb3V0c2lkZSBvciBmb2N1cyBt"
            "b3ZpbmcgYXdheSBjbG9zZXMgdGhlbS4KLy8gICBbZGF0YS1sZy1wb3BvdmVyPSI8aWQ+Il0gIHRv"
            "Z2dsZXMgdGhlIC5sZy1wb3BvdmVyIHdpdGggdGhhdCBpZCBiZWxvdyB0aGUgdHJpZ2dlcjsgZm9j"
            "dXMgbW92ZXMgdG8KLy8gICAgICAgICAgICAgICAgICAgICAgICAgICAgIGl0cyBmaXJzdCBjb250"
            "cm9sLCBhbmQgRXNjIChvciBhIGNsaWNrIG91dHNpZGUgd2hpbGUgZm9jdXMgd2FzIGluc2lkZSkK"
            "Ly8gICAgICAgICAgICAgICAgICAgICAgICAgICAgIHB1dHMgaXQgYmFjayBvbiB0aGUgdHJpZ2dl"
            "ci4KLy8gICBbZGF0YS1sZy1tZW51PSI8aWQ+Il0gICAgIG9wZW5zIDxkaXYgY2xhc3M9ImxnLW1l"
            "bnUiIHJvbGU9Im1lbnUiIGlkPiBiZWxvdyB0aGUgdHJpZ2dlciwgZm9jdXMgb24gaXRzCi8vICAg"
            "ICAgICAgICAgICAgICAgICAgICAgICAgICBmaXJzdCBpdGVtICjihpMgb24gdGhlIHRyaWdnZXI6"
            "IGZpcnN0LCDihpE6IGxhc3QpLiBJdGVtcyBhcmUgcm9sZT0ibWVudWl0ZW0iCi8vICAgICAgICAg"
            "ICAgICAgICAgICAgICAgICAgICAoZGlzYWJsZWQgb3IgYXJpYS1kaXNhYmxlZCBvbmVzIGFyZSBz"
            "a2lwcGVkKTsgLmxnLW1lbnUtc2VwIHNlcGFyYXRlczsKLy8gICAgICAgICAgICAgICAgICAgICAg"
            "ICAgICAgIGRhdGEtZGFuZ2VyIG1hcmtzIGEgZGFuZ2VyIGl0ZW0uIOKGkeKGkyB3cmFwLCBIb21l"
            "LCBFbmQsIGEgbGV0dGVyIGp1bXBzIHRvCi8vICAgICAgICAgICAgICAgICAgICAgICAgICAgICB0"
            "aGUgbmV4dCBpdGVtIHN0YXJ0aW5nIHdpdGggaXQsIEVudGVyL1NwYWNlIG9yIGEgY2xpY2sgYWN0"
            "aXZhdGVzLCBUYWIgYW5kCi8vICAgICAgICAgICAgICAgICAgICAgICAgICAgICBFc2MgY2xvc2Uu"
            "IEFjdGl2YXRpbmcgY2xvc2VzIHRoZSBtZW51LCBwdXRzIGZvY3VzIGJhY2sgb24gdGhlIHRyaWdn"
            "ZXIsIHRoZW4KLy8gICAgICAgICAgICAgICAgICAgICAgICAgICAgIGRpc3BhdGNoZXMgImxnLXNl"
            "bGVjdCIgb24gdGhlIG1lbnUgd2l0aCBkZXRhaWwge3ZhbHVlOiBkYXRhLXZhbHVlLCBpdGVtfS4K"
            "Ly8gICBjb250ZXh0TWVudSh0YXJnZXQsIG1lbnUpIOKGkiByZW1vdmUoKSAgIG9wZW5zIHRoZSBt"
            "ZW51IGF0IHRoZSBwb2ludGVyIG9uIGNvbnRleHRtZW51ICh0aGUKLy8gICAgICAgICAgICAgICAg"
            "ICAgICAgICAgICAgIGJyb3dzZXIncyBtZW51IGlzIHN1cHByZXNzZWQpIGFuZCBhdCB0aGUgdGFy"
            "Z2V0IG9uIFNoaWZ0K0YxMC4KLy8gVHJpZ2dlcnMgcHJlc2VudCBhdCBzdGFydC11cCBnZXQgYXJp"
            "YS1oYXNwb3B1cC9hcmlhLWV4cGFuZGVkL2FyaWEtY29udHJvbHM7IGxhdGVyIG9uZXMgZ2V0IHRo"
            "ZW0KLy8gd2hlbiBmaXJzdCBvcGVuZWQuCihmdW5jdGlvbiAoKSB7CiAgY29uc3QgSVRFTSA9ICdb"
            "cm9sZT0ibWVudWl0ZW0iXSc7CiAgY29uc3Qgd2lyZWQgPSBuZXcgV2Vha1NldCgpOwoKICBjb25z"
            "dCBpdGVtc09mID0gKG0pID0+IEFycmF5LmZyb20obS5xdWVyeVNlbGVjdG9yQWxsKElURU0pKS5m"
            "aWx0ZXIoKGkpID0+CiAgICAhaS5kaXNhYmxlZCAmJiBpLmdldEF0dHJpYnV0ZSgiYXJpYS1kaXNh"
            "YmxlZCIpICE9PSAidHJ1ZSIgJiYgIWkuY2xvc2VzdCgiW2hpZGRlbl0iKSk7CiAgY29uc3QgbGFi"
            "ZWxPZiA9IChpKSA9PiAoaS5xdWVyeVNlbGVjdG9yKCIubGctbWVudS1sYWJlbCIpIHx8IGkpLnRl"
            "eHRDb250ZW50LnRyaW0oKS50b0xvd2VyQ2FzZSgpOwogIGNvbnN0IHJlY3RPZiA9IChub2RlKSA9"
            "PiAoKSA9PiBub2RlLmdldEJvdW5kaW5nQ2xpZW50UmVjdCgpOwoKICBmdW5jdGlvbiBwcmVwYXJl"
            "KHRyaWdnZXIsIGtpbmQsIGlkKSB7CiAgICBpZiAoa2luZCA9PT0gIm1lbnUiKSB0cmlnZ2VyLnNl"
            "dEF0dHJpYnV0ZSgiYXJpYS1oYXNwb3B1cCIsICJtZW51Iik7CiAgICB0cmlnZ2VyLnNldEF0dHJp"
            "YnV0ZSgiYXJpYS1jb250cm9scyIsIGlkKTsKICAgIGlmICghdHJpZ2dlci5oYXNBdHRyaWJ1dGUo"
            "ImFyaWEtZXhwYW5kZWQiKSkgdHJpZ2dlci5zZXRBdHRyaWJ1dGUoImFyaWEtZXhwYW5kZWQiLCAi"
            "ZmFsc2UiKTsKICB9CgogIGZ1bmN0aW9uIGFjdGl2YXRlKG0sIGl0ZW0pIHsKICAgIGlmICghaXRl"
            "bSB8fCAhaXRlbXNPZihtKS5pbmNsdWRlcyhpdGVtKSkgcmV0dXJuOwogICAgTEcuX2Zsb2F0LmNs"
            "b3NlKG0sIHsgZm9jdXM6IHRydWUgfSk7CiAgICBtLmRpc3BhdGNoRXZlbnQobmV3IEN1c3RvbUV2"
            "ZW50KCJsZy1zZWxlY3QiLCB7IGJ1YmJsZXM6IHRydWUsIGRldGFpbDogeyB2YWx1ZTogaXRlbS5n"
            "ZXRBdHRyaWJ1dGUoImRhdGEtdmFsdWUiKSwgaXRlbSB9IH0pKTsKICB9CgogIGZ1bmN0aW9uIHdp"
            "cmUobSkgewogICAgaWYgKHdpcmVkLmhhcyhtKSkgcmV0dXJuOwogICAgd2lyZWQuYWRkKG0pOwog"
            "ICAgbS5hZGRFdmVudExpc3RlbmVyKCJrZXlkb3duIiwgKGUpID0+IHsKICAgICAgaWYgKGUuaXND"
            "b21wb3NpbmcgfHwgZS5kZWZhdWx0UHJldmVudGVkIHx8ICFMRy5fZmxvYXQuaXNPcGVuKG0pKSBy"
            "ZXR1cm47CiAgICAgIGNvbnN0IGl0ZW1zID0gaXRlbXNPZihtKTsKICAgICAgY29uc3QgY3VyID0g"
            "aXRlbXMuaW5kZXhPZihlLnRhcmdldC5jbG9zZXN0KElURU0pKTsKICAgICAgY29uc3QgZ28gPSAo"
            "aSkgPT4geyBlLnByZXZlbnREZWZhdWx0KCk7IGlmIChpdGVtc1tpXSkgaXRlbXNbaV0uZm9jdXMo"
            "KTsgfTsKICAgICAgY29uc3QgayA9IGUua2V5IHx8ICIiOwogICAgICBpZiAoayA9PT0gIkFycm93"
            "RG93biIpIGdvKGN1ciA8IDAgPyAwIDogKGN1ciArIDEpICUgaXRlbXMubGVuZ3RoKTsKICAgICAg"
            "ZWxzZSBpZiAoayA9PT0gIkFycm93VXAiKSBnbyhjdXIgPCAwID8gaXRlbXMubGVuZ3RoIC0gMSA6"
            "IChjdXIgLSAxICsgaXRlbXMubGVuZ3RoKSAlIGl0ZW1zLmxlbmd0aCk7CiAgICAgIGVsc2UgaWYg"
            "KGsgPT09ICJIb21lIikgZ28oMCk7CiAgICAgIGVsc2UgaWYgKGsgPT09ICJFbmQiKSBnbyhpdGVt"
            "cy5sZW5ndGggLSAxKTsKICAgICAgLy8gVGhyb3VnaCBjbGljaygpLCBzbyBrZXlib2FyZCBhbmQg"
            "cG9pbnRlciBhY3RpdmF0ZSB0aGUgc2FtZSB3YXkgKGEgbGluayBpdGVtIG5hdmlnYXRlcykuCiAg"
            "ICAgIGVsc2UgaWYgKGsgPT09ICJFbnRlciIgfHwgayA9PT0gIiAiKSB7IGUucHJldmVudERlZmF1"
            "bHQoKTsgaWYgKCFlLnJlcGVhdCAmJiBpdGVtc1tjdXJdKSBpdGVtc1tjdXJdLmNsaWNrKCk7IH0K"
            "ICAgICAgZWxzZSBpZiAoayA9PT0gIlRhYiIpIExHLl9mbG9hdC5jbG9zZShtLCB7IGZvY3VzOiB0"
            "cnVlIH0pOyAgIC8vIHRoZSBUYWIgdGhlbiBtb3ZlcyBvbiBmcm9tIHRoZSB0cmlnZ2VyCiAgICAg"
            "IGVsc2UgaWYgKGsubGVuZ3RoID09PSAxICYmICFlLmN0cmxLZXkgJiYgIWUubWV0YUtleSAmJiAh"
            "ZS5hbHRLZXkpIHsKICAgICAgICBjb25zdCBjaCA9IGsudG9Mb3dlckNhc2UoKTsKICAgICAgICBm"
            "b3IgKGxldCBuID0gMTsgbiA8PSBpdGVtcy5sZW5ndGg7IG4rKykgewogICAgICAgICAgY29uc3Qg"
            "aSA9IChjdXIgKyBuKSAlIGl0ZW1zLmxlbmd0aDsKICAgICAgICAgIGlmIChsYWJlbE9mKGl0ZW1z"
            "W2ldKS5zdGFydHNXaXRoKGNoKSkgeyBnbyhpKTsgYnJlYWs7IH0KICAgICAgICB9CiAgICAgIH0K"
            "ICAgIH0pOwogICAgbS5hZGRFdmVudExpc3RlbmVyKCJjbGljayIsIChlKSA9PiB7CiAgICAgIGNv"
            "bnN0IGl0ZW0gPSBlLnRhcmdldC5jbG9zZXN0KElURU0pOwogICAgICBpZiAoaXRlbSAmJiBtLmNv"
            "bnRhaW5zKGl0ZW0pKSBhY3RpdmF0ZShtLCBpdGVtKTsKICAgIH0pOwogICAgbS5hZGRFdmVudExp"
            "c3RlbmVyKCJwb2ludGVybW92ZSIsIChlKSA9PiB7CiAgICAgIGNvbnN0IGl0ZW0gPSBlLnRhcmdl"
            "dC5jbG9zZXN0KElURU0pOwogICAgICBpZiAoaXRlbSAmJiBpdGVtc09mKG0pLmluY2x1ZGVzKGl0"
            "ZW0pICYmIGRvY3VtZW50LmFjdGl2ZUVsZW1lbnQgIT09IGl0ZW0pIGl0ZW0uZm9jdXMoeyBwcmV2"
            "ZW50U2Nyb2xsOiB0cnVlIH0pOwogICAgfSk7CiAgfQoKICAvLyBvcGVuTWVudShtLCB7dHJpZ2dl"
            "ciwgcmV0dXJuVG8sIGFuY2hvciwgZ2FwLCBmb2N1czogImZpcnN0IiB8ICJsYXN0In0pCiAgZnVu"
            "Y3Rpb24gb3Blbk1lbnUobSwgbykgewogICAgd2lyZShtKTsKICAgIGZvciAoY29uc3QgaSBvZiBt"
            "LnF1ZXJ5U2VsZWN0b3JBbGwoSVRFTSkpIGkuc2V0QXR0cmlidXRlKCJ0YWJpbmRleCIsICItMSIp"
            "OwogICAgY29uc3QgdCA9IG8udHJpZ2dlcjsKICAgIExHLl9mbG9hdC5vcGVuKG0sIHsgYW5jaG9y"
            "OiBvLmFuY2hvciwgc2lkZTogImJvdHRvbSIsIGdhcDogby5nYXAsIGhvc3Q6IHQgfHwgby5yZXR1"
            "cm5UbywgdHJpZ2dlcjogdCwgcmV0dXJuVG86IG8ucmV0dXJuVG8sCiAgICAgIG9uQ2xvc2U6ICgp"
            "ID0+IHsgaWYgKHQpIHQuc2V0QXR0cmlidXRlKCJhcmlhLWV4cGFuZGVkIiwgImZhbHNlIik7IH0g"
            "fSk7CiAgICBpZiAodCkgdC5zZXRBdHRyaWJ1dGUoImFyaWEtZXhwYW5kZWQiLCAidHJ1ZSIpOwog"
            "ICAgY29uc3QgaXRlbXMgPSBpdGVtc09mKG0pOwogICAgY29uc3QgZmlyc3QgPSBvLmZvY3VzID09"
            "PSAibGFzdCIgPyBpdGVtc1tpdGVtcy5sZW5ndGggLSAxXSA6IGl0ZW1zWzBdOwogICAgaWYgKGZp"
            "cnN0KSBmaXJzdC5mb2N1cygpOwogIH0KCiAgZnVuY3Rpb24gdG9nZ2xlUG9wb3Zlcih0LCBwKSB7"
            "CiAgICBpZiAoTEcuX2Zsb2F0LmlzT3BlbihwKSkgeyBMRy5fZmxvYXQuY2xvc2UocCwgeyBmb2N1"
            "czogdHJ1ZSB9KTsgcmV0dXJuOyB9CiAgICBwcmVwYXJlKHQsICJwb3BvdmVyIiwgcC5pZCk7CiAg"
            "ICBMRy5fZmxvYXQub3BlbihwLCB7IGFuY2hvcjogcmVjdE9mKHQpLCBzaWRlOiAiYm90dG9tIiwg"
            "aG9zdDogdCwgdHJpZ2dlcjogdCwKICAgICAgb25DbG9zZTogKCkgPT4gdC5zZXRBdHRyaWJ1dGUo"
            "ImFyaWEtZXhwYW5kZWQiLCAiZmFsc2UiKSB9KTsKICAgIHQuc2V0QXR0cmlidXRlKCJhcmlhLWV4"
            "cGFuZGVkIiwgInRydWUiKTsKICAgIGNvbnN0IGZpcnN0ID0gTEcudXRpbC5mb2N1c2FibGVzKHAp"
            "WzBdOwogICAgaWYgKGZpcnN0KSBmaXJzdC5mb2N1cygpOwogIH0KCiAgZnVuY3Rpb24gbWVudVRy"
            "aWdnZXIodCwgZm9jdXMpIHsKICAgIGNvbnN0IG0gPSBkb2N1bWVudC5nZXRFbGVtZW50QnlJZCh0"
            "LmdldEF0dHJpYnV0ZSgiZGF0YS1sZy1tZW51IikpOwogICAgaWYgKCFtKSByZXR1cm47CiAgICBp"
            "ZiAoTEcuX2Zsb2F0LmlzT3BlbihtKSkgeyBMRy5fZmxvYXQuY2xvc2UobSwgeyBmb2N1czogdHJ1"
            "ZSB9KTsgcmV0dXJuOyB9CiAgICBwcmVwYXJlKHQsICJtZW51IiwgbS5pZCk7CiAgICBvcGVuTWVu"
            "dShtLCB7IHRyaWdnZXI6IHQsIGFuY2hvcjogcmVjdE9mKHQpLCBmb2N1cyB9KTsKICB9CgogIExH"
            "LmNvbnRleHRNZW51ID0gKHRhcmdldCwgbSkgPT4gewogICAgLy8gQSB6ZXJvLWhlaWdodCBhbmNo"
            "b3IgYXMgd2lkZSBhcyB0aGUgbWVudSwgc28gdGhlIGNlbnRyZWQgcGxhY2VtZW50IHB1dHMgaXRz"
            "IGxlZnQgZWRnZSBhdCB4LgogICAgY29uc3QgYXQgPSAoeCwgeSkgPT4gewogICAgICBjb25zdCBh"
            "ID0gZG9jdW1lbnQuYWN0aXZlRWxlbWVudDsKICAgICAgY29uc3QgYmFjayA9IGEgJiYgYSAhPT0g"
            "ZG9jdW1lbnQuYm9keSAmJiAhbS5jb250YWlucyhhKSA/IGEgOiB0YXJnZXQ7CiAgICAgIGlmIChM"
            "Ry5fZmxvYXQuaXNPcGVuKG0pKSBMRy5fZmxvYXQuY2xvc2UobSk7CiAgICAgIG9wZW5NZW51KG0s"
            "IHsgcmV0dXJuVG86IGJhY2ssIGdhcDogMCwgYW5jaG9yOiAoc2l6ZSkgPT4gKHsgbGVmdDogeCwg"
            "cmlnaHQ6IHggKyBzaXplLndpZHRoLCB3aWR0aDogc2l6ZS53aWR0aCwgdG9wOiB5LCBib3R0b206"
            "IHksIGhlaWdodDogMCB9KSB9KTsKICAgIH07CiAgICBjb25zdCBvbk1lbnUgPSAoZSkgPT4geyBl"
            "LnByZXZlbnREZWZhdWx0KCk7IGF0KGUuY2xpZW50WCwgZS5jbGllbnRZKTsgfTsKICAgIHRhcmdl"
            "dC5hZGRFdmVudExpc3RlbmVyKCJjb250ZXh0bWVudSIsIG9uTWVudSk7CiAgICBjb25zdCBvZmZL"
            "ZXkgPSBMRy51dGlsLm9uS2V5KHRhcmdldCwgewogICAgICAiU2hpZnQrRjEwIjogKGUpID0+IHsg"
            "ZS5wcmV2ZW50RGVmYXVsdCgpOyBjb25zdCByID0gdGFyZ2V0LmdldEJvdW5kaW5nQ2xpZW50UmVj"
            "dCgpOyBhdChyLmxlZnQsIHIuYm90dG9tKTsgfSwKICAgIH0pOwogICAgcmV0dXJuICgpID0+IHsg"
            "dGFyZ2V0LnJlbW92ZUV2ZW50TGlzdGVuZXIoImNvbnRleHRtZW51Iiwgb25NZW51KTsgb2ZmS2V5"
            "KCk7IH07CiAgfTsKCiAgTEcuX2luaXQucHVzaCgoKSA9PiB7CiAgICBmb3IgKGNvbnN0IHQgb2Yg"
            "ZG9jdW1lbnQucXVlcnlTZWxlY3RvckFsbCgiW2RhdGEtbGctbWVudV0iKSkgcHJlcGFyZSh0LCAi"
            "bWVudSIsIHQuZ2V0QXR0cmlidXRlKCJkYXRhLWxnLW1lbnUiKSk7CiAgICBmb3IgKGNvbnN0IHQg"
            "b2YgZG9jdW1lbnQucXVlcnlTZWxlY3RvckFsbCgiW2RhdGEtbGctcG9wb3Zlcl0iKSkgcHJlcGFy"
            "ZSh0LCAicG9wb3ZlciIsIHQuZ2V0QXR0cmlidXRlKCJkYXRhLWxnLXBvcG92ZXIiKSk7CiAgICBk"
            "b2N1bWVudC5hZGRFdmVudExpc3RlbmVyKCJjbGljayIsIChlKSA9PiB7CiAgICAgIGNvbnN0IHQg"
            "PSBlLnRhcmdldCAmJiB0eXBlb2YgZS50YXJnZXQuY2xvc2VzdCA9PT0gImZ1bmN0aW9uIiA/IGUu"
            "dGFyZ2V0LmNsb3Nlc3QoIltkYXRhLWxnLW1lbnVdLCBbZGF0YS1sZy1wb3BvdmVyXSIpIDogbnVs"
            "bDsKICAgICAgaWYgKCF0IHx8IHQuZGlzYWJsZWQpIHJldHVybjsKICAgICAgaWYgKHQuaGFzQXR0"
            "cmlidXRlKCJkYXRhLWxnLW1lbnUiKSkgeyBtZW51VHJpZ2dlcih0LCAiZmlyc3QiKTsgcmV0dXJu"
            "OyB9CiAgICAgIGNvbnN0IHAgPSBkb2N1bWVudC5nZXRFbGVtZW50QnlJZCh0LmdldEF0dHJpYnV0"
            "ZSgiZGF0YS1sZy1wb3BvdmVyIikpOwogICAgICBpZiAocCkgdG9nZ2xlUG9wb3Zlcih0LCBwKTsK"
            "ICAgIH0pOwogICAgZG9jdW1lbnQuYWRkRXZlbnRMaXN0ZW5lcigia2V5ZG93biIsIChlKSA9PiB7"
            "CiAgICAgIGNvbnN0IHQgPSBlLnRhcmdldCAmJiB0eXBlb2YgZS50YXJnZXQubWF0Y2hlcyA9PT0g"
            "ImZ1bmN0aW9uIiAmJiBlLnRhcmdldC5tYXRjaGVzKCJbZGF0YS1sZy1tZW51XSwgW2RhdGEtbGct"
            "cG9wb3Zlcl0iKSA/IGUudGFyZ2V0IDogbnVsbDsKICAgICAgaWYgKCF0IHx8IGUuaXNDb21wb3Np"
            "bmcpIHJldHVybjsKICAgICAgLy8gQSBoZWxkIEVudGVyIG9yIFNwYWNlIHdvdWxkIHRvZ2dsZSBp"
            "dCBvbiBldmVyeSByZXBlYXQuCiAgICAgIGlmIChlLnJlcGVhdCAmJiAoZS5rZXkgPT09ICJFbnRl"
            "ciIgfHwgZS5rZXkgPT09ICIgIikpIHsgZS5wcmV2ZW50RGVmYXVsdCgpOyByZXR1cm47IH0KICAg"
            "ICAgaWYgKHQuaGFzQXR0cmlidXRlKCJkYXRhLWxnLW1lbnUiKSAmJiAoZS5rZXkgPT09ICJBcnJv"
            "d0Rvd24iIHx8IGUua2V5ID09PSAiQXJyb3dVcCIpKSB7CiAgICAgICAgZS5wcmV2ZW50RGVmYXVs"
            "dCgpOwogICAgICAgIGNvbnN0IG0gPSBkb2N1bWVudC5nZXRFbGVtZW50QnlJZCh0LmdldEF0dHJp"
            "YnV0ZSgiZGF0YS1sZy1tZW51IikpOwogICAgICAgIGlmIChtICYmICFMRy5fZmxvYXQuaXNPcGVu"
            "KG0pKSBtZW51VHJpZ2dlcih0LCBlLmtleSA9PT0gIkFycm93VXAiID8gImxhc3QiIDogImZpcnN0"
            "Iik7CiAgICAgIH0KICAgIH0pOwogIH0pOwp9KSgpOwoKLy8gQ29tYm9ib3ggKExhZGFHbGFzcy5j"
            "b21ib2JveCk6IHR5cGUtdG8tc2VhcmNoIG92ZXIgYSBsb25nIGxpc3QsIG9uIGEgdGV4dCBpbnB1"
            "dC4KLy8gICBjb21ib2JveChpbnB1dCwge29wdGlvbnM6IFt7dmFsdWUsIGxhYmVsfV0sIG9uU2Vs"
            "ZWN0KHZhbHVlLCBvcHRpb24pfSkg4oaSIHtzZXRPcHRpb25zKGxpc3QpLCBjbG9zZSgpfQovLyBU"
            "aGUgaW5wdXQgYmVjb21lcyBhbiBBUklBIGNvbWJvYm94IChhcyBpbiB0aGUgcGFsZXR0ZTogYXJp"
            "YS1leHBhbmRlZCwgYXJpYS1jb250cm9scywKLy8gYXJpYS1hY3RpdmVkZXNjZW5kYW50KSBvdmVy"
            "IGEgPGRpdiBjbGFzcz0ibGctY29tYm9ib3giIHJvbGU9Imxpc3Rib3giPiBwbGFjZWQgcmlnaHQg"
            "YWZ0ZXIgaXQgYW5kCi8vIHNob3duIGJlbG93IGl0IG9uIHRoZSBmbG9hdGluZy1wYW5lbCBjb3Jl"
            "LiBUeXBpbmcgZmlsdGVycyB3aXRoIExHLmZ1enp5IChiZXN0IHNjb3JlIGZpcnN0LCB0aGVuCi8v"
            "IHRoZSBvcmlnaW5hbCBvcmRlcik7IOKGkyAob3IgdHlwaW5nKSBvcGVucyBpdCwg4oaR4oaTIHdy"
            "YXAsIEVudGVyIG9yIGEgY2xpY2sgcGlja3M6IHRoZSBpbnB1dCBnZXRzIHRoZQovLyBsYWJlbCBh"
            "bmQgb25TZWxlY3QgZ2V0cyB0aGUgdmFsdWUuIEVzYywgYSBjbGljayBvdXRzaWRlIG9yIGxlYXZp"
            "bmcgdGhlIGZpZWxkIGNsb3NlcyB0aGUgbGlzdC4KLy8gS2V5cyBkdXJpbmcgSU1FIGNvbXBvc2l0"
            "aW9uIGFyZSBsZWZ0IGFsb25lLiBMYWJlbHMgZ28gaW4gYXMgdGV4dENvbnRlbnQuIExhYmVsIHRo"
            "ZSBpbnB1dCB3aXRoCi8vIDxsYWJlbCBmb3I+IG9yIGFyaWEtbGFiZWwsIG5vdCBhIHdyYXBwaW5n"
            "IDxsYWJlbD4gKHRoZSBsaXN0IHdvdWxkIGJlY29tZSBwYXJ0IG9mIGl0cyBuYW1lKS4KTEcuY29t"
            "Ym9ib3ggPSAoaW5wdXQsIG9wdHMpID0+IHsKICBjb25zdCBvID0gb3B0cyB8fCB7fTsKICBjb25z"
            "dCB7IGVsLCB1aWQgfSA9IExHLnV0aWw7CiAgbGV0IG9wdGlvbnMgPSBbXTsKICBsZXQgc2hvd24g"
            "PSBbXTsgICAvLyBbe29wdGlvbiwgb3B0fV0KICBsZXQgc2VsID0gMDsKCiAgY29uc3QgbGlzdElk"
            "ID0gdWlkKCJsZy1jb21ib2JveCIpOwogIGNvbnN0IGxpc3QgPSBlbCgiZGl2IiwgeyBjbGFzczog"
            "ImxnLWNvbWJvYm94IiwgYXR0cnM6IHsgaWQ6IGxpc3RJZCwgcm9sZTogImxpc3Rib3giIH0gfSk7"
            "CiAgY29uc3QgbGFiZWwgPSBpbnB1dC5nZXRBdHRyaWJ1dGUoImFyaWEtbGFiZWwiKTsKICBpZiAo"
            "bGFiZWwpIGxpc3Quc2V0QXR0cmlidXRlKCJhcmlhLWxhYmVsIiwgbGFiZWwpOwogIGZvciAoY29u"
            "c3QgW2ssIHZdIG9mIFtbInJvbGUiLCAiY29tYm9ib3giXSwgWyJhcmlhLWF1dG9jb21wbGV0ZSIs"
            "ICJsaXN0Il0sIFsiYXJpYS1leHBhbmRlZCIsICJmYWxzZSJdLCBbImFyaWEtY29udHJvbHMiLCBs"
            "aXN0SWRdLCBbImF1dG9jb21wbGV0ZSIsICJvZmYiXV0pIHsKICAgIGlucHV0LnNldEF0dHJpYnV0"
            "ZShrLCB2KTsKICB9CiAgaW5wdXQuYWZ0ZXIobGlzdCk7CgogIGNvbnN0IGlzT3BlbiA9ICgpID0+"
            "IExHLl9mbG9hdC5pc09wZW4obGlzdCk7CiAgY29uc3Qgc2VsZWN0ID0gKGkpID0+IHsgc2VsID0g"
            "aTsgTEcuX2FjdGl2ZU9wdGlvbihpbnB1dCwgc2hvd24ubWFwKChzKSA9PiBzLm9wdCksIGkpOyB9"
            "OwoKICBmdW5jdGlvbiByZW5kZXIoKSB7CiAgICBjb25zdCBxID0gaW5wdXQudmFsdWUudHJpbSgp"
            "OwogICAgY29uc3QgaGl0cyA9IFtdOwogICAgb3B0aW9ucy5mb3JFYWNoKChvcHRpb24sIGkpID0+"
            "IHsKICAgICAgY29uc3Qgc2NvcmUgPSBMRy5mdXp6eShxLCBvcHRpb24ubGFiZWwpOwogICAgICBp"
            "ZiAoc2NvcmUgIT09IG51bGwpIGhpdHMucHVzaCh7IG9wdGlvbiwgc2NvcmUsIGkgfSk7CiAgICB9"
            "KTsKICAgIGhpdHMuc29ydCgoYSwgYikgPT4gYi5zY29yZSAtIGEuc2NvcmUgfHwgYS5pIC0gYi5p"
            "KTsKICAgIHNob3duID0gaGl0cy5tYXAoKGgsIG4pID0+ICh7CiAgICAgIG9wdGlvbjogaC5vcHRp"
            "b24sCiAgICAgIG9wdDogTEcuX29wdGlvbigibGctY29tYm9ib3gtb3B0aW9uIiwgW1N0cmluZyho"
            "Lm9wdGlvbi5sYWJlbCldLCAoKSA9PiB7IGlmIChzZWwgIT09IG4pIHNlbGVjdChuKTsgfSwgKCkg"
            "PT4gcGljayhuKSksCiAgICB9KSk7CiAgICBsaXN0LnJlcGxhY2VDaGlsZHJlbiguLi5zaG93bi5t"
            "YXAoKHMpID0+IHMub3B0KSk7CiAgfQoKICBmdW5jdGlvbiBvcGVuKCkgewogICAgcmVuZGVyKCk7"
            "CiAgICBpZiAoIXNob3duLmxlbmd0aCkgeyBjbG9zZSgpOyByZXR1cm47IH0KICAgIGxpc3Quc3R5"
            "bGUuc2V0UHJvcGVydHkoIm1pbi13aWR0aCIsIGAke2lucHV0LmdldEJvdW5kaW5nQ2xpZW50UmVj"
            "dCgpLndpZHRofXB4YCk7CiAgICBpZiAoaXNPcGVuKCkpIExHLl9mbG9hdC51cGRhdGUobGlzdCk7"
            "CiAgICBlbHNlIHsKICAgICAgTEcuX2Zsb2F0Lm9wZW4obGlzdCwgeyBhbmNob3I6ICgpID0+IGlu"
            "cHV0LmdldEJvdW5kaW5nQ2xpZW50UmVjdCgpLCBzaWRlOiAiYm90dG9tIiwgZ2FwOiA0LCBob3N0"
            "OiBpbnB1dCwgdHJpZ2dlcjogaW5wdXQsCiAgICAgICAgb25DbG9zZTogKCkgPT4geyBpbnB1dC5z"
            "ZXRBdHRyaWJ1dGUoImFyaWEtZXhwYW5kZWQiLCAiZmFsc2UiKTsgaW5wdXQucmVtb3ZlQXR0cmli"
            "dXRlKCJhcmlhLWFjdGl2ZWRlc2NlbmRhbnQiKTsgfSB9KTsKICAgIH0KICAgIGlucHV0LnNldEF0"
            "dHJpYnV0ZSgiYXJpYS1leHBhbmRlZCIsICJ0cnVlIik7CiAgICBzZWxlY3QoTWF0aC5taW4oTWF0"
            "aC5tYXgoc2VsLCAwKSwgc2hvd24ubGVuZ3RoIC0gMSkpOwogIH0KCiAgZnVuY3Rpb24gY2xvc2Uo"
            "KSB7IGlmIChpc09wZW4oKSkgTEcuX2Zsb2F0LmNsb3NlKGxpc3QpOyB9CgogIGZ1bmN0aW9uIHBp"
            "Y2sobikgewogICAgY29uc3QgcyA9IHNob3duW25dOwogICAgaWYgKCFzKSByZXR1cm47CiAgICBp"
            "bnB1dC52YWx1ZSA9IFN0cmluZyhzLm9wdGlvbi5sYWJlbCk7CiAgICBjbG9zZSgpOwogICAgaWYg"
            "KHR5cGVvZiBvLm9uU2VsZWN0ID09PSAiZnVuY3Rpb24iKSBvLm9uU2VsZWN0KHMub3B0aW9uLnZh"
            "bHVlLCBzLm9wdGlvbik7CiAgfQoKICBjb25zdCBtb3ZlID0gKGQpID0+IChlKSA9PiB7CiAgICBp"
            "ZiAoZS5pc0NvbXBvc2luZykgcmV0dXJuOwogICAgZS5wcmV2ZW50RGVmYXVsdCgpOwogICAgaWYg"
            "KCFpc09wZW4oKSkgeyBzZWwgPSBkID4gMCA/IDAgOiAtMTsgb3BlbigpOyBpZiAoc2VsIDwgMCkg"
            "c2VsZWN0KHNob3duLmxlbmd0aCAtIDEpOyByZXR1cm47IH0KICAgIHNlbGVjdCgoc2VsICsgZCAr"
            "IHNob3duLmxlbmd0aCkgJSBzaG93bi5sZW5ndGgpOwogIH07CiAgTEcudXRpbC5vbktleShpbnB1"
            "dCwgewogICAgQXJyb3dEb3duOiBtb3ZlKDEpLAogICAgQXJyb3dVcDogbW92ZSgtMSksCiAgICAi"
            "QWx0K0Fycm93RG93biI6IChlKSA9PiB7IGlmICghZS5pc0NvbXBvc2luZyAmJiAhaXNPcGVuKCkp"
            "IHsgZS5wcmV2ZW50RGVmYXVsdCgpOyBzZWwgPSAwOyBvcGVuKCk7IH0gfSwKICAgIEVudGVyOiAo"
            "ZSkgPT4geyBpZiAoZS5pc0NvbXBvc2luZyB8fCAhaXNPcGVuKCkpIHJldHVybjsgZS5wcmV2ZW50"
            "RGVmYXVsdCgpOyBwaWNrKHNlbCk7IH0sCiAgfSk7CiAgaW5wdXQuYWRkRXZlbnRMaXN0ZW5lcigi"
            "aW5wdXQiLCAoKSA9PiB7IHNlbCA9IDA7IG9wZW4oKTsgfSk7CiAgaW5wdXQuYWRkRXZlbnRMaXN0"
            "ZW5lcigiYmx1ciIsIChlKSA9PiB7IGlmICghbGlzdC5jb250YWlucyhlLnJlbGF0ZWRUYXJnZXQp"
            "KSBjbG9zZSgpOyB9KTsKCiAgY29uc3QgYXBpID0gewogICAgc2V0T3B0aW9ucyhsaXN0SW4pIHsK"
            "ICAgICAgb3B0aW9ucyA9IEFycmF5LmlzQXJyYXkobGlzdEluKSA/IGxpc3RJbi5zbGljZSgpIDog"
            "W107CiAgICAgIGlmIChpc09wZW4oKSkgb3BlbigpOwogICAgfSwKICAgIGNsb3NlLAogIH07CiAg"
            "YXBpLnNldE9wdGlvbnMoby5vcHRpb25zKTsKICByZXR1cm4gYXBpOwp9OwoKLy8gQW5pbWF0ZWQg"
            "bnVtYmVycyAoTnVtYmVyRmxvdy1zdHlsZSk6IExhZGFHbGFzcy5udW1iZXIoZWwsIHZhbHVlLCB7"
            "bG9jYWxlLCBmb3JtYXQsIGRlbHRhfSkgc2hvd3MKLy8gSW50bC5OdW1iZXJGb3JtYXQobG9jYWxl"
            "LCBmb3JtYXQpLmZvcm1hdCh2YWx1ZSkgd2l0aCBvbmUgcm9sbGluZyBjb2x1bW4gcGVyIEFTQ0lJ"
            "IGRpZ2l0OyBvdGhlcgovLyBjaGFyYWN0ZXJzIChzZXBhcmF0b3JzLCBzaWducywgdW5pdHMpIGFy"
            "ZSBzdGF0aWMuIGVsIGdldHMgdGhlIGZvcm1hdHRlZCB2YWx1ZSBhcyBpdHMgYXJpYS1sYWJlbAov"
            "LyAoYW5kIHJvbGU9ImltZyIgb24gYSBzcGFuIG9yIGRpdiB3aXRob3V0IGEgcm9sZSwgc28gdGhl"
            "IGxhYmVsIGlzIHJlYWQpOyBldmVyeXRoaW5nIGluc2lkZSBpcyBhcmlhLWhpZGRlbi4KLy8gQ29s"
            "dW1ucyBhcmUgbWF0Y2hlZCBmcm9tIHRoZSByaWdodCwgc28gYSBvbmVzIGNvbHVtbiBzdGF5cyB0"
            "aGUgb25lcyBjb2x1bW4gYW5kIHJvbGxzIHdoZW4gdGhlCi8vIHZhbHVlIGNoYW5nZXMuIEVsZW1l"
            "bnRzIHdpdGggW2RhdGEtbGctbnVtYmVyPSI8dmFsdWU+Il0gYXJlIGRyYXduIGJ5IGF1dG8taW5p"
            "dCBhbmQgcmVkcmF3biB3aGVuCi8vIHRoZSBhdHRyaWJ1dGUgY2hhbmdlcy4gVW5kZXIgcmVkdWNl"
            "ZCBtb3Rpb24gdGhlIGNoYW5nZSBpcyBpbnN0YW50IChDU1MgZHJvcHMgdGhlIHRyYW5zaXRpb24p"
            "Lgpjb25zdCBudW1iZXJTdGF0ZSA9IG5ldyBXZWFrTWFwKCk7ICAgLy8gZWwgLT4geyB2YWx1ZSB9"
            "CgpmdW5jdGlvbiBkaWdpdENvbHVtbigpIHsKICBjb25zdCBjb2wgPSBMRy51dGlsLmVsKCJzcGFu"
            "IiwgeyBjbGFzczogImxnLWRpZ2l0LWNvbCIgfSk7CiAgZm9yIChsZXQgaSA9IDA7IGkgPD0gOTsg"
            "aSsrKSBjb2wuYXBwZW5kKExHLnV0aWwuZWwoInNwYW4iLCB7IHRleHQ6IGkgfSkpOwogIHJldHVy"
            "biBMRy51dGlsLmVsKCJzcGFuIiwgeyBjbGFzczogImxnLWRpZ2l0IiwgYXR0cnM6IHsgImFyaWEt"
            "aGlkZGVuIjogInRydWUiIH0gfSwgW2NvbF0pOwp9CgpMRy5udW1iZXIgPSAoZWwsIHZhbHVlLCBv"
            "cHRzKSA9PiB7CiAgY29uc3QgbyA9IG9wdHMgfHwge307CiAgY29uc3QgZm10ID0gT2JqZWN0LmFz"
            "c2lnbih7fSwgby5mb3JtYXQgfHwge30pOwogIGNvbnN0IG5mID0gbmV3IEludGwuTnVtYmVyRm9y"
            "bWF0KG8ubG9jYWxlIHx8ICJlbi1VUyIsIGZtdCk7CiAgY29uc3QgdGV4dCA9IG5mLmZvcm1hdCh2"
            "YWx1ZSk7CiAgY29uc3Qgc3RhdGUgPSBudW1iZXJTdGF0ZS5nZXQoZWwpOwogIGlmICghc3RhdGUp"
            "IGVsLnJlcGxhY2VDaGlsZHJlbigpOyAgICAgICAgICAgICAgICAgICAgICAgLy8gZHJvcCBmYWxs"
            "YmFjayB0ZXh0IHdyaXR0ZW4gaW4gdGhlIEhUTUwKICBlbC5jbGFzc0xpc3QuYWRkKCJsZy1udW1i"
            "ZXIiKTsKICBlbC5zZXRBdHRyaWJ1dGUoImFyaWEtbGFiZWwiLCB0ZXh0KTsKICAvLyBPbmx5IGEg"
            "Z2VuZXJpYyBzcGFuL2RpdiBuZWVkcyBhIHJvbGUgZm9yIGl0cyBsYWJlbCB0byBiZSByZWFkOyBh"
            "IGNlbGwsIGhlYWRpbmcsIGxpbmsgb3Igb3V0cHV0CiAgLy8ga2VlcHMgaXRzIG93biAoaW1wbGlj"
            "aXQpIHJvbGUuCiAgaWYgKCFlbC5oYXNBdHRyaWJ1dGUoInJvbGUiKSAmJiAoZWwubG9jYWxOYW1l"
            "ID09PSAic3BhbiIgfHwgZWwubG9jYWxOYW1lID09PSAiZGl2IikpIGVsLnNldEF0dHJpYnV0ZSgi"
            "cm9sZSIsICJpbWciKTsKCiAgLy8gUGFpciBuZXcgY2hhcmFjdGVycyB3aXRoIHRoZSBjdXJyZW50"
            "IGNoaWxkcmVuIGZyb20gdGhlIHJpZ2h0OyByZXVzZSBhIGNoaWxkIG9mIHRoZSBzYW1lIGtpbmQu"
            "CiAgY29uc3QgY2hhcnMgPSBBcnJheS5mcm9tKHRleHQpOwogIGNvbnN0IG9sZCA9IEFycmF5LmZy"
            "b20oZWwuY2hpbGRyZW4pOwogIGNvbnN0IG5leHQgPSBuZXcgQXJyYXkoY2hhcnMubGVuZ3RoKTsK"
            "ICBsZXQgaiA9IG9sZC5sZW5ndGggLSAxOwogIGZvciAobGV0IGkgPSBjaGFycy5sZW5ndGggLSAx"
            "OyBpID49IDA7IGktLSwgai0tKSB7CiAgICBjb25zdCBpc0RpZ2l0ID0gL15bMC05XSQvLnRlc3Qo"
            "Y2hhcnNbaV0pOwogICAgY29uc3QgY2FuZCA9IGogPj0gMCA/IG9sZFtqXSA6IG51bGw7CiAgICBp"
            "ZiAoY2FuZCAmJiBjYW5kLmNsYXNzTGlzdC5jb250YWlucyhpc0RpZ2l0ID8gImxnLWRpZ2l0IiA6"
            "ICJsZy1udW1iZXItc3ltIikpIG5leHRbaV0gPSBjYW5kOwogIH0KICAvLyBSZW1vdmUgd2hhdCBp"
            "c24ndCByZXVzZWQsIHRoZW4gaW5zZXJ0IG5ldyBub2RlcyBhcm91bmQgdGhlIGtlcHQgb25lcyB3"
            "aXRob3V0IG1vdmluZyB0aGVtCiAgLy8gKGEgbW92ZWQgbm9kZSBsb3NlcyBpdHMgcnVubmluZyB0"
            "cmFuc2l0aW9uKS4KICBmb3IgKGNvbnN0IGMgb2Ygb2xkKSBpZiAoIW5leHQuaW5jbHVkZXMoYykp"
            "IGMucmVtb3ZlKCk7CiAgY29uc3QgZnJlc2ggPSBbXTsKICBmb3IgKGxldCBpID0gMDsgaSA8IGNo"
            "YXJzLmxlbmd0aDsgaSsrKSB7CiAgICBsZXQgbm9kZSA9IG5leHRbaV07CiAgICBpZiAoIW5vZGUp"
            "IHsKICAgICAgbm9kZSA9IC9eWzAtOV0kLy50ZXN0KGNoYXJzW2ldKSA/IGRpZ2l0Q29sdW1uKCkg"
            "OiBMRy51dGlsLmVsKCJzcGFuIiwgeyBjbGFzczogImxnLW51bWJlci1zeW0iLCBhdHRyczogeyAi"
            "YXJpYS1oaWRkZW4iOiAidHJ1ZSIgfSB9KTsKICAgICAgaWYgKG5vZGUuY2xhc3NMaXN0LmNvbnRh"
            "aW5zKCJsZy1kaWdpdCIpKSB7IG5vZGUuc3R5bGUuc2V0UHJvcGVydHkoIi0tbGctZCIsICIwIik7"
            "IGZyZXNoLnB1c2gobm9kZSk7IH0KICAgICAgZWwuaW5zZXJ0QmVmb3JlKG5vZGUsIGVsLmNoaWxk"
            "cmVuW2ldIHx8IG51bGwpOwogICAgfQogIH0KICAvLyBOZXcgY29sdW1ucyBzdGFydCBhdCAwIGFu"
            "ZCByb2xsIHRvIHRoZWlyIGRpZ2l0OiBsZXQgdGhlIGJyb3dzZXIgc2VlIHRoZSAwIGZpcnN0Lgog"
            "IGlmIChmcmVzaC5sZW5ndGggJiYgZWwuaXNDb25uZWN0ZWQgJiYgIUxHLnV0aWwucmVkdWNlZE1v"
            "dGlvbigpKSBlbC5nZXRCb3VuZGluZ0NsaWVudFJlY3QoKTsKICBjaGFycy5mb3JFYWNoKChjaCwg"
            "aSkgPT4gewogICAgY29uc3Qgbm9kZSA9IGVsLmNoaWxkcmVuW2ldOwogICAgaWYgKG5vZGUuY2xh"
            "c3NMaXN0LmNvbnRhaW5zKCJsZy1kaWdpdCIpKSBub2RlLnN0eWxlLnNldFByb3BlcnR5KCItLWxn"
            "LWQiLCBjaCk7CiAgICBlbHNlIG5vZGUudGV4dENvbnRlbnQgPSBjaCA9PT0gIi0iID8gIuKIkiIg"
            "OiBjaDsgICAvLyBhIHJlYWwgbWludXMgc2lnbgogIH0pOwoKICBpZiAoby5kZWx0YSAmJiBzdGF0"
            "ZSAmJiBOdW1iZXIuaXNGaW5pdGUoc3RhdGUudmFsdWUpICYmIE51bWJlci5pc0Zpbml0ZSh2YWx1"
            "ZSkpIHsKICAgIGNvbnN0IGRpZmYgPSB2YWx1ZSAtIHN0YXRlLnZhbHVlOwogICAgbGV0IGJhZGdl"
            "ID0gZWwubmV4dEVsZW1lbnRTaWJsaW5nOwogICAgaWYgKCFiYWRnZSB8fCAhYmFkZ2UuY2xhc3NM"
            "aXN0LmNvbnRhaW5zKCJsZy1kZWx0YSIpKSB7CiAgICAgIGJhZGdlID0gTEcudXRpbC5lbCgic3Bh"
            "biIsIHsgY2xhc3M6ICJsZy1kZWx0YSIgfSk7CiAgICAgIGVsLmFmdGVyKGJhZGdlKTsKICAgIH0K"
            "ICAgIGNvbnN0IGFicyA9IG5ldyBJbnRsLk51bWJlckZvcm1hdChvLmxvY2FsZSB8fCAiZW4tVVMi"
            "LCBPYmplY3QuYXNzaWduKHt9LCBmbXQsIHsgc2lnbkRpc3BsYXk6ICJhdXRvIiB9KSkuZm9ybWF0"
            "KE1hdGguYWJzKGRpZmYpKTsKICAgIGJhZGdlLnRleHRDb250ZW50ID0gZGlmZiA+IDAgPyBgKyR7"
            "YWJzfWAgOiBkaWZmIDwgMCA/IGDiiJIke2Fic31gIDogYWJzOwogICAgYmFkZ2UuY2xhc3NMaXN0"
            "LnRvZ2dsZSgibGctZGVsdGEtdXAiLCBkaWZmID4gMCk7CiAgICBiYWRnZS5jbGFzc0xpc3QudG9n"
            "Z2xlKCJsZy1kZWx0YS1kb3duIiwgZGlmZiA8IDApOwogIH0KICBudW1iZXJTdGF0ZS5zZXQoZWws"
            "IHsgdmFsdWUgfSk7Cn07CgpmdW5jdGlvbiBpbml0TnVtYmVyKGVsKSB7CiAgY29uc3QgcmF3ID0g"
            "KGVsLmdldEF0dHJpYnV0ZSgiZGF0YS1sZy1udW1iZXIiKSB8fCAiIikudHJpbSgpOwogIGNvbnN0"
            "IHYgPSByYXcgPT09ICIiID8gTmFOIDogTnVtYmVyKHJhdyk7CiAgaWYgKCFOdW1iZXIuaXNGaW5p"
            "dGUodikpIHJldHVybjsKICBjb25zdCBzID0gbnVtYmVyU3RhdGUuZ2V0KGVsKTsKICBpZiAocyAm"
            "JiBzLnZhbHVlID09PSB2KSByZXR1cm47CiAgTEcubnVtYmVyKGVsLCB2KTsKfQoKTEcuX2luaXQu"
            "cHVzaCgoKSA9PiB7CiAgZm9yIChjb25zdCBlbCBvZiBkb2N1bWVudC5xdWVyeVNlbGVjdG9yQWxs"
            "KCJbZGF0YS1sZy1udW1iZXJdIikpIGluaXROdW1iZXIoZWwpOwogIGlmICh0eXBlb2YgTXV0YXRp"
            "b25PYnNlcnZlciAhPT0gImZ1bmN0aW9uIikgcmV0dXJuOwogIG5ldyBNdXRhdGlvbk9ic2VydmVy"
            "KChyZWNvcmRzKSA9PiB7CiAgICBmb3IgKGNvbnN0IHJlYyBvZiByZWNvcmRzKSB7CiAgICAgIGlm"
            "IChyZWMudHlwZSA9PT0gImF0dHJpYnV0ZXMiKSB7IGluaXROdW1iZXIocmVjLnRhcmdldCk7IGNv"
            "bnRpbnVlOyB9CiAgICAgIGZvciAoY29uc3QgbiBvZiByZWMuYWRkZWROb2RlcykgewogICAgICAg"
            "IGlmIChuLm5vZGVUeXBlICE9PSAxKSBjb250aW51ZTsKICAgICAgICBpZiAobi5oYXNBdHRyaWJ1"
            "dGUoImRhdGEtbGctbnVtYmVyIikpIGluaXROdW1iZXIobik7CiAgICAgICAgZm9yIChjb25zdCBk"
            "IG9mIG4ucXVlcnlTZWxlY3RvckFsbCgiW2RhdGEtbGctbnVtYmVyXSIpKSBpbml0TnVtYmVyKGQp"
            "OwogICAgICB9CiAgICB9CiAgfSkub2JzZXJ2ZShkb2N1bWVudC5kb2N1bWVudEVsZW1lbnQsIHsg"
            "Y2hpbGRMaXN0OiB0cnVlLCBzdWJ0cmVlOiB0cnVlLCBhdHRyaWJ1dGVzOiB0cnVlLCBhdHRyaWJ1"
            "dGVGaWx0ZXI6IFsiZGF0YS1sZy1udW1iZXIiXSB9KTsKfSk7CgovLyBDaGFydCBjb3JlIChMYWRh"
            "R2xhc3MuY2hhcnQpOiBwdXJlIGhlbHBlcnMgdGhlIGNoYXJ0cyBidWlsZCBvbiwgcGx1cyBjb2xv"
            "cnMoKSwgd2hpY2ggcmVhZHMgdGhlCi8vIHNlcmllcyBjb2xvdXJzIGZyb20gY29tcHV0ZWQgQ1NT"
            "LiBOb3RoaW5nIGhlcmUgZXZlciByZXR1cm5zIE5hTjsgbm9uLWZpbml0ZSBpbnB1dCBnaXZlcyBh"
            "biBlbXB0eQovLyByZXN1bHQgaW5zdGVhZC4KY29uc3QgZmluID0gTnVtYmVyLmlzRmluaXRlOwpj"
            "b25zdCByb3VuZDIgPSAoeCkgPT4geyBjb25zdCByID0gTWF0aC5yb3VuZCh4ICogMTAwKSAvIDEw"
            "MDsgcmV0dXJuIE9iamVjdC5pcyhyLCAtMCkgPyAwIDogcjsgfTsKLy8gYXJyTWluKGEpIC8gYXJy"
            "TWF4KGEpOiBNYXRoLm1pbiAvIE1hdGgubWF4IG92ZXIgYW4gYXJyYXkgaW4gYSBsb29wIChhIHNw"
            "cmVhZCB0aHJvd3MgcGFzdCB+MTI1awovLyBpdGVtcykuIEVtcHR5IGdpdmVzIEluZmluaXR5IC8g"
            "LUluZmluaXR5LCBhcyBNYXRoLm1pbigpIC8gTWF0aC5tYXgoKSBkby4KY29uc3QgYXJyTWluID0g"
            "KGEpID0+IHsgbGV0IG0gPSBJbmZpbml0eTsgZm9yIChjb25zdCB2IG9mIGEpIGlmICh2IDwgbSB8"
            "fCBOdW1iZXIuaXNOYU4odikpIG0gPSB2OyByZXR1cm4gbTsgfTsKY29uc3QgYXJyTWF4ID0gKGEp"
            "ID0+IHsgbGV0IG0gPSAtSW5maW5pdHk7IGZvciAoY29uc3QgdiBvZiBhKSBpZiAodiA+IG0gfHwg"
            "TnVtYmVyLmlzTmFOKHYpKSBtID0gdjsgcmV0dXJuIG07IH07CgpMRy5jaGFydCA9IHsKICAvLyBu"
            "aWNlVGlja3MobWluLCBtYXgsIGNvdW50ID0gNSk6IHRpY2tzIGF0IDEsIDIgb3IgNSDDlyAxMOKB"
            "vyBzdGVwcyBjb3ZlcmluZyBbbWluLCBtYXhdOyBhIGZsYXQKICAvLyByYW5nZSB3aWRlbnMgdG8g"
            "W21pbiDiiJIgMSwgbWF4ICsgMV0uIGNvdW50IGlzIGNhcHBlZCBhdCAxMDAuIE5vbi1maW5pdGUg"
            "aW5wdXQsIG9yIGEgc3BhbiB0b28gd2lkZQogIC8vIGZvciBhIGRvdWJsZSwgZ2l2ZXMgW107IGEg"
            "dGljayB0aGF0IHdvdWxkIG92ZXJmbG93IGlzIGRyb3BwZWQsIHNvIG5vdGhpbmcgaXMgZXZlciBO"
            "YU4uCiAgbmljZVRpY2tzKG1pbiwgbWF4LCBjb3VudCkgewogICAgaWYgKCFmaW4obWluKSB8fCAh"
            "ZmluKG1heCkpIHJldHVybiBbXTsKICAgIGxldCBsbyA9IE1hdGgubWluKG1pbiwgbWF4KSwgaGkg"
            "PSBNYXRoLm1heChtaW4sIG1heCk7CiAgICBpZiAobG8gPT09IGhpKSB7IGxvIC09IDE7IGhpICs9"
            "IDE7IH0KICAgIGNvbnN0IG4gPSBmaW4oY291bnQpICYmIGNvdW50ID49IDEgPyBNYXRoLm1pbigx"
            "MDAsIE1hdGgucm91bmQoY291bnQpKSA6IDU7CiAgICBjb25zdCByYXcgPSAoaGkgLSBsbykgLyBu"
            "OwogICAgaWYgKCFmaW4ocmF3KSB8fCByYXcgPD0gMCkgcmV0dXJuIFtdOwogICAgY29uc3QgbWFn"
            "ID0gTWF0aC5wb3coMTAsIE1hdGguZmxvb3IoTWF0aC5sb2cxMChyYXcpKSk7CiAgICBjb25zdCBu"
            "b3JtID0gcmF3IC8gbWFnOwogICAgY29uc3Qgc3RlcCA9IChub3JtIDw9IDEgKyAxZS05ID8gMSA6"
            "IG5vcm0gPD0gMiArIDFlLTkgPyAyIDogbm9ybSA8PSA1ICsgMWUtOSA/IDUgOiAxMCkgKiBtYWc7"
            "CiAgICBpZiAoIWZpbihzdGVwKSB8fCBzdGVwIDw9IDApIHJldHVybiBbXTsKICAgIGNvbnN0IHN0"
            "YXJ0ID0gTWF0aC5mbG9vcihsbyAvIHN0ZXAgKyAxZS05KSwgZW5kID0gTWF0aC5jZWlsKGhpIC8g"
            "c3RlcCAtIDFlLTkpOwogICAgY29uc3Qgb3V0ID0gW107CiAgICBmb3IgKGxldCBpID0gc3RhcnQ7"
            "IGkgPD0gZW5kOyBpKyspIHsKICAgICAgY29uc3QgdiA9IE51bWJlcigoaSAqIHN0ZXApLnRvUHJl"
            "Y2lzaW9uKDEyKSk7ICAgLy8gMTIgc2lnbmlmaWNhbnQgZGlnaXRzOiBubyAwLjYwMDAwMDAwMDAw"
            "MDAwMDEKICAgICAgaWYgKGZpbih2KSkgb3V0LnB1c2goT2JqZWN0LmlzKHYsIC0wKSA/IDAgOiB2"
            "KTsKICAgIH0KICAgIHJldHVybiBvdXQ7CiAgfSwKCiAgLy8gc2NhbGUoW2QwLCBkMV0sIFtyMCwg"
            "cjFdKTogbGluZWFyIG1hcDsgYSB6ZXJvLXdpZHRoIGRvbWFpbiBtYXBzIGV2ZXJ5dGhpbmcgdG8g"
            "dGhlIG1pZHBvaW50LgogIHNjYWxlKGRvbWFpbiwgcmFuZ2UpIHsKICAgIGNvbnN0IFtkMCwgZDFd"
            "ID0gZG9tYWluLCBbcjAsIHIxXSA9IHJhbmdlOwogICAgaWYgKCEoZmluKGQwKSAmJiBmaW4oZDEp"
            "KSB8fCBkMCA9PT0gZDEpIHJldHVybiAoKSA9PiAocjAgKyByMSkgLyAyOwogICAgcmV0dXJuICh2"
            "KSA9PiByMCArICgodiAtIGQwKSAvIChkMSAtIGQwKSkgKiAocjEgLSByMCk7CiAgfSwKCiAgLy8g"
            "bGluZVBhdGgoW1t4LCB5XeKApl0pOiAiTSB4LHkgTCB4LHkg4oCmIiAoMiBkZWNpbWFscyksICIi"
            "IGZvciBubyBwb2ludHM7IG5vbi1maW5pdGUgcG9pbnRzIGFyZSBza2lwcGVkLgogIGxpbmVQYXRo"
            "KHBvaW50cykgewogICAgcmV0dXJuIChwb2ludHMgfHwgW10pLmZpbHRlcigocCkgPT4gcCAmJiBm"
            "aW4ocFswXSkgJiYgZmluKHBbMV0pKQogICAgICAubWFwKChwLCBpKSA9PiBgJHtpID8gIkwiIDog"
            "Ik0ifSR7cm91bmQyKHBbMF0pfSwke3JvdW5kMihwWzFdKX1gKS5qb2luKCIiKTsKICB9LAoKICAv"
            "LyBhcmNQYXRoKGN4LCBjeSwgciwgaW5uZXIsIGEwLCBhMSk6IGFuIGFubnVsYXIgc2VjdG9yIChh"
            "IHBpZSBzbGljZSB3aGVuIGlubmVyIGlzIDApLiBBbmdsZXMgaW4KICAvLyByYWRpYW5zLCAwIGF0"
            "IHR3ZWx2ZSBvJ2Nsb2NrLCBjbG9ja3dpc2UuIEFuIGVtcHR5IHNwYW4gZ2l2ZXMgIiI7IGEgZnVs"
            "bCB0dXJuIGRyYXdzIGEgcmluZy4KICBhcmNQYXRoKGN4LCBjeSwgciwgaW5uZXIsIGEwLCBhMSkg"
            "ewogICAgaWYgKCFbY3gsIGN5LCByLCBpbm5lciwgYTAsIGExXS5ldmVyeShmaW4pKSByZXR1cm4g"
            "IiI7CiAgICBjb25zdCBSID0gTWF0aC5tYXgoMCwgciksIHJpID0gTWF0aC5taW4oTWF0aC5tYXgo"
            "MCwgaW5uZXIpLCBSKTsKICAgIGNvbnN0IGZyb20gPSBNYXRoLm1pbihhMCwgYTEpLCBzcGFuID0g"
            "TWF0aC5hYnMoYTEgLSBhMCk7CiAgICBpZiAoc3BhbiA8PSAwIHx8IFIgPD0gMCkgcmV0dXJuICIi"
            "OwogICAgY29uc3QgcHQgPSAoYSwgcmFkKSA9PiBgJHtyb3VuZDIoY3ggKyByYWQgKiBNYXRoLnNp"
            "bihhKSl9LCR7cm91bmQyKGN5IC0gcmFkICogTWF0aC5jb3MoYSkpfWA7CiAgICBpZiAoc3BhbiA+"
            "PSAyICogTWF0aC5QSSAtIDFlLTkpIHsKICAgICAgLy8gVHdvIGhhbGYgYXJjcyBlYWNoIHdheTsg"
            "dGhlIGlubmVyIGNpcmNsZSBydW5zIHRoZSBvdGhlciB3YXksIHNvIGl0IGlzIGEgaG9sZSAobm9u"
            "emVybyBmaWxsKS4KICAgICAgY29uc3QgcmluZyA9IChyYWQsIHN3ZWVwKSA9PiBgTSR7cHQoMCwg"
            "cmFkKX1BJHtyb3VuZDIocmFkKX0sJHtyb3VuZDIocmFkKX0gMCAwICR7c3dlZXB9ICR7cHQoTWF0"
            "aC5QSSwgcmFkKX1gICsKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBgQSR7cm91"
            "bmQyKHJhZCl9LCR7cm91bmQyKHJhZCl9IDAgMCAke3N3ZWVwfSAke3B0KDAsIHJhZCl9WmA7CiAg"
            "ICAgIHJldHVybiByaW5nKFIsIDEpICsgKHJpID4gMCA/IHJpbmcocmksIDApIDogIiIpOwogICAg"
            "fQogICAgY29uc3QgdG8gPSBmcm9tICsgc3BhbiwgbGFyZ2UgPSBzcGFuID4gTWF0aC5QSSA/IDEg"
            "OiAwOwogICAgbGV0IGQgPSBgTSR7cHQoZnJvbSwgUil9QSR7cm91bmQyKFIpfSwke3JvdW5kMihS"
            "KX0gMCAke2xhcmdlfSAxICR7cHQodG8sIFIpfWA7CiAgICBkICs9IHJpID4gMCA/IGBMJHtwdCh0"
            "bywgcmkpfUEke3JvdW5kMihyaSl9LCR7cm91bmQyKHJpKX0gMCAke2xhcmdlfSAwICR7cHQoZnJv"
            "bSwgcmkpfVpgIDogYEwke3JvdW5kMihjeCl9LCR7cm91bmQyKGN5KX1aYDsKICAgIHJldHVybiBk"
            "OwogIH0sCgogIC8vIGNvbG9ycyhlbCk6IHNlcmllcyBjb2xvdXJzIGZvciBlbDogaXRzIGNvbXB1"
            "dGVkIC0tbGctYWNjZW50IGFuZCAtLWxnLWFjY2VudC0yLCB0aGVuIHRoZSBvdGhlcgogIC8vIGFj"
            "Y2VudCBwcmVzZXRzICh0b2tlbnMuanNvbiBvcmRlcikgaW4gdGhlIGFjdGl2ZSB0aGVtZSdzIHZh"
            "cmlhbnQsIHNraXBwaW5nIHRob3NlIHR3by4KICBjb2xvcnMoZWwpIHsKICAgIGNvbnN0IGNzID0g"
            "Z2V0Q29tcHV0ZWRTdHlsZShlbCk7CiAgICBjb25zdCBnZXQgPSAobikgPT4gY3MuZ2V0UHJvcGVy"
            "dHlWYWx1ZShuKS50cmltKCk7CiAgICBjb25zdCBhY2NlbnQgPSBnZXQoIi0tbGctYWNjZW50Iiks"
            "IGFjY2VudDIgPSBnZXQoIi0tbGctYWNjZW50LTIiKTsKICAgIGNvbnN0IGxpZ2h0ID0gZ2V0KCIt"
            "LWxnLXRleHQiKS50b1VwcGVyQ2FzZSgpICE9PSBnZXQoIi0tbGctdGV4dC1kIikudG9VcHBlckNh"
            "c2UoKTsKICAgIGNvbnN0IHRha2VuID0gW2FjY2VudC50b1VwcGVyQ2FzZSgpLCBhY2NlbnQyLnRv"
            "VXBwZXJDYXNlKCldOwogICAgY29uc3Qgb3V0ID0gW2FjY2VudCwgYWNjZW50Ml07CiAgICBmb3Ig"
            "KGNvbnN0IGEgb2YgKExHLnRva2VucyAmJiBMRy50b2tlbnMuYWNjZW50cykgfHwgW10pIHsKICAg"
            "ICAgY29uc3QgYyA9IGxpZ2h0ID8gYS5sIDogYS5kOwogICAgICBpZiAoIXRha2VuLmluY2x1ZGVz"
            "KGMudG9VcHBlckNhc2UoKSkpIG91dC5wdXNoKGMpOwogICAgfQogICAgcmV0dXJuIG91dDsKICB9"
            "LAp9OwoKLy8gU3BhcmtsaW5lczogTGFkYUdsYXNzLmNoYXJ0LnNwYXJrbGluZShlbCwgdmFsdWVz"
            "LCB7YXJlYSA9IHRydWV9KSBkcmF3cyBhIHNtYWxsIFNWRyBsaW5lIChhbmQgYQovLyBzb2Z0IGFy"
            "ZWEgdW5kZXIgaXQpIGluIC0tbGctYWNjZW50LCB3aXRoIG5vIGF4ZXMuIE5vbi1maW5pdGUgdmFs"
            "dWVzIGFyZSBza2lwcGVkOyBmZXdlciB0aGFuIDIKLy8gZmluaXRlIHZhbHVlcyBkcmF3IG5vdGhp"
            "bmcgYW5kIHNldCBkYXRhLWxnLWVtcHR5LiBUaGUgU1ZHIGlzIGFyaWEtaGlkZGVuOiB0aGUgbnVt"
            "YmVyIGJlc2lkZSBpdAovLyBjYXJyaWVzIHRoZSBtZWFuaW5nLCBzbyBsYWJlbCBlbCB5b3Vyc2Vs"
            "ZiBpZiB0aGUgdHJlbmQgbWF0dGVycyBvbiBpdHMgb3duLgpMRy5jaGFydC5zcGFya2xpbmUgPSAo"
            "ZWwsIHZhbHVlcywgb3B0cykgPT4gewogIGNvbnN0IG8gPSBvcHRzIHx8IHt9OwogIGNvbnN0IFcg"
            "PSAxMDAsIEggPSAzMiwgUEFEID0gMjsKICBlbC5jbGFzc0xpc3QuYWRkKCJsZy1zcGFya2xpbmUi"
            "KTsKICBjb25zdCBwdHMgPSBbXTsKICAodmFsdWVzIHx8IFtdKS5mb3JFYWNoKCh2LCBpKSA9PiB7"
            "IGlmICh0eXBlb2YgdiA9PT0gIm51bWJlciIgJiYgTnVtYmVyLmlzRmluaXRlKHYpKSBwdHMucHVz"
            "aChbaSwgdl0pOyB9KTsKICBpZiAocHRzLmxlbmd0aCA8IDIpIHsKICAgIGVsLnJlcGxhY2VDaGls"
            "ZHJlbigpOwogICAgZWwuc2V0QXR0cmlidXRlKCJkYXRhLWxnLWVtcHR5IiwgIiIpOwogICAgcmV0"
            "dXJuOwogIH0KICBlbC5yZW1vdmVBdHRyaWJ1dGUoImRhdGEtbGctZW1wdHkiKTsKICBjb25zdCB5"
            "cyA9IHB0cy5tYXAoKHApID0+IHBbMV0pOwogIGNvbnN0IHggPSBMRy5jaGFydC5zY2FsZShbcHRz"
            "WzBdWzBdLCBwdHNbcHRzLmxlbmd0aCAtIDFdWzBdXSwgWzAsIFddKTsKICBjb25zdCB5ID0gTEcu"
            "Y2hhcnQuc2NhbGUoW2Fyck1pbih5cyksIGFyck1heCh5cyldLCBbSCAtIFBBRCwgUEFEXSk7CiAg"
            "Y29uc3QgeHkgPSBwdHMubWFwKChwKSA9PiBbeChwWzBdKSwgeShwWzFdKV0pOwogIGNvbnN0IGxp"
            "bmUgPSBMRy5jaGFydC5saW5lUGF0aCh4eSk7CiAgY29uc3Qga2lkcyA9IFtdOwogIGlmIChvLmFy"
            "ZWEgIT09IGZhbHNlKSB7CiAgICBraWRzLnB1c2goTEcudXRpbC5zdmcoInBhdGgiLCB7IGNsYXNz"
            "OiAibGctc3BhcmtsaW5lLWFyZWEiLCBkOiBgJHtsaW5lfUwke1d9LCR7SH1MMCwke0h9WmAgfSkp"
            "OwogIH0KICBraWRzLnB1c2goTEcudXRpbC5zdmcoInBhdGgiLCB7IGNsYXNzOiAibGctc3Bhcmts"
            "aW5lLWxpbmUiLCBkOiBsaW5lLCAidmVjdG9yLWVmZmVjdCI6ICJub24tc2NhbGluZy1zdHJva2Ui"
            "IH0pKTsKICBlbC5yZXBsYWNlQ2hpbGRyZW4oTEcudXRpbC5zdmcoInN2ZyIsIHsgdmlld0JveDog"
            "YDAgMCAke1d9ICR7SH1gLCBwcmVzZXJ2ZUFzcGVjdFJhdGlvOiAibm9uZSIsICJhcmlhLWhpZGRl"
            "biI6ICJ0cnVlIiwgZm9jdXNhYmxlOiAiZmFsc2UiIH0sIGtpZHMpKTsKfTsKCi8vIENoYXJ0cyAo"
            "TGFkYUdsYXNzLmNoYXJ0LmxpbmUgLyBiYXIgLyBkb251dCAvIG1ldGVyKTogaGFuZC1tYWRlIFNW"
            "RyBvbiB0aGUgY2hhcnQgY29yZS4KLy8gICBsaW5lKGVsLCB7bGFiZWwsIHNlcmllczogW3tuYW1l"
            "LCBwb2ludHM6IFtbeCwgeV3igKZdfV0sIGFyZWEgPSBmYWxzZSwgeDoge3R5cGU6ICJsaW5lYXIi"
            "fCJ0aW1lIiwgZm9ybWF0fSwgeToge2Zvcm1hdCwgbWluLCBtYXh9fSkKLy8gICAgIHkubWluIC8g"
            "eS5tYXg6IHRoZSB2YWx1ZSBheGlzIGNvdmVycyBhdCBsZWFzdCB0aGF0IHJhbmdlICgw4oCTMTAw"
            "IGZvciBhIHBlcmNlbnRhZ2UpIGFuZCB3aWRlbnMgZm9yIGRhdGEgb3V0c2lkZSBpdAovLyAgIGJh"
            "cihlbCwge2xhYmVsLCBjYXRlZ29yaWVzOiBbc3RyaW5nXSwgc2VyaWVzOiBbe25hbWUsIHZhbHVl"
            "czogW251bWJlcl19XSwgc3RhY2tlZCA9IGZhbHNlLCBob3Jpem9udGFsID0gZmFsc2V9KQovLyAg"
            "IGRvbnV0KGVsLCB7bGFiZWwsIHBhcnRzOiBbe2xhYmVsLCB2YWx1ZX1dLCBjZW50ZXJ9KQovLyAg"
            "IG1ldGVyKGVsLCB7bGFiZWwsIHZhbHVlLCBtYXggPSAxMDB9KQovLyBFYWNoIHJldHVybnMge3Vw"
            "ZGF0ZShkYXRhKSwgZGVzdHJveSgpfTsgdXBkYXRlKCkgbWVyZ2VzIGRhdGEgaW50byB0aGUgb3B0"
            "aW9ucyBhbmQgcmVkcmF3cyBpbnRvIHRoZQovLyBzYW1lIHJvb3QgPHN2ZyBjbGFzcz0ibGctY2hh"
            "cnQtc3ZnIj4uIGVsIGdldHMgLmxnLWNoYXJ0LCByb2xlPSJpbWciIGFuZCBhbiBhcmlhLWxhYmVs"
            "IHRoYXQKLy8gc3VtbWFyaXNlcyB0aGUgZGF0YSAoIkZpbmRpbmdzIHBlciBob3N0OiBleGFtcGxl"
            "LnNlIDMsIHRlc3QubG9jYWwgMTIiOyBsYWJlbCBpcyB0aGUgcHJlZml4KS4gSXQKLy8gcmVkcmF3"
            "cyB3aGVuIGVsIHJlc2l6ZXMgKFJlc2l6ZU9ic2VydmVyKS4gV2l0aG91dCBhIGZpbml0ZSB2YWx1"
            "ZSBpdCBzaG93cyAubGctY2hhcnQtZW1wdHkgIk5vIGRhdGEiCi8vIGFuZCBzZXRzIGRhdGEtbGct"
            "ZW1wdHkuIEV2ZXJ5IGxhYmVsIGdvZXMgaW4gd2l0aCB0ZXh0Q29udGVudC4gQ29sb3VycyBjb21l"
            "IGZyb20gY2hhcnQuY29sb3JzKGVsKSwKLy8gb25lIHBlciBzZXJpZXMgKHBhcnQpIGluIG9yZGVy"
            "LCBhbmQgbmV2ZXIgY2FycnkgaWRlbnRpdHkgYWxvbmU6IHR3byBvciBtb3JlIHNlcmllcyBnZXQg"
            "YSBsZWdlbmQKLy8gKHJlYWwgdGV4dCksIGxpbmVzIGdldCBkYXNoIHBhdHRlcm5zIChhbmQgZW5k"
            "IGxhYmVscyB3aGVuIHRoZXkgZG9uJ3QgY29sbGlkZSksIGJhciBzZXJpZXMgYWZ0ZXIgdGhlCi8v"
            "IGZpcnN0IGdldCBhIGhhdGNoIG9yIGRvdCBwYXR0ZXJuLCBhbmQgc28gZG8gZG9udXQgcGFydHMs"
            "IHdoaWNoIGFyZSBhbHNvIGxpc3RlZCB3aXRoIHRoZWlyIHZhbHVlcy4gTGluZSwgYmFyIGFuZCBk"
            "b251dAovLyBjaGFydHMgYXJlIGZvY3VzYWJsZTogaG92ZXJpbmcsIG9yIHRoZSBhcnJvdyBrZXlz"
            "IChIb21lLCBFbmQ7IEVzYyBoaWRlcyksIHNob3cgYSB0b29sdGlwCi8vICgubGctdG9vbHRpcC5s"
            "Zy1jaGFydC10aXAsIHBsYWNlZCBieSBMYWRhR2xhc3MucGxhY2UpIHdpdGggdGhlIHggdmFsdWUg"
            "b3IgY2F0ZWdvcnkgYW5kIGV2ZXJ5Ci8vIHNlcmllcycgdmFsdWU7IGEgY3Jvc3NoYWlyIChsaW5l"
            "KSwgYmFuZCAoYmFyKSBvciBzZWdtZW50IGhpZ2hsaWdodCAoZG9udXQpIG1hcmtzIGl0LgovLyBU"
            "aW1lIHggdmFsdWVzIGFyZSBtaWxsaXNlY29uZHMuIE1pc3Npbmcgb3Igbm9uLWZpbml0ZSB2YWx1"
            "ZXMgYXJlIHNraXBwZWQsIG5ldmVyIGRyYXduIGFzIDAuCihmdW5jdGlvbiAoKSB7CiAgY29uc3Qg"
            "eyBlbDogaCwgc3ZnOiBzLCB1aWQgfSA9IExHLnV0aWw7CiAgY29uc3QgQyA9IExHLmNoYXJ0Owog"
            "IGNvbnN0IFIgPSByb3VuZDI7CiAgY29uc3QgQ0ggPSA2LjU7ICAgICAgICAgICAgICAgICAgICAg"
            "ICAgICAgICAgICAgICAvLyBlc3RpbWF0ZWQgcHggcGVyIGNoYXJhY3RlciBvZiAxMSBweCBjaGFy"
            "dCB0ZXh0CiAgY29uc3QgREFTSCA9IFsiIiwgIjYgNCIsICIyIDMiLCAiOCAzIDIgMyJdOyAgICAg"
            "ICAvLyBsaW5lIHNlcmllczogc29saWQsIGRhc2hlZCwgZG90dGVkLCBkYXNoLWRvdAogIGNvbnN0"
            "IGNsYW1wID0gKHYsIGEsIGIpID0+IE1hdGgubWF4KGEsIE1hdGgubWluKGIsIHYpKTsKICBjb25z"
            "dCBzaG9ydCA9ICh0LCBuKSA9PiAodC5sZW5ndGggPiBuID8gYCR7dC5zbGljZSgwLCBNYXRoLm1h"
            "eCgxLCBuIC0gMSkpfeKApmAgOiB0KTsKICBjb25zdCBudW1GbXQgPSAobykgPT4geyB0cnkgeyBy"
            "ZXR1cm4gbmV3IEludGwuTnVtYmVyRm9ybWF0KHVuZGVmaW5lZCwgbyk7IH0gY2F0Y2ggKF8pIHsg"
            "cmV0dXJuIHsgZm9ybWF0OiBTdHJpbmcgfTsgfSB9OwogIGNvbnN0IGZ1bGxOdW0gPSBudW1GbXQo"
            "eyBtYXhpbXVtRnJhY3Rpb25EaWdpdHM6IDIgfSk7CiAgY29uc3QgY29tcGFjdE51bSA9IG51bUZt"
            "dCh7IG5vdGF0aW9uOiAiY29tcGFjdCIsIG1heGltdW1GcmFjdGlvbkRpZ2l0czogMSB9KTsKICBj"
            "b25zdCB1c2VyRm10ID0gKGYsIGRmbHQpID0+ICh0eXBlb2YgZiA9PT0gImZ1bmN0aW9uIiA/ICh2"
            "KSA9PiBTdHJpbmcoZih2KSkgOiBkZmx0KTsKICBjb25zdCBuYW1lT2YgPSAoeCwgaSwgd2hhdCkg"
            "PT4gKHggJiYgeC5uYW1lICE9PSB1bmRlZmluZWQgJiYgeC5uYW1lICE9PSBudWxsID8gU3RyaW5n"
            "KHgubmFtZSkgOiBgJHt3aGF0fSAke2kgKyAxfWApOwogIGNvbnN0IGZpbml0ZSA9ICh2KSA9PiAo"
            "dHlwZW9mIHYgPT09ICJudW1iZXIiICYmIGZpbih2KSA/IHYgOiBudWxsKTsKCiAgLy8gYmFyUGF0"
            "aCh4LCB5LCB3LCBoLCByLCBlbmQpOiBhIGJhciB3aXRoIGl0cyBkYXRhIGVuZCAoInRvcCIsICJi"
            "b3R0b20iLCAibGVmdCIsICJyaWdodCIpIHJvdW5kZWQKICAvLyBieSByIChhdCBtb3N0IGhhbGYg"
            "dGhlIHRoaWNrbmVzcyBhbmQgdGhlIHdob2xlIGxlbmd0aCkgYW5kIHNxdWFyZSBjb3JuZXJzIGF0"
            "IHRoZSBiYXNlbGluZS4KICBDLmJhclBhdGggPSAoeCwgeSwgdywgaGd0LCByLCBlbmQpID0+IHsK"
            "ICAgIGlmICghW3gsIHksIHcsIGhndCwgcl0uZXZlcnkoZmluKSB8fCB3IDw9IDAgfHwgaGd0IDw9"
            "IDApIHJldHVybiAiIjsKICAgIGNvbnN0IHZlcnQgPSBlbmQgPT09ICJ0b3AiIHx8IGVuZCA9PT0g"
            "ImJvdHRvbSI7CiAgICBjb25zdCByciA9IE1hdGgubWF4KDAsIE1hdGgubWluKHIsIHZlcnQgPyB3"
            "IC8gMiA6IGhndCAvIDIsIHZlcnQgPyBoZ3QgOiB3KSk7CiAgICBjb25zdCB4MiA9IHggKyB3LCB5"
            "MiA9IHkgKyBoZ3Q7CiAgICBpZiAoIXJyKSByZXR1cm4gYE0ke1IoeCl9LCR7Uih5KX1IJHtSKHgy"
            "KX1WJHtSKHkyKX1IJHtSKHgpfVpgOwogICAgY29uc3QgYSA9IChweCwgcHkpID0+IGBBJHtSKHJy"
            "KX0sJHtSKHJyKX0gMCAwIDEgJHtSKHB4KX0sJHtSKHB5KX1gOwogICAgaWYgKGVuZCA9PT0gImJv"
            "dHRvbSIpIHJldHVybiBgTSR7Uih4Mil9LCR7Uih5KX1WJHtSKHkyIC0gcnIpfSR7YSh4MiAtIHJy"
            "LCB5Mil9SCR7Uih4ICsgcnIpfSR7YSh4LCB5MiAtIHJyKX1WJHtSKHkpfVpgOwogICAgaWYgKGVu"
            "ZCA9PT0gInJpZ2h0IikgcmV0dXJuIGBNJHtSKHgpfSwke1IoeSl9SCR7Uih4MiAtIHJyKX0ke2Eo"
            "eDIsIHkgKyBycil9ViR7Uih5MiAtIHJyKX0ke2EoeDIgLSByciwgeTIpfUgke1IoeCl9WmA7CiAg"
            "ICBpZiAoZW5kID09PSAibGVmdCIpIHJldHVybiBgTSR7Uih4Mil9LCR7Uih5Mil9SCR7Uih4ICsg"
            "cnIpfSR7YSh4LCB5MiAtIHJyKX1WJHtSKHkgKyBycil9JHthKHggKyByciwgeSl9SCR7Uih4Mil9"
            "WmA7CiAgICByZXR1cm4gYE0ke1IoeCl9LCR7Uih5Mil9ViR7Uih5ICsgcnIpfSR7YSh4ICsgcnIs"
            "IHkpfUgke1IoeDIgLSBycil9JHthKHgyLCB5ICsgcnIpfVYke1IoeTIpfVpgOwogIH07CgogIC8v"
            "IG5lYXJlc3Qoc29ydGVkLCB2KTogdGhlIGluZGV4IG9mIHRoZSB2YWx1ZSBjbG9zZXN0IHRvIHYg"
            "KHRoZSBsb3dlciBvbmUgb24gYSB0aWUpLCAtMSBmb3Igbm9uZS4KICBDLm5lYXJlc3QgPSAobGlz"
            "dCwgdikgPT4gewogICAgaWYgKCFsaXN0IHx8ICFsaXN0Lmxlbmd0aCB8fCAhZmluKHYpKSByZXR1"
            "cm4gLTE7CiAgICBsZXQgbG8gPSAwLCBoaSA9IGxpc3QubGVuZ3RoIC0gMTsKICAgIHdoaWxlICho"
            "aSAtIGxvID4gMSkgeyBjb25zdCBtID0gKGxvICsgaGkpID4+IDE7IGlmIChsaXN0W21dIDw9IHYp"
            "IGxvID0gbTsgZWxzZSBoaSA9IG07IH0KICAgIHJldHVybiBNYXRoLmFicyh2IC0gbGlzdFtsb10p"
            "IDw9IE1hdGguYWJzKGxpc3RbaGldIC0gdikgPyBsbyA6IGhpOwogIH07CgogIC8vIC0tLSBzaGFy"
            "ZWQgcGllY2VzIC0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0KICBjb25zdCBzd2F0Y2hMaW5lID0gKGNvbG9y"
            "LCBkYXNoKSA9PiBzKCJzdmciLCB7IGNsYXNzOiAibGctY2hhcnQtc3dhdGNoIiwgdmlld0JveDog"
            "IjAgMCAxNiAxMCIsICJhcmlhLWhpZGRlbiI6ICJ0cnVlIiwgZm9jdXNhYmxlOiAiZmFsc2UiIH0s"
            "CiAgICBbcygibGluZSIsIE9iamVjdC5hc3NpZ24oeyB4MTogMSwgeTE6IDUsIHgyOiAxNSwgeTI6"
            "IDUsIHN0cm9rZTogY29sb3IsICJzdHJva2Utd2lkdGgiOiAyLCAic3Ryb2tlLWxpbmVjYXAiOiAi"
            "cm91bmQiIH0sIGRhc2ggPyB7ICJzdHJva2UtZGFzaGFycmF5IjogZGFzaCB9IDoge30pKV0pOwog"
            "IGNvbnN0IHN3YXRjaFJlY3QgPSAoZmlsbCkgPT4gcygic3ZnIiwgeyBjbGFzczogImxnLWNoYXJ0"
            "LXN3YXRjaCIsIHZpZXdCb3g6ICIwIDAgMTYgMTAiLCAiYXJpYS1oaWRkZW4iOiAidHJ1ZSIsIGZv"
            "Y3VzYWJsZTogImZhbHNlIiB9LAogICAgW3MoInJlY3QiLCB7IHg6IDIsIHk6IDAsIHdpZHRoOiAx"
            "MiwgaGVpZ2h0OiAxMCwgcng6IDMsIGZpbGwgfSldKTsKICBjb25zdCB0aWNrID0gKGNscywgeCwg"
            "eSwgYW5jaG9yLCB0ZXh0KSA9PiBzKCJ0ZXh0IiwgeyBjbGFzczogYGxnLWNoYXJ0LXRpY2sgJHtj"
            "bHN9YCwgeDogUih4KSwgeTogUih5KSwgInRleHQtYW5jaG9yIjogYW5jaG9yIH0sIFt0ZXh0XSk7"
            "CiAgY29uc3QgZW1wdHlWaWV3ID0gKGxhYmVsKSA9PiAoeyBlbXB0eTogdHJ1ZSwgbm9kZXM6IFtd"
            "LCBsZWdlbmQ6IG51bGwsIGl0ZW1zOiBudWxsLCBsYWJlbDogYCR7bGFiZWx9OiBubyBkYXRhYCB9"
            "KTsKCiAgLy8gVmFsdWUgYXhpczogdGlja3MgZnJvbSBuaWNlVGlja3Mgb3ZlciBbbWluLCBtYXhd"
            "IHdpZGVuZWQgdG8gaW5jbHVkZSAwOyBjb21wYWN0IGxhYmVscyBmcm9tIDEwLDAwMC4KICBmdW5j"
            "dGlvbiB2YWx1ZUF4aXMobG8sIGhpLCBsZW4sIGZtdCkgewogICAgbGV0IHQgPSBDLm5pY2VUaWNr"
            "cyhNYXRoLm1pbigwLCBsbyksIE1hdGgubWF4KDAsIGhpKSwgY2xhbXAoTWF0aC5yb3VuZChsZW4g"
            "LyA0NSksIDIsIDgpKTsKICAgIGlmICh0Lmxlbmd0aCA8IDIpIHQgPSBbTWF0aC5taW4oMCwgbG8p"
            "LCBNYXRoLm1heCgwLCBoaSwgbG8gKyAxKV07CiAgICBjb25zdCBiaWcgPSBNYXRoLm1heChNYXRo"
            "LmFicyh0WzBdKSwgTWF0aC5hYnModFt0Lmxlbmd0aCAtIDFdKSkgPj0gMTAwMDA7CiAgICBjb25z"
            "dCBsYWJlbCA9IGZtdCB8fCAoKHYpID0+IChiaWcgPyBjb21wYWN0TnVtIDogZnVsbE51bSkuZm9y"
            "bWF0KHYpKTsKICAgIHJldHVybiB7IHRpY2tzOiB0LCBsbzogdFswXSwgaGk6IHRbdC5sZW5ndGgg"
            "LSAxXSwgbGFiZWxzOiB0Lm1hcChsYWJlbCkgfTsKICB9CgogIC8vIEJhciBzZXJpZXMgYWZ0ZXIg"
            "dGhlIGZpcnN0IGdldCBhIHBhdHRlcm4gKGhhdGNoIDQ1wrAsIGhhdGNoIDEzNcKwLCBjcm9zcy1o"
            "YXRjaCwgZG90cykgb3ZlciB0aGVpciBjb2xvdXIuCiAgZnVuY3Rpb24gcGF0dGVybihpZCwgY29s"
            "b3IsIHNpKSB7CiAgICBjb25zdCBraW5kID0gKHNpIC0gMSkgJSA0OwogICAgY29uc3Qga2lkcyA9"
            "IFtzKCJyZWN0IiwgeyB3aWR0aDogNiwgaGVpZ2h0OiA2LCBmaWxsOiBjb2xvciB9KV07CiAgICBp"
            "ZiAoa2luZCA9PT0gMykga2lkcy5wdXNoKHMoImNpcmNsZSIsIHsgY2xhc3M6ICJsZy1jaGFydC1o"
            "YXRjaC1kb3QiLCBjeDogMywgY3k6IDMsIHI6IDEuMiB9KSk7CiAgICBlbHNlIHsKICAgICAga2lk"
            "cy5wdXNoKHMoImxpbmUiLCB7IGNsYXNzOiAibGctY2hhcnQtaGF0Y2giLCB4MTogMCwgeTE6IDAs"
            "IHgyOiAwLCB5MjogNiB9KSk7CiAgICAgIGlmIChraW5kID09PSAyKSBraWRzLnB1c2gocygibGlu"
            "ZSIsIHsgY2xhc3M6ICJsZy1jaGFydC1oYXRjaCIsIHgxOiAwLCB5MTogMywgeDI6IDYsIHkyOiAz"
            "IH0pKTsKICAgIH0KICAgIHJldHVybiBzKCJwYXR0ZXJuIiwgeyBpZCwgd2lkdGg6IDYsIGhlaWdo"
            "dDogNiwgcGF0dGVyblVuaXRzOiAidXNlclNwYWNlT25Vc2UiLAogICAgICAgICAgICAgICAgICAg"
            "ICAgICAgIHBhdHRlcm5UcmFuc2Zvcm06IGtpbmQgPT09IDEgPyAicm90YXRlKC00NSkiIDoga2lu"
            "ZCA9PT0gMyA/ICJyb3RhdGUoMCkiIDogInJvdGF0ZSg0NSkiIH0sIGtpZHMpOwogIH0KCiAgLy8g"
            "LS0tIHRoZSBjaGFydCBmcmFtZTogcm9vdCBzdmcsIGxlZ2VuZCwgZW1wdHkgc3RhdGUsIHRvb2x0"
            "aXAsIGtleWJvYXJkIGFuZCBwb2ludGVyIC0tLS0tLS0tLS0tLS0tCiAgZnVuY3Rpb24gbWFrZUNo"
            "YXJ0KGVsLCBraW5kLCBvcHRzLCByZW5kZXIpIHsKICAgIGxldCBvID0gT2JqZWN0LmFzc2lnbih7"
            "fSwgb3B0cyk7CiAgICBjb25zdCBpZCA9IHVpZCgibGctY2hhcnQiKTsKICAgIGNvbnN0IHN2ZyA9"
            "IHMoInN2ZyIsIHsgY2xhc3M6ICJsZy1jaGFydC1zdmciLCBmb2N1c2FibGU6ICJmYWxzZSIgfSk7"
            "CiAgICBjb25zdCBsZWdlbmQgPSBoKCJkaXYiLCB7IGNsYXNzOiAibGctY2hhcnQtbGVnZW5kIiB9"
            "KTsKICAgIGNvbnN0IGVtcHR5ID0gaCgiZGl2IiwgeyBjbGFzczogImxnLWNoYXJ0LWVtcHR5Iiwg"
            "dGV4dDogIk5vIGRhdGEiIH0pOwogICAgY29uc3QgdGlwID0gaCgiZGl2IiwgeyBjbGFzczogImxn"
            "LXRvb2x0aXAgbGctY2hhcnQtdGlwIiwgYXR0cnM6IHsgcm9sZTogInRvb2x0aXAiLCAiYXJpYS1s"
            "aXZlIjogInBvbGl0ZSIsIGlkOiBgJHtpZH0tdGlwYCB9IH0pOwogICAgY29uc3QgaW50ZXJhY3Rp"
            "dmUgPSBraW5kICE9PSAibWV0ZXIiOwogICAgbGV0IHZpZXcgPSBudWxsLCBhY3RpdmUgPSAtMSwg"
            "YW5jaG9yID0geyB4OiAwLCB5OiAwIH0sIG1lYXN1cmVkID0gIiI7CiAgICBlbC5jbGFzc0xpc3Qu"
            "YWRkKCJsZy1jaGFydCIsIGBsZy1jaGFydC0ke2tpbmR9YCk7CiAgICBlbC5zZXRBdHRyaWJ1dGUo"
            "InJvbGUiLCAiaW1nIik7CiAgICBlbC5yZXBsYWNlQ2hpbGRyZW4oc3ZnKTsKCiAgICBjb25zdCBi"
            "b3ggPSAoKSA9PiB7IGNvbnN0IHIgPSBzdmcuZ2V0Qm91bmRpbmdDbGllbnRSZWN0KCk7IHJldHVy"
            "biB7IHc6IE1hdGgucm91bmQoci53aWR0aCkgfHwgMzIwLCBoOiBNYXRoLnJvdW5kKHIuaGVpZ2h0"
            "KSB8fCAyMDAgfTsgfTsKCiAgICBmdW5jdGlvbiByZWRyYXcoKSB7CiAgICAgIGxldCBiID0gYm94"
            "KCk7CiAgICAgIGNvbnN0IGNvbG9ycyA9IEMuY29sb3JzKGVsKS5tYXAoKGMpID0+IGMgfHwgImN1"
            "cnJlbnRDb2xvciIpOwogICAgICB2aWV3ID0gcmVuZGVyKG8sIHsgVzogYi53LCBIOiBiLmgsIGNv"
            "bG9ycywgaWQgfSk7CiAgICAgIGlmICh2aWV3LmhlaWdodCAmJiB2aWV3LmhlaWdodCAhPT0gYi5o"
            "KSB7CiAgICAgICAgc3ZnLnN0eWxlLnNldFByb3BlcnR5KCJoZWlnaHQiLCBgJHt2aWV3LmhlaWdo"
            "dH1weGApOwogICAgICAgIGIgPSB7IHc6IGIudywgaDogdmlldy5oZWlnaHQgfTsKICAgICAgfQog"
            "ICAgICBzdmcuc2V0QXR0cmlidXRlKCJ2aWV3Qm94IiwgYDAgMCAke2Iud30gJHtiLmh9YCk7CiAg"
            "ICAgIHN2Zy5yZXBsYWNlQ2hpbGRyZW4oLi4udmlldy5ub2Rlcyk7CiAgICAgIG1lYXN1cmVkID0g"
            "YCR7Yi53fXgke2IuaH1gOwogICAgICBpZiAodmlldy5sZWdlbmQgJiYgdmlldy5sZWdlbmQubGVu"
            "Z3RoKSB7CiAgICAgICAgbGVnZW5kLnJlcGxhY2VDaGlsZHJlbiguLi52aWV3LmxlZ2VuZC5tYXAo"
            "KGspID0+IGgoInNwYW4iLCB7IGNsYXNzOiAibGctY2hhcnQta2V5IiB9LCBbay5zd2F0Y2gsCiAg"
            "ICAgICAgICBoKCJzcGFuIiwgeyBjbGFzczogImxnLWNoYXJ0LWtleS1sYWJlbCIsIHRleHQ6IGsu"
            "bGFiZWwgfSksIGsudmFsdWUgPyBoKCJzcGFuIiwgeyBjbGFzczogImxnLWNoYXJ0LWtleS12YWx1"
            "ZSIsIHRleHQ6IGsudmFsdWUgfSkgOiBudWxsXSkpKTsKICAgICAgICBpZiAodmlldy5sZWdlbmRB"
            "ZnRlcikgc3ZnLmFmdGVyKGxlZ2VuZCk7IGVsc2Ugc3ZnLmJlZm9yZShsZWdlbmQpOwogICAgICB9"
            "IGVsc2UgbGVnZW5kLnJlbW92ZSgpOwogICAgICBpZiAodmlldy5lbXB0eSkgeyBlbC5hcHBlbmQo"
            "ZW1wdHkpOyBlbC5zZXRBdHRyaWJ1dGUoImRhdGEtbGctZW1wdHkiLCAiIik7IH0gZWxzZSB7IGVt"
            "cHR5LnJlbW92ZSgpOyBlbC5yZW1vdmVBdHRyaWJ1dGUoImRhdGEtbGctZW1wdHkiKTsgfQogICAg"
            "ICBlbC5zZXRBdHRyaWJ1dGUoImFyaWEtbGFiZWwiLCB2aWV3LmxhYmVsKTsKICAgICAgaWYgKGlu"
            "dGVyYWN0aXZlICYmICF2aWV3LmVtcHR5KSBlbC5zZXRBdHRyaWJ1dGUoInRhYmluZGV4IiwgIjAi"
            "KTsgZWxzZSBlbC5yZW1vdmVBdHRyaWJ1dGUoInRhYmluZGV4Iik7CiAgICAgIGlmIChhY3RpdmUg"
            "Pj0gMCkgeyBpZiAodmlldy5pdGVtcyAmJiBhY3RpdmUgPCB2aWV3Lml0ZW1zLmNvdW50KSBzaG93"
            "KGFjdGl2ZSk7IGVsc2UgaGlkZSgpOyB9CiAgICB9CgogICAgZnVuY3Rpb24gc2hvdyhpKSB7CiAg"
            "ICAgIGNvbnN0IGl0ID0gdmlldyAmJiB2aWV3Lml0ZW1zOwogICAgICBpZiAoIWl0IHx8ICFpdC5j"
            "b3VudCkgeyBoaWRlKCk7IHJldHVybjsgfQogICAgICBhY3RpdmUgPSBjbGFtcChpLCAwLCBpdC5j"
            "b3VudCAtIDEpOwogICAgICBjb25zdCBkID0gaXQuYXQoYWN0aXZlKTsKICAgICAgYW5jaG9yID0g"
            "eyB4OiBkLngsIHk6IGQueSB9OwogICAgICB0aXAucmVwbGFjZUNoaWxkcmVuKGgoImRpdiIsIHsg"
            "Y2xhc3M6ICJsZy1jaGFydC10aXAteCIsIHRleHQ6IGQudGl0bGUgfSksIC4uLmQucm93cy5tYXAo"
            "KHIpID0+IGgoImRpdiIsIHsgY2xhc3M6ICJsZy1jaGFydC10aXAtcm93IiB9LAogICAgICAgIFty"
            "LnN3YXRjaCwgaCgic3BhbiIsIHsgY2xhc3M6ICJsZy1jaGFydC10aXAtdmFsdWUiLCB0ZXh0OiBy"
            "LnZhbHVlIH0pLCBoKCJzcGFuIiwgeyBjbGFzczogImxnLWNoYXJ0LXRpcC1uYW1lIiwgdGV4dDog"
            "ci5uYW1lIH0pXSkpKTsKICAgICAgaXQubWFyayhhY3RpdmUpOwogICAgICBjb25zdCBpZHMgPSAo"
            "ZWwuZ2V0QXR0cmlidXRlKCJhcmlhLWRlc2NyaWJlZGJ5IikgfHwgIiIpLnNwbGl0KC9ccysvKS5m"
            "aWx0ZXIoKHgpID0+IHggJiYgeCAhPT0gdGlwLmlkKTsKICAgICAgZWwuc2V0QXR0cmlidXRlKCJh"
            "cmlhLWRlc2NyaWJlZGJ5IiwgaWRzLmNvbmNhdCh0aXAuaWQpLmpvaW4oIiAiKSk7CiAgICAgIExH"
            "Ll9mbG9hdC5zaG93KHRpcCwgeyBzaWRlOiAidG9wIiwgZ2FwOiAxMCwgaG9zdDogZWwsIGFuY2hv"
            "cjogKCkgPT4gewogICAgICAgIGNvbnN0IHIgPSBzdmcuZ2V0Qm91bmRpbmdDbGllbnRSZWN0KCks"
            "IFtXLCBIXSA9IG1lYXN1cmVkLnNwbGl0KCJ4IikubWFwKE51bWJlcik7CiAgICAgICAgY29uc3Qg"
            "eCA9IHIubGVmdCArIGFuY2hvci54ICogKHIud2lkdGggLyBXIHx8IDEpLCB5ID0gci50b3AgKyBh"
            "bmNob3IueSAqIChyLmhlaWdodCAvIEggfHwgMSk7CiAgICAgICAgcmV0dXJuIHsgbGVmdDogeCwg"
            "cmlnaHQ6IHgsIHRvcDogeSwgYm90dG9tOiB5LCB3aWR0aDogMCwgaGVpZ2h0OiAwIH07CiAgICAg"
            "IH0gfSk7CiAgICB9CgogICAgZnVuY3Rpb24gaGlkZSgpIHsKICAgICAgaWYgKHZpZXcgJiYgdmll"
            "dy5pdGVtcykgdmlldy5pdGVtcy5tYXJrKC0xKTsKICAgICAgYWN0aXZlID0gLTE7CiAgICAgIExH"
            "Ll9mbG9hdC5oaWRlKHRpcCk7CiAgICAgIGNvbnN0IGlkcyA9IChlbC5nZXRBdHRyaWJ1dGUoImFy"
            "aWEtZGVzY3JpYmVkYnkiKSB8fCAiIikuc3BsaXQoL1xzKy8pLmZpbHRlcigoeCkgPT4geCAmJiB4"
            "ICE9PSB0aXAuaWQpOwogICAgICBpZiAoaWRzLmxlbmd0aCkgZWwuc2V0QXR0cmlidXRlKCJhcmlh"
            "LWRlc2NyaWJlZGJ5IiwgaWRzLmpvaW4oIiAiKSk7IGVsc2UgZWwucmVtb3ZlQXR0cmlidXRlKCJh"
            "cmlhLWRlc2NyaWJlZGJ5Iik7CiAgICB9CgogICAgY29uc3QgbG9jYWwgPSAoZSkgPT4gewogICAg"
            "ICBjb25zdCByID0gc3ZnLmdldEJvdW5kaW5nQ2xpZW50UmVjdCgpLCBbVywgSF0gPSBtZWFzdXJl"
            "ZC5zcGxpdCgieCIpLm1hcChOdW1iZXIpOwogICAgICByZXR1cm4geyB4OiAoZS5jbGllbnRYIC0g"
            "ci5sZWZ0KSAqIChXIC8gci53aWR0aCB8fCAxKSwgeTogKGUuY2xpZW50WSAtIHIudG9wKSAqIChI"
            "IC8gci5oZWlnaHQgfHwgMSkgfTsKICAgIH07CiAgICBjb25zdCBvbk1vdmUgPSAoZSkgPT4gewog"
            "ICAgICBpZiAoIXZpZXcgfHwgIXZpZXcuaXRlbXMpIHJldHVybjsKICAgICAgY29uc3QgcCA9IGxv"
            "Y2FsKGUpLCBpID0gdmlldy5pdGVtcy5oaXQocC54LCBwLnkpOwogICAgICBpZiAoaSA8IDApIGhp"
            "ZGUoKTsgZWxzZSBpZiAoaSAhPT0gYWN0aXZlKSBzaG93KGkpOwogICAgfTsKICAgIGNvbnN0IG9u"
            "TGVhdmUgPSAoKSA9PiB7IGlmIChkb2N1bWVudC5hY3RpdmVFbGVtZW50ICE9PSBlbCkgaGlkZSgp"
            "OyB9OwogICAgY29uc3Qgb25Gb2N1cyA9ICgpID0+IHsgaWYgKHZpZXcgJiYgdmlldy5pdGVtcykg"
            "c2hvdyhhY3RpdmUgPj0gMCA/IGFjdGl2ZSA6IDApOyB9OwogICAgY29uc3Qgb25CbHVyID0gKCkg"
            "PT4gaGlkZSgpOwogICAgY29uc3Qgb25LZXlEb3duID0gKGUpID0+IHsKICAgICAgaWYgKCF2aWV3"
            "IHx8ICF2aWV3Lml0ZW1zIHx8IGUuYWx0S2V5IHx8IGUuY3RybEtleSB8fCBlLm1ldGFLZXkpIHJl"
            "dHVybjsKICAgICAgY29uc3QgbiA9IHZpZXcuaXRlbXMuY291bnQsIGsgPSBlLmtleTsKICAgICAg"
            "bGV0IHRvID0gbnVsbDsKICAgICAgaWYgKGsgPT09ICJBcnJvd1JpZ2h0IiB8fCBrID09PSAiQXJy"
            "b3dEb3duIikgdG8gPSBhY3RpdmUgKyAxOwogICAgICBlbHNlIGlmIChrID09PSAiQXJyb3dMZWZ0"
            "IiB8fCBrID09PSAiQXJyb3dVcCIpIHRvID0gTWF0aC5tYXgoMCwgYWN0aXZlIC0gMSk7CiAgICAg"
            "IGVsc2UgaWYgKGsgPT09ICJIb21lIikgdG8gPSAwOwogICAgICBlbHNlIGlmIChrID09PSAiRW5k"
            "IikgdG8gPSBuIC0gMTsKICAgICAgZWxzZSBpZiAoayA9PT0gIkVzY2FwZSIgJiYgYWN0aXZlID49"
            "IDApIHsgZS5wcmV2ZW50RGVmYXVsdCgpOyBlLnN0b3BQcm9wYWdhdGlvbigpOyBoaWRlKCk7IHJl"
            "dHVybjsgfQogICAgICBpZiAodG8gPT09IG51bGwpIHJldHVybjsKICAgICAgZS5wcmV2ZW50RGVm"
            "YXVsdCgpOwogICAgICBzaG93KGNsYW1wKHRvLCAwLCBuIC0gMSkpOwogICAgfTsKICAgIGlmIChp"
            "bnRlcmFjdGl2ZSkgewogICAgICBzdmcuYWRkRXZlbnRMaXN0ZW5lcigicG9pbnRlcm1vdmUiLCBv"
            "bk1vdmUpOwogICAgICBzdmcuYWRkRXZlbnRMaXN0ZW5lcigicG9pbnRlcmxlYXZlIiwgb25MZWF2"
            "ZSk7CiAgICAgIGVsLmFkZEV2ZW50TGlzdGVuZXIoImZvY3VzIiwgb25Gb2N1cyk7CiAgICAgIGVs"
            "LmFkZEV2ZW50TGlzdGVuZXIoImJsdXIiLCBvbkJsdXIpOwogICAgICBlbC5hZGRFdmVudExpc3Rl"
            "bmVyKCJrZXlkb3duIiwgb25LZXlEb3duKTsKICAgIH0KICAgIGNvbnN0IHJvID0gdHlwZW9mIFJl"
            "c2l6ZU9ic2VydmVyID09PSAiZnVuY3Rpb24iID8gbmV3IFJlc2l6ZU9ic2VydmVyKCgpID0+IHsK"
            "ICAgICAgY29uc3QgYiA9IGJveCgpOwogICAgICBpZiAoYCR7Yi53fXgke2IuaH1gICE9PSBtZWFz"
            "dXJlZCkgcmVkcmF3KCk7CiAgICB9KSA6IG51bGw7CgogICAgcmVkcmF3KCk7CiAgICBpZiAocm8p"
            "IHJvLm9ic2VydmUoZWwpOwoKICAgIHJldHVybiB7CiAgICAgIHVwZGF0ZShkYXRhKSB7IG8gPSBP"
            "YmplY3QuYXNzaWduKHt9LCBvLCBkYXRhKTsgcmVkcmF3KCk7IH0sCiAgICAgIGRlc3Ryb3koKSB7"
            "CiAgICAgICAgaWYgKHJvKSByby5kaXNjb25uZWN0KCk7CiAgICAgICAgaGlkZSgpOwogICAgICAg"
            "IHRpcC5yZW1vdmUoKTsKICAgICAgICBzdmcucmVtb3ZlRXZlbnRMaXN0ZW5lcigicG9pbnRlcm1v"
            "dmUiLCBvbk1vdmUpOwogICAgICAgIHN2Zy5yZW1vdmVFdmVudExpc3RlbmVyKCJwb2ludGVybGVh"
            "dmUiLCBvbkxlYXZlKTsKICAgICAgICBlbC5yZW1vdmVFdmVudExpc3RlbmVyKCJmb2N1cyIsIG9u"
            "Rm9jdXMpOwogICAgICAgIGVsLnJlbW92ZUV2ZW50TGlzdGVuZXIoImJsdXIiLCBvbkJsdXIpOwog"
            "ICAgICAgIGVsLnJlbW92ZUV2ZW50TGlzdGVuZXIoImtleWRvd24iLCBvbktleURvd24pOwogICAg"
            "ICAgIGVsLnJlcGxhY2VDaGlsZHJlbigpOwogICAgICAgIGZvciAoY29uc3QgYSBvZiBbInJvbGUi"
            "LCAiYXJpYS1sYWJlbCIsICJ0YWJpbmRleCIsICJkYXRhLWxnLWVtcHR5Il0pIGVsLnJlbW92ZUF0"
            "dHJpYnV0ZShhKTsKICAgICAgICBlbC5jbGFzc0xpc3QucmVtb3ZlKCJsZy1jaGFydCIsIGBsZy1j"
            "aGFydC0ke2tpbmR9YCk7CiAgICAgIH0sCiAgICB9OwogIH0KCiAgLy8gLS0tIGxpbmUgLyBhcmVh"
            "IC0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0KICBmdW5jdGlvbiByZW5kZXJMaW5lKG8sIHsgVywgSCwg"
            "Y29sb3JzIH0pIHsKICAgIGNvbnN0IGxhYmVsID0gby5sYWJlbCA/IFN0cmluZyhvLmxhYmVsKSA6"
            "ICJMaW5lIGNoYXJ0IjsKICAgIGNvbnN0IHRpbWUgPSAhIShvLnggJiYgby54LnR5cGUgPT09ICJ0"
            "aW1lIik7CiAgICBjb25zdCBzZXJpZXMgPSAoby5zZXJpZXMgfHwgW10pLm1hcCgoc3IsIHNpKSA9"
            "PiAoewogICAgICBuYW1lOiBuYW1lT2Yoc3IsIHNpLCAiU2VyaWVzIiksIHNpLCBjb2xvcjogY29s"
            "b3JzW3NpICUgY29sb3JzLmxlbmd0aF0sIGRhc2g6IERBU0hbc2kgJSBEQVNILmxlbmd0aF0sCiAg"
            "ICAgIHB0czogKChzciAmJiBzci5wb2ludHMpIHx8IFtdKS5maWx0ZXIoKHApID0+IEFycmF5Lmlz"
            "QXJyYXkocCkgJiYgZmluKHBbMF0pICYmIGZpbihwWzFdKSkubWFwKChwKSA9PiBbcFswXSwgcFsx"
            "XV0pLnNvcnQoKGEsIGIpID0+IGFbMF0gLSBiWzBdKSwKICAgIH0pKTsKICAgIGNvbnN0IGFsbCA9"
            "IFtdLmNvbmNhdCguLi5zZXJpZXMubWFwKCh4KSA9PiB4LnB0cykpOwogICAgaWYgKCFhbGwubGVu"
            "Z3RoKSByZXR1cm4gZW1wdHlWaWV3KGxhYmVsKTsKICAgIGNvbnN0IHhzID0gQXJyYXkuZnJvbShu"
            "ZXcgU2V0KGFsbC5tYXAoKHApID0+IHBbMF0pKSkuc29ydCgoYSwgYikgPT4gYSAtIGIpOwogICAg"
            "Y29uc3Qgc3BhbiA9IHhzW3hzLmxlbmd0aCAtIDFdIC0geHNbMF07CiAgICBsZXQgZnggPSB1c2Vy"
            "Rm10KG8ueCAmJiBvLnguZm9ybWF0LCBudWxsKTsKICAgIGlmICghZngpIHsKICAgICAgaWYgKHRp"
            "bWUpIHsKICAgICAgICBjb25zdCBkZiA9IG5ldyBJbnRsLkRhdGVUaW1lRm9ybWF0KHVuZGVmaW5l"
            "ZCwgc3BhbiA8PSAyICogODY0ZTUgPyB7IGhvdXI6ICIyLWRpZ2l0IiwgbWludXRlOiAiMi1kaWdp"
            "dCIgfSA6IHsgbW9udGg6ICJzaG9ydCIsIGRheTogIm51bWVyaWMiIH0pOwogICAgICAgIGZ4ID0g"
            "KHYpID0+IGRmLmZvcm1hdChuZXcgRGF0ZSh2KSk7CiAgICAgIH0gZWxzZSBmeCA9ICh2KSA9PiBm"
            "dWxsTnVtLmZvcm1hdCh2KTsKICAgIH0KICAgIGNvbnN0IGZ5ID0gdXNlckZtdChvLnkgJiYgby55"
            "LmZvcm1hdCwgKHYpID0+IGZ1bGxOdW0uZm9ybWF0KHYpKTsKICAgIGNvbnN0IHlzID0gYWxsLm1h"
            "cCgocCkgPT4gcFsxXSk7CiAgICBjb25zdCB0b3AgPSAxMCwgYm90dG9tID0gMjQ7CiAgICAvLyB5"
            "Lm1pbiAvIHkubWF4OiB0aGUgYXhpcyBjb3ZlcnMgYXQgbGVhc3QgdGhpcyByYW5nZSAoZS5nLiAw"
            "4oCTMTAwIGZvciBhIHBlcmNlbnRhZ2UpLCBhbmQKICAgIC8vIHN0aWxsIHdpZGVucyB0byBkYXRh"
            "IG91dHNpZGUgaXQsIHNvIG5vdGhpbmcgaXMgY2xpcHBlZC4gTm9uLWZpbml0ZSB2YWx1ZXMgYXJl"
            "IGlnbm9yZWQuCiAgICBjb25zdCB5TWluID0gZmluKG8ueSAmJiBvLnkubWluKSA/IG8ueS5taW4g"
            "OiBJbmZpbml0eSwgeU1heCA9IGZpbihvLnkgJiYgby55Lm1heCkgPyBvLnkubWF4IDogLUluZmlu"
            "aXR5OwogICAgY29uc3QgYXggPSB2YWx1ZUF4aXMoTWF0aC5taW4oYXJyTWluKHlzKSwgeU1pbiks"
            "IE1hdGgubWF4KGFyck1heCh5cyksIHlNYXgpLCBIIC0gdG9wIC0gYm90dG9tLCB1c2VyRm10KG8u"
            "eSAmJiBvLnkuZm9ybWF0LCBudWxsKSk7CiAgICBjb25zdCB5ID0gQy5zY2FsZShbYXgubG8sIGF4"
            "LmhpXSwgW0ggLSBib3R0b20sIHRvcF0pOwogICAgY29uc3QgbGVmdCA9IGFyck1heChheC5sYWJl"
            "bHMubWFwKCh0KSA9PiB0Lmxlbmd0aCkpICogQ0ggKyAxMjsKCiAgICAvLyBFbmQgbGFiZWxzOiAy"
            "4oCTNCBzZXJpZXMgd2hvc2UgbGFzdCBwb2ludHMgYXJlIGF0IGxlYXN0IDE0IHB4IGFwYXJ0OyBv"
            "dGhlcndpc2UgdGhlIGxlZ2VuZCBhbmQgZGFzaGVzIGNhcnJ5IGlkZW50aXR5LgogICAgY29uc3Qg"
            "ZHJhd24gPSBzZXJpZXMuZmlsdGVyKCh4KSA9PiB4LnB0cy5sZW5ndGgpOwogICAgbGV0IGVuZHMg"
            "PSBkcmF3bi5sZW5ndGggPj0gMiAmJiBkcmF3bi5sZW5ndGggPD0gNCA/IGRyYXduLm1hcCgoeCkg"
            "PT4gKHsgeCwgeTogeSh4LnB0c1t4LnB0cy5sZW5ndGggLSAxXVsxXSksIHRleHQ6IHNob3J0KHgu"
            "bmFtZSwgMTgpIH0pKSA6IFtdOwogICAgY29uc3QgZXkgPSBlbmRzLm1hcCgoZSkgPT4gZS55KS5z"
            "b3J0KChhLCBiKSA9PiBhIC0gYik7CiAgICBpZiAoZXkuc29tZSgodiwgaSkgPT4gaSAmJiB2IC0g"
            "ZXlbaSAtIDFdIDwgMTQpKSBlbmRzID0gW107CiAgICBjb25zdCByaWdodCA9IGVuZHMubGVuZ3Ro"
            "ID8gYXJyTWF4KGVuZHMubWFwKChlKSA9PiBlLnRleHQubGVuZ3RoKSkgKiBDSCArIDE0IDogMTY7"
            "CiAgICBjb25zdCB4MCA9IGxlZnQsIHgxID0gTWF0aC5tYXgobGVmdCArIDIwLCBXIC0gcmlnaHQp"
            "OwogICAgY29uc3QgeCA9IEMuc2NhbGUoW3hzWzBdLCB4c1t4cy5sZW5ndGggLSAxXV0sIFt4MCwg"
            "eDFdKTsKICAgIGNvbnN0IHB4ID0geHMubWFwKHgpOwoKICAgIGNvbnN0IG5vZGVzID0gW107CiAg"
            "ICBheC50aWNrcy5mb3JFYWNoKCh0LCBpKSA9PiB7CiAgICAgIG5vZGVzLnB1c2gocygibGluZSIs"
            "IHsgY2xhc3M6IHQgPT09IDAgPyAibGctY2hhcnQtemVybyIgOiAibGctY2hhcnQtZ3JpZGxpbmUi"
            "LCB4MTogUih4MCksIHgyOiBSKHgxKSwgeTE6IFIoeSh0KSksIHkyOiBSKHkodCkpIH0pKTsKICAg"
            "ICAgbm9kZXMucHVzaCh0aWNrKCJsZy1jaGFydC15dGljayIsIHgwIC0gOCwgeSh0KSArIDQsICJl"
            "bmQiLCBheC5sYWJlbHNbaV0pKTsKICAgIH0pOwogICAgY29uc3QgbWF4VCA9IE1hdGgubWF4KDIs"
            "IE1hdGguZmxvb3IoKHgxIC0geDApIC8gODApKTsKICAgIGxldCB4dDsKICAgIGlmICh4cy5sZW5n"
            "dGggPT09IDEpIHh0ID0geHM7CiAgICBlbHNlIGlmICh0aW1lKSB7CiAgICAgIGNvbnN0IHN0ZXAg"
            "PSBNYXRoLmNlaWwoKHhzLmxlbmd0aCAtIDEpIC8gKG1heFQgLSAxKSk7CiAgICAgIHh0ID0geHMu"
            "ZmlsdGVyKChfLCBpKSA9PiBpICUgc3RlcCA9PT0gMCk7CiAgICB9IGVsc2UgeHQgPSBDLm5pY2VU"
            "aWNrcyh4c1swXSwgeHNbeHMubGVuZ3RoIC0gMV0sIG1heFQpLmZpbHRlcigodikgPT4gdiA+PSB4"
            "c1swXSAtIDFlLTkgKiBNYXRoLmFicyhzcGFuKSAmJiB2IDw9IHhzW3hzLmxlbmd0aCAtIDFdICsg"
            "MWUtOSAqIE1hdGguYWJzKHNwYW4pKTsKICAgIGZvciAoY29uc3QgdiBvZiB4dCkgbm9kZXMucHVz"
            "aCh0aWNrKCJsZy1jaGFydC14dGljayIsIHgodiksIEggLSA2LCAibWlkZGxlIiwgZngodikpKTsK"
            "CiAgICBjb25zdCBiYXNlID0geShjbGFtcCgwLCBheC5sbywgYXguaGkpKTsKICAgIGZvciAoY29u"
            "c3Qgc3Igb2Ygc2VyaWVzKSB7CiAgICAgIGNvbnN0IHB0cyA9IHNyLnB0cy5tYXAoKHApID0+IFt4"
            "KHBbMF0pLCB5KHBbMV0pXSk7CiAgICAgIGlmIChwdHMubGVuZ3RoID49IDIpIHsKICAgICAgICBj"
            "b25zdCBkID0gQy5saW5lUGF0aChwdHMpOwogICAgICAgIGlmIChvLmFyZWEpIG5vZGVzLnB1c2go"
            "cygicGF0aCIsIHsgY2xhc3M6ICJsZy1jaGFydC1hcmVhIiwgZmlsbDogc3IuY29sb3IsIGQ6IGAk"
            "e2R9TCR7UihwdHNbcHRzLmxlbmd0aCAtIDFdWzBdKX0sJHtSKGJhc2UpfUwke1IocHRzWzBdWzBd"
            "KX0sJHtSKGJhc2UpfVpgIH0pKTsKICAgICAgICBub2Rlcy5wdXNoKHMoInBhdGgiLCBPYmplY3Qu"
            "YXNzaWduKHsgY2xhc3M6ICJsZy1jaGFydC1saW5lIiwgZCwgc3Ryb2tlOiBzci5jb2xvciwgZmls"
            "bDogIm5vbmUiLCAiZGF0YS1sZy1zZXJpZXMiOiBzci5zaSB9LCBzci5kYXNoID8geyAic3Ryb2tl"
            "LWRhc2hhcnJheSI6IHNyLmRhc2ggfSA6IHt9KSkpOwogICAgICB9IGVsc2UgaWYgKHB0cy5sZW5n"
            "dGggPT09IDEpIHsKICAgICAgICBub2Rlcy5wdXNoKHMoImNpcmNsZSIsIHsgY2xhc3M6ICJsZy1j"
            "aGFydC1tYXJrZXIiLCBjeDogUihwdHNbMF1bMF0pLCBjeTogUihwdHNbMF1bMV0pLCByOiA0LCBm"
            "aWxsOiBzci5jb2xvciwgImRhdGEtbGctc2VyaWVzIjogc3Iuc2kgfSkpOwogICAgICB9CiAgICB9"
            "CiAgICBmb3IgKGNvbnN0IGUgb2YgZW5kcykgewogICAgICBjb25zdCBsYXN0ID0gZS54LnB0c1tl"
            "LngucHRzLmxlbmd0aCAtIDFdOwogICAgICBub2Rlcy5wdXNoKHMoInRleHQiLCB7IGNsYXNzOiAi"
            "bGctY2hhcnQtZW5kbGFiZWwiLCB4OiBSKHgobGFzdFswXSkgKyA4KSwgeTogUihlLnkgKyA0KSB9"
            "LCBbZS50ZXh0XSkpOwogICAgfQoKICAgIC8vIEhvdmVyIGxheWVyOiB0aGUgY3Jvc3NoYWlyIGFu"
            "ZCBhIGRvdCBwZXIgc2VyaWVzIGF0IHRoZSBhY3RpdmUgeC4KICAgIGNvbnN0IGNyb3NzID0gcygi"
            "bGluZSIsIHsgY2xhc3M6ICJsZy1jaGFydC1jcm9zcyIsIHkxOiBSKHRvcCksIHkyOiBSKEggLSBi"
            "b3R0b20pLCB4MTogMCwgeDI6IDAsIHZpc2liaWxpdHk6ICJoaWRkZW4iIH0pOwogICAgY29uc3Qg"
            "ZG90cyA9IHNlcmllcy5tYXAoKHNyKSA9PiBzKCJjaXJjbGUiLCB7IGNsYXNzOiAibGctY2hhcnQt"
            "ZG90IiwgcjogNCwgY3g6IDAsIGN5OiAwLCBmaWxsOiBzci5jb2xvciwgdmlzaWJpbGl0eTogImhp"
            "ZGRlbiIgfSkpOwogICAgbm9kZXMucHVzaChzKCJnIiwgeyBjbGFzczogImxnLWNoYXJ0LWhvdmVy"
            "IiB9LCBbY3Jvc3NdLmNvbmNhdChkb3RzKSkpOwoKICAgIGNvbnN0IHZhbHVlQXQgPSAoc3IsIHh2"
            "KSA9PiB7IGNvbnN0IHAgPSBzci5wdHMuZmluZCgocSkgPT4gcVswXSA9PT0geHYpOyByZXR1cm4g"
            "cCA/IHBbMV0gOiBudWxsOyB9OwogICAgY29uc3Qgc3VtbWFyeSA9IGRyYXduLm1hcCgoc3IpID0+"
            "IHsKICAgICAgY29uc3QgdiA9IHNyLnB0cy5tYXAoKHApID0+IHBbMV0pOwogICAgICByZXR1cm4g"
            "di5sZW5ndGggPT09IDEgPyBgJHtzci5uYW1lfSAke2Z5KHZbMF0pfWAgOgogICAgICAgIGAke3Ny"
            "Lm5hbWV9ICR7ZnkodlswXSl9IHRvICR7Znkodlt2Lmxlbmd0aCAtIDFdKX0gKGxvdyAke2Z5KGFy"
            "ck1pbih2KSl9LCBoaWdoICR7ZnkoYXJyTWF4KHYpKX0pYDsKICAgIH0pLmpvaW4oIjsgIik7CiAg"
            "ICByZXR1cm4gewogICAgICBub2RlcywKICAgICAgbGFiZWw6IGAke2xhYmVsfTogJHt4cy5sZW5n"
            "dGggPiAxID8gYCR7ZngoeHNbMF0pfSB0byAke2Z4KHhzW3hzLmxlbmd0aCAtIDFdKX0uIGAgOiAi"
            "In0ke3N1bW1hcnl9YCwKICAgICAgbGVnZW5kOiBzZXJpZXMubGVuZ3RoID49IDIgPyBzZXJpZXMu"
            "bWFwKChzcikgPT4gKHsgbGFiZWw6IHNyLm5hbWUsIHN3YXRjaDogc3dhdGNoTGluZShzci5jb2xv"
            "ciwgc3IuZGFzaCkgfSkpIDogbnVsbCwKICAgICAgaXRlbXM6IHsKICAgICAgICBjb3VudDogeHMu"
            "bGVuZ3RoLAogICAgICAgIGhpdDogKHB4dikgPT4gQy5uZWFyZXN0KHB4LCBweHYpLAogICAgICAg"
            "IGF0KGkpIHsKICAgICAgICAgIGNvbnN0IHZhbHMgPSBzZXJpZXMubWFwKChzcikgPT4gdmFsdWVB"
            "dChzciwgeHNbaV0pKTsKICAgICAgICAgIGNvbnN0IGZ5MCA9IHZhbHMuZmlsdGVyKCh2KSA9PiB2"
            "ICE9PSBudWxsKTsKICAgICAgICAgIHJldHVybiB7IHRpdGxlOiBmeCh4c1tpXSksIHg6IHB4W2ld"
            "LCB5OiBmeTAubGVuZ3RoID8geShhcnJNYXgoZnkwKSkgOiB0b3AsCiAgICAgICAgICAgICAgICAg"
            "ICByb3dzOiBzZXJpZXMubWFwKChzciwgaykgPT4gKHsgbmFtZTogc3IubmFtZSwgdmFsdWU6IHZh"
            "bHNba10gPT09IG51bGwgPyAi4oCTIiA6IGZ5KHZhbHNba10pLCBzd2F0Y2g6IHN3YXRjaExpbmUo"
            "c3IuY29sb3IsIHNyLmRhc2gpIH0pKSB9OwogICAgICAgIH0sCiAgICAgICAgbWFyayhpKSB7CiAg"
            "ICAgICAgICBjb25zdCBvbiA9IGkgPj0gMDsKICAgICAgICAgIGNyb3NzLnNldEF0dHJpYnV0ZSgi"
            "dmlzaWJpbGl0eSIsIG9uID8gInZpc2libGUiIDogImhpZGRlbiIpOwogICAgICAgICAgaWYgKG9u"
            "KSB7IGNyb3NzLnNldEF0dHJpYnV0ZSgieDEiLCBSKHB4W2ldKSk7IGNyb3NzLnNldEF0dHJpYnV0"
            "ZSgieDIiLCBSKHB4W2ldKSk7IH0KICAgICAgICAgIHNlcmllcy5mb3JFYWNoKChzciwgaykgPT4g"
            "ewogICAgICAgICAgICBjb25zdCB2ID0gb24gPyB2YWx1ZUF0KHNyLCB4c1tpXSkgOiBudWxsOwog"
            "ICAgICAgICAgICBkb3RzW2tdLnNldEF0dHJpYnV0ZSgidmlzaWJpbGl0eSIsIHYgPT09IG51bGwg"
            "PyAiaGlkZGVuIiA6ICJ2aXNpYmxlIik7CiAgICAgICAgICAgIGlmICh2ICE9PSBudWxsKSB7IGRv"
            "dHNba10uc2V0QXR0cmlidXRlKCJjeCIsIFIocHhbaV0pKTsgZG90c1trXS5zZXRBdHRyaWJ1dGUo"
            "ImN5IiwgUih5KHYpKSk7IH0KICAgICAgICAgIH0pOwogICAgICAgIH0sCiAgICAgIH0sCiAgICB9"
            "OwogIH0KCiAgLy8gLS0tIGJhciAoZ3JvdXBlZCBvciBzdGFja2VkLCB2ZXJ0aWNhbCBvciBob3Jp"
            "em9udGFsKSAtLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0KICBmdW5j"
            "dGlvbiByZW5kZXJCYXIobywgeyBXLCBILCBjb2xvcnMsIGlkIH0pIHsKICAgIGNvbnN0IGxhYmVs"
            "ID0gby5sYWJlbCA/IFN0cmluZyhvLmxhYmVsKSA6ICJCYXIgY2hhcnQiOwogICAgY29uc3QgY2F0"
            "cyA9IChvLmNhdGVnb3JpZXMgfHwgW10pLm1hcChTdHJpbmcpOwogICAgY29uc3Qgc2VyaWVzID0g"
            "KG8uc2VyaWVzIHx8IFtdKS5tYXAoKHNyLCBzaSkgPT4gKHsKICAgICAgbmFtZTogbmFtZU9mKHNy"
            "LCBzaSwgIlNlcmllcyIpLCBzaSwgY29sb3I6IGNvbG9yc1tzaSAlIGNvbG9ycy5sZW5ndGhdLAog"
            "ICAgICBmaWxsOiBzaSA9PT0gMCA/IGNvbG9yc1swXSA6IGB1cmwoIyR7aWR9LXAke3NpfSlgLAog"
            "ICAgICB2YWxzOiBjYXRzLm1hcCgoXywgY2kpID0+IGZpbml0ZShzciAmJiBzci52YWx1ZXMgPyBz"
            "ci52YWx1ZXNbY2ldIDogdW5kZWZpbmVkKSksCiAgICB9KSk7CiAgICBjb25zdCBhbnkgPSBzZXJp"
            "ZXMuc29tZSgoc3IpID0+IHNyLnZhbHMuc29tZSgodikgPT4gdiAhPT0gbnVsbCkpOwogICAgaWYg"
            "KCFjYXRzLmxlbmd0aCB8fCAhYW55KSByZXR1cm4gZW1wdHlWaWV3KGxhYmVsKTsKICAgIGNvbnN0"
            "IGZ2ID0gKHYpID0+IGZ1bGxOdW0uZm9ybWF0KHYpOwogICAgY29uc3Qgc3RhY2tlZCA9ICEhby5z"
            "dGFja2VkLCBob3JpeiA9ICEhby5ob3Jpem9udGFsOwogICAgbGV0IGxvID0gMCwgaGkgPSAwOwog"
            "ICAgY2F0cy5mb3JFYWNoKChfLCBjaSkgPT4gewogICAgICBsZXQgcG9zID0gMCwgbmVnID0gMDsK"
            "ICAgICAgZm9yIChjb25zdCBzciBvZiBzZXJpZXMpIHsKICAgICAgICBjb25zdCB2ID0gc3IudmFs"
            "c1tjaV07CiAgICAgICAgaWYgKHYgPT09IG51bGwpIGNvbnRpbnVlOwogICAgICAgIGlmIChzdGFj"
            "a2VkKSB7IGlmICh2ID49IDApIHBvcyArPSB2OyBlbHNlIG5lZyArPSB2OyB9IGVsc2UgeyBwb3Mg"
            "PSBNYXRoLm1heChwb3MsIHYpOyBuZWcgPSBNYXRoLm1pbihuZWcsIHYpOyB9CiAgICAgIH0KICAg"
            "ICAgaGkgPSBNYXRoLm1heChoaSwgcG9zKTsgbG8gPSBNYXRoLm1pbihsbywgbmVnKTsKICAgIH0p"
            "OwogICAgY29uc3QgayA9IHN0YWNrZWQgPyAxIDogc2VyaWVzLmxlbmd0aDsKICAgIGNvbnN0IGxh"
            "YmVsbGVkID0gIXN0YWNrZWQ7CiAgICBjb25zdCB2YWx1ZUxlbiA9IGFyck1heChzZXJpZXMubWFw"
            "KChzcikgPT4gYXJyTWF4KHNyLnZhbHMubWFwKCh2KSA9PiAodiA9PT0gbnVsbCA/IDAgOiBmdih2"
            "KS5sZW5ndGgpKSkpKTsKCiAgICBsZXQgeDAsIHgxLCB5MCwgeTEsIGhlaWdodCwgYXg7CiAgICBp"
            "ZiAoaG9yaXopIHsKICAgICAgY29uc3QgYmFuZCA9IE1hdGgubWF4KDI4LCBrICogMTQgKyAxMik7"
            "CiAgICAgIHgwID0gTWF0aC5taW4oVyAqIDAuNCwgYXJyTWF4KGNhdHMubWFwKChjKSA9PiBzaG9y"
            "dChjLCAyNCkubGVuZ3RoKSkgKiBDSCArIDEyKTsKICAgICAgeDEgPSBNYXRoLm1heCh4MCArIDIw"
            "LCBXIC0gMTAgLSAobGFiZWxsZWQgPyB2YWx1ZUxlbiAqIENIICsgNiA6IDApKTsKICAgICAgeTAg"
            "PSA4OyB5MSA9IHkwICsgYmFuZCAqIGNhdHMubGVuZ3RoOwogICAgICBoZWlnaHQgPSB5MSArIDI0"
            "OwogICAgICBheCA9IHZhbHVlQXhpcyhsbywgaGksIHgxIC0geDApOwogICAgfSBlbHNlIHsKICAg"
            "ICAgeTAgPSBsYWJlbGxlZCA/IDE4IDogMTA7IHkxID0gSCAtIDI0OwogICAgICBheCA9IHZhbHVl"
            "QXhpcyhsbywgaGksIHkxIC0geTApOwogICAgICB4MCA9IGFyck1heChheC5sYWJlbHMubWFwKCh0"
            "KSA9PiB0Lmxlbmd0aCkpICogQ0ggKyAxMjsKICAgICAgeDEgPSBXIC0gODsKICAgIH0KICAgIGNv"
            "bnN0IHYgPSBob3JpeiA/IEMuc2NhbGUoW2F4LmxvLCBheC5oaV0sIFt4MCwgeDFdKSA6IEMuc2Nh"
            "bGUoW2F4LmxvLCBheC5oaV0sIFt5MSwgeTBdKTsKICAgIGNvbnN0IGJhbmRTdGFydCA9IGhvcml6"
            "ID8geTAgOiB4MCwgYmFuZExlbiA9IChob3JpeiA/IHkxIC0geTAgOiB4MSAtIHgwKSAvIGNhdHMu"
            "bGVuZ3RoOwogICAgY29uc3QgYmFyVCA9IGNsYW1wKChiYW5kTGVuICogMC43IC0gKGsgLSAxKSAq"
            "IDIpIC8gaywgMSwgMjQpOwogICAgY29uc3QgZ3JvdXBUID0gayAqIGJhclQgKyAoayAtIDEpICog"
            "MjsKCiAgICBjb25zdCBub2RlcyA9IFtzKCJkZWZzIiwge30sIHNlcmllcy5maWx0ZXIoKHNyKSA9"
            "PiBzci5zaSA+IDApLm1hcCgoc3IpID0+IHBhdHRlcm4oYCR7aWR9LXAke3NyLnNpfWAsIHNyLmNv"
            "bG9yLCBzci5zaSkpKV07CiAgICBjb25zdCBiYW5kID0gcygicmVjdCIsIHsgY2xhc3M6ICJsZy1j"
            "aGFydC1iYW5kIiwgeDogMCwgeTogMCwgd2lkdGg6IDAsIGhlaWdodDogMCwgcng6IDQsIHZpc2li"
            "aWxpdHk6ICJoaWRkZW4iIH0pOwogICAgbm9kZXMucHVzaChiYW5kKTsKICAgIGF4LnRpY2tzLmZv"
            "ckVhY2goKHQsIGkpID0+IHsKICAgICAgY29uc3QgcCA9IFIodih0KSksIGNscyA9IHQgPT09IDAg"
            "PyAibGctY2hhcnQtemVybyIgOiAibGctY2hhcnQtZ3JpZGxpbmUiOwogICAgICBpZiAoaG9yaXop"
            "IHsKICAgICAgICBub2Rlcy5wdXNoKHMoImxpbmUiLCB7IGNsYXNzOiBjbHMsIHgxOiBwLCB4Mjog"
            "cCwgeTE6IFIoeTApLCB5MjogUih5MSkgfSkpOwogICAgICAgIG5vZGVzLnB1c2godGljaygibGct"
            "Y2hhcnQteHRpY2siLCB2KHQpLCBoZWlnaHQgLSA2LCAibWlkZGxlIiwgYXgubGFiZWxzW2ldKSk7"
            "CiAgICAgIH0gZWxzZSB7CiAgICAgICAgbm9kZXMucHVzaChzKCJsaW5lIiwgeyBjbGFzczogY2xz"
            "LCB4MTogUih4MCksIHgyOiBSKHgxKSwgeTE6IHAsIHkyOiBwIH0pKTsKICAgICAgICBub2Rlcy5w"
            "dXNoKHRpY2soImxnLWNoYXJ0LXl0aWNrIiwgeDAgLSA4LCB2KHQpICsgNCwgImVuZCIsIGF4Lmxh"
            "YmVsc1tpXSkpOwogICAgICB9CiAgICB9KTsKICAgIGNvbnN0IHRvcHMgPSBbXTsgICAvLyBwZXIg"
            "Y2F0ZWdvcnk6IHRoZSBhbmNob3IgcG9pbnQgZm9yIHRoZSB0b29sdGlwCiAgICBjYXRzLmZvckVh"
            "Y2goKGMsIGNpKSA9PiB7CiAgICAgIGNvbnN0IGIwID0gYmFuZFN0YXJ0ICsgY2kgKiBiYW5kTGVu"
            "LCBnMCA9IGIwICsgKGJhbmRMZW4gLSBncm91cFQpIC8gMjsKICAgICAgaWYgKGhvcml6KSBub2Rl"
            "cy5wdXNoKHRpY2soImxnLWNoYXJ0LWNhdCIsIHgwIC0gOCwgYjAgKyBiYW5kTGVuIC8gMiArIDQs"
            "ICJlbmQiLCBzaG9ydChjLCAyNCkpKTsKICAgICAgZWxzZSBub2Rlcy5wdXNoKHRpY2soImxnLWNo"
            "YXJ0LWNhdCBsZy1jaGFydC14dGljayIsIGIwICsgYmFuZExlbiAvIDIsIHkxICsgMTgsICJtaWRk"
            "bGUiLCBzaG9ydChjLCBNYXRoLm1heCgzLCBNYXRoLmZsb29yKGJhbmRMZW4gLyBDSCkpKSkpOwog"
            "ICAgICBsZXQgcG9zID0gMCwgbmVnID0gMCwgcmVhY2ggPSB2KDApOwogICAgICBjb25zdCBwcmVz"
            "ZW50ID0gc2VyaWVzLmZpbHRlcigoc3IpID0+IHNyLnZhbHNbY2ldICE9PSBudWxsICYmIHNyLnZh"
            "bHNbY2ldICE9PSAwKTsKICAgICAgY29uc3QgbGFzdFBvcyA9IHByZXNlbnQuZmlsdGVyKChzcikg"
            "PT4gc3IudmFsc1tjaV0gPiAwKS5wb3AoKSwgbGFzdE5lZyA9IHByZXNlbnQuZmlsdGVyKChzcikg"
            "PT4gc3IudmFsc1tjaV0gPCAwKS5wb3AoKTsKICAgICAgc2VyaWVzLmZvckVhY2goKHNyLCBzaSkg"
            "PT4gewogICAgICAgIGNvbnN0IHZhbCA9IHNyLnZhbHNbY2ldOwogICAgICAgIGlmICh2YWwgPT09"
            "IG51bGwgfHwgdmFsID09PSAwKSByZXR1cm47CiAgICAgICAgbGV0IGEsIGIsIG91dGVyID0gdHJ1"
            "ZTsKICAgICAgICBpZiAoc3RhY2tlZCkgewogICAgICAgICAgaWYgKHZhbCA+IDApIHsgYSA9IHBv"
            "czsgYiA9IHBvcyArPSB2YWw7IG91dGVyID0gc3IgPT09IGxhc3RQb3M7IH0gZWxzZSB7IGEgPSBu"
            "ZWc7IGIgPSBuZWcgKz0gdmFsOyBvdXRlciA9IHNyID09PSBsYXN0TmVnOyB9CiAgICAgICAgfSBl"
            "bHNlIHsgYSA9IDA7IGIgPSB2YWw7IH0KICAgICAgICBsZXQgcGEgPSB2KGEpLCBwYiA9IHYoYik7"
            "CiAgICAgICAgaWYgKCFvdXRlcikgcGIgKz0gKHBiID4gcGEgPyAtMSA6IDEpICogTWF0aC5taW4o"
            "MiwgTWF0aC5hYnMocGIgLSBwYSkpOyAgIC8vIHRoZSAyIHB4IGdhcCBiZXR3ZWVuIHN0YWNrZWQg"
            "c2VnbWVudHMKICAgICAgICBjb25zdCB0MCA9IHN0YWNrZWQgPyBnMCA6IGcwICsgc2kgKiAoYmFy"
            "VCArIDIpOwogICAgICAgIGNvbnN0IGxvMiA9IE1hdGgubWluKHBhLCBwYiksIGxlbiA9IE1hdGgu"
            "YWJzKHBiIC0gcGEpOwogICAgICAgIGNvbnN0IGVuZCA9IGhvcml6ID8gKHZhbCA+IDAgPyAicmln"
            "aHQiIDogImxlZnQiKSA6ICh2YWwgPiAwID8gInRvcCIgOiAiYm90dG9tIik7CiAgICAgICAgY29u"
            "c3QgZCA9IGhvcml6ID8gQy5iYXJQYXRoKGxvMiwgdDAsIGxlbiwgYmFyVCwgb3V0ZXIgPyA0IDog"
            "MCwgZW5kKSA6IEMuYmFyUGF0aCh0MCwgbG8yLCBiYXJULCBsZW4sIG91dGVyID8gNCA6IDAsIGVu"
            "ZCk7CiAgICAgICAgaWYgKGQpIG5vZGVzLnB1c2gocygicGF0aCIsIHsgY2xhc3M6ICJsZy1jaGFy"
            "dC1iYXIiLCBkLCBmaWxsOiBzci5maWxsLCAiZGF0YS1sZy1zZXJpZXMiOiBzaSwgImRhdGEtbGct"
            "aW5kZXgiOiBjaSB9KSk7CiAgICAgICAgcmVhY2ggPSBob3JpeiA/IE1hdGgubWF4KHJlYWNoLCBw"
            "YikgOiBNYXRoLm1pbihyZWFjaCwgcGIpOwogICAgICAgIGlmIChsYWJlbGxlZCkgewogICAgICAg"
            "ICAgY29uc3QgdGV4dCA9IGZ2KHZhbCksIHcgPSB0ZXh0Lmxlbmd0aCAqIENIOwogICAgICAgICAg"
            "aWYgKGhvcml6KSBub2Rlcy5wdXNoKHMoInRleHQiLCB7IGNsYXNzOiAibGctY2hhcnQtdmFsdWUi"
            "LCB4OiBSKHZhbCA+IDAgPyBwYiArIDUgOiBwYiAtIDUpLCB5OiBSKHQwICsgYmFyVCAvIDIgKyA0"
            "KSwgInRleHQtYW5jaG9yIjogdmFsID4gMCA/ICJzdGFydCIgOiAiZW5kIiB9LCBbdGV4dF0pKTsK"
            "ICAgICAgICAgIGVsc2UgaWYgKHcgPD0gYmFuZExlbiAvIGspIG5vZGVzLnB1c2gocygidGV4dCIs"
            "IHsgY2xhc3M6ICJsZy1jaGFydC12YWx1ZSIsIHg6IFIodDAgKyBiYXJUIC8gMiksIHk6IFIodmFs"
            "ID4gMCA/IHBiIC0gNSA6IHBiICsgMTMpLCAidGV4dC1hbmNob3IiOiAibWlkZGxlIiB9LCBbdGV4"
            "dF0pKTsKICAgICAgICB9CiAgICAgIH0pOwogICAgICB0b3BzLnB1c2goaG9yaXogPyB7IHg6IHJl"
            "YWNoLCB5OiBiMCArIGJhbmRMZW4gLyAyIH0gOiB7IHg6IGIwICsgYmFuZExlbiAvIDIsIHk6IHJl"
            "YWNoIH0pOwogICAgfSk7CgogICAgY29uc3QgbXVsdGkgPSBzZXJpZXMubGVuZ3RoID49IDI7CiAg"
            "ICBjb25zdCBzdW1tYXJ5ID0gY2F0cy5tYXAoKGMsIGNpKSA9PiAobXVsdGkKICAgICAgPyBgJHtj"
            "fSAoJHtzZXJpZXMubWFwKChzcikgPT4gYCR7c3IubmFtZX0gJHtzci52YWxzW2NpXSA9PT0gbnVs"
            "bCA/ICJubyB2YWx1ZSIgOiBmdihzci52YWxzW2NpXSl9YCkuam9pbigiLCAiKX0pYAogICAgICA6"
            "IGAke2N9ICR7c2VyaWVzWzBdLnZhbHNbY2ldID09PSBudWxsID8gIm5vIHZhbHVlIiA6IGZ2KHNl"
            "cmllc1swXS52YWxzW2NpXSl9YCkpLmpvaW4obXVsdGkgPyAiOyAiIDogIiwgIik7CiAgICByZXR1"
            "cm4gewogICAgICBub2RlcywgaGVpZ2h0OiBob3JpeiA/IE1hdGgucm91bmQoaGVpZ2h0KSA6IDAs"
            "CiAgICAgIGxhYmVsOiBgJHtsYWJlbH06ICR7c3VtbWFyeX1gLAogICAgICBsZWdlbmQ6IG11bHRp"
            "ID8gc2VyaWVzLm1hcCgoc3IpID0+ICh7IGxhYmVsOiBzci5uYW1lLCBzd2F0Y2g6IHN3YXRjaFJl"
            "Y3Qoc3IuZmlsbCkgfSkpIDogbnVsbCwKICAgICAgaXRlbXM6IHsKICAgICAgICBjb3VudDogY2F0"
            "cy5sZW5ndGgsCiAgICAgICAgaGl0KHB4LCBweSkgewogICAgICAgICAgY29uc3QgcCA9IGhvcml6"
            "ID8gcHkgOiBweCwgaSA9IE1hdGguZmxvb3IoKHAgLSBiYW5kU3RhcnQpIC8gYmFuZExlbik7CiAg"
            "ICAgICAgICByZXR1cm4gaSA+PSAwICYmIGkgPCBjYXRzLmxlbmd0aCA/IGkgOiAtMTsKICAgICAg"
            "ICB9LAogICAgICAgIGF0OiAoY2kpID0+ICh7IHRpdGxlOiBjYXRzW2NpXSwgeDogdG9wc1tjaV0u"
            "eCwgeTogdG9wc1tjaV0ueSwKICAgICAgICAgICAgICAgICAgICAgICByb3dzOiBzZXJpZXMubWFw"
            "KChzcikgPT4gKHsgbmFtZTogc3IubmFtZSwgdmFsdWU6IHNyLnZhbHNbY2ldID09PSBudWxsID8g"
            "IuKAkyIgOiBmdihzci52YWxzW2NpXSksIHN3YXRjaDogc3dhdGNoUmVjdChzci5maWxsKSB9KSkg"
            "fSksCiAgICAgICAgbWFyayhjaSkgewogICAgICAgICAgYmFuZC5zZXRBdHRyaWJ1dGUoInZpc2li"
            "aWxpdHkiLCBjaSA+PSAwID8gInZpc2libGUiIDogImhpZGRlbiIpOwogICAgICAgICAgaWYgKGNp"
            "IDwgMCkgcmV0dXJuOwogICAgICAgICAgY29uc3QgYjAgPSBiYW5kU3RhcnQgKyBjaSAqIGJhbmRM"
            "ZW47CiAgICAgICAgICBjb25zdCByID0gaG9yaXogPyBbeDAsIGIwLCB4MSAtIHgwLCBiYW5kTGVu"
            "XSA6IFtiMCwgeTAsIGJhbmRMZW4sIHkxIC0geTBdOwogICAgICAgICAgWyJ4IiwgInkiLCAid2lk"
            "dGgiLCAiaGVpZ2h0Il0uZm9yRWFjaCgoYSwgaSkgPT4gYmFuZC5zZXRBdHRyaWJ1dGUoYSwgUihy"
            "W2ldKSkpOwogICAgICAgIH0sCiAgICAgIH0sCiAgICB9OwogIH0KCiAgLy8gLS0tIGRvbnV0IC0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0KICBmdW5jdGlvbiByZW5kZXJEb251dChvLCB7IFcs"
            "IEgsIGNvbG9ycywgaWQgfSkgewogICAgY29uc3QgbGFiZWwgPSBvLmxhYmVsID8gU3RyaW5nKG8u"
            "bGFiZWwpIDogIkRvbnV0IGNoYXJ0IjsKICAgIGNvbnN0IHBhcnRzID0gKG8ucGFydHMgfHwgW10p"
            "Lm1hcCgocCwgaSkgPT4gKHsgbGFiZWw6IHAgJiYgcC5sYWJlbCAhPT0gdW5kZWZpbmVkICYmIHAu"
            "bGFiZWwgIT09IG51bGwgPyBTdHJpbmcocC5sYWJlbCkgOiBgUGFydCAke2kgKyAxfWAsCiAgICAg"
            "ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgdmFsdWU6IE1hdGgu"
            "bWF4KDAsIGZpbml0ZShwICYmIHAudmFsdWUpIHx8IDApLCBjb2xvcjogY29sb3JzW2kgJSBjb2xv"
            "cnMubGVuZ3RoXSwKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg"
            "ICAgICBmaWxsOiBpID09PSAwID8gY29sb3JzWzBdIDogYHVybCgjJHtpZH0tcCR7aX0pYCB9KSk7"
            "CiAgICBjb25zdCB0b3RhbCA9IHBhcnRzLnJlZHVjZSgoYSwgcCkgPT4gYSArIHAudmFsdWUsIDAp"
            "OwogICAgaWYgKCEodG90YWwgPiAwKSB8fCAhZmluKHRvdGFsKSkgcmV0dXJuIGVtcHR5Vmlldyhs"
            "YWJlbCk7CiAgICBjb25zdCBmdiA9ICh2KSA9PiBmdWxsTnVtLmZvcm1hdCh2KTsKICAgIGNvbnN0"
            "IHBjdCA9ICh2KSA9PiBgJHtNYXRoLnJvdW5kKCh2IC8gdG90YWwpICogMTAwKX0lYDsKICAgIGNv"
            "bnN0IHNpemUgPSBNYXRoLm1pbihXLCBIKSwgY3ggPSBXIC8gMiwgY3kgPSBIIC8gMiwgciA9IE1h"
            "dGgubWF4KDQsIHNpemUgLyAyIC0gMiksIGlubmVyID0gciAqIDAuNjQ7CiAgICBjb25zdCBsaXZl"
            "ID0gcGFydHMuZmlsdGVyKChwKSA9PiBwLnZhbHVlID4gMCk7CiAgICBjb25zdCBwYWQgPSBsaXZl"
            "Lmxlbmd0aCA+IDEgPyAxIC8gciA6IDA7CiAgICBsZXQgYWNjID0gMDsKICAgIGNvbnN0IHNlZ3Mg"
            "PSBbXTsKICAgIGZvciAoY29uc3QgcCBvZiBsaXZlKSB7CiAgICAgIGNvbnN0IGEwID0gKGFjYyAv"
            "IHRvdGFsKSAqIDIgKiBNYXRoLlBJLCBhMSA9ICgoYWNjICs9IHAudmFsdWUpIC8gdG90YWwpICog"
            "MiAqIE1hdGguUEk7CiAgICAgIGNvbnN0IGQgPSBDLmFyY1BhdGgoY3gsIGN5LCByLCBpbm5lciwg"
            "YTAgKyBwYWQsIE1hdGgubWF4KGEwICsgcGFkLCBhMSAtIHBhZCkpOwogICAgICBzZWdzLnB1c2go"
            "eyBwLCBhMCwgYTEsIG5vZGU6IGQgPyBzKCJwYXRoIiwgeyBjbGFzczogImxnLWNoYXJ0LXNlZyIs"
            "IGQsIGZpbGw6IHAuZmlsbCB9KSA6IG51bGwgfSk7CiAgICB9CiAgICBjb25zdCBnID0gcygiZyIs"
            "IHsgY2xhc3M6ICJsZy1jaGFydC1zZWdzIiB9LCBzZWdzLm1hcCgoeCkgPT4geC5ub2RlKSk7CiAg"
            "ICBjb25zdCBub2RlcyA9IFtzKCJkZWZzIiwge30sIHBhcnRzLnNsaWNlKDEpLm1hcCgocCwgaykg"
            "PT4gcGF0dGVybihgJHtpZH0tcCR7ayArIDF9YCwgcC5jb2xvciwgayArIDEpKSksIGddOwogICAg"
            "aWYgKG8uY2VudGVyICE9PSB1bmRlZmluZWQgJiYgby5jZW50ZXIgIT09IG51bGwgJiYgby5jZW50"
            "ZXIgIT09ICIiKSB7CiAgICAgIG5vZGVzLnB1c2gocygidGV4dCIsIHsgY2xhc3M6ICJsZy1jaGFy"
            "dC1jZW50ZXIiLCB4OiBSKGN4KSwgeTogUihjeSArIDYpLCAidGV4dC1hbmNob3IiOiAibWlkZGxl"
            "IiB9LCBbU3RyaW5nKG8uY2VudGVyKV0pKTsKICAgIH0KICAgIHJldHVybiB7CiAgICAgIG5vZGVz"
            "LCBsZWdlbmRBZnRlcjogdHJ1ZSwKICAgICAgbGFiZWw6IGAke2xhYmVsfTogJHtwYXJ0cy5tYXAo"
            "KHApID0+IGAke3AubGFiZWx9ICR7ZnYocC52YWx1ZSl9ICgke3BjdChwLnZhbHVlKX0pYCkuam9p"
            "bigiLCAiKX1gLAogICAgICBsZWdlbmQ6IHBhcnRzLm1hcCgocCkgPT4gKHsgbGFiZWw6IHAubGFi"
            "ZWwsIHZhbHVlOiBgJHtmdihwLnZhbHVlKX0gwrcgJHtwY3QocC52YWx1ZSl9YCwgc3dhdGNoOiBz"
            "d2F0Y2hSZWN0KHAuZmlsbCkgfSkpLAogICAgICBpdGVtczogewogICAgICAgIGNvdW50OiBzZWdz"
            "Lmxlbmd0aCwKICAgICAgICBoaXQocHgsIHB5KSB7CiAgICAgICAgICBjb25zdCBkeCA9IHB4IC0g"
            "Y3gsIGR5ID0gcHkgLSBjeSwgZGlzdCA9IE1hdGguaHlwb3QoZHgsIGR5KTsKICAgICAgICAgIGlm"
            "IChkaXN0IDwgaW5uZXIgLSA0IHx8IGRpc3QgPiByICsgNCkgcmV0dXJuIC0xOwogICAgICAgICAg"
            "bGV0IGEgPSBNYXRoLmF0YW4yKGR4LCAtZHkpOwogICAgICAgICAgaWYgKGEgPCAwKSBhICs9IDIg"
            "KiBNYXRoLlBJOwogICAgICAgICAgcmV0dXJuIHNlZ3MuZmluZEluZGV4KCh4KSA9PiBhID49IHgu"
            "YTAgJiYgYSA8IHguYTEpOwogICAgICAgIH0sCiAgICAgICAgYXQoaSkgewogICAgICAgICAgY29u"
            "c3QgeCA9IHNlZ3NbaV0sIG0gPSAoeC5hMCArIHguYTEpIC8gMiwgcm0gPSAociArIGlubmVyKSAv"
            "IDI7CiAgICAgICAgICByZXR1cm4geyB0aXRsZTogeC5wLmxhYmVsLCB4OiBjeCArIHJtICogTWF0"
            "aC5zaW4obSksIHk6IGN5IC0gcm0gKiBNYXRoLmNvcyhtKSwKICAgICAgICAgICAgICAgICAgIHJv"
            "d3M6IFt7IG5hbWU6IHBjdCh4LnAudmFsdWUpLCB2YWx1ZTogZnYoeC5wLnZhbHVlKSwgc3dhdGNo"
            "OiBzd2F0Y2hSZWN0KHgucC5maWxsKSB9XSB9OwogICAgICAgIH0sCiAgICAgICAgbWFyayhpKSB7"
            "CiAgICAgICAgICBpZiAoaSA+PSAwKSBnLnNldEF0dHJpYnV0ZSgiZGF0YS1sZy1ob3ZlciIsICIi"
            "KTsgZWxzZSBnLnJlbW92ZUF0dHJpYnV0ZSgiZGF0YS1sZy1ob3ZlciIpOwogICAgICAgICAgc2Vn"
            "cy5mb3JFYWNoKCh4LCBrKSA9PiB7IGlmICh4Lm5vZGUpIHsgaWYgKGsgPT09IGkpIHgubm9kZS5z"
            "ZXRBdHRyaWJ1dGUoImRhdGEtbGctYWN0aXZlIiwgIiIpOyBlbHNlIHgubm9kZS5yZW1vdmVBdHRy"
            "aWJ1dGUoImRhdGEtbGctYWN0aXZlIik7IH0gfSk7CiAgICAgICAgfSwKICAgICAgfSwKICAgIH07"
            "CiAgfQoKICAvLyAtLS0gbWV0ZXI6IGEgaGFsZi1yaW5nIGdhdWdlIC0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0KICBmdW5j"
            "dGlvbiByZW5kZXJNZXRlcihvLCB7IFcsIEgsIGNvbG9ycyB9KSB7CiAgICBjb25zdCBsYWJlbCA9"
            "IG8ubGFiZWwgPyBTdHJpbmcoby5sYWJlbCkgOiAiTWV0ZXIiOwogICAgY29uc3QgbWF4ID0gby5t"
            "YXggPT09IHVuZGVmaW5lZCB8fCBvLm1heCA9PT0gbnVsbCA/IDEwMCA6IG8ubWF4OwogICAgY29u"
            "c3QgdmFsID0gZmluaXRlKG8udmFsdWUpOwogICAgaWYgKHZhbCA9PT0gbnVsbCB8fCAhZmluKG1h"
            "eCkgfHwgbWF4IDw9IDApIHJldHVybiBlbXB0eVZpZXcobGFiZWwpOwogICAgY29uc3QgZnYgPSAo"
            "dikgPT4gZnVsbE51bS5mb3JtYXQodik7CiAgICBjb25zdCBmcmFjID0gY2xhbXAodmFsIC8gbWF4"
            "LCAwLCAxKTsKICAgIGNvbnN0IHIgPSBNYXRoLm1heCgxMCwgTWF0aC5taW4oVyAvIDIgLSA0LCBI"
            "IC0gMzApKSwgaW5uZXIgPSByIC0gTWF0aC5tYXgoNiwgciAqIDAuMik7CiAgICBjb25zdCBjeCA9"
            "IFcgLyAyLCBjeSA9IHIgKyA0OwogICAgY29uc3Qgbm9kZXMgPSBbcygicGF0aCIsIHsgY2xhc3M6"
            "ICJsZy1jaGFydC10cmFjayIsIGQ6IEMuYXJjUGF0aChjeCwgY3ksIHIsIGlubmVyLCAtTWF0aC5Q"
            "SSAvIDIsIE1hdGguUEkgLyAyKSB9KV07CiAgICBjb25zdCBkID0gQy5hcmNQYXRoKGN4LCBjeSwg"
            "ciwgaW5uZXIsIC1NYXRoLlBJIC8gMiwgLU1hdGguUEkgLyAyICsgTWF0aC5QSSAqIGZyYWMpOwog"
            "ICAgaWYgKGQpIG5vZGVzLnB1c2gocygicGF0aCIsIHsgY2xhc3M6ICJsZy1jaGFydC1maWxsIiwg"
            "ZCwgZmlsbDogY29sb3JzWzBdIH0pKTsKICAgIG5vZGVzLnB1c2gocygidGV4dCIsIHsgY2xhc3M6"
            "ICJsZy1jaGFydC1tZXRlci12YWx1ZSIsIHg6IFIoY3gpLCB5OiBSKGN5IC0gNCksICJ0ZXh0LWFu"
            "Y2hvciI6ICJtaWRkbGUiIH0sIFtmdih2YWwpXSkpOwogICAgbm9kZXMucHVzaChzKCJ0ZXh0Iiwg"
            "eyBjbGFzczogImxnLWNoYXJ0LW1ldGVyLWxhYmVsIiwgeDogUihjeCksIHk6IFIoY3kgKyAxOCks"
            "ICJ0ZXh0LWFuY2hvciI6ICJtaWRkbGUiIH0sIFtsYWJlbF0pKTsKICAgIHJldHVybiB7IG5vZGVz"
            "LCBsYWJlbDogYCR7bGFiZWx9OiAke2Z2KHZhbCl9IG9mICR7ZnYobWF4KX1gLCBsZWdlbmQ6IG51"
            "bGwsIGl0ZW1zOiBudWxsIH07CiAgfQoKICBDLmxpbmUgPSAoZWwsIG9wdHMpID0+IG1ha2VDaGFy"
            "dChlbCwgImxpbmUiLCBvcHRzLCByZW5kZXJMaW5lKTsKICBDLmJhciA9IChlbCwgb3B0cykgPT4g"
            "bWFrZUNoYXJ0KGVsLCAiYmFyIiwgb3B0cywgcmVuZGVyQmFyKTsKICBDLmRvbnV0ID0gKGVsLCBv"
            "cHRzKSA9PiBtYWtlQ2hhcnQoZWwsICJkb251dCIsIG9wdHMsIHJlbmRlckRvbnV0KTsKICBDLm1l"
            "dGVyID0gKGVsLCBvcHRzKSA9PiBtYWtlQ2hhcnQoZWwsICJtZXRlciIsIG9wdHMsIHJlbmRlck1l"
            "dGVyKTsKfSkoKTsKCi8vIFRhYmxlIGV4dHJhcy4gU29ydGluZzogPHRoIGRhdGEtbGctc29ydD4g"
            "aW4gYSAubGctdGFibGUuIEEgY2xpY2sgKG9yIEVudGVyL1NwYWNlIG9uIHRoZSBidXR0b24KLy8g"
            "dGhhdCBhdXRvLWluaXQgcHV0cyBpbnNpZGUgdGhlIGhlYWRlciwgdGhlIGtleWJvYXJkLW9wZXJh"
            "YmxlIHBhdHRlcm4pIGN5Y2xlcyBhcmlhLXNvcnQgdGhyb3VnaAovLyBhc2NlbmRpbmcsIGRlc2Nl"
            "bmRpbmcgYW5kIG5vbmUsIGFuZCBzb3J0cyB0aGUgdGJvZHkgcm93cyBieSB0aGF0IGNvbHVtbjsg"
            "Im5vbmUiIHJlc3RvcmVzIHRoZQovLyBvcmlnaW5hbCBvcmRlci4gQSBjZWxsJ3Mga2V5IGlzIGl0"
            "cyBkYXRhLXZhbHVlLCBlbHNlIGl0cyB0ZXh0LiBSb3dzIHdpdGggLmxnLXRhYmxlLWVtcHR5IHN0"
            "YXkgbGFzdC4KLy8gU2VsZWN0aW9uOiA8aW5wdXQgdHlwZT0iY2hlY2tib3giIGRhdGEtbGctc2Vs"
            "ZWN0LWFsbD4gaW4gdGhlIGhlYWRlciBhbmQgZGF0YS1sZy1zZWxlY3QgaW4gcm93czsKLy8gdGhl"
            "IGhlYWRlciBib3ggc2hvd3MgY2hlY2tlZCAvIHVuY2hlY2tlZCAvIGluZGV0ZXJtaW5hdGUsIHNl"
            "bGVjdGVkIHJvd3MgZ2V0IGRhdGEtbGctc2VsZWN0ZWQgKHRoZQovLyBDU1MgaG9vazsgdGhlIGNo"
            "ZWNrYm94IGlzIHRoZSBhY2Nlc3NpYmxlIHN0YXRlLCBhcmlhLXNlbGVjdGVkIGlzIG9ubHkgdmFs"
            "aWQgaW4gZ3JpZHMpLCBhbmQgdGhlCi8vIHRhYmxlIGZpcmVzIGEgYnViYmxpbmcgImxnLXNlbGVj"
            "dGlvbiIgZXZlbnQgd2l0aCBkZXRhaWwuY291bnQuCi8vIExHLnRhYmxlLmNvbXBhcmUoYSwgYik6"
            "IG51bWJlcnMgbnVtZXJpY2FsbHksIG90aGVyd2lzZSBuYXR1cmFsLCBjYXNlLWluc2Vuc2l0aXZl"
            "IGxvY2FsZUNvbXBhcmUuIFB1cmUuCkxHLnRhYmxlID0gewogIGNvbXBhcmUoYSwgYikgewogICAg"
            "Y29uc3QgbmEgPSB0eXBlb2YgYSA9PT0gIm51bWJlciIgPyBhIDogKFN0cmluZyhhKS50cmltKCkg"
            "PT09ICIiID8gTmFOIDogTnVtYmVyKGEpKTsKICAgIGNvbnN0IG5iID0gdHlwZW9mIGIgPT09ICJu"
            "dW1iZXIiID8gYiA6IChTdHJpbmcoYikudHJpbSgpID09PSAiIiA/IE5hTiA6IE51bWJlcihiKSk7"
            "CiAgICBpZiAoTnVtYmVyLmlzRmluaXRlKG5hKSAmJiBOdW1iZXIuaXNGaW5pdGUobmIpKSByZXR1"
            "cm4gbmEgPCBuYiA/IC0xIDogbmEgPiBuYiA/IDEgOiAwOwogICAgcmV0dXJuIFN0cmluZyhhKS5s"
            "b2NhbGVDb21wYXJlKFN0cmluZyhiKSwgdW5kZWZpbmVkLCB7IG51bWVyaWM6IHRydWUsIHNlbnNp"
            "dGl2aXR5OiAiYmFzZSIgfSk7CiAgfSwKfTsKCmNvbnN0IHRhYmxlT3JkZXIgPSBuZXcgV2Vha01h"
            "cCgpOyAgIC8vIHRib2R5IC0+IGl0cyByb3dzIGluIHRoZSBvcmlnaW5hbCBvcmRlcgoKZnVuY3Rp"
            "b24gc29ydEtleShyb3csIGNvbCkgewogIGNvbnN0IGNlbGwgPSByb3cuY2VsbHNbY29sXTsKICBp"
            "ZiAoIWNlbGwpIHJldHVybiAiIjsKICByZXR1cm4gY2VsbC5oYXNBdHRyaWJ1dGUoImRhdGEtdmFs"
            "dWUiKSA/IGNlbGwuZ2V0QXR0cmlidXRlKCJkYXRhLXZhbHVlIikgOiBjZWxsLnRleHRDb250ZW50"
            "LnRyaW0oKTsKfQoKLy8gV3JhcCBhIHNvcnRhYmxlIGhlYWRlcidzIGNvbnRlbnQgaW4gYSA8YnV0"
            "dG9uPiBzbyBUYWIsIEVudGVyIGFuZCBTcGFjZSB3b3JrIG5hdGl2ZWx5LgpmdW5jdGlvbiBwcmVw"
            "YXJlU29ydEhlYWRlcih0aCkgewogIGlmICh0aC5xdWVyeVNlbGVjdG9yKCJidXR0b24ubGctc29y"
            "dC1idG4iKSkgcmV0dXJuOwogIGNvbnN0IGJ0biA9IExHLnV0aWwuZWwoImJ1dHRvbiIsIHsgY2xh"
            "c3M6ICJsZy1zb3J0LWJ0biIsIGF0dHJzOiB7IHR5cGU6ICJidXR0b24iIH0gfSk7CiAgYnRuLmFw"
            "cGVuZCguLi5BcnJheS5mcm9tKHRoLmNoaWxkTm9kZXMpKTsKICB0aC5hcHBlbmQoYnRuKTsKICBp"
            "ZiAoIXRoLmhhc0F0dHJpYnV0ZSgiYXJpYS1zb3J0IikpIHRoLnNldEF0dHJpYnV0ZSgiYXJpYS1z"
            "b3J0IiwgIm5vbmUiKTsKfQoKZnVuY3Rpb24gYXBwbHlTb3J0KHRoKSB7CiAgY29uc3QgdGFibGUg"
            "PSB0aC5jbG9zZXN0KCJ0YWJsZSIpOwogIGNvbnN0IGJvZHkgPSB0YWJsZSAmJiB0YWJsZS50Qm9k"
            "aWVzWzBdOwogIGlmICghYm9keSkgcmV0dXJuOwogIGlmICghdGFibGVPcmRlci5oYXMoYm9keSkp"
            "IHRhYmxlT3JkZXIuc2V0KGJvZHksIEFycmF5LmZyb20oYm9keS5yb3dzKSk7CiAgY29uc3QgY3Vy"
            "ID0gdGguZ2V0QXR0cmlidXRlKCJhcmlhLXNvcnQiKTsKICBjb25zdCBuZXh0ID0gY3VyID09PSAi"
            "YXNjZW5kaW5nIiA/ICJkZXNjZW5kaW5nIiA6IGN1ciA9PT0gImRlc2NlbmRpbmciID8gIm5vbmUi"
            "IDogImFzY2VuZGluZyI7CiAgZm9yIChjb25zdCBoIG9mIHRhYmxlLnF1ZXJ5U2VsZWN0b3JBbGwo"
            "InRoW2RhdGEtbGctc29ydF0iKSkgeyBwcmVwYXJlU29ydEhlYWRlcihoKTsgaC5zZXRBdHRyaWJ1"
            "dGUoImFyaWEtc29ydCIsICJub25lIik7IH0KICB0aC5zZXRBdHRyaWJ1dGUoImFyaWEtc29ydCIs"
            "IG5leHQpOwogIGNvbnN0IGNvbCA9IHRoLmNlbGxJbmRleDsKICBjb25zdCBvcmlnaW5hbCA9IHRh"
            "YmxlT3JkZXIuZ2V0KGJvZHkpLmZpbHRlcigocikgPT4gci5wYXJlbnROb2RlID09PSBib2R5KTsK"
            "ICBjb25zdCBrbm93biA9IG5ldyBTZXQob3JpZ2luYWwpOwogIGNvbnN0IGV4dHJhID0gQXJyYXku"
            "ZnJvbShib2R5LnJvd3MpLmZpbHRlcigocikgPT4gIWtub3duLmhhcyhyKSk7ICAgLy8gcm93cyBh"
            "ZGRlZCBhZnRlciB0aGUgZmlyc3Qgc29ydAogIGxldCByb3dzID0gb3JpZ2luYWwuY29uY2F0KGV4"
            "dHJhKTsKICBjb25zdCBlbXB0eSA9IHJvd3MuZmlsdGVyKChyKSA9PiByLmNsYXNzTGlzdC5jb250"
            "YWlucygibGctdGFibGUtZW1wdHkiKSk7CiAgcm93cyA9IHJvd3MuZmlsdGVyKChyKSA9PiAhci5j"
            "bGFzc0xpc3QuY29udGFpbnMoImxnLXRhYmxlLWVtcHR5IikpOwogIGlmIChuZXh0ICE9PSAibm9u"
            "ZSIpIHsKICAgIGNvbnN0IGRpciA9IG5leHQgPT09ICJhc2NlbmRpbmciID8gMSA6IC0xOwogICAg"
            "cm93cyA9IHJvd3MubWFwKChyLCBpKSA9PiAoeyByLCBpLCBrOiBzb3J0S2V5KHIsIGNvbCkgfSkp"
            "CiAgICAgIC5zb3J0KCh4LCB5KSA9PiBkaXIgKiBMRy50YWJsZS5jb21wYXJlKHguaywgeS5rKSB8"
            "fCB4LmkgLSB5LmkpLm1hcCgoeCkgPT4geC5yKTsKICB9CiAgYm9keS5hcHBlbmQoLi4ucm93cywg"
            "Li4uZW1wdHkpOwp9CgpmdW5jdGlvbiBzeW5jU2VsZWN0aW9uKHRhYmxlKSB7CiAgY29uc3QgYm94"
            "ZXMgPSBBcnJheS5mcm9tKHRhYmxlLnF1ZXJ5U2VsZWN0b3JBbGwoIltkYXRhLWxnLXNlbGVjdF0i"
            "KSk7CiAgbGV0IGNvdW50ID0gMDsKICBmb3IgKGNvbnN0IGIgb2YgYm94ZXMpIHsKICAgIGNvbnN0"
            "IHRyID0gYi5jbG9zZXN0KCJ0ciIpOwogICAgaWYgKGIuY2hlY2tlZCkgY291bnQrKzsKICAgIGlm"
            "ICh0cikgdHIudG9nZ2xlQXR0cmlidXRlKCJkYXRhLWxnLXNlbGVjdGVkIiwgYi5jaGVja2VkKTsK"
            "ICB9CiAgZm9yIChjb25zdCBhbGwgb2YgdGFibGUucXVlcnlTZWxlY3RvckFsbCgiW2RhdGEtbGct"
            "c2VsZWN0LWFsbF0iKSkgewogICAgYWxsLmNoZWNrZWQgPSBib3hlcy5sZW5ndGggPiAwICYmIGNv"
            "dW50ID09PSBib3hlcy5sZW5ndGg7CiAgICBhbGwuaW5kZXRlcm1pbmF0ZSA9IGNvdW50ID4gMCAm"
            "JiBjb3VudCA8IGJveGVzLmxlbmd0aDsKICB9CiAgdGFibGUuZGlzcGF0Y2hFdmVudChuZXcgQ3Vz"
            "dG9tRXZlbnQoImxnLXNlbGVjdGlvbiIsIHsgYnViYmxlczogdHJ1ZSwgZGV0YWlsOiB7IGNvdW50"
            "IH0gfSkpOwp9CgovLyBIZWFkZXJzIHJlbmRlcmVkIGFmdGVyIGluaXQgKHRhYmxlcyBidWlsdCBv"
            "biBmZXRjaCkgYXJlIHByZXBhcmVkIGJ5IHRoZSBzaGFyZWQgb2JzZXJ2ZXIuCkxHLl9hZGRlZC5w"
            "dXNoKChuKSA9PiB7CiAgaWYgKG4ubWF0Y2hlcygidGhbZGF0YS1sZy1zb3J0XSIpKSBwcmVwYXJl"
            "U29ydEhlYWRlcihuKTsKICBmb3IgKGNvbnN0IHRoIG9mIG4ucXVlcnlTZWxlY3RvckFsbCgidGhb"
            "ZGF0YS1sZy1zb3J0XSIpKSBwcmVwYXJlU29ydEhlYWRlcih0aCk7Cn0pOwoKTEcuX2luaXQucHVz"
            "aCgoKSA9PiB7CiAgZm9yIChjb25zdCB0aCBvZiBkb2N1bWVudC5xdWVyeVNlbGVjdG9yQWxsKCJ0"
            "aFtkYXRhLWxnLXNvcnRdIikpIHByZXBhcmVTb3J0SGVhZGVyKHRoKTsKICBmb3IgKGNvbnN0IHQg"
            "b2YgZG9jdW1lbnQucXVlcnlTZWxlY3RvckFsbCgidGFibGUiKSkgewogICAgaWYgKHQucXVlcnlT"
            "ZWxlY3RvcigiW2RhdGEtbGctc2VsZWN0XSIpKSBzeW5jU2VsZWN0aW9uKHQpOwogIH0KICBkb2N1"
            "bWVudC5hZGRFdmVudExpc3RlbmVyKCJjbGljayIsIChlKSA9PiB7CiAgICBjb25zdCB0aCA9IGUu"
            "dGFyZ2V0ICYmIHR5cGVvZiBlLnRhcmdldC5jbG9zZXN0ID09PSAiZnVuY3Rpb24iID8gZS50YXJn"
            "ZXQuY2xvc2VzdCgidGhbZGF0YS1sZy1zb3J0XSIpIDogbnVsbDsKICAgIGlmICh0aCkgYXBwbHlT"
            "b3J0KHRoKTsKICB9KTsKICBkb2N1bWVudC5hZGRFdmVudExpc3RlbmVyKCJjaGFuZ2UiLCAoZSkg"
            "PT4gewogICAgY29uc3QgdCA9IGUudGFyZ2V0OwogICAgaWYgKCF0IHx8IHR5cGVvZiB0Lm1hdGNo"
            "ZXMgIT09ICJmdW5jdGlvbiIpIHJldHVybjsKICAgIGNvbnN0IHRhYmxlID0gdC5jbG9zZXN0KCJ0"
            "YWJsZSIpOwogICAgaWYgKCF0YWJsZSkgcmV0dXJuOwogICAgaWYgKHQubWF0Y2hlcygiW2RhdGEt"
            "bGctc2VsZWN0LWFsbF0iKSkgewogICAgICBmb3IgKGNvbnN0IGIgb2YgdGFibGUucXVlcnlTZWxl"
            "Y3RvckFsbCgiW2RhdGEtbGctc2VsZWN0XSIpKSBpZiAoIWIuZGlzYWJsZWQpIGIuY2hlY2tlZCA9"
            "IHQuY2hlY2tlZDsKICAgICAgc3luY1NlbGVjdGlvbih0YWJsZSk7CiAgICB9IGVsc2UgaWYgKHQu"
            "bWF0Y2hlcygiW2RhdGEtbGctc2VsZWN0XSIpKSB7CiAgICAgIHN5bmNTZWxlY3Rpb24odGFibGUp"
            "OwogICAgfQogIH0pOwp9KTsKCi8vIE5vdGlmaWNhdGlvbiBjZW50cmUgKExhZGFHbGFzcy5ub3Rp"
            "ZmljYXRpb25zKTogYSBzaG9ydCBoaXN0b3J5IG9mIGV2ZW50cyB3b3J0aCBrZWVwaW5nIGFmdGVy"
            "IHRoZQovLyB0b2FzdCBpcyBnb25lIChzY2FuIGZpbmlzaGVkLCBuZXcgZmluZGluZywgY2VydGlm"
            "aWNhdGUgZXhwaXJpbmcsIHN5bmMgZmFpbGVkKS4KLy8gICBub3RpZmljYXRpb25zKHtzdG9yYWdl"
            "S2V5LCBtYXggPSA1MCwgdG9hc3QgPSBmYWxzZSwgbG9jYWxlfSkg4oaSIGNlbnRlcgovLyAgICAg"
            "Y2VudGVyLmFkZCh7dGl0bGUsIGRlc2NyaXB0aW9uLCB0eXBlOiAiaW5mbyJ8Im9rInwid2FybiJ8"
            "ImJhZCIsIHRpbWUgPSBEYXRlLm5vdygpLCBocmVmLCByZWFkID0gZmFsc2V9KSDihpIgaWQKLy8g"
            "ICAgICAgKHJlYWQ6IHRydWUgYWRkcyBoaXN0b3J5OiBrZXB0LCBub3QgdG9hc3RlZCBvciBhbm5v"
            "dW5jZWQ7IG51bGwgd2hlbiBtYXggaXMgZnVsbCBvZiBuZXdlciBpdGVtcykKLy8gICAgIGNlbnRl"
            "ci5tYXJrUmVhZChpZCkgLyBtYXJrQWxsUmVhZCgpIC8gcmVtb3ZlKGlkKSAvIGNsZWFyKCkKLy8g"
            "ICAgIGNlbnRlci5saXN0KCkg4oaSIGNvcGllcywgbmV3ZXN0IGZpcnN0OyAgY2VudGVyLnVucmVh"
            "ZCgpIOKGkiBudW1iZXIKLy8gICAgIGNlbnRlci5vbigiY2hhbmdlIiwgZm4oe2l0ZW1zLCB1bnJl"
            "YWR9KSkg4oaSIG9mZjsgIGNlbnRlci5vbigic2VsZWN0IiwgZm4oaXRlbSkpIOKGkiBvZmYgKGFu"
            "IGl0ZW0gYWN0aXZhdGVkKQovLyAgICAgY2VudGVyLmF0dGFjaChidXR0b24pIOKGkiBkZXRhY2g7"
            "ICBjZW50ZXIub3Blbih0cmlnZ2VyPykgLyBjbG9zZSgpIC8gaXNPcGVuKCk7ICBjZW50ZXIucGFu"
            "ZWw7ICBjZW50ZXIuZGVzdHJveSgpCi8vICAgQSA8YnV0dG9uIGRhdGEtbGctbm90aWZpY2F0aW9u"
            "cz0iPHN0b3JhZ2VLZXk+Ij4gKGEgYmFyZSBhdHRyaWJ1dGU6IGEgY2VudHJlIG1hZGUgd2l0aG91"
            "dCBvbmUpIGlzCi8vICAgd2lyZWQgdG8gdGhlIG5ld2VzdCBjZW50cmUgbWFkZSB3aXRoIHRoYXQg"
            "a2V5LCB3aGVuZXZlciBlaXRoZXIgYXBwZWFycy4gVGhlIGJlbGwgZ2V0cyBhCi8vICAgLmxnLWNv"
            "dW50ZXIgYmFkZ2UgKCI5KyIgYWJvdmUgOSkgYW5kIGFyaWEtbGFiZWwgIk5vdGlmaWNhdGlvbnMs"
            "IDMgdW5yZWFkIi4KLy8gICBUaGUgcGFuZWwgaXMgYSBmbG9hdGluZyAubGctbm90aWZpY2F0aW9u"
            "cyAocm9sZT0iZGlhbG9nIiwgdGhlIExHLl9mbG9hdCBsYXllciBvZiBwb3BvdmVycyBhbmQKLy8g"
            "ICBtZW51cywgc28gaXQgbW92ZXMgaW50byB0aGUgbmV3ZXN0IG9wZW4gbW9kYWwsIGFsc28gd2hl"
            "biB0aGUgYmVsbCBpcyBlbHNld2hlcmUgb3IgbWlzc2luZyk6IGEgaGVhZGVyIHdpdGggIk1hcmsg"
            "YWxsIHJlYWQiLCB0aGUgaXRlbXMgZ3JvdXBlZCBUb2RheSAvCi8vICAgRWFybGllciAocm9sZT0i"
            "bGlzdCIpLCBlYWNoIHdpdGggYSB0eXBlIGljb24gYW5kIHN0cmlwZSwgdGl0bGUsIGRlc2NyaXB0"
            "aW9uLCByZWxhdGl2ZSB0aW1lLCBhbgovLyAgIHVucmVhZCBkb3QgYW5kIGEgcmVtb3ZlIGJ1dHRv"
            "bjsgYSBsaW5rIG9ubHkgZm9yIGh0dHAocykgYW5kIHJlbGF0aXZlIGhyZWZzLiBPcGVuaW5nIGl0"
            "IG1hcmtzCi8vICAgbm90aGluZyByZWFkOyBhY3RpdmF0aW5nIGFuIGl0ZW0gZG9lcy4g4oaRIOKG"
            "kyBIb21lIEVuZCBtb3ZlIGJldHdlZW4gaXRlbXM7IEVzYyBjbG9zZXMgaXQgYW5kIHB1dHMKLy8g"
            "ICBmb2N1cyBiYWNrIG9uIHRoZSBiZWxsLiBBbGwgdGV4dCBnb2VzIGluIGFzIHRleHRDb250ZW50"
            "LgovLyAgIHRvYXN0OiB0cnVlIGFsc28gc2hvd3MgYSBMYWRhR2xhc3MudG9hc3QgcGVyIGFkZGVk"
            "IGl0ZW0gKHdhcm4gYXMgaW5mbzogdG9hc3RzIGhhdmUgbm8gd2FybiB0eXBlKTsKLy8gICBvdGhl"
            "cndpc2UgdGhlIGl0ZW0gaXMgYW5ub3VuY2VkIGluIGEgdmlzdWFsbHkgaGlkZGVuIHBvbGl0ZSBs"
            "aXZlIHJlZ2lvbi4KLy8gICBXaXRoIGEgc3RvcmFnZUtleSB0aGUgaXRlbXMgcGVyc2lzdCBpbiBs"
            "b2NhbFN0b3JhZ2UgYXMge3Y6IDEsIGl0ZW1zfTsgZXZlcnkgYWNjZXNzIGlzIGluCi8vICAgdHJ5"
            "L2NhdGNoLCBhbmQgd2hhdCBpcyBsb2FkZWQgaXMgdmFsaWRhdGVkICh3cm9uZyBzaGFwZXMgZHJv"
            "cHBlZCwgdGV4dCBjYXBwZWQsIGxpbmtzIGZpbHRlcmVkKS4KLy8gICBXaGF0IGlzIHNhdmVkIGFs"
            "d2F5cyBmaXRzIHRoZSA1MTIgS0IgbG9hZCBsaW1pdDogcGFzdCBpdCB0aGUgb2xkZXN0IGl0ZW1z"
            "IGFyZSBsZWZ0IG91dCBvZiB0aGUgc3RvcmUuCi8vIFB1cmUgaGVscGVycyAodW5pdC10ZXN0ZWQg"
            "aW4gTm9kZSk6IHJlbGF0aXZlKHRpbWUsIG5vdykg4oaSIHt2YWx1ZSwgdW5pdH0sIGFnbyh0aW1l"
            "LCBub3csIGxvY2FsZSksCi8vIGJ1Y2tldCh0aW1lLCBub3cpIOKGkiAidG9kYXkiIHwgImVhcmxp"
            "ZXIiLCBzYWZlSHJlZihoKSwgcGFyc2UodGV4dCwgbWF4KSwgc2VyaWFsaXplKGl0ZW1zKS4KKGZ1"
            "bmN0aW9uICgpIHsKICBjb25zdCBUWVBFUyA9IFsiaW5mbyIsICJvayIsICJ3YXJuIiwgImJhZCJd"
            "OwogIGNvbnN0IENBUCA9IHsgdGl0bGU6IDIwMCwgZGVzY3JpcHRpb246IDEwMDAsIGhyZWY6IDIw"
            "NDgsIGlkOiA2NCwgc3RvcmU6IDUxMiAqIDEwMjQgfTsKICBjb25zdCBNQVhfVElNRSA9IDguNjRl"
            "MTU7ICAgLy8gdGhlIERhdGUgcmFuZ2UKICBjb25zdCBWRVJTSU9OID0gMTsKICBjb25zdCBoYXNE"
            "b20gPSB0eXBlb2YgZG9jdW1lbnQgIT09ICJ1bmRlZmluZWQiOwogIGNvbnN0IGlzTW9kYWwgPSAo"
            "ZCkgPT4geyB0cnkgeyByZXR1cm4gZC5tYXRjaGVzKCI6bW9kYWwiKTsgfSBjYXRjaCAoXykgeyBy"
            "ZXR1cm4gdHJ1ZTsgfSB9OwoKICAvLyAtLS0gcHVyZSBwYXJ0cyAtLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0KCiAgLy8gT25seSBodHRwOiwgaHR0cHM6IGFuZCBzYW1lLXNpdGUgcmVsYXRpdmUgbGlua3Mg"
            "KG5vIHByb3RvY29sLXJlbGF0aXZlIC8vaG9zdCBvciBcXGhvc3QpLiBUYWJzIGFuZAogIC8vIG5l"
            "d2xpbmVzIGFyZSBkcm9wcGVkIGFuZCB0aGUgZW5kcyB0cmltbWVkIHRoZSB3YXkKICAvLyBhIFVS"
            "TCBwYXJzZXIgZG9lcywgc28gImphdmFcdHNjcmlwdDoiIGNhbid0IHNuZWFrIHBhc3Q7IGFueSBv"
            "dGhlciBjb250cm9sIGNoYXJhY3RlciByZWZ1c2VzIGl0LgogIGZ1bmN0aW9uIHNhZmVIcmVmKGgp"
            "IHsKICAgIGlmICh0eXBlb2YgaCAhPT0gInN0cmluZyIgfHwgaC5sZW5ndGggPiBDQVAuaHJlZikg"
            "cmV0dXJuIG51bGw7CiAgICBjb25zdCBzID0gaC5yZXBsYWNlKC9bXHRcblxyXS9nLCAiIikucmVw"
            "bGFjZSgvXltcdTAwMDAtIF0rfFtcdTAwMDAtIF0rJC9nLCAiIik7CiAgICBpZiAoIXMgfHwgL1tc"
            "dTAwMDAtXHUwMDFGXHUwMDdGXS8udGVzdChzKSkgcmV0dXJuIG51bGw7CiAgICBpZiAoL15bXFwv"
            "XXsyfS8udGVzdChzKSkgcmV0dXJuIG51bGw7ICAgLy8gLy9ob3N0LCBcXGhvc3QsIC9caG9zdDog"
            "cHJvdG9jb2wtcmVsYXRpdmUsIHRoZXkgbGVhdmUgdGhlIHNpdGUKICAgIGNvbnN0IHNjaGVtZSA9"
            "IC9eKFthLXpBLVpdW2EtekEtWjAtOSsuLV0qKTovLmV4ZWMocyk7CiAgICBpZiAoc2NoZW1lICYm"
            "ICEvXmh0dHBzPyQvaS50ZXN0KHNjaGVtZVsxXSkpIHJldHVybiBudWxsOwogICAgcmV0dXJuIHM7"
            "CiAgfQoKICBmdW5jdGlvbiBjbGVhbihyYXcpIHsKICAgIGlmICghcmF3IHx8IHR5cGVvZiByYXcg"
            "IT09ICJvYmplY3QiIHx8IEFycmF5LmlzQXJyYXkocmF3KSkgcmV0dXJuIG51bGw7CiAgICBjb25z"
            "dCB7IGlkLCB0aXRsZSwgdGltZSB9ID0gcmF3OwogICAgaWYgKHR5cGVvZiBpZCAhPT0gInN0cmlu"
            "ZyIgfHwgIWlkIHx8IGlkLmxlbmd0aCA+IENBUC5pZCkgcmV0dXJuIG51bGw7CiAgICBpZiAodHlw"
            "ZW9mIHRpdGxlICE9PSAic3RyaW5nIikgcmV0dXJuIG51bGw7CiAgICBpZiAodHlwZW9mIHRpbWUg"
            "IT09ICJudW1iZXIiIHx8ICFOdW1iZXIuaXNGaW5pdGUodGltZSkgfHwgTWF0aC5hYnModGltZSkg"
            "PiBNQVhfVElNRSkgcmV0dXJuIG51bGw7CiAgICByZXR1cm4gewogICAgICBpZCwKICAgICAgdGl0"
            "bGU6IHRpdGxlLnNsaWNlKDAsIENBUC50aXRsZSksCiAgICAgIGRlc2NyaXB0aW9uOiB0eXBlb2Yg"
            "cmF3LmRlc2NyaXB0aW9uID09PSAic3RyaW5nIiA/IHJhdy5kZXNjcmlwdGlvbi5zbGljZSgwLCBD"
            "QVAuZGVzY3JpcHRpb24pIDogIiIsCiAgICAgIHR5cGU6IFRZUEVTLmluY2x1ZGVzKHJhdy50eXBl"
            "KSA/IHJhdy50eXBlIDogImluZm8iLAogICAgICB0aW1lLAogICAgICBocmVmOiBzYWZlSHJlZihy"
            "YXcuaHJlZiksCiAgICAgIHJlYWQ6IHJhdy5yZWFkID09PSB0cnVlLAogICAgfTsKICB9CgogIGNv"
            "bnN0IG5ld2VzdEZpcnN0ID0gKGEsIGIpID0+IGIudGltZSAtIGEudGltZTsgICAvLyBBcnJheS5w"
            "cm90b3R5cGUuc29ydCBpcyBzdGFibGUKCiAgZnVuY3Rpb24gcGFyc2UodGV4dCwgbWF4KSB7CiAg"
            "ICBpZiAodHlwZW9mIHRleHQgIT09ICJzdHJpbmciIHx8ICF0ZXh0IHx8IHRleHQubGVuZ3RoID4g"
            "Q0FQLnN0b3JlKSByZXR1cm4gW107CiAgICBsZXQgZGF0YTsKICAgIHRyeSB7IGRhdGEgPSBKU09O"
            "LnBhcnNlKHRleHQpOyB9IGNhdGNoIChfKSB7IHJldHVybiBbXTsgfQogICAgaWYgKCFkYXRhIHx8"
            "IHR5cGVvZiBkYXRhICE9PSAib2JqZWN0IiB8fCBkYXRhLnYgIT09IFZFUlNJT04gfHwgIUFycmF5"
            "LmlzQXJyYXkoZGF0YS5pdGVtcykpIHJldHVybiBbXTsKICAgIGNvbnN0IHNlZW4gPSBuZXcgU2V0"
            "KCk7CiAgICBjb25zdCBvdXQgPSBbXTsKICAgIGZvciAoY29uc3QgcmF3IG9mIGRhdGEuaXRlbXMp"
            "IHsKICAgICAgY29uc3QgaXRlbSA9IGNsZWFuKHJhdyk7CiAgICAgIGlmICghaXRlbSB8fCBzZWVu"
            "LmhhcyhpdGVtLmlkKSkgY29udGludWU7CiAgICAgIHNlZW4uYWRkKGl0ZW0uaWQpOwogICAgICBv"
            "dXQucHVzaChpdGVtKTsKICAgIH0KICAgIHJldHVybiBvdXQuc29ydChuZXdlc3RGaXJzdCkuc2xp"
            "Y2UoMCwgbWF4ID4gMCA/IG1heCA6IDUwKTsKICB9CgogIGNvbnN0IHNlcmlhbGl6ZSA9IChpdGVt"
            "cykgPT4gSlNPTi5zdHJpbmdpZnkoeyB2OiBWRVJTSU9OLCBpdGVtcyB9KTsKCiAgLy8gZml0U3Rv"
            "cmUoaXRlbXMpOiBzZXJpYWxpemUgdGhlIG5ld2VzdCBpdGVtcyAoaXRlbXMgYXJlIG5ld2VzdCBm"
            "aXJzdCkgdGhhdCBmaXQgaW4gQ0FQLnN0b3JlLCBzbwogIC8vIHdoYXQgaXMgc2F2ZWQgaXMgbmV2"
            "ZXIgc29tZXRoaW5nIHBhcnNlKCkgcmVqZWN0czsgdGhlIG9sZGVzdCBhcmUgbGVmdCBvdXQgb2Yg"
            "dGhlIHN0b3JlLgogIGZ1bmN0aW9uIGZpdFN0b3JlKGxpc3QpIHsKICAgIGxldCBuID0gbGlzdC5s"
            "ZW5ndGg7CiAgICBsZXQgdGV4dCA9IHNlcmlhbGl6ZShsaXN0KTsKICAgIGlmICh0ZXh0Lmxlbmd0"
            "aCA8PSBDQVAuc3RvcmUpIHJldHVybiB0ZXh0OwogICAgbGV0IHNpemUgPSBzZXJpYWxpemUoW10p"
            "Lmxlbmd0aCAtIDE7ICAgLy8gdGhlIGl0ZW1zJyBKU09OIGFuZCB0aGVpciBjb21tYXMgZmlsbCB0"
            "aGUgcmVzdAogICAgbiA9IDA7CiAgICBmb3IgKGNvbnN0IGl0ZW0gb2YgbGlzdCkgewogICAgICBj"
            "b25zdCBhZGQgPSBKU09OLnN0cmluZ2lmeShpdGVtKS5sZW5ndGggKyAxOwogICAgICBpZiAoc2l6"
            "ZSArIGFkZCA+IENBUC5zdG9yZSkgYnJlYWs7CiAgICAgIHNpemUgKz0gYWRkOwogICAgICBuKys7"
            "CiAgICB9CiAgICB0ZXh0ID0gc2VyaWFsaXplKGxpc3Quc2xpY2UoMCwgbikpOwogICAgd2hpbGUg"
            "KG4gPiAwICYmIHRleHQubGVuZ3RoID4gQ0FQLnN0b3JlKSB0ZXh0ID0gc2VyaWFsaXplKGxpc3Qu"
            "c2xpY2UoMCwgLS1uKSk7ICAgLy8gbmV2ZXIsIGJ1dCBzYWZlCiAgICByZXR1cm4gdGV4dDsKICB9"
            "CgogIC8vIFRocmVzaG9sZHM6IHVuZGVyIDQ1IHMgIm5vdyI7IHRoZW4gbWludXRlcywgaG91cnMs"
            "IGRheXMgKHVuZGVyIDcpLCB3ZWVrcyAodW5kZXIgMzAgZGF5cyksCiAgLy8gbW9udGhzICh1bmRl"
            "ciBhIHllYXIpLCB5ZWFycy4gV2hvbGUgdW5pdHMsIHJvdW5kZWQgZG93biwgYXQgbGVhc3QgMS4g"
            "VGhlIGZ1dHVyZSBjb3VudHMgYXMgbm93LgogIGZ1bmN0aW9uIHJlbGF0aXZlKHRpbWUsIG5vdykg"
            "ewogICAgY29uc3QgcyA9IE51bWJlci5pc0Zpbml0ZSh0aW1lKSAmJiBOdW1iZXIuaXNGaW5pdGUo"
            "bm93KSA/IE1hdGgubWF4KDAsIChub3cgLSB0aW1lKSAvIDEwMDApIDogMDsKICAgIGNvbnN0IHdo"
            "b2xlID0gKHYpID0+IE1hdGgubWF4KDEsIE1hdGguZmxvb3IodikpOwogICAgY29uc3QgZCA9IHMg"
            "LyA4NjQwMDsKICAgIGlmIChzIDwgNDUpIHJldHVybiB7IHZhbHVlOiAwLCB1bml0OiAic2Vjb25k"
            "IiB9OwogICAgaWYgKHMgPCAzNjAwKSByZXR1cm4geyB2YWx1ZTogd2hvbGUocyAvIDYwKSwgdW5p"
            "dDogIm1pbnV0ZSIgfTsKICAgIGlmIChzIDwgODY0MDApIHJldHVybiB7IHZhbHVlOiB3aG9sZShz"
            "IC8gMzYwMCksIHVuaXQ6ICJob3VyIiB9OwogICAgaWYgKGQgPCA3KSByZXR1cm4geyB2YWx1ZTog"
            "d2hvbGUoZCksIHVuaXQ6ICJkYXkiIH07CiAgICBpZiAoZCA8IDMwKSByZXR1cm4geyB2YWx1ZTog"
            "d2hvbGUoZCAvIDcpLCB1bml0OiAid2VlayIgfTsKICAgIGlmIChkIDwgMzY1KSByZXR1cm4geyB2"
            "YWx1ZTogd2hvbGUoZCAvIDMwKSwgdW5pdDogIm1vbnRoIiB9OwogICAgcmV0dXJuIHsgdmFsdWU6"
            "IHdob2xlKGQgLyAzNjUpLCB1bml0OiAieWVhciIgfTsKICB9CgogIGNvbnN0IGZvcm1hdHRlcnMg"
            "PSBuZXcgTWFwKCk7CiAgZnVuY3Rpb24gYWdvKHRpbWUsIG5vdywgbG9jYWxlKSB7CiAgICBjb25z"
            "dCByID0gcmVsYXRpdmUodGltZSwgbm93KTsKICAgIGNvbnN0IGsgPSBsb2NhbGUgfHwgIiI7CiAg"
            "ICB0cnkgewogICAgICBpZiAoIWZvcm1hdHRlcnMuaGFzKGspKSBmb3JtYXR0ZXJzLnNldChrLCBu"
            "ZXcgSW50bC5SZWxhdGl2ZVRpbWVGb3JtYXQobG9jYWxlIHx8IHVuZGVmaW5lZCwgeyBudW1lcmlj"
            "OiAiYXV0byIsIHN0eWxlOiAic2hvcnQiIH0pKTsKICAgICAgcmV0dXJuIGZvcm1hdHRlcnMuZ2V0"
            "KGspLmZvcm1hdChyLnZhbHVlID09PSAwID8gMCA6IC1yLnZhbHVlLCByLnVuaXQpOwogICAgfSBj"
            "YXRjaCAoXykgewogICAgICByZXR1cm4gci52YWx1ZSA9PT0gMCA/ICJub3ciIDogYCR7ci52YWx1"
            "ZX0gJHtyLnVuaXR9JHtyLnZhbHVlID09PSAxID8gIiIgOiAicyJ9IGFnb2A7CiAgICB9CiAgfQoK"
            "ICAvLyBUb2RheTogdGhlIHNhbWUgbG9jYWwgY2FsZW5kYXIgZGF5IGFzIG5vdyAob3IgbGF0ZXIp"
            "OyBldmVyeXRoaW5nIGJlZm9yZSBpdCBpcyBFYXJsaWVyLgogIGZ1bmN0aW9uIGJ1Y2tldCh0aW1l"
            "LCBub3cpIHsKICAgIGlmICghTnVtYmVyLmlzRmluaXRlKHRpbWUpIHx8ICFOdW1iZXIuaXNGaW5p"
            "dGUobm93KSB8fCB0aW1lID49IG5vdykgcmV0dXJuICJ0b2RheSI7CiAgICBjb25zdCB0ID0gbmV3"
            "IERhdGUodGltZSksIG4gPSBuZXcgRGF0ZShub3cpOwogICAgcmV0dXJuIHQuZ2V0RnVsbFllYXIo"
            "KSA9PT0gbi5nZXRGdWxsWWVhcigpICYmIHQuZ2V0TW9udGgoKSA9PT0gbi5nZXRNb250aCgpICYm"
            "IHQuZ2V0RGF0ZSgpID09PSBuLmdldERhdGUoKSA/ICJ0b2RheSIgOiAiZWFybGllciI7CiAgfQoK"
            "ICAvLyAtLS0gc2hhcmVkIERPTSBiaXRzIC0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0KCiAgY29uc3QgcmVnaXN0"
            "cnkgPSBuZXcgTWFwKCk7ICAgICAvLyBzdG9yYWdlS2V5ICgiIiBmb3Igbm9uZSkgLT4gdGhlIG5l"
            "d2VzdCBjZW50cmUgbWFkZSB3aXRoIGl0CiAgY29uc3Qgb3duZXIgPSBuZXcgV2Vha01hcCgpOyAg"
            "ICAvLyBiZWxsIC0+IGRldGFjaCBmdW5jdGlvbiBvZiB0aGUgY2VudHJlIGl0IGlzIGF0dGFjaGVk"
            "IHRvCiAgbGV0IHNlcSA9IDA7CiAgbGV0IGxpdmUgPSBudWxsOwoKICBjb25zdCBzdmdJY29uID0g"
            "KHBhdGhzLCBjaXJjbGUpID0+IExHLnV0aWwuc3ZnKCJzdmciLCB7IGNsYXNzOiAibGctaWNvbiIs"
            "IHZpZXdCb3g6ICIwIDAgMjQgMjQiLCAiYXJpYS1oaWRkZW4iOiAidHJ1ZSIgfSwKICAgIChjaXJj"
            "bGUgPyBbTEcudXRpbC5zdmcoImNpcmNsZSIsIHsgY3g6IDEyLCBjeTogMTIsIHI6IDkgfSldIDog"
            "W10pLmNvbmNhdChwYXRocy5tYXAoKGQpID0+IExHLnV0aWwuc3ZnKCJwYXRoIiwgeyBkIH0pKSkp"
            "OwogIGNvbnN0IElDT05TID0geyAgIC8vIHRoZSBzcHJpdGUncyBpbmZvLCBjaGVjay1jaXJjbGUg"
            "YW5kIGFsZXJ0LCBhbmQgYSAhIGluIGEgY2lyY2xlIChhcyB0aGUgdG9hc3RzKQogICAgaW5mbzog"
            "KCkgPT4gc3ZnSWNvbihbIk0xMiAxMXY1LjVNMTIgNy41di4wMSJdLCB0cnVlKSwKICAgIG9rOiAo"
            "KSA9PiBzdmdJY29uKFsiTTggMTIuNWwzIDMgNS02Il0sIHRydWUpLAogICAgd2FybjogKCkgPT4g"
            "c3ZnSWNvbihbIk0xMiAzLjVsOS41IDE2LjVoLTE5TDEyIDMuNXoiLCAiTTEyIDEwdjQuNU0xMiAx"
            "Ny41di4wMSJdLCBmYWxzZSksCiAgICBiYWQ6ICgpID0+IHN2Z0ljb24oWyJNMTIgNy41djUuNU0x"
            "MiAxNi41di4wMSJdLCB0cnVlKSwKICB9OwoKICBmdW5jdGlvbiBzdG9yYWdlKCkgewogICAgaWYg"
            "KHR5cGVvZiB3aW5kb3cgPT09ICJ1bmRlZmluZWQiKSByZXR1cm4gbnVsbDsKICAgIHRyeSB7IHJl"
            "dHVybiB3aW5kb3cubG9jYWxTdG9yYWdlIHx8IG51bGw7IH0gY2F0Y2ggKF8pIHsgcmV0dXJuIG51"
            "bGw7IH0KICB9CgogIC8vIFRoZSBuZXdlc3Qgb3BlbiBtb2RhbCBob2xkcyB0aGUgbGl2ZSByZWdp"
            "b24gKHRoZSByZXN0IG9mIHRoZSBwYWdlIGlzIGluZXJ0IHdoaWxlIG9uZSBpcyBvcGVuKS4KICBm"
            "dW5jdGlvbiBhbm5vdW5jZSh0ZXh0KSB7CiAgICBpZiAoIWhhc0RvbSB8fCAhZG9jdW1lbnQuYm9k"
            "eSkgcmV0dXJuOwogICAgaWYgKCFsaXZlKSBsaXZlID0gTEcudXRpbC5lbCgiZGl2IiwgeyBjbGFz"
            "czogImxnLXNyLW9ubHkgbGctbm90aWZpY2F0aW9ucy1saXZlIiwgYXR0cnM6IHsgImFyaWEtbGl2"
            "ZSI6ICJwb2xpdGUiLCByb2xlOiAic3RhdHVzIiB9IH0pOwogICAgY29uc3QgbW9kYWxzID0gTEcu"
            "b3ZlcmxheSA/IExHLm92ZXJsYXkuc3RhY2soKS5maWx0ZXIoKGQpID0+IGQub3BlbiAmJiBkLmlz"
            "Q29ubmVjdGVkKSA6IFtdOwogICAgY29uc3QgaG9zdCA9IG1vZGFscy5sZW5ndGggPyBtb2RhbHNb"
            "bW9kYWxzLmxlbmd0aCAtIDFdIDogZG9jdW1lbnQuYm9keTsKICAgIGlmIChsaXZlLnBhcmVudE5v"
            "ZGUgIT09IGhvc3QpIGhvc3QuYXBwZW5kKGxpdmUpOwogICAgbGl2ZS50ZXh0Q29udGVudCA9ICIi"
            "OwogICAgLy8gQSBtb21lbnQgbGF0ZXIsIHNvIHRoZSBzYW1lIHRleHQgdHdpY2UgaXMgc3RpbGwg"
            "YSBjaGFuZ2UgdGhlIHNjcmVlbiByZWFkZXIgYW5ub3VuY2VzLgogICAgc2V0VGltZW91dCgoKSA9"
            "PiB7IGlmIChsaXZlKSBsaXZlLnRleHRDb250ZW50ID0gdGV4dDsgfSwgNTApOwogIH0KCiAgZnVu"
            "Y3Rpb24gd2lyZUJlbGxzKHJvb3QpIHsKICAgIGlmICghcm9vdCB8fCB0eXBlb2Ygcm9vdC5xdWVy"
            "eVNlbGVjdG9yQWxsICE9PSAiZnVuY3Rpb24iKSByZXR1cm47CiAgICBjb25zdCBmb3VuZCA9IEFy"
            "cmF5LmZyb20ocm9vdC5xdWVyeVNlbGVjdG9yQWxsKCJbZGF0YS1sZy1ub3RpZmljYXRpb25zXSIp"
            "KTsKICAgIGlmICh0eXBlb2Ygcm9vdC5tYXRjaGVzID09PSAiZnVuY3Rpb24iICYmIHJvb3QubWF0"
            "Y2hlcygiW2RhdGEtbGctbm90aWZpY2F0aW9uc10iKSkgZm91bmQudW5zaGlmdChyb290KTsKICAg"
            "IGZvciAoY29uc3QgYiBvZiBmb3VuZCkgewogICAgICBjb25zdCBjID0gcmVnaXN0cnkuZ2V0KGIu"
            "Z2V0QXR0cmlidXRlKCJkYXRhLWxnLW5vdGlmaWNhdGlvbnMiKSB8fCAiIik7CiAgICAgIGlmIChj"
            "ICYmICFjLl9oYXMoYikpIGMuYXR0YWNoKGIpOwogICAgfQogIH0KICBMRy5fYWRkZWQucHVzaCh3"
            "aXJlQmVsbHMpOwogIExHLl9pbml0LnB1c2goKCkgPT4gd2lyZUJlbGxzKGRvY3VtZW50KSk7Cgog"
            "IC8vIC0tLSB0aGUgY2VudHJlIC0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
            "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLQoKICBMRy5ub3RpZmljYXRp"
            "b25zID0gZnVuY3Rpb24gbm90aWZpY2F0aW9ucyhvcHRzKSB7CiAgICBjb25zdCBvID0gb3B0cyB8"
            "fCB7fTsKICAgIGNvbnN0IGtleSA9IHR5cGVvZiBvLnN0b3JhZ2VLZXkgPT09ICJzdHJpbmciID8g"
            "by5zdG9yYWdlS2V5IDogIiI7CiAgICBjb25zdCBtYXggPSBOdW1iZXIuaXNJbnRlZ2VyKG8ubWF4"
            "KSAmJiBvLm1heCA+IDAgPyBvLm1heCA6IDUwOwogICAgY29uc3QgdG9hc3QgPSAhIW8udG9hc3Q7"
            "CiAgICBjb25zdCBsb2NhbGUgPSAoKSA9PiBvLmxvY2FsZSB8fCAoaGFzRG9tICYmIGRvY3VtZW50"
            "LmRvY3VtZW50RWxlbWVudC5sYW5nKSB8fCB1bmRlZmluZWQ7CiAgICBjb25zdCBsaXN0ZW5lcnMg"
            "PSB7IGNoYW5nZTogbmV3IFNldCgpLCBzZWxlY3Q6IG5ldyBTZXQoKSB9OwogICAgY29uc3QgYmVs"
            "bHMgPSBuZXcgTWFwKCk7ICAgLy8gYnV0dG9uIC0+IHtjb3VudGVyLCBvbkNsaWNrLCBsYWJlbCwg"
            "YWRkZWRDbGFzc30KICAgIGxldCBpdGVtcyA9IGxvYWQoKTsKICAgIGxldCBwYW5lbCA9IG51bGws"
            "IGJvZHkgPSBudWxsLCBtYXJrQWxsID0gbnVsbCwgcGFuZWxJZCA9IG51bGwsIHRpbWVyID0gMDsK"
            "CiAgICBmdW5jdGlvbiBsb2FkKCkgewogICAgICBjb25zdCBzID0ga2V5ID8gc3RvcmFnZSgpIDog"
            "bnVsbDsKICAgICAgaWYgKCFzKSByZXR1cm4gW107CiAgICAgIHRyeSB7IHJldHVybiBwYXJzZShz"
            "LmdldEl0ZW0oa2V5KSwgbWF4KTsgfSBjYXRjaCAoXykgeyByZXR1cm4gW107IH0KICAgIH0KICAg"
            "IGZ1bmN0aW9uIHNhdmUoKSB7CiAgICAgIGNvbnN0IHMgPSBrZXkgPyBzdG9yYWdlKCkgOiBudWxs"
            "OwogICAgICBpZiAoIXMpIHJldHVybjsKICAgICAgdHJ5IHsgcy5zZXRJdGVtKGtleSwgZml0U3Rv"
            "cmUoaXRlbXMpKTsgfSBjYXRjaCAoXykgeyAvKiBmdWxsIG9yIGRlbmllZDogdGhlIGNlbnRyZSBz"
            "dGlsbCB3b3JrcyAqLyB9CiAgICB9CiAgICBmdW5jdGlvbiBlbWl0KHR5cGUsIGFyZykgewogICAg"
            "ICBmb3IgKGNvbnN0IGZuIG9mIEFycmF5LmZyb20obGlzdGVuZXJzW3R5cGVdKSkgewogICAgICAg"
            "IHRyeSB7IGZuKGFyZyk7IH0gY2F0Y2ggKGUpIHsgY29uc29sZS5lcnJvcigiTGFkYUdsYXNzLm5v"
            "dGlmaWNhdGlvbnM6IiwgZSk7IH0KICAgICAgfQogICAgfQogICAgY29uc3QgY29weSA9IChpKSA9"
            "PiBPYmplY3QuYXNzaWduKHt9LCBpKTsKICAgIGNvbnN0IGZpbmQgPSAoaWQpID0+IGl0ZW1zLmZp"
            "bmQoKGkpID0+IGkuaWQgPT09IGlkKTsKICAgIGNvbnN0IHVucmVhZCA9ICgpID0+IGl0ZW1zLnJl"
            "ZHVjZSgobiwgaSkgPT4gbiArIChpLnJlYWQgPyAwIDogMSksIDApOwoKICAgIGZ1bmN0aW9uIGNo"
            "YW5nZWQoKSB7CiAgICAgIHNhdmUoKTsKICAgICAgZm9yIChjb25zdCBiIG9mIGJlbGxzLmtleXMo"
            "KSkgcmVuZGVyQmVsbChiKTsKICAgICAgaWYgKHBhbmVsICYmIExHLl9mbG9hdC5zaG93bihwYW5l"
            "bCkpIHJlbmRlcigpOwogICAgICBlbWl0KCJjaGFuZ2UiLCB7IGl0ZW1zOiBpdGVtcy5tYXAoY29w"
            "eSksIHVucmVhZDogdW5yZWFkKCkgfSk7CiAgICB9CgogICAgZnVuY3Rpb24gbmV3SWQoKSB7CiAg"
            "ICAgIGxldCBpZDsKICAgICAgZG8geyBpZCA9ICJuIiArIERhdGUubm93KCkudG9TdHJpbmcoMzYp"
            "ICsgKCsrc2VxKS50b1N0cmluZygzNikgKyBNYXRoLnJhbmRvbSgpLnRvU3RyaW5nKDM2KS5zbGlj"
            "ZSgyLCA2KTsgfSB3aGlsZSAoZmluZChpZCkpOwogICAgICByZXR1cm4gaWQ7CiAgICB9CgogICAg"
            "Ly8gLS0tIGJlbGxzIC0tLQogICAgZnVuY3Rpb24gcmVuZGVyQmVsbChiKSB7CiAgICAgIGNvbnN0"
            "IHN0ID0gYmVsbHMuZ2V0KGIpOwogICAgICBjb25zdCBuID0gdW5yZWFkKCk7CiAgICAgIHN0LmNv"
            "dW50ZXIudGV4dENvbnRlbnQgPSBuID4gOSA/ICI5KyIgOiBTdHJpbmcobik7CiAgICAgIHN0LmNv"
            "dW50ZXIuaGlkZGVuID0gbiA9PT0gMDsKICAgICAgYi5zZXRBdHRyaWJ1dGUoImFyaWEtbGFiZWwi"
            "LCBuID8gYE5vdGlmaWNhdGlvbnMsICR7bn0gdW5yZWFkYCA6ICJOb3RpZmljYXRpb25zIik7CiAg"
            "ICB9CgogICAgZnVuY3Rpb24gYXR0YWNoKGIpIHsKICAgICAgaWYgKCFiIHx8ICFoYXNEb20pIHJl"
            "dHVybiAoKSA9PiB7fTsKICAgICAgaWYgKGJlbGxzLmhhcyhiKSkgcmV0dXJuICgpID0+IGRldGFj"
            "aChiKTsKICAgICAgY29uc3QgcHJldiA9IG93bmVyLmdldChiKTsKICAgICAgaWYgKHByZXYpIHBy"
            "ZXYoKTsKICAgICAgaWYgKCFwYW5lbElkKSBwYW5lbElkID0gTEcudXRpbC51aWQoImxnLW5vdGlm"
            "aWNhdGlvbnMiKTsKICAgICAgY29uc3Qgc3QgPSB7CiAgICAgICAgY291bnRlcjogTEcudXRpbC5l"
            "bCgic3BhbiIsIHsgY2xhc3M6ICJsZy1jb3VudGVyIGxnLWNvdW50ZXItZmxvYXQgbGctbm90aWZp"
            "Y2F0aW9ucy1jb3VudCIsIGF0dHJzOiB7ICJhcmlhLWhpZGRlbiI6ICJ0cnVlIiB9IH0pLAogICAg"
            "ICAgIGxhYmVsOiBiLmdldEF0dHJpYnV0ZSgiYXJpYS1sYWJlbCIpLAogICAgICAgIGFkZGVkQ2xh"
            "c3M6ICFiLmNsYXNzTGlzdC5jb250YWlucygibGctbm90aWZpY2F0aW9ucy1iZWxsIiksCiAgICAg"
            "ICAgb25DbGljazogKCkgPT4geyBpZiAoaXNPcGVuKCkpIGNsb3NlKCk7IGVsc2Ugb3BlbihiKTsg"
            "fSwKICAgICAgfTsKICAgICAgYmVsbHMuc2V0KGIsIHN0KTsKICAgICAgb3duZXIuc2V0KGIsICgp"
            "ID0+IGRldGFjaChiKSk7CiAgICAgIGIuY2xhc3NMaXN0LmFkZCgibGctbm90aWZpY2F0aW9ucy1i"
            "ZWxsIik7CiAgICAgIGlmIChiLnRhZ05hbWUgPT09ICJCVVRUT04iICYmICFiLmhhc0F0dHJpYnV0"
            "ZSgidHlwZSIpKSBiLnNldEF0dHJpYnV0ZSgidHlwZSIsICJidXR0b24iKTsKICAgICAgYi5zZXRB"
            "dHRyaWJ1dGUoImFyaWEtaGFzcG9wdXAiLCAiZGlhbG9nIik7CiAgICAgIGIuc2V0QXR0cmlidXRl"
            "KCJhcmlhLWV4cGFuZGVkIiwgImZhbHNlIik7CiAgICAgIGIuc2V0QXR0cmlidXRlKCJhcmlhLWNv"
            "bnRyb2xzIiwgcGFuZWxJZCk7CiAgICAgIGIuYXBwZW5kKHN0LmNvdW50ZXIpOwogICAgICBiLmFk"
            "ZEV2ZW50TGlzdGVuZXIoImNsaWNrIiwgc3Qub25DbGljayk7CiAgICAgIHJlbmRlckJlbGwoYik7"
            "CiAgICAgIHJldHVybiAoKSA9PiBkZXRhY2goYik7CiAgICB9CgogICAgZnVuY3Rpb24gZGV0YWNo"
            "KGIpIHsKICAgICAgY29uc3Qgc3QgPSBiZWxscy5nZXQoYik7CiAgICAgIGlmICghc3QpIHJldHVy"
            "bjsKICAgICAgaWYgKHBhbmVsICYmIExHLl9mbG9hdC5pc09wZW4ocGFuZWwpICYmIGIuZ2V0QXR0"
            "cmlidXRlKCJhcmlhLWV4cGFuZGVkIikgPT09ICJ0cnVlIikgY2xvc2UoKTsKICAgICAgYmVsbHMu"
            "ZGVsZXRlKGIpOwogICAgICBpZiAob3duZXIuZ2V0KGIpKSBvd25lci5kZWxldGUoYik7CiAgICAg"
            "IGIucmVtb3ZlRXZlbnRMaXN0ZW5lcigiY2xpY2siLCBzdC5vbkNsaWNrKTsKICAgICAgc3QuY291"
            "bnRlci5yZW1vdmUoKTsKICAgICAgZm9yIChjb25zdCBhIG9mIFsiYXJpYS1oYXNwb3B1cCIsICJh"
            "cmlhLWV4cGFuZGVkIiwgImFyaWEtY29udHJvbHMiXSkgYi5yZW1vdmVBdHRyaWJ1dGUoYSk7CiAg"
            "ICAgIGlmIChzdC5sYWJlbCA9PT0gbnVsbCkgYi5yZW1vdmVBdHRyaWJ1dGUoImFyaWEtbGFiZWwi"
            "KTsgZWxzZSBiLnNldEF0dHJpYnV0ZSgiYXJpYS1sYWJlbCIsIHN0LmxhYmVsKTsKICAgICAgaWYg"
            "KHN0LmFkZGVkQ2xhc3MpIGIuY2xhc3NMaXN0LnJlbW92ZSgibGctbm90aWZpY2F0aW9ucy1iZWxs"
            "Iik7CiAgICB9CgogICAgLy8gLS0tIHRoZSBwYW5lbCAtLS0KICAgIGZ1bmN0aW9uIGVuc3VyZVBh"
            "bmVsKCkgewogICAgICBpZiAocGFuZWwpIHJldHVybiBwYW5lbDsKICAgICAgY29uc3QgZWwgPSBM"
            "Ry51dGlsLmVsOwogICAgICBpZiAoIXBhbmVsSWQpIHBhbmVsSWQgPSBMRy51dGlsLnVpZCgibGct"
            "bm90aWZpY2F0aW9ucyIpOwogICAgICBtYXJrQWxsID0gZWwoImJ1dHRvbiIsIHsgY2xhc3M6ICJs"
            "Zy1idG4gbGctYnRuLWdob3N0IGxnLW5vdGlmaWNhdGlvbnMtbWFyay1hbGwiLCB0ZXh0OiAiTWFy"
            "ayBhbGwgcmVhZCIsIGF0dHJzOiB7IHR5cGU6ICJidXR0b24iIH0gfSk7CiAgICAgIGJvZHkgPSBl"
            "bCgiZGl2IiwgeyBjbGFzczogImxnLW5vdGlmaWNhdGlvbnMtYm9keSIgfSk7CiAgICAgIHBhbmVs"
            "ID0gZWwoImRpdiIsIHsgY2xhc3M6ICJsZy1ub3RpZmljYXRpb25zIiwgYXR0cnM6IHsgcm9sZTog"
            "ImRpYWxvZyIsICJhcmlhLWxhYmVsIjogIk5vdGlmaWNhdGlvbnMiLCBpZDogcGFuZWxJZCwgdGFi"
            "aW5kZXg6ICItMSIgfSB9LCBbCiAgICAgICAgZWwoImRpdiIsIHsgY2xhc3M6ICJsZy1ub3RpZmlj"
            "YXRpb25zLWhlYWQiIH0sIFtlbCgic3Ryb25nIiwgeyBjbGFzczogImxnLW5vdGlmaWNhdGlvbnMt"
            "dGl0bGUiLCB0ZXh0OiAiTm90aWZpY2F0aW9ucyIgfSksIG1hcmtBbGxdKSwKICAgICAgICBib2R5"
            "LAogICAgICBdKTsKICAgICAgbWFya0FsbC5hZGRFdmVudExpc3RlbmVyKCJjbGljayIsICgpID0+"
            "IG1hcmtBbGxSZWFkKCkpOwogICAgICBwYW5lbC5hZGRFdmVudExpc3RlbmVyKCJjbGljayIsIChl"
            "KSA9PiB7CiAgICAgICAgY29uc3QgdCA9IGUudGFyZ2V0ICYmIHR5cGVvZiBlLnRhcmdldC5jbG9z"
            "ZXN0ID09PSAiZnVuY3Rpb24iID8gZS50YXJnZXQgOiBudWxsOwogICAgICAgIGNvbnN0IHJvdyA9"
            "IHQgJiYgdC5jbG9zZXN0KCIubGctbm90aWZpY2F0aW9uIik7CiAgICAgICAgaWYgKCFyb3cgfHwg"
            "IXBhbmVsLmNvbnRhaW5zKHJvdykpIHJldHVybjsKICAgICAgICBjb25zdCBpZCA9IHJvdy5nZXRB"
            "dHRyaWJ1dGUoImRhdGEtaWQiKTsKICAgICAgICBpZiAodC5jbG9zZXN0KCIubGctbm90aWZpY2F0"
            "aW9uLXJlbW92ZSIpKSB7IHJlbW92ZShpZCk7IHJldHVybjsgfQogICAgICAgIGlmICh0LmNsb3Nl"
            "c3QoIi5sZy1ub3RpZmljYXRpb24tbWFpbiIpKSB7CiAgICAgICAgICBjb25zdCBpdGVtID0gZmlu"
            "ZChpZCk7CiAgICAgICAgICBpZiAoIWl0ZW0pIHJldHVybjsKICAgICAgICAgIG1hcmtSZWFkKGlk"
            "KTsKICAgICAgICAgIGVtaXQoInNlbGVjdCIsIGNvcHkoaXRlbSkpOwogICAgICAgIH0KICAgICAg"
            "fSk7CiAgICAgIHBhbmVsLmFkZEV2ZW50TGlzdGVuZXIoImtleWRvd24iLCAoZSkgPT4gewogICAg"
            "ICAgIGlmIChlLmRlZmF1bHRQcmV2ZW50ZWQgfHwgZS5pc0NvbXBvc2luZyB8fCBlLmN0cmxLZXkg"
            "fHwgZS5tZXRhS2V5IHx8IGUuYWx0S2V5KSByZXR1cm47CiAgICAgICAgY29uc3QgbSA9IEFycmF5"
            "LmZyb20ocGFuZWwucXVlcnlTZWxlY3RvckFsbCgiLmxnLW5vdGlmaWNhdGlvbi1tYWluIikpOwog"
            "ICAgICAgIGNvbnN0IGsgPSBlLmtleSB8fCAiIjsKICAgICAgICBpZiAoIW0ubGVuZ3RoIHx8ICFb"
            "IkFycm93RG93biIsICJBcnJvd1VwIiwgIkhvbWUiLCAiRW5kIl0uaW5jbHVkZXMoaykpIHJldHVy"
            "bjsKICAgICAgICBjb25zdCByb3cgPSBlLnRhcmdldCAmJiB0eXBlb2YgZS50YXJnZXQuY2xvc2Vz"
            "dCA9PT0gImZ1bmN0aW9uIiA/IGUudGFyZ2V0LmNsb3Nlc3QoIi5sZy1ub3RpZmljYXRpb24iKSA6"
            "IG51bGw7CiAgICAgICAgY29uc3QgY3VyID0gcm93ID8gbS5pbmRleE9mKHJvdy5xdWVyeVNlbGVj"
            "dG9yKCIubGctbm90aWZpY2F0aW9uLW1haW4iKSkgOiAtMTsKICAgICAgICBjb25zdCBuID0gbS5s"
            "ZW5ndGg7CiAgICAgICAgY29uc3QgbmV4dCA9IGsgPT09ICJIb21lIiA/IDAgOiBrID09PSAiRW5k"
            "IiA/IG4gLSAxCiAgICAgICAgICA6IGsgPT09ICJBcnJvd0Rvd24iID8gKGN1ciA8IDAgPyAwIDog"
            "KGN1ciArIDEpICUgbikgOiAoY3VyIDwgMCA/IG4gLSAxIDogKGN1ciAtIDEgKyBuKSAlIG4pOwog"
            "ICAgICAgIGUucHJldmVudERlZmF1bHQoKTsKICAgICAgICBtW25leHRdLmZvY3VzKCk7CiAgICAg"
            "IH0pOwogICAgICByZXR1cm4gcGFuZWw7CiAgICB9CgogICAgZnVuY3Rpb24gcm93KGl0ZW0sIG5v"
            "dykgewogICAgICBjb25zdCBlbCA9IExHLnV0aWwuZWw7CiAgICAgIGNvbnN0IGxpID0gZWwoImxp"
            "IiwgeyBjbGFzczogYGxnLW5vdGlmaWNhdGlvbiBsZy0ke2l0ZW0udHlwZX1gLCBhdHRyczogeyAi"
            "ZGF0YS1pZCI6IGl0ZW0uaWQgfSB9KTsKICAgICAgaWYgKCFpdGVtLnJlYWQpIGxpLnNldEF0dHJp"
            "YnV0ZSgiZGF0YS1sZy11bnJlYWQiLCAiIik7CiAgICAgIGNvbnN0IG1haW4gPSBpdGVtLmhyZWYK"
            "ICAgICAgICA/IGVsKCJhIiwgeyBjbGFzczogImxnLW5vdGlmaWNhdGlvbi1tYWluIiwgYXR0cnM6"
            "IHsgaHJlZjogaXRlbS5ocmVmIH0gfSkKICAgICAgICA6IGVsKCJidXR0b24iLCB7IGNsYXNzOiAi"
            "bGctbm90aWZpY2F0aW9uLW1haW4iLCBhdHRyczogeyB0eXBlOiAiYnV0dG9uIiB9IH0pOwogICAg"
            "ICAvLyBOdWxscyBmaWx0ZXJlZCBvdXQ6IGEgcGxhaW4gYXBwZW5kIHdvdWxkIGFkZCB0aGUgdGV4"
            "dCAibnVsbCIuCiAgICAgIG1haW4uYXBwZW5kKC4uLlsKICAgICAgICBlbCgic3BhbiIsIHsgY2xh"
            "c3M6ICJsZy1ub3RpZmljYXRpb24taWNvbiIsIGF0dHJzOiB7ICJhcmlhLWhpZGRlbiI6ICJ0cnVl"
            "IiB9IH0sIFtJQ09OU1tpdGVtLnR5cGVdKCldKSwKICAgICAgICBlbCgic3BhbiIsIHsgY2xhc3M6"
            "ICJsZy1ub3RpZmljYXRpb24tdGV4dCIgfSwgWwogICAgICAgICAgaXRlbS5yZWFkID8gbnVsbCA6"
            "IGVsKCJzcGFuIiwgeyBjbGFzczogImxnLXNyLW9ubHkiLCB0ZXh0OiAiVW5yZWFkOiAiIH0pLAog"
            "ICAgICAgICAgZWwoInNwYW4iLCB7IGNsYXNzOiAibGctbm90aWZpY2F0aW9uLXRpdGxlIiwgdGV4"
            "dDogaXRlbS50aXRsZSB9KSwKICAgICAgICAgIGl0ZW0uZGVzY3JpcHRpb24gPyBlbCgic3BhbiIs"
            "IHsgY2xhc3M6ICJsZy1ub3RpZmljYXRpb24tZGVzYyIsIHRleHQ6IGl0ZW0uZGVzY3JpcHRpb24g"
            "fSkgOiBudWxsLAogICAgICAgICAgZWwoInRpbWUiLCB7IGNsYXNzOiAibGctbm90aWZpY2F0aW9u"
            "LXRpbWUiLCB0ZXh0OiBhZ28oaXRlbS50aW1lLCBub3csIGxvY2FsZSgpKSwgYXR0cnM6IHsgZGF0"
            "ZXRpbWU6IG5ldyBEYXRlKGl0ZW0udGltZSkudG9JU09TdHJpbmcoKSB9IH0pLAogICAgICAgIF0p"
            "LAogICAgICAgIGl0ZW0ucmVhZCA/IG51bGwgOiBlbCgic3BhbiIsIHsgY2xhc3M6ICJsZy1ub3Rp"
            "ZmljYXRpb24tZG90IiwgYXR0cnM6IHsgImFyaWEtaGlkZGVuIjogInRydWUiIH0gfSksCiAgICAg"
            "IF0uZmlsdGVyKEJvb2xlYW4pKTsKICAgICAgY29uc3QgeCA9IGVsKCJidXR0b24iLCB7IGNsYXNz"
            "OiAibGctbm90aWZpY2F0aW9uLXJlbW92ZSIsIGF0dHJzOiB7IHR5cGU6ICJidXR0b24iLCAiYXJp"
            "YS1sYWJlbCI6IGBSZW1vdmU6ICR7aXRlbS50aXRsZX1gIH0gfSwKICAgICAgICBbc3ZnSWNvbihb"
            "Ik02IDZsMTIgMTJNMTggNkw2IDE4Il0pXSk7CiAgICAgIGxpLmFwcGVuZChtYWluLCB4KTsKICAg"
            "ICAgcmV0dXJuIGxpOwogICAgfQoKICAgIC8vIFJlYnVpbGRzIHRoZSBsaXN0LiBGb2N1cyBvbiBh"
            "biBpdGVtIChvciBpdHMgcmVtb3ZlIGJ1dHRvbikgc3RheXMgb24gdGhhdCBpdGVtOyB3aGVuIHRo"
            "ZSBpdGVtIGlzCiAgICAvLyBnb25lIGl0IG1vdmVzIHRvIHRoZSBvbmUgdGhhdCB0b29rIGl0cyBw"
            "bGFjZSwgZWxzZSB0aGUgcGFuZWwgaXRzZWxmLgogICAgZnVuY3Rpb24gcmVuZGVyKCkgewogICAg"
            "ICBjb25zdCBlbCA9IExHLnV0aWwuZWw7CiAgICAgIGNvbnN0IGEgPSBkb2N1bWVudC5hY3RpdmVF"
            "bGVtZW50OwogICAgICBjb25zdCBvbGRSb3dzID0gQXJyYXkuZnJvbShib2R5LnF1ZXJ5U2VsZWN0"
            "b3JBbGwoIi5sZy1ub3RpZmljYXRpb24iKSk7CiAgICAgIGNvbnN0IGZvY3VzUm93ID0gYSAmJiBi"
            "b2R5LmNvbnRhaW5zKGEpID8gYS5jbG9zZXN0KCIubGctbm90aWZpY2F0aW9uIikgOiBudWxsOwog"
            "ICAgICBjb25zdCBmb2N1cyA9IGZvY3VzUm93ID8geyBpZDogZm9jdXNSb3cuZ2V0QXR0cmlidXRl"
            "KCJkYXRhLWlkIiksIHJlbW92ZTogISFhLmNsb3Nlc3QoIi5sZy1ub3RpZmljYXRpb24tcmVtb3Zl"
            "IiksIGluZGV4OiBvbGRSb3dzLmluZGV4T2YoZm9jdXNSb3cpIH0gOiBudWxsOwogICAgICBjb25z"
            "dCBub3cgPSBEYXRlLm5vdygpOwogICAgICBjb25zdCBncm91cHMgPSBbWyJ0b2RheSIsICJUb2Rh"
            "eSIsIFtdXSwgWyJlYXJsaWVyIiwgIkVhcmxpZXIiLCBbXV1dOwogICAgICBmb3IgKGNvbnN0IGl0"
            "ZW0gb2YgaXRlbXMpIGdyb3Vwc1tidWNrZXQoaXRlbS50aW1lLCBub3cpID09PSAidG9kYXkiID8g"
            "MCA6IDFdWzJdLnB1c2goaXRlbSk7CiAgICAgIGNvbnN0IHBhcnRzID0gW107CiAgICAgIGZvciAo"
            "Y29uc3QgWywgbGFiZWwsIGxpc3RdIG9mIGdyb3VwcykgewogICAgICAgIGlmICghbGlzdC5sZW5n"
            "dGgpIGNvbnRpbnVlOwogICAgICAgIGNvbnN0IGdpZCA9IExHLnV0aWwudWlkKCJsZy1ub3RpZmlj"
            "YXRpb25zLWdyb3VwIik7CiAgICAgICAgcGFydHMucHVzaChlbCgicCIsIHsgY2xhc3M6ICJsZy1u"
            "b3RpZmljYXRpb25zLWdyb3VwIiwgdGV4dDogbGFiZWwsIGF0dHJzOiB7IGlkOiBnaWQgfSB9KSwK"
            "ICAgICAgICAgIGVsKCJ1bCIsIHsgY2xhc3M6ICJsZy1ub3RpZmljYXRpb25zLWxpc3QiLCBhdHRy"
            "czogeyByb2xlOiAibGlzdCIsICJhcmlhLWxhYmVsbGVkYnkiOiBnaWQgfSB9LCBsaXN0Lm1hcCgo"
            "aSkgPT4gcm93KGksIG5vdykpKSk7CiAgICAgIH0KICAgICAgaWYgKCFpdGVtcy5sZW5ndGgpIHBh"
            "cnRzLnB1c2goZWwoInAiLCB7IGNsYXNzOiAibGctbm90aWZpY2F0aW9ucy1lbXB0eSIsIHRleHQ6"
            "ICJObyBub3RpZmljYXRpb25zIiB9KSk7CiAgICAgIGJvZHkucmVwbGFjZUNoaWxkcmVuKC4uLnBh"
            "cnRzKTsKICAgICAgLy8gQSBmb2N1c2VkIGJ1dHRvbiB0aGF0IGdldHMgZGlzYWJsZWQgZHJvcHMg"
            "Zm9jdXMgdG8gPGJvZHk+OiBtb3ZlIGl0IHRvIHRoZSBmaXJzdCBpdGVtIChvciB0aGUKICAgICAg"
            "Ly8gcGFuZWwpIGZpcnN0LCBzbyAiTWFyayBhbGwgcmVhZCIgZnJvbSB0aGUga2V5Ym9hcmQga2Vl"
            "cHMgZm9jdXMgaW4gdGhlIHBhbmVsLgogICAgICBpZiAodW5yZWFkKCkgPT09IDAgJiYgZG9jdW1l"
            "bnQuYWN0aXZlRWxlbWVudCA9PT0gbWFya0FsbCkgKGJvZHkucXVlcnlTZWxlY3RvcigiLmxnLW5v"
            "dGlmaWNhdGlvbi1tYWluIikgfHwgcGFuZWwpLmZvY3VzKCk7CiAgICAgIG1hcmtBbGwuZGlzYWJs"
            "ZWQgPSB1bnJlYWQoKSA9PT0gMDsKICAgICAgaWYgKGZvY3VzKSB7CiAgICAgICAgY29uc3Qgcm93"
            "cyA9IEFycmF5LmZyb20oYm9keS5xdWVyeVNlbGVjdG9yQWxsKCIubGctbm90aWZpY2F0aW9uIikp"
            "OwogICAgICAgIGNvbnN0IHNhbWUgPSByb3dzLmZpbmQoKHIpID0+IHIuZ2V0QXR0cmlidXRlKCJk"
            "YXRhLWlkIikgPT09IGZvY3VzLmlkKTsKICAgICAgICBjb25zdCB0YXJnZXQgPSBzYW1lID8gc2Ft"
            "ZS5xdWVyeVNlbGVjdG9yKGZvY3VzLnJlbW92ZSA/ICIubGctbm90aWZpY2F0aW9uLXJlbW92ZSIg"
            "OiAiLmxnLW5vdGlmaWNhdGlvbi1tYWluIikKICAgICAgICAgIDogcm93cy5sZW5ndGggPyByb3dz"
            "W01hdGgubWluKGZvY3VzLmluZGV4LCByb3dzLmxlbmd0aCAtIDEpXS5xdWVyeVNlbGVjdG9yKCIu"
            "bGctbm90aWZpY2F0aW9uLW1haW4iKSA6IHBhbmVsOwogICAgICAgIHRhcmdldC5mb2N1cygpOwog"
            "ICAgICB9CiAgICAgIGlmIChMRy5fZmxvYXQuc2hvd24ocGFuZWwpKSBMRy5fZmxvYXQudXBkYXRl"
            "KHBhbmVsKTsKICAgIH0KCiAgICBmdW5jdGlvbiB1cGRhdGVUaW1lcygpIHsKICAgICAgaWYgKCFw"
            "YW5lbCkgcmV0dXJuOwogICAgICBjb25zdCBub3cgPSBEYXRlLm5vdygpOwogICAgICBmb3IgKGNv"
            "bnN0IHQgb2YgcGFuZWwucXVlcnlTZWxlY3RvckFsbCgiLmxnLW5vdGlmaWNhdGlvbi10aW1lIikp"
            "IHsKICAgICAgICBjb25zdCBpdGVtID0gZmluZCh0LmNsb3Nlc3QoIi5sZy1ub3RpZmljYXRpb24i"
            "KS5nZXRBdHRyaWJ1dGUoImRhdGEtaWQiKSk7CiAgICAgICAgaWYgKGl0ZW0pIHQudGV4dENvbnRl"
            "bnQgPSBhZ28oaXRlbS50aW1lLCBub3csIGxvY2FsZSgpKTsKICAgICAgfQogICAgfQoKICAgIGZ1"
            "bmN0aW9uIGlzT3BlbigpIHsgcmV0dXJuICEhcGFuZWwgJiYgTEcuX2Zsb2F0LmlzT3BlbihwYW5l"
            "bCk7IH0KCiAgICBmdW5jdGlvbiBvcGVuKHRyaWdnZXIpIHsKICAgICAgaWYgKCFoYXNEb20gfHwg"
            "aXNPcGVuKCkpIHJldHVybjsKICAgICAgY29uc3QgdCA9IHRyaWdnZXIgJiYgdHJpZ2dlci5pc0Nv"
            "bm5lY3RlZCA/IHRyaWdnZXIgOiBBcnJheS5mcm9tKGJlbGxzLmtleXMoKSkuZmluZCgoYikgPT4g"
            "Yi5pc0Nvbm5lY3RlZCkgfHwgbnVsbDsKICAgICAgZW5zdXJlUGFuZWwoKTsKICAgICAgcmVuZGVy"
            "KCk7CiAgICAgIC8vIFRoZSBwYW5lbCBnb2VzIGludG8gdGhlIG5ld2VzdCBvcGVuIG1vZGFsIHdo"
            "ZW4gdGhlcmUgaXMgb25lIChhbnl3aGVyZSBlbHNlIHRoZSBtb2RhbCBtYWtlcyBpdAogICAgICAv"
            "LyBpbmVydCk6IHRocm91Z2ggdGhlIGJlbGwgd2hlbiB0aGUgYmVsbCBpcyBpbiB0aGF0IG1vZGFs"
            "LCBvdGhlcndpc2UgdGhyb3VnaCB0aGUgbW9kYWwgaXRzZWxmLgogICAgICBjb25zdCBtb2RhbHMg"
            "PSBMRy5vdmVybGF5ID8gTEcub3ZlcmxheS5zdGFjaygpLmZpbHRlcigoZCkgPT4gZC5vcGVuICYm"
            "IGQuaXNDb25uZWN0ZWQgJiYgaXNNb2RhbChkKSkgOiBbXTsKICAgICAgY29uc3QgdG9wID0gbW9k"
            "YWxzW21vZGFscy5sZW5ndGggLSAxXTsKICAgICAgY29uc3QgaG9zdCA9IHRvcCAmJiAhKHQgJiYg"
            "dG9wLmNvbnRhaW5zKHQpKSA/IHRvcCA6IHQ7CiAgICAgIGNvbnN0IGNvcm5lciA9ICgpID0+IHsK"
            "ICAgICAgICBjb25zdCB3ID0gZG9jdW1lbnQuZG9jdW1lbnRFbGVtZW50LmNsaWVudFdpZHRoOwog"
            "ICAgICAgIHJldHVybiB7IGxlZnQ6IHcgLSA4LCByaWdodDogdyAtIDgsIHRvcDogOCwgYm90dG9t"
            "OiA4LCB3aWR0aDogMCwgaGVpZ2h0OiAwIH07CiAgICAgIH07CiAgICAgIExHLl9mbG9hdC5vcGVu"
            "KHBhbmVsLCB7IGFuY2hvcjogdCA/ICgpID0+IHQuZ2V0Qm91bmRpbmdDbGllbnRSZWN0KCkgOiBj"
            "b3JuZXIsIHNpZGU6ICJib3R0b20iLCBob3N0LCB0cmlnZ2VyOiB0LAogICAgICAgIG9uQ2xvc2U6"
            "ICgpID0+IHsKICAgICAgICAgIGNsZWFySW50ZXJ2YWwodGltZXIpOwogICAgICAgICAgdGltZXIg"
            "PSAwOwogICAgICAgICAgZm9yIChjb25zdCBiIG9mIGJlbGxzLmtleXMoKSkgYi5zZXRBdHRyaWJ1"
            "dGUoImFyaWEtZXhwYW5kZWQiLCAiZmFsc2UiKTsKICAgICAgICB9IH0pOwogICAgICBpZiAodCAm"
            "JiBiZWxscy5oYXModCkpIHQuc2V0QXR0cmlidXRlKCJhcmlhLWV4cGFuZGVkIiwgInRydWUiKTsK"
            "ICAgICAgY29uc3QgZmlyc3QgPSBwYW5lbC5xdWVyeVNlbGVjdG9yKCIubGctbm90aWZpY2F0aW9u"
            "LW1haW4iKTsKICAgICAgKGZpcnN0IHx8IHBhbmVsKS5mb2N1cygpOwogICAgICB0aW1lciA9IHNl"
            "dEludGVydmFsKHVwZGF0ZVRpbWVzLCAzMDAwMCk7CiAgICB9CgogICAgZnVuY3Rpb24gY2xvc2Uo"
            "KSB7IGlmIChpc09wZW4oKSkgTEcuX2Zsb2F0LmNsb3NlKHBhbmVsLCB7IGZvY3VzOiB0cnVlIH0p"
            "OyB9CgogICAgLy8gLS0tIHRoZSBBUEkgLS0tCiAgICBmdW5jdGlvbiBhZGQobikgewogICAgICBj"
            "b25zdCBzcmMgPSBuIHx8IHt9OwogICAgICBjb25zdCBpdGVtID0gY2xlYW4oewogICAgICAgIGlk"
            "OiBuZXdJZCgpLAogICAgICAgIHRpdGxlOiBzcmMudGl0bGUgPT09IHVuZGVmaW5lZCB8fCBzcmMu"
            "dGl0bGUgPT09IG51bGwgPyAiIiA6IFN0cmluZyhzcmMudGl0bGUpLAogICAgICAgIGRlc2NyaXB0"
            "aW9uOiBzcmMuZGVzY3JpcHRpb24gPT09IHVuZGVmaW5lZCB8fCBzcmMuZGVzY3JpcHRpb24gPT09"
            "IG51bGwgPyAiIiA6IFN0cmluZyhzcmMuZGVzY3JpcHRpb24pLAogICAgICAgIHR5cGU6IHNyYy50"
            "eXBlLAogICAgICAgIHRpbWU6IHR5cGVvZiBzcmMudGltZSA9PT0gIm51bWJlciIgJiYgTnVtYmVy"
            "LmlzRmluaXRlKHNyYy50aW1lKSAmJiBNYXRoLmFicyhzcmMudGltZSkgPD0gTUFYX1RJTUUgPyBz"
            "cmMudGltZSA6IERhdGUubm93KCksCiAgICAgICAgaHJlZjogc3JjLmhyZWYsCiAgICAgICAgcmVh"
            "ZDogc3JjLnJlYWQgPT09IHRydWUsCiAgICAgIH0pOwogICAgICBjb25zdCBhdCA9IGl0ZW1zLmZp"
            "bmRJbmRleCgoaSkgPT4gaS50aW1lIDw9IGl0ZW0udGltZSk7CiAgICAgIGlmIChhdCA8IDApIGl0"
            "ZW1zLnB1c2goaXRlbSk7IGVsc2UgaXRlbXMuc3BsaWNlKGF0LCAwLCBpdGVtKTsKICAgICAgaWYg"
            "KGl0ZW1zLmxlbmd0aCA+IG1heCkgaXRlbXMubGVuZ3RoID0gbWF4OwogICAgICBpZiAoIWZpbmQo"
            "aXRlbS5pZCkpIHJldHVybiBudWxsOyAgIC8vIG9sZGVyIHRoYW4gZXZlcnl0aGluZyBrZXB0IGF0"
            "IG1heDogbm90IGFkZGVkLCBub3QgYW5ub3VuY2VkCiAgICAgIGNoYW5nZWQoKTsKICAgICAgaWYg"
            "KGl0ZW0ucmVhZCkgcmV0dXJuIGl0ZW0uaWQ7ICAgLy8gaGlzdG9yeSAoYWRkZWQgYXMgcmVhZCk6"
            "IGtlcHQsIG5vdCBhbm5vdW5jZWQKICAgICAgaWYgKHRvYXN0ICYmIExHLnRvYXN0KSBMRy50b2Fz"
            "dChpdGVtLnRpdGxlLCB7IHR5cGU6IGl0ZW0udHlwZSA9PT0gIndhcm4iID8gImluZm8iIDogaXRl"
            "bS50eXBlLCBkZXNjcmlwdGlvbjogaXRlbS5kZXNjcmlwdGlvbiB8fCB1bmRlZmluZWQgfSk7CiAg"
            "ICAgIGVsc2UgYW5ub3VuY2UoYE5ldyBub3RpZmljYXRpb246ICR7aXRlbS50aXRsZX1gKTsKICAg"
            "ICAgcmV0dXJuIGl0ZW0uaWQ7CiAgICB9CiAgICBmdW5jdGlvbiBtYXJrUmVhZChpZCkgewogICAg"
            "ICBjb25zdCBpID0gZmluZChpZCk7CiAgICAgIGlmICghaSB8fCBpLnJlYWQpIHJldHVybjsKICAg"
            "ICAgaS5yZWFkID0gdHJ1ZTsKICAgICAgY2hhbmdlZCgpOwogICAgfQogICAgZnVuY3Rpb24gbWFy"
            "a0FsbFJlYWQoKSB7CiAgICAgIGlmICghdW5yZWFkKCkpIHJldHVybjsKICAgICAgZm9yIChjb25z"
            "dCBpIG9mIGl0ZW1zKSBpLnJlYWQgPSB0cnVlOwogICAgICBjaGFuZ2VkKCk7CiAgICB9CiAgICBm"
            "dW5jdGlvbiByZW1vdmUoaWQpIHsKICAgICAgY29uc3QgYXQgPSBpdGVtcy5maW5kSW5kZXgoKGkp"
            "ID0+IGkuaWQgPT09IGlkKTsKICAgICAgaWYgKGF0IDwgMCkgcmV0dXJuOwogICAgICBpdGVtcy5z"
            "cGxpY2UoYXQsIDEpOwogICAgICBjaGFuZ2VkKCk7CiAgICB9CiAgICBmdW5jdGlvbiBjbGVhcigp"
            "IHsKICAgICAgaWYgKCFpdGVtcy5sZW5ndGgpIHJldHVybjsKICAgICAgaXRlbXMgPSBbXTsKICAg"
            "ICAgY2hhbmdlZCgpOwogICAgfQogICAgZnVuY3Rpb24gb24odHlwZSwgZm4pIHsKICAgICAgaWYg"
            "KCFsaXN0ZW5lcnNbdHlwZV0pIHRocm93IG5ldyBFcnJvcihgTGFkYUdsYXNzLm5vdGlmaWNhdGlv"
            "bnM6IHVua25vd24gZXZlbnQgJHt0eXBlfWApOwogICAgICBsaXN0ZW5lcnNbdHlwZV0uYWRkKGZu"
            "KTsKICAgICAgcmV0dXJuICgpID0+IGxpc3RlbmVyc1t0eXBlXS5kZWxldGUoZm4pOwogICAgfQog"
            "ICAgZnVuY3Rpb24gZGVzdHJveSgpIHsKICAgICAgY2xvc2UoKTsKICAgICAgZm9yIChjb25zdCBi"
            "IG9mIEFycmF5LmZyb20oYmVsbHMua2V5cygpKSkgZGV0YWNoKGIpOwogICAgICBpZiAocGFuZWwp"
            "IHBhbmVsLnJlbW92ZSgpOwogICAgICBjbGVhckludGVydmFsKHRpbWVyKTsKICAgICAgbGlzdGVu"
            "ZXJzLmNoYW5nZS5jbGVhcigpOyBsaXN0ZW5lcnMuc2VsZWN0LmNsZWFyKCk7CiAgICAgIGlmIChy"
            "ZWdpc3RyeS5nZXQoa2V5KSA9PT0gYXBpKSByZWdpc3RyeS5kZWxldGUoa2V5KTsKICAgIH0KCiAg"
            "ICBjb25zdCBhcGkgPSB7CiAgICAgIGFkZCwgbWFya1JlYWQsIG1hcmtBbGxSZWFkLCByZW1vdmUs"
            "IGNsZWFyLCBvbiwgYXR0YWNoLCBvcGVuLCBjbG9zZSwgaXNPcGVuLCBkZXN0cm95LAogICAgICBs"
            "aXN0OiAoKSA9PiBpdGVtcy5tYXAoY29weSksCiAgICAgIHVucmVhZCwKICAgICAgZ2V0IHBhbmVs"
            "KCkgeyByZXR1cm4gaGFzRG9tID8gZW5zdXJlUGFuZWwoKSA6IG51bGw7IH0sCiAgICAgIF9oYXM6"
            "IChiKSA9PiBiZWxscy5oYXMoYiksCiAgICB9OwogICAgcmVnaXN0cnkuc2V0KGtleSwgYXBpKTsK"
            "ICAgIGlmIChoYXNEb20pIHdpcmVCZWxscyhkb2N1bWVudCk7CiAgICByZXR1cm4gYXBpOwogIH07"
            "CgogIE9iamVjdC5hc3NpZ24oTEcubm90aWZpY2F0aW9ucywgeyByZWxhdGl2ZSwgYWdvLCBidWNr"
            "ZXQsIHNhZmVIcmVmLCBwYXJzZSwgc2VyaWFsaXplIH0pOwp9KSgpOwoKLy8gRG9ja2FibGUgcGFu"
            "ZWxzIChMYWRhR2xhc3MuZG9jayk6IHBhbmVscyBhcm91bmQgYSBtYWluIHZpZXcsIGluIGEgbGVm"
            "dCwgYSByaWdodCBhbmQgYSBib3R0b20KLy8gZG9jay4gQSBkb2NrIGhvbGRzIGZyYW1lcyAoc3Rh"
            "Y2tlZCwgb25lIGFib3ZlIG9yIGJlc2lkZSB0aGUgb3RoZXIpOyBhIGZyYW1lIGhvbGRzIG9uZSBv"
            "ciBtb3JlCi8vIHBhbmVscywgc2hvd24gYXMgdGFicy4gRWFjaCBwYW5lbCBtb3ZlcyBvbiBpdHMg"
            "b3duOiBkcmFnIGl0cyB0YWIgKG9yIGEgbG9uZSBwYW5lbCdzIGdyaXApIG9udG8KLy8gYSBzaWRl"
            "IGZvciBhIGZyYW1lIG9mIGl0cyBvd24gdGhlcmUsIG9yIG9udG8gYW5vdGhlciBmcmFtZSB0byBq"
            "b2luIGl0IGFzIGEgdGFiLiBGcmFtZXMgZm9sZCB0bwovLyBhIHJhaWwsIGRvY2tzIHJlc2l6ZSBm"
            "cm9tIHRoZWlyIGlubmVyIGVkZ2UuIFdoZXJlIGV2ZXJ5dGhpbmcgaXMsIHRoZSBkb2NrIHNpemVz"
            "IGFuZCBmb2xkcyBhcmUKLy8gcmVtZW1iZXJlZCBwZXIgYnJvd3NlciAobG9jYWxTdG9yYWdlLCB3"
            "aGVuIGl0J3MgYXZhaWxhYmxlKS4KLy8KLy8gTWFya3VwOiBhIC5sZy1kb2NrLWxheW91dCBob2xk"
            "aW5nIG9uZSBbZGF0YS1sZy1kb2NrLW1haW5dICh0aGUgdmlldykgYW5kIHBhbmVscwovLyAgIDxz"
            "ZWN0aW9uIGRhdGEtbGctZG9jay1wYW5lbD0icHJvcHMiIGRhdGEtbGctZG9jay1zaWRlPSJsZWZ0"
            "IiBkYXRhLWxnLWRvY2stZ3JvdXA9InRvb2xzIiBhcmlhLWxhYmVsPSJQcm9wcyI+4oCmPC9zZWN0"
            "aW9uPgovLyBkYXRhLWxnLWRvY2stc2lkZSBpcyB0aGUgZGVmYXVsdCBzaWRlIChsZWZ0LCByaWdo"
            "dCwgYm90dG9tKTsgcGFuZWxzIHdpdGggdGhlIHNhbWUKLy8gZGF0YS1sZy1kb2NrLWdyb3VwIHN0"
            "YXJ0IGFzIHRhYnMgb2Ygb25lIGZyYW1lIChpbiBtYXJrdXAgb3JkZXI7IHRoZSBmaXJzdCBpcyBz"
            "aG93bikuCi8vIGRhdGEtbGctZG9jay10aXRsZSwgd2hlbiBzZXQsIGlzIHRoZSB0YWIncyB0ZXh0"
            "IChlbHNlIGFyaWEtbGFiZWwpLgovLyAgIGRvY2suaW5pdChsYXlvdXQsIHtrZXksIHRvb2xzLCBv"
            "bkNoYW5nZX0pIOKGkiBjb250cm9sbGVyCi8vICAgICAgIGtleSAgICAgICBzdG9yYWdlIGtleSAo"
            "ZGVmYXVsdDogdGhlIGxheW91dCdzIGRhdGEtbGctZG9jayBvciBpdHMgaWQpCi8vICAgICAgIHRv"
            "b2xzICAgICBmYWxzZTogbm8gdGFicywgZ3JpcHMgb3IgZm9sZCBidXR0b25zICh0aGUgYXBwIGRy"
            "aXZlcyBpdCB0aHJvdWdoIHRoZSBjb250cm9sbGVyKQovLyAgICAgICBvbkNoYW5nZSAgY2FsbGVk"
            "IHdpdGggdGhlIHN0YXRlIGFmdGVyIGV2ZXJ5IGNoYW5nZSAoYWxzbyB0aGUgImxnLWRvY2stY2hh"
            "bmdlIiBldmVudCkKLy8gICBjb250cm9sbGVyLm1vdmUoaWQsIHNpZGUpIGEgZnJhbWUgb2YgaXRz"
            "IG93biBvbiB0aGF0IHNpZGUgwrcgLmpvaW4oaWQsIG90aGVySWQpIGEgdGFiIGJlc2lkZQovLyAg"
            "IG90aGVySWQgwrcgLmFjdGl2YXRlKGlkKSBzaG93IGl0cyB0YWIgKGFuZCB1bmZvbGQpIMK3IC5m"
            "b2xkKGlkLCBmb2xkZWQpIGl0cyBmcmFtZSDCtyAuc2lkZShpZCkgwrcKLy8gICAuYWN0aXZlKGlk"
            "KSDCtyAuZm9sZGVkKGlkKSDCtyAuc3RhdGUoKSDCtyAucmVzZXQoKSDCtyAuZGVzdHJveSgpCi8v"
            "IFRoZSB0YWIgYmFyIGFuZCB0aGUgZ3JpcCB3b3JrIGZyb20gdGhlIGtleWJvYXJkOiDihpAv4oaS"
            "L0hvbWUvRW5kIG1vdmUgYmV0d2VlbiB0YWJzLCBhbmQgdGhlIGdyaXAncwovLyBtZW51IChFbnRl"
            "cikgb2ZmZXJzIGV2ZXJ5IG1vdmUuIFNlcGFyYXRvcnM6IGRyYWcsIGFycm93IGtleXMgKFNoaWZ0"
            "OiBiaWdnZXIgc3RlcHMpLCBIb21lL0VuZCwKLy8gZG91YmxlLWNsaWNrIHJlc2V0cy4KLy8gUHVy"
            "ZSBoZWxwZXJzIGZvciBhcHBzIGFuZCB0ZXN0czogZG9jay5jbGVhbihzYXZlZCwgcGFuZWxzKSwg"
            "ZG9jay5zaXplcyhzdGF0ZSksCi8vIGRvY2suZml0KHNpemVzLCB3aWR0aCwgaGVpZ2h0KSwgZG9j"
            "ay5jbGFtcFNpemUoc2lkZSwgcHgsIHJvb20pLCBkb2NrLm1vdmVkIC8gZG9jay5qb2luZWQuCihm"
            "dW5jdGlvbiAoKSB7CiAgY29uc3QgU0lERVMgPSBbImxlZnQiLCAicmlnaHQiLCAiYm90dG9tIl07"
            "CiAgY29uc3QgREVGQVVMVF9TSVpFID0geyBsZWZ0OiAyNjAsIHJpZ2h0OiAzMDAsIGJvdHRvbTog"
            "MjYwIH07CiAgY29uc3QgTUlOID0geyBsZWZ0OiAxODAsIHJpZ2h0OiAxODAsIGJvdHRvbTogMTIw"
            "IH07CiAgY29uc3QgUkFJTCA9IDI4OwogIGNvbnN0IFNURVAgPSAxNjsKICBjb25zdCBOQU1FUyA9"
            "IHsgbGVmdDogImxlZnQiLCByaWdodDogInJpZ2h0IiwgYm90dG9tOiAiYm90dG9tIiB9OwoKICAv"
            "LyBUaGUgZnJhbWVzIGZvciB0aGUgcGFuZWxzJyBkZWZhdWx0czogcGVyIHNpZGUsIHBhbmVscyB3"
            "aXRoIHRoZSBzYW1lIGdyb3VwIHNoYXJlIGEgZnJhbWUuCiAgZnVuY3Rpb24gZGVmYXVsdHMocGFu"
            "ZWxzKSB7CiAgICBjb25zdCBmcmFtZXMgPSB7IGxlZnQ6IFtdLCByaWdodDogW10sIGJvdHRvbTog"
            "W10gfTsKICAgIGZvciAoY29uc3QgcCBvZiBwYW5lbHMpIHsKICAgICAgY29uc3Qgc2lkZSA9IFNJ"
            "REVTLmluY2x1ZGVzKHAuc2lkZSkgPyBwLnNpZGUgOiAibGVmdCI7CiAgICAgIGNvbnN0IGYgPSBw"
            "Lmdyb3VwICYmIGZyYW1lc1tzaWRlXS5maW5kKCh4KSA9PiB4Lmdyb3VwID09PSBwLmdyb3VwKTsK"
            "ICAgICAgaWYgKGYpIGYuaWRzLnB1c2gocC5pZCk7IGVsc2UgZnJhbWVzW3NpZGVdLnB1c2goeyBp"
            "ZHM6IFtwLmlkXSwgYWN0aXZlOiBwLmlkLCBncm91cDogcC5ncm91cCB8fCBudWxsIH0pOwogICAg"
            "fQogICAgZm9yIChjb25zdCBzaWRlIG9mIFNJREVTKSBmb3IgKGNvbnN0IGYgb2YgZnJhbWVzW3Np"
            "ZGVdKSBkZWxldGUgZi5ncm91cDsKICAgIHJldHVybiBmcmFtZXM7CiAgfQoKICAvLyBBIHNhdmVk"
            "IHN0YXRlIGNoZWNrZWQgYWdhaW5zdCB0aGUgcGFuZWxzICh7aWQsIHNpZGUsIGdyb3VwfSBlYWNo"
            "KTogZXZlcnkgcGFuZWwgaXMgaW4gZXhhY3RseQogIC8vIG9uZSBmcmFtZSwgdW5rbm93biBpZHMg"
            "YXJlIGRyb3BwZWQsIGVhY2ggZnJhbWUgc2hvd3Mgb25lIG9mIGl0cyBvd24gcGFuZWxzLCBzaXpl"
            "cyBhcmUgbnVtYmVycwogIC8vIHdpdGhpbiByZWFzb24uIEEgMi40IHN0YXRlICh7c2lkZXN9KSBi"
            "ZWNvbWVzIGZyYW1lczogdGhlIGRlZmF1bHQgb25lcywgZWFjaCBvbiBpdHMgc2F2ZWQgc2lkZS4K"
            "ICBmdW5jdGlvbiBjbGVhbihzYXZlZCwgcGFuZWxzKSB7CiAgICBjb25zdCBzID0gc2F2ZWQgJiYg"
            "dHlwZW9mIHNhdmVkID09PSAib2JqZWN0IiA/IHNhdmVkIDoge307CiAgICBjb25zdCBrbm93biA9"
            "IG5ldyBTZXQocGFuZWxzLm1hcCgocCkgPT4gcC5pZCkpOwogICAgY29uc3QgZnJhbWVzID0geyBs"
            "ZWZ0OiBbXSwgcmlnaHQ6IFtdLCBib3R0b206IFtdIH07CiAgICBjb25zdCBwbGFjZWQgPSBuZXcg"
            "U2V0KCk7CiAgICBpZiAocy5mcmFtZXMgJiYgdHlwZW9mIHMuZnJhbWVzID09PSAib2JqZWN0Iikg"
            "ewogICAgICBmb3IgKGNvbnN0IHNpZGUgb2YgU0lERVMpIHsKICAgICAgICBmb3IgKGNvbnN0IGYg"
            "b2YgQXJyYXkuaXNBcnJheShzLmZyYW1lc1tzaWRlXSkgPyBzLmZyYW1lc1tzaWRlXSA6IFtdKSB7"
            "CiAgICAgICAgICBjb25zdCBpZHMgPSBbLi4ubmV3IFNldChmICYmIEFycmF5LmlzQXJyYXkoZi5p"
            "ZHMpID8gZi5pZHMgOiBbXSldLmZpbHRlcigoaWQpID0+IGtub3duLmhhcyhpZCkgJiYgIXBsYWNl"
            "ZC5oYXMoaWQpKTsKICAgICAgICAgIGlmICghaWRzLmxlbmd0aCkgY29udGludWU7CiAgICAgICAg"
            "ICBpZHMuZm9yRWFjaCgoaWQpID0+IHBsYWNlZC5hZGQoaWQpKTsKICAgICAgICAgIGZyYW1lc1tz"
            "aWRlXS5wdXNoKHsgaWRzLCBhY3RpdmU6IGlkcy5pbmNsdWRlcyhmLmFjdGl2ZSkgPyBmLmFjdGl2"
            "ZSA6IGlkc1swXSB9KTsKICAgICAgICB9CiAgICAgIH0KICAgIH0gZWxzZSBpZiAocy5zaWRlcyAm"
            "JiB0eXBlb2Ygcy5zaWRlcyA9PT0gIm9iamVjdCIpIHsKICAgICAgY29uc3QgZnJlc2ggPSBkZWZh"
            "dWx0cyhwYW5lbHMpOwogICAgICBmb3IgKGNvbnN0IHNpZGUgb2YgU0lERVMpIHsKICAgICAgICBm"
            "b3IgKGNvbnN0IGYgb2YgZnJlc2hbc2lkZV0pIHsKICAgICAgICAgIGZvciAoY29uc3QgaWQgb2Yg"
            "Zi5pZHMpIHsKICAgICAgICAgICAgY29uc3QgdG8gPSBTSURFUy5pbmNsdWRlcyhzLnNpZGVzW2lk"
            "XSkgPyBzLnNpZGVzW2lkXSA6IHNpZGU7CiAgICAgICAgICAgIGNvbnN0IGludG8gPSBmcmFtZXNb"
            "dG9dLmZpbmQoKHgpID0+IHguZnJvbSA9PT0gZi5pZHNbMF0pOwogICAgICAgICAgICBpZiAoaW50"
            "bykgaW50by5pZHMucHVzaChpZCk7IGVsc2UgZnJhbWVzW3RvXS5wdXNoKHsgaWRzOiBbaWRdLCBh"
            "Y3RpdmU6IGlkLCBmcm9tOiBmLmlkc1swXSB9KTsKICAgICAgICAgICAgcGxhY2VkLmFkZChpZCk7"
            "CiAgICAgICAgICB9CiAgICAgICAgfQogICAgICB9CiAgICAgIGZvciAoY29uc3Qgc2lkZSBvZiBT"
            "SURFUykgZm9yIChjb25zdCBmIG9mIGZyYW1lc1tzaWRlXSkgZGVsZXRlIGYuZnJvbTsKICAgIH0K"
            "ICAgIC8vIFBhbmVscyB0aGUgc2F2ZWQgc3RhdGUgZGlkbid0IHBsYWNlIGdvIHdoZXJlIHRoZWly"
            "IGRlZmF1bHRzIHB1dCB0aGVtLgogICAgY29uc3QgZnJlc2ggPSBkZWZhdWx0cyhwYW5lbHMpOwog"
            "ICAgZm9yIChjb25zdCBzaWRlIG9mIFNJREVTKSB7CiAgICAgIGZvciAoY29uc3QgZiBvZiBmcmVz"
            "aFtzaWRlXSkgewogICAgICAgIGNvbnN0IGlkcyA9IGYuaWRzLmZpbHRlcigoaWQpID0+ICFwbGFj"
            "ZWQuaGFzKGlkKSk7CiAgICAgICAgaWYgKCFpZHMubGVuZ3RoKSBjb250aW51ZTsKICAgICAgICBj"
            "b25zdCBuZWFyID0gZnJhbWVzW3NpZGVdLmZpbmQoKHgpID0+IHguaWRzLnNvbWUoKGlkKSA9PiBm"
            "Lmlkcy5pbmNsdWRlcyhpZCkpKTsKICAgICAgICBpZiAobmVhcikgbmVhci5pZHMucHVzaCguLi5p"
            "ZHMpOyBlbHNlIGZyYW1lc1tzaWRlXS5wdXNoKHsgaWRzLCBhY3RpdmU6IGlkc1swXSB9KTsKICAg"
            "ICAgICBpZHMuZm9yRWFjaCgoaWQpID0+IHBsYWNlZC5hZGQoaWQpKTsKICAgICAgfQogICAgfQog"
            "ICAgY29uc3Qgc2l6ZXMgPSB7fTsKICAgIGZvciAoY29uc3Qgc2lkZSBvZiBTSURFUykgewogICAg"
            "ICBjb25zdCB2ID0gcy5zaXplcyAmJiBzLnNpemVzW3NpZGVdOwogICAgICBzaXplc1tzaWRlXSA9"
            "IHR5cGVvZiB2ID09PSAibnVtYmVyIiAmJiBOdW1iZXIuaXNGaW5pdGUodikgPyBNYXRoLnJvdW5k"
            "KE1hdGgubWluKDIwMDAsIE1hdGgubWF4KE1JTltzaWRlXSwgdikpKSA6IERFRkFVTFRfU0laRVtz"
            "aWRlXTsKICAgIH0KICAgIGNvbnN0IGZvbGRlZCA9IEFycmF5LmlzQXJyYXkocy5mb2xkZWQpID8g"
            "Wy4uLm5ldyBTZXQocy5mb2xkZWQuZmlsdGVyKChpZCkgPT4ga25vd24uaGFzKGlkKSkpXSA6IFtd"
            "OwogICAgcmV0dXJuIHsgZnJhbWVzLCBzaXplcywgZm9sZGVkIH07CiAgfQoKICBjb25zdCBmcmFt"
            "ZU9mID0gKHN0YXRlLCBpZCkgPT4gewogICAgZm9yIChjb25zdCBzaWRlIG9mIFNJREVTKSBmb3Ig"
            "KGNvbnN0IGYgb2Ygc3RhdGUuZnJhbWVzW3NpZGVdKSBpZiAoZi5pZHMuaW5jbHVkZXMoaWQpKSBy"
            "ZXR1cm4geyBzaWRlLCBmcmFtZTogZiB9OwogICAgcmV0dXJuIG51bGw7CiAgfTsKICBjb25zdCBm"
            "cmFtZUZvbGRlZCA9IChzdGF0ZSwgZikgPT4gZi5pZHMuZXZlcnkoKGlkKSA9PiBzdGF0ZS5mb2xk"
            "ZWQuaW5jbHVkZXMoaWQpKTsKCiAgLy8gV2hhdCBlYWNoIGRvY2sgdGFrZXMgb24gc2NyZWVuOiAw"
            "IHdoZW4gaXQgaGFzIG5vIGZyYW1lLCB0aGUgcmFpbCB3aGVuIGV2ZXJ5IGZyYW1lIGluIGl0IGlz"
            "CiAgLy8gZm9sZGVkLCBlbHNlIGl0cyBzaXplLgogIGZ1bmN0aW9uIHNpemVzKHN0YXRlKSB7CiAg"
            "ICBjb25zdCBvdXQgPSB7fTsKICAgIGZvciAoY29uc3Qgc2lkZSBvZiBTSURFUykgewogICAgICBj"
            "b25zdCBmcyA9IHN0YXRlLmZyYW1lc1tzaWRlXTsKICAgICAgb3V0W3NpZGVdID0gIWZzLmxlbmd0"
            "aCA/IDAgOiBmcy5ldmVyeSgoZikgPT4gZnJhbWVGb2xkZWQoc3RhdGUsIGYpKSA/IFJBSUwgOiBz"
            "dGF0ZS5zaXplc1tzaWRlXTsKICAgIH0KICAgIHJldHVybiBvdXQ7CiAgfQoKICAvLyBXaGF0IGZp"
            "dHM6IHRoZSBzaWRlIGRvY2tzIHRvZ2V0aGVyLCBhbmQgdGhlIGJvdHRvbSBkb2NrLCBsZWF2ZSB0"
            "aGUgbWFpbiB2aWV3IDM1ICUgb2YgdGhlIHJvb20KICAvLyAoYSBuYXJyb3cgd2luZG93IHNocmlu"
            "a3MgdGhlbSBpbiBwcm9wb3J0aW9uOyB0aGUgY2hvc2VuIHNpemVzIGFyZSBrZXB0IGZvciBhIHdp"
            "ZGVyIG9uZSkuCiAgZnVuY3Rpb24gZml0KHMsIHdpZHRoLCBoZWlnaHQpIHsKICAgIGNvbnN0IG91"
            "dCA9IHsgLi4ucyB9OwogICAgY29uc3Qgc2lkZXMgPSBzLmxlZnQgKyBzLnJpZ2h0OwogICAgaWYg"
            "KHdpZHRoID4gMCAmJiBzaWRlcyA+IHdpZHRoICogMC42NSkgeyBjb25zdCBrID0gKHdpZHRoICog"
            "MC42NSkgLyBzaWRlczsgb3V0LmxlZnQgPSBNYXRoLnJvdW5kKHMubGVmdCAqIGspOyBvdXQucmln"
            "aHQgPSBNYXRoLnJvdW5kKHMucmlnaHQgKiBrKTsgfQogICAgaWYgKGhlaWdodCA+IDAgJiYgcy5i"
            "b3R0b20gPiBoZWlnaHQgKiAwLjY1KSBvdXQuYm90dG9tID0gTWF0aC5yb3VuZChoZWlnaHQgKiAw"
            "LjY1KTsKICAgIHJldHVybiBvdXQ7CiAgfQoKICAvLyBBIGRvY2sgc2l6ZSB0aGUgcm9vbSBhbGxv"
            "d3M6IGF0IGxlYXN0IHRoZSBtaW5pbXVtLCBhbmQgdGhlIG1haW4gdmlldyBrZWVwcyAzNSAlIG9m"
            "IHRoZSByb29tLgogIGZ1bmN0aW9uIGNsYW1wU2l6ZShzaWRlLCBweCwgcm9vbSkgewogICAgcmV0"
            "dXJuIE1hdGgucm91bmQoTWF0aC5tYXgoTUlOW3NpZGVdLCBNYXRoLm1pbihweCwgTWF0aC5tYXgo"
            "TUlOW3NpZGVdLCByb29tICogMC42NSkpKSk7CiAgfQoKICAvLyBTdGF0ZSBjaGFuZ2VzIChwdXJl"
            "KTogdGFrZSBhIHBhbmVsIG91dCBvZiBpdHMgZnJhbWUsIHRoZW4gcHV0IGl0IHNvbWV3aGVyZS4K"
            "ICBmdW5jdGlvbiB3aXRob3V0KHN0YXRlLCBpZCkgewogICAgY29uc3Qgb3V0ID0geyAuLi5zdGF0"
            "ZSwgZnJhbWVzOiB7fSB9OwogICAgZm9yIChjb25zdCBzaWRlIG9mIFNJREVTKSB7CiAgICAgIG91"
            "dC5mcmFtZXNbc2lkZV0gPSBzdGF0ZS5mcmFtZXNbc2lkZV0ubWFwKChmKSA9PiB7CiAgICAgICAg"
            "aWYgKCFmLmlkcy5pbmNsdWRlcyhpZCkpIHJldHVybiB7IC4uLmYsIGlkczogWy4uLmYuaWRzXSB9"
            "OwogICAgICAgIGNvbnN0IGlkcyA9IGYuaWRzLmZpbHRlcigoeCkgPT4geCAhPT0gaWQpOwogICAg"
            "ICAgIHJldHVybiB7IGlkcywgYWN0aXZlOiBmLmFjdGl2ZSA9PT0gaWQgPyBpZHNbMF0gOiBmLmFj"
            "dGl2ZSB9OwogICAgICB9KS5maWx0ZXIoKGYpID0+IGYuaWRzLmxlbmd0aCk7CiAgICB9CiAgICBy"
            "ZXR1cm4gb3V0OwogIH0KICAvKiogVGhlIHN0YXRlIHdpdGggcGFuZWwgYGlkYCBhbG9uZSBpbiBh"
            "IG5ldyBmcmFtZSBhdCB0aGUgZW5kIG9mIGBzaWRlYC4gKi8KICBmdW5jdGlvbiBtb3ZlZChzdGF0"
            "ZSwgaWQsIHNpZGUpIHsKICAgIGNvbnN0IG91dCA9IHdpdGhvdXQoc3RhdGUsIGlkKTsKICAgIG91"
            "dC5mcmFtZXNbc2lkZV0gPSBbLi4ub3V0LmZyYW1lc1tzaWRlXSwgeyBpZHM6IFtpZF0sIGFjdGl2"
            "ZTogaWQgfV07CiAgICByZXR1cm4gb3V0OwogIH0KICAvKiogVGhlIHN0YXRlIHdpdGggcGFuZWwg"
            "YGlkYCBhZGRlZCAoYW5kIHNob3duKSBhcyBhIHRhYiBvZiB0aGUgZnJhbWUgdGhhdCBob2xkcyBg"
            "b3RoZXJgLiAqLwogIGZ1bmN0aW9uIGpvaW5lZChzdGF0ZSwgaWQsIG90aGVyKSB7CiAgICBpZiAo"
            "aWQgPT09IG90aGVyKSByZXR1cm4gc3RhdGU7CiAgICBjb25zdCBvdXQgPSB3aXRob3V0KHN0YXRl"
            "LCBpZCk7CiAgICBmb3IgKGNvbnN0IHMgb2YgU0lERVMpIG91dC5mcmFtZXNbc10gPSBvdXQuZnJh"
            "bWVzW3NdLm1hcCgoZikgPT4gKGYuaWRzLmluY2x1ZGVzKG90aGVyKSA/IHsgaWRzOiBbLi4uZi5p"
            "ZHMsIGlkXSwgYWN0aXZlOiBpZCB9IDogZikpOwogICAgcmV0dXJuIG91dDsKICB9CgogIGNvbnN0"
            "IHN0b3JhZ2UgPSB7CiAgICBsb2FkKGtleSkgeyB0cnkgeyByZXR1cm4gSlNPTi5wYXJzZShsb2Nh"
            "bFN0b3JhZ2UuZ2V0SXRlbShgbGctZG9jazoke2tleX1gKSB8fCAibnVsbCIpOyB9IGNhdGNoIHsg"
            "cmV0dXJuIG51bGw7IH0gfSwKICAgIHNhdmUoa2V5LCB2KSB7IHRyeSB7IGxvY2FsU3RvcmFnZS5z"
            "ZXRJdGVtKGBsZy1kb2NrOiR7a2V5fWAsIEpTT04uc3RyaW5naWZ5KHYpKTsgfSBjYXRjaCB7IC8q"
            "IHByaXZhdGUgbW9kZSBvciBibG9ja2VkICovIH0gfSwKICB9OwoKICBjb25zdCBHUklQID0gWyJN"
            "OSA1aC4wMU0xNSA1aC4wMU05IDEyaC4wMU0xNSAxMmguMDFNOSAxOWguMDFNMTUgMTloLjAxIl07"
            "CiAgY29uc3QgZm9sZFBhdGggPSAoc2lkZSwgZikgPT4gKHNpZGUgPT09ICJsZWZ0IiA/IChmID8g"
            "Ik05IDVsNyA3LTcgNyIgOiAiTTE1IDVsLTcgNyA3IDciKSA6IHNpZGUgPT09ICJyaWdodCIgPyAo"
            "ZiA/ICJNMTUgNWwtNyA3IDcgNyIgOiAiTTkgNWw3IDctNyA3IikgOiAoZiA/ICJNNSAxNWw3LTcg"
            "NyA3IiA6ICJNNSA5bDcgNyA3LTciKSk7CgogIGZ1bmN0aW9uIGluaXQobGF5b3V0LCBvcHRzKSB7"
            "CiAgICBjb25zdCBvID0gb3B0cyB8fCB7fTsKICAgIGNvbnN0IGtleSA9IG8ua2V5IHx8IGxheW91"
            "dC5nZXRBdHRyaWJ1dGUoImRhdGEtbGctZG9jayIpIHx8IGxheW91dC5pZCB8fCAibGF5b3V0IjsK"
            "ICAgIGNvbnN0IFUgPSBMRy51dGlsOwogICAgY29uc3QgdG9vbHMgPSBvLnRvb2xzICE9PSBmYWxz"
            "ZTsKICAgIGNvbnN0IHBhbmVsRWxzID0gQXJyYXkuZnJvbShsYXlvdXQucXVlcnlTZWxlY3RvckFs"
            "bCgiW2RhdGEtbGctZG9jay1wYW5lbF0iKSk7CiAgICBjb25zdCBwYW5lbHMgPSBwYW5lbEVscy5t"
            "YXAoKGVsKSA9PiAoeyBpZDogZWwuZ2V0QXR0cmlidXRlKCJkYXRhLWxnLWRvY2stcGFuZWwiKSwg"
            "c2lkZTogZWwuZ2V0QXR0cmlidXRlKCJkYXRhLWxnLWRvY2stc2lkZSIpLCBncm91cDogZWwuZ2V0"
            "QXR0cmlidXRlKCJkYXRhLWxnLWRvY2stZ3JvdXAiKSwgZWwgfSkpOwogICAgY29uc3QgYnlJZCA9"
            "IG5ldyBNYXAocGFuZWxzLm1hcCgocCkgPT4gW3AuaWQsIHBdKSk7CiAgICBjb25zdCBsYWJlbCA9"
            "IChpZCkgPT4geyBjb25zdCBwID0gYnlJZC5nZXQoaWQpOyByZXR1cm4gcC5lbC5nZXRBdHRyaWJ1"
            "dGUoImRhdGEtbGctZG9jay10aXRsZSIpIHx8IHAuZWwuZ2V0QXR0cmlidXRlKCJhcmlhLWxhYmVs"
            "IikgfHwgaWQ7IH07CiAgICBsZXQgc3RhdGUgPSBjbGVhbihzdG9yYWdlLmxvYWQoa2V5KSwgcGFu"
            "ZWxzKTsKICAgIGNvbnN0IGRvY2tzID0ge30sIGhhbmRsZXMgPSB7fTsKICAgIGNvbnN0IGNsZWFu"
            "dXAgPSBbXTsKICAgIGNvbnN0IGljb24gPSAocGF0aHMsIHdpZHRoID0gIjIiKSA9PiBVLnN2Zygi"
            "c3ZnIiwgeyBjbGFzczogImxnLWljb24iLCB2aWV3Qm94OiAiMCAwIDI0IDI0IiwgImFyaWEtaGlk"
            "ZGVuIjogInRydWUiIH0sCiAgICAgIHBhdGhzLm1hcCgoZCkgPT4gVS5zdmcoInBhdGgiLCB7IGQs"
            "IGZpbGw6ICJub25lIiwgc3Ryb2tlOiAiY3VycmVudENvbG9yIiwgInN0cm9rZS13aWR0aCI6IHdp"
            "ZHRoLCAic3Ryb2tlLWxpbmVjYXAiOiAicm91bmQiLCAic3Ryb2tlLWxpbmVqb2luIjogInJvdW5k"
            "IiB9KSkpOwoKICAgIGZvciAoY29uc3Qgc2lkZSBvZiBTSURFUykgewogICAgICBkb2Nrc1tzaWRl"
            "XSA9IFUuZWwoImRpdiIsIHsgY2xhc3M6ICJsZy1kb2NrIiwgYXR0cnM6IHsgImRhdGEtc2lkZSI6"
            "IHNpZGUgfSB9KTsKICAgICAgbGF5b3V0LmFwcGVuZChkb2Nrc1tzaWRlXSk7CiAgICB9CiAgICBm"
            "b3IgKGNvbnN0IHAgb2YgcGFuZWxzKSB7CiAgICAgIHAuZWwuY2xhc3NMaXN0LmFkZCgibGctZG9j"
            "ay1wYW5lbCIpOwogICAgICBpZiAoIXAuZWwuaWQpIHAuZWwuaWQgPSBVLnVpZCgibGctZG9jay1w"
            "YW5lbCIpOwogICAgfQoKICAgIC8vIFRoZSBtb3ZlIG1lbnUsIHNoYXJlZCBieSBldmVyeSBncmlw"
            "OiBtb3ZlIHRvIGEgc2lkZSwgYWRkIHRvIGFub3RoZXIgZnJhbWUgYXMgYSB0YWIsIGZvbGQuCiAg"
            "ICBjb25zdCBtZW51SWQgPSBVLnVpZCgibGctZG9jay1tZW51Iik7CiAgICBjb25zdCBtZW51ID0g"
            "VS5lbCgiZGl2IiwgeyBjbGFzczogImxnLW1lbnUgbGctZG9jay1tZW51IiwgYXR0cnM6IHsgcm9s"
            "ZTogIm1lbnUiLCBpZDogbWVudUlkLCAiYXJpYS1sYWJlbCI6ICJNb3ZlIHRoZSBwYW5lbCIgfSB9"
            "KTsKICAgIGRvY3VtZW50LmJvZHkuYXBwZW5kKG1lbnUpOwogICAgbGV0IG1lbnVGb3IgPSBudWxs"
            "OwogICAgZnVuY3Rpb24gZmlsbE1lbnUoaWQpIHsKICAgICAgbWVudUZvciA9IGlkOwogICAgICBj"
            "b25zdCBhdCA9IGZyYW1lT2Yoc3RhdGUsIGlkKTsKICAgICAgY29uc3QgYWxvbmUgPSBhdC5mcmFt"
            "ZS5pZHMubGVuZ3RoID09PSAxOwogICAgICBjb25zdCBpdGVtcyA9IFNJREVTLm1hcCgoc2lkZSkg"
            "PT4gVS5lbCgiYnV0dG9uIiwgewogICAgICAgIHRleHQ6IGFsb25lID8gYE1vdmUgdG8gdGhlICR7"
            "TkFNRVNbc2lkZV19YCA6IGBNb3ZlIHRvIHRoZSAke05BTUVTW3NpZGVdfSwgb24gaXRzIG93bmAs"
            "CiAgICAgICAgYXR0cnM6IHsgdHlwZTogImJ1dHRvbiIsIHJvbGU6ICJtZW51aXRlbSIsICJkYXRh"
            "LXZhbHVlIjogYHNpZGU6JHtzaWRlfWAsIC4uLihhbG9uZSAmJiBzaWRlID09PSBhdC5zaWRlID8g"
            "eyAiYXJpYS1kaXNhYmxlZCI6ICJ0cnVlIiB9IDoge30pIH0sCiAgICAgIH0pKTsKICAgICAgY29u"
            "c3Qgb3RoZXJzID0gW107CiAgICAgIGZvciAoY29uc3Qgc2lkZSBvZiBTSURFUykgZm9yIChjb25z"
            "dCBmIG9mIHN0YXRlLmZyYW1lc1tzaWRlXSkgaWYgKGYgIT09IGF0LmZyYW1lKSBvdGhlcnMucHVz"
            "aChmKTsKICAgICAgaWYgKG90aGVycy5sZW5ndGgpIGl0ZW1zLnB1c2goVS5lbCgiZGl2IiwgeyBj"
            "bGFzczogImxnLW1lbnUtc2VwIiwgYXR0cnM6IHsgcm9sZTogInNlcGFyYXRvciIgfSB9KSk7CiAg"
            "ICAgIGZvciAoY29uc3QgZiBvZiBvdGhlcnMpIGl0ZW1zLnB1c2goVS5lbCgiYnV0dG9uIiwgeyB0"
            "ZXh0OiBgQWRkIHRvICR7bGFiZWwoZi5hY3RpdmUpfSBhcyBhIHRhYmAsIGF0dHJzOiB7IHR5cGU6"
            "ICJidXR0b24iLCByb2xlOiAibWVudWl0ZW0iLCAiZGF0YS12YWx1ZSI6IGBqb2luOiR7Zi5hY3Rp"
            "dmV9YCB9IH0pKTsKICAgICAgaXRlbXMucHVzaChVLmVsKCJkaXYiLCB7IGNsYXNzOiAibGctbWVu"
            "dS1zZXAiLCBhdHRyczogeyByb2xlOiAic2VwYXJhdG9yIiB9IH0pLAogICAgICAgIFUuZWwoImJ1"
            "dHRvbiIsIHsgdGV4dDogZnJhbWVGb2xkZWQoc3RhdGUsIGF0LmZyYW1lKSA/ICJTaG93IHRoZSBw"
            "YW5lbCIgOiAiRm9sZCB0aGUgcGFuZWwiLCBhdHRyczogeyB0eXBlOiAiYnV0dG9uIiwgcm9sZTog"
            "Im1lbnVpdGVtIiwgImRhdGEtdmFsdWUiOiAiZm9sZCIgfSB9KSk7CiAgICAgIG1lbnUucmVwbGFj"
            "ZUNoaWxkcmVuKC4uLml0ZW1zKTsKICAgIH0KICAgIGNvbnN0IG9uU2VsZWN0ID0gKGUpID0+IHsK"
            "ICAgICAgY29uc3QgdiA9IGUuZGV0YWlsICYmIGUuZGV0YWlsLnZhbHVlOwogICAgICBpZiAoIW1l"
            "bnVGb3IgfHwgIXYpIHJldHVybjsKICAgICAgaWYgKHYgPT09ICJmb2xkIikgY3RsLmZvbGQobWVu"
            "dUZvciwgIWN0bC5mb2xkZWQobWVudUZvcikpOwogICAgICBlbHNlIGlmICh2LnN0YXJ0c1dpdGgo"
            "InNpZGU6IikpIGN0bC5tb3ZlKG1lbnVGb3IsIHYuc2xpY2UoNSkpOwogICAgICBlbHNlIGlmICh2"
            "LnN0YXJ0c1dpdGgoImpvaW46IikpIGN0bC5qb2luKG1lbnVGb3IsIHYuc2xpY2UoNSkpOwogICAg"
            "fTsKICAgIG1lbnUuYWRkRXZlbnRMaXN0ZW5lcigibGctc2VsZWN0Iiwgb25TZWxlY3QpOwoKICAg"
            "IC8vIERyYWdnaW5nOiBzaWRlIHRhcmdldHMgKGEgZnJhbWUgb2YgaXRzIG93bikgYW5kIGZyYW1l"
            "IHRhcmdldHMgKGpvaW4gYXMgYSB0YWIpLgogICAgY29uc3QgdGFyZ2V0cyA9IFUuZWwoImRpdiIs"
            "IHsgY2xhc3M6ICJsZy1kb2NrLXRhcmdldHMiLCBhdHRyczogeyAiYXJpYS1oaWRkZW4iOiAidHJ1"
            "ZSIgfSB9KTsKICAgIGxheW91dC5hcHBlbmQodGFyZ2V0cyk7CiAgICBsZXQgZHJhZ0ZyYW1lcyA9"
            "IFtdOwogICAgZnVuY3Rpb24gc2hvd1RhcmdldHMoaWQpIHsKICAgICAgY29uc3QgbHIgPSBsYXlv"
            "dXQuZ2V0Qm91bmRpbmdDbGllbnRSZWN0KCk7CiAgICAgIGNvbnN0IGF0ID0gZnJhbWVPZihzdGF0"
            "ZSwgaWQpOwogICAgICBkcmFnRnJhbWVzID0gW107CiAgICAgIGNvbnN0IG5vZGVzID0gU0lERVMu"
            "bWFwKChzaWRlKSA9PiBVLmVsKCJkaXYiLCB7IGNsYXNzOiAibGctZG9jay10YXJnZXQiLCB0ZXh0"
            "OiBOQU1FU1tzaWRlXSwgYXR0cnM6IHsgImRhdGEtc2lkZSI6IHNpZGUgfSB9KSk7CiAgICAgIGZv"
            "ciAoY29uc3Qgc2lkZSBvZiBTSURFUykgewogICAgICAgIGZvciAoY29uc3QgZiBvZiBzdGF0ZS5m"
            "cmFtZXNbc2lkZV0pIHsKICAgICAgICAgIGlmIChmID09PSBhdC5mcmFtZSB8fCBmcmFtZUZvbGRl"
            "ZChzdGF0ZSwgZikpIGNvbnRpbnVlOyAgICAgICAgICAgIC8vIGpvaW5pbmcgaXRzIG93biBmcmFt"
            "ZSBjaGFuZ2VzIG5vdGhpbmcKICAgICAgICAgIGNvbnN0IGVsID0gbGF5b3V0LnF1ZXJ5U2VsZWN0"
            "b3IoYC5sZy1kb2NrLWZyYW1lW2RhdGEtYWN0aXZlPSIke0NTUy5lc2NhcGUoZi5hY3RpdmUpfSJd"
            "YCk7CiAgICAgICAgICBpZiAoIWVsKSBjb250aW51ZTsKICAgICAgICAgIGNvbnN0IHIgPSBlbC5n"
            "ZXRCb3VuZGluZ0NsaWVudFJlY3QoKTsKICAgICAgICAgIC8vIFRoZSBtaWRkbGUgb2YgYSBmcmFt"
            "ZTogam9pbiBpdC4gSXRzIGVkZ2VzIGFyZSBsZWZ0IGZvciB0aGUgc2lkZSB0YXJnZXRzLgogICAg"
            "ICAgICAgY29uc3QgaW5uZXIgPSB7IGxlZnQ6IHIubGVmdCArIHIud2lkdGggKiAwLjIsIHRvcDog"
            "ci50b3AgKyByLmhlaWdodCAqIDAuMiwgcmlnaHQ6IHIucmlnaHQgLSByLndpZHRoICogMC4yLCBi"
            "b3R0b206IHIuYm90dG9tIC0gci5oZWlnaHQgKiAwLjIgfTsKICAgICAgICAgIGRyYWdGcmFtZXMu"
            "cHVzaCh7IGlkOiBmLmFjdGl2ZSwgcmVjdDogaW5uZXIgfSk7CiAgICAgICAgICBjb25zdCB0ID0g"
            "VS5lbCgiZGl2IiwgeyBjbGFzczogImxnLWRvY2stdGFyZ2V0IGxnLWRvY2stdGFyZ2V0LXRhYiIs"
            "IHRleHQ6IGBBZGQgdG8gJHtsYWJlbChmLmFjdGl2ZSl9YCwgYXR0cnM6IHsgImRhdGEtam9pbiI6"
            "IGYuYWN0aXZlIH0gfSk7CiAgICAgICAgICB0LnN0eWxlLnNldFByb3BlcnR5KCJsZWZ0IiwgYCR7"
            "aW5uZXIubGVmdCAtIGxyLmxlZnR9cHhgKTsKICAgICAgICAgIHQuc3R5bGUuc2V0UHJvcGVydHko"
            "InRvcCIsIGAke2lubmVyLnRvcCAtIGxyLnRvcH1weGApOwogICAgICAgICAgdC5zdHlsZS5zZXRQ"
            "cm9wZXJ0eSgid2lkdGgiLCBgJHtpbm5lci5yaWdodCAtIGlubmVyLmxlZnR9cHhgKTsKICAgICAg"
            "ICAgIHQuc3R5bGUuc2V0UHJvcGVydHkoImhlaWdodCIsIGAke2lubmVyLmJvdHRvbSAtIGlubmVy"
            "LnRvcH1weGApOwogICAgICAgICAgbm9kZXMucHVzaCh0KTsKICAgICAgICB9CiAgICAgIH0KICAg"
            "ICAgdGFyZ2V0cy5yZXBsYWNlQ2hpbGRyZW4oLi4ubm9kZXMpOwogICAgICBsYXlvdXQuY2xhc3NM"
            "aXN0LmFkZCgibGctZG9jay1kcmFnZ2luZyIpOwogICAgfQogICAgZnVuY3Rpb24gZHJvcEF0KHgs"
            "IHkpIHsKICAgICAgY29uc3QgaGl0ID0gZHJhZ0ZyYW1lcy5maW5kKChmKSA9PiB4ID49IGYucmVj"
            "dC5sZWZ0ICYmIHggPD0gZi5yZWN0LnJpZ2h0ICYmIHkgPj0gZi5yZWN0LnRvcCAmJiB5IDw9IGYu"
            "cmVjdC5ib3R0b20pOwogICAgICBpZiAoaGl0KSByZXR1cm4geyBqb2luOiBoaXQuaWQgfTsKICAg"
            "ICAgY29uc3QgciA9IGxheW91dC5nZXRCb3VuZGluZ0NsaWVudFJlY3QoKTsKICAgICAgY29uc3Qg"
            "ZnggPSAoeCAtIHIubGVmdCkgLyByLndpZHRoLCBmeSA9ICh5IC0gci50b3ApIC8gci5oZWlnaHQ7"
            "CiAgICAgIGlmIChmeSA+IDAuNyAmJiBmeCA+IDAuMiAmJiBmeCA8IDAuOCkgcmV0dXJuIHsgc2lk"
            "ZTogImJvdHRvbSIgfTsKICAgICAgcmV0dXJuIHsgc2lkZTogZnggPCAwLjUgPyAibGVmdCIgOiAi"
            "cmlnaHQiIH07CiAgICB9CiAgICBmdW5jdGlvbiBoaWRlVGFyZ2V0cygpIHsKICAgICAgbGF5b3V0"
            "LmNsYXNzTGlzdC5yZW1vdmUoImxnLWRvY2stZHJhZ2dpbmciKTsKICAgICAgdGFyZ2V0cy5yZXBs"
            "YWNlQ2hpbGRyZW4oKTsKICAgICAgZHJhZ0ZyYW1lcyA9IFtdOwogICAgfQogICAgLy8gTWFrZXMg"
            "YGVsYCAoYSB0YWIgb3IgYSBncmlwKSBkcmFnIHBhbmVsIGBpZCgpYCBhcm91bmQ7IGEgY2xpY2sg"
            "d2l0aG91dCBhIGRyYWcgaXMgbGVmdCBhbG9uZS4KICAgIGZ1bmN0aW9uIGRyYWdnYWJsZShlbCwg"
            "aWQpIHsKICAgICAgbGV0IGRyYWcgPSBudWxsOwogICAgICBlbC5hZGRFdmVudExpc3RlbmVyKCJw"
            "b2ludGVyZG93biIsIChlKSA9PiB7CiAgICAgICAgaWYgKGUuYnV0dG9uICE9PSAwKSByZXR1cm47"
            "CiAgICAgICAgZHJhZyA9IHsgeDogZS5jbGllbnRYLCB5OiBlLmNsaWVudFksIHBpZDogZS5wb2lu"
            "dGVySWQsIG1vdmluZzogZmFsc2UgfTsKICAgICAgICB0cnkgeyBlbC5zZXRQb2ludGVyQ2FwdHVy"
            "ZShlLnBvaW50ZXJJZCk7IH0gY2F0Y2ggeyAvKiBub3QgY2FwdHVyYWJsZSAqLyB9ICAgLy8gYSBx"
            "dWljayBkcmFnIHRoYXQgbGVhdmVzIGl0IHN0aWxsIGNvdW50cwogICAgICB9KTsKICAgICAgZWwu"
            "YWRkRXZlbnRMaXN0ZW5lcigicG9pbnRlcm1vdmUiLCAoZSkgPT4gewogICAgICAgIGlmICghZHJh"
            "ZyB8fCBlLnBvaW50ZXJJZCAhPT0gZHJhZy5waWQpIHJldHVybjsKICAgICAgICBpZiAoIWRyYWcu"
            "bW92aW5nICYmIE1hdGguaHlwb3QoZS5jbGllbnRYIC0gZHJhZy54LCBlLmNsaWVudFkgLSBkcmFn"
            "LnkpID4gNikgeyBkcmFnLm1vdmluZyA9IHRydWU7IHNob3dUYXJnZXRzKGlkKCkpOyB9CiAgICAg"
            "ICAgaWYgKGRyYWcubW92aW5nKSB7CiAgICAgICAgICBjb25zdCB0byA9IGRyb3BBdChlLmNsaWVu"
            "dFgsIGUuY2xpZW50WSk7CiAgICAgICAgICBmb3IgKGNvbnN0IHQgb2YgdGFyZ2V0cy5jaGlsZHJl"
            "bikgewogICAgICAgICAgICB0LmNsYXNzTGlzdC50b2dnbGUoImlzLWFjdGl2ZSIsIHRvLmpvaW4g"
            "PyB0LmdldEF0dHJpYnV0ZSgiZGF0YS1qb2luIikgPT09IHRvLmpvaW4gOiAhdC5oYXNBdHRyaWJ1"
            "dGUoImRhdGEtam9pbiIpICYmIHQuZ2V0QXR0cmlidXRlKCJkYXRhLXNpZGUiKSA9PT0gdG8uc2lk"
            "ZSk7CiAgICAgICAgICB9CiAgICAgICAgfQogICAgICB9KTsKICAgICAgY29uc3QgZW5kID0gKGUs"
            "IGRyb3ApID0+IHsKICAgICAgICBpZiAoIWRyYWcgfHwgZS5wb2ludGVySWQgIT09IGRyYWcucGlk"
            "KSByZXR1cm47CiAgICAgICAgY29uc3Qgd2FzID0gZHJhZy5tb3Zpbmc7CiAgICAgICAgZHJhZyA9"
            "IG51bGw7CiAgICAgICAgaWYgKCF3YXMpIHJldHVybjsKICAgICAgICBjb25zdCB0byA9IGRyb3Ag"
            "PyBkcm9wQXQoZS5jbGllbnRYLCBlLmNsaWVudFkpIDogbnVsbDsKICAgICAgICBoaWRlVGFyZ2V0"
            "cygpOwogICAgICAgIGVsLmFkZEV2ZW50TGlzdGVuZXIoImNsaWNrIiwgKGMpID0+IHsgYy5zdG9w"
            "UHJvcGFnYXRpb24oKTsgYy5wcmV2ZW50RGVmYXVsdCgpOyB9LCB7IG9uY2U6IHRydWUsIGNhcHR1"
            "cmU6IHRydWUgfSk7ICAgLy8gbm90IGEgY2xpY2sKICAgICAgICBpZiAodG8gJiYgdG8uam9pbikg"
            "Y3RsLmpvaW4oaWQoKSwgdG8uam9pbik7CiAgICAgICAgZWxzZSBpZiAodG8pIGN0bC5tb3ZlKGlk"
            "KCksIHRvLnNpZGUpOwogICAgICB9OwogICAgICBlbC5hZGRFdmVudExpc3RlbmVyKCJwb2ludGVy"
            "dXAiLCAoZSkgPT4gZW5kKGUsIHRydWUpKTsKICAgICAgZWwuYWRkRXZlbnRMaXN0ZW5lcigicG9p"
            "bnRlcmNhbmNlbCIsIChlKSA9PiBlbmQoZSwgZmFsc2UpKTsKICAgIH0KICAgIGNvbnN0IGdyaXBG"
            "b3IgPSAod2hvKSA9PiB7CiAgICAgIGNvbnN0IGdyaXAgPSBVLmVsKCJidXR0b24iLCB7IGNsYXNz"
            "OiAibGctYnRuIGxnLWJ0bi1naG9zdCBsZy1idG4taWNvbiBsZy1kb2NrLWdyaXAiLAogICAgICAg"
            "IGF0dHJzOiB7IHR5cGU6ICJidXR0b24iLCB0aXRsZTogIkRyYWcgdG8gYW5vdGhlciBzaWRlIG9y"
            "IG9udG8gYSBwYW5lbCwgb3IgY2xpY2sgdG8gY2hvb3NlIiwgImRhdGEtbGctbWVudSI6IG1lbnVJ"
            "ZCB9IH0sIFtpY29uKEdSSVAsICIzIildKTsKICAgICAgZ3JpcC5hZGRFdmVudExpc3RlbmVyKCJw"
            "b2ludGVyZG93biIsICgpID0+IGZpbGxNZW51KHdobygpKSk7CiAgICAgIGdyaXAuYWRkRXZlbnRM"
            "aXN0ZW5lcigia2V5ZG93biIsIChlKSA9PiB7IGlmIChbIkVudGVyIiwgIiAiLCAiQXJyb3dEb3du"
            "IiwgIkFycm93VXAiXS5pbmNsdWRlcyhlLmtleSkpIGZpbGxNZW51KHdobygpKTsgfSk7CiAgICAg"
            "IGRyYWdnYWJsZShncmlwLCB3aG8pOwogICAgICByZXR1cm4gZ3JpcDsKICAgIH07CgogICAgLy8g"
            "RWFjaCBwYW5lbCdzIG93biB0b29scyAoc2hvd24gd2hlbiBpdCdzIGFsb25lIGluIGl0cyBmcmFt"
            "ZSk6IGdyaXAgYW5kIGZvbGQuCiAgICBmb3IgKGNvbnN0IHAgb2YgcGFuZWxzKSB7CiAgICAgIGlm"
            "ICghdG9vbHMpIGNvbnRpbnVlOwogICAgICBjb25zdCBncmlwID0gZ3JpcEZvcigoKSA9PiBwLmlk"
            "KTsKICAgICAgZ3JpcC5zZXRBdHRyaWJ1dGUoImFyaWEtbGFiZWwiLCBgTW92ZSB0aGUgJHtsYWJl"
            "bChwLmlkKX0gcGFuZWxgKTsKICAgICAgY29uc3QgZm9sZCA9IFUuZWwoImJ1dHRvbiIsIHsgY2xh"
            "c3M6ICJsZy1idG4gbGctYnRuLWdob3N0IGxnLWJ0bi1pY29uIGxnLWRvY2stZm9sZCIsIGF0dHJz"
            "OiB7IHR5cGU6ICJidXR0b24iIH0gfSk7CiAgICAgIGZvbGQuYWRkRXZlbnRMaXN0ZW5lcigiY2xp"
            "Y2siLCAoKSA9PiBjdGwuZm9sZChwLmlkLCAhY3RsLmZvbGRlZChwLmlkKSkpOwogICAgICBwLnRv"
            "b2xzID0geyBncmlwLCBmb2xkLCBib3g6IFUuZWwoImRpdiIsIHsgY2xhc3M6ICJsZy1kb2NrLXRv"
            "b2xzIiB9LCBbZ3JpcCwgZm9sZF0pIH07CiAgICAgIHAuZWwucHJlcGVuZChwLnRvb2xzLmJveCk7"
            "CiAgICB9CgogICAgLy8gUmVzaXppbmcgYSBkb2NrIGZyb20gaXRzIGlubmVyIGVkZ2UuCiAgICBm"
            "b3IgKGNvbnN0IHNpZGUgb2YgU0lERVMpIHsKICAgICAgY29uc3QgdmVydGljYWwgPSBzaWRlICE9"
            "PSAiYm90dG9tIjsKICAgICAgY29uc3QgaGQgPSBVLmVsKCJkaXYiLCB7IGNsYXNzOiAibGctZG9j"
            "ay1yZXNpemUiLCBhdHRyczogeyAiZGF0YS1zaWRlIjogc2lkZSwgcm9sZTogInNlcGFyYXRvciIs"
            "IHRhYmluZGV4OiAiMCIsCiAgICAgICAgImFyaWEtb3JpZW50YXRpb24iOiB2ZXJ0aWNhbCA/ICJ2"
            "ZXJ0aWNhbCIgOiAiaG9yaXpvbnRhbCIsICJhcmlhLWxhYmVsIjogYFJlc2l6ZSB0aGUgJHtOQU1F"
            "U1tzaWRlXX0gcGFuZWxzYCwgdGl0bGU6ICJEcmFnIHRvIHJlc2l6ZSDCtyBkb3VibGUtY2xpY2sg"
            "dG8gcmVzZXQiIH0gfSk7CiAgICAgIGNvbnN0IHJvb20gPSAoKSA9PiB7IGNvbnN0IHIgPSBsYXlv"
            "dXQuZ2V0Qm91bmRpbmdDbGllbnRSZWN0KCk7IHJldHVybiB2ZXJ0aWNhbCA/IHIud2lkdGggOiBy"
            "LmhlaWdodDsgfTsKICAgICAgY29uc3Qgc2V0ID0gKHB4KSA9PiB7IHN0YXRlLnNpemVzW3NpZGVd"
            "ID0gY2xhbXBTaXplKHNpZGUsIHB4LCByb29tKCkpOyBhcHBseSgpOyBzYXZlKCk7IH07CiAgICAg"
            "IGhkLmFkZEV2ZW50TGlzdGVuZXIoInBvaW50ZXJkb3duIiwgKGUpID0+IHsKICAgICAgICBpZiAo"
            "ZS5idXR0b24gIT09IDApIHJldHVybjsKICAgICAgICBlLnByZXZlbnREZWZhdWx0KCk7CiAgICAg"
            "ICAgdHJ5IHsgaGQuc2V0UG9pbnRlckNhcHR1cmUoZS5wb2ludGVySWQpOyB9IGNhdGNoIHsgLyog"
            "bm90IGNhcHR1cmFibGUgKi8gfQogICAgICAgIGNvbnN0IHN0YXJ0ID0gdmVydGljYWwgPyBlLmNs"
            "aWVudFggOiBlLmNsaWVudFksIGZyb20gPSBzdGF0ZS5zaXplc1tzaWRlXTsKICAgICAgICBjb25z"
            "dCBzaWduID0gc2lkZSA9PT0gImxlZnQiID8gMSA6IC0xOwogICAgICAgIGNvbnN0IG1vdmUgPSAo"
            "ZXYpID0+IHNldChmcm9tICsgc2lnbiAqICgodmVydGljYWwgPyBldi5jbGllbnRYIDogZXYuY2xp"
            "ZW50WSkgLSBzdGFydCkpOwogICAgICAgIGNvbnN0IHVwID0gKCkgPT4geyBoZC5yZW1vdmVFdmVu"
            "dExpc3RlbmVyKCJwb2ludGVybW92ZSIsIG1vdmUpOyBoZC5yZW1vdmVFdmVudExpc3RlbmVyKCJw"
            "b2ludGVydXAiLCB1cCk7IGhkLnJlbW92ZUV2ZW50TGlzdGVuZXIoInBvaW50ZXJjYW5jZWwiLCB1"
            "cCk7IGhkLmNsYXNzTGlzdC5yZW1vdmUoImlzLWRyYWdnaW5nIik7IH07CiAgICAgICAgaGQuY2xh"
            "c3NMaXN0LmFkZCgiaXMtZHJhZ2dpbmciKTsKICAgICAgICBoZC5hZGRFdmVudExpc3RlbmVyKCJw"
            "b2ludGVybW92ZSIsIG1vdmUpOwogICAgICAgIGhkLmFkZEV2ZW50TGlzdGVuZXIoInBvaW50ZXJ1"
            "cCIsIHVwKTsKICAgICAgICBoZC5hZGRFdmVudExpc3RlbmVyKCJwb2ludGVyY2FuY2VsIiwgdXAp"
            "OwogICAgICB9KTsKICAgICAgaGQuYWRkRXZlbnRMaXN0ZW5lcigia2V5ZG93biIsIChlKSA9PiB7"
            "CiAgICAgICAgY29uc3QgZ3JvdyA9IHNpZGUgPT09ICJsZWZ0IiA/ICJBcnJvd1JpZ2h0IiA6IHNp"
            "ZGUgPT09ICJyaWdodCIgPyAiQXJyb3dMZWZ0IiA6ICJBcnJvd1VwIjsKICAgICAgICBjb25zdCBz"
            "aHJpbmsgPSBzaWRlID09PSAibGVmdCIgPyAiQXJyb3dMZWZ0IiA6IHNpZGUgPT09ICJyaWdodCIg"
            "PyAiQXJyb3dSaWdodCIgOiAiQXJyb3dEb3duIjsKICAgICAgICBjb25zdCBzdGVwID0gZS5zaGlm"
            "dEtleSA/IFNURVAgKiA0IDogU1RFUDsKICAgICAgICBpZiAoZS5rZXkgPT09IGdyb3cpIHNldChz"
            "dGF0ZS5zaXplc1tzaWRlXSArIHN0ZXApOwogICAgICAgIGVsc2UgaWYgKGUua2V5ID09PSBzaHJp"
            "bmspIHNldChzdGF0ZS5zaXplc1tzaWRlXSAtIHN0ZXApOwogICAgICAgIGVsc2UgaWYgKGUua2V5"
            "ID09PSAiSG9tZSIpIHNldChNSU5bc2lkZV0pOwogICAgICAgIGVsc2UgaWYgKGUua2V5ID09PSAi"
            "RW5kIikgc2V0KHJvb20oKSk7CiAgICAgICAgZWxzZSByZXR1cm47CiAgICAgICAgZS5wcmV2ZW50"
            "RGVmYXVsdCgpOwogICAgICB9KTsKICAgICAgaGQuYWRkRXZlbnRMaXN0ZW5lcigiZGJsY2xpY2si"
            "LCAoKSA9PiBzZXQoREVGQVVMVF9TSVpFW3NpZGVdKSk7CiAgICAgIGhhbmRsZXNbc2lkZV0gPSBo"
            "ZDsKICAgICAgbGF5b3V0LmFwcGVuZChoZCk7CiAgICB9CgogICAgLy8gQSBmcmFtZSdzIHRhYiBi"
            "YXIgKHR3byBvciBtb3JlIHBhbmVscyk6IGEgdGFiIHBlciBwYW5lbCAoY2xpY2sgc2hvd3MgaXQs"
            "IGRyYWcgbW92ZXMganVzdCB0aGF0CiAgICAvLyBwYW5lbCksIGFuZCBmb3IgdGhlIHNob3duIHBh"
            "bmVsIGEgZ3JpcCAoaXRzIG1lbnUpIGFuZCBhIGZvbGQgYnV0dG9uLgogICAgZnVuY3Rpb24gdGFi"
            "QmFyKHNpZGUsIGYpIHsKICAgICAgY29uc3QgdGFicyA9IGYuaWRzLm1hcCgoaWQpID0+IHsKICAg"
            "ICAgICBjb25zdCB0ID0gVS5lbCgiYnV0dG9uIiwgeyBjbGFzczogImxnLWRvY2stdGFiIiwgdGV4"
            "dDogbGFiZWwoaWQpLCBhdHRyczogeyB0eXBlOiAiYnV0dG9uIiwgcm9sZTogInRhYiIsIGlkOiBg"
            "JHtieUlkLmdldChpZCkuZWwuaWR9LXRhYmAsCiAgICAgICAgICAiYXJpYS1zZWxlY3RlZCI6IFN0"
            "cmluZyhpZCA9PT0gZi5hY3RpdmUpLCAiYXJpYS1jb250cm9scyI6IGJ5SWQuZ2V0KGlkKS5lbC5p"
            "ZCwgdGFiaW5kZXg6IGlkID09PSBmLmFjdGl2ZSA/ICIwIiA6ICItMSIsIHRpdGxlOiAiRHJhZyB0"
            "byBtb3ZlIHRoaXMgcGFuZWwgb24gaXRzIG93biIgfSB9KTsKICAgICAgICB0LmFkZEV2ZW50TGlz"
            "dGVuZXIoImNsaWNrIiwgKCkgPT4gY3RsLmFjdGl2YXRlKGlkKSk7CiAgICAgICAgZHJhZ2dhYmxl"
            "KHQsICgpID0+IGlkKTsKICAgICAgICByZXR1cm4gdDsKICAgICAgfSk7CiAgICAgIGNvbnN0IGxp"
            "c3QgPSBVLmVsKCJkaXYiLCB7IGNsYXNzOiAibGctZG9jay10YWJsaXN0IiwgYXR0cnM6IHsgcm9s"
            "ZTogInRhYmxpc3QiLCAiYXJpYS1sYWJlbCI6ICJQYW5lbHMiIH0gfSwgdGFicyk7CiAgICAgIGxp"
            "c3QuYWRkRXZlbnRMaXN0ZW5lcigia2V5ZG93biIsIChlKSA9PiB7CiAgICAgICAgaWYgKCFbIkFy"
            "cm93TGVmdCIsICJBcnJvd1JpZ2h0IiwgIkhvbWUiLCAiRW5kIl0uaW5jbHVkZXMoZS5rZXkpKSBy"
            "ZXR1cm47CiAgICAgICAgZS5wcmV2ZW50RGVmYXVsdCgpOwogICAgICAgIGNvbnN0IGkgPSB0YWJz"
            "LmluZGV4T2YoZG9jdW1lbnQuYWN0aXZlRWxlbWVudCk7CiAgICAgICAgY29uc3QgbiA9IGUua2V5"
            "ID09PSAiSG9tZSIgPyAwIDogZS5rZXkgPT09ICJFbmQiID8gdGFicy5sZW5ndGggLSAxIDogKGkg"
            "KyAoZS5rZXkgPT09ICJBcnJvd1JpZ2h0IiA/IDEgOiAtMSkgKyB0YWJzLmxlbmd0aCkgJSB0YWJz"
            "Lmxlbmd0aDsKICAgICAgICBjdGwuYWN0aXZhdGUoZi5pZHNbbl0pOwogICAgICAgIGRvY3VtZW50"
            "LmdldEVsZW1lbnRCeUlkKGAke2J5SWQuZ2V0KGYuaWRzW25dKS5lbC5pZH0tdGFiYCk/LmZvY3Vz"
            "KCk7CiAgICAgIH0pOwogICAgICBjb25zdCBncmlwID0gZ3JpcEZvcigoKSA9PiBmLmFjdGl2ZSk7"
            "CiAgICAgIGdyaXAuc2V0QXR0cmlidXRlKCJhcmlhLWxhYmVsIiwgYE1vdmUgdGhlICR7bGFiZWwo"
            "Zi5hY3RpdmUpfSBwYW5lbGApOwogICAgICBjb25zdCBmb2xkZWQgPSBmcmFtZUZvbGRlZChzdGF0"
            "ZSwgZik7CiAgICAgIGNvbnN0IGZvbGQgPSBVLmVsKCJidXR0b24iLCB7IGNsYXNzOiAibGctYnRu"
            "IGxnLWJ0bi1naG9zdCBsZy1idG4taWNvbiBsZy1kb2NrLWZvbGQiLAogICAgICAgIGF0dHJzOiB7"
            "IHR5cGU6ICJidXR0b24iLCAiYXJpYS1leHBhbmRlZCI6IFN0cmluZyghZm9sZGVkKSwgImFyaWEt"
            "bGFiZWwiOiBgJHtmb2xkZWQgPyAiU2hvdyIgOiAiRm9sZCJ9IHRoZSAke2xhYmVsKGYuYWN0aXZl"
            "KX0gcGFuZWxgLCB0aXRsZTogYCR7Zm9sZGVkID8gIlNob3ciIDogIkZvbGQifSB0aGUgcGFuZWxg"
            "IH0gfSwKICAgICAgW2ljb24oW2ZvbGRQYXRoKHNpZGUsIGZvbGRlZCldKV0pOwogICAgICBmb2xk"
            "LmFkZEV2ZW50TGlzdGVuZXIoImNsaWNrIiwgKCkgPT4gY3RsLmZvbGQoZi5hY3RpdmUsICFmb2xk"
            "ZWQpKTsKICAgICAgcmV0dXJuIFUuZWwoImRpdiIsIHsgY2xhc3M6ICJsZy1kb2NrLWhlYWQiIH0s"
            "IFtsaXN0LCBVLmVsKCJkaXYiLCB7IGNsYXNzOiAibGctZG9jay1oZWFkLXRvb2xzIiB9LCBbZ3Jp"
            "cCwgZm9sZF0pXSk7CiAgICB9CgogICAgZnVuY3Rpb24gc2F2ZSgpIHsgc3RvcmFnZS5zYXZlKGtl"
            "eSwgc3RhdGUpOyB9CiAgICBmdW5jdGlvbiBhcHBseSgpIHsKICAgICAgY29uc3QgZm9jdXNJZCA9"
            "IGRvY3VtZW50LmFjdGl2ZUVsZW1lbnQgJiYgbGF5b3V0LmNvbnRhaW5zKGRvY3VtZW50LmFjdGl2"
            "ZUVsZW1lbnQpID8gZG9jdW1lbnQuYWN0aXZlRWxlbWVudC5pZCA6IG51bGw7CiAgICAgIGZvciAo"
            "Y29uc3Qgc2lkZSBvZiBTSURFUykgewogICAgICAgIGNvbnN0IGZyYW1lcyA9IHN0YXRlLmZyYW1l"
            "c1tzaWRlXS5tYXAoKGYpID0+IHsKICAgICAgICAgIGNvbnN0IG11bHRpID0gZi5pZHMubGVuZ3Ro"
            "ID4gMSAmJiB0b29sczsKICAgICAgICAgIGNvbnN0IGZvbGRlZCA9IGZyYW1lRm9sZGVkKHN0YXRl"
            "LCBmKTsKICAgICAgICAgIGNvbnN0IGVsID0gVS5lbCgiZGl2IiwgeyBjbGFzczogImxnLWRvY2st"
            "ZnJhbWUiLCBhdHRyczogeyAiZGF0YS1hY3RpdmUiOiBmLmFjdGl2ZSwgLi4uKG11bHRpID8geyAi"
            "ZGF0YS10YWJzIjogIiIgfSA6IHt9KSwgLi4uKGZvbGRlZCA/IHsgImRhdGEtZm9sZGVkIjogIiIg"
            "fSA6IHt9KSB9IH0pOwogICAgICAgICAgaWYgKG11bHRpKSBlbC5hcHBlbmQodGFiQmFyKHNpZGUs"
            "IGYpKTsKICAgICAgICAgIGZvciAoY29uc3QgaWQgb2YgZi5pZHMpIHsKICAgICAgICAgICAgY29u"
            "c3QgcCA9IGJ5SWQuZ2V0KGlkKTsKICAgICAgICAgICAgcC5lbC5jbGFzc0xpc3QudG9nZ2xlKCJs"
            "Zy1kb2NrLWluYWN0aXZlIiwgaWQgIT09IGYuYWN0aXZlKTsKICAgICAgICAgICAgcC5lbC5jbGFz"
            "c0xpc3QudG9nZ2xlKCJsZy1kb2NrLWZvbGRlZCIsIGZvbGRlZCk7CiAgICAgICAgICAgIHAuZWwu"
            "c2V0QXR0cmlidXRlKCJkYXRhLWxnLWRvY2stYXQiLCBzaWRlKTsKICAgICAgICAgICAgaWYgKG11"
            "bHRpKSB7IHAuZWwuc2V0QXR0cmlidXRlKCJyb2xlIiwgInRhYnBhbmVsIik7IHAuZWwuc2V0QXR0"
            "cmlidXRlKCJhcmlhLWxhYmVsbGVkYnkiLCBgJHtwLmVsLmlkfS10YWJgKTsgfQogICAgICAgICAg"
            "ICBlbHNlIGlmIChwLmVsLmdldEF0dHJpYnV0ZSgicm9sZSIpID09PSAidGFicGFuZWwiKSB7IHAu"
            "ZWwucmVtb3ZlQXR0cmlidXRlKCJyb2xlIik7IHAuZWwucmVtb3ZlQXR0cmlidXRlKCJhcmlhLWxh"
            "YmVsbGVkYnkiKTsgfQogICAgICAgICAgICBpZiAocC50b29scykgewogICAgICAgICAgICAgIHAu"
            "dG9vbHMuYm94LmhpZGRlbiA9IG11bHRpOyAgICAgICAgICAgICAgICAgICAgICAvLyBpbiBhIHRh"
            "YiBiYXIsIHRoZSBiYXIgaGFzIHRoZSB0b29scwogICAgICAgICAgICAgIHAudG9vbHMuZm9sZC5z"
            "ZXRBdHRyaWJ1dGUoImFyaWEtZXhwYW5kZWQiLCBTdHJpbmcoIWZvbGRlZCkpOwogICAgICAgICAg"
            "ICAgIHAudG9vbHMuZm9sZC5zZXRBdHRyaWJ1dGUoImFyaWEtbGFiZWwiLCBgJHtmb2xkZWQgPyAi"
            "U2hvdyIgOiAiRm9sZCJ9IHRoZSAke2xhYmVsKGlkKX0gcGFuZWxgKTsKICAgICAgICAgICAgICBw"
            "LnRvb2xzLmZvbGQudGl0bGUgPSBgJHtmb2xkZWQgPyAiU2hvdyIgOiAiRm9sZCJ9IHRoZSAke2xh"
            "YmVsKGlkKX0gcGFuZWxgOwogICAgICAgICAgICAgIHAudG9vbHMuZm9sZC5yZXBsYWNlQ2hpbGRy"
            "ZW4oaWNvbihbZm9sZFBhdGgoc2lkZSwgZm9sZGVkKV0pKTsKICAgICAgICAgICAgfQogICAgICAg"
            "ICAgICBlbC5hcHBlbmQocC5lbCk7CiAgICAgICAgICB9CiAgICAgICAgICByZXR1cm4gZWw7CiAg"
            "ICAgICAgfSk7CiAgICAgICAgZG9ja3Nbc2lkZV0ucmVwbGFjZUNoaWxkcmVuKC4uLmZyYW1lcyk7"
            "CiAgICAgIH0KICAgICAgY29uc3QgcyA9IGZpdChzaXplcyhzdGF0ZSksIGxheW91dC5jbGllbnRX"
            "aWR0aCwgbGF5b3V0LmNsaWVudEhlaWdodCk7CiAgICAgIGZvciAoY29uc3Qgc2lkZSBvZiBTSURF"
            "UykgewogICAgICAgIGxheW91dC5zdHlsZS5zZXRQcm9wZXJ0eShgLS1sZy1kb2NrLSR7c2lkZX1g"
            "LCBgJHtzW3NpZGVdfXB4YCk7CiAgICAgICAgZG9ja3Nbc2lkZV0udG9nZ2xlQXR0cmlidXRlKCJk"
            "YXRhLWVtcHR5Iiwgc1tzaWRlXSA9PT0gMCk7CiAgICAgICAgZG9ja3Nbc2lkZV0udG9nZ2xlQXR0"
            "cmlidXRlKCJkYXRhLWZvbGRlZCIsIHNbc2lkZV0gPT09IFJBSUwpOwogICAgICAgIGhhbmRsZXNb"
            "c2lkZV0uaGlkZGVuID0gc1tzaWRlXSA9PT0gMCB8fCBzW3NpZGVdID09PSBSQUlMOwogICAgICAg"
            "IGhhbmRsZXNbc2lkZV0uc2V0QXR0cmlidXRlKCJhcmlhLXZhbHVlbm93IiwgU3RyaW5nKHN0YXRl"
            "LnNpemVzW3NpZGVdKSk7CiAgICAgICAgaGFuZGxlc1tzaWRlXS5zZXRBdHRyaWJ1dGUoImFyaWEt"
            "dmFsdWVtaW4iLCBTdHJpbmcoTUlOW3NpZGVdKSk7CiAgICAgIH0KICAgICAgaWYgKGZvY3VzSWQp"
            "IGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKGZvY3VzSWQpPy5mb2N1cygpOwogICAgICBjb25zdCBz"
            "bmFwc2hvdCA9IEpTT04ucGFyc2UoSlNPTi5zdHJpbmdpZnkoc3RhdGUpKTsKICAgICAgaWYgKG8u"
            "b25DaGFuZ2UpIG8ub25DaGFuZ2Uoc25hcHNob3QpOwogICAgICBsYXlvdXQuZGlzcGF0Y2hFdmVu"
            "dChuZXcgQ3VzdG9tRXZlbnQoImxnLWRvY2stY2hhbmdlIiwgeyBkZXRhaWw6IHNuYXBzaG90IH0p"
            "KTsKICAgIH0KCiAgICAvLyBGaXQgYWdhaW4gd2hlbiB0aGUgbGF5b3V0IGNoYW5nZXMgc2l6ZS4K"
            "ICAgIGlmICh0eXBlb2YgUmVzaXplT2JzZXJ2ZXIgPT09ICJmdW5jdGlvbiIpIHsKICAgICAgbGV0"
            "IGxhc3QgPSAiIjsKICAgICAgY29uc3Qgcm8gPSBuZXcgUmVzaXplT2JzZXJ2ZXIoKCkgPT4geyBj"
            "b25zdCBrID0gYCR7bGF5b3V0LmNsaWVudFdpZHRofXgke2xheW91dC5jbGllbnRIZWlnaHR9YDsg"
            "aWYgKGsgIT09IGxhc3QpIHsgbGFzdCA9IGs7IGFwcGx5KCk7IH0gfSk7CiAgICAgIHJvLm9ic2Vy"
            "dmUobGF5b3V0KTsKICAgICAgY2xlYW51cC5wdXNoKCgpID0+IHJvLmRpc2Nvbm5lY3QoKSk7CiAg"
            "ICB9CgogICAgY29uc3QgY2hhbmdlID0gKG5leHQpID0+IHsgc3RhdGUgPSBuZXh0OyBhcHBseSgp"
            "OyBzYXZlKCk7IH07CiAgICBjb25zdCBjdGwgPSB7CiAgICAgIG1vdmUoaWQsIHNpZGUpIHsKICAg"
            "ICAgICBjb25zdCBhdCA9IGJ5SWQuaGFzKGlkKSAmJiBmcmFtZU9mKHN0YXRlLCBpZCk7CiAgICAg"
            "ICAgaWYgKCFTSURFUy5pbmNsdWRlcyhzaWRlKSB8fCAhYXQgfHwgKGF0LnNpZGUgPT09IHNpZGUg"
            "JiYgYXQuZnJhbWUuaWRzLmxlbmd0aCA9PT0gMSkpIHJldHVybjsKICAgICAgICBjaGFuZ2UobW92"
            "ZWQoc3RhdGUsIGlkLCBzaWRlKSk7CiAgICAgIH0sCiAgICAgIGpvaW4oaWQsIG90aGVyKSB7CiAg"
            "ICAgICAgY29uc3QgYSA9IGJ5SWQuaGFzKGlkKSAmJiBmcmFtZU9mKHN0YXRlLCBpZCksIGIgPSBi"
            "eUlkLmhhcyhvdGhlcikgJiYgZnJhbWVPZihzdGF0ZSwgb3RoZXIpOwogICAgICAgIGlmICghYSB8"
            "fCAhYiB8fCBhLmZyYW1lID09PSBiLmZyYW1lKSByZXR1cm47CiAgICAgICAgY2hhbmdlKGpvaW5l"
            "ZChzdGF0ZSwgaWQsIG90aGVyKSk7CiAgICAgIH0sCiAgICAgIGFjdGl2YXRlKGlkKSB7CiAgICAg"
            "ICAgY29uc3QgYXQgPSBieUlkLmhhcyhpZCkgJiYgZnJhbWVPZihzdGF0ZSwgaWQpOwogICAgICAg"
            "IGlmICghYXQpIHJldHVybjsKICAgICAgICBjb25zdCB1bmZvbGQgPSBhdC5mcmFtZS5pZHMuc29t"
            "ZSgoeCkgPT4gc3RhdGUuZm9sZGVkLmluY2x1ZGVzKHgpKTsKICAgICAgICBpZiAoYXQuZnJhbWUu"
            "YWN0aXZlID09PSBpZCAmJiAhdW5mb2xkKSByZXR1cm47CiAgICAgICAgYXQuZnJhbWUuYWN0aXZl"
            "ID0gaWQ7CiAgICAgICAgaWYgKHVuZm9sZCkgc3RhdGUuZm9sZGVkID0gc3RhdGUuZm9sZGVkLmZp"
            "bHRlcigoeCkgPT4gIWF0LmZyYW1lLmlkcy5pbmNsdWRlcyh4KSk7CiAgICAgICAgYXBwbHkoKTsg"
            "c2F2ZSgpOwogICAgICB9LAogICAgICBmb2xkKGlkLCBmb2xkZWQpIHsKICAgICAgICBjb25zdCBh"
            "dCA9IGJ5SWQuaGFzKGlkKSAmJiBmcmFtZU9mKHN0YXRlLCBpZCk7CiAgICAgICAgaWYgKCFhdCB8"
            "fCBmcmFtZUZvbGRlZChzdGF0ZSwgYXQuZnJhbWUpID09PSBmb2xkZWQpIHJldHVybjsKICAgICAg"
            "ICBzdGF0ZS5mb2xkZWQgPSBmb2xkZWQgPyBbLi4ubmV3IFNldChbLi4uc3RhdGUuZm9sZGVkLCAu"
            "Li5hdC5mcmFtZS5pZHNdKV0gOiBzdGF0ZS5mb2xkZWQuZmlsdGVyKCh4KSA9PiAhYXQuZnJhbWUu"
            "aWRzLmluY2x1ZGVzKHgpKTsKICAgICAgICBhcHBseSgpOyBzYXZlKCk7CiAgICAgIH0sCiAgICAg"
            "IHNpZGU6IChpZCkgPT4gZnJhbWVPZihzdGF0ZSwgaWQpPy5zaWRlLAogICAgICBhY3RpdmU6IChp"
            "ZCkgPT4gZnJhbWVPZihzdGF0ZSwgaWQpPy5mcmFtZS5hY3RpdmUgPT09IGlkLAogICAgICBmb2xk"
            "ZWQ6IChpZCkgPT4geyBjb25zdCBhdCA9IGZyYW1lT2Yoc3RhdGUsIGlkKTsgcmV0dXJuIEJvb2xl"
            "YW4oYXQgJiYgZnJhbWVGb2xkZWQoc3RhdGUsIGF0LmZyYW1lKSk7IH0sCiAgICAgIHN0YXRlOiAo"
            "KSA9PiBKU09OLnBhcnNlKEpTT04uc3RyaW5naWZ5KHN0YXRlKSksCiAgICAgIHJlc2V0KCkgeyBj"
            "aGFuZ2UoY2xlYW4obnVsbCwgcGFuZWxzKSk7IH0sCiAgICAgIGRlc3Ryb3koKSB7CiAgICAgICAg"
            "bWVudS5yZW1vdmVFdmVudExpc3RlbmVyKCJsZy1zZWxlY3QiLCBvblNlbGVjdCk7CiAgICAgICAg"
            "bWVudS5yZW1vdmUoKTsgdGFyZ2V0cy5yZW1vdmUoKTsKICAgICAgICBmb3IgKGNvbnN0IHNpZGUg"
            "b2YgU0lERVMpIGhhbmRsZXNbc2lkZV0ucmVtb3ZlKCk7CiAgICAgICAgZm9yIChjb25zdCBmbiBv"
            "ZiBjbGVhbnVwKSBmbigpOwogICAgICB9LAogICAgfTsKICAgIGFwcGx5KCk7CiAgICByZXR1cm4g"
            "Y3RsOwogIH0KCiAgTEcuZG9jayA9IHsgaW5pdCwgY2xlYW4sIHNpemVzLCBmaXQsIGNsYW1wU2l6"
            "ZSwgbW92ZWQsIGpvaW5lZCwgU0lERVMsIFJBSUwsIE1JTiwgREVGQVVMVF9TSVpFIH07Cn0pKCk7"
            "CgovLyBDbG9zZXMgdGhlIHdyYXBwZXIgb3BlbmVkIGluIDAwLWhlYWQuanM6IE5vZGUgZ2V0cyB0"
            "aGUgb2JqZWN0IGZyb20gcmVxdWlyZSgpOyBicm93c2VycyBnZXQgdGhlCi8vIGdsb2JhbCBMYWRh"
            "R2xhc3MgYW5kIHRoZSBhdXRvLWluaXQgKGV2ZXJ5IExHLl9pbml0IGZ1bmN0aW9uLCBvbmNlIHRo"
            "ZSBET00gaXMgcmVhZHkpLgppZiAodHlwZW9mIG1vZHVsZSA9PT0gIm9iamVjdCIgJiYgbW9kdWxl"
            "ICYmIG1vZHVsZS5leHBvcnRzKSB7CiAgbW9kdWxlLmV4cG9ydHMgPSBMRzsKfSBlbHNlIHsKICBy"
            "b290LkxhZGFHbGFzcyA9IExHOwp9CgppZiAodHlwZW9mIGRvY3VtZW50ICE9PSAidW5kZWZpbmVk"
            "IikgewogIGNvbnN0IHJ1bkluaXQgPSAoKSA9PiB7CiAgICBmb3IgKGNvbnN0IGZuIG9mIExHLl9p"
            "bml0KSB7CiAgICAgIHRyeSB7IGZuKCk7IH0gY2F0Y2ggKGUpIHsgY29uc29sZS5lcnJvcigiTGFk"
            "YUdsYXNzIGluaXQ6IiwgZSk7IH0gICAvLyBvbmUgYnJva2VuIHBhcnQgZG9lc24ndCBzdG9wIHRo"
            "ZSBvdGhlcnMKICAgIH0KICB9OwogIGlmIChkb2N1bWVudC5yZWFkeVN0YXRlID09PSAibG9hZGlu"
            "ZyIpIGRvY3VtZW50LmFkZEV2ZW50TGlzdGVuZXIoIkRPTUNvbnRlbnRMb2FkZWQiLCBydW5Jbml0"
            "LCB7IG9uY2U6IHRydWUgfSk7CiAgZWxzZSBydW5Jbml0KCk7Cn0KfSkodHlwZW9mIGdsb2JhbFRo"
            "aXMgIT09ICJ1bmRlZmluZWQiID8gZ2xvYmFsVGhpcyA6IHRoaXMpOwo="
        ),
    ),
}

# Settings: reads the config block globals and validates them.
import ipaddress
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

DEFAULT_STATE_DIR = "~/.simpleadmin"

PRIVATE_NETWORKS = (
    "127.0.0.0/8", "::1/128", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16",
    "169.254.0.0/16", "fe80::/10", "fc00::/7",
)
FEATURE_NAMES = (
    "dashboard", "files", "editor", "processes", "terminal", "services", "logs", "updates", "power",
    "users", "security",
)


def _suggest(text):
    try:
        return str(ipaddress.ip_network(text, strict=False))
    except ValueError:
        return text


class SettingsError(Exception):
    """A setting in the config block is missing or invalid."""


@dataclass(frozen=True)
class Settings:
    password: str
    port: int
    bind: str
    https: bool
    file_root: Path
    idle_timeout_s: float
    allowed_networks: List[object]
    shell: str
    features: Dict[str, bool]
    state_dir: Path
    extra_hosts: Tuple[str, ...] = ()


_LABEL = re.compile(r"^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$")


def _extra_host(item):
    """One EXTRA_HOSTS entry as a case-folded name or a compressed address; SettingsError if not."""
    if not isinstance(item, str):
        raise SettingsError("EXTRA_HOSTS entries must be text, got %r" % (item,))
    if "%" not in item and item == item.strip():
        try:
            return ipaddress.ip_address(item).compressed
        except ValueError:
            pass
    name = item.lower()
    if name.endswith("."):
        name = name[:-1]
    if name and len(name) <= 253 and all(_LABEL.fullmatch(label) for label in name.split(".")):
        return name
    raise SettingsError(
        "EXTRA_HOSTS has an invalid entry %r: use a host name such as server.home.arpa or an IP "
        "address, without wildcards, ports or https://" % (item,))


def _need(ns, name, types, label):
    value = ns.get(name)
    if isinstance(value, bool) and bool not in types:
        raise SettingsError("%s must be %s" % (name, label))
    if not isinstance(value, types):
        raise SettingsError("%s must be %s" % (name, label))
    return value


def load_settings(ns):
    password = _need(ns, "PASSWORD", (str,), "text")
    port = _need(ns, "PORT", (int,), "a whole number")
    if not 1 <= port <= 65535:
        raise SettingsError("PORT must be between 1 and 65535")
    bind = _need(ns, "BIND", (str,), "text")
    https = _need(ns, "HTTPS", (bool,), "true or false")
    file_root = _need(ns, "FILE_ROOT", (str,), "text")
    idle = _need(ns, "IDLE_TIMEOUT_MINUTES", (int, float), "a number")
    if idle < 0:
        raise SettingsError("IDLE_TIMEOUT_MINUTES must not be negative")
    nets_in = _need(ns, "ALLOWED_NETWORKS", (list, tuple), "a list of CIDR strings")
    shell = _need(ns, "SHELL", (str,), "text")
    feats_in = _need(ns, "FEATURES", (dict,), "a dictionary")
    state_dir = _need(ns, "STATE_DIR", (str,), "text")
    extra_in = ns.get("EXTRA_HOSTS", [])  # older config files don't have the line
    if not isinstance(extra_in, (list, tuple)):
        raise SettingsError("EXTRA_HOSTS must be a list of host names or IP addresses")
    extra_hosts = []
    for item in extra_in:
        host = _extra_host(item)
        if host not in extra_hosts:
            extra_hosts.append(host)

    networks = []
    for item in nets_in:
        if not isinstance(item, str):
            raise SettingsError("ALLOWED_NETWORKS entries must be text, got %r" % (item,))
        for text in (PRIVATE_NETWORKS if item == "private" else (item,)):
            try:
                networks.append(ipaddress.ip_network(text, strict=True))
            except ValueError as err:
                msg = "ALLOWED_NETWORKS has an invalid network %r (%s)" % (text, err)
                if "host bits" in str(err):
                    msg += "; use the network address, e.g. %s" % _suggest(text)
                raise SettingsError(msg) from None

    unknown = sorted(set(feats_in) - set(FEATURE_NAMES))
    if unknown:
        raise SettingsError("FEATURES has unknown keys: %s" % ", ".join(map(str, unknown)))
    features = {}
    for name in FEATURE_NAMES:
        value = feats_in.get(name, True)
        if not isinstance(value, bool):
            raise SettingsError("FEATURES[%r] must be true or false" % name)
        features[name] = value

    return Settings(
        password=password, port=port, bind=bind, https=https,
        file_root=Path(file_root or "~").expanduser(),
        idle_timeout_s=float(idle) * 60 if idle else 0,
        allowed_networks=networks, shell=shell, features=features,
        state_dir=Path(state_dir or DEFAULT_STATE_DIR).expanduser(),
        extra_hosts=tuple(extra_hosts),
    )

# Security core: network allow-list, password check, login back-off, sessions.
import hmac
import ipaddress
import secrets
import threading
import time


def normalize_ip(text):
    """Parse an address, dropping any %zone and unwrapping IPv4-mapped IPv6."""
    addr = ipaddress.ip_address(text.split("%", 1)[0])
    mapped = getattr(addr, "ipv4_mapped", None)
    return mapped if mapped is not None else addr


def is_allowed(ip, networks):
    try:
        addr = normalize_ip(ip)
    except ValueError:
        return False
    return any(addr.version == net.version and addr in net for net in networks)


def passwords_match(given, expected):
    return hmac.compare_digest(
        given.encode("utf-8", "surrogatepass"), expected.encode("utf-8", "surrogatepass")
    )


def _limiter_key(ip):
    """Bucket key: the address for IPv4, the /64 prefix for IPv6."""
    try:
        addr = normalize_ip(ip)
    except ValueError:
        return str(ip)
    if addr.version == 6:
        return str(ipaddress.ip_network("%s/64" % addr, strict=False))
    return str(addr)


class LoginLimiter:
    """Login back-off. attempt() counts a try up front, so parallel requests can't beat it.

    Each key gets 4 free failures, then a wait of 30 s doubling to 900 s. When more than
    GLOBAL_MAX failures land inside GLOBAL_WINDOW across all keys, every attempt waits >= 60 s.
    """

    FREE = 4
    BASE = 30.0
    CAP = 900.0
    GLOBAL_MAX = 30
    GLOBAL_WINDOW = 900.0
    GLOBAL_WAIT = 60.0
    DECAY = 900.0
    GOOD_TTL = 3600.0
    MAX_KEYS = 10000

    def __init__(self, now=time.monotonic):
        self._now = now
        self._lock = threading.Lock()
        self._state = {}  # key -> [failures, blocked_until, last_failure]
        self._recent = []  # (timestamp, key) of recent failures, all keys
        self._good = {}  # key -> time of its last successful login

    def _prune(self, now):
        self._recent = [(t, k) for t, k in self._recent if now - t < self.GLOBAL_WINDOW]
        for key in [k for k, e in self._state.items()
                    if now - max(e[1], e[2]) >= self.DECAY]:
            del self._state[key]
        for key in [k for k, t in self._good.items() if now - t >= self.GOOD_TTL]:
            del self._good[key]

    def attempt(self, ip):
        """Return the wait in seconds (> 0, nothing changes), or 0 after counting a failure."""
        key = _limiter_key(ip)
        with self._lock:
            now = self._now()
            self._prune(now)
            entry = self._state.get(key)
            wait = max(0.0, entry[1] - now) if entry else 0.0
            if len(self._recent) > self.GLOBAL_MAX and key not in self._good:
                return max(wait, self.GLOBAL_WAIT)
            if wait > 0:
                return wait
            if entry is None:
                entry = self._state[key] = [0, 0.0, now]
            entry[0] += 1
            entry[2] = now
            self._recent.append((now, key))
            self._good.pop(key, None)
            over = entry[0] - self.FREE
            if over > 0:
                exponent = min(over - 1, 16)
                entry[1] = now + min(self.CAP, self.BASE * 2 ** exponent)
            while len(self._state) > self.MAX_KEYS:
                oldest = min(self._state, key=lambda k: self._state[k][2])
                del self._state[oldest]
            return 0.0

    def check(self, ip):
        """Read-only: seconds still to wait for this client, 0 if free."""
        with self._lock:
            entry = self._state.get(_limiter_key(ip))
            if not entry:
                return 0.0
            return max(0.0, entry[1] - self._now())

    def succeeded(self, ip):
        """A correct password: reset the key, drop its attempts from the global window, trust it."""
        key = _limiter_key(ip)
        with self._lock:
            self._state.pop(key, None)
            self._recent = [(t, k) for t, k in self._recent if k != key]
            if key in self._good or len(self._good) < self.MAX_KEYS:
                self._good[key] = self._now()

    def count(self, ip):
        with self._lock:
            entry = self._state.get(_limiter_key(ip))
            return entry[0] if entry else 0


class Sessions:
    """In-memory session tokens."""

    def __init__(self, now=time.monotonic):
        self._now = now
        self._lock = threading.Lock()
        self._tokens = {}

    def create(self):
        token = secrets.token_urlsafe(32)
        with self._lock:
            self._tokens[token] = self._now()
        return token

    def valid(self, token):
        with self._lock:
            return token in self._tokens

    def drop(self, token):
        with self._lock:
            self._tokens.pop(token, None)

    def clear(self):
        with self._lock:
            self._tokens.clear()

# TLS: a self-signed certificate made with the system openssl and reused while it is valid.
import hashlib
import ipaddress
import json
import os
import re
import shutil
import ssl
import subprocess
import tempfile
import time
from collections import namedtuple
from pathlib import Path

CertInfo = namedtuple("CertInfo", "cert_path key_path fingerprint_sha256")
CERT_DAYS = 825
_RENEW_MARGIN_S = 86400
# cert.json marker: the key uses a named curve. Older LibreSSL wrote explicit curve parameters,
# which no TLS client accepts, so certificates without this marker are made again.
_KEY_KIND = "ec-p256-named"


class TlsError(Exception):
    """No certificate could be made. The message says how to fall back to HTTP."""


def _fail(reason):
    return TlsError("Could not create a certificate: %s. Install openssl, or set HTTPS = False "
                    "in the settings at the top of this file." % reason)


_CERT_BLOCK = re.compile(r"-----BEGIN CERTIFICATE-----.+?-----END CERTIFICATE-----", re.S)


def _fingerprint(pem_path):
    """SHA-256 of the DER certificate found in a PEM file (which may also hold the key)."""
    block = _CERT_BLOCK.search(Path(pem_path).read_text())
    if not block:
        raise ValueError("no certificate in %s" % pem_path)
    der = ssl.PEM_cert_to_DER_cert(block.group(0))
    digest = hashlib.sha256(der).hexdigest().upper()
    return ":".join(digest[i:i + 2] for i in range(0, len(digest), 2))


_CONF_VALUE = re.compile(r"[A-Za-z0-9.:_-]+")
_HOST_RE = re.compile(r"[A-Za-z0-9._-]+")


def _names(hostnames, ips):
    """SAN entries ("DNS:x", "IP:y"); invalid hostnames and addresses are dropped."""
    out = set()
    for host in hostnames:
        if isinstance(host, str) and _HOST_RE.fullmatch(host):
            out.add("DNS:" + host)
    for ip in ips:
        try:
            out.add("IP:" + ipaddress.ip_address(str(ip).split("%", 1)[0]).compressed)
        except ValueError:
            pass
    return sorted(out)


def _still_valid(meta_path, pem_path, names):
    """The certificate's fingerprint while it is unexpired, matches cert.json and covers every
    wanted name; otherwise None."""
    try:
        meta = json.loads(meta_path.read_text())
        fresh = time.time() < meta["not_after"] - _RENEW_MARGIN_S
        fingerprint = _fingerprint(pem_path)
        if (fresh and meta.get("key") == _KEY_KIND and set(names) <= set(meta["names"])
                and fingerprint == meta["fingerprint"]):
            return fingerprint
    except (OSError, ValueError, KeyError, TypeError, ssl.SSLError):
        pass
    return None


def _config(names):
    # A config file works on both OpenSSL 3 and LibreSSL (macOS), which lacks some -addext uses.
    lines = ["[req]", "distinguished_name = dn", "prompt = no", "x509_extensions = v3_req",
             "[dn]", "CN = SimpleAdmin", "[v3_req]", "subjectAltName = @alt", "[alt]"]
    counts = {"DNS": 0, "IP": 0}
    for name in names:
        kind, value = name.split(":", 1)
        if not _CONF_VALUE.fullmatch(value):
            continue  # belt and braces: never write anything odd into the config
        counts[kind] += 1
        lines.append("%s.%d = %s" % (kind, counts[kind], value))
    return "\n".join(lines) + "\n"


def ensure_certificate(state_dir, hostnames, ips):
    """Return CertInfo for a certificate covering the names, creating it when needed."""
    names = _names(hostnames, ips)
    if not names:
        names = ["DNS:localhost"]
    try:
        state_dir.mkdir(parents=True, exist_ok=True)
        os.chmod(str(state_dir), 0o700)
    except OSError as exc:
        raise _fail("the state folder %s is not usable (%s)" % (state_dir, exc)) from exc
    pem_path = state_dir / "server.pem"  # private key first, then certificate; one atomic swap
    meta_path = state_dir / "cert.json"
    existing = _still_valid(meta_path, pem_path, names)
    if existing:
        return CertInfo(pem_path, pem_path, existing)
    openssl = shutil.which("openssl")
    if not openssl:
        raise _fail("openssl was not found")
    temps = []

    def temp(suffix):
        fd, path = tempfile.mkstemp(prefix="new-", suffix=suffix, dir=str(state_dir))
        os.close(fd)  # mkstemp creates the file with mode 0600
        temps.append(path)
        return path

    try:
        conf, new_key, new_cert = temp(".cnf"), temp(".key"), temp(".crt")
        new_pem, new_meta = temp(".pem"), temp(".json")
        with open(conf, "w") as handle:
            handle.write(_config(names))
        cmd = [
            openssl, "req", "-x509", "-newkey", "ec",
            "-pkeyopt", "ec_paramgen_curve:prime256v1",
            "-pkeyopt", "ec_param_enc:named_curve", "-nodes", "-days", str(CERT_DAYS),
            "-subj", "/CN=SimpleAdmin", "-config", conf,
            "-keyout", new_key, "-out", new_cert,
        ]
        try:
            proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
        except (OSError, subprocess.SubprocessError) as exc:
            raise _fail("openssl could not run (%s)" % exc) from exc
        if proc.returncode != 0:
            detail = proc.stderr.decode("utf-8", "replace").strip().splitlines()
            raise _fail("openssl failed (%s)"
                        % (detail[-1] if detail else "exit %d" % proc.returncode))
        fingerprint = _fingerprint(new_cert)
        with open(new_pem, "w") as handle:
            handle.write(Path(new_key).read_text())
            handle.write(Path(new_cert).read_text())
        os.chmod(new_pem, 0o600)
        with open(new_meta, "w") as handle:
            json.dump({"names": names, "not_after": time.time() + CERT_DAYS * 86400,
                       "fingerprint": fingerprint, "key": _KEY_KIND}, handle)
        os.replace(new_pem, str(pem_path))
        os.replace(new_meta, str(meta_path))
        return CertInfo(pem_path, pem_path, fingerprint)
    except (OSError, ValueError, ssl.SSLError) as exc:
        raise _fail("the certificate files could not be written or read (%s)" % exc) from exc
    finally:
        for path in temps:
            try:
                os.unlink(path)
            except OSError:
                pass

# System statistics (CPU, memory, disks) and host information. Linux reads /proc; macOS uses
# host_statistics via ctypes, vm_stat and sysctl.
import collections
import ctypes
import glob
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import threading
import time

_LINUX_SKIP_FS = {
    "proc", "sysfs", "tmpfs", "devtmpfs", "devpts", "overlay", "squashfs", "securityfs", "debugfs",
    "tracefs", "configfs", "fusectl", "mqueue", "hugetlbfs", "pstore", "bpf", "autofs",
    "binfmt_misc", "ramfs", "efivarfs", "nsfs", "rpc_pipefs",
}
_LINUX_SKIP_FUSE = {"fuse.portal", "fuse.gvfsd-fuse", "fuse.snapfuse"}
MACOS_DATA = "/System/Volumes/Data"


def parse_proc_stat(text):
    """(busy, total) jiffies from the aggregate ``cpu`` line of /proc/stat."""
    for line in text.splitlines():
        parts = line.split()
        if parts and parts[0] == "cpu":
            nums = [int(x) for x in parts[1:]]
            total = sum(nums[:8])  # guest time is already inside user/nice
            idle = nums[3] + (nums[4] if len(nums) > 4 else 0)
            return total - idle, total
    raise ValueError("no cpu line in /proc/stat")


def cpu_percent(prev, cur):
    """CPU use between two (busy, total) samples; 0.0 when no time has passed."""
    dtotal = cur[1] - prev[1]
    if dtotal <= 0:
        return 0.0
    return max(0.0, min(100.0, (cur[0] - prev[0]) * 100.0 / dtotal))


def parse_meminfo(text):
    """(total, used) bytes; used = MemTotal - MemAvailable."""
    values = {}
    for line in text.splitlines():
        m = re.match(r"(\w+):\s+(\d+)", line)
        if m:
            values[m.group(1)] = int(m.group(2)) * 1024
    return values["MemTotal"], values["MemTotal"] - values["MemAvailable"]


def parse_vm_stat(text, page_size, total):
    """Used bytes on macOS: active + wired + compressor pages, capped at total."""
    pages = {}
    for line in text.splitlines():
        m = re.match(r"(.+?):\s+(\d+)\.?\s*$", line)
        if m:
            pages[m.group(1).strip()] = int(m.group(2))
    keys = ("Pages active", "Pages wired down", "Pages occupied by compressor")
    used = sum(pages.get(k, 0) for k in keys)
    return min(used * page_size, total)


def _unescape_mount(path):
    return re.sub(r"\\([0-7]{3})", lambda m: chr(int(m.group(1), 8)), path)


def parse_mounts_linux(text):
    """Mount points of real filesystems from /proc/mounts."""
    out = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) < 3:
            continue
        mount, fstype = _unescape_mount(parts[1]), parts[2]
        if fstype in _LINUX_SKIP_FS or fstype.startswith("cgroup") or fstype in _LINUX_SKIP_FUSE:
            continue
        if mount not in out:
            out.append(mount)
    return out


def parse_mounts_macos(text):
    """Mount points from ``mount``: /, the Data volume and the visible volumes under /Volumes.

    Volumes flagged ``nobrowse`` (Recovery, Preboot, ...) are hidden system volumes and skipped;
    / and the Data volume always stay (Data carries ``nobrowse`` too).
    """
    out = []
    for line in text.splitlines():
        m = re.match(r".+? on (.+) \((.*)\)\s*$", line)
        if not m:
            continue
        mount = m.group(1)
        flags = [f.strip() for f in m.group(2).split(",")]
        visible = mount.startswith("/Volumes/") and "nobrowse" not in flags
        if (mount in ("/", MACOS_DATA) or visible) and mount not in out:
            out.append(mount)
    return out


def _run(cmd, timeout=10):
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=timeout)
    return proc.stdout.decode("utf-8", "replace")


# ---- GPU usage: the busiest GPU's busy %, or None when it can't be read ------------------------

GPU_INTERVAL_S = 2.0   # one reading per stats push, however many dashboards are open
GPU_IDLE_STOP_S = 10.0  # stop reading when no dashboard has asked for this long
GPU_RETRY_S = 60.0      # a source that failed or found nothing is tried again after this
IOREG_TIMEOUT_S = 2
NVIDIA_TIMEOUT_S = 5    # without persistence mode nvidia-smi can take a few seconds
GPU_FIRST_WAIT_S = NVIDIA_TIMEOUT_S + 1  # a cold reader waits at most this for its first reading
IOREG = "/usr/sbin/ioreg"
NVIDIA_SMI = "/usr/bin/nvidia-smi"
DRM_BUSY_GLOB = "/sys/class/drm/card*/device/gpu_busy_percent"
NVIDIA_PCI_GLOB = "/sys/bus/pci/drivers/nvidia/*/power/runtime_status"


def _busiest(values):
    """The largest of the values that are real percentages, or None."""
    good = [v for v in values if 0 <= v <= 100]
    return float(max(good)) if good else None


def parse_ioreg_gpu(text):
    """'Device Utilization %' from each IOAccelerator's PerformanceStatistics (macOS)."""
    return _busiest(int(v) for v in re.findall(r'"Device Utilization %"=(\d+)', text))


def parse_nvidia_smi(text):
    """One utilization.gpu number per line (csv, noheader, nounits); '[N/A]' lines are skipped."""
    return _busiest(int(line) for line in text.split() if line.isdigit())


def _runtime_suspended(status_path):
    """True when the kernel has put the device to sleep; reading it would wake it up.
    Other states are awake: "active", "resuming", and "unsupported" or "error" (always on)."""
    try:
        with open(status_path) as handle:
            return handle.read().strip() in ("suspended", "suspending")
    except OSError:
        return False  # no runtime power management: the device is always on


def read_drm_busy(paths):
    """The Linux DRM gpu_busy_percent files (AMD and others); unreadable ones are skipped.
    A runtime-suspended card counts as idle (0) and is not read, so polling never wakes it."""
    values = []
    for path in paths:
        if _runtime_suspended(os.path.join(os.path.dirname(path), "power", "runtime_status")):
            values.append(0)
            continue
        try:
            with open(path) as handle:
                values.append(int(handle.read().strip()))
        except (OSError, ValueError):
            continue
    return _busiest(values)


def _gpu_ioreg():
    return parse_ioreg_gpu(_run([IOREG, "-r", "-d", "1", "-w", "0", "-c", "IOAccelerator"],
                                timeout=IOREG_TIMEOUT_S))


def _gpu_drm():
    return read_drm_busy(sorted(glob.glob(DRM_BUSY_GLOB)))


def _gpu_nvidia():
    # nvidia-smi wakes a sleeping card (e.g. a laptop's discrete GPU): when every NVIDIA device
    # is runtime-suspended, it is idle and not asked.
    # nvidia-smi asks every card unless told which, so with any card asleep each awake card is
    # asked alone (-i with one PCI bus ID, which every version accepts) and the busiest kept.
    statuses = sorted(glob.glob(NVIDIA_PCI_GLOB))
    awake = [os.path.basename(os.path.dirname(os.path.dirname(p)))
             for p in statuses if not _runtime_suspended(p)]
    if statuses and not awake:
        return 0.0
    cmd = [NVIDIA_SMI, "--query-gpu=utilization.gpu", "--format=csv,noheader,nounits"]
    if len(awake) < len(statuses):
        value = _busiest_or_none(parse_nvidia_smi(_run(cmd + ["-i", bus], timeout=NVIDIA_TIMEOUT_S))
                                 for bus in awake)
        if value is not None:
            return value
        # None of the IDs answered (e.g. a container that sees only some of the host's cards):
        # ask plainly; nvidia-smi can't wake a card it can't see.
    return parse_nvidia_smi(_run(cmd, timeout=NVIDIA_TIMEOUT_S))


def _busiest_or_none(values):
    good = [v for v in values if v is not None]
    return max(good) if good else None


def gpu_sources():
    """The ways this machine's GPU usage can be read without administrator rights."""
    if sys.platform == "darwin":
        return [_gpu_ioreg]
    sources = [_gpu_drm]
    if os.path.exists(NVIDIA_SMI):
        sources.append(_gpu_nvidia)
    return sources


class GpuReader:
    """Reads GPU usage on its own thread, so a slow or hung tool never holds up a stats frame.

    latest() returns the newest reading (or None) at once and keeps the thread reading every
    `interval` s; with no latest() call for `idle_stop` s the thread ends, so nothing is read
    while no dashboard is open. Each reading asks every source and keeps the busiest; a source
    that fails or finds nothing is skipped for GPU_RETRY_S.
    """

    def __init__(self, sources=gpu_sources, interval=GPU_INTERVAL_S, idle_stop=GPU_IDLE_STOP_S,
                 clock=time.monotonic):
        self._sources = sources
        self._interval = interval
        self._idle_stop = idle_stop
        self._clock = clock
        self._skip_until = {}
        self._lock = threading.Lock()
        self._value = None
        self._first = threading.Event()
        self._wanted_at = 0.0
        self._thread = None

    def read_once(self):
        now = self._clock()
        values = []
        for source in self._sources():
            if self._skip_until.get(source, 0.0) > now:
                continue
            try:
                value = source()
            except (OSError, ValueError, subprocess.SubprocessError):
                value = None
            if value is None:
                self._skip_until[source] = now + GPU_RETRY_S
            else:
                values.append(value)
        return max(values) if values else None

    def _loop(self):
        while True:
            value = self.read_once()
            with self._lock:
                self._value = value
                self._first.set()
            time.sleep(self._interval)
            # Stop only after the pause, so a slow reading is never cleared before it is used.
            with self._lock:
                if time.monotonic() - self._wanted_at > self._idle_stop:
                    self._thread = None
                    self._value = None  # stale by the time anyone asks again
                    self._first.clear()
                    return

    def latest(self):
        with self._lock:
            self._wanted_at = time.monotonic()
            started = self._thread is None
            if started:
                self._thread = threading.Thread(target=self._loop, name="gpu", daemon=True)
                self._thread.start()
        # Only the caller that started the reader waits, until the first reading is done (instant
        # where the GPU is fast to read or absent), so a one-off /api/stats gets a value when
        # there is one; everyone else gets the newest reading at once.
        if started:
            self._first.wait(GPU_FIRST_WAIT_S)
        with self._lock:
            return self._value


def _macos_libc():
    libc = ctypes.CDLL("/usr/lib/libSystem.dylib")
    libc.mach_host_self.restype = ctypes.c_uint
    return libc


def _macos_cpu_ticks(libc, host):
    ticks = (ctypes.c_uint * 4)()
    count = ctypes.c_uint(4)
    libc.host_statistics.argtypes = [
        ctypes.c_uint, ctypes.c_int, ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint)]
    host_cpu_load_info = 3
    rc = libc.host_statistics(host, host_cpu_load_info, ticks, ctypes.byref(count))
    if rc != 0:
        raise OSError("host_statistics failed (%d)" % rc)
    user, system, idle, nice = list(ticks)
    return user + system + nice, user + system + idle + nice


class StatsSampler:
    """Samples CPU, memory, disks and GPU. CPU % is the change since the previous sample().

    The first sample() takes a short (~0.2 s) baseline so it reports a real value, not 0.
    """

    def __init__(self):
        self._mac = sys.platform == "darwin"
        self._prev = None
        self._libc = None
        self._host = None
        self._last_mem = (0, 0)
        self._gpu = GpuReader()

    def _cpu_ticks(self):
        if self._mac:
            if self._host is None:
                # mach_host_self() adds a port reference per call, so ask for it once.
                self._libc = _macos_libc()
                self._host = self._libc.mach_host_self()
            return _macos_cpu_ticks(self._libc, self._host)
        with open("/proc/stat") as handle:
            return parse_proc_stat(handle.read())

    def _cpu(self):
        try:
            if self._prev is None:
                self._prev = self._cpu_ticks()
                time.sleep(0.2)
            cur = self._cpu_ticks()
        except (OSError, ValueError):
            return 0.0
        pct = cpu_percent(self._prev, cur)
        self._prev = cur
        return round(pct, 1)

    def _read_memory(self):
        if self._mac:
            total = int(_run(["/usr/sbin/sysctl", "-n", "hw.memsize"]).strip())
            out = _run(["/usr/bin/vm_stat"])
            m = re.search(r"page size of (\d+) bytes", out)
            return total, parse_vm_stat(out, int(m.group(1)) if m else 4096, total)
        with open("/proc/meminfo") as handle:
            return parse_meminfo(handle.read())

    def _memory(self):
        """(total, used); the last good value (zeros at first) when reading fails."""
        try:
            self._last_mem = self._read_memory()
        except (OSError, ValueError, KeyError, subprocess.SubprocessError):
            pass
        return self._last_mem

    def _mounts(self):
        try:
            if self._mac:
                return parse_mounts_macos(_run(["/sbin/mount"]))
            with open("/proc/mounts") as handle:
                return parse_mounts_linux(handle.read())
        except (OSError, subprocess.SubprocessError):
            return ["/"]

    def _disks(self):
        mounts = self._mounts()
        if self._mac and MACOS_DATA in mounts and "/" in mounts:
            # "/" is a read-only system snapshot sharing one container with the Data volume.
            mounts.remove("/")
            mounts[mounts.index(MACOS_DATA)] = "/"
            usage_path = {"/": MACOS_DATA}
        else:
            usage_path = {}
        if not mounts:
            mounts = ["/"]  # e.g. a container whose root is an overlay
        disks, seen = [], set()
        for mount in mounts:
            path = usage_path.get(mount, mount)
            try:
                dev = os.stat(path).st_dev
                if dev in seen:
                    continue
                usage = shutil.disk_usage(path)
            except OSError:
                continue
            seen.add(dev)
            disks.append({"mount": mount, "total": usage.total, "used": usage.used})
        return disks

    def gpu(self):
        """The newest GPU reading; may wait briefly on a cold start, so callers holding a lock
        should call this first."""
        return self._gpu.latest()

    def sample_base(self):
        """Everything but the GPU."""
        total, used = self._memory()
        return {
            "ts": time.time(),
            "cpu_pct": self._cpu(),
            "mem": {"total": total, "used": used},
            "disks": self._disks(),
        }

    def sample(self):
        body = self.sample_base()
        body["gpu_pct"] = self.gpu()
        return body


def local_ips(probe_ipv6=True):
    """Non-loopback IPv4 and IPv6 addresses of this machine.

    probe_ipv6 adds the outbound IPv6 address; it can change between runs (privacy addresses), so
    callers that must stay stable, like the certificate names, pass False.
    """
    found = []

    def add(ip):
        ip = ip.split("%")[0]
        if ip and ip != "::1" and not ip.startswith("127.") and ip not in found:
            found.append(ip)

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("192.0.2.1", 9))  # UDP connect sends nothing; picks the outbound address
            add(sock.getsockname()[0])
    except OSError:
        pass
    if probe_ipv6:
        try:
            with socket.socket(socket.AF_INET6, socket.SOCK_DGRAM) as sock:
                sock.connect(("2001:db8::1", 9))  # sends nothing; picks the outbound IPv6 address
                add(sock.getsockname()[0])
        except OSError:
            pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None):
            add(info[4][0])
    except OSError:
        pass
    return found


_INET_RE = re.compile(r"^\s*inet6?\s+(?:addr:\s*)?([0-9A-Fa-f:.]+)", re.M)
_IP_ADDR_RE = re.compile(r"\sinet6?\s+([0-9A-Fa-f:.]+)")


def _valid(texts):
    out = []
    for text in texts:
        try:
            ipaddress.ip_address(text)
        except ValueError:
            continue
        out.append(text)
    return out


def parse_ifconfig(text):
    """Addresses from `ifconfig -a` (macOS, and Linux net-tools in either format), in order."""
    return _valid(_INET_RE.findall(text))


def parse_ip_addr(text):
    """Addresses from `ip -o addr show`, in order."""
    return _valid(_IP_ADDR_RE.findall(text))


def parse_if_inet6(text):
    """IPv6 addresses from /proc/net/if_inet6 (32 hex digits first on each line)."""
    out = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 6 and re.fullmatch(r"[0-9A-Fa-f]{32}", parts[0]):
            out.append(str(ipaddress.IPv6Address(int(parts[0], 16))))
    return out


def interface_addresses(run=None, which=None, system=None, if_inet6="/proc/net/if_inet6"):
    """Every non-loopback address on every interface, or None when no full list can be read.

    Used only for the reachability indicator: unlike local_ips it may include temporary IPv6
    addresses, so it must never feed the certificate names.
    """
    run = run or Runner()
    which = which or find_tool
    system = system or sys.platform
    found = []

    def tool(name, args, parse):
        path = which(name)
        if not path:
            return False
        try:
            code, out, _ = run([path] + args, timeout=5)
        except (OSError, ValueError, subprocess.SubprocessError):
            return False
        if code != 0:
            return False
        parsed = parse(out)
        if not parsed:  # exit 0 but a format we don't recognise: unreadable, not empty
            return False
        found.extend(parsed)
        return True

    if system == "darwin":
        ok = tool("ifconfig", ["-a"], parse_ifconfig)
    else:
        ok = tool("ip", ["-o", "addr", "show"], parse_ip_addr)
        if not ok:
            try:
                with open(if_inet6) as handle:
                    found.extend(parse_if_inet6(handle.read()))
            except (OSError, ValueError):
                pass
            ok = tool("ifconfig", ["-a"], parse_ifconfig)  # IPv4 needs ifconfig here
    if not ok:
        return None
    addresses = []
    for text in found:
        addr = normalize_ip(text)
        if not addr.is_loopback and str(addr) not in addresses:
            addresses.append(str(addr))
    # Nothing but loopback is no evidence of a complete list: assume the worst instead.
    return addresses or None


def _uptime_s():
    if sys.platform == "darwin":
        m = re.search(r"sec = (\d+)", _run(["/usr/sbin/sysctl", "-n", "kern.boottime"]))
        return max(1, int(time.time()) - int(m.group(1))) if m else 0
    with open("/proc/uptime") as handle:
        return int(float(handle.read().split()[0]))


def _os_version():
    if sys.platform == "darwin":
        return platform.mac_ver()[0]
    try:
        with open("/etc/os-release") as handle:
            for line in handle:
                if line.startswith("PRETTY_NAME="):
                    return line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return platform.release()


_PRIVATE = tuple(ipaddress.ip_network(n) for n in PRIVATE_NETWORKS)
# 100.64.0.0/10 (carrier-grade NAT) is not in _PRIVATE: other customers of the same ISP share it, so
# admitting it is not "private only", and an address in it is reachable by them.
_LOOPBACK = (ipaddress.ip_network("127.0.0.0/8"), ipaddress.ip_network("::1/128"))
_MAPPED = (ipaddress.ip_network("::ffff:0:0/96"),)


def _within(net, ranges):
    """True when net is a subnet of one of ranges (same IP version only)."""
    return any(net.version == r.version and net.subnet_of(r) for r in ranges)


def _reachable_from_outside(addr):
    """True when hosts outside this network could connect to addr (a normalized address):
    anything outside the private ranges, 100.64.0.0/10 included (other ISP customers share it)."""
    if any(addr.version == r.version and addr in r for r in _PRIVATE):
        return False
    # is_global is not used: it also rejects the documentation ranges (203.0.113.0/24 etc.).
    return not (addr.is_multicast or addr.is_unspecified or addr.is_reserved)


# How the server actually listens, read from its bound socket (listener_of):
#   family      4 or 6, the socket's address family
#   address     the bound address as normalize_ip gives it (an IPv4-mapped bind reads as IPv4)
#   dual_stack  True when an IPv6 socket also accepts IPv4 (IPV6_V6ONLY is off)
Listener = collections.namedtuple("Listener", "family address dual_stack")
# Used when the listener is not known: as if listening on every address of both families.
# (Together with an address set it judges only what those addresses allow; see reachability.)
_ANY_LISTENER = Listener(6, ipaddress.ip_address("::"), True)


def listener_of(sock):
    """The Listener for a bound socket."""
    family = 6 if sock.family == socket.AF_INET6 else 4
    address = normalize_ip(sock.getsockname()[0])
    dual = family == 6 and not sock.getsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY)
    return Listener(family, address, dual)


def _served(listener, addresses):
    """Addresses the listener answers on: the bound address, or for an unspecified bind the
    non-loopback addresses of the families it serves, IPv4 first. All normalized."""
    bound = listener.address
    if not bound.is_unspecified:
        return [bound]
    if bound.version == 4:  # 0.0.0.0, or ::ffff:0.0.0.0 on an IPv6 socket
        families = (4,)
    else:
        families = (4, 6) if listener.dual_stack else (6,)
    known = []
    for text in addresses:
        try:
            addr = normalize_ip(text)
        except ValueError:
            continue
        if not addr.is_loopback and addr not in known:
            known.append(addr)
    return [a for want in families for a in known if a.version == want]


def _in_any(addr, nets):
    return any(addr.version == n.version and addr in n for n in nets)


def reachability(settings, addresses, listener=None, ips=()):
    """Where this server can be reached from, worked out from the allow-list, the addresses on
    this computer's interfaces and the listening socket.

    addresses: every interface address (interface_addresses), or None when they could not be
    read. listener: the server's Listener (None: unknown, see _ANY_LISTENER). ips: the displayed
    addresses; the URL prefers one of them, and uses only them when addresses is None.
    Returns {"lan": {"reachable", "url"}, "internet": "blocked"|"exposed"|"port_forward_only"}.
    Nothing is sent to any outside host.
    """
    listener = listener or _ANY_LISTENER
    nets = settings.allowed_networks
    if listener.address.is_loopback or all(_within(net, _LOOPBACK) for net in nets):
        return {"lan": {"reachable": False, "url": None}, "internet": "blocked"}
    # is_allowed unwraps IPv4-mapped clients, so mapped allow-list networks never admit anyone.
    public_nets = [n for n in nets if not _within(n, _PRIVATE) and not _within(n, _MAPPED)]
    lan_nets = [n for n in nets if not _within(n, _LOOPBACK)]
    wildcard = listener.address.is_unspecified
    complete = addresses is not None

    served = _served(listener, addresses if complete else ips)
    candidates = [a for a in served if not (wildcard and a.is_link_local)]
    inside = [a for a in candidates if _in_any(a, lan_nets)]
    shown = set()
    for text in ips:
        try:
            shown.add(normalize_ip(text))
        except ValueError:
            pass
    inside.sort(key=lambda a: (a.version, a not in shown))
    # Benefit of the doubt when the address list is unknown, or holds no usable address of a
    # served family; otherwise only an allowed served address counts.
    reachable = bool(inside) or not complete or (wildcard and not candidates)
    url = None
    if inside:
        host = "[%s]" % inside[0] if inside[0].version == 6 else str(inside[0])
        url = "%s://%s:%d" % ("https" if settings.https else "http", host, settings.port)

    if not public_nets:
        internet = "blocked"
    elif not complete:
        internet = "exposed"  # without the full list, a public address can't be ruled out
    elif any(_reachable_from_outside(a) and _in_any(a, public_nets) for a in served):
        internet = "exposed"
    else:
        internet = "port_forward_only"
    return {"lan": {"reachable": reachable, "url": url}, "internet": internet}


_UNREAD = object()


def system_info(settings, ips=None, hostname=None, listener=None, addresses=_UNREAD):
    """The /api/system body without version and idle_timeout_s.

    ips and hostname, when given, are the values cached at start-up; listener is the server's
    Listener (None: unknown, judged as listening everywhere); addresses is the cached
    interface_addresses() result (read now when not given), used only for "reach".
    """
    try:
        uptime = _uptime_s()
    except (OSError, ValueError, subprocess.SubprocessError):
        uptime = 0
    ips = local_ips() if ips is None else list(ips)
    return {
        "hostname": socket.gethostname() if hostname is None else hostname,
        "os": "macOS" if sys.platform == "darwin" else "Linux",
        "os_version": _os_version(),
        "uptime_s": uptime,
        "ips": ips,
        "reach": reachability(settings, interface_addresses() if addresses is _UNREAD
                              else addresses, listener, ips),
        "elevated": os.geteuid() == 0,
        "features": dict(settings.features),
    }

# User and group accounts: records, input validation and the current-user rule.
import os
import pwd
import re
import sys
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

ADMIN_GROUPS: Dict[str, Tuple[str, ...]] = {
    "linux": ("sudo", "wheel", "admin"),
    "darwin": ("admin",),
}
_NAME_RE = re.compile(r"^[a-z_][a-z0-9_-]{0,31}$")
_FULL_NAME_MAX = 64
_PASSWORD_MAX = 256
_PASSWORD_MAX_BYTES = 512  # the terminal line buffer holds 1024; stay well inside it


class AccountError(Exception):
    """A refused account action, with the HTTP status and error code to answer with."""

    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


@dataclass
class User:
    name: str
    full_name: str
    id: int
    groups: List[str]
    locked: Optional[bool]
    admin: bool
    system: bool
    current: bool

    def to_json(self) -> dict:
        return {
            "name": self.name, "full_name": self.full_name, "id": self.id,
            "groups": list(self.groups), "locked": self.locked, "admin": self.admin,
            "system": self.system, "current": self.current,
        }


@dataclass
class Group:
    name: str
    id: int
    members: List[str]
    admin: bool
    system: bool
    primary: List[str] = field(default_factory=list)  # users whose primary group this is

    def to_json(self) -> dict:
        return {
            "name": self.name, "id": self.id, "members": list(self.members),
            "admin": self.admin, "system": self.system, "primary": list(self.primary),
        }


def validate_name(s) -> str:
    if not isinstance(s, str) or not _NAME_RE.fullmatch(s):
        raise AccountError(
            400, "bad_request",
            "The user name must start with a lowercase letter or _, then use only lowercase "
            "letters, digits, _ and -, at most 32 characters.")
    return s


def validate_full_name(s) -> str:
    if not isinstance(s, str) or len(s) > _FULL_NAME_MAX:
        raise AccountError(400, "bad_request", "The full name must be at most 64 characters.")
    if ":" in s or "," in s or any(ord(c) < 32 or ord(c) == 127 for c in s):
        raise AccountError(
            400, "bad_request", "The full name must not contain control characters, : or ,.")
    if s.startswith("-"):  # a system tool would read it as an option
        raise AccountError(400, "bad_request", "The full name must not start with -.")
    return s


def validate_password(s) -> str:
    if not isinstance(s, str) or not 1 <= len(s) <= _PASSWORD_MAX:
        raise AccountError(400, "bad_request", "The password must be 1 to 256 characters.")
    if any(ord(c) < 32 or ord(c) == 127 for c in s):
        raise AccountError(
            400, "bad_request", "The password must not contain control characters.")
    if len(s.encode("utf-8")) > _PASSWORD_MAX_BYTES:
        raise AccountError(400, "bad_request", "The password must be at most 512 bytes.")
    return s


def current_user_names() -> Set[str]:
    """The effective user and, under sudo, the user who ran sudo.

    A UID with no passwd entry (common in containers) has no name to protect; it is left out.
    """
    names: Set[str] = set()
    try:
        names.add(pwd.getpwuid(os.geteuid()).pw_name)
    except KeyError:
        pass
    sudo_user = os.environ.get("SUDO_USER")
    if sudo_user:
        names.add(sudo_user)
    return names


class Accounts:
    """Safeguards and roll-back in front of a per-OS account backend."""

    def __init__(self, backend, platform: str = sys.platform,
                 current: Optional[Set[str]] = None):
        self.backend = backend
        self.admin_groups = ADMIN_GROUPS["darwin" if platform == "darwin" else "linux"]
        self.current = set(current) if current is not None else current_user_names()

    def filevault_on(self) -> bool:
        return self.backend.filevault_on()

    def snapshot(self) -> dict:
        users = self.backend.list_users()
        for u in users:
            u.current = u.name in self.current
        return {"users": [u.to_json() for u in users],
                "groups": [g.to_json() for g in self.backend.list_groups()]}

    # -- helpers ---------------------------------------------------------
    def _user(self, name):
        validate_name(name)
        for u in self.backend.list_users():
            if u.name == name:
                return u
        raise AccountError(404, "no_such_user", "There is no user with that name.")

    def _groups(self, names) -> List[str]:
        if not isinstance(names, (list, tuple)):
            raise AccountError(400, "bad_request", "The groups must be a list.")
        known = {g.name for g in self.backend.list_groups()}
        for g in names:
            if not isinstance(g, str) or g not in known:
                raise AccountError(400, "bad_request", "That group does not exist.")
        return list(names)

    def _last_admin(self, name, group: Optional[str] = None) -> bool:
        """True if taking `name` out of the admin groups (or just `group`) leaves one empty."""
        users = {u.name: u for u in self.backend.list_users()}

        def enabled(g):
            return {m for m in [*g.members, *g.primary] if m != "root"
                    and m in users and users[m].locked is not True}

        for g in self.backend.list_groups():
            if g.name not in self.admin_groups or (group is not None and g.name != group):
                continue
            now = enabled(g)
            if name in now and len(now) == 1:
                return True
        return False

    def _guard_current(self, name):
        if name in self.current:
            raise AccountError(409, "is_current_user",
                               "You cannot lock or delete the account SimpleAdmin runs as, "
                               "or the account that started it with sudo.")

    def _guard_last_admin(self, name, group=None):
        if self._last_admin(name, group):
            raise AccountError(409, "last_admin",
                               "That would leave the computer without an enabled administrator.")

    # -- actions ---------------------------------------------------------
    def create(self, name, full_name, password, groups):
        validate_name(name)
        validate_full_name(full_name)
        validate_password(password)
        groups = self._groups(groups)
        if any(u.name == name for u in self.backend.list_users()) or \
                any(g.name == name for g in self.backend.list_groups()):
            raise AccountError(409, "exists", "A user or group with that name already exists.")
        # A failed create_user never rolls back: the name may belong to someone else, and a
        # partial create is the backend's own job to clean up.
        made_home = self.backend.create_user(name, full_name, password) is True
        try:
            for g in groups:
                self.backend.add_to_group(name, g)
        except AccountError:
            try:
                # remove the home only when this create made it: one kept from an earlier
                # delete (or any doubt) stays
                self.backend.delete_user(name, keep_home=not made_home)
            except AccountError:
                pass
            raise

    def change_groups(self, name, add, remove):
        validate_name(name)
        for lst in (add, remove):
            if not isinstance(lst, (list, tuple)):
                raise AccountError(400, "bad_request", "The groups must be a list.")
        self._user(name)
        add, remove = self._groups(add), self._groups(remove)
        primary = {g.name: g.primary for g in self.backend.list_groups()}
        # Every check runs before the first write, so a refusal leaves nothing half done.
        for g in remove:
            if name in primary.get(g, []):
                raise AccountError(
                    400, "bad_request",
                    "%s is %s's primary group and can't be removed." % (g, name))
            self._guard_last_admin(name, g)
        for g in add:
            self.backend.add_to_group(name, g)
        for g in remove:
            self.backend.remove_from_group(name, g)

    def reset_password(self, name, password):
        validate_name(name)
        validate_password(password)
        self._user(name)
        if self.backend.has_secure_token(name):
            raise AccountError(
                409, "has_secure_token",
                "This account can unlock FileVault, so its password cannot be reset here.")
        self.backend.set_password(name, password)

    def set_locked(self, name, locked, end_sessions) -> dict:
        """Lock or unlock. Returns {"sessions_ended": bool} and, for an unlock that worked
        only in part, "warning". A lock that worked stays a success even when its open
        sessions could not be ended afterwards."""
        self._user(name)
        if not locked:
            warning = self.backend.unlock(name)
            result = {"sessions_ended": False}
            if warning:
                result["warning"] = warning
            return result
        self._guard_current(name)
        self._guard_last_admin(name)
        self.backend.lock(name)
        if not end_sessions:
            return {"sessions_ended": False}
        try:
            self.backend.end_sessions(name)
        except AccountError:
            return {"sessions_ended": False}
        return {"sessions_ended": True}

    def delete(self, name, keep_home):
        self._user(name)
        self._guard_current(name)
        self._guard_last_admin(name)
        self.backend.delete_user(name, bool(keep_home))

# Linux account backend: reads getent; runs useradd, chpasswd, gpasswd, usermod, userdel, loginctl
# and pkill.
import datetime
import json
import subprocess
import tempfile

_TOOL_DIRS = ("/usr/sbin", "/usr/bin", "/sbin", "/bin")
_LOGIN_DEFS = "/etc/login.defs"
_NO_LOGIN_SHELLS = ("nologin", "false")
_LOCKS_FILE = "account-locks.json"  # user name -> the shadow expiry field from before a lock
_EPOCH = datetime.date(1970, 1, 1)


class Runner:
    """Runs one command as an argument list (never a shell) and returns (code, stdout, stderr)."""

    def __call__(self, argv: List[str], input: Optional[str] = None,
                 timeout: float = 30) -> Tuple[int, str, str]:
        env = {"LC_ALL": "C", "PATH": ":".join(_TOOL_DIRS)}
        kw = {"input": input} if input is not None else {"stdin": subprocess.DEVNULL}
        p = subprocess.run(argv, capture_output=True, encoding="utf-8", errors="replace",
                           timeout=timeout, env=env, shell=False, **kw)
        return p.returncode, p.stdout, p.stderr


def find_tool(name: str) -> Optional[str]:
    """Absolute path of a system tool from the fixed directories, or None."""
    for d in _TOOL_DIRS:
        path = os.path.join(d, name)
        if os.path.isfile(path) and os.access(path, os.X_OK):
            return path
    return None


def read_uid_min(text: str) -> int:
    """UID_MIN from login.defs text (default 1000)."""
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0] == "UID_MIN":
            try:
                return int(parts[1])
            except ValueError:
                return 1000
    return 1000


def _passwd_rows(text: str):
    for line in text.splitlines():
        f = line.split(":")
        if len(f) < 7 or not f[0]:
            continue
        try:
            uid, gid = int(f[2]), int(f[3])
        except ValueError:
            continue
        yield f[0], uid, gid, f[4].split(",")[0], f[6]


def parse_getent_passwd(text: str, uid_min: int) -> List[User]:
    users = []
    for name, uid, _gid, gecos, shell in _passwd_rows(text):
        system = uid < uid_min or os.path.basename(shell.strip()) in _NO_LOGIN_SHELLS \
            or uid == 65534
        users.append(User(name=name, full_name=gecos, id=uid, groups=[], locked=None,
                          admin=False, system=system, current=False))
    return users


def parse_passwd_gids(text: str) -> Dict[str, int]:
    return {name: gid for name, _uid, gid, _g, _s in _passwd_rows(text)}


def parse_getent_group(text: str, uid_min: int = 1000) -> List[Group]:
    groups = []
    for line in text.splitlines():
        f = line.split(":")
        if len(f) < 4 or not f[0]:
            continue
        try:
            gid = int(f[2])
        except ValueError:
            continue
        members = [m for m in f[3].split(",") if m]
        groups.append(Group(name=f[0], id=gid, members=members,
                            admin=f[0] in ADMIN_GROUPS["linux"], system=gid < uid_min))
    return groups


def _shadow_rows(text: str):
    for line in text.splitlines():
        f = line.split(":")
        if f[0]:
            yield f


def _expired(expire: str, today: int) -> Optional[bool]:
    """Shadow field 8: empty or negative (-1, "never" for glibc and pam_unix) is not expired;
    a day number on or before today is. None when it can't be read."""
    if expire == "":
        return False
    try:
        day = int(expire)
    except ValueError:
        return None
    return 0 <= day <= today


def parse_shadow_locked(text: str, today: int) -> Dict[str, Optional[bool]]:
    """Per user: True when the account has expired (shadow field 8 set, not negative and
    <= today).

    A password hash starting with "!" or "*" is not a lock here: SSH-key-only accounts have
    one and can still sign in. None for a line that can't be read."""
    locked: Dict[str, Optional[bool]] = {}
    for f in _shadow_rows(text):
        locked[f[0]] = _expired(f[7].strip(), today) if len(f) >= 8 else None
    return locked


def expiry_argument(recorded) -> str:
    """The `usermod -e` value that gives back a recorded shadow expiry: YYYY-MM-DD for a
    day number, "" (no expiry) for anything else."""
    if not isinstance(recorded, str) or not re.fullmatch(r"[0-9]{1,6}", recorded):
        return ""
    try:
        return (_EPOCH + datetime.timedelta(days=int(recorded))).isoformat()
    except OverflowError:
        return ""


class LinuxBackend:
    def __init__(self, runner=None, find=find_tool, state_dir=None):
        self.runner = runner if runner is not None else Runner()
        self.find = find
        self.state_dir = Path(state_dir) if state_dir is not None \
            else Path(DEFAULT_STATE_DIR).expanduser()
        self.lexists = os.path.lexists
        self.euid = os.geteuid
        self.today = lambda: int(time.time() // 86400)  # days since 1970, as in shadow

    # -- running tools ---------------------------------------------------
    def _call(self, tool: str, args: List[str], input: Optional[str] = None,
              secret: Optional[str] = None) -> Tuple[int, str, str]:
        path = self.find(tool)
        if not path:
            raise AccountError(502, "system_refused", "The tool %s is not available." % tool)
        try:
            return self.runner([path] + list(args), input=input, timeout=30)
        except subprocess.TimeoutExpired:
            raise AccountError(
                502, "system_refused", "%s took too long and was stopped." % tool) from None
        except OSError as e:
            raise AccountError(502, "system_refused", "%s could not run: %s" % (
                tool, self._clean(str(e), secret))) from None

    @staticmethod
    def _clean(text: str, secret: Optional[str]) -> str:
        if secret:
            text = text.replace(secret, "***")
        return text.strip()[:300]

    def _run(self, tool: str, args: List[str], input: Optional[str] = None,
             secret: Optional[str] = None) -> str:
        code, out, err = self._call(tool, args, input, secret)
        if code != 0:
            detail = self._clean(err or out, secret)
            raise AccountError(502, "system_refused", "%s failed%s" % (
                tool, ": " + detail if detail else " (exit code %d)." % code))
        return out

    # -- reading ---------------------------------------------------------
    def read_login_defs(self) -> str:
        try:
            with open(_LOGIN_DEFS, encoding="utf-8", errors="replace") as f:
                return f.read()
        except OSError:
            return ""

    def _load(self):
        uid_min = read_uid_min(self.read_login_defs())
        passwd_text = self._run("getent", ["passwd"])
        users = parse_getent_passwd(passwd_text, uid_min)
        gids = parse_passwd_gids(passwd_text)
        groups = parse_getent_group(self._run("getent", ["group"]), uid_min)
        by_gid = {g.id: g for g in groups}
        for u in users:  # primary-group members are not listed in /etc/group
            g = by_gid.get(gids.get(u.name))
            if g is not None:
                g.primary.append(u.name)
        for u in users:
            u.groups = [g.name for g in groups if u.name in g.members or u.name in g.primary]
            u.admin = any(g.admin for g in groups if u.name in g.members or u.name in g.primary)
        return users, groups

    def _shadow(self) -> Optional[str]:
        """All of `getent shadow` in one call, or None when not root or it can't be read.
        It holds password hashes: they never leave this backend."""
        if self.euid() != 0:
            return None
        try:
            code, out, _err = self._call("getent", ["shadow"])
        except AccountError:
            return None
        return out if code == 0 else None

    def list_users(self) -> List[User]:
        users, _groups = self._load()
        shadow = self._shadow()
        if shadow is None:
            return users  # only root can read whether other accounts are locked
        locked = parse_shadow_locked(shadow, self.today())
        for u in users:
            u.locked = locked.get(u.name)
        return users

    def list_groups(self) -> List[Group]:
        return self._load()[1]

    # -- changing --------------------------------------------------------
    def _home_base(self) -> Optional[str]:
        """useradd's HOME default (`useradd -D`), or None when it can't be read."""
        try:
            code, out, _err = self._call("useradd", ["-D"])
        except AccountError:
            return None
        if code != 0:
            return None
        for line in out.splitlines():
            if line.startswith("HOME="):
                base = line[5:].strip()
                return base if base.startswith("/") else None
        return None

    def _account_home(self, name: str) -> Optional[str]:
        """The home folder in the account's passwd entry, or None."""
        try:
            code, out, _err = self._call("getent", ["passwd", name])
        except AccountError:
            return None
        f = out.strip().split(":")
        return f[5] if code == 0 and len(f) >= 7 and f[0] == name else None

    def create_user(self, name: str, full_name: str, password: str) -> bool:
        """Create the account. Returns True when this create made its home folder (so a
        roll-back may remove it); a folder that was there before, or any doubt, gives False."""
        base = self._home_base()
        home = os.path.normpath(os.path.join(base, name)) if base else None
        home_before = self.lexists(home) if home else True
        self._run("useradd", ["-m", "-c", full_name, name])
        account_home = None if home_before else self._account_home(name)
        made_home = account_home is not None and os.path.normpath(account_home) == home
        try:
            self.set_password(name, password)
        except AccountError:
            try:
                self._run("userdel", (["-r"] if made_home else []) + [name])
            except AccountError:
                pass
            raise
        return made_home

    def set_password(self, name: str, password: str) -> None:
        self._run("chpasswd", [], input="%s:%s\n" % (name, password), secret=password)

    def add_to_group(self, name: str, group: str) -> None:
        self._run("gpasswd", ["-a", name, group])

    def remove_from_group(self, name: str, group: str) -> None:
        self._run("gpasswd", ["-d", name, group])

    # Lock = account expiry only (`usermod -e 1`): sshd and PAM refuse an expired account for
    # passwords and keys alike, and the password hash is never touched. The expiry the account
    # had before is kept in STATE_DIR and given back on unlock.
    def _locks_path(self) -> Path:
        return self.state_dir / _LOCKS_FILE

    def _read_locks(self) -> Dict[str, str]:
        """The recorded expiries; a missing or unreadable file is no records."""
        try:
            with open(self._locks_path(), encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            return {}
        if not isinstance(data, dict):
            return {}
        return {k: v for k, v in data.items() if isinstance(k, str) and isinstance(v, str)}

    def _write_locks(self, locks: Dict[str, str]) -> None:
        """Replace the file in one step: a private temp file, then os.replace."""
        self.state_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix="locks-", suffix=".tmp", dir=str(self.state_dir))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:  # mkstemp makes it 0600
                json.dump(locks, f, sort_keys=True)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, str(self._locks_path()))
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise

    def _save_locks(self, locks: Dict[str, str]) -> None:
        try:
            self._write_locks(locks)
        except OSError as e:
            raise AccountError(502, "system_refused",
                               "The lock record in %s could not be saved: %s" % (
                                   self.state_dir, e.strerror or e)) from None

    def _expire_field(self, name: str) -> Optional[str]:
        """The user's shadow expiry field as it is now, or None when it can't be read."""
        for f in _shadow_rows(self._shadow() or ""):
            if f[0] == name and len(f) >= 8:
                return f[7].strip()
        return None

    def lock(self, name: str) -> None:
        current = self._expire_field(name)
        if current is None:  # never record a guess: unlock would put it back
            raise AccountError(502, "system_refused",
                               "Couldn't read %s's current account settings, so it wasn't "
                               "locked." % name)
        if _expired(current, self.today()) is True:
            return  # already expired: locked as it is; keep any record as it is
        before = self._read_locks()
        locks = dict(before)
        locks[name] = current  # exactly as it was
        self._save_locks(locks)
        try:
            self._run("usermod", ["-e", "1", name])
        except AccountError:
            try:
                self._write_locks(before)
            except OSError:
                pass
            raise

    def unlock(self, name: str) -> Optional[str]:
        """Give back the expiry recorded at lock time. An end date that has passed meanwhile
        is cleared instead (unlock means "let them in again"); the warning returned says so."""
        locks = self._read_locks()
        restore = expiry_argument(locks.get(name, ""))
        warning = None
        if restore and _expired(locks[name], self.today()):
            warning = ("%s's earlier end date (%s) has passed, so the account now has no end "
                       "date." % (name, restore))
            restore = ""
        self._run("usermod", ["-e", restore, name])
        if name in locks:
            del locks[name]
            try:
                self._write_locks(locks)
            except OSError:
                pass  # the unlock worked; the next lock overwrites a stale record
        return warning

    def delete_user(self, name: str, keep_home: bool) -> None:
        self._run("userdel", ([] if keep_home else ["-r"]) + [name])

    def end_sessions(self, name: str) -> None:
        try:
            code, _out, _err = self._call("loginctl", ["terminate-user", name])
        except AccountError:
            code = 1
        if code == 0:
            return
        code, _out, err = self._call("pkill", ["-KILL", "-u", name])
        if code not in (0, 1):  # 1 means there were no processes to end
            raise AccountError(502, "system_refused",
                               "pkill failed: %s" % self._clean(err, None))

    def filevault_on(self) -> bool:
        return False

    def has_secure_token(self, name: str) -> bool:
        return False

# macOS account backend: dscl to read, sysadminctl, dseditgroup, pwpolicy and pkill to change.
import errno
import pty
import select
import signal

_PROMPT_RE = re.compile(r"(?i)password[^\n]*[:?]\s*$")
_FAILURE_RE = re.compile(
    r"(?i)\b(error|failed|failure|not authorized|not permitted|denied|refused|incorrect)\b")
# Lines sysadminctl logs after a change that worked; every other line with a failure word is a
# failure (fail closed). Each one is from sysadminctl's own messages:
_BENIGN_RE = re.compile(
    r"(?i)("
    # the login keychain still has the old password; the account password did change
    r"Failed to update keychain password"
    # the data-protection grace period call after a password change; not the change itself
    r"|### MKBDeviceSetGracePeriod error"
    r")")
_MAC_SYSTEM_UID = 500
_MAX_PROMPTS = 2  # password and its verification; anything more is not ours to answer


def run_with_prompt(argv: List[str], answer: str, timeout: float = 30) -> Tuple[int, str]:
    """Run argv on a pseudo-terminal and type `answer` at every password prompt.

    Returns (exit code, output) with the answer removed from the output. A command that runs
    longer than `timeout` seconds is killed and subprocess.TimeoutExpired is raised.
    """
    env = {"LC_ALL": "C", "PATH": ":".join(_TOOL_DIRS)}
    pid, fd = pty.fork()
    if pid == 0:  # child: only exec, never return into the server
        try:
            os.execve(argv[0], argv, env)
        finally:
            os._exit(127)
    buf = b""
    seen = 0  # bytes of buf already answered
    answered = 0
    deadline = time.monotonic() + timeout
    try:
        while True:
            left = deadline - time.monotonic()
            if left <= 0:
                os.kill(pid, signal.SIGKILL)
                raise subprocess.TimeoutExpired(argv[0], timeout)
            ready, _w, _x = select.select([fd], [], [], min(left, 0.2))
            if ready:
                try:
                    chunk = os.read(fd, 4096)
                except OSError as e:
                    if e.errno != errno.EIO:  # EIO: the child closed its end
                        raise
                    chunk = b""
                if not chunk:
                    break
                buf += chunk
                text = buf[seen:].decode("utf-8", errors="replace")
                if answered < _MAX_PROMPTS and _PROMPT_RE.search(text):
                    answered += 1
                    os.write(fd, (answer + "\n").encode("utf-8"))
                    seen = len(buf)
        _pid, status = os.waitpid(pid, 0)
    except BaseException:
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass
        try:
            os.waitpid(pid, 0)
        except OSError:
            pass
        raise
    finally:
        os.close(fd)
    code = os.waitstatus_to_exitcode(status) if hasattr(os, "waitstatus_to_exitcode") \
        else (os.WEXITSTATUS(status) if os.WIFEXITED(status) else -os.WTERMSIG(status))
    out = buf.decode("utf-8", errors="replace").replace("\r\n", "\n")
    if answer:
        out = out.replace(answer, "")
    return code, out


def parse_dscl_list(text: str) -> List[Tuple[str, int]]:
    """Rows of `dscl . -list /Users UniqueID` (name, number)."""
    rows = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) != 2:
            continue
        try:
            rows.append((parts[0], int(parts[1])))
        except ValueError:
            continue
    return rows


def parse_dscl_groups(text: str) -> Dict[str, List[str]]:
    """Rows of `dscl . -list /Groups GroupMembership`: group name -> member names."""
    groups: Dict[str, List[str]] = {}
    for line in text.splitlines():
        parts = line.split()
        if parts and not line[0].isspace():
            groups[parts[0]] = parts[1:]
    return groups


def parse_dscl_names(text: str) -> Dict[str, str]:
    """Rows of `dscl . -list /Users RealName`; a value may sit on the next, indented line."""
    names: Dict[str, str] = {}
    last = None
    for line in text.splitlines():
        if not line.strip():
            continue
        if line[0].isspace():
            if last is not None:
                names[last] = line.strip()
            continue
        parts = re.split(r"\s{2,}|\s+", line.strip(), maxsplit=1)
        last = parts[0]
        names[last] = parts[1].strip() if len(parts) > 1 else ""
    return names


class MacBackend(LinuxBackend):
    """Same tool-running and error handling as the Linux backend, with the macOS tools."""

    def __init__(self, runner=None, prompt_runner=run_with_prompt, find=find_tool):
        super().__init__(runner=runner, find=find)
        self.prompt_runner = prompt_runner

    # -- running tools ---------------------------------------------------
    def _prompt(self, tool: str, args: List[str], answer: str) -> Tuple[int, str]:
        """Run a tool whose password prompt is answered on a pty: (exit code, output)."""
        path = self.find(tool)
        if not path:
            raise AccountError(502, "system_refused", "The tool %s is not available." % tool)
        try:
            code, out = self.prompt_runner([path] + list(args), answer, timeout=30)
        except subprocess.TimeoutExpired:
            raise AccountError(
                502, "system_refused", "%s took too long and was stopped." % tool) from None
        except Exception as e:  # a pty or fork failure
            raise AccountError(502, "system_refused", "%s could not run: %s" % (
                tool, self._clean(str(e), answer))) from None
        return code, out

    def _refused(self, tool: str, code: int, out: str, secret: Optional[str]) -> AccountError:
        detail = self._clean(out, secret)
        return AccountError(502, "system_refused", "%s failed%s" % (
            tool, ": " + detail if detail else " (exit code %d)." % code))

    @staticmethod
    def _failure_lines(out: str) -> List[str]:
        """Lines with a failure word that are not one of sysadminctl's known-benign notices."""
        return [line for line in (out or "").splitlines()
                if _FAILURE_RE.search(line) and not _BENIGN_RE.search(line)]

    def _check_outcome(self, tool: str, code: int, out: str, secret: Optional[str]) -> None:
        # sysadminctl can exit 0 after logging an error, so look at its output too
        if code != 0 or _FAILURE_RE.search(out or ""):
            raise self._refused(tool, code, out, secret)

    def _exists(self, name: str) -> bool:
        code, _out, _err = self._call("dscl", [".", "-read", "/Users/" + name])
        return code == 0

    # -- reading ---------------------------------------------------------
    def _list(self, kind: str, attr: str) -> str:
        return self._run("dscl", [".", "-list", "/" + kind, attr])

    def _load(self):
        uids = parse_dscl_list(self._list("Users", "UniqueID"))
        gids_of = dict(parse_dscl_list(self._list("Users", "PrimaryGroupID")))
        names = parse_dscl_names(self._list("Users", "RealName"))
        membership = parse_dscl_groups(self._list("Groups", "GroupMembership"))
        group_ids = parse_dscl_list(self._list("Groups", "PrimaryGroupID"))
        users = [User(name=n, full_name=names.get(n, ""), id=uid, groups=[], locked=None,
                      admin=False, system=n.startswith("_") or uid < _MAC_SYSTEM_UID,
                      current=False) for n, uid in uids]
        groups = []
        for gname, gid in group_ids:
            primary = [u.name for u in users if gids_of.get(u.name) == gid]
            members = [m for m in membership.get(gname, []) if m not in primary]
            groups.append(Group(name=gname, id=gid, members=members,
                                admin=gname in ADMIN_GROUPS["darwin"],
                                system=gname.startswith("_") or gid < _MAC_SYSTEM_UID,
                                primary=primary))
        for u in users:
            mine = [g for g in groups if u.name in g.members or u.name in g.primary]
            u.groups = [g.name for g in mine]
            u.admin = any(g.admin for g in mine)
        return users, groups

    def list_users(self) -> List[User]:
        users, _groups = self._load()
        for u in users:
            try:
                code, out, _err = self._call(
                    "dscl", [".", "-read", "/Users/" + u.name, "AuthenticationAuthority"])
            except AccountError:
                continue
            u.locked = (";DisabledUser;" in out) if code == 0 else None
        return users

    # -- changing --------------------------------------------------------
    def create_user(self, name: str, full_name: str, password: str) -> bool:
        """Create the account. Returns True when this create made its home folder (so a
        roll-back may remove it); a folder that was there before, or any doubt, gives False."""
        args = ["-addUser", name] + (["-fullName", full_name] if full_name else []) \
            + ["-password", "-"]
        home = "/Users/" + name
        home_before = self.lexists(home)
        existed = self._exists(name)
        code, out = self._prompt("sysadminctl", args, password)
        if code != 0:
            error = self._refused("sysadminctl", code, out, password)
            if not existed:
                self._remove_partial(name, home, home_before)
            raise error
        if self._exists(name):  # created: the account is there whatever the tool logged
            return self._made_home(name, home, home_before)
        if self._failure_lines(out):
            raise self._refused("sysadminctl", code, out, password)
        raise AccountError(502, "system_refused",
                           "sysadminctl did not create the user %s." % name)

    def _made_home(self, name: str, home: str, home_before: bool) -> bool:
        """True when the account's record reads `home` as its home and that folder wasn't
        there before; False when the record can't be read."""
        if home_before:
            return False
        try:
            code, out, _err = self._call(
                "dscl", [".", "-read", "/Users/" + name, "NFSHomeDirectory"])
        except AccountError:
            code, out = 1, ""
        m = re.search(r"(?m)^NFSHomeDirectory:\s*(\S.*?)\s*$", out) if code == 0 else None
        # sysadminctl deletes the home the record holds: unless it was read and is the folder
        # this create made, keep it (any doubt keeps it)
        return bool(m) and os.path.normpath(m.group(1)) == home

    def _remove_partial(self, name: str, home: str, home_before: bool) -> None:
        """Delete an account a failed -addUser left behind (only ever one this call made),
        and its home folder only when this call made that too."""
        try:
            if self._exists(name):
                keep = [] if self._made_home(name, home, home_before) else ["-keepHome"]
                self._call("sysadminctl", ["-deleteUser", name] + keep)
        except Exception:  # noqa: BLE001  (the create's own error is the one to report)
            pass

    def set_password(self, name: str, password: str) -> None:
        code, out = self._prompt(
            "sysadminctl", ["-resetPasswordFor", name, "-newPassword", "-"], password)
        if code != 0 or self._failure_lines(out):  # fail closed on any unknown failure line
            raise self._refused("sysadminctl", code, out, password)

    def add_to_group(self, name: str, group: str) -> None:
        self._run("dseditgroup", ["-o", "edit", "-a", name, "-t", "user", group])

    def remove_from_group(self, name: str, group: str) -> None:
        self._run("dseditgroup", ["-o", "edit", "-d", name, "-t", "user", group])

    def lock(self, name: str) -> None:
        self._run("pwpolicy", ["-u", name, "disableuser"])

    def unlock(self, name: str) -> None:
        self._run("pwpolicy", ["-u", name, "enableuser"])

    def delete_user(self, name: str, keep_home: bool) -> None:
        code, out, err = self._call(
            "sysadminctl", ["-deleteUser", name] + (["-keepHome"] if keep_home else []))
        if not self._exists(name):
            return  # gone: the delete worked whatever the tool logged
        self._check_outcome("sysadminctl", code, "%s\n%s" % (out, err), None)
        raise AccountError(502, "system_refused",
                           "sysadminctl did not delete the user %s." % name)

    def end_sessions(self, name: str) -> None:
        code, _out, err = self._call("pkill", ["-KILL", "-u", name])
        if code not in (0, 1):  # 1 means there were no processes to end
            raise AccountError(502, "system_refused",
                               "pkill failed: %s" % self._clean(err, None))

    def filevault_on(self) -> bool:
        try:
            code, _out, _err = self._call("fdesetup", ["isactive"])
        except AccountError:
            return False
        return code == 0

    def has_secure_token(self, name: str) -> bool:
        _code, out, err = self._call("sysadminctl", ["-secureTokenStatus", name])
        m = re.search(r"\b(ENABLED|DISABLED)\b", "%s\n%s" % (out, err))
        if not m:
            raise AccountError(502, "system_refused",
                               "The secure token status of %s could not be read." % name)
        return m.group(1) == "ENABLED"

# Security section: read-only checks of this computer's basic protections and of SimpleAdmin's
# own settings. Nothing here changes anything. Tools run as argument lists with a short timeout;
# a missing tool, a refusal or odd output is "unknown", never an error.
import glob as _glob
import os
import re
import stat
import subprocess
import sys
import threading
import time

CHECK_TIMEOUT_S = 3
CHECKS_TTL_S = 10  # opening the page again within this reuses the last answer
_DETAIL_MAX = 300


def parse_socketfilterfw(text):
    """macOS application firewall: True on (State 1 or 2), False off, None unreadable."""
    m = re.search(r"State = (\d)", text)
    return None if not m else m.group(1) != "0"


def parse_fdesetup(text):
    """FileVault: "on", "off", "pending" (turns on at the next restart) or None."""
    if re.search(r"FileVault is Off, but will be enabled", text):
        return "pending"
    m = re.search(r"FileVault is (On|Off)\b", text)
    return m.group(1).lower() if m else None


def parse_spctl(text):
    """Gatekeeper: True, False or None."""
    m = re.search(r"assessments (enabled|disabled)", text)
    return None if not m else m.group(1) == "enabled"


def parse_csrutil(text):
    """System Integrity Protection: "on", "off", "custom" (partly off) or None."""
    m = re.search(r"System Integrity Protection status: (enabled|disabled|unknown)", text)
    if not m:
        return None
    if "(Custom Configuration)" in text:  # macOS 10.x says "enabled (Custom Configuration)"
        return "custom"
    return {"enabled": "on", "disabled": "off", "unknown": "custom"}[m.group(1)]


def parse_defaults_ints(text):
    """The integer keys of `defaults read` output: {"AutomaticDownload": 1, ...}."""
    return {k: int(v) for k, v in re.findall(r"^\s*(\w+) = (-?\d+);", text, re.M)}


def parse_ufw(text):
    """`ufw status`: True active, False inactive, None (not root, or unreadable)."""
    m = re.search(r"^Status: (active|inactive)", text, re.M)
    return None if not m else m.group(1) == "active"


def parse_apt_periodic(text):
    """True if APT's periodic Unattended-Upgrade is switched on in this apt.conf text."""
    on = False
    for line in text.splitlines():
        line = line.split("//", 1)[0].strip()
        m = re.fullmatch(r'APT::Periodic::Unattended-Upgrade\s+"([^"]*)"\s*;?', line)
        if m:  # a count of days, or an interval such as "1d" or "always"
            on = m.group(1).strip() not in ("", "0", "never")
    return on


_SSHD_MAX_FILES = 64


def sshd_settings(path, read, glob):
    """(settings, complete): the global sshd keywords (lower case) as sshd reads them, the first
    value winning, Include expanded in place, stopping at the first Match block (what follows is
    conditional). complete is False when a file couldn't be read (often: only root may) or there
    were more than _SSHD_MAX_FILES files, so the settings may not be what sshd uses."""
    state = {"out": {}, "seen": set(), "complete": True}
    _sshd_into(state, path, read, glob, top=True)
    return state["out"], state["complete"]


def _sshd_into(state, path, read, glob, top=False):
    """Returns False when reading must stop altogether: a Match in the top file (everything after
    it is conditional) or too many files. A Match in an included file ends only that file, as in
    sshd."""
    if path in state["seen"]:
        return True
    if len(state["seen"]) >= _SSHD_MAX_FILES:
        state["complete"] = False
        return False
    state["seen"].add(path)
    try:
        text = read(path)
    except (OSError, KeyError, UnicodeDecodeError):
        state["complete"] = False
        return True
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        parts = re.split(r"\s*=\s*|\s+", line, maxsplit=1)
        key = parts[0].lower()
        value = parts[1].strip() if len(parts) > 1 else ""
        if key == "match":
            return not top
        if key == "include":
            for pattern in value.split():
                if not pattern.startswith("/"):
                    pattern = "/etc/ssh/" + pattern
                for name in glob(pattern):
                    if not _sshd_into(state, name, read, glob):
                        return False
            continue
        state["out"].setdefault(key, value.split()[0].lower() if value else "")
    return True


class LocalSystem:
    """The real computer, for security_checks. Tests pass a fake with the same four methods."""

    def __init__(self, elevated):
        self.elevated = elevated

    def run(self, cmd):
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              stdin=subprocess.DEVNULL, timeout=CHECK_TIMEOUT_S)
        return proc.stdout.decode("utf-8", "replace")

    def read(self, path):
        """At most 64 KiB of a regular file. Anything else (a FIFO, a device, a folder) raises
        OSError at once instead of blocking."""
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise OSError("not a regular file: %s" % path)
            with os.fdopen(fd, "rb") as f:
                fd = None
                return f.read(65536).decode("utf-8", "replace")
        finally:
            if fd is not None:
                os.close(fd)

    def exists(self, path):
        return os.path.exists(path)

    def glob(self, pattern):
        return sorted(_glob.glob(pattern))


def _short(text):
    text = "".join(ch if ch.isprintable() else " " for ch in str(text))
    text = " ".join(text.split())
    return text if len(text) <= _DETAIL_MAX else text[:_DETAIL_MAX - 1] + "…"


def _check(cid, title, state, detail, how=""):
    return {"id": cid, "title": title, "state": state, "detail": _short(detail), "how": how}


def _try(system, cmd):
    """The command's output, or None when it is missing, fails to start or takes too long."""
    try:
        return system.run(cmd)
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def _read(system, path):
    try:
        return system.read(path)
    except (OSError, UnicodeDecodeError):
        return None


# ---- SimpleAdmin's own settings --------------------------------------------------------------

def _own_checks(settings, reach):
    out = []
    if settings.https:
        out.append(_check("https", "HTTPS", "ok", "Traffic to SimpleAdmin is encrypted."))
    else:
        out.append(_check("https", "HTTPS", "attention",
                          "HTTPS is off: the password and everything on these pages cross the "
                          "network unencrypted.",
                          "Set HTTPS = True in the settings at the top of the SimpleAdmin file "
                          "and start it again."))
    if settings.password:
        out.append(_check("password", "Password", "ok", "Signing in needs a password."))
    else:
        out.append(_check("password", "Password", "attention",
                          "The password is empty: anyone who can open this page can sign in.",
                          "Set PASSWORD in the settings at the top of the SimpleAdmin file and "
                          "start it again."))
    internet = (reach or {}).get("internet")
    if internet == "blocked":
        out.append(_check("network", "Who can connect", "ok",
                          "Only devices on private networks can reach SimpleAdmin."))
    elif internet == "exposed":
        out.append(_check("network", "Who can connect", "attention",
                          "SimpleAdmin can be reached from the internet: this computer has a "
                          "public address and ALLOWED_NETWORKS admits it.",
                          'Set ALLOWED_NETWORKS = ["private"] in the settings and start it '
                          "again."))
    else:
        out.append(_check("network", "Who can connect", "attention",
                          "ALLOWED_NETWORKS admits public addresses, so a port forward on your "
                          "router would make SimpleAdmin reachable from the internet.",
                          'Set ALLOWED_NETWORKS = ["private"] unless you need this.'))
    return out


# ---- macOS -----------------------------------------------------------------------------------

_MAC_FIREWALL = ["/usr/libexec/ApplicationFirewall/socketfilterfw", "--getglobalstate"]
_MAC_UPDATES = ["/usr/bin/defaults", "read", "/Library/Preferences/com.apple.SoftwareUpdate"]


def _mac_checks(system):
    out = []
    on = parse_socketfilterfw(_try(system, _MAC_FIREWALL) or "")
    how = "System Settings → Network → Firewall."
    if on is None:
        out.append(_check("firewall", "Firewall", "unknown", "The firewall's state couldn't be "
                          "read.", how))
    elif on:
        out.append(_check("firewall", "Firewall", "ok", "The macOS firewall is on."))
    else:
        out.append(_check("firewall", "Firewall", "attention", "The macOS firewall is off.", how))

    fv = parse_fdesetup(_try(system, ["/usr/bin/fdesetup", "status"]) or "")
    how = "System Settings → Privacy & Security → FileVault."
    if fv == "on":
        out.append(_check("disk_encryption", "FileVault", "ok", "The startup disk is encrypted."))
    elif fv == "pending":
        out.append(_check("disk_encryption", "FileVault", "attention",
                          "FileVault turns on at the next restart.", "Restart this Mac."))
    elif fv == "off":
        out.append(_check("disk_encryption", "FileVault", "attention",
                          "The startup disk isn't encrypted: anyone with the Mac can read it.",
                          how))
    else:
        out.append(_check("disk_encryption", "FileVault", "unknown",
                          "FileVault's state couldn't be read.", how))

    gk = parse_spctl(_try(system, ["/usr/sbin/spctl", "--status"]) or "")
    how = "System Settings → Privacy & Security → Security."
    if gk is None:
        out.append(_check("gatekeeper", "Gatekeeper", "unknown",
                          "Gatekeeper's state couldn't be read.", how))
    elif gk:
        out.append(_check("gatekeeper", "Gatekeeper", "ok",
                          "Apps are checked before they open."))
    else:
        out.append(_check("gatekeeper", "Gatekeeper", "attention",
                          "Gatekeeper is off: apps open without being checked.",
                          "In Terminal: sudo spctl --global-enable"))

    sip = parse_csrutil(_try(system, ["/usr/bin/csrutil", "status"]) or "")
    how = "Start up in macOS Recovery and run: csrutil enable"
    if sip == "on":
        out.append(_check("sip", "System Integrity Protection", "ok",
                          "System files are protected from changes."))
    elif sip in ("off", "custom"):
        out.append(_check("sip", "System Integrity Protection", "attention",
                          "System Integrity Protection is off." if sip == "off" else
                          "System Integrity Protection is partly off.", how))
    else:
        out.append(_check("sip", "System Integrity Protection", "unknown",
                          "Its state couldn't be read.", how))

    # Missing keys mean macOS's defaults, which download updates and install security responses.
    # A missing domain prints nothing; a tool that fails to run or hangs gives None.
    text = _try(system, _MAC_UPDATES)
    how = "System Settings → General → Software Update → Automatic updates (ⓘ)."
    if text is None:
        out.append(_check("auto_updates", "Automatic updates", "unknown",
                          "The update settings couldn't be read.", how))
        return out
    prefs = parse_defaults_ints(text)
    checking = prefs.get("AutomaticCheckEnabled", 1) != 0
    download = checking and prefs.get("AutomaticDownload", 1) != 0
    critical = prefs.get("CriticalUpdateInstall", 1) != 0
    if not checking:
        out.append(_check("auto_updates", "Automatic updates", "attention",
                          "This Mac doesn't check for updates.", how))
    elif download and critical:
        out.append(_check("auto_updates", "Automatic updates", "ok",
                          "Updates download automatically and security responses install "
                          "themselves."))
    else:
        missing = [name for name, on in (("downloading updates", download),
                                         ("installing security responses", critical)) if not on]
        out.append(_check("auto_updates", "Automatic updates", "attention",
                          "Turned off: " + " and ".join(missing) + ".", how))
    return out


# ---- Linux -----------------------------------------------------------------------------------

def _linux_firewall(system):
    title = "Firewall"
    firewalld = None  # True running, False installed but stopped, None not installed
    if system.exists("/usr/bin/firewall-cmd"):
        active = (_try(system, ["/usr/bin/systemctl", "is-active", "firewalld.service"]) or "")
        # Only a clear answer counts; no systemd, a timeout or "activating" can't tell.
        firewalld = {"active": True, "inactive": False, "failed": False}.get(active.strip())
        if firewalld:
            return _check("firewall", title, "ok", "firewalld is running.")
    ufw = None  # True active, False inactive, None not installed or unreadable
    ufw_installed = system.exists("/usr/sbin/ufw")
    if ufw_installed:
        ufw = parse_ufw(_try(system, ["/usr/sbin/ufw", "status"]) or "")
        if ufw:
            return _check("firewall", title, "ok", "ufw is active.")
    if ufw_installed and ufw is None:
        prefix = "firewalld isn't running, and " if firewalld is False else ""
        return _check("firewall", title, "unknown", prefix + "ufw's state can only be read as "
                      "root.", "Run SimpleAdmin as root to check.")
    if firewalld is False:
        return _check("firewall", title, "attention", "firewalld is installed but not running.",
                      "sudo systemctl enable --now firewalld")
    if ufw is False:
        return _check("firewall", title, "attention", "ufw is installed but inactive.",
                      "sudo ufw enable (allow SSH first if you use it: sudo ufw allow ssh)")
    if system.exists("/usr/bin/firewall-cmd"):
        return _check("firewall", title, "unknown", "firewalld is installed, but whether it "
                      "runs couldn't be read.", "sudo firewall-cmd --state")
    return _check("firewall", title, "unknown",
                  "No firewall tool found (firewalld or ufw); nftables rules can only be read "
                  "as root.")


def _linux_disk(system):
    title = "Disk encryption"
    # -v (--nofsroot) leaves out a btrfs subvolume's "[/root]"; strip it anyway for old findmnt.
    source = (_try(system, ["/usr/bin/findmnt", "-nvo", "SOURCE", "/"]) or "").strip()
    source = source.split("[", 1)[0]
    if not source.startswith("/dev/"):
        return _check("disk_encryption", title, "unknown",
                      "The system disk couldn't be identified.")
    types = (_try(system, ["/usr/bin/lsblk", "-nso", "TYPE", source]) or "").split()
    if not types:
        return _check("disk_encryption", title, "unknown",
                      "The system disk's layers couldn't be read.")
    if "crypt" in types:
        return _check("disk_encryption", title, "ok", "The system disk is encrypted (LUKS).")
    return _check("disk_encryption", title, "attention",
                  "No encrypted (LUKS) layer under the system disk: anyone with the disk can "
                  "read it.", "Encryption is chosen when the system is installed.")


# apt reads only names of these characters with no extension or ".conf" (not .dpkg-old, ~, ...).
_APT_PART = re.compile(r"[A-Za-z0-9_-]+(\.conf)?")


def _apt_unattended(system):
    """APT::Periodic::Unattended-Upgrade as apt reads it: every apt.conf.d file in name order,
    the last value winning."""
    paths = [path for path in system.glob("/etc/apt/apt.conf.d/*")
             if _APT_PART.fullmatch(os.path.basename(path))]
    text = "\n".join(_read(system, path) or "" for path in paths)
    return parse_apt_periodic(text)


def _dnf_applies(system):
    """True if dnf-automatic is set to install updates, not only download them."""
    for path in ("/etc/dnf/automatic.conf", "/etc/dnf/dnf5-plugins/automatic.conf"):
        text = _read(system, path) or ""
        if re.search(r"^\s*apply_updates\s*=\s*(yes|true|1|on)\s*$", text, re.M | re.I):
            return True
    return False


def _linux_updates(system):
    title = "Automatic updates"
    is_apt = system.exists("/usr/bin/apt-get") or system.exists("/etc/apt/sources.list") or \
        bool(system.glob("/etc/apt/apt.conf.d/*"))
    if is_apt:
        if _apt_unattended(system) and system.exists("/usr/bin/unattended-upgrade"):
            return _check("auto_updates", title, "ok",
                          "Security updates install automatically (unattended-upgrades).")
        return _check("auto_updates", title, "attention",
                      "Security updates don't install automatically.",
                      "sudo apt install unattended-upgrades && "
                      "sudo dpkg-reconfigure -plow unattended-upgrades")
    if system.exists("/etc/dnf/dnf.conf"):
        how = ("sudo dnf install dnf-automatic && "
               "sudo systemctl enable --now dnf-automatic-install.timer")

        def enabled(timer):
            state = _try(system, ["/usr/bin/systemctl", "is-enabled", timer]) or ""
            return state.strip() == "enabled"
        if enabled("dnf-automatic-install.timer"):
            return _check("auto_updates", title, "ok",
                          "Updates install automatically (dnf-automatic-install.timer).")
        for timer in ("dnf-automatic.timer", "dnf5-automatic.timer"):
            if enabled(timer):
                if _dnf_applies(system):
                    return _check("auto_updates", title, "ok",
                                  "Updates install automatically (%s)." % timer)
                return _check("auto_updates", title, "attention",
                              "Updates are downloaded automatically but not installed "
                              "(apply_updates is off).", how)
        return _check("auto_updates", title, "attention",
                      "Updates aren't installed automatically.", how)
    return _check("auto_updates", title, "unknown",
                  "This system's update tool isn't one SimpleAdmin knows (apt or dnf).")


def _linux_ssh(system):
    path = "/etc/ssh/sshd_config"
    if not system.exists(path):
        return None
    conf, complete = sshd_settings(path, system.read, system.glob)
    # Passwords also work through keyboard-interactive sign-in when PAM is on.
    kbd = conf.get("kbdinteractiveauthentication", conf.get("challengeresponseauthentication",
                                                            "yes"))
    plain = conf.get("passwordauthentication", "yes") != "no"
    keyboard = conf.get("usepam", "no") == "yes" and kbd != "no"
    passwords = plain or keyboard
    root = conf.get("permitrootlogin", "prohibit-password") == "yes"
    title = "SSH sign-in"
    how = ("In /etc/ssh/sshd_config set PasswordAuthentication no, KbdInteractiveAuthentication no "
           "and PermitRootLogin no, after adding your SSH key, then restart sshd.")
    if not complete:
        return _check("ssh", title, "unknown",
                      "Some SSH settings can only be read as root.",
                      "Run SimpleAdmin as root to check.")
    if root and passwords:
        return _check("ssh", title, "attention",
                      "SSH accepts passwords, also for root.", how)
    if root:
        return _check("ssh", title, "attention", "SSH lets root sign in.", how)
    if plain:
        return _check("ssh", title, "attention",
                      "SSH accepts passwords, which can be guessed; keys are safer.", how)
    if keyboard:
        return _check("ssh", title, "attention",
                      "SSH still accepts passwords through keyboard-interactive sign-in (PAM).",
                      how)
    return _check("ssh", title, "ok", "SSH accepts keys only.")


def _linux_mac(system):
    title = "AppArmor / SELinux"
    apparmor = (_read(system, "/sys/module/apparmor/parameters/enabled") or "").strip()
    if apparmor == "Y":
        return _check("mac", title, "ok", "AppArmor is on.")
    enforce = (_read(system, "/sys/fs/selinux/enforce") or "").strip()
    if enforce == "1":
        return _check("mac", title, "ok", "SELinux is enforcing.")
    if enforce == "0":
        return _check("mac", title, "attention", "SELinux is permissive: it logs but doesn't "
                      "block.", "sudo setenforce 1, and SELINUX=enforcing in /etc/selinux/config")
    return _check("mac", title, "attention",
                  "Neither AppArmor nor SELinux is active, so programs aren't confined.",
                  "Your distribution's documentation says how to turn one on.")


def _linux_checks(system):
    out = [_linux_firewall(system), _linux_disk(system), _linux_updates(system)]
    ssh = _linux_ssh(system)
    if ssh:
        out.append(ssh)
    out.append(_linux_mac(system))
    return out


def security_checks(settings, reach, platform=None, system=None):
    """The Security section's list: SimpleAdmin's own settings, then this computer's protections.
    Each item is {id, title, state: ok|attention|unknown, detail, how}."""
    platform = platform or sys.platform
    system = system or LocalSystem(os.geteuid() == 0)
    out = _own_checks(settings, reach)
    out.extend(_mac_checks(system) if platform == "darwin" else _linux_checks(system))
    return out


class ChecksCache:
    """Runs the checks at most once per ttl_s, and one run at a time."""

    def __init__(self, compute, ttl_s=CHECKS_TTL_S, clock=time.monotonic, wall=time.time):
        self._compute = compute
        self._ttl = ttl_s
        self._clock = clock
        self._wall = wall
        self._lock = threading.Lock()
        self._at = None
        self._body = None

    def get(self):
        with self._lock:
            if self._body is None or self._clock() - self._at >= self._ttl:
                checks = self._compute()
                self._at = self._clock()
                self._body = {"checks": checks, "checked_at": self._wall()}
            return self._body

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

# Files section: everything the file browser and the editor do, confined to FILE_ROOT.
# Paths cross the network relative to the root ("" is the root, "/"-separated); an absolute path
# is never accepted or returned. Through-paths (list, read, download, write into) are resolved
# with symlinks followed and must stay inside the root; an entry acted on itself (rename, delete,
# a new name) has only its parent resolved, so a link is handled as a link, never its target.
import errno
import grp
import os
import pwd
import secrets
import stat
import sys
import threading
import time
import urllib.parse

MAX_NAME_BYTES = 255
MAX_TEXT_BYTES = 1024 * 1024  # the editor's limit
MAX_DELETE_DEPTH = 64  # one open descriptor per level; macOS allows 256 per process
MAX_COUNT_ENTRIES = 100_000  # Properties stops counting a folder here...
COUNT_SECONDS = 3.0  # ...or after this long, and says the count is partial
MAX_COPY_ENTRIES = 100_000  # a bigger copy is refused (copy it in parts, or in the terminal)
COPY_COUNT_SECONDS = 30.0  # counting what a copy holds takes at most this long
_COPYING = threading.Lock()  # one copy at a time, so two can't both pass the free-space check
CHUNK = 64 * 1024
_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_DIRECTORY = getattr(os, "O_DIRECTORY", 0)
_F_GETPATH = 50  # macOS fcntl: the path of an open descriptor


def fd_path(fd):
    """Where an open descriptor really is, or None when this system can't say."""
    try:
        if sys.platform == "darwin":
            import fcntl
            raw = fcntl.fcntl(fd, _F_GETPATH, b"\0" * 1024)
            return os.fsdecode(raw.split(b"\0", 1)[0]) or None
        return os.readlink("/proc/self/fd/%d" % fd)
    except (OSError, ImportError):
        return None


class FilesError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status = status
        self.code = code


def _not_found():
    return FilesError(404, "not_found", "There is no such file or folder.")


def files_os_error(exc):
    """A FilesError for an OSError a file operation raised; never names a path."""
    known = {errno.ENOTEMPTY: (409, "not_empty", "The folder isn't empty."),
             errno.EROFS: (403, "read_only", "That disk is read-only."),
             errno.ENOSPC: (507, "no_space", "There isn't enough free space."),
             errno.EDQUOT: (507, "no_space", "The disk quota is used up."),
             errno.ENAMETOOLONG: (400, "bad_name", "That name or path is too long."),
             errno.EXDEV: (400, "bad_path", "That can't be moved across disks."),
             errno.ELOOP: (409, "changed", "It changed while this was being done."),
             errno.ENOTDIR: (409, "changed", "It changed while this was being done.")}
    if exc.errno in known:
        return FilesError(*known[exc.errno])
    return FilesError(500, "io_error", "The system refused: %s." % os.strerror(exc.errno or 5))


def _denied(doing):
    return FilesError(403, "permission_denied",
                      "SimpleAdmin's account isn't allowed to %s. Start it as administrator "
                      "(Windows) or with sudo (macOS/Linux), or pick another folder." % doing)


def check_name(name):
    """A single file or folder name, or FilesError bad_name."""
    if not isinstance(name, str) or name in ("", ".", "..") or "/" in name or "\x00" in name \
            or len(name.encode("utf-8", "surrogateescape")) > MAX_NAME_BYTES:
        raise FilesError(400, "bad_name", "Use a name without / that isn't empty, . or .., "
                                          "at most 255 bytes long.")
    return name


def _parts(rel):
    if not isinstance(rel, str):
        raise FilesError(400, "bad_path", "The path must be text.")
    if rel == "":
        return []
    parts = rel.split("/")
    if rel.startswith("/") or any(p in ("", ".", "..") or "\x00" in p for p in parts):
        raise FilesError(400, "bad_path", "That path isn't allowed.")
    return parts


def attachment_header(name):
    """Content-Disposition for a download: an ASCII fallback plus the exact UTF-8 name."""
    fallback = "".join(ch if 32 <= ord(ch) < 127 and ch not in '"\\' else "_" for ch in name)
    return "attachment; filename=\"%s\"; filename*=UTF-8''%s" % (
        fallback, urllib.parse.quote(name.encode("utf-8", "surrogateescape"), safe=""))


class FileArea:
    """Every change happens through a descriptor of the folder it touches, opened and then
    checked to be inside the root (fd_path), so swapping a folder for a link between the check
    and the change can't send a write or delete outside the root."""

    def __init__(self, root):
        _raise_fd_limit()
        # The root as the system names it (fd_path), so a FILE_ROOT typed in another case or
        # Unicode form on macOS compares equal to what descriptors report.
        real = os.path.realpath(os.fspath(root))
        try:
            fd = os.open(real, os.O_RDONLY | _O_DIRECTORY)
        except OSError:
            self.root = real
        else:
            try:
                self.root = fd_path(fd) or real
            finally:
                os.close(fd)

    # ---- resolving

    def _within(self, real):
        return real == self.root or real.startswith(self.root.rstrip(os.sep) + os.sep)

    def _outside(self):
        return FilesError(403, "outside_root", "That is outside the folder SimpleAdmin may "
                                               "use (FILE_ROOT).")

    def inside(self, rel):
        """The real path of rel with every link followed; FilesError unless it is inside."""
        real = os.path.realpath(os.path.join(self.root, *_parts(rel)))
        if not self._within(real):
            raise self._outside()
        return real

    def entry(self, rel):
        """(real parent folder, name) for acting on the entry itself, not where it points."""
        parts = _parts(rel)
        if not parts:
            raise FilesError(400, "bad_path", "That can't be done to the top folder.")
        name = check_name(parts[-1])
        return self.inside("/".join(parts[:-1])), name

    def rel(self, real):
        return "" if real == self.root else os.path.relpath(real, self.root).replace(os.sep, "/")

    def _checked(self, fd, real):
        """fd, after making sure the opened object is inside the root (closes it otherwise).
        Where the system can't name the descriptor, nothing is done."""
        where = fd_path(fd)
        if where is None:  # fail closed: without it the check could be raced
            os.close(fd)
            raise FilesError(500, "cannot_verify", "This system can't confirm where a file is "
                                                    "(no /proc), so Files is unavailable.")
        # The kernel's answer is already canonical: resolving it again would walk the live tree.
        # Something removed meanwhile (Linux then adds " (deleted)" to the path) has no links
        # left; a name that merely ends in " (deleted)" is an ordinary name.
        gone = where.endswith(" (deleted)") and os.fstat(fd).st_nlink == 0
        if gone or not self._within(where):
            os.close(fd)
            raise self._outside()
        return fd

    def _open_real(self, real, flags, doing):
        try:
            fd = os.open(real, flags | os.O_NONBLOCK | _O_NOFOLLOW)
        except FileNotFoundError:
            raise _not_found() from None
        except PermissionError:
            raise _denied(doing) from None
        except OSError as exc:
            # real has every link resolved, so a link here appeared after the check.
            if exc.errno == errno.ELOOP or os.path.islink(real):
                raise self._outside() from None
            if exc.errno == errno.ENOTDIR:
                raise FilesError(400, "not_a_folder", "That is a file, not a folder.") from None
            raise
        return self._checked(fd, real)

    def _folder_fd(self, real, doing="open this folder"):
        fd = self._open_real(real, os.O_RDONLY | _O_DIRECTORY, doing)
        if not stat.S_ISDIR(os.fstat(fd).st_mode):
            os.close(fd)
            raise FilesError(400, "not_a_folder", "That is a file, not a folder.")
        return fd

    def _file_fd(self, real, doing):
        """A descriptor of the regular file at real. Anything else (a device, a FIFO) is
        refused before it is opened, because opening some devices already does something."""
        try:
            before = os.lstat(real)
        except FileNotFoundError:
            raise _not_found() from None
        except PermissionError:
            raise _denied(doing) from None
        if stat.S_ISLNK(before.st_mode):
            raise self._outside()  # real has every link resolved: this one appeared since
        if not stat.S_ISREG(before.st_mode):
            raise FilesError(400, "not_a_file", "Only files can be opened.")
        fd = self._open_real(real, os.O_RDONLY, doing)
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or (st.st_dev, st.st_ino) != (before.st_dev,
                                                                       before.st_ino):
            os.close(fd)
            raise FilesError(409, "changed", "The file changed while it was opened.")
        return fd, st

    # ---- reading

    def _kind(self, folder, name, st):
        if stat.S_ISLNK(st.st_mode):
            real = os.path.realpath(os.path.join(folder, name))
            if not self._within(real):
                return "link", st
            try:
                st = os.stat(real)
            except OSError:
                return "link", st
        if stat.S_ISDIR(st.st_mode):
            return "dir", st
        if stat.S_ISREG(st.st_mode):
            return "file", st
        return "other", st

    def listing(self, rel):
        real = self.inside(rel)
        dfd = self._folder_fd(real)
        try:
            folder = os.path.realpath(fd_path(dfd) or real)
            try:
                names = os.listdir(dfd)
            except PermissionError:
                raise _denied("open this folder") from None
            entries = []
            for name in names:
                try:
                    st = os.stat(name, dir_fd=dfd, follow_symlinks=False)
                    kind, st = self._kind(folder, name, st)
                except OSError:
                    continue  # gone since listdir
                entries.append({"name": name, "type": kind,
                                "size": st.st_size if kind == "file" else 0,
                                "mtime": st.st_mtime})
        finally:
            os.close(dfd)
        entries.sort(key=lambda e: (e["type"] != "dir", e["name"].lower(), e["name"]))
        return {"path": self.rel(folder), "entries": entries,
                "fold_case": _folds_case(dfd_path=folder)}

    def open_download(self, rel):
        """(binary file object, size, name) of a regular file inside the root."""
        real = self.inside(rel)
        try:
            fd, st = self._file_fd(real, "read this file")
        except FilesError as exc:
            if exc.code in ("not_a_file", "not_a_folder"):
                raise FilesError(400, "not_a_file", "Only files can be downloaded.") from None
            raise
        parts = _parts(rel)
        return os.fdopen(fd, "rb"), st.st_size, parts[-1] if parts else os.path.basename(real)

    # ---- changing

    def _parent_fd(self, rel_folder, doing):
        return self._folder_fd(self.inside(rel_folder), doing)

    def mkdir(self, rel, name):
        check_name(name)
        dfd = self._parent_fd(rel, "create a folder here")
        try:
            os.mkdir(name, dir_fd=dfd)
        except FileExistsError:
            raise FilesError(409, "exists", "Something with that name is already there.") \
                from None
        except PermissionError:
            raise _denied("create a folder here") from None
        finally:
            os.close(dfd)

    def rename(self, rel, new_name):
        folder, name = self.entry(rel)
        check_name(new_name)
        dfd = self._folder_fd(folder, "rename this")
        try:
            if not _lexists_at(dfd, name):
                raise _not_found()
            if new_name != name and _lexists_at(dfd, new_name) and \
                    not _same_entry(dfd, name, new_name):  # a case-only change on macOS
                raise FilesError(409, "exists", "Something with that name is already there.")
            try:
                os.rename(name, new_name, src_dir_fd=dfd, dst_dir_fd=dfd)
            except PermissionError:
                raise _denied("rename this") from None
        finally:
            os.close(dfd)

    def delete(self, rel):
        folder, name = self.entry(rel)
        dfd = self._folder_fd(folder, "delete this")
        try:
            try:
                _check_depth(dfd, name)  # all of it first, so a refusal deletes nothing
                _remove_at(dfd, name)
            except FileNotFoundError:
                raise _not_found() from None
            except PermissionError:
                raise _denied("delete this") from None
        finally:
            os.close(dfd)

    def _temp_at(self, dfd):
        """(fd, name) of a new private temp file in the folder dfd, never through a link."""
        for _ in range(16):
            name = ".sa-%s.tmp" % secrets.token_hex(8)
            try:
                fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_NOFOLLOW, 0o666,
                             dir_fd=dfd)
                return fd, name
            except FileExistsError:
                continue
            except PermissionError:
                raise _denied("write in this folder") from None
        raise FilesError(500, "internal", "Couldn't create a temporary file.")

    def _place(self, dfd, tmp, target, overwrite):
        """Moves the finished temp file into place: replacing only when asked (a link at target
        is replaced as a link, its target untouched)."""
        if overwrite:
            os.replace(tmp, target, src_dir_fd=dfd, dst_dir_fd=dfd)
            return
        try:
            # fails if target exists, with no window for a race
            os.link(tmp, target, src_dir_fd=dfd, dst_dir_fd=dfd, follow_symlinks=False)
        except FileExistsError:
            raise FilesError(409, "exists", "A file with that name is already there.") from None
        except (OSError, NotImplementedError):
            if _lexists_at(dfd, target):
                raise FilesError(409, "exists", "A file with that name is already there.") \
                    from None
            os.replace(tmp, target, src_dir_fd=dfd, dst_dir_fd=dfd)
            return
        os.unlink(tmp, dir_fd=dfd)

    def _write_into(self, dfd, target, old, write, overwrite):
        """Writes a temp file with write(file), then places it at target. old is the stat of
        the regular file being replaced (or None): its permission bits are kept, never
        setuid, setgid or sticky, and when running as root its owner and group too."""
        fd, tmp = self._temp_at(dfd)
        try:
            with os.fdopen(fd, "wb") as f:
                write(f)
                f.flush()
                if old is not None:
                    if os.geteuid() == 0:  # before fchmod: a chown clears setuid anyway
                        os.fchown(f.fileno(), old.st_uid, old.st_gid)
                    os.fchmod(f.fileno(), stat.S_IMODE(old.st_mode) & 0o777)
                os.fsync(f.fileno())
            self._place(dfd, tmp, target, overwrite)
        except BaseException:
            _unlink_quietly(tmp, dfd)
            raise

    def upload(self, rel, name, length, read, overwrite):
        """Streams length bytes from read(n) into rel/name. read returns b"" when the sender
        stops; a short body is refused and leaves nothing behind."""
        check_name(name)
        dfd = self._parent_fd(rel, "write in this folder")
        try:
            try:
                st = os.stat(name, dir_fd=dfd, follow_symlinks=False)
            except FileNotFoundError:
                st = None
            if st is not None:
                if stat.S_ISDIR(st.st_mode):
                    raise FilesError(409, "is_folder",
                                     "A folder with that name is already there.")
                if not overwrite:
                    raise FilesError(409, "exists", "A file with that name is already there.")
                if stat.S_ISREG(st.st_mode):
                    _writable_or_refuse(dfd, name, "replace this file")
            if os.fstatvfs(dfd).f_bavail * os.fstatvfs(dfd).f_frsize < length:
                raise FilesError(507, "no_space", "There isn't enough free space for this file.")

            def write(f):
                left = length
                while left > 0:
                    chunk = read(min(left, CHUNK))
                    if not chunk:
                        raise FilesError(400, "cut_short", "The upload was cut short.")
                    f.write(chunk)
                    left -= len(chunk)
            old = st if st is not None and stat.S_ISREG(st.st_mode) else None
            self._write_into(dfd, name, old, write, overwrite)
        finally:
            os.close(dfd)

    # ---- new file, move, copy, properties

    def new_file(self, rel, name):
        """An empty file rel/name; never through a link, never over anything."""
        check_name(name)
        dfd = self._parent_fd(rel, "create a file here")
        try:
            try:
                fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_NOFOLLOW, 0o666,
                             dir_fd=dfd)
            except FileExistsError:
                raise _exists() from None
            except PermissionError:
                raise _denied("create a file here") from None
            os.close(fd)
        finally:
            os.close(dfd)

    def _source(self, rel, doing):
        """(folder fd, name, lstat) of the entry rel itself (a link is not followed)."""
        folder, name = self.entry(rel)
        sfd = self._folder_fd(folder, doing)
        try:
            st = os.stat(name, dir_fd=sfd, follow_symlinks=False)
        except FileNotFoundError:
            os.close(sfd)
            raise _not_found() from None
        except BaseException:
            os.close(sfd)
            raise
        return sfd, name, st

    def _into_itself(self, sfd, name, st, dfd):
        """True when the folder name (in sfd) is the folder dfd or holds it. By identity
        (device and inode), walking up from dfd through "..", never by spelling: on a disk
        that ignores case or Unicode form, "Docs" and "docs" are the same folder."""
        if not stat.S_ISDIR(st.st_mode):
            return False
        target = (st.st_dev, st.st_ino)
        top = os.stat(self.root)
        top = (top.st_dev, top.st_ino)
        fd = os.dup(dfd)
        try:
            for _ in range(4096):
                here = os.fstat(fd)
                here = (here.st_dev, here.st_ino)
                if here == target:
                    return True
                if here == top:
                    return False
                up = os.open("..", os.O_RDONLY | _O_DIRECTORY, dir_fd=fd)
                os.close(fd)
                fd = up
            return True  # can't tell: refuse
        finally:
            os.close(fd)

    def move(self, rel, to, name, activity=None):
        """Moves the entry rel into the folder to, as name (default: its own). Never
        replaces; a folder never goes into itself; another disk is refused."""
        sfd, sname, st = self._source(rel, "move this")
        try:
            name = check_name(name or sname)
            dfd = self._parent_fd(to, "move into this folder")
            try:
                same = os.fstat(sfd)[1:3] == os.fstat(dfd)[1:3]  # (ino, dev)
                if same and name == sname:
                    return
                if self._into_itself(sfd, sname, st, dfd):
                    raise _into_itself()
                case_only = same and _lexists_at(dfd, name) and _same_entry(dfd, sname, name)
                if _lexists_at(dfd, name) and not case_only:
                    raise _exists()
                try:
                    if case_only or stat.S_ISDIR(st.st_mode) or not _move_by_link(sfd, sname,
                                                                                    dfd, name):
                        # a folder (or a disk without hard links): a check, then the act
                        os.rename(sname, name, src_dir_fd=sfd, dst_dir_fd=dfd)
                except PermissionError:
                    raise _denied("move this") from None
                except OSError as exc:
                    if exc.errno == errno.EXDEV:
                        raise FilesError(400, "other_disk", "That folder is on another disk, so "
                                         "it can't be moved there. Copy it, then delete the "
                                         "original.") from None
                    raise
            finally:
                os.close(dfd)
        finally:
            os.close(sfd)

    def copy(self, rel, to, name, activity=None):
        """Copies the entry rel (a file, a folder with everything in it, or a link as a link)
        into the folder to, as name. Never replaces. Built under a temporary name and put in
        place at the end, so a failed copy leaves nothing behind."""
        activity = activity or (lambda: None)
        if not _COPYING.acquire(blocking=False):
            raise FilesError(409, "busy", "Another copy is still running. Try again when it "
                                          "has finished.")
        try:
            self._copy(rel, to, name, activity)
        finally:
            _COPYING.release()

    def _copy(self, rel, to, name, activity):
        sfd, sname, st = self._source(rel, "copy this")
        try:
            name = check_name(name or sname)
            kind = stat.S_IFMT(st.st_mode)
            if kind not in (stat.S_IFREG, stat.S_IFDIR, stat.S_IFLNK):
                raise FilesError(400, "not_a_file", "Only files, folders and links can be "
                                                    "copied.")
            dfd = self._parent_fd(to, "copy into this folder")
            try:
                if self._into_itself(sfd, sname, st, dfd):
                    raise _into_itself()
                if _lexists_at(dfd, name):
                    raise _exists()
                if kind == stat.S_IFLNK:
                    try:
                        os.symlink(os.readlink(sname, dir_fd=sfd), name, dir_fd=dfd)
                    except FileExistsError:
                        raise _exists() from None
                    except PermissionError:
                        raise _denied("copy into this folder") from None
                    return
                if kind == stat.S_IFDIR:
                    try:
                        _check_depth(sfd, sname)
                    except PermissionError:
                        raise _denied("read everything in this folder") from None
                    items, need, partial = _tree_count(
                        sfd, sname, time.monotonic() + COPY_COUNT_SECONDS, MAX_COPY_ENTRIES)
                    if partial:
                        raise FilesError(400, "too_many", "This folder holds too much to copy "
                                         "here (over %d items, or unreadable parts). Copy it in "
                                         "parts, or use the terminal." % MAX_COPY_ENTRIES)
                else:
                    need = st.st_size
                vfs = os.fstatvfs(dfd)
                if vfs.f_bavail * vfs.f_frsize < need:
                    raise FilesError(507, "no_space", "There isn't enough free space for the "
                                                      "copy.")
                self._copy_in(sfd, sname, kind, dfd, name, activity)
            finally:
                os.close(dfd)
        finally:
            os.close(sfd)

    def _copy_in(self, sfd, sname, kind, dfd, name, activity):
        tmp = ".sa-%s.tmp" % secrets.token_hex(8)
        try:
            if kind == stat.S_IFREG:
                _copy_file_at(sfd, sname, dfd, tmp)
                activity()
                self._place(dfd, tmp, name, False)
                return
            os.mkdir(tmp, 0o700, dir_fd=dfd)
            modes = []  # (names from tmp, mode): set only once everything is copied
            _copy_tree(sfd, sname, dfd, tmp, activity, 0, modes, ())
            for parts, mode in reversed(modes):  # deepest first
                _chmod_at(dfd, (tmp,) + parts, mode)
            if _lexists_at(dfd, name):  # a check, then the act: rename would replace an
                raise _exists()         # empty folder that appeared in between
            os.rename(tmp, name, src_dir_fd=dfd, dst_dir_fd=dfd)
        except PermissionError:
            _remove_own(dfd, tmp)
            raise _denied("copy into this folder") from None
        except BaseException:
            _remove_own(dfd, tmp)
            raise

    def info(self, rel):
        """Properties of one entry. A link that points outside the root never reveals its
        target. A folder's size and item count stop at MAX_COUNT_ENTRIES or COUNT_SECONDS."""
        if not _parts(rel):
            dfd = self._folder_fd(self.inside(""))
            try:
                st = os.fstat(dfd)
                return self._info_of("", "", "dir", st, None, dfd, None)
            finally:
                os.close(dfd)
        sfd, name, lst = self._source(rel, "read this")
        try:
            where = os.path.join(fd_path(sfd) or "", name)
            kind, st, link_inside = "other", lst, None
            if stat.S_ISLNK(lst.st_mode):
                kind = "link"
                real = os.path.realpath(where)
                if self._within(real):
                    link_inside = self.rel(real)
                    try:
                        # real has every link resolved; lstat, so a link swapped in since
                        # is described as itself, never followed outside
                        st = os.lstat(real)
                    except OSError:
                        st = lst
            elif stat.S_ISDIR(lst.st_mode):
                kind = "dir"
            elif stat.S_ISREG(lst.st_mode):
                kind = "file"
            return self._info_of(name, self.rel(where), kind, st, link_inside, sfd,
                                 name if kind == "dir" else None)
        finally:
            os.close(sfd)

    def _info_of(self, name, path, kind, st, link_inside, dfd, count_name):
        hide = kind == "link" and link_inside is None  # not even the length of the target
        out = {"name": name, "path": path, "type": kind,
               "size": st.st_size if kind != "dir" and not hide else 0,
               "items": None, "partial": False,
               "mtime": st.st_mtime, "ctime": st.st_ctime,
               "created": getattr(st, "st_birthtime", None),
               "mode": stat.filemode(st.st_mode)[1:], "mode_octal": "%04o" % stat.S_IMODE(
                   st.st_mode), "owner": _owner(st.st_uid), "group": _group(st.st_gid),
               "link_inside": link_inside}
        if kind == "dir":
            deadline = time.monotonic() + COUNT_SECONDS
            if count_name is None:  # the top folder: count what dfd itself holds
                items, size, partial = _tree_count_fd(dfd, deadline, None)
            else:
                items, size, partial = _tree_count(dfd, count_name, deadline)
            out.update(items=items, size=size, partial=partial)
        return out

    # ---- text (the editor)

    def read_text(self, rel):
        fd, st = self._file_fd(self.inside(rel), "read this file")
        with os.fdopen(fd, "rb") as f:
            if st.st_size > MAX_TEXT_BYTES:
                raise FilesError(413, "too_large", "Files over 1 MB can't be edited here.")
            data = f.read(MAX_TEXT_BYTES + 1)
        if len(data) > MAX_TEXT_BYTES:
            raise FilesError(413, "too_large", "Files over 1 MB can't be edited here.")
        try:
            if b"\x00" in data:
                raise ValueError
            text = data.decode("utf-8")
        except ValueError:
            raise FilesError(415, "not_text", "This isn't a UTF-8 text file, so it can't be "
                                              "edited here.") from None
        return {"text": text, "mtime_ns": str(st.st_mtime_ns), "size": st.st_size}

    def write_text(self, rel, text, expect):
        """Saves text at rel. expect {mtime_ns, size} must match the file on disk (else 409
        changed); None saves anyway (a new file, or "Overwrite"). Keeps the file's mode.
        mtime_ns travels as a string of digits: as a JSON number it would lose its last digits
        in a browser (above 2**53)."""
        if not isinstance(text, str):
            raise FilesError(400, "bad_request", "Send the text as a string.")
        data = text.encode("utf-8", "surrogatepass")
        if len(data) > MAX_TEXT_BYTES:
            raise FilesError(413, "too_large", "Files over 1 MB can't be saved here.")
        folder, name = self.entry(rel)
        if os.path.islink(os.path.join(folder, name)):
            real = self.inside(rel)  # an inside link: write its target, keep the link
            folder, name = os.path.dirname(real), os.path.basename(real)
        dfd = self._folder_fd(folder, "write in this folder")
        try:
            try:
                st = os.stat(name, dir_fd=dfd, follow_symlinks=False)
            except FileNotFoundError:
                st = None
            if st is not None and not stat.S_ISREG(st.st_mode):
                raise FilesError(400, "not_a_file", "Only files can be saved.")
            if st is not None:
                _writable_or_refuse(dfd, name, "change this file")
            if expect is not None:
                if not isinstance(expect, dict) or st is None or \
                        str(expect.get("mtime_ns")) != str(st.st_mtime_ns) or \
                        expect.get("size") != st.st_size:
                    raise FilesError(409, "changed",
                                     "The file changed on disk since it was opened.")
            self._write_into(dfd, name, st, lambda f: f.write(data), True)
            after = os.stat(name, dir_fd=dfd, follow_symlinks=False)
        finally:
            os.close(dfd)
        return {"mtime_ns": str(after.st_mtime_ns), "size": after.st_size}


def _same_entry(dfd, a, b):
    sa_, sb = (os.stat(n, dir_fd=dfd, follow_symlinks=False) for n in (a, b))
    return (sa_.st_dev, sa_.st_ino) == (sb.st_dev, sb.st_ino)


def _writable_or_refuse(dfd, name, doing):
    """The rename that replaces a file needs only the folder writable; honour the file's own
    write protection too (root may write anything, as it could with any editor)."""
    if os.geteuid() != 0 and not os.access(name, os.W_OK, dir_fd=dfd, follow_symlinks=False):
        raise _denied(doing)


def _lexists_at(dfd, name):
    try:
        os.stat(name, dir_fd=dfd, follow_symlinks=False)
        return True
    except FileNotFoundError:
        return False


def _folds_case(dfd_path):
    """Whether the disk holding dfd_path treats names that differ only in case as one (macOS
    APFS and HFS+ by default): the same folder under its name with the case swapped."""
    parent, last = os.path.split(dfd_path)
    other = last.swapcase()
    if not last or other == last:
        return _folds_case(parent) if parent and parent != dfd_path else False
    try:
        a, b = os.stat(dfd_path), os.stat(os.path.join(parent, other))
    except OSError:
        return False
    return (a.st_dev, a.st_ino) == (b.st_dev, b.st_ino)


def _check_depth(dfd, name, depth=0):
    """FilesError too_deep if the folder name in dfd nests deeper than MAX_DELETE_DEPTH."""
    st = os.stat(name, dir_fd=dfd, follow_symlinks=False)
    if not stat.S_ISDIR(st.st_mode):
        return
    if depth >= MAX_DELETE_DEPTH:
        raise FilesError(400, "too_deep", "This folder is nested too deeply to delete here "
                                          "(more than %d levels); nothing was deleted."
                         % MAX_DELETE_DEPTH)
    cfd = os.open(name, os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW, dir_fd=dfd)
    try:
        with os.scandir(cfd) as found:  # the entry type mostly comes from the listing itself
            folders = [e.name for e in found if e.is_dir(follow_symlinks=False)]
        for child in folders:
            _check_depth(cfd, child, depth + 1)
    finally:
        os.close(cfd)


def _remove_at(dfd, name, depth=0):
    """Deletes name in the folder dfd: a link or file is unlinked (a link's target stays); a
    folder is emptied through its own descriptor, opened without following links."""
    st = os.stat(name, dir_fd=dfd, follow_symlinks=False)
    if not stat.S_ISDIR(st.st_mode):
        os.unlink(name, dir_fd=dfd)
        return
    if depth >= MAX_DELETE_DEPTH:
        raise FilesError(400, "too_deep", "This folder is nested too deeply to delete here.")
    cfd = os.open(name, os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW, dir_fd=dfd)
    try:
        if not stat.S_ISDIR(os.fstat(cfd).st_mode):
            raise FilesError(409, "changed", "It changed while being deleted.")
        for child in os.listdir(cfd):
            _remove_at(cfd, child, depth + 1)
    finally:
        os.close(cfd)
    os.rmdir(name, dir_fd=dfd)


def _exists():
    return FilesError(409, "exists", "Something with that name is already there.")


def _into_itself():
    return FilesError(400, "into_itself", "A folder can't go inside itself.")


def _owner(uid):
    try:
        return pwd.getpwuid(uid).pw_name
    except KeyError:
        return str(uid)


def _group(gid):
    try:
        return grp.getgrgid(gid).gr_name
    except KeyError:
        return str(gid)


def _copy_file_at(sfd, sname, dfd, dname):
    """Copies the regular file sname (in sfd) to a new dname (in dfd): never through a link,
    never over anything. Keeps the permission bits (not setuid, setgid, sticky) and the
    modified time."""
    src = os.open(sname, os.O_RDONLY | os.O_NONBLOCK | _O_NOFOLLOW, dir_fd=sfd)
    try:
        st = os.fstat(src)
        if not stat.S_ISREG(st.st_mode):
            raise FilesError(409, "changed", "It changed while being copied.")
        dst = os.open(dname, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_NOFOLLOW, 0o600,
                      dir_fd=dfd)
        try:
            while True:
                chunk = os.read(src, CHUNK)
                if not chunk:
                    break
                view = memoryview(chunk)
                while view:
                    view = view[os.write(dst, view):]
            os.fchmod(dst, stat.S_IMODE(st.st_mode) & 0o777)
            os.utime(dst, ns=(st.st_atime_ns, st.st_mtime_ns))
        finally:
            os.close(dst)
    finally:
        os.close(src)


def _copy_tree(sfd, sname, dfd, dname, activity, depth, modes, parts):
    """Copies what the folder sname (in sfd) holds into the new, empty folder dname (in dfd),
    through descriptors opened without following links. Links are copied as links; devices,
    FIFOs and sockets are skipped. Folders stay 0700 while copying (so a failure can always be
    cleaned up); their own permission bits go into modes as (parts, mode), set by the caller
    once everything is copied."""
    if depth >= MAX_DELETE_DEPTH:
        raise FilesError(400, "too_deep", "This folder is nested too deeply to copy here.")
    cfd = os.open(sname, os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW, dir_fd=sfd)
    try:
        tfd = os.open(dname, os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW, dir_fd=dfd)
        try:
            mode = os.fstat(cfd).st_mode
            for child in os.listdir(cfd):
                st = os.stat(child, dir_fd=cfd, follow_symlinks=False)
                if stat.S_ISLNK(st.st_mode):
                    os.symlink(os.readlink(child, dir_fd=cfd), child, dir_fd=tfd)
                elif stat.S_ISDIR(st.st_mode):
                    os.mkdir(child, 0o700, dir_fd=tfd)
                    _copy_tree(cfd, child, tfd, child, activity, depth + 1, modes,
                               parts + (child,))
                elif stat.S_ISREG(st.st_mode):
                    _copy_file_at(cfd, child, tfd, child)
                    activity()
            modes.append((parts, stat.S_IMODE(mode) & 0o777))
        finally:
            os.close(tfd)
    finally:
        os.close(cfd)


def _tree_count(dfd, name, deadline, limit=None):
    """(entries, bytes of regular files, partial) under the folder name in dfd, links not
    followed. Stops at limit entries (default MAX_COUNT_ENTRIES) or the deadline with partial
    True."""
    try:
        cfd = os.open(name, os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW, dir_fd=dfd)
    except PermissionError:
        return 0, 0, True  # can't look inside: say so rather than fail
    try:
        return _tree_count_fd(cfd, deadline, limit)
    finally:
        os.close(cfd)


def _tree_count_fd(cfd, deadline, limit=None, depth=0, seen=None):
    limit = MAX_COUNT_ENTRIES if limit is None else limit
    seen = seen if seen is not None else [0, 0]
    partial = False
    try:
        names = os.listdir(cfd)
    except PermissionError:
        return seen[0], seen[1], True
    for child in names:
        if (deadline is not None and (seen[0] >= limit
                                      or time.monotonic() > deadline)):
            return seen[0], seen[1], True
        try:
            st = os.stat(child, dir_fd=cfd, follow_symlinks=False)
        except OSError:
            continue
        seen[0] += 1
        if stat.S_ISREG(st.st_mode):
            seen[1] += st.st_size
        elif stat.S_ISDIR(st.st_mode) and depth < MAX_DELETE_DEPTH:
            try:
                sub = os.open(child, os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW, dir_fd=cfd)
            except OSError:
                partial = True
                continue
            try:
                partial = _tree_count_fd(sub, deadline, limit, depth + 1, seen)[2] or partial
            finally:
                os.close(sub)
            if partial and deadline is not None and (seen[0] >= limit
                                                     or time.monotonic() > deadline):
                return seen[0], seen[1], True
    return seen[0], seen[1], partial


FD_LIMIT_WANTED = 4096


def _raise_fd_limit():
    """A deep copy holds two descriptors per level and runs beside other requests; macOS
    starts processes with a soft limit of 256. Raise it toward FD_LIMIT_WANTED (never above the
    hard limit). Where it can't be raised, Files still works, with less headroom."""
    try:
        import resource
        soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
        want = FD_LIMIT_WANTED if hard == resource.RLIM_INFINITY else min(hard, FD_LIMIT_WANTED)
        if soft != resource.RLIM_INFINITY and soft < want:
            resource.setrlimit(resource.RLIMIT_NOFILE, (want, hard))
    except (ImportError, ValueError, OSError):
        pass


def _move_by_link(sfd, sname, dfd, name):
    """Moves a non-folder by a hard link (which fails if name exists, with no window for a
    race), then removing the old name. False where the disk can't make hard links."""
    try:
        os.link(sname, name, src_dir_fd=sfd, dst_dir_fd=dfd, follow_symlinks=False)
    except FileExistsError:
        raise _exists() from None
    except OSError as exc:
        if exc.errno in (errno.EXDEV, errno.EACCES):
            raise
        return False  # EPERM, ENOTSUP, EMLINK...: fall back to rename
    except NotImplementedError:
        return False
    os.unlink(sname, dir_fd=sfd)
    return True


def _chmod_at(dfd, parts, mode):
    """Sets the mode of the folder dfd/parts..., opened step by step without following
    links."""
    fd = os.dup(dfd)
    try:
        for part in parts:
            nxt = os.open(part, os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = nxt
        os.fchmod(fd, mode)
    finally:
        os.close(fd)


def _remove_own(dfd, name, depth=0):
    """Removes a tree SimpleAdmin itself was building (a copy's temporary folder): folders are
    made writable first, so a copied read-only folder can't keep its files. Never follows a
    link. Quiet: it is cleanup after another error."""
    try:
        st = os.stat(name, dir_fd=dfd, follow_symlinks=False)
        if not stat.S_ISDIR(st.st_mode):
            os.unlink(name, dir_fd=dfd)
            return
        cfd = os.open(name, os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW, dir_fd=dfd)
        try:
            os.fchmod(cfd, 0o700)
            if depth < 4 * MAX_DELETE_DEPTH:
                for child in os.listdir(cfd):
                    _remove_own(cfd, child, depth + 1)
        finally:
            os.close(cfd)
        os.rmdir(name, dir_fd=dfd)
    except OSError:
        pass


def _unlink_quietly(name, dfd=None):
    try:
        os.unlink(name, dir_fd=dfd)
    except OSError:
        pass

# HTTPS server: routes from docs/api.md, the stats WebSocket, idle timeout and start/stop.
import binascii
import errno
import ipaddress
import json
import math
import os
import re
import signal
import socket
import ssl
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
       "font-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'self'; "
       "frame-ancestors 'none'; object-src 'none'; require-trusted-types-for 'script'")
SECURITY_HEADERS = (
    ("Content-Security-Policy", CSP),
    ("X-Content-Type-Options", "nosniff"),
    ("Referrer-Policy", "no-referrer"),
)
COOKIE_NAME = "sa_session"
HEADER_TIMEOUT_S = 10.0
# Absolute limit for the TLS handshake plus the request line and headers (slowloris).
HEADER_DEADLINE_S = 15.0
# Absolute limit for reading a JSON request body once the headers are in.
BODY_DEADLINE_S = 15.0
MAX_CONNECTIONS = 64
MAX_JSON_BODY = 64 * 1024
# The editor's save: 1 MiB of text, each byte at most 6 once JSON-escaped (\u0001), plus room.
MAX_TEXT_JSON_BODY = 6 * MAX_TEXT_BYTES + 64 * 1024
TEXT_BODY_DEADLINE_S = 60.0
UPLOAD_STALL_S = 30.0  # an upload that sends nothing for this long is cut off
_FAILED = object()     # a files call that has already answered with an error
WS_PUSH_INTERVAL_S = 2.0
WS_POLL_S = 0.25
WS_SEND_TIMEOUT_S = 2.0
JSON_TYPE = "application/json; charset=utf-8"
FEATURE_OFF_TEXT = "This feature is turned off in the settings (FEATURES)."
BAD_HOST_TEXT = ("This address isn't allowed. Open one of the addresses SimpleAdmin printed "
                 "when it started.")

# Paths that belong to one FEATURES switch; the rest are always on.
FEATURE_PATHS = {"/api/stats": "dashboard", "/ws/stats": "dashboard",
                 "/api/security": "security"}

_USERS_ACTION_RE = re.compile(
    r"^/api/users/([a-z_][a-z0-9_-]{0,31})/(groups|password|lock|delete)$")
USERS_NOT_ELEVATED_TEXT = "Run SimpleAdmin as administrator / root to manage users."
USERS_NEEDS_HTTPS_TEXT = "Passwords can only be sent over HTTPS."
USERS_NOT_SUPPORTED_TEXT = "Managing users is not supported on this system."

_print_lock = threading.Lock()


def say(line):
    """One console line; safe from any thread."""
    with _print_lock:
        print(line, flush=True)


def _printable(text, limit=200):
    """Request data made safe for one console line (no control characters)."""
    return "".join(ch if ch.isprintable() else "?" for ch in str(text)[:limit])


def users_action(path):
    """(name, action) for /api/users/<name>/<action>, or None for any other path."""
    m = _USERS_ACTION_RE.fullmatch(path)
    return (m.group(1), m.group(2)) if m else None


def feature_for(path):
    """The FEATURES key that switches this path off, or None if it is always on."""
    if path == "/api/users" or path.startswith("/api/users/"):
        return "users"
    if path == "/api/files/text":
        return "editor"
    if path == "/api/files" or path.startswith("/api/files/"):
        return "files"
    return FEATURE_PATHS.get(path)


def features_for(path):
    """Every FEATURES key that must be on for this path: the editor lives inside Files."""
    feature = feature_for(path)
    if feature is None:
        return ()
    return ("files", "editor") if feature == "editor" else (feature,)


def needs_https(https, client):
    """True if a password must not be sent: plain HTTP from anywhere but this machine."""
    if https:
        return False
    try:
        return not normalize_ip(client).is_loopback
    except ValueError:
        return True


def make_accounts(platform=None, state_dir=None):
    """The account service for this OS, or None where there is no backend yet.
    `state_dir` is where the Linux backend keeps the expiry an account had before a lock."""
    platform = sys.platform if platform is None else platform
    if platform == "darwin":
        return Accounts(MacBackend(), platform="darwin")
    if platform.startswith("linux"):
        return Accounts(LinuxBackend(state_dir=state_dir), platform="linux")
    return None


def _body_str(body, key, default=None):
    value = body.get(key, default)
    if not isinstance(value, str):
        raise AccountError(400, "bad_request", "%s must be text." % key)
    try:
        value.encode("utf-8")  # a lone surrogate cannot be written to any system tool
    except UnicodeEncodeError:
        raise AccountError(400, "bad_request", "%s has characters that can't be used." % key) \
            from None
    return value


def _body_list(body, key):
    value = body.get(key, [])
    if not isinstance(value, list):
        raise AccountError(400, "bad_request", "%s must be a list." % key)
    for item in value:
        _body_str({key: item}, key)
    return value


def _body_bool(body, key, default=None):
    value = body.get(key, default)
    if not isinstance(value, bool):
        raise AccountError(400, "bad_request", "%s must be true or false." % key)
    return value


def apply_users_change(accounts, name, action, body, log=say, client=""):
    """Check the body's types, make one change and log one console line (never a password).

    `action` is "create" or one of the /api/users/<name>/ actions. Raises AccountError.
    Returns a warning for a change that worked only in part (a lock whose open sessions
    could not be ended, an unlock whose earlier end date had passed), otherwise None.
    """
    warning = None
    if not isinstance(body, dict):
        raise AccountError(400, "bad_request", "Send a JSON object.")
    if action == "create":
        name = _body_str(body, "name")
        full_name = _body_str(body, "full_name", "")
        password = _body_str(body, "password")
        groups = _body_list(body, "groups")
        accounts.create(name, full_name, password, groups)
        what = "created"
    elif action == "groups":
        add, remove = _body_list(body, "add"), _body_list(body, "remove")
        accounts.change_groups(name, add, remove)
        what = "groups changed"
    elif action == "password":
        accounts.reset_password(name, _body_str(body, "password"))
        what = "password reset"
    elif action == "lock":
        locked = _body_bool(body, "locked")
        end_sessions = _body_bool(body, "end_sessions", False)
        result = accounts.set_locked(name, locked, end_sessions) or {}
        what = "locked" if locked else "unlocked"
        if locked and end_sessions and result.get("sessions_ended") is False:
            warning = "%s is locked, but their open sessions couldn't be ended." % name
        elif not locked and isinstance(result.get("warning"), str):
            warning = result["warning"]
    else:
        accounts.delete(name, _body_bool(body, "keep_home", True))
        what = "deleted"
    log("User %s %s (from %s)" % (name, what, client))
    return warning


class IdleTracker:
    """Time since the last authenticated HTTP request. A timeout of 0 never expires."""

    def __init__(self, timeout_s, now=time.monotonic):
        self._timeout = float(timeout_s)
        self._now = now
        self._lock = threading.Lock()
        self._last = now()

    def touch(self):
        with self._lock:
            self._last = self._now()

    def remaining(self):
        if not self._timeout:
            return None
        with self._lock:
            return max(0.0, self._timeout - (self._now() - self._last))

    def expired(self):
        left = self.remaining()
        return left is not None and left <= 0


_HOST_NAME_RE = re.compile(r"[a-z0-9._-]+")
_PORT_RE = re.compile(r":[0-9]{1,5}")


def split_host(value):
    """Parse a Host header value into (host, port or None), normalised; None if malformed.

    Names are lower-cased with one trailing dot dropped; IPv6 addresses come back as
    "[compressed]" without a zone.
    """
    if not isinstance(value, str) or not value or value != value.strip():
        return None
    if value.startswith("["):
        end = value.find("]")
        if end < 0:
            return None
        try:
            addr = ipaddress.ip_address(value[1:end].split("%", 1)[0])
        except ValueError:
            return None
        if addr.version != 6:
            return None
        host, rest = "[%s]" % addr.compressed, value[end + 1:]
    else:
        if value.count(":") > 1:
            return None
        host, sep, port = value.partition(":")
        rest = sep + port
        host = host.lower()
        if host.endswith("."):
            host = host[:-1]
        if not _HOST_NAME_RE.fullmatch(host):
            return None
        try:
            host = str(ipaddress.IPv4Address(host))
        except ValueError:
            pass  # a name
    if not rest:
        return host, None
    if not _PORT_RE.fullmatch(rest) or int(rest[1:]) > 65535:
        return None
    return host, int(rest[1:])


def allowed_hosts(names, ips):
    """The Host names this server answers to (ruling R14), normalised like split_host."""
    out = set()
    for name in names:
        parsed = split_host(str(name))
        if parsed and parsed[1] is None:
            out.add(parsed[0])
    for ip in ips:
        try:
            addr = ipaddress.ip_address(str(ip).split("%", 1)[0])
        except ValueError:
            continue
        out.add("[%s]" % addr.compressed if addr.version == 6 else str(addr))
    return frozenset(out)


def _is_ip_literal(host):
    if host.startswith("["):
        return True
    try:
        ipaddress.IPv4Address(host)
    except ValueError:
        return False
    return True


def _with_port(parsed, scheme):
    host, port = parsed
    return host, (443 if scheme == "https" else 80) if port is None else port


def host_ok(value, allowed, port, scheme):
    """Ruling R16: an IP literal with our port is fine (it cannot be rebound); a name must be
    one of ours. The port must be PORT (or left out when PORT is the scheme's default)."""
    parsed = split_host(value)
    if parsed is None:
        return False
    host, given = _with_port(parsed, scheme)
    if given != port:
        return False
    return _is_ip_literal(host) or host in allowed


def origin_ok(origin, host_header, allowed, port, scheme):
    """Origin must be <scheme>://<this request's Host>, and that Host must be allowed, so a page
    on another address cannot pass an IP-literal Origin."""
    prefix = scheme + "://"
    if not isinstance(origin, str) or not origin.startswith(prefix):
        return False
    if not host_ok(host_header, allowed, port, scheme):
        return False
    parsed = split_host(origin[len(prefix):])
    return parsed is not None and (_with_port(parsed, scheme)
                                   == _with_port(split_host(host_header), scheme))


class RefusalLog:
    """At most one "Refused connection" line per address per WINDOW seconds.

    The next line for that address says how many refusals were not printed.
    """

    WINDOW = 60.0
    MAX_IPS = 1024

    def __init__(self, now=time.monotonic):
        self._now = now
        self._lock = threading.Lock()
        self._seen = {}  # ip -> [time of the last printed line, refusals since]

    def note(self, ip):
        with self._lock:
            now = self._now()
            entry = self._seen.get(ip)
            if entry and now - entry[0] < self.WINDOW:
                entry[1] += 1
                return None
            more = entry[1] if entry else 0
            if entry is None and len(self._seen) >= self.MAX_IPS:
                for key in [k for k, e in self._seen.items() if now - e[0] >= self.WINDOW]:
                    del self._seen[key]
                while len(self._seen) >= self.MAX_IPS:
                    del self._seen[min(self._seen, key=lambda k: self._seen[k][0])]
            self._seen[ip] = [now, 0]
        line = "Refused connection from %s (not in ALLOWED_NETWORKS)" % ip
        return line + (" (%d more)" % more if more else "")


class Watchdog:
    """Absolute deadlines for sockets: an expired one is shut down, which unblocks its reader.

    It keeps the descriptor number, which stays the same when a socket is wrapped in TLS.
    Callers must disarm() before closing a socket, so a reused number is never touched.
    """

    def __init__(self, interval=0.5, now=time.monotonic):
        self._interval = interval
        self._now = now
        self._lock = threading.Lock()
        self._items = {}  # key -> (deadline, fd)
        self._stopped = threading.Event()
        threading.Thread(target=self._run, daemon=True).start()

    def arm(self, key, sock, seconds):
        """Start a deadline for key unless one is already running."""
        with self._lock:
            if key not in self._items:
                self._items[key] = (self._now() + seconds, sock.fileno())

    def disarm(self, key):
        with self._lock:
            self._items.pop(key, None)

    def stop(self):
        self._stopped.set()

    def _run(self):
        while not self._stopped.wait(self._interval):
            with self._lock:
                now = self._now()
                for key in [k for k, (deadline, _) in self._items.items() if deadline <= now]:
                    _, fd = self._items.pop(key)
                    try:
                        dup = socket.fromfd(fd, socket.AF_INET, socket.SOCK_STREAM)
                    except OSError:
                        continue
                    try:
                        dup.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass
                    finally:
                        dup.close()


class _BadRequest(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status = status
        self.code = code


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = HEADER_TIMEOUT_S

    # ---- plumbing

    def version_string(self):
        return "SimpleAdmin"

    def log_message(self, format, *args):  # noqa: A002  (the base class's name)
        pass  # no access log; errors are reported by _dispatch

    def _path(self):
        return getattr(self, "path", "").split("?", 1)[0]

    def _unread_body(self):
        """True if the request declared a body that has not been read: left on a kept-alive
        connection, it would be parsed as the next request."""
        if getattr(self, "_body_read", False):
            return False
        headers = getattr(self, "headers", None)
        if headers is None:
            return False
        return bool(headers.get("Transfer-Encoding")) or \
            (headers.get("Content-Length") or "0").strip() != "0"

    def _respond(self, status, body=b"", ctype=None, headers=()):
        if self._unread_body():
            self.close_connection = True
        self.send_response(status)
        for name, value in SECURITY_HEADERS:
            self.send_header(name, value)
        if self._path().startswith("/api/"):
            self.send_header("Cache-Control", "no-store")
        if ctype:
            self.send_header("Content-Type", ctype)
        for name, value in headers:
            self.send_header(name, value)
        if status not in (101, 204):
            self.send_header("Content-Length", str(len(body)))
        if self.close_connection and status != 101:
            self.send_header("Connection", "close")
        self.end_headers()
        if body and self.command != "HEAD":
            self.wfile.write(body)
        self._responded = True

    def _json(self, status, obj, headers=()):
        self._respond(status, json.dumps(obj).encode("utf-8"), JSON_TYPE, headers)

    def _error(self, status, code, message, headers=()):
        self._json(status, {"error": code, "message": message}, headers)

    def send_error(self, code, message=None, explain=None):
        """Replaces the stock HTML error page: nothing from the request is echoed."""
        self.close_connection = True
        phrase = self.responses.get(code, ("Error",))[0]
        if self._path().startswith("/api/"):
            self._error(code, phrase.lower().replace(" ", "_"), phrase)
        else:
            body = ("%d %s\n" % (code, phrase)).encode("utf-8")
            self._respond(code, body, "text/plain; charset=utf-8")

    def _dispatch(self, method):
        self._responded = False
        self._body_read = False
        try:
            self._route(method)
        except _BadRequest as exc:
            self.close_connection = True
            self._error(exc.status, exc.code, str(exc))
        except (OSError, ssl.SSLError):
            self.close_connection = True  # the client went away; nothing to report
        except Exception as exc:
            self.close_connection = True
            say("Warning: internal error on %s %s: %s: %s" % (
                method, _printable(self._path()), type(exc).__name__, _printable(exc)))
            if not self._responded:
                try:
                    self._error(500, "internal", "Something went wrong on the server.")
                except OSError:
                    pass

    def handle_one_request(self):
        # The deadline covers reading the request line and headers; parse_request ends it.
        self.server.watchdog.arm(self.server.conn_key(), self.connection, HEADER_DEADLINE_S)
        super().handle_one_request()

    def parse_request(self):
        ok = super().parse_request()
        self.server.watchdog.disarm(self.server.conn_key())
        if not ok:
            return False
        server = self.server
        api = self._path().startswith("/api/")
        if len(self.headers.get_all("Host") or ()) > 1:
            self.close_connection = True
            if api:
                self._error(400, "bad_request", "The request has more than one Host header.")
            else:
                self._respond(400, b"400 Bad Request\n", "text/plain; charset=utf-8")
            return False
        if not host_ok(self.headers.get("Host"), server.allowed_hosts, server.settings.port,
                       server.scheme):
            self.close_connection = True
            if api:
                self._error(403, "bad_host", BAD_HOST_TEXT)
            else:
                self._respond(403, (BAD_HOST_TEXT + "\n").encode("utf-8"),
                              "text/plain; charset=utf-8")
            return False
        return True

    def do_GET(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")

    # ---- request helpers

    def _origin_ok(self):
        server = self.server
        return origin_ok(self.headers.get("Origin"), self.headers.get("Host"),
                         server.allowed_hosts, server.settings.port, server.scheme)

    def _post_checks_ok(self):
        return self._origin_ok() and self.headers.get("X-SimpleAdmin") == "1"

    def _client_ip(self):
        return self.server.client_ip_override or self.client_address[0]

    def _token(self):
        for header in self.headers.get_all("Cookie") or ():
            for part in header.split(";"):
                name, sep, value = part.strip().partition("=")
                if sep and name == COOKIE_NAME and value:
                    return value
        return None

    def _session(self):
        """The valid session token, or None. Looking it up is not activity: _route counts a
        request only once it has passed every check (docs/api.md, "Activity rule")."""
        token = self._token()
        if token and self.server.sessions.valid(token):
            return token
        return None

    def _read_json(self, limit=MAX_JSON_BODY, deadline=BODY_DEADLINE_S):
        if self.headers.get("Transfer-Encoding"):
            raise _BadRequest(400, "bad_request", "Chunked request bodies are not supported.")
        try:
            length = int(self.headers.get("Content-Length") or "0")
        except ValueError:
            raise _BadRequest(400, "bad_request", "Invalid Content-Length.") from None
        if length < 0:
            raise _BadRequest(400, "bad_request", "Invalid Content-Length.")
        if length > limit:
            raise _BadRequest(413, "too_large", "The request body is too large.")
        key = self.server.conn_key()
        self.server.watchdog.arm(key, self.connection, deadline)
        try:
            raw = self.rfile.read(length) if length else b""
        finally:
            self.server.watchdog.disarm(key)
        self._body_read = True
        if len(raw) != length:
            raise _BadRequest(400, "bad_request", "The request body was cut short.")
        if not raw:
            return {}
        try:
            return json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            raise _BadRequest(400, "bad_request", "The request body is not valid JSON.") from None

    def _cookie(self, token, max_age=None):
        parts = ["%s=%s" % (COOKIE_NAME, token), "HttpOnly", "SameSite=Strict", "Path=/"]
        if max_age is not None:
            parts.append("Max-Age=%d" % max_age)
        if self.server.scheme == "https":
            parts.append("Secure")
        return ("Set-Cookie", "; ".join(parts))

    def _stats(self):
        body = self.server.sample_stats()
        left = self.server.idle.remaining()
        body["idle_remaining_s"] = None if left is None else round(left, 1)
        return body

    # ---- routes

    def _route(self, method):
        path = self._path()
        if method == "GET" and not path.startswith("/api/") and path != "/ws/stats":
            asset = ASSETS.get(path)
            if asset is None:
                self._respond(404, b"404 Not Found\n", "text/plain; charset=utf-8")
            else:
                self._respond(200, asset[1], asset[0])
            return
        routes = {
            ("GET", "/api/session"): self._api_session,
            ("POST", "/api/login"): self._api_login,
            ("POST", "/api/logout"): self._api_logout,
            ("GET", "/api/system"): self._api_system,
            ("GET", "/api/stats"): self._api_stats,
            ("GET", "/api/security"): self._api_security,
            ("GET", "/api/files"): self._api_files_list,
            ("GET", "/api/files/download"): self._api_files_download,
            ("GET", "/api/files/text"): self._api_files_text,
            ("POST", "/api/files/text"): self._api_files_save,
            ("POST", "/api/files/upload"): self._api_files_upload,
            ("POST", "/api/files/mkdir"): self._api_files_mkdir,
            ("POST", "/api/files/rename"): self._api_files_rename,
            ("POST", "/api/files/delete"): self._api_files_delete,
            ("POST", "/api/files/new"): self._api_files_new,
            ("POST", "/api/files/move"): self._api_files_move,
            ("POST", "/api/files/copy"): self._api_files_copy,
            ("GET", "/api/files/info"): self._api_files_info,
            ("POST", "/api/keepalive"): self._api_keepalive,
            ("POST", "/api/stop"): self._api_stop,
            ("GET", "/ws/stats"): self._ws_stats,
        }
        action = users_action(path)
        if path == "/api/users":
            routes[("GET", path)] = self._api_users
            routes[("POST", path)] = self._api_users_create
        elif action is not None:
            routes[("POST", path)] = self._api_users_action
        handler = routes.get((method, path))
        if handler is None:
            if any(p == path for _, p in routes):
                self._error(405, "method_not_allowed", "This method is not allowed here.")
            elif path.startswith("/api/"):
                self._error(404, "not_found", "There is no such API endpoint.")
            else:
                self._respond(404, b"404 Not Found\n", "text/plain; charset=utf-8")
            return
        if path in ("/api/session", "/api/login", "/ws/stats"):
            handler()
            return
        token = self._session()
        if token is None:
            self._error(401, "not_logged_in", "Log in first.")
            return
        if method == "POST" and not self._post_checks_ok():
            self._error(403, "bad_origin", "The request did not come from this page.")
            return
        if not self._feature_on(path):
            return
        if feature_for(path) == "users" and not self._users_gate(method, path):
            return
        self.server.idle.touch()  # only requests that pass every check count as activity
        handler(token)

    def _users_gate(self, method, path):
        """The checks every users route passes before its body is read; False once answered."""
        accounts = self.server.get_accounts()
        if accounts is None:
            self._error(501, "not_supported", USERS_NOT_SUPPORTED_TEXT)
            return False
        if method != "POST":
            return True
        if not self.server.is_elevated():
            self._error(403, "not_elevated", USERS_NOT_ELEVATED_TEXT)
            return False
        carries_password = path == "/api/users" or path.endswith("/password")
        if carries_password and needs_https(self.server.scheme == "https",
                                            self._client_ip()):
            self._error(403, "needs_https", USERS_NEEDS_HTTPS_TEXT)
            return False
        return True

    def _feature_on(self, path):
        """False, after answering 403 feature_off, if FEATURES turns this path's feature off."""
        features = self.server.settings.features
        if all(features.get(f, True) for f in features_for(path)):
            return True
        self._error(403, "feature_off", FEATURE_OFF_TEXT)
        return False

    def _api_session(self):
        self._json(200, {"authenticated": self._session() is not None,
                         "version": __version__})

    def _api_login(self):
        if not self._post_checks_ok():
            self._error(403, "bad_origin", "The request did not come from this page.")
            return
        body = self._read_json()
        password = body.get("password") if isinstance(body, dict) else None
        if not isinstance(password, str):
            raise _BadRequest(400, "bad_request", "Send the password as {\"password\": ...}.")
        ip = self.client_address[0]
        wait = self.server.limiter.attempt(ip)
        if wait > 0:
            retry = max(1, int(math.ceil(wait)))
            self._json(429, {"error": "too_many_attempts", "retry_after": retry,
                             "message": "Too many attempts. Try again in %d seconds." % retry},
                       headers=[("Retry-After", str(retry))])
            return
        if not passwords_match(password, self.server.settings.password):
            self._error(401, "wrong_password", "Wrong password.")
            return
        self.server.limiter.succeeded(ip)
        self.server.idle.touch()
        token = self.server.sessions.create()
        self._json(200, {"ok": True}, headers=[self._cookie(token)])

    def _api_logout(self, token):
        self.server.sessions.drop(token)
        self._respond(204, headers=[self._cookie("", max_age=0)])

    def _api_system(self, token):
        body = system_info(self.server.settings, ips=self.server.ips,
                           hostname=self.server.hostname, listener=self.server.listener,
                           addresses=self.server.addresses)
        timeout = self.server.settings.idle_timeout_s
        body["version"] = __version__
        body["idle_timeout_s"] = int(timeout) if float(timeout).is_integer() else timeout
        self._json(200, body)

    def _api_stats(self, token):
        self._json(200, self._stats())

    def _api_security(self, token):
        self._json(200, self.server.security.get())

    # ---- files (52-files.py does the work; these turn requests into calls)

    def _query(self):
        """The query string as {name: value}; a repeated name is refused."""
        raw = getattr(self, "path", "").partition("?")[2]
        try:
            pairs = urllib.parse.parse_qsl(raw, keep_blank_values=True, strict_parsing=bool(raw),
                                           errors="strict")
        except (ValueError, UnicodeDecodeError):
            raise _BadRequest(400, "bad_request", "The query string is malformed.") from None
        out = {}
        for name, value in pairs:
            if name in out:
                raise _BadRequest(400, "bad_request", "%s is given twice." % _printable(name))
            out[name] = value
        return out

    def _files_call(self, fn, *args):
        try:
            return fn(*args)
        except FilesError as exc:
            self._error(exc.status, exc.code, str(exc))
            return _FAILED
        except OSError as exc:
            if self._responded:
                raise
            err = files_os_error(exc)
            self._error(err.status, err.code, str(err))
            return _FAILED

    def _body_fields(self, *names, **read):
        body = self._read_json(**read)
        if not isinstance(body, dict) or not all(isinstance(body.get(n), str) for n in names):
            raise _BadRequest(400, "bad_request", "Send %s as text." % ", ".join(names))
        return body

    def _api_files_list(self, token):
        result = self._files_call(self.server.files.listing, self._query().get("path", ""))
        if result is not _FAILED:
            self._json(200, result)

    def _api_files_download(self, token):
        opened = self._files_call(self.server.files.open_download,
                                  self._query().get("path", ""))
        if opened is _FAILED:
            return
        f, size, name = opened
        with f:
            self.send_response(200)
            for header, value in SECURITY_HEADERS:
                self.send_header(header, value)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Disposition", attachment_header(name))
            self.send_header("Content-Length", str(size))
            self.end_headers()
            self._responded = True
            left = size
            key = self.server.conn_key()
            watchdog = self.server.watchdog
            while left > 0:
                chunk = f.read(min(left, CHUNK))
                if not chunk:  # the file shrank while sending: the length can't be kept
                    self.close_connection = True
                    break
                # A reader that takes UPLOAD_STALL_S over one chunk is cut off; progress counts
                # as activity (see the upload).
                self.server.idle.touch()
                watchdog.disarm(key)
                watchdog.arm(key, self.connection, UPLOAD_STALL_S)
                try:
                    self.wfile.write(chunk)
                finally:
                    watchdog.disarm(key)
                left -= len(chunk)

    def _api_files_text(self, token):
        result = self._files_call(self.server.files.read_text, self._query().get("path", ""))
        if result is not _FAILED:
            self._json(200, result)

    def _api_files_save(self, token):
        body = self._body_fields("path", "text", limit=MAX_TEXT_JSON_BODY,
                                 deadline=TEXT_BODY_DEADLINE_S)
        result = self._files_call(self.server.files.write_text, body["path"], body["text"],
                                  body.get("expect"))
        if result is not _FAILED:
            self._json(200, result)

    def _api_files_mkdir(self, token):
        body = self._body_fields("path", "name")
        if self._files_call(self.server.files.mkdir, body["path"], body["name"]) is not _FAILED:
            self._respond(201)

    def _api_files_rename(self, token):
        body = self._body_fields("path", "name")
        if self._files_call(self.server.files.rename, body["path"], body["name"]) is not _FAILED:
            self._respond(204)

    def _api_files_delete(self, token):
        body = self._body_fields("path")
        if self._files_call(self.server.files.delete, body["path"]) is not _FAILED:
            self._respond(204)

    def _api_files_new(self, token):
        body = self._body_fields("path", "name")
        if self._files_call(self.server.files.new_file, body["path"], body["name"]) \
                is not _FAILED:
            self._respond(201)

    def _move_or_copy_fields(self):
        body = self._body_fields("from", "to")
        if body.get("name") is not None and not isinstance(body.get("name"), str):
            raise _BadRequest(400, "bad_request", "Send name as text, or leave it out.")
        return body["from"], body["to"], body.get("name") or None

    def _api_files_move(self, token):
        src, to, name = self._move_or_copy_fields()
        if self._files_call(self.server.files.move, src, to, name) is not _FAILED:
            self._respond(204)

    def _api_files_copy(self, token):
        src, to, name = self._move_or_copy_fields()
        # each file copied counts as activity, so a long copy isn't cut off by the idle timeout
        if self._files_call(self.server.files.copy, src, to, name,
                            self.server.idle.touch) is not _FAILED:
            self._respond(201)

    def _api_files_info(self, token):
        result = self._files_call(self.server.files.info, self._query().get("path", ""))
        if result is not _FAILED:
            self._json(200, result)

    def _api_files_upload(self, token):
        query = self._query()
        if self.headers.get("Transfer-Encoding"):
            raise _BadRequest(400, "bad_request", "Chunked uploads are not supported.")
        try:
            length = int(self.headers.get("Content-Length") or "")
        except ValueError:
            raise _BadRequest(411, "length_required", "Send a Content-Length.") from None
        if length < 0:
            raise _BadRequest(400, "bad_request", "Invalid Content-Length.")
        key = self.server.conn_key()
        watchdog = self.server.watchdog

        def read(n):
            # A stall of UPLOAD_STALL_S cuts the connection; steady progress never does, and
            # counts as activity, so a long upload isn't stopped by the idle timeout.
            self.server.idle.touch()
            watchdog.disarm(key)
            watchdog.arm(key, self.connection, UPLOAD_STALL_S)
            try:
                return self.rfile.read(n)
            finally:
                watchdog.disarm(key)
        try:
            done = self._files_call(self.server.files.upload, query.get("path", ""),
                                    query.get("name", ""), length, read,
                                    query.get("overwrite") == "1")
        except (OSError, ValueError):
            self.close_connection = True
            raise
        if done is _FAILED:
            self.close_connection = True  # the body may be partly unread
            return
        self._body_read = True
        self._respond(201)

    def _api_users(self, token):
        accounts = self.server.get_accounts()
        try:
            body = accounts.snapshot()
        except AccountError as exc:
            self._error(exc.status, exc.code, exc.message)
            return
        self._json(200, {"elevated": self.server.is_elevated(),
                         "filevault": accounts.filevault_on(), **body})

    def _users_change(self, name, action):
        body = self._read_json()
        try:
            user, warning = self.server.change_user(name, action, body,
                                                    _printable(self._client_ip()))
        except AccountError as exc:
            self._error(exc.status, exc.code, exc.message)
            return
        if warning:
            self._json(200, {"warning": warning})
        elif action == "create":
            self._json(201, {"user": user})
        elif action == "groups":
            self._json(200, {"user": user})
        else:
            self._respond(204)

    def _api_users_create(self, token):
        self._users_change(None, "create")

    def _api_users_action(self, token):
        name, action = users_action(self._path())
        self._users_change(name, action)

    def _api_keepalive(self, token):
        self._respond(204)

    def _api_stop(self, token):
        self.close_connection = True
        self._respond(202)
        self.server.request_stop()

    # ---- WebSocket

    def _ws_stats(self):
        token = self._session()
        if token is None:
            self._error(401, "not_logged_in", "Log in first.")
            return
        if not self._origin_ok():
            self._error(403, "bad_origin", "The request did not come from this page.")
            return
        if not self._feature_on(self._path()):
            return
        key = self.headers.get("Sec-WebSocket-Key", "")
        upgrade = self.headers.get("Upgrade", "").lower() == "websocket"
        connection = "upgrade" in self.headers.get("Connection", "").lower()
        try:
            key_ok = len(binascii.a2b_base64(key.encode("ascii"))) == 16
        except (binascii.Error, UnicodeEncodeError):
            key_ok = False
        version_ok = self.headers.get("Sec-WebSocket-Version") == "13"
        if not (upgrade and connection and key_ok and version_ok):
            self._error(400, "bad_request", "Expected a WebSocket upgrade.")
            return
        self.close_connection = True
        self._respond(101, headers=[("Upgrade", "websocket"), ("Connection", "Upgrade"),
                                    ("Sec-WebSocket-Accept", ws_accept_key(key))])
        with self.server.ws_tracker:
            self.server.ws_count += 1
        try:
            self._ws_loop(self.connection, token)
        finally:
            with self.server.ws_tracker:
                self.server.ws_count -= 1
                self.server.ws_tracker.notify_all()

    def _ws_send(self, sock, payload, opcode):
        sock.settimeout(WS_SEND_TIMEOUT_S)
        sock.sendall(encode_frame(payload, opcode))

    def _ws_close(self, sock, code):
        try:
            self._ws_send(sock, code.to_bytes(2, "big"), WS_CLOSE)
        except OSError:
            pass

    def _ws_loop(self, sock, token):
        reader = SocketReader(sock)
        next_push = 0.0
        while True:
            if self.server.stopping.is_set():
                self._ws_close(sock, 1001)
                return
            if not self.server.sessions.valid(token):
                self._ws_close(sock, 1008)  # logged out: the socket must not outlive it
                return
            now = time.monotonic()
            if now >= next_push:
                self._ws_send(sock, json.dumps(self._stats()).encode("utf-8"), WS_TEXT)
                next_push = now + WS_PUSH_INTERVAL_S
            sock.settimeout(max(0.01, min(WS_POLL_S, next_push - time.monotonic())))
            try:
                opcode, payload = read_frame(reader)
            except socket.timeout:
                reader.rewind()
                continue
            except WebSocketError as exc:
                self._ws_close(sock, exc.code)
                return
            except (ConnectionError, OSError):
                return
            reader.commit()
            if opcode == WS_CLOSE:
                self._ws_close(sock, 1000)
                return
            if opcode == WS_PING:
                self._ws_send(sock, payload, WS_PONG)
            # Pongs and data frames from the client are ignored in this version.


def _is_unspecified(bind):
    """True for any spelling of an unspecified address ("::", "::0", "0.0.0.0", ...)."""
    try:
        return ipaddress.ip_address(bind.split("%", 1)[0]).is_unspecified
    except ValueError:
        return False


class Server(ThreadingHTTPServer):
    daemon_threads = True
    block_on_close = False
    # socketserver's default backlog of 5 makes macOS reset connections that arrive in a burst
    # (a browser opens several at once); MAX_CONNECTIONS still limits how many are served.
    request_queue_size = 128

    def __init__(self, settings, ssl_context, idle, host_names, host_ips, hostname, ips,
                 accounts_factory=None, euid=os.geteuid):
        """host_names and host_ips are the names given to the certificate; ips and hostname
        are the start-up values reused by /api/system and the console."""
        self.settings = settings
        self._accounts_factory = accounts_factory or \
            (lambda: make_accounts(state_dir=settings.state_dir))
        self._accounts = None
        self._accounts_made = False
        self._accounts_lock = threading.Lock()
        self._users_lock = threading.Lock()
        self.client_ip_override = None  # tests only: pretend requests come from this address
        self._euid = euid
        self.ssl_context = ssl_context
        self.scheme = "https" if ssl_context else "http"
        self.idle = idle
        self.hostname = hostname
        self.ips = list(ips)
        self.addresses = interface_addresses()  # for the reachability indicator only
        self.allowed_hosts = allowed_hosts(host_names, host_ips)
        self.sessions = Sessions()
        self.limiter = LoginLimiter()
        self.refusals = RefusalLog()
        self.watchdog = Watchdog()
        self.stopping = threading.Event()
        self.stop_requested = threading.Event()
        self.ws_tracker = threading.Condition()
        self.ws_count = 0
        self._slots = threading.BoundedSemaphore(MAX_CONNECTIONS)
        self._local = threading.local()
        self._sampler = StatsSampler()
        self._sample_lock = threading.Lock()
        self.security = ChecksCache(self._security_checks)
        self.files = FileArea(settings.file_root)
        self.address_family = socket.AF_INET6 if ":" in settings.bind else socket.AF_INET
        super().__init__((settings.bind, settings.port), Handler)

    def _security_checks(self):
        reach = reachability(self.settings, self.addresses, getattr(self, "listener", None),
                             self.ips)
        return security_checks(self.settings, reach)

    def server_bind(self):
        if self.address_family == socket.AF_INET6 and _is_unspecified(self.settings.bind):
            # every spelling of "::" is dual-stack, whatever the OS default is
            self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        super().server_bind()
        self.listener = listener_of(self.socket)

    def server_close(self):
        self.watchdog.stop()
        super().server_close()

    def sample_stats(self):
        gpu = self._sampler.gpu()  # before the lock: a cold GPU reader can take a few seconds
        with self._sample_lock:
            body = self._sampler.sample_base()
        body["gpu_pct"] = gpu
        return body

    def get_accounts(self):
        """The account service, made once on first use; None where there is no backend."""
        with self._accounts_lock:
            if not self._accounts_made:
                self._accounts = self._accounts_factory()
                self._accounts_made = True
            return self._accounts

    def change_user(self, name, action, body, client):
        """One account change at a time (the safeguards read the current state, so two
        requests must not interleave). Returns (the user's listing entry for create and
        groups, else None; a warning or None). A listing that fails after the change must not
        turn it into an error."""
        with self._users_lock:
            accounts = self.get_accounts()
            warning = apply_users_change(accounts, name, action, body, say, client)
            if action not in ("create", "groups"):
                return None, warning
            wanted = body["name"] if action == "create" else name
            try:
                found = next((u for u in accounts.snapshot()["users"] if u["name"] == wanted),
                             None)
            except Exception:  # noqa: BLE001  (the change is done; report it as done)
                found = None
            return found or {"name": wanted}, warning

    def is_elevated(self):
        return self._euid() == 0

    def request_stop(self):
        self.stop_requested.set()

    def conn_key(self):
        """The watchdog key of the connection served by the current thread."""
        return self._local.key

    def verify_request(self, request, client_address):
        """Runs in the accept loop: network allow-list, then the connection cap."""
        ip = client_address[0]
        if not is_allowed(ip, self.settings.allowed_networks):
            try:
                shown = str(normalize_ip(ip))
            except ValueError:
                shown = _printable(ip)
            line = self.refusals.note(shown)
            if line:
                say(line)
            return False
        return self._slots.acquire(blocking=False)  # full: the connection is closed at once

    def process_request(self, request, client_address):
        try:
            super().process_request(request, client_address)
        except BaseException:
            self._slots.release()  # no thread was started to release it
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._slots.release()

    def finish_request(self, request, client_address):
        """Runs in the connection's own thread: the TLS handshake happens here."""
        key = self._local.key = object()
        request.settimeout(HEADER_TIMEOUT_S)
        self.watchdog.arm(key, request, HEADER_DEADLINE_S)
        conn = request
        try:
            if self.ssl_context is not None:
                conn = self.ssl_context.wrap_socket(request, server_side=True,
                                                    do_handshake_on_connect=False)
                try:
                    conn.do_handshake()
                except (OSError, ssl.SSLError, ValueError):
                    return  # failed or too slow (e.g. the browser refused the certificate)
            self.RequestHandlerClass(conn, client_address, self)
        finally:
            self.watchdog.disarm(key)  # before any close, so the fd number is never reused
            if conn is not request:
                try:
                    conn.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
                conn.close()

    def handle_error(self, request, client_address):
        exc = sys.exc_info()[1]
        if isinstance(exc, (OSError, ssl.SSLError)):
            return
        say("Warning: connection error: %s: %s" % (type(exc).__name__, _printable(exc)))

    def wait_for_websockets(self, timeout):
        deadline = time.monotonic() + timeout
        with self.ws_tracker:
            while self.ws_count > 0:
                left = deadline - time.monotonic()
                if left <= 0:
                    return
                self.ws_tracker.wait(left)


def _tls_context(cert):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    try:
        ctx.load_cert_chain(str(cert.cert_path))
    except (OSError, ssl.SSLError) as exc:
        raise _fail("the certificate could not be loaded (%s)" % exc) from exc
    return ctx


def _listen_addresses(listener, ips):
    """Addresses for the "Listening on" lines, from the bound socket (see Listener)."""
    served = _served(listener, ips)
    if not listener.address.is_unspecified:
        return [str(a) for a in served]
    found = [str(a) for a in served if not (a.version == 6 and a.is_link_local)]
    return found or (["127.0.0.1"] if listener.address.version == 4 else ["::1"])


def _url_host(ip):
    return "[%s]" % ip if ":" in ip else ip


def _server_names(settings, hostname, ips):
    """(names, addresses) for both the certificate and the Host allow-list."""
    names = ["localhost"]
    if hostname:
        names.append(hostname)
        if not hostname.endswith(".local"):
            names.append(hostname.split(".")[0] + ".local")
    addresses = ["127.0.0.1", "::1"] + list(ips)
    if settings.bind and not _is_unspecified(settings.bind):  # "" is the IPv4 wildcard
        addresses.append(settings.bind)
    for host in settings.extra_hosts:  # validated in load_settings: a name or an address
        try:
            ipaddress.ip_address(host)
        except ValueError:
            names.append(host)
        else:
            addresses.append(host)
    return names, addresses


def _extra_urls(settings, scheme):
    """Console URLs for the EXTRA_HOSTS entries."""
    return ["%s://%s:%d" % (scheme, _url_host(host), settings.port)
            for host in settings.extra_hosts]


def _certificate_inputs(settings, hostname):
    """(names, addresses) for the certificate: stable, so without the IPv6 probe address."""
    return _server_names(settings, hostname, local_ips(probe_ipv6=False))


def _bind(settings, ctx, idle, names, addresses, hostname, ips):
    try:
        return Server(settings, ctx, idle, names, addresses, hostname, ips)
    except OSError as exc:
        if exc.errno == errno.EADDRINUSE:
            raise SettingsError("Port %d is already in use. Change PORT in the settings at "
                                "the top of this file." % settings.port) from None
        raise SettingsError("Could not listen on %s port %d (%s)."
                            % (settings.bind, settings.port, exc.strerror or exc)) from None


def _interrupt(*_):
    raise KeyboardInterrupt


def main(argv):
    if "--version" in argv:
        print(__version__)
        return 0
    # Until the server runs, Ctrl+C and SIGTERM abort the start-up cleanly (no traceback).
    previous = {sig: signal.signal(sig, _interrupt) for sig in (signal.SIGINT, signal.SIGTERM)}
    server = None
    try:
        try:
            settings = load_settings(globals())
            if settings.password == "":
                say("Warning: PASSWORD is empty. Anyone on the allowed networks can log in.")
            hostname = socket.gethostname()
            ips = local_ips()
            names, addresses = _server_names(settings, hostname, ips)
            cert_names, cert_addresses = _certificate_inputs(settings, hostname)
            cert = ensure_certificate(settings.state_dir, cert_names, cert_addresses) \
                if settings.https else None
            ctx = _tls_context(cert) if cert else None
            idle = IdleTracker(settings.idle_timeout_s)
            server = _bind(settings, ctx, idle, names, addresses, hostname, ips)
        except (SettingsError, TlsError) as exc:
            say("Error: %s" % exc)
            return 1
        stop = server.stop_requested
        for sig in previous:
            signal.signal(sig, lambda *_: stop.set())
        threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.25},
                         daemon=True).start()
        idle.touch()  # the idle clock starts when the server is listening
        for ip in _listen_addresses(server.listener, ips):
            say("Listening on %s://%s:%d" % (server.scheme, _url_host(ip), settings.port))
        for url in _extra_urls(settings, server.scheme):
            say("Also answers at %s" % url)
        if cert:
            say("Certificate fingerprint (SHA-256): %s" % cert.fingerprint_sha256)
        say("Ctrl+C to stop")
        while not stop.wait(0.25):
            if idle.expired():
                break
        server.stopping.set()
        server.shutdown()
        server.wait_for_websockets(1.0)
        server.sessions.clear()
        server.server_close()
        say("SimpleAdmin stopped.")
        return 0
    except KeyboardInterrupt:  # during start-up
        if server is not None:
            server.server_close()
        say("SimpleAdmin stopped.")
        return 0
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)

# Entry point. main() is in 60-server.py.
if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
