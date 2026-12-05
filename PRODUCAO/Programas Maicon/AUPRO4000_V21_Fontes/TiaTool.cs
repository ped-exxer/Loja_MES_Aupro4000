using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Reflection;
using System.Collections.Generic;
using Siemens.Engineering;
using Siemens.Engineering.HW;
using Siemens.Engineering.HW.Features;
using Siemens.Engineering.SW;
using Siemens.Engineering.SW.Blocks;
using Siemens.Engineering.SW.Tags;
using Siemens.Engineering.SW.Types;
using Siemens.Engineering.SW.ExternalSources;

// TiaTool.exe rename -> attach, backup (mandatory), rename DP stations, compile PLC_1, save if 0 errors.
// TiaTool.exe export -> attach, READ-ONLY export of PLC_1 software + HMI_1 into scratchpad\export.
// Never downloads, never closes TIA/project.
partial class Program
{
    const string ApiDir = @"C:\Program Files\Siemens\Automation\Portal V21\PublicAPI\V21\net48";
    const string ProjFile = "AUPRO4000_V21.ap21";
    const string ScratchDir = @"C:\Users\maicon.pasin\AppData\Local\Temp\claude\s\073828132975\scratchpad";

    static int Main(string[] args)
    {
        AppDomain.CurrentDomain.AssemblyResolve += (s, e) =>
        {
            string name = new AssemblyName(e.Name).Name + ".dll";
            string p = Path.Combine(ApiDir, name);
            return File.Exists(p) ? Assembly.LoadFrom(p) : null;
        };
        string mode = args.Length > 0 ? args[0] : "";
        if (mode == "plan") { if (args.Length < 2) { Console.WriteLine("usage: TiaTool plan <planfile>"); return 9; } PlanFile = args[1]; return Run(mode); }
        if (mode == "rename" || mode == "export" || mode == "g120" || mode == "probe" || mode == "iolprobe" || mode == "iolink" || mode == "vtt10del" || mode == "vtt10add" || mode == "vtt10fix") return Run(mode);
        Console.WriteLine("usage: TiaTool rename|export|g120|probe");
        return 9;
    }

    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
    static int Run(string mode)
    {
        TiaPortal tia = null;
        try
        {
            var target = TiaPortal.GetProcesses().FirstOrDefault(p => p.ProjectPath != null && p.ProjectPath.FullName.EndsWith(ProjFile, StringComparison.OrdinalIgnoreCase));
            if (target == null) { Console.WriteLine("ERROR: TIA process with project not found"); return 2; }
            tia = target.Attach(); TiaRef = tia;
            var proj = tia.Projects.First();
            Console.WriteLine("Attached to " + proj.Path.FullName);
            if (mode == "rename") return Rename(proj);
            if (mode == "g120") return G120(proj);
            if (mode == "plan") return RunPlan(proj, tia);
            if (mode == "probe") return Probe(proj);
            if (mode == "iolprobe") return IolProbe(proj);
            if (mode == "iolink") return IoLink(proj);
            if (mode == "vtt10del") return Vtt10Del(proj);
            if (mode == "vtt10add") return Vtt10Add(proj);
            if (mode == "vtt10fix") return Vtt10Fix(proj);
            return Export(proj);
        }
        catch (Exception ex)
        {
            Console.WriteLine("ERROR: " + ex.GetType().FullName + ": " + ex.Message);
            if (ex.InnerException != null) Console.WriteLine("INNER: " + ex.InnerException.Message);
            return 1;
        }
        finally
        {
            if (tia != null) { tia.Dispose(); Console.WriteLine("Detached."); }
        }
    }

    // ---------------------------------------------------------------- helpers
    static string A(IEngineeringObject o, string n)
    {
        try { var v = o.GetAttribute(n); return v == null ? "" : v.ToString(); } catch { return "?"; }
    }

    static string Ml(object mlText)
    {
        try
        {
            var mt = mlText as MultilingualText;
            if (mt == null) return mlText == null ? "" : mlText.ToString();
            var parts = new List<string>();
            foreach (var it in mt.Items)
            {
                if (!string.IsNullOrEmpty(it.Text)) parts.Add((it.Language != null ? it.Language.Culture.Name : "?") + ":" + it.Text.Replace("\r", " ").Replace("\n", " "));
            }
            return string.Join(" | ", parts);
        }
        catch (Exception ex) { return "<ml err " + ex.Message + ">"; }
    }

    static string Safe(string s)
    {
        foreach (var c in Path.GetInvalidFileNameChars()) s = s.Replace(c, '_');
        return s;
    }

    static IEnumerable<Device> AllDevices(Project proj)
    {
        foreach (var d in proj.Devices) yield return d;
        foreach (var d in proj.UngroupedDevicesGroup.Devices) yield return d;
        foreach (var g in proj.DeviceGroups) foreach (var d in GroupDevices(g)) yield return d;
    }
    static IEnumerable<Device> GroupDevices(DeviceUserGroup g)
    {
        foreach (var d in g.Devices) yield return d;
        foreach (var sg in g.Groups) foreach (var d in GroupDevices(sg)) yield return d;
    }
    static IEnumerable<DeviceItem> AllItems(DeviceItemComposition items)
    {
        foreach (var di in items)
        {
            yield return di;
            foreach (var s in AllItems(di.DeviceItems)) yield return s;
        }
    }

