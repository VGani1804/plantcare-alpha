import os
from flask import Flask, render_template, request, jsonify
from PIL import Image

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE_DIR = os.path.join(BASE_DIR, "templates")

app = Flask(__name__, template_folder=TEMPLATE_DIR)

CARE_ADVICE = {
    "Lá khỏe": (
        "Lá xanh tươi và khỏe mạnh. Duy trì lượng nước hiện tại, "
        "đặt cây ở nơi đủ ánh sáng phù hợp và theo dõi định kỳ."
    ),
    "Lá không khỏe": (
        "Lá có dấu hiệu bất thường (vàng, héo hoặc đốm/sâu bệnh). "
        "Hãy kiểm tra thêm tình trạng đất và mặt lá để chọn cách xử lý phù hợp."
    ),
    "Không phải lá": (
        "Ảnh chưa phải lá cây rõ ràng. Vui lòng đưa lá cây vào giữa khung hình "
        "hoặc chọn ảnh lá rõ nét hơn."
    ),
}


def _read_index_html():
    candidate_paths = [
        os.path.join(TEMPLATE_DIR, "index.html"),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates", "index.html"),
        os.path.join(os.getcwd(), "templates", "index.html"),
        os.path.join(os.getcwd(), "plantcare-vercel", "templates", "index.html"),
    ]
    for path in candidate_paths:
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as f:
                return f.read()
    return None


def analyze_image_lightweight(image_file):
    img = Image.open(image_file).convert("RGB").resize((128, 128))
    pixels = list(img.getdata())

    green_count = 0
    yellow_brown_count = 0
    total = max(len(pixels), 1)

    for r, g, b in pixels:
        if g > r + 14 and g > b + 10:
            green_count += 1
        elif r > 110 and g > 85 and b < 95:
            yellow_brown_count += 1

    g_ratio = green_count / total
    y_ratio = yellow_brown_count / total

    if g_ratio >= 0.22 and g_ratio >= y_ratio:
        label = "Lá khỏe"
        probs = {"Lá khỏe": 86.0, "Lá không khỏe": 10.0, "Không phải lá": 4.0}
    elif y_ratio >= 0.14 or g_ratio >= 0.08:
        label = "Lá không khỏe"
        probs = {"Lá khỏe": 14.0, "Lá không khỏe": 78.0, "Không phải lá": 8.0}
    else:
        label = "Không phải lá"
        probs = {"Lá khỏe": 6.0, "Lá không khỏe": 11.0, "Không phải lá": 83.0}

    return {
        "label": label,
        "confidence": probs[label],
        "probabilities": probs,
        "advice": CARE_ADVICE[label],
        "needs_soil_check": label == "Lá không khỏe",
    }


@app.route("/", methods=["GET"])
def index():
    html = _read_index_html()
    if html is not None:
        return html, 200, {"Content-Type": "text/html; charset=utf-8"}
    return render_template("index.html")


@app.route("/predict", methods=["POST"])
def predict():
    if "file" not in request.files or request.files["file"].filename == "":
        return jsonify({"error": "Vui lòng chọn một bức ảnh trước khi phân tích."}), 400

    try:
        result = analyze_image_lightweight(request.files["file"])
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": f"Không thể xử lý ảnh: {str(e)}"}), 500


if __name__ == "__main__":
    app.run(debug=True)