from flask import Flask, jsonify, request, send_file
from flask_cors import CORS
import requests
from datetime import datetime
from fpdf import FPDF
import os
import io

app = Flask(__name__)
CORS(app)  # Enable CORS for frontend connection

# Configuration
THINGSPEAK_CHANNEL_ID = "2868646"  # Your channel ID
THINGSPEAK_READ_KEY = "W3V4KG2RUS82AJ9X"
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "AIzaSyAFCKgqhNrK_OhsSe6zbgKYFxWViLIr_II")
THINGSPEAK_BASE_URL = "https://api.thingspeak.com/channels"

# Field mapping for ThingSpeak
FIELD_MAPPING = {
    "field1": "turbidity",
    "field2": "tds",
    "field3": "water_temp",
    "field4": "humidity",
    "field5": "env_temp"
}


@app.route('/')
def home():
    """Health check endpoint"""
    return jsonify({
        "status": "online",
        "service": "Aqua Predict Chat Backend",
        "endpoints": [
            "/api/sensor-data",
            "/api/sensor-graph",
            "/api/predict",
            "/api/explain",
            "/api/chat",
            "/api/report"
        ]
    })


@app.route('/api/sensor-data', methods=['GET'])
def get_sensor_data():
    """Fetch latest sensor readings from ThingSpeak"""
    try:
        url = f"{THINGSPEAK_BASE_URL}/{THINGSPEAK_CHANNEL_ID}/feeds/last.json"
        params = {"api_key": THINGSPEAK_READ_KEY}
        
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        # Parse sensor values
        sensor_data = {
            "turbidity": float(data.get("field1", 0) or 0),
            "tds": float(data.get("field2", 0) or 0),
            "water_temp": float(data.get("field3", 0) or 0),
            "humidity": float(data.get("field4", 0) or 0),
            "env_temp": float(data.get("field5", 0) or 0),
            "timestamp": data.get("created_at", "")
        }
        
        return jsonify(sensor_data)
    
    except requests.exceptions.RequestException as e:
        return jsonify({"error": f"Failed to fetch sensor data: {str(e)}"}), 500
    except Exception as e:
        return jsonify({"error": f"Internal error: {str(e)}"}), 500


@app.route('/api/sensor-graph', methods=['GET'])
def get_sensor_graph():
    """Fetch last 20 readings for graph plotting"""
    try:
        url = f"{THINGSPEAK_BASE_URL}/{THINGSPEAK_CHANNEL_ID}/feeds.json"
        params = {
            "api_key": THINGSPEAK_READ_KEY,
            "results": 20
        }
        
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        feeds = data.get("feeds", [])
        
        # Organize data for graphing
        graph_data = {
            "timestamps": [],
            "turbidity": [],
            "tds": [],
            "water_temp": [],
            "humidity": [],
            "env_temp": []
        }
        
        for feed in feeds:
            graph_data["timestamps"].append(feed.get("created_at", ""))
            graph_data["turbidity"].append(float(feed.get("field1", 0) or 0))
            graph_data["tds"].append(float(feed.get("field2", 0) or 0))
            graph_data["water_temp"].append(float(feed.get("field3", 0) or 0))
            graph_data["humidity"].append(float(feed.get("field4", 0) or 0))
            graph_data["env_temp"].append(float(feed.get("field5", 0) or 0))
        
        return jsonify(graph_data)
    
    except requests.exceptions.RequestException as e:
        return jsonify({"error": f"Failed to fetch graph data: {str(e)}"}), 500
    except Exception as e:
        return jsonify({"error": f"Internal error: {str(e)}"}), 500


