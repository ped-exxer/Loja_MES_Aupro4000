// HmiBuild.exe <manifest> <outDir> <projDir>
// Starts its OWN headless TIA Portal V21 (never attaches to a running instance), creates a throw-away project
// (PLC_1 S7-1200 6ES7 215-1AG40-0XB0 V4.7 + HMI_1 KTP700 Basic 6AV2 123-2GB03-0AX0), and runs the manifest:
//   PLC <dbSourceFile>        subnet PN/IE_1, HMI connection HMI_1<->PLC_1, DB source -> blocks, compile PLC
//   IMPORT kind|file          kind = tagtable|screen|template|textlist  (ImportOptions.Override)
//   COMPILE                   compile HMI_1 (all messages printed)
//   EXPORTALL                 export tag tables, templates, screens (WithDefaults) into outDir
//   INFO                      dump HmiTarget attribute infos
//   GFXIMPORT file            import a project graphic (MultiLingualGraphic XML + "<name> files" folder)
//   GFXINFO / GFXEXPORT       list / export the project graphics collection
// Then closes the project and disposes the instance.
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Collections.Generic;
using Siemens.Engineering;
using Siemens.Engineering.HW;
using Siemens.Engineering.HW.Features;
using Siemens.Engineering.HW.CommunicationConnections;
using Siemens.Engineering.SW;
using Siemens.Engineering.Hmi;
using Siemens.Engineering.Compiler;

class Program
{
    const string ApiDir = @"C:\Program Files\Siemens\Automation\Portal V21\PublicAPI\V21\net48";

    static int Main(string[] args)
    {
        AppDomain.CurrentDomain.AssemblyResolve += (s, e) =>
        {
            string p = Path.Combine(ApiDir, new AssemblyName(e.Name).Name + ".dll");
            return File.Exists(p) ? Assembly.LoadFrom(p) : null;
        };
        if (args.Length < 3) { Console.WriteLine("usage: HmiBuild <manifest> <outDir> <projDir>"); return 9; }
        return Run(args);
    }

    static void Log(string s) { Console.WriteLine(DateTime.Now.ToString("HH:mm:ss ") + s); }
    static string Ex(Exception ex)
    {
        var s = ex.GetType().Name + ": " + ex.Message;
        for (var e = ex.InnerException; e != null; e = e.InnerException) s += " | INNER: " + e.Message;
        return s.Replace("\r", " ").Replace("\n", " ");
    }

    static IEnumerable<DeviceItem> AllItems(DeviceItemComposition items)
    {
        foreach (var di in items) { yield return di; foreach (var s in AllItems(di.DeviceItems)) yield return s; }
    }

