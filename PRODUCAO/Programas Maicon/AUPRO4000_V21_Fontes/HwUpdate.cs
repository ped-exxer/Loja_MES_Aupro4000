using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Collections.Generic;

// HwUpdate.exe test   -> headless TIA, throwaway project in scratchpad, tries everything, deletes it.
// HwUpdate.exe backup -> attach to AUPRO4000_V21, archive only.
// HwUpdate.exe apply  -> attach to AUPRO4000_V21, backup (mandatory), add VTT10 + 2x G120 DP, compile, save if no errors.
// Never downloads, never closes TIA/project.
class Program
{
    const string ApiDir = @"C:\Program Files\Siemens\Automation\Portal V21\PublicAPI\V21\net48";
    const string ProjFile = "AUPRO4000_V21.ap21";
    const string ScratchDir = @"C:\Users\maicon.pasin\AppData\Local\Temp\claude\s\073828132975\scratchpad";

    const string VttDap = "GSD:VIPI0FB5.GSD/DAP";
    const string VttAiShort = "GSD:VIPI0FB5.GSD/M/0";
    const string G120Dap = "GSD:SI05817B.GSD/DAP";
    const string G120Tel1 = "GSD:SI05817B.GSD/M/1";

    static int Main(string[] args)
    {
        AppDomain.CurrentDomain.AssemblyResolve += (s, e) =>
        {
            string name = new AssemblyName(e.Name).Name + ".dll";
            string p = Path.Combine(ApiDir, name);
            return File.Exists(p) ? Assembly.LoadFrom(p) : null;
        };
        string mode = args.Length > 0 ? args[0] : "";
        if (mode == "test") return Test();
        if (mode == "backup" || mode == "apply") return Apply(mode == "apply");
        Console.WriteLine("usage: HwUpdate test|backup|apply");
        return 9;
    }

    static string A(Siemens.Engineering.IEngineeringObject o, string n)
    {
        try { var v = o.GetAttribute(n); return v == null ? "null" : v.ToString(); } catch { return "?"; }
    }

    static Siemens.Engineering.HW.DeviceItem FindRack(Siemens.Engineering.HW.Device d)
    {
        foreach (var di in d.DeviceItems)
        {
            string t = A(di, "TypeIdentifier");
            if (t.EndsWith("/R") || t.StartsWith("System:Rack")) return di;
        }
        return d.DeviceItems.First();
    }

    static Siemens.Engineering.HW.DeviceItem FindDap(Siemens.Engineering.HW.Device d)
    {
        foreach (var di in d.DeviceItems)
            if (A(di, "TypeIdentifier").EndsWith("/DAP")) return di;
        return null;
    }

    static void PrintAddresses(Siemens.Engineering.HW.Device d)
    {
        foreach (var di in d.DeviceItems) PrintAddr(di, "    ");
    }
    static void PrintAddr(Siemens.Engineering.HW.DeviceItem di, string ind)
    {
        Console.WriteLine(ind + "[" + di.PositionNumber + "] " + di.Name + " (" + A(di, "TypeIdentifier") + ")");
        try
        {
            foreach (var ad in di.Addresses)
                Console.WriteLine(ind + "    ADDR " + ad.IoType + " start=" + ad.StartAddress + " len=" + ad.Length);
        }
        catch (Exception ex) { Console.WriteLine(ind + "    <addr err " + ex.Message + ">"); }
        foreach (var s in di.DeviceItems) PrintAddr(s, ind + "  ");
    }

    static void ConnectDp(Siemens.Engineering.HW.Device d, Siemens.Engineering.HW.Subnet subnet, Siemens.Engineering.HW.IoSystem ios, int addr)
    {
        var dap = FindDap(d);
        var ni = dap.GetService<Siemens.Engineering.HW.Features.NetworkInterface>();
        var node = ni.Nodes.First();
        if (node.ConnectedSubnet == null) node.ConnectToSubnet(subnet);
        object cur = node.GetAttribute("Address");
        Console.WriteLine("    node " + node.Name + " current Address=" + cur + " (" + (cur == null ? "null" : cur.GetType().Name) + ")");
        node.SetAttribute("Address", Convert.ChangeType(addr, cur != null ? cur.GetType() : typeof(int)));
        var con = ni.IoConnectors.First();
        if (con.ConnectedToIoSystem == null) con.ConnectToIoSystem(ios);
        Console.WriteLine("    -> subnet=" + node.ConnectedSubnet.Name + " addr=" + node.GetAttribute("Address") + " iosystem=" + (con.ConnectedToIoSystem != null ? con.ConnectedToIoSystem.Name : "(none)"));
    }

