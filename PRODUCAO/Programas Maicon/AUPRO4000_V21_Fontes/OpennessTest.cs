using System;
using System.IO;
using System.Reflection;

// Minimal TIA Portal Openness V21 connectivity test.
// Build: csc /platform:x64 /r:"<net48>\Siemens.Engineering.Base.dll" OpennessTest.cs
// Does not open or modify any project.
class Program
{
    const string ApiDir = @"C:\Program Files\Siemens\Automation\Portal V21\PublicAPI\V21\net48";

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

    // Kept in a separate method so Siemens types are resolved after the resolver is attached.
    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
    static int Run(string[] args)
    {
        try
        {
            var procs = Siemens.Engineering.TiaPortal.GetProcesses();
            Console.WriteLine("Running TIA Portal processes: " + procs.Count);
            foreach (var p in procs)
                Console.WriteLine("  PID " + p.Id + " mode=" + p.Mode + " project=" + (p.ProjectPath != null ? p.ProjectPath.FullName : "(none)"));

            if (args.Length > 0 && args[0] == "--list-only") return 0;

            Console.WriteLine("Starting TIA Portal WithoutUserInterface...");
            using (var tia = new Siemens.Engineering.TiaPortal(Siemens.Engineering.TiaPortalMode.WithoutUserInterface))
            {
                Console.WriteLine("Connected. Products:");
                foreach (var prod in tia.GetCurrentProcess().InstalledSoftware)
                    Console.WriteLine("  " + prod.Name + " " + prod.Version);
                Console.WriteLine("Projects open: " + tia.Projects.Count);
            }
            Console.WriteLine("Disposed OK.");
            return 0;
        }
        catch (Exception ex)
        {
            Console.WriteLine("ERROR: " + ex.GetType().FullName + ": " + ex.Message);
            if (ex.InnerException != null) Console.WriteLine("INNER: " + ex.InnerException.GetType().FullName + ": " + ex.InnerException.Message);
            return 1;
        }
    }
}
