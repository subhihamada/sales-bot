import streamlit as st
import pandas as pd
import requests
import base64
import os
from datetime import datetime

# --- Page Configuration ---
st.set_page_config(page_title="AI Sales Assistant", page_icon="🛍️", layout="wide")

# --- Custom Styling (CSS) ---
st.markdown("""
    <style>
    .product-card {
        background-color: #ffffff; border-radius: 12px; padding: 15px;
        border-right: 6px solid #2ecc71; box-shadow: 0 4px 12px rgba(0,0,0,0.08);
        margin-top: 10px; margin-bottom: 5px; direction: rtl; text-align: right;
    }
    .product-title { color: #1a1a1a; font-size: 18px; font-weight: bold; }
    .product-price { color: #2ecc71; font-size: 16px; font-weight: bold; }
    .order-success { 
        background-color: #e8f5e9; color: #2e7d32; padding: 15px; 
        border-radius: 8px; text-align: center; font-weight: bold; 
    }
    .stExpander { border: none !important; box-shadow: none !important; }
    </style>
    """, unsafe_allow_html=True)

# --- Configuration & Secrets ---
# Note: Set GEMINI_API_KEY in your .streamlit/secrets.toml or Streamlit Cloud settings
API_KEY = st.secrets.get("GEMINI_API_KEY", "")
DATA_FILE = "products.csv"
ORDERS_FILE = "orders.csv"


# --- Function: Log Orders ---
def save_order(product_name, customer_name, phone, address):
    """Saves confirmed customer orders to a CSV file."""
    new_order = {
        "Date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "Product": product_name,
        "Customer": customer_name,
        "Phone": f"'{phone}",  # Prefixed with ' to preserve leading zeros in Excel
        "Address": address
    }
    df_order = pd.DataFrame([new_order])
    df_order.to_csv(ORDERS_FILE, mode='a', header=not os.path.exists(ORDERS_FILE), index=False, encoding='utf-8-sig')


# --- Function: Load Inventory Data ---
@st.cache_data
def load_data():
    """Loads product data from the local CSV file."""
    if os.path.exists(DATA_FILE):
        df = pd.read_csv(DATA_FILE)
        required_cols = ['Title', 'Variant Price', 'Variant Inventory Qty', 'Body (HTML)', 'Image Src']
        available_cols = [c for c in required_cols if c in df.columns]
        return df[available_cols]
    return None


# Load product data
df_products = load_data()

# Initialize Chat History
if "messages" not in st.session_state:
    st.session_state.messages = []

# --- UI Header ---
st.title("🛍️ AI Sales Assistant")
st.info("Ask about our products or place an order directly!")

# Display Chat History
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"], unsafe_allow_html=True)

# --- Chat Input & Logic ---
user_input = st.chat_input("Ask about a product or order now...")

with st.sidebar:
    st.header("⚙️ Controls")
    if st.button("🗑️ Clear Chat"):
        st.session_state.messages = []
        st.rerun()
    st.divider()
    st.caption("Powered by Gemini AI")

if user_input:
    # Append user message
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    # Prepare Context from Inventory
    context_data = ""
    if df_products is not None:
        context_data = df_products[['Title', 'Variant Price']].to_string(index=False)

    # API Endpoint
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent?key={API_KEY}"

    # System Instructions
    system_prompt = f"""
    You are a professional sales assistant for an e-commerce store.
    1. Respond in a friendly, natural tone (Levantine/Jordanian dialect is preferred if applicable).
    2. Do NOT use HTML tags in your plain text response.
    3. Use exact product names as found in the data.
    4. If a customer wants to buy, ask for: (Name, Phone, Address).
    5. Once data is complete, output exactly: [CONFIRMED_ORDER: Product | Name | Phone | Address]

    Inventory Data:
    {context_data}
    """

    # Prepare Payload
    contents = [{"role": m["role"] if m["role"] == "user" else "model", "parts": [{"text": m["content"]}]} for m in
                st.session_state.messages]
    payload = {"contents": contents, "system_instruction": {"parts": [{"text": system_prompt}]}}

    # Assistant Response
    with st.chat_message("assistant"):
        with st.spinner("Processing..."):
            try:
                if not API_KEY:
                    st.error("API Key missing. Please configure it in secrets.")
                else:
                    response = requests.post(url, json=payload)
                    res_json = response.json()

                    if 'candidates' in res_json:
                        full_reply = res_json['candidates'][0]['content']['parts'][0]['text']
                        clean_reply = full_reply

                        # Handle Order Processing
                        if "[CONFIRMED_ORDER:" in full_reply:
                            try:
                                info_part = full_reply.split("[CONFIRMED_ORDER:")[1].split("]")[0]
                                info = [i.strip() for i in info_part.split("|")]
                                save_order(info[0], info[1], info[2], info[3])
                                clean_reply = full_reply.split("[CONFIRMED_ORDER:")[
                                                  0] + "<div class='order-success'>✅ Order confirmed! We will contact you soon.</div>"
                            except Exception:
                                pass

                        # Display Text Response
                        st.markdown(f"<div style='direction: rtl; text-align: right;'>{clean_reply}</div>",
                                    unsafe_allow_html=True)

                        # Display Product Cards if mentioned
                        if df_products is not None:
                            for _, row in df_products.iterrows():
                                p_name = str(row['Title'])
                                if p_name.lower() in clean_reply.lower():
                                    st.markdown(f"""
                                        <div class='product-card'>
                                            <div class='product-title'>✨ {p_name}</div>
                                            <div class='product-price'>Price: {row['Variant Price']}</div>
                                        </div>
                                    """, unsafe_allow_html=True)

                        st.session_state.messages.append({"role": "assistant", "content": clean_reply})
                    else:
                        st.error("Error connecting to AI model. Check API key or limits.")
            except Exception as e:
                st.error(f"⚠️ Technical Error: {str(e)}")