    static void PlugModule(Siemens.Engineering.HW.Device d, string typeId, string name, int[] slots)
    {
        var rack = FindRack(d);
        foreach (var it in d.DeviceItems) Console.WriteLine("    existing item [" + it.PositionNumber + "] " + it.Name + " " + A(it, "TypeIdentifier"));
        foreach (int s in slots)
        {
            bool can = false;
            try { can = rack.CanPlugNew(typeId, name, s); } catch (Exception ex) { Console.WriteLine("    CanPlugNew slot " + s + " err " + ex.Message); }
            Console.WriteLine("    CanPlugNew(" + typeId + ", slot " + s + ") = " + can);
            if (can)
            {
                var m = rack.PlugNew(typeId, name, s);
                Console.WriteLine("    plugged " + m.Name + " at slot " + m.PositionNumber);
                return;
            }
        }
        throw new Exception("No slot accepted module " + typeId);
    }

    // Adds the three slaves. Returns list of created devices.
    static List<Siemens.Engineering.HW.Device> AddSlaves(Siemens.Engineering.Project proj, Siemens.Engineering.HW.Subnet subnet, Siemens.Engineering.HW.IoSystem ios)
    {
        var created = new List<Siemens.Engineering.HW.Device>();
        var specs = new[] {
            new { Dap = VttDap, Item = "VTT10_TEMPERATURA", Dev = "GSD device_5", Addr = 13, Mod = VttAiShort, ModName = "Analog Input (short)_1" },
            new { Dap = G120Dap, Item = "FY102", Dev = "GSD device_6", Addr = 3, Mod = G120Tel1, ModName = "Standard telegram 1, PZD-2/2_1" },
            new { Dap = G120Dap, Item = "FY105", Dev = "GSD device_7", Addr = 4, Mod = G120Tel1, ModName = "Standard telegram 1, PZD-2/2_1" },
        };
        foreach (var sp in specs)
        {
            Console.WriteLine("\n--- creating " + sp.Item + " (" + sp.Dap + ") addr " + sp.Addr);
            var existingDevNames = new HashSet<string>(AllDevices(proj).Select(x => x.Name));
            string devName = sp.Dev;
            int k = 5;
            while (existingDevNames.Contains(devName)) devName = "GSD device_" + (++k);
            var d = proj.Devices.CreateWithItem(sp.Dap, sp.Item, devName);
            Console.WriteLine("    device '" + d.Name + "' created, IsGsd=" + d.IsGsd);
            created.Add(d);
            ConnectDp(d, subnet, ios, sp.Addr);
            PlugModule(d, sp.Mod, sp.ModName, new[] { 1, 2, 3, 4, 0 });
            PrintAddresses(d);
        }
        return created;
    }

    static IEnumerable<Siemens.Engineering.HW.Device> AllDevices(Siemens.Engineering.Project proj)
    {
        foreach (var d in proj.Devices) yield return d;
        foreach (var d in proj.UngroupedDevicesGroup.Devices) yield return d;
        foreach (var g in proj.DeviceGroups) foreach (var d in GroupDevices(g)) yield return d;
    }
    static IEnumerable<Siemens.Engineering.HW.Device> GroupDevices(Siemens.Engineering.HW.DeviceUserGroup g)
    {
        foreach (var d in g.Devices) yield return d;
        foreach (var sg in g.Groups) foreach (var d in GroupDevices(sg)) yield return d;
    }

