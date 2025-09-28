#!/usr/bin/env python3
"""
Debug verification issue
"""

import requests
import json
import time
import uuid
import subprocess
import re

BASE_URL = "https://talent-hub-132.preview.emergentagent.com/api"

def make_request(method, endpoint, data=None, headers=None):
    """Make HTTP request with error handling"""
    url = f"{BASE_URL}{endpoint}"
    
    try:
        if method.upper() == "GET":
            response = requests.get(url, headers=headers, timeout=30)
        elif method.upper() == "POST":
            response = requests.post(url, json=data, headers=headers, timeout=30)
        
        print(f"{method} {endpoint} -> {response.status_code}")
        if response.content:
            print(f"Response: {response.json()}")
        return response.status_code, response.json() if response.content else {}
    
    except Exception as e:
        print(f"Error: {e}")
        return 500, {"error": str(e)}

def get_latest_verification_token(email):
    """Get the latest verification token for specific email from logs"""
    try:
        result = subprocess.run(['tail', '-n', '20', '/var/log/supervisor/backend.out.log'], 
                              capture_output=True, text=True)
        log_content = result.stdout
        print("Recent logs:")
        print(log_content)
        
        # Look for verification email for this specific email
        pattern = f'VERIFICATION EMAIL for {re.escape(email)}: .*?token=([A-Za-z0-9_-]+)'
        match = re.search(pattern, log_content)
        if match:
            return match.group(1)
        return None
    except Exception as e:
        print(f"Error extracting token: {e}")
        return None

# Test the verification flow step by step
print("=== Debug Verification Flow ===")

# 1. Register user
test_email = f"debug_{uuid.uuid4().hex[:8]}@example.com"
registration_data = {
    "email": test_email,
    "password": "DebugTest123",
    "name": "Debug User"
}

print(f"\n1. Registering user: {test_email}")
status, response = make_request("POST", "/register", registration_data)

if status != 201:
    print("Registration failed!")
    exit(1)

# 2. Get verification token
print("\n2. Getting verification token from logs...")
time.sleep(1)
token = get_latest_verification_token(test_email)
if not token:
    print("Could not get verification token!")
    exit(1)

print(f"Token: {token}")

# 3. Verify email
print(f"\n3. Verifying email with token...")
verification_data = {"token": token}
status, response = make_request("POST", "/verify-email", verification_data)

if status != 200:
    print("Verification failed!")
    exit(1)

# 4. Try to login immediately
print(f"\n4. Attempting login...")
login_data = {
    "email": test_email,
    "password": "DebugTest123"
}
status, response = make_request("POST", "/login", login_data)

if status == 200:
    print("✅ Login successful!")
    print(f"Access token: {response.get('access_token', 'N/A')[:50]}...")
else:
    print("❌ Login failed!")
    print(f"Error: {response}")

print("\n=== Debug Complete ===")