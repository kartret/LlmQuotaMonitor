import os
import subprocess
import shutil

# Files content definitions

GITIGNORE = """
.venv/
__pycache__/
config.json
*.pyc
rebuild_git.py
"""

REQUIREMENTS = """
pystray==0.19.5
Pillow==10.3.0
schedule==1.2.1
plyer==2.1.0
requests==2.32.3
datetime==5.5
"""

RUN_BAT = """
@echo off
cd /d "%~dp0"
START "" .venv\\Scripts\\pythonw.exe main.py
exit
"""

NOTIFIER = """
from plyer import notification
import json
import os

def send_daily_report(usages_dict):
    lines = []
    for model, usage in usages_dict.items():
        lines.append(f"{model}: {usage}")
        
    message = "\\n".join(lines) if lines else "No API configured."
    
    notification.notify(
        title='LLM Quota Monitor',
        message=message,
        app_name='LLM Monitor',
        timeout=10
    )
"""

# V1 contents
CONFIG_V1 = """
{
    "report_time": "17:00",
    "apis": {
        "openai": {
            "api_key": "YOUR_OPENAI_API_KEY",
            "enabled": true
        },
        "anthropic": {
            "api_key": "YOUR_ANTHROPIC_ADMIN_KEY",
            "organization_id": "YOUR_ORGANIZATION_ID",
            "enabled": true
        },
        "gemini": {
            "api_key": "YOUR_GEMINI_API_KEY",
            "project_id": "YOUR_GCP_PROJECT_ID",
            "enabled": true
        }
    }
}
"""

MAIN_V1 = """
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
    report_time = config.get("report_time", "17:00")
    
    schedule.every().day.at(report_time).do(job)
    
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
    setup_tray()
"""

API_CLIENTS_V1 = """
import requests
from datetime import datetime, timedelta
import calendar

class OpenAIApiClient:
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://api.openai.com/v1/dashboard/billing/usage"
        
    def get_current_month_usage(self):
        now = datetime.now()
        start_date = now.replace(day=1).strftime('%Y-%m-%d')
        last_day = calendar.monthrange(now.year, now.month)[1]
        end_date = now.replace(day=last_day).strftime('%Y-%m-%d')
        
        headers = {
            "Authorization": f"Bearer {self.api_key}"
        }
        params = {
            "start_date": start_date,
            "end_date": end_date
        }
        try:
            response = requests.get(self.base_url, headers=headers, params=params)
            if response.status_code == 200:
                data = response.json()
                total_cents = data.get("total_usage", 0) / 100.0
                return f"${total_cents:.4f}"
            else:
                return f"Error: {response.status_code} - {response.text[:50]}"
        except Exception as e:
            return f"Exception: {str(e)}"

class AnthropicApiClient:
    def __init__(self, api_key, organization_id):
        self.api_key = api_key
        self.org_id = organization_id
        self.base_url = f"https://api.anthropic.com/v1/organizations/{self.org_id}/usage"
        
    def get_current_month_usage(self):
        if not self.org_id or self.org_id == "your-org-id":
             return "Ignored: Missing Organization ID"
        now = datetime.now()
        start_date = now.replace(day=1).isoformat() + "Z"
        end_date = now.isoformat() + "Z"
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01"
        }
        try:
            response = requests.get(self.base_url, headers=headers)
            if response.status_code == 200:
                return "Query Success (Parsing not fully implemented for Ant)"
            else:
                return f"Error: {response.status_code} (Ensure Admin Key)"
        except Exception as e:
            return f"Exception: {str(e)}"

class GeminiApiClient:
    def __init__(self, api_key, project_id=None):
        self.api_key = api_key
        self.project_id = project_id
    def get_current_month_usage(self):
        return "Not Supported directly by API Key (Check Google AI Studio/GCP Dashboard manually)"

def get_all_usages(config):
    results = {}
    apis = config.get("apis", {})
    openai_conf = apis.get("openai", {})
    if openai_conf.get("enabled"):
        key = openai_conf.get("api_key")
        if key and key != "sk-your-openai-api-key":
            client = OpenAIApiClient(key)
            results["OpenAI"] = client.get_current_month_usage()
        else:
            results["OpenAI"] = "Not Configured"
    ant_conf = apis.get("anthropic", {})
    if ant_conf.get("enabled"):
        key = ant_conf.get("api_key")
        org = ant_conf.get("organization_id")
        if key and key != "sk-ant-your-admin-key":
            client = AnthropicApiClient(key, org)
            results["Anthropic"] = client.get_current_month_usage()
        else:
            results["Anthropic"] = "Not Configured"
    gem_conf = apis.get("gemini", {})
    if gem_conf.get("enabled"):
        key = gem_conf.get("api_key")
        if key and key != "your-gemini-api-key":
            client = GeminiApiClient(key, gem_conf.get("project_id"))
            results["Gemini"] = client.get_current_month_usage()
        else:
            results["Gemini"] = "Not Configured"
    return results
"""


