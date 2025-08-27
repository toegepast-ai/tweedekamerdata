# Tweede Kamer Data Engineering Project - Deployment Guide

## Overview
This guide will help you deploy a complete Azure-based data engineering solution for analyzing Dutch Parliament (Tweede Kamer) productivity data.

## Prerequisites

### 1. Azure Account Setup
- Active Azure subscription
- Sufficient privileges to create resources
- Azure CLI installed and configured

### 2. Required Tools
```bash
# Install Azure CLI
curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash

# Install Python dependencies
pip install -r requirements.txt

# Install additional tools
npm install -g azure-functions-core-tools@4
```

### 3. Environment Configuration
```bash
# Copy environment template
cp .env.template .env

# Edit .env file with your Azure details
nano .env
```

## Step-by-Step Deployment

### Phase 1: Azure Infrastructure Setup

#### 1.1 Login and Set Subscription
```bash
az login
az account set --subscription "your-subscription-id"
```

#### 1.2 Deploy Azure Resources
```bash
# Option A: Using the setup script
./scripts/setup_azure_resources.sh

# Option B: Using ARM templates
az deployment group create \
    --resource-group rg-tweedekamer-data \
    --template-file azure/arm-template.json \
    --parameters azure/arm-parameters.json
```

#### 1.3 Verify Resource Creation
```bash
# List created resources
az resource list --resource-group rg-tweedekamer-data --output table

# Check Synapse workspace status
az synapse workspace show \
    --name synapse-tweedekamer \
    --resource-group rg-tweedekamer-data
```

### Phase 2: Data Pipeline Development

#### 2.1 Test API Connectivity
```bash
# Run API connection test
python src/data_extraction.py
```

#### 2.2 Create Database Schema
```bash
# Create Synapse database schema
python src/synapse_dwh.py
```

#### 2.3 Test Data Pipeline
```bash
# Run complete pipeline test
./scripts/run_pipeline.sh
```

### Phase 3: Data Factory Configuration

#### 3.1 Import Pipeline Definition
```bash
# Deploy Data Factory pipeline
az datafactory pipeline create \
    --factory-name adf-tweedekamer-pipeline \
    --resource-group rg-tweedekamer-data \
    --name TweedeKamerDataPipeline \
    --pipeline @azure/data-factory-pipeline.json
```

#### 3.2 Create Linked Services
```bash
# Create Data Lake linked service
az datafactory linked-service create \
    --factory-name adf-tweedekamer-pipeline \
    --resource-group rg-tweedekamer-data \
    --name DataLakeStorage \
    --linked-service @azure/linkedservice-datalake.json

# Create Synapse linked service
az datafactory linked-service create \
    --factory-name adf-tweedekamer-pipeline \
    --resource-group rg-tweedekamer-data \
    --name SynapseAnalytics \
    --linked-service @azure/linkedservice-synapse.json
```

### Phase 4: Power BI Dashboard Setup

#### 4.1 Configure Data Source Connection
1. Open Power BI Desktop
2. Get Data → Azure → Azure Synapse Analytics SQL
3. Server: `synapse-tweedekamer.sql.azuresynapse.net`
4. Database: `dwh_tweedekamer`
5. Authentication: Azure Active Directory

#### 4.2 Import Data Models
```sql
-- Main productivity query
SELECT * FROM dwh.vw_productivity_summary

-- Party analysis query  
SELECT * FROM dwh.vw_document_type_analysis

-- Trend analysis query
SELECT * FROM dwh.vw_monthly_productivity
```

#### 4.3 Create Dashboard
Follow the configuration guide in `power-bi/dashboard-configuration.md`

### Phase 5: Automation and Monitoring

#### 5.1 Schedule Pipeline Execution
```bash
# Create daily trigger
az datafactory trigger create \
    --factory-name adf-tweedekamer-pipeline \
    --resource-group rg-tweedekamer-data \
    --name DailyTrigger \
    --trigger @azure/trigger-daily.json
```

#### 5.2 Set Up Monitoring
```bash
# Enable monitoring and alerts
az monitor metrics alert create \
    --name "Pipeline Failure Alert" \
    --resource-group rg-tweedekamer-data \
    --scopes /subscriptions/{subscription}/resourceGroups/rg-tweedekamer-data/providers/Microsoft.DataFactory/factories/adf-tweedekamer-pipeline \
    --condition "count ActivityFailedRuns > 0" \
    --description "Alert when pipeline fails"
```

## Configuration Details

### Environment Variables
```bash
# Required variables in .env file
AZURE_SUBSCRIPTION_ID=your_subscription_id
AZURE_TENANT_ID=your_tenant_id  
AZURE_CLIENT_ID=your_client_id
AZURE_CLIENT_SECRET=your_client_secret

# Resource names (auto-generated or custom)
AZURE_RESOURCE_GROUP=rg-tweedekamer-data
AZURE_STORAGE_ACCOUNT_NAME=satweedekamerdata
AZURE_DATA_FACTORY_NAME=adf-tweedekamer-pipeline
AZURE_SYNAPSE_WORKSPACE_NAME=synapse-tweedekamer
```

