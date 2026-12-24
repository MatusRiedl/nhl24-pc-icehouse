// Five corrections to ICEHOUSE's tools, made in memory: its files stay as they are.
using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using HarmonyLib;
using NHL27Kit.Core;
using NHL27Kit.Launcher.Web;

namespace IceHouseEngine;

static class Fixes
{
    const BindingFlags Any = BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;

    /// <summary>
    /// 1. NHL 24's draft and threes databases have no team table. Roster read it anyway, so every save stopped at the third
    ///    of five files. A table that is not there now has no rows.
    /// 2. The game counts birth months and days from 0. The card showed them one too low and refused everyone born in January.
    /// 3. The check after a save compares player numbers between the five files. NHL 24 numbers them differently in each, so an
    ///    untouched game already "fails" with thousands of players.
    /// 4. Signing a free agent looked for his row on a team he is not on, so the save stopped. He gets a new row.
    /// 5. A roster update copied teams from the main file to the other four by that same player number, so there it moved the
    ///    wrong players, and stopped when one of their teams was full. A file with its own numbers keeps its own teams.
    /// </summary>
    public static void Apply()
    {
        var rows = typeof(Roster).GetMethod("Rows", Any) ?? throw new MissingMethodException("Roster", "Rows");
        var harmony = new Harmony("icehouse-engine");
        harmony.Patch(rows, prefix: new HarmonyMethod(typeof(Fixes).GetMethod(nameof(NoTable), Any)));

        var check = typeof(RosterHealth).GetMethod("Check", Any) ?? throw new MissingMethodException("RosterHealth", "Check");
        harmony.Patch(check, postfix: new HarmonyMethod(typeof(Fixes).GetMethod(nameof(NoFalseAlarm), Any)));

        var match = typeof(RosterHealth).GetMethod("Match", Any) ?? throw new MissingMethodException("RosterHealth", "Match");
        harmony.Patch(match, prefix: new HarmonyMethod(typeof(Fixes).GetMethod(nameof(SameNumbers), Any)));

        var steps = typeof(Host).GetMethod("MoveSteps", Any) ?? throw new MissingMethodException("Host", "MoveSteps");
        harmony.Patch(steps, postfix: new HarmonyMethod(typeof(Fixes).GetMethod(nameof(NewRow), Any)));
        var apply = typeof(Transactions).GetMethod("Apply", Any) ?? throw new MissingMethodException("Transactions", "Apply");
        harmony.Patch(apply, postfix: new HarmonyMethod(typeof(Fixes).GetMethod(nameof(Signed), Any)));
        Originals.Patch(harmony);

        var more = (Array)(typeof(Host).GetField("More", Any) ?? throw new MissingFieldException("Host", "More")).GetValue(null);
        foreach (var field in more)
        {
            var type = field.GetType();
            if ((string)type.GetProperty("Field").GetValue(field) is "month" or "day") type.GetProperty("Offset").SetValue(field, 1);
        }
    }

    static void NoFalseAlarm(List<HealthIssue> __result) => __result.RemoveAll(i => i.Repair?.StartsWith("align:") == true);

    static Dictionary<int, int> Ids(T3Db db)
    {
        var t = db.Table("exhibitionplayers");
        return t == null ? new() : RosterHealth.Rows(db, t).GroupBy(r => RosterHealth.Int(db, t, r, "index")).ToDictionary(g => g.Key, g => RosterHealth.Int(db, t, g.First(), "playerid"));
    }

    static bool SameNumbers(T3Db db, T3Db main, ref string __result)
    {
        if (ReferenceEquals(db, main)) return true;
        var own = Ids(db);
        if (own.Count == 0) return true;                 // no players of its own: it uses the main file's numbers
        var theirs = Ids(main);
        if (own.Count(p => theirs.TryGetValue(p.Key, out int id) && id == p.Value) > own.Count * 9 / 10) return true;
        __result = null;
        return false;
    }

    static void NewRow(List<TradeStep> __result)
    {
        for (int i = 0; i < __result.Count; i++)
            if (__result[i] is { Kind: TradeKind.Move, From: < 0 } s) __result[i] = s with { Kind = TradeKind.Copy };
    }

    /// <summary>A copy leaves the player's own record alone, so that still said free agent.</summary>
    static void Signed(T3Db db, IReadOnlyList<TradeStep> steps)
    {
        var bio = db.Table("exhibitionplayerbiotable");
        var signed = steps.Where(s => s.Kind == TradeKind.Copy && s.From < 0).ToList();
        if (bio == null || signed.Count == 0) return;
        using (db.Batch())
            foreach (var s in signed)
            {
                int row = Transactions.BioRow(db, s.Player);
                if (row < 0) continue;
                foreach (var f in bio.Fields)
                    if (f.Name is "team" or "proteam") db.Set(bio, row, f, s.To);
                    else if (f.Name == "jersey" && s.Jersey >= 0) db.Set(bio, row, f, s.Jersey);
            }
    }

    static bool NoTable(T3Table t, ref IEnumerable<int> __result)
    {
        if (t != null) return true;
        __result = Enumerable.Empty<int>();
        return false;
    }
}
