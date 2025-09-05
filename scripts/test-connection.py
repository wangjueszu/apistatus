#!/usr/bin/env python3

import sys
import os
import pymysql
from dotenv import load_dotenv

load_dotenv()

def test_local_db():
    """Test local database connection"""
    print("Testing local database connection...")
    
    try:
        conn = pymysql.connect(
            host='localhost',
            port=int(os.getenv('DB_PORT', 3307)),
            user=os.getenv('DB_USER', 'statususer'),
            password=os.getenv('DB_PASSWORD', 'status_pwd'),
            database=os.getenv('DB_NAME', 'statusdb'),
            connect_timeout=10
        )
        
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM models")
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        
        print(f"✅ Local database connected successfully. Found {result[0]} models.")
        return True
        
    except Exception as e:
        print(f"❌ Local database connection failed: {e}")
        return False

def test_remote_db():
    """Test remote database connection"""
    print("Testing remote database connection...")
    
    try:
        conn = pymysql.connect(
            host=os.getenv('REMOTE_DB_HOST', 'localhost'),
            port=int(os.getenv('REMOTE_DB_PORT', 3306)),
            user=os.getenv('REMOTE_DB_USER', 'readonly'),
            password=os.getenv('REMOTE_DB_PASSWORD', 'password'),
            database=os.getenv('REMOTE_DB_NAME', 'oneapi'),
            connect_timeout=10
        )
        
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM logs LIMIT 1")
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        
        print(f"✅ Remote database connected successfully. Logs table accessible.")
        return True
        
    except Exception as e:
        print(f"❌ Remote database connection failed: {e}")
        return False

def test_api():
    """Test API connection"""
    print("Testing API connection...")
    
    try:
        import requests
        
        api_port = os.getenv('API_PORT', 8000)
        response = requests.get(f'http://localhost:{api_port}/healthz', timeout=10)
        
        if response.status_code == 200:
            print("✅ API is responding successfully.")
            return True
        else:
            print(f"❌ API returned status code: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ API connection failed: {e}")
        return False

def main():
    print("🔍 Testing system connections...\n")
    
    results = {
        'local_db': test_local_db(),
        'remote_db': test_remote_db(),
        'api': test_api()
    }
    
    print("\n" + "="*50)
    print("SUMMARY:")
    
    for test, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  {test.replace('_', ' ').title()}: {status}")
    
    if all(results.values()):
        print("\n🎉 All tests passed! System is ready.")
        sys.exit(0)
    else:
        print("\n⚠️  Some tests failed. Please check configuration.")
        sys.exit(1)

if __name__ == "__main__":
    main()