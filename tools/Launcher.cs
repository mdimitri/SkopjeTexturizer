using System;
using System.Diagnostics;
using System.IO;

class Launcher
{
    static int Main()
    {
        string exe = typeof(Launcher).Assembly.Location;
        string script = Path.ChangeExtension(exe, ".bat");
        var info = new ProcessStartInfo(
            Path.Combine(Environment.SystemDirectory, "cmd.exe"),
            "/d /c " + Path.GetFileName(script));
        info.WorkingDirectory = Path.GetDirectoryName(exe);
        info.UseShellExecute = false;
        // Release the executable so Git can replace it during startup.
        Process.Start(info).Dispose();
        return 0;
    }
}
