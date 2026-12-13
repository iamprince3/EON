# Launch visible interactive terminals so the operator can see logs and stop either service.
$RootDir = $PSScriptRoot
$Backend = '"{0}"' -f (Join-Path $RootDir 'start_backend.ps1')
$Frontend = '"{0}"' -f (Join-Path $RootDir 'start_frontend.ps1')
Start-Process powershell.exe -ArgumentList @('-NoExit','-File',$Backend)
Start-Process powershell.exe -ArgumentList @('-NoExit','-File',$Frontend)
Write-Output 'EON: http://127.0.0.1:5173 (API: http://127.0.0.1:8000)'
