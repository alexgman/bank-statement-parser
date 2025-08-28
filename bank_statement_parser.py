import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import json
import logging
import os
from datetime import datetime
from dotenv import load_dotenv
import pdfplumber
import PyPDF2
from openai import OpenAI
try:
    from pdf2image import convert_from_path
    import pytesseract
    from PIL import Image
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False

# Load environment variables
load_dotenv()

class BankStatementParser:
    def __init__(self, root):
        self.root = root
        self.root.title("Bank Statement Parser")
        self.root.geometry("800x700")
        self.root.resizable(True, True)
        
        # Initialize variables
        self.selected_file = tk.StringVar()
        self.output_folder = tk.StringVar(value="results")
        self.is_processing = False
        
        # Setup OpenAI client
        self.setup_openai()
        
        # Setup logging
        self.setup_logging()
        
        # Create GUI
        self.create_gui()
        
    def setup_openai(self):
        """Initialize OpenAI client"""
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            messagebox.showerror("Error", "Please set your OpenAI API key in the .env file")
            self.client = None
            return
        
        try:
            # Modern OpenAI v2.x API
            self.client = OpenAI(api_key=api_key)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to initialize OpenAI client: {str(e)}")
            self.client = None
        
    def setup_logging(self):
        """Setup logging configuration"""
        log_format = '%(asctime)s - %(levelname)s - %(message)s'
        logging.basicConfig(level=logging.INFO, format=log_format)
        self.logger = logging.getLogger(__name__)
        
    def create_gui(self):
        """Create the main GUI interface"""
        # Configure window
        self.root.configure(bg='#f0f0f0')
        
        # Header frame with title and icon
        header_frame = tk.Frame(self.root, bg='#2c3e50', height=80)
        header_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=0, pady=0)
        header_frame.grid_propagate(False)
        header_frame.columnconfigure(0, weight=1)
        
        title_label = tk.Label(header_frame, text="🏦 Bank Statement Parser", 
                              font=('Arial', 18, 'bold'), 
                              fg='white', bg='#2c3e50')
        title_label.grid(row=0, column=0, pady=20)
        
        subtitle_label = tk.Label(header_frame, text="Extract structured data from PDF bank statements using AI", 
                                 font=('Arial', 10), 
                                 fg='#bdc3c7', bg='#2c3e50')
        subtitle_label.grid(row=1, column=0, pady=(0, 10))
        
        # Main content frame
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=10, pady=10)
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(4, weight=1)
        
        # File selection section with improved styling
        file_section = ttk.LabelFrame(main_frame, text="📁 PDF Source File", padding="15")
        file_section.grid(row=0, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 15))
        file_section.columnconfigure(0, weight=1)
        
        file_frame = ttk.Frame(file_section)
        file_frame.grid(row=0, column=0, sticky=(tk.W, tk.E))
        file_frame.columnconfigure(0, weight=1)
        
        self.file_entry = ttk.Entry(file_frame, textvariable=self.selected_file, 
                                   state='readonly', font=('Arial', 10))
        self.file_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 10))
        
        browse_btn = ttk.Button(file_frame, text="📂 Browse", command=self.browse_file)
        browse_btn.grid(row=0, column=1)
        
        # Output folder section with improved styling
        output_section = ttk.LabelFrame(main_frame, text="📤 Output Folder", padding="15")
        output_section.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 15))
        output_section.columnconfigure(0, weight=1)
        
        output_frame = ttk.Frame(output_section)
        output_frame.grid(row=0, column=0, sticky=(tk.W, tk.E))
        output_frame.columnconfigure(0, weight=1)
        
        self.output_entry = ttk.Entry(output_frame, textvariable=self.output_folder, 
                                     font=('Arial', 10))
        self.output_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 10))
        
        output_browse_btn = ttk.Button(output_frame, text="📂 Browse", command=self.browse_output_folder)
        output_browse_btn.grid(row=0, column=1)
        
        # Process section with enhanced styling
        process_section = ttk.LabelFrame(main_frame, text="⚡ Processing", padding="15")
        process_section.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 15))
        process_section.columnconfigure(0, weight=1)
        
        button_frame = ttk.Frame(process_section)
        button_frame.grid(row=0, column=0)
        
        self.process_button = ttk.Button(button_frame, text="🚀 Process PDF", 
                                        command=self.start_processing,
                                        width=15)
        self.process_button.grid(row=0, column=0, padx=(0, 15))
        
        self.progress = ttk.Progressbar(button_frame, mode='indeterminate', length=200)
        self.progress.grid(row=0, column=1, padx=(0, 15))
        
        self.status_label = ttk.Label(button_frame, text="✅ Ready", 
                                     font=('Arial', 10, 'bold'),
                                     foreground='#27ae60')
        self.status_label.grid(row=0, column=2)
        
        # Log display section with improved styling
        log_section = ttk.LabelFrame(main_frame, text="📋 Processing Log", padding="15")
        log_section.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 0))
        log_section.columnconfigure(0, weight=1)
        log_section.rowconfigure(0, weight=1)
        
        self.log_text = scrolledtext.ScrolledText(log_section, height=18, width=80,
                                                 font=('Consolas', 9),
                                                 bg='#2c3e50',
                                                 fg='#ecf0f1',
                                                 insertbackground='white',
                                                 selectbackground='#34495e')
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
    def browse_file(self):
        """Open file dialog to select PDF file"""
        file_path = filedialog.askopenfilename(
            title="Select PDF File",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")]
        )
        if file_path:
            self.selected_file.set(file_path)
            self.log_message(f"Selected file: {file_path}")
            
    def browse_output_folder(self):
        """Open folder dialog to select output directory"""
        folder_path = filedialog.askdirectory(title="Select Output Folder")
        if folder_path:
            self.output_folder.set(folder_path)
            self.log_message(f"Output folder set to: {folder_path}")
            
    def log_message(self, message):
        """Add message to log display with color coding"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        # Add color coding based on message type
        if "successfully" in message.lower() or "completed" in message.lower():
            color_tag = "success"
        elif "error" in message.lower() or "failed" in message.lower():
            color_tag = "error"
        elif "warning" in message.lower():
            color_tag = "warning"
        elif "processing" in message.lower() or "extracting" in message.lower():
            color_tag = "info"
        else:
            color_tag = "normal"
        
        log_entry = f"[{timestamp}] {message}\n"
        
        # Configure color tags if not already done
        if not hasattr(self, '_tags_configured'):
            self.log_text.tag_configure("success", foreground="#27ae60")
            self.log_text.tag_configure("error", foreground="#e74c3c")
            self.log_text.tag_configure("warning", foreground="#f39c12")
            self.log_text.tag_configure("info", foreground="#3498db")
            self.log_text.tag_configure("normal", foreground="#ecf0f1")
            self._tags_configured = True
        
        self.log_text.insert(tk.END, log_entry, color_tag)
        self.log_text.see(tk.END)
        self.root.update_idletasks()
        
        # Also log to console
        self.logger.info(message)
        
    def start_processing(self):
        """Start processing in a separate thread"""
        if self.is_processing:
            return
            
        if not self.selected_file.get():
            messagebox.showerror("Error", "Please select a PDF file")
            return
            
        if not os.path.exists(self.selected_file.get()):
            messagebox.showerror("Error", "Selected file does not exist")
            return
            
        if not hasattr(self, 'client') or self.client is None:
            messagebox.showerror("Error", "OpenAI client not initialized. Please check your API key.")
            return
            
        # Start processing in background thread
        self.is_processing = True
        self.process_button.config(state='disabled')
        self.progress.start()
        self.status_label.config(text="🔄 Processing...", foreground='#f39c12')
        
        thread = threading.Thread(target=self.process_pdf)
        thread.daemon = True
        thread.start()
        
    def extract_text_from_pdf(self, pdf_path):
        """Extract text from PDF using PyPDF2 form field extraction (most effective method)"""
        try:
            self.log_message("Extracting text from PDF...")
            text_content = ""
            
            # Method 1: PyPDF2 Form Field Extraction (PRIORITY METHOD)
            self.log_message("Using PyPDF2 form field extraction (primary method)...")
            try:
                with open(pdf_path, 'rb') as file:
                    pdf_reader = PyPDF2.PdfReader(file)
                    self.log_message(f"PDF has {len(pdf_reader.pages)} pages")
                    
                    # Extract global form fields
                    form_data = []
                    try:
                        form_fields = pdf_reader.get_form_text_fields()
                        if form_fields:
                            self.log_message(f"Found {len(form_fields)} global form fields")
                            for field_name, field_value in form_fields.items():
                                if field_value:
                                    form_data.append(f"{field_name}: {field_value}")
                    except Exception as e:
                        self.log_message(f"Global form field extraction failed: {str(e)}")
                    
                    # Extract page-specific annotations and form fields
                    for page_num in range(len(pdf_reader.pages)):
                        self.log_message(f"Processing page {page_num + 1}...")
                        page_obj = pdf_reader.pages[page_num]
                        
                        # Get regular text
                        regular_text = page_obj.extract_text()
                        
                        # Extract annotations (form fields)
                        page_form_data = []
                        if '/Annots' in page_obj:
                            annotations = page_obj['/Annots']
                            self.log_message(f"Found {len(annotations)} annotations on page {page_num + 1}")
                            
                            for annot_ref in annotations:
                                try:
                                    annot = annot_ref.get_object()
                                    
                                    # Extract field name and value
                                    field_name = None
                                    field_value = None
                                    
                                    if '/T' in annot:  # Field name
                                        field_name = str(annot['/T'])
                                    
                                    if '/V' in annot:  # Field value
                                        field_value = str(annot['/V'])
                                    
                                    # Add to form data if we have a value
                                    if field_value:
                                        if field_name:
                                            page_form_data.append(f"{field_name}: {field_value}")
                                        else:
                                            page_form_data.append(field_value)
                                            
                                except Exception as e:
                                    continue
                        
                        # Combine page text
                        page_text = f"\\n--- Page {page_num + 1} ---\\n"
                        if regular_text.strip():
                            page_text += regular_text + "\\n"
                        
                        if page_form_data:
                            page_text += "\\n--- Form Fields ---\\n"
                            page_text += "\\n".join(page_form_data)
                            self.log_message(f"Extracted {len(page_form_data)} form fields from page {page_num + 1}")
                        
                        text_content += page_text
                    
                    # Add global form data if any
                    if form_data:
                        text_content += "\\n\\n--- Global Form Fields ---\\n"
                        text_content += "\\n".join(form_data)
                        
                    self.log_message(f"PyPDF2 extracted {len(text_content)} total characters")
                    
            except Exception as e:
                self.log_message(f"PyPDF2 form field extraction failed: {str(e)}")
                text_content = ""
            
            # Fallback Method 2: pdfplumber if PyPDF2 fails
            if not text_content or len(text_content.strip()) < 100:
                self.log_message("Falling back to pdfplumber extraction...")
                try:
                    with pdfplumber.open(pdf_path) as pdf:
                        for page_num, page in enumerate(pdf.pages, 1):
                            self.log_message(f"pdfplumber processing page {page_num}...")
                            
                            # Standard text extraction
                            page_text = page.extract_text()
                            
                            if page_text:
                                text_content += f"\\n--- Page {page_num} ---\\n"
                                text_content += page_text
                                
                    self.log_message(f"pdfplumber extracted {len(text_content)} characters")
                except Exception as e:
                    self.log_message(f"pdfplumber extraction failed: {str(e)}")
            
            # Final check
            if not text_content or len(text_content.strip()) < 50:
                self.log_message("WARNING: Very little text extracted from PDF")
                text_content = "No significant text content found in PDF"
            
            self.log_message(f"Successfully extracted text from PDF")
            self.log_message(f"Total extracted content length: {len(text_content)} characters")
            
            return text_content
            
        except Exception as e:
            error_msg = f"Error extracting text from PDF: {str(e)}"
            self.log_message(error_msg)
            raise Exception(error_msg)
            
    def extract_structured_data(self, text_content):
        """Use OpenAI to extract structured data from text"""
        try:
            self.log_message("Sending text to OpenAI for structured extraction...")
            
            prompt = f"""Extract structured information from this bank statement text and return ONLY valid JSON.

