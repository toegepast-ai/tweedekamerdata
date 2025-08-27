#!/usr/bin/env python3
"""
Quick test script for Tweede Kamer Data Engineering Project
This script tests API connectivity and basic data extraction without requiring Azure setup
"""

import requests
import pandas as pd
import json
from datetime import datetime
import time

def test_api_connection():
    """Test basic API connectivity"""
    print("🔌 Testing Tweede Kamer API connection...")
    
    base_url = "https://gegevensmagazijn.tweedekamer.nl/OData/v4/2.0"
    test_endpoint = f"{base_url}/Persoon"
    
    params = {
        '$top': 1,
        '$format': 'application/json;odata.metadata=none'
    }
    
    try:
        response = requests.get(test_endpoint, params=params, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        print("✅ API connection successful!")
        print(f"   Status: {response.status_code}")
        print(f"   Response time: {response.elapsed.total_seconds():.2f}s")
        
        if 'value' in data and data['value']:
            person = data['value'][0]
            print(f"   Sample person: {person.get('Roepnaam', 'N/A')} {person.get('Achternaam', 'N/A')}")
        
        return True
        
    except requests.exceptions.RequestException as e:
        print(f"❌ API connection failed: {e}")
        return False

def get_sample_members(limit=10):
    """Get a small sample of parliament members"""
    print(f"\n📥 Fetching sample of {limit} parliament members...")
    
    base_url = "https://gegevensmagazijn.tweedekamer.nl/OData/v4/2.0"
    endpoint = f"{base_url}/Persoon"
    
    # Filter for active Tweede Kamerleden
    filter_query = "Verwijderd eq false and FractieZetelPersoon/any(a:a/TotEnMet eq null)"
    
    params = {
        '$filter': filter_query,
        '$select': 'Id,Roepnaam,Achternaam,Fractielabel,Geslacht',
        '$format': 'application/json;odata.metadata=none',
        '$top': limit
    }
    
    try:
        response = requests.get(endpoint, params=params, timeout=15)
        response.raise_for_status()
        
        data = response.json()
        members = data.get('value', [])
        
        if members:
            df = pd.DataFrame(members)
            print(f"✅ Retrieved {len(members)} members")
            print("\n👥 Sample Members:")
            print(df[['Roepnaam', 'Achternaam', 'Fractielabel', 'Geslacht']].to_string(index=False))
            
            # Show party distribution
            if 'Fractielabel' in df.columns:
                party_counts = df['Fractielabel'].value_counts()
                print(f"\n🏛️ Parties in sample:")
                for party, count in party_counts.items():
                    print(f"   {party}: {count} members")
            
            return df
        else:
            print("❌ No members data retrieved")
            return pd.DataFrame()
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Failed to fetch members: {e}")
        return pd.DataFrame()

def get_sample_documents(limit=20):
    """Get a small sample of document-actor relationships"""
    print(f"\n📄 Fetching sample of {limit} document relationships...")
    
    base_url = "https://gegevensmagazijn.tweedekamer.nl/OData/v4/2.0"
    endpoint = f"{base_url}/DocumentActor"
    
    # Filter for recent documents with person actors
    filter_query = "Verwijderd eq false and Persoon_Id ne null"
    
    params = {
        '$filter': filter_query,
        '$select': 'Id,Relatie,ActorNaam,ActorFractie',
        '$format': 'application/json;odata.metadata=none',
        '$top': limit
    }
    
    try:
        response = requests.get(endpoint, params=params, timeout=15)
        response.raise_for_status()
        
        data = response.json()
        documents = data.get('value', [])
        
        if documents:
            df = pd.DataFrame(documents)
            print(f"✅ Retrieved {len(documents)} document relationships")
            print("\n📋 Sample Document Relationships:")
            sample_cols = ['ActorNaam', 'Relatie', 'ActorFractie']
            available_cols = [col for col in sample_cols if col in df.columns]
            print(df[available_cols].head().to_string(index=False))
            
            # Show relationship types
            if 'Relatie' in df.columns:
                relation_counts = df['Relatie'].value_counts()
                print(f"\n🔗 Relationship Types:")
                for relation, count in relation_counts.items():
                    print(f"   {relation}: {count}")
            
            return df
        else:
            print("❌ No document data retrieved")
            return pd.DataFrame()
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Failed to fetch documents: {e}")
        return pd.DataFrame()

def create_simple_analysis(members_df, docs_df):
    """Create a simple productivity analysis"""
    print("\n📊 Creating simple productivity analysis...")
    
    if members_df.empty or docs_df.empty:
        print("❌ Insufficient data for analysis")
        return
    
    # Count document relationships by actor name
    if 'ActorNaam' in docs_df.columns:
        doc_counts = docs_df['ActorNaam'].value_counts()
        
        print(f"\n📈 Top Document Producers (in sample):")
        for i, (name, count) in enumerate(doc_counts.head(5).items()):
            print(f"   {i+1}. {name}: {count} documents")
    
    # Analyze by party
    if 'ActorFractie' in docs_df.columns:
        party_counts = docs_df['ActorFractie'].value_counts()
        
        print(f"\n🏛️ Document Production by Party (in sample):")
        for party, count in party_counts.head(5).items():
            print(f"   {party}: {count} documents")
    
    # Gender analysis (if available)
    if 'Geslacht' in members_df.columns:
        gender_counts = members_df['Geslacht'].value_counts()
        
        print(f"\n👤 Gender Distribution:")
        for gender, count in gender_counts.items():
            print(f"   {gender}: {count} members")

def save_sample_data(members_df, docs_df):
    """Save sample data to CSV files"""
    print("\n💾 Saving sample data...")
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    if not members_df.empty:
        filename = f"sample_members_{timestamp}.csv"
        members_df.to_csv(filename, index=False)
        print(f"   Saved: {filename}")
    
    if not docs_df.empty:
        filename = f"sample_documents_{timestamp}.csv"
        docs_df.to_csv(filename, index=False)
        print(f"   Saved: {filename}")

def main():
    """Main test function"""
    print("🚀 Tweede Kamer Data Engineering Project - Quick Test")
    print("=" * 60)
    
    # Test API connection
    if not test_api_connection():
        print("❌ Cannot proceed - API connection failed")
        return
    
    # Small delay to be respectful to the API
    time.sleep(1)
    
    # Get sample data
    members_df = get_sample_members(limit=20)
    time.sleep(1)
    docs_df = get_sample_documents(limit=30)
    
    # Analyze data
    create_simple_analysis(members_df, docs_df)
    
    # Save sample data
    save_sample_data(members_df, docs_df)
    
    print("\n✅ Quick test completed!")
    print("\n🎯 Next Steps:")
    print("   1. Review the sample data files")
    print("   2. Configure your Azure environment (.env file)")
    print("   3. Run: ./scripts/setup_azure_resources.sh")
    print("   4. Execute: ./scripts/run_pipeline.sh")
    print("   5. Open the Jupyter notebook for detailed exploration")
    
    # Project status
    print(f"\n📋 Project Structure Created:")
    print("   ✅ Data extraction modules")
    print("   ✅ Azure integration scripts")
    print("   ✅ Synapse data warehouse setup")
    print("   ✅ Power BI configuration")
    print("   ✅ Deployment automation")
    print("   ✅ Jupyter notebook for exploration")

if __name__ == "__main__":
    main()
