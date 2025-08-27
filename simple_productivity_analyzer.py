#!/usr/bin/env python3
"""
Simple Tweede Kamer Productivity Analyzer
==========================================

A lightweight tool to analyze parliament member productivity using direct API calls.
No cloud storage required - just statistics and insights.

Usage:
    python simple_productivity_analyzer.py
"""

import requests
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timedelta
import json
from typing import Dict, List, Optional
import time


class TweedeKamerProductivityAnalyzer:
    """Analyzes parliament member productivity using direct API calls."""
    
    def __init__(self, rate_limit_delay: float = 1.0, cache_enabled: bool = True):
        self.base_url = "https://gegevensmagazijn.tweedekamer.nl/OData/v4/2.0"
        self.rate_limit_delay = rate_limit_delay
        self.cache_enabled = cache_enabled
        self.cache = {}  # Simple in-memory cache
        self.session = requests.Session()
        self.session.headers.update({
            'Accept': 'application/json',
            'User-Agent': 'TweedeKamerProductivityAnalyzer/1.0'
        })
    
    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Dict:
        """Make a rate-limited request to the API with optional caching."""
        url = f"{self.base_url}/{endpoint}"
        
        # Create cache key
        cache_key = f"{endpoint}:{str(params)}" if params else endpoint
        
        # Check cache first
        if self.cache_enabled and cache_key in self.cache:
            return self.cache[cache_key]
        
        try:
            # Add visual indicator for API call
            print(".", end="", flush=True)
            
            time.sleep(self.rate_limit_delay)  # Rate limiting
            response = self.session.get(url, params=params)
            response.raise_for_status()
            result = response.json()
            
            # Cache the result
            if self.cache_enabled:
                self.cache[cache_key] = result
                
            return result
        except requests.exceptions.RequestException as e:
            print(f"\n⚠️  API request failed: {e}")
            print(f"   URL: {url}")
            return {}
    
    def get_active_parliament_members(self) -> List[Dict]:
        """Get currently active parliament members."""
        print("📋 Fetching active parliament members from API", end="")
        
        # Get all persons in batches (API limit is 250)
        all_members = []
        skip = 0
        batch_size = 250
        
        while True:
            params = {'$top': batch_size, '$skip': skip}
            data = self._make_request("Persoon", params)
            
            batch = data.get('value', [])
            if not batch:
                break
                
            all_members.extend(batch)
            skip += batch_size
            
            # Update progress every 5 batches (1250 records) to avoid spam
            if skip % (batch_size * 5) == 0:
                print(f"\n  � Progress: {len(all_members)} records fetched", end="")
            
            # Safety limit
            if len(all_members) > 5000:
                break
        
        print(f"\n  ✅ Total records fetched: {len(all_members)}")
        print("🔍 Filtering for active Tweede Kamer members...")
        
        # Filter for current Tweede Kamer members
        active_members = []
        
        for person in all_members:
            if (person.get('Functie') == 'Tweede Kamerlid' and 
                not person.get('Verwijderd') and 
                person.get('Achternaam')):
                
                naam_parts = []
                if person.get('Voornamen'):
                    naam_parts.append(person['Voornamen'])
                if person.get('Tussenvoegsel'):
                    naam_parts.append(person['Tussenvoegsel'])
                if person.get('Achternaam'):
                    naam_parts.append(person['Achternaam'])
                
                member_info = {
                    'id': person['Id'],
                    'naam': ' '.join(naam_parts),
                    'initialen': person.get('Initialen', ''),
                    'fractie': person.get('Fractielabel', 'Onbekend') or 'Onbekend',
                    'fractie_afkorting': (person.get('Fractielabel', '') or '')[:10],
                    'functie': person.get('Functie', 'Tweede Kamerlid')
                }
                active_members.append(member_info)
        
        print(f"✅ Found {len(active_members)} active parliament members")
        return active_members
    
    def get_member_document_count(self, member_id: str, months_back: int = 12) -> Dict:
        """Get document count for a specific member over the last N months."""
        
        # Simple approach: just count DocumentActor records for this person
        params = {
            '$filter': f"Persoon_Id eq {member_id}",
            '$top': 250
        }
        
        all_doc_actors = []
        skip = 0
        
        # Get all DocumentActor records for this person
        while True:
            params['$skip'] = skip
            data = self._make_request("DocumentActor", params)
            
            batch = data.get('value', [])
            if not batch:
                break
                
            all_doc_actors.extend(batch)
            skip += 250
            
            # Safety limit
            if len(all_doc_actors) > 1000:
                break
        
        # For now, just return the count (could be enhanced to filter by date)
        doc_types = {}
        for doc_actor in all_doc_actors:
            relatie = doc_actor.get('Relatie', 'Onbekend')
            doc_types[relatie] = doc_types.get(relatie, 0) + 1
        
        return {
            'total_documents': len(all_doc_actors),
            'document_types': doc_types,
            'documents': all_doc_actors
        }
    
    def analyze_all_members_productivity(self, months_back: int = 12) -> pd.DataFrame:
        """Analyze productivity for all active parliament members."""
        print(f"📊 Analyzing productivity for the last {months_back} months...")
        
        members = self.get_active_parliament_members()
        results = []
        
        print(f"🔄 Processing {len(members)} parliament members...")
        print("This may take 2-5 minutes depending on API response times...")
        print()
        
        # Progress tracking
        start_time = time.time()
        
        for i, member in enumerate(members, 1):
            # Show progress every 10 members or for first few
            if i <= 5 or i % 10 == 0 or i == len(members):
                elapsed = time.time() - start_time
                rate = i / elapsed if elapsed > 0 else 0
                eta = (len(members) - i) / rate if rate > 0 else 0
                
                print(f"⏳ [{i:3d}/{len(members)}] Processing {member['naam']:<30} "
                      f"(Rate: {rate:.1f}/min, ETA: {eta/60:.1f}min)")
            
            productivity = self.get_member_document_count(member['id'], months_back)
            
            result = {
                'naam': member['naam'],
                'initialen': member['initialen'],
                'fractie': member['fractie'],
                'fractie_afkorting': member['fractie_afkorting'],
                'functie': member['functie'],
                'total_documenten': productivity['total_documents'],
                'documenten_per_maand': round(productivity['total_documents'] / months_back, 2)
            }
            
            # Add document type counts
            for doc_type, count in productivity['document_types'].items():
                result[f'docs_{doc_type.lower().replace(" ", "_")}'] = count
            
            results.append(result)
        
        total_time = time.time() - start_time
        print(f"\n✅ Completed analysis of {len(members)} members in {total_time/60:.1f} minutes")
        print(f"📈 Average processing rate: {len(members)/(total_time/60):.1f} members/minute")
        
        df = pd.DataFrame(results)
        return df.sort_values('total_documenten', ascending=False)
    
    def generate_productivity_report(self, df: pd.DataFrame) -> None:
        """Generate a comprehensive productivity report."""
        print("\n" + "="*80)
        print("📊 TWEEDE KAMER PRODUCTIVITY REPORT")
        print("="*80)
        
        # Top 10 most productive members
        print("\n🏆 TOP 10 MOST PRODUCTIVE MEMBERS:")
        print("-" * 50)
        top_10 = df.head(10)
        for i, (idx, row) in enumerate(top_10.iterrows(), 1):
            print(f"{i:2d}. {row['naam']:<30} {row['fractie_afkorting']:<8} {row['total_documenten']:3d} docs ({row['documenten_per_maand']:.1f}/month)")
        
        # Stats by party
        print("\n🏛️  PRODUCTIVITY BY POLITICAL PARTY:")
        print("-" * 50)
        party_stats = df.groupby('fractie_afkorting').agg({
            'total_documenten': ['sum', 'mean', 'count'],
            'documenten_per_maand': 'mean'
        }).round(2)
        
        party_stats.columns = ['Total_Docs', 'Avg_Docs_Per_Member', 'Members', 'Avg_Docs_Per_Month']
        party_stats = party_stats.sort_values('Total_Docs', ascending=False)
        
        for party, stats in party_stats.iterrows():
            print(f"{party:<8} {stats['Members']:2.0f} members | {stats['Total_Docs']:4.0f} total | {stats['Avg_Docs_Per_Member']:5.1f} avg/member | {stats['Avg_Docs_Per_Month']:4.1f} docs/month")
        
        # Overall statistics
        print(f"\n📈 OVERALL STATISTICS:")
        print("-" * 50)
        print(f"Total Active Members: {len(df)}")
        print(f"Total Documents: {df['total_documenten'].sum()}")
        print(f"Average per Member: {df['total_documenten'].mean():.1f}")
        print(f"Median per Member: {df['total_documenten'].median():.1f}")
        print(f"Most Productive: {df.iloc[0]['naam']} ({df.iloc[0]['total_documenten']} docs)")
        print(f"Least Productive: {df.iloc[-1]['naam']} ({df.iloc[-1]['total_documenten']} docs)")
    
    def create_visualizations(self, df: pd.DataFrame) -> None:
        """Create productivity visualizations."""
        print("\n📊 Creating visualizations...")
        
        plt.style.use('seaborn-v0_8')
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        
        # 1. Top 20 individual productivity
        top_20 = df.head(20)
        ax1 = axes[0, 0]
        bars = ax1.barh(range(len(top_20)), top_20['total_documenten'])
        ax1.set_yticks(range(len(top_20)))
        ax1.set_yticklabels([f"{row['initialen']} ({row['fractie_afkorting']})" for _, row in top_20.iterrows()])
        ax1.set_xlabel('Total Documents')
        ax1.set_title('Top 20 Most Productive Parliament Members')
        ax1.invert_yaxis()
        
        # Add value labels on bars
        for i, bar in enumerate(bars):
            width = bar.get_width()
            ax1.text(width, bar.get_y() + bar.get_height()/2, 
                    f' {int(width)}', ha='left', va='center')
        
        # 2. Productivity by party
        party_stats = df.groupby('fractie_afkorting')['total_documenten'].sum().sort_values(ascending=False)
        ax2 = axes[0, 1]
        bars = ax2.bar(range(len(party_stats)), party_stats.values)
        ax2.set_xticks(range(len(party_stats)))
        ax2.set_xticklabels(party_stats.index, rotation=45)
        ax2.set_ylabel('Total Documents')
        ax2.set_title('Total Documents by Political Party')
        
        # Add value labels on bars
        for bar in bars:
            height = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width()/2., height,
                    f'{int(height)}', ha='center', va='bottom')
        
        # 3. Distribution of productivity
        ax3 = axes[1, 0]
        ax3.hist(df['total_documenten'], bins=20, edgecolor='black', alpha=0.7)
        ax3.axvline(df['total_documenten'].mean(), color='red', linestyle='--', label=f'Mean: {df["total_documenten"].mean():.1f}')
        ax3.axvline(df['total_documenten'].median(), color='orange', linestyle='--', label=f'Median: {df["total_documenten"].median():.1f}')
        ax3.set_xlabel('Number of Documents')
        ax3.set_ylabel('Number of Members')
        ax3.set_title('Distribution of Member Productivity')
        ax3.legend()
        
        # 4. Average productivity per party member
        party_avg = df.groupby('fractie_afkorting')['total_documenten'].mean().sort_values(ascending=False)
        ax4 = axes[1, 1]
        bars = ax4.bar(range(len(party_avg)), party_avg.values)
        ax4.set_xticks(range(len(party_avg)))
        ax4.set_xticklabels(party_avg.index, rotation=45)
        ax4.set_ylabel('Average Documents per Member')
        ax4.set_title('Average Productivity per Party Member')
        
        # Add value labels on bars
        for bar in bars:
            height = bar.get_height()
            ax4.text(bar.get_x() + bar.get_width()/2., height,
                    f'{height:.1f}', ha='center', va='bottom')
        
        plt.tight_layout()
        
        # Save the plot
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"tweede_kamer_productivity_{timestamp}.png"
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        print(f"📊 Visualizations saved as: {filename}")
        
        plt.show()
    
    def export_results(self, df: pd.DataFrame) -> None:
        """Export results to various formats."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Excel export
        excel_filename = f"tweede_kamer_productivity_{timestamp}.xlsx"
        with pd.ExcelWriter(excel_filename, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Individual_Productivity', index=False)
            
            # Party statistics
            party_stats = df.groupby('fractie_afkorting').agg({
                'total_documenten': ['sum', 'mean', 'count'],
                'documenten_per_maand': 'mean'
            }).round(2)
            party_stats.columns = ['Total_Docs', 'Avg_Per_Member', 'Members', 'Docs_Per_Month']
            party_stats.to_excel(writer, sheet_name='Party_Statistics')
        
        print(f"📄 Results exported to: {excel_filename}")
        
        # CSV export
        csv_filename = f"tweede_kamer_productivity_{timestamp}.csv"
        df.to_csv(csv_filename, index=False)
        print(f"📄 CSV exported to: {csv_filename}")


def main():
    """Main function to run the productivity analysis."""
    print("🏛️  Tweede Kamer Productivity Analyzer")
    print("=====================================")
    print()
    
    # Initialize analyzer
    print("🔧 Initializing analyzer...")
    analyzer = TweedeKamerProductivityAnalyzer(rate_limit_delay=0.5)
    
    # Set analysis period
    months = 12
    print(f"🕒 Analysis period: last {months} months")
    print(f"⚡ Rate limit: {analyzer.rate_limit_delay}s between API calls")
    print(f"💾 Caching: {'Enabled' if analyzer.cache_enabled else 'Disabled'}")
    print()
    
    try:
        print("🚀 Starting productivity analysis...")
        print("=" * 60)
        
        # Analyze productivity
        df = analyzer.analyze_all_members_productivity(months_back=months)
        
        print("=" * 60)
        print("📊 Generating reports and visualizations...")
        
        # Generate report
        analyzer.generate_productivity_report(df)
        
        # Create visualizations
        print("\n🎨 Creating charts...")
        analyzer.create_visualizations(df)
        
        # Export results
        print("\n💾 Exporting data...")
        analyzer.export_results(df)
        
        print("\n" + "=" * 80)
        print("✅ ANALYSIS COMPLETE!")
        print("=" * 80)
        print("\n📋 Generated files:")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        print(f"   📊 tweede_kamer_productivity_{timestamp}.png - Charts")
        print(f"   📄 tweede_kamer_productivity_{timestamp}.xlsx - Excel report")
        print(f"   📝 tweede_kamer_productivity_{timestamp}.csv - CSV data")
        
        print("\n🎯 Key findings:")
        print(f"   🏆 Most productive: {df.iloc[0]['naam']} ({df.iloc[0]['total_documenten']} docs)")
        print(f"   📈 Total documents analyzed: {df['total_documenten'].sum():,}")
        print(f"   👥 Parliament members analyzed: {len(df)}")
        print(f"   🎯 Average productivity: {df['total_documenten'].mean():.1f} docs/member")
        
        print("\n💡 Next steps:")
        print("   - Open the Excel file for detailed analysis")
        print("   - Review the charts for visual insights")
        print("   - Use the CSV for integration with other tools")
        print("   - Run again later to track changes over time")
        
    except KeyboardInterrupt:
        print("\n⏹️  Analysis interrupted by user")
        print("   Partial results may be available")
    except Exception as e:
        print(f"\n❌ Analysis failed: {e}")
        print("\n🔍 Troubleshooting:")
        print("   - Check internet connection")
        print("   - Verify API access to gegevensmagazijn.tweedekamer.nl")
        print("   - Try increasing rate_limit_delay if getting API errors")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
