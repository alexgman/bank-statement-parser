#!/usr/bin/env python3
"""
Dedicated PDF Text Extraction Test Tool
Tests multiple PDF extraction methods to find the best approach
"""

import os
import sys
from datetime import datetime

# Test different PDF libraries
def test_pdfplumber(pdf_path):
    """Test pdfplumber extraction methods"""
    print("\\n" + "="*50)
    print("TESTING PDFPLUMBER")
    print("="*50)
    
    try:
        import pdfplumber
        
        with pdfplumber.open(pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages, 1):
                print(f"\\n--- Page {page_num} with pdfplumber ---")
                
                # Method 1: Standard extraction
                text1 = page.extract_text()
                print(f"Standard extraction: {len(text1 or '')} characters")
                if text1: print(f"Preview: {text1[:200]}...")
                
                # Method 2: With layout
                text2 = page.extract_text(layout=True)
                print(f"Layout extraction: {len(text2 or '')} characters")
                if text2 and len(text2) > len(text1 or ""): print(f"Preview: {text2[:200]}...")
                
                # Method 3: Words
                try:
                    words = page.extract_words()
                    if words:
                        word_text = " ".join([w['text'] for w in words])
                        print(f"Word extraction: {len(word_text)} characters")
                        if len(word_text) > len(text1 or ""): print(f"Preview: {word_text[:200]}...")
                except Exception as e:
                    print(f"Word extraction failed: {e}")
                
                # Method 4: Characters
                chars = page.chars
                if chars:
                    char_text = "".join([c['text'] for c in chars])
                    print(f"Character extraction: {len(char_text)} characters")
                    if len(char_text) > len(text1 or ""): print(f"Preview: {char_text[:200]}...")
                
                # Method 5: Tables
                try:
                    tables = page.extract_tables()
                    if tables:
                        table_text = "\\n".join([
                            "\\t".join([str(cell) if cell else "" for cell in row])
                            for table in tables for row in table if row
                        ])
                        print(f"Table extraction: {len(table_text)} characters")
                        if table_text: print(f"Preview: {table_text[:200]}...")
                except Exception as e:
                    print(f"Table extraction failed: {e}")
                
                # Method 6: Annotations
                try:
                    if hasattr(page, 'annots') and page.annots:
                        print(f"Found {len(page.annots)} annotations")
                        for i, annot in enumerate(page.annots):
                            print(f"  Annotation {i}: {annot}")
                except Exception as e:
                    print(f"Annotation check failed: {e}")
                
                # Method 7: Objects
                try:
                    if hasattr(page, 'objects'):
                        print(f"Found {len(page.objects)} objects")
                        for i, obj in enumerate(page.objects[:5]):  # Show first 5
                            print(f"  Object {i}: {obj}")
                except Exception as e:
                    print(f"Object check failed: {e}")
                    
    except ImportError:
        print("pdfplumber not available")
    except Exception as e:
        print(f"pdfplumber failed: {e}")

def test_pypdf2(pdf_path):
    """Test PyPDF2 extraction methods"""
    print("\\n" + "="*50)
    print("TESTING PYPDF2")
    print("="*50)
    
    try:
        import PyPDF2
        
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            
            print(f"Total pages: {len(pdf_reader.pages)}")
            
            # Check for form fields
            try:
                form_fields = pdf_reader.get_form_text_fields()
                if form_fields:
                    print(f"Found {len(form_fields)} form fields:")
                    for name, value in form_fields.items():
                        print(f"  {name}: {value}")
                else:
                    print("No form fields found")
            except Exception as e:
                print(f"Form field check failed: {e}")
            
            for page_num in range(len(pdf_reader.pages)):
                page = pdf_reader.pages[page_num]
                print(f"\\n--- Page {page_num + 1} with PyPDF2 ---")
                
                # Standard extraction
                text = page.extract_text()
                print(f"Standard extraction: {len(text)} characters")
                if text: print(f"Preview: {text[:200]}...")
                
                # Check annotations
                try:
                    if '/Annots' in page:
                        annotations = page['/Annots']
                        print(f"Found {len(annotations)} annotations")
                        for i, annot_ref in enumerate(annotations):
                            try:
                                annot = annot_ref.get_object()
                                print(f"  Annotation {i}: {annot}")
                                if '/V' in annot:
                                    print(f"    Value: {annot['/V']}")
                                if '/T' in annot:
                                    print(f"    Title: {annot['/T']}")
                            except Exception as e:
                                print(f"    Annotation {i} failed: {e}")
                except Exception as e:
                    print(f"Annotation check failed: {e}")
                    
    except ImportError:
        print("PyPDF2 not available")
    except Exception as e:
        print(f"PyPDF2 failed: {e}")

