#!/bin/bash

# Data Pipeline Execution Script
set -e

echo "🚀 Starting Tweede Kamer Data Pipeline..."

# Load environment variables
if [ -f .env ]; then
    source .env
    echo "✅ Environment variables loaded"
else
    echo "❌ .env file not found. Please configure it first."
    exit 1
fi

# Check if Python virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating Python virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "🔄 Activating virtual environment..."
source venv/bin/activate

# Install requirements
echo "📚 Installing Python packages..."
pip install -r requirements.txt

# Run data extraction
echo "📊 Running data extraction from Tweede Kamer API..."
python src/data_extraction.py

# Upload to Azure Data Lake
echo "☁️ Uploading data to Azure Data Lake Storage..."
python src/azure_storage.py

# Load data to Synapse
echo "🧠 Loading data to Synapse Analytics..."
python src/synapse_dwh.py

echo "✅ Data pipeline completed successfully!"
echo ""
echo "📈 Next steps:"
echo "1. Open Power BI Desktop"
echo "2. Connect to your Synapse workspace"
echo "3. Use the views created in dwh schema for your dashboards"
echo ""
echo "🔗 Synapse workspace URL: https://${AZURE_SYNAPSE_WORKSPACE_NAME}.dev.azuresynapse.net"
