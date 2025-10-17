__author__ = "Simon Melotte"

import os
import sys
import json
import requests
import argparse
import logging
import csv
from datetime import datetime
from dotenv import load_dotenv
from typing import Optional, List, Dict, Any

logger = logging.getLogger()


def login_saas(base_url: str, access_key: str, secret_key: str) -> Optional[str]:
    """
    Log in to Prisma Cloud SaaS to get a session token.
    
    Args:
        base_url: The base URL for the Prisma Cloud API
        access_key: The access key for authentication
        secret_key: The secret key for authentication
        
    Returns:
        The session token or None if authentication fails
    """
    url = f"https://{base_url}/login"
    payload = json.dumps({"username": access_key, "password": secret_key})
    headers = {"content-type": "application/json; charset=UTF-8"}
    try:
        response = requests.post(url, headers=headers, data=payload)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        logger.error(f"Error in login_saas: {e}")
        return None

    return response.json().get("token")


def get_compliance_standards(base_url: str, token: str) -> List[Dict[str, Any]]:
    """
    Get all compliance standards from Prisma Cloud.
    
    Args:
        base_url: The base URL for the Prisma Cloud API
        token: Authentication token for API access
        
    Returns:
        List of compliance standards
    """
    url = f"https://{base_url}/compliance"
    headers = {
        "content-type": "application/json; charset=UTF-8",
        "x-redlock-auth": token
    }
    
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logger.error(f"Error getting compliance standards: {e}")
        if hasattr(e, 'response') and e.response is not None:
            logger.error(f"Response status: {e.response.status_code}")
            logger.error(f"Response body: {e.response.text}")
        return []


def find_compliance_standard(base_url: str, token: str, framework_name: str) -> Optional[Dict[str, Any]]:
    """
    Find a compliance standard by name.
    
    Args:
        base_url: The base URL for the Prisma Cloud API
        token: Authentication token for API access
        framework_name: Name of the compliance framework to search for
        
    Returns:
        Compliance standard dict or None if not found
    """
    standards = get_compliance_standards(base_url, token)
    
    for standard in standards:
        if standard.get("name", "").lower() == framework_name.lower():
            return standard
    
    # If exact match not found, try partial match
    for standard in standards:
        if framework_name.lower() in standard.get("name", "").lower():
            logger.warning(f"Exact match not found. Using partial match: {standard.get('name')}")
            return standard
    
    return None


def get_all_policies_for_compliance(base_url: str, token: str, compliance_standard_name: str) -> List[Dict[str, Any]]:
    """
    Get all policies associated with a compliance standard.
    
    Args:
        base_url: The base URL for the Prisma Cloud API
        token: Authentication token for API access
        compliance_standard_name: Name of the compliance standard
        
    Returns:
        List of all policies for the compliance standard
    """
    url = f"https://{base_url}/policy"
    headers = {
        "content-type": "application/json; charset=UTF-8",
        "x-redlock-auth": token
    }
    
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        all_policies = response.json()
        
        # Filter policies by compliance standard client-side
        filtered_policies = []
        for policy in all_policies:
            compliance_metadata = policy.get("complianceMetadata", [])
            for metadata in compliance_metadata:
                if metadata.get("standardName", "").lower() == compliance_standard_name.lower():
                    filtered_policies.append(policy)
                    break  # Only add the policy once even if it matches multiple sections
        
        return filtered_policies
    except requests.exceptions.RequestException as e:
        logger.error(f"Error getting policies for compliance standard: {e}")
        if hasattr(e, 'response') and e.response is not None:
            logger.error(f"Response status: {e.response.status_code}")
            logger.error(f"Response body: {e.response.text}")
        return []


def get_compliance_requirements(base_url: str, token: str, compliance_id: str) -> List[Dict[str, Any]]:
    """
    Get all requirements for a compliance standard.
    
    Args:
        base_url: The base URL for the Prisma Cloud API
        token: Authentication token for API access
        compliance_id: ID of the compliance standard
        
    Returns:
        List of compliance requirements
    """
    url = f"https://{base_url}/compliance/{compliance_id}/requirement"
    headers = {
        "content-type": "application/json; charset=UTF-8",
        "x-redlock-auth": token
    }
    
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logger.error(f"Error getting compliance requirements: {e}")
        if hasattr(e, 'response') and e.response is not None:
            logger.error(f"Response status: {e.response.status_code}")
            logger.error(f"Response body: {e.response.text}")
        return []


