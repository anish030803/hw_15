# Paper Relevance Tracker (DOI Edition)

A powerful tool for researchers to automatically track, analyze, and rank new papers from arXiv and bioRxiv based on their relevance to a list of foundational research papers (DOIs).

## 🚀 Key Features

*   **Multi-Source Fetching**: Automatically retrieves the latest papers from **arXiv** and **bioRxiv** for any given topic.
*   **Smart Analysis**: Scans the full text of fetched papers to find citations of your specific "foundational" DOIs.
*   **Robust Processing**:
    *   Downloads and reads PDFs using `PyMuPDF`.
    *   **Web Fallback**: If PDF download fails or is protected, it automatically scrapes the abstract/webpage for text.
    *   **Error Handling**: Built-in retries for network requests and robust handling of corrupt files.
*   **Relevance Ranking**: Ranks papers based on the number of citations to your foundational list (High/Medium/Low priority).
*   **Beautiful UI**: Interactive terminal interface with progress bars, spinners, and formatted tables using `rich`.
*   **Detailed Reporting**: Exports a comprehensive Markdown report of findings for each run.

## 🛠 Prerequisites

*   **Python 3.8+**
*   **pip** (Python package installer)

## 📦 Installation

1.  **Clone the repository** (or download the files):
    ```bash
    git clone <repository_url>
    cd <repository_name>
    ```

2.  **Create a Virtual Environment** (Recommended):
    ```bash
    python3 -m venv venv
    source venv/bin/activate  # On Windows: venv\Scripts\activate
    ```

3.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

## 📋 Usage Setup

1.  **Prepare your Foundational DOIs**:
    Create a file named `foundational_dois.txt` in the project root. Add one DOI per line for the papers you consider "foundational" to your research.
    
    *Example `foundational_dois.txt`:*
    ```text
    10.1038/s41586-023-06792-0
    10.48550/arXiv.2502.18864
    10.1039/d4dd00013g
    ```

2.  **Run the Tracker**:
    ```bash
    python main.py
    ```

3.  **Follow the Prompts**:
    *   **Topic**: Enter the research topic you want to track (e.g., "Generative AI").
    *   **Days**: Enter how many days back you want to search (e.g., "7" for the last week).
    *   **DOI File**: Confirm the path to your foundational DOIs file.


## 📂 Project Structure

*   **`main.py`**: The entry point. Handles user interaction, coordinates the workflow, and displays results.
*   **`fetchers.py`**: Modules to query arXiv and bioRxiv APIs and normalize paper data.
*   **`pdf_processor.py`**: Handles downloading PDFs, extracting text via PyMuPDF, and web scraping fallbacks.
*   **`analyzer.py`**: Core logic for searching text for specific DOI strings and ranking papers.
*   **`foundational_dois.txt`**: User-provided list of DOIs to track citations for.
*   **`requirements.txt`**: List of Python library dependencies.

## 📝 Output

The tool generates a report named `results_YYYYMMDD_HHMMSS.md` containing:
*   Summary of run parameters.
*   List of ranked papers with links to PDFs.
*   Citation counts and specific matches found.
