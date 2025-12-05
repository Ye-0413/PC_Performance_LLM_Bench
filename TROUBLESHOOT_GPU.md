# Troubleshooting: GPU Not Detected After Installation

## Current Status
✅ `rocm-smi` is installed at `/usr/bin/rocm-smi`  
✅ ROCm packages are installed  
❌ AMD GPU driver (`amdgpu`) not loaded  
❌ GPU not exposed to WSL2 (`/dev/dri/` missing)  
❌ `rocm-smi` reports: "Driver not initialized (amdgpu not found in modules)"

## Root Cause
The GPU is **not exposed from Windows to WSL2**. This is a Windows/WSL2 configuration issue, not a WSL2 installation issue.

## Understanding Error Code 8

If you see:
```
rocm-smi
Exception caught: rsmi_init.
ERROR:root:ROCm SMI returned 8 (the expected value is 0)
```

**Error Code 8** means: **No GPU device found / GPU not accessible**

This happens when:
- `/dev/dri/` directory doesn't exist (GPU not exposed from Windows)
- `amdgpu` module is loaded but can't find hardware
- Windows hasn't passed the GPU through to WSL2

**Diagnosis:**
```bash
# Check if /dev/dri/ exists
ls -la /dev/dri/

# If this fails, GPU is NOT exposed to WSL2
# You need to configure Windows .wslconfig first
```

## Solution: Expose GPU from Windows

### Step 1: Verify Windows AMD Drivers

**On Windows (PowerShell as Administrator):**
```powershell
# Check if AMD GPU is detected
Get-PnpDevice | Where-Object {$_.FriendlyName -like "*AMD*" -or $_.FriendlyName -like "*Radeon*"}
```

If GPU is not listed or shows error:
1. Download latest AMD drivers: https://www.amd.com/en/support
2. Install **AMD Software: Adrenalin Edition** (make sure it's the latest version)
3. Restart Windows

### Step 2: Configure WSL2 GPU Passthrough

**On Windows, create/edit `.wslconfig`:**

1. Open PowerShell as Administrator
2. Run:
   ```powershell
   notepad $env:USERPROFILE\.wslconfig
   ```

3. Add this content (copy ONLY the content between the lines, NOT the ``` markers):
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
   
   **Important**: When pasting into `.wslconfig`, paste ONLY this content:
   ```
   [wsl2]
   memory=80GB
   processors=16
   swap=16GB
   localhostForwarding=true
   
   [experimental]
   autoMemoryReclaim=gradual
   networkingMode=mirrored
   dnsTunneling=true
   firewall=true
   autoProxy=true
   ```

4. Save and close

### Step 3: Restart WSL2

**On Windows PowerShell (as Administrator):**
```powershell
wsl --shutdown
```

Wait 10-15 seconds, then restart your WSL2 terminal.

### Step 4: Verify GPU Exposure

**In WSL2:**
```bash
# Check if GPU device exists
ls -la /dev/dri/

# Should show:
# crw-rw---- 1 root render 226, 0 ... card0
# crw-rw---- 1 root render 226, 128 ... renderD128
```

If `/dev/dri/` is still empty, the GPU is not exposed. Continue to troubleshooting below.

### Step 5: Load AMD GPU Driver

**In WSL2:**
```bash
# Try to load the amdgpu module
sudo modprobe amdgpu

# Check if it loaded
lsmod | grep amdgpu

# Check rocm-smi again
rocm-smi
```

## Troubleshooting

### If `/dev/dri/` is still empty after Windows config:

1. **Check Windows GPU Status:**
   - Open Device Manager → Display adapters
   - Verify AMD Radeon 8060S is listed without errors
   - If there's a yellow warning, update/reinstall drivers

2. **Check WSL2 Version:**
   ```powershell
   wsl --list --verbose
   ```
   Ensure you're using WSL2 (not WSL1)

3. **AMD GPU Passthrough Limitations:**
   - AMD GPU passthrough in WSL2 is **experimental** and limited
   - Not all AMD GPUs are fully supported
   - **Mobile/embedded GPUs (like Radeon 8060S) are often NOT supported**
   - ROCm does NOT officially support mobile GPUs in WSL2
   - This is a known limitation of WSL2 with AMD GPUs

4. **For Radeon 8060S Specifically:**
   - The "S" suffix indicates this is likely a **mobile/embedded GPU**
   - Mobile GPUs are **rarely supported** by ROCm in WSL2
   - Windows may **not expose mobile GPUs** to WSL2 even with correct configuration
   - This is likely a **hardware limitation**, not a configuration issue
   - See `GPU_PASSTHROUGH_ISSUES.md` for detailed analysis

5. **Alternative Solutions:**
   - **Use CPU**: Ollama on CPU is still 2-4x faster than Hugging Face (RECOMMENDED)
   - **Native Linux**: Dual-boot or native Linux installation (best GPU support)
   - **Windows Direct**: Run benchmarks directly on Windows

### If `modprobe amdgpu` fails:

```bash
# Check available modules
modprobe -l | grep amdgpu

# Check kernel messages
dmesg | grep -i amdgpu | tail -20

# Try installing kernel headers (if needed)
sudo apt install -y linux-headers-$(uname -r)
```

## Expected Results After Fix

Once GPU is properly exposed:
```bash
$ ls -la /dev/dri/
crw-rw---- 1 root render 226, 0 Dec  6 12:00 card0
crw-rw---- 1 root render 226, 128 Dec  6 12:00 renderD128

$ rocm-smi
==================== ROCm System Management Interface ====================
GPU  Temp   AvgPwr  SCLK     MCLK     Fan  Perf  PwrCap  VRAM%  GPU%
0    45C    15W     300Mhz   167Mhz   0%   auto  0W      0%     0%
================================================================================
```

## Quick Test Commands

```bash
# Test rocm-smi (should work even without GPU, but will show error)
rocm-smi

# Check GPU device
ls -la /dev/dri/ 2>&1

# Check driver
lsmod | grep amdgpu

# Check kernel messages
dmesg | grep -i "gpu\|amdgpu\|dri" | tail -10
```

## Next Steps

1. **Complete Windows configuration** (Steps 1-3 above)
2. **Restart WSL2** (`wsl --shutdown` in Windows)
3. **Verify GPU exposure** (`ls -la /dev/dri/`)
4. **Load driver** (`sudo modprobe amdgpu`)
5. **Test rocm-smi** (`rocm-smi`)

If GPU still doesn't appear, AMD GPU passthrough may not be supported for your specific GPU in WSL2. CPU benchmarking is still valuable and will work fine.

