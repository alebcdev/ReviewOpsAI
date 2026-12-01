import streamlit as st


st.set_page_config(
    page_title="ReviewOps AI",
    page_icon=":material/star:",
    layout="wide",
)

st.session_state.setdefault("ingestion_result", None)
st.session_state.setdefault("ingestion_confirmation", {})
st.session_state.setdefault("pending_csv", None)
st.session_state.setdefault("active_dataset_id", None)

page = st.navigation(
    [
        st.Page(
            "app_pages/import_reviews.py",
            title="Import reviews",
            icon=":material/upload_file:",
            help="Upload, inspect, and confirm a customer review CSV.",
        ),
        st.Page(
            "app_pages/dashboard.py",
            title="Dashboard",
            icon=":material/dashboard:",
            default=True,
            help="A starting point for your customer review datasets.",
        ),
        st.Page(
            "app_pages/dataset_analytics.py",
            title="Dataset analytics",
            icon=":material/analytics:",
            help="Explore insights for a confirmed review dataset.",
        ),
        st.Page(
            "app_pages/assistant.py",
            title="AI assistant",
            icon=":material/chat:",
            help="Ask questions about the active confirmed dataset.",
        ),
    ],
    position="top",
)

st.title("ReviewOps AI", icon=":material/star:")
st.caption("Customer review intelligence")
st.header(page.title, icon=page.icon)

page.run()

st.caption("ReviewOps AI · Customer review intelligence")
