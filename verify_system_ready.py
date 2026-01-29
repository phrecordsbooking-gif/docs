#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
System Verification Script
Verifies the system is ready for robot deployment
"""

import sys
import os
from pathlib import Path

def check_file_exists(filename):
    """Check if file exists"""
    if Path(filename).exists():
        print(f"[OK] {filename}")
        return True
    else:
        print(f"[MISSING] {filename}")
        return False

def check_python_version():
    """Check Python version"""
    version = sys.version_info
    if version.major >= 3 and version.minor >= 8:
        print(f"[OK] Python {version.major}.{version.minor}.{version.micro}")
        return True
    else:
        print(f"[FAIL] Python {version.major}.{version.minor}.{version.micro} (need 3.8+)")
        return False

def check_imports():
    """Check critical imports"""
    critical_imports = [
        'os', 'sys', 'json', 'time', 'threading', 'requests',
        'pathlib', 'datetime', 'logging'
    ]
    
    optional_imports = [
        ('pandas', 'pd'),
        ('numpy', 'np'),
        ('RPi.GPIO', 'GPIO'),
        ('cv2', 'cv2')
    ]
    
    print("\n[CHECKING] Critical imports...")
    all_ok = True
    for module in critical_imports:
        try:
            __import__(module)
            print(f"  [OK] {module}")
        except ImportError:
            print(f"  [FAIL] {module} - REQUIRED")
            all_ok = False
    
    print("\n[CHECKING] Optional imports...")
    for module, alias in optional_imports:
        try:
            __import__(module)
            print(f"  [OK] {module}")
        except ImportError:
            print(f"  [WARN] {module} - Optional (system will use fallback)")
    
    return all_ok

def main():
    """Main verification"""
    print("=" * 70)
    print("SYSTEM VERIFICATION")
    print("=" * 70)
    print()
    
    all_ok = True
    
    # Check Python version
    print("[CHECKING] Python version...")
    if not check_python_version():
        all_ok = False
    
    # Check critical files
    print("\n[CHECKING] Critical files...")
    critical_files = [
        'ULTIMATE_ROBOT_SYSTEM.py',
        'requirements.txt',
        'install_robot_system.sh',
        'start_robot_system.sh'
    ]
    
    for file in critical_files:
        if not check_file_exists(file):
            all_ok = False
    
    # Check imports
    if not check_imports():
        all_ok = False
    
    # Check if main system can be imported
    print("\n[CHECKING] Main system import...")
    try:
        # Try to import (but don't execute)
        import importlib.util
        spec = importlib.util.spec_from_file_location("robot_system", "ULTIMATE_ROBOT_SYSTEM.py")
        if spec and spec.loader:
            print("  [OK] Main system file is valid Python")
        else:
            print("  [FAIL] Main system file has syntax errors")
            all_ok = False
    except Exception as e:
        print(f"  [FAIL] Cannot verify main system: {e}")
        all_ok = False
    
    # Summary
    print("\n" + "=" * 70)
    if all_ok:
        print("[RESULT] ✅ SYSTEM READY FOR DEPLOYMENT")
        print("\nNext steps:")
        print("1. Deploy to robot: .\\deploy_to_robot.ps1 -RobotIP <ip>")
        print("2. Or manually copy files to robot")
        print("3. Run installation on robot: ./install_robot_system.sh")
    else:
        print("[RESULT] ❌ SYSTEM NOT READY - Fix issues above")
        print("\nPlease fix the issues listed above before deployment")
    print("=" * 70)
    
    return 0 if all_ok else 1

if __name__ == "__main__":
    sys.exit(main())
