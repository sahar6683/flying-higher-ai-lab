@st.cache_data(show_spinner=False)
def grade_retrieved_answer(question: str, ground_truth: str, answer: str) -> str:
    if not answer or "error" in answer.lower()[:40]:
        return "FAIL"

    api_key = os.environ.get("GEMINI_API_KEY") or st.secrets.get("GEMINI_API_KEY", "")
    client = genai.Client(api_key=api_key)

    prompt = f"""You are a benchmark grader. Compare the Model Answer against the Ground Truth Answer for the given Question.
Ignore minor wording differences, spacing (e.g., SmartCamera vs Smart Camera), currency decimals ($2,050,000.00 vs $2,050,000), extra caveats, or formatting.

Respond with ONLY ONE WORD:
- PASS: All key facts, entities, exclusions, and numbers from the Ground Truth are accurately present.
- PARTIAL: The main answer, core entities, or primary total is correct, BUT some secondary detail, individual breakdown, or exclusion is missing or inaccurate.
- FAIL: The core answer is wrong, completely off-topic, or claims the information cannot be found.

Question: {question}
Ground Truth: {ground_truth}
Model Answer: {answer}

Verdict (PASS, PARTIAL, or FAIL):"""

    for attempt in range(3):
        try:
            resp = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
            )
            verdict = (resp.text or "").strip().upper()
            if "PASS" in verdict:
                return "PASS"
            elif "PARTIAL" in verdict:
                return "PARTIAL"
            return "FAIL"
        except Exception as e:
            if attempt < 2:
                time.sleep(2 * (attempt + 1))
            else:
                st.warning(f"Grader error: {e}")
                return "PARTIAL"
