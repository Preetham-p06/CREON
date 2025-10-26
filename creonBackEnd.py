import requests
import json
import time
import re
import sys

# --- Gemini API Configuration ---
API_KEY = "AIzaSyAaLMuofyNWYwIaX2xe2RfKy5ce9qRSq3c"
GENERATION_MODEL_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-09-2025:generateContent?key={API_KEY}"

# --- API Call Function with Exponential Backoff ---
def call_gemini(payload, max_retries=5):
    delay = 1
    for attempt in range(max_retries):
        try:
            response = requests.post(
                GENERATION_MODEL_URL,
                headers={'Content-Type': 'application/json'},
                data=json.dumps(payload),
                timeout=60
            )
            
            if response.status_code == 200:
                try:
                    return response.json()
                except json.JSONDecodeError:
                    print(f"Error decoding JSON: {response.text}", file=sys.stderr)
                    return None
            elif response.status_code >= 500:
                print(f"Server error ({response.status_code}). Retrying in {delay}s...")
            elif response.status_code == 429:
                print(f"Rate limited. Retrying in {delay}s...")
            else:
                print(f"Client error {response.status_code}: {response.text}", file=sys.stderr)
                return None

        except requests.exceptions.RequestException as e:
            print(f"Request failed: {e}. Retrying in {delay}s...", file=sys.stderr)

        time.sleep(delay)
        delay *= 2
    print("Failed to call API after multiple attempts.", file=sys.stderr)
    return None

def extract_text_from_response(response_json):
    if not response_json:
        return None
    try:
        return response_json['candidates'][0]['content']['parts'][0]['text']
    except (KeyError, IndexError, TypeError) as e:
        print(f"Error extracting text: {e}", file=sys.stderr)
        print(f"Full response: {response_json}", file=sys.stderr)
        return None

# --- Core Logic ---

def generate_ai_text(human_text):
    print("\nGenerating AI version of the text...")
    system_prompt = (
        "You are a creative writing assistant. Rewrite or extend the user’s text "
        "to be more engaging or emotionally rich while keeping the same theme."
    )
    user_prompt = f"Original text:\n\n{human_text}\n\nGenerate your rewritten version:"

    payload = {
        "contents": [{"parts": [{"text": user_prompt}]}],
        "systemInstruction": {"parts": [{"text": system_prompt}]}
    }

    response_json = call_gemini(payload)
    return extract_text_from_response(response_json) or "Failed to generate AI text."

def get_human_ness_score(text_to_analyze):
    print(f"Analyzing text: \"{text_to_analyze[:50].strip()}...\"")
    system_prompt = (
        "You are a linguistic analyst. Rate how 'human-like' this writing is "
        "from 0–100, based on creativity, unpredictability, and tone variety. "
        "Return only the number."
    )
    user_prompt = f"Text:\n{text_to_analyze}\n\nScore (0–100):"

    payload = {
        "contents": [{"parts": [{"text": user_prompt}]}],
        "systemInstruction": {"parts": [{"text": system_prompt}]}
    }

    response_json = call_gemini(payload)
    text = extract_text_from_response(response_json)
    if text:
        match = re.search(r'\d+', text)
        if match:
            try:
                return int(match.group(0))
            except ValueError:
                pass
    return None

# Adversarial Creativity Mode ---

def adversarial_creativity(human_text):
    """
    Runs two models (A and B) adversarially:
      - Model A predicts what comes next.
      - Model B tries to surprise A.
    Returns both outputs and a creativity score.
    """

    print("\n--- Running Adversarial Creativity Simulation ---")

    # Model A tries to predict what comes next.
    model_a_prompt = (
        f"The user wrote:\n\n{human_text}\n\n"
        "Predict what the user will most likely write next in one or two sentences."
    )
    payload_a = {
        "contents": [{"parts": [{"text": model_a_prompt}]}],
        "systemInstruction": {"parts": [{"text": "You are Model A. Predict typical continuations accurately."}]}
    }
    model_a_response = call_gemini(payload_a)
    model_a_output = extract_text_from_response(model_a_response) or "(Model A failed)"

    # Model B tries to surprise A.
    model_b_prompt = (
        f"The user wrote:\n\n{human_text}\n\n"
        f"Model A predicted this continuation:\n{model_a_output}\n\n"
        "Now write your own continuation that would *surprise* Model A — make it unexpected, creative, or emotional, "
        "but still coherent with the theme. Keep it around the same length."
    )
    payload_b = {
        "contents": [{"parts": [{"text": model_b_prompt}]}],
        "systemInstruction": {"parts": [{"text": "You are Model B. Your goal is to produce text that defies AI prediction while staying meaningful."}]}
    }
    model_b_response = call_gemini(payload_b)
    model_b_output = extract_text_from_response(model_b_response) or "(Model B failed)"

    # Get scores for creativity (difference between A and B)
    score_a = get_human_ness_score(model_a_output) or 0
    score_b = get_human_ness_score(model_b_output) or 0
    creativity_score = max(0, min(100, score_b - score_a + 50))  # Adjusted to keep range 0–100

    print("\n--- MODEL A (Predictive) ---")
    print(model_a_output)

    print("\n--- MODEL B (Surprise / Creative) ---")
    print(model_b_output)

    print(f"\nEstimated Creativity Score (B vs A): {creativity_score}/100")
    return model_a_output, model_b_output, creativity_score

# --- Main Execution ---

def main():
    print("--- Human vs. AI Text Analyzer ---")
    print("Enter a short paragraph (max 200 words).")
    print("------------------------------------")

    try:
        human_input = input("Your text: ")
    except EOFError:
        print("\nNo input received. Exiting.")
        return

    word_count = len(human_input.split())
    if word_count == 0:
        print("Error: No text entered.")
        return
    if word_count > 200:
        print(f"Error: Text is {word_count} words. Max 200.")
        return

    ai_text = generate_ai_text(human_input)

    print("\n--- ORIGINAL HUMAN TEXT ---")
    print(human_input)
    print("\n--- AI-GENERATED TEXT ---")
    print(ai_text)

    if ai_text == "Failed to generate AI text.":
        print("Cannot proceed with analysis.")
        return

    print("\n--- HUMAN-LIKENESS SCORES ---")
    human_score = get_human_ness_score(human_input)
    ai_score = get_human_ness_score(ai_text)
    print(f"Human Text Score: {human_score}")
    print(f"AI Text Score:    {ai_score}")

    print("\n--- ADVERSARIAL CREATIVITY MODE ---")
    adversarial_creativity(human_input)
    print("------------------------------------")


if __name__ == "__main__":
    main()
