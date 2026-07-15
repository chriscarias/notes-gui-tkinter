import requests

class APIClient:
    def __init__(self, base_url):
        self.base_url = base_url
        self.token = None

    def login(self, username, password):
        url = f"{self.base_url}/login"
        payload = {"username": username, "password": password}
        response = requests.post(url, json=payload)
        
        if response.status_code == 200:
            self.token = response.json().get("access_token")
            return True, None
        return False, response.json().get("error", "Login failed")

    def get_notes(self):
        if not self.token:
            return None, "Not authenticated"
            
        url = f"{self.base_url}/notes"
        headers = {"Authorization": f"Bearer {self.token}"}
        response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            return response.json(), None
        return None, f"Error: {response.status_code}"
    
    def create_note(self, title, content):
        url = f"{self.base_url}/notes"
        headers = {"Authorization": f"Bearer {self.token}"}
        payload = {"title": title, "content": content}
        
        response = requests.post(url, json=payload, headers=headers)
        return response.status_code == 201, response.json()

    def update_note(self, note_id, title, content, is_completed):
        url = f"{self.base_url}/notes/{note_id}"
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Include 'is_completed' in the payload
        payload = {
            "title": title, 
            "content": content,
            "is_completed": is_completed
        }
        
        response = requests.patch(url, json=payload, headers=headers)
        if response.status_code == 200:
            try:
                return True, response.json()
            except requests.exceptions.JSONDecodeError:
                return True, {}
        return False, f"Update failed with status {response.status_code}"

    def delete_note(self, note_id):
        url = f"{self.base_url}/notes/{note_id}"
        headers = {"Authorization": f"Bearer {self.token}"}
        
        response = requests.delete(url, headers=headers)
        # Assuming your API returns a 200 or 204 on success
        if response.status_code in [200, 204]:
            return True, None
        return False, f"Delete failed with status {response.status_code}"
    
    # We will add create, patch, and delete methods here as we go.