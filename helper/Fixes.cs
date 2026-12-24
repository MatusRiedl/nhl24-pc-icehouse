// Three corrections to ICEHOUSE's tools, made in memory: its files stay as they are.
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
    /// </summary>
    public static void Apply()
    {
        var rows = typeof(Roster).GetMethod("Rows", Any) ?? throw new MissingMethodException("Roster", "Rows");
        var harmony = new Harmony("icehouse-engine");
        harmony.Patch(rows, prefix: new HarmonyMethod(typeof(Fixes).GetMethod(nameof(NoTable), Any)));

        var check = typeof(RosterHealth).GetMethod("Check", Any) ?? throw new MissingMethodException("RosterHealth", "Check");
        harmony.Patch(check, postfix: new HarmonyMethod(typeof(Fixes).GetMethod(nameof(NoFalseAlarm), Any)));

        var more = (Array)(typeof(Host).GetField("More", Any) ?? throw new MissingFieldException("Host", "More")).GetValue(null);
        foreach (var field in more)
        {
            var type = field.GetType();
            if ((string)type.GetProperty("Field").GetValue(field) is "month" or "day") type.GetProperty("Offset").SetValue(field, 1);
        }
    }

    static void NoFalseAlarm(List<HealthIssue> __result) => __result.RemoveAll(i => i.Repair?.StartsWith("align:") == true);

    static bool NoTable(T3Table t, ref IEnumerable<int> __result)
    {
        if (t != null) return true;
        __result = Enumerable.Empty<int>();
        return false;
    }
}
