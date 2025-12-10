from pdf_processor import download_pdf, extract_text_from_pdf, scrape_citations_from_web, find_doi_citations
import os

def analyze_papers(papers, foundational_dois):
    """
    Analyzes a list of papers to count citations of foundational DOIs.
    """
    analyzed_papers = []
    
    print(f"Analyzing {len(papers)} papers against {len(foundational_dois)} foundational DOIs...")
    
    for paper in papers:
        print(f"Processing: {paper['title']}")
        
        text = ""
        pdf_path = download_pdf(paper['pdf_url'])
        
        if pdf_path:
            text = extract_text_from_pdf(pdf_path)
            # Clean up temp file
            try:
                os.remove(pdf_path)
            except:
                pass
        
        # Fallback if PDF failed or text is empty (sometimes PDFs are image-only or protected)
        if not text or len(text) < 100: 
            print("PDF text extraction failed or insufficient. Attempting web fallback...")
            text = scrape_citations_from_web(paper['pdf_url'])
            
        if text:
            count, matches = find_doi_citations(text, foundational_dois)
            paper['citation_count'] = count
            paper['cited_foundational'] = matches
        else:
            print("Could not extract text from PDF or Web.")
            paper['citation_count'] = 0
            paper['cited_foundational'] = []
            
        analyzed_papers.append(paper)
        
    return analyzed_papers

def rank_papers(analyzed_papers):
    """
    Ranks papers based on citation count (descending).
    """
    return sorted(analyzed_papers, key=lambda x: x['citation_count'], reverse=True)
