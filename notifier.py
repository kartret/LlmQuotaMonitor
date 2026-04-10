from plyer import notification
import json
import os

def send_daily_report(usages_dict):
    lines = []
    for model, usage in usages_dict.items():
        lines.append(f"{model}: {usage}")
        
    message = "\n".join(lines) if lines else "No API configured."
    
    notification.notify(
        title='LLM Quota Monitor',
        message=message,
        app_name='LLM Monitor',
        timeout=10
    )\n