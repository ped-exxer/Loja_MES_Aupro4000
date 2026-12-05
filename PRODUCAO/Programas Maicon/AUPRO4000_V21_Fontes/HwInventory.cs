using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Collections.Generic;

// READ-ONLY hardware/network inventory of an already-open TIA V21 project (attach, no save/compile/close).
class Program
{
    const string ApiDir = @"C:\Program Files\Siemens\Automation\Portal V21\PublicAPI\V21\net48";
    const string ProjFile = "AUPRO4000_V21.ap21";

    static int Main(string[] args)
    {
        AppDomain.CurrentDomain.AssemblyResolve += (s, e) =>
        {
            string name = new AssemblyName(e.Name).Name + ".dll";
            string p = Path.Combine(ApiDir, name);
            return File.Exists(p) ? Assembly.LoadFrom(p) : null;
        };
        return Run();
    }

    static string Attr(Siemens.Engineering.IEngineeringObject o, string n)
    {
        try { var v = o.GetAttribute(n); return v == null ? "null" : v.ToString(); }
        catch { return null; }
    }

    static void DumpAll(Siemens.Engineering.IEngineeringObject o, string ind)
    {
        try
        {
            foreach (var ai in o.GetAttributeInfos())
            {
                string v;
                try { var x = o.GetAttribute(ai.Name); v = x == null ? "null" : x.ToString(); }
                catch (Exception ex) { v = "<err " + ex.GetType().Name + ">"; }
                if (v.Length > 120) v = v.Substring(0, 120) + "...";
                Console.WriteLine(ind + ai.Name + " = " + v);
            }
        }
        catch (Exception ex) { Console.WriteLine(ind + "<GetAttributeInfos error: " + ex.Message + ">"); }
    }


    static void DumpItem(Siemens.Engineering.HW.DeviceItem di, string ind)
    {
        Console.WriteLine(ind + "- [" + di.PositionNumber + "] " + di.Name + " | " + Attr(di, "TypeIdentifier")
            + " | OrderNumber=" + Attr(di, "OrderNumber") + " FW=" + Attr(di, "FirmwareVersion")
            + " | Class=" + di.Classification + (di.IsBuiltIn ? " builtIn" : "") + (di.IsPlugged ? "" : " UNPLUGGED"));
        try
        {
            var ni = di.GetService<Siemens.Engineering.HW.Features.NetworkInterface>();
            if (ni != null)
            {
                Console.WriteLine(ind + "    NetworkInterface: type=" + ni.InterfaceType + " mode=" + ni.InterfaceOperatingMode);
                foreach (var n in ni.Nodes)
                {
                    Console.WriteLine(ind + "    Node " + n.Name + " subnet=" + (n.ConnectedSubnet != null ? n.ConnectedSubnet.Name : "(none)"));
                    DumpAll(n, ind + "        ");
                }
                foreach (var c in ni.IoControllers)
                    Console.WriteLine(ind + "    IoController " + Attr(c, "Name") + " -> IoSystem=" + (c.IoSystem != null ? c.IoSystem.Name + " #" + c.IoSystem.Number : "(none)"));
                foreach (var c in ni.IoConnectors)
                    Console.WriteLine(ind + "    IoConnector " + Attr(c, "Name") + " -> ConnectedToIoSystem=" + (c.ConnectedToIoSystem != null ? c.ConnectedToIoSystem.Name : "(none)")
                        + " DeviceNumber=" + Attr(c, "PnDeviceNumber") + "/" + Attr(c, "DeviceNumber"));
            }
        }
        catch (Exception ex) { Console.WriteLine(ind + "    <NI error: " + ex.Message + ">"); }
        foreach (var sub in di.DeviceItems) DumpItem(sub, ind + "  ");
    }

    static void DumpDevice(Siemens.Engineering.HW.Device d, string where)
    {
        Console.WriteLine("DEVICE '" + d.Name + "' (" + where + ") Type=" + Attr(d, "TypeIdentifier") + " IsGsd=" + d.IsGsd);
        foreach (var di in d.DeviceItems) DumpItem(di, "  ");
        try { foreach (var u in d.UnpluggedItems) Console.WriteLine("  UNPLUGGED " + Attr(u, "Name") + " " + Attr(u, "TypeIdentifier")); } catch { }
    }

    static void DumpGroup(Siemens.Engineering.HW.DeviceUserGroup g, string path)
    {
        string p = path + "/" + g.Name;
        foreach (var d in g.Devices) DumpDevice(d, "group " + p);
        foreach (var sg in g.Groups) DumpGroup(sg, p);
    }

    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
    static int Run()
    {
        Siemens.Engineering.TiaPortal tia = null;
        try
        {
            var procs = Siemens.Engineering.TiaPortal.GetProcesses();
            Siemens.Engineering.TiaPortalProcess target = null;
            foreach (var p in procs)
            {
                string pp = p.ProjectPath != null ? p.ProjectPath.FullName : "(none)";
                Console.WriteLine("PID " + p.Id + " mode=" + p.Mode + " project=" + pp);
                if (pp.EndsWith(ProjFile, StringComparison.OrdinalIgnoreCase)) target = p;
            }
            if (target == null) { Console.WriteLine("ERROR: no process with project " + ProjFile); return 2; }
            Console.WriteLine("Attaching to PID " + target.Id + " ...");
            tia = target.Attach();
            Console.WriteLine("Attached. Projects=" + tia.Projects.Count);
            var proj = tia.Projects.First();
            Console.WriteLine("Project: " + proj.Name + " path=" + proj.Path.FullName);

            Console.WriteLine("\n===== DEVICES (project.Devices) =====");
            foreach (var d in proj.Devices) DumpDevice(d, "root");
            Console.WriteLine("\n===== DEVICE USER GROUPS =====");
            foreach (var g in proj.DeviceGroups) DumpGroup(g, "");
            Console.WriteLine("\n===== UNGROUPED DEVICES =====");
            foreach (var d in proj.UngroupedDevicesGroup.Devices) DumpDevice(d, "ungrouped");

            Console.WriteLine("\n===== SUBNETS =====");
            foreach (var s in proj.Subnets)
            {
                Console.WriteLine("SUBNET '" + s.Name + "' NetType=" + s.NetType + " Type=" + s.TypeIdentifier);
                DumpAll(s, "    ");
                foreach (var n in s.Nodes) Console.WriteLine("    node: " + n.Name + " addr=" + (Attr(n, "Address") ?? Attr(n, "PbAddress")));
                foreach (var io in s.IoSystems)
                {
                    Console.WriteLine("    IoSystem '" + io.Name + "' #" + io.Number);
                    DumpAll(io, "        ");
                    foreach (var c in io.ConnectedIoDevices) Console.WriteLine("        connected IoConnector: " + Attr(c, "Name") + " (parent " + Attr((Siemens.Engineering.IEngineeringObject)c.Parent, "Name") + ")");
                }
            }
            Console.WriteLine("\nDONE");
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
            // Dispose on an attached instance only detaches the Openness session; the TIA UI process and project stay open.
            if (tia != null) { tia.Dispose(); Console.WriteLine("Detached."); }
        }
    }
}
