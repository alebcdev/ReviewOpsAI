import streamlit as st

from services.api_client import (
    check_api_health,
    confirm_ingestion,
    upload_csv,
    chat_with_dataset,
)


st.set_page_config(
    page_title="ReviewOps AI",
    page_icon="📊",
    layout="wide",
)


SUPPORTED_ROLES = {
    "review_text": "Review text (required)",
    "rating": "Rating",
    "product": "Product",
    "review_date": "Review date",
    "user_id": "User ID",
    "country": "Country",
    "source": "Source",
}


st.title("ReviewOps AI")
st.subheader("Customer Review Intelligence")

st.info(
    "Welcome to ReviewOps AI. "
    "Upload and analyze your customer reviews."
)

st.divider()

st.header("System status")

api_available, api_message = check_api_health()

if api_available:
    st.success(api_message)
else:
    st.error(api_message)

st.divider()

st.header("Upload customer reviews")

uploaded_file = st.file_uploader(
    "Select a CSV file",
    type=["csv"],
    help="Maximum file size: 25 MB.",
)

if uploaded_file is not None:
    file_size = uploaded_file.size

    st.write(f"**File:** {uploaded_file.name}")
    st.write(f"**Size:** {file_size / (1024 * 1024):.2f} MB")

    if file_size > 25 * 1024 * 1024:
        st.error("The file exceeds the 25 MB limit.")

    elif st.button(
        "Upload and inspect CSV",
        type="primary",
        disabled=not api_available,
    ):
        try:
            with st.spinner("Uploading and inspecting your CSV..."):
                result = upload_csv(
                    uploaded_file.name,
                    uploaded_file.getvalue(),
                )

            st.session_state["ingestion_result"] = result
            st.session_state.pop("ingestion_confirmation", None)

        except RuntimeError as error:
            st.error(f"Upload failed: {error}")


if "ingestion_result" in st.session_state:
    result = st.session_state["ingestion_result"]
    ingestion_id = result["ingestion_id"]
    mapping_details = result["mapping_details"]

    st.divider()
    st.subheader("Inspection results")

    st.success("CSV uploaded and inspected successfully.")

    st.write(f"**Filename:** {result['filename']}")
    st.code(ingestion_id, language=None)

    st.write("**Detected columns and metadata**")
    st.json(result["metadata"])

    st.write("**Automatic column detection**")
    st.dataframe(
        mapping_details["columns"],
        use_container_width=True,
    )

    st.write("**Data preview**")
    st.dataframe(
        result["preview"],
        use_container_width=True,
    )

    st.divider()
    st.subheader("Review column mapping")

    st.write(
        "Check the suggested assignments and correct them "
        "if necessary before confirming the ingestion."
    )

    column_options = [
        {
            "position": column["column_position"],
            "name": column["original_name"],
        }
        for column in mapping_details["columns"]
    ]

    available_positions = [
        column["position"] for column in column_options
    ]

    selected_mapping = {}

    for role, label in SUPPORTED_ROLES.items():
        default_position = mapping_details["mapping"].get(role)

        options = [None] + available_positions

        if default_position not in options:
            default_position = None

        selected_position = st.selectbox(
            label,
            options=options,
            index=options.index(default_position),
            format_func=lambda position: (
                "Not assigned"
                if position is None
                else next(
                    (
                        f"{column['name']} (column {position})"
                        for column in column_options
                        if column["position"] == position
                    ),
                    f"Column {position}",
                )
            ),
            key=f"mapping_{ingestion_id}_{role}",
        )

        selected_mapping[role] = selected_position

    assigned_positions = [
        position
        for position in selected_mapping.values()
        if position is not None
    ]

    has_duplicates = len(assigned_positions) != len(
        set(assigned_positions)
    )

    missing_review_text = selected_mapping["review_text"] is None

    if has_duplicates:
        st.error(
            "A column cannot be assigned to more than one role."
        )

    if missing_review_text:
        st.error("The review_text column is mandatory.")

    if not has_duplicates and not missing_review_text:
        st.success("Column mapping is valid.")

    st.write("**Selected mapping**")
    st.json(selected_mapping)

    if ingestion_id not in st.session_state.get(
        "ingestion_confirmation",
        {},
    ):
        if st.button(
            "Confirm ingestion and save reviews",
            type="primary",
            disabled=(
                not api_available
                or has_duplicates
                or missing_review_text
            ),
        ):
            automatic_mapping = mapping_details["mapping"]

            manual_corrections = {
                role: position
                for role, position in selected_mapping.items()
                if position != automatic_mapping.get(role)
            }

            try:
                with st.spinner(
                    "Normalizing and saving reviews..."
                ):
                    confirmation = confirm_ingestion(
                        ingestion_id,
                        manual_corrections,
                    )

                st.session_state.setdefault(
                    "ingestion_confirmation",
                    {},
                )[ingestion_id] = confirmation

                st.rerun()

            except RuntimeError as error:
                st.error(f"Ingestion confirmation failed: {error}")

    confirmation = st.session_state.get(
        "ingestion_confirmation",
        {},
    ).get(ingestion_id)

    if confirmation:
        st.divider()
        st.subheader("Ingestion completed")

        st.success(
            "Reviews were successfully processed and saved."
        )

        st.write(f"**Dataset ID:** `{confirmation['dataset_id']}`")
        st.write(f"**Status:** {confirmation['status']}")

        col1, col2, col3 = st.columns(3)

        col1.metric("Total rows", confirmation["row_count"])
        col2.metric(
            "Valid rows",
            confirmation["valid_row_count"],
        )
        col3.metric(
            "Invalid rows",
            confirmation["invalid_row_count"],
        )

        with st.expander("Final column mapping"):
            st.json(confirmation["mapping_details"])

        with st.expander("Processing summary"):
            st.json(confirmation["summary"])



    if confirmation:
        st.divider()
        st.subheader("Chat with your reviews")

        st.write(
            "Ask questions about the reviews in this dataset. "
            "The AI agent will use the available data to answer."
        )

        chat_key = f"chat_history_{confirmation['dataset_id']}"

        if chat_key not in st.session_state:
            st.session_state[chat_key] = []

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
                            confirmation["dataset_id"],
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


st.divider()

st.caption("ReviewOps AI · Under development")
