# import pdfplumber
# import re
# import pandas as pd
# from pathlib import Path
#
# # Folder with all invoices
# pdf_folder = Path("invoices/")
#
# # Regex patterns for fields
# patterns = {
#     "Invoice No": r"Invoice\s*(?:No\.?|#)[:\s]*([A-Za-z0-9\-\/]+)",
#     "Invoice Date": r"Invoice\s*Date[:\s]*([\d]{1,2}[/-][\d]{1,2}[/-][\d]{2,4})",
#     "Subtotal": r"Subtotal[:\s]*([\d,\.]+)",
#     "GST": r"GST[:\s]*([\d,\.]+)",
#     "TDS": r"TDS[:\s]*([\d,\.]+)",
#     "Total": r"Total[:\s]*([\d,\.]+)",
#     "Due Date": r"Due\s*Date[:\s]*([\d]{1,2}[/-][\d]{1,2}[/-][\d]{2,4})"
# }
#
# # Collect extracted data
# data = []
#
# for pdf_file in pdf_folder.glob("*.pdf"):
#     with pdfplumber.open(pdf_file) as pdf:
#         # Combine text from all pages
#         text = "\n".join(page.extract_text() for page in pdf.pages if page.extract_text())
#
#         # Attempt to extract fields
#         extracted = {}
#         # Vendor: take first non-empty line (simple approach)
#         vendor = next((line.strip() for line in text.split("\n") if line.strip()), "")
#         extracted["Vendor"] = vendor
#
#         for field, pattern in patterns.items():
#             match = re.search(pattern, text, re.IGNORECASE)
#             extracted[field] = match.group(1) if match else ""
#
#         data.append(extracted)
#
# # Save to Excel
# df = pd.DataFrame(data)
# df.to_excel("invoices_extracted.xlsx", index=False)
#
# print("Extraction complete! Data saved to invoices_extracted.xlsx")


#######################################more regex############################
import pdfplumber
import re
import pandas as pd
from pathlib import Path

# Folder containing invoices
pdf_folder = Path("invoices/")

# Regex patterns with multiple label variants
patterns = {
    "Invoice No": r"(?:Invoice\s*(?:No\.?|#|Number)|Inv\.?\s*No)[:\s]*([A-Za-z0-9\-\/]+)",
    "Invoice Date": r"(?:Invoice\s*Date|Date of Invoice|Inv\.?\s*Date)[:\s]*([\d]{1,2}[/-][\d]{1,2}[/-][\d]{2,4})",
    "Subtotal": r"(?:Subtotal|Sub Total)[:\s]*([\d,\.]+)",
    "GST": r"(?:GST|Tax)[:\s]*([\d,\.]+)",
    "TDS": r"(?:TDS|Tax Deducted at Source)[:\s]*([\d,\.]+)",
    "Total": r"(?:Total\s*Amount|Grand Total|Amount Payable|Total)[:\s]*([\d,\.]+)",
    "Due Date": r"(?:Due\s*Date|Payment Due)[:\s]*([\d]{1,2}[/-][\d]{1,2}[/-][\d]{2,4})"
}

# Common vendor/business keywords to detect vendor name
# Using raw string for regex
vendor_keywords = [r"Pvt Ltd", r"LLP", r"Limited", r"Ltd", r"Inc", r"LLC", r"Company", r"Co\.?"]


data = []

for pdf_file in pdf_folder.glob("*.pdf"):
    with pdfplumber.open(pdf_file) as pdf:
        # Combine all text from PDF
        text = "\n".join(page.extract_text() for page in pdf.pages if page.extract_text())
        text = text.replace("\xa0", " ")  # clean non-breaking spaces

        extracted = {}

        # ---- Vendor extraction ----
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        vendor = ""
        # First, look for lines with common business keywords
        for line in lines[:15]:  # check first 15 lines
            if any(keyword.lower() in line.lower() for keyword in vendor_keywords):
                vendor = line
                break
        # If no keyword found, fallback to first non-invoice line
        if not vendor:
            for line in lines[:10]:
                if not re.search(r"(Invoice|Bill|Date|No|#|Total|Amount)", line, re.IGNORECASE):
                    vendor = line
                    break
        extracted["Vendor"] = vendor

        # ---- Regex extraction for other fields ----
        for field, pattern in patterns.items():
            match = re.search(pattern, text, re.IGNORECASE)
            extracted[field] = match.group(1) if match else ""

        # ---- Flag missing fields ----
        missing_fields = [field for field, value in extracted.items() if not value]
        extracted["Missing Fields"] = ", ".join(missing_fields) if missing_fields else ""

        data.append(extracted)

# Save results to Excel
df = pd.DataFrame(data)
df.to_excel("invoices_extracted.xlsx", index=False)

print("Extraction complete! Check invoices_extracted.xlsx for results.")
