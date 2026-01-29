#!/bin/bash
# Installation script for Ultimate Robot System
# Run this on the robot (Raspberry Pi / Jetson Nano)

echo "============================================================"
echo "ULTIMATE ROBOT SYSTEM - INSTALLATION"
echo "============================================================"
echo ""

# Check if running on supported platform
if [ -f /proc/device-tree/model ]; then
    MODEL=$(cat /proc/device-tree/model)
    echo "Detected hardware: $MODEL"
else
    echo "[WARN] Could not detect hardware model"
fi

# Update system
echo "[1/6] Updating system packages..."
sudo apt-get update -y
sudo apt-get upgrade -y

# Install Python dependencies
echo "[2/6] Installing Python and pip..."
sudo apt-get install -y python3 python3-pip python3-venv python3-dev

# Install system dependencies
echo "[3/6] Installing system dependencies..."
sudo apt-get install -y \
    build-essential \
    libssl-dev \
    libffi-dev \
    libjpeg-dev \
    libpng-dev \
    libopenblas-dev \
    liblapack-dev \
    libhdf5-dev \
    git \
    wget \
    curl

# Install GPIO library for Raspberry Pi
if grep -q "Raspberry Pi" /proc/device-tree/model 2>/dev/null; then
    echo "[3.5/6] Installing GPIO libraries for Raspberry Pi..."
    sudo apt-get install -y python3-rpi.gpio
fi

# Create virtual environment
echo "[4/6] Creating Python virtual environment..."
python3 -m venv robot_env
source robot_env/bin/activate

# Upgrade pip
pip install --upgrade pip setuptools wheel

# Install Python packages with compatible versions
echo "[5/6] Installing Python packages..."
pip install --no-cache-dir \
    "numpy>=1.24.0,<2.0.0" \
    "pandas>=2.0.0,<3.0.0" \
    "requests>=2.31.0" \
    "urllib3>=2.0.0" \
    "psutil>=5.9.0" \
    "cryptography>=41.0.0" \
    "python-dateutil>=2.8.0"

# Optional: Install OpenCV if needed
echo "[5.5/6] Installing OpenCV (optional)..."
pip install --no-cache-dir opencv-python-headless || echo "[WARN] OpenCV installation failed, continuing..."

# Create directories
echo "[6/6] Creating system directories..."
mkdir -p data/opportunities data/earnings data/reports
mkdir -p logs config vault state

# Set permissions
chmod +x ULTIMATE_ROBOT_SYSTEM.py
chmod 755 data logs config vault state

echo ""
echo "============================================================"
echo "INSTALLATION COMPLETE"
echo "============================================================"
echo ""
echo "Next steps:"
echo "1. Configure system: Edit config/system_config.json"
echo "2. Set environment variables (optional):"
echo "   export TWILIO_SID='your_sid'"
echo "   export TWILIO_TOKEN='your_token'"
echo "   export WISE_KEY='your_key'"
echo "3. Run system: ./start_robot_system.sh"
echo "============================================================"
