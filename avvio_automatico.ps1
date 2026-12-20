<#
FA-01: avvio dello swarm insieme a Windows. Lo decide e lo esegue il Moderatore: nessuno script dello swarm lo lancia.

  .\avvio_automatico.ps1              mostra lo stato (collegamento presente? server acceso?)
  .\avvio_automatico.ps1 -Installa    crea un collegamento nella cartella Esecuzione automatica dell'utente:
                                      all'accesso a Windows parte il custode (senza finestra), che tiene acceso il server
  .\avvio_automatico.ps1 -Rimuovi     toglie il collegamento (il server acceso in quel momento non viene toccato)
  .\avvio_automatico.ps1 -Ferma       chiede al custode di chiudere il server e terminare

Non servono diritti di amministratore. Viene creato un solo file: "Swarm cerebrale.lnk" nella cartella
Esecuzione automatica dell'utente. Il server resta in ascolto solo su 127.0.0.1.
Con il server acceso all'avvio lo swarm NON lavora da solo, a meno che l'autonomia sia accesa nell'interfaccia
(scheda Proposte): in quel caso riprende la coda e scrive proposte solo a PC libero.
#>
param([switch]$Installa, [switch]$Rimuovi, [switch]$Ferma)

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$pythonw = Join-Path $root ".venv\Scripts\pythonw.exe"
$custode = Join-Path $root "swarm\custode.py"
$link = Join-Path ([Environment]::GetFolderPath("Startup")) "Swarm cerebrale.lnk"
$stop = Join-Path $root "memory\custode.stop"

if ($Installa) {
    if (-not (Test-Path $pythonw)) { Write-Host "Non trovo $pythonw"; exit 1 }
    $sh = New-Object -ComObject WScript.Shell
    $s = $sh.CreateShortcut($link)
    $s.TargetPath = $pythonw
    $s.Arguments = '"' + $custode + '"'
    $s.WorkingDirectory = $root
    $s.Description = "Swarm cerebrale: custode del server locale (127.0.0.1)"
    $s.Save()
    Write-Host "Creato: $link"
    Write-Host "Al prossimo accesso a Windows il custode avvia il server. Per avviarlo subito:"
    Write-Host "  & `"$pythonw`" `"$custode`""
}
elseif ($Rimuovi) {
    if (Test-Path $link) { Remove-Item $link -Confirm:$false; Write-Host "Tolto: $link" }
    else { Write-Host "Nessun collegamento da togliere." }
}
elseif ($Ferma) {
    New-Item -ItemType File -Path $stop -Force | Out-Null
    Write-Host "Richiesta di arresto scritta in $stop : il custode chiude il server entro pochi secondi."
}
else {
    $port = (Get-Content (Join-Path $root "swarm\config.json") -Raw -Encoding UTF8 | ConvertFrom-Json).port
    $on = $false
    try { $c = New-Object Net.Sockets.TcpClient; $c.Connect("127.0.0.1", $port); $on = $c.Connected; $c.Close() } catch {}
    Write-Host ("Avvio con Windows: " + $(if (Test-Path $link) { "attivo ($link)" } else { "non attivo" }))
    Write-Host ("Server sulla porta ${port}: " + $(if ($on) { "acceso  ->  http://127.0.0.1:$port" } else { "spento" }))
}