    static void PrintMsgs(Siemens.Engineering.Compiler.CompilerResultMessageComposition msgs, string ind, int depth)
    {
        foreach (var m in msgs)
        {
            if (m.State != Siemens.Engineering.Compiler.CompilerResultState.Success || depth < 2)
                Console.WriteLine(ind + "[" + m.State + "] " + m.Path + " : " + m.Description + " (E" + m.ErrorCount + "/W" + m.WarningCount + ")");
            PrintMsgs(m.Messages, ind + "  ", depth + 1);
        }
    }

    // ---------------------------------------------------------------- RENAME
    static int Rename(Project proj)
    {
        // 1. BACKUP
        var projDir = proj.Path.Directory;
        string bkName = "AUPRO4000_V21_backup_" + DateTime.Now.ToString("yyyyMMdd_HHmm") + "_antes-renomear-estacoes.zap21";
        var stage = new DirectoryInfo(Path.Combine(ScratchDir, "b" + DateTime.Now.ToString("HHmm")));
        stage.Create();
        Console.WriteLine("Archiving " + bkName + " ...");
        proj.Archive(stage, bkName, ProjectArchivationMode.Compressed);
        var produced = stage.GetFiles().OrderByDescending(f => f.Length).FirstOrDefault();
        if (produced == null || produced.Length == 0) { Console.WriteLine("BACKUP FAILED - archive not produced. No changes made."); return 3; }
        // Backups go to the sibling folder <projeto>_Backups, NEVER inside the project folder
        // (TIA's Archive packs the whole project folder, so backups inside it nest and double in size).
        var bkDir = new DirectoryInfo(Path.Combine(projDir.Parent.FullName, projDir.Name + "_Backups"));
        if (!bkDir.Exists) bkDir.Create();
        string dest = Path.Combine(bkDir.FullName, produced.Name);
        File.Copy(produced.FullName, dest, false);
        var bk = new FileInfo(dest);
        if (!bk.Exists || bk.Length != produced.Length) { Console.WriteLine("BACKUP FAILED (copy) - no changes made."); return 3; }
        produced.Delete(); stage.Delete();
        Console.WriteLine("BACKUP OK: " + bk.FullName + " size=" + bk.Length);

        // 2. RENAME: station name := DAP item name, verified by DP address
        var plan = new[] {
            new { Old = "GSD device_1", Item = "VPT11_PRESSAO", Addr = 10 },
            new { Old = "GSD device_2", Item = "VPT10_VAZAO", Addr = 12 },
            new { Old = "GSD device_3", Item = "VPT11_NIVEL", Addr = 11 },
            new { Old = "GSD device_4", Item = "VVP10_VALVULA", Addr = 14 },
            new { Old = "GSD device_5", Item = "VTT10_TEMPERATURA", Addr = 13 },
            new { Old = "GSD device_6", Item = "FY102", Addr = 3 },
            new { Old = "GSD device_7", Item = "FY105", Addr = 4 },
        };
        foreach (var p in plan)
        {
            var devs = AllDevices(proj).ToList();
            var d = devs.FirstOrDefault(x => x.Name == p.Old);
            if (d == null) { Console.WriteLine("SKIP " + p.Old + ": not found"); continue; }
            var dap = d.DeviceItems.FirstOrDefault(di => A(di, "TypeIdentifier").EndsWith("/DAP"));
            if (dap == null || dap.Name != p.Item) { Console.WriteLine("SKIP " + p.Old + ": DAP name is '" + (dap == null ? "(none)" : dap.Name) + "' not '" + p.Item + "'"); continue; }
            var ni = dap.GetService<NetworkInterface>();
            string addr = ni != null && ni.Nodes.Count > 0 ? A(ni.Nodes.First(), "Address") : "?";
            if (addr != p.Addr.ToString()) { Console.WriteLine("SKIP " + p.Old + ": DP address " + addr + " != " + p.Addr); continue; }
            string newName = p.Item;
            if (devs.Any(x => x != d && x.Name == newName)) newName = p.Item + "_ST";
            try
            {
                d.SetAttribute("Name", newName);
                Console.WriteLine("RENAMED '" + p.Old + "' -> '" + d.Name + "' (item " + dap.Name + ", DP " + addr + ")");
            }
            catch (Exception ex)
            {
                Console.WriteLine("rename '" + p.Old + "' -> '" + newName + "' failed: " + ex.Message.Split('\n')[0]);
                string alt = p.Item + "_ST";
                try { d.SetAttribute("Name", alt); Console.WriteLine("RENAMED '" + p.Old + "' -> '" + d.Name + "' (fallback)"); }
                catch (Exception ex2) { Console.WriteLine("fallback rename failed too: " + ex2.Message.Split('\n')[0]); }
            }
        }
        Console.WriteLine("\nStations now:");
        foreach (var d in AllDevices(proj)) Console.WriteLine("  " + d.Name + " : " + string.Join(", ", d.DeviceItems.Select(i => i.Name)));

        // 3. COMPILE
        var plcDev = AllDevices(proj).First(d => d.Name == "S7-1200 station_1");
        var cpu = AllItems(plcDev.DeviceItems).FirstOrDefault(di => di.Classification == DeviceItemClassifications.CPU);
        var comp = cpu != null ? cpu.GetService<Siemens.Engineering.Compiler.ICompilable>() : null;
        if (comp == null) comp = plcDev.GetService<Siemens.Engineering.Compiler.ICompilable>();
        Console.WriteLine("\n=== COMPILE PLC_1 ...");
        var res = comp.Compile();
        Console.WriteLine("Compile state=" + res.State + " errors=" + res.ErrorCount + " warnings=" + res.WarningCount);
        PrintMsgs(res.Messages, "  ", 0);
        if (res.ErrorCount == 0) { proj.Save(); Console.WriteLine("PROJECT SAVED."); }
        else Console.WriteLine("NOT SAVED (compile errors).");
        return 0;
    }

