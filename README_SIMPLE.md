# Tweede Kamer Productivity Analyzer (Simple Version)

A lightweight Python tool to analyze Dutch Parliament member productivity using direct API calls - **no cloud storage required!**

## 🎯 What It Does

This tool analyzes how productive parliament members ("kamerleden") are by counting their document production over the last 12 months, including:

- **Individual productivity rankings** - who produces the most documents
- **Party-level statistics** - which political parties are most active
- **Document type analysis** - what kinds of documents are being produced
- **Visual charts and graphs** - for presentations and reports
- **Excel exports** - for further analysis

## 🚀 Quick Start

1. **Install Python dependencies:**
```bash
pip install -r requirements_simple.txt
```

2. **Run the analyzer:**
```bash
python simple_productivity_analyzer.py
```

3. **Wait for results** (takes 2-5 minutes depending on API speed)

4. **Review outputs:**
   - Console report with rankings and statistics
   - PNG charts showing productivity visualizations
   - Excel file with detailed data for further analysis
   - CSV file for importing into other tools

## 📊 Sample Output

```
📊 TWEEDE KAMER PRODUCTIVITY REPORT
================================================================================

🏆 TOP 10 MOST PRODUCTIVE MEMBERS:
--------------------------------------------------
 1. Jan Janssen                    VVD      127 docs (10.6/month)
 2. Marie de Vries                 D66       98 docs (8.2/month)
 3. Piet van Dam                   PVV       87 docs (7.3/month)
 ...

🏛️  PRODUCTIVITY BY POLITICAL PARTY:
--------------------------------------------------
VVD      34 members |  892 total | 26.2 avg/member |  2.2 docs/month
PVV      17 members |  445 total | 26.2 avg/member |  2.2 docs/month
...
```

## 🎨 Generated Visualizations

The tool creates four charts:
1. **Top 20 Individual Productivity** - bar chart of most productive members
2. **Total Documents by Party** - which parties produce the most documents
3. **Productivity Distribution** - histogram showing the spread of productivity
4. **Average Productivity per Party Member** - efficiency per party member

## 📁 Files Generated

- `tweede_kamer_productivity_YYYYMMDD_HHMMSS.png` - Visualization charts
- `tweede_kamer_productivity_YYYYMMDD_HHMMSS.xlsx` - Detailed Excel report
- `tweede_kamer_productivity_YYYYMMDD_HHMMSS.csv` - CSV data for import

## ⚙️ Customization

You can modify the analyzer by editing `simple_productivity_analyzer.py`:

- **Change time period:** Modify `months_back` parameter (default: 12 months)
- **Adjust rate limiting:** Change `rate_limit_delay` (default: 0.5 seconds between API calls)
- **Filter document types:** Add filters in the `get_member_document_count` method
- **Add more metrics:** Extend the analysis with voting records, committee participation, etc.

## 🔄 Regular Updates

Run this tool monthly or quarterly to track productivity trends over time:

```bash
# Create a scheduled job (Linux/Mac)
echo "0 0 1 * * cd /path/to/tweedekamerdata && python simple_productivity_analyzer.py" | crontab -
```

## 🆚 Simple vs Cloud Version

| Feature | Simple Version ✅ | Cloud Version |
|---------|------------------|---------------|
| **Setup Time** | 2 minutes | 2+ hours |
| **Infrastructure** | None needed | Azure subscription required |
| **Cost** | Free | €50-200/month |
| **Data Storage** | None (API only) | Full document archive |
| **Real-time Updates** | Manual run | Automated pipelines |
| **Advanced Analytics** | Basic stats | ML insights, trends |
| **Historical Data** | Last 12 months | Full parliamentary history |

## 💡 Use Cases

Perfect for:
- **Journalists** tracking parliamentary activity
- **Political researchers** analyzing productivity
- **Citizens** wanting transparency into parliament work
- **Quick insights** without infrastructure setup
- **Proof of concept** before building larger systems

## 🔗 Data Source

Data comes directly from the [Tweede Kamer Open Data API](https://opendata.tweedekamer.nl/documentatie/odata-api):
- Real-time access to parliamentary data
- No data storage or privacy concerns
- Always up-to-date information
- Rate-limited to be respectful of the API

## 🛠️ Troubleshooting

**Common issues:**

1. **Slow performance:** Increase `rate_limit_delay` if getting API errors
2. **Missing data:** Some members might have incomplete records
3. **Charts not showing:** Make sure you have matplotlib installed and a display available

**API limits:**
- Be respectful with API calls (current rate: 2 calls/second)
- The tool automatically handles rate limiting
- Large time periods will take longer to process

## 📈 Future Enhancements

Easy additions you could make:
- Add voting record analysis
- Include committee membership data
- Track document types over time
- Add comparison between parliamentary terms
- Create web dashboard interface

---

**Ready to analyze parliament productivity in 2 minutes instead of 2 hours? Run the simple analyzer!** 🚀
