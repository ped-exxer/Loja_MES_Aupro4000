using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Collections.Generic;
using Siemens.Engineering;
using Siemens.Engineering.HW;
using Siemens.Engineering.HW.Features;
using Siemens.Engineering.SW;
using Siemens.Engineering.SW.Tags;

// Extra plan steps (TiaTool.exe plan <file>):
//   MODCHECK                               fails (and so stops the plan) if the project has unsaved changes
//   NOHMICOMPILE                           plan flag: compile only PLC_1 (do not touch/compile HMI_1)
//   SYSCONST                               read-only: list PLC_1 system constants (hardware identifiers)
//   DPRECORD device|file                   read-only: record a DP slave (items, addresses, node, group) as JSON
//   DPDEL device|dapType|dpAddress         delete a DP slave after checking its DAP type and DP address
//   DPADD name|dapType|dpAddress|group/sub|inStart|type,name,slot;type,name,slot
//                                          create a GSD DP slave in the device group, plug the modules into Rack_0,
//                                          set the input start of the first input module, PROFIBUS_1 address, DP master system
partial class Program
{
    static bool NoHmiCompile;

    static Device FindDpDevice(Project proj, string name)
    {
        return AllDevices(proj).Distinct().FirstOrDefault(d => d.Name == name || AllItems(d.DeviceItems).Any(i => i.Name == name && A(i, "TypeIdentifier").EndsWith("/DAP")));
    }

    static string DpAddressOf(Device dev, out Node node, out NetworkInterface ni)
    {
        var dpItem = DpInterfaceItem(dev);
        ni = dpItem == null ? null : dpItem.GetService<NetworkInterface>();
        node = ni == null ? null : ni.Nodes.FirstOrDefault();
        return node == null ? "?" : A(node, "Address");
    }

