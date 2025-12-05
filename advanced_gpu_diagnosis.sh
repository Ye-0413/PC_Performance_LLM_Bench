#!/bin/bash
# Advanced GPU diagnosis for WSL2

echo "=========================================="
echo "  Advanced GPU Diagnosis for WSL2"
echo "=========================================="
echo ""

echo "[1] WSL2 Kernel Information:"
echo "  Kernel version: $(uname -r)"
echo "  Kernel release: $(uname -v | head -c 100)"
echo ""

echo "[2] Checking for amdgpu module in kernel:"
if [ -f "/lib/modules/$(uname -r)/kernel/drivers/gpu/drm/amdgpu/amdgpu.ko" ]; then
    echo "  ✓ amdgpu.ko found in kernel modules"
    ls -lh /lib/modules/$(uname -r)/kernel/drivers/gpu/drm/amdgpu/amdgpu.ko
else
    echo "  ✗ amdgpu.ko NOT found in kernel modules"
    echo "     → This is a CRITICAL issue"
    echo "     → WSL2 kernel may not have amdgpu support built-in"
    echo "     → You may need a custom WSL2 kernel"
fi
echo ""

echo "[3] Checking module dependencies:"
if [ -d "/lib/modules/$(uname -r)/kernel/drivers/gpu/drm/amdgpu" ]; then
    echo "  ✓ amdgpu module directory exists"
    echo "  Available amdgpu modules:"
    ls /lib/modules/$(uname -r)/kernel/drivers/gpu/drm/amdgpu/*.ko 2>/dev/null | head -5 || echo "    (none found)"
else
    echo "  ✗ amdgpu module directory NOT found"
fi
echo ""

echo "[4] Checking /dev/dri/ status:"
if [ -d "/dev/dri" ]; then
    if [ -n "$(ls -A /dev/dri/ 2>/dev/null)" ]; then
        echo "  ✓ /dev/dri/ exists with devices:"
        ls -la /dev/dri/
    else
        echo "  ⚠ /dev/dri/ exists but is EMPTY"
        echo "     → GPU not exposed from Windows"
    fi
else
    echo "  ✗ /dev/dri/ does NOT exist"
    echo "     → GPU definitely not exposed from Windows"
fi
echo ""

echo "[5] Checking loaded modules:"
if lsmod | grep -q "^amdgpu"; then
    echo "  ✓ amdgpu module is loaded"
    lsmod | grep "^amdgpu" | head -1
else
    echo "  ✗ amdgpu module NOT loaded"
    echo "     → Trying to load..."
    sudo modprobe amdgpu 2>&1 | head -3
    if lsmod | grep -q "^amdgpu"; then
        echo "  ✓ Successfully loaded"
    else
        echo "  ✗ Failed to load"
        echo "     → Check dmesg for errors:"
        dmesg | grep -i "amdgpu\|gpu\|drm" | tail -5
    fi
fi
echo ""

echo "[6] Checking ROCm installation:"
if command -v rocm-smi &> /dev/null; then
    echo "  ✓ rocm-smi installed: $(which rocm-smi)"
    echo "  Testing rocm-smi..."
    rocm-smi 2>&1 | head -3
else
    echo "  ✗ rocm-smi not found"
fi
echo ""

echo "[7] Checking Windows/WSL2 Requirements:"
echo "  → Windows 11 version: Check in Windows Settings → System → About"
echo "  → WSL2 version: Run in PowerShell: wsl --version"
echo "  → Windows build should be 22000+ for GPU passthrough"
echo ""

echo "[8] GPU Model Check:"
echo "  Your GPU: AMD Radeon 8060S (Ryzen AI MAX+ PRO)"
echo "  ⚠ IMPORTANT: ROCm may NOT support mobile/embedded GPUs"
echo "  ⚠ The 'S' suffix suggests this might be a mobile/embedded GPU"
echo "  ⚠ Mobile GPUs are often NOT supported by ROCm in WSL2"
echo ""

echo "=========================================="
echo "  DIAGNOSIS SUMMARY"
echo "=========================================="
echo ""

# Check critical issues
CRITICAL=0

if [ ! -d "/dev/dri" ] || [ -z "$(ls -A /dev/dri/ 2>/dev/null)" ]; then
    echo "✗ CRITICAL: GPU not exposed from Windows (/dev/dri/ missing/empty)"
    CRITICAL=$((CRITICAL + 1))
fi

if [ ! -f "/lib/modules/$(uname -r)/kernel/drivers/gpu/drm/amdgpu/amdgpu.ko" ]; then
    echo "✗ CRITICAL: amdgpu module not in WSL2 kernel"
    echo "  → You may need a custom WSL2 kernel with amdgpu support"
    CRITICAL=$((CRITICAL + 1))
fi

if [ $CRITICAL -eq 0 ]; then
    echo "✓ Basic checks passed"
    echo "  → If rocm-smi still fails, check Windows drivers and WSL2 version"
else
    echo ""
    echo "⚠ Found $CRITICAL critical issue(s)"
    echo ""
    echo "LIKELY CAUSES:"
    echo "  1. GPU not exposed from Windows (check .wslconfig)"
    echo "  2. WSL2 kernel lacks amdgpu support (needs custom kernel)"
    echo "  3. Mobile GPU not supported by ROCm in WSL2"
    echo ""
    echo "RECOMMENDATIONS:"
    echo "  → If mobile GPU: GPU passthrough may not work in WSL2"
    echo "  → Use CPU mode: Ollama on CPU is still 2-4x faster than Hugging Face"
    echo "  → Consider native Linux: Better GPU support"
fi
echo ""
