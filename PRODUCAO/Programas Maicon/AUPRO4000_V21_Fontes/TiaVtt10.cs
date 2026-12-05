using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Collections.Generic;
using Siemens.Engineering;
using Siemens.Engineering.HW;
using Siemens.Engineering.HW.Features;
using Siemens.Engineering.SW;

// TiaTool.exe vtt10del -> backup, record + delete DP slave VTT10_TEMPERATURA (DP 13, GSD VIPI0FB5), compile, save.
// TiaTool.exe vtt10add -> backup, recreate VTT10_TEMPERATURA (DAP + Analog Input (short) slot 1, PROFIBUS_1 addr 13,
//                         DP master system, I 91), in group PROFIBUS DP/Instrumentos PA if possible, compile, save.
partial class Program
{
    const string VttName = "VTT10_TEMPERATURA";
    const string VttDap = "GSD:VIPI0FB5.GSD/DAP";
    const string VttMod = "GSD:VIPI0FB5.GSD/M/0";
    const string VttModName = "Analog Input (short)_1";
    const int VttAddr = 13;
    const int VttIn = 91;

    static string J(string s) { return "\"" + (s ?? "").Replace("\\", "\\\\").Replace("\"", "\\\"").Replace("\r", " ").Replace("\n", " ") + "\""; }

    static string GroupPathOf(Project proj, Device dev)
    {
        foreach (var g in proj.DeviceGroups) { var p = GroupPathRec(g, dev, ""); if (p != null) return p; }
        foreach (var d in proj.UngroupedDevicesGroup.Devices) if (d.Equals(dev)) return "(Ungrouped devices)";
        return "(root)";
    }
    static string GroupPathRec(DeviceUserGroup g, Device dev, string pre)
    {
        string p = pre.Length == 0 ? g.Name : pre + "/" + g.Name;
        foreach (var d in g.Devices) if (d.Equals(dev)) return p;
        foreach (var sg in g.Groups) { var r = GroupPathRec(sg, dev, p); if (r != null) return r; }
        return null;
    }

    static DeviceItem DpInterfaceItem(Device dev)
    {
        foreach (var di in AllItems(dev.DeviceItems).Distinct())
        {
            NetworkInterface ni = null;
            try { ni = di.GetService<NetworkInterface>(); } catch { }
            if (ni != null && ni.InterfaceType == NetType.Profibus) return di;
        }
        return null;
    }

    // compile PLC_1 HW+SW; returns true if saving is acceptable
    static bool CompileAndDecide(DeviceItem cpu, PlcSoftware plc, string[] okIfOnly)
    {
        var errs = new List<string>();
        Action<Siemens.Engineering.Compiler.CompilerResultMessageComposition, string> collect = null;
        collect = (msgs, path) =>
        {
            foreach (var m in msgs)
            {
                string p = path + " > " + m.Path + " : " + m.Description;
                if (m.State == Siemens.Engineering.Compiler.CompilerResultState.Error && m.Messages.Count == 0) errs.Add(p);
                collect(m.Messages, p);
            }
        };
        Console.WriteLine("\n=== COMPILE PLC_1 (HW+SW) ...");
        var r2 = cpu.GetService<Siemens.Engineering.Compiler.ICompilable>().Compile();
        Console.WriteLine("HW+SW compile state=" + r2.State + " errors=" + r2.ErrorCount + " warnings=" + r2.WarningCount);
        PrintMsgs(r2.Messages, "  ", 0); collect(r2.Messages, "");
        var r1 = plc.GetService<Siemens.Engineering.Compiler.ICompilable>().Compile();
        Console.WriteLine("SW compile state=" + r1.State + " errors=" + r1.ErrorCount + " warnings=" + r1.WarningCount);
        PrintMsgs(r1.Messages, "  ", 0); collect(r1.Messages, "");
        if (r1.ErrorCount == 0 && r2.ErrorCount == 0) return true;
        Console.WriteLine("Error leaves:"); foreach (var e in errs) Console.WriteLine("  E: " + e);
        if (okIfOnly != null && errs.Count > 0 && errs.All(e => okIfOnly.Any(k => e.IndexOf(k, StringComparison.OrdinalIgnoreCase) >= 0)))
        { Console.WriteLine("All errors relate to the removed device -> save allowed."); return true; }
        return false;
    }

