// Corrections to ICEHOUSE's tools, made in memory: its files stay as they are.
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
    /// 6. Moves were written in the order they were made, so swapping two whole teams stopped at 40 players on one of them. The five
    ///    files don't hold the same teams, so each gets its own order: always the move into the team with the most room.
    /// 7. Utah plays in Arizona's place, which NHL 24 calls ARZ and ICEHOUSE did not find: the team was missing from the NHL list
    ///    and an update left it with 17 players.
    /// 8. Players who are not in NHL 24 can't be put in, so an update left teams with ten forwards or one goalie, and empty line
    ///    spots. Such a team calls up the best fitting players of its farm team.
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
        harmony.Patch(apply, prefix: new HarmonyMethod(typeof(Fixes).GetMethod(nameof(RoomFirst), Any)), postfix: new HarmonyMethod(typeof(Fixes).GetMethod(nameof(Signed), Any)));

        var teams = typeof(RosterSync).GetMethod("TeamIndex", Any) ?? throw new MissingMethodException("RosterSync", "TeamIndex");
        harmony.Patch(teams, postfix: new HarmonyMethod(typeof(Fixes).GetMethod(nameof(Utah), Any)));
        var update = typeof(RosterSync).GetMethod("Apply", Any) ?? throw new MissingMethodException("RosterSync", "Apply");
        harmony.Patch(update, postfix: new HarmonyMethod(typeof(Fixes).GetMethod(nameof(CallUp), Any)));
        Originals.Patch(harmony);
        Rollback.Patch(harmony);
        Ratings.Patch(harmony);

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

    static void RoomFirst(T3Db db, ref IReadOnlyList<TradeStep> steps)
    {
        if (steps.Count < 2) return;
        var tables = new[] { "exhibitionrostertable", "customonlinerostertable" }.Select(db.Table).Where(t => t != null)
            .Select(t => RosterHealth.Rows(db, t).GroupBy(r => RosterHealth.Int(db, t, r, "key") / 40).ToDictionary(g => g.Key, g => g.Count())).ToList();
        int On(int team) => tables.Count == 0 ? 0 : tables.Max(t => t.GetValueOrDefault(team));
        static bool Leaves(TradeStep s) => s.Kind != TradeKind.Move && s.Kind != TradeKind.Copy;
        var left = steps.ToList();
        var order = new List<TradeStep>();
        while (left.Count > 0)
        {
            var next = left.MinBy(s => Leaves(s) ? -1 : On(s.To));          // the first of equals, so the order stays the same every time
            foreach (var t in tables)
            {
                if (!Leaves(next)) t[next.To] = t.GetValueOrDefault(next.To) + 1;
                if (next.Kind != TradeKind.Copy) t[next.From] = t.GetValueOrDefault(next.From) - 1;
            }
            order.Add(next);
            left.Remove(next);
        }
        steps = order;
    }

    static IEnumerable<(int Index, int Farm, string Code)> TeamRows(T3Db db, int league)
    {
        var t = db.Table("exhibitionteams");
        if (t == null) yield break;
        var f = t.Fields.ToDictionary(x => x.Name);
        foreach (int r in RosterHealth.Rows(db, t))
            if (RosterHealth.Int(db, t, r, "league") == league)
                yield return (RosterHealth.Int(db, t, r, "index"), f.ContainsKey("ahlaffiliate") ? RosterHealth.Int(db, t, r, "ahlaffiliate") : -1, (string)db.Get(t, r, f["abbrname"]));
    }

    static void Utah(T3Db db, Dictionary<string, int> __result)
    {
        if (__result.ContainsKey("UTA")) return;
        foreach (var t in TeamRows(db, 0))
            if (t.Index < 32 && t.Code is ("ARZ" or "ARI")) { __result["UTA"] = t.Index; return; }
    }

    static void CallUp(T3Db db, ref string __result)
    {
        if (db.Table("exhibitionrostertable") is not { } table) return;
        var who = new Roster(db).Players.Where(p => p.PlayerIndex >= 0).GroupBy(p => p.PlayerIndex).ToDictionary(g => g.Key, g => g.First());
        var men = RosterHealth.Rows(db, table).Select(r => (Pi: RosterHealth.Int(db, table, r, "playerindex"), Team: RosterHealth.Int(db, table, r, "team"), Num: RosterHealth.Int(db, table, r, "jersey")))
            .Where(m => who.ContainsKey(m.Pi)).GroupBy(m => m.Team).ToDictionary(g => g.Key, g => g.ToList());
        var kinds = new (int Need, Func<RosterPlayer, bool> Fits)[] { (12, p => !p.IsGoalie && p.PositionPrimary <= 2), (6, p => !p.IsGoalie && p.PositionPrimary is (3 or 4)), (2, p => p.IsGoalie) };
        var nhl = RosterSync.TeamIndex(db).Values.ToHashSet();
        var steps = new List<TradeStep>();
        foreach (var team in TeamRows(db, 0).Where(t => nhl.Contains(t.Index)))
        {
            if (!men.TryGetValue(team.Index, out var own) || !men.TryGetValue(team.Farm, out var farm)) continue;
            foreach (var (need, fits) in kinds)
                while (own.Count(m => fits(who[m.Pi])) < need && own.Count < 40)
                {
                    var best = farm.Where(m => fits(who[m.Pi])).OrderByDescending(m => who[m.Pi].Overall).ThenBy(m => m.Pi).FirstOrDefault((-1, -1, -1));
                    if (best.Item1 < 0) break;
                    int num = Enumerable.Range(1, 98).Where(n => own.All(m => m.Num != n)).OrderBy(n => Math.Abs(n - best.Item3)).First();
                    steps.Add(new TradeStep(TradeKind.Move, best.Item1, who[best.Item1].Name, team.Farm, team.Index, num));
                    farm.Remove(best);
                    own.Add((best.Item1, team.Index, num));
                }
        }
        if (steps.Count == 0) return;
        Transactions.Apply(db, steps, -1);
        __result = (string.IsNullOrEmpty(__result) ? "" : __result + "; ") + $"{steps.Count} called up to fill a team";
        Console.Error.WriteLine("called up: " + string.Join(", ", steps.Select(s => $"{s.Name} {s.From}>{s.To}")));
    }

    static bool NoTable(T3Table t, ref IEnumerable<int> __result)
    {
        if (t != null) return true;
        __result = Enumerable.Empty<int>();
        return false;
    }
}
