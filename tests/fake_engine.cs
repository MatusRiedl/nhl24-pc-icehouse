// Stands in for nhl24.exe in the tests: the same command line and output lines. A fake PKG is one text line:
// <title id> <base|patch> <version> <files> [slow|bad]
using System; using System.IO; using System.Text; using System.Threading;
class Fake {
    static string Arg(string[] a, string n) { int i = Array.IndexOf(a, n); return i < 0 ? null : a[i + 1]; }
    static void Sfo(string path, string id, string ver) {
        string[] k = { "APP_VER", "TITLE_ID" }, v = { ver, id };
        var keys = new MemoryStream(); var data = new MemoryStream(); var idx = new MemoryStream(); var w = new BinaryWriter(idx);
        for (int i = 0; i < 2; i++) { var b = Encoding.ASCII.GetBytes(v[i] + "\0");
            w.Write((ushort)keys.Length); w.Write((ushort)0x0204); w.Write(b.Length); w.Write(16); w.Write((int)data.Length);
            var kb = Encoding.ASCII.GetBytes(k[i] + "\0"); keys.Write(kb, 0, kb.Length); data.Write(b, 0, b.Length); data.SetLength((i + 1) * 16); data.Position = data.Length; }
        Directory.CreateDirectory(Path.GetDirectoryName(path));
        using (var o = new BinaryWriter(File.Create(path))) { int ks = 20 + 32; o.Write(new byte[] { 0, (byte)'P', (byte)'S', (byte)'F' }); o.Write(0x101); o.Write(ks); o.Write(ks + (int)keys.Length); o.Write(2);
            o.Write(idx.ToArray()); o.Write(keys.ToArray()); o.Write(data.ToArray()); }
    }
    static int Main(string[] a) {
        var pkg = Arg(a, "--extract-pkg");
        if (pkg == null) {
            var here = AppDomain.CurrentDomain.BaseDirectory;
            File.WriteAllText(Path.Combine(here, "ran.txt"), string.Join("\n", a) + "\ncwd=" + Environment.CurrentDirectory + "\ndrain=" + Environment.GetEnvironmentVariable("NHLPORT_READBACK_DRAIN") + "\npriority=" + System.Diagnostics.Process.GetCurrentProcess().PriorityClass + "\ndiag=" + Environment.GetEnvironmentVariable("NHLPORT_DIAG")); Console.WriteLine("log of " + Path.Combine(here, "x"));
            var how = Path.Combine(here, "how.txt"); var p = File.Exists(how) ? File.ReadAllText(how).Split(' ') : new[] { "0", "0" };
            Thread.Sleep(int.Parse(p[0])); return int.Parse(p[1]);
        }
        string[] f; try { f = File.ReadAllText(pkg).Trim().Split(' '); if (f.Length < 4) throw new Exception(); } catch { Console.WriteLine("error: not a PKG"); return 1; }
        var to = Arg(a, "--extract-to") + (f[1] == "patch" ? "-UPDATE" : "");
        Console.WriteLine("pkg: content_id=UP0006-" + f[0] + "_00-NHL24 title_id=" + f[0] + " category=gd kind=" + f[1] + " app_ver=" + f[2] + " version=01.00 flags=\"a b\" size=" + 1000 * int.Parse(f[3]) + " title=\"NHL 24\"");
        Console.WriteLine("target: " + to);
        if (Array.IndexOf(a, "--pkg-info") >= 0) { Console.WriteLine("done"); return 0; }
        int n = int.Parse(f[3]); string mode = f.Length > 4 ? f[4] : "";
        Console.WriteLine("files: " + n + " bytes: " + n * 1000); Directory.CreateDirectory(to);
        for (int i = 0; i < n; i++) {
            if (mode == "bad" && i == n / 2) { Console.WriteLine("error: damaged block"); return 1; }
            File.WriteAllBytes(Path.Combine(to, i == 0 ? "eboot.bin" : "data" + i + ".big"), new byte[1000]);
            Console.WriteLine("progress " + (i + 1) + " " + n + " " + (i + 1) * 1000 + " " + n * 1000 + " data" + i + ".big"); Console.Out.Flush();
            if (mode == "slow") Thread.Sleep(100);
        }
        Sfo(Path.Combine(to, "sce_sys", "param.sfo"), f[0], f[2]); Console.WriteLine("progress " + n + " " + n + " " + n * 1000 + " " + n * 1000 + " -"); Console.WriteLine("done"); return 0;
    }
}
