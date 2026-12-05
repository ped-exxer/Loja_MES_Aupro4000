param([int]$idx)
# Clique sintético (PostMessage) num dos 6 botões de navegação do cabeçalho. Não move o cursor real.
Add-Type @"
using System; using System.Runtime.InteropServices;
public class M { [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
[DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
[DllImport("user32.dll")] public static extern bool ScreenToClient(IntPtr h, ref POINT p);
[StructLayout(LayoutKind.Sequential)] public struct POINT { public int X,Y; } }
"@
[M]::SetProcessDPIAware() | Out-Null
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$p = Get-Process TRichClient | ? { $_.MainWindowHandle -ne 0 } | select -First 1
$h=$p.MainWindowHandle
$root=[System.Windows.Automation.AutomationElement]::FromHandle($h)
$cond=New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ControlTypeProperty,[System.Windows.Automation.ControlType]::Button)
$btns=@($root.FindAll([System.Windows.Automation.TreeScope]::Descendants,$cond))
$top=($btns | % { $_.Current.BoundingRectangle.Y } | Measure-Object -Minimum).Minimum
$hdr=@($btns | ? { [math]::Abs($_.Current.BoundingRectangle.Y - $top) -lt 5 } | sort { $_.Current.BoundingRectangle.X })
if($hdr.Count -ne 6){ "ABORT: $($hdr.Count) botões no topo"; exit 1 }
$r=$hdr[$idx].Current.BoundingRectangle
$pt=New-Object M+POINT; $pt.X=[int]($r.X+$r.Width/2); $pt.Y=[int]($r.Y+$r.Height/2)
[M]::ScreenToClient($h,[ref]$pt) | Out-Null
$l=[IntPtr](($pt.Y -shl 16) -bor ($pt.X -band 0xFFFF))
[M]::PostMessage($h,0x200,[IntPtr]0,$l) | Out-Null; Start-Sleep -Milliseconds 150
[M]::PostMessage($h,0x201,[IntPtr]1,$l) | Out-Null; Start-Sleep -Milliseconds 120
[M]::PostMessage($h,0x202,[IntPtr]0,$l) | Out-Null
"clicked nav $idx at client $($pt.X),$($pt.Y) (rect $r)"
