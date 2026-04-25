# Limbus Overlay

Limbus Company in-game real-time combat overlay tool. 
Automatically tracks combat slots using OpenCV template matching.

## Features
- **Real-time Screen Monitoring**: Captures Limbus Company client window automatically.
- **Robust Template Matching**: Uses `cv2.TM_CCOEFF_NORMED` to stay robust against dynamic in-game UI changes and color highlights (e.g. mouse hover effects).
- **Fast Performance**: Excludes heavy masking and dynamic bounds checking for maximum runtime efficiency.
- **Multi-resolution Support**: Tools included to set regions based on user's current game resolution.

## Project Structure
- `/main/`: Core application logic (Window Manager, Overlay UI, Screen Analyzer)
- `/tools/`: Helper scripts for setting up coordinates (`resolution_setter.py`, `capture_point_picker.py`)
- `/Image_Clawler/`: Scripts for downloading necessary asset images

## Setup
1. Clone the repository.
2. Ensure you have Python installed.
3. Install dependencies: `pip install opencv-python numpy mss pywin32 PyQt5` (or check `requirements.txt` if available).
4. Run `Image_Clawler` script to download necessary template images.
5. Use `tools/capture_point_picker.py` to set up your screen coordinates (`regions.json`).

## Usage
Run `main/main.py`. Ensure your game is running and visible.
