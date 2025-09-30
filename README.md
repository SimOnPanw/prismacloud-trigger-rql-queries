# Prisma Cloud RQL Config Query Reporting

This repository contains a Python script that executes RQL (Resource Query Language) config queries in **Prisma Cloud** and exports the results to CSV files with timestamps. This allows you to track resource configurations over time and identify trends.

## Features

1. **RQL Config Query Execution**  
   Execute saved RQL config queries using their Search ID from Prisma Cloud.

2. **Automatic Pagination**  
   The script automatically handles pagination using `nextPageToken` to retrieve all results from large queries.

3. **Timestamped CSV Output**  
   Each execution generates a CSV file with:
   - Execution timestamp for each row
   - All resource details from the query results
   - Filename format: `rql_results_{search_id}_{timestamp}.csv`

4. **Trend Analysis**  
   By running the script periodically, you can import multiple CSV files into analysis tools to track resource configuration changes over time.

5. **Environment Variables**  
   The script uses the following environment variables to authenticate with Prisma Cloud:
   - `PRISMA_API_URL` (e.g., `api.eu.prismacloud.io`)
   - `PRISMA_ACCESS_KEY`  
   - `PRISMA_SECRET_KEY`  

   These can be specified directly in your environment or via a `.env` file.

## Requirements

Install the required packages:

```bash
pip install requests python-dotenv
```

Or use the existing `requirements.txt`:
```bash
pip install -r requirements.txt
```

## Usage

### 1. Set environment variables

Either export them manually:
```bash
export PRISMA_API_URL="api.eu.prismacloud.io"
export PRISMA_ACCESS_KEY="your-access-key"
export PRISMA_SECRET_KEY="your-secret-key"
```

Or create a `.env` file in the same directory:
```dotenv
PRISMA_API_URL=api.eu.prismacloud.io
PRISMA_ACCESS_KEY=your-access-key
PRISMA_SECRET_KEY=your-secret-key
```

### 2. Get your Search ID from Prisma Cloud

1. Log into Prisma Cloud
2. Navigate to **Investigate** 
3. Create or open a saved RQL config query
4. The Search ID will be in the URL or can be found in the saved search details

### 3. Run the script

```bash
python generate_reports.py --id <your-search-id>
```

Example:
```bash
python generate_reports.py --id 7a322a60-9f2f-4752-bfd2-6a13a1b4de32
```

For debug logging:
```bash
python generate_reports.py --id <your-search-id> --debug
```

### 4. Output

The script generates a CSV file with the format:
```
rql_results_{search_id}_{timestamp}.csv
```

Example:
```
rql_results_7a322a60-9f2f-4752-bfd2-6a13a1b4de32_20250930_145317.csv
```

### CSV Structure

The CSV includes the following columns:
- `execution_time` - Timestamp when the query was executed
- `rrn` - Resource RRN
- `stateId` - State ID
- `assetId` - Asset ID
- `id` - Resource ID (e.g., ARN)
- `name` - Resource name
- `accountId` - Cloud account ID
- `accountName` - Cloud account name
- `cloudType` - Cloud provider (aws, azure, gcp)
- `regionId` - Region ID
- `regionName` - Region name
- `service` - Cloud service name
- `resourceType` - Resource type description
- `insertTs` - Insert timestamp
- `createdTs` - Creation timestamp
- `deleted` - Deletion status
- Additional metadata fields

## Use Case: Trend Analysis

Run this script periodically (e.g., via cron job) to track resource configurations over time:

```bash
# Run daily at 2 AM
0 2 * * * cd /path/to/script && python generate_reports.py --id <your-search-id>
```

Import the generated CSV files into your analysis tool to:
- Track CloudFront distributions without WAF ACLs over time
- Monitor compliance drift
- Identify configuration changes
- Generate trend reports