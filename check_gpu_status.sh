#!/bin/bash
# Quick GPU status check script

echo "=== GPU Status Check ==="
echo ""

# Check rocm-smi
echo "[1] Checking rocm-smi..."
if command -v rocm-smi &> /dev/null; then
    echo "  ✓ rocm-smi installed: $(which rocm-smi)"
    echo "  Running rocm-smi..."
    rocm-smi 2>&1 | head -5
else
    echo "  ✗ rocm-smi not found"
fi
echo ""

# Check GPU device
echo "[2] Checking GPU device (/dev/dri/)..."
if [ -d "/dev/dri" ]; then
    echo "  ✓ /dev/dri/ exists"
    ls -la /dev/dri/ 2>&1
else
    echo "  ✗ /dev/dri/ not found - GPU not exposed to WSL2"
fi
echo ""

# Check amdgpu module
echo "[3] Checking amdgpu kernel module..."
if lsmod | grep -q amdgpu; then
    echo "  ✓ amdgpu module loaded"
    lsmod | grep amdgpu
else
    echo "  ✗ amdgpu module not loaded"
fi
echo ""

# Check ROCm installation
echo "[4] Checking ROCm installation..."
if [ -d "/opt/rocm" ]; then
    echo "  ✓ /opt/rocm exists"
    ls -la /opt/rocm 2>&1 | head -5
else
    echo "  ✗ /opt/rocm not found"
    echo "  (This is OK - ROCm may be installed system-wide)"
fi
echo ""

# Check installed packages
echo "[5] Checking ROCm packages..."
dpkg -l | grep -i rocm | head -5
echo ""

# Summary
echo "=== Summary ==="
if [ -d "/dev/dri" ] && [ -n "$(ls -A /dev/dri/ 2>/dev/null)" ]; then
    echo "✓ GPU appears to be exposed to WSL2"
    echo "  Try: sudo modprobe amdgpu"
    echo "  Then: rocm-smi"
else
    echo "✗ GPU is NOT exposed to WSL2"
    echo ""
    echo "Next steps:"
    echo "  1. Configure Windows .wslconfig (see TROUBLESHOOT_GPU.md)"
    echo "  2. Ensure AMD drivers installed on Windows"
    echo "  3. Restart WSL2: wsl --shutdown (in Windows PowerShell)"
    echo "  4. Run this script again to verify"
fi
echo ""


