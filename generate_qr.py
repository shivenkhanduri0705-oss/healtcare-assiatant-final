#!/usr/bin/env python3
"""
QR Code Generator for AI Healthcare Assistant
Generates QR codes for easy mobile access to the web app.
"""

import qrcode
import os
from datetime import datetime

def generate_qr_code(url="http://localhost:8501", output_dir="website"):
    """Generate QR code for the AI Healthcare Assistant."""
    
    # Create output directory if it doesn't exist
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    # Generate QR code
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(url)
    qr.make(fit=True)
    
    # Create QR code image with custom colors
    img = qr.make_image(fill_color="#0f766e", back_color="white")
    
    # Save QR code
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    qr_filename = f"{output_dir}/ai_healthcare_qr_{timestamp}.png"
    
    img.save(qr_filename)
    
    print(f"✅ QR Code generated successfully!")
    print(f"📱 Filename: {qr_filename}")
    print(f"🌐 URL: {url}")
    print(f"📂 Saved in: {output_dir}/")
    
    return qr_filename

def generate_multiple_qr_codes():
    """Generate QR codes for different access scenarios."""
    
    urls = [
        ("Local Development", "http://localhost:8501"),
        ("Network Access", "http://192.168.1.9:8501"),
        ("Demo Version", "https://ai-healthcare-demo.example.com"),
    ]
    
    print("🎨 Generating QR Codes for AI Healthcare Assistant")
    print("=" * 50)
    
    # Ensure website directory exists
    if not os.path.exists("website"):
        os.makedirs("website")
    
    for name, url in urls:
        print(f"\n📱 Generating QR for: {name}")
        print(f"🌐 URL: {url}")
        
        try:
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            qr.add_data(url)
            qr.make(fit=True)
            
            # Custom styling for each QR
            if name == "Local Development":
                img = qr.make_image(fill_color="#0f766e", back_color="white")
            elif name == "Network Access":
                img = qr.make_image(fill_color="#0891b2", back_color="white")
            else:
                img = qr.make_image(fill_color="#dc2626", back_color="white")
            
            filename = f"qr_{name.lower().replace(' ', '_')}.png"
            img.save(filename)
            
            print(f"✅ Saved: {filename}")
            
        except Exception as e:
            print(f"❌ Error generating QR for {name}: {e}")
    
    print("\n" + "=" * 50)
    print("🎉 QR Code generation complete!")
    print("💡 Use these QR codes for easy mobile access to your app")

if __name__ == "__main__":
    # Check if qrcode library is installed
    try:
        import qrcode
    except ImportError:
        print("❌ qrcode library not found. Install with:")
        print("pip install qrcode[pil]")
        exit(1)
    
    # Generate QR codes
    generate_multiple_qr_codes()
