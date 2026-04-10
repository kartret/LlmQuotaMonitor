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
            
    return results\n