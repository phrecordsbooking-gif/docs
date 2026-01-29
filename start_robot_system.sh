#!/bin/bash
# Startup script for Ultimate Robot System
# Run this to start the system on the robot

echo "============================================================"
echo "STARTING ULTIMATE ROBOT SYSTEM"
echo "============================================================"
echo ""

# Activate virtual environment if it exists
if [ -d "robot_env" ]; then
    echo "[INFO] Activating virtual environment..."
    source robot_env/bin/activate
fi

# Check if Python 3 is available
if ! command -v python3 &> /dev/null; then
    echo "[ERROR] Python 3 not found. Please install Python 3."
    exit 1
fi

# Check if main script exists
if [ ! -f "ULTIMATE_ROBOT_SYSTEM.py" ]; then
    echo "[ERROR] ULTIMATE_ROBOT_SYSTEM.py not found."
    exit 1
fi

# Make script executable
chmod +x ULTIMATE_ROBOT_SYSTEM.py

# Create log directory
mkdir -p logs

# Start the system
echo "[INFO] Starting Ultimate Robot System..."
echo "[INFO] Press Ctrl+C to stop gracefully"
echo ""

python3 ULTIMATE_ROBOT_SYSTEM.py

# Capture exit code
EXIT_CODE=$?

echo ""
echo "[INFO] System stopped with exit code: $EXIT_CODE"
echo "============================================================"

exit $EXIT_CODE
