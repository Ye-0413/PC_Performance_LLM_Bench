#!/bin/bash
# Setup script for enabling AMD GPU in WSL2
# This script configures ROCm and AMD GPU drivers for WSL2

set -e

echo "=== AMD GPU WSL2 Setup Script ==="
echo "This script will configure AMD GPU support in WSL2"
echo ""

# Check if running in WSL2
if ! grep -q "WSL2" /proc/version 2>/dev/null; then
    echo "WARNING: This doesn't appear to be WSL2. Proceeding anyway..."
fi

# Step 1: Update system
echo "[Step 1/6] Updating system packages..."
sudo apt update

# Step 2: Install prerequisites
echo "[Step 2/6] Installing prerequisites..."
sudo apt install -y wget curl lsb-release

# Step 3: Add AMD GPU repository
echo "[Step 3/6] Adding AMD GPU repository..."
# For Ubuntu 24.04 (Noble)
UBUNTU_VERSION=$(lsb_release -rs)
UBUNTU_CODENAME=$(lsb_release -cs)

echo "Detected Ubuntu $UBUNTU_VERSION ($UBUNTU_CODENAME)"

# Download and install amdgpu-install
AMDGPU_VERSION="6.4.1"
if [ "$UBUNTU_CODENAME" = "noble" ]; then
    # Ubuntu 24.04 - use jammy repo (compatible)
    REPO_CODENAME="jammy"
elif [ "$UBUNTU_CODENAME" = "jammy" ]; then
    REPO_CODENAME="jammy"
else
    echo "WARNING: Ubuntu version $UBUNTU_CODENAME may not be directly supported"
    echo "Attempting to use jammy repository..."
    REPO_CODENAME="jammy"
fi

echo "Downloading AMD GPU installer..."
AMDGPU_DEB="amdgpu-install_6.4.60401-1_all.deb"
AMDGPU_URL="https://repo.radeon.com/amdgpu-install/${AMDGPU_VERSION}/ubuntu/${REPO_CODENAME}/${AMDGPU_DEB}"

if [ ! -f "$AMDGPU_DEB" ]; then
    wget "$AMDGPU_URL" || {
        echo "ERROR: Failed to download AMD GPU installer"
        echo "Please check: https://repo.radeon.com/amdgpu-install/"
        exit 1
    }
fi

echo "[Step 4/6] Installing AMD GPU installer..."
sudo apt install -y ./"$AMDGPU_DEB"

# Step 4: Install AMD GPU drivers for WSL2
echo "[Step 5/6] Installing AMD GPU drivers for WSL2..."
echo "This may take several minutes..."

# For WSL2, try WSL-specific usecase first (Ubuntu 22.04, but may work on 24.04)
echo "Attempting installation with WSL usecase (best for WSL2)..."
if sudo amdgpu-install --usecase=wsl 2>&1; then
    echo "✓ Successfully installed with WSL usecase"
# Fallback to ROCm usecase (recommended for compute workloads)
elif sudo amdgpu-install --usecase=rocm 2>&1; then
    echo "✓ Successfully installed with ROCm usecase"
# Try ROCm without DKMS (if DKMS fails in WSL2)
elif sudo amdgpu-install --usecase=rocm --no-dkms 2>&1; then
    echo "✓ Successfully installed with ROCm usecase (no-dkms)"
# Alternative: Install rocm-dkms directly (simpler for WSL2)
elif sudo apt install -y rocm-dkms 2>&1; then
    echo "✓ Successfully installed rocm-dkms"
    # Install additional ROCm packages
    sudo apt install -y rocm-dev rocm-libs rocm-smi 2>&1 || echo "Note: Some ROCm packages may already be installed"
else
    echo "WARNING: Standard installation methods failed"
    echo "Trying minimal installation..."
    # Try installing just the essential packages
    sudo apt install -y rocm-dev rocm-libs rocm-smi 2>&1 || {
        echo "ERROR: Failed to install AMD GPU drivers"
        echo "You may need to:"
        echo "  1. Check AMD documentation for your specific GPU"
        echo "  2. Ensure Windows AMD drivers are installed"
        echo "  3. Verify GPU is exposed to WSL2 (check /dev/dri/)"
        echo ""
        echo "Continuing anyway - you can install manually later..."
    }
fi

# Step 5: Configure environment
echo "[Step 6/6] Configuring environment..."

# Add user to render and video groups
sudo usermod -a -G render,video $USER

# Create ROCm environment setup
ROCm_ENV_FILE="$HOME/.rocm_env"
cat > "$ROCm_ENV_FILE" << 'EOF'
# ROCm Environment Variables
export ROCM_PATH=/opt/rocm
export PATH=$ROCM_PATH/bin:$PATH
export LD_LIBRARY_PATH=$ROCM_PATH/lib:$LD_LIBRARY_PATH
EOF

echo "Environment configuration saved to $ROCm_ENV_FILE"
echo "Add 'source $ROCm_ENV_FILE' to your ~/.bashrc to load ROCm environment"

# Step 6: Verify installation
echo ""
echo "=== Verification ==="
echo "Checking installed components..."

if command -v rocm-smi &> /dev/null; then
    echo "✓ rocm-smi found"
    rocm-smi 2>&1 | head -10 || echo "  (rocm-smi may not detect GPU until WSL2 restart)"
else
    echo "✗ rocm-smi not found"
fi

if [ -d "/opt/rocm" ]; then
    echo "✓ ROCm installed at /opt/rocm"
else
    echo "✗ ROCm not found at /opt/rocm"
fi

if lsmod | grep -q amdgpu; then
    echo "✓ amdgpu kernel module loaded"
else
    echo "✗ amdgpu kernel module not loaded (may need WSL2 restart)"
fi

if [ -d "/dev/dri" ]; then
    echo "✓ /dev/dri directory exists"
    ls -la /dev/dri/ || echo "  (no GPU devices yet)"
else
    echo "✗ /dev/dri directory not found (GPU not exposed to WSL2)"
fi

echo ""
echo "=== Next Steps ==="
echo "1. Create/update ~/.wslconfig in Windows (see setup_amd_gpu_wsl2.md)"
echo "2. Restart WSL2: wsl --shutdown (in Windows PowerShell/CMD)"
echo "3. Restart WSL2 terminal and verify: rocm-smi"
echo "4. If GPU is detected, Ollama will automatically use it"
echo ""
echo "Setup script completed!"


