// What the game's files were before the first roster write, so that undo always ends exactly there.
// ICEHOUSE's undo goes back save by save. All five roster files share one entry in the game's index, so after a few saves those
// steps no longer fit together, and the index kept pointing at data that was gone: the roster could not be read any more.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text.Json;
using HarmonyLib;
using NHL27Kit.Core;
using NHL27Kit.Launcher.Web;

namespace IceHouseEngine;

static class Originals
{
    const BindingFlags Any = BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;
    public const long Small = 16 << 20;

    public sealed class Was
    {
        public long Length { get; set; }
        public string Copy { get; set; }                     // the whole file; null for a large one, which saves only make longer
    }

    public static void Patch(Harmony harmony)
    {
        var apply = typeof(ModStore).GetMethod("Apply", Any) ?? throw new MissingMethodException("ModStore", "Apply");
        harmony.Patch(apply, prefix: new HarmonyMethod(typeof(Originals).GetMethod(nameof(Keep), Any)));
        var reset = typeof(Host).GetMethod("ResetRoster", Any) ?? throw new MissingMethodException("Host", "ResetRoster");
        harmony.Patch(reset, prefix: new HarmonyMethod(typeof(Originals).GetMethod(nameof(BeforeReading), Any)));
    }

    /// <summary>The player asked for the game's own roster. ICEHOUSE's undo reads the roster again when it is done; just before that
    /// the files are made exact, so that it reads the right ones.</summary>
    public static volatile bool Undoing;

    static void BeforeReading(Host __instance)
    {
        if (!Undoing) return;
        Undoing = false;
        string Of(string name) => (string)(typeof(Host).GetProperty(name, Any) ?? throw new MissingMemberException("Host", name)).GetValue(__instance);
        int put = PutBack(new ModStore(Of("Store")), Of("Game"));
        if (put > 0) Console.Error.WriteLine($"put back exactly: {put} files");
    }

    static string Folder(ModStore store) => Path.Combine(store.Dir, "original");
    static string ListOf(ModStore store) => Path.Combine(Folder(store), "files.json");
    static string At(string game, string file) => Path.GetFullPath(Path.Combine(game, file.Replace('/', Path.DirectorySeparatorChar)));

    static Dictionary<string, Was> Read(ModStore store) =>
        File.Exists(ListOf(store)) ? JsonSerializer.Deserialize<Dictionary<string, Was>>(File.ReadAllText(ListOf(store))) : new();

    public static long? LengthOf(ModStore store, string file) => Read(store).FirstOrDefault(k => string.Equals(k.Key, file, StringComparison.OrdinalIgnoreCase)).Value?.Length;

    /// <summary>Before a save writes: a file that no save in the game has touched yet is noted as it is. Undone saves stay in the list.</summary>
    static void Keep(ModStore __instance, ModEntry __0, string __1)
    {
        var known = Read(__instance);
        var others = __instance.Entries.Where(e => e != __0 && __instance.AnyNewBytes(e, __1)).SelectMany(e => e.Patches).Select(p => p.File).ToHashSet(StringComparer.OrdinalIgnoreCase);
        bool more = false;
        foreach (var file in __0.Patches.Where(p => !p.NewFile).GroupBy(p => p.File, StringComparer.OrdinalIgnoreCase))
        {
            string path = At(__1, file.Key);
            if (known.ContainsKey(file.Key) || others.Contains(file.Key) || !File.Exists(path)) continue;
            var was = new Was { Length = new FileInfo(path).Length };
            if (was.Length <= Small)
            {
                Directory.CreateDirectory(Folder(__instance));
                was.Copy = known.Count + Path.GetExtension(path);
                File.Copy(path, Path.Combine(Folder(__instance), was.Copy), true);
            }
            else if (file.Any(p => !p.Append)) continue;      // changed in the middle: ICEHOUSE's own undo has those bytes
            known[file.Key] = was;
            more = true;
        }
        if (!more) return;
        Directory.CreateDirectory(Folder(__instance));
        File.WriteAllText(ListOf(__instance) + ".new", JsonSerializer.Serialize(known));
        File.Move(ListOf(__instance) + ".new", ListOf(__instance), true);
    }

    /// <summary>After ICEHOUSE's undo: whatever is still not as it was. Returns how many files were put right.</summary>
    public static int PutBack(ModStore store, string game)
    {
        var known = Read(store);
        // All or nothing: a file that is shorter than it was belongs to another install of the game
        if (known.Any(k => !File.Exists(At(game, k.Key)) || new FileInfo(At(game, k.Key)).Length < k.Value.Length
            || k.Value.Copy != null && !File.Exists(Path.Combine(Folder(store), k.Value.Copy)))) return 0;
        int put = 0;
        foreach (var (file, was) in known.OrderBy(k => k.Value.Copy == null))       // the index first, then the data nothing points to
        {
            string path = At(game, file);
            var old = was.Copy == null ? null : File.ReadAllBytes(Path.Combine(Folder(store), was.Copy));
            if (old == null ? new FileInfo(path).Length == was.Length : File.ReadAllBytes(path).AsSpan().SequenceEqual(old)) continue;
            FileLinks.Break(path);
            using var f = new FileStream(path, FileMode.Open, FileAccess.Write, FileShare.Read);
            if (old != null) f.Write(old);
            f.SetLength(was.Length);
            f.Flush(true);
            put++;
        }
        return put;
    }
}
