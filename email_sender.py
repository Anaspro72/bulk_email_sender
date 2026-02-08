import streamlit as st
import pandas as pd
import smtplib
from email.message import EmailMessage
import time
import socket

# ------------------ PAGE CONFIG ------------------
st.set_page_config(page_title="Bulk Email Sender", layout="centered")
st.title("📧 Automated Bulk Email Sender (Gmail)")

# ------------------ CLEAR FUNCTION ------------------
def clear_all():
    if "smtp_server" in st.session_state:
        try:
            st.session_state.smtp_server.quit()
        except:
            pass
    st.session_state.clear()
    st.rerun()

# ------------------ SMTP CONNECTION (REUSE) ------------------
def get_smtp_connection(user, password):
    if "smtp_server" not in st.session_state:
        try:
            server = smtplib.SMTP("smtp.gmail.com", 587, timeout=30)
            server.starttls()
            server.login(user, password)
            st.session_state.smtp_server = server
        except (smtplib.SMTPException, socket.error) as e:
            st.error(f"❌ Gmail Login Failed: {e}")
            st.stop()
    return st.session_state.smtp_server

# ------------------ USER INPUT ------------------
gmail_user = st.text_input("Your Gmail Address")
gmail_app_password = st.text_input("Gmail App Password", type="password")

csv_file = st.file_uploader("Upload CSV File", type=["csv"])

email_subject = st.text_input("Email Subject")

st.markdown("### ✍️ Email Body Editor (HTML)")
email_body = st.text_area(
    "HTML supported",
    height=280,
    placeholder="<b>Dear Sir/Madam</b><br><br>Your message here."
)

st.markdown("### 👁️ Email Preview")
st.markdown(email_body, unsafe_allow_html=True)

attachments = st.file_uploader(
    "Upload Attachments (Required)",
    accept_multiple_files=True
)

col1, col2 = st.columns(2)
send_button = col1.button("🚀 Send Emails")
clear_button = col2.button("🧹 Clear All")

if clear_button:
    clear_all()

# ------------------ PRELOAD CSV ------------------
emails = []

if csv_file:
    try:
        df = pd.read_csv(csv_file)
        email_column = st.selectbox("Select Email Column", df.columns)
        emails = df[email_column].dropna().tolist()
    except Exception as e:
        st.error(f"❌ CSV Error: {e}")

# ------------------ SEND EMAILS ------------------
if send_button:

    # -------- VALIDATION --------
    if not all([gmail_user, gmail_app_password, emails, email_subject, email_body]):
        st.error("❌ Missing required fields.")
        st.stop()

    if not attachments:
        st.error("❌ Attachments are required.")
        st.stop()

    # -------- LIMIT BATCH SIZE --------
    MAX_BATCH = 150
    emails = emails[:MAX_BATCH]

    # -------- READ ATTACHMENTS ONCE --------
    attachment_data = []
    for file in attachments:
        data = file.getvalue()
        if not data:
            st.error(f"❌ Attachment '{file.name}' is empty.")
            st.stop()
        attachment_data.append((file.name, data))

    # -------- SMTP CONNECT (ONCE) --------
    server = get_smtp_connection(gmail_user, gmail_app_password)

    progress = st.progress(0)
    status = st.empty()

    success, failed = 0, []

    for i, recipient in enumerate(emails):

        msg = EmailMessage()
        msg["From"] = gmail_user
        msg["To"] = recipient
        msg["Subject"] = email_subject
        msg.add_alternative(email_body, subtype="html")

        for name, content in attachment_data:
            msg.add_attachment(
                content,
                maintype="application",
                subtype="octet-stream",
                filename=name
            )

        try:
            server.send_message(msg)
            success += 1
            status.success(f"✅ Sent to {recipient}")
        except Exception as e:
            failed.append(recipient)
            status.error(f"❌ Failed: {recipient}")

        progress.progress((i + 1) / len(emails))
        time.sleep(2)   # Gmail-safe delay

    # -------- CLEAN SHUTDOWN --------
    server.quit()
    del st.session_state.smtp_server

    st.success(f"🎉 Sent {success}/{len(emails)} emails")

    if failed:
        st.warning("⚠️ Failed emails:")
        st.write(failed)