@app.route('/api/predict', methods=['GET'])
def predict_algae():
    """Predict algae risk level based on sensor data"""
    try:
        # Get latest sensor data
        url = f"{THINGSPEAK_BASE_URL}/{THINGSPEAK_CHANNEL_ID}/feeds/last.json"
        params = {"api_key": THINGSPEAK_READ_KEY}
        
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        turbidity = float(data.get("field1", 0) or 0)
        water_temp = float(data.get("field3", 0) or 0)
        
        # Prediction logic
        if turbidity > 40 and water_temp > 30:
            risk_level = "High"
            future_prediction = "High algae formation risk in 7 days"
            confidence = 0.92
        elif turbidity > 30:
            risk_level = "Medium"
            future_prediction = "Moderate algae formation risk in 7 days"
            confidence = 0.78
        else:
            risk_level = "Low"
            future_prediction = "Low algae formation risk in 7 days"
            confidence = 0.85
        
        return jsonify({
            "riskLevel": risk_level,
            "futurePrediction": future_prediction,
            "confidence": confidence,
            "turbidity": turbidity,
            "water_temp": water_temp
        })
    
    except Exception as e:
        return jsonify({"error": f"Prediction failed: {str(e)}"}), 500


@app.route('/api/explain', methods=['GET'])
def explain_prediction():
    """Explain the algae risk prediction"""
    try:
        # Get latest sensor data for context
        url = f"{THINGSPEAK_BASE_URL}/{THINGSPEAK_CHANNEL_ID}/feeds/last.json"
        params = {"api_key": THINGSPEAK_READ_KEY}
        
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        turbidity = float(data.get("field1", 0) or 0)
        water_temp = float(data.get("field3", 0) or 0)
        tds = float(data.get("field2", 0) or 0)
        
        # Generate explanation based on values
        explanation = []
        
        if turbidity > 40:
            explanation.append(f"High turbidity levels ({turbidity:.1f} NTU) indicate suspended particles in water, which provide surfaces for algae attachment and reduce light penetration.")
        elif turbidity > 30:
            explanation.append(f"Moderate turbidity levels ({turbidity:.1f} NTU) may contribute to algae growth.")
        else:
            explanation.append(f"Turbidity levels ({turbidity:.1f} NTU) are within acceptable range.")
        
        if water_temp > 30:
            explanation.append(f"Elevated water temperature ({water_temp:.1f}°C) accelerates algae metabolism and reproduction rates.")
        elif water_temp > 25:
            explanation.append(f"Water temperature ({water_temp:.1f}°C) is favorable for algae growth.")
        else:
            explanation.append(f"Water temperature ({water_temp:.1f}°C) is less conducive to rapid algae growth.")
        
        if tds > 500:
            explanation.append(f"High TDS ({tds:.0f} ppm) indicates elevated nutrient levels that can fuel algae blooms.")
        
        explanation.append("Regular monitoring and water treatment are recommended to maintain water quality.")
        
        return jsonify({
            "explanation": " ".join(explanation)
        })
    
    except Exception as e:
        return jsonify({"error": f"Explanation generation failed: {str(e)}"}), 500


@app.route('/api/chat', methods=['POST'])
def chat_with_gemini():
    """Chat endpoint using Gemini AI"""
    try:
        user_message = request.json.get('message', '')
        
        if not user_message:
            return jsonify({"error": "No message provided"}), 400
        
        # Prepare Gemini API request
        gemini_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GEMINI_API_KEY}"
        
        payload = {
            "contents": [{
                "parts": [{
                    "text": f"You are an expert in water quality management and algae prediction for IoT systems. Answer this question: {user_message}"
                }]
            }]
        }
        
        headers = {"Content-Type": "application/json"}
        
        response = requests.post(gemini_url, json=payload, headers=headers, timeout=30)
        response.raise_for_status()
        
        gemini_data = response.json()
        
        # Extract the response text
        reply_text = gemini_data.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "No response generated")
        
        return jsonify({
            "reply": reply_text
        })
    
    except requests.exceptions.RequestException as e:
        return jsonify({"error": f"Gemini API error: {str(e)}"}), 500
    except Exception as e:
        return jsonify({"error": f"Chat failed: {str(e)}"}), 500


