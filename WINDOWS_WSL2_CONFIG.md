# Windows-Side WSL2 Configuration for AMD GPU

## Important: Configure This on Windows First

AMD GPU passthrough in WSL2 requires configuration on the **Windows side** before running the WSL2 setup script.

## Step 1: Create/Edit .wslconfig in Windows

**On Windows (PowerShell or CMD):**

1. Open PowerShell as Administrator
2. Navigate to your user directory:
   ```powershell
   cd $env:USERPROFILE
   ```
3. Create or edit `.wslconfig`:
   ```powershell
   notepad .wslconfig
   ```
   
4. Add this content (copy ONLY the content, NOT the ``` markers):
   ```ini
   [wsl2]
   # Allocate 80GB for large model benchmarking (you have 128GB total, 95.8GB usable)
   # Leaving ~15GB for Windows system
   memory=80GB
   
   # Use more CPU cores
   processors=16
   
   # Enable experimental features for better GPU support
   [experimental]
   autoMemoryReclaim=gradual
   networkingMode=mirrored
   dnsTunneling=true
   firewall=true
   autoProxy=true
   ```
   
   **Note**: The ` ```ini ` markers are for markdown formatting only. When pasting into `.wslconfig`, paste only the content between them (the INI configuration).

5. Save and close

## Step 2: Verify AMD Drivers on Windows

1. Open **Device Manager** (Win+X → Device Manager)
2. Check **Display adapters** → Should show your AMD Radeon 8060S
3. If driver is missing/outdated:
   - Download from: https://www.amd.com/en/support
   - Install latest Adrenalin Edition drivers

## Step 3: Restart WSL2

**In Windows PowerShell (as Administrator):**
```powershell
wsl --shutdown
```

Wait 10 seconds, then restart your WSL2 terminal.

## Step 4: Run WSL2 Setup Script

After restarting WSL2, run:
```bash
cd /home/yejia/Local/Projects/SystemTest_LLM
./setup_amd_gpu_wsl2.sh
```

## Step 5: Verify GPU is Exposed

After setup and another WSL2 restart:
```bash
# Check if GPU device exists
ls -la /dev/dri/

# Should show something like:
# crw-rw---- 1 root render 226, 0 Dec  6 12:00 card0
# crw-rw---- 1 root render 226, 128 Dec  6 12:00 renderD128
```

## Limitations

**Important**: AMD GPU passthrough in WSL2 has limitations:
- Not all AMD GPUs are fully supported
- Performance may be lower than native Linux
- Some features may not work

If GPU passthrough doesn't work:
- CPU benchmarking is still valuable
- Ollama on CPU is faster than Hugging Face on CPU
- Consider native Linux or Windows for GPU benchmarking



