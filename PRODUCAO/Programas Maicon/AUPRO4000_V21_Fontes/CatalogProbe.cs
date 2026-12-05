using System;
using System.IO;
using System.Linq;
using System.Reflection;

// READ-ONLY: attaches to the TIA instance with the AUPRO4000 project and queries the hardware catalog.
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
        return Run(args);
    }

    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
    static int Run(string[] args)
    {
        Siemens.Engineering.TiaPortal tia = null;
        try
        {
            var target = Siemens.Engineering.TiaPortal.GetProcesses().FirstOrDefault(p => p.ProjectPath != null && p.ProjectPath.FullName.EndsWith(ProjFile, StringComparison.OrdinalIgnoreCase));
            if (target == null) { Console.WriteLine("ERROR: process not found"); return 2; }
            tia = target.Attach();
            var cat = tia.HardwareCatalog;
            foreach (var f in args)
            {
                Console.WriteLine("=== Find(\"" + f + "\")");
                try
                {
                    var res = cat.Find(f);
                    Console.WriteLine("  count=" + res.Count);
                    foreach (var c in (Environment.GetEnvironmentVariable("PFILTER") != null ? res.Where(x => (x.CatalogPath ?? "").IndexOf(Environment.GetEnvironmentVariable("PFILTER"), StringComparison.OrdinalIgnoreCase) >= 0) : res).Take(80))
                        Console.WriteLine("  " + c.TypeIdentifier + " | art=" + c.ArticleNumber + " | v=" + c.Version + " | " + c.TypeName + " | " + c.CatalogPath);
                }
                catch (Exception ex) { Console.WriteLine("  ERR " + ex.Message); }
            }
            return 0;
        }
        catch (Exception ex) { Console.WriteLine("ERROR: " + ex); return 1; }
        finally { if (tia != null) tia.Dispose(); }
    }
}

