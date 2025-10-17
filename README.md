# Prisma Cloud Reporting Tools

This repository contains Python scripts for generating various reports from **Prisma Cloud**:

1. **RQL Config Query Reporting** (`generate_reports.py`) - Execute RQL config queries and export results to CSV with timestamps
2. **Compliance Reporting** (`generate_compliance_report.py`) - Generate detailed compliance reports filtered by framework and resource lists

## Environment Configuration

Both scripts use the following environment variables to authenticate with Prisma Cloud:
- `PRISMA_API_URL` (e.g., `api.eu.prismacloud.io`)
- `PRISMA_ACCESS_KEY`  
- `PRISMA_SECRET_KEY`  

These can be specified directly in your environment or via a `.env` file (recommended).

## Requirements

Install the required packages:

```bash
pip install requests python-dotenv
```

Or use the existing `requirements.txt`:
```bash
pip install -r requirements.txt
```

## Setup

### Set environment variables

Either export them manually:
```bash
export PRISMA_API_URL="api.eu.prismacloud.io"
export PRISMA_ACCESS_KEY="your-access-key"
export PRISMA_SECRET_KEY="your-secret-key"
```

Or create a `.env` file in the same directory (recommended):
```dotenv
PRISMA_API_URL=api.eu.prismacloud.io
PRISMA_ACCESS_KEY=your-access-key
PRISMA_SECRET_KEY=your-secret-key
```

---

## Tool 1: RQL Config Query Reporting

### Overview

Execute saved RQL config queries and export results to timestamped CSV files for trend analysis.

### Features

- **RQL Config Query Execution** - Execute saved RQL queries using their Search ID
- **Automatic Pagination** - Handles pagination to retrieve all results
- **Timestamped CSV Output** - Tracks resource configurations over time
- **Trend Analysis** - Run periodically to monitor configuration changes

### Get your Search ID from Prisma Cloud

1. Log into Prisma Cloud
2. Navigate to **Investigate** 
3. Create or open a saved RQL config query
4. The Search ID will be in the URL or can be found in the saved search details

### Usage

```bash
python generate_reports.py --id <your-search-id>
```

**Example:**
```bash
python generate_reports.py --id 7a322a60-9f2f-4752-bfd2-6a13a1b4de32
```

**With debug logging:**
```bash
python generate_reports.py --id <your-search-id> --debug
```

### Output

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

---

## Tool 2: Compliance Reporting

### Overview

Generate comprehensive compliance reports for specific frameworks, filtered by resource lists. The script retrieves all policies associated with a compliance standard and maps them to open alerts for resources in specified resource lists.

> **Important Note:** The API key you use needs to have **System Admin** permissions for the script to work properly.

### Features

- **Compliance Framework Support** - Query any compliance standard available in Prisma Cloud (e.g., PCI DSS v4.0, CIS AWS Benchmark, SOC 2, GDPR)
- **Resource List Filtering** - Filter alerts by one or more resource lists to focus on specific environments or applications
- **Complete Policy Coverage** - Includes ALL policies from the compliance standard, not just those with alerts
- **Alert Mapping** - Maps policies to their associated open alerts with full details
- **Compliance Hierarchy** - Captures requirements, sections, and their relationships to policies
- **Detailed CSV Output** - Comprehensive report with policy details, alert counts, and compliance metadata

### Usage

Basic command:
```bash
python generate_compliance_report.py --framework "FRAMEWORK_NAME" --resource-list "RESOURCE_LIST_NAME"
```

**Example with single resource list:**
```bash
python generate_compliance_report.py --framework "PCI DSS v4.0" --resource-list "production-env"
```

**Example with multiple resource lists:**
```bash
python generate_compliance_report.py \
  --framework "CIS Amazon Web Services Foundations Benchmark v3.0.0" \
  --resource-list "prod-webapp-resources" \
  --resource-list "prod-database-resources"
```

