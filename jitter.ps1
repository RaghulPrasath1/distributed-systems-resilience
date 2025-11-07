$CLIENT_URL = "http://localhost:8081/call-backend"
$BACKEND_RESET_URL = "http://localhost:8080/reset"
$BACKEND_MODE_URL = "http://localhost:8080/set-mode"

Write-Host "Step 1: without jitter" -ForegroundColor Red

Invoke-RestMethod -Uri "$BACKEND_MODE_URL/rate_limit" -Method Post | Out-Null
Invoke-RestMethod -Uri $BACKEND_RESET_URL -Method Post | Out-Null

Write-Host "Launching 5 concurrent clients...`n" -ForegroundColor White

$jobs = @()
$startTime = Get-Date

for ($i = 1; $i -le 5; $i++) {
    $job = Start-Job -ScriptBlock {
        param($url, $clientId)
        $start = Get-Date
        $attempt = 0
        $success = $false
        
        $delays = @(0, 1, 2, 4, 8)  
        
        foreach ($delay in $delays) {
            if ($attempt -gt 0) {
                Start-Sleep -Seconds $delay
            }
            $attempt++
            
            try {
                $response = Invoke-WebRequest -Uri $url -Method Get -ErrorAction Stop
                $success = $true
                break
            } catch {
            }
        }
        
        $end = Get-Date
        $duration = ($end - $start).TotalSeconds
        
        return @{
            ClientId = $clientId
            Success = $success
            Duration = $duration
            Attempts = $attempt
            StartTime = $start
        }
    } -ArgumentList "$url`?retry=false", $i
    
    $jobs += $job
}

$results1 = $jobs | Wait-Job | Receive-Job
$jobs | Remove-Job
$endTime = Get-Date
$totalDuration1 = ($endTime - $startTime).TotalSeconds

$results1 = $results1 | Sort-Object Duration

foreach ($result in $results1) {
    $color = if ($result.Success) { "Yellow" } else { "Red" }
    Write-Host "Client $($result.ClientId): Time: $([math]::Round($result.Duration, 2))s | Attempts: $($result.Attempts)" -ForegroundColor $color
}

Write-Host "`nTotal time: $([math]::Round($totalDuration1, 2))s" -ForegroundColor Cyan

Start-Sleep -Seconds 3

Write-Host "`nStep 2: with jitter" -ForegroundColor Green

Invoke-RestMethod -Uri $BACKEND_RESET_URL -Method Post | Out-Null

Write-Host "Launching 5 concurrent clients WITH jitter enabled...`n" -ForegroundColor White

$jobs = @()
$startTime = Get-Date

for ($i = 1; $i -le 5; $i++) {
    $job = Start-Job -ScriptBlock {
        param($url, $clientId)
        $start = Get-Date
        try {
            $response = Invoke-WebRequest -Uri $url -Method Get -ErrorAction Stop
            $data = $response.Content | ConvertFrom-Json
            $end = Get-Date
            $duration = ($end - $start).TotalSeconds
            
            $attempts = 1
            if ($data.retry_metadata -and $data.retry_metadata.total_attempts) {
                $attempts = $data.retry_metadata.total_attempts
            }
            
            return @{
                ClientId = $clientId
                Success = $true
                Duration = $duration
                Attempts = $attempts
            }
        } catch {
            $end = Get-Date
            $duration = ($end - $start).TotalSeconds
            return @{
                ClientId = $clientId
                Success = $false
                Duration = $duration
                Attempts = 5
            }
        }
    } -ArgumentList $CLIENT_URL, $i
    
    $jobs += $job
}

$results2 = $jobs | Wait-Job | Receive-Job
$jobs | Remove-Job
$endTime = Get-Date
$totalDuration2 = ($endTime - $startTime).TotalSeconds

$results2 = $results2 | Sort-Object Duration

foreach ($result in $results2) {
    $color = if ($result.Success) { "Green" } else { "Red" }
    Write-Host "Client $($result.ClientId): Time: $([math]::Round($result.Duration, 2))s | Attempts: $($result.Attempts)" -ForegroundColor $color
}
