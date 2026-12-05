using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Collections.Generic;
using Siemens.Engineering;
using Siemens.Engineering.HW;
using Siemens.Engineering.SW;
using Siemens.Engineering.SW.Blocks;
using Siemens.Engineering.SW.Tags;
using Siemens.Engineering.SW.ExternalSources;

// TiaTool.exe plan <file> -> data-driven program changes on PLC_1.
// Plan file: one step per line, "#" = comment. Fields separated by "|". Paths are relative to scratchpad\prog.
//   EXPORT <subdir>                         read-only export of PLC_1 software (blocks/tags) into scratchpad\<subdir>
//   BACKUP <label>                          archive into <projeto>_Backups (mandatory before BEGIN)
//   SAVE                                    save the project (Archive refuses a project with unsaved changes)
//   BEGIN                                   exclusive access + transaction (rolled back if any step fails)
//   TAGSET table|name|type|addr|comment     create tag in table, or update type/addr/comment if it exists (any table)
//   TAGREN old|new                          rename tag (references follow)
//   TAGDEL name
//   SRC <file>                              external source -> generate blocks (overwrites same-name blocks)
//   XML <file>                              import block XML (Override)
//   BLOCKNUM name|number                    force block number
//   BLOCKDEL name
//   SRCDEL name                             delete external source (e.g. DB_BYPASS_TESTE.db)
//   SRCADD name|file                        add external source from file without generating blocks
//   BLOCKREN old|new                        rename block (number kept; callers follow)
//   BLOCKATTR name|attr[|value]             read (and optionally set) a block attribute, e.g. CyclicTime
//   BACKUPOK <path>                         recovery only: accept an existing backup made just before this change
//   TODEL name                              delete technology object (PID instance DB)
//   END                                     compile inside transaction; commit only if no failed step and 0 errors
//   COMPILE                                 compile PLC_1 SW and HW; save only if no failed step and 0 errors
// Never downloads, never closes TIA/project.
partial class Program
{
    static string PlanFile;
    static Language PlanLang;

    static PlcBlock FindBlock(PlcSoftware plc, string name)
    {
        var acc = new List<Tuple<string, PlcBlock>>();
        CollectBlocks(plc.BlockGroup, "", acc);
        return acc.Select(t => t.Item2).FirstOrDefault(b => b.Name == name);
    }

    static PlcTag FindTag(PlcSoftware plc, string name, out PlcTagTable table)
    {
        var tables = new List<PlcTagTable>();
        CollectTagTables(plc.TagTableGroup, tables);
        foreach (var t in tables)
        {
            var tg = t.Tags.Find(name);
            if (tg != null) { table = t; return tg; }
        }
        table = null;
        return null;
    }

    static string ProgPath(string f) { return Path.IsPathRooted(f) ? f : Path.Combine(ScratchDir, "prog", f); }

    static string ExMsg(Exception ex)
    {
        var sb = new StringBuilder(ex.GetType().Name + ": " + ex.Message);
        var e = ex.InnerException;
        while (e != null) { sb.Append(" | INNER: " + e.Message); e = e.InnerException; }
        return sb.ToString();
    }

    static int DoCompile(PlcSoftware plc, DeviceItem cpu, string tag)
    {
        Console.WriteLine("\n=== COMPILE PLC_1 SW (" + tag + ") ...");
        var r1 = plc.GetService<Siemens.Engineering.Compiler.ICompilable>().Compile();
        Console.WriteLine("SW compile state=" + r1.State + " errors=" + r1.ErrorCount + " warnings=" + r1.WarningCount);
        PrintMsgs(r1.Messages, "  ", 0);
        Console.WriteLine("\n=== COMPILE PLC_1 HW+SW (" + tag + ") ...");
        var r2 = cpu.GetService<Siemens.Engineering.Compiler.ICompilable>().Compile();
        Console.WriteLine("HW+SW compile state=" + r2.State + " errors=" + r2.ErrorCount + " warnings=" + r2.WarningCount);
        PrintMsgs(r2.Messages, "  ", 0);
        int r3 = (ProjRef != null && !NoHmiCompile) ? CompileHmi(ProjRef, tag) : 0;
        return r1.ErrorCount + r2.ErrorCount + r3;
    }