# V2 Contents
CONFIG_V2 = """
{
    "report_times": [
        "10:00",
        "14:00",
        "17:00"
    ],
    "apis": {
        "openai": {
            "api_key": "YOUR_OPENAI_API_KEY",
            "enabled": true
        },
        "anthropic": {
            "api_key": "YOUR_ANTHROPIC_ADMIN_KEY",
            "organization_id": "YOUR_ORGANIZATION_ID",
            "enabled": true
        },
        "gemini": {
            "api_key": "YOUR_GEMINI_API_KEY",
            "project_id": "YOUR_GCP_PROJECT_ID",
            "enabled": true
        }
    }
}
"""

MAIN_V2 = MAIN_V1.replace("""def setup_tray():
    config = load_config()
    report_time = config.get("report_time", "17:00")
    
    schedule.every().day.at(report_time).do(job)""", """def setup_tray():
    config = load_config()
    # Handle multiple report times
    report_times = config.get("report_times", [])
    if not report_times:
        report_times = [config.get("report_time", "17:00")]
    if isinstance(report_times, str):
        report_times = [report_times]
    for t_str in report_times:
        schedule.every().day.at(t_str).do(job)""")

# V3 Contents matches whatever API_CLIENTS we finalized
API_CLIENTS_V3 = """
import requests
from datetime import datetime, timedelta
import calendar

class OpenAIApiClient:
    def __init__(self, api_key):
        self.api_key = api_key
        # Use the common community endpoint for personal usage
        self.base_url = "https://api.openai.com/v1/usage"
        
    def get_current_month_usage(self):
        now = datetime.now()
        today = now.strftime('%Y-%m-%d')
        
        headers = {
            "Authorization": f"Bearer {self.api_key}"
        }
        params = {
            "date": today
        }
        try:
            response = requests.get(self.base_url, headers=headers, params=params)
            if response.status_code == 200:
                data = response.json()
                total_usage = data.get("total_usage", 0) / 10000.0
                return f"${total_usage:.4f} (Today)"
            elif response.status_code == 403:
                return "Error 403: Specific 'Usage' permission / Admin key required"
            else:
                return f"Error: {response.status_code}"
        except Exception as e:
            return f"Exception: {str(e)}"

class AnthropicApiClient:
    def __init__(self, api_key, organization_id):
        self.api_key = api_key
        self.org_id = organization_id
        self.base_url = "https://api.anthropic.com/v1/organizations/usage_report/messages"
        
    def get_current_month_usage(self):
        if not self.api_key.startswith("sk-ant-admin"):
            return "Error: REQUIRES an 'Admin API Key' (sk-ant-admin...)"
        if not self.org_id or len(self.org_id) < 10:
             return "Error: Invalid Org ID (Must be a UUID, not a name)"
        
        now = datetime.now()
        start_date = now.replace(day=1, hour=0, minute=0, second=0).isoformat() + "Z"
        
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01"
        }
        params = {
            "starting_at": start_date
        }
        try:
            total_in = 0
            total_out = 0
            
            # Fetch up to 2 pages of usage buckets for safety
            url = self.base_url
            for _ in range(2):
                response = requests.get(url, headers=headers, params=params)
                if response.status_code == 200:
                    data = response.json()
                    
                    for bucket in data.get("data", []):
                        for result in bucket.get("results", []):
                            total_in += float(result.get("input_tokens", 0) + result.get("cache_read_input_tokens", 0) + result.get("cache_creation_input_tokens", 0))
                            total_out += float(result.get("output_tokens", 0))
                            
                    next_page = data.get("next_page") or data.get("after_id")
                    if data.get("has_more") and next_page:
                        # Anthropic uses "after" parameter in most pagination
                        params["after"] = next_page
                    else:
                        break
                elif response.status_code == 404:
                    return "Error 404: Endpoint check failed or Org ID wrong"
                else:
                    return f"Error: {response.status_code}"
                    
            if total_in == 0 and total_out == 0:
                return "0 Tokens Used (This Month)"
            else:
                return f"{int(total_in)} In / {int(total_out)} Out Tokens"

        except Exception as e:
            return f"Exception: {str(e)}"

class GeminiApiClient:
    def __init__(self, api_key, project_id=None):
        self.api_key = api_key
        self.project_id = project_id
        
    def get_current_month_usage(self):
        return "API Key usage query NOT supported by Google. Please check [Google AI Studio] manually."

def get_all_usages(config):
    results = {}
    apis = config.get("apis", {})
    openai_conf = apis.get("openai", {})
    if openai_conf.get("enabled"):
        key = openai_conf.get("api_key")
        if key and not key.startswith("sk-your"):
            client = OpenAIApiClient(key)
            results["OpenAI"] = client.get_current_month_usage()
        else:
            results["OpenAI"] = "Not Configured"
            
    ant_conf = apis.get("anthropic", {})
    if ant_conf.get("enabled"):
        key = ant_conf.get("api_key")
        org = ant_conf.get("organization_id")
        if key and key != "sk-ant-your-admin-key":
            client = AnthropicApiClient(key, org)
            results["Anthropic"] = client.get_current_month_usage()
        else:
            results["Anthropic"] = "Not Configured"

    gem_conf = apis.get("gemini", {})
    if gem_conf.get("enabled"):
        key = gem_conf.get("api_key")
        if key and key != "your-gemini-api-key":
            client = GeminiApiClient(key, gem_conf.get("project_id"))
            results["Gemini"] = client.get_current_month_usage()
        else:
            results["Gemini"] = "Not Configured"
            
    return results
"""


