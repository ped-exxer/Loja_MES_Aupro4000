// HmiRef.exe: starts its OWN headless TIA Portal V21 (never attaches to a running instance),
// creates a throw-away project in the scratchpad with a KTP700 Basic, imports reference XML,
// compiles the HMI, exports everything back (WithDefaults) and closes/disposes the instance.
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using Siemens.Engineering;
using Siemens.Engineering.HW;
using Siemens.Engineering.HW.Features;
using Siemens.Engineering.Hmi;
using Siemens.Engineering.Compiler;

class Program
{
    const string ApiDir = @"C:\Program Files\Siemens\Automation\Portal V21\PublicAPI\V21\net48";
    const string Base = @"C:\Users\maicon.pasin\AppData\Local\Temp\claude\s\073828132975\scratchpad\hmiref";

    static int Main(string[] args)
    {
        AppDomain.CurrentDomain.AssemblyResolve += (s, e) =>
        {
            string p = Path.Combine(ApiDir, new AssemblyName(e.Name).Name + ".dll");
            return File.Exists(p) ? Assembly.LoadFrom(p) : null;
        };
        return Run(args);
    }

    static void Log(string s) { Console.WriteLine(DateTime.Now.ToString("HH:mm:ss ") + s); }

    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
    static int Run(string[] args)
    {
        string inDir = Path.Combine(Base, "in");
        string outDir = Path.Combine(Base, "out");
        string projDir = Path.Combine(Base, "proj");
        string[] order = args.Length > 0 ? args : new[] { "Tags_Ref.xml", "S_Ref_Target.xml", "S_Ref_Main.xml", "S_Ref_SingleBit.xml", "S_Ref_Alarm.xml" };
        if (Directory.Exists(projDir)) Directory.Delete(projDir, true);
        Directory.CreateDirectory(projDir);
        Directory.CreateDirectory(outDir);

        TiaPortal tia = null;
        try
        {
            Log("starting headless TIA Portal (WithoutUserInterface)...");
            tia = new TiaPortal(TiaPortalMode.WithoutUserInterface);
            Log("started; creating scratch project");
            Project proj = tia.Projects.Create(new DirectoryInfo(projDir), "HmiRef");
            Device dev = proj.Devices.CreateWithItem("OrderNumber:6AV2 123-2GB03-0AX0/17.0.0.0", "HMI_1", "HMI_1");
            Log("device created: " + dev.Name);
            HmiTarget hmi = null;
            foreach (DeviceItem di in dev.DeviceItems)
            {
                var sc = di.GetService<SoftwareContainer>();
                if (sc != null && sc.Software is HmiTarget) { hmi = (HmiTarget)sc.Software; break; }
            }
            if (hmi == null) { Log("ERROR: HmiTarget not found"); return 3; }

            foreach (string f in order)
            {
                var fi = new FileInfo(Path.Combine(inDir, f));
                try
                {
                    if (f.StartsWith("Tags"))
                        Log("IMPORT OK " + f + " -> " + string.Join(",", hmi.TagFolder.TagTables.Import(fi, ImportOptions.Override).Select(x => x.Name)));
                    else
                        Log("IMPORT OK " + f + " -> " + string.Join(",", hmi.ScreenFolder.Screens.Import(fi, ImportOptions.Override).Select(x => x.Name)));
                }
                catch (Exception ex) { Log("IMPORT FAIL " + f + ": " + ex.GetType().Name + ": " + ex.Message.Replace("\r", " ").Replace("\n", " ")); }
            }

            try
            {
                var comp = hmi.GetService<ICompilable>();
                if (comp != null)
                {
                    CompilerResult r = comp.Compile();
                    Log("COMPILE: state=" + r.State + " errors=" + r.ErrorCount + " warnings=" + r.WarningCount);
                    DumpMsgs(r.Messages, "  ");
                }
            }
            catch (Exception ex) { Log("COMPILE FAIL: " + ex.Message); }

            foreach (var tt in hmi.TagFolder.TagTables)
            {
                try { tt.Export(new FileInfo(Path.Combine(outDir, "tags_" + tt.Name + ".xml")), ExportOptions.WithDefaults); Log("EXPORT tags " + tt.Name); }
                catch (Exception ex) { Log("EXPORT FAIL tags " + tt.Name + ": " + ex.Message); }
            }
            foreach (var s in hmi.ScreenFolder.Screens)
            {
                try { s.Export(new FileInfo(Path.Combine(outDir, s.Name + ".xml")), ExportOptions.WithDefaults); Log("EXPORT screen " + s.Name); }
                catch (Exception ex) { Log("EXPORT FAIL screen " + s.Name + ": " + ex.Message); }
            }
            try { proj.Close(); } catch { }
            return 0;
        }
        catch (Exception ex)
        {
            Log("FATAL: " + ex);
            return 1;
        }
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