    static int Vtt10Del(Project proj)
    {
        DeviceItem cpu; var plc = GetPlc(proj, out cpu);
        if (plc == null) { Console.WriteLine("ERROR: PLC_1 not found. No changes."); return 4; }
        var cands = AllDevices(proj).Distinct().Where(d => AllItems(d.DeviceItems).Any(i => i.Name == VttName && A(i, "TypeIdentifier") == VttDap)).ToList();
        if (cands.Count != 1) { Console.WriteLine("ERROR: expected 1 device with DAP " + VttName + " (" + VttDap + "), found " + cands.Count + ". No changes."); return 4; }
        var dev = cands[0];
        var dap = AllItems(dev.DeviceItems).First(i => i.Name == VttName && A(i, "TypeIdentifier") == VttDap);
        var dpItem = DpInterfaceItem(dev);
        var ni = dpItem == null ? null : dpItem.GetService<NetworkInterface>();
        var node = ni == null ? null : ni.Nodes.FirstOrDefault();
        string addr = node == null ? "?" : A(node, "Address");
        if (addr != VttAddr.ToString()) { Console.WriteLine("ERROR: DP address is '" + addr + "', expected " + VttAddr + ". No changes."); return 4; }
        string subnet = node.ConnectedSubnet == null ? "" : node.ConnectedSubnet.Name;
        var con = ni.IoConnectors.FirstOrDefault();
        string ms = con == null || con.ConnectedToIoSystem == null ? "" : con.ConnectedToIoSystem.Name;
        string msNum = con == null || con.ConnectedToIoSystem == null ? "" : A(con.ConnectedToIoSystem, "Number");
        string grp = GroupPathOf(proj, dev);
        Console.WriteLine("Found device '" + dev.Name + "' item '" + dap.Name + "' DP " + addr + " subnet " + subnet + " master system " + ms + " group " + grp);

        // record
        var sb = new StringBuilder();
        sb.AppendLine("{");
        sb.AppendLine("  \"recordedAt\": " + J(DateTime.Now.ToString("s")) + ",");
        sb.AppendLine("  \"deviceName\": " + J(dev.Name) + ",");
        sb.AppendLine("  \"deviceTypeIdentifier\": " + J(A(dev, "TypeIdentifier")) + ",");
        sb.AppendLine("  \"deviceGroupPath\": " + J(grp) + ",");
        sb.AppendLine("  \"headItemName\": " + J(dap.Name) + ",");
        sb.AppendLine("  \"headTypeIdentifier\": " + J(A(dap, "TypeIdentifier")) + ",");
        sb.AppendLine("  \"dpAddress\": " + addr + ",");
        sb.AppendLine("  \"subnet\": " + J(subnet) + ",");
        sb.AppendLine("  \"masterSystem\": " + J(ms) + ",");
        sb.AppendLine("  \"masterSystemNumber\": " + J(msNum) + ",");
        sb.AppendLine("  \"items\": [");
        var items = AllItems(dev.DeviceItems).Distinct().ToList();
        for (int k = 0; k < items.Count; k++)
        {
            var it = items[k];
            var addrs = new List<string>();
            try { foreach (Address a in it.Addresses) addrs.Add("{\"io\": " + J(a.IoType.ToString()) + ", \"start\": " + a.StartAddress + ", \"lengthBits\": " + a.Length + "}"); } catch { }
            sb.AppendLine("    {\"name\": " + J(it.Name) + ", \"position\": " + it.PositionNumber + ", \"typeIdentifier\": " + J(A(it, "TypeIdentifier")) +
                ", \"addresses\": [" + string.Join(", ", addrs) + "], \"attributes\": " + J(DumpAttrs(it)) + "}" + (k < items.Count - 1 ? "," : ""));
        }
        sb.AppendLine("  ],");
        sb.AppendLine("  \"nodeAttributes\": " + J(node == null ? "" : DumpAttrs(node)));
        sb.AppendLine("}");
        string recFile = Path.Combine(ScratchDir, "vtt10_settings.json");
        File.WriteAllText(recFile, sb.ToString(), new UTF8Encoding(false));
        Console.WriteLine("Settings recorded: " + recFile);
        Console.Write(sb.ToString());

        if (!Backup(proj, "antes-remover-VTT10")) return 3;

        Console.WriteLine("\n=== DELETE " + dev.Name);
        try { dev.Delete(); Console.WriteLine("DEVICE DELETED."); }
        catch (Exception ex) { Console.WriteLine("ERROR deleting device: " + ex.Message + ". NOT SAVED."); return 5; }
        Console.WriteLine("Remaining devices: " + string.Join(", ", AllDevices(proj).Distinct().Select(d => d.Name)));

        if (CompileAndDecide(cpu, plc, new[] { "VTT10", "TEMP_REAL", "ST_VTT10", "%ID91", "%IB95" })) { proj.Save(); Console.WriteLine("PROJECT SAVED."); return 0; }
        Console.WriteLine("NOT SAVED (compile errors not related only to the removed device).");
        return 5;
    }

