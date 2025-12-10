import requests
import fitz  # PyMuPDF
import os
import tempfile
import sys
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Suppress MuPDF errors
# Redirect stderr to devnull for fitz operations if possible, or use fitz specific tools
# fitz.TOOLS.mupdf_display_errors(False) # This might not be available in all versions
# We will use a context manager to redirect stderr during fitz operations

class SuppressStderr:
    def __enter__(self):
        # Open a pair of null files
        self.null_fds = [os.open(os.devnull, os.O_RDWR) for x in range(2)]
        # Save the actual stdout (1) and stderr (2) file descriptors.
        self.save_fds = [os.dup(1), os.dup(2)]
        # Assign the null pointers to stdout and stderr.
        os.dup2(self.null_fds[0], 1)
        os.dup2(self.null_fds[1], 2)

    def __exit__(self, *_):
        # Re-assign the real stdout/stderr back to (1) and (2)
        os.dup2(self.save_fds[0], 1)
        os.dup2(self.save_fds[1], 2)
        # Close the null files
        for fd in self.null_fds + self.save_fds:
            os.close(fd)

def get_robust_session():
    session = requests.Session()
    retry = Retry(
        total=3,
        read=3,
        connect=3,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount('http://', adapter)
    session.mount('https://', adapter)
    return session

def download_pdf(url):
    """
    Downloads a PDF from a URL to a temporary file.
    """
    session = get_robust_session()
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.114 Safari/537.36'}
        response = session.get(url, stream=True, headers=headers, timeout=15)
        response.raise_for_status()
        
        fd, path = tempfile.mkstemp(suffix=".pdf")
        with os.fdopen(fd, 'wb') as tmp:
            for chunk in response.iter_content(chunk_size=8192):
                tmp.write(chunk)
        return path
    except Exception as e:
        # print(f"Error downloading PDF from {url}: {e}") # Suppress noise
        return None

def extract_text_from_pdf(pdf_path):
    """
    Extracts text from a PDF file using PyMuPDF.
    """
    text = ""
    try:
        # Suppress MuPDF errors which print to stderr
        with SuppressStderr():
            doc = fitz.open(pdf_path)
            for page in doc:
                text += page.get_text()
            doc.close()
    except Exception as e:
        pass # Fail silently, we have fallback
    return text

def scrape_citations_from_web(url):
    """
    Fallback: Scrapes the web page for text if PDF download fails.
    """
    html_url = url
    if "arxiv.org/pdf/" in url:
        html_url = url.replace("/pdf/", "/abs/")
    elif "biorxiv.org/content/" in url and ".full.pdf" in url:
        html_url = url.replace(".full.pdf", ".full")
        
    # print(f"Attempting web scrape fallback: {html_url}")
    
    session = get_robust_session()
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = session.get(html_url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        return soup.get_text()
    except Exception as e:
        return ""

def find_doi_citations(text, foundational_dois):
    """
    Counts how many foundational DOIs are cited in the text.
    """
    text_lower = text.lower()
    matches = []
    
    for doi in foundational_dois:
        clean_doi = doi.strip().lower()
        if clean_doi in text_lower:
            matches.append(doi)
            
    return len(matches), matches
