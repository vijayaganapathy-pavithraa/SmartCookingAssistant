import os
import re
from flask import Flask, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
import pypdf

# Import modular services
from services.recipe_service import parse_recipe_text_gemini
from services.vision_service import detect_ingredient

# Load environment variables
load_dotenv()

app = Flask(__name__, static_folder='static')
PORT = int(os.environ.get("PORT", 8080))
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()

# Check if Gemini API is available
HAS_GEMINI = False
if GEMINI_API_KEY:
    try:
        import google.generativeai as genai
        genai.configure(api_key=GEMINI_API_KEY)
        HAS_GEMINI = True
        print("Gemini API key loaded successfully in main app.")
    except Exception as e:
        print(f"Error configuring Gemini SDK in main app: {e}")

# Active Recipe State
ACTIVE_RECIPE = {
    "title": "No Recipe Loaded",
    "ingredients": [],
    "steps": []
}

# Preloaded sample recipes
SAMPLE_RECIPES = [
    {
        "title": "Classic Tomato Garlic Pasta",
        "ingredients": [
            {"name": "pasta", "quantity": "200", "unit": "g"},
            {"name": "Roma Tomato", "quantity": "3", "unit": "whole"},
            {"name": "Fresh Garlic", "quantity": "4", "unit": "cloves"},
            {"name": "olive oil", "quantity": "2", "unit": "tbsp"},
            {"name": "Table Salt", "quantity": "1", "unit": "tsp"},
            {"name": "black pepper", "quantity": "0.5", "unit": "tsp"}
        ],
        "steps": [
            "Boil water in a large pot. Add a pinch of salt, then cook the pasta for 8-10 minutes until al dente.",
            "While pasta cooks, peel and slice the Fresh Garlic thin. Dice the Roma Tomatoes.",
            "Heat olive oil in a skillet over medium heat. Sauté the sliced garlic for 1-2 minutes until fragrant.",
            "Add the diced Roma Tomatoes and Table Salt to the skillet. Cook for 5-7 minutes until tomatoes break down into a sauce.",
            "Drain the pasta, reserving 1/4 cup of pasta water.",
            "Toss the pasta and reserved water into the skillet with the sauce. Season with black pepper and cook for 1 minute until coated. Serve hot."
        ]
    },
    {
        "title": "Spiced Potato Mash",
        "ingredients": [
            {"name": "Russet Potato", "quantity": "4", "unit": "large"},
            {"name": "Red Onion", "quantity": "1", "unit": "medium"},
            {"name": "butter", "quantity": "50", "unit": "g"},
            {"name": "milk", "quantity": "0.25", "unit": "cup"},
            {"name": "Chili Powder", "quantity": "0.5", "unit": "tsp"},
            {"name": "Table Salt", "quantity": "1", "unit": "tsp"}
        ],
        "steps": [
            "Wash, peel, and cube the Russet Potatoes. Boil in salted water for 15 minutes until fork-tender.",
            "Finely dice the Red Onion.",
            "Heat a little butter in a small pan, and sauté the diced Red Onion until translucent.",
            "Drain the potatoes. Add butter, milk, and Table Salt, then mash until smooth.",
            "Fold in the sautéed onions and Chili Powder.",
            "Adjust seasoning to taste and serve as a side dish."
        ]
    }
]

@app.route('/api/config', methods=['GET'])
def get_config():
    try:
        return jsonify({
            "has_gemini": HAS_GEMINI,
            "message": "Connected to Gemini API" if HAS_GEMINI else "Running in local simulation mode (no API key configured)"
        })
    except Exception as e:
        return jsonify({"error": f"Internal Server Error: {str(e)}"}), 500

@app.route('/api/samples', methods=['GET'])
def get_samples():
    try:
        return jsonify(SAMPLE_RECIPES)
    except Exception as e:
        return jsonify({"error": f"Internal Server Error: {str(e)}"}), 500

@app.route('/api/active-recipe', methods=['GET', 'POST'])
def handle_active_recipe():
    global ACTIVE_RECIPE
    try:
        if request.method == 'POST':
            recipe_data = request.json
            if recipe_data and "title" in recipe_data:
                ACTIVE_RECIPE = recipe_data
                return jsonify({"status": "success", "recipe": ACTIVE_RECIPE})
            return jsonify({"error": "Invalid recipe data"}), 400
        return jsonify(ACTIVE_RECIPE)
    except Exception as e:
        return jsonify({"error": f"Internal Server Error: {str(e)}"}), 500

@app.route('/api/upload-recipe', methods=['POST'])
def upload_recipe():
    global ACTIVE_RECIPE
    try:
        # Check if file is uploaded
        if 'file' in request.files:
            file = request.files['file']
            filename = secure_filename(file.filename)
            
            if not filename:
                return jsonify({"error": "Invalid filename"}), 400
                
            file_ext = os.path.splitext(filename)[1].lower()
            
            if file_ext == '.pdf':
                try:
                    pdf_reader = pypdf.PdfReader(file.stream)
                    text = ""
                    for page in pdf_reader.pages:
                        text += page.extract_text() or ""
                    
                    if not text.strip():
                        return jsonify({"error": "Could not extract text from PDF. It might be scanned/image-only."}), 400
                except Exception as e:
                    return jsonify({"error": f"Failed to parse PDF file: {str(e)}"}), 500
            elif file_ext in ['.txt', '.md']:
                try:
                    text = file.read().decode('utf-8')
                except Exception as e:
                    return jsonify({"error": f"Failed to read text file: {str(e)}"}), 500
            else:
                return jsonify({"error": "Unsupported file format. Please upload PDF, TXT, or MD."}), 400
        elif request.json and 'recipe_text' in request.json:
            text = request.json['recipe_text']
        else:
            return jsonify({"error": "No recipe file or text payload provided"}), 400

        # Delegate parsing to RecipeService
        recipe_data = parse_recipe_text_gemini(text, HAS_GEMINI)
        ACTIVE_RECIPE = recipe_data
        
        return jsonify({"status": "success", "recipe": ACTIVE_RECIPE})
        
    except Exception as e:
        return jsonify({"error": f"Recipe parsing failed: {str(e)}"}), 500

@app.route('/api/detect-ingredient', methods=['POST'])
def detect_ingredient_route():
    try:
        data = request.json or {}
        image_b64 = data.get("image")
        filename = data.get("filename", "")
        simulated_hint = data.get("simulated_hint", "")

        if not image_b64 and not simulated_hint:
            return jsonify({"error": "No image or simulation hint provided"}), 400

        # Delegate detection to VisionService
        result = detect_ingredient(
            image_b64=image_b64,
            filename=filename,
            simulated_hint=simulated_hint,
            has_gemini=HAS_GEMINI,
            active_recipe=ACTIVE_RECIPE
        )

        return jsonify(result)
        
    except Exception as e:
        return jsonify({"error": f"Ingredient detection failed: {str(e)}"}), 500

# Route to serve the frontend client
@app.route('/')
def index():
    return send_from_directory('static', 'index.html')

@app.route('/<path:path>')
def serve_static(path):
    return send_from_directory('static', path)

if __name__ == '__main__':
    os.makedirs('static', exist_ok=True)
    print(f"Starting server on port {PORT}...")
    app.run(host='0.0.0.0', port=PORT, debug=True)