    static int Vtt10Add(Project proj)
    {
        int problems = 0;
        DeviceItem cpu; var plc = GetPlc(proj, out cpu);
        if (plc == null) { Console.WriteLine("ERROR: PLC_1 not found. No changes."); return 4; }
        if (AllDevices(proj).Any(d => d.Name == VttName || AllItems(d.DeviceItems).Any(i => i.Name == VttName)))
        { Console.WriteLine("ERROR: a device/item named " + VttName + " already exists. No changes."); return 4; }
        var pb = proj.Subnets.FirstOrDefault(s => s.Name == "PROFIBUS_1");
        if (pb == null) { Console.WriteLine("ERROR: subnet PROFIBUS_1 not found. No changes."); return 4; }
        var dpms = pb.IoSystems.FirstOrDefault();
        if (dpms == null) { Console.WriteLine("ERROR: no DP master system on PROFIBUS_1. No changes."); return 4; }
        Console.WriteLine("Master system: " + dpms.Name);

        if (!Backup(proj, "antes-recriar-VTT10")) return 3;

        Console.WriteLine("\n=== CREATE " + VttName);
        Device dev = null;
        DeviceUserGroup grp = null;
        try { var dp = proj.DeviceGroups.Find("PROFIBUS DP"); if (dp != null) grp = dp.Groups.Find("Instrumentos PA"); } catch { }
        string dapType = VttDap;
        Func<string, Device> create = t =>
        {
            if (grp != null)
            {
                try { var d = grp.Devices.CreateWithItem(t, VttName, VttName); Console.WriteLine("Created in group PROFIBUS DP/Instrumentos PA"); return d; }
                catch (Exception ex) { Console.WriteLine("Create in group failed: " + ex.Message.Split('\n')[0] + " -> trying root"); }
            }
            var r = proj.Devices.CreateWithItem(t, VttName, VttName); Console.WriteLine("Created at project root (drag it into PROFIBUS DP/Instrumentos PA)"); return r;
        };
        try { dev = create(dapType); }
        catch (Exception ex)
        {
            Console.WriteLine("CreateWithItem(" + dapType + ") failed: " + ex.Message.Split('\n')[0]);
            Console.WriteLine("Catalog entries for VIPI0FB5:");
            try { foreach (var ce in TiaRef.HardwareCatalog.Find("VIPI0FB5")) Console.WriteLine("  " + ce.CatalogPath + " | " + ce.TypeIdentifier); } catch (Exception e2) { Console.WriteLine("  catalog err " + e2.Message.Split('\n')[0]); }
            Console.WriteLine("ERROR: device not created (is the GSD installed?). Backup made, nothing changed.");
            return 6;
        }
        DumpTree(dev.DeviceItems, "  ");

        problems += ConfigureVtt(dev, pb, dpms);
        return FinishVtt(proj, cpu, plc, problems);
    }

    static int FinishVtt(Project proj, DeviceItem cpu, PlcSoftware plc, int problems)
    {
        bool compileOk = CompileAndDecide(cpu, plc, null);
        Console.WriteLine("Problems: " + problems);
        if (problems == 0 && compileOk) { proj.Save(); Console.WriteLine("PROJECT SAVED."); return 0; }
        Console.WriteLine("NOT SAVED (" + (problems > 0 ? problems + " step(s) failed" : "compile errors") + "). Changes remain only in the open TIA session (unsaved).");
        return 5;
    }

    static string Inner(Exception ex)
    {
        var sb = new StringBuilder(ex.Message.Split('\n')[0]);
        for (var e = ex.InnerException; e != null; e = e.InnerException) sb.Append(" | INNER: " + e.Message.Split('\n')[0]);
        return sb.ToString();
    }