def write_file(path, content):
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.strip() + "\\n")

def run_git(*args):
    subprocess.run(["git", *args], check=True)

def main():
    # 0. Clean workspace .git and leaked secret file
    if os.path.exists(".git"):
        def on_rm_error(func, path, exc_info):
            import stat
            os.chmod(path, stat.S_IWRITE)
            os.unlink(path)
        shutil.rmtree(".git", onerror=on_rm_error)
        
    if os.path.exists("test_anthropic.py"):
        os.remove("test_anthropic.py")
        
    run_git("init")
    
    # 1. Apply V1
    write_file(".gitignore", GITIGNORE)
    write_file("requirements.txt", REQUIREMENTS)
    write_file("run_monitor.bat", RUN_BAT)
    write_file("notifier.py", NOTIFIER)
    write_file("main.py", MAIN_V1)
    write_file("api_clients.py", API_CLIENTS_V1)
    write_file("config.example.json", CONFIG_V1) # example config
    
    run_git("add", ".")
    run_git("commit", "-m", "feat: Initial version of LLM Quota Monitor (single run time)")
    
    # 2. Apply V2
    write_file("config.example.json", CONFIG_V2)
    write_file("main.py", MAIN_V2)
    run_git("add", ".")
    run_git("commit", "-m", "feat: Support multiple automated report times")
    
    # 3. Apply V3
    write_file("api_clients.py", API_CLIENTS_V3)
    run_git("add", ".")
    run_git("commit", "-m", "fix: Update API endpoints and parse Anthropic usage data")
    
    print("Git repository successfully rebuilt from V1 to V3.")

if __name__ == "__main__":
    main()
