from flask import Flask, request, jsonify, render_template
import requests
import base64
import os

app = Flask(__name__)

API_KEY = "AIzaSyDBjA2nC09js84JqxIi5_zCggHB0v3oYYk"
API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={API_KEY}"

@app.route('/')
def home():
    return render_template("newh.html")

@app.route('/detect', methods=['POST'])
def detect():
    try:
        if 'file' not in request.files:
            return jsonify({"error": "No file uploaded"}), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({"error": "No file selected"}), 400

        # Check file size (limit to 50MB for safety)
        file.seek(0, os.SEEK_END)
        file_size = file.tell()
        file.seek(0)
        if file_size > 50 * 1024 * 1024:  # 50MB
            return jsonify({"error": "File too large. Maximum size is 50MB."}), 400

        # Read the file and encode to base64
        file_data = file.read()
        encoded_data = base64.b64encode(file_data).decode('utf-8')

        # Determine if it's image or video and set appropriate prompt
        if file.mimetype.startswith('image/'):
            prompt_text = "Analyze this image and determine if it is a deepfake, AI-generated, or manipulated. Provide a confidence score from 0 to 100, where 100 means definitely fake/manipulated. Respond with only 'Real' or 'Fake' followed by the confidence percentage."
        elif file.mimetype.startswith('video/'):
            prompt_text = "Analyze this video and determine if it is a deepfake, AI-generated, or manipulated. Provide a confidence score from 0 to 100, where 100 means definitely fake/manipulated. Respond with only 'Real' or 'Fake' followed by the confidence percentage."
        else:
            return jsonify({"error": "Unsupported file type"}), 400

        # Prepare the request payload for Gemini API
        payload = {
            "contents": [
                {
                    "parts": [
                        {
                            "text": prompt_text
                        },
                        {
                            "inline_data": {
                                "mime_type": file.mimetype,
                                "data": encoded_data
                            }
                        }
                    ]
                }
            ]
        }

        headers = {
            "Content-Type": "application/json"
        }

        response = requests.post(API_URL, json=payload, headers=headers)
        response.raise_for_status()
        data = response.json()

        # Extract the response text
        if 'candidates' in data and len(data['candidates']) > 0:
            result_text = data['candidates'][0]['content']['parts'][0]['text'].strip()
            # Parse the result
            if result_text.startswith('Fake') or result_text.startswith('Deepfake'):
                result = 'Fake'
                confidence = result_text.split()[-1].replace('%', '')
            elif result_text.startswith('Real'):
                result = 'Real'
                confidence = result_text.split()[-1].replace('%', '')
            else:
                result = 'Unknown'
                confidence = '0'
        else:
            result = 'Error'
            confidence = '0'

        return jsonify({"result": result, "confidence": confidence})

    except requests.exceptions.RequestException as e:
        return jsonify({"error": str(e)}), 500
    except Exception as e:
        return jsonify({"error": f"Server error: {str(e)}"}), 500

if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)