def get_requirement_sections(base_url: str, token: str, requirement_id: str) -> List[Dict[str, Any]]:
    """
    Get all sections for a compliance requirement.
    
    Args:
        base_url: The base URL for the Prisma Cloud API
        token: Authentication token for API access
        requirement_id: ID of the compliance requirement
        
    Returns:
        List of sections
    """
    url = f"https://{base_url}/compliance/{requirement_id}/section"
    headers = {
        "content-type": "application/json; charset=UTF-8",
        "x-redlock-auth": token
    }
    
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logger.error(f"Error getting requirement sections: {e}")
        if hasattr(e, 'response') and e.response is not None:
            logger.error(f"Response status: {e.response.status_code}")
            logger.error(f"Response body: {e.response.text}")
        return []


def get_alerts_for_resource_lists(base_url: str, token: str, compliance_standard: str, resource_list_names: List[str]) -> List[Dict[str, Any]]:
    """
    Fetch all alerts for a given compliance standard filtered by resource list names.
    
    Args:
        base_url: The base URL for the Prisma Cloud API
        token: Authentication token for API access
        compliance_standard: Name of the compliance standard
        resource_list_names: List of resource list names to filter by
        
    Returns:
        List of all alerts
    """
    url = f"https://{base_url}/v2/alert"
    headers = {
        "content-type": "application/json; charset=UTF-8",
        "x-redlock-auth": token
    }
    
    all_alerts = []
    page_token = None
    page_count = 0
    
    logger.info(f"Fetching alerts for compliance standard '{compliance_standard}' filtered by {len(resource_list_names)} resource list(s)")
    
    while True:
        page_count += 1
        logger.info(f"Fetching alerts page {page_count}...")
        
        # Build base filters
        filters = [
            {
                "name": "alert.status",
                "operator": "=",
                "value": "open"
            },
            {
                "name": "timeRange.type",
                "operator": "=",
                "value": "ALERT_OPENED"
            },
            {
                "name": "policy.complianceStandard",
                "operator": "=",
                "value": compliance_standard
            }
        ]
        
        # Add resourceList.tag filter with resource list names
        for rl_name in resource_list_names:
            filters.append({
                "name": "resourceList.tag",
                "operator": "=",
                "value": rl_name
            })
        
        payload = {
            "filters": filters,
            "timeRange": {
                "type": "to_now",
                "value": "epoch"
            },
            "sortBy": ["id:desc"]
        }
        
        if page_token:
            payload["pageToken"] = page_token
        
        try:
            response = requests.post(url, headers=headers, data=json.dumps(payload))
            response.raise_for_status()
            data = response.json()
            
            items = data.get("items", [])
            all_alerts.extend(items)
            logger.info(f"Retrieved {len(items)} alerts (total: {len(all_alerts)})")
            
            # Check if there are more pages
            page_token = data.get("nextPageToken")
            if not page_token or len(items) == 0:
                break
                
        except requests.exceptions.HTTPError as e:
            logger.error(f"HTTP error fetching alerts: {e}")
            logger.error(f"Response: {e.response.text if e.response else 'No response'}")
            raise
        except Exception as e:
            logger.error(f"Error fetching alerts: {e}")
            raise
    
    return all_alerts