    // plug module into Rack_0 slot 1, set I91, set DP address 13, connect to DP master system. Returns # failed steps.
    static int ConfigureVtt(Device dev, Subnet pb, IoSystem dpms)
    {
        int problems = 0;
        // module in slot 1 of Rack_0
        DeviceItem mod = AllItems(dev.DeviceItems).Distinct().FirstOrDefault(i => A(i, "TypeIdentifier") == VttMod);
        if (mod == null)
        {
            DeviceItem rack = dev.DeviceItems.FirstOrDefault(i => A(i, "TypeIdentifier").EndsWith("/R"));
            if (rack == null) { problems++; Console.WriteLine("MODULE PLUG FAILED: Rack_0 not found"); }
            else
            {
                try
                {
                    bool can = rack.CanPlugNew(VttMod, VttModName, 1);
                    Console.WriteLine("CanPlugNew(" + VttMod + ", slot 1) on " + rack.Name + " = " + can);
                    mod = rack.PlugNew(VttMod, VttModName, 1);
                    Console.WriteLine("Module plugged: " + mod.Name + " @" + mod.PositionNumber);
                }
                catch (Exception ex) { problems++; Console.WriteLine("MODULE PLUG FAILED: " + Inner(ex)); }
            }
        }
        else Console.WriteLine("Module already present: " + mod.Name + " @" + mod.PositionNumber);

        // input address
        if (mod != null)
        {
            bool sawIn = false;
            foreach (Address a in mod.Addresses)
            {
                if (a.IoType != AddressIoType.Input) continue;
                sawIn = true;
                try
                {
                    if (a.StartAddress != VttIn) a.StartAddress = VttIn;
                    int lenB = a.Length / 8;
                    Console.WriteLine("Input address: I" + a.StartAddress + ".." + (a.StartAddress + lenB - 1) + " (" + a.Length + " bit)");
                    if (a.StartAddress != VttIn) { problems++; Console.WriteLine("INPUT START NOT " + VttIn); }
                }
                catch (Exception ex) { problems++; Console.WriteLine("SET INPUT " + VttIn + " FAILED: " + Inner(ex)); }
            }
            if (!sawIn) { problems++; Console.WriteLine("MODULE HAS NO INPUT ADDRESS"); }
        }

        // network
        NetworkInterface ni = null; Node node = null;
        try
        {
            var dpItem = DpInterfaceItem(dev);
            ni = dpItem.GetService<NetworkInterface>();
            node = ni.Nodes.First();
            if (node.ConnectedSubnet == null) node.ConnectToSubnet(pb);
        }
        catch (Exception ex) { problems++; Console.WriteLine("SUBNET ERROR: " + Inner(ex)); }
        if (node != null)
        {
            try
            {
                object cur = node.GetAttribute("Address");
                Console.WriteLine("Current DP address " + cur + " (" + (cur == null ? "null" : cur.GetType().FullName) + ")");
                node.SetAttribute("Address", Convert.ChangeType(VttAddr, cur != null ? cur.GetType() : typeof(int)));
                Console.WriteLine("DP address now " + A(node, "Address"));
                if (A(node, "Address") != VttAddr.ToString()) { problems++; Console.WriteLine("DP ADDRESS NOT " + VttAddr); }
            }
            catch (Exception ex) { problems++; Console.WriteLine("SET DP ADDRESS FAILED: " + Inner(ex)); }
        }
        if (ni != null)
        {
            try
            {
                var con = ni.IoConnectors.First();
                if (con.ConnectedToIoSystem == null) con.ConnectToIoSystem(dpms);
                Console.WriteLine("Master system: " + (con.ConnectedToIoSystem == null ? "-" : con.ConnectedToIoSystem.Name));
                if (con.ConnectedToIoSystem == null) problems++;
            }
            catch (Exception ex) { problems++; Console.WriteLine("CONNECT TO MASTER SYSTEM FAILED: " + Inner(ex)); }
        }
        DumpTree(dev.DeviceItems, "  ");
        return problems;
    }

    static int Vtt10Fix(Project proj)
    {
        DeviceItem cpu; var plc = GetPlc(proj, out cpu);
        if (plc == null) { Console.WriteLine("ERROR: PLC_1 not found. No changes."); return 4; }
        var cands = AllDevices(proj).Distinct().Where(d => AllItems(d.DeviceItems).Any(i => i.Name == VttName && A(i, "TypeIdentifier") == VttDap)).ToList();
        if (cands.Count != 1) { Console.WriteLine("ERROR: expected 1 device " + VttName + ", found " + cands.Count + ". No changes."); return 4; }
        var dev = cands[0];
        Console.WriteLine("Device '" + dev.Name + "' group " + GroupPathOf(proj, dev));
        var pb = proj.Subnets.FirstOrDefault(s => s.Name == "PROFIBUS_1");
        if (pb == null) { Console.WriteLine("ERROR: subnet PROFIBUS_1 not found. No changes."); return 4; }
        var dpms = pb.IoSystems.FirstOrDefault();
        if (dpms == null) { Console.WriteLine("ERROR: no DP master system on PROFIBUS_1. No changes."); return 4; }
        Console.WriteLine("Master system: " + dpms.Name);
        foreach (var n in pb.Nodes)
            if (A(n, "Address") == VttAddr.ToString()) { Console.WriteLine("ERROR: address " + VttAddr + " already used on PROFIBUS_1. No changes."); return 4; }

        try { if (proj.IsModified) { Console.WriteLine("ERROR: project has unsaved changes. Not touching it. No changes."); return 3; } } catch (Exception ex) { Console.WriteLine("IsModified check unavailable: " + Inner(ex)); }
        if (!Backup(proj, "antes-corrigir-VTT10")) return 3;

        Console.WriteLine("\n=== FIX " + VttName);
        int problems = ConfigureVtt(dev, pb, dpms);
        return FinishVtt(proj, cpu, plc, problems);
    }
}
