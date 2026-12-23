@echo off
echo Installing dependencies...
pip install -r requirements.txt pyinstaller

echo Building executable...
pyinstaller --onefile --noconsole --name "RemotePCControl" main_windows.py

echo Done! Your executable is located in the "dist" folder.
pause
