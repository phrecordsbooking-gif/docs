@echo off
REM Windows batch script to deploy system to robot
REM Usage: deploy_to_robot.bat [robot_ip] [username]

setlocal

if "%1"=="" (
    echo [ERROR] Robot IP address required
    echo Usage: deploy_to_robot.bat [robot_ip] [username]
    echo Example: deploy_to_robot.bat 192.168.1.100 pi
    exit /b 1
)

set ROBOT_IP=%1
set ROBOT_USER=%2
if "%ROBOT_USER%"=="" set ROBOT_USER=pi
set ROBOT_PATH=/home/%ROBOT_USER%/robot_system

echo ============================================================
echo DEPLOY ULTIMATE ROBOT SYSTEM TO ROBOT
echo ============================================================
echo.

echo [1/4] Testing connection to robot...
ssh -o ConnectTimeout=5 %ROBOT_USER%@%ROBOT_IP% "echo Connection successful"
if errorlevel 1 (
    echo [ERROR] Cannot connect to robot
    echo Please check:
    echo   - Robot IP: %ROBOT_IP%
    echo   - Username: %ROBOT_USER%
    echo   - SSH is set up
    pause
    exit /b 1
)

echo [2/4] Creating directory on robot...
ssh %ROBOT_USER%@%ROBOT_IP% "mkdir -p %ROBOT_PATH%"

echo [3/4] Transferring files...
scp ULTIMATE_ROBOT_SYSTEM.py %ROBOT_USER%@%ROBOT_IP%:%ROBOT_PATH%/
scp install_robot_system.sh %ROBOT_USER%@%ROBOT_IP%:%ROBOT_PATH%/
scp start_robot_system.sh %ROBOT_USER%@%ROBOT_IP%:%ROBOT_PATH%/
scp requirements.txt %ROBOT_USER%@%ROBOT_IP%:%ROBOT_PATH%/

echo [4/4] Setting permissions...
ssh %ROBOT_USER%@%ROBOT_IP% "cd %ROBOT_PATH% && chmod +x *.sh *.py"

echo.
echo ============================================================
echo DEPLOYMENT COMPLETE
echo ============================================================
echo.
echo Next steps on robot:
echo 1. SSH to robot: ssh %ROBOT_USER%@%ROBOT_IP%
echo 2. Navigate: cd %ROBOT_PATH%
echo 3. Install: ./install_robot_system.sh
echo 4. Start: ./start_robot_system.sh
echo ============================================================
pause
