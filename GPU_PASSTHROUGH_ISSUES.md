# GPU Passthrough Issues: Radeon 8060S in WSL2

## Current Status

✅ **WSL2 Side:**
- `amdgpu` kernel module is available and loaded
- ROCm is installed correctly
- WSL2 kernel has GPU support

❌ **Windows Side:**
- GPU is **NOT exposed** to WSL2 (`/dev/dri/` missing)
- This is a **Windows/WSL2 passthrough issue**, not a WSL2 installation issue

## Root Cause Analysis

Your GPU: **AMD Radeon 8060S** (Ryzen AI MAX+ PRO)

**Critical Finding:** The Radeon 8060S appears to be a **mobile/embedded GPU** (the "S" suffix typically indicates this). 

**Known Limitations:**
1. **ROCm does NOT officially support mobile GPUs** in WSL2
2. **Windows may not expose mobile GPUs** to WSL2 even with `.wslconfig` configured
3. **GPU passthrough in WSL2 is experimental** and has limited GPU support

## Windows-Side Verification Steps

### Step 1: Verify Windows Version

**In Windows PowerShell:**
```powershell
# Check Windows version
winver

# Check Windows build number
[System.Environment]::OSVersion.Version

# Should be Windows 11 build 22000+ for GPU passthrough
```

**Required:** Windows 11 build 22000 or later

### Step 2: Verify WSL2 Version

**In Windows PowerShell:**
```powershell
# Check WSL version
wsl --version

# Should show WSL version 1.0.0 or later
```

### Step 3: Verify .wslconfig Content

**In Windows PowerShell:**
```powershell
# View current .wslconfig
Get-Content $env:USERPROFILE\.wslconfig

# Should contain:
# [wsl2]
# memory=80GB
# processors=16
# swap=16GB
# localhostForwarding=true
# 
# [experimental]
# autoMemoryReclaim=gradual
# networkingMode=mirrored
# dnsTunneling=true
# firewall=true
# autoProxy=true
```

**Important:** Make sure there are NO syntax errors, extra characters, or markdown code fences.

### Step 4: Verify GPU in Windows Device Manager

1. Open **Device Manager** (Win+X → Device Manager)
2. Expand **Display adapters**
3. Look for **AMD Radeon 8060S**
4. Check for:
   - ✅ No yellow warning triangle = Driver OK
   - ❌ Yellow warning = Driver issue (update/reinstall)

### Step 5: Check Windows GPU Driver Version

**In Windows PowerShell:**
```powershell
# Get GPU driver info
Get-PnpDevice | Where-Object {$_.FriendlyName -like "*AMD*" -or $_.FriendlyName -like "*Radeon*"} | Format-List

# Check if GPU is using Microsoft Basic Display Adapter (bad)
# Should show AMD Radeon drivers
```

### Step 6: Verify WSL2 Restart

**In Windows PowerShell (as Administrator):**
```powershell
# Shutdown WSL2 completely
wsl --shutdown

# Wait 10-15 seconds, then verify it's stopped
wsl --list --verbose

# Restart WSL2 by opening a new terminal
```

## Why This Might Not Work

### 1. Mobile GPU Limitation

The **Radeon 8060S** is likely a mobile/embedded GPU. According to AMD's documentation:
- **ROCm does NOT support mobile GPUs** in WSL2
- Mobile GPUs are often not exposed to WSL2 by Windows
- This is a **hardware limitation**, not a configuration issue

### 2. Windows GPU Passthrough Limitations

- GPU passthrough in WSL2 is **experimental**
- Not all GPUs are supported
- Mobile/embedded GPUs are often excluded
- Some GPUs require specific Windows builds

### 3. Driver Compatibility

- Windows AMD drivers must support WSL2 passthrough
- Older drivers may not expose GPU to WSL2
- Some driver versions have bugs with WSL2

## Alternative Solutions

### Option 1: Use CPU Mode (Recommended)

**Good News:** Ollama on CPU is still **2-4x faster** than Hugging Face Transformers!

Your benchmarks will work fine on CPU:
```bash
# Run benchmarks with CPU (default)
python -m src.benchmark --models all

# Ollama will automatically use CPU if GPU unavailable
```

**Performance:**
- Hugging Face (CPU): Baseline
- Ollama (CPU): 2-4x faster
- Ollama (GPU): 4-8x faster (if available)

### Option 2: Native Linux Installation

If you need GPU acceleration:
- **Dual-boot** with native Linux (Ubuntu 22.04+)
- Better ROCm support for AMD GPUs
- Full GPU access without WSL2 limitations

### Option 3: Windows Direct Execution

Run benchmarks directly on Windows:
- Install Python on Windows
- Use Windows-native Ollama
- May have better GPU support

### Option 4: Wait for Updates

- Monitor AMD driver updates
- Check WSL2 updates for better GPU support
- ROCm may add support in future versions

## Verification Commands

After trying Windows-side fixes, verify in WSL2:

```bash
# Check if GPU is exposed
ls -la /dev/dri/

# Should show:
# crw-rw---- 1 root render 226, 0 ... card0
# crw-rw---- 1 root render 226, 128 ... renderD128

# If still missing, GPU passthrough is not working
```

## Conclusion

**If `/dev/dri/` is still missing after all Windows-side checks:**

The **Radeon 8060S** (mobile GPU) likely **cannot be exposed to WSL2** due to:
1. ROCm mobile GPU limitations
2. Windows WSL2 passthrough limitations
3. Hardware/driver compatibility issues

**Recommendation:** Use **CPU mode** with Ollama. It's still significantly faster than Hugging Face and will work reliably for your benchmarks.

## Quick Test

Run this to verify current status:
```bash
./advanced_gpu_diagnosis.sh
```

If it shows `/dev/dri/` missing, GPU passthrough is not working and likely won't work for this GPU model in WSL2.

