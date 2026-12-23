@echo off
echo Installing dependencies...
python -m pip install -r requirements.txt pyinstaller

echo Building executable...
python -m PyInstaller --onefile --noconsole --name "LunarSwitch" main_windows.py

echo Done! Your executable is located in the "dist" folder.
pause@echo off
echo Installing dependencies...
pip install -r requirements.txt pyinstaller

echo Building executable...
pyinstaller --onefile --noconsole --name "LunarSwitch" main_windows.py

echo Done! Your executable is located in the "dist" folder.
pause