### API Configuration
```bash
# Tweede Kamer API settings
TWEEDE_KAMER_API_BASE_URL=https://gegevensmagazijn.tweedekamer.nl/OData/v4/2.0
API_BATCH_SIZE=250
API_RATE_LIMIT_DELAY=1
```

## Data Flow Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌────────────────┐
│ Tweede Kamer    │───▶│ Azure Data       │───▶│ Azure Data     │
│ OData API       │    │ Factory          │    │ Lake Storage   │
└─────────────────┘    └──────────────────┘    └────────────────┘
                                                        │
                                                        ▼
┌─────────────────┐    ┌──────────────────┐    ┌────────────────┐
│ Power BI        │◄───│ Azure Synapse    │◄───│ Data Processing│
│ Dashboard       │    │ Analytics        │    │ (Python)       │
└─────────────────┘    └──────────────────┘    └────────────────┘
```

## Security Configuration

### 1. Network Security
```bash
# Configure firewall rules
az synapse workspace firewall-rule create \
    --name AllowClientIP \
    --resource-group rg-tweedekamer-data \
    --workspace-name synapse-tweedekamer \
    --start-ip-address YOUR_IP \
    --end-ip-address YOUR_IP
```

### 2. Access Control
```bash
# Assign roles
az role assignment create \
    --assignee "user@domain.com" \
    --role "Synapse Administrator" \
    --scope "/subscriptions/{subscription}/resourceGroups/rg-tweedekamer-data/providers/Microsoft.Synapse/workspaces/synapse-tweedekamer"
```

### 3. Data Encryption
- Storage accounts use encryption at rest by default
- Synapse uses TDE (Transparent Data Encryption)
- Network traffic is encrypted with HTTPS/TLS

## Troubleshooting

### Common Issues and Solutions

#### 1. Azure CLI Authentication
```bash
# Clear cache and re-login
az account clear
az login --tenant your-tenant-id
```

#### 2. Synapse Connection Issues
```bash
# Check SQL pool status
az synapse sql pool show \
    --name dwh_tweedekamer \
    --workspace-name synapse-tweedekamer \
    --resource-group rg-tweedekamer-data

# Resume if paused
az synapse sql pool resume \
    --name dwh_tweedekamer \
    --workspace-name synapse-tweedekamer \
    --resource-group rg-tweedekamer-data
```

#### 3. API Rate Limiting
- Increase `API_RATE_LIMIT_DELAY` in .env
- Reduce `API_BATCH_SIZE` if needed
- Monitor API usage patterns

#### 4. Data Factory Pipeline Failures
```bash
# View pipeline runs
az datafactory pipeline-run query-by-factory \
    --factory-name adf-tweedekamer-pipeline \
    --resource-group rg-tweedekamer-data \
    --last-updated-after "2024-01-01" \
    --last-updated-before "2024-12-31"
```

### Monitoring and Maintenance

#### 1. Regular Health Checks
```bash
# Check resource status daily
az resource list \
    --resource-group rg-tweedekamer-data \
    --query "[].{Name:name, Type:type, Status:properties.provisioningState}" \
    --output table
```

#### 2. Cost Monitoring
```bash
# Check monthly costs
az consumption usage list \
    --start-date 2024-01-01 \
    --end-date 2024-01-31 \
    --output table
```

#### 3. Performance Optimization
- Monitor Synapse DWU usage
- Review Data Factory execution times
- Optimize Power BI refresh schedules

## Backup and Recovery

### 1. Data Backup
```bash
# Export data lake contents
az storage blob download-batch \
    --destination ./backup \
    --source raw-data \
    --account-name satweedekamerdata
```

### 2. Configuration Backup
```bash
# Export ARM templates
az group export \
    --name rg-tweedekamer-data \
    --output-format Json \
    > backup/infrastructure-backup.json
```

### 3. Database Backup
- Synapse automatically creates snapshots
- Configure custom backup policies if needed
- Test restore procedures regularly

## Support and Documentation

### Resources
- [Azure Synapse Documentation](https://docs.microsoft.com/azure/synapse-analytics/)
- [Azure Data Factory Documentation](https://docs.microsoft.com/azure/data-factory/)
- [Power BI Documentation](https://docs.microsoft.com/power-bi/)
- [Tweede Kamer Open Data](https://opendata.tweedekamer.nl/)

### Contact Information
- Technical Issues: Create GitHub issues
- Azure Support: Use Azure support portal
- Data Questions: Reference Tweede Kamer documentation

## Next Steps

1. **Phase 1**: Deploy basic infrastructure ✓
2. **Phase 2**: Implement core data pipeline ✓
3. **Phase 3**: Create initial dashboards ✓
4. **Phase 4**: Add advanced analytics
5. **Phase 5**: Implement real-time updates
6. **Phase 6**: Add ML-based insights

## Success Metrics

### Technical Metrics
- Pipeline success rate > 95%
- Data freshness < 24 hours
- Dashboard load time < 5 seconds
- API error rate < 1%

### Business Metrics
- User adoption of dashboards
- Insights generated from data
- Time saved in manual analysis
- Decision-making improvements

---

**Note**: This deployment guide assumes basic familiarity with Azure services and command-line tools. For production deployments, consider additional security hardening, monitoring, and governance requirements.
