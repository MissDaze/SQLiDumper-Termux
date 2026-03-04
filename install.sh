#!/data/data/com.termux/files/usr/bin/bash
# SQLiDumper Termux Installation Script

echo "[*] Updating Termux packages..."
pkg update -y && pkg upgrade -y

echo "[*] Installing Python..."
pkg install python -y

echo "[*] Installing pip dependencies..."
pip install -r requirements.txt

echo "[*] Making the main script executable..."
chmod +x sqldumper.py

echo "[+] Installation complete! Run with: python sqldumper.py --help"
