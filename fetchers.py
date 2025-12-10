import arxiv
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import feedparser
from datetime import datetime, timedelta, timezone
import time

def get_robust_session():
    """
    Creates a requests session with retry logic.
    """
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

def fetch_arxiv_papers(topic, days=2):
    """
    Fetches papers from arXiv published in the last N days matching the topic.
    """
    print(f"Fetching arXiv papers for topic: {topic} (last {days} days)...")
    
    # max_results=None means fetch all matches. 
    # We rely on the date check to stop.
    search = arxiv.Search(
        query=topic,
        max_results=None, 
        sort_by=arxiv.SortCriterion.SubmittedDate,
        sort_order=arxiv.SortOrder.Descending
    )

    papers = []
    cutoff_date = datetime.now(timezone.utc) - timedelta(days=days)

    client = arxiv.Client(page_size=100, delay_seconds=3, num_retries=3)
    
    try:
        for result in client.results(search):
            # Check if the paper is within the date range
            # Note: result.published is when it was first published. 
            # result.updated is when it was last updated.
            # We usually care about published date for "new papers".
            if result.published > cutoff_date:
                papers.append({
                    'title': result.title,
                    'authors': [a.name for a in result.authors],
                    'published': result.published,
                    'pdf_url': result.pdf_url,
                    'entry_id': result.entry_id,
                    'doi': result.doi,
                    'source': 'arXiv',
                    'summary': result.summary
                })
            else:
                # Since results are sorted by date descending, we can stop once we hit older papers
                # However, sometimes there's slight jitter in sort vs date, so maybe check a buffer?
                # But usually strictly sorted by SubmittedDate.
                break
    except Exception as e:
        print(f"Error fetching arXiv papers: {e}")
            
    print(f"Found {len(papers)} papers on arXiv.")
    return papers

def fetch_biorxiv_papers(topic, days=2):
    """
    Fetches papers from bioRxiv published in the last N days.
    Handles pagination.
    """
    print(f"Fetching bioRxiv papers for topic: {topic} (last {days} days)...")
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    date_range = f"{start_date.strftime('%Y-%m-%d')}/{end_date.strftime('%Y-%m-%d')}"
    
    session = get_robust_session()
    papers = []
    cursor = 0
    total_expected = None
    
    while True:
        url = f"https://api.biorxiv.org/details/biorxiv/{date_range}/{cursor}/json"
        try:
            response = session.get(url, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            # Check messages for pagination info
            messages = data.get('messages', [{}])[0]
            total = int(messages.get('total', 0))
            count = messages.get('count')
            
            if total_expected is None:
                total_expected = total
                print(f"BioRxiv API reports {total} total papers in range. Fetching...")

            if 'collection' in data:
                for item in data['collection']:
                    title = item.get('title', '').lower()
                    abstract = item.get('abstract', '').lower()
                    topic_lower = topic.lower()
                    
                    # Basic keyword filtering
                    if topic_lower in title or topic_lower in abstract:
                        papers.append({
                            'title': item['title'],
                            'authors': item['authors'],
                            'published': item['date'],
                            'pdf_url': f"https://www.biorxiv.org/content/{item['doi']}v1.full.pdf",
                            'doi': item['doi'],
                            'source': 'bioRxiv',
                            'summary': item['abstract']
                        })
            
            # Pagination logic
            # count is the number of items in this response (usually 100)
            # cursor should be incremented by count (or just +100 if API is fixed page size)
            # The API docs say: details/[server]/[interval]/[cursor]
            # And cursor is the offset.
            
            if not count or count == 0:
                break
                
            cursor += count
            
            if cursor >= total:
                break
                
            # Be nice to the API
            time.sleep(0.5)
            
        except Exception as e:
            print(f"Error fetching bioRxiv papers at cursor {cursor}: {e}")
            break
            
    print(f"Found {len(papers)} papers on bioRxiv matching topic.")
    return papers
