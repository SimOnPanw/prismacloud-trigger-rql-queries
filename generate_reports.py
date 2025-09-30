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


def execute_rql_config_query(base_url: str, token: str, search_id: str) -> List[Dict[str, Any]]:
    """
    Execute an RQL config query and retrieve all results using pagination.
    
    Args:
        base_url: The base URL for the Prisma Cloud API
        token: Authentication token for API access
        search_id: The Search ID in Prisma Cloud
        
    Returns:
        List of all items from the query results
    """
    url = f"https://{base_url}/search/api/v2/config/{search_id}"
    headers = {
        "content-type": "application/json; charset=UTF-8",
        "Authorization": f"Bearer {token}"
    }
    
    all_items = []
    next_page_token = None
    page_count = 0
    
    while True:
        page_count += 1
        logger.info(f"Fetching page {page_count} of results...")
        
        # Prepare request body
        payload = {
            "limit": 1000,  # Maximum items per page
            "withResourceJson": True,
            "startTime": 0,
            "sort": [
                {
                    "field": "id",
                    "direction": "asc"
                }
            ]
        }
        
        # Add nextPageToken if we have one from previous iteration
        if next_page_token:
            payload["nextPageToken"] = next_page_token
        
        try:
            response = requests.post(url, headers=headers, data=json.dumps(payload))
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            logger.error(f"Error executing RQL config query: {e}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Response status: {e.response.status_code}")
                logger.error(f"Response body: {e.response.text}")
            break
        
        try:
            response_data = response.json()
        except ValueError:
            logger.error("Unable to parse JSON response")
            break
        
        # Extract items from this page
        items = response_data.get("items", [])
        all_items.extend(items)
        logger.info(f"Retrieved {len(items)} items (total so far: {len(all_items)})")
        
        # Check if there's a next page
        next_page_token = response_data.get("nextPageToken")
        if not next_page_token:
            logger.info("No more pages to fetch")
            break
    
    logger.info(f"Total items retrieved: {len(all_items)}")
    return all_items


def main() -> None:
    parser = argparse.ArgumentParser(description='Prisma Cloud RQL Config Query Reporting')
    parser.add_argument(
        "--id",
        required=True,
        help="Search ID in Prisma Cloud for the RQL config query to execute."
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

    if args.debug:
        logger.debug("======================= DEBUG MODE =======================")

    load_dotenv()

    url = os.environ.get("PRISMA_API_URL")
    identity = os.environ.get("PRISMA_ACCESS_KEY")
    secret = os.environ.get("PRISMA_SECRET_KEY")

    logger.info(f"======================= Prisma Cloud API URL: {url} =======================")

    if not url or not identity or not secret:
        logger.error("PRISMA_API_URL, PRISMA_ACCESS_KEY, and PRISMA_SECRET_KEY environment variables are not set.")
        sys.exit(1)

    # Login to SaaS
    token = login_saas(url, identity, secret)
    if token is None:
        logger.error("Unable to authenticate with SaaS API.")
        sys.exit(1)

    logger.info("Successfully authenticated with Prisma Cloud")

    # Execute RQL config query
    logger.info(f"Executing RQL config query with search ID: {args.id}")
    items = execute_rql_config_query(url, token, args.id)
    
    if not items:
        logger.warning("No items returned from query")
        sys.exit(0)
    
    # Generate CSV filename with timestamp
    execution_time = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_filename = f"rql_results_{args.id}_{execution_time}.csv"
    
    logger.info(f"Writing results to {csv_filename}")
    
    # Write results to CSV
    with open(csv_filename, "w", newline="", encoding="utf-8") as csvfile:
        # Define CSV columns based on the expected response structure
        fieldnames = [
            "execution_time",
            "rrn",
            "stateId",
            "assetId",
            "id",
            "name",
            "accountId",
            "accountName",
            "cloudType",
            "regionId",
            "regionName",
            "service",
            "resourceType",
            "insertTs",
            "createdTs",
            "deleted",
            "hasNetwork",
            "hasExternalFinding",
            "hasExternalIntegration",
            "allowDrillDown",
            "hasExtFindingRiskFactors",
            "resourceConfigJsonAvailable",
            "resourceTypeId"
        ]
        
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames, extrasaction='ignore')
        writer.writeheader()
        
        # Write each item with execution timestamp
        for item in items:
            # Add execution timestamp to each row
            item["execution_time"] = execution_time
            writer.writerow(item)
    
    logger.info(f"Successfully wrote {len(items)} items to {csv_filename}")
    logger.info("======================= END =======================")


if __name__ == "__main__":
    main()