    // ---------------------------------------------------------------- G120 (groups + tags + FB)
    static bool Backup(Project proj, string label)
    {
        var projDir = proj.Path.Directory;
        string bkName = "AUPRO4000_V21_backup_" + DateTime.Now.ToString("yyyyMMdd_HHmm") + "_" + label + ".zap21";
        var stage = new DirectoryInfo(Path.Combine(ScratchDir, "b" + DateTime.Now.ToString("HHmmss")));
        stage.Create();
        Console.WriteLine("Archiving " + bkName + " ...");
        try { proj.Archive(stage, bkName, ProjectArchivationMode.Compressed); }
        catch (Exception ex) { Console.WriteLine("BACKUP FAILED - Archive error: " + ex.Message + (ex.InnerException != null ? " | " + ex.InnerException.Message : "") + ". No changes made."); return false; }
        var produced = stage.GetFiles().OrderByDescending(f => f.Length).FirstOrDefault();
        if (produced == null || produced.Length == 0) { Console.WriteLine("BACKUP FAILED - archive not produced. No changes made."); return false; }
        // Backups go to the sibling folder <projeto>_Backups, NEVER inside the project folder
        // (TIA's Archive packs the whole project folder, so backups inside it nest and double in size).
        var bkDir = new DirectoryInfo(Path.Combine(projDir.Parent.FullName, projDir.Name + "_Backups"));
        if (!bkDir.Exists) bkDir.Create();
        string dest = Path.Combine(bkDir.FullName, produced.Name);
        File.Copy(produced.FullName, dest, false);
        var bk = new FileInfo(dest);
        if (!bk.Exists || bk.Length != produced.Length) { Console.WriteLine("BACKUP FAILED (copy) - no changes made."); return false; }
        produced.Delete(); stage.Delete();
        Console.WriteLine("BACKUP OK: " + bk.FullName + " size=" + bk.Length);
        return true;
    }

    static string DescribeInvocations(IEngineeringObject o)
    {
        var sb = new StringBuilder();
        try
        {
            foreach (var inv in o.GetInvocationInfos())
            {
                sb.Append(inv.ToString());
                foreach (var p in inv.GetType().GetProperties())
                {
                    try
                    {
                        var v = p.GetValue(inv, null);
                        var en = v as System.Collections.IEnumerable;
                        if (en != null && !(v is string))
                        {
                            var parts = new List<string>();
                            foreach (var x in en)
                            {
                                var xs = new List<string>();
                                foreach (var xp in x.GetType().GetProperties()) { try { xs.Add(xp.Name + "=" + xp.GetValue(x, null)); } catch { } }
                                parts.Add("{" + string.Join(",", xs) + "}");
                            }
                            sb.Append(" " + p.Name + "=[" + string.Join(";", parts) + "]");
                        }
                        else sb.Append(" " + p.Name + "=" + v);
                    }
                    catch { }
                }
                sb.Append(" | ");
            }
        }
        catch (Exception ex) { sb.Append("<inv err " + ex.Message.Split('\n')[0] + ">"); }
        return sb.ToString();
    }

    static int Probe(Project proj)
    {
        foreach (var d in proj.Devices) Console.WriteLine("ROOT " + d.Name + " inv: " + DescribeInvocations(d));
        foreach (var d in proj.UngroupedDevicesGroup.Devices) Console.WriteLine("UNGROUPED " + d.Name);
        foreach (var g in proj.DeviceGroups) Console.WriteLine("GROUP " + g.Name + " inv: " + DescribeInvocations(g));
        Console.WriteLine("Ungrouped group inv: " + DescribeInvocations(proj.UngroupedDevicesGroup));
        return 0;
    }

    static Device FindDev(Project proj, string name) { return AllDevices(proj).FirstOrDefault(x => x.Name == name); }

    static PlcSoftware GetPlc(Project proj, out DeviceItem cpu)
    {
        cpu = null;
        foreach (var d in AllDevices(proj))
            foreach (var di in AllItems(d.DeviceItems))
            {
                SoftwareContainer sc = null;
                try { sc = di.GetService<SoftwareContainer>(); } catch { }
                if (sc != null && sc.Software is PlcSoftware && sc.Software.Name == "PLC_1") { cpu = di; return (PlcSoftware)sc.Software; }
            }
        return null;
    }

    static void SetComment(MultilingualText mt, Language lang, string text)
    {
        var item = mt.Items.FirstOrDefault(i => i.Language == lang) ?? mt.Items.FirstOrDefault();
        if (item != null) item.Text = text;
    }

