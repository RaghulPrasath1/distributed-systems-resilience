$CLIENT_URL = "http://localhost:8081/call-backend"
$RESET_URL = "http://localhost:8080/reset"

Write-Host "Resetting Backend" -ForegroundColor Cyan
try {
    Invoke-RestMethod -Uri $RESET_URL -Method Post | Out-Null
    Write-Host "Backend reset complete`n" -ForegroundColor Green
} catch {
    Write-Host "Warning: Could not reset backend`n" -ForegroundColor Yellow
}

Start-Sleep -Seconds 2

Write-Host "PHASE 1: Triggering Circuit Breaker" -ForegroundColor Yellow

for ($i = 1; $i -le 5; $i++) {
    try {
        $response = Invoke-WebRequest -Uri $CLIENT_URL -Method Get -ErrorAction Stop
        $data = $response.Content | ConvertFrom-Json
        Write-Host "[$i] 200 OK: $($data.client_status)" -ForegroundColor Green
    } catch {
        $status = $_.Exception.Response.StatusCode.value__
        Write-Host "[$i] $status ERROR: Backend failure" -ForegroundColor Red
    }
    Start-Sleep -Milliseconds 500
}

Write-Host "`n PHASE 2: Circuit OPEN - Fast Failing" -ForegroundColor Yellow

for ($i = 6; $i -le 15; $i++) {
    try {
        $response = Invoke-WebRequest -Uri $CLIENT_URL -Method Get -ErrorAction Stop
        $data = $response.Content | ConvertFrom-Json
        Write-Host "[$i] 200 OK: $($data.client_status)" -ForegroundColor Green
    } catch {
        $status = $_.Exception.Response.StatusCode.value__
        if ($_.ErrorDetails.Message) {
            $errorMsg = ($_.ErrorDetails.Message | ConvertFrom-Json).error
            Write-Host "[$i] $status - $errorMsg" -ForegroundColor Yellow
        } else {
            Write-Host "[$i] $status - Circuit breaker is OPEN" -ForegroundColor Yellow
        }
    }
    Start-Sleep -Milliseconds 300
}

Write-Host "`nWaiting 35 seconds for reset timeout..." -ForegroundColor Cyan
Start-Sleep -Seconds 35

Write-Host "`nPHASE 3: HALF-OPEN - Recovery" -ForegroundColor Yellow

try {
    $response = Invoke-WebRequest -Uri $CLIENT_URL -Method Get -ErrorAction Stop
    $data = $response.Content | ConvertFrom-Json
    Write-Host "[16] 200 OK: Circuit CLOSED - Backend recovered" -ForegroundColor Green
} catch {
    $status = $_.Exception.Response.StatusCode.value__
    Write-Host "[16] $status ERROR: Recovery failed, circuit re-opens" -ForegroundColor Red
}

Write-Host "`n PHASE 4: Circuit RE-OPENED - Fast Failing Again" -ForegroundColor Yellow

for ($i = 17; $i -le 20; $i++) {
    try {
        $response = Invoke-WebRequest -Uri $CLIENT_URL -Method Get -ErrorAction Stop
        $data = $response.Content | ConvertFrom-Json
        Write-Host "[$i] 200 OK: $($data.client_status)" -ForegroundColor Green
    } catch {
        $status = $_.Exception.Response.StatusCode.value__
        if ($_.ErrorDetails.Message) {
            $errorMsg = ($_.ErrorDetails.Message | ConvertFrom-Json).error
            Write-Host "[$i] $status - $errorMsg" -ForegroundColor Yellow
        } else {
            Write-Host "[$i] $status - Circuit breaker is OPEN" -ForegroundColor Yellow
        }
    }
    Start-Sleep -Milliseconds 300
}

Write-Host "`nWaiting 35 seconds for reset timeout..." -ForegroundColor Cyan
Start-Sleep -Seconds 35

Write-Host "`nPHASE 5: HALF-OPEN - Second Recovery Attempt" -ForegroundColor Yellow

try {
    $response = Invoke-WebRequest -Uri $CLIENT_URL -Method Get -ErrorAction Stop
    $data = $response.Content | ConvertFrom-Json
    Write-Host "[21] 200 OK: Circuit CLOSED - Backend recovered" -ForegroundColor Green
} catch {
    $status = $_.Exception.Response.StatusCode.value__
    Write-Host "[21] $status ERROR: Recovery failed" -ForegroundColor Red
}

Write-Host "`n PHASE 6: Normal Operation Resumed" -ForegroundColor Yellow

for ($i = 22; $i -le 25; $i++) {
    try {
        $response = Invoke-WebRequest -Uri $CLIENT_URL -Method Get -ErrorAction Stop
        $data = $response.Content | ConvertFrom-Json
        Write-Host "[$i] 200 OK: $($data.client_status)" -ForegroundColor Green
    } catch {
        $status = $_.Exception.Response.StatusCode.value__
        Write-Host "[$i] $status ERROR" -ForegroundColor Red
    }
    Start-Sleep -Milliseconds 500
}