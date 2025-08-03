import whois
import validators
import datetime
import csv
import time
import sys
import os
import tkinter as tk
from tkinter import filedialog
import concurrent.futures

# --- Constants ---
CSV_HEADERS = ["Domain Name", "Domain Age (days)", "Company Name", "Status", "Registrar", "Expiration Date"]
NA_STRING = "N/A"
MAX_WORKERS = 10  # Adjust the number of concurrent threads as needed


def normalize_domain(domain):
    """Normalize the domain by removing http, https, www, and trailing slashes."""
    if domain.startswith("http://"):
        domain = domain[7:]
    elif domain.startswith("https://"):
        domain = domain[8:]
    if domain.startswith("www."):
        domain = domain[4:]
    return domain.rstrip('/')


def get_domain_info(domain, retries=3):
    """Retrieve domain information using WHOIS with retry logic."""
    for attempt in range(retries):
        try:
            return whois.whois(domain)
        except Exception:
            if attempt < retries - 1:
                wait_time = 5  # Increased wait time for potential rate-limiting
                time.sleep(wait_time)
            else:
                return None


def read_domains_from_file(file_path):
    """Read domain names from a text or CSV file."""
    domains = []
    # Use utf-8-sig to handle potential BOM (Byte Order Mark) in CSVs
    with open(file_path, 'r', encoding='utf-8-sig') as file:
        if file_path.endswith('.csv'):
            csv_reader = csv.reader(file)
            for row in csv_reader:
                domains.extend(row)
        else:
            domains = [line.strip() for line in file if line.strip()]
    return domains


def _parse_date(date_obj):
    """Safely parse a date object which might be a list, datetime, or None."""
    if not date_obj:
        return None, NA_STRING

    # If the date is in a list, extract the first element
    date_val = date_obj[0] if isinstance(date_obj, list) else date_obj

    if isinstance(date_val, datetime.datetime):
        return date_val, date_val.strftime('%Y-%m-%d')
    
    return None, NA_STRING


def process_single_domain(normalized_domain):
    """
    Gathers all information for a single domain and returns it as a dictionary.
    """
    domain_info = get_domain_info(normalized_domain)

    # Handle cases where domain is not registered or WHOIS lookup fails
    if not domain_info or not domain_info.creation_date:
        return {
            "Domain Name": normalized_domain, "Domain Age (days)": 0, "Company Name": NA_STRING,
            "Status": "Not Registered or WHOIS Failed", "Registrar": NA_STRING, "Expiration Date": NA_STRING,
        }

    creation_datetime, _ = _parse_date(domain_info.creation_date)
    _, expiration_str = _parse_date(domain_info.expiration_date)

    # Calculate domain age in days
    age_in_days = (datetime.datetime.now() - creation_datetime).days if creation_datetime else 0

    # Determine current status
    status = "Active"
    if expiration_str == NA_STRING:
        status = "Registered (No Expiration Date)"
    elif expiration_str < datetime.datetime.now().strftime('%Y-%m-%d'):
        status = "Expired"

    return {
        "Domain Name": normalized_domain,
        "Domain Age (days)": age_in_days,
        "Company Name": domain_info.org or NA_STRING,
        "Status": status,
        "Registrar": domain_info.registrar or NA_STRING,
        "Expiration Date": expiration_str,
    }


def get_file_path_with_gui():
    """Open a GUI file dialog to select the input file."""
    root = tk.Tk()
    root.withdraw()  # Hide the main tkinter window

    file_path = filedialog.askopenfilename(
        title="Select your .txt or .csv domain file",
        filetypes=[("Text files", "*.txt"), ("CSV files", "*.csv"), ("All files", "*.*")]
    )

    if not file_path:
        print("No file selected. Exiting.")
        sys.exit(0)
    
    return file_path

def process_and_save_domains(domains, output_file):
    """
    Processes domains concurrently and writes results to a CSV file incrementally.
    """
    # Print headers for live console output
    print("Processing domains...\n")
    header_string = " | ".join(CSV_HEADERS)
    print(header_string)
    print("-" * len(header_string))

    with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=CSV_HEADERS)
        writer.writeheader()

        with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            future_to_domain = {}
            for domain in domains:
                normalized_domain = normalize_domain(domain)
                if validators.domain(normalized_domain):
                    # Submit valid domains to be processed
                    future = executor.submit(process_single_domain, normalized_domain)
                    future_to_domain[future] = normalized_domain
                else:
                    # Handle invalid domains immediately
                    result_data = {
                        "Domain Name": normalized_domain, "Domain Age (days)": 0, "Company Name": NA_STRING,
                        "Status": "Invalid Domain", "Registrar": NA_STRING, "Expiration Date": NA_STRING,
                    }
                    writer.writerow(result_data)
                    csvfile.flush()  # Force write of buffer to disk
                    row_values = [str(result_data.get(header, NA_STRING)) for header in CSV_HEADERS]
                    print(" | ".join(row_values))

            # Process results as they are completed
            for future in concurrent.futures.as_completed(future_to_domain):
                domain_name = future_to_domain[future]
                try:
                    result_data = future.result()
                    writer.writerow(result_data)
                    csvfile.flush()  # Force write of buffer to disk
                    row_values = [str(result_data.get(header, NA_STRING)) for header in CSV_HEADERS]
                    print(" | ".join(row_values))
                except Exception as exc:
                    print(f"An error occurred while processing {domain_name}: {exc}")

# Main execution
if __name__ == "__main__":
    output_file = ""
    try:
        input_file = get_file_path_with_gui()
        domains_to_check = read_domains_from_file(input_file)

        # Save the output file in the same directory as the input file
        input_dir = os.path.dirname(input_file)
        output_file = os.path.join(input_dir, "domain_expiration_results.csv")

        process_and_save_domains(domains_to_check, output_file)

        print("\n" + "="*40)
        print(f"Processing complete. Results have been saved to {output_file}.")
    except KeyboardInterrupt:
        print("\n\nProcessing interrupted by user.")
        if output_file:
            print(f"Partial results have been saved to {output_file}.")
        sys.exit(0)
