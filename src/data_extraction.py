"""
Data extraction module for Tweede Kamer OData API
"""
import requests
import pandas as pd
import time
import logging
from typing import List, Dict, Optional
from datetime import datetime
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class TweedeKamerAPI:
    """Client for accessing Tweede Kamer OData API"""
    
    def __init__(self):
        self.base_url = os.getenv('TWEEDE_KAMER_API_BASE_URL', 
                                 'https://gegevensmagazijn.tweedekamer.nl/OData/v4/2.0')
        self.batch_size = int(os.getenv('API_BATCH_SIZE', '250'))
        self.rate_limit_delay = float(os.getenv('API_RATE_LIMIT_DELAY', '1'))
        
        # Setup logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
    
    def _make_request(self, endpoint: str, params: Dict = None) -> Dict:
        """Make HTTP request to the API with error handling"""
        url = f"{self.base_url}/{endpoint}"
        
        try:
            response = requests.get(url, params=params)
            response.raise_for_status()
            
            # Rate limiting
            time.sleep(self.rate_limit_delay)
            
            return response.json()
        
        except requests.exceptions.RequestException as e:
            self.logger.error(f"API request failed: {e}")
            raise
    
    def get_active_parliament_members(self) -> pd.DataFrame:
        """Get all active parliament members (Tweede Kamerleden)"""
        
        endpoint = "Persoon"
        filter_query = ("Verwijderd eq false and FractieZetelPersoon/any(a:a/TotEnMet eq null)")
        
        params = {
            '$filter': filter_query,
            '$select': 'Id,Nummer,Initialen,Tussenvoegsel,Achternaam,Voornamen,Roepnaam,Geslacht,Functie,Fractielabel',
            '$format': 'application/json;odata.metadata=none'
        }
        
        all_members = []
        skip = 0
        
        while True:
            params['$skip'] = skip
            params['$top'] = self.batch_size
            
            self.logger.info(f"Fetching parliament members, skip: {skip}")
            response = self._make_request(endpoint, params)
            
            members = response.get('value', [])
            if not members:
                break
                
            all_members.extend(members)
            skip += self.batch_size
            
            # Check if we have more data
            if len(members) < self.batch_size:
                break
        
        self.logger.info(f"Retrieved {len(all_members)} active parliament members")
        return pd.DataFrame(all_members)
    
    def get_documents_by_member(self, member_id: str = None, limit_days: int = 365) -> pd.DataFrame:
        """Get documents authored by parliament members"""
        
        endpoint = "DocumentActor"
        
        # Base filter for non-deleted documents with person actors
        base_filter = "Verwijderd eq false and Persoon_Id ne null"
        
        # Add date filter for recent documents
        if limit_days:
            date_filter = f" and Document/Datum ge {datetime.now().strftime('%Y-%m-%d')}T00:00:00Z"
            # Note: This is simplified. You might want to calculate the actual date
        
        # Add specific member filter if provided
        if member_id:
            member_filter = f" and Persoon_Id eq guid'{member_id}'"
            base_filter += member_filter
        
        params = {
            '$filter': base_filter,
            '$expand': 'Document($select=Id,Soort,Titel,Datum,Vergaderjaar),Persoon($select=Id,Roepnaam,Achternaam,Fractielabel)',
            '$select': 'Id,Relatie,ActorNaam,ActorFractie,Document_Id,Persoon_Id',
            '$format': 'application/json;odata.metadata=none'
        }
        
        all_documents = []
        skip = 0
        
        while True:
            params['$skip'] = skip
            params['$top'] = self.batch_size
            
            self.logger.info(f"Fetching documents, skip: {skip}")
            response = self._make_request(endpoint, params)
            
            documents = response.get('value', [])
            if not documents:
                break
                
            all_documents.extend(documents)
            skip += self.batch_size
            
            if len(documents) < self.batch_size:
                break
        
        self.logger.info(f"Retrieved {len(all_documents)} document-actor relationships")
        return pd.DataFrame(all_documents)
    
    def get_document_statistics(self) -> pd.DataFrame:
        """Get document statistics by type"""
        
        endpoint = "Document"
        
        params = {
            '$filter': 'Verwijderd eq false',
            '$select': 'Id,Soort,Datum,Vergaderjaar',
            '$format': 'application/json;odata.metadata=none'
        }
        
        all_documents = []
        skip = 0
        
        while True:
            params['$skip'] = skip
            params['$top'] = self.batch_size
            
            self.logger.info(f"Fetching document statistics, skip: {skip}")
            response = self._make_request(endpoint, params)
            
            documents = response.get('value', [])
            if not documents:
                break
                
            all_documents.extend(documents)
            skip += self.batch_size
            
            if len(documents) < self.batch_size:
                break
        
        self.logger.info(f"Retrieved {len(all_documents)} documents for statistics")
        return pd.DataFrame(all_documents)

    def create_productivity_report(self) -> pd.DataFrame:
        """Create a comprehensive productivity report"""
        
        # Get active members
        members_df = self.get_active_parliament_members()
        
        # Get document-actor relationships
        documents_df = self.get_documents_by_member()
        
        # Process and aggregate data
        productivity_data = []
        
        for _, member in members_df.iterrows():
            member_id = member['Id']
            member_docs = documents_df[documents_df['Persoon_Id'] == member_id]
            
            # Count documents by role
            afzender_count = len(member_docs[member_docs['Relatie'] == 'Afzender'])
            ondertekenaar_count = len(member_docs[member_docs['Relatie'] == 'Eerste ondertekenaar'])
            mede_ondertekenaar_count = len(member_docs[member_docs['Relatie'] == 'Mede ondertekenaar'])
            total_docs = len(member_docs)
            
            productivity_data.append({
                'PersoonId': member_id,
                'Naam': f"{member.get('Voornamen', '')} {member.get('Tussenvoegsel', '')} {member.get('Achternaam', '')}".strip(),
                'Roepnaam': member.get('Roepnaam', ''),
                'Fractie': member.get('Fractielabel', ''),
                'Geslacht': member.get('Geslacht', ''),
                'TotaalDocumenten': total_docs,
                'AlsAfzender': afzender_count,
                'AlsEersteOndertekenaar': ondertekenaar_count,
                'AlsMedeOndertekenaar': mede_ondertekenaar_count,
                'LaatsteBijgewerkt': datetime.now().isoformat()
            })
        
        return pd.DataFrame(productivity_data)


if __name__ == "__main__":
    # Example usage
    api = TweedeKamerAPI()
    
    # Get productivity report
    productivity_df = api.create_productivity_report()
    print(f"Generated productivity report for {len(productivity_df)} members")
    print(productivity_df.head())
    
    # Save to CSV for testing
    productivity_df.to_csv('tweede_kamer_productivity.csv', index=False)
    print("Report saved to tweede_kamer_productivity.csv")
