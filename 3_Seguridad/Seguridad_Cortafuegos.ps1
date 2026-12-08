# Deja el cortafuegos como lo dejamos en la guia de seguridad.
param([switch]$SoloTailscale)
$ErrorActionPreference = "Stop"
Write-Host ""
Write-Host "=== HocicoOS: cortafuegos ===" -ForegroundColor Green

Write-Host "1/3 Quitando reglas anchas de python.exe..."
Get-NetFirewallRule -DisplayName "python.exe" -ErrorAction SilentlyContinue |
    Where-Object Direction -eq "Inbound" | Remove-NetFirewallRule

foreach ($v in @("Panel PC Tailscale", "Panel PC Casa")) {
    Get-NetFirewallRule -DisplayName $v -ErrorAction SilentlyContinue | Remove-NetFirewallRule
}

Write-Host "2/3 Regla de Tailscale (puerto 5000)..."
if (-not (Get-NetFirewallRule -DisplayName "HocicoOS Tailscale" -ErrorAction SilentlyContinue)) {
    New-NetFirewallRule -DisplayName "HocicoOS Tailscale" -Direction Inbound -Protocol TCP -LocalPort 5000 -RemoteAddress "100.64.0.0/10" -Action Allow -Profile Any | Out-Null
    Write-Host "    Creada."
} else {
    Enable-NetFirewallRule -DisplayName "HocicoOS Tailscale"
    Write-Host "    Ya existia, activada."
}

Write-Host "3/3 Red de casa (192.168.1.0/24)..."
Write-Host "    Sin Tailscale activa en el movil NO podras entrar si la dejas apagada."
Write-Host "    Con ella el PIN viaja sin cifrar por el Wi-Fi de casa."
if ($SoloTailscale) { $r = "n" } else { $r = Read-Host "    Permitir tambien la red de casa? (s/N)" }
if (-not (Get-NetFirewallRule -DisplayName "HocicoOS Casa" -ErrorAction SilentlyContinue)) {
    New-NetFirewallRule -DisplayName "HocicoOS Casa" -Direction Inbound -Protocol TCP -LocalPort 5000 -RemoteAddress "192.168.1.0/24" -Action Allow -Profile Any | Out-Null
}
if ($r -eq "s" -or $r -eq "S") {
    Enable-NetFirewallRule -DisplayName "HocicoOS Casa"
    Write-Host "    Red de casa PERMITIDA."
} else {
    Disable-NetFirewallRule -DisplayName "HocicoOS Casa"
    Write-Host "    Red de casa BLOQUEADA (recomendado)."
}
Write-Host ""
Get-NetFirewallRule -DisplayName "HocicoOS*" | Format-Table DisplayName, Enabled, Direction, Action -AutoSize
Write-Host "Listo." -ForegroundColor Green
if ($SoloTailscale) { Start-Sleep -Seconds 3 }
