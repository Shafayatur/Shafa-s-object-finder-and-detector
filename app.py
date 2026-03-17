import streamlit as st
import requests
from PIL import Image
from PIL import ImageDraw
from dotenv import load_dotenv
import os

# ✅ Must be first Streamlit command
st.set_page_config(page_title="AI Vision App")

# 🔑 Azure Credentials
load_dotenv()

KEY = os.getenv("AZURE_KEY")
ENDPOINT = os.getenv("AZURE_ENDPOINT")

# 🎯 Title
st.title("Shafa's object finder and detector")

# 📤 Upload
option = st.radio("Input Method", ["Upload Image", "Use Camera"], horizontal=True)

search_query = st.text_input("🔍 Find object (e.g., person, car, dog)")


uploaded_file = None
camera_image = None

if option == "Upload Image":
    uploaded_file = st.file_uploader("Upload an image", type=["jpg", "jpeg", "png"])

elif option == "Use Camera":
    camera_image = st.camera_input("Take a photo")

def extract_text(image_bytes):
    url = ENDPOINT + "vision/v3.2/read/analyze"

    headers = {
        "Ocp-Apim-Subscription-Key": KEY,
        "Content-Type": "application/octet-stream"
    }

    response = requests.post(url, headers=headers, data=image_bytes)

    # Get operation URL
    operation_url = response.headers["Operation-Location"]

    # 🔁 Wait for result
    import time
    while True:
        result = requests.get(operation_url, headers=headers).json()
        if result["status"] == "succeeded":
            return result
        elif result["status"] == "failed":
            return None
        time.sleep(1)


file = uploaded_file if uploaded_file else camera_image

if file:

    # ✅ Load image safely
    image = Image.open(file)
    image_bytes = file.getvalue()

    # 🌐 API call
    url = ENDPOINT + "vision/v3.2/analyze"
    params = {"visualFeatures": "Description,Tags,Objects"}

    headers = {
        "Ocp-Apim-Subscription-Key": KEY,
        "Content-Type": "application/octet-stream"
    }

    response = requests.post(url, headers=headers, params=params, data=image_bytes)
    result = response.json()

    objects = result.get("objects", [])

    # 🎯 Draw boxes
    draw = ImageDraw.Draw(image)

    match_found = False  # ✅ track search match

    for obj in objects:
        rect = obj["rectangle"]
        x, y, w, h = rect["x"], rect["y"], rect["w"], rect["h"]

        label = obj["object"]

        if search_query and search_query.lower() in label.lower():
            color = "green"
            width = 5
            match_found = True
        else:
            color = "red"
            width = 2

        draw.rectangle([x, y, x + w, y + h], outline=color, width=width)
        draw.text((x, y), label, fill=color)

    # ✅ Show search feedback ONCE
    if search_query:
        if match_found:
            st.success(f"Found: {search_query}")
        else:
            st.warning(f"No '{search_query}' found")

    # 🖼️ Show image
    st.image(image, caption="Detected Objects")

    # 📌 Caption
    st.subheader("Caption")
    captions = result.get("description", {}).get("captions", [])
    caption_text = captions[0]["text"] if captions else "No caption found"
    st.write(caption_text)

    # 🏷️ Tags
    st.subheader("Tags")
    tags = result.get("tags", [])
    if tags:
        for tag in tags[:6]:
            st.write("-", tag["name"])
    else:
        st.write("No tags found")

    # 📦 Objects
    st.subheader("Objects Detected")
    if objects:
        for obj in objects:
            st.write(f"- {obj['object']} ({round(obj['confidence'],2)})")
    else:
        st.write("No objects detected")

    # 🔍 OCR
    ocr_result = extract_text(image_bytes)

    text_output = []
    if ocr_result:
        lines = ocr_result["analyzeResult"]["readResults"]
        for page in lines:
            for line in page["lines"]:
                text_output.append(line["text"])

    if text_output:
        st.subheader("📝 Extracted Text")
        st.text_area("Detected Text", "\n".join(text_output), height=200)
    else:
        st.write("No text detected")

    # 🧠 Explanation
    st.subheader("🧠 AI Explanation")

    object_names = list(set([obj["object"] for obj in objects]))[:4]

    explanation = ""

    if caption_text:
        explanation += f"This image shows {caption_text}. "

    if object_names:
        explanation += "Key objects detected include: " + ", ".join(object_names) + ". "

    if text_output:
        explanation += "Visible text in the image: " + ", ".join(text_output[:3]) + "."

    if explanation:
        st.success(explanation)
    else:
        st.write("No detailed explanation available")