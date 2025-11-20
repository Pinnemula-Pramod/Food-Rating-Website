from flask import Flask, render_template, request
import os
import google.generativeai as genai
import json
import re

app = Flask(__name__, template_folder='templates')
app.config['UPLOAD_FOLDER'] = 'uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Gemini API setup
genai.configure(api_key="AIzaSyDgFQBYSXRsAOcL0bYlT8xZ9yXcHRWqpHU")  # Replace with your actual API keyS
model = genai.GenerativeModel("models/gemini-1.5-flash")

@app.route("/")
def login_function():
    return render_template("login.html")

@app.route("/home", methods=["GET", "POST"])
def main_function():
    if request.method == "POST":
        print("🟢 POST /home triggered")
        image = request.files.get("image")
        if not image:
            return render_template("index.html", extracted_text="No image uploaded.")

        filepath = os.path.join("static", image.filename)
        image.save(filepath)

        with open(filepath, "rb") as img_file:
            image_bytes = img_file.read()

        # Step 1: Improved Ingredient Extraction
        try:
            response = model.generate_content([
                {"text": """
You are an expert food label interpreter.
From this food label image, extract the actual ingredients only.
If minor quantities are implied (like "lightly salted"), annotate like "Salt (small amount)".
Return a clean comma-separated list like: Cashews, Salt (small amount), Edible oil.
No explanation, only the list.
"""}, 
                {"inline_data": {"mime_type": "image/jpeg", "data": image_bytes}}
            ], generation_config={"temperature": 0})

            extracted_text = response.text.strip()
            print("Extracted Ingredients:", extracted_text)

        except Exception as e:
            print("Error during extraction:", str(e))
            return render_template("index.html", extracted_text=f"Error during extraction: {str(e)}")

        ingredients = [i.strip() for i in extracted_text.split(",") if i.strip()]

        if not ingredients:
            return render_template("index.html", extracted_text="No ingredients detected.")

        # Step 2: Improved Rating Prompt
        prompt = f"""
You are a certified food safety evaluator.
Given this list of ingredients: {json.dumps(ingredients)}, rate each based on health impact.
- Assign scores from -10 (very harmful) to +10 (very healthy).
- Carcinogens, toxic substances, harmful additives = always -10.
- Healthy nutrients = +8 to +10.
- Neutral or minor impact ingredients = around 0.
Return ONLY this strict JSON format:
[
  {{"ingredient": "Salt (small amount)", "score": -2, "reason": "Minor sodium presence"}},
  ...
]
No extra text.
"""

        try:
            rating_response = model.generate_content(prompt, generation_config={"temperature": 0})
            response_text = rating_response.text.strip()
            print("Gemini Rating Response:", response_text)

            json_data = re.search(r'\[.*\]', response_text, re.DOTALL)
            if not json_data:
                raise ValueError("JSON not found in Gemini response.")

            rating_list = json.loads(json_data.group(0))

            adjusted_score = 0
            responses = []
            for item in rating_list:
                score = item.get("score", 0)
                ingredient = item.get("ingredient", "Unknown")
                reason = item.get("reason", "No reason provided.")

                if score < 0:
                    score *= 1.5
                elif score > 0:
                    score *= 1

                adjusted_score += score

                responses.append({
                    "ingredient": ingredient,
                    "score": round(score, 2),
                    "reason": reason
                })

            # Step 3: Dynamic Normalization
            num_ingredients = len(responses)
            max_possible = num_ingredients * 10
            min_possible = num_ingredients * -10
            normalized_score = (adjusted_score - min_possible) / (max_possible - min_possible)

            # Step 4: Flag dangerous products
            toxic_ingredients = [r for r in responses if r["score"] <= -10]
            if toxic_ingredients:
                food_rating = "Unhealthy"
                warning = f"⚠️ Contains harmful ingredients: {', '.join([r['ingredient'] for r in toxic_ingredients])}"
            else:
                if normalized_score >= 0.85:
                    food_rating = "Excellent"
                elif normalized_score >= 0.65:
                    food_rating = "Good"
                elif normalized_score >= 0.4:
                    food_rating = "Moderate"
                else:
                    food_rating = "Unhealthy"
                warning = None

            return render_template("rating.html", 
                food_rating=food_rating, 
                total_score=round(normalized_score, 2),
                responses=responses,
                warning=warning
            )

        except Exception as e:
            print("Error during rating:", str(e))
            return render_template("index.html", extracted_text=f"Error during scoring: {str(e)}")

    return render_template("index.html")

if __name__ == "__main__":
    app.run(debug=True)
