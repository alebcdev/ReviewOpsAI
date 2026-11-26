import streamlit as st

from services.api_client import chat_with_dataset


dataset_id = st.session_state.get("active_dataset_id")

if dataset_id is None:
    confirmations = st.session_state.get(
        "ingestion_confirmation",
        {},
    )

    if confirmations:
        dataset_id = next(reversed(confirmations.values()))["dataset_id"]
        st.session_state["active_dataset_id"] = dataset_id

if dataset_id is None:
    with st.container(border=True):
        st.subheader("No active dataset")
        st.info("Import and confirm reviews to start a conversation.")
        st.page_link(
            "app_pages/import_reviews.py",
            label="Import reviews",
            icon=":material/upload_file:",
        )
else:
    st.caption(f"Active dataset: `{dataset_id}`")

    chat_key = f"chat_history_{dataset_id}"
    st.session_state.setdefault(chat_key, [])

    for message in st.session_state[chat_key]:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    user_question = st.chat_input(
        "Ask something about your customer reviews..."
    )

    if user_question:
        st.session_state[chat_key].append({
            "role": "user",
            "content": user_question,
        })

        with st.chat_message("user"):
            st.markdown(user_question)

        with st.chat_message("assistant"):
            try:
                with st.spinner("Analyzing your reviews..."):
                    response = chat_with_dataset(
                        dataset_id,
                        user_question,
                    )

                answer = response["answer"]
                st.markdown(answer)

                st.session_state[chat_key].append({
                    "role": "assistant",
                    "content": answer,
                })

            except RuntimeError as error:
                st.error(f"Agent error: {error}")
