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
    return results\n