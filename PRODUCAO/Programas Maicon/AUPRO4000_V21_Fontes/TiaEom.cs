using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Collections.Generic;
using Siemens.Engineering;
using Siemens.Engineering.HW;
using Siemens.Engineering.Hmi;

// Generic object-model access (plan steps), for HMI objects the typed API does not expose:
//   EOMINFO path                         prints attributes, compositions, invocations, creation infos
//   EOMSET path|attr|value               value: true/false, numbers, enum names, text, @screen:NAME, @tag:NAME, @null
//   EOMCREATE path|type|k=v;k=v          create in a composition (type = short type name from creation infos, or empty = first)
//   EOMDEL path                          delete object (Invoke "Delete")
// path = root[/segment...]; root = hmi | hmirt | screen:NAME | cpu (PLC_1 CPU device item) ; segment = Name, Name[i] or Name{Attr=Value}
partial class Program
{
    static object EomRoot(Project proj, string root)
    {
        DeviceItem rt;
        if (root == "cpu") { DeviceItem cpu; GetPlc(proj, out cpu); if (cpu == null) throw new Exception("PLC_1 CPU not found"); return cpu; }
        var hmi = GetHmi(proj, out rt);
        if (root == "hmi") return hmi;
        if (root == "hmirt") return rt;
        if (root.StartsWith("screen:")) return hmi.ScreenFolder.Screens.Find(root.Substring(7));
        throw new Exception("unknown root " + root);
    }

    static object EomResolve(Project proj, string path)
    {
        var segs = path.Split('/');
        object cur = EomRoot(proj, segs[0]);
        for (int i = 1; i < segs.Length; i++)
        {
            string s = segs[i];
            string name = s; int idx = -1; string selK = null, selV = null;
            int b = s.IndexOf('[');
            if (b > 0) { name = s.Substring(0, b); idx = int.Parse(s.Substring(b + 1, s.IndexOf(']') - b - 1)); }
            int c = s.IndexOf('{');
            if (c > 0) { name = s.Substring(0, c); var kv = s.Substring(c + 1, s.IndexOf('}') - c - 1).Split('='); selK = kv[0]; selV = kv[1]; }
            var eo = cur as IEngineeringObject;
            if (eo == null) throw new Exception("not an engineering object at " + s);
            object next = null;
            try { next = eo.GetComposition(name); } catch { next = null; }
            if (next == null) next = eo.GetAttribute(name);
            var comp = next as IEngineeringComposition;
            if (comp != null && idx >= 0) next = comp[idx];
            else if (comp != null && selK != null)
            {
                next = null;
                foreach (IEngineeringObject it in comp)
                {
                    object v = null; try { v = it.GetAttribute(selK); } catch { }
                    if (v != null && v.ToString() == selV) { next = it; break; }
                }
                if (next == null) throw new Exception("no item with " + selK + "=" + selV + " in " + name);
            }
            cur = next;
            if (cur == null) throw new Exception("null at " + s);
        }
        return cur;
    }

    static string TypeList(IEnumerable<Type> ts)
    {
        try { return ts == null ? "" : string.Join("/", ts.Select(t => t.Name)); } catch { return "?"; }
    }

    static void EomInfo(object o, string path)
    {
        Console.WriteLine("   EOM " + path + " : " + (o == null ? "null" : o.GetType().FullName));
        var eo = o as IEngineeringObject;
        if (eo != null)
        {
            try
            {
                foreach (var ai in eo.GetAttributeInfos())
                {
                    string v;
                    try { var x = eo.GetAttribute(ai.Name); v = x == null ? "null" : (x is MultilingualText ? Ml(x) : x.ToString()); } catch (Exception ex) { v = "<" + ex.GetType().Name + ">"; }
                    if (v.Length > 120) v = v.Substring(0, 120) + "...";
                    Console.WriteLine("     A " + ai.Name + " [" + ai.AccessMode + "," + TypeList(ai.SupportedTypes) + "] = " + v);
                }
            }
            catch (Exception ex) { Console.WriteLine("     attr infos err " + ExMsg(ex)); }
            try { foreach (var ci in eo.GetCompositionInfos()) Console.WriteLine("     C " + ci.Name + " : " + (ci.Type == null ? "?" : ci.Type.FullName)); }
            catch (Exception ex) { Console.WriteLine("     comp infos err " + ExMsg(ex)); }
            try { foreach (var ii in eo.GetInvocationInfos()) Console.WriteLine("     I " + ii.Name + "(" + string.Join(", ", ii.ParameterInfos.Select(p => (p.Type == null ? "?" : p.Type.Name) + " " + p.Name)) + ")"); }
            catch (Exception ex) { Console.WriteLine("     invoke infos err " + ExMsg(ex)); }
        }
        var comp = o as IEngineeringComposition;
        if (comp != null)
        {
            int n = 0;
            foreach (IEngineeringObject it in comp)
            {
                string nm = ""; try { nm = Convert.ToString(it.GetAttribute("Name")); } catch { }
                if (n < 40) Console.WriteLine("     [" + n + "] " + it.GetType().Name + " " + nm);
                n++;
            }
            Console.WriteLine("     count=" + n);
            try { foreach (var cr in comp.GetCreationInfos()) Console.WriteLine("     CREATE " + (cr.Type == null ? "?" : cr.Type.FullName) + "(" + string.Join(", ", cr.ParameterInfos.Select(p => p.Name + ":" + TypeList(p.SupportedTypes) + (p.IsMandatory ? "!" : ""))) + ")"); }
            catch (Exception ex) { Console.WriteLine("     creation infos err " + ExMsg(ex)); }
            try { foreach (var ii in comp.GetInvocationInfos()) Console.WriteLine("     I " + ii.Name + "(" + string.Join(", ", ii.ParameterInfos.Select(p => (p.Type == null ? "?" : p.Type.Name) + " " + p.Name)) + ")"); }
            catch (Exception ex) { Console.WriteLine("     invoke infos err " + ExMsg(ex)); }
        }
    }

