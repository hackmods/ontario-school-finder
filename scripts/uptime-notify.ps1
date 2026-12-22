<#
  A Windows notification when a site stops answering, and another when it is back. It runs on your own PC, so it does
  not depend on GitHub's schedule, which can start an hour or more late (.github/workflows/uptime.yml still runs too).

  Try it once:         powershell -ExecutionPolicy Bypass -File scripts\uptime-notify.ps1 -Test
  Every 10 minutes:    schtasks /Create /TN "Site uptime" /SC MINUTE /MO 10 /TR "powershell -WindowStyle Hidden -ExecutionPolicy Bypass -File C:\Users\you\path\to\scripts\uptime-notify.ps1"
  Stop it:             schtasks /Delete /TN "Site uptime" /F

  A site is called down after two failed tries, 20 seconds apart, and only when a second address (-Internet) answers,
  so your own connection dropping is not reported as an outage.
#>
param(
  [string[]]$Sites = @("https://ontarioschoolfinder.ca/build.json"),
  [string]$Internet = "https://www.ontario.ca/",
  [string]$State = "$env:LOCALAPPDATA\ontario-school-finder-uptime.json",
  [switch]$Test
)
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

function Test-Answer([string]$Url) {
  try { $r = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 20 -UserAgent "ontario-school-finder-uptime/1.0"; return ($r.StatusCode -eq 200) }
  catch { return $false }
}
# any reply at all, even a refusal, proves this PC is online
function Test-Online {
  try { $null = Invoke-WebRequest -Uri $Internet -UseBasicParsing -TimeoutSec 15 -Method Head; return $true }
  catch { return ($null -ne $_.Exception.Response) }
}
function Show-Notice([string]$Title, [string]$Text) {
  $null = [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime]
  $xml = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02)
  $lines = $xml.GetElementsByTagName("text")
  $null = $lines.Item(0).AppendChild($xml.CreateTextNode($Title))
  $null = $lines.Item(1).AppendChild($xml.CreateTextNode($Text))
  $app = "{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe"
  [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($app).Show([Windows.UI.Notifications.ToastNotification]::new($xml))
}

if ($Test) { Show-Notice "Uptime alerts work" "You will see one of these when a site stops answering."; Write-Output "Sent a test notification."; exit 0 }

$was = @{}
if (Test-Path $State) { try { (Get-Content $State -Raw | ConvertFrom-Json).PSObject.Properties | ForEach-Object { $was[$_.Name] = $_.Value } } catch { } }
$now = @{}
foreach ($url in $Sites) {
  $name = ([Uri]$url).Host
  $up = Test-Answer $url
  if (-not $up) { Start-Sleep -Seconds 20; $up = Test-Answer $url }
  if (-not $up -and -not (Test-Online)) { Write-Output "This PC looks offline; nothing reported."; exit 0 }
  $now[$name] = if ($up) { "up" } else { "down" }
  if (-not $up -and $was[$name] -ne "down") { Show-Notice "$name is down" "It did not answer twice at $(Get-Date -Format 'h:mm tt')." }
  if ($up -and $was[$name] -eq "down") { Show-Notice "$name is back" "It answered at $(Get-Date -Format 'h:mm tt')." }
  Write-Output "$name $($now[$name])"
}
$now | ConvertTo-Json | Out-File -FilePath $State -Encoding utf8