    static Siemens.Engineering.HW.DeviceItem FindItem(Siemens.Engineering.HW.DeviceItemComposition items, Func<Siemens.Engineering.HW.DeviceItem, bool> pred)
    {
        foreach (var di in items)
        {
            if (pred(di)) return di;
            var r = FindItem(di.DeviceItems, pred);
            if (r != null) return r;
        }
        return null;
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

    static Siemens.Engineering.Compiler.CompilerResult Compile(Siemens.Engineering.HW.Device plcDev)
    {
        var plc = FindItem(plcDev.DeviceItems, di => di.Classification == Siemens.Engineering.HW.DeviceItemClassifications.CPU);
        Siemens.Engineering.Compiler.ICompilable comp = plc != null ? plc.GetService<Siemens.Engineering.Compiler.ICompilable>() : null;
        if (comp == null) comp = plcDev.GetService<Siemens.Engineering.Compiler.ICompilable>();
        if (comp == null) { Console.WriteLine("No ICompilable service found"); return null; }
        Console.WriteLine("\n=== COMPILE (" + (plc != null ? plc.Name : plcDev.Name) + ") ...");
        var res = comp.Compile();
        Console.WriteLine("Compile state=" + res.State + " errors=" + res.ErrorCount + " warnings=" + res.WarningCount);
        PrintMsgs(res.Messages, "  ", 0);
        return res;
    }

    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
    static int Test()
    {
        Siemens.Engineering.TiaPortal tia = null;
        Siemens.Engineering.Project proj = null;
        string dir = Path.Combine(ScratchDir, "tmpproj_" + DateTime.Now.ToString("HHmmss"));
        try
        {
            Directory.CreateDirectory(dir);
            Console.WriteLine("Starting headless TIA...");
            tia = new Siemens.Engineering.TiaPortal(Siemens.Engineering.TiaPortalMode.WithoutUserInterface);
            proj = tia.Projects.Create(new DirectoryInfo(dir), "HwTest");
            Console.WriteLine("Temp project created in " + dir);

            // Native catalog test for the G120 CU240E-2 DP (no Startdrive)
            foreach (var ti in new[] { "OrderNumber:6SL3244-0BB12-1PA1/4.7.10", "OrderNumber:6SL3 244-0BB12-1PA1/4.7.10", "OrderNumber:6SL3 244-0BB12-1PA1/V4.7", "OrderNumber:6SL3 244-0BB12-1PA1/4.7.13", "OrderNumber:6SL3 244-0BB12-1PA1/4.7.6", "OrderNumber:6SL3 244-0BB12-1PA1/V4.7.10" })
            {
                try { var d = proj.Devices.CreateWithItem(ti, "drv", "drvdev"); Console.WriteLine("NATIVE OK: " + ti + " -> " + d.Name); d.Delete(); }
                catch (Exception ex) { Console.WriteLine("NATIVE FAIL: " + ti + " : " + ex.Message.Split('\n')[0]); }
            }

            var plcDev = proj.Devices.CreateWithItem("OrderNumber:6ES7 215-1AG40-0XB0/V4.7", "PLC_1", "S7-1200 station_1");
            var rack = FindRack(plcDev);
            var cm = rack.PlugNew("OrderNumber:6GK7 243-5DX30-0XE0/V1.3", "CM 1243-5", 101);
            var dpIf = FindItem(cm.DeviceItems, di => di.GetService<Siemens.Engineering.HW.Features.NetworkInterface>() != null);
            var ni = dpIf.GetService<Siemens.Engineering.HW.Features.NetworkInterface>();
            var subnet = ni.Nodes.First().CreateAndConnectToSubnet("PROFIBUS_1");
            try { subnet.SetAttribute("TransmissionSpeed", Enum.Parse(subnet.GetAttribute("TransmissionSpeed").GetType(), "Baud45450")); Console.WriteLine("Subnet speed set to 45.45k"); }
            catch (Exception ex) { Console.WriteLine("speed set failed: " + ex.Message); }
            var ios = ni.IoControllers.First().CreateIoSystem("DP-Mastersystem");
            Console.WriteLine("Master: CM addr=" + ni.Nodes.First().GetAttribute("Address") + " subnet=" + subnet.Name + " ios=" + ios.Name);

            AddSlaves(proj, subnet, ios);
            Compile(plcDev);
            return 0;
        }
        catch (Exception ex)
        {
            Console.WriteLine("ERROR: " + ex.GetType().FullName + ": " + ex.Message);
            if (ex.InnerException != null) Console.WriteLine("INNER: " + ex.InnerException.Message);
            return 1;
        }
        finally
        {
            try { if (proj != null) proj.Close(); } catch (Exception ex) { Console.WriteLine("close err " + ex.Message); }
            if (tia != null) tia.Dispose();
            try { Directory.Delete(dir, true); Console.WriteLine("Temp project deleted."); } catch (Exception ex) { Console.WriteLine("delete temp err " + ex.Message); }
        }
    }

    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
    static int Apply(bool doChanges)
    {
        Siemens.Engineering.TiaPortal tia = null;
        try
        {
            var target = Siemens.Engineering.TiaPortal.GetProcesses().FirstOrDefault(p => p.ProjectPath != null && p.ProjectPath.FullName.EndsWith(ProjFile, StringComparison.OrdinalIgnoreCase));
            if (target == null) { Console.WriteLine("ERROR: TIA process with project not found"); return 2; }
            tia = target.Attach();
            var proj = tia.Projects.First();
            Console.WriteLine("Attached to " + proj.Path.FullName);

            // 1. BACKUP
            var projDir = proj.Path.Directory;
            string bkName = "AUPRO4000_V21_backup_" + DateTime.Now.ToString("yyyyMMdd_HHmm") + "_antes-drives-VTT10.zap21";
            Console.WriteLine("Archiving to " + Path.Combine(projDir.FullName, bkName) + " ...");
            // TIA refuses to archive into the project directory itself: archive to an empty staging dir, then move the file in.
            var stage = new DirectoryInfo(Path.Combine(ScratchDir, "bkstage_" + DateTime.Now.ToString("HHmmss")));
            stage.Create();
            proj.Archive(stage, bkName, Siemens.Engineering.ProjectArchivationMode.Compressed);
            var produced = stage.GetFiles().OrderByDescending(f => f.Length).FirstOrDefault();
            if (produced == null || produced.Length == 0) { Console.WriteLine("BACKUP FAILED - archive not produced. No changes made."); return 3; }
            Console.WriteLine("Archive produced: " + produced.FullName + " size=" + produced.Length);
            string dest = Path.Combine(projDir.FullName, produced.Name);
            File.Copy(produced.FullName, dest, false);
            var bk = new FileInfo(dest);
            if (bk.Exists && bk.Length == produced.Length) { produced.Delete(); stage.Delete(); }
            if (!bk.Exists || bk.Length == 0) { Console.WriteLine("BACKUP FAILED - no changes made."); return 3; }
            Console.WriteLine("BACKUP OK: " + bk.FullName + " size=" + bk.Length);
            if (!doChanges) return 0;

            // 2. locate existing master system (no changes to it)
            var subnet = proj.Subnets.First(s => s.Name == "PROFIBUS_1");
            var ios = subnet.IoSystems.First(i => i.Name == "DP-Mastersystem");
            Console.WriteLine("Subnet " + subnet.Name + " speed=" + subnet.GetAttribute("TransmissionSpeed") + " ios=" + ios.Name);
            var used = subnet.Nodes.Select(n => Convert.ToInt32(n.GetAttribute("Address"))).ToList();
            Console.WriteLine("Used DP addresses: " + string.Join(",", used));
            foreach (var a in new[] { 3, 4, 13 }) if (used.Contains(a)) { Console.WriteLine("ADDRESS " + a + " ALREADY USED - abort, no changes."); return 4; }
            foreach (var d in AllDevices(proj))
                foreach (var di in d.DeviceItems)
                    if (di.Name == "VTT10_TEMPERATURA" || di.Name == "FY102" || di.Name == "FY105") { Console.WriteLine("Item " + di.Name + " already exists - abort."); return 4; }

            AddSlaves(proj, subnet, ios);
            Console.WriteLine("Subnet speed after: " + subnet.GetAttribute("TransmissionSpeed"));

            var plcDev = AllDevices(proj).First(d => d.Name == "S7-1200 station_1");
            var res = Compile(plcDev);
            if (res != null && res.ErrorCount == 0)
            {
                proj.Save();
                Console.WriteLine("PROJECT SAVED.");
            }
            else Console.WriteLine("NOT SAVED (compile errors or no compile result).");
            return 0;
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
}

