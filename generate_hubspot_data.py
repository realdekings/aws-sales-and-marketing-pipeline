import requests
import json
import random
from faker import Faker
from datetime import datetime, timedelta
from dotenv import load_dotenv
import os

load_dotenv() # This reads the .env file


# CONFIGURATION
HUBSPOT_ACCESS_TOKEN = os.getenv("HUBSPOT_ACCESS_TOKEN")

# Setup Faker
fake = Faker()

def generate_fake_deal():
    """Generates a random deal payload compatible with HubSpot API"""
    
    # Randomize Deal Stages (Standard HubSpot stages)
    stages = [
        "appointmentscheduled", "qualifiedtobuy", "presentationscheduled", 
        "decisionmakerboughtin", "contractsent", "closedwon", "closedlost"
    ]
    
    # Randomize Close Date (within last 180 days)
    days_ago = random.randint(0, 180)
    close_date = (datetime.now() - timedelta(days=days_ago)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    
    amount = round(random.uniform(2000, 50000), 2)
    company_name = fake.company()
    
    return {
        "properties": {
            "dealname": f"{company_name} - Q1 Upsell",
            "amount": str(amount),
            "dealstage": random.choice(stages),
            "pipeline": "default",
            "closedate": close_date
        }
    }

def push_to_hubspot(n=50):
    url = "https://api.hubapi.com/crm/v3/objects/deals"
    headers = {
        'Authorization': f'Bearer {HUBSPOT_ACCESS_TOKEN}',
        'Content-Type': 'application/json'
    }
    
    print(f"🚀 Generating {n} fake deals in HubSpot...")
    
    success_count = 0
    for i in range(n):
        payload = generate_fake_deal()
        response = requests.post(url, headers=headers, json=payload)
        
        if response.status_code == 201:
            success_count += 1
            print(f"✅ Created: {payload['properties']['dealname']} (${payload['properties']['amount']})")
        else:
            print(f"❌ Failed: {response.text}")
            
    print(f"\n🎉 Finished! Successfully created {success_count}/{n} deals.")

if __name__ == "__main__":
    push_to_hubspot(500)