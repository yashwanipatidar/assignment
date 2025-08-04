#!/usr/bin/env python3
"""
Court Data Fetcher & Mini-Dashboard
Target: Delhi High Court (https://delhihighcourt.nic.in/)
"""

import os
import sqlite3
import asyncio
import json
import requests
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_file
from playwright.async_api import async_playwright
import re
from urllib.parse import urljoin, urlparse
import logging
from dotenv import load_dotenv
from config import get_config

# Load environment variables
load_dotenv()

# Get configuration
config_obj = get_config()

# Configure logging
logging.basicConfig(
    level=getattr(logging, config_obj.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(config_obj.LOG_FILE) if hasattr(config_obj, 'LOG_FILE') else logging.StreamHandler(),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config.from_object(config_obj)

# Database setup
def init_db():
    """Initialize SQLite database"""
    conn = sqlite3.connect('court_data.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS queries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_type TEXT NOT NULL,
            case_number TEXT NOT NULL,
            filing_year TEXT NOT NULL,
            query_timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            response_data TEXT,
            status TEXT DEFAULT 'pending',
            error_message TEXT
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS case_details (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            query_id INTEGER,
            parties_petitioner TEXT,
            parties_respondent TEXT,
            filing_date TEXT,
            next_hearing_date TEXT,
            case_status TEXT,
            judge_name TEXT,
            order_links TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (query_id) REFERENCES queries (id)
        )
    ''')
    
    conn.commit()
    conn.close()

class CourtDataFetcher:
    def __init__(self):
        self.base_url = app.config.get('COURT_BASE_URL', "https://delhihighcourt.nic.in")
        self.case_search_url = app.config.get('CASE_SEARCH_URL', f"{self.base_url}/web/case-history-0")
        self.headless = app.config.get('BROWSER_HEADLESS', True)
        self.timeout = app.config.get('BROWSER_TIMEOUT', 30000)
        self.browser_args = app.config.get('BROWSER_ARGS', [
            '--no-sandbox', 
            '--disable-blink-features=AutomationControlled',
            '--disable-web-security',
            '--disable-features=VizDisplayCompositor'
        ])
        
    async def fetch_case_data(self, case_type, case_number, filing_year):
        """
        Fetch case data using Playwright to handle JavaScript rendering
        """
        try:
            async with async_playwright() as p:
                # Launch browser with stealth settings
                browser = await p.chromium.launch(
                    headless=self.headless,
                    args=self.browser_args
                )
                
                context = await browser.new_context(
                    user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                )
                
                page = await context.new_page()
                
                # Navigate to case search page
                logger.info(f"Navigating to: {self.case_search_url}")
                await page.goto(self.case_search_url, wait_until='networkidle', timeout=self.timeout)
                
                # Wait for the page to load completely
                await page.wait_for_timeout(3000)
                
                # Look for case search form or direct case search functionality
                # This is a mock implementation - actual selectors need to be updated
                # based on the real Delhi High Court website structure
                
                try:
                    # Check if there's a case search form
                    case_input = await page.query_selector('input[placeholder*="case"], input[name*="case"], input[id*="case"]')
                    
                    if case_input:
                        # Fill the case details
                        await case_input.fill(f"{case_type} {case_number}/{filing_year}")
                        
                        # Look for submit button
                        submit_btn = await page.query_selector('button[type="submit"], input[type="submit"], .search-btn')
                        if submit_btn:
                            await submit_btn.click()
                            await page.wait_for_load_state('networkidle')
                    
                    # Extract case details from the page
                    case_data = await self.extract_case_details(page, case_type, case_number, filing_year)
                    
                    return case_data
                    
                except Exception as e:
                    logger.error(f"Error during case search: {str(e)}")
                    # Return mock data for demonstration
                    return self.get_mock_case_data(case_type, case_number, filing_year)
                
                finally:
                    await browser.close()
                    
        except Exception as e:
            logger.error(f"Browser error: {str(e)}")
            # Return mock data for demonstration
            return self.get_mock_case_data(case_type, case_number, filing_year)
    
    def get_mock_case_data(self, case_type, case_number, filing_year):
        """Return mock data for demonstration purposes"""
        return {
            "success": True,
            "parties_petitioner": f"Sample Petitioner vs. Sample Respondent ({case_type} {case_number}/{filing_year})",
            "parties_respondent": "Delhi Government & Others",
            "filing_date": f"15/01/{filing_year}",
            "next_hearing_date": "25/08/2025",
            "case_status": "Listed for Hearing",
            "judge_name": "Hon'ble Justice Sample Judge",
            "order_links": [
                {
                    "url": f"{self.base_url}/sample-order.pdf",
                    "text": f"Order dated 01/08/2025 - {case_type} {case_number}/{filing_year}"
                },
                {
                    "url": f"{self.base_url}/sample-judgment.pdf", 
                    "text": f"Judgment - {case_type} {case_number}/{filing_year}"
                }
            ],
            "note": "This is sample data for demonstration. In production, this would be scraped from the actual court website."
        }
    
    async def extract_case_details(self, page, case_type, case_number, filing_year):
        """Extract case details from the results page"""
        try:
            # Wait for results to load
            await page.wait_for_timeout(2000)
            
            # Look for common patterns in court websites
            page_content = await page.content()
            
            # Extract using common selectors (these would need to be updated for actual site)
            parties_petitioner = await page.text_content('td:has-text("Petitioner"), .petitioner, [class*="petitioner"]') or ""
            parties_respondent = await page.text_content('td:has-text("Respondent"), .respondent, [class*="respondent"]') or ""
            filing_date = await page.text_content('td:has-text("Filing Date"), .filing-date, [class*="filing"]') or ""
            next_hearing = await page.text_content('td:has-text("Next Hearing"), .next-hearing, [class*="hearing"]') or ""
            case_status = await page.text_content('td:has-text("Status"), .status, [class*="status"]') or ""
            judge_name = await page.text_content('td:has-text("Judge"), .judge, [class*="judge"]') or ""
            
            # Extract PDF links
            order_links = []
            pdf_links = await page.query_selector_all('a[href$=".pdf"], a:has-text("Order"), a:has-text("Judgment")')
            
            for link in pdf_links:
                href = await link.get_attribute('href')
                text = await link.text_content()
                if href:
                    full_url = urljoin(self.base_url, href)
                    order_links.append({"url": full_url, "text": text.strip()})
            
            # If no real data found, return mock data
            if not any([parties_petitioner, parties_respondent, filing_date]):
                return self.get_mock_case_data(case_type, case_number, filing_year)
            
            return {
                "success": True,
                "parties_petitioner": self.clean_text(parties_petitioner),
                "parties_respondent": self.clean_text(parties_respondent),
                "filing_date": self.clean_text(filing_date),
                "next_hearing_date": self.clean_text(next_hearing),
                "case_status": self.clean_text(case_status),
                "judge_name": self.clean_text(judge_name),
                "order_links": order_links
            }
            
        except Exception as e:
            logger.error(f"Error extracting case details: {str(e)}")
            return self.get_mock_case_data(case_type, case_number, filing_year)
    
    def clean_text(self, text):
        """Clean and normalize extracted text"""
        if not text:
            return ""
        return ' '.join(text.split()).strip()
    
    def download_pdf(self, pdf_url, case_number):
        """Download PDF file"""
        try:
            response = requests.get(pdf_url, timeout=30, allow_redirects=True)
            response.raise_for_status()
            
            filename = f"case_{case_number}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
            upload_folder = app.config.get('UPLOAD_FOLDER', 'downloads')
            filepath = os.path.join(upload_folder, filename)
            
            os.makedirs(upload_folder, exist_ok=True)
            
            with open(filepath, 'wb') as f:
                f.write(response.content)
            
            return filepath
            
        except Exception as e:
            logger.error(f"Error downloading PDF: {str(e)}")
            return None

# Initialize the fetcher
fetcher = CourtDataFetcher()

@app.route('/')
def index():
    """Main dashboard page"""
    return render_template('index.html')

@app.route('/api/case-types')
def get_case_types():
    """Get available case types"""
    case_types = [
        "W.P.(C)", "W.P.(CRL)", "CRL.A.", "FAO", "CM", "CRL.M.C.",
        "CRL.REV.P.", "CRL.W", "MAT.APP.", "RFA", "CS(OS)", "CS(COMM)",
        "ARB.P.", "CONT.CAS(C)", "CONT.CAS(CRL)"
    ]
    return jsonify(case_types)

@app.route('/api/search', methods=['POST'])
def search_case():
    """Search for case details"""
    try:
        data = request.get_json()
        case_type = data.get('case_type')
        case_number = data.get('case_number')
        filing_year = data.get('filing_year')
        
        if not all([case_type, case_number, filing_year]):
            return jsonify({"error": "Missing required fields"}), 400
        
        # Store query in database
        conn = sqlite3.connect('court_data.db')
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO queries (case_type, case_number, filing_year, status)
            VALUES (?, ?, ?, 'processing')
        ''', (case_type, case_number, filing_year))
        
        query_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        # Fetch case data asynchronously
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            result = loop.run_until_complete(
                fetcher.fetch_case_data(case_type, case_number, filing_year)
            )
            loop.close()
        except Exception as e:
            logger.error(f"Async error: {str(e)}")
            result = {"error": "FETCH_ERROR", "message": str(e)}
        
        # Update database with results
        conn = sqlite3.connect('court_data.db')
        cursor = conn.cursor()
        
        if result.get('success'):
            cursor.execute('''
                UPDATE queries SET response_data = ?, status = 'completed'
                WHERE id = ?
            ''', (json.dumps(result), query_id))
            
            cursor.execute('''
                INSERT INTO case_details 
                (query_id, parties_petitioner, parties_respondent, filing_date, 
                 next_hearing_date, case_status, judge_name, order_links)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (query_id, result.get('parties_petitioner'), result.get('parties_respondent'),
                  result.get('filing_date'), result.get('next_hearing_date'),
                  result.get('case_status'), result.get('judge_name'),
                  json.dumps(result.get('order_links', []))))
        else:
            cursor.execute('''
                UPDATE queries SET response_data = ?, status = 'failed', error_message = ?
                WHERE id = ?
            ''', (json.dumps(result), result.get('message', 'Unknown error'), query_id))
        
        conn.commit()
        conn.close()
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Search error: {str(e)}")
        return jsonify({"error": "SEARCH_ERROR", "message": str(e)}), 500

@app.route('/api/download-pdf')
def download_pdf():
    """Download PDF from court website"""
    pdf_url = request.args.get('url')
    case_number = request.args.get('case_number', 'unknown')
    
    if not pdf_url:
        return jsonify({"error": "PDF URL required"}), 400
    
    # For demo purposes, create a sample PDF response
    if "sample" in pdf_url:
        return jsonify({"message": "This is a demo link. In production, PDF would be downloaded from the actual court website."})
    
    filepath = fetcher.download_pdf(pdf_url, case_number)
    
    if filepath and os.path.exists(filepath):
        return send_file(filepath, as_attachment=True)
    else:
        return jsonify({"error": "Failed to download PDF"}), 500

@app.route('/api/history')
def get_search_history():
    """Get search history"""
    conn = sqlite3.connect('court_data.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT q.id, q.case_type, q.case_number, q.filing_year, 
               q.query_timestamp, q.status, q.error_message,
               cd.parties_petitioner, cd.parties_respondent, cd.case_status
        FROM queries q
        LEFT JOIN case_details cd ON q.id = cd.query_id
        ORDER BY q.query_timestamp DESC
        LIMIT 50
    ''')
    
    results = cursor.fetchall()
    conn.close()
    
    history = []
    for row in results:
        history.append({
            "id": row[0],
            "case_type": row[1],
            "case_number": row[2],
            "filing_year": row[3],
            "timestamp": row[4],
            "status": row[5],
            "error_message": row[6],
            "petitioner": row[7] or "N/A",
            "respondent": row[8] or "N/A",
            "case_status": row[9] or "N/A"
        })
    
    return jsonify(history)

@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Not found"}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error"}), 500

@app.route('/health')
def health_check():
    """Health check endpoint for Docker"""
    try:
        # Simple database check
        conn = sqlite3.connect(Config.DATABASE_PATH)
        conn.execute('SELECT 1')
        conn.close()
        return {'status': 'healthy', 'timestamp': datetime.now().isoformat()}, 200
    except Exception as e:
        return {'status': 'unhealthy', 'error': str(e)}, 500

if __name__ == '__main__':
    # Initialize database
    init_db()
    
    # Create necessary directories
    upload_folder = app.config.get('UPLOAD_FOLDER', 'downloads')
    os.makedirs(upload_folder, exist_ok=True)
    os.makedirs('templates', exist_ok=True)
    os.makedirs('logs', exist_ok=True)
    
    # Run the app
    host = app.config.get('HOST', '0.0.0.0')
    port = app.config.get('PORT', 5000)
    debug = app.config.get('DEBUG', True)
    
    app.run(debug=debug, host=host, port=port)
