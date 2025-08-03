# 🕵️ Domain WHOIS Checker with GUI Input

This Python script allows you to bulk check the **WHOIS information** of domains from a `.txt` or `.csv` file using a simple **GUI file selector**. It retrieves details such as domain age, registrar, expiration date, company name, and status (active/expired/invalid), and exports the results to a CSV file.

---

## 📌 Features

- ✅ Input domains from `.txt` or `.csv` file via file dialog
- 🔍 Normalizes and validates domain names
- 🌐 Retrieves WHOIS data using the `whois` module
- 🧠 Multi-threaded for fast processing (default 10 concurrent threads)
- 📄 Saves results in `domain_expiration_results.csv` file
- 🧠 Automatically calculates domain age (in days)
- 🚫 Detects unregistered or invalid domains
- 🖥️ Simple to use, no CLI arguments needed — GUI opens on run

---

## 📂 Output Fields

Each domain is evaluated and returned with the following:

- **Domain Name**
- **Domain Age (days)**
- **Company Name**
- **Status** (Active, Expired, Not Registered, Invalid Domain, etc.)
- **Registrar**
- **Expiration Date**

---

## 🚀 How to Use

### 1. Install Required Dependencies

```bash
pip install python-whois validators