**With debug logging:**
```bash
python generate_compliance_report.py --framework "PCI DSS v4.0" --resource-list "production-env" --debug
```

### Arguments

- `--framework` (required) - Compliance framework name. Must match a compliance standard in Prisma Cloud. The script will suggest available standards if an exact match is not found.
- `--resource-list` (required) - Resource list name to filter alerts. Can be specified multiple times to include multiple resource lists.
- `--debug` (optional) - Enable debug logging for troubleshooting.

### Finding Available Compliance Standards

To see available compliance standards in your Prisma Cloud tenant:

1. Log into Prisma Cloud
2. Navigate to **Compliance > Overview**
3. View the list of available standards

Common framework names:
- `PCI DSS v4.0`
- `CIS Amazon Web Services Foundations Benchmark v3.0.0`
- `SOC 2`
- `GDPR`
- `HIPAA`
- `NIST CSF v1.1`

If you're unsure of the exact name, run the script with an approximate name and it will show available standards if no match is found.

### Output

The script generates a CSV file with the format:
```
compliance_report_{framework}_{timestamp}.csv
```

**Example:**
```
compliance_report_PCI_DSS_v4_0_20250117_150312.csv
```

### CSV Structure

The compliance report includes the following columns:

**Execution Metadata:**
- `execution_time` - Timestamp when the report was generated
- `compliance_standard` - Name of the compliance framework
- `resource_list_filter` - Resource list(s) used for filtering

**Compliance Hierarchy:**
- `requirement_id` - ID of the compliance requirement
- `requirement_name` - Name of the compliance requirement
- `requirement_description` - Description of the requirement
- `section_id` - ID of the compliance section
- `section_description` - Description of the section
- `section_requirement_name` - Requirement name associated with the section

**Policy Information:**
- `policy_id` - Unique policy ID
- `policy_name` - Policy name
- `policy_severity` - Severity level (critical, high, medium, low, informational)
- `policy_type` - Policy type (config, network, audit_event, data, iam)
- `policy_enabled` - Whether the policy is enabled (true/false)
- `policy_description` - Detailed policy description
- `policy_remediable` - Whether automatic remediation is available (true/false)

**Alert Information:**
- `alert_count` - Number of open alerts for this policy (0 indicates compliance)
- `alert_ids` - Pipe-separated list of alert IDs
- `alert_resources` - Pipe-separated list of affected resource names
- `alert_statuses` - Pipe-separated list of alert statuses

### Interpreting Results

- **Policies with `alert_count = 0`** indicate compliant controls for the specified resource lists
- **Policies with `alert_count > 0`** indicate violations that require attention
- Multiple rows per policy may appear if the policy maps to multiple compliance requirements/sections
- Policies without compliance metadata will have empty requirement/section fields

### Use Case Examples

**1. Environment-Specific Compliance Check:**
```bash
python generate_compliance_report.py --framework "PCI DSS v4.0" --resource-list "payment-processing-env"
```
Generate a PCI compliance report for your payment processing environment only.

**2. Multi-Environment Compliance:**
```bash
python generate_compliance_report.py \
  --framework "SOC 2" \
  --resource-list "production" \
  --resource-list "staging"
```
Check SOC 2 compliance across both production and staging environments.

**3. Audit Preparation:**
```bash
python generate_compliance_report.py --framework "HIPAA" --resource-list "healthcare-app-resources"
```
Generate a comprehensive HIPAA compliance report for audit documentation.

**4. Compliance Drift Monitoring:**

Run the script periodically via cron job to track compliance posture over time:
```bash
# Run weekly on Monday at 8 AM
0 8 * * 1 cd /path/to/script && python generate_compliance_report.py --framework "PCI DSS v4.0" --resource-list "prod-env"
```

Import the generated CSV files into your analysis tool to:
- Track compliance trends over time
- Identify new violations
- Monitor remediation progress
- Generate executive compliance dashboards