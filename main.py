import pystray
from PIL import Image, ImageDraw
import time
import threading
import schedule
import json
import os
import io

from api_clients import get_all_usages
from notifier import send_daily_report

CONFIG_PATH = os.path.join(os.path.dirname(__file__), 'config.json')

def load_config():
    if not os.path.exists(CONFIG_PATH):
        return {}
    with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)

def create_image():
    width = 64
    height = 64
    color = (0, 120, 215)
    image = Image.new('RGB', (width, height), color)
    draw = ImageDraw.Draw(image)
    draw.ellipse((16, 16, 48, 48), outline="white", width=4)
    draw.line((40, 40, 56, 56), fill="white", width=4)
    return image

def job():
    config = load_config()
    usages = get_all_usages(config)
    send_daily_report(usages)

def run_schedule():
    while True:
        schedule.run_pending()
        time.sleep(1)

def on_report_now(icon, item):
    job()

def on_exit(icon, item):
    icon.stop()

def setup_tray():
    config = load_config()
    # Handle multiple report times
    report_times = config.get("report_times", [])
    if not report_times:
        report_times = [config.get("report_time", "17:00")]
    if isinstance(report_times, str):
        report_times = [report_times]
    for t_str in report_times:
        schedule.every().day.at(t_str).do(job)
    
    t = threading.Thread(target=run_schedule, daemon=True)
    t.start()
    
    icon_image = create_image()
    menu = pystray.Menu(
        pystray.MenuItem('Report Now', on_report_now),
        pystray.MenuItem('Exit', on_exit)
    )
    
    icon = pystray.Icon("LLM Quota Monitor", icon_image, "Quota Monitor", menu)
    icon.run()

if __name__ == "__main__":
    setup_tray()\n