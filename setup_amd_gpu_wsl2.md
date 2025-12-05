# AMD GPU Setup Guide for WSL2

This guide will help you enable AMD GPU acceleration in WSL2 for your Radeon 8060S.

## Prerequisites

1. **Windows AMD Drivers**: Ensure you have the latest AMD Radeon drivers installed on Windows
   - Download from: https://www.amd.com/en/support
   - Make sure you have the latest Adrenalin Edition drivers

2. **WSL2**: You're already using WSL2 (confirmed)

## Step 1: Configure Windows WSL2 Settings

Create or edit `~/.wslconfig` in your Windows user directory (e.g., `C:\Users\YourUsername\.wslconfig`):

**On Windows, open PowerShell or CMD and run:**
```powershell
notepad $env:USERPROFILE\.wslconfig
```

**Add the following content:**
```ini
[wsl2]
# Allocate 80GB for large model benchmarking (you have 128GB total, 95.8GB usable)
# Leaving ~15GB for Windows system
memory=80GB
processors=16
swap=16GB
localhostForwarding=true

# Enable GPU passthrough (experimental for AMD)
[experimental]
autoMemoryReclaim=gradual
networkingMode=mirrored
dnsTunneling=true
firewall=true
autoProxy=true
```

**Note**: AMD GPU passthrough in WSL2 is more limited than NVIDIA. The GPU may not be fully exposed.

## Step 2: Run the Setup Script in WSL2

In your WSL2 terminal:

```bash
cd /home/yejia/Local/Projects/SystemTest_LLM
chmod +x setup_amd_gpu_wsl2.sh
./setup_amd_gpu_wsl2.sh
```

This script will:
- Install AMD GPU drivers
- Configure ROCm
- Set up necessary environment variables

## Step 3: Restart WSL2

**In Windows PowerShell (as Administrator):**
```powershell
wsl --shutdown
```

Then restart your WSL2 terminal.

## Step 4: Verify GPU Detection

After restarting WSL2:

```bash
# Check if GPU is exposed
ls -la /dev/dri/

# Check ROCm
rocm-smi

# Check kernel modules
lsmod | grep amdgpu

# Check if amdgpu module can be loaded
sudo modprobe amdgpu
```

## Step 5: Configure Environment

Add ROCm to your shell environment:

```bash
echo 'source ~/.rocm_env' >> ~/.bashrc
source ~/.bashrc
```

## Troubleshooting

### GPU Not Detected

If `/dev/dri/` is still empty after setup:

1. **Check Windows Drivers**: Ensure AMD drivers are installed and up-to-date on Windows
2. **WSL2 Version**: Ensure you're using WSL2 (not WSL1)
3. **Windows Version**: AMD GPU passthrough requires Windows 11 or Windows 10 with recent updates
4. **Alternative**: AMD GPU support in WSL2 is limited. Consider:
   - Running benchmarks directly on Windows
   - Using a Linux dual-boot
   - Using CPU (Ollama on CPU is still faster than Hugging Face)

### ROCm Installation Issues

If `amdgpu-install` fails:

1. Check your Ubuntu version compatibility
2. Try installing ROCm manually:
   ```bash
   sudo apt install rocm-dev rocm-libs
   ```

### Ollama Still Using CPU

Even with GPU configured, Ollama may use CPU if:
- GPU memory is insufficient
- Model is too large for GPU
- Ollama doesn't detect the GPU properly

Ollama will automatically use GPU if detected - no code changes needed.

## Current Status

Based on your system:
- ✅ ROCm tools installed (`rocm-smi`)
- ✅ Mesa drivers installed
- ❌ AMD GPU not exposed to WSL2 (`/dev/dri/` missing)
- ❌ `amdgpu` kernel module not loaded

This indicates the GPU needs to be exposed from Windows to WSL2 first.

## Alternative: CPU-Only Benchmarking

If GPU setup is too complex, the benchmark will still work on CPU:
- Ollama quantized models are 2-4x faster than Hugging Face on CPU
- Results will still be meaningful for comparison
- No system configuration needed