IMPORTANT: Return ONLY the JSON object, no explanatory text, no markdown formatting, no code blocks.

Extract only information explicitly present in the text. Use null for missing fields.

Required JSON structure:
{{
    "bank_information": {{
        "bank_name": null,
        "bank_address": null,
        "bank_phone": null,
        "bank_website": null
    }},
    "account_holder": {{
        "name": null,
        "address": null,
        "phone": null,
        "email": null
    }},
    "account_details": {{
        "account_number": null,
        "account_type": null,
        "routing_number": null,
        "sort_code": null
    }},
    "statement_period": {{
        "start_date": null,
        "end_date": null,
        "statement_date": null
    }},
    "balance_information": {{
        "opening_balance": null,
        "closing_balance": null,
        "available_balance": null,
        "currency": null
    }},
    "transactions": []
}}

For transactions array, each transaction should have:
- date, description, amount, balance_after_transaction, transaction_type, reference_number

Bank statement text:
{text_content}"""
            
            # Modern OpenAI v2.x API
            response = self.client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are a precise data extraction assistant. Extract only information that is explicitly present in the provided text. Do not infer or add any information."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=4000
            )
            
            extracted_data = response.choices[0].message.content
            self.log_message("Successfully received structured data from OpenAI")
            
            # Log the raw response for debugging
            self.log_message(f"Raw OpenAI response: {extracted_data[:200]}...")
            
            # Try to parse as JSON to validate
            try:
                json_data = json.loads(extracted_data)
                return json_data
            except json.JSONDecodeError:
                # If not valid JSON, try to extract JSON from the response
                import re
                # Look for JSON block in markdown code blocks
                json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', extracted_data, re.DOTALL)
                if json_match:
                    try:
                        return json.loads(json_match.group(1))
                    except json.JSONDecodeError:
                        pass
                
                # Look for JSON object without code blocks
                json_match = re.search(r'(\{.*\})', extracted_data, re.DOTALL)
                if json_match:
                    try:
                        return json.loads(json_match.group(1))
                    except json.JSONDecodeError:
                        pass
                
                # If still can't parse, create a structured response manually
                self.log_message("Could not parse JSON, creating manual structure...")
                return {
                    "bank_information": {
                        "bank_name": None,
                        "bank_address": None,
                        "bank_phone": None,
                        "bank_website": None
                    },
                    "account_holder": {
                        "name": None,
                        "address": None,
                        "phone": None,
                        "email": None
                    },
                    "account_details": {
                        "account_number": None,
                        "account_type": None,
                        "routing_number": None,
                        "sort_code": None
                    },
                    "statement_period": {
                        "start_date": None,
                        "end_date": None,
                        "statement_date": None
                    },
                    "balance_information": {
                        "opening_balance": None,
                        "closing_balance": None,
                        "available_balance": None,
                        "currency": None
                    },
                    "transactions": [],
                    "raw_response": extracted_data,
                    "note": "Could not parse structured JSON, raw response included"
                }
                    
        except Exception as e:
            error_msg = f"Error extracting structured data: {str(e)}"
            self.log_message(error_msg)
            raise Exception(error_msg)
            
    def save_results(self, structured_data, original_filename):
        """Save extracted data to JSON file"""
        try:
            # Create output directory if it doesn't exist
            output_dir = self.output_folder.get()
            os.makedirs(output_dir, exist_ok=True)
            
            # Generate output filename
            base_name = os.path.splitext(os.path.basename(original_filename))[0]
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_filename = f"{base_name}_extracted_{timestamp}.json"
            output_path = os.path.join(output_dir, output_filename)
            
            # Save structured data
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(structured_data, f, indent=2, ensure_ascii=False)
                
            self.log_message(f"Results saved to: {output_path}")
            
            # Also save raw response if it exists for debugging
            if 'raw_response' in structured_data:
                raw_filename = f"{base_name}_raw_response_{timestamp}.txt"
                raw_path = os.path.join(output_dir, raw_filename)
                with open(raw_path, 'w', encoding='utf-8') as f:
                    f.write(structured_data['raw_response'])
                self.log_message(f"Raw response saved to: {raw_path}")
            
            return output_path
            
        except Exception as e:
            error_msg = f"Error saving results: {str(e)}"
            self.log_message(error_msg)
            raise Exception(error_msg)
            
    def process_pdf(self):
        """Main processing function"""
        try:
            pdf_path = self.selected_file.get()
            self.log_message(f"Starting processing of: {os.path.basename(pdf_path)}")
            
            # Extract text from PDF
            text_content = self.extract_text_from_pdf(pdf_path)
            
            if not text_content.strip():
                raise Exception("No text content extracted from PDF")
            
            # Extract structured data using OpenAI
            structured_data = self.extract_structured_data(text_content)
            
            # Save results
            output_path = self.save_results(structured_data, pdf_path)
            
            self.log_message("Processing completed successfully!")
            self.log_message(f"Extracted data saved to: {output_path}")
            
            # Show success message
            self.status_label.config(text="✅ Completed", foreground='#27ae60')
            messagebox.showinfo("🎉 Success", f"Processing completed successfully!\\n\\n📁 Results saved to:\\n{output_path}")
            
        except Exception as e:
            self.log_message(f"Processing failed: {str(e)}")
            self.status_label.config(text="❌ Failed", foreground='#e74c3c')
            messagebox.showerror("❌ Error", f"Processing failed:\\n\\n{str(e)}")
            
        finally:
            # Reset UI state
            self.is_processing = False
            self.process_button.config(state='normal')
            self.progress.stop()
            if not hasattr(self, '_processing_completed'):
                self.status_label.config(text="✅ Ready", foreground='#27ae60')

def main():
    root = tk.Tk()
    app = BankStatementParser(root)
    root.mainloop()

if __name__ == "__main__":
    main()
 