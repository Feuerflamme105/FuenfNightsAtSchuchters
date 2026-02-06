# Fünf Nights at Schuchters

A parody of Five Nights at Freddy's 1 – school edition. Survive the night shift until 6 AM. Don't let Schuchter catch you!

## How to run

1. Install Python 3.8+ and create a virtual environment (optional):
   ```bash
   cd FuenfNightsAtSchuchters
   python -m venv venv
   venv\Scripts\activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Start the game:
   ```bash
   python main.py
   ```

## Controls

- **CAMERAS** – Open/close the camera tablet to see rooms (1A Classroom, East Hallway, Cafeteria, West Hallway, Teachers' Lounge, Principal's Office).
- **DOOR** – Close or open the door. When closed, Schuchter goes back to the start; when open and she’s at the door, game over.
- **LIGHT** – Flash the hallway to see if Schuchter is at the door (only works when the door is open).
- **Music box** – In the camera view, select **Principal's Office** (bottom-right feed) and **hold** “HOLD TO WIND MUSIC BOX” to keep the Principal at bay.

## Tips

- Power is limited. Use doors and lights wisely.
- Watch the cameras to see where Schuchter is. She moves through the school toward your office.
- If she reaches a door and it's open, it's game over (jump scare).
- Survive until 6 AM to win the night. Nights 1–5 get progressively harder.

## Custom backgrounds and Schuchter model

You can add your own images so the game has a proper background and a "model" for Schuchter:

1. Create an **`assets`** folder inside `FuenfNightsAtSchuchters` (it already exists).
2. Add image files with these **exact names** (PNG or JPG):

| File | Purpose |
|------|--------|
| `menu_bg.png` | Main menu background |
| `office_bg.png` | Office/desk background |
| `camera_bg.png` | Camera tablet background |
| `room_0.png` … `room_5.png` | One image per camera room (optional) |
| **`schuchter.png`** | Schuchter in doorways and camera feeds (use PNG with transparency) |
| **`schuchter_jumpscare.png`** | Full-screen jump scare image |

Recommended size for full-screen images: **1280×720**. The game scales them to the window.  
See **`assets/ASSETS_README.txt`** for details. You don’t need every file; missing ones use the default graphics.

## Build app to share (no Python needed for friends)

You can turn the game into a **standalone Windows app** so friends can play without installing Python or using PowerShell.

1. **One-time setup:** install PyInstaller:
   ```powershell
   pip install pyinstaller
   ```

2. **Build the app:** double-click **`build_app.bat`** (or run it from PowerShell).  
   This creates a folder: **`dist\FuenfNightsAtSchuchters\`**

3. **Share with friends:**
   - Zip the **entire** folder `dist\FuenfNightsAtSchuchters` (it contains the .exe, the `assets` folder, and required files).
   - Send the zip (e.g. via Discord, Google Drive, USB).
   - They **unzip** and double-click **`FuenfNightsAtSchuchters.exe`** to play.  
   No Python or PowerShell needed on their PC.

**Note:** The built app is for **Windows** only. The `assets` folder is copied into the app folder so custom images are included.

Have fun – and good luck with the prank!
