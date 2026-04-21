# Kill any stuck Python/uvicorn processes
Write-Host "Killing stuck processes..." -ForegroundColor Yellow
Get-Process -Name "python","python3","uvicorn" -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2

# Verify backend .env exists
if (-not (Test-Path "backend\.env")) {
    Write-Host "ERROR: backend\.env not found. Copy backend\.env.example and fill in credentials." -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host "Starting backend..." -ForegroundColor Green
Start-Process -FilePath "backend\.venv\Scripts\python.exe" `
    -ArgumentList "backend\start.py" `
    -WorkingDirectory (Get-Location).Path

Start-Sleep -Seconds 3

Write-Host "Starting frontend..." -ForegroundColor Green
Start-Process -FilePath "cmd.exe" `
    -ArgumentList "/k cd frontend && npm run dev" `
    -WorkingDirectory (Get-Location).Path

Start-Sleep -Seconds 2
Write-Host ""
Write-Host "Both servers starting. Open http://localhost:3000" -ForegroundColor Cyan
Read-Host "Press Enter to exit this window"
