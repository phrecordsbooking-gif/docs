# PowerShell script to deploy system to robot
# Run this from Windows to transfer files to robot

param(
    [Parameter(Mandatory=$true)]
    [string]$RobotIP,
    
    [Parameter(Mandatory=$false)]
    [string]$RobotUser = "pi",
    
    [Parameter(Mandatory=$false)]
    [string]$RobotPath = "/home/pi/robot_system"
)

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "DEPLOY ULTIMATE ROBOT SYSTEM TO ROBOT" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# Check if SSH is available
if (-not (Get-Command ssh -ErrorAction SilentlyContinue)) {
    Write-Host "[ERROR] SSH not found. Please install OpenSSH or use WinSCP." -ForegroundColor Red
    exit 1
}

# Files to transfer
$filesToTransfer = @(
    "ULTIMATE_ROBOT_SYSTEM.py",
    "install_robot_system.sh",
    "start_robot_system.sh",
    "requirements.txt"
)

# Check if files exist
$missingFiles = @()
foreach ($file in $filesToTransfer) {
    if (-not (Test-Path $file)) {
        $missingFiles += $file
    }
}

if ($missingFiles.Count -gt 0) {
    Write-Host "[ERROR] Missing files:" -ForegroundColor Red
    foreach ($file in $missingFiles) {
        Write-Host "  - $file" -ForegroundColor Red
    }
    exit 1
}

Write-Host "[1/4] Testing connection to robot..." -ForegroundColor Yellow
$testConnection = ssh -o ConnectTimeout=5 -o BatchMode=yes "$RobotUser@$RobotIP" "echo 'Connection successful'" 2>&1

if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERROR] Cannot connect to robot. Please check:" -ForegroundColor Red
    Write-Host "  - Robot IP: $RobotIP" -ForegroundColor Red
    Write-Host "  - Username: $RobotUser" -ForegroundColor Red
    Write-Host "  - SSH key is set up" -ForegroundColor Red
    Write-Host ""
    Write-Host "You may need to enter password manually." -ForegroundColor Yellow
    Write-Host "Or set up SSH keys: ssh-copy-id $RobotUser@$RobotIP" -ForegroundColor Yellow
}

Write-Host "[2/4] Creating directory on robot..." -ForegroundColor Yellow
ssh "$RobotUser@$RobotIP" "mkdir -p $RobotPath"

Write-Host "[3/4] Transferring files..." -ForegroundColor Yellow
foreach ($file in $filesToTransfer) {
    Write-Host "  Transferring: $file" -ForegroundColor Gray
    scp $file "$RobotUser@${RobotIP}:$RobotPath/"
    if ($LASTEXITCODE -eq 0) {
        Write-Host "    [OK] $file transferred" -ForegroundColor Green
    } else {
        Write-Host "    [FAIL] $file transfer failed" -ForegroundColor Red
    }
}

Write-Host "[4/4] Setting permissions..." -ForegroundColor Yellow
ssh "$RobotUser@$RobotIP" "cd $RobotPath && chmod +x *.sh *.py"

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "DEPLOYMENT COMPLETE" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next steps on robot:" -ForegroundColor Yellow
Write-Host "1. SSH to robot: ssh $RobotUser@$RobotIP" -ForegroundColor White
Write-Host "2. Navigate: cd $RobotPath" -ForegroundColor White
Write-Host "3. Install: ./install_robot_system.sh" -ForegroundColor White
Write-Host "4. Start: ./start_robot_system.sh" -ForegroundColor White
Write-Host "============================================================" -ForegroundColor Cyan
