import os
from google.cloud import bigquery
import boto3
import json
from datetime import datetime

from dotenv import load_dotenv # <--- NEW IMPORT

# 1. LOAD SECRETS
load_dotenv()

# CONFIGURATION
# ------------------------------------------------------
# Path to your downloaded Google JSON key
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")

# AWS Config
S3_BUCKET = os.getenv("S3_BUCKET_NAME")
S3_PREFIX = "bronze/source=google_analytics"

def ingest_ga4_data():
    print("⏳ Connecting to BigQuery Public Dataset...")
    client = bigquery.Client()
    
    # We query the public GA4 sample dataset
    # This grabs 100 rows of event data from Jan 31, 2021
    query = """
        SELECT 
            -- Shift Date: Parse string '20210131' -> Date -> Add 5 Years -> String '20260131'
            FORMAT_DATE('%Y%m%d', DATE_ADD(PARSE_DATE('%Y%m%d', event_date), INTERVAL 5 YEAR)) as event_date,
            
            -- Shift Timestamp: Add 5 years worth of microseconds
            event_timestamp + (31553280000000 * 5) as event_timestamp,
            
            event_name, 
            user_pseudo_id, 
            geo.country, 
            platform
        FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_20210131`
        LIMIT 2000
    """
    
    query_job = client.query(query)
    results = query_job.result()
    
    data_to_upload = []
    for row in results:
        # Convert row to dict
        data_to_upload.append(dict(row))
    
    # Generate filename with timestamp (Partitioning preparation)
    file_date = datetime.now().strftime("%Y-%m-%d")
    file_name = f"{S3_PREFIX}/date={file_date}/ga4_extract.json"
    
    # Upload to S3
    s3 = boto3.client('s3')
    print(f"🚀 Uploading {len(data_to_upload)} records to S3...")
    
    s3.put_object(
        Bucket=S3_BUCKET,
        Key=file_name,
        Body=json.dumps(data_to_upload, default=str)
    )
    print(f"✅ Success! Data landed at: s3://{S3_BUCKET}/{file_name}")

if __name__ == "__main__":
    ingest_ga4_data()