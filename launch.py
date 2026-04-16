#!/usr/bin/env python3
"""
AI Healthcare Assistant Website Launcher
Launches both the Streamlit app and website with QR codes.
"""

import subprocess
import time
import webbrowser
import os
from pathlib import Path

def check_port(port):
    """Check if a port is in use."""
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(('localhost', port))
            return False
        except OSError:
            return True

def launch_streamlit():
    """Launch the Streamlit app."""
    print("🚀 Launching AI Healthcare Assistant Streamlit App...")
    print("📍 Local URL: http://localhost:8501")
    print("📍 Network URL: http://192.168.1.9:8501")
    
    # Change to the project directory
    project_dir = Path(__file__).parent.parent
    os.chdir(project_dir)
    
    # Launch Streamlit
    try:
        subprocess.Popen([
            "streamlit", "run", "app.py"
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        print("✅ Streamlit app launched successfully!")
        return True
    except Exception as e:
        print(f"❌ Error launching Streamlit: {e}")
        return False

def launch_website():
    """Launch the website in browser."""
    website_path = Path(__file__).parent / "index.html"
    
    if website_path.exists():
        print("🌐 Opening website in browser...")
        webbrowser.open(f"file://{website_path.absolute()}")
        print("✅ Website opened successfully!")
        return True
    else:
        print("❌ Website file not found!")
        return False

def generate_qr_codes():
    """Generate QR codes for mobile access."""
    print("📱 Generating QR codes...")
    
    try:
        # Run the QR code generator
        qr_script = Path(__file__).parent / "generate_qr.py"
        subprocess.run(["python", str(qr_script)], check=True)
        print("✅ QR codes generated successfully!")
        return True
    except Exception as e:
        print(f"❌ Error generating QR codes: {e}")
        return False

def main():
    """Main launcher function."""
    print("🏥 AI Healthcare Assistant - Website Launcher")
    print("=" * 50)
    
    # Generate QR codes first
    generate_qr_codes()
    
    # Wait a moment
    time.sleep(2)
    
    # Launch website
    launch_website()
    
    # Wait a moment
    time.sleep(2)
    
    # Launch Streamlit app
    if launch_streamlit():
        print("\n" + "=" * 50)
        print("🎉 AI Healthcare Assistant is now running!")
        print("📱 Scan QR codes for mobile access")
        print("🌐 Website: file:///path/to/website/index.html")
        print("🖥️ Streamlit: http://localhost:8501")
        print("📱 Mobile: Use QR codes for quick access")
        print("\n💡 Press Ctrl+C to stop the applications")
        
        try:
            # Keep the script running
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n👋 Shutting down AI Healthcare Assistant...")

if __name__ == "__main__":
    main()
