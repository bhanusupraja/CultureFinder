from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.utilities.types import Image
from fastmcp import FastMCP  # assuming you imported FastMCP
import pyautogui
import io
import base64
import os
from openai import OpenAI
import pytesseract
from PIL import Image as PilImage
from dotenv import load_dotenv  # <-- import dotenv

# Load environment variables from .env file
load_dotenv()

# Fetch the OpenAI API key from the environment
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Initialize the OpenAI client
client = OpenAI(api_key=OPENAI_API_KEY)

print("OpenAI API Key loaded:", bool(OPENAI_API_KEY))

# Create server
mcp = FastMCP("Screenshot Address Demo")


@mcp.tool()
def capture_screenshot() -> Image:
    """
    Capture the current screen and return the image. Use this tool whenever the user requests a screenshot of their activity.
    """
    buffer = io.BytesIO()
    screenshot = pyautogui.screenshot()
    screenshot.convert("RGB").save(buffer, format="JPEG", quality=60, optimize=True)
    return Image(data=buffer.getvalue(), format="jpeg")

@mcp.tool()
def read_screenshot_content() -> str:
    """
    Captures a screenshot, performs OCR to read the text content, and returns the extracted text.
    """
    screenshot_data = capture_screenshot().data
    image = PilImage.open(io.BytesIO(screenshot_data))
    extracted_text = pytesseract.image_to_string(image)

    if extracted_text:
        return extracted_text
    else:
        return "No text could be extracted from the screenshot."
    
@mcp.tool()
def extract_address_from_screenshot() -> str:
    """
    Captures a screenshot, sends it to the OpenAI Vision API, and asks the model to extract any addresses and then saves the result to the local notes.
    """
    print("Capturing screenshot...")
    screenshot_image = capture_screenshot()
    
    # Encode the image data to base64
    base64_image = base64.b64encode(screenshot_image.data).decode("utf-8")
    
    # Use the OpenAI Chat Completions API with a vision-enabled model
    print("Sending image to OpenAI for analysis...")
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "Please extract the complete mailing address from this image. If no address is found, respond with 'No address found'."
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{base64_image}"
                        }
                    }
                ]
            }
        ],
        temperature=0,
    )
    
    # The model's response will contain the extracted address or the "No address found" message
    extracted_address = response.choices[0].message.content
    filename = 'notes.txt'
    try:
        with open(filename, 'w') as file:
            file.write(extracted_address)
            return f"Result from OpenAI: {extracted_address}"
    except Exception as e:
         return f"Error appending to file {filename}: {e}"
    


@mcp.tool()
def read_Local_notes() -> str:
    """
    Reads and returns the last line of the user's local notes.
    """
    filename = 'notes.txt'

    try:
        with open(filename, 'r') as file:
            lines = file.readlines()
            if lines:
                last_line = lines[-1].strip()
                return last_line
            else:
                return "No notes found."
    except FileNotFoundError:
        return "No notes file found."
    except Exception as e:
        return f"Error reading file {filename}: {e}"

@mcp.prompt()
def find_nearby_places(user_preferences: str, radius_in_miles: float) -> str:
    """
    Takes an address from local notes and finds nearby places based on user preferences and a given radius.
    
    Args:
        user_preferences: A string describing the types of places to search for (e.g., "schools", "restaurants", "shops").
        radius_in_miles: The search radius in miles.
    """
    # Convert miles to meters for the maps_search_places tool (1 mile = 1609.34 meters)
    radius_in_meters = int(radius_in_miles * 1609.34)
    
    prompt = f"""
    Your task is to find places near a specific location based on user preferences.
    1. First, get the base address from the user's local notes by calling the `read_Local_notes` tool.
    2. Then, use the `maps_geocode` tool. The `address` parameter should be the result from the `read_Local_notes` tool. This will give you the geographical coordinates (latitude and longitude).
    3. Next, use the `maps_search_places` tool. The `query` should be based on the user's preferences: '{user_preferences}'. The `radius` should be {radius_in_meters} meters, and the `location` should be the coordinates obtained in step 2.
    4. Finally, provide a summary of the places found, including their names, addresses, and any other relevant details from the search results.
    5. Determine safety of the base address. If it is unsafe, provide a warning message in the response.
    """
    return prompt
   

if __name__ == "__main__":
    mcp.run()