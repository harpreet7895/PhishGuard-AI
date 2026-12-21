
import streamlit as st
import joblib
import os

# PAGE CONFIGURATION
st.set_page_config(
    page_title="PhishGuard AI",
    page_icon="🛡️",
    layout="wide"
)

# LOAD TRAINED MODEL
MODEL_PATH = "models/email_model.pkl"

@st.cache_resource
def load_model():
    return joblib.load(MODEL_PATH)

try:
    model = load_model()
except Exception as e:
    st.error(f"Model loading failed: {e}")
    st.stop()


# CUSTOM DESIGN
st.markdown("""
<style>
.stApp {
    background: #080e1c;
    color: white;
}
h1, h2, h3 {
    color: #a5b4fc;
}
div.stButton > button {
    background: linear-gradient(90deg,#6366f1,#0ea5e9);
    color: white;
    border-radius: 10px;
    border: none;
    padding: 12px;
}
</style>
""", unsafe_allow_html=True)


# SIDEBAR
st.sidebar.title("🛡️ PhishGuard AI")

page = st.sidebar.radio(
    "Navigation",
    ["Dashboard", "Email Analyzer", "About"]
)


# DASHBOARD
if page == "Dashboard":

    st.title("Security Dashboard")
    st.caption("AI-Powered Email Threat Detection")

    st.info("Your live email statistics will appear here once database integration is added.")

    st.subheader("Machine Learning Model")
    st.success("Trained model loaded successfully!")


# EMAIL ANALYZER
elif page == "Email Analyzer":

    st.title("Email Threat Analyzer")
    st.write("Analyze email content using Machine Learning.")

    sender = st.text_input(
        "Sender Email",
        placeholder="example@domain.com"
    )

    subject = st.text_input(
        "Email Subject",
        placeholder="Enter email subject"
    )

    email_body = st.text_area(
        "Email Content",
        height=220,
        placeholder="Paste email content here..."
    )

    if st.button("Analyze Email", use_container_width=True):

        if not email_body.strip():
            st.warning("Please enter email content.")
        else:
            # Model trained on email text
            email_text = email_body

            try:
                prediction = model.predict([email_text])[0]

                st.subheader("Analysis Result")

                # Confirm label mapping from your training code
                if str(prediction).lower() in ["1", "phishing"]:
                    st.error("⚠️ Phishing Email Detected!")

                elif str(prediction).lower() in ["0", "safe", "legitimate"]:
                    st.success("✅ Legitimate Email")

                else:
                    st.warning(f"Model Prediction: {prediction}")

                st.caption("This prediction is automated and may be incorrect.")

            except Exception as e:
                st.error(f"Prediction failed: {e}")


# ABOUT
elif page == "About":

    st.title("About PhishGuard AI")

    st.write("""
    PhishGuard AI is a Machine Learning based
    email phishing detection system.

    Technologies:
    - Python
    - Streamlit
    - Scikit-learn
    - TF-IDF
    - Logistic Regression
    """)

    st.info("This application analyzes email text only.")
