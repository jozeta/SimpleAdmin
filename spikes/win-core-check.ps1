# Throwaway feasibility check (milestone 0.2, Task 6). Deleted after Task 8.
# Compiles C# with Add-Type that: creates a ConPTY once, then serves one HTTPS request
# ("GET /" -> "ok") through TcpListener + SslStream with a self-signed certificate.
param([int]$Port = 8443, [int]$TimeoutSeconds = 60)
$ErrorActionPreference = 'Stop'

Add-Type -TypeDefinition @'
using System;
using System.IO;
using System.Net;
using System.Net.Security;
using System.Net.Sockets;
using System.Runtime.InteropServices;
using System.Security.Authentication;
using System.Security.Cryptography.X509Certificates;
using System.Text;

public static class WinCoreCheck {
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool CreatePipe(out IntPtr r, out IntPtr w, IntPtr attrs, int size);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool CloseHandle(IntPtr h);
    [DllImport("kernel32.dll")]
    static extern int CreatePseudoConsole(Coord size, IntPtr input, IntPtr output, uint flags, out IntPtr hpc);
    [DllImport("kernel32.dll")]
    static extern void ClosePseudoConsole(IntPtr hpc);
    [StructLayout(LayoutKind.Sequential)]
    struct Coord { public short X; public short Y; }

    public static string ConPty() {
        IntPtr inR, inW, outR, outW, hpc;
        if (!CreatePipe(out inR, out inW, IntPtr.Zero, 0)) return "CreatePipe failed";
        if (!CreatePipe(out outR, out outW, IntPtr.Zero, 0)) return "CreatePipe failed";
        Coord c = new Coord(); c.X = 80; c.Y = 25;
        int hr = CreatePseudoConsole(c, inR, outW, 0, out hpc);
        if (hr == 0) ClosePseudoConsole(hpc);
        CloseHandle(inR); CloseHandle(inW); CloseHandle(outR); CloseHandle(outW);
        return hr == 0 ? "ConPTY: created and closed (S_OK)" : "ConPTY: failed, HRESULT 0x" + hr.ToString("X8");
    }

    public static string ServeOnce(X509Certificate2 cert, int port, int timeoutMs) {
        TcpListener l = new TcpListener(IPAddress.Loopback, port);
        l.Start();
        try {
            IAsyncResult ar = l.BeginAcceptTcpClient(null, null);
            if (!ar.AsyncWaitHandle.WaitOne(timeoutMs)) return "no connection within the timeout";
            using (TcpClient client = l.EndAcceptTcpClient(ar))
            using (SslStream ssl = new SslStream(client.GetStream(), false)) {
                ssl.AuthenticateAsServer(cert, false, SslProtocols.Tls12, false);
                StreamReader r = new StreamReader(ssl, Encoding.ASCII);
                string first = r.ReadLine();
                string line;
                while (!string.IsNullOrEmpty(line = r.ReadLine())) { }
                byte[] body = Encoding.ASCII.GetBytes("ok");
                byte[] head = Encoding.ASCII.GetBytes("HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: 2\r\nConnection: close\r\n\r\n");
                ssl.Write(head); ssl.Write(body); ssl.Flush();
                return "served: " + first + " (" + ssl.SslProtocol + ")";
            }
        } finally { l.Stop(); }
    }
}
'@

Write-Output ("PowerShell " + $PSVersionTable.PSVersion + " (" + $PSVersionTable.PSEdition + ")")
Write-Output ([WinCoreCheck]::ConPty())
$cert = New-SelfSignedCertificate -CertStoreLocation Cert:\CurrentUser\My -FriendlyName 'SimpleAdmin check' `
    -DnsName localhost -KeyExportPolicy NonExportable -NotAfter (Get-Date).AddDays(1)
try {
    Write-Output "Listening on https://localhost:$Port/ for $TimeoutSeconds s"
    Write-Output ([WinCoreCheck]::ServeOnce($cert, $Port, $TimeoutSeconds * 1000))
} finally {
    Remove-Item -LiteralPath ("Cert:\CurrentUser\My\" + $cert.Thumbprint)
}
