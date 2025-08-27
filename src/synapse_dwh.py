"""
Azure Synapse Analytics utilities for Tweede Kamer data warehouse
"""
import os
import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv
import logging

load_dotenv()

class SynapseDataWarehouse:
    """Client for Azure Synapse Analytics operations"""
    
    def __init__(self):
        self.server = f"{os.getenv('AZURE_SYNAPSE_WORKSPACE_NAME')}.sql.azuresynapse.net"
        self.database = os.getenv('AZURE_SYNAPSE_SQL_POOL_NAME', 'dwh_tweedekamer')
        self.username = os.getenv('AZURE_SYNAPSE_USERNAME')
        self.password = os.getenv('AZURE_SYNAPSE_PASSWORD')
        
        # Create connection string for SQL Server
        connection_string = (
            f"mssql+pyodbc://{self.username}:{self.password}@"
            f"{self.server}/{self.database}?driver=ODBC+Driver+18+for+SQL+Server"
        )
        
        self.engine = create_engine(connection_string)
        
        # Setup logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
    
    def create_schema(self):
        """Create the data warehouse schema"""
        
        schema_sql = """
        -- Create schemas
        IF NOT EXISTS (SELECT * FROM sys.schemas WHERE name = 'staging')
            EXEC('CREATE SCHEMA staging')
        
        IF NOT EXISTS (SELECT * FROM sys.schemas WHERE name = 'dwh')
            EXEC('CREATE SCHEMA dwh')
        
        -- Drop existing tables if they exist
        DROP TABLE IF EXISTS staging.document_actor_relationships;
        DROP TABLE IF EXISTS staging.active_parliament_members;
        DROP TABLE IF EXISTS dwh.dim_persoon;
        DROP TABLE IF EXISTS dwh.dim_document;
        DROP TABLE IF EXISTS dwh.fact_document_productivity;
        
        -- Staging tables
        CREATE TABLE staging.active_parliament_members (
            Id UNIQUEIDENTIFIER,
            Nummer INT,
            Initialen NVARCHAR(50),
            Tussenvoegsel NVARCHAR(50),
            Achternaam NVARCHAR(100),
            Voornamen NVARCHAR(200),
            Roepnaam NVARCHAR(100),
            Geslacht NVARCHAR(10),
            Functie NVARCHAR(50),
            Fractielabel NVARCHAR(100),
            LoadDate DATETIME2 DEFAULT GETDATE()
        );
        
        CREATE TABLE staging.document_actor_relationships (
            Id UNIQUEIDENTIFIER,
            Relatie NVARCHAR(100),
            ActorNaam NVARCHAR(200),
            ActorFractie NVARCHAR(100),
            Document_Id UNIQUEIDENTIFIER,
            Persoon_Id UNIQUEIDENTIFIER,
            DocumentSoort NVARCHAR(200),
            DocumentTitel NVARCHAR(500),
            DocumentDatum DATE,
            Vergaderjaar INT,
            LoadDate DATETIME2 DEFAULT GETDATE()
        );
        
        -- Dimension tables
        CREATE TABLE dwh.dim_persoon (
            PersoonKey INT IDENTITY(1,1) PRIMARY KEY,
            PersoonId UNIQUEIDENTIFIER NOT NULL,
            Nummer INT,
            VolledigeNaam NVARCHAR(300),
            Roepnaam NVARCHAR(100),
            Geslacht NVARCHAR(10),
            Functie NVARCHAR(50),
            Fractielabel NVARCHAR(100),
            IsActive BIT DEFAULT 1,
            ValidFrom DATETIME2 DEFAULT GETDATE(),
            ValidTo DATETIME2 DEFAULT '9999-12-31'
        );
        
        CREATE TABLE dwh.dim_document (
            DocumentKey INT IDENTITY(1,1) PRIMARY KEY,
            DocumentId UNIQUEIDENTIFIER NOT NULL,
            Soort NVARCHAR(200),
            Titel NVARCHAR(500),
            Datum DATE,
            Vergaderjaar INT,
            IsActive BIT DEFAULT 1,
            ValidFrom DATETIME2 DEFAULT GETDATE(),
            ValidTo DATETIME2 DEFAULT '9999-12-31'
        );
        
        -- Fact table
        CREATE TABLE dwh.fact_document_productivity (
            ProductivityKey INT IDENTITY(1,1) PRIMARY KEY,
            PersoonKey INT FOREIGN KEY REFERENCES dwh.dim_persoon(PersoonKey),
            DocumentKey INT FOREIGN KEY REFERENCES dwh.dim_document(DocumentKey),
            Relatie NVARCHAR(100),
            DocumentDatum DATE,
            Vergaderjaar INT,
            Fractie NVARCHAR(100),
            LoadDate DATETIME2 DEFAULT GETDATE()
        );
        
        -- Create indexes for better performance
        CREATE NONCLUSTERED INDEX IX_dim_persoon_PersoonId ON dwh.dim_persoon(PersoonId);
        CREATE NONCLUSTERED INDEX IX_dim_document_DocumentId ON dwh.dim_document(DocumentId);
        CREATE NONCLUSTERED INDEX IX_fact_productivity_PersoonKey ON dwh.fact_document_productivity(PersoonKey);
        CREATE NONCLUSTERED INDEX IX_fact_productivity_DocumentKey ON dwh.fact_document_productivity(DocumentKey);
        CREATE NONCLUSTERED INDEX IX_fact_productivity_DocumentDatum ON dwh.fact_document_productivity(DocumentDatum);
        """
        
        try:
            with self.engine.connect() as connection:
                connection.execute(text(schema_sql))
                connection.commit()
            self.logger.info("Data warehouse schema created successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to create schema: {e}")
            raise
    
    def load_staging_data(self, members_df: pd.DataFrame, documents_df: pd.DataFrame):
        """Load data into staging tables"""
        
        try:
            # Load parliament members
            members_df.to_sql(
                'active_parliament_members', 
                self.engine, 
                schema='staging',
                if_exists='append',
                index=False
            )
            self.logger.info(f"Loaded {len(members_df)} parliament members to staging")
            
            # Prepare document-actor data
            doc_actor_staging = []
            for _, row in documents_df.iterrows():
                if 'Document' in row and row['Document']:
                    doc_info = row['Document']
                    doc_actor_staging.append({
                        'Id': row['Id'],
                        'Relatie': row.get('Relatie'),
                        'ActorNaam': row.get('ActorNaam'),
                        'ActorFractie': row.get('ActorFractie'),
                        'Document_Id': row.get('Document_Id'),
                        'Persoon_Id': row.get('Persoon_Id'),
                        'DocumentSoort': doc_info.get('Soort'),
                        'DocumentTitel': doc_info.get('Titel'),
                        'DocumentDatum': doc_info.get('Datum'),
                        'Vergaderjaar': doc_info.get('Vergaderjaar')
                    })
            
            if doc_actor_staging:
                doc_staging_df = pd.DataFrame(doc_actor_staging)
                doc_staging_df.to_sql(
                    'document_actor_relationships', 
                    self.engine, 
                    schema='staging',
                    if_exists='append',
                    index=False
                )
                self.logger.info(f"Loaded {len(doc_staging_df)} document relationships to staging")
            
        except Exception as e:
            self.logger.error(f"Failed to load staging data: {e}")
            raise
    
    def transform_to_dwh(self):
        """Transform staging data to data warehouse"""
        
        transform_sql = """
        -- Load dimension tables
        
        -- Load dim_persoon
        INSERT INTO dwh.dim_persoon (PersoonId, Nummer, VolledigeNaam, Roepnaam, Geslacht, Functie, Fractielabel)
        SELECT DISTINCT 
            Id,
            Nummer,
            TRIM(CONCAT(Voornamen, ' ', ISNULL(Tussenvoegsel + ' ', ''), Achternaam)) as VolledigeNaam,
            Roepnaam,
            Geslacht,
            Functie,
            Fractielabel
        FROM staging.active_parliament_members s
        WHERE NOT EXISTS (
            SELECT 1 FROM dwh.dim_persoon d 
            WHERE d.PersoonId = s.Id
        );
        
        -- Load dim_document
        INSERT INTO dwh.dim_document (DocumentId, Soort, Titel, Datum, Vergaderjaar)
        SELECT DISTINCT 
            Document_Id,
            DocumentSoort,
            DocumentTitel,
            TRY_CONVERT(DATE, DocumentDatum),
            Vergaderjaar
        FROM staging.document_actor_relationships s
        WHERE Document_Id IS NOT NULL
        AND NOT EXISTS (
            SELECT 1 FROM dwh.dim_document d 
            WHERE d.DocumentId = s.Document_Id
        );
        
        -- Load fact_document_productivity
        INSERT INTO dwh.fact_document_productivity (PersoonKey, DocumentKey, Relatie, DocumentDatum, Vergaderjaar, Fractie)
        SELECT 
            dp.PersoonKey,
            dd.DocumentKey,
            dar.Relatie,
            TRY_CONVERT(DATE, dar.DocumentDatum),
            dar.Vergaderjaar,
            dar.ActorFractie
        FROM staging.document_actor_relationships dar
        INNER JOIN dwh.dim_persoon dp ON dp.PersoonId = dar.Persoon_Id
        INNER JOIN dwh.dim_document dd ON dd.DocumentId = dar.Document_Id
        WHERE dar.Persoon_Id IS NOT NULL 
        AND dar.Document_Id IS NOT NULL;
        """
        
        try:
            with self.engine.connect() as connection:
                connection.execute(text(transform_sql))
                connection.commit()
            self.logger.info("Data transformed to data warehouse successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to transform data: {e}")
            raise
    
    def create_productivity_views(self):
        """Create views for Power BI dashboards"""
        
        views_sql = """
        -- Productivity summary view
        CREATE OR ALTER VIEW dwh.vw_productivity_summary AS
        SELECT 
            dp.VolledigeNaam,
            dp.Roepnaam,
            dp.Fractielabel,
            dp.Geslacht,
            COUNT(*) as TotalDocuments,
            COUNT(CASE WHEN fp.Relatie = 'Afzender' THEN 1 END) as AsAfzender,
            COUNT(CASE WHEN fp.Relatie = 'Eerste ondertekenaar' THEN 1 END) as AsEersteOndertekenaar,
            COUNT(CASE WHEN fp.Relatie = 'Mede ondertekenaar' THEN 1 END) as AsMedeOndertekenaar,
            MIN(fp.DocumentDatum) as EarliestDocument,
            MAX(fp.DocumentDatum) as LatestDocument
        FROM dwh.fact_document_productivity fp
        INNER JOIN dwh.dim_persoon dp ON fp.PersoonKey = dp.PersoonKey
        WHERE dp.IsActive = 1
        GROUP BY dp.VolledigeNaam, dp.Roepnaam, dp.Fractielabel, dp.Geslacht;
        
        -- Document type analysis view
        CREATE OR ALTER VIEW dwh.vw_document_type_analysis AS
        SELECT 
            dd.Soort as DocumentType,
            dp.Fractielabel,
            COUNT(*) as DocumentCount,
            COUNT(DISTINCT dp.PersoonKey) as UniqueAuthors
        FROM dwh.fact_document_productivity fp
        INNER JOIN dwh.dim_persoon dp ON fp.PersoonKey = dp.PersoonKey
        INNER JOIN dwh.dim_document dd ON fp.DocumentKey = dd.DocumentKey
        WHERE dp.IsActive = 1
        GROUP BY dd.Soort, dp.Fractielabel;
        
        -- Monthly productivity trend view
        CREATE OR ALTER VIEW dwh.vw_monthly_productivity AS
        SELECT 
            YEAR(fp.DocumentDatum) as Year,
            MONTH(fp.DocumentDatum) as Month,
            dp.Fractielabel,
            COUNT(*) as DocumentCount,
            COUNT(DISTINCT dp.PersoonKey) as ActiveMembers
        FROM dwh.fact_document_productivity fp
        INNER JOIN dwh.dim_persoon dp ON fp.PersoonKey = dp.PersoonKey
        WHERE dp.IsActive = 1
        AND fp.DocumentDatum >= DATEADD(YEAR, -2, GETDATE())
        GROUP BY YEAR(fp.DocumentDatum), MONTH(fp.DocumentDatum), dp.Fractielabel;
        """
        
        try:
            with self.engine.connect() as connection:
                connection.execute(text(views_sql))
                connection.commit()
            self.logger.info("Dashboard views created successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to create views: {e}")
            raise
    
    def get_productivity_summary(self) -> pd.DataFrame:
        """Get productivity summary for testing"""
        
        query = "SELECT * FROM dwh.vw_productivity_summary ORDER BY TotalDocuments DESC"
        
        try:
            return pd.read_sql(query, self.engine)
        except Exception as e:
            self.logger.error(f"Failed to get productivity summary: {e}")
            raise


if __name__ == "__main__":
    # Test the Synapse client
    dwh = SynapseDataWarehouse()
    
    try:
        # Create schema
        dwh.create_schema()
        print("Schema created successfully")
        
        # Create views
        dwh.create_productivity_views()
        print("Views created successfully")
        
    except Exception as e:
        print(f"Error: {e}")
