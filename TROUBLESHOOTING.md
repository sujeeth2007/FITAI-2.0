# Troubleshooting Guide

## Error: `'pip' is not recognized` or `'python' was not found`

### Cause
This error occurs because **Python is not installed** on your system, or it is installed but **not added to your system's PATH** variable. This prevents the terminal from finding the `python` and `pip` commands.

### Solution: Install Python correctly

1.  **Download Python**
    *   Go to the official website: [https://www.python.org/downloads/](https://www.python.org/downloads/)
    *   Download the latest version (e.g., Python 3.10 or 3.11).

2.  **Run Installer (Critical Step)**
    *   Run the downloaded installer (`.exe` file).
    *   **⚠️ IMPORTANT**: On the first screen, check the box that says **"Add Python to PATH"**.
    *   Click **Install Now**.

3.  **Verify Installation**
    *   Close your current terminal/VS Code and open a **new** one (to refresh the settings).
    *   Type `python --version` and press Enter. You should see `Python 3.x.x`.
    *   Type `pip --version`. You should see the pip version.

4.  **Run the Setup Again**
    Once verified, run the installation commands again:
    ```powershell
    pip install -r requirements.txt
    python app.py
    ```

---

## Error: `Dependency conflict` or `numpy` version mismatch

### Cause
OpenCV 4.12+ recently updated to require NumPy 2.0, which breaks compatibility with other libraries like MediaPipe in some environments.

### Solution
We have already updated `requirements.txt` to fix this by pinning compatible versions:
- `numpy<2.0.0`
- `opencv-python==4.10.0.84`

Simply run `pip install -r requirements.txt` to apply these fixes.
