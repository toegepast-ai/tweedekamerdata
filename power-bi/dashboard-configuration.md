# Power BI Dashboard Configuration

## Connection Information

### Azure Synapse Analytics Connection
- **Server**: `{your-synapse-workspace}.sql.azuresynapse.net`
- **Database**: `dwh_tweedekamer`
- **Authentication**: Azure Active Directory
- **Driver**: SQL Server Native Client 11.0

### Main Data Sources

#### 1. Productivity Summary Table
```sql
SELECT * FROM dwh.vw_productivity_summary
```

**Key Columns:**
- `VolledigeNaam`: Full name of parliament member
- `Roepnaam`: First name
- `Fractielabel`: Political party
- `Geslacht`: Gender
- `TotalDocuments`: Total number of documents
- `AsAfzender`: Documents as author
- `AsEersteOndertekenaar`: Documents as first signer
- `AsMedeOndertekenaar`: Documents as co-signer

#### 2. Document Type Analysis
```sql
SELECT * FROM dwh.vw_document_type_analysis
```

#### 3. Monthly Productivity Trends
```sql
SELECT * FROM dwh.vw_monthly_productivity
```

## Recommended Visualizations

### 1. Executive Dashboard Page

#### KPI Cards
- Total Active Members
- Total Documents Produced
- Average Documents per Member
- Most Productive Member

#### Charts
1. **Top 20 Most Productive Members** (Horizontal Bar Chart)
   - X-axis: Total Documents
   - Y-axis: Member Name (Roepnaam + Fractielabel)
   - Color: By Party

2. **Productivity by Political Party** (Clustered Column Chart)
   - X-axis: Fractielabel
   - Y-axis: Count of Members, Average Documents
   - Legend: Metrics

3. **Gender Distribution Analysis** (Donut Chart)
   - Values: Count of Members
   - Legend: Geslacht
   - Secondary metrics: Average productivity by gender

### 2. Detailed Analysis Page

#### Charts
1. **Document Role Distribution** (Stacked Bar Chart)
   - X-axis: Fractielabel
   - Y-axis: Count
   - Stack: AsAfzender, AsEersteOndertekenaar, AsMedeOndertekenaar

2. **Productivity Distribution** (Histogram)
   - X-axis: TotalDocuments (binned)
   - Y-axis: Count of Members

3. **Party Performance Matrix** (Table)
   - Rows: Fractielabel
   - Columns: Member Count, Total Docs, Avg per Member

### 3. Trends Analysis Page

#### Time-based Charts
1. **Monthly Productivity Trend** (Line Chart)
   - X-axis: Month-Year
   - Y-axis: Document Count
   - Lines: By major parties

2. **Document Type Trends** (Stacked Area Chart)
   - X-axis: Time period
   - Y-axis: Document count
   - Stack: Document types

## DAX Measures

### Basic Measures
```dax
Total Members = COUNTROWS(productivity_summary)

Total Documents = SUM(productivity_summary[TotalDocuments])

Average Productivity = AVERAGE(productivity_summary[TotalDocuments])

Most Productive Member = 
CALCULATE(
    MAX(productivity_summary[VolledigeNaam]),
    FILTER(
        productivity_summary,
        productivity_summary[TotalDocuments] = MAX(productivity_summary[TotalDocuments])
    )
)
```

### Advanced Measures
```dax
Productivity Rank = 
RANKX(
    ALL(productivity_summary),
    productivity_summary[TotalDocuments],
    ,
    DESC
)

Above Average Members = 
CALCULATE(
    COUNTROWS(productivity_summary),
    FILTER(
        productivity_summary,
        productivity_summary[TotalDocuments] > [Average Productivity]
    )
)

Party Market Share = 
DIVIDE(
    SUM(productivity_summary[TotalDocuments]),
    CALCULATE(
        SUM(productivity_summary[TotalDocuments]),
        ALL(productivity_summary[Fractielabel])
    )
)
```

## Filters and Slicers

### Recommended Slicers
1. **Political Party** (Fractielabel)
   - Multi-select dropdown
   - Include "Select All" option

2. **Gender** (Geslacht)
   - Single-select buttons

3. **Productivity Range**
   - Slider for TotalDocuments
   - Range: 0 to MAX(TotalDocuments)

4. **Document Role Type**
   - Checkboxes for different roles
   - Options: Author, First Signer, Co-signer

## Color Schemes

### Party Colors (Suggested)
- VVD: Blue (#0066CC)
- PVV: Orange (#FF6600)
- CDA: Green (#00AA44)
- D66: Light Blue (#66CCFF)
- GL: Dark Green (#006633)
- SP: Red (#CC0000)
- PvdA: Red (#FF3333)
- CU: Blue (#0033AA)
- Others: Gray (#888888)

### General Color Palette
- Primary: #1f4e79 (Dark Blue)
- Secondary: #ff7b00 (Orange)
- Accent: #70ad47 (Green)
- Background: #f2f2f2 (Light Gray)
- Text: #333333 (Dark Gray)

## Data Refresh Schedule

### Recommended Refresh Frequency
- **Development**: Manual refresh
- **Production**: Daily at 6:00 AM CET
- **Emergency**: On-demand refresh capability

### Refresh Dependencies
1. Tweede Kamer API data extraction
2. Azure Data Factory pipeline execution
3. Synapse Analytics data warehouse update
4. Power BI dataset refresh

## Performance Optimization

### Dataset Optimization
1. Use DirectQuery for real-time data
2. Create aggregated tables for common calculations
3. Implement row-level security if needed
4. Remove unnecessary columns from model

### Visual Optimization
1. Limit initial load to top 50 records
2. Use show items with no data sparingly
3. Implement drill-through for detailed analysis
4. Cache frequently used calculations

## Deployment Steps

1. **Development Environment**
   - Connect Power BI Desktop to Synapse
   - Build and test dashboard
   - Validate data accuracy

2. **Testing Environment**
   - Deploy to Power BI Service workspace
   - Configure scheduled refresh
   - Test with different user roles

3. **Production Environment**
   - Deploy to production workspace
   - Configure security and access
   - Set up monitoring and alerts

## Security Considerations

### Access Control
- Read-only access for most users
- Admin access for data team
- Row-level security by department if needed

### Data Privacy
- No personal sensitive information displayed
- Public parliament data only
- Comply with GDPR requirements

## Troubleshooting

### Common Issues
1. **Connection Failures**
   - Check Synapse firewall rules
   - Verify credentials and permissions
   - Test network connectivity

2. **Data Refresh Errors**
   - Monitor Data Factory pipeline logs
   - Check Synapse workspace status
   - Validate API availability

3. **Performance Issues**
   - Review query execution plans
   - Check data model complexity
   - Monitor resource usage

## Support Contacts

- **Data Engineering Team**: data-team@organization.com
- **Power BI Admin**: powerbi-admin@organization.com
- **Azure Support**: azure-support@organization.com