    static int G120(Project proj)
    {
        int problems = 0;
        // 0. pre-checks
        DeviceItem cpu;
        var plc = GetPlc(proj, out cpu);
        if (plc == null) { Console.WriteLine("ERROR: PLC_1 software not found. No changes made."); return 4; }
        string sclPath = Path.Combine(ScratchDir, "FB_G120_TLG1.scl");
        if (!File.Exists(sclPath)) { Console.WriteLine("ERROR: " + sclPath + " missing. No changes made."); return 4; }

        // 1. BACKUP
        if (!Backup(proj, "antes-grupos-FB-G120")) return 3;

        Language lang = null;
        try { lang = proj.LanguageSettings.EditingLanguage; Console.WriteLine("Editing language: " + lang.Culture.Name); } catch { }

        // 2. DEVICE GROUPS
        Console.WriteLine("\n=== DEVICE GROUPS");
        try
        {
            var dp = proj.DeviceGroups.Find("PROFIBUS DP") ?? proj.DeviceGroups.Create("PROFIBUS DP");
            var inv = dp.Groups.Find("Inversores") ?? dp.Groups.Create("Inversores");
            var ins = dp.Groups.Find("Instrumentos PA") ?? dp.Groups.Create("Instrumentos PA");
            Console.WriteLine("Groups OK: PROFIBUS DP / Inversores, PROFIBUS DP / Instrumentos PA");
            Console.WriteLine("Device inv (FY102): " + DescribeInvocations(FindDev(proj, "FY102")));
            Console.WriteLine("Group inv (Inversores): " + DescribeInvocations(inv));
            Console.WriteLine("Openness V21 has no API to move an existing device into a DeviceUserGroup (only Create/CreateFrom/CreateWithItem). Devices left in place; drag them in the project tree.");
        }
        catch (Exception ex) { problems++; Console.WriteLine("GROUPS ERROR: " + ex.Message.Split('\n')[0]); }

        // 3. TAGS
        Console.WriteLine("\n=== TAGS");
        var tagPlan = new[] {
            new[] { "TEMP_REAL", "Real", "%ID91", "Temperatura VTT10 (°C), PROFIBUS PA" },
            new[] { "ST_VTT10", "Byte", "%IB95", "Status PA do VTT10 (bom >= 16#80)" },
            new[] { "ST_VPT10_VAZAO", "Byte", "%IB73", "Status PA do VPT10 vazão (bom >= 16#80)" },
            new[] { "ST_VPT11_PRESSAO", "Byte", "%IB78", "Status PA do VPT11 pressão (bom >= 16#80)" },
            new[] { "ST_VPT11_NIVEL", "Byte", "%IB83", "Status PA do VPT11 nível (bom >= 16#80)" },
            new[] { "ST_VVP10", "Byte", "%IB88", "Status PA do readback da VVP10 (bom >= 16#80)" },
            new[] { "FY102_ZSW1", "Word", "%IW96", "FY102 G120: palavra de estado ZSW1 (telegrama 1, PZD1)" },
            new[] { "FY102_NIST", "Int", "%IW98", "FY102 G120: velocidade real NIST_A (16384 = 100 %)" },
            new[] { "FY102_STW1", "Word", "%QW73", "FY102 G120: palavra de comando STW1 (telegrama 1, PZD1)" },
            new[] { "FY102_NSOLL", "Int", "%QW75", "FY102 G120: referência de velocidade NSOLL_A (16384 = 100 %)" },
            new[] { "FY105_ZSW1", "Word", "%IW100", "FY105 G120: palavra de estado ZSW1 (telegrama 1, PZD1)" },
            new[] { "FY105_NIST", "Int", "%IW102", "FY105 G120: velocidade real NIST_A (16384 = 100 %)" },
            new[] { "FY105_STW1", "Word", "%QW77", "FY105 G120: palavra de comando STW1 (telegrama 1, PZD1)" },
            new[] { "FY105_NSOLL", "Int", "%QW79", "FY105 G120: referência de velocidade NSOLL_A (16384 = 100 %)" },
            new[] { "SP_FY102_PCT", "Real", "%MD92", "Referência de velocidade FY102 em % (-100..100)" },
            new[] { "SP_FY105_PCT", "Real", "%MD96", "Referência de velocidade FY105 em % (-100..100)" },
        };
        try
        {
            var tables = new List<PlcTagTable>();
            CollectTagTables(plc.TagTableGroup, tables);
            var existing = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            foreach (var t in tables) foreach (PlcTag tg in t.Tags) existing[tg.Name] = t.Name + " " + tg.LogicalAddress;
            var table = tables.FirstOrDefault(t => t.Name == "IO_PROFIBUS") ?? plc.TagTableGroup.TagTables.Create("IO_PROFIBUS");
            foreach (var p in tagPlan)
            {
                if (existing.ContainsKey(p[0])) { Console.WriteLine("TAG EXISTS " + p[0] + " (" + existing[p[0]] + ") - skipped"); continue; }
                try
                {
                    var tg = table.Tags.Create(p[0], p[1], p[2]);
                    try { SetComment(tg.Comment, lang, p[3]); } catch (Exception ex) { Console.WriteLine("  comment fail " + p[0] + ": " + ex.Message.Split('\n')[0]); }
                    Console.WriteLine("TAG CREATED " + tg.Name + " " + tg.DataTypeName + " " + tg.LogicalAddress);
                }
                catch (Exception ex) { problems++; Console.WriteLine("TAG FAIL " + p[0] + ": " + ex.Message.Split('\n')[0]); }
            }
        }
        catch (Exception ex) { problems++; Console.WriteLine("TAGS ERROR: " + ex.Message.Split('\n')[0]); }

        // 4. FB from SCL source + instance DBs
        Console.WriteLine("\n=== FB_G120_TLG1");
        bool fbOk = false;
        try
        {
            // re-write with UTF-8 BOM in a short staging path
            string text = File.ReadAllText(sclPath, Encoding.UTF8);
            string stagePath = Path.Combine(ScratchDir, "FB_G120_TLG1_import.scl");
            File.WriteAllText(stagePath, text, new UTF8Encoding(true));
            var old = plc.ExternalSourceGroup.ExternalSources.Find("FB_G120_TLG1.scl");
            if (old != null) old.Delete();
            var src = plc.ExternalSourceGroup.ExternalSources.CreateFromFile("FB_G120_TLG1.scl", stagePath);
            src.GenerateBlocksFromSource(GenerateBlockOption.None);
            var fb = plc.BlockGroup.Blocks.Find("FB_G120_TLG1");
            if (fb == null) { problems++; Console.WriteLine("FB not found after generation"); }
            else { fbOk = true; Console.WriteLine("FB CREATED " + fb.Name + " number=" + fb.Number + " lang=" + fb.ProgrammingLanguage); }
        }
        catch (Exception ex)
        {
            problems++;
            Console.WriteLine("FB GENERATION ERROR: " + ex.GetType().Name + ": " + ex.Message);
            if (ex.InnerException != null) Console.WriteLine("INNER: " + ex.InnerException.Message);
        }
        if (fbOk)
        {
            foreach (var dbName in new[] { "DB_FY102", "DB_FY105" })
            {
                try
                {
                    var exists = plc.BlockGroup.Blocks.Find(dbName);
                    if (exists != null) { Console.WriteLine("DB EXISTS " + dbName + " - skipped"); continue; }
                    var db = plc.BlockGroup.Blocks.CreateInstanceDB(dbName, true, 1, "FB_G120_TLG1");
                    Console.WriteLine("DB CREATED " + db.Name + " number=" + db.Number);
                }
                catch (Exception ex) { problems++; Console.WriteLine("DB FAIL " + dbName + ": " + ex.Message.Split('\n')[0]); }
            }
        }

        // 5. COMPILE
        Console.WriteLine("\n=== COMPILE PLC_1 (SW) ...");
        var swComp = plc.GetService<Siemens.Engineering.Compiler.ICompilable>();
        var r1 = swComp.Compile();
        Console.WriteLine("SW compile state=" + r1.State + " errors=" + r1.ErrorCount + " warnings=" + r1.WarningCount);
        PrintMsgs(r1.Messages, "  ", 0);
        Console.WriteLine("\n=== COMPILE PLC_1 (HW+SW) ...");
        var hwComp = cpu.GetService<Siemens.Engineering.Compiler.ICompilable>();
        var r2 = hwComp.Compile();
        Console.WriteLine("HW+SW compile state=" + r2.State + " errors=" + r2.ErrorCount + " warnings=" + r2.WarningCount);
        PrintMsgs(r2.Messages, "  ", 0);
        if (r1.ErrorCount == 0 && r2.ErrorCount == 0) { proj.Save(); Console.WriteLine("PROJECT SAVED."); }
        else Console.WriteLine("NOT SAVED (compile errors).");
        Console.WriteLine("Problems: " + problems);
        return problems == 0 ? 0 : 5;
    }

