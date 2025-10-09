import openai
import pdfplumber
import pandas as pd
import json
from pathlib import Path
from dotenv import load_dotenv
import os
import time

# Load environment variables from .env file
load_dotenv()

# Get API key from .env
openai.api_key = os.getenv("OPENAI_API_KEY")

# Folder containing invoice PDFs
pdf_folder = Path("invoices/")

# Fields to extract
fields = ["Vendor", "Invoice No", "Invoice Date", "Subtotal", "GST", "TDS", "Total", "Due Date"]

# Initialize list to store extracted data
data = []

# Function to extract text from PDF
def extract_pdf_text(pdf_path):
    with pdfplumber.open(pdf_path) as pdf:
        return "\n".join(page.extract_text() for page in pdf.pages if page.extract_text())

# Function to call GPT-4o Mini API
def extract_invoice_data(text):
    prompt = f"""
    You are an AI assistant specialized in extracting invoice data. 
    Extract the following fields accurately: {', '.join(fields)}

    Rules:
    1. Return output in valid JSON only.
    2. If a field is missing, leave it as an empty string "".
    3. Dates should be converted to the format DD/MM/YYYY if possible.
    4. Amounts should be numeric only, convert to INR if in other currency.
    5. Vendor is usually the company/supplier issuing the invoice. Try to extract the full name.
    6. Handle any type of invoice layout, table or text, and any label variant (e.g., "Invoice No", "Invoice #", "Inv No.").

    Example Output:
    {{
        "Vendor": "ABC Pvt Ltd",
        "Invoice No": "INV-12345",
        "Invoice Date": "05/10/2025",
        "Subtotal": "1000.50",
        "GST": "180.09",
        "TDS": "0",
        "Total": "1180.59",
        "Due Date": "20/10/2025"
    }}

    Invoice Text:
    {text}

    Return JSON output only.
    """

    response = openai.ChatCompletion.create(
        model="gpt-4o-mini",
        messages=[{"role": "system", "content": "You are an assistant, and you only reply with JSON."},
                  {"role": "user", "content": prompt}],
        response_format="json"
    )

    return response['choices'][0]['message']['content']

# Process each PDF in the folder
for pdf_file in pdf_folder.glob("*.pdf"):
    text = extract_pdf_text(pdf_file)
    invoice_data = extract_invoice_data(text)
    time.sleep(2)

    try:
        invoice_dict = json.loads(invoice_data)
    except json.JSONDecodeError:
        invoice_dict = {field: "" for field in fields}

    data.append(invoice_dict)

# Save extracted data to Excel
df = pd.DataFrame(data)
df.to_excel("invoices_extracted_llm.xlsx", index=False)
print("Extraction complete! Check invoices_extracted_llm.xlsx")