    static object EomValue(Project proj, string value, IEnumerable<Type> supported, object current)
    {
        DeviceItem rt;
        if (value == "@null") return null;
        if (value.StartsWith("@screen:")) return GetHmi(proj, out rt).ScreenFolder.Screens.Find(value.Substring(8));
        if (value.StartsWith("@tag:"))
        {
            var hmi = GetHmi(proj, out rt);
            foreach (var tt in hmi.TagFolder.TagTables) { var tg = tt.Tags.Find(value.Substring(5)); if (tg != null) return tg; }
            throw new Exception("HMI tag not found " + value);
        }
        var types = new List<Type>();
        if (current != null) types.Add(current.GetType());
        if (supported != null) types.AddRange(supported);
        foreach (var t in types)
        {
            try
            {
                if (t == typeof(bool)) return bool.Parse(value);
                if (t == typeof(int)) return int.Parse(value);
                if (t == typeof(uint)) return uint.Parse(value);
                if (t == typeof(short)) return short.Parse(value);
                if (t == typeof(ushort)) return ushort.Parse(value);
                if (t == typeof(byte)) return byte.Parse(value);
                if (t == typeof(double)) return double.Parse(value, System.Globalization.CultureInfo.InvariantCulture);
                if (t == typeof(float)) return float.Parse(value, System.Globalization.CultureInfo.InvariantCulture);
                if (t.IsEnum) return Enum.Parse(t, value);
                if (t == typeof(string)) return value;
            }
            catch { }
        }
        return value;
    }

    static bool EomStep(Project proj, string cmd, string[] f, ref bool changed)
    {
        switch (cmd)
        {
            case "EOMINFO":
                EomInfo(EomResolve(proj, f[0]), f[0]);
                return true;
            case "EOMSET":
                {
                    var eo = EomResolve(proj, f[0]) as IEngineeringObject;
                    if (eo == null) throw new Exception("not an object: " + f[0]);
                    object cur = null; IEnumerable<Type> sup = null;
                    try { cur = eo.GetAttribute(f[1]); } catch { }
                    try { var ai = eo.GetAttributeInfos().FirstOrDefault(a => a.Name == f[1]); if (ai != null) sup = ai.SupportedTypes; } catch { }
                    var v = EomValue(proj, f[2], sup, cur);
                    eo.SetAttribute(f[1], v);
                    object after = null; try { after = eo.GetAttribute(f[1]); } catch { }
                    Console.WriteLine("   " + f[0] + "." + f[1] + ": " + cur + " -> " + after);
                    changed = true;
                    return true;
                }
            case "EOMCREATE":
                {
                    var comp = EomResolve(proj, f[0]) as IEngineeringComposition;
                    if (comp == null) throw new Exception("not a composition: " + f[0]);
                    var infos = comp.GetCreationInfos();
                    var ci = string.IsNullOrEmpty(f[1]) ? infos.FirstOrDefault() : infos.FirstOrDefault(x => x.Type != null && (x.Type.Name == f[1] || x.Type.FullName == f[1]));
                    if (ci == null) throw new Exception("no creation info for " + f[1]);
                    var prms = new List<KeyValuePair<string, object>>();
                    if (f.Length > 2 && f[2].Length > 0)
                        foreach (var kv in f[2].Split(';'))
                        {
                            int e = kv.IndexOf('=');
                            string k = kv.Substring(0, e), val = kv.Substring(e + 1);
                            var pi = ci.ParameterInfos.FirstOrDefault(p => p.Name == k);
                            prms.Add(new KeyValuePair<string, object>(k, EomValue(proj, val, pi == null ? null : pi.SupportedTypes, null)));
                        }
                    var o = comp.Create(ci.Type, prms);
                    Console.WriteLine("   created " + ci.Type.Name + " :: " + DumpAttrs(o));
                    changed = true;
                    return true;
                }
            case "EOMDEL":
                {
                    var eo = EomResolve(proj, f[0]) as IEngineeringObject;
                    eo.Invoke("Delete", new List<KeyValuePair<Type, object>>());
                    Console.WriteLine("   deleted " + f[0]);
                    changed = true;
                    return true;
                }
        }
        return false;
    }
}