    static Node FirstNode(Device d)
    {
        foreach (var di in AllItems(d.DeviceItems))
        {
            NetworkInterface ni = null;
            try { ni = di.GetService<NetworkInterface>(); } catch { }
            if (ni != null && ni.Nodes.Count > 0) return ni.Nodes.First();
        }
        return null;
    }

    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
    static int Run(string[] args)
    {
        string manifest = Path.GetFullPath(args[0]);
        string baseDir = Path.GetDirectoryName(manifest);
        string outDir = args[1];
        string projDir = args[2];
        if (Directory.Exists(projDir)) Directory.Delete(projDir, true);
        Directory.CreateDirectory(projDir);
        if (Directory.Exists(outDir)) Directory.Delete(outDir, true);
        Directory.CreateDirectory(outDir);
        int fails = 0;
        DeviceItem cpuItem = null;

        TiaPortal tia = null;
        try
        {
            Log("starting headless TIA Portal (WithoutUserInterface)...");
            tia = new TiaPortal(TiaPortalMode.WithoutUserInterface);
            Log("started; creating scratch project");
            Project proj = tia.Projects.Create(new DirectoryInfo(projDir), "HmiBuild");
            Device hmiDev = proj.Devices.CreateWithItem("OrderNumber:6AV2 123-2GB03-0AX0/17.0.0.0", "HMI_1", "HMI_1");
            HmiTarget hmi = null; DeviceItem rt = null;
            foreach (DeviceItem di in AllItems(hmiDev.DeviceItems))
            {
                SoftwareContainer sc = null;
                try { sc = di.GetService<SoftwareContainer>(); } catch { }
                if (sc != null && sc.Software is HmiTarget) { hmi = (HmiTarget)sc.Software; rt = di; break; }
            }
            if (hmi == null) { Log("ERROR: HmiTarget not found"); return 3; }
            Log("HMI created; runtime item " + rt.Name);

            foreach (string raw in File.ReadAllLines(manifest))
            {
                string line = raw.Trim();
                if (line.Length == 0 || line.StartsWith("#")) continue;
                int sp = line.IndexOf(' ');
                string cmd = (sp < 0 ? line : line.Substring(0, sp)).ToUpperInvariant();
                string arg = sp < 0 ? "" : line.Substring(sp + 1).Trim();
                var f = arg.Split('|').Select(x => x.Trim()).ToArray();
                try
                {
                    switch (cmd)
                    {
                        case "PLC":
                            {
                                Device plcDev = proj.Devices.CreateWithItem("OrderNumber:6ES7 215-1AG40-0XB0/V4.7", "PLC_1", "S7-1200 station_1");
                                DeviceItem cpu = AllItems(plcDev.DeviceItems).First(d => d.Classification == DeviceItemClassifications.CPU); cpuItem = cpu;
                                PlcSoftware plc = null;
                                foreach (var di in AllItems(plcDev.DeviceItems))
                                {
                                    SoftwareContainer sc = null;
                                    try { sc = di.GetService<SoftwareContainer>(); } catch { }
                                    if (sc != null && sc.Software is PlcSoftware) { plc = (PlcSoftware)sc.Software; break; }
                                }
                                var plcNode = FirstNode(plcDev);
                                var hmiNode = FirstNode(hmiDev);
                                var subnet = plcNode.CreateAndConnectToSubnet("PN/IE_1");
                                hmiNode.ConnectToSubnet(subnet);
                                Log("subnet PN/IE_1 ok (plc " + plcNode.GetAttribute("Address") + ", hmi " + hmiNode.GetAttribute("Address") + ")");
                                var cm = rt.GetService<CommunicationManagement>();
                                var c = cm.Connections.Create<HmiConnection>(hmiNode, cpu, plcNode);
                                Log("HMI connection created: " + c.GetAttribute("LocalConnectionName") + " ; WinCC connections: " + string.Join(",", hmi.Connections.Select(x => x.Name)));
                                string src = Path.Combine(baseDir, arg);
                                var es = plc.ExternalSourceGroup.ExternalSources.CreateFromFile(Path.GetFileName(src), src);
                                es.GenerateBlocksFromSource();
                                Log("DB source generated: " + string.Join(",", plc.BlockGroup.Blocks.Select(b => b.Name)));
                                var r = plc.GetService<ICompilable>().Compile();
                                Log("PLC COMPILE: state=" + r.State + " errors=" + r.ErrorCount + " warnings=" + r.WarningCount);
                                if (r.ErrorCount > 0) { DumpMsgs(r.Messages, "  "); fails++; }
                                break;
                            }
                        case "IMPORT":
                            {
                                var fi = new FileInfo(Path.Combine(baseDir, f[1]));
                                IEnumerable<string> names;
                                switch (f[0].ToLowerInvariant())
                                {
                                    case "tagtable": names = hmi.TagFolder.TagTables.Import(fi, ImportOptions.Override).Select(x => x.Name); break;
                                    case "screen": names = hmi.ScreenFolder.Screens.Import(fi, ImportOptions.Override).Select(x => x.Name); break;
                                    case "template": names = hmi.ScreenTemplateFolder.ScreenTemplates.Import(fi, ImportOptions.Override).Select(x => x.Name); break;
                                    case "textlist": names = hmi.TextLists.Import(fi, ImportOptions.Override).Select(x => x.Name); break;
                                    default: throw new Exception("unknown kind " + f[0]);
                                }
                                Log("IMPORT OK " + f[1] + " -> " + string.Join(",", names));
                                break;
                            }
                        case "COMPILE":
                            {
                                if (cpuItem != null)
                                {
                                    var rp = cpuItem.GetService<ICompilable>().Compile();
                                    Log("PLC HW+SW COMPILE: state=" + rp.State + " errors=" + rp.ErrorCount + " warnings=" + rp.WarningCount);
                                    DumpMsgs(rp.Messages, "  ");
                                }
                                var r = hmi.GetService<ICompilable>().Compile();
                                Log("HMI COMPILE: state=" + r.State + " errors=" + r.ErrorCount + " warnings=" + r.WarningCount);
                                DumpMsgs(r.Messages, "  ");
                                break;
                            }
                        case "GFXIMPORT":
                            {
                                var gp = proj.GetService<Siemens.Engineering.Hmi.Globalization.GraphicsProvider>();
                                var fi = new FileInfo(Path.Combine(baseDir, arg));
                                var names = gp.Graphics.Import(fi, ImportOptions.Override).Select(x => x.Name).ToList();
                                Log("GFXIMPORT OK " + arg + " -> " + string.Join(",", names));
                                break;
                            }
                        case "GFXINFO":
                            {
                                var gp = proj.GetService<Siemens.Engineering.Hmi.Globalization.GraphicsProvider>();
                                Log("GraphicsProvider=" + (gp != null) + " count=" + gp.Graphics.Count);
                                foreach (var g in gp.Graphics)
                                {
                                    Log("  GFX " + g.Name);
                                    foreach (var ai in g.GetAttributeInfos()) { object v = null; try { v = g.GetAttribute(ai.Name); } catch { } Log("    attr " + ai.Name + " " + ai.AccessMode + " = " + v); }
                                    foreach (var ci in ((IEngineeringObject)g).GetCompositionInfos())
                                    {
                                        Log("    comp " + ci.Name);
                                        var comp = ((IEngineeringObject)g).GetComposition(ci.Name) as System.Collections.IEnumerable;
                                        if (comp != null) foreach (IEngineeringObject it in comp)
                                            foreach (var ai in it.GetAttributeInfos()) { object v = null; try { v = it.GetAttribute(ai.Name); } catch { } Log("      item attr " + ai.Name + " " + ai.AccessMode + " = " + v); }
                                    }
                                }
                                break;
                            }
                        case "GFXEXPORT":
                            {
                                var gp = proj.GetService<Siemens.Engineering.Hmi.Globalization.GraphicsProvider>();
                                var gd = Path.Combine(outDir, "graphics"); Directory.CreateDirectory(gd);
                                foreach (var g in gp.Graphics) g.Export(new FileInfo(Path.Combine(gd, g.Name + ".xml")), ExportOptions.WithDefaults);
                                Log("GFXEXPORT done -> " + gd);
                                break;
                            }
                        case "INFO":
                            foreach (var ai in hmi.GetAttributeInfos()) Log("  HMI attr " + ai.Name + " " + ai.AccessMode);
                            foreach (var ai in rt.GetAttributeInfos()) Log("  RT attr " + ai.Name + " " + ai.AccessMode);
                            break;
                        case "EXPORTALL":
                            foreach (var tt in hmi.TagFolder.TagTables)
                                tt.Export(new FileInfo(Path.Combine(outDir, "tags_" + tt.Name + ".xml")), ExportOptions.WithDefaults);
                            foreach (var t in hmi.ScreenTemplateFolder.ScreenTemplates)
                                t.Export(new FileInfo(Path.Combine(outDir, "template_" + t.Name + ".xml")), ExportOptions.WithDefaults);
                            foreach (var tl in hmi.TextLists)
                                tl.Export(new FileInfo(Path.Combine(outDir, "textlist_" + tl.Name + ".xml")), ExportOptions.WithDefaults);
                            foreach (var s in hmi.ScreenFolder.Screens)
                                s.Export(new FileInfo(Path.Combine(outDir, s.Name + ".xml")), ExportOptions.WithDefaults);
                            Log("EXPORTALL done -> " + outDir);
                            break;
                        default: throw new Exception("unknown command " + cmd);
                    }
                }
                catch (Exception ex) { fails++; Log("FAIL " + line + " : " + Ex(ex)); }
            }
            try { proj.Close(); } catch { }
            Log("DONE fails=" + fails);
            return fails == 0 ? 0 : 5;
        }
        catch (Exception ex) { Log("FATAL: " + Ex(ex)); return 1; }
        finally
        {
            if (tia != null) { try { tia.Dispose(); } catch { } Log("TIA instance disposed"); }
        }
    }

    static void DumpMsgs(CompilerResultMessageComposition msgs, string ind)
    {
        foreach (CompilerResultMessage m in msgs)
        {
            if (m.State == CompilerResultState.Error || m.State == CompilerResultState.Warning)
                Console.WriteLine(ind + m.State + " " + m.Path + " : " + m.Description);
            DumpMsgs(m.Messages, ind + "  ");
        }
    }
}
