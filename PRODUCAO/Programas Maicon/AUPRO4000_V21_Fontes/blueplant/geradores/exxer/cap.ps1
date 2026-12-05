param([string]$out)
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System; using System.Runtime.InteropServices;
public class W { [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
[DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint f);
[DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
[DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
[StructLayout(LayoutKind.Sequential)] public struct RECT { public int L,T,R,B; } }
"@
[W]::SetProcessDPIAware() | Out-Null
$p = Get-Process TRichClient | ? { $_.MainWindowHandle -ne 0 } | select -First 1
$h=$p.MainWindowHandle; $r=New-Object W+RECT; [W]::GetWindowRect($h,[ref]$r) | Out-Null
$w=$r.R-$r.L; $ht=$r.B-$r.T; "window $($r.L),$($r.T) ${w}x${ht} title=$($p.MainWindowTitle)"
$bmp=New-Object System.Drawing.Bitmap $w,$ht; $g=[System.Drawing.Graphics]::FromImage($bmp); $dc=$g.GetHdc()
[W]::PrintWindow($h,$dc,2) | Out-Null; $g.ReleaseHdc($dc); $bmp.Save($out,[System.Drawing.Imaging.ImageFormat]::Png); "saved $out"
