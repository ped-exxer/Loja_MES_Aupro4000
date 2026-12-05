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

// TiaTool.exe iolprobe -> read-only checks for the AL1306 job.
// TiaTool.exe iolink   -> backup, PROFINET IO system, AL1306 (-A2) with 8 ports, tag table IO_LINK, compile, save if 0 errors.
partial class Program
{
    static TiaPortal TiaRef;
    const string GsdFile = "GSDML-V2.35-IFM-AL1X0X-20241112-144500.XML";
    const string AlIp = "10.0.100.23";
    const string AlPnName = "al1306";
    const string AlStation = "AL1306";
    const string SubnetName = "PN/IE_1";
    const string IoSysName = "PROFINET IO-System";

    class PortPlan { public int Port; public string Sm; public string Name; public int InStart; public int OutStart; }

    // port -> GSDML submodule; addresses: port n uses I/Q byte 200 + 20*(n-1); proxy at I190
    static readonly PortPlan[] Ports = {
        new PortPlan { Port = 1, Sm = "IDS IO-Link 8I",    Name = "X0.1 LT105",        InStart = 200, OutStart = -1 },
        new PortPlan { Port = 2, Sm = "IDS IO-Link 16I",   Name = "X0.2 FTIT105",      InStart = 220, OutStart = -1 },
        new PortPlan { Port = 3, Sm = "IDS IO-Link 8I",    Name = "X0.3 PTT105",       InStart = 240, OutStart = -1 },
        new PortPlan { Port = 4, Sm = "IDS IO-Link 8I",    Name = "X0.4 TT105a-b",     InStart = 260, OutStart = -1 },
        new PortPlan { Port = 5, Sm = "IDS IO-Link 8I_8O", Name = "X0.5 Torre",        InStart = 280, OutStart = 280 },
        new PortPlan { Port = 6, Sm = "IDS IO-Link 8I",    Name = "X0.6 PTT106",       InStart = 300, OutStart = -1 },
        new PortPlan { Port = 7, Sm = "IDS DO",            Name = "X0.7 HAB FY105",    InStart = -1,  OutStart = 320 },
        new PortPlan { Port = 8, Sm = "IDS IO-Link 8I_8O", Name = "X0.8 FY105-FV105",  InStart = 340, OutStart = 340 },
    };
    const int ProxyIn = 190;

    static string GsdId(string kind, string id) { return "GSD:" + GsdFile + "/" + kind + "/" + id; }

    static DeviceItem PnInterface(IEnumerable<DeviceItem> items)
    {
        foreach (var di in items)
        {
            NetworkInterface ni = null;
            try { ni = di.GetService<NetworkInterface>(); } catch { }
            if (ni != null && ni.InterfaceType == NetType.Ethernet) return di;
        }
        return null;
    }

    static void DumpTree(DeviceItemComposition items, string ind)
    {
        foreach (var di in items)
        {
            var addrs = new List<string>();
            try { foreach (Address a in di.Addresses) addrs.Add(a.IoType + "@" + a.StartAddress + "/" + a.Length + "bit"); } catch { }
            Console.WriteLine(ind + "[" + di.PositionNumber + "] " + di.Name + " | " + A(di, "TypeIdentifier") + (addrs.Count > 0 ? " | " + string.Join(", ", addrs) : ""));
            DumpTree(di.DeviceItems, ind + "  ");
        }
    }

    static Device FindAlDevice(Project proj)
    {
        foreach (var d in AllDevices(proj))
            foreach (var di in AllItems(d.DeviceItems))
                if (A(di, "TypeIdentifier").IndexOf("DIM_AL1306", StringComparison.OrdinalIgnoreCase) >= 0) return d;
        return null;
    }

