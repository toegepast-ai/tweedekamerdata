# Tweede Kamer Data Engineering Project

This project creates a comprehensive data pipeline and dashboard for analyzing Dutch parliament (Tweede Kamer) data using the Azure ecosystem.

## Project Overview

The goal is to create insights into parliamentary productivity by tracking how many documents (products) each parliament member (kamerlid) produces.

## Architecture

```
Tweede Kamer OData API → Azure Data Factory → Azure Data Lake → Azure Synapse → Power BI
```

### Components

1. **Data Source**: Tweede Kamer Open Data API (OData v4)
2. **Data Ingestion**: Azure Data Factory
3. **Data Storage**: Azure Data Lake Storage Gen2
4. **Data Processing**: Azure Synapse Analytics
5. **Data Visualization**: Power BI

## Data Model

### Key Entities
- **Persoon**: Parliament members (kamerleden)
- **Document**: Parliamentary documents/products
- **DocumentActor**: Relationship between persons and documents

### Key Metrics
- Number of documents per parliament member
- Document types by member
- Productivity trends over time
- Activity by political party (fractie)

## Setup Instructions

1. **Azure Resources Setup**
   - Run `./scripts/setup_azure_resources.sh`
   - Configure Azure credentials

2. **Data Pipeline**
   - Deploy Azure Data Factory pipelines
   - Set up Synapse Analytics workspace
   - Configure data flows

3. **Dashboard**
   - Import Power BI templates
   - Connect to Synapse data warehouse

## File Structure

```
├── src/                    # Source code
├── azure/                  # Azure ARM templates and configurations
├── scripts/               # Deployment and utility scripts
├── notebooks/             # Jupyter notebooks for analysis
├── config/                # Configuration files
└── power-bi/              # Power BI templates and reports
```

## API Endpoints Used

- **Active Parliament Members**: 
  ```
  https://gegevensmagazijn.tweedekamer.nl/OData/v4/2.0/Persoon?$filter=Verwijderd eq false and FractieZetelPersoon/any(a:a/TotEnMet eq null)
  ```

- **Documents with Authors**:
  ```
  https://gegevensmagazijn.tweedekamer.nl/OData/v4/2.0/Document?$filter=Verwijderd eq false&$expand=DocumentActor($filter=Relatie eq 'Afzender' or Relatie eq 'Eerste ondertekenaar')
  ```

## Getting Started

1. Clone this repository
2. Install dependencies: `pip install -r requirements.txt`
3. Configure Azure credentials
4. Run the setup script: `./scripts/setup_azure_resources.sh`
5. Deploy the data pipeline
6. Open Power BI dashboard

## Contributing

Please read CONTRIBUTING.md for details on our code of conduct and the process for submitting pull requests.
