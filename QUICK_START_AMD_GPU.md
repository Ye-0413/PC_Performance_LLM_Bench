# Quick Start: Enable AMD GPU in WSL2

## Current Status
✅ AMD GPU installer downloaded: `amdgpu-install_6.4.60401-1_all.deb`  
✅ Setup scripts created  
❌ GPU not yet exposed to WSL2 (needs Windows configuration)

## Step-by-Step Instructions

### Step 1: Configure Windows (REQUIRED FIRST)

**On Windows PowerShell (as Administrator):**

1. Create/edit `.wslconfig`:
   ```powershell
   notepad $env:USERPROFILE\.wslconfig
   ```

2. Add this content (copy ONLY the content, NOT the ``` markers):
   ```ini
   [wsl2]
   # Allocate 80GB for large model benchmarking (you have 128GB total, 95.8GB usable)
   # Leaving ~15GB for Windows system
   memory=80GB
   processors=16
   
   [experimental]
   autoMemoryReclaim=gradual
   networkingMode=mirrored
   dnsTunneling=true
   firewall=true
   autoProxy=true
   ```
   
   **Note**: The ` ```ini ` markers are for markdown formatting. When pasting into `.wslconfig`, paste only the INI content (without the markers).

3. Shutdown WSL2:
   ```powershell
   wsl --shutdown
   ```

4. Wait 10 seconds, then restart your WSL2 terminal

### Step 2: Install AMD GPU Drivers in WSL2

**In your WSL2 terminal, run:**

```bash
cd /home/yejia/Local/Projects/SystemTest_LLM

# Install the AMD GPU installer package
sudo apt install -y ./amdgpu-install_6.4.60401-1_all.deb

# Install AMD GPU drivers for WSL2
# Method 1: Use WSL usecase (best for WSL2, Ubuntu 22.04, may work on 24.04)
sudo amdgpu-install --usecase=wsl

# Method 2: Use ROCm usecase (recommended for compute workloads)
sudo amdgpu-install --usecase=rocm

# Method 3: ROCm without DKMS (if DKMS fails in WSL2)
sudo amdgpu-install --usecase=rocm --no-dkms

# Method 4: Direct rocm-dkms installation (simpler)
sudo apt install -y rocm-dkms rocm-dev rocm-libs rocm-smi
```

### Step 3: Restart WSL2 Again

**On Windows:**
```powershell
wsl --shutdown
```

Wait 10 seconds, restart WSL2 terminal.

### Step 4: Verify GPU Detection

**In WSL2:**
```bash
# Check if GPU device exists
ls -la /dev/dri/

# Check ROCm
rocm-smi

# Check kernel module
lsmod | grep amdgpu
```

### Step 5: Configure Environment

```bash
# Add user to GPU groups
sudo usermod -a -G render,video $USER

# Add ROCm to PATH (add to ~/.bashrc)
echo 'export PATH=/opt/rocm/bin:$PATH' >> ~/.bashrc
echo 'export LD_LIBRARY_PATH=/opt/rocm/lib:$LD_LIBRARY_PATH' >> ~/.bashrc
source ~/.bashrc
```

## Expected Results

**If successful, you should see:**
- `/dev/dri/card0` and `/dev/dri/renderD128` exist
- `rocm-smi` shows your GPU
- `lsmod | grep amdgpu` shows the module loaded

**If GPU still not detected:**
- AMD GPU passthrough in WSL2 is limited
- CPU benchmarking is still valuable
- Ollama on CPU is faster than Hugging Face on CPU

## Alternative: Use the Automated Script

You can also run the automated script:
```bash
cd /home/yejia/Local/Projects/SystemTest_LLM
./setup_amd_gpu_wsl2.sh
```

This will do Steps 2-5 automatically.

## Troubleshooting

### "amdgpu-install: command not found"
- The installer package wasn't installed properly
- Run: `sudo apt install -y ./amdgpu-install_6.4.60401-1_all.deb`

### "/dev/dri/ not found"
- GPU not exposed from Windows to WSL2
- Check Windows .wslconfig is correct
- Verify AMD drivers are installed on Windows
- Restart WSL2: `wsl --shutdown` (in Windows)

### "Driver not initialized (amdgpu not found in modules)"
- GPU not exposed to WSL2
- This is expected if Windows-side configuration is missing
- Complete Step 1 (Windows configuration) first

## Next Steps After GPU Setup

Once GPU is detected:
1. Ollama will automatically use it (no code changes needed)
2. Run benchmarks: `python -m src.benchmark --models all`
3. Compare GPU vs CPU performance in results