def test_pymupdf(pdf_path):
    """Test PyMuPDF (fitz) extraction methods"""
    print("\\n" + "="*50)
    print("TESTING PYMUPDF (FITZ)")
    print("="*50)
    
    try:
        import fitz
        
        doc = fitz.open(pdf_path)
        print(f"Total pages: {doc.page_count}")
        
        for page_num in range(doc.page_count):
            page = doc.load_page(page_num)
            print(f"\\n--- Page {page_num + 1} with PyMuPDF ---")
            
            # Method 1: Standard text
            text1 = page.get_text()
            print(f"Standard get_text(): {len(text1)} characters")
            if text1: print(f"Preview: {text1[:200]}...")
            
            # Method 2: Text with layout
            text2 = page.get_text("text")
            print(f"get_text('text'): {len(text2)} characters")
            if text2 and len(text2) > len(text1): print(f"Preview: {text2[:200]}...")
            
            # Method 3: Text blocks
            try:
                blocks = page.get_text("blocks")
                if blocks:
                    block_text = "\\n".join([block[4] for block in blocks if len(block) > 4 and block[4].strip()])
                    print(f"Text blocks: {len(block_text)} characters")
                    if len(block_text) > len(text1): print(f"Preview: {block_text[:200]}...")
            except Exception as e:
                print(f"Text blocks failed: {e}")
            
            # Method 4: Text dictionary
            try:
                text_dict = page.get_text("dict")
                text_parts = []
                for block in text_dict.get("blocks", []):
                    if "lines" in block:
                        for line in block["lines"]:
                            for span in line.get("spans", []):
                                if "text" in span and span["text"].strip():
                                    text_parts.append(span["text"])
                if text_parts:
                    dict_text = "\\n".join(text_parts)
                    print(f"Text dictionary: {len(dict_text)} characters")
                    if len(dict_text) > len(text1): print(f"Preview: {dict_text[:200]}...")
            except Exception as e:
                print(f"Text dictionary failed: {e}")
            
            # Method 5: Widgets (form fields)
            try:
                widgets = page.widgets()
                if widgets:
                    print(f"Found {len(widgets)} widgets:")
                    for i, widget in enumerate(widgets):
                        print(f"  Widget {i}: {widget}")
                        if hasattr(widget, 'field_name'): print(f"    Name: {widget.field_name}")
                        if hasattr(widget, 'field_value'): print(f"    Value: {widget.field_value}")
                        if hasattr(widget, 'field_display'): print(f"    Display: {widget.field_display}")
                else:
                    print("No widgets found")
            except Exception as e:
                print(f"Widget check failed: {e}")
            
            # Method 6: Annotations
            try:
                annots = page.annots()
                if annots:
                    print(f"Found {len(annots)} annotations:")
                    for i, annot in enumerate(annots):
                        print(f"  Annotation {i}: {annot}")
                        try:
                            content = annot.info.get("content", "")
                            if content: print(f"    Content: {content}")
                        except:
                            pass
                else:
                    print("No annotations found")
            except Exception as e:
                print(f"Annotation check failed: {e}")
        
        doc.close()
        
    except ImportError:
        print("PyMuPDF not available - install with: pip install PyMuPDF")
    except Exception as e:
        print(f"PyMuPDF failed: {e}")

def test_pdf2image_ocr(pdf_path):
    """Test OCR extraction"""
    print("\\n" + "="*50)
    print("TESTING OCR (PDF2IMAGE + PYTESSERACT)")
    print("="*50)
    
    try:
        from pdf2image import convert_from_path
        import pytesseract
        
        print("Converting PDF to images...")
        images = convert_from_path(pdf_path, dpi=300)
        
        for i, image in enumerate(images, 1):
            print(f"\\n--- Page {i} with OCR ---")
            
            # Extract text using OCR
            ocr_text = pytesseract.image_to_string(image, lang='eng')
            print(f"OCR extraction: {len(ocr_text)} characters")
            if ocr_text: print(f"Preview: {ocr_text[:200]}...")
            
    except ImportError:
        print("OCR libraries not available - install with: pip install pdf2image pytesseract")
    except Exception as e:
        print(f"OCR failed: {e}")

def main():
    """Main test function"""
    if len(sys.argv) != 2:
        print("Usage: python pdf_text_extractor_test.py <pdf_file>")
        sys.exit(1)
    
    pdf_path = sys.argv[1]
    
    if not os.path.exists(pdf_path):
        print(f"Error: PDF file '{pdf_path}' not found")
        sys.exit(1)
    
    print(f"Testing PDF text extraction on: {pdf_path}")
    print(f"File size: {os.path.getsize(pdf_path)} bytes")
    print(f"Test started at: {datetime.now()}")
    
    # Test all methods
    test_pdfplumber(pdf_path)
    test_pypdf2(pdf_path)
    test_pymupdf(pdf_path)
    test_pdf2image_ocr(pdf_path)
    
    print("\\n" + "="*50)
    print("TESTING COMPLETE")
    print("="*50)
    print("Review the output above to see which method extracts the most text.")
    print("Look for the method that shows the highest character count and actual content.")

if __name__ == "__main__":
    main()