def main() -> None:
    parser = argparse.ArgumentParser(
        description='Generate Prisma Cloud compliance report filtered by framework and resource list'
    )
    parser.add_argument(
        "--framework",
        required=True,
        help="Compliance framework name (e.g., 'PCI DSS v4.0', 'CIS AWS Benchmark')"
    )
    parser.add_argument(
        "--resource-list",
        required=True,
        action='append',
        help="Resource list name (e.g., 'my-resource-list'). Can be specified multiple times."
    )
    parser.add_argument("--debug", action="store_true", help="Enable debug logging.")
    args = parser.parse_args()

    if args.debug:
        logging_level = logging.DEBUG
    else:
        logging_level = logging.INFO

    logging.basicConfig(
        level=logging_level,
        format="%(asctime)s - %(levelname)s - %(message)s",
        filename="app.log",
        filemode="a"
    )

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging_level)
    console_handler.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(message)s"))
    logger.addHandler(console_handler)

    logger.info("======================= START =======================")
    logger.info(f"Compliance Framework: {args.framework}")
    logger.info(f"Resource Lists: {args.resource_list}")

    if args.debug:
        logger.debug("======================= DEBUG MODE ========================")

    load_dotenv()

    url = os.environ.get("PRISMA_API_URL")
    identity = os.environ.get("PRISMA_ACCESS_KEY")
    secret = os.environ.get("PRISMA_SECRET_KEY")

    logger.info(f"Prisma Cloud API URL: {url}")

    if not url or not identity or not secret:
        logger.error("PRISMA_API_URL, PRISMA_ACCESS_KEY, and PRISMA_SECRET_KEY environment variables are not set.")
        sys.exit(1)

    # Login to Prisma Cloud
    logger.info("Authenticating with Prisma Cloud...")
    token = login_saas(url, identity, secret)
    if token is None:
        logger.error("Unable to authenticate with Prisma Cloud API.")
        sys.exit(1)

    logger.info("Successfully authenticated with Prisma Cloud")

    # Find compliance standard
    logger.info(f"Looking up compliance standard: {args.framework}")
    standard = find_compliance_standard(url, token, args.framework)
    
    if not standard:
        logger.error(f"Compliance standard '{args.framework}' not found")
        logger.info("Fetching available compliance standards...")
        standards = get_compliance_standards(url, token)
        if standards:
            logger.info("Available compliance standards:")
            for s in standards:
                logger.info(f"  - {s.get('name')}")
        sys.exit(1)
    
    standard_name = standard.get("name")
    standard_id = standard.get("id")
    logger.info(f"Found compliance standard: {standard_name} (ID: {standard_id})")

    # Get ALL policies for the compliance standard (not just ones with alerts)
    logger.info("Fetching all policies for compliance standard...")
    all_policies = get_all_policies_for_compliance(url, token, standard_name)
    logger.info(f"Retrieved {len(all_policies)} total policies for {standard_name}")
    
    # Get all alerts filtered by resource list names
    logger.info("Fetching alerts for compliance standard using resourceList.tag filter...")
    all_alerts = get_alerts_for_resource_lists(url, token, standard_name, args.resource_list)
    
    logger.info(f"Retrieved {len(all_alerts)} total alerts")

    # Create a mapping of policies with alerts
    policy_alerts_map = {}
    for alert in all_alerts:
        policy_id = alert.get("policy", {}).get("policyId")
        if policy_id:
            if policy_id not in policy_alerts_map:
                policy_alerts_map[policy_id] = []
            policy_alerts_map[policy_id].append(alert)
    
    logger.info(f"Policies with alerts: {len(policy_alerts_map)}")
    logger.info(f"Policies without alerts (compliant): {len(all_policies) - len(policy_alerts_map)}")

    # Get compliance requirements
    logger.info("Fetching compliance requirements...")
    requirements = get_compliance_requirements(url, token, standard_id)
    logger.info(f"Retrieved {len(requirements)} requirements")
    
    # Build requirement and section mapping
    logger.info("Fetching sections for each requirement...")
    requirement_map = {}
    section_map = {}
    for req in requirements:
        req_id = req.get("id")
        requirement_map[req_id] = req
        
        # Get sections for this requirement
        sections = get_requirement_sections(url, token, req_id)
        for section in sections:
            section_id = section.get("id")
            section_map[section_id] = {
                "section": section,
                "requirement": req
            }
    logger.info(f"Retrieved sections for {len(section_map)} total sections")

    # Generate CSV filename with timestamp
    execution_time = datetime.now().strftime("%Y%m%d_%H%M%S")
    # Sanitize framework name for filename
    safe_framework_name = "".join(c if c.isalnum() or c in ('-', '_') else '_' for c in args.framework)
    csv_filename = f"compliance_report_{safe_framework_name}_{execution_time}.csv"
    
    logger.info(f"Writing results to {csv_filename}")
    
    # Write results to CSV
    with open(csv_filename, "w", newline="", encoding="utf-8") as csvfile:
        fieldnames = [
            "execution_time",
            "compliance_standard",
            "requirement_id",
            "requirement_name",
            "requirement_description",
            "section_id",
            "section_description",
            "section_requirement_name",
            "resource_list_filter",
            "policy_id",
            "policy_name",
            "policy_severity",
            "policy_type",
            "policy_enabled",
            "policy_description",
            "policy_remediable",
            "alert_count",
            "alert_ids",
            "alert_resources",
            "alert_statuses"
        ]
        
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames, extrasaction='ignore')
        writer.writeheader()
        
        # Write each policy with its associated alerts (including policies with 0 alerts)
        for policy in all_policies:
            policy_id = policy.get("policyId")
            policy_alerts = policy_alerts_map.get(policy_id, [])
            
            # Collect alert information
            alert_ids = [alert.get("id", "") for alert in policy_alerts]
            alert_resources = [alert.get("resource", {}).get("name", "") for alert in policy_alerts]
            alert_statuses = [alert.get("status", "") for alert in policy_alerts]
            
            # Extract compliance metadata (requirements and sections)
            compliance_metadata = policy.get("complianceMetadata", [])
            
            # Filter metadata for current compliance standard
            relevant_metadata = []
            for metadata in compliance_metadata:
                # Try exact match first
                if metadata.get("standardName") == standard_name:
                    relevant_metadata.append(metadata)
                # Also try case-insensitive match
                elif metadata.get("standardName", "").lower() == standard_name.lower():
                    relevant_metadata.append(metadata)
            
            # If no compliance metadata, write one row with empty requirement/section
            if not relevant_metadata:
                row = {
                    "execution_time": execution_time,
                    "compliance_standard": standard_name,
                    "requirement_id": "",
                    "requirement_name": "",
                    "requirement_description": "",
                    "section_id": "",
                    "section_description": "",
                    "section_requirement_name": "",
                    "resource_list_filter": "|".join(args.resource_list),
                    "policy_id": policy_id,
                    "policy_name": policy.get("name", ""),
                    "policy_severity": policy.get("severity", ""),
                    "policy_type": policy.get("policyType", ""),
                    "policy_enabled": policy.get("enabled", False),
                    "policy_description": policy.get("description", ""),
                    "policy_remediable": policy.get("remediable", False),
                    "alert_count": len(policy_alerts),
                    "alert_ids": "|".join(alert_ids) if alert_ids else "",
                    "alert_resources": "|".join(alert_resources) if alert_resources else "",
                    "alert_statuses": "|".join(alert_statuses) if alert_statuses else ""
                }
                writer.writerow(row)
            else:
                # Write one row per requirement/section mapping
                for metadata in relevant_metadata:
                    # The metadata already contains all the requirement and section info we need
                    row = {
                        "execution_time": execution_time,
                        "compliance_standard": standard_name,
                        "requirement_id": metadata.get("requirementId", ""),
                        "requirement_name": metadata.get("requirementName", ""),
                        "requirement_description": metadata.get("standardDescription", ""),
                        "section_id": metadata.get("sectionId", ""),
                        "section_description": metadata.get("sectionDescription", ""),
                        "section_requirement_name": metadata.get("requirementName", ""),
                        "resource_list_filter": "|".join(args.resource_list),
                        "policy_id": policy_id,
                        "policy_name": policy.get("name", ""),
                        "policy_severity": policy.get("severity", ""),
                        "policy_type": policy.get("policyType", ""),
                        "policy_enabled": policy.get("enabled", False),
                        "policy_description": policy.get("description", ""),
                        "policy_remediable": policy.get("remediable", False),
                        "alert_count": len(policy_alerts),
                        "alert_ids": "|".join(alert_ids) if alert_ids else "",
                        "alert_resources": "|".join(alert_resources) if alert_resources else "",
                        "alert_statuses": "|".join(alert_statuses) if alert_statuses else ""
                    }
                    writer.writerow(row)
    
    logger.info(f"Successfully wrote {len(all_policies)} policies to {csv_filename}")
    logger.info(f"Total alerts across all policies: {len(all_alerts)}")
    logger.info(f"Policies with alerts: {len(policy_alerts_map)}")
    logger.info(f"Policies without alerts (compliant): {len(all_policies) - len(policy_alerts_map)}")
    logger.info("======================= END =======================")


if __name__ == "__main__":
    main()
