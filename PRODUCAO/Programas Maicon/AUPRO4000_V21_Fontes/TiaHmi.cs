using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Collections.Generic;
using Siemens.Engineering;
using Siemens.Engineering.HW;
using Siemens.Engineering.HW.Features;
using Siemens.Engineering.HW.CommunicationConnections;
using Siemens.Engineering.SW;
using Siemens.Engineering.Hmi;

// HMI (KTP700 Basic, classic WinCC) plan steps for TiaTool.exe plan <file>:
//   HMIPROBE                       read-only: dumps HMI_1 device items, communication services, connections
//   HMIEXPORT <subdir>             read-only export of HMI_1 (connections, tags, screens, templates, text lists)
//   WATCHDEL table|address         delete the watch-table entries with this absolute address (only those)
//   HMICONN                        create the integrated HMI connection HMI_1 <-> PLC_1 over PN/IE_1 (skips if one exists)
//   HMIIMPORT kind|file            kind = tagtable|screen|template|popup|textlist|graphic|graphiclist|connection|global (Override)
//                                  graphic = project graphics collection (MultiLingualGraphic XML + '<name> files' folder)
//   HMISCRDEL name                 delete screen
//   HMISCRREN old|new              rename screen (SetAttribute Name)
//   HMITTDEL name                  delete HMI tag table
//   ENDTEST                        compile inside the transaction, then ALWAYS roll back (schema/compile probe)
partial class Program
{
    static Project ProjRef;

    static HmiTarget GetHmi(Project proj, out DeviceItem rt)
    {
        rt = null;
        var d = FindDev(proj, "HMI_1");
        if (d == null) return null;
        foreach (var di in AllItems(d.DeviceItems))
        {
            SoftwareContainer sc = null;
            try { sc = di.GetService<SoftwareContainer>(); } catch { }
            if (sc != null && sc.Software is HmiTarget) { rt = di; return (HmiTarget)sc.Software; }
        }
        return null;
    }

    static int CompileHmi(Project proj, string tag)
    {
        DeviceItem rt;
        var hmi = GetHmi(proj, out rt);
        if (hmi == null) { Console.WriteLine("   HMI_1 not found - skip HMI compile"); return 0; }
        Console.WriteLine("\n=== COMPILE HMI_1 (" + tag + ") ...");
        Siemens.Engineering.Compiler.ICompilable comp = null;
        try { comp = hmi.GetService<Siemens.Engineering.Compiler.ICompilable>(); } catch { }
        if (comp == null) comp = rt.GetService<Siemens.Engineering.Compiler.ICompilable>();
        var r = comp.Compile();
        Console.WriteLine("HMI compile state=" + r.State + " errors=" + r.ErrorCount + " warnings=" + r.WarningCount);
        PrintMsgs(r.Messages, "  ", 0);
        return r.ErrorCount;
    }

    static Node FindNodeOn(Device d, string subnet)
    {
        foreach (var di in AllItems(d.DeviceItems))
        {
            NetworkInterface ni = null;
            try { ni = di.GetService<NetworkInterface>(); } catch { }
            if (ni == null) continue;
            foreach (var n in ni.Nodes)
                if (n.ConnectedSubnet != null && n.ConnectedSubnet.Name == subnet) return n;
        }
        return null;
    }

    static Device DeviceOf(Project proj, DeviceItem item)
    {
        foreach (var d in AllDevices(proj))
            foreach (var di in AllItems(d.DeviceItems))
                if (di.Equals(item)) return d;
        return null;
    }

    static void HmiProbe(Project proj)
    {
        var d = FindDev(proj, "HMI_1");
        foreach (var di in AllItems(d.DeviceItems))
        {
            Console.WriteLine("ITEM " + di.Name + " :: " + DumpAttrs(di));
            CommunicationManagement cm = null;
            try { cm = di.GetService<CommunicationManagement>(); } catch (Exception ex) { Console.WriteLine("   CM err " + ex.Message); }
            if (cm != null)
            {
                Console.WriteLine("   CommunicationManagement available, connections=" + cm.Connections.Count);
                foreach (var c in cm.Connections) Console.WriteLine("     CONN " + c.ConnectionType + " :: " + DumpAttrs(c));
            }
        }
        DeviceItem cpu; GetPlc(proj, out cpu);
        CommunicationManagement pcm = null;
        try { pcm = cpu.GetService<CommunicationManagement>(); } catch { }
        Console.WriteLine("PLC CPU " + cpu.Name + " CM=" + (pcm != null) + (pcm != null ? " connections=" + pcm.Connections.Count : ""));
        if (pcm != null) foreach (var c in pcm.Connections) Console.WriteLine("     CONN " + c.ConnectionType + " :: " + DumpAttrs(c));
        DeviceItem rt;
        var hmi = GetHmi(proj, out rt);
        Console.WriteLine("HmiTarget in " + (rt == null ? "?" : rt.Name) + " ; WinCC connections=" + hmi.Connections.Count);
        foreach (var c in hmi.Connections) Console.WriteLine("   HMICONN " + c.Name + " :: " + DumpAttrs(c));
        Console.WriteLine("HMITARGET :: " + DumpAttrs(hmi));
        foreach (var tt in hmi.TagFolder.TagTables)
            foreach (var tg in tt.Tags.Take(3)) Console.WriteLine("   TAG " + tt.Name + "/" + tg.Name + " :: " + DumpAttrs(tg));
        foreach (var sc in hmi.ScreenFolder.Screens) Console.WriteLine("   SCREEN " + sc.Name + " :: " + DumpAttrs(sc));
    }