    // byte ranges of existing I/Q tags: returns list of (area, start, len, name)
    static List<Tuple<char, int, int, string>> TagRanges(PlcSoftware plc, string skipTable)
    {
        var res = new List<Tuple<char, int, int, string>>();
        var tables = new List<PlcTagTable>();
        CollectTagTables(plc.TagTableGroup, tables);
        foreach (var t in tables)
        {
            if (t.Name == skipTable) continue;
            foreach (PlcTag tg in t.Tags)
            {
                string a = (tg.LogicalAddress ?? "").Trim().TrimStart('%').ToUpperInvariant();
                if (a.Length < 2 || (a[0] != 'I' && a[0] != 'Q')) continue;
                char area = a[0];
                string rest = a.Substring(1);
                int len = 1;
                if (rest.StartsWith("B")) { rest = rest.Substring(1); len = 1; }
                else if (rest.StartsWith("W")) { rest = rest.Substring(1); len = 2; }
                else if (rest.StartsWith("D")) { rest = rest.Substring(1); len = 4; }
                else if (rest.StartsWith("L")) { rest = rest.Substring(1); len = 8; }
                rest = rest.Split('.')[0].Split(':')[0];
                int st;
                if (int.TryParse(rest, out st)) res.Add(Tuple.Create(area, st, len, t.Name + "/" + tg.Name + " " + tg.LogicalAddress));
            }
        }
        return res;
    }

    static int IolProbe(Project proj)
    {
        Console.WriteLine("=== CATALOG");
        try
        {
            foreach (var q in new[] { "AL1306", "IO-Link  8 I Byte", "Digital Output" })
            {
                var found = TiaRef.HardwareCatalog.Find(q);
                int n = 0;
                foreach (var ce in found)
                {
                    if (ce.TypeIdentifier.IndexOf("AL1X0X", StringComparison.OrdinalIgnoreCase) < 0 && q != "AL1306") continue;
                    if (n++ < 12) Console.WriteLine("  [" + q + "] " + ce.CatalogPath + " | " + ce.TypeIdentifier + " | " + ce.TypeName);
                }
            }
        }
        catch (Exception ex) { Console.WriteLine("catalog err: " + ex.Message.Split('\n')[0]); }

        Console.WriteLine("=== DEVICES");
        foreach (var d in AllDevices(proj)) Console.WriteLine("  " + d.Name + " : " + string.Join(", ", d.DeviceItems.Select(i => i.Name + "(" + A(i, "TypeIdentifier") + ")")));
        var al = FindAlDevice(proj);
        Console.WriteLine("Existing AL1306 device: " + (al == null ? "none" : al.Name));
        if (al != null) DumpTree(al.DeviceItems, "    ");

        Console.WriteLine("=== SUBNETS / IO SYSTEMS");
        foreach (var sn in proj.Subnets)
        {
            Console.WriteLine("  subnet " + sn.Name + " type=" + sn.NetType);
            foreach (var ios in sn.IoSystems) Console.WriteLine("    iosystem " + ios.Name + " num=" + A(ios, "Number"));
        }
        DeviceItem cpu;
        var plc = GetPlc(proj, out cpu);
        Console.WriteLine("CPU item: " + (cpu == null ? "?" : cpu.Name));
        var plcDev = AllDevices(proj).FirstOrDefault(d => AllItems(d.DeviceItems).Contains(cpu));
        var pnItem = plcDev == null ? null : PnInterface(AllItems(plcDev.DeviceItems));
        if (pnItem != null)
        {
            var ni = pnItem.GetService<NetworkInterface>();
            Console.WriteLine("PLC PN interface: " + pnItem.Name + " mode=" + ni.InterfaceOperatingMode + " nodes=" + ni.Nodes.Count + " ioControllers=" + ni.IoControllers.Count);
            foreach (var n in ni.Nodes) Console.WriteLine("  node " + n.Name + " subnet=" + (n.ConnectedSubnet == null ? "-" : n.ConnectedSubnet.Name) + " ip=" + A(n, "Address") + " pnname=" + A(n, "PnDeviceName"));
            foreach (var ic in ni.IoControllers) Console.WriteLine("  ioController iosystem=" + (ic.IoSystem == null ? "(none)" : ic.IoSystem.Name));
        }

        Console.WriteLine("=== EXISTING I/Q TAGS >= byte 180");
        if (plc != null)
            foreach (var r in TagRanges(plc, "").Where(r => r.Item2 + r.Item3 > 180 && r.Item2 < 1000)) Console.WriteLine("  " + r.Item4);
        return 0;
    }