@app.route('/api/report', methods=['GET'])
def generate_report():
    """Generate PDF report with sensor data and predictions"""
    try:
        # Fetch current sensor data
        url = f"{THINGSPEAK_BASE_URL}/{THINGSPEAK_CHANNEL_ID}/feeds/last.json"
        params = {"api_key": THINGSPEAK_READ_KEY}
        
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        turbidity = float(data.get("field1", 0) or 0)
        tds = float(data.get("field2", 0) or 0)
        water_temp = float(data.get("field3", 0) or 0)
        humidity = float(data.get("field4", 0) or 0)
        env_temp = float(data.get("field5", 0) or 0)
        
        # Determine risk level
        if turbidity > 40 and water_temp > 30:
            risk_level = "High"
        elif turbidity > 30:
            risk_level = "Medium"
        else:
            risk_level = "Low"
        
        # Create PDF
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", "B", 16)
        
        # Title
        pdf.cell(0, 10, "Aqua Predict Chat - Water Quality Report", ln=True, align="C")
        pdf.ln(10)
        
        # Report date
        pdf.set_font("Arial", "", 10)
        pdf.cell(0, 10, f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", ln=True)
        pdf.ln(5)
        
        # Sensor Data Section
        pdf.set_font("Arial", "B", 12)
        pdf.cell(0, 10, "Current Sensor Readings:", ln=True)
        pdf.set_font("Arial", "", 10)
        pdf.cell(0, 8, f"Turbidity: {turbidity:.2f} NTU", ln=True)
        pdf.cell(0, 8, f"TDS: {tds:.2f} ppm", ln=True)
        pdf.cell(0, 8, f"Water Temperature: {water_temp:.2f} C", ln=True)
        pdf.cell(0, 8, f"Humidity: {humidity:.2f} %", ln=True)
        pdf.cell(0, 8, f"Environment Temperature: {env_temp:.2f} C", ln=True)
        pdf.ln(10)
        
        # Risk Assessment Section
        pdf.set_font("Arial", "B", 12)
        pdf.cell(0, 10, "Algae Risk Assessment:", ln=True)
        pdf.set_font("Arial", "", 10)
        pdf.cell(0, 8, f"Risk Level: {risk_level}", ln=True)
        pdf.ln(5)
        
        # Explanation Section
        pdf.set_font("Arial", "B", 12)
        pdf.cell(0, 10, "Analysis:", ln=True)
        pdf.set_font("Arial", "", 10)
        
        explanation = []
        if turbidity > 40:
            explanation.append(f"High turbidity ({turbidity:.1f} NTU) indicates poor water clarity.")
        if water_temp > 30:
            explanation.append(f"Elevated temperature ({water_temp:.1f}C) promotes algae growth.")
        if tds > 500:
            explanation.append(f"High TDS ({tds:.0f} ppm) suggests elevated nutrients.")
        
        if not explanation:
            explanation.append("Water parameters are within acceptable ranges.")
        
        pdf.multi_cell(0, 8, " ".join(explanation))
        pdf.ln(10)
        
        # Recommendations
        pdf.set_font("Arial", "B", 12)
        pdf.cell(0, 10, "Recommendations:", ln=True)
        pdf.set_font("Arial", "", 10)
        
        if risk_level == "High":
            pdf.multi_cell(0, 8, "Immediate action required: Increase filtration, reduce organic load, consider algaecide treatment.")
        elif risk_level == "Medium":
            pdf.multi_cell(0, 8, "Monitor closely: Improve water circulation, maintain filtration systems.")
        else:
            pdf.multi_cell(0, 8, "Continue regular monitoring and maintenance protocols.")
        
        # Save PDF to BytesIO object
        pdf_output = io.BytesIO()
        pdf_content = pdf.output(dest='S').encode('latin-1')
        pdf_output.write(pdf_content)
        pdf_output.seek(0)
        
        return send_file(
            pdf_output,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'aqua_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
        )
    
    except Exception as e:
        return jsonify({"error": f"Report generation failed: {str(e)}"}), 500


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)