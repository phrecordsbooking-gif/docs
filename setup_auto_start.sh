#!/bin/bash
# Setup auto-start service for Ultimate Robot System
# Run this on the robot after installation

echo "============================================================"
echo "SETUP AUTO-START SERVICE"
echo "============================================================"
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo "[ERROR] Please run as root (use sudo)"
    exit 1
fi

# Check if service file exists
if [ ! -f "robot_system.service" ]; then
    echo "[ERROR] robot_system.service not found"
    exit 1
fi

# Get current directory
CURRENT_DIR=$(pwd)
ROBOT_USER=$(whoami)

# Update service file with correct paths
sed -i "s|/home/pi/robot_system|$CURRENT_DIR|g" robot_system.service
sed -i "s|User=pi|User=$ROBOT_USER|g" robot_system.service

# Copy service file
echo "[1/3] Installing service file..."
cp robot_system.service /etc/systemd/system/ultimate-robot-system.service

# Reload systemd
echo "[2/3] Reloading systemd..."
systemctl daemon-reload

# Enable service
echo "[3/3] Enabling service..."
systemctl enable ultimate-robot-system.service

echo ""
echo "============================================================"
echo "AUTO-START SETUP COMPLETE"
echo "============================================================"
echo ""
echo "Service commands:"
echo "  Start:   sudo systemctl start ultimate-robot-system"
echo "  Stop:    sudo systemctl stop ultimate-robot-system"
echo "  Status:  sudo systemctl status ultimate-robot-system"
echo "  Logs:    sudo journalctl -u ultimate-robot-system -f"
echo "  Disable: sudo systemctl disable ultimate-robot-system"
echo "============================================================"