    // ---------------------------------------------------------------- EXPORT (read-only)
    static string Out;
    static StringBuilder Summary = new StringBuilder();
    static void S(string line) { Summary.AppendLine(line); Console.WriteLine(line); }

    static int Export(Project proj)
    {
        Out = Path.Combine(ScratchDir, "export");
        Directory.CreateDirectory(Out);
        foreach (var sub in new[] { "blocks", "sources", "tags", "types", "hmi", "hmi\\screens", "hmi\\tags", "misc" })
            Directory.CreateDirectory(Path.Combine(Out, sub));

        // HW addresses
        var hw = new StringBuilder();
        foreach (var d in AllDevices(proj))
        {
            hw.AppendLine("DEVICE " + d.Name);
            foreach (var di in AllItems(d.DeviceItems))
            {
                try
                {
                    foreach (var ad in di.Addresses)
                        hw.AppendLine("  " + di.Name + " : " + ad.IoType + " start=" + ad.StartAddress + " lenBits=" + ad.Length);
                }
                catch { }
            }
        }
        File.WriteAllText(Path.Combine(Out, "hw_addresses.txt"), hw.ToString());

        foreach (var d in AllDevices(proj))
            foreach (var di in AllItems(d.DeviceItems))
            {
                SoftwareContainer sc = null;
                try { sc = di.GetService<SoftwareContainer>(); } catch { }
                if (sc == null || sc.Software == null) continue;
                var plc = sc.Software as PlcSoftware;
                if (plc != null) { S("PLC software '" + plc.Name + "' in " + d.Name + "/" + di.Name); try { ExportPlc(plc); } catch (Exception ex) { S("PLC export error: " + ex.Message); } continue; }
                var hmi = sc.Software as Siemens.Engineering.Hmi.HmiTarget;
                if (hmi != null) { S("HMI target '" + hmi.Name + "' in " + d.Name + "/" + di.Name); try { ExportHmi(hmi); } catch (Exception ex) { S("HMI export error: " + ex.Message); } continue; }
                S("Other software " + sc.Software.GetType().FullName + " in " + d.Name + "/" + di.Name);
            }
        File.WriteAllText(Path.Combine(Out, "export_summary.txt"), Summary.ToString());
        Console.WriteLine("EXPORT DONE -> " + Out);
        return 0;
    }

