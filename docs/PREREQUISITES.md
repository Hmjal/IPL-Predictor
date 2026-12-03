# Manual Prerequisites (Windows 11 — 8 GB RAM)

Before building and running the project locally, please install and configure the following tools manually on your Windows 11 machine.

---

## 1. Python 3.11
1. Download **Python 3.11.x** (64-bit Windows installer) from [python.org/downloads](https://www.python.org/downloads/).
2. During installation, check **"Add python.exe to PATH"**.
3. Verify in PowerShell:
   ```powershell
   python --version
   ```
   Expected output: `Python 3.11.x`.

## 2. Node.js 20 LTS
1. Download **Node.js 20.x LTS** (Windows `.msi` installer) from [nodejs.org](https://nodejs.org/).
2. Verify in PowerShell:
   ```powershell
   node -v
   npm -v
   ```
   Expected output: `v20.x.x` and `10.x.x`.

## 3. Git & GitHub Account
1. Download **Git for Windows** from [git-scm.com/download/win](https://git-scm.com/download/win) (default options are fine).
2. Configure your identity in PowerShell:
   ```powershell
   git config --global user.name "Your Name"
   git config --global user.email "your-email@example.com"
   ```
3. Ensure you have a **GitHub account** ([github.com](https://github.com/)) to host the repository so Google Colab can clone it and GitHub Actions can run CI.

## 4. Docker Desktop + WSL2 (With 8 GB RAM Memory Cap)
Because your laptop has **8 GB RAM**, WSL2 must be capped so Docker does not freeze Windows.

1. **Enable WSL2** (run PowerShell as Administrator):
   ```powershell
   wsl --install
   ```
   Restart your PC if prompted.
2. **Create `.wslconfig` to cap WSL2 at 4 GB RAM**:
   Create or edit `C:\Users\<YourUsername>\.wslconfig` with:
   ```ini
   [wsl2]
   memory=4GB
   processors=2
   swap=2GB
   ```
   Then restart WSL in PowerShell:
   ```powershell
   wsl --shutdown
   ```
3. **Install Docker Desktop for Windows**:
   - Download from [docker.com/products/docker-desktop](https://www.docker.com/products/docker-desktop/).
   - Ensure **"Use WSL 2 instead of Hyper-V"** is checked during setup.
   - Verify in PowerShell:
     ```powershell
     docker --version
     docker compose version
     ```

## 5. Google Colab Access
1. Sign in to [colab.research.google.com](https://colab.research.google.com/) with your Google account.
2. Ensure you have ~1–2 GB of free **Google Drive** space for persisting intermediate datasets and downloading exported `ml/artifacts/` bundles.
