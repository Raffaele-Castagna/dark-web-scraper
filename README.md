# Dark Web AI Scraper

A powerful, Dockerized OSINT tool that leverages Tor and Artificial Intelligence (OpenAI GPT / Google Gemini) to search, crawl, and summarize dark web content.

## Features

*   **AI-Powered Intelligence**: Automatically analyzes and summarizes dark web pages using OpenAI (GPT-3.5) or Google Gemini (Flash/Pro).
*   **Deep Crawling**: Goes beyond search results by visiting actual `.onion` sites to extract hidden content.
*   **Strict Filtering**: Uses advanced prompt engineering and keyword matching to filter out irrelevant noise, ensuring you only see what you searched for.
*   **Smart Fallback**: If AI services are unavailable or blocked, a local keyword matching engine ensures you still get relevant results.
*   **Tor Integration**: Built-in Tor proxy handles all `.onion` routing transparently.
*   **Report Generation**: Export your findings as a JSON intelligence report with a single click.
*   **Modern UI**: A clean, responsive web interface for easy searching and result viewing.

## Prerequisites

*   **Docker** and **Docker Compose** installed on your machine.
*   **API Key**:
    *   [OpenAI API Key](https://platform.openai.com/) (optional, for GPT support)
    *   [Google AI Studio Key](https://aistudio.google.com/) (optional, for Gemini support)

## Installation

1.  **Clone the repository**:
    ```bash
    git clone https://github.com/yourusername/dark-web-scraper.git
    cd dark-web-scraper
    ```

2.  **Configure Environment**:
    Create a `.env` file in the root directory and add your API keys:
    ```env
    OPENAI_API_KEY=sk-your-openai-key
    GOOGLE_API_KEY=your-google-gemini-key
    ```

3.  **Build and Run**:
    ```bash
    docker-compose up --build
    ```

4.  **Access the Interface**:
    Open your browser and navigate to `http://localhost:8000`.

## Usage

1.  **Select Model**: Choose between "Google Gemini" or "OpenAI" from the dropdown menu.
2.  **Enter Query**: Type your search term (e.g., "database leak", "network access").
3.  **Scan**: Click the "SCAN" button. The system will:
    *   Connect to Tor.
    *   Query multiple dark web search engines.
    *   Extract unique `.onion` links.
    *   Deep crawl the top results.
    *   Analyze content using AI to extract intelligence.
4.  **Review & Export**: View the summarized findings and click "DOWNLOAD INTELLIGENCE REPORT" to save them.

## Architecture

*   **Backend**: Python (FastAPI)
*   **Frontend**: HTML5, CSS3, JavaScript
*   **Proxy**: Tor (SOCKS5)
*   **AI**: OpenAI API / Google Generative AI SDK

## Disclaimer

**Educational Use Only**. This tool is designed for security researchers and OSINT analysts. The authors are not responsible for any misuse of this software. Accessing the dark web can be dangerous; proceed with caution and at your own risk.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