    static void ExportPlc(PlcSoftware plc)
    {
        // Blocks
        var blocks = new List<Tuple<string, PlcBlock>>();
        CollectBlocks(plc.BlockGroup, "", blocks);
        var list = new StringBuilder();
        list.AppendLine("Group\tType\tNumber\tName\tLanguage\tConsistent\tKnowHow\tTitle\tExported");
        foreach (var t in blocks)
        {
            var b = t.Item2;
            string type = b.GetType().Name;
            string lang = "?"; try { lang = b.ProgrammingLanguage.ToString(); } catch { }
            bool khp = false; try { khp = b.IsKnowHowProtected; } catch { }
            bool cons = false; try { cons = b.IsConsistent; } catch { }
            string title = ""; try { title = Ml(b.Title); } catch { }
            string how = "";
            string baseName = Safe(type + "_" + b.Number + "_" + b.Name);
            // try external source first (SCL/STL/DB/UDT)
            if (!khp && (lang == "SCL" || lang == "STL" || lang == "DB" || type.Contains("DB")))
            {
                string ext = lang == "SCL" ? ".scl" : lang == "STL" ? ".awl" : ".db";
                var fi = new FileInfo(Path.Combine(Out, "sources", baseName + ext));
                try { if (fi.Exists) fi.Delete(); plc.ExternalSourceGroup.GenerateSource(new IGenerateSource[] { (IGenerateSource)b }, fi, GenerateOptions.None); how = "source"; }
                catch (Exception ex) { how = "source-fail(" + ex.Message.Split('\n')[0] + ")"; }
            }
            // always also XML
            {
                var fi = new FileInfo(Path.Combine(Out, "blocks", baseName + ".xml"));
                try { if (fi.Exists) fi.Delete(); b.Export(fi, ExportOptions.WithDefaults); how += (how.Length > 0 ? "+" : "") + "xml"; }
                catch (Exception ex) { how += (how.Length > 0 ? "+" : "") + "xml-fail(" + ex.Message.Split('\n')[0] + ")"; }
            }
            list.AppendLine(t.Item1 + "\t" + type + "\t" + b.Number + "\t" + b.Name + "\t" + lang + "\t" + cons + "\t" + khp + "\t" + title + "\t" + how);
        }
        File.WriteAllText(Path.Combine(Out, "blocks_list.tsv"), list.ToString());
        S("Blocks: " + blocks.Count);

        // Types
        var types = new List<PlcType>();
        CollectTypes(plc.TypeGroup, types);
        foreach (var ty in types)
        {
            string baseName = Safe("UDT_" + ty.Name);
            try { var fi = new FileInfo(Path.Combine(Out, "types", baseName + ".udt")); if (fi.Exists) fi.Delete(); plc.ExternalSourceGroup.GenerateSource(new IGenerateSource[] { (IGenerateSource)ty }, fi, GenerateOptions.None); }
            catch (Exception ex) { S("UDT source fail " + ty.Name + ": " + ex.Message.Split('\n')[0]); }
            try { var fi = new FileInfo(Path.Combine(Out, "types", baseName + ".xml")); if (fi.Exists) fi.Delete(); ty.Export(fi, ExportOptions.WithDefaults); }
            catch (Exception ex) { S("UDT xml fail " + ty.Name + ": " + ex.Message.Split('\n')[0]); }
        }
        S("Types: " + types.Count);

        // Tag tables
        var tables = new List<PlcTagTable>();
        CollectTagTables(plc.TagTableGroup, tables);
        var tl = new StringBuilder();
        tl.AppendLine("Table\tName\tDataType\tAddress\tComment");
        var cl = new StringBuilder();
        cl.AppendLine("Table\tName\tValue\tDataType\tComment");
        foreach (var tt in tables)
        {
            try { var fi = new FileInfo(Path.Combine(Out, "tags", Safe(tt.Name) + ".xml")); if (fi.Exists) fi.Delete(); tt.Export(fi, ExportOptions.WithDefaults); }
            catch (Exception ex) { S("Tag table xml fail " + tt.Name + ": " + ex.Message.Split('\n')[0]); }
            foreach (PlcTag tg in tt.Tags)
            {
                string cm = ""; try { cm = Ml(tg.Comment); } catch { }
                tl.AppendLine(tt.Name + "\t" + tg.Name + "\t" + tg.DataTypeName + "\t" + tg.LogicalAddress + "\t" + cm);
            }
            try
            {
                foreach (PlcUserConstant uc in tt.UserConstants)
                {
                    string cm = ""; try { cm = Ml(uc.Comment); } catch { }
                    cl.AppendLine(tt.Name + "\t" + uc.Name + "\t" + uc.Value + "\t" + uc.DataTypeName + "\t" + cm);
                }
            }
            catch { }
            // cross references
            try
            {
                var crs = tt.GetService<Siemens.Engineering.CrossReference.CrossReferenceService>();
                if (crs != null)
                {
                    var res = crs.GetCrossReferences(Siemens.Engineering.CrossReference.CrossReferenceFilter.AllObjects);
                    var xr = new StringBuilder();
                    DumpXref(res.Sources, xr, "");
                    File.WriteAllText(Path.Combine(Out, "tags", Safe(tt.Name) + "_xref.txt"), xr.ToString());
                }
            }
            catch (Exception ex) { S("xref fail " + tt.Name + ": " + ex.Message.Split('\n')[0]); }
        }
        File.WriteAllText(Path.Combine(Out, "plc_tags.tsv"), tl.ToString());
        File.WriteAllText(Path.Combine(Out, "plc_constants.tsv"), cl.ToString());
        S("Tag tables: " + tables.Count);

        // Block cross references (who uses what)
        try
        {
            var crs = plc.BlockGroup.GetService<Siemens.Engineering.CrossReference.CrossReferenceService>();
            if (crs != null)
            {
                var res = crs.GetCrossReferences(Siemens.Engineering.CrossReference.CrossReferenceFilter.AllObjects);
                var xr = new StringBuilder();
                DumpXref(res.Sources, xr, "");
                File.WriteAllText(Path.Combine(Out, "blocks_xref.txt"), xr.ToString());
            }
            else S("no xref service on BlockGroup");
        }
        catch (Exception ex) { S("block xref fail: " + ex.Message.Split('\n')[0]); }

        // Watch tables
        try
        {
            foreach (var wt in plc.WatchAndForceTableGroup.WatchTables)
            {
                try { var fi = new FileInfo(Path.Combine(Out, "misc", "watch_" + Safe(wt.Name) + ".xml")); if (fi.Exists) fi.Delete(); wt.Export(fi, ExportOptions.WithDefaults); } catch (Exception ex) { S("watch fail " + wt.Name + ": " + ex.Message.Split('\n')[0]); }
            }
        }
        catch (Exception ex) { S("watch tables: " + ex.Message.Split('\n')[0]); }

        // Technology objects
        try
        {
            foreach (var to in plc.TechnologicalObjectGroup.TechnologicalObjects)
            {
                S("TO: " + to.Name + " type=" + A(to, "TypeIdentifier") + " number=" + A(to, "Number"));
                try { var fi = new FileInfo(Path.Combine(Out, "misc", "TO_" + Safe(to.Name) + ".xml")); if (fi.Exists) fi.Delete(); to.Export(fi, ExportOptions.WithDefaults); } catch (Exception ex) { S("TO export fail: " + ex.Message.Split('\n')[0]); }
            }
        }
        catch (Exception ex) { S("TOs: " + ex.Message.Split('\n')[0]); }

        // Existing external sources
        try { foreach (var es in plc.ExternalSourceGroup.ExternalSources) S("Existing external source: " + es.Name); } catch { }
    }

