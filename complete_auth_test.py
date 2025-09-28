#!/usr/bin/env python3
"""
Complete Authentication Flow Test for Recruitment Platform
Tests the full authentication flow including email verification
"""

import requests
import json
import time
import uuid
import subprocess
import re
from datetime import datetime

# Configuration
BASE_URL = "https://talent-hub-132.preview.emergentagent.com/api"
TIMEOUT = 30

def print_test_header(test_name):
    """Print formatted test header"""
    print(f"\n{'='*60}")
    print(f"TESTING: {test_name}")
    print(f"{'='*60}")

def print_result(test_name, success, message=""):
    """Print test result"""
    status = "✅ PASS" if success else "❌ FAIL"
    print(f"{status} - {test_name}")
    if message:
        print(f"   Message: {message}")
    print()

def make_request(method, endpoint, data=None, headers=None):
    """Make HTTP request with error handling"""
    url = f"{BASE_URL}{endpoint}"
    
    try:
        if method.upper() == "GET":
            response = requests.get(url, headers=headers, timeout=TIMEOUT)
        elif method.upper() == "POST":
            response = requests.post(url, json=data, headers=headers, timeout=TIMEOUT)
        elif method.upper() == "PUT":
            response = requests.put(url, json=data, headers=headers, timeout=TIMEOUT)
        
        return response.status_code, response.json() if response.content else {}
    
    except Exception as e:
        return 500, {"error": str(e)}

def get_verification_token_from_logs():
    """Extract verification token from backend logs"""
    try:
        result = subprocess.run(['tail', '-n', '50', '/var/log/supervisor/backend.out.log'], 
                              capture_output=True, text=True)
        log_content = result.stdout
        
        # Look for the most recent verification token
        tokens = re.findall(r'verify-email\?token=([A-Za-z0-9_-]+)', log_content)
        if tokens:
            return tokens[-1]  # Return the most recent token
        return None
    except Exception as e:
        print(f"Error extracting token: {e}")
        return None

def test_complete_auth_flow():
    """Test complete authentication flow"""
    print_test_header("Complete Authentication Flow Test")
    
    # Step 1: Register a new user
    test_email = f"authtest_{uuid.uuid4().hex[:8]}@example.com"
    test_password = "AuthTest123"
    
    registration_data = {
        "email": test_email,
        "password": test_password,
        "name": "Auth Test User",
        "phone": "+1234567890",
        "location": "Test City"
    }
    
    print("Step 1: Registering user...")
    status_code, response = make_request("POST", "/register", registration_data)
    
    if status_code != 201:
        print_result("User Registration", False, f"Registration failed: {response}")
        return False
    
    print_result("User Registration", True, "User registered successfully")
    user_id = response.get("user_id")
    
    # Step 2: Extract verification token from logs
    print("Step 2: Extracting verification token...")
    time.sleep(1)  # Wait for log to be written
    verification_token = get_verification_token_from_logs()
    
    if not verification_token:
        print_result("Token Extraction", False, "Could not extract verification token from logs")
        return False
    
    print_result("Token Extraction", True, f"Extracted token: {verification_token[:20]}...")
    
    # Step 3: Verify email
    print("Step 3: Verifying email...")
    verification_data = {"token": verification_token}
    status_code, response = make_request("POST", "/verify-email", verification_data)
    
    if status_code != 200:
        print_result("Email Verification", False, f"Verification failed: {response}")
        return False
    
    print_result("Email Verification", True, "Email verified successfully")
    
    # Step 4: Login to get tokens
    print("Step 4: Logging in...")
    login_data = {
        "email": test_email,
        "password": test_password
    }
    
    status_code, response = make_request("POST", "/login", login_data)
    
    if status_code != 200:
        print_result("User Login", False, f"Login failed: {response}")
        return False
    
    access_token = response.get("access_token")
    refresh_token = response.get("refresh_token")
    
    if not access_token or not refresh_token:
        print_result("User Login", False, "Login response missing tokens")
        return False
    
    print_result("User Login", True, "Login successful with tokens")
    
    # Step 5: Test protected profile endpoint
    print("Step 5: Testing protected profile endpoint...")
    headers = {"Authorization": f"Bearer {access_token}"}
    status_code, response = make_request("GET", "/profile", headers=headers)
    
    if status_code != 200:
        print_result("Protected Profile Access", False, f"Profile access failed: {response}")
        return False
    
    required_fields = ["id", "email", "name", "email_verified"]
    if not all(field in response for field in required_fields):
        print_result("Protected Profile Access", False, f"Profile response missing fields: {response}")
        return False
    
    print_result("Protected Profile Access", True, "Profile accessed successfully")
    
    # Step 6: Test token refresh
    print("Step 6: Testing token refresh...")
    refresh_data = {"refresh_token": refresh_token}
    status_code, response = make_request("POST", "/refresh-token", refresh_data)
    
    if status_code != 200:
        print_result("Token Refresh", False, f"Token refresh failed: {response}")
        return False
    
    new_access_token = response.get("access_token")
    new_refresh_token = response.get("refresh_token")
    
    if not new_access_token or not new_refresh_token:
        print_result("Token Refresh", False, "Refresh response missing tokens")
        return False
    
    print_result("Token Refresh", True, "Tokens refreshed successfully")
    
    # Step 7: Test profile update
    print("Step 7: Testing profile update...")
    headers = {"Authorization": f"Bearer {new_access_token}"}
    update_data = {
        "name": "Updated Auth Test User",
        "location": "Updated Test City"
    }
    
    status_code, response = make_request("PUT", "/profile", update_data, headers)
    
    if status_code != 200:
        print_result("Profile Update", False, f"Profile update failed: {response}")
        return False
    
    if response.get("name") != update_data["name"]:
        print_result("Profile Update", False, "Profile update didn't reflect changes")
        return False
    
    print_result("Profile Update", True, "Profile updated successfully")
    
    # Step 8: Test get all users
    print("Step 8: Testing get all users...")
    status_code, response = make_request("GET", "/users", headers=headers)
    
    if status_code != 200:
        print_result("Get All Users", False, f"Get users failed: {response}")
        return False
    
    if not isinstance(response, list):
        print_result("Get All Users", False, f"Expected list, got: {type(response)}")
        return False
    
    print_result("Get All Users", True, f"Retrieved {len(response)} users")
    
    print("\n🎉 Complete authentication flow test PASSED!")
    return True

if __name__ == "__main__":
    success = test_complete_auth_flow()
    if not success:
        print("\n❌ Complete authentication flow test FAILED!")
        exit(1)
    else:
        print("\n✅ All authentication flow tests completed successfully!")
        exit(0)