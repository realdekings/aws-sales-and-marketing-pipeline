
import requests
import json
import boto3
from datetime import datetime
import time
import os
from dotenv import load_dotenv # <--- NEW IMPORT

# 1. LOAD SECRETS
load_dotenv() # This reads the .env file

# CONFIGURATION
# ------------------------------------------------------
HUBSPOT_ACCESS_TOKEN = os.getenv("HUBSPOT_ACCESS_TOKEN")
S3_BUCKET = os.getenv("S3_BUCKET_NAME")
S3_PREFIX = "bronze/source=hubspot"

# Safety Check
if not HUBSPOT_ACCESS_TOKEN:
    raise ValueError("❌ Missing HubSpot Token! Check your .env file.")

def ingest_hubspot_deals():
    print("⏳ Connecting to HubSpot API...")
    
    url = "https://api.hubapi.com/crm/v3/objects/deals"
    headers = {
        'Authorization': f'Bearer {HUBSPOT_ACCESS_TOKEN}',
        'Content-Type': 'application/json'
    }
    
    all_deals = []
    has_more = True
    after_cursor = None
    
    while has_more:
        # Define parameters for this specific "page" of data
        params = {
            'limit': 100, # Max allowed by HubSpot
            'properties': 'dealname,amount,dealstage,closedate,pipeline'
        }
        
        # If we have a cursor from the last loop, add it to params
        if after_cursor:
            params['after'] = after_cursor
            
        print(f"   ... Fetching next batch (Cursor: {after_cursor})")
        response = requests.get(url, headers=headers, params=params)
        
        if response.status_code == 200:
            data = response.json()
            results = data['results']
            
            # Add this batch to our main list
            all_deals.extend(results)
            
            # Check if there is a next page
            if 'paging' in data and 'next' in data['paging']:
                after_cursor = data['paging']['next']['after']
                has_more = True
                # Sleep briefly to be nice to the API limits
                time.sleep(0.5) 
            else:
                has_more = False
                after_cursor = None
                
        else:
            print(f"❌ Error: {response.status_code} - {response.text}")
            break
    
    print(f"📦 Total deals fetched: {len(all_deals)}")
    
    # ------------------------------------------------------
    # UPLOAD TO S3
    # ------------------------------------------------------
    if all_deals:
        # Add ingestion metadata
        ingestion_time = datetime.now().isoformat()
        for record in all_deals:
            record['ingestion_time'] = ingestion_time
            
        # File Naming
        file_date = datetime.now().strftime("%Y-%m-%d")
        file_name = f"{S3_PREFIX}/date={file_date}/hubspot_deals_full.json"
        
        s3 = boto3.client('s3')
        print(f"🚀 Uploading {len(all_deals)} deals to S3...")
        
        s3.put_object(
            Bucket=S3_BUCKET,
            Key=file_name,
            Body=json.dumps(all_deals)
        )
        print(f"✅ Success! Data landed at: s3://{S3_BUCKET}/{file_name}")

if __name__ == "__main__":
    ingest_hubspot_deals()