    static void DumpXref(Siemens.Engineering.CrossReference.SourceObjectComposition srcs, StringBuilder sb, string ind)
    {
        foreach (var so in srcs)
        {
            sb.AppendLine(ind + "SRC " + so.Name + " | addr=" + so.Address + " | type=" + so.TypeName + " | dev=" + so.Device + " | path=" + so.Path);
            foreach (var r in so.References)
            {
                sb.AppendLine(ind + "   REF " + r.Name + " | addr=" + r.Address + " | type=" + r.TypeName + " | dev=" + r.Device);
                foreach (var l in r.Locations)
                    sb.AppendLine(ind + "      @ " + l.Name + " | " + l.Access + " | as=" + l.ReferencedAs + " | addr=" + l.Address + " | type=" + l.TypeName);
            }
            DumpXref(so.Children, sb, ind + "  ");
        }
    }

    static void CollectBlocks(PlcBlockGroup g, string path, List<Tuple<string, PlcBlock>> acc)
    {
        foreach (PlcBlock b in g.Blocks) acc.Add(Tuple.Create(path, b));
        foreach (PlcBlockGroup sg in g.Groups) CollectBlocks(sg, path + "/" + sg.Name, acc);
    }
    static void CollectTypes(PlcTypeGroup g, List<PlcType> acc)
    {
        foreach (PlcType t in g.Types) acc.Add(t);
        foreach (PlcTypeGroup sg in g.Groups) CollectTypes(sg, acc);
    }
    static void CollectTagTables(PlcTagTableGroup g, List<PlcTagTable> acc)
    {
        foreach (PlcTagTable t in g.TagTables) acc.Add(t);
        foreach (PlcTagTableGroup sg in g.Groups) CollectTagTables(sg, acc);
    }

    static string DumpAttrs(IEngineeringObject o)
    {
        var sb = new StringBuilder();
        try
        {
            foreach (var ai in o.GetAttributeInfos())
            {
                string v;
                try { var x = o.GetAttribute(ai.Name); v = x == null ? "null" : (x is MultilingualText ? Ml(x) : x.ToString()); }
                catch (Exception ex) { v = "<err " + ex.GetType().Name + ">"; }
                if (v.Length > 200) v = v.Substring(0, 200) + "...";
                sb.Append(ai.Name + "=" + v + "; ");
            }
        }
        catch (Exception ex) { sb.Append("<attr err " + ex.Message + ">"); }
        return sb.ToString();
    }