    static int RunPlan(Project proj, TiaPortal tia)
    {
        string planPath = ProgPath(PlanFile);
        if (!File.Exists(planPath)) { Console.WriteLine("ERROR: plan not found " + planPath); return 4; }
        var lines = File.ReadAllLines(planPath, Encoding.UTF8);
        DeviceItem cpu;
        var plc = GetPlc(proj, out cpu);
        if (plc == null) { Console.WriteLine("ERROR: PLC_1 software not found. No changes made."); return 4; }
        try { PlanLang = proj.LanguageSettings.EditingLanguage; } catch { }
        ProjRef = proj;
        var cmds = lines.Select(l => l.Trim()).Where(l => l.Length > 0 && !l.StartsWith("#")).Select(l => l.Split(' ')[0].ToUpperInvariant()).ToList();
        bool testOnly = cmds.Contains("ENDTEST") && !cmds.Contains("END") && !cmds.Contains("COMPILE");
        bool keepGoing = cmds.Contains("KEEPGOING") && testOnly;
        NoHmiCompile = cmds.Contains("NOHMICOMPILE");
        if (NoHmiCompile) Console.WriteLine("NOHMICOMPILE: only PLC_1 is compiled (HMI_1 is not touched)");
        if (testOnly) Console.WriteLine("TEST-ONLY PLAN: everything is rolled back at ENDTEST (no backup needed)" + (keepGoing ? ", keep going after failures" : ""));

        int failures = 0;
        bool backupOk = false, changed = false, committed = false;
        ExclusiveAccess access = null;
        Transaction trans = null;
        try
        {
            for (int i = 0; i < lines.Length; i++)
            {
                string line = lines[i].Trim();
                if (line.Length == 0 || line.StartsWith("#")) continue;
                int sp = line.IndexOf(' ');
                string cmd = (sp < 0 ? line : line.Substring(0, sp)).ToUpperInvariant();
                string arg = sp < 0 ? "" : line.Substring(sp + 1).Trim();
                var f = arg.Split('|').Select(x => x.Trim()).ToArray();
                Console.WriteLine("\n>> [" + (i + 1) + "] " + line);
                if (cmd == "KEEPGOING" || cmd == "NOHMICOMPILE") continue;
                if (failures > 0 && !keepGoing && cmd != "END" && cmd != "ENDTEST" && cmd != "COMPILE") { Console.WriteLine("   skipped (previous failure)"); continue; }
                bool isChange = !(cmd == "EXPORT" || cmd == "BACKUP" || cmd == "SAVE" || cmd == "BACKUPOK" || cmd == "BEGIN" || cmd == "END" || cmd == "ENDTEST" || cmd == "COMPILE" || cmd == "HMIPROBE" || cmd == "HMIEXPORT" || cmd == "EOMINFO" || cmd == "MODCHECK" || cmd == "SYSCONST" || cmd == "DPRECORD");
                if (isChange && !backupOk && !testOnly) { Console.WriteLine("ERROR: change step before successful BACKUP. Aborting."); failures++; continue; }
                if (isChange && trans == null) { Console.WriteLine("ERROR: change step outside BEGIN/END. Aborting."); failures++; continue; }
                try
                {
                    switch (cmd)
                    {
                        case "EXPORT":
                            Out = Path.Combine(ScratchDir, arg);
                            foreach (var sub in new[] { "", "blocks", "sources", "tags", "types", "misc" }) Directory.CreateDirectory(Path.Combine(Out, sub));
                            ExportPlc(plc);
                            Console.WriteLine("   export done -> " + Out);
                            break;
                        case "BACKUP":
                            backupOk = Backup(proj, arg);
                            if (!backupOk) { Console.WriteLine("STOP: backup failed, no changes made."); return 3; }
                            break;
                        case "BEGIN":
                            access = tia.ExclusiveAccess("Claude: adaptando o programa do PLC_1 (AUPRO4000)");
                            trans = access.Transaction(proj, "Adaptação do programa PLC_1 ao painel AUPRO4000");
                            Console.WriteLine("   transaction started");
                            break;
                        case "TAGSET":
                            {
                                PlcTagTable owner;
                                var tg = FindTag(plc, f[1], out owner);
                                if (tg == null)
                                {
                                    var tables = new List<PlcTagTable>();
                                    CollectTagTables(plc.TagTableGroup, tables);
                                    var table = tables.FirstOrDefault(t => t.Name == f[0]) ?? plc.TagTableGroup.TagTables.Create(f[0]);
                                    tg = table.Tags.Create(f[1], f[2], f[3]);
                                    Console.WriteLine("   created " + tg.Name + " " + tg.DataTypeName + " " + tg.LogicalAddress + " in " + table.Name);
                                }
                                else
                                {
                                    if (f[2].Length > 0 && tg.DataTypeName != f[2]) tg.DataTypeName = f[2];
                                    if (f[3].Length > 0 && tg.LogicalAddress != f[3]) tg.LogicalAddress = f[3];
                                    Console.WriteLine("   updated " + tg.Name + " " + tg.DataTypeName + " " + tg.LogicalAddress + " (" + owner.Name + ")");
                                }
                                if (f.Length > 4 && f[4].Length > 0) SetComment(tg.Comment, PlanLang, f[4]);
                                changed = true;
                            }
                            break;
                        case "TAGREN":
                            {
                                PlcTagTable owner;
                                var tg = FindTag(plc, f[0], out owner);
                                if (tg == null)
                                {
                                    var already = FindTag(plc, f[1], out owner);
                                    if (already != null) { Console.WriteLine("   already renamed: " + f[1]); break; }
                                    throw new Exception("tag not found: " + f[0]);
                                }
                                tg.Name = f[1];
                                Console.WriteLine("   renamed " + f[0] + " -> " + tg.Name);
                                changed = true;
                            }
                            break;
                        case "TAGDEL":
                            {
                                PlcTagTable owner;
                                var tg = FindTag(plc, f[0], out owner);
                                if (tg == null) Console.WriteLine("   not found (ok)");
                                else { tg.Delete(); Console.WriteLine("   deleted"); changed = true; }
                            }
                            break;
                        case "SRC":
                            {
                                string path = ProgPath(arg);
                                string text = File.ReadAllText(path, Encoding.UTF8);
                                string name = Path.GetFileName(path);
                                string stage = Path.Combine(ScratchDir, "prog", "_stage_" + name);
                                File.WriteAllText(stage, text, new UTF8Encoding(true));
                                var old = plc.ExternalSourceGroup.ExternalSources.Find(name);
                                if (old != null) old.Delete();
                                var src = plc.ExternalSourceGroup.ExternalSources.CreateFromFile(name, stage);
                                src.GenerateBlocksFromSource(GenerateBlockOption.None);
                                Console.WriteLine("   generated from " + name);
                                changed = true;
                            }
                            break;
                        case "SAVE":
                            // save the project as it is (needed before BACKUP when TIA reports unsaved changes)
                            proj.Save();
                            Console.WriteLine("   project saved");
                            break;
                        case "BACKUPOK":
                            {
                                // Recovery: accept a backup already made by an earlier run of the same change (file must exist in <projeto>_Backups)
                                var fi = new FileInfo(arg);
                                if (!fi.Exists || fi.Length == 0) throw new Exception("backup file not found: " + arg);
                                backupOk = true;
                                Console.WriteLine("   using existing backup " + fi.FullName + " size=" + fi.Length);
                            }
                            break;
                        case "BLOCKATTR":
                            {
                                var b = FindBlock(plc, f[0]);
                                if (b == null) throw new Exception("block not found: " + f[0]);
                                object cur = b.GetAttribute(f[1]);
                                Console.WriteLine("   " + b.Name + "." + f[1] + " = " + cur + " (" + (cur == null ? "null" : cur.GetType().Name) + ")");
                                if (f.Length > 2 && f[2].Length > 0)
                                {
                                    object v = f[2];
                                    if (cur is bool) v = bool.Parse(f[2]);
                                    else if (cur is int) v = int.Parse(f[2]);
                                    else if (cur is long) v = long.Parse(f[2]);
                                    else if (cur is double) v = double.Parse(f[2], System.Globalization.CultureInfo.InvariantCulture);
                                    else if (cur is TimeSpan) v = TimeSpan.FromMilliseconds(double.Parse(f[2], System.Globalization.CultureInfo.InvariantCulture));
                                    else if (cur != null && cur.GetType().IsEnum) v = Enum.Parse(cur.GetType(), f[2]);
                                    b.SetAttribute(f[1], v);
                                    Console.WriteLine("   -> " + b.GetAttribute(f[1]));
                                    changed = true;
                                }
                            }
                            break;
                        case "BLOCKREN":
                            {
                                var b = FindBlock(plc, f[0]);
                                if (b == null)
                                {
                                    if (FindBlock(plc, f[1]) != null) { Console.WriteLine("   already renamed: " + f[1]); break; }
                                    throw new Exception("block not found: " + f[0]);
                                }
                                int num = b.Number;
                                b.SetAttribute("Name", f[1]);
                                Console.WriteLine("   renamed " + f[0] + " -> " + b.Name + " (number " + b.Number + ")");
                                if (b.Number != num) throw new Exception("block number changed on rename");
                                changed = true;
                            }
                            break;
                        case "SRCADD":
                            {
                                // add an external source file WITHOUT generating blocks (keeps sources in sync with the blocks)
                                string path = ProgPath(f[1]);
                                var old = plc.ExternalSourceGroup.ExternalSources.Find(f[0]);
                                if (old != null) old.Delete();
                                plc.ExternalSourceGroup.ExternalSources.CreateFromFile(f[0], path);
                                Console.WriteLine("   external source " + f[0] + " <- " + path);
                                changed = true;
                            }
                            break;
                        case "SRCDEL":
                            {
                                var old = plc.ExternalSourceGroup.ExternalSources.Find(f[0]);
                                if (old == null) Console.WriteLine("   external source not found (ok)");
                                else { old.Delete(); Console.WriteLine("   deleted external source " + f[0]); changed = true; }
                            }
                            break;
                        case "XML":
                            {
                                var res = plc.BlockGroup.Blocks.Import(new FileInfo(ProgPath(arg)), ImportOptions.Override);
                                foreach (var b in res) Console.WriteLine("   imported " + b.Name + " #" + b.Number);
                                changed = true;
                            }
                            break;
                        case "BLOCKNUM":
                            {
                                var b = FindBlock(plc, f[0]);
                                if (b == null) throw new Exception("block not found: " + f[0]);
                                int n = int.Parse(f[1]);
                                if (b.Number != n) { b.AutoNumber = false; b.Number = n; }
                                Console.WriteLine("   " + b.Name + " number=" + b.Number);
                                changed = true;
                            }
                            break;
                        case "BLOCKDEL":
                            {
                                var b = FindBlock(plc, f[0]);
                                if (b == null) Console.WriteLine("   not found (ok)");
                                else { b.Delete(); Console.WriteLine("   deleted"); changed = true; }
                            }
                            break;
                        case "TODEL":
                            {
                                var to = plc.TechnologicalObjectGroup.TechnologicalObjects.Find(f[0]);
                                if (to == null) Console.WriteLine("   not found (ok)");
                                else { to.Delete(); Console.WriteLine("   deleted TO " + f[0]); changed = true; }
                            }
                            break;
                        case "END":
                            if (trans == null) { Console.WriteLine("   no transaction"); break; }
                            if (failures == 0)
                            {
                                int errs = -1;
                                try { errs = DoCompile(plc, cpu, "inside transaction"); }
                                catch (Exception ex) { Console.WriteLine("   compile inside transaction not possible: " + ExMsg(ex)); }
                                if (errs > 0) { failures++; Console.WriteLine("   compile errors -> ROLLBACK"); }
                            }
                            if (failures == 0) { trans.CommitOnDispose(); committed = true; Console.WriteLine("   COMMIT"); }
                            else Console.WriteLine("   ROLLBACK (failures=" + failures + ") - project returned to the state before BEGIN");
                            trans.Dispose(); trans = null;
                            access.Dispose(); access = null;
                            break;
                        case "ENDTEST":
                            if (trans == null) { Console.WriteLine("   no transaction"); break; }
                            try { DoCompile(plc, cpu, "test inside transaction"); }
                            catch (Exception ex) { Console.WriteLine("   compile inside transaction not possible: " + ExMsg(ex)); }
                            Console.WriteLine("   TEST ROLLBACK - project returned to the state before BEGIN");
                            trans.Dispose(); trans = null;
                            access.Dispose(); access = null;
                            break;
                        case "COMPILE":
                            if (!committed || failures > 0) { Console.WriteLine("   skipped (nothing committed or failures)"); break; }
                            int e2 = DoCompile(plc, cpu, "after commit");
                            if (e2 == 0) { proj.Save(); Console.WriteLine("PROJECT SAVED."); }
                            else { failures++; Console.WriteLine("NOT SAVED (compile errors) - changes are committed but unsaved!"); }
                            break;
                        default:
                            if (!HmiStep(proj, plc, cmd, arg, f, ref changed) && !EomStep(proj, cmd, f, ref changed) && !LoteStep(proj, plc, cmd, f, ref changed)) throw new Exception("unknown step " + cmd);
                            break;
                    }
                }
                catch (Exception ex)
                {
                    failures++;
                    Console.WriteLine("   STEP FAILED: " + ExMsg(ex));
                }
            }
        }
        finally
        {
            if (trans != null) { Console.WriteLine("Transaction not ended -> ROLLBACK"); try { trans.Dispose(); } catch { } }
            if (access != null) { try { access.Dispose(); } catch { } }
        }
        Console.WriteLine("\nPLAN DONE: failures=" + failures + " changed=" + changed + " committed=" + committed);
        return failures == 0 ? 0 : 5;
    }
}
