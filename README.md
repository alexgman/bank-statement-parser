# Bank Statement Parser

A GUI application that extracts structured data from bank statement PDFs using OpenAI's GPT API.

## Features

- **GUI Interface**: Easy-to-use interface with file selection, output folder configuration, and processing controls
- **PDF Text Extraction**: Extracts text from PDF bank statements using pdfplumber
- **Structured Data Extraction**: Uses OpenAI GPT-4 to extract structured information from bank statements
- **Real-time Logging**: Displays processing progress and logs in the GUI
- **Progress Indicator**: Shows processing status with progress bar
- **JSON Output**: Saves extracted data in structured JSON format

## Installation

1. Install required dependencies:
```bash
pip install -r requirements.txt
```

2. Set up your OpenAI API key in the `.env` file:
```
OPENAI_API_KEY=your_actual_openai_api_key_here
```

## Usage

1. Run the application:
```bash
python bank_statement_parser.py
```

2. Use the GUI to:
   - Select a PDF bank statement file
   - Choose an output folder (defaults to 'results')
   - Click "Process PDF" to start extraction
   - Monitor progress in the log display

## Extracted Data Structure

The application extracts the following information when available in the PDF:

- **Bank Information**: Name, address, phone, website
- **Account Holder**: Name, address, phone, email
- **Account Details**: Account number, type, routing number, sort code
- **Statement Period**: Start date, end date, statement date
- **Balance Information**: Opening balance, closing balance, available balance, currency
- **Transactions**: Date, description, amount, balance after transaction, transaction type, reference number

## Important Notes

- The application only extracts information that is explicitly present in the PDF text
- No assumptions or inferred data is added
- Missing information is marked as `null` in the JSON output
- Requires a valid OpenAI API key to function
- Processing time depends on PDF size and OpenAI API response time

## Output

Results are saved as JSON files in the specified output folder with timestamps:
```
{original_filename}_extracted_{timestamp}.json
```
