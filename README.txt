# AI Sales Assistant Bot 🛍️

A Streamlit-based chatbot integrated with Google Gemini AI to manage e-commerce sales, product inquiries, and automated order logging.

## Features
- **Smart Product Search:** Uses context from a CSV file to answer customer questions.
- **Order Management:** Automatically parses and saves customer orders to `orders.csv`.
- **Modern UI:** Clean, responsive interface with custom CSS.
- **Privacy Focused:** Supports Streamlit Secrets for API key protection.

## Setup
1. Clone the repository.
2. Install dependencies: `pip install streamlit pandas requests`
3. Add your `products.csv` to the root folder.
4. Configure your API Key in `.streamlit/secrets.toml`:
   ```toml
   GEMINI_API_KEY = "YOUR_API_KEY"