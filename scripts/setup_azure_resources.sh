#!/bin/bash

# Azure Resource Setup Script for Tweede Kamer Data Engineering Project
set -e

echo "🚀 Setting up Azure resources for Tweede Kamer Data Engineering Project..."

# Load environment variables
if [ -f .env ]; then
    source .env
    echo "✅ Environment variables loaded"
else
    echo "❌ .env file not found. Please copy .env.template to .env and configure it first."
    exit 1
fi

# Check if Azure CLI is installed
if ! command -v az &> /dev/null; then
    echo "❌ Azure CLI is not installed. Please install it first."
    echo "   Visit: https://docs.microsoft.com/en-us/cli/azure/install-azure-cli"
    exit 1
fi

# Login to Azure (if not already logged in)
echo "🔐 Checking Azure login status..."
if ! az account show &> /dev/null; then
    echo "Please login to Azure:"
    az login
fi

# Set subscription
if [ ! -z "$AZURE_SUBSCRIPTION_ID" ]; then
    az account set --subscription "$AZURE_SUBSCRIPTION_ID"
    echo "✅ Subscription set to: $AZURE_SUBSCRIPTION_ID"
fi

# Create Resource Group
echo "📦 Creating resource group: $AZURE_RESOURCE_GROUP"
az group create \
    --name "$AZURE_RESOURCE_GROUP" \
    --location "$AZURE_LOCATION" \
    --output table

# Create Storage Account
echo "💾 Creating storage account: $AZURE_STORAGE_ACCOUNT_NAME"
az storage account create \
    --name "$AZURE_STORAGE_ACCOUNT_NAME" \
    --resource-group "$AZURE_RESOURCE_GROUP" \
    --location "$AZURE_LOCATION" \
    --sku Standard_LRS \
    --kind StorageV2 \
    --hierarchical-namespace true \
    --output table

# Create container
echo "📁 Creating container: $AZURE_CONTAINER_NAME"
az storage container create \
    --name "$AZURE_CONTAINER_NAME" \
    --account-name "$AZURE_STORAGE_ACCOUNT_NAME" \
    --auth-mode login \
    --output table

# Create Data Factory
echo "🏭 Creating Data Factory: $AZURE_DATA_FACTORY_NAME"
az datafactory factory create \
    --resource-group "$AZURE_RESOURCE_GROUP" \
    --factory-name "$AZURE_DATA_FACTORY_NAME" \
    --location "$AZURE_LOCATION" \
    --output table

# Create Synapse Workspace
echo "🧠 Creating Synapse Workspace: $AZURE_SYNAPSE_WORKSPACE_NAME"

# Create a filesystem for Synapse
az storage fs create \
    --name "synapse" \
    --account-name "$AZURE_STORAGE_ACCOUNT_NAME" \
    --auth-mode login

# Create Synapse workspace
az synapse workspace create \
    --name "$AZURE_SYNAPSE_WORKSPACE_NAME" \
    --resource-group "$AZURE_RESOURCE_GROUP" \
    --storage-account "$AZURE_STORAGE_ACCOUNT_NAME" \
    --file-system "synapse" \
    --sql-admin-login-user "sqladmin" \
    --sql-admin-login-password "TweedeKamer2024!" \
    --location "$AZURE_LOCATION" \
    --output table

# Create SQL Pool
echo "🗄️ Creating SQL Pool: $AZURE_SYNAPSE_SQL_POOL_NAME"
az synapse sql pool create \
    --name "$AZURE_SYNAPSE_SQL_POOL_NAME" \
    --performance-level "DW100c" \
    --resource-group "$AZURE_RESOURCE_GROUP" \
    --workspace-name "$AZURE_SYNAPSE_WORKSPACE_NAME" \
    --output table

# Configure firewall rules for Synapse
echo "🔥 Configuring firewall rules..."
az synapse workspace firewall-rule create \
    --name "AllowAllWindowsAzureIps" \
    --resource-group "$AZURE_RESOURCE_GROUP" \
    --workspace-name "$AZURE_SYNAPSE_WORKSPACE_NAME" \
    --start-ip-address "0.0.0.0" \
    --end-ip-address "0.0.0.0"

# Get current public IP and add it to firewall
CURRENT_IP=$(curl -s ifconfig.me)
az synapse workspace firewall-rule create \
    --name "AllowCurrentIP" \
    --resource-group "$AZURE_RESOURCE_GROUP" \
    --workspace-name "$AZURE_SYNAPSE_WORKSPACE_NAME" \
    --start-ip-address "$CURRENT_IP" \
    --end-ip-address "$CURRENT_IP"

echo "🎉 Azure resources created successfully!"
echo ""
echo "📋 Resource Summary:"
echo "   Resource Group: $AZURE_RESOURCE_GROUP"
echo "   Storage Account: $AZURE_STORAGE_ACCOUNT_NAME"
echo "   Data Factory: $AZURE_DATA_FACTORY_NAME"
echo "   Synapse Workspace: $AZURE_SYNAPSE_WORKSPACE_NAME"
echo "   SQL Pool: $AZURE_SYNAPSE_SQL_POOL_NAME"
echo ""
echo "🔗 Next Steps:"
echo "1. Update your .env file with the SQL admin credentials"
echo "2. Run: python src/synapse_dwh.py to create the database schema"
echo "3. Run: python src/azure_storage.py to set up the data pipeline"
echo "4. Configure Power BI to connect to your Synapse workspace"
echo ""
echo "📚 Useful commands:"
echo "   View Synapse workspace: az synapse workspace show --name $AZURE_SYNAPSE_WORKSPACE_NAME --resource-group $AZURE_RESOURCE_GROUP"
echo "   List storage containers: az storage container list --account-name $AZURE_STORAGE_ACCOUNT_NAME --auth-mode login"
echo "   Monitor Data Factory: az datafactory pipeline list --factory-name $AZURE_DATA_FACTORY_NAME --resource-group $AZURE_RESOURCE_GROUP"
