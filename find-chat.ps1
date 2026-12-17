function Get-MatchState($labels){
 if($labels -match '(?<!\d)[1-9]\d*\s*个结果|共\s*[1-9]\d*\s*个结果|\d+\s*(?:of|/)\s*[1-9]\d*'){return 'search'}
 if($labels -notmatch '没有结果|未找到|无结果|没有找到|0\s*个结果|no (results|matches)|0\s*(?:of|/)\s*0'){return 'unknown'}
 return 'empty'
}
Add-Type 'using System;using System.Runtime.InteropServices; public class FrontWin{[DllImport("user32.dll")]public static extern IntPtr GetForegroundWindow();}'
$ErrorActionPreference='Stop'
trap {'control';exit 1}
$argData=[Console]::ReadLine() | ConvertFrom-Json
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$u=[System.Windows.Automation.AutomationElement]
$h=[FrontWin]::GetForegroundWindow()
if(!(Get-Process -Name ChatGPT,Codex -ErrorAction SilentlyContinue | Where-Object {$_.MainWindowHandle -eq $h})){'wrong';exit}
$w=$u::FromHandle($h)
$ct=[System.Windows.Automation.ControlType]
function Find-Control($type){$w.FindAll([System.Windows.Automation.TreeScope]::Descendants,[System.Windows.Automation.PropertyCondition]::new($u::ControlTypeProperty,$type))}


function Get-SearchBox {
 Find-Control $ct::Edit | Where-Object {$_.Current.AutomationId -like 'content-search-input-*'} | Select-Object -First 1
}
function Test-Chat {
 if(!$h -or [FrontWin]::GetForegroundWindow() -ne $h){return $false}
 $title=Find-Control $ct::Button | Where-Object {$_.Current.ClassName -like '*conversation-header-control*' -and ($_.Current.Name.Trim() -replace '\s+',' ') -eq ($argData.title.Trim() -replace '\s+',' ')} | Select-Object -First 1
 return $null -ne $title
}
function Confirm-Chat {
 for($i=0;$i -lt 5;$i++){
  if([FrontWin]::GetForegroundWindow() -ne $h){return $false}
  if(Test-Chat){return $true}
  Start-Sleep -Milliseconds 160
 }
 return $false
}
if(!(Confirm-Chat)){'wrong';exit}
$f=Get-SearchBox
if(!$f){
 $ed=Find-Control $ct::Edit | Where-Object {$_.Current.ClassName -like 'ProseMirror*' -and $_.Current.Name -match 'Codex'} | Select-Object -First 1
 if(!$ed){
  $editors=@(Find-Control $ct::Edit | Where-Object {$_.Current.ClassName -like 'ProseMirror*' -and !$_.Current.IsOffscreen})
  if($editors.Count -ne 1){'editor';exit}
  $ed=$editors[0]
 }
 $ed.SetFocus()
 Start-Sleep -Milliseconds 200
 $shell=New-Object -ComObject WScript.Shell
 if([FrontWin]::GetForegroundWindow() -ne $h -or !$ed.Current.HasKeyboardFocus -or !(Test-Chat)){'focus';exit}
 $shell.SendKeys('^f')
 for($i=0;$i -lt 23 -and !$f;$i++){Start-Sleep -Milliseconds 100;$f=Get-SearchBox}
}
Start-Sleep -Milliseconds 200
if(!$f){'box';exit}
if(!(Confirm-Chat)){'wrong';exit}
$f.SetFocus()
$value=$f.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern)
for($n=0;$n -lt $argData.terms.Count;$n++){
 if([FrontWin]::GetForegroundWindow() -ne $h){'wrong';exit}
 if(!(Test-Chat)){'wrong';exit}
 if($n -gt 0 -and $value.Current.Value -ne $argData.terms[$n-1]){'changed';exit}
 $term=$argData.terms[$n]
 $value.SetValue($term)
 Start-Sleep -Milliseconds 950
 $f=Get-SearchBox
 if(!$f -or [FrontWin]::GetForegroundWindow() -ne $h){'changed';exit}
 $value=$f.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern)
 if($value.Current.Value -ne $term){'changed';exit}
 $par=[System.Windows.Automation.TreeWalker]::ControlViewWalker.GetParent($f)
 $labels=($par.FindAll([System.Windows.Automation.TreeScope]::Descendants,[System.Windows.Automation.Condition]::TrueCondition) | ForEach-Object {$_.Current.Name}) -join '|'
 $state=Get-MatchState $labels
 if($state -eq 'unknown' -and $n -eq 0 -and $argData.terms.Count -gt 1){
  Start-Sleep -Milliseconds 300
  $labels=($par.FindAll([System.Windows.Automation.TreeScope]::Descendants,[System.Windows.Automation.Condition]::TrueCondition) | ForEach-Object {$_.Current.Name}) -join '|'
  $state=Get-MatchState $labels
 }
 if($state -ne 'empty'){"${state}:$n";exit}
}
"empty:$($n-1)"
