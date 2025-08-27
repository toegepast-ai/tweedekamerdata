#!/usr/bin/env python3
"""
Tweede Kamer Productivity Analyzer - Configuration Manager
==========================================================

Choose your analysis approach:
1. Local Mode: Quick insights, no infrastructure needed
2. Azure Mode: Enterprise scale with data persistence and automation
3. Hybrid Mode: Local development with Azure deployment
"""

import os
import sys
import subprocess
from pathlib import Path
from datetime import datetime


class TweedeKamerConfig:
    """Configuration manager for the productivity analyzer."""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.env_file = self.project_root / '.env'
    
    def show_menu(self):
        """Display the main configuration menu."""
        print("🏛️  Tweede Kamer Productivity Analyzer")
        print("=====================================")
        print()
        print("Choose your analysis approach:")
        print()
        print("1. 🚀 Local Mode (Quick Start)")
        print("   - Immediate insights in 2 minutes")
        print("   - No infrastructure required")
        print("   - Perfect for exploration and prototyping")
        print()
        print("2. ☁️  Azure Mode (Enterprise Scale)")
        print("   - Data persistence and historical analysis")
        print("   - Automated scheduling and monitoring")
        print("   - Power BI dashboards and APIs")
        print()
        print("3. 🔄 Hybrid Mode (Best of Both)")
        print("   - Develop locally, deploy to Azure")
        print("   - Gradual migration path")
        print()
        print("4. ⚙️  Configuration Management")
        print("5. 📚 View Documentation")
        print("6. 🧪 Run Tests")
        print()
        
        choice = input("Enter your choice (1-6): ").strip()
        return choice
    
    def setup_local_mode(self):
        """Set up local analysis mode."""
        print("\n🚀 Setting up Local Mode...")
        
        # Install minimal requirements
        print("📦 Installing local dependencies...")
        subprocess.run([
            sys.executable, "-m", "pip", "install", "-r", "requirements_simple.txt"
        ], check=True)
        
        print("✅ Local mode ready!")
        print("\nNext steps:")
        print("1. Run: python simple_productivity_analyzer.py")
        print("2. Wait 2-5 minutes for analysis")
        print("3. Review generated charts and Excel files")
        
        # Ask if they want to run it now
        run_now = input("\nRun analysis now? (y/n): ").strip().lower()
        if run_now == 'y':
            print("\n🔄 Starting analysis...")
            subprocess.run([sys.executable, "simple_productivity_analyzer.py"])
    
    def setup_azure_mode(self):
        """Set up Azure enterprise mode."""
        print("\n☁️  Setting up Azure Mode...")
        
        # Check if Azure CLI is installed
        try:
            subprocess.run(["az", "--version"], capture_output=True, check=True)
            print("✅ Azure CLI detected")
        except (subprocess.CalledProcessError, FileNotFoundError):
            print("❌ Azure CLI not found. Please install it first:")
            print("   curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash")
            return
        
        # Install full requirements
        print("📦 Installing Azure dependencies...")
        subprocess.run([
            sys.executable, "-m", "pip", "install", "-r", "requirements_full.txt"
        ], check=True)
        
        # Check Azure login
        try:
            result = subprocess.run(["az", "account", "show"], capture_output=True, check=True)
            print("✅ Azure login verified")
        except subprocess.CalledProcessError:
            print("🔐 Please login to Azure:")
            subprocess.run(["az", "login"])
        
        # Set up environment variables
        self.configure_azure_environment()
        
        # Deploy Azure resources
        deploy = input("\nDeploy Azure resources now? (y/n): ").strip().lower()
        if deploy == 'y':
            self.deploy_azure_resources()
        
        print("\n✅ Azure mode configured!")
        print("\nNext steps:")
        print("1. Run: python azure_productivity_pipeline.py")
        print("2. Monitor execution in Azure portal")
        print("3. Access data in Azure Storage and Power BI")
    
    def setup_hybrid_mode(self):
        """Set up hybrid development mode."""
        print("\n🔄 Setting up Hybrid Mode...")
        
        # Install full requirements
        print("📦 Installing all dependencies...")
        subprocess.run([
            sys.executable, "-m", "pip", "install", "-r", "requirements_full.txt"
        ], check=True)
        
        print("✅ Hybrid mode ready!")
        print("\nYou can now:")
        print("- Develop and test locally with: python simple_productivity_analyzer.py")
        print("- Deploy to Azure when ready with: python azure_productivity_pipeline.py")
        print("- Switch between modes as needed")
    
    def configure_azure_environment(self):
        """Configure Azure environment variables."""
        print("\n⚙️  Configuring Azure environment...")
        
        # Get subscription info
        try:
            result = subprocess.run([
                "az", "account", "show", "--query", "{subscriptionId:id,tenantId:tenantId}", "-o", "json"
            ], capture_output=True, text=True, check=True)
            
            import json
            account_info = json.loads(result.stdout)
            subscription_id = account_info['subscriptionId']
            tenant_id = account_info['tenantId']
            
        except Exception as e:
            print(f"❌ Failed to get Azure account info: {e}")
            subscription_id = input("Enter your Azure Subscription ID: ").strip()
            tenant_id = input("Enter your Azure Tenant ID: ").strip()
        
        # Generate resource names
        import random
        suffix = f"{random.randint(1000, 9999)}"
        storage_account = f"tkdata{suffix}"
        resource_group = "rg-tweede-kamer-analyzer"
        
        # Create .env file
        env_content = f"""# Azure Configuration for Tweede Kamer Analyzer
# Generated on {datetime.now().isoformat()}

# Azure Account
AZURE_SUBSCRIPTION_ID={subscription_id}
AZURE_TENANT_ID={tenant_id}

# Resource Configuration
AZURE_RESOURCE_GROUP={resource_group}
AZURE_STORAGE_ACCOUNT_NAME={storage_account}
AZURE_LOCATION=westeurope

# Data Configuration
DATA_RETENTION_DAYS=365
ANALYSIS_MONTHS_BACK=12
RATE_LIMIT_DELAY=0.5

# Pipeline Configuration
ENABLE_CACHING=true
LOG_LEVEL=INFO
"""
        
        with open(self.env_file, 'w') as f:
            f.write(env_content)
        
        print(f"✅ Environment configured in {self.env_file}")
        print(f"📊 Storage account: {storage_account}")
        print(f"🏗️  Resource group: {resource_group}")
    
    def deploy_azure_resources(self):
        """Deploy Azure resources using CLI."""
        print("\n🏗️  Deploying Azure resources...")
        
        # Load environment
        self.load_environment()
        
        resource_group = os.getenv('AZURE_RESOURCE_GROUP')
        storage_account = os.getenv('AZURE_STORAGE_ACCOUNT_NAME')
        location = os.getenv('AZURE_LOCATION', 'westeurope')
        
        if not resource_group or not storage_account:
            print("❌ Missing required environment variables")
            return
        
        try:
            # Create resource group
            print(f"Creating resource group: {resource_group}")
            subprocess.run([
                "az", "group", "create",
                "--name", resource_group,
                "--location", location
            ], check=True)
            
            # Create storage account
            print(f"Creating storage account: {storage_account}")
            subprocess.run([
                "az", "storage", "account", "create",
                "--name", storage_account,
                "--resource-group", resource_group,
                "--location", location,
                "--sku", "Standard_LRS",
                "--kind", "StorageV2"
            ], check=True)
            
            print("✅ Azure resources deployed successfully!")
            
        except subprocess.CalledProcessError as e:
            print(f"❌ Deployment failed: {e}")
            print("Please check your Azure permissions and try again.")
    
    def load_environment(self):
        """Load environment variables from .env file."""
        if self.env_file.exists():
            with open(self.env_file) as f:
                for line in f:
                    if '=' in line and not line.startswith('#'):
                        key, value = line.strip().split('=', 1)
                        os.environ[key] = value
    
    def show_documentation(self):
        """Show available documentation."""
        print("\n📚 Available Documentation:")
        print()
        print("Local Mode:")
        print("- README_SIMPLE.md - Quick start guide")
        print("- simple_productivity_analyzer.py - Source code with comments")
        print()
        print("Azure Mode:")
        print("- DEPLOYMENT.md - Full deployment guide")
        print("- azure_productivity_pipeline.py - Enterprise pipeline code")
        print()
        print("Configuration:")
        print("- requirements_simple.txt - Local dependencies")
        print("- requirements_full.txt - All dependencies")
        print("- .env - Environment configuration")
        
        doc_choice = input("\nOpen a specific document? (filename or 'n'): ").strip()
        if doc_choice != 'n' and doc_choice:
            doc_path = self.project_root / doc_choice
            if doc_path.exists():
                print(f"\n📖 Opening {doc_choice}...")
                if sys.platform.startswith('darwin'):  # macOS
                    subprocess.run(['open', str(doc_path)])
                elif sys.platform.startswith('linux'):  # Linux
                    subprocess.run(['xdg-open', str(doc_path)])
                elif sys.platform.startswith('win'):  # Windows
                    subprocess.run(['start', str(doc_path)], shell=True)
            else:
                print(f"❌ Document not found: {doc_choice}")
    
    def run_tests(self):
        """Run available tests."""
        print("\n🧪 Running Tests...")
        
        # Simple connectivity test
        print("Testing API connectivity...")
        try:
            from simple_productivity_analyzer import TweedeKamerProductivityAnalyzer
            analyzer = TweedeKamerProductivityAnalyzer()
            
            # Test basic API call
            import requests
            response = requests.get("https://gegevensmagazijn.tweedekamer.nl/OData/v4/2.0/Persoon?$top=1")
            if response.status_code == 200:
                print("✅ API connectivity test passed")
            else:
                print(f"❌ API test failed: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Test failed: {e}")
        
        # Azure connectivity test (if configured)
        if self.env_file.exists():
            print("Testing Azure connectivity...")
            try:
                subprocess.run(["az", "account", "show"], capture_output=True, check=True)
                print("✅ Azure connectivity test passed")
            except Exception:
                print("⚠️  Azure not configured or not logged in")
    
    def manage_configuration(self):
        """Manage configuration settings."""
        print("\n⚙️  Configuration Management")
        print("============================")
        print()
        print("1. View current configuration")
        print("2. Edit environment variables")
        print("3. Reset configuration")
        print("4. Export configuration")
        print("5. Back to main menu")
        
        choice = input("\nEnter choice (1-5): ").strip()
        
        if choice == '1':
            self.show_current_config()
        elif choice == '2':
            self.edit_environment()
        elif choice == '3':
            self.reset_configuration()
        elif choice == '4':
            self.export_configuration()
    
    def show_current_config(self):
        """Show current configuration."""
        print("\n📋 Current Configuration:")
        
        if self.env_file.exists():
            with open(self.env_file) as f:
                for line in f:
                    if not line.startswith('#') and '=' in line:
                        key, value = line.strip().split('=', 1)
                        # Mask sensitive values
                        if any(secret in key.lower() for secret in ['secret', 'key', 'password']):
                            value = '*' * len(value)
                        print(f"  {key}: {value}")
        else:
            print("  No configuration file found (.env)")
        
        print(f"\nConfiguration file: {self.env_file}")
    
    def edit_environment(self):
        """Edit environment variables."""
        print("\n✏️  Edit Environment (placeholder)")
        print("Open .env file manually to edit configuration")
    
    def reset_configuration(self):
        """Reset configuration to defaults."""
        print("\n🔄 Reset Configuration (placeholder)")
        confirm = input("This will delete .env file. Continue? (y/n): ")
        if confirm.lower() == 'y' and self.env_file.exists():
            self.env_file.unlink()
            print("✅ Configuration reset")
    
    def export_configuration(self):
        """Export configuration."""
        print("\n📤 Export Configuration (placeholder)")
        print(f"Configuration file location: {self.env_file}")


def main():
    """Main configuration interface."""
    from datetime import datetime
    
    config = TweedeKamerConfig()
    
    while True:
        choice = config.show_menu()
        
        if choice == '1':
            config.setup_local_mode()
        elif choice == '2':
            config.setup_azure_mode()
        elif choice == '3':
            config.setup_hybrid_mode()
        elif choice == '4':
            config.manage_configuration()
        elif choice == '5':
            config.show_documentation()
        elif choice == '6':
            config.run_tests()
        else:
            print("\n👋 Goodbye!")
            break
        
        print("\n" + "="*50)
        input("Press Enter to continue...")


if __name__ == "__main__":
    main()
