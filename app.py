import streamlit as st
import pandas as pd
import altair as alt
import os
import requests

# ---------------------------------------
# Load or initialize data
# ---------------------------------------
DATA_FILE = "expenses.csv"

def load_data():
    if os.path.exists(DATA_FILE):
        return pd.read_csv(DATA_FILE)
    else:
        return pd.DataFrame(columns=["Date", "Category", "Amount", "Note"])

def save_data(df):
    df.to_csv(DATA_FILE, index=False)

# ---------------------------------------
# REAL LLM Chatbot (Groq Llama-3)
# ---------------------------------------
def real_chatbot(user_message, history, df, api_key):

    url = "https://api.groq.com/openai/v1/chat/completions"

    # Convert dataframe into a readable summary
    expense_summary = "No expenses found." if df.empty else df.to_csv(index=False)

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}"
    }

    messages = [
        {"role": "system",
         "content": (
             "You are an intelligent finance assistant inside a Streamlit app. "
             "You help users understand their spending, analyze their expenses, "
             "explain charts, and give financial tips. "
             "Here is the user's current expense data:\n\n"
             + expense_summary
         )},
    ]

    # Add chat history
    for user, bot in history:
        messages.append({"role": "user", "content": user})
        messages.append({"role": "assistant", "content": bot})

    # Add current user message
    messages.append({"role": "user", "content": user_message})

    payload = {
        "model": "llama-3.1-8b-instant",
        "messages": messages,
        "temperature": 0.7
    }

    response = requests.post(url, json=payload, headers=headers)

    if response.status_code == 200:
        return response.json()["choices"][0]["message"]["content"]
    else:
        return f"Error: {response.text}"


# ---------------------------------------
# Streamlit App UI
# ---------------------------------------
st.set_page_config(page_title="Smart Expense Tracker + AI Chatbot", page_icon="🤖")

st.title("💰 Smart Expense Tracker + AI Chatbot")
st.write("Track your expenses and chat with an *actual AI assistant* built using Llama-3.")

df = load_data()

# Sidebar for API key
st.sidebar.header("🔑 API Key")
api_key = st.sidebar.text_input("Enter your Groq API Key", type="password")

if not api_key:
    st.sidebar.warning("Enter Groq API Key to enable the AI chatbot.")


# ---------------------------------------
# Add Expense
# ---------------------------------------
st.header("➕ Add Expense")

with st.form("expense_form"):
    date = st.date_input("Date")
    category = st.selectbox("Category", 
                            ["Food", "Travel", "Shopping", "Bills", "Entertainment", "Other"])
    amount = st.number_input("Amount (₹)", min_value=0.0, format="%.2f")
    note = st.text_input("Note (optional)")
    
    submitted = st.form_submit_button("Add")

if submitted:
    df = pd.concat([df, pd.DataFrame([{
        "Date": str(date),
        "Category": category,
        "Amount": amount,
        "Note": note
    }])], ignore_index=True)
    save_data(df)
    st.success("Expense added!")

st.header("📋 All Expenses")
st.dataframe(df, use_container_width=True)


st.header("📊 Summary")

if not df.empty:
    total_expense = df["Amount"].sum()
    st.metric("Total Expense", f"₹ {total_expense:.2f}")

    summary = df.groupby("Category")["Amount"].sum().reset_index()

    st.subheader("Category-wise Spending")
    chart = (
        alt.Chart(summary)
        .mark_bar()
        .encode(x="Category", y="Amount", tooltip=["Category", "Amount"])
    )
    st.altair_chart(chart, use_container_width=True)
else:
    st.info("Add expenses to see the summary.")

st.header("🤖 Chat with AI Assistant (Llama-3)")

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

user_input = st.text_input("Ask me anything about your expenses:")

if st.button("Ask AI"):
    if not api_key:
        st.error("Please enter a Groq API key first.")
    else:
        reply = real_chatbot(
            user_message=user_input,
            history=st.session_state.chat_history,
            df=df,
            api_key=api_key
        )
        st.session_state.chat_history.append((user_input, reply))

for user_msg, bot_msg in st.session_state.chat_history:
    st.markdown(f"**🧑 You:** {user_msg}")
    st.markdown(f"**🤖 Bot:** {bot_msg}")


st.header("⚠ Delete All Data")
if st.button("Delete All Expenses"):
    df = pd.DataFrame(columns=["Date", "Category", "Amount", "Note"])
    save_data(df)
    st.warning("All expenses cleared!")
