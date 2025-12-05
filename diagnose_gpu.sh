#!/bin/bash
# Comprehensive GPU diagnostic script

echo "=========================================="
echo "  GPU Diagnostic for WSL2"
echo "=========================================="
echo ""

echo "[1] Checking /dev/dri/ (GPU device files)..."
if [ -d "/dev/dri" ] && [ -n "$(ls -A /dev/dri/ 2>/dev/null)" ]; then
    echo "  ✓ /dev/dri/ exists with devices:"
    ls -la /dev/dri/
else
    echo "  ✗ /dev/dri/ MISSING or EMPTY"
    echo "     → GPU is NOT exposed to WSL2 from Windows"
    echo ""
    echo "  ACTION REQUIRED:"
    echo "    1. Configure Windows .wslconfig (see TROUBLESHOOT_GPU.md)"
    echo "    2. Ensure AMD drivers installed on Windows"
    echo "    3. Restart WSL2: wsl --shutdown (in Windows PowerShell)"
fi
echo ""

echo "[2] Checking amdgpu kernel module..."
if lsmod | grep -q "^amdgpu"; then
    echo "  ✓ amdgpu module is loaded"
    lsmod | grep "^amdgpu" | head -1
else
    echo "  ✗ amdgpu module NOT loaded"
    echo "     → Try: sudo modprobe amdgpu"
fi
echo ""

echo "[3] Checking ROCm SMI..."
if command -v rocm-smi &> /dev/null; then
    echo "  ✓ rocm-smi installed: $(which rocm-smi)"
    echo "  Testing rocm-smi..."
    if rocm-smi 2>&1 | grep -q "ERROR"; then
        echo "  ✗ rocm-smi ERROR (code 8 = no GPU device found)"
        echo "     → This confirms GPU is not exposed to WSL2"
    else
        echo "  ✓ rocm-smi working!"
        rocm-smi
    fi
else
    echo "  ✗ rocm-smi not found"
fi
echo ""

echo "[4] Checking Windows WSL2 Configuration..."
echo "  → Check if .wslconfig exists on Windows:"
echo "    PowerShell: Test-Path \$env:USERPROFILE\.wslconfig"
echo "  → If missing, create it with content from TROUBLESHOOT_GPU.md"
echo ""

echo "[5] Checking AMD GPU Support in WSL2..."
echo "  Your GPU: AMD Radeon 8060S (Ryzen AI MAX+ PRO)"
echo "  → AMD GPU passthrough in WSL2 is EXPERIMENTAL"
echo "  → Not all AMD GPUs are fully supported"
echo "  → Some GPUs may not work in WSL2 at all"
echo ""

echo "=========================================="
echo "  SUMMARY"
echo "=========================================="
if [ -d "/dev/dri" ] && [ -n "$(ls -A /dev/dri/ 2>/dev/null)" ]; then
    echo "✓ GPU appears to be exposed"
    echo "  If rocm-smi still fails, check ROCm installation"
else
    echo "✗ GPU is NOT exposed to WSL2"
    echo ""
    echo "NEXT STEPS:"
    echo "  1. Open Windows PowerShell as Administrator"
    echo "  2. Run: notepad \$env:USERPROFILE\.wslconfig"
    echo "  3. Add content from TROUBLESHOOT_GPU.md (lines 39-50)"
    echo "  4. Save and close"
    echo "  5. Run: wsl --shutdown"
    echo "  6. Wait 10-15 seconds, restart WSL2"
    echo "  7. Run this script again: ./diagnose_gpu.sh"
    echo ""
    echo "ALTERNATIVE:"
    echo "  If GPU passthrough doesn't work, Ollama on CPU"
    echo "  is still 2-4x faster than Hugging Face"
fi
echo ""