    static void ExportHmi(Siemens.Engineering.Hmi.HmiTarget hmi)
    {
        var info = new StringBuilder();
        // Connections
        try
        {
            foreach (var c in hmi.Connections)
            {
                info.AppendLine("CONNECTION " + c.Name + " : " + DumpAttrs(c));
                try { var fi = new FileInfo(Path.Combine(Out, "hmi", "conn_" + Safe(c.Name) + ".xml")); if (fi.Exists) fi.Delete(); c.Export(fi, ExportOptions.WithDefaults); } catch (Exception ex) { info.AppendLine("  conn export fail: " + ex.Message.Split('\n')[0]); }
            }
        }
        catch (Exception ex) { info.AppendLine("Connections error: " + ex.Message); }

        // Tags
        var tagList = new StringBuilder();
        try { ExportHmiTagFolder(hmi.TagFolder.TagTables, hmi.TagFolder.Folders, tagList, info, ""); }
        catch (Exception ex) { info.AppendLine("Tags error: " + ex.Message); }
        File.WriteAllText(Path.Combine(Out, "hmi", "hmi_tags.txt"), tagList.ToString());

        // Screens
        try { ExportScreens(hmi.ScreenFolder.Screens, hmi.ScreenFolder.Folders, info, ""); } catch (Exception ex) { info.AppendLine("Screens error: " + ex.Message); }
        try
        {
            foreach (var t in hmi.ScreenTemplateFolder.ScreenTemplates)
            {
                info.AppendLine("TEMPLATE " + t.Name);
                try { var fi = new FileInfo(Path.Combine(Out, "hmi", "screens", "template_" + Safe(t.Name) + ".xml")); if (fi.Exists) fi.Delete(); t.Export(fi, ExportOptions.WithDefaults); } catch (Exception ex) { info.AppendLine("  export fail: " + ex.Message.Split('\n')[0]); }
            }
        }
        catch (Exception ex) { info.AppendLine("Templates error: " + ex.Message); }
        try
        {
            foreach (var t in hmi.ScreenPopupFolder.ScreenPopups)
            {
                info.AppendLine("POPUP " + t.Name);
                try { var fi = new FileInfo(Path.Combine(Out, "hmi", "screens", "popup_" + Safe(t.Name) + ".xml")); if (fi.Exists) fi.Delete(); t.Export(fi, ExportOptions.WithDefaults); } catch (Exception ex) { info.AppendLine("  export fail: " + ex.Message.Split('\n')[0]); }
            }
        }
        catch (Exception ex) { info.AppendLine("Popups error: " + ex.Message); }
        try { var fi = new FileInfo(Path.Combine(Out, "hmi", "screen_global_elements.xml")); if (fi.Exists) fi.Delete(); hmi.ScreenGlobalElements.Export(fi, ExportOptions.WithDefaults); } catch (Exception ex) { info.AppendLine("Global elements: " + ex.Message.Split('\n')[0]); }
        try
        {
            foreach (var tl in hmi.TextLists)
            {
                info.AppendLine("TEXTLIST " + tl.Name);
                try { var fi = new FileInfo(Path.Combine(Out, "hmi", "textlist_" + Safe(tl.Name) + ".xml")); if (fi.Exists) fi.Delete(); tl.Export(fi, ExportOptions.WithDefaults); } catch (Exception ex) { info.AppendLine("  export fail: " + ex.Message.Split('\n')[0]); }
            }
        }
        catch (Exception ex) { info.AppendLine("TextLists error: " + ex.Message); }
        try
        {
            var s = hmi.VBScriptFolder;
            foreach (var vb in s.VBScripts)
            {
                info.AppendLine("VBSCRIPT " + vb.Name);
                try { var fi = new FileInfo(Path.Combine(Out, "hmi", "vbs_" + Safe(vb.Name) + ".xml")); if (fi.Exists) fi.Delete(); vb.Export(fi, ExportOptions.WithDefaults); } catch (Exception ex) { info.AppendLine("  export fail: " + ex.Message.Split('\n')[0]); }
            }
        }
        catch (Exception ex) { info.AppendLine("VBScripts: " + ex.Message.Split('\n')[0]); }
        info.AppendLine("NOTE: Openness (classic WinCC) offers no API for HMI alarms (discrete/analog) export.");
        File.WriteAllText(Path.Combine(Out, "hmi", "hmi_info.txt"), info.ToString());
        S("HMI export done");
    }

    static void ExportHmiTagFolder(Siemens.Engineering.Hmi.Tag.TagTableComposition tables, Siemens.Engineering.Hmi.Tag.TagUserFolderComposition folders, StringBuilder tagList, StringBuilder info, string path)
    {
        foreach (var tt in tables)
        {
            info.AppendLine("HMI TAG TABLE " + path + "/" + tt.Name + " (" + tt.Tags.Count + " tags)");
            try { var fi = new FileInfo(Path.Combine(Out, "hmi", "tags", Safe(tt.Name) + ".xml")); if (fi.Exists) fi.Delete(); tt.Export(fi, ExportOptions.WithDefaults); } catch (Exception ex) { info.AppendLine("  export fail: " + ex.Message.Split('\n')[0]); }
            foreach (var tg in tt.Tags)
                tagList.AppendLine(tt.Name + " :: " + tg.Name + " :: " + DumpAttrs(tg));
        }
        foreach (var f in folders) ExportHmiTagFolder(f.TagTables, f.Folders, tagList, info, path + "/" + f.Name);
    }

    static void ExportScreens(Siemens.Engineering.Hmi.Screen.ScreenComposition screens, Siemens.Engineering.Hmi.Screen.ScreenUserFolderComposition folders, StringBuilder info, string path)
    {
        foreach (var sc in screens)
        {
            info.AppendLine("SCREEN " + path + "/" + sc.Name + " : " + DumpAttrs(sc));
            try { var fi = new FileInfo(Path.Combine(Out, "hmi", "screens", Safe(sc.Name) + ".xml")); if (fi.Exists) fi.Delete(); sc.Export(fi, ExportOptions.WithDefaults); } catch (Exception ex) { info.AppendLine("  export fail: " + ex.Message.Split('\n')[0]); }
        }
        foreach (var f in folders) ExportScreens(f.Screens, f.Folders, info, path + "/" + f.Name);
    }
}
