namespace NHL27Kit.Companion;

public sealed class CompanionConfig
{
    /// <summary>The launcher's own folder, so ICEHOUSE's launcher on the same PC keeps its settings.</summary>
    public static string Folder { get; set; } = System.IO.Path.GetTempPath();
}
