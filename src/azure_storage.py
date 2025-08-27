"""
Azure Data Lake Storage utilities for Tweede Kamer data
"""
import os
import json
import pandas as pd
from datetime import datetime
from azure.storage.filedatalake import DataLakeServiceClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv
import logging

load_dotenv()

class AzureDataLakeClient:
    """Client for Azure Data Lake Storage operations"""
    
    def __init__(self):
        self.account_name = os.getenv('AZURE_STORAGE_ACCOUNT_NAME')
        self.container_name = os.getenv('AZURE_CONTAINER_NAME', 'raw-data')
        
        # Initialize credentials
        credential = DefaultAzureCredential()
        
        # Create Data Lake service client
        self.service_client = DataLakeServiceClient(
            account_url=f"https://{self.account_name}.dfs.core.windows.net",
            credential=credential
        )
        
        self.file_system_client = self.service_client.get_file_system_client(
            file_system=self.container_name
        )
        
        # Setup logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
    
    def upload_dataframe(self, df: pd.DataFrame, folder_path: str, filename: str, 
                        file_format: str = 'parquet') -> str:
        """Upload pandas DataFrame to Data Lake Storage"""
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        full_filename = f"{filename}_{timestamp}.{file_format}"
        full_path = f"{folder_path}/{full_filename}"
        
        try:
            # Convert DataFrame to bytes
            if file_format.lower() == 'parquet':
                data_bytes = df.to_parquet(index=False)
            elif file_format.lower() == 'csv':
                data_bytes = df.to_csv(index=False).encode('utf-8')
            elif file_format.lower() == 'json':
                data_bytes = df.to_json(orient='records', indent=2).encode('utf-8')
            else:
                raise ValueError(f"Unsupported file format: {file_format}")
            
            # Upload to Data Lake
            file_client = self.file_system_client.get_file_client(full_path)
            file_client.upload_data(data_bytes, overwrite=True)
            
            self.logger.info(f"Successfully uploaded {full_path}")
            return full_path
            
        except Exception as e:
            self.logger.error(f"Failed to upload {full_path}: {e}")
            raise
    
    def upload_json(self, data: dict, folder_path: str, filename: str) -> str:
        """Upload JSON data to Data Lake Storage"""
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        full_filename = f"{filename}_{timestamp}.json"
        full_path = f"{folder_path}/{full_filename}"
        
        try:
            json_bytes = json.dumps(data, indent=2, ensure_ascii=False).encode('utf-8')
            
            file_client = self.file_system_client.get_file_client(full_path)
            file_client.upload_data(json_bytes, overwrite=True)
            
            self.logger.info(f"Successfully uploaded {full_path}")
            return full_path
            
        except Exception as e:
            self.logger.error(f"Failed to upload {full_path}: {e}")
            raise
    
    def list_files(self, folder_path: str = "") -> list:
        """List files in a specific folder"""
        
        try:
            paths = self.file_system_client.get_paths(path=folder_path)
            files = [path.name for path in paths if not path.is_directory]
            return files
            
        except Exception as e:
            self.logger.error(f"Failed to list files in {folder_path}: {e}")
            raise
    
    def download_file(self, file_path: str) -> bytes:
        """Download file from Data Lake Storage"""
        
        try:
            file_client = self.file_system_client.get_file_client(file_path)
            download = file_client.download_file()
            return download.readall()
            
        except Exception as e:
            self.logger.error(f"Failed to download {file_path}: {e}")
            raise
    
    def create_folder_structure(self):
        """Create the recommended folder structure for the project"""
        
        folders = [
            'raw/persoon',
            'raw/document',
            'raw/documentactor',
            'processed/productivity',
            'processed/aggregated',
            'curated/dashboard-ready'
        ]
        
        for folder in folders:
            try:
                # Create directory by uploading a placeholder file
                placeholder_path = f"{folder}/.gitkeep"
                file_client = self.file_system_client.get_file_client(placeholder_path)
                file_client.upload_data(b"", overwrite=True)
                self.logger.info(f"Created folder: {folder}")
                
            except Exception as e:
                self.logger.warning(f"Could not create folder {folder}: {e}")


class DataPipelineOrchestrator:
    """Orchestrates the complete data pipeline"""
    
    def __init__(self):
        self.datalake_client = AzureDataLakeClient()
        
        # Setup logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
    
    def run_full_pipeline(self):
        """Execute the complete data pipeline"""
        
        from .data_extraction import TweedeKamerAPI
        
        try:
            # Initialize API client
            api_client = TweedeKamerAPI()
            
            # Step 1: Extract active parliament members
            self.logger.info("Extracting active parliament members...")
            members_df = api_client.get_active_parliament_members()
            
            # Upload raw data
            self.datalake_client.upload_dataframe(
                members_df, 
                'raw/persoon', 
                'active_parliament_members'
            )
            
            # Step 2: Extract document-actor relationships
            self.logger.info("Extracting document-actor relationships...")
            documents_df = api_client.get_documents_by_member()
            
            # Upload raw data
            self.datalake_client.upload_dataframe(
                documents_df, 
                'raw/documentactor', 
                'document_actor_relationships'
            )
            
            # Step 3: Create productivity report
            self.logger.info("Creating productivity report...")
            productivity_df = api_client.create_productivity_report()
            
            # Upload processed data
            self.datalake_client.upload_dataframe(
                productivity_df, 
                'processed/productivity', 
                'member_productivity_report'
            )
            
            # Step 4: Create summary statistics
            summary_stats = {
                'total_active_members': len(members_df),
                'total_document_relationships': len(documents_df),
                'most_productive_member': productivity_df.loc[
                    productivity_df['TotaalDocumenten'].idxmax()
                ].to_dict() if not productivity_df.empty else None,
                'average_documents_per_member': productivity_df['TotaalDocumenten'].mean(),
                'pipeline_execution_date': datetime.now().isoformat()
            }
            
            # Upload summary
            self.datalake_client.upload_json(
                summary_stats, 
                'processed/aggregated', 
                'pipeline_summary'
            )
            
            self.logger.info("Data pipeline completed successfully!")
            return True
            
        except Exception as e:
            self.logger.error(f"Data pipeline failed: {e}")
            return False


if __name__ == "__main__":
    # Test the Data Lake client
    client = AzureDataLakeClient()
    client.create_folder_structure()
    
    # Run the full pipeline
    orchestrator = DataPipelineOrchestrator()
    success = orchestrator.run_full_pipeline()
    
    if success:
        print("Data pipeline completed successfully!")
    else:
        print("Data pipeline failed. Check logs for details.")