    static void HmiConn(Project proj)
    {
        DeviceItem rt;
        var hmi = GetHmi(proj, out rt);
        if (hmi.Connections.Count > 0) { Console.WriteLine("   HMI connection already exists: " + string.Join(", ", hmi.Connections.Select(c => c.Name))); return; }
        var hmiDev = FindDev(proj, "HMI_1");
        DeviceItem cpu; GetPlc(proj, out cpu);
        var plcDev = DeviceOf(proj, cpu);
        var hmiNode = FindNodeOn(hmiDev, "PN/IE_1");
        var plcNode = FindNodeOn(plcDev, "PN/IE_1");
        if (hmiNode == null || plcNode == null) throw new Exception("PN/IE_1 node not found (hmi=" + (hmiNode != null) + " plc=" + (plcNode != null) + ")");
        Console.WriteLine("   HMI node " + hmiNode.Name + " / PLC node " + plcNode.Name + " / partner target " + cpu.Name);
        var owners = new List<DeviceItem>();
        if (rt != null) owners.Add(rt);
        foreach (var di in AllItems(hmiDev.DeviceItems)) if (!owners.Contains(di)) owners.Add(di);
        Exception last = null;
        foreach (var owner in owners)
        {
            CommunicationManagement cm = null;
            try { cm = owner.GetService<CommunicationManagement>(); } catch { }
            if (cm == null) continue;
            try
            {
                var c = cm.Connections.Create<HmiConnection>(hmiNode, cpu, plcNode);
                Console.WriteLine("   CREATED via " + owner.Name + " :: " + DumpAttrs(c));
                Console.WriteLine("   WinCC connections now: " + string.Join(", ", hmi.Connections.Select(x => x.Name)));
                return;
            }
            catch (Exception ex) { last = ex; Console.WriteLine("   create via " + owner.Name + " failed: " + ExMsg(ex)); }
        }
        throw new Exception("HMI connection could not be created" + (last != null ? ": " + ExMsg(last) : " (no CommunicationManagement service)"));
    }

    static void WatchDel(PlcSoftware plc, string table, string address)
    {
        var wt = plc.WatchAndForceTableGroup.WatchTables.Find(table);
        if (wt == null) throw new Exception("watch table not found: " + table);
        int before = wt.Entries.Count;
        var fi = new FileInfo(Path.Combine(ScratchDir, "prog", "_watch_" + Safe(table) + "_before.xml"));
        if (fi.Exists) fi.Delete();
        wt.Export(fi, ExportOptions.WithDefaults);
        var doc = new System.Xml.XmlDocument();
        doc.PreserveWhitespace = true;
        doc.Load(fi.FullName);
        int removed = 0;
        foreach (System.Xml.XmlElement e in doc.GetElementsByTagName("SW.WatchAndForceTables.PlcWatchTableEntry").Cast<System.Xml.XmlElement>().ToList())
        {
            var a = e.GetElementsByTagName("Address").Cast<System.Xml.XmlElement>().FirstOrDefault();
            if (a != null && string.Equals(a.InnerText.Trim(), address, StringComparison.OrdinalIgnoreCase))
            {
                var prev = e.PreviousSibling;
                if (prev != null && prev.NodeType == System.Xml.XmlNodeType.Whitespace) prev.ParentNode.RemoveChild(prev);
                e.ParentNode.RemoveChild(e); removed++;
            }
        }
        if (removed == 0) { Console.WriteLine("   no entry with address " + address + " (ok)"); return; }
        var fo = new FileInfo(Path.Combine(ScratchDir, "prog", "_watch_" + Safe(table) + "_after.xml"));
        doc.Save(fo.FullName);
        plc.WatchAndForceTableGroup.WatchTables.Import(fo, ImportOptions.Override);
        var wt2 = plc.WatchAndForceTableGroup.WatchTables.Find(table);
        Console.WriteLine("   removed " + removed + " entr(y/ies) with address " + address + " via export/import; entries " + before + " -> " + wt2.Entries.Count);
        if (wt2.Entries.Count != before - removed) throw new Exception("unexpected entry count after re-import");
    }