    static int IoLink(Project proj)
    {
        int problems = 0;
        // ---- pre-checks (no changes)
        DeviceItem cpu;
        var plc = GetPlc(proj, out cpu);
        if (plc == null) { Console.WriteLine("ERROR: PLC_1 not found. No changes made."); return 4; }
        Device existingAl = FindAlDevice(proj);
        if (existingAl != null) Console.WriteLine("REPAIR MODE: AL1306 device already exists (" + existingAl.Name + "); ports will be re-plugged.");
        var subnet = proj.Subnets.FirstOrDefault(s => s.Name == SubnetName);
        if (subnet == null) { Console.WriteLine("ERROR: subnet " + SubnetName + " not found. No changes made."); return 4; }
        var plcDev = AllDevices(proj).First(d => AllItems(d.DeviceItems).Contains(cpu));
        var plcPn = PnInterface(AllItems(plcDev.DeviceItems));
        if (plcPn == null) { Console.WriteLine("ERROR: PLC PN interface not found. No changes made."); return 4; }
        var plcNi = plcPn.GetService<NetworkInterface>();
        if (plcNi.IoControllers.Count == 0) { Console.WriteLine("ERROR: PLC PN interface has no IoController. No changes made."); return 4; }
        // address conflicts with existing tags (I/Q)
        var newRanges = new List<Tuple<char, int, int>>();
        newRanges.Add(Tuple.Create('I', ProxyIn, 1));
        foreach (var p in Ports) { if (p.InStart >= 0) newRanges.Add(Tuple.Create('I', p.InStart, 20)); if (p.OutStart >= 0) newRanges.Add(Tuple.Create('Q', p.OutStart, 20)); }
        foreach (var r in TagRanges(plc, "IO_LINK"))
            foreach (var n in newRanges)
                if (r.Item1 == n.Item1 && r.Item2 < n.Item2 + n.Item3 && n.Item2 < r.Item2 + r.Item3)
                    Console.WriteLine("WARNING existing tag overlaps planned area " + n.Item1 + n.Item2 + ": " + r.Item4);

        // ---- 1. backup
        if (!Backup(proj, existingAl == null ? "antes-iolink-AL1306" : "antes-iolink-AL1306-portas")) return 3;
        Language lang = null;
        try { lang = proj.LanguageSettings.EditingLanguage; } catch { }

        // ---- 2. IO system
        Console.WriteLine("\n=== IO SYSTEM");
        var ioc = plcNi.IoControllers.First();
        IoSystem ioSys = ioc.IoSystem;
        if (ioSys == null) { ioSys = ioc.CreateIoSystem(IoSysName); Console.WriteLine("IO system created: " + ioSys.Name); }
        else Console.WriteLine("IO system exists: " + ioSys.Name);

        // ---- 3. device
        Console.WriteLine("\n=== DEVICE AL1306");
        string dapType = GsdId("DAP", "DIM_AL1306");
        Device dev = existingAl;
        if (dev == null) try { dev = proj.Devices.CreateWithItem(dapType, AlPnName, AlStation); }
        catch (Exception ex)
        {
            Console.WriteLine("CreateWithItem(" + dapType + ") failed: " + ex.Message.Split('\n')[0]);
            var ce = TiaRef.HardwareCatalog.Find("AL1306").FirstOrDefault(c => c.TypeIdentifier.IndexOf("DIM_AL1306", StringComparison.OrdinalIgnoreCase) >= 0);
            if (ce == null) { Console.WriteLine("ERROR: AL1306 not in catalog. Backup made, nothing else changed."); return 6; }
            Console.WriteLine("Retry with catalog TypeIdentifier " + ce.TypeIdentifier);
            dapType = ce.TypeIdentifier;
            dev = proj.Devices.CreateWithItem(dapType, AlPnName, AlStation);
        }
        Console.WriteLine("Device: " + dev.Name);
        DumpTree(dev.DeviceItems, "  ");

        // network
        try
        {
            var pnItem = PnInterface(AllItems(dev.DeviceItems));
            var ni = pnItem.GetService<NetworkInterface>();
            var node = ni.Nodes.First();
            if (node.ConnectedSubnet == null) node.ConnectToSubnet(subnet);
            node.SetAttribute("Address", AlIp);
            try { node.SetAttribute("PnDeviceNameAutoGeneration", false); } catch (Exception ex) { Console.WriteLine("  PnDeviceNameAutoGeneration: " + ex.Message.Split('\n')[0]); }
            try { node.SetAttribute("PnDeviceName", AlPnName); } catch (Exception ex) { Console.WriteLine("  PnDeviceName: " + ex.Message.Split('\n')[0]); }
            if (ni.IoConnectors.First().ConnectedToIoSystem == null) ni.IoConnectors.First().ConnectToIoSystem(ioSys);
            Console.WriteLine("Network: subnet=" + node.ConnectedSubnet.Name + " ip=" + A(node, "Address") + " pnname=" + A(node, "PnDeviceName") + " iosystem=" + (ni.IoConnectors.First().ConnectedToIoSystem == null ? "-" : ni.IoConnectors.First().ConnectedToIoSystem.Name));
        }
        catch (Exception ex) { problems++; Console.WriteLine("NETWORK ERROR: " + ex.Message.Split('\n')[0]); }

        // ---- 4. ports
        Console.WriteLine("\n=== PORTS");
        string modType = GsdId("M", "IOLM_MODULE_8P");
        DeviceItem module = AllItems(dev.DeviceItems).FirstOrDefault(di => A(di, "TypeIdentifier").EndsWith("/M/IOLM_MODULE_8P"));
        if (module == null)
        {
            var dap = AllItems(dev.DeviceItems).FirstOrDefault(di => A(di, "TypeIdentifier").EndsWith("/DAP/DIM_AL1306"));
            HardwareObject host = dap != null && dap.Parent is HardwareObject ? (HardwareObject)dap.Parent : (HardwareObject)dev;
            try { module = host.PlugNew(modType, "8 Ports", 1); Console.WriteLine("Module plugged: " + module.Name); }
            catch (Exception ex) { Console.WriteLine("module plug on " + host + " failed: " + ex.Message.Split('\n')[0]); }
        }
        if (module == null) { Console.WriteLine("ERROR: 8-port module not found/plugged. NOT SAVED."); DumpTree(dev.DeviceItems, "  "); return 7; }
        var portItems = new Dictionary<int, DeviceItem>();
        // existing port submodules: GSD ids "/SM/IDS <something>" (note: DAP ports are IDS_1P1_..., with underscore)
        var oldPorts = AllItems(dev.DeviceItems).Distinct()
            .Where(x => { string t = A(x, "TypeIdentifier"); int i = t.IndexOf("/SM/IDS "); return i >= 0; }).ToList();
        foreach (var x in module.DeviceItems.Where(x => x.PositionNumber >= 1)) if (!oldPorts.Contains(x)) oldPorts.Add(x);
        int delFail = 0;
        foreach (var di in oldPorts)
        {
            string par = "?"; try { var pd = di.Parent as DeviceItem; par = pd != null ? pd.Name : (di.Parent == null ? "null" : di.Parent.GetType().Name); } catch { }
            string dn = di.Name + " @" + di.PositionNumber + " (parent " + par + ", " + A(di, "TypeIdentifier") + ")";
            try { di.Delete(); Console.WriteLine("removed " + dn); }
            catch (Exception ex) { delFail++; Console.WriteLine("REMOVE FAILED " + dn + ": " + ex.Message); }
        }
        if (delFail > 0)
        {
            Console.WriteLine("ERROR: " + delFail + " port submodule(s) could not be deleted. Stopping before re-plug. NOT SAVED.");
            DumpTree(dev.DeviceItems, "  ");
            return 8;
        }
        Console.WriteLine("module children after delete:"); DumpTree(module.DeviceItems, "    ");
        foreach (var p in Ports)
        {
            int sub = p.Port; // proxy = position 0 (GSD subslot 1); port n = position n (GSD subslot n+1)
            string smType = GsdId("SM", p.Sm);
            try
            {
                var cur = module.DeviceItems.FirstOrDefault(di => di.PositionNumber == sub);
                if (cur != null)
                {
                    if (A(cur, "TypeIdentifier") == smType) { portItems[p.Port] = cur; Console.WriteLine("port " + p.Port + " already " + p.Sm); continue; }
                    Console.WriteLine("port " + p.Port + " removing default " + cur.Name);
                    cur.Delete();
                }
                bool can = module.CanPlugNew(smType, p.Name, sub);
                if (!can) Console.WriteLine("  CanPlugNew false for " + smType + " @" + sub);
                var it = module.PlugNew(smType, p.Name, sub);
                portItems[p.Port] = it;
                Console.WriteLine("port " + p.Port + " -> " + it.Name + " (" + p.Sm + ")");
            }
            catch (Exception ex) { problems++; Console.WriteLine("PORT " + p.Port + " FAIL: " + ex.Message.Split('\n')[0]); }
        }

        // addresses
        Console.WriteLine("\n=== ADDRESSES");
        var proxy = module.DeviceItems.FirstOrDefault(di => A(di, "TypeIdentifier").EndsWith("/SM/IOLM_PROXY_DI_8P"));
        Action<DeviceItem, int, int> setAddr = (item, inSt, outSt) =>
        {
            if (item == null) return;
            foreach (Address a in item.Addresses)
            {
                int want = a.IoType == AddressIoType.Input ? inSt : a.IoType == AddressIoType.Output ? outSt : -1;
                if (want < 0 || a.StartAddress == want) continue;
                try { a.StartAddress = want; }
                catch (Exception ex) { Console.WriteLine("  set " + item.Name + " " + a.IoType + "=" + want + " failed: " + ex.Message.Split('\n')[0]); }
            }
        };
        setAddr(proxy, ProxyIn, -1);
        foreach (var p in Ports) if (portItems.ContainsKey(p.Port)) setAddr(portItems[p.Port], p.InStart, p.OutStart);
        DumpTree(dev.DeviceItems, "  ");

        // ---- 5. tags
        Console.WriteLine("\n=== TAGS IO_LINK");
        Func<DeviceItem, AddressIoType, int> start = (item, t) =>
        {
            if (item == null) return -1;
            foreach (Address a in item.Addresses) if (a.IoType == t) return a.StartAddress;
            return -1;
        };
        var tagPlan = new List<string[]>(); // name, type, address, comment
        Action<string, string, char, string, int, int, string> add = (name, type, area, size, st, off, cmt) =>
        {
            if (st < 0) { Console.WriteLine("  no address for " + name); return; }
            string adr = size == "X" ? "%" + area + (st + off) + ".0" : "%" + area + size + (st + off);
            tagPlan.Add(new[] { name, type, adr, cmt });
        };
        int pin = start(proxy, AddressIoType.Input);
        add("IOL_DI_PIN2", "Byte", 'I', "B", pin, 0, "Mestre IO-Link AL1306 (-A2): estado do pino 2 (DI) das portas X0.1..X0.8, bit 0 = X0.1");
        Func<int, DeviceItem> PI = n => portItems.ContainsKey(n) ? portItems[n] : null;
        int s1 = start(PI(1), AddressIoType.Input);
        add("IOL_LT105_PD0", "DWord", 'I', "D", s1, 0, "LT105 nível do reservatório (IO-Link X0.1): dados de processo bytes 0-3; escala conforme IODD do sensor");
        add("IOL_LT105_PD1", "DWord", 'I', "D", s1, 4, "LT105 nível do reservatório (IO-Link X0.1): dados de processo bytes 4-7 (reserva; conferir IODD)");
        add("IOL_LT105_PQI", "Byte", 'I', "B", s1, 8, "LT105 (X0.1): PQI do mestre (bit 7 = PD válido, bit 6 = dispositivo com erro, bit 5 = porta com erro)");
        int s2 = start(PI(2), AddressIoType.Input);
        add("IOL_FTIT105_PD0", "DWord", 'I', "D", s2, 0, "FTIT105 vazão/temperatura do retorno (IO-Link X0.2): bytes 0-3; conferir IODD (vazão)");
        add("IOL_FTIT105_PD1", "DWord", 'I', "D", s2, 4, "FTIT105 vazão/temperatura (X0.2): bytes 4-7; conferir IODD (temperatura)");
        add("IOL_FTIT105_PD2", "DWord", 'I', "D", s2, 8, "FTIT105 vazão/temperatura (X0.2): bytes 8-11; conferir IODD");
        add("IOL_FTIT105_PD3", "DWord", 'I', "D", s2, 12, "FTIT105 vazão/temperatura (X0.2): bytes 12-15; conferir IODD");
        add("IOL_FTIT105_PQI", "Byte", 'I', "B", s2, 16, "FTIT105 (X0.2): PQI do mestre (bit 7 = PD válido)");
        int s3 = start(PI(3), AddressIoType.Input);
        add("IOL_PTT105_PD0", "DWord", 'I', "D", s3, 0, "PTT105 pressão do TQ-01 (IO-Link X0.3): bytes 0-3; escala conforme IODD");
        add("IOL_PTT105_PD1", "DWord", 'I', "D", s3, 4, "PTT105 pressão do TQ-01 (X0.3): bytes 4-7 (reserva; conferir IODD)");
        add("IOL_PTT105_PQI", "Byte", 'I', "B", s3, 8, "PTT105 (X0.3): PQI do mestre (bit 7 = PD válido)");
        int s4 = start(PI(4), AddressIoType.Input);
        add("IOL_TT105A_CH1", "Word", 'I', "W", s4, 0, "Conversor IO-Link 2x0..10 V (X0.4) canal 1: TT105a / R3 temp. reservatório via U1; conferir IODD e escala do conversor PT100");
        add("IOL_TT105B_CH2", "Word", 'I', "W", s4, 2, "Conversor IO-Link 2x0..10 V (X0.4) canal 2: TT105b / R4 temp. TQ2 via U2; conferir IODD e escala do conversor PT100");
        add("IOL_TT105_PD1", "DWord", 'I', "D", s4, 4, "Conversor IO-Link 2x0..10 V (X0.4): bytes 4-7 (estado/reserva; conferir IODD)");
        add("IOL_TT105_PQI", "Byte", 'I', "B", s4, 8, "Conversor 2x0..10 V (X0.4): PQI do mestre (bit 7 = PD válido)");
        int s5i = start(PI(5), AddressIoType.Input), s5o = start(PI(5), AddressIoType.Output);
        add("IOL_TORRE_IN", "DWord", 'I', "D", s5i, 0, "Torre luminosa 5 segmentos IO-Link (X0.5): entradas bytes 0-3 (se houver; conferir IODD)");
        add("IOL_TORRE_PQI", "Byte", 'I', "B", s5i, 8, "Torre luminosa (X0.5): PQI do mestre (bit 7 = PD válido)");
        add("IOL_TORRE_OUT0", "DWord", 'Q', "D", s5o, 0, "Torre luminosa 5 segmentos IO-Link (X0.5): saídas bytes 0-3 (segmentos/cores conforme IODD)");
        add("IOL_TORRE_OUT1", "DWord", 'Q', "D", s5o, 4, "Torre luminosa 5 segmentos IO-Link (X0.5): saídas bytes 4-7 (conforme IODD)");
        int s6 = start(PI(6), AddressIoType.Input);
        add("IOL_PTT106_PD0", "DWord", 'I', "D", s6, 0, "PTT106 pressão do ar de instrumento (IO-Link X0.6): bytes 0-3; escala conforme IODD");
        add("IOL_PTT106_PD1", "DWord", 'I', "D", s6, 4, "PTT106 pressão do ar (X0.6): bytes 4-7 (reserva; conferir IODD)");
        add("IOL_PTT106_PQI", "Byte", 'I', "B", s6, 8, "PTT106 (X0.6): PQI do mestre (bit 7 = PD válido)");
        int s7 = start(PI(7), AddressIoType.Output);
        add("IOL_X07_DO", "Byte", 'Q', "B", s7, 0, "Porta X0.7 do AL1306 em saída digital (DO): byte de saída");
        add("IOL_HAB_FY105", "Bool", 'Q', "X", s7, 0, "HABILITA FY105: X0.7 (pino 4) -> relé RA5 -> DI2 (borne 6) do FY105; bit 0 a confirmar no manual do AL1306");
        int s8i = start(PI(8), AddressIoType.Input), s8o = start(PI(8), AddressIoType.Output);
        add("IOL_AO1_FV105", "Word", 'Q', "W", s8o, 0, "Conversor IO-Link 4..20 mA (X0.8) AO1 -> FV105 válvula de arrefecimento; canal/escala conforme IODD");
        add("IOL_AO2_FY105", "Word", 'Q', "W", s8o, 2, "Conversor IO-Link 4..20 mA (X0.8) AO2 -> AI0 (borne 4) do FY105, velocidade do ventilador M1; canal/escala conforme IODD");
        add("IOL_AO_OUT1", "DWord", 'Q', "D", s8o, 4, "Conversor IO-Link 4..20 mA (X0.8): saídas bytes 4-7 (reserva; conferir IODD)");
        add("IOL_AO_IN0", "DWord", 'I', "D", s8i, 0, "Conversor IO-Link 4..20 mA (X0.8): entradas bytes 0-3 (estado, se houver; conferir IODD)");
        add("IOL_AO_PQI", "Byte", 'I', "B", s8i, 8, "Conversor 4..20 mA (X0.8): PQI do mestre (bit 7 = PD válido)");
        try
        {
            var tables = new List<PlcTagTable>();
            CollectTagTables(plc.TagTableGroup, tables);
            var existing = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            foreach (var t in tables) foreach (PlcTag tg in t.Tags) existing[tg.Name] = t.Name + " " + tg.LogicalAddress;
            var table = tables.FirstOrDefault(t => t.Name == "IO_LINK") ?? plc.TagTableGroup.TagTables.Create("IO_LINK");
            foreach (var p in tagPlan)
            {
                if (existing.ContainsKey(p[0])) { Console.WriteLine("TAG EXISTS " + p[0] + " (" + existing[p[0]] + ") - skipped"); continue; }
                try
                {
                    var tg = table.Tags.Create(p[0], p[1], p[2]);
                    try { SetComment(tg.Comment, lang, p[3]); } catch (Exception ex) { Console.WriteLine("  comment fail " + p[0] + ": " + ex.Message.Split('\n')[0]); }
                    Console.WriteLine("TAG CREATED\t" + tg.Name + "\t" + tg.DataTypeName + "\t" + tg.LogicalAddress);
                }
                catch (Exception ex) { problems++; Console.WriteLine("TAG FAIL " + p[0] + " " + p[2] + ": " + ex.Message.Split('\n')[0]); }
            }
        }
        catch (Exception ex) { problems++; Console.WriteLine("TAGS ERROR: " + ex.Message.Split('\n')[0]); }

        // ---- 6. compile + save
        Console.WriteLine("\n=== COMPILE PLC_1 (HW+SW) ...");
        var hwComp = cpu.GetService<Siemens.Engineering.Compiler.ICompilable>();
        var r2 = hwComp.Compile();
        Console.WriteLine("HW+SW compile state=" + r2.State + " errors=" + r2.ErrorCount + " warnings=" + r2.WarningCount);
        PrintMsgs(r2.Messages, "  ", 0);
        var swComp = plc.GetService<Siemens.Engineering.Compiler.ICompilable>();
        var r1 = swComp.Compile();
        Console.WriteLine("SW compile state=" + r1.State + " errors=" + r1.ErrorCount + " warnings=" + r1.WarningCount);
        PrintMsgs(r1.Messages, "  ", 0);
        if (r1.ErrorCount == 0 && r2.ErrorCount == 0) { proj.Save(); Console.WriteLine("PROJECT SAVED."); }
        else Console.WriteLine("NOT SAVED (compile errors).");
        Console.WriteLine("Problems: " + problems);
        return problems == 0 ? 0 : 5;
    }
}
