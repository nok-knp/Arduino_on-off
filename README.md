# Smart LED Controller

A minimal Flask web app to control an LED/Arduino device from the browser.

## Run

1. Install requirements:
   `pip install -r requirements.txt`
2. Start the app:
   `python run.py`
3. Open http://127.0.0.1:5000

## Notes

- The web UI sends `ON` and `OFF` commands to the Arduino via serial.
- If the Arduino is not connected, the UI will show a disconnected message.
- Optional: set `ARDUINO_PORT` to the correct COM port before launching.