    static bool LoteStep(Project proj, PlcSoftware plc, string cmd, string[] f, ref bool changed)
    {
        switch (cmd)
        {
            case "MODCHECK":
                {
                    bool mod = proj.IsModified;
                    Console.WriteLine("   project IsModified=" + mod);
                    if (mod) throw new Exception("project has unsaved changes - not touching it (the user's work is never saved by this tool)");
                    return true;
                }
            case "SYSCONST":
                {
                    var tables = new List<PlcTagTable>();
                    CollectTagTables(plc.TagTableGroup, tables);
                    foreach (var t in tables)
                        foreach (var sc in t.SystemConstants)
                            Console.WriteLine("   SC [" + t.Name + "] " + DumpAttrs(sc));
                    return true;
                }
            case "DPRECORD":
                {
                    var dev = FindDpDevice(proj, f[0]);
                    if (dev == null) throw new Exception("device not found: " + f[0]);
                    Node node; NetworkInterface ni;
                    string addr = DpAddressOf(dev, out node, out ni);
                    string subnet = node == null || node.ConnectedSubnet == null ? "" : node.ConnectedSubnet.Name;
                    var con = ni == null ? null : ni.IoConnectors.FirstOrDefault();
                    string ms = con == null || con.ConnectedToIoSystem == null ? "" : con.ConnectedToIoSystem.Name;
                    var sb = new StringBuilder();
                    sb.AppendLine("{");
                    sb.AppendLine("  \"recordedAt\": " + J(DateTime.Now.ToString("s")) + ",");
                    sb.AppendLine("  \"deviceName\": " + J(dev.Name) + ",");
                    sb.AppendLine("  \"deviceTypeIdentifier\": " + J(A(dev, "TypeIdentifier")) + ",");
                    sb.AppendLine("  \"deviceGroupPath\": " + J(GroupPathOf(proj, dev)) + ",");
                    sb.AppendLine("  \"dpAddress\": " + J(addr) + ",");
                    sb.AppendLine("  \"subnet\": " + J(subnet) + ",");
                    sb.AppendLine("  \"masterSystem\": " + J(ms) + ",");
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
                    string file = Path.IsPathRooted(f[1]) ? f[1] : Path.Combine(ScratchDir, f[1]);
                    File.WriteAllText(file, sb.ToString(), new UTF8Encoding(false));
                    Console.Write(sb.ToString());
                    Console.WriteLine("   recorded -> " + file);
                    return true;
                }
            case "DPDEL":
                {
                    var dev = FindDpDevice(proj, f[0]);
                    if (dev == null) throw new Exception("device not found: " + f[0]);
                    bool dapOk = AllItems(dev.DeviceItems).Any(i => A(i, "TypeIdentifier") == f[1]);
                    if (!dapOk) throw new Exception("device " + f[0] + " has no item of type " + f[1]);
                    Node node; NetworkInterface ni;
                    string addr = DpAddressOf(dev, out node, out ni);
                    if (addr != f[2]) throw new Exception("device " + f[0] + " DP address is " + addr + ", expected " + f[2]);
                    string nm = dev.Name;
                    dev.Delete();
                    Console.WriteLine("   deleted DP device " + nm + " (DP " + addr + ")");
                    changed = true;
                    return true;
                }
            case "DPADD":
                {
                    string name = f[0], dap = f[1];
                    int dpAddr = int.Parse(f[2]);
                    int inStart = int.Parse(f[4]);
                    if (AllDevices(proj).Any(d => d.Name == name || AllItems(d.DeviceItems).Any(i => i.Name == name)))
                        throw new Exception("a device/item named " + name + " already exists");
                    var pb = proj.Subnets.FirstOrDefault(s => s.Name == "PROFIBUS_1");
                    if (pb == null) throw new Exception("subnet PROFIBUS_1 not found");
                    foreach (var n in pb.Nodes) if (A(n, "Address") == dpAddr.ToString()) throw new Exception("DP address " + dpAddr + " already used on PROFIBUS_1");
                    var dpms = pb.IoSystems.FirstOrDefault();
                    if (dpms == null) throw new Exception("no DP master system on PROFIBUS_1");
                    DeviceUserGroup grp = null;
                    foreach (var part in f[3].Split('/'))
                    {
                        grp = grp == null ? proj.DeviceGroups.Find(part) : grp.Groups.Find(part);
                        if (grp == null) throw new Exception("device group not found: " + f[3]);
                    }
                    var dev = grp.Devices.CreateWithItem(dap, name, name);
                    Console.WriteLine("   created " + name + " (" + dap + ") in " + f[3]);
                    changed = true;
                    DeviceItem rack = dev.DeviceItems.FirstOrDefault(i => A(i, "TypeIdentifier").EndsWith("/R"));
                    if (rack == null) throw new Exception("Rack_0 not found in new device");
                    bool inDone = false;
                    foreach (var m in f[5].Split(';'))
                    {
                        var p = m.Split(',');
                        string mt = p[0].Trim(), mn = p[1].Trim(); int slot = int.Parse(p[2].Trim());
                        var mod = AllItems(dev.DeviceItems).Distinct().FirstOrDefault(i => i.PositionNumber == slot && A(i, "TypeIdentifier") == mt);
                        if (mod == null)
                        {
                            if (!rack.CanPlugNew(mt, mn, slot)) throw new Exception("cannot plug " + mt + " in slot " + slot);
                            mod = rack.PlugNew(mt, mn, slot);
                        }
                        Console.WriteLine("   module " + mod.Name + " @" + mod.PositionNumber + " (" + mt + ")");
                        if (!inDone)
                            foreach (Address a in mod.Addresses)
                            {
                                if (a.IoType != AddressIoType.Input) continue;
                                if (a.StartAddress != inStart) a.StartAddress = inStart;
                                Console.WriteLine("   input I" + a.StartAddress + ".." + (a.StartAddress + a.Length / 8 - 1) + " (" + a.Length + " bit)");
                                if (a.StartAddress != inStart) throw new Exception("input start is not " + inStart);
                                inDone = true;
                            }
                    }
                    if (!inDone) throw new Exception("no input module got the start address " + inStart);
                    var dpItem = DpInterfaceItem(dev);
                    if (dpItem == null) throw new Exception("DP interface not found");
                    var ni = dpItem.GetService<NetworkInterface>();
                    var node = ni.Nodes.First();
                    if (node.ConnectedSubnet == null) node.ConnectToSubnet(pb);
                    object cur = node.GetAttribute("Address");
                    node.SetAttribute("Address", Convert.ChangeType(dpAddr, cur != null ? cur.GetType() : typeof(int)));
                    if (A(node, "Address") != dpAddr.ToString()) throw new Exception("DP address is " + A(node, "Address") + ", expected " + dpAddr);
                    var con = ni.IoConnectors.First();
                    if (con.ConnectedToIoSystem == null) con.ConnectToIoSystem(dpms);
                    if (con.ConnectedToIoSystem == null) throw new Exception("not connected to the DP master system");
                    Console.WriteLine("   DP address " + A(node, "Address") + " on " + node.ConnectedSubnet.Name + ", master system " + con.ConnectedToIoSystem.Name + ", group " + GroupPathOf(proj, dev));
                    DumpTree(dev.DeviceItems, "     ");
                    return true;
                }
        }
        return false;
    }
}
