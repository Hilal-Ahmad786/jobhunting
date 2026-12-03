
import sys
import os
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.DEBUG)

print(f"Python executable: {sys.executable}")
print(f"Python version: {sys.version}")

try:
    import PyQt6
    print(f"PyQt6 file: {PyQt6.__file__}")
    
    qt_root = Path(PyQt6.__file__).parent
    qt6_root = qt_root / "Qt6"
    plugins_root = qt6_root / "plugins"
    platforms_root = plugins_root / "platforms"
    
    print(f"Qt Root: {qt_root}")
    print(f"Plugins Root: {plugins_root} (Exists: {plugins_root.exists()})")
    print(f"Platforms Root: {platforms_root} (Exists: {platforms_root.exists()})")
    
    if platforms_root.exists():
        cocoa_plugin = platforms_root / "libqcocoa.dylib"
        print(f"Cocoa Plugin: {cocoa_plugin} (Exists: {cocoa_plugin.exists()})")
        
    # Check env vars
    print("Environment Variables:")
    for key in ['QT_PLUGIN_PATH', 'QT_QPA_PLATFORM_PLUGIN_PATH', 'DYLD_LIBRARY_PATH', 'DYLD_FRAMEWORK_PATH']:
        print(f"  {key}: {os.environ.get(key, 'Not Set')}")
        
    print("\nAttempting to initialize QApplication...")
    from PyQt6.QtWidgets import QApplication
    app = QApplication(sys.argv)
    print("QApplication initialized successfully!")
    
except ImportError as e:
    print(f"ImportError: {e}")
except Exception as e:
    print(f"Exception: {e}")
