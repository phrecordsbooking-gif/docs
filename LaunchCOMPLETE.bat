@echo off
title Peace-House Money Engine - Complete Edition
color 0B
cls
echo.
echo  ╔══════════════════════════════════════════════════════════════════╗
echo  ║     PEACE-HOUSE MONEY ENGINE - COMPLETE EDITION                  ║
echo  ║     Interactive Games + AI Robot + Click-to-Earn + 12 Methods    ║
echo  ╠══════════════════════════════════════════════════════════════════╣
echo  ║                                                                  ║
echo  ║   INTERACTIVE FEATURES:                                           ║
echo  ║   - Click-to-Earn (Every click = money!)                         ║
echo  ║   - Interactive AI Robot Companion                               ║
echo  ║   - Mini-Games (Clicker, Memory, Reaction, Puzzle)                ║
echo  ║   - Achievement System                                            ║
echo  ║   - Daily Bonuses                                                 ║
echo  ║                                                                  ║
echo  ║   12 MONEY-MAKING METHODS:                                        ║
echo  ║   1. Crypto Faucets (Auto)                                        ║
echo  ║   2. Airdrop Hunting (Auto)                                      ║
echo  ║   3. Multi-Algorithm Mining (Auto)                                ║
echo  ║   4. Revenue Games (Auto)                                         ║
echo  ║   5. Bounty Hunting (Auto)                                        ║
echo  ║   6. Staking Rewards (Auto)                                      ║
echo  ║   7. Referral Commissions (Auto)                                  ║
echo  ║   8. Click-to-Earn (Interactive)                                  ║
echo  ║   9. Mini-Games (Interactive)                                     ║
echo  ║   10. AI Robot Tasks (Auto)                                       ║
echo  ║   11. Daily Bonuses (Interactive)                                 ║
echo  ║   12. Achievement Rewards (Auto)                                 ║
echo  ║                                                                  ║
echo  ║   AUTO-CONFIGURED: Payment APIs loaded from existing configs!    ║
echo  ║                                                                  ║
echo  ╚══════════════════════════════════════════════════════════════════╝
echo.

cd /d "%~dp0"

python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found! Please install Python from python.org
    pause
    exit /b 1
)

echo Starting Complete Edition...
echo Auto-loading payment API configurations...
echo.

python PeaceHouseMoneyEngine_COMPLETE.py

if errorlevel 1 (
    echo.
    echo [ERROR] Application encountered an error.
    pause
)
