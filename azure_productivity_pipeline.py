#!/usr/bin/env python3
"""
Azure-Based Tweede Kamer Productivity Pipeline
===============================================

An enterprise-scale version of the productivity analyzer using Azure services.
This builds on the simple local approach but adds:
- Azure Data Lake Storage for data persistence
- Azure Data Factory for orchestration  
- Azure Synapse for analytics
- Power BI for dashboards
- Automated scheduling and monitoring

The data model is kept simple - just member info and document counts,
not the full document content.
"""

import os
import json
import pandas as pd
from datetime import datetime, timedelta
from azure.storage.blob import BlobServiceClient
from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobClient
from simple_productivity_analyzer import TweedeKamerProductivityAnalyzer
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AzureTweedeKamerPipeline:
    """Azure-based productivity pipeline."""
    
    def __init__(self):
        self.storage_account = os.getenv('AZURE_STORAGE_ACCOUNT_NAME')
        self.container_name = 'tweede-kamer-data'
        self.credential = DefaultAzureCredential()
        
        # Initialize blob service client
        if self.storage_account:
            account_url = f"https://{self.storage_account}.blob.core.windows.net"
            self.blob_service_client = BlobServiceClient(
                account_url=account_url, 
                credential=self.credential
            )
        
        # Initialize the local analyzer
        self.analyzer = TweedeKamerProductivityAnalyzer(rate_limit_delay=0.5)
    
    def create_storage_structure(self):
        """Create the required blob containers and folder structure."""
        logger.info("Creating Azure storage structure...")
        
        try:
            # Create container if it doesn't exist
            self.blob_service_client.create_container(
                name=self.container_name,
                public_access=None
            )
            logger.info(f"Container '{self.container_name}' created/verified")
        except Exception as e:
            logger.info(f"Container already exists or error: {e}")
        
        # Create folder structure by uploading placeholder files
        folders = [
            'raw-data/members/',
            'raw-data/productivity/',
            'processed-data/daily/',
            'processed-data/monthly/',
            'reports/excel/',
            'reports/charts/',
            'metadata/'
        ]
        
        for folder in folders:
            try:
                blob_name = f"{folder}.gitkeep"
                blob_client = self.blob_service_client.get_blob_client(
                    container=self.container_name,
                    blob=blob_name
                )
                blob_client.upload_blob("", overwrite=True)
                logger.info(f"Created folder: {folder}")
            except Exception as e:
                logger.warning(f"Error creating folder {folder}: {e}")
    
    def upload_data_to_azure(self, data: pd.DataFrame, blob_path: str, format: str = 'parquet'):
        """Upload DataFrame to Azure Blob Storage."""
        logger.info(f"Uploading data to {blob_path}")
        
        try:
            # Convert DataFrame to desired format
            if format == 'parquet':
                data_bytes = data.to_parquet(index=False)
                content_type = 'application/octet-stream'
            elif format == 'csv':
                data_bytes = data.to_csv(index=False).encode('utf-8')
                content_type = 'text/csv'
            elif format == 'json':
                data_bytes = data.to_json(orient='records', indent=2).encode('utf-8')
                content_type = 'application/json'
            else:
                raise ValueError(f"Unsupported format: {format}")
            
            # Upload to blob storage
            blob_client = self.blob_service_client.get_blob_client(
                container=self.container_name,
                blob=blob_path
            )
            
            blob_client.upload_blob(
                data_bytes,
                overwrite=True,
                content_settings={'content_type': content_type}
            )
            
            logger.info(f"Successfully uploaded {len(data)} records to {blob_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to upload data to {blob_path}: {e}")
            return False
    
    def download_data_from_azure(self, blob_path: str, format: str = 'parquet') -> pd.DataFrame:
        """Download DataFrame from Azure Blob Storage."""
        logger.info(f"Downloading data from {blob_path}")
        
        try:
            blob_client = self.blob_service_client.get_blob_client(
                container=self.container_name,
                blob=blob_path
            )
            
            data_bytes = blob_client.download_blob().readall()
            
            if format == 'parquet':
                import io
                df = pd.read_parquet(io.BytesIO(data_bytes))
            elif format == 'csv':
                import io
                df = pd.read_csv(io.StringIO(data_bytes.decode('utf-8')))
            elif format == 'json':
                df = pd.read_json(data_bytes.decode('utf-8'), orient='records')
            else:
                raise ValueError(f"Unsupported format: {format}")
            
            logger.info(f"Successfully downloaded {len(df)} records from {blob_path}")
            return df
            
        except Exception as e:
            logger.error(f"Failed to download data from {blob_path}: {e}")
            return pd.DataFrame()
    
    def run_daily_pipeline(self):
        """Run the daily productivity data extraction and storage."""
        logger.info("🚀 Starting daily Azure productivity pipeline")
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        date_str = datetime.now().strftime("%Y-%m-%d")
        
        try:
            # 1. Extract current member data
            logger.info("📋 Extracting parliament member data...")
            members = self.analyzer.get_active_parliament_members()
            members_df = pd.DataFrame(members)
            
            # Add extraction metadata
            members_df['extraction_date'] = date_str
            members_df['extraction_timestamp'] = timestamp
            
            # Upload member data
            member_blob_path = f"raw-data/members/members_{date_str}.parquet"
            self.upload_data_to_azure(members_df, member_blob_path, 'parquet')
            
            # 2. Extract productivity data
            logger.info("📊 Extracting productivity data...")
            productivity_data = []
            
            for i, member in enumerate(members, 1):
                logger.info(f"⏳ Processing {member['naam']} ({i}/{len(members)})")
                
                productivity = self.analyzer.get_member_document_count(member['id'], 12)
                
                record = {
                    'member_id': member['id'],
                    'naam': member['naam'],
                    'fractie': member['fractie'],
                    'total_documents': productivity['total_documents'],
                    'extraction_date': date_str,
                    'extraction_timestamp': timestamp
                }
                
                # Add document type counts
                for doc_type, count in productivity['document_types'].items():
                    record[f'docs_{doc_type.lower().replace(" ", "_").replace("-", "_")}'] = count
                
                productivity_data.append(record)
            
            productivity_df = pd.DataFrame(productivity_data)
            
            # Upload productivity data
            productivity_blob_path = f"raw-data/productivity/productivity_{date_str}.parquet"
            self.upload_data_to_azure(productivity_df, productivity_blob_path, 'parquet')
            
            # 3. Create processed analytics
            analytics_df = self.create_analytics_data(productivity_df)
            analytics_blob_path = f"processed-data/daily/analytics_{date_str}.parquet"
            self.upload_data_to_azure(analytics_df, analytics_blob_path, 'parquet')
            
            # 4. Generate and upload reports
            self.generate_azure_reports(productivity_df, date_str)
            
            # 5. Update metadata
            self.update_pipeline_metadata(date_str, len(members), len(productivity_data))
            
            logger.info("✅ Daily pipeline completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Daily pipeline failed: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def create_analytics_data(self, productivity_df: pd.DataFrame) -> pd.DataFrame:
        """Create analytics-ready data with aggregations and insights."""
        logger.info("🔬 Creating analytics data...")
        
        analytics_data = []
        
        # Individual member analytics
        for _, member in productivity_df.iterrows():
            analytics_data.append({
                'metric_type': 'individual_productivity',
                'member_id': member['member_id'],
                'member_name': member['naam'],
                'fractie': member['fractie'],
                'metric_name': 'total_documents',
                'metric_value': member['total_documents'],
                'extraction_date': member['extraction_date']
            })
        
        # Party-level analytics
        party_stats = productivity_df.groupby('fractie').agg({
            'total_documents': ['sum', 'mean', 'count', 'std']
        }).round(2)
        
        party_stats.columns = ['total_docs', 'avg_docs', 'member_count', 'std_docs']
        
        for party, stats in party_stats.iterrows():
            for metric_name, value in stats.items():
                analytics_data.append({
                    'metric_type': 'party_analytics',
                    'member_id': None,
                    'member_name': None,
                    'fractie': party,
                    'metric_name': metric_name,
                    'metric_value': value,
                    'extraction_date': productivity_df['extraction_date'].iloc[0]
                })
        
        # Overall parliament analytics
        overall_stats = {
            'total_members': len(productivity_df),
            'total_documents': productivity_df['total_documents'].sum(),
            'avg_productivity': productivity_df['total_documents'].mean(),
            'median_productivity': productivity_df['total_documents'].median(),
            'max_productivity': productivity_df['total_documents'].max(),
            'min_productivity': productivity_df['total_documents'].min()
        }
        
        for metric_name, value in overall_stats.items():
            analytics_data.append({
                'metric_type': 'parliament_overview',
                'member_id': None,
                'member_name': None,
                'fractie': None,
                'metric_name': metric_name,
                'metric_value': value,
                'extraction_date': productivity_df['extraction_date'].iloc[0]
            })
        
        return pd.DataFrame(analytics_data)
    
    def generate_azure_reports(self, productivity_df: pd.DataFrame, date_str: str):
        """Generate and upload reports to Azure."""
        logger.info("📄 Generating Azure reports...")
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 1. Excel report
        excel_blob_path = f"reports/excel/productivity_report_{date_str}.xlsx"
        
        # Create Excel in memory
        import io
        buffer = io.BytesIO()
        
        with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
            # Individual productivity
            productivity_sorted = productivity_df.sort_values('total_documents', ascending=False)
            productivity_sorted.to_excel(writer, sheet_name='Individual_Productivity', index=False)
            
            # Party statistics
            party_stats = productivity_df.groupby('fractie').agg({
                'total_documents': ['sum', 'mean', 'count'],
            }).round(2)
            party_stats.columns = ['Total_Docs', 'Avg_Per_Member', 'Members']
            party_stats.to_excel(writer, sheet_name='Party_Statistics')
            
            # Top performers
            top_20 = productivity_sorted.head(20)[['naam', 'fractie', 'total_documents']]
            top_20.to_excel(writer, sheet_name='Top_20_Performers', index=False)
        
        # Upload Excel report
        buffer.seek(0)
        blob_client = self.blob_service_client.get_blob_client(
            container=self.container_name,
            blob=excel_blob_path
        )
        blob_client.upload_blob(
            buffer.getvalue(),
            overwrite=True,
            content_settings={'content_type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'}
        )
        logger.info(f"📊 Excel report uploaded to {excel_blob_path}")
        
        # 2. JSON summary for APIs
        summary = {
            'extraction_date': date_str,
            'total_members': len(productivity_df),
            'total_documents': int(productivity_df['total_documents'].sum()),
            'avg_productivity': round(productivity_df['total_documents'].mean(), 2),
            'top_performer': {
                'name': productivity_sorted.iloc[0]['naam'],
                'fractie': productivity_sorted.iloc[0]['fractie'],
                'documents': int(productivity_sorted.iloc[0]['total_documents'])
            },
            'party_rankings': productivity_df.groupby('fractie')['total_documents'].sum().sort_values(ascending=False).to_dict()
        }
        
        summary_blob_path = f"reports/json/daily_summary_{date_str}.json"
        summary_json = json.dumps(summary, indent=2, ensure_ascii=False).encode('utf-8')
        
        blob_client = self.blob_service_client.get_blob_client(
            container=self.container_name,
            blob=summary_blob_path
        )
        blob_client.upload_blob(
            summary_json,
            overwrite=True,
            content_settings={'content_type': 'application/json'}
        )
        logger.info(f"📋 JSON summary uploaded to {summary_blob_path}")
    
    def update_pipeline_metadata(self, date_str: str, member_count: int, productivity_count: int):
        """Update pipeline execution metadata."""
        logger.info("📝 Updating pipeline metadata...")
        
        metadata = {
            'last_execution': date_str,
            'last_execution_timestamp': datetime.now().isoformat(),
            'members_processed': member_count,
            'productivity_records': productivity_count,
            'status': 'success',
            'pipeline_version': '1.0.0'
        }
        
        metadata_blob_path = "metadata/pipeline_status.json"
        metadata_json = json.dumps(metadata, indent=2).encode('utf-8')
        
        blob_client = self.blob_service_client.get_blob_client(
            container=self.container_name,
            blob=metadata_blob_path
        )
        blob_client.upload_blob(
            metadata_json,
            overwrite=True,
            content_settings={'content_type': 'application/json'}
        )
        logger.info("✅ Pipeline metadata updated")
    
    def get_historical_data(self, days_back: int = 30) -> pd.DataFrame:
        """Get historical productivity data for trend analysis."""
        logger.info(f"📈 Retrieving {days_back} days of historical data...")
        
        historical_data = []
        
        for i in range(days_back):
            date = datetime.now() - timedelta(days=i)
            date_str = date.strftime("%Y-%m-%d")
            blob_path = f"raw-data/productivity/productivity_{date_str}.parquet"
            
            try:
                daily_data = self.download_data_from_azure(blob_path, 'parquet')
                if not daily_data.empty:
                    historical_data.append(daily_data)
            except Exception:
                # Skip missing days
                continue
        
        if historical_data:
            combined_data = pd.concat(historical_data, ignore_index=True)
            logger.info(f"📊 Retrieved {len(combined_data)} historical records")
            return combined_data
        else:
            logger.warning("No historical data found")
            return pd.DataFrame()
    
    def create_trend_analysis(self, historical_df: pd.DataFrame) -> pd.DataFrame:
        """Create trend analysis from historical data."""
        if historical_df.empty:
            return pd.DataFrame()
        
        logger.info("📈 Creating trend analysis...")
        
        # Productivity trends by member over time
        member_trends = historical_df.groupby(['member_id', 'extraction_date']).agg({
            'total_documents': 'first',
            'naam': 'first',
            'fractie': 'first'
        }).reset_index()
        
        # Calculate productivity changes
        member_trends = member_trends.sort_values(['member_id', 'extraction_date'])
        member_trends['productivity_change'] = member_trends.groupby('member_id')['total_documents'].diff()
        
        return member_trends


def main():
    """Main function to run the Azure pipeline."""
    print("🏛️  Azure Tweede Kamer Productivity Pipeline")
    print("============================================")
    
    # Initialize pipeline
    pipeline = AzureTweedeKamerPipeline()
    
    try:
        # Create storage structure
        pipeline.create_storage_structure()
        
        # Run daily pipeline
        success = pipeline.run_daily_pipeline()
        
        if success:
            print("\n✅ Azure pipeline completed successfully!")
            print("\nData available in Azure:")
            print("- Raw member data (Parquet)")
            print("- Productivity analytics (Parquet)")
            print("- Excel reports")
            print("- JSON summaries for APIs")
            print("- Pipeline metadata")
        else:
            print("\n❌ Pipeline failed - check logs for details")
            
    except Exception as e:
        print(f"\n❌ Pipeline error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
