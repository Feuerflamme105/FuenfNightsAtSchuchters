========================================
FÜNF NIGHTS AT SCHUCHTERS - CUSTOM ASSETS
========================================

Put your image files in this folder to add a proper background and Schuchter model.
Supported formats: PNG (recommended), JPG.

----------------------------------------
BACKGROUNDS
----------------------------------------

  menu_bg.png
    - Main menu background.
    - Recommended size: 1280 x 720 (or any; will be scaled to window).

  office_bg.png
    - Security office view (desk, doors, walls).
    - Recommended size: 1280 x 720.
    - Buttons and HUD are drawn on top.

  camera_bg.png
    - Background for the camera tablet screen.
    - Recommended size: 1280 x 720.

  room_0.png ... room_5.png
    - One image per camera room (optional):
      room_0.png = 1A Classroom
      room_1.png = East Hallway
      room_2.png = Cafeteria
      room_3.png = West Hallway
      room_4.png = Teachers' Lounge
      room_5.png = Principal's Office
    - Will be scaled to each camera feed box; any size is fine.

----------------------------------------
SCHUCHTER MODEL
----------------------------------------

  schuchter.png
    - Used when Schuchter appears in a doorway (left/right light)
      and in camera feeds.
    - For doorways: shown ~180 px wide, up to 400 px tall.
    - For cameras: scaled to fit inside the small feed.
    - PNG with transparency (alpha) works best.

  schuchter_jumpscare.png
    - Full-screen image for the game-over jump scare.
    - Recommended size: 1280 x 720 (or same as your window).
    - A close-up or scary pose works great.

----------------------------------------
QUICK START
----------------------------------------

1. Create or find images (photo of the teacher, drawings, or memes).
2. Name them exactly as above and place in this "assets" folder.
3. Run the game: python main.py

You don't need all files. The game works without any; add only the ones you have.
If a file is missing, the game uses the default drawn graphics for that part.
