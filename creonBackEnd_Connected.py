"""
CREON – Creative Entropy Analyzer (Integrated Version)
------------------------------------------------------
✅ Run normally from terminal: python creonBackEnd.py
✅ Or start as a web API server: python creonBackEnd.py --server
Frontend endpoint: http://127.0.0.1:5000/analyze
"""

import sys, re, time, json, requests, argparse
from flask import Flask, request, jsonify
from flask_cors import CORS


# === CONFIGURATION ===
API_KEY = "AIzaSyBDS3C2vRm2Qj1lTwLaHrlS6XDqoJy5E1k"  # <-- put your Gemini API key here
GENERATION_MODEL_URL = (
    f"https://generativelanguage.googleapis.com/v1beta/models/"
    f"gemini-2.5-flash-preview-09-2025:generateContent?key={API_KEY}"
)

app = Flask(__name__)
CORS(app)
# === CORE FUNCTIONS ===
def call_gemini(payload, max_retries=5):
    delay = 1
    for _ in range(max_retries):
        try:
            r = requests.post(
                GENERATION_MODEL_URL,
                headers={"Content-Type": "application/json"},
                data=json.dumps(payload),
                timeout=60,
            )
            if r.status_code == 200:
                return r.json()
            elif r.status_code in [429] or r.status_code >= 500:
                time.sleep(delay)
                delay *= 2
            else:
                print("Gemini error:", r.text)
                return None
        except requests.exceptions.RequestException as e:
            print("Network error:", e)
            time.sleep(delay)
            delay *= 2
    return None

def extract_text(resp):
    try:
        return resp["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, TypeError):
        return None

def generate_ai_text(user_text):
    system_prompt = (
        "You are a creative writing assistant. Your task is to either skillfully "
        "rewrite the user's text to be more engaging or write a new short paragraph "
        "inspired by its themes. Maintain similar length."
    )
    user_prompt = f"Original text:\n\n{user_text}\n\nGenerate your new version:"
    payload = {
        "contents": [{"parts": [{"text": user_prompt}]}],
        "systemInstruction": {"parts": [{"text": system_prompt}]},
    }
    response_json = call_gemini(payload)
    return extract_text(response_json) or "Failed to generate AI text."

def get_human_ness_score(text):
    system_prompt = (
        "You are a linguistic analyst. Estimate how 'human-like' the following text is. "
        "Provide only a number from 0 to 100."
    )
    user_prompt = f"Text:\n{text}"
    payload = {
        "contents": [{"parts": [{"text": user_prompt}]}],
        "systemInstruction": {"parts": [{"text": system_prompt}]},
    }
    resp = call_gemini(payload)
    result = extract_text(resp)
    m = re.search(r"\d+", result or "")
    return int(m.group(0)) if m else None


def adversarial_creativity(user_text):
    """
    Runs two AI prompts adversarially:
    - Model A predicts the user's next text.
    - Model B tries to surprise Model A.
    Returns outputs and a creativity score.
    """
    # Model A: predictive
    model_a_prompt = f"User wrote:\n{user_text}\nPredict the next sentences accurately."
    payload_a = {
        "contents": [{"parts": [{"text": model_a_prompt}]}],
        "systemInstruction": {"parts": [{"text": "You are Model A. Predict what comes next."}]}
    }
    response_a = call_gemini(payload_a)
    output_a = extract_text(response_a) or "(Model A failed)"

    # Model B: surprise / creative
    model_b_prompt = (
        f"User wrote:\n{user_text}\nModel A predicted:\n{output_a}\n"
        "Now write something unexpected, creative, or emotional that still fits the theme."
    )
    payload_b = {
        "contents": [{"parts": [{"text": model_b_prompt}]}],
        "systemInstruction": {"parts": [{"text": "You are Model B. Your goal is to surprise Model A."}]}
    }
    response_b = call_gemini(payload_b)
    output_b = extract_text(response_b) or "(Model B failed)"

    # Model C: analysis and suggestions
    model_c_prompt = (
        f"Model A predicted:\n{output_a}\n\nModel B wrote:\n{output_b}\n\n"
        "Describe what Model B did correctly and differently from Model A, "
        "and what the user should subsequently try implementing."
    )
    payload_c = {
        "contents": [{"parts": [{"text": model_c_prompt}]}],
        "systemInstruction": {"parts": [{"text": "You are Model C. Analyze the differences in Model A and B's text, and give the user suggestions on how they can make their own text more creative."}]}
    }
    response_c = call_gemini(payload_c)
    output_c = extract_text(response_c) or "(Model C failed)"

    # Noise / randomness: small perturbation to creativity score
    score_a = get_human_ness_score(output_a) or 0
    score_b = get_human_ness_score(output_b) or 0
    import random
    noise = random.randint(-5, 5)  # +/-5 randomness
    creativity_score = max(0, min(100, (score_b - score_a + 50) + noise))

    return {
        "model_a": output_a,
        "model_b": output_b,
        "model_c": output_c,
        "creativity_score": creativity_score
    }



# === CORE ANALYSIS FUNCTION ===
def analyze_text_content(text):
    ai_text = generate_ai_text(text)
    human_score = get_human_ness_score(text)
    ai_score = get_human_ness_score(ai_text)

    adv = adversarial_creativity(text)

    output = {
        "original_text": text,
        "ai_text": ai_text,
        "human_score": human_score,
        "ai_score": ai_score,
        "model_a": adv["model_a"],
        "model_b": adv["model_b"],
        "model_c": adv["model_c"],
        "creativity_score": adv["creativity_score"]
    }

    print("\n=== Creativity Analysis ===")
    print("Original text:", text)
    print("\nAI-generated version:\n", ai_text)
    print(f"\nHuman-likeness (original): {human_score}")
    print(f"Human-likeness (AI): {ai_score}")
    print("\n--- Adversarial Creativity ---")
    print("Model A (predictive):", adv["model_a"])
    print("Model B (creative):", adv["model_b"])
    print("Model C (analysis):", adv["model_c"])
    print("Creativity Score:", adv["creativity_score"])
    print("===========================\n")

    return output


# === FLASK ENDPOINT ===
@app.route("/analyze", methods=["POST", "GET"])
def analyze_api():
    data = request.get_json()
    user_text = data.get("text", "")
    if not user_text.strip():
        return jsonify({"error": "Empty text"}), 400
    result = analyze_text_content(user_text)
    return jsonify(result)

# === ENTRY POINT ===
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--server", action="store_true", help="Run as Flask API server")
    args = parser.parse_args()

    if args.server:
        print("🚀 Starting CREON API server on http://127.0.0.1:8000")
        app.run(host="0.0.0.0", port=8000)
    else:
        user_input = input("Enter text to analyze: ").strip()
        analyze_text_content(user_input)