    static void AttrSet(Project proj, string kind, string name, string attr, string value)
    {
        DeviceItem rt;
        var hmi = GetHmi(proj, out rt);
        IEngineeringObject o;
        switch (kind.ToLowerInvariant())
        {
            case "hmirt": o = rt; break;
            case "hmitarget": o = hmi; break;
            case "screen": o = hmi.ScreenFolder.Screens.Find(name); break;
            default: throw new Exception("unknown attr target " + kind);
        }
        if (o == null) throw new Exception("object not found " + kind + " " + name);
        object cur = null;
        try { cur = o.GetAttribute(attr); } catch (Exception ex) { Console.WriteLine("   get failed: " + ExMsg(ex)); }
        object v = value;
        if (cur is bool) v = bool.Parse(value);
        else if (cur is int) v = int.Parse(value);
        else if (cur != null && cur.GetType().IsEnum) v = Enum.Parse(cur.GetType(), value);
        o.SetAttribute(attr, v);
        Console.WriteLine("   " + kind + " " + name + "." + attr + ": " + cur + " -> " + o.GetAttribute(attr));
    }

    static bool HmiStep(Project proj, PlcSoftware plc, string cmd, string arg, string[] f, ref bool changed)
    {
        DeviceItem rt;
        switch (cmd)
        {
            case "HMIPROBE":
                HmiProbe(proj);
                return true;
            case "HMIEXPORT":
                {
                    var hmi = GetHmi(proj, out rt);
                    Out = Path.Combine(ScratchDir, arg);
                    foreach (var sub in new[] { "", "hmi", "hmi\\screens", "hmi\\tags" }) Directory.CreateDirectory(Path.Combine(Out, sub));
                    ExportHmi(hmi);
                    Console.WriteLine(File.ReadAllText(Path.Combine(Out, "hmi", "hmi_info.txt")));
                    Console.WriteLine("   HMI export done -> " + Out);
                    return true;
                }
            case "WATCHDEL":
                WatchDel(plc, f[0], f[1]);
                changed = true;
                return true;
            case "HMICONN":
                HmiConn(proj);
                changed = true;
                return true;
            case "HMIIMPORT":
                {
                    var hmi = GetHmi(proj, out rt);
                    var fi = new FileInfo(ProgPath(f[1]));
                    if (!fi.Exists) throw new Exception("file not found " + fi.FullName);
                    IEnumerable<string> names;
                    switch (f[0].ToLowerInvariant())
                    {
                        case "tagtable": names = hmi.TagFolder.TagTables.Import(fi, ImportOptions.Override).Select(x => x.Name); break;
                        case "screen": names = hmi.ScreenFolder.Screens.Import(fi, ImportOptions.Override).Select(x => x.Name); break;
                        case "template": names = hmi.ScreenTemplateFolder.ScreenTemplates.Import(fi, ImportOptions.Override).Select(x => x.Name); break;
                        case "popup": names = hmi.ScreenPopupFolder.ScreenPopups.Import(fi, ImportOptions.Override).Select(x => x.Name); break;
                        case "textlist": names = hmi.TextLists.Import(fi, ImportOptions.Override).Select(x => x.Name); break;
                        case "graphic": names = proj.GetService<Siemens.Engineering.Hmi.Globalization.GraphicsProvider>().Graphics.Import(fi, ImportOptions.Override).Select(x => x.Name); break;
                        case "graphiclist": names = hmi.GraphicLists.Import(fi, ImportOptions.Override).Select(x => x.Name); break;
                        case "connection": names = hmi.Connections.Import(fi, ImportOptions.Override).Select(x => x.Name); break;
                        case "global": hmi.ImportScreenGlobalElements(fi, ImportOptions.Override); names = new[] { "global elements" }; break;
                        default: throw new Exception("unknown import kind " + f[0]);
                    }
                    Console.WriteLine("   imported " + f[0] + ": " + string.Join(", ", names));
                    changed = true;
                    return true;
                }
            case "HMISCRDEL":
                {
                    var hmi = GetHmi(proj, out rt);
                    var s = hmi.ScreenFolder.Screens.Find(f[0]);
                    if (s == null) Console.WriteLine("   not found (ok)"); else { s.Delete(); Console.WriteLine("   deleted screen " + f[0]); changed = true; }
                    return true;
                }
            case "HMISCRREN":
                {
                    var hmi = GetHmi(proj, out rt);
                    var s = hmi.ScreenFolder.Screens.Find(f[0]);
                    if (s == null)
                    {
                        if (hmi.ScreenFolder.Screens.Find(f[1]) != null) { Console.WriteLine("   already renamed"); return true; }
                        throw new Exception("screen not found " + f[0]);
                    }
                    s.SetAttribute("Name", f[1]);
                    Console.WriteLine("   renamed screen " + f[0] + " -> " + s.Name);
                    changed = true;
                    return true;
                }
            case "ATTRSET":
                AttrSet(proj, f[0], f[1], f[2], f[3]);
                changed = true;
                return true;
            case "HMITTDEL":
                {
                    var hmi = GetHmi(proj, out rt);
                    var t = hmi.TagFolder.TagTables.Find(f[0]);
                    if (t == null) Console.WriteLine("   not found (ok)"); else { t.Delete(); Console.WriteLine("   deleted tag table " + f[0]); changed = true; }
                    return true;
                }
        }
        return false;
    }
}
