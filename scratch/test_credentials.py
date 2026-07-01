import sys
import os
import requests

# Add the project root to the python import path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.core.config import settings

def test_credentials_with_google():
    """
    Sends a mock POST request to Google's token server using the configured credentials.
    If Google returns 'invalid_client', the Client ID or Client Secret in .env is incorrect.
    If Google returns 'invalid_grant', the Client ID and Secret are correct (Google only rejected because the code is empty).
    """
    print("Testing credentials with Google Token Server...")
    print(f"Loaded Client ID: {settings.GOOGLE_CLIENT_ID[:15]}...{settings.GOOGLE_CLIENT_ID[-15:] if len(settings.GOOGLE_CLIENT_ID) > 30 else ''}")
    
    token_url = "https://oauth2.googleapis.com/token"
    
    # We send a dummy exchange request with empty code to test credentials validation
    data = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "client_secret": settings.GOOGLE_CLIENT_SECRET,
        "code": "dummy_test_code_does_not_matter",
        "grant_type": "authorization_code",
        "redirect_uri": settings.GOOGLE_REDIRECT_URI
    }
    
    try:
        response = requests.post(token_url, data=data)
        response_json = response.json()
        error = response_json.get("error")
        error_description = response_json.get("error_description", "")
        
        print(f"\nResponse Status Code: {response.status_code}")
        print(f"Google Error Code: {error}")
        print(f"Google Error Description: {error_description}")
        
        if error == "invalid_client":
            print("\n❌ RESULT: GOOGLE REJECTED YOUR CLIENT ID OR CLIENT SECRET.")
            print("Action: Please check your .env file and make sure there are no typos, and that the secret was copied correctly.")
        elif error in ["invalid_grant", "bad_request"]:
            print("\n✅ RESULT: YOUR CLIENT ID AND CLIENT SECRET ARE CORRECT!")
            print("Google validated your Client ID and Secret, and only rejected because the 'code' parameter is dummy/invalid.")
            print("This means the credentials in .env are correct, and the failure during login is due to another issue (e.g. code reuse or redirect URI mismatch).")
        else:
            print(f"\nUnknown response from Google: {response_json}")
            
    except Exception as e:
        print(f"Failed to communicate with Google Token Server: {str(e)}")

if __name__ == "__main__":
    test_credentials_with_google()
