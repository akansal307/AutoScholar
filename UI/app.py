import streamlit as st

from agents.writer import WriterAgent
from agents.critic import CriticAgent

st.set_page_config(
    page_title="AutoScholar",
    page_icon="📚",
    layout="wide"
)

if "result" not in st.session_state:
    st.session_state.result = None

if "saved_topic" not in st.session_state:
    st.session_state.saved_topic = ""

st.title("📚 AutoScholar")
st.subheader("Multi-Agent Research Assistant")

st.write(
    "Generate a literature review from research paper abstracts "
    "and check the claims against their supporting evidence."
)

st.info(
    "Prototype mode: the current WriterAgent extracts sentences "
    "from abstracts, while CriticAgent checks textual overlap."
)

st.divider()

st.header("1. Enter Research Details")

topic = st.text_input(
    "Research Topic",
    placeholder="Example: Machine Learning in Healthcare"
)

papers = []

with st.form("research_form"):

    st.write("Enter details for up to three research papers.")

    for i in range(1, 4):

        st.subheader(f"Research Paper {i}")

        title = st.text_input(
            f"Paper {i} Title",
            key=f"title_{i}"
        )

        authors = st.text_input(
            f"Paper {i} Authors",
            key=f"authors_{i}"
        )

        year = st.text_input(
            f"Paper {i} Year",
            key=f"year_{i}"
        )

        abstract = st.text_area(
            f"Paper {i} Abstract",
            height=120,
            key=f"abstract_{i}"
        )

        papers.append({
            "title": title,
            "authors": authors,
            "year": year,
            "abstract": abstract
        })

    submitted = st.form_submit_button(
        "Generate Literature Review"
    )

if submitted:

    st.session_state.result = None

    valid_papers = [
        paper for paper in papers
        if paper["abstract"].strip()
    ]

    if not topic.strip():

        st.error("Please enter a research topic.")

    elif not valid_papers:

        st.error("Please provide at least one paper abstract.")

    else:

        try:

            writer = WriterAgent()
            critic = CriticAgent()

            st.session_state.result = writer.verify_review(
                valid_papers,
                critic
            )

            st.session_state.saved_topic = topic

        except Exception as error:

            st.error(f"Something went wrong: {error}")


if st.session_state.result is not None:

    result = st.session_state.result

    st.divider()
    st.header("2. Generated Literature Review")

    st.markdown(
        f"**Research Topic:** {st.session_state.saved_topic}"
    )

    st.text(result["review"])

    st.download_button(
        label="Download Literature Review",
        data=result["review"],
        file_name="literature_review.txt",
        mime="text/plain"
    )

    st.divider()
    st.header("3. Claim Verification")

    verified_claims = result["verified_claims"]

    supported = sum(
        1 for claim in verified_claims
        if claim["status"] == "supported"
    )

    unsupported = sum(
        1 for claim in verified_claims
        if claim["status"] == "unsupported"
    )

    needs_review = sum(
        1 for claim in verified_claims
        if claim["status"] == "needs_review"
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Supported", supported)
    col2.metric("Unsupported", unsupported)
    col3.metric("Needs Review", needs_review)

    for i, claim in enumerate(verified_claims, start=1):

        with st.expander(
            f"Claim {i} — {claim['status'].replace('_', ' ').title()}"
        ):

            st.write("**Claim:**")
            st.write(claim["claim"])

            st.write("**Reason:**")
            st.write(claim["reason"])

            st.write("**Matched Terms:**")
            st.write(", ".join(claim["matched_terms"]) or "None")

            st.write("**Missing Terms:**")
            st.write(", ".join(claim["missing_terms"]) or "None")

    st.success("Literature review generated successfully!")

st.divider()

st.caption(
    "AutoScholar | Research Assistant Project | Prototype Dashboard"
)
